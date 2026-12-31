class_name Director
extends Node
## Draws the novel's conversations as a comic does: a new shot for nearly every line,
## cut and not swung, on whoever matters. Reads a line's `shot`, `on`, `bgfx`, `inset`,
## `act` and `mood` (docs/manhwa-direction.md); where a line says nothing it picks for itself.
## Somebody who speaks but is not here is brought on for the length of the scene.

const NEAR := 7.0                       ## further away than this somebody does not count as present
const BACKS := {"focus": 1, "red": 2, "dread": 3, "pink": 4, "flames": 5, "gold": 6, "plan": 7, "tone": 8, "awe": 9}
const VOICES := ["", "Narrator", "System", "Kim Suho", "Suho"]
const LOUD := ["scream", "shock", "angry", "villain", "panic"]
const TURN := ["bust", "over", "close", "bust", "two"]
# metres from the face, field of view, height of the lens against the eyes, degrees round from where they look
const SHOTS := {"bust": [1.45, 36.0, -.02, 32.0], "close": [.92, 32.0, -.03, 24.0], "eyes": [.62, 17.0, .0, 10.0], "mouth": [.62, 19.0, -.12, 14.0], "low": [1.25, 46.0, -.75, 20.0], "high": [2.3, 40.0, 1.5, 28.0]}

static var me: Director

const LAMP := 1.0
var cam := Camera3D.new()
var active := false
var shot := ""
var subject: Figure
var _face_was := Vector3.INF
var other: Figure
var _was: Camera3D
var _side := 1.0
var _n := 0
var _last := ""
var _push := Vector3.ZERO
var _age := 0.0
var _shake := 0.0
var _sheet := MeshInstance3D.new()
var _lamp := OmniLight3D.new()
var _sheet_mat := ShaderMaterial.new()
var _extras := {}                       ## speaker -> CreatureModel brought on for this scene
var _held: Array[CreatureModel] = []
var _looked := {}
var _inset_view: SubViewport
var _inset_cam: Camera3D
var _inset_on: Figure


func _ready() -> void:
	cam.cull_mask &= ~(1 << 19)              # no names over people's heads in a panel (npc.gd)
	me = self
	process_mode = Node.PROCESS_MODE_ALWAYS
	process_priority = 50                # after everybody has moved
	cam.near = .04
	cam.far = 900.0
	cam.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	add_child(cam)
	_sheet_mat.shader = load("res://assets/shaders/mood_back.gdshader")
	var q := QuadMesh.new()
	q.material = _sheet_mat
	_sheet.mesh = q
	_sheet.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_sheet.visible = false
	cam.add_child(_sheet)
	# A drawn face is always readable: a soft lamp by the lens, more of it after dark and indoors.
	_lamp.light_cull_mask = 1
	_lamp.omni_range = 9.0
	_lamp.omni_attenuation = .35
	_lamp.light_specular = 0.0
	_lamp.light_color = Color("#fff3e6")
	_lamp.position = Vector3(.5, .45, .2)
	_lamp.visible = false
	cam.add_child(_lamp)


func _exit_tree() -> void:
	if me == self: me = null


static func wanted() -> bool:
	return Game.mode == "novel" and is_instance_valid(me) and Game.player is Player and (Game.player as Player).camera_rig != null


# --- who is here ------------------------------------------------------------------

## The figure the story means by this name, if they are close enough to be in the picture.
func find(speaker: String) -> Figure:
	var who := speaker.replace(" (thought)", "")
	if who in VOICES or not Game.player is Player: return null
	if who.begins_with("Lloyd"): return (Game.player as Player).lloyd.figure
	if _extras.has(who) and is_instance_valid(_extras[who]): return _extras[who].figure
	var best: Figure = null
	var near := NEAR
	for rig: FaceRig in FaceRig.everyone:
		if not is_instance_valid(rig) or not is_instance_valid(rig.figure) or not who in rig.names or not rig.figure.is_visible_in_tree(): continue
		var d := rig.figure.global_position.distance_to(Game.player.global_position)
		if d < near:
			near = d
			best = rig.figure
	return best


