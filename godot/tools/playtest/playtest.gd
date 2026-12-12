extends Node
# Automated playtest: plays the whole story like a player would (real inputs:
# camera-relative WASD along nav paths, jumping when blocked, E to talk and
# devour, lock-on + attack in fights, reading dialogue at a human pace, the
# village building with fast-forward and rest), then tries the sandbox verbs
# (cut, plant, mark, journal, pause). Run under Movie Maker to record it.
#
# Everything odd is logged as a finding with the video time and a screenshot:
# engine errors/warnings, getting stuck, long walks, hard fights, deaths,
# stalls in building, slow frames. Output (report.json, transcript.txt,
# shots/) goes to the folder given as the first user arg.
#
#   godot --write-movie out/raw.ogv --fixed-fps 30 res://tools/playtest/playtest.tscn -- <out>

const FPS := 30.0
const SAMPLE_EVERY := 5.0
const SHOT_EVERY := 45.0
const QUEST_CAP := 420.0          ## video seconds on one quest before helping it along
const WALK_CAP := 150.0
const BUILD_DAYS_CAP := 10.0

class PlayLogger extends Logger:
	var entries: Array = []
	var m := Mutex.new()
	func _log_error(function: String, file: String, line: int, code: String, rationale: String,
			_editor_notify: bool, error_type: int, _script_backtraces: Array[ScriptBacktrace]) -> void:
		m.lock()
		entries.append({"frame": Engine.get_frames_drawn(), "type": ["error", "warning", "script", "shader"][clampi(error_type, 0, 3)],
			"where": "%s:%d %s" % [file, line, function], "msg": rationale if rationale != "" else code})
		m.unlock()
	func _log_message(message: String, error: bool) -> void:
		if not error:
			return
		m.lock()
		entries.append({"frame": Engine.get_frames_drawn(), "type": "stderr", "where": "", "msg": message.strip_edges()})
		m.unlock()

var out := "/tmp/playtest"
var G; var E; var main; var p
var logger := PlayLogger.new()
var findings: Array = []
var timeline: Array = []
var samples: Array = []
var transcript: PackedStringArray = []
var toasts: Array = []
var quests: Array = []           ## per quest stats
var deaths := 0
var dmg_taken := 0.0
var shot_n := 0
var _last_sample := 0.0
var _last_shot := 0.0
var _last_flush := 0.0
var _last_usec := 0
var _frame_ms: Array = []
var _cur: Dictionary = {}        ## stats of the quest in play
var _choice := "spare"


var _frames := 0
func vt() -> float:
	return float(_frames) / FPS   # process frames: one per video frame under Movie Maker


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	var args := OS.get_cmdline_user_args()
	if args.size() > 0:
		out = args[0]
	DirAccess.make_dir_recursive_absolute(out + "/shots")
	OS.add_logger(logger)
	G = get_tree().root.get_node("Game")
	E = get_tree().root.get_node("Events")
	G.use_test_save_root("playtest")
	main = load("res://scenes/main.tscn").instantiate()
	get_parent().add_child.call_deferred(main)
	E.dialogue_requested.connect(func(lines, _src):
		for l in lines:
			if l is Dictionary:
				transcript.append("[%s] %s: %s" % [_ts(), str(l.get("speaker", "")), str(l.get("text", ""))]))
	E.subtitles_requested.connect(func(lines):
		for l in lines:
			if l is Dictionary:
				transcript.append("[%s] (sub) %s: %s" % [_ts(), str(l.get("speaker", "")), str(l.get("text", ""))]))
	E.toast.connect(func(t): toasts.append([vt(), str(t)]); transcript.append("[%s] (toast) %s" % [_ts(), t]))
	E.villager_bark.connect(func(k, trig, text): transcript.append("[%s] (bark %s/%s) %s" % [_ts(), k, trig, text]))
	E.player_died.connect(func(): deaths += 1; _cur["deaths"] = int(_cur.get("deaths", 0)) + 1; finding("death", "Ethan died", true))
	E.player_damaged.connect(func(a): dmg_taken += a; _cur["damage"] = float(_cur.get("damage", 0.0)) + a)
	E.quest_completed.connect(func(q): transcript.append("[%s] === quest complete: %s" % [_ts(), q.get("title", "")]))
	E.objective_changed.connect(func(q): transcript.append("[%s] (objective) %s" % [_ts(), str(q.get("objective", ""))]))
	_run.call_deferred()


func _ts() -> String:
	var s := int(vt())
	return "%02d:%02d" % [s / 60, s % 60]


