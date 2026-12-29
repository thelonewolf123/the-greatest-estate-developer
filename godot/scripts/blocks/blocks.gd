class_name Blocks
extends RefCounted
## Block catalogue for Lloyd's estate builder: what each block costs, what it
## looks like, and its 16x16 pixel texture, painted in code so the whole set
## shares one chunky, hand-made look (and the web build ships no extra files).

const DEFS := [
	{"id": "plank", "name": "Oak Planks", "cost": {"timber": 1}, "base": "b98552", "line": "7a5232"},
	{"id": "beam", "name": "Timber Beam", "cost": {"timber": 2}, "base": "6e4a2c", "line": "3f2a19"},
	{"id": "cobble", "name": "Cobblestone", "cost": {"stone": 1}, "base": "8d8a86", "line": "55524f"},
	{"id": "brick", "name": "Fired Brick", "cost": {"clay": 2}, "base": "a8553c", "line": "e2d2bd"},
	{"id": "plaster", "name": "Lime Plaster", "cost": {"clay": 1, "stone": 1}, "base": "e8dfcc", "line": "b9ae98"},
	{"id": "thatch", "name": "Thatch", "cost": {"straw": 1}, "base": "d2ad5b", "line": "8f6d2b"},
	{"id": "glass", "name": "Glass Pane", "cost": {"glass": 1}, "base": "b9e3ec", "line": "6e5137"},
	{"id": "lantern", "name": "Mana Lantern", "cost": {"glass": 1, "timber": 1}, "base": "ffd27a", "line": "6e5137"},
]

## What a new builder starts with (the System's "starter pack").
const START_STOCK := {"timber": 48, "stone": 32, "clay": 24, "straw": 24, "glass": 10}
const MATERIAL_NAMES := {"timber": "Timber", "stone": "Stone", "clay": "Clay", "straw": "Straw", "glass": "Glass"}

static var _textures := {}
static var _materials := {}


static func count() -> int:
	return DEFS.size()


static func def(t: int) -> Dictionary:
	return DEFS[clampi(t, 0, DEFS.size() - 1)]


static func material(t: int) -> StandardMaterial3D:
	if _materials.has(t):
		return _materials[t]
	var d := def(t)
	var m := StandardMaterial3D.new()
	m.albedo_texture = texture(t)
	m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST_WITH_MIPMAPS
	m.roughness = .85
	if d.id == "glass":
		m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_DEPTH_PRE_PASS
		m.roughness = .1
		m.metallic_specular = .8
	if d.id == "lantern":
		m.emission_enabled = true
		m.emission_texture = texture(t)
		m.emission = Color.WHITE
		m.emission_energy_multiplier = .55
	_materials[t] = m
	return m


static func texture(t: int) -> ImageTexture:
	if _textures.has(t):
		return _textures[t]
	var d := def(t)
	var img := Image.create(16, 16, false, Image.FORMAT_RGBA8)
	var base := Color(d.base)
	var line := Color(d.line)
	var rng := RandomNumberGenerator.new()
	rng.seed = 7919 * (t + 3)
	for y in 16:
		for x in 16:
			var c := base
			var n := rng.randf_range(-.06, .06)
			match str(d.id):
				"plank":
					# Four boards, staggered joints, a little grain.
					if y % 4 == 3: c = line
					elif (x + (y / 4) * 5) % 16 == 0: c = line.lerp(base, .4)
					else: c = base.lightened(.06 if (x * 7 + y) % 5 == 0 else 0.0)
				"beam":
					# End grain on the sides: vertical streaks and a darker edge.
					c = base.lightened(.08 if x % 3 == 0 else 0.0)
					if x == 0 or x == 15 or y == 0 or y == 15: c = line
				"cobble":
					var cell := (int(x / 5.0) * 3 + int((y + (x / 5) * 2) / 5.0) * 7) % 5
					c = base.darkened(cell * .06)
					if (y + (x / 5) * 2) % 5 == 0 or x % 5 == 0: c = line
				"brick":
					var row := y / 4
					var off := 4 if row % 2 else 0
					if y % 4 == 3 or (x + off) % 8 == 7: c = line
					else: c = base.lightened(.05 if (x + y) % 6 == 0 else 0.0)
				"plaster":
					c = base.darkened(.04 if (x * 3 + y * 5) % 7 == 0 else 0.0)
					if x == 0 or y == 0: c = line
				"thatch":
					c = base.darkened(.12 if (x + y * 2) % 4 == 0 else 0.0)
					if (x * 5 + y) % 9 == 0: c = line
				"glass":
					var frame := x == 0 or y == 0 or x == 15 or y == 15 or x == 8 or y == 8
					c = line if frame else Color(base, .35)
					if not frame and x - y == 3: c = Color(1, 1, 1, .6)
				"lantern":
					var frame := x <= 1 or y <= 1 or x >= 14 or y >= 14
					c = line if frame else base.lerp(Color("fff3c0"), 1.0 - Vector2(x - 7.5, y - 7.5).length() / 8.0)
			if str(d.id) != "glass" and str(d.id) != "lantern":
				c = c.lightened(n) if n > 0 else c.darkened(-n)
			img.set_pixel(x, y, c)
	img.generate_mipmaps()
	var tex := ImageTexture.create_from_image(img)
	_textures[t] = tex
	return tex


## A unit cube (0..1 on each axis) with a full 0..1 UV square on every face.
static var _cube: ArrayMesh = null

static func cube() -> ArrayMesh:
	if _cube != null:
		return _cube
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var faces := [
		[Vector3.RIGHT, Vector3.UP, Vector3.BACK],
		[Vector3.LEFT, Vector3.UP, Vector3.FORWARD],
		[Vector3.UP, Vector3.BACK, Vector3.RIGHT],
		[Vector3.DOWN, Vector3.FORWARD, Vector3.RIGHT],
		[Vector3.BACK, Vector3.UP, Vector3.LEFT],
		[Vector3.FORWARD, Vector3.UP, Vector3.RIGHT],
	]
	for f in faces:
		var n: Vector3 = f[0]
		var up: Vector3 = f[1]
		var right: Vector3 = up.cross(n)
		var c := Vector3(.5, .5, .5) + n * .5
		var corners := [c - right * .5 - up * .5, c + right * .5 - up * .5, c + right * .5 + up * .5, c - right * .5 + up * .5]
		var uvs := [Vector2(0, 1), Vector2(1, 1), Vector2(1, 0), Vector2(0, 0)]
		for i in [0, 2, 1, 0, 3, 2]:
			st.set_normal(n)
			st.set_uv(uvs[i])
			st.add_vertex(corners[i])
	_cube = st.commit()
	return _cube