## Somebody has a line and is not here: they step up to Lloyd.
func _bring(speaker: String) -> Figure:
	var who := speaker.replace(" (thought)", "")
	if who in VOICES or who.begins_with("Lloyd"): return find(who)
	var here := find(who)
	if here != null: return here
	var id := People.called(who)
	if id == "": return null
	var p := Game.player as Player
	var ahead := -p.body.global_basis.z
	ahead.y = 0
	ahead = ahead.normalized()
	var taken: Array[Vector3] = []
	for rig: FaceRig in FaceRig.everyone:
		if is_instance_valid(rig) and is_instance_valid(rig.figure) and rig.figure.is_visible_in_tree(): taken.append(rig.figure.global_position)
	var space := p.get_world_3d().direct_space_state
	for step: float in [0.0, .62, -.62, 1.15, -1.15, 1.8, -1.8, 2.6, -2.6]:
		for far: float in [2.0, 1.5]:
			var way := ahead.rotated(Vector3.UP, step)
			var chest := p.global_position + Vector3.UP * 1.0
			if not space.intersect_ray(PhysicsRayQueryParameters3D.create(chest, chest + way * (far + .4), 129, [p.get_rid()])).is_empty(): continue
			var spot := chest + way * far
			var floor_ := space.intersect_ray(PhysicsRayQueryParameters3D.create(spot, spot + Vector3.DOWN * 2.2, 129, [p.get_rid()]))
			if floor_.is_empty(): continue
			if taken.any(func(t: Vector3) -> bool: return Vector2(t.x - spot.x, t.z - spot.z).length() < .75): continue
			var m := CreatureModel.new()
			p.get_parent().add_child(m)
			m.setup("res://assets/models/citizens/%s.glb" % id, float(People.cast()[id].get("height", 1.75)))
			m.global_position = floor_.position
			m.rotation.y = atan2(-way.x, -way.z)
			m.play("Idle", 0.0)
			_extras[who] = m
			return m.figure
	return null


# --- the scene --------------------------------------------------------------------

func begin(lines: Array) -> void:
	if not wanted(): return
	_n = 0
	_last = ""
	for l: Dictionary in lines:
		if l.get("off", false): continue
		if str(l.get("speaker", "")) != "": _bring(str(l.speaker))
		if l.has("on"): _bring(str(l.on))
	var they := _partner(lines)
	var me_ := find("Lloyd")
	if they != null:
		(Game.player as Player).face_towards(they.global_position)
		me_.gaze.target = they
		_looked[me_] = true
		_choose_side(me_, they)


func _partner(lines: Array) -> Figure:
	for l: Dictionary in lines:
		if str(l.get("speaker", "")).begins_with("Lloyd"): continue
		var f := find(str(l.get("speaker", "")))
		if f != null: return f
	return null


## Which side of the two the lens stays on for the whole scene.
func _choose_side(a: Figure, b: Figure) -> void:
	var line := b.global_position - a.global_position
	line.y = 0
	var best := -1.0
	for s: float in [1.0, -1.0]:
		var out := line.normalized().rotated(Vector3.UP, s * 1.2)
		var room := _room(face(a), out, 2.5) + _room(face(b), out, 2.5)
		if room > best + .2:
			best = room
			_side = s


func finish() -> void:
	if active:
		active = false
		_sheet.visible = false
		if is_instance_valid(_was): _was.make_current()
		cam.clear_current(false)
	_inset_off()
	for m in _held:
		if is_instance_valid(m): m.release()
	_held.clear()
	for f in _looked:
		if is_instance_valid(f): (f as Figure).gaze.target = null
	_looked.clear()
	for who in _extras:
		if is_instance_valid(_extras[who]): _extras[who].queue_free()
	_extras.clear()
	subject = null
	other = null


