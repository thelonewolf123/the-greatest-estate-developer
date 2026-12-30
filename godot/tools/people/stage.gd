extends Node3D
## Pictures of the cast under the village's own light, on bare ground or in a dim room.
##   xvfb-run -a godot --path godot --rendering-driver opengl3 res://tools/people/stage.tscn --resolution 640x800 -- who=lloyd,javier cam=face,bust,full out=/tmp/x.png [hour=10] [rain=0] [clip=Idle] [t=1.0] [mood=grin] [gap=.9] [turn=0] [shape=Blink:1] [room=1]
const CAMS := {"face": [Vector3(.05, 0, .60), Vector3(0, 0, 0), 30], "face34": [Vector3(.40, .03, .46), Vector3(0, 0, .02), 30], "face43": [Vector3(-.40, .03, .46), Vector3(0, 0, .02), 30], "side": [Vector3(.62, 0, .06), Vector3(0, 0, .03), 30], "eyes": [Vector3(.03, .02, .30), Vector3(0, .02, 0), 28],
	"bust": [Vector3(.35, .02, 1.25), Vector3(0, -.16, 0), 35], "talk": [Vector3(.3, .02, 1.6), Vector3(0, -.2, 0), 50], "backh": [Vector3(-.35, .05, -.6), Vector3(0, 0, 0), 32]}
const FULL := {"belt": [Vector3(.25, 1.1, .75), Vector3(0, 1.0, 0), 30], "belt2": [Vector3(-.5, 1.1, .6), Vector3(0, 1.0, 0), 30], "shoulder": [Vector3(.7, 1.4, .8), Vector3(0, 1.2, 0), 34], "elbows": [Vector3(-.6, 1.25, -.95), Vector3(0, 1.15, 0), 34], "arm2": [Vector3(-.9, 1.35, 1.1), Vector3(-.24, 1.12, 0), 24], "arm": [Vector3(.9, 1.35, 1.1), Vector3(.24, 1.12, 0), 24], "neck": [Vector3(.3, 1.5, 1.2), Vector3(0, 1.36, 0), 24], "full": [Vector3(.6, 1.3, 3.3), Vector3(0, .92, 0), 36], "back": [Vector3(-.8, 1.4, -3.2), Vector3(0, .92, 0), 36], "sidef": [Vector3(3.3, 1.2, .3), Vector3(0, .92, 0), 36], "wide": [Vector3(0, 1.45, 5.4), Vector3(0, .95, 0), 42], "torso": [Vector3(.45, 1.25, 1.5), Vector3(0, 1.1, 0), 38], "hands": [Vector3(.5, 1.0, .9), Vector3(.1, .95, .1), 40], "boots": [Vector3(.75, .55, 1.0), Vector3(.05, .25, .03), 38], "crowd": [Vector3(0, 1.7, 7.5), Vector3(0, .95, 0), 45]}
var A := {}
var models: Array = []
var cam := Camera3D.new()


## The village's sun and sky with no village under it.
class Bare extends World:
	func _ready() -> void:
		Game.world = self
		_build_lighting()


func _aim(v: Array, near: bool, focus: int, alone: bool) -> void:
	var m: CreatureModel = models[focus]
	var at := Vector3(m.position.x if alone else 0.0, 0, 0)
	if near:
		var sk := m.figure.skeleton
		at = sk.global_transform * ((sk.get_bone_global_pose(sk.find_bone("eye_L")).origin + sk.get_bone_global_pose(sk.find_bone("eye_R")).origin) * .5) + Vector3(0, -.015, -.08)
	cam.fov = v[2]
	cam.look_at_from_position(at + v[0], at + v[1])