func _process(_d: float) -> void:
	_frames += 1
	var now := Time.get_ticks_usec()
	if _last_usec != 0:
		_frame_ms.append((now - _last_usec) / 1000.0)
	_last_usec = now
	if vt() - _last_sample >= SAMPLE_EVERY and main != null and is_instance_valid(main.player) and Sim.world != null:
		_last_sample = vt()
		_sample()
	if vt() - _last_flush >= 30.0:
		_last_flush = vt()
		var t := FileAccess.open(out + "/transcript.txt", FileAccess.WRITE)
		if t: t.store_string("\n".join(transcript)); t.close()
	if vt() - _last_shot >= SHOT_EVERY and main != null and Sim.world != null:
		_last_shot = vt()
		shot("periodic")


func _sample() -> void:
	var ms: Array = _frame_ms.duplicate()
	_frame_ms.clear()
	ms.sort()
	var avg := 0.0
	for v in ms: avg += v
	avg = avg / maxf(1.0, ms.size())
	var worst: float = ms[ms.size() - 1] if not ms.is_empty() else 0.0
	var pop := CitizenSystem.present(Sim.world).size()
	var food := 0
	var tot := Items.stockpile_totals(Sim.world)
	for k in tot:
		if Defs.item(str(k)).has("food") or str(k) in ["cooked_meal", "dried_meat", "berries", "grain", "bread"]:
			food += int(tot[k])
	var q: Dictionary = main.story.current()
	samples.append({"t": snappedf(vt(), 0.1), "quest": str(q.get("id", "end")), "pos": Items.arr(main.player.global_position),
		"hp": snappedf(float(G.state.hp), 0.1), "day": snappedf(float(Sim.world.clock.tick) / Sim.world.clock.ticks_per_day, 0.01),
		"hour": snappedf(Sim.world.clock.hour_f(), 0.1), "pop": pop, "food": food, "frame_ms_avg": snappedf(avg, 0.1),
		"frame_ms_worst": snappedf(worst, 0.1), "speed": main.time_control.speed(),
		"draw_calls": Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME),
		"objects": Performance.get_monitor(Performance.RENDER_TOTAL_OBJECTS_IN_FRAME),
		"mem_mb": snappedf(Performance.get_monitor(Performance.MEMORY_STATIC) / 1048576.0, 1.0)})
	if worst > 250.0:
		finding("hitch", "Frame took %.0f ms (avg %.1f ms) around here" % [worst, avg], false)


func shot(tag: String) -> String:
	var img := get_viewport().get_texture().get_image()
	if img == null:
		return ""
	img.resize(960, 540, Image.INTERPOLATE_BILINEAR)
	shot_n += 1
	var name := "%03d_%s_%s.png" % [shot_n, _ts().replace(":", "m"), tag.to_snake_case().left(30)]
	img.save_png(out + "/shots/" + name)
	return name


func finding(kind: String, text: String, with_shot := true) -> void:
	var q: Dictionary = main.story.current() if main != null and main.story != null else {}
	var f := {"t": snappedf(vt(), 0.1), "ts": _ts(), "quest": str(q.get("id", "")), "kind": kind, "text": text}
	if with_shot:
		f["shot"] = shot(kind)
	findings.append(f)
	print("FINDING [%s] %s %s: %s" % [_ts(), f.quest, kind, text])


# --- input helpers --------------------------------------------------------------------

func pf(n := 1) -> void:
	for i in n:
		await get_tree().physics_frame


func secs(s: float) -> void:
	await pf(maxi(1, int(s * 60.0)))


func tap(action: String, hold := 0.08) -> void:
	Input.action_press(action)
	await secs(hold)
	Input.action_release(action)
	await pf(2)


func _axis(pos_a: String, neg_a: String, v: float) -> void:
	if v > 0.05:
		Input.action_press(pos_a, clampf(v, 0.0, 1.0)); Input.action_release(neg_a)
	elif v < -0.05:
		Input.action_press(neg_a, clampf(-v, 0.0, 1.0)); Input.action_release(pos_a)
	else:
		Input.action_release(pos_a); Input.action_release(neg_a)


func steer(dir: Vector3) -> void:
	dir.y = 0.0
	if dir.length() < 0.01:
		release_move(); return
	dir = dir.normalized()
	var f: Vector3 = main.rig.forward_flat()
	var r: Vector3 = main.rig.right_flat()
	var fw := dir.dot(f); var rt := dir.dot(r)
	var m := maxf(absf(fw), absf(rt))
	_axis("move_forward", "move_back", fw / m)
	_axis("move_right", "move_left", rt / m)


