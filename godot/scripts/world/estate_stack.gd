class_name EstateStack
extends Resource
## A pile of same-sized compressed pictures, saved squeezed. Texture2DArray can't be
## saved from a headless Godot, so the array is put together when the game loads.
@export var pictures: Array[Image] = []

func build() -> Texture2DArray:
	var tex := Texture2DArray.new()
	var list: Array[Image] = pictures
	if list.size() and OS.has_feature("web") and not _reads(list[0].get_format()):
		for im in list: im.decompress()          # a phone without desktop compression
	if tex.create_from_images(list) != OK: return null
	return tex

static func _reads(format: int) -> bool:
	return RenderingServer.has_os_feature("bptc" if format in [Image.FORMAT_BPTC_RGBA] else "s3tc")
