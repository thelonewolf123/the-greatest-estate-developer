extends SceneTree
## Turns the .raw meshes written by asset-src/realism into compressed Godot meshes.
##   godot --headless --path godot -s res://tools/realism/pack_meshes.gd -- <raw dir> <res:// folder> [name,name]
## Afterwards tools/realism/squeeze.gd makes the files about 40 percent smaller.
func _init() -> void:
	var args := OS.get_cmdline_user_args()
	var from: String = args[0]
	var to: String = args[1]
	var only: PackedStringArray = args[2].split(",") if args.size() > 2 else PackedStringArray()
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(to))
	var total := 0
	for file in DirAccess.get_files_at(from):
		if not file.ends_with(".raw"): continue
		var id := file.trim_suffix(".raw")
		if only.size() and not only.has(id): continue
		var data := FileAccess.get_file_as_bytes(from + "/" + file)
		var n := data.decode_u32(0)
		var head: Dictionary = JSON.parse_string(data.slice(4, 4 + n).get_string_from_utf8())
		var at := 4 + n
		var v := int(head.verts)
		var arrays := []
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX] = data.slice(at, at + v * 12).to_vector3_array(); at += v * 12
		arrays[Mesh.ARRAY_NORMAL] = data.slice(at, at + v * 12).to_vector3_array(); at += v * 12
		arrays[Mesh.ARRAY_TEX_UV] = data.slice(at, at + v * 8).to_vector2_array(); at += v * 8
		var colors := PackedColorArray()
		colors.resize(v)
		for i in v: colors[i] = Color8(data[at + i * 4], data[at + i * 4 + 1], data[at + i * 4 + 2], data[at + i * 4 + 3])
		arrays[Mesh.ARRAY_COLOR] = colors; at += v * 4
		arrays[Mesh.ARRAY_CUSTOM0] = data.slice(at, at + v * 4); at += v * 4
		arrays[Mesh.ARRAY_INDEX] = data.slice(at, at + int(head.index) * 4).to_int32_array()
		var im := ImporterMesh.new()
		var flags := (Mesh.ARRAY_CUSTOM_RGBA8_UNORM << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT) | Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES
		im.add_surface(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {}, null, id, flags)
		if head.lod: im.generate_lods(25, 60, [])
		var mesh := im.get_mesh()
		mesh.resource_name = id
		for k in head.meta: mesh.set_meta(k, head.meta[k])
		var path := "%s/%s.res" % [to, id]
		ResourceSaver.save(mesh, path, ResourceSaver.FLAG_COMPRESS)
		var size := FileAccess.get_file_as_bytes(path).size()
		total += size
		print("%s  %d tris  %d verts  %d KB  lods %d" % [id, int(head.index) / 3, v, size / 1024, im.get_surface_lod_count(0)])
	print("total %d KB" % (total / 1024))
	quit()
