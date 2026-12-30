class_name NovelLedger
extends Node
## Lloyd's ledger, in the novel: townspeople with small jobs between the chapters
## (data/story/novel.json "jobs", written in story-src/novel/jobs.mjs).
##
## Someone who needs Lloyd shows a teal "!" and calls out as he passes. Talking to
## them takes the job on. Each step has a teal beacon where it is done, a line in
## the quest panel and a mark on the compass; the main chapter keeps the gold
## marker and stays first. When the work is done the client shows "?", and talking
## to them pays. State: Game.state.ledger[id] = {"st": "taken" | "ready" | "done", "step": k, "count": n}.

const REACH := 2.25

var _hearths := {}
var _beacons := {}      ## job id -> Node3D at its current step
var _clock := 0.0
var _talking := ""      ## job whose lines are on screen


func _ready() -> void:
	add_to_group("novel_ledger")
	Events.npc_talked.connect(_on_npc_talked)
	Events.surveyed.connect(func(_at): work("skill"))


static func instance() -> NovelLedger:
	var tree := Engine.get_main_loop() as SceneTree
	return tree.get_first_node_in_group("novel_ledger") as NovelLedger if tree else null


func jobs() -> Array:
	return Data.raw.get("jobs", [])


func state() -> Dictionary:
	if not Game.state.has("ledger"): Game.state["ledger"] = {}
	return Game.state.ledger


func job(id: String) -> Dictionary:
	for j in jobs():
		if str(j.id) == id: return j
	return {}


## "" not yet offered or withdrawn, "offer", "taken", "ready" (back to the client), "done".
func status(j: Dictionary) -> String:
	var s: Dictionary = state().get(str(j.id), {})
	if not s.is_empty(): return str(s.st)
	var qi := int(Game.state.get("quest_index", 0))
	var from := Data.quest_index(str(j.from))
	if from < 0 or qi <= from: return ""
	if j.has("until") and qi >= Data.quest_index(str(j.until)): return ""
	return "offer"


## Jobs on the ledger now (offered, taken or waiting to be reported), in order.
func open_jobs() -> Array:
	return jobs().filter(func(j): return status(j) in ["offer", "taken", "ready"])


func done_count() -> int:
	return jobs().filter(func(j): return status(j) == "done").size()


func current_step(j: Dictionary) -> Array:
	var s: Dictionary = state().get(str(j.id), {})
	var k := int(s.get("step", 0))
	return j.steps[k] if str(s.get("st", "")) == "taken" and k < j.steps.size() else []


func step_point(j: Dictionary) -> Vector3:
	var step := current_step(j)
	if step.is_empty(): return Vector3.INF
	var at: Array = step[2]
	var p: Vector3 = _place(str(at[0]))
	p.x += float(at[1][0])
	p.z += float(at[1][1])
	p.y = Game.height_at(p.x, p.z)
	return p


## The job the player is on: the taken one whose step is nearest.
func active() -> Dictionary:
	var best: Dictionary = {}
	var best_d := INF
	var p := _player_pos()
	for j in jobs():
		var st := status(j)
		if st != "taken" and st != "ready": continue
		var at := step_point(j) if st == "taken" else _client_pos(j)
		var d := p.distance_to(at) if at != Vector3.INF else 1e6
		if d < best_d:
			best_d = d
			best = j
	return best