## Point the lens for this line. False when the line has a picture of its own (Suho's room, black).
func shoot(line: Dictionary) -> bool:
	if not wanted() or str(line.get("bg", "")) != "":
		if active:
			active = false
			_sheet.visible = false
			if is_instance_valid(_was): _was.make_current()
		return false
	var speaker := str(line.get("speaker", ""))
	var kind := str(line.get("kind", ""))
	var on := find(str(line.get("on", speaker)))
	if on == null and speaker == "System": on = find("Lloyd")
	for who: String in line.get("act", {}): _act(who, str(line.act[who]))
	var want := str(line.get("shot", ""))
	if want not in ["wide", "two", "over", "back", "keep"] and not SHOTS.has(want): want = _pick(on, line, kind)
	if on == null: on = subject if is_instance_valid(subject) else find("Lloyd")
	other = _facing(on)
	if want in ["two", "over"] and other == null: want = "wide" if want == "two" else "bust"
	if not active:
		_was = get_viewport().get_camera_3d()
		active = true
		cam.make_current()
	if want != "keep" or subject == null: _compose(want if want != "keep" else "bust", on)
	_n += 1
	_last = speaker
	_back(str(line.get("bgfx", "")))
	_shake = .02 if line.get("mood", "") in ["scream", "angry"] or kind == "shout" else 0.0
	if line.has("inset"): _inset(line.inset)
	else: _inset_off()
	return true


func _pick(on: Figure, line: Dictionary, kind: String) -> String:
	if on == null: return "wide" if shot != "wide" else "keep"
	if _n == 0: return "two" if _facing(on) != null else "wide"
	if kind == "beat" or str(line.get("mood", "")) in LOUD: return "close"
	if str(line.get("speaker", "")).ends_with("(thought)"): return "close" if shot != "close" else "bust"
	var got: String = TURN[_n % TURN.size()]
	return got if got != shot or on != subject else ("close" if got == "bust" else "bust")


func _facing(who: Figure) -> Figure:
	var lloyd := find("Lloyd")
	if who != lloyd: return lloyd
	var best: Figure = null
	var near := NEAR
	if is_instance_valid(other) and other != lloyd: return other
	for l in _extras:
		if is_instance_valid(_extras[l]): return _extras[l].figure
	for rig: FaceRig in FaceRig.everyone:
		if not is_instance_valid(rig) or not is_instance_valid(rig.figure) or rig.figure == lloyd or not rig.figure.is_visible_in_tree() or rig.figure.entry.get("crowd", false): continue
		var d := rig.figure.global_position.distance_to(lloyd.global_position)
		if d < minf(near, 4.5):
			near = d
			best = rig.figure
	return best


func _act(who: String, clip: String) -> void:
	var f := find(who)
	if f == null: return
	var m := f.get_parent() as CreatureModel
	if m == null: return
	m.hold(clip)
	if m not in _held: _held.append(m)


# --- the lens ---------------------------------------------------------------------

## Between the eyes, world space.
static func face(f: Figure) -> Vector3:
	var s := f.skeleton
	return s.global_transform * ((s.get_bone_global_pose(s.find_bone("eye_L")).origin + s.get_bone_global_pose(s.find_bone("eye_R")).origin) * .5)


static func ahead(f: Figure) -> Vector3:
	var v := f.skeleton.global_basis.z
	v.y = 0
	return v.normalized() if v.length() > .01 else Vector3.BACK


func _room(from: Vector3, way: Vector3, want: float) -> float:
	var skip: Array[RID] = []
	if Game.player is CollisionObject3D: skip.append((Game.player as CollisionObject3D).get_rid())
	var hit := Game.player.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(from, from + way * (want + .2), 129, skip))
	return want if hit.is_empty() else maxf(0.0, from.distance_to(hit.position) - .2)


## Somebody else's head between the lens and the face it wants.
func _hidden(from: Vector3, to: Vector3) -> bool:
	for rig: FaceRig in FaceRig.everyone:
		if not is_instance_valid(rig) or not is_instance_valid(rig.figure) or not rig.figure.is_visible_in_tree(): continue
		var f := face(rig.figure)
		if f.distance_to(to) < .2: continue
		var on_way := Geometry3D.get_closest_point_to_segment(f, from, to)
		if on_way.distance_to(f) < .20 + .16 * clampf(1.4 - f.distance_to(from), 0.0, 1.0): return true
		var body := Vector3(f.x, minf(f.y, on_way.y), f.z)          # or a chest, for a lens held low
		if on_way.y < f.y and on_way.distance_to(body) < .26: return true
	return false


