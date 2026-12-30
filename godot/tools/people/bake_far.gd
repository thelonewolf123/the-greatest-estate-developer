extends Node
## Walks each far-off person (asset-src/people/far.py) through their motions and writes down where every
## point of them is, frame by frame: assets/people/later/far_<body>.res, a mesh with its positions in two pictures.
##   godot --headless --path godot res://tools/people/bake_far.tscn -- [body ...]
## Row by row: which clip, how many frames (1 for somebody who just stands). Kept in step with far_crowd.gd.
const LOW := Vector3(-1.1, -.12, -1.1)
const SPAN := Vector3(2.2, 2.32, 2.2)


func _ready() -> void:
	var src := ProjectSettings.globalize_path("res://asset-src/people/build/far/")
	var only := OS.get_cmdline_user_args()
	for f in DirAccess.get_files_at(src):
		var body := f.trim_suffix(".glb")
		if only.size() and not body in only: continue
		var doc := GLTFDocument.new()
		var st := GLTFState.new()
		if doc.append_from_file(src + f, st) != OK: continue
		var scene := doc.generate_scene(st)
		add_child(scene)
		var mi: Node3D = scene.find_children("Far*", "", true, false).filter(func(n): return n is MeshInstance3D or n is ImporterMeshInstance3D)[0]
		var mesh: ArrayMesh = mi.mesh.get_mesh() if mi is ImporterMeshInstance3D else mi.mesh
		var skin: Skin = mi.skin
		var arr := mesh.surface_get_arrays(0)
		var pts: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
		var nor: PackedVector3Array = arr[Mesh.ARRAY_NORMAL]
		var bones: PackedInt32Array = arr[Mesh.ARRAY_BONES]
		var weigh: PackedFloat32Array = arr[Mesh.ARRAY_WEIGHTS]
		var per := bones.size() / pts.size()
		# The poses come from the real person, so far and near move alike.
		var kind := "man"
		for k: String in People.KINDS:
			if body in People.KINDS[k][1]: kind = k
		var who := People.passerby(3, kind, {"body": body, "height": float(People.parts()["body_" + body].height)})
		var m := CreatureModel.new()
		add_child(m)
		m.setup(who, 0.0)
		m.figure.gaze.process_mode = Node.PROCESS_MODE_DISABLED
		var sk: Skeleton3D = m.figure.skeleton
		var pl: AnimationPlayer = m.figure.player
		pl.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
		var bind: Array[int] = []
		for i in skin.get_bind_count():
			var n := skin.get_bind_name(i)
			bind.append(sk.find_bone(n) if n != "" else skin.get_bind_bone(i))
		var rows := 0
		for c: Array in FarCrowd.CLIPS: rows += int(c[1])
		var where := Image.create(pts.size(), rows, false, Image.FORMAT_RGBA8)
		var facing := Image.create(pts.size(), rows, false, Image.FORMAT_RGBA8)
		var row := 0
		for c: Array in FarCrowd.CLIPS:
			var clip: String = m.figure.own(str(c[0]))
			pl.stop()
			pl.play(clip, 0.0)
			for k in int(c[1]):
				pl.seek((k + (0.0 if int(c[1]) > 1 else 1.0)) * (pl.current_animation_length / int(c[1]) if int(c[1]) > 1 else 1.0), true)
				var pose: Array[Transform3D] = []
				for i in bind.size(): pose.append(sk.get_bone_global_pose(bind[i]) * skin.get_bind_pose(i))
				for v in pts.size():
					var p := Vector3.ZERO
					var q := Vector3.ZERO
					for j in per:
						var w := weigh[v * per + j]
						if w <= 0.0: continue
						var t := pose[bones[v * per + j]]
						p += t * pts[v] * w
						q += t.basis * nor[v] * w
					p = (p - LOW) / SPAN
					q = q.normalized() * .5 + Vector3.ONE * .5
					where.set_pixel(v, row, Color(p.x, p.y, p.z))
					facing.set_pixel(v, row, Color(q.x, q.y, q.z))
				row += 1
		var out := []
		out.resize(Mesh.ARRAY_MAX)
		var at := PackedVector2Array()
		for v in pts.size(): at.append(Vector2((v + .5) / pts.size(), 0))
		out[Mesh.ARRAY_VERTEX] = pts
		out[Mesh.ARRAY_NORMAL] = nor
		out[Mesh.ARRAY_COLOR] = arr[Mesh.ARRAY_COLOR]
		out[Mesh.ARRAY_TEX_UV] = at
		out[Mesh.ARRAY_INDEX] = arr[Mesh.ARRAY_INDEX]
		var made := ArrayMesh.new()
		made.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, out, [], {}, 0)
		made.custom_aabb = AABB(LOW, SPAN)
		made.set_meta("where", ImageTexture.create_from_image(where))
		made.set_meta("facing", ImageTexture.create_from_image(facing))
		made.set_meta("height", m.figure.entry.height)
		var to := "res://assets/people/later/far_%s.res" % body
		ResourceSaver.save(made, to, ResourceSaver.FLAG_COMPRESS)
		print("baked %s: %d points, %d rows, %d KB" % [body, pts.size(), rows, FileAccess.get_file_as_bytes(to).size() / 1024])
		scene.free()
		m.free()
	get_tree().quit()
