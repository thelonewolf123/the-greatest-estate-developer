extends Node3D
## Lloyd's arms on the shovel, through his own eyes and close up on each fist, at a few moments:
##   xvfb-run -a godot --path godot --rendering-driver opengl3 res://tools/people/grip.tscn --resolution 640x400 -- out=/tmp/grip.png phases=0,.28,.46,.7 [speed=0] [fov=60] [sword=1] [steel=1]
var A := {}

class Bare extends World:
	func _ready() -> void:
		Game.world = self
		_build_lighting()


func _ready() -> void:
	for a in OS.get_cmdline_user_args(): A[a.get_slice("=", 0)] = a.get_slice("=", 1) if "=" in a else "1"
	Game.use_test_save_root("grip")
	Game.state.time = float(A.get("hour", "10"))
	add_child(Bare.new())
	var dn := DayNight.new()
	dn.paused = true
	add_child(dn)
	dn.debug_set(Game.state.time, 0.0)
	dn.set_process(false)
	var ground := MeshInstance3D.new()
	var pm := PlaneMesh.new()
	pm.size = Vector2(60, 60)
	ground.mesh = pm
	var fm := ShaderMaterial.new()
	fm.shader = load("res://assets/people/plain.gdshader")
	fm.set_shader_parameter("tint", Color("6f6650"))
	ground.material_override = fm
	add_child(ground)
	var eye := Camera3D.new()
	add_child(eye)
	eye.near = .05
	eye.fov = float(A.get("fov", "60"))
	eye.position.y = 1.66
	eye.rotation.x = float(A.get("pitch", "-.12"))
	var close := Camera3D.new()
	add_child(close)
	close.near = .01
	close.fov = float(A.get("zoom", "32"))
	People.cast()
	if A.has("show"):
		await _show(str(A.show), close)
		return
	var sh: Node3D = preload("res://scripts/player/shovel.gd").new()
	eye.add_child(sh)
	sh.build()
	sh.carry("SteelShovel" if A.has("steel") else "Shovel")
	sh._fit(eye)
	if A.has("sword"): sh._arm_with(true)
	if A.has("block"): sh.guard_ = 1.0
	if A.has("cock"): sh.cock = deg_to_rad(float(A.cock))
	if A.has("up"): sh._up = float(A.up)
	if A.has("clasp"):
		var v: Array = Array((A.clasp as String).split_floats(","))
		Hands.CLASP = {"at": Vector3(0, v[0], v[1]), "tilt": v[2], "fingers": [v.slice(3, 7), v.slice(7, 11), v.slice(11, 15), v.slice(15, 19)], "thumb": v.slice(19, 24)}
	for k: String in A:                    # rest=x,y,z,dx,dy,dz[,left] and so on, to try a pose
		if sh.KEYS.has(k):
			var v := (A[k] as String).split_floats(",")
			sh.KEYS[k][0] = Vector3(v[0], v[1], v[2])
			sh.KEYS[k][1] = Vector3(v[3], v[4], v[5])
			if v.size() > 6: sh.KEYS[k][2] = v[6]
			if v.size() > 9: sh.KEYS[k][3] = Vector3(v[7], v[8], v[9])
			if v.size() > 12: sh.KEYS[k][4] = Vector3(v[10], v[11], v[12])
	if A.has("rod"):                      # a plain bar of that radius in place of the tool, to judge the fit
		var rod := MeshInstance3D.new()
		var c := CylinderMesh.new()
		c.top_radius = float(A.rod)
		c.bottom_radius = float(A.rod)
		c.height = 1.1
		rod.mesh = c
		rod.position.y = .4
		sh.wrist.add_child(rod)
		sh._prop.visible = false
	var phases := str(A.get("phases", "0,.28,.46,.7")).split(",")
	var sheet: Image
	for r in phases.size():
		for f in 8:
			sh.pose_raw(float(phases[r]), float(A.get("speed", "0")), .016)
			await get_tree().process_frame
		for side: String in ["R", "L"]:
			var rig: Skeleton3D = sh.rig
			var hand := rig.global_transform * rig.get_bone_global_pose(rig.find_bone("hand_" + side))
			var fore := rig.global_transform * rig.get_bone_global_pose(rig.find_bone("forearm_" + side))
			var want: Vector3 = (sh.wrist as Node3D).global_transform * Vector3(0, 0.0 if side == "R" else sh.KEYS.rest[2], 0)
			var got := hand * (Hands.CLASP.at as Vector3)
			var u := (sh.wrist as Node3D).global_basis.y.normalized()
			var off: Vector3 = (want - got) / sh.VIEW_SCALE
			var local: Vector3 = (hand.basis.orthonormalized().inverse() * (off)) * 1000.0
			var b := (fore.basis.orthonormalized().inverse() * hand.basis.orthonormalized()).get_euler() * 180.0 / PI
			var bend := rad_to_deg(fore.basis.y.angle_to(hand.basis.y))
			print("%s phase %s: the shaft is off by %s mm in the hand's frame; wrist bent %.0f deg %s; size %.3f" % [side, phases[r], local.snappedf(.1), bend, b.snappedf(1), sh._size])
		for c in 5:
			if c == 0: eye.current = true
			else:
				close.current = true
				var side := "R" if c < 3 else "L"
				var rig: Skeleton3D = sh.rig
				var hand := rig.global_transform * rig.get_bone_global_pose(rig.find_bone("hand_" + side))
				var at := hand * (Hands.CLASP.at as Vector3)
				var b := hand.basis.orthonormalized()
				# once from the back of the hand, once from the thumb's side and below
				var from: Vector3 = [b.z * .5 + b.y * .8 + b.x * (-.35 if side == "R" else .35), b.y * .35 - b.z * .85 + b.x * (-.35 if side == "R" else .35)][(c - 1) % 2]
				close.look_at_from_position(at + from.normalized() * .36, at, b.y)
			await get_tree().process_frame
			await RenderingServer.frame_post_draw
			var im := get_viewport().get_texture().get_image()
			im.convert(Image.FORMAT_RGB8)
			if sheet == null: sheet = Image.create(im.get_width() * 5, im.get_height() * phases.size(), false, Image.FORMAT_RGB8)
			sheet.blit_rect(im, Rect2i(Vector2i.ZERO, im.get_size()), Vector2i(im.get_width() * c, im.get_height() * r))
	sheet.save_png(A.get("out", "/tmp/grip.png"))
	get_tree().quit()


