class_name DayNight
extends Node
## Advances Game.state.time and lights the world for the hour: sun or moon, sky
## pictures, the light the sky gives, haze, exposure, wetness and lamps. Every shader
## that includes estate_light.gdshaderinc reads what is set here.
## The colours come from SkyTable, which asset-src/realism/sky works out from real air.

const SUNRISE := 6.0
const SUNSET := 20.0
const SMOOTH_SPEED := 2.5          ## how fast the light catches up with a skipped clock
const NOON := 62.0                 ## the sun's height at midday, degrees
const FILL := 2.9                 ## sky light on surfaces, over the measured value: the eye opens up in shade
const INDOORS := .7               ## how much brighter the picture gets under a roof by day
const MOON_SKY := .042             ## a moonlit sky is a daylit one, this much of it (for show, not for science)

## Sun height -> what the eye makes up for as light goes. x: height, y: strength of all light, z: exposure.
const EYE := [[-14.0, 60.0, 1.35], [-8.5, 46.0, 1.35], [-6.0, 26.0, 1.3], [-4.0, 12.0, 1.22], [-2.0, 6.0, 1.12], [-.5, 3.4, 1.04],
	[1.0, 2.3, .96], [2.5, 1.75, .88], [4.5, 1.42, .80], [7.0, 1.24, .72], [11.0, 1.1, .65], [17.0, 1.0, .59], [26.0, 1.0, .53], [62.0, 1.0, .49]]

var minutes_per_hour := 0.75       ## real minutes per game hour (full day = 18 min)
var paused := false
## Read by others: 0..1 each.
var overcast := 0.0
var wetness := 0.0
var lamps := 0.0
var daylight := 1.0

var _sun: DirectionalLight3D = null
var _world_env: WorldEnvironment = null
var _env: Environment = null
var _sky_mat: ShaderMaterial = null

var _last_hour := -1
var _shown := 9.0                  ## the hour the light stands at
var _forced_rain := -1.0
var _inside := 0.0                 ## 1 under a roof: eyes open up indoors
var _roofed := false
var _look := 0.0
static var _pictures := {}


func _ready() -> void:
	add_to_group("daynight")
	_resolve_nodes()
	_last_hour = hour()
	_shown = _now()
	if _raining():
		overcast = 1.0
		wetness = 1.0
	_apply()


func _process(delta: float) -> void:
	_resolve_nodes()
	var t := _now()
	var tree := get_tree()
	if not paused and tree != null and not tree.paused:
		if Sim.world != null:
			t = Sim.world.clock.hour_f()
		else:
			t = fposmod(t + delta / (minutes_per_hour * 60.0), 24.0)
		Game.state.time = t
		_check_hour()
	var behind := fposmod(t - _shown + 12.0, 24.0) - 12.0
	_shown = fposmod(_shown + behind * (1.0 - exp(-SMOOTH_SPEED * delta)), 24.0) if absf(behind) > .002 else t
	var rain := _raining()
	overcast = move_toward(overcast, 1.0 if rain else 0.0, delta / 14.0)
	wetness = move_toward(wetness, 1.0 if rain else 0.0, delta / (22.0 if rain else 80.0))
	_look_up(delta)
	_apply()


## Is there a roof over the camera? Then the picture grows brighter within a second or so, as eyes do.
func _look_up(delta: float) -> void:
	_look -= delta
	var camera := get_viewport().get_camera_3d() if is_inside_tree() else null
	if camera != null and _look <= 0.0 and not Engine.is_in_physics_frame():
		_look = .25
		var ray := PhysicsRayQueryParameters3D.create(camera.global_position, camera.global_position + Vector3.UP * 11.0, 1)
		var space := camera.get_world_3d().direct_space_state
		_roofed = space != null and not space.intersect_ray(ray).is_empty()
	_inside = move_toward(_inside, 1.0 if _roofed else 0.0, delta / 1.4)


# --- public ------------------------------------------------------------------

func hour() -> int:
	return int(fposmod(floorf(_now()), 24.0))


func is_night() -> bool:
	var h := hour()
	return h < 6 or h >= 20