## Lloyd's own arms on the shovel, at a few moments of a dig.
func _first_person() -> void:
	add_child(cam)
	cam.current = true
	cam.fov = 74
	cam.near = .05
	cam.position.y = 1.66
	cam.rotation.x = float(A.get("pitch", "-.25"))
	var sh = preload("res://scripts/player/shovel.gd").new()
	cam.add_child(sh)
	sh.build()
	var phases := str(A.get("phases", "0,.22,.42,.58,.75,0")).split(",")
	var sheet: Image
	for i in phases.size():
		if A.has("sword") and i == phases.size() - 1: sh._arm_with(true)
		for f in 5:
			sh.pose_raw(float(phases[i]), float(A.get("speed", "0")), 0.016)
			await get_tree().process_frame
		await RenderingServer.frame_post_draw
		var im := get_viewport().get_texture().get_image()
		im.convert(Image.FORMAT_RGB8)
		if sheet == null: sheet = Image.create(im.get_width() * 2, im.get_height() * ceili(phases.size() / 2.0), false, Image.FORMAT_RGB8)
		sheet.blit_rect(im, Rect2i(Vector2i.ZERO, im.get_size()), Vector2i(im.get_width() * (i % 2), im.get_height() * (i / 2)))
	sheet.save_png(A.get("out", "/tmp/stage.png"))
	get_tree().quit()


func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		var k := a.split("=", true, 1)
		A[k[0]] = k[1] if k.size() > 1 else "1"
	Game.use_test_save_root("stage")
	Game.state.time = float(A.get("hour", "10"))
	add_child(Bare.new())
	var dn := DayNight.new()
	dn.paused = true
	add_child(dn)
	dn.debug_set(float(A.get("hour", "10")), float(A.get("rain", "0")))
	dn.set_process(false)
	var floor_ := MeshInstance3D.new()
	var pm := PlaneMesh.new()
	pm.size = Vector2(60, 60)
	floor_.mesh = pm
	var fm := ShaderMaterial.new()
	fm.shader = load("res://assets/people/plain.gdshader")
	fm.set_shader_parameter("tint", Color("6f6650"))
	fm.set_shader_parameter("rough", .95)
	floor_.material_override = fm
	add_child(floor_)
	if A.has("room"):
		for w in [[Vector3(0, 1.5, -2.2), Vector3(8, 3.2, .1)], [Vector3(-2.6, 1.5, 0), Vector3(.1, 3.2, 8)], [Vector3(2.6, 1.5, 0), Vector3(.1, 3.2, 8)], [Vector3(0, 3.1, 0), Vector3(8, .1, 8)]]:
			var b := MeshInstance3D.new(); var bm := BoxMesh.new(); bm.size = w[1]; b.mesh = bm; b.position = w[0]; b.material_override = fm; add_child(b)
		for l in [[Vector3(1.3, 2.1, 1.4), "ffc98a", 1.6], [Vector3(-1.6, 1.8, .6), "9db7e0", .5]]:
			var o := OmniLight3D.new(); o.position = l[0]; o.light_color = Color(l[1]); o.light_energy = l[2]; o.omni_range = 6; o.shadow_enabled = l[2] > 1; add_child(o)
	if A.has("fp"):
		await _first_person()
		return
	if A.has("beast"):
		await _beasts(str(A.beast).split(","))
		get_tree().quit()
		return
	get_viewport().mesh_lod_threshold = float(A.get("lod", "1"))
	var who: PackedStringArray = str(A.get("who", "lloyd")).split(",")
	add_child(cam)
	cam.current = true
	for i in who.size():
		var m := CreatureModel.new()
		add_child(m)
		m.setup(People.passerby(int(who[i].get_slice(":", 1)), who[i].get_slice(":", 0)) if ":" in who[i] else who[i], float(A.get("height", "0")))
		m.position.x = (i - (who.size() - 1) * .5) * float(A.get("gap", ".9"))
		m.position.z = float(A.get("back", "0")) * (i % 2)
		m.rotation_degrees.y = float(A.get("turn", "0"))
		var clip := str(A.get("clip", "Idle"))
		m.play(clip, 0.0)
		m._player.seek(float(A.get("t", "1.0")), true)
		if A.has("hold"): m._player.speed_scale = 0.0
		if A.has("mood"): m.figure.face.rest = str(A.mood); m.figure.face.feel(str(A.mood))
		if A.has("shovel"):
			var h := Holding.new()
			h.tool_ = Hands.thing("Shovel" if A.shovel == "1" else A.shovel); h.player = m._player
			m.figure.skeleton.add_child(h.tool_); m.figure.skeleton.add_child(h)
		m.figure.gaze.target = cam if A.get("look", "1") == "1" else null
		models.append(m)
	var cams: PackedStringArray = str(A.get("cam", "face,bust,full")).split(",")
	var s := get_viewport().get_visible_rect().size
	var sheet: Image
	for f in 20: await get_tree().process_frame
	if A.has("shape"):
		for m: CreatureModel in models:
			m.figure.face.set_process(false)
			for kv in str(A.shape).split(","): m.figure.face.mesh.set_blend_shape_value(m.figure.face._index[kv.get_slice(":", 0)], float(kv.get_slice(":", 1)))
	# One row per person when `each` is set, otherwise one row of the whole group.
	var rows: Array = range(who.size()) if A.has("each") else [int(A.get("on", str(who.size() / 2 if who.size() % 2 else 0)))]
	for row in rows.size():
		var focus: int = rows[row]
		for c in cams.size():
			var v: Array = CAMS.get(cams[c], FULL.get(cams[c], []))
			for i in models.size(): models[i].visible = i == focus or not A.has("each")
			for f in int(A.get("wait", "12")):
				_aim(v, CAMS.has(cams[c]), focus, who.size() == 1 or A.has("each"))
				await get_tree().process_frame
			await RenderingServer.frame_post_draw
			var im := get_viewport().get_texture().get_image()
			im.convert(Image.FORMAT_RGB8)
			if sheet == null: sheet = Image.create(im.get_width() * cams.size(), im.get_height() * rows.size(), false, Image.FORMAT_RGB8)
			sheet.blit_rect(im, Rect2i(Vector2i.ZERO, im.get_size()), Vector2i(im.get_width() * c, im.get_height() * row))
	sheet.save_png(A.get("out", "/tmp/stage.png"))
	print("draws ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), " prims ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME))
	get_tree().quit()