func _compose(what: String, on: Figure) -> void:
	if on == null: return
	shot = what
	subject = on
	var wide := Lens.aspect_of(get_viewport())
	var eyes := face(on)
	var look := ahead(on)
	if other != null and other != on:
		var to := face(other) - eyes
		to.y = 0
		if to.length() > .3: look = to.normalized()
	var sign_ := _side * (1.0 if on == find("Lloyd") else -1.0)
	var at := eyes
	var place := eyes
	var fov := 40.0
	match what:
		"wide", "two":
			var both: Vector3 = (eyes + face(other)) * .5 if other != null else eyes
			var gap := eyes.distance_to(face(other)) if other != null else .6
			var far := gap * .62 + 1.75 if what == "two" else maxf(5.6, gap * 1.4 + 3.2)
			fov = 40.0 if what == "two" else 46.0
			var best := -9.0
			for turn: float in [1.45, 1.0, 2.0, -1.45, -1.0, .5, -.5, 2.7]:
				var way := look.rotated(Vector3.UP, turn * sign_) + Vector3.UP * (.02 if what == "two" else .22)
				var room := _room(both, way.normalized(), far) - absf(turn - 1.45) * .04
				if what == "two" and (_hidden(both + way.normalized() * maxf(room, .8), eyes) or (other != null and _hidden(both + way.normalized() * maxf(room, .8), face(other)))): room -= far * .6
				if room > best + .15:
					best = room
					place = both + way.normalized() * maxf(room, .8)
			at = both + Vector3.DOWN * (.16 if what == "two" else .5)
		"over":
			var o := face(other)
			var back := (o - eyes)
			back.y = 0
			var right := back.normalized().rotated(Vector3.UP, sign_ * PI * .5)
			var want := o + back.normalized() * 1.0 + right * .52 + Vector3.UP * .06
			var way := want - eyes
			place = eyes + way.normalized() * maxf(_room(eyes, way.normalized(), way.length()), .9)
			if place.distance_to(eyes) < way.length() * .9 or _hidden(place, eyes):
				_compose("bust", on)
				return
			at = eyes + Vector3.DOWN * .10
			fov = 34.0
		"back":
			var way := (-look).rotated(Vector3.UP, .35 * sign_) + Vector3.UP * .10
			place = eyes + way.normalized() * maxf(_room(eyes, way.normalized(), 2.4), .8)
			at = eyes + look * 3.0
			fov = 48.0
		_:
			var s: Array = SHOTS[what]
			var best := -9.0
			fov = s[1]
			for turn: float in [s[3], s[3] * .4, s[3] + 22.0, -s[3], -s[3] - 22.0]:
				var way := look.rotated(Vector3.UP, deg_to_rad(turn) * sign_)
				way = (way * float(s[0]) + Vector3.UP * float(s[2])).normalized()
				var far := Vector2(s[0], s[2]).length()
				var room := _room(eyes, way, far)
				if _hidden(eyes + way * maxf(room, .45), eyes): room -= far * .7
				if room > best + .12:
					best = room
					place = eyes + way * maxf(room, .45)
			at = eyes + Vector3.UP * {"bust": -.13, "close": -.045, "mouth": -.095, "low": -.12, "high": -.35}.get(what, .0)
	# Room in front of the face, where the words go.
	var d := place.distance_to(at)
	cam.fov = Lens.fit(fov, wide, .35)
	cam.look_at_from_position(place, at, Vector3.UP)
	if what in ["bust", "close", "low", "over"]:
		var r := cam.global_basis.x
		var lead := signf(look.dot(r)) if absf(look.dot(r)) > .08 else 1.0
		if what == "over": lead = signf(r.dot(face(other) - eyes))
		cam.look_at_from_position(place, at + r * lead * d * tan(deg_to_rad(cam.fov * .5)) * minf(wide, 1.8) * (.34 if what != "over" else .12), Vector3.UP)
	_push = (at - place).normalized() * minf(d * .05, .12)
	_age = 0.0
	_face_was = face(on)


func _back(kind: String) -> void:
	_sheet.visible = BACKS.has(kind) and is_instance_valid(subject)
	if not _sheet.visible: return
	_sheet_mat.set_shader_parameter("kind", BACKS[kind])
	_fit_sheet()


func _fit_sheet() -> void:
	var far := cam.global_position.distance_to(face(subject)) + .62
	var wide := Lens.aspect_of(get_viewport())
	var tall := 2.0 * far * tan(deg_to_rad(cam.fov * .5)) * 1.06
	_sheet.position = Vector3(0, 0, -far)
	(_sheet.mesh as QuadMesh).size = Vector2(tall * wide, tall)
	_sheet_mat.set_shader_parameter("aspect", wide)
	var c := cam.unproject_position(face(subject)) / get_viewport().get_visible_rect().size
	_sheet_mat.set_shader_parameter("centre", c)


