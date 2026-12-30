extends Node
## Lloyd's ledger in the novel: offers appear after their chapter, talking takes the job,
## each step counts only at its spot with its key, and the client pays at the end.
##   godot --headless res://tools/test_ledger.tscn
var main; var ok := true
func f(n: int) -> void:
	for i in n: await get_tree().physics_frame
func check(cond: bool, what: String) -> void:
	print(("PASS " if cond else "FAIL ") + what)
	ok = ok and cond
func drive() -> void:
	for i in 200:
		if not main.dialogue.is_open(): return
		Input.action_press("advance"); await f(2); Input.action_release("advance"); await f(4)
func npc(id: String) -> Node3D:
	for n in get_tree().get_nodes_in_group("npcs"):
		if n.npc_id == id: return n
	return null
func talk(id: String) -> void:
	var n := npc(id)
	main.player.teleport(n.global_position + Vector3(0, .6, 1.6))
	await f(10)
	n.talked.emit(n)
	await f(6)
	await drive()
	await f(10)
func press(action: String) -> void:
	if action == "skill": Events.surveyed.emit(main.player.global_position); await f(4); return
	if action == "attack": NovelLedger.instance().work("attack"); await f(4); return
	Input.action_press(action); await f(2); Input.action_release(action); await f(6)
func do_job(id: String) -> void:
	var L := NovelLedger.instance()
	var j := L.job(id)
	await talk(str(j.client))
	check(L.status(j) == "taken", id + " taken by talking")
	check(L.hud_line().begins_with("Ledger"), id + " HUD line: " + L.hud_line())
	for step in j.steps:
		# Too far away: the key does nothing.
		main.player.teleport(L.step_point(j) + Vector3(6, .3, 0)); await f(6)
		await press(str(step[0]))
		check(L.current_step(j) == step, id + " step needs its spot: " + str(step[1]))
		main.player.teleport(L.step_point(j) + Vector3(0, .3, 0)); await f(8)
		for k in int(step[3]): await press(str(step[0]))
		await f(4)
	check(L.status(j) == "ready", id + " ready to report")
	var cash := int(Sim.world.flags.estate.cash)
	await talk(str(j.client))
	check(L.status(j) == "done", id + " done")
	check(int(Sim.world.flags.estate.cash) == cash + int(j.reward.silver), id + " paid %d silver" % int(j.reward.silver))