## One line for the HUD under the chapter's goal ("" when nothing to say).
func hud_line() -> String:
	var e: Dictionary = Sim.world.flags.get("estate",{}) if Sim.world else {}
	var district: Dictionary = e.get("district",{})
	if district.get("fault","") != "":
		return "Repair · Reseal the hearth behind the tavern" if district.fault == "ondol" else "Repair · Clear the ditch at the road’s end"
	if e.get("done",{}).has("hall") and not e.done.has("orders"):
		if not district.found.has("clay"): return "Optional ◆ Find sealing clay behind the tavern to keep rain out"
		if not district.found.has("plans"): return "Optional ◆ Find the mason’s book by the guild woodpile"
	var j := active()
	if not j.is_empty():
		var st := status(j)
		if st == "ready":
			return "Ledger · %s — tell %s it’s done · %d m" % [j.title, _who(j), roundi(_player_pos().distance_to(_client_pos(j)))]
		var step := current_step(j)
		var count := int(step[3]) if step.size() > 3 else 1
		var s: Dictionary = state()[str(j.id)]
		var label := str(step[1]) + ("  %d/%d" % [int(s.get("count", 0)), count] if count > 1 else "")
		var at := step_point(j)
		var d := _player_pos().distance_to(at)
		if d < REACH: return "Ledger · " + Inputs.prompt(str(step[0]), label)
		return "Ledger · %s · %d m" % [label, roundi(d)]
	var offers := jobs().filter(func(j): return status(j) == "offer")
	if offers.is_empty(): return ""
	if offers.size() == 1: return "Ledger · %s wants a word (teal !) · %s" % [_who(offers[0]), Inputs.label("journal")]
	return "Ledger · %d people want Lloyd (teal !) · %s" % [offers.size(), Inputs.label("journal")]


## Compass marks: [position, is_active].
func compass_points() -> Array:
	var out := []
	var street := get_tree().get_first_node_in_group("first_street")
	if street and is_instance_valid(street.repair_site): out.append([street.repair_site.global_position,true])
	var a := active()
	for j in jobs():
		var st := status(j)
		var at := Vector3.INF
		if st == "offer" or st == "ready": at = _client_pos(j)
		elif st == "taken": at = step_point(j)
		if at != Vector3.INF: out.append([at, not a.is_empty() and a.id == j.id])
	return out


## For the journal: one entry per open job.
func rows() -> Array:
	var out := []
	for j in open_jobs():
		var st := status(j)
		var r: Dictionary = j.get("reward", {})
		var pay := ("%d silver, %s" % [int(r.silver), r.note]) if int(r.get("silver", 0)) > 0 else str(r.get("note", ""))
		var next := ""
		match st:
			"offer": next = "Talk to %s at %s." % [_who(j), _place_name(str(j.home[0]))]
			"taken": next = "Next: %s (%s)." % [current_step(j)[1], _place_name(str(current_step(j)[2][0]))]
			"ready": next = "Done. Tell %s at %s." % [_who(j), _place_name(str(j.home[0]))]
		if st == "taken" and j.get("floor",false):
			next += "  Work here yourself or change the terms below."
		if st in ["taken","ready"] and j.get("floor",false):
			pay = "%d silver · %s" % [fee(j),state()[j.id].get("terms","Fair")]
		out.append({"id":j.id,"title": str(j.title), "who": _who(j), "where": _place_name(str(j.home[0])), "need": str(j.need), "pays": pay, "next": next, "status": st})
	return out


func _physics_process(delta: float) -> void:
	if Game.player == null or not is_instance_valid(Game.player) or Sim.world == null:
		return
	_clock -= delta
	if _clock <= 0.0:
		_clock = 0.4
		_sync()
	if Input.is_action_just_pressed("stake"):
		work("stake")


## Does a work key here count for a job? Called by the player (shovel) and on surveys.
func work(action: String) -> bool:
	if _busy(): return false
	var p := _player_pos()
	for j in jobs():
		if status(j) != "taken": continue
		var step := current_step(j)
		if step.is_empty() or str(step[0]) != action: continue
		if p.distance_to(step_point(j)) >= REACH: continue
		_advance(j, step)
		return true
	return false


func _advance(j: Dictionary, step: Array) -> void:
	var s: Dictionary = state()[str(j.id)]
	s.count = int(s.get("count", 0)) + 1
	var count := int(step[3]) if step.size() > 3 else 1
	if int(s.count) < count:
		Game.save()
		return
	s.count = 0
	var k := int(s.get("step", 0))
	var work_lines: Array = j.get("work", [])
	if k < work_lines.size() and not (work_lines[k] as Array).is_empty():
		Events.subtitles_requested.emit(Data.resolve_lines(work_lines[k]))
	s.step = k + 1
	if int(s.step) >= j.steps.size():
		s.st = "ready"
		Events.toast.emit("Ledger: done. Tell %s" % _who(j))
	Game.save()
	_sync()