func release_move() -> void:
	for a in ["move_forward", "move_back", "move_left", "move_right"]:
		Input.action_release(a)


func face(at: Vector3) -> void:
	var d: Vector3 = at - p.global_position
	if Vector2(d.x, d.z).length() > 0.05:
		p.body.rotation.y = atan2(-d.x, -d.z)


func flat(a: Vector3, b: Vector3) -> float:
	return Vector2(a.x - b.x, a.z - b.z).length()


func dlg_open() -> bool:
	return main.dialogue != null and main.dialogue.is_open()


# --- dialogue ---------------------------------------------------------------------------

func drive_dialogue() -> void:
	var guard := 0
	while dlg_open() and guard < 600:
		guard += 1
		release_move()
		var btns = main.dialogue.find_children("*", "Button", true, false).filter(func(b): return b.is_visible_in_tree())
		if btns.size() > 0:
			await secs(2.0)   # a player reads the options
			var pick = btns[0]
			for b in btns:
				if b.text.to_lower().begins_with(_choice): pick = b
			transcript.append("[%s] >> chose: %s (options: %s)" % [_ts(), pick.text, ", ".join(btns.map(func(b): return b.text))])
			pick.emit_signal("pressed")
			await pf(10)
			continue
		var text := _dialogue_text()
		await secs(clampf(1.2 + text.length() * 0.035, 1.5, 6.0))
		Input.action_press("advance"); await pf(2); Input.action_release("advance"); await pf(4)
	if guard >= 600:
		finding("dialogue", "Dialogue never closed after 600 advances")


func _dialogue_text() -> String:
	var best := ""
	for l in main.dialogue.find_children("*", "Label", true, false) + main.dialogue.find_children("*", "RichTextLabel", true, false):
		if l.is_visible_in_tree() and str(l.text).length() > best.length():
			best = str(l.text)
	return best


# --- walking ------------------------------------------------------------------------------

## Walk to a (possibly moving) target with real input; true on arrival.
func walk_to(target: Callable, arrive: float, why: String, cap := WALK_CAP) -> bool:
	var path := PackedVector3Array()
	var idx := 0
	var repath := 0.0
	var t := 0.0
	var check_t := 0.0
	var check_pos: Vector3 = p.global_position
	var still := 0
	var stuck_events := 0
	var start := vt()
	var dist0 := flat(p.global_position, target.call())
	while t < cap:
		if dlg_open():
			release_move(); await drive_dialogue(); continue
		if main.time_control.resting or bool(p.get("input_locked")):
			release_move(); await pf(10); t += 10.0 / 60.0; continue
		await defend()
		var goal: Vector3 = target.call()
		if goal == Vector3.INF:
			release_move(); return false
		var pos: Vector3 = p.global_position
		if flat(pos, goal) <= arrive:
			release_move()
			var took := vt() - start
			if took > 75.0:
				finding("long_walk", "Walking to %s took %.0f s (%.0f m away)" % [why, took, dist0], false)
			return true
		repath -= 1.0 / 60.0
		if repath <= 0.0:
			repath = 2.5
			path = main.nav.find_path(pos, goal) if main.nav != null else PackedVector3Array()
			idx = 0
		while idx < path.size() and flat(pos, path[idx]) < 1.6:
			idx += 1
		var wp: Vector3 = path[idx] if idx < path.size() else goal
		steer(wp - pos)
		check_t += 1.0 / 60.0
		if check_t >= 1.0:
			check_t = 0.0
			if flat(pos, check_pos) < 0.6:
				still += 1
				Input.action_press("jump"); await pf(6); Input.action_release("jump")
			else:
				still = 0
			check_pos = p.global_position
			if still >= 7:
				stuck_events += 1
				still = 0
				finding("stuck", "Stuck for 7 s walking to %s at %s (no progress, jumping didn't help)" % [why, str(Vector3i(pos))])
				var hop: Vector3 = pos + (wp - pos).normalized() * 4.0
				p.teleport(Vector3(hop.x, G.height_at(hop.x, hop.z) + 0.8, hop.z))
				repath = 0.0
				if stuck_events >= 3:
					p.teleport(Vector3(goal.x, G.height_at(goal.x, goal.z) + 0.8, goal.z) + Vector3(1.2, 0, 1.2))
					finding("stuck", "Gave up walking to %s; teleported" % why, false)
		await pf()
		t += 1.0 / 60.0
	release_move()
	finding("walk_timeout", "Could not reach %s in %.0f s; teleporting" % [why, cap])
	var g: Vector3 = target.call()
	if g != Vector3.INF:
		p.teleport(Vector3(g.x, G.height_at(g.x, g.z) + 0.8, g.z) + Vector3(1.5, 0, 1.5))
		await pf(10)
	return false


