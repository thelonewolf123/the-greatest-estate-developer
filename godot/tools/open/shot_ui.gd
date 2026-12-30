extends Node
# Stills of the open world's screens: title, book pages, drawing board, pause.
#   xvfb-run godot --rendering-driver opengl3 --path . res://tools/open/shot_ui.tscn -- outdir [name...]
var out := "/tmp/shots"
var only := []
func pf(n := 1) -> void:
	for i in n: await get_tree().physics_frame
func shot(tag: String) -> void:
	if only.size() and not tag in only: return
	RenderingServer.render_loop_enabled = true
	await RenderingServer.frame_post_draw
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png("%s/ui_%s.png" % [out, tag])
	RenderingServer.render_loop_enabled = false
	print("SHOT ", tag)
func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	var args := OS.get_cmdline_user_args()
	if args.size(): out = args[0]; only = Array(args.slice(1))
	RenderingServer.render_loop_enabled = false
	Game.use_test_save_root("shot_ui")
	var main: Node = load("res://scenes/main.tscn").instantiate()
	get_parent().add_child.call_deferred(main)
	await pf(30)
	await shot("title")
	main.menus._title_new_button.emit_signal("pressed")
	await pf(20)
	while main.dialogue.is_open(): main.dialogue._close(); await pf(6)
	var s: OpenStory = main.story
	var st := s.st()
	st.flags["met_javier"] = true
	for w in OpenWorks.FINDINGS:
		for id in OpenWorks.FINDINGS[w]:
			st.facts[id] = true; st.notes.append([w, id])
	st.facts["nest_cleared"] = true
	st.works.floor.st = "done"; st.works.floor.grade = "good"
	st.works.floor.design = {"spacing": 1, "slab": 1, "firebox": 0, "joists": 1, "bed": 1}
	st.works.street.st = "open"; st.works.bridge.st = "open"
	st.cash = 320; st.step = "street_draw"
	for k in ["dob", "tilda", "hew"]: OpenRules.hire(st, k, int(OpenPeople.FOLK[k].ask)); st.folk[k].met = true; st.folk[k].days = 2
	for k in ["bettany", "wat", "pell", "garrick", "wenna", "baron", "maud"]: st.folk[k].met = true
	OpenRules.like(st, "wat", 60); OpenRules.like(st, "bettany", 80)
	for r in [[1, "The housekeeping", 40], [1, "Bettany, first half", 35], [1, "Materials", -31], [2, "Bettany, second half", 35], [2, "Wages: Dob Marrin", -5]]: st.ledger.append(r)
	Game.player.teleport(Vector3(-48, 6.2, 24))
	await pf(20)
	for w in ["street", "bridge"]:
		s.board.open(w); await pf(4)
		await shot("board_%s_default" % w)
		for k in [["base", 1], ["drain", 2], ["culvert", 1], ["piers", 1], ["build", 1], ["footing", 1], ["height", 1], ["nose", 1]]:
			if s.board._rows.has(k[0]): s.board._pick(k[0], k[1])
		await pf(30)
		await shot("board_" + w)
		s.board.close(); await pf(4)
	main.menus.open_journal(); await pf(4)
	var book: OpenBook = get_tree().get_first_node_in_group("open_book")
	for page in ["notes", "money", "crew", "people"]:
		book.show_page(page); await pf(3); await shot("book_" + page)
	book.show_page("map"); await pf(6); await shot("book_map")
	main.menus.close_journal(); await pf(4)
	main.menus.open_pause(); await pf(4); await shot("pause")
	get_tree().quit()
