extends Node
# Villagers that feel alive (docs/NPC_AI.md): memories and opinions of Lloyd,
# gossip, hits and escalation, knock-outs for story characters, death,
# witnesses, reports, searches, funerals, confession, atonement, beasts and
# alarms, Wen's care, daily routines, and the presentation brain (Beehave).
var G; var main; var fails := 0
func f(n: int) -> void:
	for i in n: await get_tree().process_frame
func pf(n: int) -> void:
	for i in n: await get_tree().physics_frame
func check(ok: bool, what: String) -> void:
	print(("PASS " if ok else "FAIL ") + what)
	if not ok: fails += 1
func clear_talk() -> void:
	for i in 200:
		if not main.dialogue.is_open(): return
		Input.action_press("advance"); await f(2); Input.action_release("advance"); await f(4)
func cid(key: String) -> int:
	return CitizenSystem.by_key(Sim.world, key)
func rec(key: String) -> Dictionary:
	return Sim.world.store("citizens").get(cid(key), {})
func run(cmd: String, args: Dictionary, actor := -1) -> String:
	return Sim.execute(SimCommand.new(cmd, args, actor))
func host_of(key: String) -> Node3D:
	for n in get_tree().get_nodes_in_group("villagers"):
		if n.has_method("brain") and n.call("brain") != null and (n.call("brain") as VillagerBrain).key == key:
			return n
	return null
var events: Array = []