# --- fighting -------------------------------------------------------------------------------

func hostiles(radius: float, kind := "") -> Array:
	var out_e: Array = []
	for e in get_tree().get_nodes_in_group("enemies"):
		if not is_instance_valid(e) or e.hp <= 0.0 or not e.is_visible_in_tree():
			continue
		if kind != "" and e.kind != kind:
			continue
		if flat(e.global_position, p.global_position) <= radius:
			out_e.append(e)
	out_e.sort_custom(func(a, b): return flat(a.global_position, p.global_position) < flat(b.global_position, p.global_position))
	return out_e


var _defending := false
## Fight back when something is actually attacking Ethan.
func defend() -> void:
	if _defending:
		return
	var near := hostiles(7.0).filter(func(e): return str(e.state) in ["ALERT", "CHASE", "WINDUP", "ATTACK", "RECOVER", "CHARGE_WINDUP", "CHARGING", "SLAM"])
	if near.is_empty():
		return
	_defending = true
	await fight("", 7.0, 40.0)
	_defending = false


func fight(kind: String, radius: float, cap: float) -> int:
	var killed := 0
	var t := 0.0
	var hp0 := float(G.state.hp)
	var start := vt()
	var attack_cd := 0.0
	var skill_cd := 2.0
	var locked := false
	while t < cap:
		if dlg_open():
			release_move(); await drive_dialogue(); continue
		var es := hostiles(radius, kind)
		if es.is_empty():
			break
		var e = es[0]
		var d := flat(e.global_position, p.global_position)
		if d > 2.4:
			steer(e.global_position - p.global_position)
		else:
			release_move()
			face(e.global_position)
			if not locked:
				await tap("lock_on"); locked = true
		attack_cd -= 1.0 / 60.0
		skill_cd -= 1.0 / 60.0
		if attack_cd <= 0.0 and d < 3.5:
			attack_cd = 0.42
			Input.action_press("attack"); await pf(3); Input.action_release("attack")
		if skill_cd <= 0.0 and d < 6.0:
			skill_cd = 5.0
			Input.action_press("skill"); await pf(3); Input.action_release("skill")
		if not is_instance_valid(e) or e.hp <= 0.0:
			killed += 1
		await pf()
		t += 1.0 / 60.0
	release_move()
	if locked:
		await tap("lock_on")
	var lost := hp0 - float(G.state.hp)
	var took := vt() - start
	if t >= cap:
		finding("fight_timeout", "Fight (%s) not over after %.0f s; %d left" % [kind if kind != "" else "defence", cap, hostiles(radius, kind).size()])
	elif took > 4.0:
		timeline.append({"t": snappedf(vt(), 0.1), "event": "fight", "kind": kind if kind != "" else "defence", "secs": snappedf(took, 0.1), "hp_lost": snappedf(lost, 0.1)})
	return killed


# --- quest drivers ----------------------------------------------------------------------------

func _run() -> void:
	await pf(40)
	shot("title")
	await secs(1.5)
	main.menus._start(true)
	await pf(20)
	p = main.player
	var last := -1
	var since := 0.0
	var helped := {}
	for step in 20000:
		await drive_dialogue()
		var q: Dictionary = main.story.current()
		if q.is_empty():
			break
		if int(q.index) != last:
			_end_quest()
			last = int(q.index)
			since = vt()
			_cur = {"index": last, "id": str(q.id), "title": str(q.get("title", "")), "type": str(q.type),
				"start": snappedf(vt(), 0.1), "start_day": snappedf(float(Sim.world.clock.tick) / Sim.world.clock.ticks_per_day, 0.01),
				"deaths": 0, "damage": 0.0, "helped": false}
			print("Q %02d %-14s %s  [%s]" % [last, q.id, q.type, _ts()])
			await pf(30)
			_cur["shot"] = shot("quest_" + str(q.id))
		_watch_outro(q)
		if vt() - since > QUEST_CAP and not helped.has(last):
			helped[last] = true
			_cur["helped"] = true
			finding("quest_stall", "Quest '%s' (%s) not done after %.0f s of play; helping it along" % [q.get("title", ""), q.type, QUEST_CAP])
			await _help(q)
			continue
		await _play(q)
		await pf(5)
	_end_quest()
	transcript.append("[%s] === STORY COMPLETE" % _ts())
	shot("story_complete")
	await _sandbox()
	_write()
	get_tree().quit()


