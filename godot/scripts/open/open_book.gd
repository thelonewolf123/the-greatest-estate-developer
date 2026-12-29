class_name OpenBook
extends CanvasLayer
## Lloyd's pocket book (Tab): what he has noticed, the money, the crew, the
## people, and the map. Opened through Menus, which pauses the game.

const PAGES := [["notes", "Notebook"], ["money", "Accounts"], ["crew", "Crew"], ["people", "People"], ["map", "Map"]]

var page := "notes"
var _screen: Control
var _tabs: HBoxContainer
var _left: VBoxContainer
var _right: VBoxContainer
var _menus: Node


func _ready() -> void:
	name = "OpenBook"
	layer = 21
	process_mode = Node.PROCESS_MODE_ALWAYS
	add_to_group("open_book")
	_build()
	_screen.visible = false


func is_open() -> bool:
	return _screen != null and _screen.visible


func st() -> Dictionary:
	return Game.state.open


func open(menus: Node) -> void:
	_menus = menus
	_screen.visible = true
	show_page(page if page != "map" else "notes")
	Events.sfx.emit("page", Vector3.INF)


func close() -> void:
	if not is_open(): return
	_screen.visible = false
	if _menus: _menus.book_closed()


func _build() -> void:
	_screen = ColorRect.new()
	(_screen as ColorRect).color = Color(.05, .035, .025, .78)
	_screen.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(_screen)
	var margin := MarginContainer.new()
	margin.set_anchors_preset(Control.PRESET_FULL_RECT)
	for side in ["left", "right"]: margin.add_theme_constant_override("margin_" + side, 48)
	for side in ["top", "bottom"]: margin.add_theme_constant_override("margin_" + side, 28)
	_screen.add_child(margin)
	var frame := PanelContainer.new()
	frame.add_theme_stylebox_override("panel", OpenUi.panel(OpenUi.WOOD, 14, 12))
	margin.add_child(frame)
	var col := VBoxContainer.new()
	col.add_theme_constant_override("separation", 10)
	frame.add_child(col)
	_tabs = HBoxContainer.new()
	_tabs.add_theme_constant_override("separation", 8)
	col.add_child(_tabs)
	var row := HBoxContainer.new()
	row.size_flags_vertical = Control.SIZE_EXPAND_FILL
	row.add_theme_constant_override("separation", 4)
	col.add_child(row)
	_left = _leaf(row)
	_right = _leaf(row)


func _leaf(parent: Control) -> VBoxContainer:
	var p := PanelContainer.new()
	p.add_theme_stylebox_override("panel", OpenUi.panel(OpenUi.PAPER, 6, 20))
	p.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	parent.add_child(p)
	var scroll := ScrollContainer.new()
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	scroll.follow_focus = true
	p.add_child(scroll)
	var v := VBoxContainer.new()
	v.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	v.add_theme_constant_override("separation", 9)
	scroll.add_child(v)
	return v


func show_page(id: String) -> void:
	if id == "map":
		_screen.visible = false
		page = "map"
		_menus.open_journal(false, true)
		return
	page = id
	OpenUi.clear(_tabs)
	for p in PAGES:
		var b := OpenUi.button(p[1], show_page.bind(p[0]), 17)
		OpenUi.style_button(b, false, p[0] == id)
		_tabs.add_child(b)
		if p[0] == id: b.grab_focus.call_deferred()
	var gap := Control.new()
	gap.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_tabs.add_child(gap)
	_tabs.add_child(OpenUi.button("Close  (%s)" % Inputs.label("journal"), close, 15))
	OpenUi.clear(_left)
	OpenUi.clear(_right)
	call("_page_" + id)


# --- pages ------------------------------------------------------------------------------

