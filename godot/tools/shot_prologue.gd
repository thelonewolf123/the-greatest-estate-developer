extends Node
## Stills of the Seoul room (the novel's prologue), one per camera shot.
const OUT := "/mnt/project-files/previews/estate-realistic/story/"
const SHOTS := [["room", {}], ["desk", {}], ["door", {}], ["window", {}], ["bed", {}],
	["phone", {"title": "Final chapter", "text": "Winter took the north early that year. The creditors took House Frontera a little earlier.\n\nThe baron and the baroness died in a rented room in the capital.\n\nOf their son, Lloyd, the chronicle records only that he was a disgrace, and that nobody came to his grave.\n\nTHE END"}],
	["phone", {"comments": [["suho_engineer", "Give me that estate and I'd fix it in a year. Roads, heating, drainage."], ["readerKim", "then go and do it, engineer"]]}]]

func _ready() -> void:
	get_window().size = Vector2i(1280, 720)
	var set := PrologueSet.new()
	add_child(set)
	await get_tree().process_frame
	Events.quest_started.emit({"id": "seoul"})
	for i in SHOTS.size():
		var line := {"speaker": "Narrator", "text": "", "bg": "seoul", "shot": SHOTS[i][0]}
		if not SHOTS[i][1].is_empty(): line["phone"] = SHOTS[i][1]
		Events.dialogue_line_shown.emit(line)
		for f in 260: await get_tree().process_frame
		var img := get_viewport().get_texture().get_image()
		img.save_png(OUT + "prologue-%d-%s.png" % [i + 1, SHOTS[i][0]])
		print("saved ", i)
	get_tree().quit()