var _done_since := -1.0
var _outro_reported := {}
## A quest whose count is met but whose closing scene hasn't played: say why.
func _watch_outro(q: Dictionary) -> void:
	var done := int(G.state.get("quest_progress", 0)) >= int(q.get("count", 1)) and str(q.type) != "reach" and str(q.type) != "build"
	if not done or dlg_open():
		_done_since = -1.0
		return
	if _done_since < 0.0:
		_done_since = vt()
	if vt() - _done_since > 20.0 and not _outro_reported.has(q.id):
		_outro_reported[q.id] = true
		finding("outro_wait", "'%s' is done (%d/%d) but its closing scene has waited %.0f s: %s" % [q.get("title", ""), int(G.state.quest_progress), int(q.get("count", 1)), vt() - _done_since, story_diag()])


func story_diag() -> String:
	var st: Dictionary = main.story._staged
	var anchor = st.get("anchor", null)
	var parts: PackedStringArray = []
	parts.append("staged=%s" % (str(st.get("part", "")) if not st.is_empty() else "none"))
	parts.append("anchor=%s" % (anchor.name if anchor != null and is_instance_valid(anchor) else "none"))
	parts.append("calm=%s" % main.story._calm(anchor if anchor != null and is_instance_valid(anchor) else null))
	parts.append("subtitles_busy=%s" % main.story._subtitles_busy())
	parts.append("on_floor=%s" % p.is_on_floor())
	var sub = get_tree().get_first_node_in_group("subtitles")
	if sub != null:
		parts.append("subtitle_queue=%d current='%s' (%.1f/%.1fs) voice_playing=%s" % [sub._queue.size(), str(sub._line.get("text", "")).left(50), sub._time, sub._hold, Audio.voice_playing()])
	parts.append("queue=%d playing=%s ready=%s" % [main.story._queue.size(), main.story._playing, main.story._ready_id])
	var near: PackedStringArray = []
	for e in get_tree().get_nodes_in_group("enemies"):
		if is_instance_valid(e) and e.global_position.distance_to(p.global_position) < 30.0:
			near.append("%s:%s@%.0fm%s" % [e.kind, e.state, e.global_position.distance_to(p.global_position), " dormant" if e.dormant else ""])
	parts.append("enemies<30m=[%s]" % ", ".join(near))
	return "; ".join(parts)


func _end_quest() -> void:
	if _cur.is_empty():
		return
	_cur["end"] = snappedf(vt(), 0.1)
	_cur["secs"] = snappedf(vt() - float(_cur.start), 0.1)
	_cur["end_day"] = snappedf(float(Sim.world.clock.tick) / Sim.world.clock.ticks_per_day, 0.01)
	quests.append(_cur)
	_cur = {}


func _play(q: Dictionary) -> void:
	# A scene waiting beside someone: walk over to them.
	var anchor = main.story.staged_anchor()
	if anchor != null:
		await walk_to(func(): return anchor.global_position if is_instance_valid(anchor) else Vector3.INF, 2.6, "the waiting scene (%s)" % anchor.name)
		await pf(30)
		return
	match str(q.type):
		"reach":
			await walk_to(func(): return main.story.marker(), 3.0, "'%s'" % q.get("at", "the marker"))
			await pf(20)
		"talk":
			var npc = main.story._find_npc(str(q.target))
			if npc == null:
				await pf(30); return
			await walk_to(func(): return npc.global_position, 1.9, "%s to talk" % q.target)
			face(npc.global_position)
			await pf(4)
			await tap("interact")
			await pf(20)
		"devour":
			var target := str(q.target)
			var pick = main.story._nearest_devourable(target)
			if pick == null:
				await walk_to(func(): return main.story.marker(), 4.0, "where %s should be" % target, 40.0)
				await pf(30); return
			await walk_to(func(): return pick.global_position if is_instance_valid(pick) else Vector3.INF, 1.4, "a %s to devour" % target)
			if is_instance_valid(pick):
				face(pick.global_position)
				var its = pick.find_children("*", "Interactable", true, false)
				var hold: float = its[0].hold_time if its.size() > 0 else 0.0
				await tap("interact", hold + 0.2)
				await pf(40)
		"kill":
			var kind := str(q.target)
			if hostiles(60.0, kind).is_empty():
				await walk_to(func():
					var es := hostiles(500.0, kind)
					return es[0].global_position if not es.is_empty() else main.story.marker(), 10.0, "the %s fight" % kind)
			var es := hostiles(60.0, kind)
			if es.is_empty():
				await pf(60); return
			await walk_to(func(): return es[0].global_position if is_instance_valid(es[0]) else Vector3.INF, 6.0, "a %s" % kind, 60.0)
			await fight(kind, 40.0, 120.0)
		"build":
			await _build(str(q.target))
		_:
			await pf(30)