func _on_npc_talked(npc_id: String) -> void:
	if _talking != "" or _story_owns(_npc(npc_id)): return
	for j in jobs():
		if str(j.client) != npc_id: continue
		var st := status(j)
		if st == "offer":
			state()[str(j.id)] = {"st": "taken", "step": 0, "count": 0}
			Events.toast.emit("Written in the ledger: %s" % j.title)
			_play(j, j.ask)
			Game.save()
			return
		if st == "ready":
			state()[str(j.id)].st = "done"
			var silver := fee(j)
			var e: Dictionary = Sim.world.flags.estate
			var s: Dictionary = state()[j.id]
			var points := 5
			s.memory = {"firewood":"All five bundles, just as promised. We slept warm.",
				"type_a":"The room you marked out fits us perfectly.",
				"coal":"Our sickroom is warm again.",
				"puddle":"I can cross the street in dry shoes again."}.get(j.id,"You kept your word. Thank you.")
			if j.id == "coal": points = 10
			if j.get("floor",false):
				s.warm = true
				s.memory = j.thanks
				if s.get("terms","") == "Gift":
					points = 10
					s.memory += " You never took a coin."
					var street := get_tree().get_first_node_in_group("first_street")
					if street and j.id == "warm_ivy": street.quip("gift")
					e.district.bonus += 1
				elif s.get("terms","") == "Premium":
					points = -5
					s.memory += " We’re still paying for it."
			if s.has("wages"): s.memory += " Your crew was paid on time."
			s.paid = silver
			EstateLife.remember(e,"job_"+j.id,points,_who(j)+" · "+s.memory)
			if silver > 0:
				Game.Estate.transact(e,silver,0)
				Events.toast.emit("+%d silver · %+d trust · %s" % [silver, points, j.title])
			else:
				Events.toast.emit("%+d trust · %s" % [points,j.title])
			_play(j, j.done)
			Game.save()
			return
		if st in ["done","abandoned"] and state()[j.id].has("memory"):
			_play(j,[{"s":_who(j),"t":state()[j.id].memory}])
			return
		if st == "taken":
			_play(j, [j.waiting])
			return


## True when someone with work for Lloyd should not take the talk: a story scene owns them.
func handles(npc_id: String) -> bool:
	for j in jobs():
		if str(j.client) == npc_id and (status(j) in ["offer", "taken", "ready"] or state().get(j.id,{}).has("memory")):
			return not _story_owns(_npc(npc_id))
	return false


func _play(j: Dictionary, lines: Array) -> void:
	_talking = str(j.id)
	Game.story.call("play_lines", lines, _npc(str(j.client)), func(): _talking = "")


func _sync() -> void:
	var a := active()
	for j in jobs():
		var npc := _npc(str(j.client))
		var st := status(j)
		if j.get("floor",false) and state().get(j.id,{}).get("warm",false) and not _hearths.has(j.id):
			var light := OmniLight3D.new()
			light.name = "Hearth_"+str(j.client)
			light.light_color = Color("ffae62")
			light.light_energy = 2.4
			light.omni_range = 4.5
			light.distance_fade_enabled = true
			light.distance_fade_begin = 22.0
			add_child(light)
			var spot: Array = j.steps.back()[2]
			var at := _place(spot[0])+Vector3(spot[1][0],0,spot[1][1])
			light.global_position = Vector3(at.x,Game.height_at(at.x,at.z)+.65,at.z)
			_hearths[j.id] = light
		if npc != null:
			var kind := ""
			if st == "offer": kind = "offer"
			elif st == "ready": kind = "report"
			if _story_owns(npc): kind = ""
			npc.call("set_job_cue", kind, j.get("barks", []) if kind == "offer" else [])
		_beacon(j, st == "taken", not a.is_empty() and a.id == j.id)