func _ready() -> void:
	# This test drives the camp campaign (quest c2_store, the woodcutter, the settlement).
	# The Dec 24 rebuild (2397c22) took that campaign out, so there is nothing left to test.
	if not get_tree().root.get_node("Data").quests.any(func(q): return q.get("id") == "c2_store"):
		print("SKIP camp campaign removed in 2397c22"); get_tree().quit(0); return
	process_mode = Node.PROCESS_MODE_ALWAYS
	G = get_tree().root.get_node("Game")
	G.use_test_save_root("test_alive")
	main = load("res://scenes/main.tscn").instantiate()
	get_parent().add_child.call_deferred(main)
	await f(40)
	main.menus._start(true)
	await f(10)
	main.story.debug_jump("c2_store")
	await f(60)
	await clear_talk()
	for e in get_tree().get_nodes_in_group("enemies"): e.queue_free()
	G.grant_items({"cooked_meal": 160})
	for i in 30:
		if CitizenSystem.present(Sim.world).size() >= 11: break
		Sim.step(450)
	Sim.sim_event.connect(func(e: Dictionary) -> void: events.append(e))
	var w: SimWorld = Sim.world
	print("  present: ", CitizenSystem.present(w).map(func(i): return str(w.store("citizens")[i].key)))
	check(CitizenSystem.present(w).size() >= 11, "0 the whole cast has arrived")

	# --- A: greet, antagonise, gift ------------------------------------------------
	var g0 := SocialSystem.opinion_of_lloyd(w, cid("farmer"))
	check(run("npc_greet", {"citizen": cid("farmer")}) == "", "A greet accepted")
	var g1 := SocialSystem.opinion_of_lloyd(w, cid("farmer"))
	run("npc_greet", {"citizen": cid("farmer")})
	check(g1 > g0 and SocialSystem.opinion_of_lloyd(w, cid("farmer")) == g1, "A a greeting counts once a day (%.1f -> %.1f)" % [g0, g1])
	run("npc_antagonize", {"citizen": cid("mason")})
	check(SocialSystem.opinion_of_lloyd(w, cid("mason")) < 0.0, "A antagonising lowers their opinion")
	check(run("npc_gift", {"citizen": cid("cook")}) != "", "A no gift with empty hands")
	var gift: Array[int] = Items.spawn(w, "firewood", 3, CitizenSystem.settlement_pos(w))
	Items.move_to_container(w, gift[0], Items.player_carry(w))
	var h0 := SocialSystem.opinion_of_lloyd(w, cid("cook"))
	check(run("npc_gift", {"citizen": cid("cook")}) == "", "A gift accepted")
	check(Items.stacks_in(w, Items.player_carry(w)).is_empty() and SocialSystem.opinion_of_lloyd(w, cid("cook")) > h0,
		"A the gift leaves Lloyd's hands and warms Hana (%.1f -> %.1f)" % [h0, SocialSystem.opinion_of_lloyd(w, cid("cook"))])

	# --- B: gossip ------------------------------------------------------------------
	rec("sawyer")["mood"] = 60.0; rec("porter")["mood"] = 60.0
	SocialSystem.remember(w, cid("sawyer"), "saved_me", -1, 25.0)
	for i in 12:
		SocialSystem.on_chat(w, cid("sawyer"), cid("porter"))
		if SocialSystem.has_memory(w, cid("porter"), "heard_saved"): break
	check(SocialSystem.has_memory(w, cid("porter"), "heard_saved"), "B Tom told Ben how Lloyd saved him")
	check(SocialSystem.opinion_of_lloyd(w, cid("porter")) > 0.0, "B the story warms Ben to Lloyd (%.1f)" % SocialSystem.opinion_of_lloyd(w, cid("porter")))

	# --- C: hits, children, knock-outs ------------------------------------------------
	var gh := float(rec("excavator").get("health", 100.0))
	check(run("npc_hit", {"citizen": cid("excavator"), "damage": 10.0, "witnesses": [cid("guard")]}) == "", "C hit accepted")
	check(float(rec("excavator").get("health", 0.0)) < gh and SocialSystem.has_memory(w, cid("excavator"), "hit_me"), "C Garth is hurt and remembers")
	check(SocialSystem.has_memory(w, cid("guard"), "hit_friend"), "C Rowan saw it")
	check(run("npc_hit", {"citizen": cid("apprentice"), "damage": 10.0}) == "never", "C a child is never harmed")
	run("npc_hit", {"citizen": cid("porter"), "damage": 500.0, "witnesses": []})
	check(str(rec("porter").get("status", "")) == "present" and str(rec("porter").get("activity", "")) == "down",
		"C Ben (story character) is knocked out, not killed")
	Sim.step(450 + 30)
	check(str(rec("porter").get("activity", "")) != "down", "C Ben gets up after an hour")

	# --- D: a witnessed killing, the report, the village turns ----------------------------
	events.clear()
	run("npc_hit", {"citizen": cid("clerk"), "damage": 500.0, "witnesses": [cid("cook")]})
	check(str(rec("clerk").get("status", "")) == "dead", "D Ivy (not essential) can die")
	check(SocialSystem.has_memory(w, cid("cook"), "saw_kill"), "D Hana saw it")
	var reported := false
	for i in 120:
		Sim.step(30)
		for e in events:
			if str(e.get("type", "")) == "crime_reported": reported = true
		if reported: break
	check(reported, "D Hana ran home and told the others")
	check(SocialSystem.has_memory(w, cid("farmer"), "heard_kill"), "D Elsie heard about it")
	print("  suspicion %.1f, state %s" % [CrimeSystem.suspicion(w), CrimeSystem.state(w)])
	check(CrimeSystem.state_at_least(w, "suspicious"), "D the village is suspicious or worse")
	check(Sim.validate(SimCommand.new("village_party", {"action": "join", "citizen": cid("excavator")}, -1)) != "",
		"D nobody will go out with Lloyd")
	check(w.clock.tick < int(rec("farmer").get("grief_until", 0)), "D Elsie is grieving")
	var keep_hour := w.clock.hour_f()
	w.clock.set_hour(12.0)
	var r_job := int(rec("guard").get("job", 0))
	if r_job != 0: JobSystem.release(w, r_job, "test"); rec("guard")["job"] = 0
	rec("guard")["until"] = 0
	var shadowed := false
	for i in 30:
		run("lloyd_pos", {"pos": Items.arr(CitizenSystem.settlement_pos(w) + Vector3(8, 0, 0))})
		Sim.step(30)
		if str(rec("guard").get("activity", "")) == "shadow": shadowed = true; break
	check(shadowed, "D Rowan, the watch, starts following Lloyd around camp")
	w.clock.set_hour(keep_hour)

	# --- E: the funeral ---------------------------------------------------------------
	var funerals: Array = CrimeSystem.village(w).get("funerals", [])
	check(funerals.size() == 1, "E a funeral is planned")
	if funerals.size() == 1:
		var fu: Dictionary = funerals[0]
		var start := int(fu.start)
		while w.clock.tick < start - 30: Sim.step(mini(450, start - 30 - w.clock.tick))
		var s0 := CrimeSystem.suspicion(w)
		var mourners := 0
		for i in 20:
			run("lloyd_pos", {"pos": fu.pos})
			Sim.step(30)
			var m := 0
			for k in ["steward", "farmer", "sawyer", "cook", "mason", "physician"]:
				if str(rec(k).get("activity", "")) == "mourn": m += 1
			mourners = maxi(mourners, m)
		check(bool(rec("clerk").get("buried", false)) and not CrimeSystem.village(w).get("graves", []).is_empty(), "E Ivy is buried at a grave")
		check(mourners >= 3, "E the village gathers to mourn (%d)" % mourners)
		check(bool(fu.attended) and CrimeSystem.suspicion(w) < s0, "E Lloyd attended; suspicion eased (%.1f -> %.1f)" % [s0, CrimeSystem.suspicion(w)])

	# --- F: confession and amends -----------------------------------------------------
	var s1 := CrimeSystem.suspicion(w)
	check(run("village_confess", {}) == "", "F confession accepted")
	check(CrimeSystem.suspicion(w) < s1, "F owning up eases suspicion (%.1f -> %.1f)" % [s1, CrimeSystem.suspicion(w)])
	var s2 := CrimeSystem.suspicion(w)
	CrimeSystem.atone(w, 3.0, 0)
	check(s2 <= 0.0 or CrimeSystem.suspicion(w) < s2, "F storing goods for the village eases it further")

	# --- G: a killing nobody saw: the search ---------------------------------------------
	events.clear()
	run("npc_hit", {"citizen": cid("excavator"), "damage": 500.0, "witnesses": []})
	check(str(rec("excavator").get("status", "")) == "dead" and not bool(rec("excavator").get("body_found", true)), "G Garth died unseen")
	Sim.step(450 * 7)
	check(not JobSystem.jobs_of(w, "search").is_empty() or bool(rec("excavator").get("body_found", false)), "G the village goes looking for him")
	run("found_body", {"victim": cid("excavator"), "citizen": cid("guard")}, 0)
	check(bool(rec("excavator").get("body_found", false)) and SocialSystem.has_memory(w, cid("steward"), "heard_body"), "G the body is found and word spreads")

	# --- H: beasts, alarm, injury and Wen's care -----------------------------------------
	print("  present: ", CitizenSystem.present(w).map(func(i): return str(w.store("citizens")[i].key)))
	run("alarm", {"pos": rec("guard").pos}, 0)
	check(float(rec("guard").get("fear", 0.0)) > 0.0, "H the alarm frightens people nearby")
	run("npc_hurt", {"citizen": cid("guard"), "damage": 55.0}, 0)
	check(bool(rec("guard").get("injured", false)), "H Rowan is injured")
	w.clock.set_hour(9.0)
	var healed := false
	for i in 80:
		Sim.step(90)
		if not bool(rec("guard").get("injured", true)): healed = true; break
	check(healed, "H Rowan is tended back to health")
	check(SocialSystem.has_memory(w, cid("guard"), "treated"), "H Rowan remembers Wen's care")

	# --- I: routines --------------------------------------------------------------------
	var hearth := not ConstructionSystem.sites_of(w, "hearth", "complete").is_empty()
	w.clock.set_hour(20.1)
	for id in CitizenSystem.present(w):   # the clock jumped from morning: nobody is still mid-job
		var jr: Dictionary = w.store("citizens")[id]
		if int(jr.get("job", 0)) != 0:
			JobSystem.release(w, int(jr.job), "test")
			jr["job"] = 0
		jr["until"] = 0
	var told := false; var listening := 0
	for i in 60:
		Sim.step(30)
		told = str(rec("physician").get("activity", "")) == "storytell"
		listening = 0
		for id in CitizenSystem.present(w):
			if str(w.store("citizens")[id].activity) == "listen": listening += 1
		if told and listening >= 2: break
	check(told and listening >= 2, "I Wen tells stories by the fire and others listen (%d listening)" % listening)
	w.clock.set_hour(22.0)
	for i in 40:
		Sim.step(30)
		if str(rec("guard").get("activity", "")) == "watch": break
	check(str(rec("guard").get("activity", "")) == "watch", "I Rowan keeps the night watch")

	# --- J: the presentation brain -------------------------------------------------------
	w.clock.set_hour(12.0)
	for k in ["steward", "farmer", "apprentice", "mason", "sawyer", "physician", "cook", "porter", "porter"]:
		var r := rec(k)
		if not r.is_empty(): r["susp"] = 0.0; r["lloyd"] = 0.0
	Sim.step(10)
	await f(30)
	var villagers := get_tree().get_nodes_in_group("villagers")
	check(villagers.size() >= 6, "J villagers have brains (%d)" % villagers.size())
	var tree_ok := false
	for v in villagers:
		var b := v.call("brain") as VillagerBrain
		if b != null and b.get_node_or_null("BeehaveTree") is BeehaveTree: tree_ok = true
	check(tree_ok, "J each brain runs a Beehave tree")
	var hana := host_of("cook")
	if hana != null:
		main.player.teleport(hana.global_position + Vector3(2.0, 0.6, 0.0))
		await pf(10)
		var hp0 := float(G.state.get("hp", 0.0))
		var p: Vector3 = main.player.global_position
		hana.call("take_hit", 10.0, "physical", p)
		await pf(3)
		check((hana.call("brain") as VillagerBrain).bubble_text() != "", "J a first hit gets a startled line: \"%s\"" % (hana.call("brain") as VillagerBrain).bubble_text())
		hana.call("take_hit", 10.0, "physical", p)
		await pf(3)
		hana.call("take_hit", 10.0, "physical", p)
		await pf(60)
		var hb := hana.call("brain") as VillagerBrain
		print("  hana mode=", hb.mode, " hp ", hp0, " -> ", G.state.get("hp", 0.0))
		check(hb.mode == "fight" or hb.mode == "flee", "J three hits in a row and Hana turns on Lloyd (%s)" % hb.mode)
		var joined := 0
		for v in villagers:
			var b2 := v.call("brain") as VillagerBrain
			if b2 != null and b2 != hb and b2.mode in ["fight", "flee"]: joined += 1
		check(joined >= 1, "J others nearby join in (%d)" % joined)
		hb._calm_down()
		for v in villagers:
			var b3 := v.call("brain") as VillagerBrain
			if b3 != null: b3._calm_down()
	else:
		check(false, "J Hana has a body to test with")
	var nina := host_of("apprentice")
	if nina != null:
		var n0 := float(rec("apprentice").get("health", 100.0))
		nina.call("take_hit", 50.0, "physical", main.player.global_position)
		check(float(rec("apprentice").get("health", 100.0)) == n0, "J hitting Nina does nothing to her")

	# --- K: a beast goes for a villager; Rowan defends -------------------------------------
	var target := host_of("farmer")
	if target != null:
		var tp := target.global_position
		main.player.teleport(tp + Vector3(16.0, 0.6, 0.0))
		var beast: Node3D = main.story._spawn_enemy("wild_ant", tp + Vector3(-4.0, 0.0, 0.0), false)
		await pf(2)
		beast.look_at(Vector3(tp.x, beast.global_position.y, tp.z), Vector3.UP)
		var hunted := false; var hurt := false; var defended := false; var fear := false
		var h_e := float(rec("farmer").get("health", 100.0))
		for i in 900:
			await pf(1)
			if beast.get("prey") == target: hunted = true
			if float(rec("farmer").get("health", 100.0)) < h_e or str(rec("farmer").get("activity", "")) == "down": hurt = true
			var rb := host_of("guard")
			if rb != null and (rb.call("brain") as VillagerBrain).mode == "defend": defended = true
			if float(rec("farmer").get("fear", 0.0)) > 0.0: fear = true
			if hunted and (hurt or defended) and fear: break
		check(hunted, "K the beast hunts Elsie instead of Lloyd")
		check(fear, "K she screams and the alarm goes up")
		check(hurt or defended, "K it reaches her or Rowan steps in (hurt %s, Rowan %s)" % [hurt, defended])
		if is_instance_valid(beast): beast.queue_free()

	# --- L: in a shared fight, Lloyd's blows only graze ---------------------------------
	await pf(5)
	var tom := host_of("sawyer")
	if tom != null:
		var gb := tom.call("brain") as VillagerBrain
		gb._calm_down()
		var gp := tom.global_position
		var hound: Node3D = main.story._spawn_enemy("wild_ant", gp + Vector3(3.0, 0.0, 0.0), false)
		await pf(2)
		var trust0 := VillageSystem.trust(w)
		var op0 := SocialSystem.opinion_of_lloyd(w, cid("sawyer"))
		var mem0 := SocialSystem.has_memory(w, cid("sawyer"), "hit_me")
		var hp_g := float(rec("sawyer").get("health", 100.0))
		for i in 6:
			tom.call("take_hit", 10.0, "physical", gp + Vector3(1.0, 0.0, 0.0))
			await pf(3)
		check(VillageSystem.trust(w) == trust0, "L swings that catch Old Tom beside a beast cost no trust (%.1f -> %.1f)" % [trust0, VillageSystem.trust(w)])
		check(float(rec("sawyer").get("health", 100.0)) == hp_g, "L ...and don't hurt him")
		check(SocialSystem.opinion_of_lloyd(w, cid("sawyer")) == op0 and SocialSystem.has_memory(w, cid("sawyer"), "hit_me") == mem0,
			"L ...and he holds nothing against Lloyd (opinion %.1f -> %.1f)" % [op0, SocialSystem.opinion_of_lloyd(w, cid("sawyer"))])
		check(gb._hostile_until <= gb._now(), "L ...and doesn't turn on him")
		if is_instance_valid(hound): hound.queue_free()
	else:
		check(false, "L Old Tom has a body to test with")

	print("TEST %s (%d fails)" % ["PASSED" if fails == 0 else "FAILED", fails])
	get_tree().quit(1 if fails > 0 else 0)
