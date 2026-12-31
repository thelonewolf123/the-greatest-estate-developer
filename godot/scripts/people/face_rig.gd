class_name FaceRig
extends Node
## Expressions, blinking and talking. Follows the dialogue: a line's `mood`
## (calm, grin, shock, deadpan, angry, tired, smug, sad) shows on the speaker's face.

const MOODS := {
	"calm": {},
	"worried": {"BrowSad": .55, "Frown": .15, "BrowUp": .15},
	"warm": {"Smile": .30, "Squint": .14, "BrowUp": .10, "Press": .14},
	"kind": {"Smile": .24, "BrowSad": .20, "Squint": .10, "Press": .12},
	"jolly": {"Smile": .48, "Squint": .22, "BrowUp": .18},
	"earnest": {"BrowUp": .26, "Smile": .10, "Wide": .10},
	"weary": {"Blink": .15, "BrowSad": .32, "Frown": .12},
	"stern": {"BrowDown": .34, "Press": .28, "Squint": .10},
	"proud": {"BrowUp": .16, "Blink": .13, "Press": .18, "Frown": .10},
	"sly": {"Smirk": .42, "Squint": .24, "BrowOne": .28},
	"brute": {"BrowDown": .42, "Frown": .30, "Squint": .12},
	"grin": {"Smile": .85, "Squint": .25, "Teeth": .22, "BrowUp": .15},
	"shock": {"Wide": 1.0, "BrowUp": 1.0, "Open": .55},
	"deadpan": {"Blink": .24, "Press": .35, "BrowDown": .12},
	"angry": {"BrowDown": 1.0, "Squint": .35, "Teeth": .32, "Frown": .25},
	"tired": {"Blink": .34, "BrowSad": .45, "Frown": .18},
	"smug": {"Smirk": .9, "BrowOne": .7, "Blink": .16, "Smile": .12},
	"sad": {"BrowSad": 1.0, "Frown": .55, "Blink": .16},
	"asleep": {"Blink": 1.0},
	# the comic's own faces (docs/manhwa-direction.md)
	"scream": {"Wide": 1.0, "BrowUp": 1.0, "Open": 1.0, "BrowSad": .4},
	"villain": {"Smile": .95, "Teeth": .9, "BrowDown": .95, "Squint": .30, "Open": .04},
	"blank": {"Wide": .55, "BrowUp": .45, "Press": .1},
	"shaded": {"BrowDown": .5, "Press": .4},
	"sparkle": {"Smile": .9, "Blink": .92, "BrowUp": .75, "Open": .12},
	"sulk": {"BrowDown": .45, "Frown": .75, "Round": .35, "Blink": .22},
	"panic": {"Wide": .95, "BrowSad": 1.0, "Teeth": .75, "Open": .35, "Frown": .35},
	"greedy": {"Smile": .95, "Wide": .55, "BrowUp": .45, "Teeth": .55, "Open": .2},
	"think": {"BrowDown": .3, "BrowOne": .5, "Press": .25},
}
## What the drawn eye and skin do on top: a pupil shrunk to a dot, white eyes, a face in shadow, a blush.
const DRAWN := {"scream": {"hollow": 1.0}, "shock": {"shock": .62}, "blank": {"shock": 1.0}, "panic": {"shock": .55}, "villain": {"shaded": .85, "shock": .45},
	"shaded": {"shaded": 1.0, "dim": 1.0}, "greedy": {"glad": .6}, "sparkle": {"glad": .7}, "angry": {"glad": .35}}
const EASE := 1.25
const DRAWN_ALL := ["hollow", "shock", "shaded", "dim", "glad"]

static var everyone: Array[FaceRig] = []

var figure: Figure
var beard: MeshInstance3D                 ## moves with the jaw and the corners of the mouth
var _rides := {}
var mesh: MeshInstance3D
var names: Array = []                     ## how the story calls this person
var mood := "calm": set = feel
var rest := "calm"                        ## the face between lines
var sleeping := false
var reaction := 0.0: set = _react         ## the old lead models' single smile, still used by the cut-in panels

var _index := {}
var _now := {}
var _want := {}
var _blink_in := 2.0
var _blink := 0.0
var _talk := 0.0                          ## seconds of speech left
var _clock := 0.0
var _syllable := 0.0
var _jaw := 0.0
var _jaw_to := 0.0
var _round := 0.0
var _round_to := 0.0


func _enter_tree() -> void: everyone.append(self)
func _exit_tree() -> void: everyone.erase(self)