func _page_notes() -> void:
	var story := Game.story as OpenStory
	var now := story.current()
	_left.add_child(OpenUi.title(str(now.title)))
	for q in OpenStory.QUESTS:
		if q[1] == now.title: _left.add_child(OpenUi.text(q[2], 15, OpenUi.FADED))
	_left.add_child(OpenUi.text(story.main_objective(), 17))
	_left.add_child(OpenUi.line())
	_left.add_child(OpenUi.title("Odd jobs", 19))
	var jobs: Array = story.side.journal()
	if jobs.is_empty(): _left.add_child(OpenUi.text("Nothing written down yet. People don't hang signs over their problems. They carry them, or they swear at them.", 15, OpenUi.FADED))
	for j in jobs:
		var t := OpenUi.text(("✓ " if j[2] else "• ") + j[0], 16, OpenUi.FADED if j[2] else OpenUi.INK)
		_left.add_child(t)
		_left.add_child(OpenUi.text(j[1], 14, OpenUi.FADED))
	_right.add_child(OpenUi.title("What I've found", 22))
	var any := false
	for w in ["floor", "street", "bridge"]:
		var rows := []
		for id in OpenWorks.FINDINGS[w]:
			if st().facts.has(id) and st().notes.any(func(n): return n[1] == id): rows.append(OpenWorks.FINDINGS[w][id].note)
		if rows.is_empty(): continue
		any = true
		_right.add_child(OpenUi.text(OpenWorks.TITLES[w], 16, OpenUi.GOLD))
		for r in rows: _right.add_child(OpenUi.text("• " + str(r), 15))
	if not any: _right.add_child(OpenUi.text("Blank, so far. Walk up to things. Look under them. %s shows what the eye misses." % Inputs.label("skill"), 15, OpenUi.FADED))
	_right.add_child(OpenUi.line())
	_right.add_child(OpenUi.title("Keys worth knowing", 19))
	for row in [["interact", "Talk, inspect, pick up"], ["skill", "Survey: slopes, water, hidden faults"], ["attack", "Swing: dig, or fight"], ["dash", "Dodge"], ["sprint", "Run"], ["time_speed", "Let time run faster"], ["build_mode", "Build with blocks, anywhere"], ["view_mode", "Through Lloyd's eyes"]]:
		_right.add_child(OpenUi.text("%s   %s" % [Inputs.label(row[0]), row[1]], 14, OpenUi.INK))


func _page_money() -> void:
	var s := st()
	_left.add_child(OpenUi.title("Accounts"))
	_left.add_child(OpenUi.text("In the purse: %d silver" % int(s.cash), 20))
	_left.add_child(OpenUi.text("Owed to Pell & Daughters: %d silver" % int(s.debt), 16, OpenUi.BAD))
	if not s.paid: _left.add_child(OpenUi.text("Next instalment: %d, by eight in the evening on day %d" % [int(s.get("instalment", 300)), int(s.get("due", 7))], 16))
	else: _left.add_child(OpenUi.text("First instalment: paid", 16, OpenUi.GOOD))
	_left.add_child(OpenUi.line())
	_left.add_child(OpenUi.title("Every evening", 19))
	var total := 0
	for r in OpenRules.daily_income(s):
		total += int(r[1])
		_left.add_child(OpenUi.text("+%d   %s" % [int(r[1]), r[0]], 15, OpenUi.GOOD))
	var bill := OpenRules.wage_bill(s)
	if bill > 0: _left.add_child(OpenUi.text("−%d   Wages for %d" % [bill, OpenRules.crew(s).size()], 15, OpenUi.BAD))
	_left.add_child(OpenUi.text("Comes to %+d a day" % (total - bill), 16))
	if int(s.orders) > 0: _left.add_child(OpenUi.text("%d household%s waiting for a warm floor. Two idle hands lay one a day, for 16 silver." % [int(s.orders), "" if int(s.orders) == 1 else "s"], 14, OpenUi.FADED))
	_left.add_child(OpenUi.line())
	_left.add_child(OpenUi.title("Prices at Vane's today", 19))
	for k in s.price: _left.add_child(OpenUi.text("%s   %.1f" % [OpenWorks.MATERIALS[k][0], float(s.price[k])], 14))
	_right.add_child(OpenUi.title("The ledger", 22))
	var rows: Array = s.ledger.duplicate()
	rows.reverse()
	if rows.is_empty(): _right.add_child(OpenUi.text("Day 1   +40   Tea", 15))
	for r in rows.slice(0, 40):
		var h := HBoxContainer.new()
		h.add_child(_cell("Day %d" % int(r[0]), 60, OpenUi.FADED))
		var what := _cell(str(r[1]), 0)
		what.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		h.add_child(what)
		h.add_child(_cell("%+d" % int(r[2]), 60, OpenUi.GOOD if int(r[2]) >= 0 else OpenUi.BAD))
		_right.add_child(h)


func _cell(t: String, width: float, c := OpenUi.INK) -> Label:
	var l := OpenUi.text(t, 14, c, false)
	l.custom_minimum_size.x = width
	return l