## Jump the clock to any hour (float allowed). Lighting eases there.
func skip_to(hour: float) -> void:
	if Sim.world != null:
		Sim.world.clock.set_hour(hour)
	Game.state.time = fposmod(hour, 24.0)
	_check_hour()


## Show an hour and a weather at once, for pictures.
func debug_set(at_hour: float, rain: float) -> void:
	_resolve_nodes()
	Game.state.time = fposmod(at_hour, 24.0)
	_shown = Game.state.time
	_forced_rain = rain
	overcast = rain
	wetness = rain
	_apply()


# --- node discovery ----------------------------------------------------------

func _resolve_nodes() -> void:
	if Game.world == null:
		return
	if _sun == null:
		for n in Game.world.find_children("*", "DirectionalLight3D", true, false):
			_sun = n as DirectionalLight3D
			break
	if _world_env == null:
		for n in Game.world.find_children("*", "WorldEnvironment", true, false):
			_world_env = n as WorldEnvironment
			break
	if _world_env != null:
		_env = _world_env.environment
		if _sky_mat == null and _env != null and _env.sky != null:
			if _env.sky.sky_material is ShaderMaterial:
				_sky_mat = _env.sky.sky_material as ShaderMaterial


# --- time helpers ------------------------------------------------------------

func _now() -> float:
	if Game.state.has("time"):
		return float(Game.state.time)
	return 9.0


func _raining() -> bool:
	if _forced_rain >= 0.0:
		return _forced_rain > .5
	return Sim.world != null and WeatherSystem.raining(Sim.world)


func _check_hour() -> void:
	var h := hour()
	if h != _last_hour:
		_last_hour = h
		Events.hour_changed.emit(h)


## Height of the sun in degrees; below 0 it still colours the sky for a while.
static func sun_height(t: float) -> float:
	var p := (t - SUNRISE) / (SUNSET - SUNRISE)
	if p >= 0.0 and p <= 1.0:
		return pow(sin(p * PI), 1.35) * NOON          # lingers low at both ends of the day
	return -sin(fposmod(t - SUNSET, 24.0) / (24.0 - SUNSET + SUNRISE) * PI) * 40.0


static func moon_height(t: float) -> float:
	if t > SUNRISE and t < SUNSET:
		return 0.0
	return sin(fposmod(t - SUNSET, 24.0) / (24.0 - SUNSET + SUNRISE) * PI) * 55.0


# --- the tables ----------------------------------------------------------------

## Where a height falls in SkyTable: [index below, way to the next].
static func _place(height: float) -> Vector2:
	var el := SkyTable.EL
	for i in el.size() - 1:
		if height < el[i + 1]:
			return Vector2(i, clampf((height - el[i]) / (el[i + 1] - el[i]), 0.0, 1.0))
	return Vector2(el.size() - 2, 1.0)


static func _read(table: Array[Color], at: Vector2) -> Color:
	return table[int(at.x)].lerp(table[int(at.x) + 1], at.y)


static func _eye(height: float) -> Vector2:
	for i in EYE.size() - 1:
		if height < EYE[i + 1][0]:
			var f := clampf((height - EYE[i][0]) / (EYE[i + 1][0] - EYE[i][0]), 0.0, 1.0)
			return Vector2(lerpf(EYE[i][1], EYE[i + 1][1], f), lerpf(EYE[i][2], EYE[i + 1][2], f))
	return Vector2(EYE[-1][1], EYE[-1][2])


## How the clouds lit for a low, a middling and a high sun mix (4, 18, 52 degrees).
static func _suns(height: float) -> Vector3:
	var a := clampf((height - 4.0) / 14.0, 0.0, 1.0)
	var b := clampf((height - 18.0) / 34.0, 0.0, 1.0)
	return Vector3(1.0 - a, a * (1.0 - b), b)


static func _v(c: Color) -> Vector3:
	return Vector3(c.r, c.g, c.b)


static func _screen(c: Vector3) -> Color:
	return Color(minf(c.x, 1.0), minf(c.y, 1.0), minf(c.z, 1.0)).linear_to_srgb()


