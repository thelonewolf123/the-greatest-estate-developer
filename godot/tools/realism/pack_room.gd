extends SceneTree
## Turns the .half room written by asset-src/realism/seoul.py into a Godot mesh. Its light is
## finished: CUSTOM0 is the lamp and the corridor (rgb) and the monitor (a), CUSTOM1 the phone,
## the roughness and the window.
##   godot --headless --path godot -s res://tools/realism/pack_room.gd -- <file.half> <res://…res>
func _init() -> void:
	var args := OS.get_cmdline_user_args()
	var data := FileAccess.get_file_as_bytes(args[0])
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
	a[Mesh.ARRAY_CUSTOM1] = data.slice(at, at + v * 8); at += v * 8
	a[Mesh.ARRAY_INDEX] = data.slice(at, at + int(head.index) * 4).to_int32_array()
	var flags := (Mesh.ARRAY_CUSTOM_RGBA_HALF << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT) | (Mesh.ARRAY_CUSTOM_RGBA_HALF << Mesh.ARRAY_FORMAT_CUSTOM1_SHIFT) | Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a, [], {}, flags)
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(args[1].get_base_dir()))
	ResourceSaver.save(mesh, args[1], ResourceSaver.FLAG_COMPRESS)
	print("%d tris  %d verts  %d KB" % [int(head.index) / 3, v, FileAccess.get_file_as_bytes(args[1]).size() / 1024])
	quit()
