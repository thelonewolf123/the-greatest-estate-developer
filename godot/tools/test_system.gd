extends Node
# System windows: every kind builds and shows, the advance press closes them one
# by one until the queue drains, the status window survives missing powers, and
# a dialogue line with "sys" opens a window that takes the press before the line.
var fails := 0
var shown: Array = []
func f(n: int) -> void:
	for i in n: await get_tree().process_frame
func wait(s: float) -> void:
	await get_tree().create_timer(s, true, false, true).timeout
func check(name: String, ok: bool, detail := "") -> void:
	print("T %s %s %s" % ["PASS" if ok else "FAIL", name, detail])
	if not ok: fails += 1
func press() -> void:
	var e := InputEventAction.new()
	e.action = "advance"
	e.pressed = true
	Input.parse_input_event(e)
	await f(2)
	var r := InputEventAction.new()
	r.action = "advance"
	r.pressed = false
	Input.parse_input_event(r)
	await f(1)
## Press advance until the queue is empty (auto windows close by themselves).
func drain(w: SystemWindow, limit := 40.0) -> bool:
	var t := 0.0
	while w.pending() > 0 and t < limit:
		await wait(0.2)
		t += 0.2
		if w.is_showing() and w.blocks_advance():
			await press()
	return w.pending() == 0
func _ready() -> void:
	var G = get_tree().root.get_node("Game")
	var E = get_tree().root.get_node("Events")
	var w := SystemWindow.new()
	add_child(w)
	w.window_shown.connect(func(k): shown.append(k))
	await f(3)
	# Status without powers must not crash.
	var saved = G.state.get("powers")
	G.state.erase("powers")
	E.system_window.emit({"kind": "status"})
	await wait(0.6)
	check("status without powers shows", shown.has("status"))
	check("status blocks advance", w.blocks_advance())
	check("drained after status", await drain(w))
	G.state.powers = saved if saved is Dictionary else Powers.initial()
	G.state.powers.ranks.survey = 2
	G.state.powers.ranks.core = 3
	G.state.powers.approval.Javier = 6
	shown.clear()
	var specs := [
		{"kind": "quest", "title": "Quest", "body": "Pay off the debt.", "reward": "100 RP", "penalty": "Death", "time": "30 days"},
		{"kind": "notice", "title": "Notice", "body": "The System has been activated."},
		{"kind": "reward", "title": "Quest Reward", "rows": [["Relationship Points", "+81 RP"], ["Approval · Javier", "+1"]]},
		{"kind": "penalty", "title": "Quest Failed", "body": "A penalty will be applied."},
		{"kind": "skill", "title": "Surveying", "body": "Rank 1 acquired."},
		{"kind": "shop", "title": "Skill Shop", "rows": [["Surveying", "10 RP"], ["Random Summon", "10 RP"]], "pick": "Random Summon"},
		{"kind": "summon", "title": "Random Summon", "result": "Ppodong", "grade": "Rare", "body": "A hamster."},
		{"kind": "status"},
		{"kind": "notice", "title": "Auto", "body": "Closes by itself.", "auto": 0.6},
	]
	for s in specs:
		E.system_window.emit(s)
	await f(2)
	check("queued every window", w.pending() == specs.size(), str(w.pending()))
	check("drains on advance", await drain(w, 90.0), str(w.pending()))
	for k in ["quest", "notice", "reward", "penalty", "skill", "shop", "summon", "status"]:
		check("showed " + k, shown.has(k))
	# Powers announce through reward windows.
	shown.clear()
	Powers.earn(5, "Test")
	await f(2)
	check("earn opens an auto reward", shown.has("reward") and not w.blocks_advance())
	await wait(3.6)
	check("auto window closed itself", w.pending() == 0, str(w.pending()))
	# Data passes sys / fx / mood through.
	var lines: Array = Data.resolve_lines([{"s": "System", "t": "Quest issued.", "sys": {"kind": "notice", "title": "T", "body": "B"}, "fx": "system", "mood": "calm"}])
	check("resolve_lines keeps sys fx mood", lines[0].has("sys") and lines[0].fx == "system" and lines[0].mood == "calm")
	# Dialogue integration: the press closes the window, not the line.
	var d := DialogueUI.new()
	add_child(d)
	await f(2)
	shown.clear()
	lines.append({"speaker": "Lloyd", "text": "What?", "color": "#ffcd86"})
	E.dialogue_requested.emit(lines, null)
	await f(3)
	check("sys line opens a window", shown.has("notice") and w.is_showing())
	await wait(0.8)
	await press()
	await wait(0.5)
	check("press closed the window", not w.is_showing(), str(w.pending()))
	check("dialogue line kept", d.is_open() and int(d.get("_index")) == 0, str(d.get("_index")))
	await press()
	await wait(0.1)
	check("dialogue advances after", d.is_open() and int(d.get("_index")) == 1, str(d.get("_index")))
	print("T done, failures: ", fails)
	get_tree().quit(1 if fails else 0)