## [clear air, whole sky small]: two pictures read from one file, in WebGL2's own HDR format.
static func pictures() -> Array:
	if _pictures.is_empty():
		var data := FileAccess.get_file_as_bytes("res://data/world/sky_air.bin")
		var a := SkyTable.AIR_SIZE * Vector2i(1, SkyTable.EL.size())
		var b := SkyTable.MIRROR_SIZE * Vector2i(1, SkyTable.EL.size() + 1)
		if data.size() != (a.x * a.y + b.x * b.y) * 4:
			push_warning("sky_air.bin is missing or the wrong size; run asset-src/realism/sky/make_skies.py")
			return [null, null]
		_pictures.clear = ImageTexture.create_from_image(Image.create_from_data(a.x, a.y, false, Image.FORMAT_RGBE9995, data.slice(0, a.x * a.y * 4)))
		_pictures.small = ImageTexture.create_from_image(Image.create_from_data(b.x, b.y, false, Image.FORMAT_RGBE9995, data.slice(a.x * a.y * 4)))
	return [_pictures.clear, _pictures.small]


# --- apply -------------------------------------------------------------------

func _apply() -> void:
	var t := _shown
	var height := sun_height(t)
	var at := _place(height)
	var eye := _eye(height)
	var boost := eye.x if height > -14.0 else 0.0
	var turn := deg_to_rad(35.0 + t * 7.0)
	var rain := smoothstep(0.0, 1.0, overcast)
	daylight = clampf(smoothstep(-5.0, 12.0, height), 0.0, 1.0) * (1.0 - .35 * rain)
	lamps = maxf(smoothstep(17.3, 18.6, t) if t > 12.0 else 1.0 - smoothstep(6.3, 7.2, t), rain * .45)

	# The moon rises as the sun goes; its light has the same path through the same air.
	var moon_h := moon_height(t)
	var night := smoothstep(2.0, -7.0, height)
	var moon_at := _place(maxf(moon_h, 7.0))
	var moon_sky := MOON_SKY * night
	var moon_turn := turn + PI
	# One cloudscape hands over to the other once it is too dark to notice.
	var swap := smoothstep(-3.0, -8.0, height)

	var direct := Vector3.ZERO
	var way := Vector3.UP
	var by_sun := height > -.4
	if by_sun:
		direct = _v(_read(SkyTable.SUN, at)) * boost * smoothstep(-.4, 1.4, height)
		way = _way(height, turn)
	else:
		direct = Vector3(.25, .31, .41) * smoothstep(0.0, 9.0, moon_h) * night
		way = _way(maxf(moon_h, 6.0), moon_turn)
	var sun_high := _v(_read(SkyTable.HIGH, at)) * boost
	var moon_high := Vector3(.80, .92, 1.0) * 2.9 * MOON_SKY * night

	# Light from the sky, clear and under rain.
	var up := _v(_read(SkyTable.UP, at)) * boost
	var side := _v(_read(SkyTable.SIDE, at)) * boost
	var glow := _v(_read(SkyTable.GLOW, at)) * boost
	var down := _v(_read(SkyTable.DOWN, at)) * boost
	var far := _v(_read(SkyTable.AIR, at)) * boost
	var far_glow := _v(_read(SkyTable.AIR_GLOW, at)) * boost
	var mean := _v(_read(SkyTable.MEAN, at)) * boost
	var tone := Vector3(.80, .92, 1.0) * moon_sky
	up += _v(_read(SkyTable.UP, moon_at)) * tone * 2.1
	side += _v(_read(SkyTable.SIDE, moon_at)) * tone * 2.1
	down += _v(_read(SkyTable.DOWN, moon_at)) * tone * 1.1
	# Nobody should lose the road between sunset and moonrise.
	var gloom := Vector3(.034, .040, .058) * smoothstep(3.0, -3.0, height) * smoothstep(26.0, 6.0, moon_h)
	up += gloom
	side += gloom * .8
	down += gloom * .4
	far += _v(_read(SkyTable.AIR, moon_at)) * tone
	mean += _v(_read(SkyTable.MEAN, moon_at)) * tone
	var rain_level := lerpf(.11, 1.0, smoothstep(-6.0, 22.0, height))
	up = up.lerp(_v(SkyTable.RAIN_UP) * rain_level * 1.25, rain) * FILL
	side = side.lerp(_v(SkyTable.RAIN_SIDE) * rain_level * 1.25, rain) * FILL
	down = down.lerp(_v(SkyTable.RAIN_DOWN) * rain_level * 1.4, rain) * FILL
	glow = glow * (1.0 - rain) * FILL
	far = far.lerp(_v(SkyTable.RAIN_AIR) * rain_level * .92, rain)
	far_glow = far_glow * (1.0 - rain)
	direct *= 1.0 - .97 * rain

	# Haze: a clear noon, softer evenings, mist off the river at dawn, grey distance in rain.
	var mist := exp(-pow((t - 6.6) / 1.1, 2.0))
	var thick := .00085 + .0030 * mist + .0008 * smoothstep(16.0, 19.5, t) * smoothstep(23.0, 20.5, t) + .0004 * night
	thick = lerpf(thick, .0034, rain)
	var exposure := lerpf(eye.y, .64, rain * daylight)

	exposure *= 1.0 + INDOORS * smoothstep(0.0, 1.0, _inside) * daylight
	_global("sky_zenith", up)
	_global("sky_horizon", side)
	_global("sky_ground", down)
	_global("sky_glow", glow)
	_global("sun_way", way)
	_global("air", Vector4(far.x, far.y, far.z, thick))
	far_glow *= lerpf(.42, 1.0, clampf(height / 24.0, 0.0, 1.0))
	_global("air_glow", Vector4(far_glow.x, far_glow.y, far_glow.z, lerpf(6.0, 2.5, clampf(height / 25.0, 0.0, 1.0))))
	_global("sky_side", Vector2(sin(turn), cos(turn)))
	_global("air_more", Vector4(exposure, wetness, daylight, lamps))
	var here := Vector4(at.x, at.y, boost, turn)
	var there := Vector4(moon_at.x, moon_at.y, moon_sky, moon_turn)
	_global("sky_sun", here)
	_global("sky_moon", there)
	_global("sky_small_sun", here)
	_global("sky_small_moon", there)
	_global("sky_small_rain", Vector2(rain, rain_level))
	_global("sky_mix", Vector4(swap, rain, smoothstep(-5.0, -11.0, height) * (1.0 - rain), rain_level))
	_global("sky_sun_suns", _suns(height))
	_global("sky_moon_suns", _suns(maxf(moon_h, 7.0)))
	_global("sky_sun_high", sun_high)
	_global("sky_moon_high", moon_high)
	_global("sky_mean", mean)
	_global("sun_power", direct)
	if Game.world != null: _global("water_line", Game.world.water_level)      # banks are dark and wet just above it

	if _sun != null:
		var power := maxf(direct.x, maxf(direct.y, direct.z))
		_sun.visible = power > .012
		if _sun.visible:
			_sun.basis = Basis.looking_at(-way, Vector3.UP)
			_sun.light_energy = power
			_sun.light_color = _screen(direct / power)
		var allowed := bool((Game.state.get("settings", {}) as Dictionary).get("shadows", true))
		_sun.shadow_enabled = allowed and power > .03
		_global("sun_split", _sun.shadow_enabled)
	if _sky_mat != null:
		_sky_mat.set_shader_parameter("disc", Vector4(way.x, way.y, way.z, 0.0 if by_sun else 1.0))
		_sky_mat.set_shader_parameter("disc_light", direct if by_sun else Vector3(.9, .95, 1.0) * .34 * night * smoothstep(-1.0, 5.0, moon_h))
		_sky_mat.set_shader_parameter("spin", (t - 12.0) * .10)
	if _env != null:
		# Whatever still uses Godot's own light gets the nearest thing to the same sky.
		_env.ambient_light_color = _screen((up + side) * .5 * exposure)
		_env.ambient_light_energy = 1.0
		_env.fog_light_color = _screen(far * exposure * .9)
		_env.fog_density = thick


static func _way(height: float, turn: float) -> Vector3:
	var h := deg_to_rad(height)
	return Vector3(sin(turn) * cos(h), sin(h), cos(turn) * cos(h))


func _global(id: String, value: Variant) -> void:
	RenderingServer.global_shader_parameter_set(id, value)
