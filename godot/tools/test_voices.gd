extends Node3D

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	Game.use_test_save_root("test_voices")
	Audio._load_manifest()
	var scene := []
	var lines := []
	for quest in Data.quests:
		lines.append_array(quest.intro)
		lines.append_array(quest.outro)
	lines.append(Data.raw.npcs.javier.line)
	for line in lines:
		var stream := Audio.voice_stream(line.s, line.t)
		if stream == null or stream.get_length() < 0.25:
			push_error("Missing recording for " + line.t)
			get_tree().quit(1)
			return
		if line.get("cut", {}).get("id") == "flattery":
			scene.append(line)
	print("Verified recordings for ", lines.size(), " cues")
	if DisplayServer.get_name() != "headless":
		var sub := Subtitles.new()
		add_child(sub)
		Events.subtitles_requested.emit(Data.resolve_lines(scene))
		for line in scene:
			assert(sub._line.text == line.t and Audio.voice_playing())
			assert(sub._hold >= Audio.voice_length() and get_tree().paused)
			await Audio._voice_player.finished
			while sub.is_busy() and sub._line.text == line.t:
				await get_tree().process_frame
		assert(not get_tree().paused and not sub.is_busy())
		print("Finished ", scene.size(), " voiced shots")
		Audio.set_process(false)
		for child in Audio.get_children():
			if child is AudioStreamPlayer or child is AudioStreamPlayer3D:
				child.stop()
				child.stream = null
		await get_tree().create_timer(.25).timeout
	get_tree().quit()