func _help(q: Dictionary) -> void:
	match str(q.type):
		"kill":
			for e in hostiles(2000.0, str(q.target)):
				e.take_hit(99999.0, "physical", e.global_position)
		"reach", "talk":
			var m: Vector3 = main.story.marker()
			if m != Vector3.INF:
				p.teleport(Vector3(m.x, G.height_at(m.x, m.z) + 0.8, m.z) + Vector3(1.5, 0, 1.5))
			if str(q.type) == "talk":
				var npc = main.story._find_npc(str(q.target))
				if npc != null and npc.get("_interactable") != null: npc._interactable.interact(p)
		"devour":
			var pick = main.story._nearest_devourable(str(q.target))
			if pick != null:
				var its = pick.find_children("*", "Interactable", true, false)
				if its.size() > 0: its[0].interact(p)
		"build":
			_top_up(Defs.design_id(str(q.target)))
			Sim.step(int(Sim.world.clock.ticks_per_day))
	await pf(60)


# --- building ---------------------------------------------------------------------------------

func _build(target: String) -> void:
	var design := Defs.design_id(target)
	var plot: Vector3 = G.design_position(design)
	await walk_to(func(): return plot, 7.0, "the %s plot" % design)
	var site := 0
	for sid in ConstructionSystem.sites_of(Sim.world, design):
		site = sid
	if site == 0:
		site = await _stake(design, plot)
		if site == 0:
			finding("stake_failed", "Could not stake %s anywhere near its plot" % design)
			_top_up(design)
			return
		shot("staked_" + design)
	var day0 := float(Sim.world.clock.tick) / Sim.world.clock.ticks_per_day
	var stage := -1
	var stage_day := day0
	var stage_log: Array = []
	var built := [false]   # lambdas capture locals by value: share an array
	var conn := func(id: String): if Defs.design_id(id) == design: built[0] = true
	E.building_built.connect(conn)
	while not built[0]:
		if dlg_open():
			await drive_dialogue()
		await defend()
		var day := float(Sim.world.clock.tick) / Sim.world.clock.ticks_per_day
		if not Sim.world.store("sites").has(site):
			break
		var s: Dictionary = Sim.world.store("sites")[site]
		if int(s.get("stage", 0)) != stage:
			if stage >= 0:
				stage_log.append({"stage": stage, "days": snappedf(day - stage_day, 0.01)})
			stage = int(s.get("stage", 0))
			stage_day = day
			transcript.append("[%s] (build) %s stage %d (%s) needs %s" % [_ts(), design, stage, s.get("state"), ConstructionSystem.site_needs(Sim.world, site)])
		if OS.get_cmdline_user_args().has("--stop-on-stall") and _cur.has("stall_%d" % stage):
			_write(); get_tree().quit(); return
		if day - stage_day > 3.0 and not _cur.has("stall_%d" % stage):
			_cur["stall_%d" % stage] = true
			finding("build_stall", "%s has sat at stage %d for 3 days; needs %s; stores %s; %s" % [design, stage, ConstructionSystem.site_needs(Sim.world, site), Items.stockpile_totals(Sim.world), build_diag(site)])
		if day - day0 > BUILD_DAYS_CAP:
			finding("build_timeout", "%s not finished after %.0f days; topping up materials" % [design, BUILD_DAYS_CAP])
			_top_up(design)
			day0 = day
		var hour: float = Sim.world.clock.hour_f()
		if (hour >= 20.0 or hour < 5.0) and main.time_control.rest_spot(p.global_position) != Vector3.INF:
			if main.time_control.rest_blocked() == "":
				main.time_control.start_rest()
				await pf(30)
				while main.time_control.resting:
					await pf(10)
				continue
		elif hour >= 20.0 or hour < 5.0:
			var bed: Vector3 = main.time_control.rest_spot(CitizenSystem.settlement_pos(Sim.world))
			if bed == Vector3.INF:
				bed = _any_rest_spot()
			if bed != Vector3.INF:
				await walk_to(func(): return bed, 3.0, "a fire to rest by", 40.0)
				continue
		if main.time_control.level < 3 and main.time_control.blocked_reason() == "":
			main.time_control.set_level(3)
		await pf(30)
	E.building_built.disconnect(conn)
	main.time_control.set_level(0)
	var total := float(Sim.world.clock.tick) / Sim.world.clock.ticks_per_day - float(_cur.get("start_day", day0))
	_cur["build_days"] = snappedf(total, 0.01)
	_cur["stages"] = stage_log
	timeline.append({"t": snappedf(vt(), 0.1), "event": "built", "design": design, "days": snappedf(total, 0.01), "stages": stage_log})
	shot("built_" + design)


