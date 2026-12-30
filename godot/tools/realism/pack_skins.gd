extends SceneTree
## Packs the pictures made by asset-src/realism/skins.py into four compressed stacks.
##   godot --headless --path godot -s res://tools/realism/pack_skins.gd -- <dir with NN_name_c.png and NN_name_r.png>
## _c is colour, _r is bump x, bump y, roughness, hollows. NN is the skin number of estate_kit.SKINS.
func _init() -> void:
	var from: String = OS.get_cmdline_user_args()[0]
	var out := "res://assets/textures/estate/"
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(out))
	var files := {}
	for f in DirAccess.get_files_at(from):
		if f.ends_with("_c.png"): files[int(f.get_slice("_", 0))] = f.trim_suffix("_c.png")
	for part in [["skins", "_c", 0, 1024, Image.COMPRESS_S3TC], ["reliefs", "_r", 0, 512, Image.COMPRESS_BPTC], ["skins_small", "_c", 32, 512, Image.COMPRESS_S3TC], ["reliefs_small", "_r", 32, 256, Image.COMPRESS_BPTC]]:
		var layers: Array[Image] = []
		var last: int = part[2]
		for k in files:
			if k >= part[2] and k < part[2] + 28: last = maxi(last, k)
		for k in range(part[2], last + 1):
			var im: Image
			if files.has(k): im = Image.load_from_file(from + "/" + files[k] + part[1] + ".png")
			else:
				im = Image.create(4, 4, false, Image.FORMAT_RGBA8)
				im.fill(Color(.5, .5, .5) if part[1] == "_c" else Color(.5, .5, .85, 1))
			im.convert(Image.FORMAT_RGB8 if part[1] == "_c" else Image.FORMAT_RGBA8)
			im.resize(part[3], part[3], Image.INTERPOLATE_LANCZOS)
			im.generate_mipmaps()
			im.compress(part[4], Image.COMPRESS_SOURCE_SRGB if part[1] == "_c" else Image.COMPRESS_SOURCE_GENERIC)
			layers.append(im)
		var tex: Resource = load("res://scripts/world/estate_stack.gd").new()
		tex.pictures = layers
		var path: String = out + part[0] + ".res"
		ResourceSaver.save(tex, path, ResourceSaver.FLAG_COMPRESS)
		print("%s  %d layers  %s  %d KB" % [part[0], layers.size(), layers[0].get_format(), FileAccess.get_file_as_bytes(path).size() / 1024])
	quit()
