extends SceneTree
## Packs finished meshes smaller without changing what anyone sees: corners stand in the order they are drawn in,
## positions, normals and texture places lose the bits below a few millimetres, every other LOD step goes,
## and the file is compressed in one piece instead of in 4 KB blocks (Godot reads either).
##   godot --headless --path godot -s res://tools/realism/squeeze.gd -- <folder> [name,name]
## A mesh that has been through it once can go through again: nothing more is lost.
const BLOCK := 1 << 20
const LEVEL := 19
## A LOD step is kept when it has at most this share of the one before it.
const LEAP := .4
## Steps for the direction a corner faces (of 65535: about a degree).
const TURN := 256

func _init() -> void:
	var args := OS.get_cmdline_user_args()
	if int(ProjectSettings.get_setting("compression/formats/zstd/compression_level")) < LEVEL:
		again(args)
		quit()
		return
	var before := 0
	var after := 0
	var names := args[1].split(",") if args.size() > 1 else PackedStringArray(Array(DirAccess.get_files_at(args[0])).filter(func(f: String) -> bool: return f.ends_with(".res")).map(func(f: String) -> String: return f.trim_suffix(".res")))
	for id in names:
		var path := "%s/%s.res" % [args[0], id]
		var was := FileAccess.get_file_as_bytes(path).size()
		var mesh: ArrayMesh = ResourceLoader.load(path, "", ResourceLoader.CACHE_MODE_IGNORE)
		if mesh == null or mesh.get_blend_shape_count() > 0: print(id, "  left alone"); continue
		var out := ArrayMesh.new()
		var table: Array = mesh.get("_surfaces")
		for i in table.size():
			if table[i].format & Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES and not table[i].format & Mesh.ARRAY_FORMAT_BONES and table[i].has("index_data"): table[i] = tidy(table[i], .0003 if args[0].contains("plants") else .004)
		out.set("_surfaces", table)
		out.resource_name = mesh.resource_name
		for k in mesh.get_meta_list(): out.set_meta(k, mesh.get_meta(k))
		var now := store(out, path)
		if ResourceLoader.load(path, "", ResourceLoader.CACHE_MODE_IGNORE) == null: printerr(id, " cannot be read back")
		before += was
		after += now
		print("%s  %d > %d" % [id, was, now])
	print("total %d > %d KB" % [before / 1024, after / 1024])
	quit()

## How hard zstd works is read once, when Godot starts: so start once more with a setting of our own.
static func again(args: PackedStringArray) -> void:
	var file := FileAccess.open("res://override.cfg", FileAccess.WRITE)
	file.store_string("[compression]\nformats/zstd/compression_level=%d\n" % LEVEL)
	file.close()
	var said := []
	OS.execute(OS.get_executable_path(), PackedStringArray(["--headless", "--path", ProjectSettings.globalize_path("res://"), "-s", "res://tools/realism/squeeze.gd", "--"]) + args, said, true)
	DirAccess.remove_absolute(ProjectSettings.globalize_path("res://override.cfg"))
	print("\n".join(said))

