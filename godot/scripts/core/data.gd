extends Node
## Read-only game content from res://data/story/story.json (built from
## story-src/story.mjs). Quests are flattened across chapters in order.

var raw: Dictionary = {}
var quests: Array = []          ## each quest Dictionary gets "chapter" (index) and "index"
var chapters: Array = []
var places: Dictionary = {}     ## from data/world/meta.json


static func world_dir() -> String:
	if OS.has_feature("editor") and OS.get_environment("GODOT_VALLEY_FIXTURE") == "1":
		return "res://.godot/valley/"
	return "res://data/world/"


func _ready() -> void:
	raw = JSON.parse_string(FileAccess.get_file_as_string("res://data/story/story.json"))
	var meta: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(world_dir() + "meta.json"))
	places = meta.places
	# The original simulation regression scenarios use the old valley quest IDs.
	if OS.has_feature("editor") and OS.get_environment("GODOT_VALLEY_FIXTURE") == "1":
		raw.merge(JSON.parse_string(FileAccess.get_file_as_string("res://tools/fixtures/valley.json")), true)
	_index_chapters()


func select_campaign(mode: String) -> void:
	if OS.has_feature("editor") and OS.get_environment("GODOT_VALLEY_FIXTURE") == "1": return
	var file := "novel" if mode == "novel" else "story"
	raw = JSON.parse_string(FileAccess.get_file_as_string("res://data/story/%s.json" % file))
	_index_chapters()


func _index_chapters() -> void:
	quests.clear()
	chapters = raw.chapters
	for ci in chapters.size():
		for q in chapters[ci].quests:
			q["chapter"] = ci
			q["index"] = quests.size()
			quests.append(q)


func enemy(kind: String) -> Dictionary: return raw.enemies.get(kind, {})
func collectible(kind: String) -> Dictionary: return raw.collectibles.get(kind, {})
func npc(id: String) -> Dictionary: return raw.npcs.get(id, {})
func building(id: String) -> Dictionary: return raw.buildings.get(id, {})
func skill(id: String) -> Dictionary: return raw.skills.get(id, {})
## The game's title (story.json "title").
func title() -> String: return str(raw.get("title", "The Greatest Estate Developer"))
func speaker_color(name: String) -> Color: return Color(raw.speakers.get(name, "#ffd58a"))
func quest_index(id: String) -> int:
	for q in quests:
		if q.id == id: return q.index
	return -1


## Lines with their if/unless flags resolved, converted to the dialogue
## format {speaker, text, color, choices?, bg?, sys?, fx?, mood?}.
func resolve_lines(lines: Array) -> Array:
	var out := []
	for l in lines:
		if l.has("if") and not Game.flag("choice_" + l["if"]) and not Game.flag(l["if"]): continue
		if l.has("unless") and (Game.flag("choice_" + l["unless"]) or Game.flag(l["unless"])): continue
		var d := {"speaker": l.s, "text": l.t, "color": raw.speakers.get(l.s, "#ffd58a")}
		if l.t == "{sales}": d.text = EstateLife.summary(Sim.world.flags.estate)
		if l.has("choices"): d["choices"] = l.choices
		if l.has("cut"): d.cut = l.cut
		if l.has("bg"): d["bg"] = l.bg
		for k in ["shot", "phone", "kind", "on", "bgfx", "sfx", "sfxc", "mark", "card", "inset", "act", "join", "off", "do"]:
			if l.has(k): d[k] = l[k]
		for key in ["sys", "fx", "mood"]:
			if l.has(key): d[key] = l[key]
		out.append(d)
	return out