func _page_crew() -> void:
	var s := st()
	var crew := OpenRules.crew(s)
	_left.add_child(OpenUi.title("On the crew"))
	if crew.is_empty(): _left.add_child(OpenUi.text("Nobody. Walk up to someone standing about in the square and make them an offer.", 15, OpenUi.FADED))
	for k in crew:
		var f: Dictionary = OpenPeople.FOLK[k]
		var p: Dictionary = s.folk[k]
		_left.add_child(OpenUi.text("%s, %s" % [f.name, str(f.trade).to_lower()], 17))
		_left.add_child(OpenUi.text("%d silver a day • %s • %s • %d day%s with you" % [int(p.wage), _skill_word(float(p.skill)), _mood(float(p.morale)), int(p.days), "" if int(p.days) == 1 else "s"], 14, OpenUi.FADED))
		_left.add_child(OpenUi.text("“%s”" % f.say[3], 14))
		_left.add_child(OpenUi.button("Let %s go" % str(f.name).get_slice(" ", 0 if not str(f.name).begins_with("Old") else 1), func() -> void:
			OpenRules.dismiss(s, k)
			(get_tree().get_first_node_in_group("open_folk") as OpenFolk).refresh()
			show_page("crew"), 13))
	if not crew.is_empty():
		_left.add_child(OpenUi.line())
		_left.add_child(OpenUi.text("Wages at dusk: %d silver. Shift: seven to six. Rain slows them, a storm sends them home." % OpenRules.wage_bill(s), 14, OpenUi.FADED))
	_right.add_child(OpenUi.title("Looking for work", 22))
	for k in OpenPeople.FOLK:
		var f: Dictionary = OpenPeople.FOLK[k]
		if not f.has("ask") or bool(s.folk[k].crew): continue
		var why := OpenRules.can_hire(s, k)
		_right.add_child(OpenUi.text("%s, %s" % [f.name, str(f.trade).to_lower()], 16, OpenUi.INK if why == "" else OpenUi.FADED))
		_right.add_child(OpenUi.text("Asks %d a day. %s. %s" % [int(f.ask), _skill_word(float(s.folk[k].skill)).capitalize(), "Would come if asked." if why == "" else "Doesn't trust you yet."], 14, OpenUi.FADED))


func _skill_word(v: float) -> String:
	return "a master at it" if v >= 1.45 else "skilled" if v >= 1.15 else "steady" if v >= .95 else "learning"


func _mood(v: float) -> String:
	return "in good spirits" if v >= 80 else "content" if v >= 55 else "grumbling" if v >= 35 else "about to leave"


func _page_people() -> void:
	var s := st()
	_left.add_child(OpenUi.title("What they think of you"))
	_left.add_child(OpenUi.text("The estate as a whole: %s" % OpenPeople.tier_name(float(s.rep)), 16))
	var rows := OpenPeople.FOLK.keys().filter(func(k): return bool(s.folk[k].met))
	rows.sort_custom(func(a, b): return float(s.folk[a].op) > float(s.folk[b].op))
	if rows.is_empty(): _left.add_child(OpenUi.text("You haven't spoken to anyone yet. They're not sorry.", 15, OpenUi.FADED))
	for i in rows.size():
		var k: String = rows[i]
		var f: Dictionary = OpenPeople.FOLK[k]
		var leaf := _left if i < 9 else _right
		var h := HBoxContainer.new()
		var n := _cell("%s" % f.name, 0)
		n.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		h.add_child(n)
		var op := float(s.folk[k].op)
		h.add_child(_cell(OpenPeople.tier_name(op), 90, OpenUi.BAD if op < -25 else OpenUi.FADED if op < 15 else OpenUi.GOOD))
		leaf.add_child(h)
		leaf.add_child(OpenUi.text(str(f.trade), 13, OpenUi.FADED))
	if rows.size() < 10:
		_right.add_child(OpenUi.title("How it works", 20))
		_right.add_child(OpenUi.text("Each person keeps their own count. Do right by one of them and word gets about, a little. Pay on time. Finish what you start. Break fewer fiddles.", 15))
		_right.add_child(OpenUi.text("Despised, tolerated, respected, trusted, beloved. Better opinions mean more people willing to work for you, better terms, and fewer things thrown.", 15, OpenUi.FADED))