## cloth: how far a picture may shift, in its own measure: metres for the estate's skins, but plants are cut from one sheet.
static func tidy(s: Dictionary, cloth: float) -> Dictionary:
	var n: int = s.vertex_count
	var wide := n > 65536
	var index: PackedByteArray = s.index_data
	var order := PackedInt32Array()
	var place := PackedInt32Array()
	place.resize(n)
	place.fill(-1)
	for i in numbers(index, wide):
		if place[i] < 0:
			place[i] = order.size()
			order.append(i)
	for i in n:
		if place[i] < 0:
			place[i] = order.size()
			order.append(i)
	s.index_data = renumber(index, place, wide)
	var lods: Array = s.get("lods", [])
	var kept := []
	var last := numbers(index, wide).size()
	for l in range(0, lods.size(), 2):
		var size := numbers(lods[l + 1], wide).size()
		if size > last * LEAP and l < lods.size() - 2: continue
		kept.append_array([lods[l], renumber(lods[l + 1], place, wide)])
		last = size
	if kept.size(): s.lods = kept
	var box: Vector3 = s.aabb.size
	var v: PackedByteArray = s.vertex_data
	var a: PackedByteArray = s.attribute_data
	var w := v.duplicate()
	var b := a.duplicate()
	var row := a.size() / n
	var fine := clampf(maxf(box.x, maxf(box.y, box.z)) / 1500, .0004, .0016)          # a letter on a table is 2 mm off it
	var steps := [step(box.x, fine), step(box.y, fine), step(box.z, fine)]
	var spread: Vector4 = s.get("uv_scale", Vector4.ZERO)
	var woven := 4 if s.format & Mesh.ARRAY_FORMAT_COLOR else 0
	var weave := [step(spread.x * 2, cloth), step(spread.y * 2, cloth)]
	var halves: bool = s.format & Mesh.ARRAY_FORMAT_CUSTOM0 and (s.format >> Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT) & Mesh.ARRAY_FORMAT_CUSTOM_MASK == Mesh.ARRAY_CUSTOM_RGBA_HALF
	for to in n:
		var i := order[to]
		for k in 3: w.encode_u16(to * 8 + k * 2, near(v.decode_u16(i * 8 + k * 2), steps[k]))
		w.encode_u16(to * 8 + 6, near(v.decode_u16(i * 8 + 6), TURN))
		for k in 2: w.encode_u16(n * 8 + to * 4 + k * 2, near(v.decode_u16(n * 8 + i * 4 + k * 2), TURN))
		for k in row: b[to * row + k] = a[i * row + k]
		if halves:                                         # measured light in half numbers: steps of 1.5 % are plenty
			for k in range(woven + (4 if s.format & Mesh.ARRAY_FORMAT_TEX_UV else 0), row, 2): b.encode_u16(to * row + k, (b.decode_u16(to * row + k) + 8) & 0xFFF0)
		if spread != Vector4.ZERO:
			for k in 2: b.encode_u16(to * row + woven + k * 2, near(a.decode_u16(i * row + woven + k * 2), weave[k]))
	s.vertex_data = w
	s.attribute_data = b
	return s

## The biggest power of two of the 65535 steps across something this size that is still no more than `fine`.
static func step(size: float, fine: float) -> int:
	var out := 1
	while out < 1024 and size * out * 2 / 65535 <= fine: out *= 2
	return out

static func near(x: int, by: int) -> int:
	return clampi(roundi(x / float(by)) * by, 0, 65535)

static func numbers(data: PackedByteArray, wide: bool) -> PackedInt32Array:
	if wide: return data.to_int32_array()
	var out := PackedInt32Array()
	out.resize(data.size() / 2)
	for i in out.size(): out[i] = data.decode_u16(i * 2)
	return out

static func renumber(data: PackedByteArray, place: PackedInt32Array, wide: bool) -> PackedByteArray:
	var out := data.duplicate()
	var old := numbers(data, wide)
	for i in old.size():
		if wide: out.encode_u32(i * 4, place[old[i]])
		else: out.encode_u16(i * 2, place[old[i]])
	return out

## Godot's own compressed file ("RSCC": kind, block size, length, the blocks' sizes, the blocks), in blocks of a megabyte.
static func store(what: Resource, path: String) -> int:
	ResourceSaver.save(what, path, ResourceSaver.FLAG_COMPRESS)
	var small := FileAccess.get_file_as_bytes(path)
	var block := small.decode_u32(8)
	var length := small.decode_u32(12)
	var count := length / block + 1
	var at := 16 + count * 4
	var data := PackedByteArray()
	for i in count:
		var size := small.decode_u32(16 + i * 4)
		var part := mini(block, length - i * block)
		if part > 0: data.append_array(small.slice(at, at + size).decompress(part, FileAccess.COMPRESSION_ZSTD))
		at += size
	var blocks: Array[PackedByteArray] = []
	for i in length / BLOCK + 1: blocks.append(data.slice(i * BLOCK, mini((i + 1) * BLOCK, length)).compress(FileAccess.COMPRESSION_ZSTD))
	var file := FileAccess.open(path, FileAccess.WRITE)
	file.store_buffer("RSCC".to_ascii_buffer())
	for x: int in [FileAccess.COMPRESSION_ZSTD, BLOCK, length]: file.store_32(x)
	for x in blocks: file.store_32(x.size())
	for x in blocks: file.store_buffer(x)
	file.store_buffer("RSCC".to_ascii_buffer())
	return int(file.get_position())