## One tool on its own from several sides: show=Shovel or show=SteelShovel
func _show(what: String, cam: Camera3D) -> void:
	var mi := Hands.thing(what)
	add_child(mi)
	mi.position = Vector3(0, 1.0, 0)
	mi.rotation.y = float(A.get("turn", "0"))
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	if A.has("relief"): (mi.material_override as ShaderMaterial).set_shader_parameter("relief", float(A.relief))
	if A.has("lod"): mi.lod_bias = float(A.lod)
	cam.current = true
	for l: DirectionalLight3D in get_tree().root.find_children("*", "DirectionalLight3D", true, false):
		print("phase light ", l.name, " ", l.shadow_enabled, " ", l.global_basis.z.snappedf(.01), " ", l.light_energy)
		if A.has("noshadow"): l.shadow_enabled = false
	var sheet: Image
	var views := [[Vector3(.5, .7, 2.9), .58, 28], [Vector3(-.4, .7, -2.9), .58, 28], [Vector3(.25, 1.35, .62), 1.10, 34], [Vector3(-.28, 1.3, -.62), 1.10, 34], [Vector3(.75, 1.05, .35), 1.05, 34], [Vector3(.22, .1, .5), .02, 34], [Vector3(-.2, 1.05, .42), .92, 24], [Vector3(.3, 1.45, .5), 1.22, 22]]
	for i in views.size():
		cam.fov = views[i][2]
		cam.look_at_from_position(mi.position + mi.basis * (views[i][0] as Vector3), mi.position + Vector3(0, views[i][1], 0))
		for f in 3: await get_tree().process_frame
		await RenderingServer.frame_post_draw
		var im := get_viewport().get_texture().get_image()
		im.convert(Image.FORMAT_RGB8)
		if sheet == null: sheet = Image.create(im.get_width() * 4, im.get_height() * 2, false, Image.FORMAT_RGB8)
		sheet.blit_rect(im, Rect2i(Vector2i.ZERO, im.get_size()), Vector2i(im.get_width() * (i % 4), im.get_height() * (i / 4)))
	sheet.save_png(A.get("out", "/tmp/grip.png"))
	get_tree().quit()