func _beacon(j: Dictionary, on: bool, focus: bool) -> void:
	var id := str(j.id)
	var b: Node3D = _beacons.get(id)
	if not on:
		if b != null and is_instance_valid(b): b.queue_free()
		_beacons.erase(id)
		return
	if b == null or not is_instance_valid(b):
		b = Node3D.new()
		b.name = "Ledger_" + id
		var mark := Label3D.new()
		mark.name = "Mark"
		mark.text = "▼"
		mark.font_size = 72
		mark.outline_size = 12
		mark.modulate = Color("#7fe0d0")
		mark.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		mark.fixed_size = true
		mark.pixel_size = 0.0011
		mark.no_depth_test = true
		mark.position = Vector3(0, 1.6, 0)
		b.add_child(mark)
		var ring := MeshInstance3D.new()
		ring.name = "Ring"
		var torus := TorusMesh.new()
		torus.inner_radius = 0.55
		torus.outer_radius = 0.68
		ring.mesh = torus
		var mat := StandardMaterial3D.new()
		mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		mat.albedo_color = Color(0.5, 0.88, 0.82, 0.55)
		mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		ring.material_override = mat
		ring.position.y = 0.05
		b.add_child(ring)
		add_child(b)
		_beacons[id] = b
	b.global_position = step_point(j)
	(b.get_node("Mark") as Label3D).modulate.a = 1.0 if focus else 0.55


func _busy() -> bool:
	if _talking != "": return true
	var dlg := get_tree().get_first_node_in_group("dialogue_ui")
	if dlg != null and dlg.has_method("is_open") and dlg.call("is_open"): return true
	return Game.player.get("input_locked") == true


func _story_owns(npc: Node3D) -> bool:
	if npc == null or Game.story == null: return false
	return Game.story.call("staged_anchor") == npc or bool(npc.call("has_story_cue"))


func _npc(id: String) -> Node3D:
	for n in get_tree().get_nodes_in_group("npcs"):
		if str(n.get("npc_id")) == id and (n as Node3D).visible: return n
	return null


func _client_pos(j: Dictionary) -> Vector3:
	var n := _npc(str(j.client))
	return n.global_position if n != null else Vector3.INF


func _who(j: Dictionary) -> String:
	var info := Data.npc(str(j.client))
	return str(info.get("name", j.client))


func _place(key: String) -> Vector3:
	return Game.world.call("place_position", key) if Game.world != null else Vector3.ZERO


func _place_name(key: String) -> String:
	return str((Data.places.get(key, {}) as Dictionary).get("name", key))


func _player_pos() -> Vector3:
	return Game.player.global_position if Game.player != null and is_instance_valid(Game.player) else Vector3.ZERO


func fee(j: Dictionary) -> int:
	var terms: String = state().get(j.id,{}).get("terms","Fair")
	return int({"Gift":0,"Premium":20}.get(terms,j.reward.silver))

func wage() -> int:
	return 6 if Sim.world.flags.estate.trust >= 15 else 9

func manage(id: String, choice: String) -> void:
	var j := job(id)
	if j.is_empty() or status(j) != "taken": return
	var s: Dictionary = state()[id]
	var e: Dictionary = Sim.world.flags.estate
	match choice:
		"terms":
			if not j.get("floor",false): return
			s.terms = {"Fair":"Gift","Gift":"Premium","Premium":"Fair"}[s.get("terms","Fair")]
		"hire":
			if not j.get("floor",false) or e.trust < 0 or Game.Estate.spendable(e) < wage(): return
			s.wages = wage()
			Game.Estate.transact(e,0,0,s.wages)
			s.st = "ready"
			s.step = j.steps.size()
			EstateLife.remember(e,"hire_"+id,3,_who(j)+"’s crew earned %d silver." % s.wages)
		"abandon":
			s.st = "abandoned"
			s.memory = "You gave your word and walked away."
			EstateLife.remember(e,"job_"+id,-10,_who(j)+" · "+s.memory)
		_: return
	Game.save()
	_sync()