func _ready() -> void:
	RenderingServer.render_loop_enabled = false
	get_tree().root.get_node("Game").use_test_save_root("test_ledger")
	main = load("res://scenes/main.tscn").instantiate()
	get_parent().add_child.call_deferred(main)
	await f(30)
	Game.mode = "novel"
	main.menus._start(true)
	await f(20)
	var L := NovelLedger.instance()
	check(L != null, "ledger is in the novel")
	main.story.debug_jump("ondol")
	await f(30); await drive()
	check(L.status(L.job("firewood")) == "", "no offer before its chapter is done")
	main.story.debug_jump("warrant")
	await f(40); await drive()
	check(L.status(L.job("firewood")) == "offer", "Marta's offer is open after the orders chapter")
	await f(20)
	check(npc("marta") != null and npc("marta").visible and npc("marta").job_cue() == "offer", "Marta shows the teal mark")
	check(L.hud_line().contains("want"), "HUD says who wants Lloyd: " + L.hud_line())
	check(L.compass_points().size() >= 2, "compass marks for the offers")
	check(L.rows().size() >= 2 and str(L.rows()[0].pays) != "", "journal rows have who, need and pay")
	await do_job("firewood")
	await do_job("type_a")
	await talk("ivy")
	var e: Dictionary = Sim.world.flags.estate
	e.cash = 300
	var trust := int(e.trust)
	main.menus._refresh_journal()
	L.manage("warm_ivy","terms")
	L.manage("warm_ivy","hire")
	L.manage("warm_ivy","hire")
	check(e.cash == 291 and e.trust == trust+3,"one fair wage paid once")
	await talk("ivy")
	check(L.state().warm_ivy.get("warm",false) and e.trust == trust+13 and e.cash == 291,"free floor warmed the nursery")
	await talk("ivy")
	check(e.trust == trust+13,"return visit does not pay twice")
	for kind in EstateLife.SAFE:
		var result := EstateLife.test(kind,EstateLife.SAFE[kind])
		check(result.worst >= OpenWorks.PASS,"%s safe design passes (%d)" % [kind,result.score])
	var base := {"trust":5,"works":{"ondol":{"score":80}}}
	var fair := EstateLife.quote(base,1,1)
	check(fair.signed == 89 and fair.a == 32 and fair.b == 57,"canonical order mix")
	check(EstateLife.quote(base,2,0).signed < fair.signed and EstateLife.quote(base,0,1).signed > fair.signed,"presentation and pricing influence sales")
	base.trust = -20
	check(EstateLife.quote(base,1,1).signed < fair.signed,"distrust costs orders")
	for price in 3:
		for pitch in 2:
			var sale := EstateLife.quote(base,price,pitch)
			var book := {"sale":sale,"advance":sale.advance}
			var proceeds := Game.Estate.floor_receipts(book,sale.signed)
			check(sale.deposit-sale.cost >= 148 and book.advance == 0 and proceeds+sale.deposit == sale.signed*([16,22,28][price]),"deposits fund work without double billing %d/%d" % [price,pitch])
	var opinion := {"trust":0,"history":{}}
	EstateLife.decision(opinion,"mouse","shrink")
	EstateLife.decision(opinion,"mouse","praise")
	check(opinion.trust == 3,"replaying a scene cannot farm trust")
	check(Crowd.gossip({"safety":true}) == Crowd.TALK[3][1] and Crowd.gossip({"avenue":true}) == Crowd.TALK[5][1],"no duel or rescue spoilers")
	var board := get_tree().get_first_node_in_group("site_board") as SiteBoard
	var mock_site := e.duplicate(true)
	mock_site.stage = 4
	board.offer("ondol",mock_site)
	if OS.get_cmdline_user_args().has("capture"):
		RenderingServer.render_loop_enabled = true
		await RenderingServer.frame_post_draw
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png("/private/tmp/estate-board.png")
	board.design.bed = 0
	board.accept()
	board.accept()
	check(board.visible and e.cash == 288 and e.trust == trust-2,"unsafe test blocks, one repair charge")
	board.close()
	check(L.status(L.job("shovel")) == "", "shovel job not offered yet")
	main.story.debug_jump("stance")
	await f(30); await drive()
	check(L.status(L.job("shovel")) == "", "shovel job withdrawn once the duel day comes")
	for j in L.jobs():
		var at: Vector3 = main.world.place_position(str(j.home[0])) + Vector3(j.home[1][0], 0, j.home[1][1])
		if j.has("name"):   # someone already in the story stands where the story puts them
			check(main.nav.is_walkable(at), "%s stands on walkable ground" % j.client)
		for st in j.steps:
			var sp: Vector3 = main.world.place_position(str(st[2][0])) + Vector3(st[2][1][0], 0, st[2][1][1])
			check(main.nav.is_walkable(sp), "%s step spot walkable: %s" % [j.id, st[1]])
	main.story.debug_jump("fuel")
	await f(30); await drive()
	await talk("otto")
	L.manage("warm_otto","abandon")
	check(L.status(L.job("warm_otto")) == "abandoned" and e.trust == trust-12,"broken promise")
	Game.save()
	check(Game.load_save(),"reload estate")
	Game.begin_sim()
	check(Sim.world.flags.estate.trust == trust-12 and Game.state.ledger.warm_ivy.warm and Game.state.ledger.warm_otto.st == "abandoned","households and reputation survive reload")
	await _neighbourhood()
	print("LEDGER ", "ok" if ok else "FAILED")
	get_tree().quit(0 if ok else 1)

