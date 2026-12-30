extends SceneTree
## Turns .half rooms (asset-src/realism/seoul.py, roomlight.py) into Godot meshes. Their light is
## finished and in colour: see assets/shaders/seoul.gdshader and room.gdshader for what CUSTOM0
## and CUSTOM1 hold.
##   godot --headless --path godot -s res://tools/realism/pack_room.gd -- <file.half> <res://…res>
##   godot --headless --path godot -s res://tools/realism/pack_room.gd -- <folder> <res://folder> [name,name]
func _init() -> void:
	var args := OS.get_cmdline_user_args()
	if args[0].ends_with(".half"): _pack(args[0], args[1])
	else:
		var only: PackedStringArray = args[2].split(",") if args.size() > 2 else PackedStringArray()
		for file in DirAccess.get_files_at(args[0]):
			if file.ends_with(".half") and (only.is_empty() or only.has(file.trim_suffix(".half"))): _pack(args[0] + "/" + file, args[1] + "/" + file.trim_suffix(".half") + ".res")
	quit()

func _pack(from: String, to: String) -> void:
	var data := FileAccess.get_file_as_bytes(from)
	var n := data.decode_u32(0)
	var head: Dictionary = JSON.parse_string(data.slice(4, 4 + n).get_string_from_utf8())
	var at := 4 + n
	var v := int(head.verts)
	var a := []
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX] = data.slice(at, at + v * 12).to_vector3_array(); at += v * 12
	a[Mesh.ARRAY_NORMAL] = data.slice(at, at + v * 12).to_vector3_array(); at += v * 12
	a[Mesh.ARRAY_TEX_UV] = data.slice(at, at + v * 8).to_vector2_array(); at += v * 8
	var colors := PackedColorArray()
	colors.resize(v)
	for i in v: colors[i] = Color8(data[at + i * 4], data[at + i * 4 + 1], data[at + i * 4 + 2], data[at + i * 4 + 3])
	a[Mesh.ARRAY_COLOR] = colors; at += v * 4
	a[Mesh.ARRAY_CUSTOM0] = data.slice(at, at + v * 8); at += v * 8
	var flags := (Mesh.ARRAY_CUSTOM_RGBA_HALF << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT) | Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES
	if head.get("custom1", true):
		a[Mesh.ARRAY_CUSTOM1] = data.slice(at, at + v * 8); at += v * 8
		flags |= Mesh.ARRAY_CUSTOM_RGBA_HALF << Mesh.ARRAY_FORMAT_CUSTOM1_SHIFT
	a[Mesh.ARRAY_INDEX] = data.slice(at, at + int(head.index) * 4).to_int32_array()
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a, [], {}, flags)
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(to.get_base_dir()))
	for k in head.get("meta", {}): mesh.set_meta(k, head.meta[k])
	ResourceSaver.save(mesh, to, ResourceSaver.FLAG_COMPRESS)
	print("%s  %d tris  %d verts  %d KB" % [to.get_file(), int(head.index) / 3, v, FileAccess.get_file_as_bytes(to).size() / 1024])
