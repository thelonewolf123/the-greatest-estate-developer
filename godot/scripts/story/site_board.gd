class_name SiteBoard
extends CanvasLayer

var box: VBoxContainer
var key := ""
var kind := ""
var design := {}
var inspect := false
var specialty := 0
var price := 1
var show_room := 1
var note := ""
var mouse: int

func _ready() -> void:
	add_to_group("site_board")
	layer = 110
	process_mode = Node.PROCESS_MODE_ALWAYS
	hide()
	var shade := ColorRect.new()
	shade.color = Color("071318cf")
	shade.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(shade)
	var center := CenterContainer.new()
	center.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	shade.add_child(center)
	var panel := PanelContainer.new()
	var style := StyleBoxFlat.new()
	style.bg_color = Color("11262c")
	style.set_corner_radius_all(12)
	style.set_content_margin_all(18)
	panel.add_theme_stylebox_override("panel",style)
	center.add_child(panel)
	var scroll := ScrollContainer.new()
	var fit := func() -> void: scroll.custom_minimum_size = Vector2(780,550).min(get_viewport().get_visible_rect().size-Vector2(48,48))
	fit.call()
	get_viewport().size_changed.connect(fit)
	scroll.follow_focus = true
	panel.add_child(scroll)
	box = VBoxContainer.new()
	box.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	scroll.add_child(box)

func offer(id: String, e: Dictionary) -> bool:
	if visible: return true
	if id == "warrant":
		if e.stage != 2 or e.district.get("training","") != "": return false
	elif id == "orders":
		if e.stage != 2 or e.has("sale"): return false
	elif EstateLife.WORKS.has(id):
		inspect = e.stage == Game.Estate.plan(id).size()-1
		if not inspect and (e.stage != EstateLife.START[id] or e.works.has(id)): return false
		if inspect and e.works.get(id,{}).has("score"): return false
		kind = EstateLife.WORKS[id]
		design = e.works.get(id,{}).get("design",EstateLife.SAFE[kind]).duplicate()
	else: return false
	key = id
	note = ""
	if id == "ondol" and not inspect:
		design.bed = 0
		note = "The soil sample came up wet. What will keep water out of the channels?"
	mouse = Input.mouse_mode
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	get_tree().paused = true
	show()
	refresh()
	return true

func line(t: String, gold := false) -> void:
	var l := Label.new()
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.text = t
	l.add_theme_color_override("font_color",Color("ffdb94") if gold else Color("c8e5e3"))
	l.add_theme_font_size_override("font_size",20 if gold else 16)
	box.add_child(l)

func button(t: String, act: Callable) -> Button:
	var b := Button.new()
	b.text = t
	b.pressed.connect(act)
	b.custom_minimum_size.y = 36
	var primary := act == Callable(self,"accept")
	var style := StyleBoxFlat.new()
	style.set_corner_radius_all(5)
	style.bg_color = Color("eec680") if primary else Color("214047")
	b.add_theme_stylebox_override("normal",style)
	var hover := style.duplicate() as StyleBoxFlat
	hover.bg_color = Color("ffe2a7") if primary else Color("30585c")
	b.add_theme_stylebox_override("hover",hover)
	if primary:
		b.add_theme_color_override("font_color",Color("102428"))
		b.add_theme_color_override("font_focus_color",Color("102428"))
		b.add_theme_color_override("font_hover_color",Color("102428"))
	b.add_theme_font_size_override("font_size",17)
	box.add_child(b)
	return b