func _process(delta: float) -> void:
	_lamp.visible = active
	if not active: return
	var hour := float(Game.state.get("time", 12.0))
	_lamp.light_energy = LAMP * clampf(maxf(maxf(hour - 17.5, 6.5 - hour), 0.0), .18, 1.0)
	if Game.player is Player: (Game.player as Player).body.visible = true
	_age += delta
	cam.position += _push * delta * exp(-_age * .6)
	if is_instance_valid(subject):             # a nod or a sway stays in the picture
		var now := face(subject)
		if shot in ["eyes", "mouth", "close"] and _face_was != Vector3.INF: cam.position += now - _face_was
		_face_was = now
	var on: bool = Game.state.get("settings", {}).get("shake", true)
	var s := _shake * exp(-_age * 4.0) if on else 0.0
	cam.h_offset = randf_range(-s, s)
	cam.v_offset = randf_range(-s, s)
	if _sheet.visible and is_instance_valid(subject): _fit_sheet()
	if is_instance_valid(_inset_on) and _inset_view != null and _inset_view.render_target_update_mode == SubViewport.UPDATE_ALWAYS: _aim_inset()


## Where a person's head is on the page (canvas pixels); an empty rect when it is out of the picture.
func head(speaker: String) -> Rect2:
	return head_of(find(speaker)) if active else Rect2()


func head_of(f: Figure) -> Rect2:
	return rect_of(f, cam) if active else Rect2()


static func rect_of(f: Figure, lens: Camera3D) -> Rect2:
	if f == null or not is_instance_valid(f) or not f.is_visible_in_tree() or lens == null: return Rect2()
	var at := face(f)
	if lens.is_position_behind(at): return Rect2()
	var page := lens.get_viewport().get_visible_rect()
	var p := lens.unproject_position(at + Vector3.UP * .015)
	var tall := page.size.y / (2.0 * maxf(lens.global_position.distance_to(at), .1) * tan(deg_to_rad(lens.fov * .5))) * .30
	var r := Rect2(p - Vector2(tall * .39, tall * .5), Vector2(tall * .78, tall))
	return r if page.grow(tall * .2).intersects(r) else Rect2()


## Everybody's head that bubbles had better not cover.
func heads() -> Array[Rect2]:
	var out: Array[Rect2] = []
	for rig: FaceRig in FaceRig.everyone:
		if not is_instance_valid(rig) or not is_instance_valid(rig.figure) or rig.figure.entry.get("crowd", false): continue
		if rig.figure.global_position.distance_to(cam.global_position) > 9.0: continue
		var r := head_of(rig.figure)
		if r.has_area(): out.append(r)
	return out


# --- a small picture in the corner: the listener's face ------------------------------

func _inset(what: Dictionary) -> void:
	_inset_on = find(str(what.get("on", "Lloyd")))
	if _inset_on == null: return
	if _inset_view == null:
		_inset_view = SubViewport.new()
		_inset_view.size = Vector2i(520, 380)
		_inset_view.msaa_3d = Viewport.MSAA_4X
		add_child(_inset_view)
		_inset_cam = Camera3D.new()
		_inset_cam.near = .04
		_inset_view.add_child(_inset_cam)
		_inset_cam.current = true
	_inset_view.world_3d = get_viewport().find_world_3d()
	_inset_view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	if what.has("mood"): _inset_on.face.feel(str(what.mood))
	_aim_inset()


func _aim_inset() -> void:
	var at := face(_inset_on) + Vector3.DOWN * .01
	var way := ahead(_inset_on).rotated(Vector3.UP, -.3 * _side)
	_inset_cam.fov = 26.0
	_inset_cam.look_at_from_position(at + way * maxf(_room(at, way, .85), .4), at, Vector3.UP)


func _inset_off() -> void:
	_inset_on = null
	if _inset_view != null: _inset_view.render_target_update_mode = SubViewport.UPDATE_DISABLED


func inset_picture() -> Texture2D:
	return _inset_view.get_texture() if _inset_on != null and _inset_view != null else null
