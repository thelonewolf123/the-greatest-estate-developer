class_name ExtraPacks
extends Node
## The web build ships in two parts so no file passes GitHub's 100 MB limit
## and the title screen comes up sooner: index.pck holds the game, and the
## packs listed here (spoken lines so far) download in the background once
## the title is up. A pack that is slow or fails to arrive leaves the game
## playable: voiced lines just play as text until it lands. Desktop runs and
## the editor already have everything in res://, so nothing is fetched.

## Pack files next to index.html, each exported by its own preset
## (export_presets.cfg; tools/export_web.sh builds them all), fetched in this
## order. later.pck holds everything under an assets/*/later/ folder: people,
## creatures and props that only later chapters need. Code that uses such a
## file checks ExtraPacks.has(path) and, until it is there, waits for
## pack_loaded (or uses a stand-in if the pack gives up).
const PACKS := ["later.pck", "voices.pck"]

signal pack_loaded(pack: String)
signal pack_failed(pack: String)
const RETRIES := 3
const TIMEOUT := 180.0

## Base address of the packs; "" means next to the page. A test can point
## it at a local server with --packs=http://127.0.0.1:8000/.
var base := ""
var loaded: Dictionary = {}
var failed: Dictionary = {}


func _ready() -> void:
	add_to_group("extra_packs")
	for arg in OS.get_cmdline_user_args() + OS.get_cmdline_args():
		if arg.begins_with("--packs="):
			base = arg.trim_prefix("--packs=")
	if base == "" and not OS.has_feature("web"):
		return  # everything is already in res://
	_fetch(PACKS[0], 0)


func _next(pack: String) -> void:
	var i := PACKS.find(pack)
	if i >= 0 and i + 1 < PACKS.size():
		_fetch(PACKS[i + 1], 0)


func ready_pack(pack: String) -> bool:
	return loaded.has(pack)


## The running ExtraPacks node (added by main), or null.
static func instance() -> ExtraPacks:
	var tree := Engine.get_main_loop() as SceneTree
	return tree.get_first_node_in_group("extra_packs") as ExtraPacks if tree else null


## True once a file can be loaded: always in the editor and desktop builds,
## after its pack arrives on the web.
static func has(path: String) -> bool:
	return ResourceLoader.exists(path)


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
		pack_loaded.emit(pack)
		_next(pack)
		return
	if code == 404:
		attempt = RETRIES  # not part of this build: move on at once
	if attempt + 1 < RETRIES:
		push_warning("ExtraPacks: %s failed (result %d, HTTP %d); retrying" % [pack, result, code])
		await get_tree().create_timer(4.0 * (attempt + 1)).timeout
		_fetch(pack, attempt + 1)
	else:
		failed[pack] = true
		push_warning("ExtraPacks: giving up on %s; the game goes on without it" % pack)
		pack_failed.emit(pack)
		_next(pack)
