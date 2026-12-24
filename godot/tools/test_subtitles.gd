extends Node
# Narration keeps up with a fast player: a backlog is shown briskly, and lines
# left waiting too long are dropped (keeping the newest) instead of playing a
# minute late ("It attacked." after the fight was over; 2026-12-12 playtest).
var fails := 0
func check(ok: bool, what: String) -> void:
	print(("PASS " if ok else "FAIL ") + what)
	if not ok: fails += 1
func line(t: String) -> Dictionary:
	return {"speaker": "Narrator", "text": t}

func _ready() -> void:
	var sub := Subtitles.new()
	add_child(sub)
	sub.set_process(false)   # driven by hand below
	# One line on its own: full reading time.
	Events.subtitles_requested.emit([line("A quiet line that reads in its own time.")])
	var shown := []
	var t := 0.0
	while sub.is_busy() and t < 30.0:
		sub._process(0.1); t += 0.1
	check(t >= Subtitles.MIN_TIME, "a lone line stays up to be read (%.1f s)" % t)
	# A backlog of sixteen: each is hurried along.
	var batch := []
	for i in 16: batch.append(line("Backlog line number %d, about this long to read." % i))
	Events.subtitles_requested.emit(batch)
	var first_hold: float = sub._hold
	check(sub._hurried and first_hold < Subtitles.MIN_TIME + Subtitles.PER_CHAR * 45.0, "a backlog shortens each line (%.2f s)" % first_hold)
	t = 0.0
	var seen := {}
	while sub.is_busy() and t < 120.0:
		seen[str(sub.current().get("text", ""))] = true
		sub._process(0.1); t += 0.1
	check(t <= Subtitles.STALE_AFTER + 10.0, "the backlog clears in %.1f s" % t)
	check(seen.has("Backlog line number 15, about this long to read."), "the newest line is always shown")
	check(seen.size() < 16, "lines left waiting too long are dropped (%d of 16 shown)" % seen.size())
	for item in batch: item.story = true
	Events.subtitles_requested.emit(batch)
	for i in 1200:
		if not sub.is_busy(): break
		if not sub.current().text in shown: shown.append(sub.current().text)
		sub._process(.1)
	check(shown.size()==16 and shown[15]==batch[15].text,"Campaign dialogue keeps the setup and punchline")
	check(Game.state.banter.is_empty(),"Completed lines leave the save queue")
	print("TEST %s (%d fails)" % ["PASSED" if fails == 0 else "FAILED", fails])
	get_tree().quit(1 if fails > 0 else 0)