func refresh(focus := 0) -> void:
	for c in box.get_children():
		box.remove_child(c)
		c.queue_free()
	var e: Dictionary = Sim.world.flags.estate
	if key == "warrant":
		line("FIRST COMMISSION    /    Put your degree to work",true)
		line("The next customers are waiting. You can teach one technique before the crews leave the manor.")
		line("Choose a permanent benefit. Both choices finish a room today.")
		button("Teach   ›   "+["Batch cutting","Weatherproof joints"][specialty],cycle.bind("training",2,0))
		line("Cut matching stones together. Crews install one extra floor each shift." if specialty == 0 else "Protect the tavern and avenue from rain. Existing damage still needs repair.",true)
		line("You already sealed the tavern. This would protect the road too." if e.district.found.has("clay") else "Search behind the tavern for sealing clay if you choose speed.")
		button("Give the crew their instructions",accept)
	elif key == "orders":
		line("MODEL ROOM    /    100 neighbours    ·    Trust %+d" % e.trust,true)
		line("Your first heated floor scored %d/100. Let visitors try it to win more orders. Higher prices bring more silver per house." % e.works.get("ondol",{}).get("score",75))
		button("Price   ›   "+["Neighbour discount","Fair rate","Premium   ·   −5 trust"][price],cycle.bind("price",3,0))
		button("Pitch   ›   "+["Brochures only","Live heating demonstration   ·   8 silver"][show_room],cycle.bind("show",2,1))
		var sale := EstateLife.quote(e,price,show_room)
		line(EstateLife.summary({"sale":sale}),true)
		line("Each finished room brings in %d silver before 11 in materials and wages. The soldiers can start once assigned." % sale.unit)
		if sale.advance:
			line("%d silver collected early to cover construction will come off final bills." % sale.advance)
		button("Take deposits and sign",accept)
	else:
		line(("FIELD TEST" if inspect else "DRAWING BOARD")+"    /    "+kind.capitalize(),true)
		line("Cycle a detail to change it. Safety needs 55. Quality 85 earns extra trust. A failed field test costs 3 silver and 15 trust once.")
		var i := 0
		for field in OpenWorks.OPTIONS[kind]:
			var opt: Array = OpenWorks.OPTIONS[kind][field]
			var value: Array = opt[1][int(design[field])]
			var b := button(opt[0]+"   ›   "+value[0],cycle.bind(field,opt[1].size(),i))
			b.tooltip_text = value[1]
			if inspect and kind == "floor" and field == "spacing":
				b.disabled = true
				b.text += "   ·   already dug"
			i += 1
		var a := EstateLife.test(kind,design)
		if kind == "floor":
			line("Over 22 hours costs one installation per shift. Below 80 quality, rain can seep in unless you find sealing clay.")
		var stats := PackedStringArray()
		for row in a.measures:
			stats.append("%s %d" % [row[1],row[2]])
		line("   ·   ".join(stats))
		line("Quality %d   ·   %.1f hours   ·   %d silver extra" % [a.score,a.hours,extra(a)],true)
		for row in a.measures:
			if row[2] == a.worst and a.worst < OpenWorks.PASS:
				note = "%s failed. %s Adjust it or restore the safe plan." % [row[1],row[3]]
				break
		line(note if note != "" else ("Unsafe. Adjust the lowest score or restore the safe plan." if a.worst < OpenWorks.PASS else "Ready. "+("Flue clear. Watch the smoke rise." if kind == "floor" and inspect else "")))
		if kind != "floor" or inspect: button("Restore safe plan",reset_plan)
		elif int(design.bed) == 0: line("Try cycling Under the channels. A dry bed stops heat escaping into mud.")
		button(("Light the test fire" if kind == "floor" else "Run field test") if inspect else "Mark out this design",accept)
	button("Back to site   ·   Esc",close)
	var buttons := box.find_children("*","Button",false,false)
	if buttons[focus].disabled: focus += 1
	buttons[focus].grab_focus()

func extra(a: Dictionary) -> int:
	var discount := 2 if Sim.world.flags.estate.district.found.has("plans") else 0
	return clampi(ceili((a.cost-EstateLife.test(kind,EstateLife.SAFE[kind]).cost)/5.0)-discount,0,5)

func reset_plan() -> void:
	var spacing := int(design.get("spacing",1))
	design = EstateLife.SAFE[kind].duplicate()
	if inspect and kind == "floor":
		design.spacing = spacing
		if spacing == 2: design.firebox = 1
	note = ""
	refresh()

func cycle(field: String, count: int, focus: int) -> void:
	note = ""
	match field:
		"training": specialty = 1-specialty
		"price": price = (price+1)%count
		"show": show_room = 1-show_room
		_:
			design[field] = (int(design[field])+1)%count
			note = OpenWorks.OPTIONS[kind][field][1][design[field]][1]
	refresh(focus)

func accept() -> void:
	var e: Dictionary = Sim.world.flags.estate
	if key == "ondol" and not inspect and int(design.bed) == 0:
		note = "Choose a dry base before digging."
		refresh(4)
		return
	if key == "warrant":
		e.district.training = ["Batch cutting","Weatherproof joints"][specialty]
		Events.toast.emit("Crew trained · "+e.district.training)
	elif key == "orders":
		e.sale = EstateLife.quote(e,price,show_room)
	elif inspect:
		var a := EstateLife.test(kind,design)
		if a.worst < OpenWorks.PASS:
			if not e.history.has(key+"_failed"):
				Game.Estate.transact(e,0,3)
				EstateLife.remember(e,key+"_failed",-15,"They had to rebuild the "+kind+".")
				Game.save()
				if Crowd.here: Crowd.here.react("complain",Game.story.work_point())
			refresh()
			return
		Game.Estate.transact(e,0,extra(a))
		e.works[key] = {"design":design,"score":a.score,"hours":a.hours}
	else:
		e.works[key] = {"design":design}
	close()
	Game.story.work("stake")

func close() -> void:
	hide()
	get_tree().paused = false
	Input.mouse_mode = mouse

func _input(event: InputEvent) -> void:
	if visible and event.is_action_pressed("ui_cancel"):
		get_viewport().set_input_as_handled()
		close()