func build_diag(site: int) -> String:
	var out_s: PackedStringArray = []
	for k in Sim.world.store("jobs"):
		var j: Dictionary = Sim.world.store("jobs")[k]
		if int(j.get("target", 0)) == site:
			out_s.append("job %s %s/%s tool=%s skill=%s claimant=%s stage=%s work=%s/%s" % [k, j.kind, j.status, j.get("tool", ""), j.get("skill", ""), j.get("claimant", 0), j.get("stage", ""), j.get("work", 0), j.get("work_needed", 0)])
	for k in Sim.world.store("items"):
		var it: Dictionary = Sim.world.store("items")[k]
		var tool: Dictionary = Defs.item(str(it.get("def", ""))).get("tool", {})
		if not tool.is_empty():
			out_s.append("tool %s %s loc=%s holder=%s reserved=%s" % [k, it.def, it.get("loc", ""), it.get("holder", it.get("container", "")), it.get("reserved", 0)])
	var stones: PackedStringArray = []
	for k in Sim.world.store("items"):
		var it: Dictionary = Sim.world.store("items")[k]
		if str(it.get("def", "")) == "stone" and str(it.get("loc", "")) != "container":
			stones.append("%s x%s @%s %.0fm res=%s fetch=%s" % [k, it.get("count", 1), it.get("loc"), flat(Items.vec(it.pos), CitizenSystem.settlement_pos(Sim.world)), it.get("reserved", 0), it.get("fetch", false)])
		elif str(it.get("def", "")) == "stone":
			stones.append("%s x%s in c%s res=%s" % [k, it.get("count", 1), it.get("container", 0), it.get("reserved", 0)])
	out_s.append("stone items: " + ", ".join(stones))
	var ocs: PackedStringArray = []
	for k in Sim.world.store("outcrops"):
		var o: Dictionary = Sim.world.store("outcrops")[k]
		ocs.append("%s %s marked=%s left=%s %.0fm" % [k, o.get("state", ""), o.get("marked", false), o.get("stone", o.get("left", "?")), flat(Items.vec(o.pos), CitizenSystem.settlement_pos(Sim.world))])
	out_s.append("outcrops: " + ", ".join(ocs))
	var jk := {}
	for k in Sim.world.store("jobs"):
		var j: Dictionary = Sim.world.store("jobs")[k]
		var key := "%s/%s" % [j.kind, j.status]
		jk[key] = int(jk.get(key, 0)) + 1
	out_s.append("jobs " + str(jk))
	out_s.append("forage " + str(Sim.world.store("forage").size()) if Sim.world.has_method("store") else "")
	var who: PackedStringArray = []
	for cid in CitizenSystem.present(Sim.world):
		var c: Dictionary = Sim.world.store("citizens")[cid]
		who.append("%s:%s(job %s)" % [c.get("name"), c.get("activity"), c.get("job", 0)])
	out_s.append("citizens " + ", ".join(who))
	out_s.append("site " + str(Sim.world.store("sites").get(site, {})))
	return " | ".join(out_s)


func _any_rest_spot() -> Vector3:
	for key in Sim.world.store("sites"):
		var s: Dictionary = Sim.world.store("sites")[key]
		if str(s.get("state", "")) != "complete": continue
		var prov: Dictionary = Defs.design(str(s.design)).get("provides", {})
		if bool(prov.get("hearth", false)) or int(prov.get("beds", 0)) > 0:
			return Items.vec(s.pos)
	return Vector3.INF


func _stake(design: String, at: Vector3) -> int:
	var cands: Array[Vector3] = [at]
	for r in [3.0, 6.0, 9.0, 12.0, 15.0, 18.0, 22.0, 26.0]:
		for i in 8:
			cands.append(at + Vector3(cos(TAU * i / 8.0) * r, 0, sin(TAU * i / 8.0) * r))
	var first_why := ""
	for spot in cands:
		var pos := Vector3(spot.x, G.height_at(spot.x, spot.z), spot.z)
		var cmd := SimCommand.new("stake_site", {"design": design, "pos": Items.arr(pos), "rot": 0.0}, -1)
		var why := Sim.validate(cmd)
		if why != "":
			if first_why == "": first_why = why
			continue
		if Sim.execute(cmd) == "":
			if spot != at:
				finding("stake_moved", "The %s plot was blocked (%s); staked %.0f m away" % [design, first_why, flat(spot, at)], false)
			var ids := ConstructionSystem.sites_of(Sim.world, design)
			return ids[ids.size() - 1]
	return 0


