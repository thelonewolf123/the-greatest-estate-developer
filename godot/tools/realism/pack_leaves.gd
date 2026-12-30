extends SceneTree
## Packs a hand-made mip chain (name_0.png, name_1.png, ...) into one compressed Image.
##   godot --headless --path godot -s res://tools/realism/pack_leaves.gd -- <dir>/leaves res://assets/textures/plants/leaves.res
func _init() -> void:
	var args := OS.get_cmdline_user_args()
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(args[1].get_base_dir()))
	if args[0].ends_with(".png"):            # a small plain picture, kept as it is
		var plain := Image.load_from_file(args[0])
		plain.generate_mipmaps()
		ResourceSaver.save(plain, args[1], ResourceSaver.FLAG_COMPRESS)
		print(args[1], " ", FileAccess.get_file_as_bytes(args[1]).size() / 1024, " KB")
		quit()
		return
	var data := PackedByteArray()
	var first := Vector2i.ZERO
	var fmt := 0
	var i := 0
	while FileAccess.file_exists("%s_%d.png" % [args[0], i]):
		var im := Image.load_from_file("%s_%d.png" % [args[0], i])
		im.convert(Image.FORMAT_RGBA8)
		if i == 0: first = im.get_size()
		im.compress(Image.COMPRESS_BPTC, Image.COMPRESS_SOURCE_SRGB)
		data.append_array(im.get_data())
		fmt = im.get_format()
		i += 1
	# Godot wants the chain all the way down to one pixel.
	var probe := Image.create_empty(first.x, first.y, true, fmt)
	var want := probe.get_data().size()
	while data.size() < want: data.append_array(data.slice(data.size() - mini(16, want - data.size())))
	data.resize(want)
	var out := Image.create_from_data(first.x, first.y, true, fmt, data)
	ResourceSaver.save(out, args[1], ResourceSaver.FLAG_COMPRESS)
	print(args[1], " ", first, " mips made ", i, " ", FileAccess.get_file_as_bytes(args[1]).size() / 1024, " KB")
	quit()
