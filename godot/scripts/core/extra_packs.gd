class_name ExtraPacks
extends Node
## The web build ships in two parts so no file passes GitHub's 100 MB limit
## and the title screen comes up sooner: index.pck holds the game, and the
## packs listed here (spoken lines so far) download in the background once
## the title is up. A pack that is slow or fails to arrive leaves the game
## playable: voiced lines just play as text until it lands. Desktop runs and
## the editor already have everything in res://, so nothing is fetched.

## Pack files next to index.html, each exported by its own preset
## (export_presets.cfg; tools/export_web.sh builds them all).
const PACKS := ["voices.pck"]
const RETRIES := 3
const TIMEOUT := 180.0

## Base address of the packs; "" means next to the page. A test can point
## it at a local server with --packs=http://127.0.0.1:8000/.
var base := ""
var loaded: Dictionary = {}
var failed: Dictionary = {}


func _ready() -> void:
	for arg in OS.get_cmdline_user_args() + OS.get_cmdline_args():
		if arg.begins_with("--packs="):
			base = arg.trim_prefix("--packs=")
	if base == "" and not OS.has_feature("web"):
		return  # everything is already in res://
	for pack in PACKS:
		_fetch(pack, 0)


func ready_pack(pack: String) -> bool:
	return loaded.has(pack)


func _fetch(pack: String, attempt: int) -> void:
	var http := HTTPRequest.new()
	http.timeout = TIMEOUT
	http.use_threads = not OS.has_feature("web")
	http.download_file = "user://" + pack
	add_child(http)
	http.request_completed.connect(_on_done.bind(pack, attempt, http))
	var url := base + pack
	if http.request(url) != OK:
		_on_done(HTTPRequest.RESULT_CANT_CONNECT, 0, [], PackedByteArray(), pack, attempt, http)


func _on_done(result: int, code: int, _headers, _body, pack: String, attempt: int, http: HTTPRequest) -> void:
	http.queue_free()
	if result == HTTPRequest.RESULT_SUCCESS and code == 200 and ProjectSettings.load_resource_pack("user://" + pack, false):
		loaded[pack] = true
		print("ExtraPacks: loaded ", pack)
		return
	if attempt + 1 < RETRIES:
		push_warning("ExtraPacks: %s failed (result %d, HTTP %d); retrying" % [pack, result, code])
		await get_tree().create_timer(4.0 * (attempt + 1)).timeout
		_fetch(pack, attempt + 1)
	else:
		failed[pack] = true
		push_warning("ExtraPacks: giving up on %s; the game goes on without it" % pack)