func _neighbourhood() -> void:
	var e: Dictionary = Sim.world.flags.estate
	e.done.hall = true
	e.done.ondol = true
	e.works.ondol = {"score":79,"hours":19,"design":EstateLife.SAFE.floor.duplicate()}
	e.erase("district")
	Neighbourhood.prepare(e)
	var street := get_tree().get_first_node_in_group("first_street")
	main.story.debug_jump("warrant")
	await f(30); await drive()
	await f(36)
	check(street.points.size()==3,"three optional discoveries available")
	for k in ["plans","cart","clay"]:
		if not street.points.has(k): continue
		var p: Vector3 = street.points[k].global_position
		check(main.nav.is_walkable(p),k+" discovery stands on walkable ground")
		main.player.teleport(p+Vector3.UP*.3)
		await f(12)
		Input.action_press("interact")
		await f(52)
		Input.action_release("interact")
		await f(5)
		check(e.district.found.has(k),k+" reachable via interaction input")
	check(Neighbourhood.capacity(e,2)==3,"cart improves capacity")
	var apprentice := e.duplicate(true)
	apprentice.district.training = "Batch cutting"
	check(Neighbourhood.capacity(apprentice,2)==4,"batch cutting speeds up the cart crew")
	apprentice.district.training = "Weatherproof joints"
	apprentice.district.found.erase("clay")
	Neighbourhood.storm(apprentice)
	check(apprentice.district.fault=="","weatherproof training protects unsealed works")
	Neighbourhood.storm(e)
	check(e.district.fault=="","sealed hearth withstands rain")
	e.district.found.erase("clay")
	Neighbourhood.storm(e)
	check(e.district.fault=="ondol" and Neighbourhood.capacity(e,2)==2,"rain slows unsealed works")
	await f(32)
	if is_instance_valid(street.repair_site):
		main.player.teleport(street.repair_site.global_position+Vector3.UP*.3)
		await f(12)
		Input.action_press("interact")
		await f(52)
		Input.action_release("interact")
		await f(6)
	Neighbourhood.storm(e)
	check(e.district.repaired.has("ondol") and e.district.fault=="","hearth repaired on location and stays repaired")
	e.done.avenue = true
	e.works.avenue = {"score":74}
	Neighbourhood.storm(e)
	check(Neighbourhood.capacity(e,2)==0,"flooded road stops deliveries")
	Neighbourhood.repair(e)
	e.done.erase("orders")
	e.orders = 0
	e.floors = 0
	Game.Estate.finish(e,"orders")
	check(e.floors==1 and e.orders+e.floors==e.sale.signed and e.district.homes[0].warm,"first installation on sale")
	Neighbourhood.deliver(e,5,2)
	check(e.floors==6 and e.district.homes[5].day==2 and not e.district.homes[6].warm,"named customers served once in order")
	main.menus._refresh_people()
	var buildings: Array = main.world.meta.buildings.filter(func(b): return b[0]=="home")
	check(buildings.size()==Neighbourhood.ADDRESSES,"local address count matches city")
	var keys := {}
	for h in e.district.homes: keys[str(h.address)+"/"+str(h.room)] = true
	check(keys.size()==e.sale.signed,"each contract has a distinct address and room")
	Neighbourhood.deliver(e,e.orders,3)
	await f(30)
	var sites: Node = main.get_node("EstateProjects")
	check(sites.plates.size()==36 and sites.plates[1].text.contains("3 ·"),"installed rooms share a visible household directory")
	Game.save()
	check(Game.load_save(),"reload street")
	Game.begin_sim()
	var restored: Dictionary = Sim.world.flags.estate.district
	check(restored.homes[5].warm and restored.found.has("cart") and restored.repaired.has("avenue"),"installations discoveries and repairs persisted")