func _ready() -> void:
	mesh = figure.part("Face")
	for i in mesh.get_blend_shape_count():
		var n := String(mesh.mesh.get_blend_shape_name(i))
		_index[n] = i
		_now[n] = 0.0
	beard = figure.part("Beard")
	if beard != null:
		for i in beard.get_blend_shape_count(): _rides[String(beard.mesh.get_blend_shape_name(i))] = i
	names = figure.entry.get("names", [figure.id.capitalize()])
	_blink_in = randf_range(.6, 4.0)
	Events.dialogue_line_shown.connect(_on_line)
	Events.dialogue_finished.connect(_on_end)
	Events.subtitles_finished.connect(_on_end.bind(null))
	rest = str(figure.entry.get("rest", rest))
	feel(rest)


func feel(what: String) -> void:
	mood = what
	_want = MOODS.get(what, {}).duplicate()
	# The drawn brow slants as it lies; only a face that means it should look cross.
	if not _want.has("BrowDown"): _want.BrowSad = minf(2.2, float(_want.get("BrowSad", 0.0)) + EASE)
	if figure == null or mesh == null: return
	var drawn: Dictionary = DRAWN.get(what, {})
	var eyes := figure.part("Eyes")
	for k: String in DRAWN_ALL:
		for m: MeshInstance3D in [mesh, eyes]:
			if m != null and (k in ["shaded", "glad"]) == (m == mesh): m.set_instance_shader_parameter(k, float(drawn.get(k, 0.0)))


func _react(v: float) -> void:
	reaction = v
	feel(("smug" if figure.id.begins_with("lloyd") else "deadpan") if v > .5 else rest)


## Moves the mouth for about as long as the words take to say.
func speak(words: String) -> void:
	_talk = clampf(words.length() * .062, .5, 9.0)


func _on_line(line: Dictionary) -> void:
	var who := str(line.get("speaker", ""))
	var thought := who.contains("(thought)")
	who = who.replace(" (thought)", "")
	var on := str(line.get("on", who))
	if line.has("mood") and on != who and on in names:
		_talk = 0.0
		feel(str(line.mood))
	elif who in names:
		feel(str(line.get("mood", rest)) if on == who else rest)
		if not thought: speak(str(line.get("text", "")))
		else: _talk = 0.0
	else:
		_talk = 0.0
		if not names.is_empty(): feel(rest)


func _on_end(_source: Node) -> void:
	_talk = 0.0
	feel(rest)


func _process(delta: float) -> void:
	if mesh == null or not mesh.is_visible_in_tree(): return
	_clock += delta
	# Blinks come in uneven gaps, sometimes two at once.
	_blink_in -= delta
	if _blink_in <= 0.0:
		_blink = 1.0
		_blink_in = .22 if randf() < .14 else randf_range(1.6, 5.6)
	_blink = maxf(0.0, _blink - delta / .19)
	var lid := 1.0 - absf(_blink * 2.0 - 1.0) if _blink > 0.0 else 0.0
	lid = clampf(lid * 1.5, 0.0, 1.0)
	# Speech: a new mouth shape for every syllable.
	if _talk > 0.0:
		_talk -= delta
		_syllable -= delta
		if _syllable <= 0.0:
			_syllable = randf_range(.085, .17)
			var closed := randf() < .22
			_jaw_to = 0.0 if closed else randf_range(.18, .72)
			_round_to = randf_range(.25, .8) if randf() < .3 and not closed else 0.0
	else:
		_jaw_to = 0.0
		_round_to = 0.0
	var quick := 1.0 - exp(-delta * 22.0)
	_jaw = lerpf(_jaw, _jaw_to, quick)
	_round = lerpf(_round, _round_to, quick)
	var slow := 1.0 - exp(-delta * 9.0)
	for n: String in _index:
		var goal: float = _want.get(n, 0.0)
		_now[n] = lerpf(_now[n], goal, slow)
		var v: float = _now[n]
		match n:
			"Blink": v = 1.0 if sleeping else maxf(v, lid)
			"Open": v = clampf(maxf(v * (0.4 if _talk > 0.0 and v < 1.0 else 1.0), 0.0) + _jaw, 0.0, 1.5)
			"Round": v = clampf(v + _round, 0.0, 1.0)
			"Wide", "Squint": v *= 1.0 - lid
			"Teeth": v *= 1.0 - .5 * _round
		if absf(mesh.get_blend_shape_value(_index[n]) - v) > .002:
			mesh.set_blend_shape_value(_index[n], v)
			if beard != null and _rides.has(n): beard.set_blend_shape_value(_rides[n], v)