## beast=pool_hippo,ore_serpent clip=Idle,Walk: a row per animal, three sides of each.
func _beasts(ids: PackedStringArray) -> void:
	add_child(cam)
	cam.current = true
	cam.fov = 30
	var turns := [[-35.0, .18], [-90.0, .10], [-20.0, .75], [150.0, .25]]
	var sheet: Image
	for row in ids.size():
		var b := preload("res://scripts/people/beast.gd").new()
		add_child(b)
		b.setup(ids[row])
		b.play(str(A.get("clip", "Idle")), 0.0)
		b.player.seek(float(A.get("t", "1.0")), true)
		await get_tree().process_frame
		var reach := float(A.get("reach", "0"))
		if reach <= 0.0:
			for m: MeshInstance3D in b.find_children("*", "MeshInstance3D", true, false): reach = maxf(reach, m.get_aabb().size.length())
			reach = clampf(reach * float(A.get("frame", ".55")), .3, 3.0)
		for c in turns.size():
			var a := deg_to_rad(float(turns[c][0]))
			var at := Vector3(0, reach * float(A.get("aim", ".25")), 0)
			cam.position = at + Vector3(-sin(a) * cos(turns[c][1]), sin(turns[c][1]), cos(a) * cos(turns[c][1])) * reach * float(A.get("far", "2.0"))
			cam.look_at(at)
			for f in 8: await get_tree().process_frame
			await RenderingServer.frame_post_draw
			var im := get_viewport().get_texture().get_image()
			im.convert(Image.FORMAT_RGB8)
			if sheet == null: sheet = Image.create(im.get_width() * turns.size(), im.get_height() * ids.size(), false, Image.FORMAT_RGB8)
			sheet.blit_rect(im, Rect2i(Vector2i.ZERO, im.get_size()), Vector2i(im.get_width() * c, im.get_height() * row))
		b.queue_free()
	sheet.save_png(A.get("out", "/tmp/stage.png"))