func _top_up(design: String) -> void:
	var stockpile := int((Sim.world.flags.get("settlement", {}) as Dictionary).get("stockpile", 0))
	if stockpile == 0:
		return
	for stage in Defs.design(design).get("stages", []):
		var mats: Dictionary = stage.get("materials", {})
		for d in mats:
			Sim.execute(SimCommand.new("spawn_in_container", {"container": stockpile, "def": str(d), "count": int(mats[d]) + 4}, 0))


# --- after the story: the sandbox -------------------------------------------------------------

func _sandbox() -> void:
	transcript.append("[%s] === SANDBOX" % _ts())
	var camp := CitizenSystem.settlement_pos(Sim.world)
	# Cut a forest tree by holding C.
	var cutter = p.get_node_or_null("Woodcutter")
	var tree := NatureSystem.nearest_cuttable(Sim.world, camp + Vector3(30, 0, 30), 60.0)
	if not tree.is_empty() and cutter != null:
		await walk_to(func(): return tree.pos, 1.0 + NatureSystem.trunk_radius(int(tree.prop)), "a tree to cut")
		await pf(20)
		if cutter._target.is_empty():
			finding("cut", "Standing at a tree but it isn't in reach to cut")
		else:
			shot("before_cut")
			Input.action_press("cut"); await secs(Woodcutter.CUT_TIME + 0.8); Input.action_release("cut")
			await pf(60)
			shot("after_cut")
			# Pick up a log and carry it.
			await tap("pickup"); await pf(20)
			shot("carry_log")
			await tap("drop"); await pf(20)
	# Plant a fastwood.
	for i in 12:
		if cutter != null and cutter._plant_why == "":
			break
		var spot := camp + Vector3(cos(i * 0.5) * 14.0, 0, sin(i * 0.5) * 14.0)
		await walk_to(func(): return spot, 1.5, "open ground to plant", 30.0)
		await pf(15)
	if cutter != null and cutter._plant_why == "":
		Input.action_press("plant"); await secs(Woodcutter.PLANT_TIME + 0.5); Input.action_release("plant")
		await pf(30)
		shot("planted")
	else:
		finding("plant", "Couldn't find plantable ground near camp: %s" % (cutter._plant_why if cutter else "no woodcutter"))
	# Talk to a villager, greet, then look at the menus.
	var npcs := get_tree().get_nodes_in_group("npcs")
	if not npcs.is_empty():
		var n = npcs[0]
		await walk_to(func(): return n.global_position, 1.9, "a villager")
		face(n.global_position)
		await tap("greet"); await secs(1.5); shot("greet")
		await tap("interact"); await pf(20); await drive_dialogue()
	# Fast-forward a day at 8x.
	main.time_control.set_level(3)
	await secs(8.0)
	shot("fast_forward")
	main.time_control.set_level(0)
	for ui in [["journal", "journal"], ["menu", "pause_menu"]]:
		await tap(ui[0]); await secs(1.2); shot(ui[1]); await tap(ui[0]); await secs(0.6)
		if get_tree().paused:
			await tap("menu"); await secs(0.5)


# --- output ------------------------------------------------------------------------------------

func _write() -> void:
	var report := {
		"video_seconds": snappedf(vt(), 0.1), "deaths": deaths, "damage_taken": snappedf(dmg_taken, 0.1),
		"complete": G.flag("game_complete"), "quests": quests, "findings": findings, "timeline": timeline,
		"samples": samples, "toasts": toasts, "engine_log": logger.entries,
		"final": {"day": snappedf(float(Sim.world.clock.tick) / Sim.world.clock.ticks_per_day, 0.01),
			"pop": CitizenSystem.present(Sim.world).size(), "built": G.state.get("built", []),
			"forms": G.state.get("forms", []), "skills": G.state.get("skills", {}),
			"stores": Items.stockpile_totals(Sim.world), "village": VillageSystem.plans(Sim.world)},
	}
	var f := FileAccess.open(out + "/report.json", FileAccess.WRITE)
	f.store_string(JSON.stringify(report, "  "))
	f.close()
	var t := FileAccess.open(out + "/transcript.txt", FileAccess.WRITE)
	t.store_string("\n".join(transcript))
	t.close()
	print("PLAYTEST DONE %s video=%.0fs findings=%d errors=%d" % [out, vt(), findings.size(), logger.entries.size()])
