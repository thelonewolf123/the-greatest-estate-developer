extends Node
## Imported facial shapes are independent of the shared locomotion rig.
var face: MeshInstance3D
var speaker: String
var blink_index: int
var reaction_index: int
var time_to_blink: float
var sleeping := false
var reaction := 0.0

func bind(mesh: MeshInstance3D, name_in_story: String) -> void:
	face = mesh
	speaker = name_in_story
	blink_index = face.find_blend_shape_by_name("Blink")
	reaction_index = face.find_blend_shape_by_name("Reaction")
	if blink_index < 0 or reaction_index < 0:
		push_error("Missing facial shapes on " + speaker)
		set_process(false)
		return
	time_to_blink = 2.7 if speaker == "Lloyd" else 3.8
	Events.dialogue_line_shown.connect(_on_line)
	Events.dialogue_finished.connect(_on_finished)
	Events.subtitles_finished.connect(_on_finished.bind(null))

func _on_line(line: Dictionary) -> void:
	var who := str(line.get("speaker", ""))
	reaction = 0.0
	if who == speaker or who == speaker + " (thought)":
		var words := str(line.get("text", ""))
		if speaker == "Lloyd":
			for cue in ["money", "discount", "good-looking", "five hundred", "very well", "travel", "garbage"]:
				if words.to_lower().contains(cue):
					reaction = 1.0
					break
		elif words.contains("?"):
			reaction = 1.0

func _on_finished(_source: Node) -> void:
	reaction = 0.0

func _process(delta: float) -> void:
	if not face.is_visible_in_tree():
		return
	time_to_blink -= delta
	if time_to_blink < 0.0:
		time_to_blink = 4.1 if speaker == "Lloyd" else 5.3
	var blink := clampf(1.0 - absf(time_to_blink - 0.085) / 0.085, 0.0, 1.0)
	face.set_blend_shape_value(blink_index, 1.0 if sleeping else blink)
	var value := face.get_blend_shape_value(reaction_index)
	face.set_blend_shape_value(reaction_index, move_toward(value, reaction, delta * 4.0))
