extends Node
## The Seoul room, the system's windows and the story panels in windows of several shapes.
##   xvfb-run -a -s "-screen 0 3840x2160x24" godot --path godot --fixed-fps 30 --rendering-driver opengl3 res://tools/people/shapes.tscn -- <outdir> [room,phone,status,quest,summon]
const WINDOWS := [[1920, 950], [1024, 768], [2560, 720], [960, 950], [390, 844], [844, 390]]
const PHONE := {"title": "Final chapter", "text": "Winter took the north early that year. The creditors took House Frontera a little earlier.\n\nThe baron and the baroness died in a rented room in the capital.\n\nTHE END"}
var out := "/tmp"


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	var args := OS.get_cmdline_user_args()
	out = args[0]
	var which := args[1].split(",") if args.size() > 1 else PackedStringArray(["room", "phone", "status", "quest"])
	Game.use_test_save_root("shapes")
	Game.mode = "novel"
	var room := PrologueSet.new()
	var talk := DialogueUI.new()
	var system := SystemWindow.new()
	for n: Node in ([room, talk, system] if "room" in which or "phone" in which else [talk, system]): add_child(n)
	await get_tree().process_frame
	Events.quest_started.emit({"id": "seoul"})
	for name_: String in which:
		var line := {"speaker": "Kim Suho", "text": "A knight, a dragon and a barony that can't pay its bills. Why is it always the barony I worry about?", "bg": "seoul", "shot": "desk" if name_ != "phone" else "phone"}
		if name_ == "phone": line.phone = PHONE
		if name_ in ["room", "phone"]: Events.dialogue_requested.emit([line], self)
		else:
			if talk.is_open(): talk.close() if talk.has_method("close") else null
			if name_ == "status": system.show_status()
			else: system.show_window({"kind": name_, "title": "A debt of 5,000 gold", "body": "House Frontera owes more than it owns. Find out who holds the notes, what they were lent for, and when each falls due.", "rows": [["Reward", "+120 RP"], ["Time", "30 days"]]})
		for size: Array in WINDOWS:
			get_window().size = Vector2i(size[0], size[1])
			for i in 3: await get_tree().process_frame
			Lens.fit_ui(get_window(), 1.0)
			for i in 100: await get_tree().process_frame
			get_viewport().get_texture().get_image().save_png("%s/%s_%dx%d.png" % [out, name_, size[0], size[1]])
		print("SHAPE ", name_)
		system.close()
		for i in 60: await get_tree().process_frame
	get_tree().quit()
