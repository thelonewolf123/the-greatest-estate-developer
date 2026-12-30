extends Node3D

# Interactions on the way to the tavern. No timer or random encounter can
# remove a discovery before the player has a chance to investigate.
const MODELS := {"clay":"clay_heap","plans":"show_books_a","cart":"handcart_sacks"}
const BANTER := {
	"clay":["That is a remarkable amount of mud, my lord.","It’s waterproofing. The boots are a field test."],
	"plans":["The mason left a receipt in that book.","Then let’s learn from his mistakes. Especially the expensive ones."],
	"cart":["The carter says he owes you a favour.","Excellent. Can he carry the national debt?"],
	"repair":["You went back. Nobody had to ask.","Of course. Have you seen what a refund costs?"],
	"nest":["The chimney already has a tenant.","Evicted. And not one copper of rent in three months."],
	"miss":["The ground you want is over there.","That was a warning shot."],
	"premium":["They’re counting their coins twice.","I count mine three times. It’s a fine habit."],
	"gift":["You left the invoice blank.","The baby was sleeping. I didn’t want to wake her with arithmetic."],
	"heat":["Are you waiting for a verdict?","I’m waiting for the old lady to give me my chair back."]
}

var points := {}
var timer := 0.0
var fault := ""
var level := -1
var waiting: Array[String] = []
var cooldown := 0.0
var last_floors := -1
var repair_site: Node3D
var decorations := Node3D.new()

func _ready() -> void:
	name = "FirstStreet"
	add_to_group("first_street")
	add_child(decorations)
	Events.project_worked.connect(_worked)

func _spot(place: String, offset: Vector2) -> Vector3:
	var at: Vector3 = Game.world.place_position(place)+Vector3(offset.x,0,offset.y)
	at.y = Game.height_at(at.x,at.z)
	return Ways.room(at,2.0)

func _marker(key: String, at: Vector3, label: String, model: String) -> Node3D:
	var root := Node3D.new()
	root.name = key
	add_child(root)
	root.global_position = at
	var item := EstateSkin.put(root,model,Transform3D.IDENTITY,44)
	if item and key == "cart": item.rotation.z = .22
	var beacon := Label3D.new()
	beacon.text = "◆"
	beacon.font_size = 46
	beacon.modulate = Color("80ebd2")
	beacon.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	beacon.position.y = 1.65
	beacon.visibility_range_end = 18
	root.add_child(beacon)
	var use := Interactable.new()
	use.prompt_text = ("Hold · " if key in ["repair","cart"] else "")+label
	use.priority = 1
	use.require_facing = false
	use.radius = 1.9
	use.hold_time = .65 if key in ["cart","repair"] else 0.0
	use.interacted.connect(_use.bind(key))
	root.add_child(use)
	return root

func quip(id: String) -> void:
	var d: Dictionary = Sim.world.flags.estate.district
	if d.quips.has(id) or id in waiting: return
	waiting.append(id)

func _worked(key: String, stage: int, count: int, _at: Vector3) -> void:
	if key == "road" and stage == 0:
		var e: Dictionary = Sim.world.flags.estate
		Events.toast.emit(["Wardrobe seized · Who do we owe?","%d silver owed · %d in hand" % [e.debt,e.cash],"Even the bed · Check the mirror"][count])
	if key == "contract" and stage == 1: Events.toast.emit("Damp clay · The floor needs a dry gravel bed")
	if key == "ondol" and stage == 4 and count == 0: quip("nest")
	if key == "orders" and stage == 0: quip("heat")
	if key == "orders" and stage == 2 and Sim.world.flags.estate.get("sale",{}).get("price",1) == 2: quip("premium")

func _use(_player: Node3D, key: String) -> void:
	var e: Dictionary = Sim.world.flags.estate
	if key == "repair":
		if e.district.fault == "": return
		Neighbourhood.repair(e)
		Events.toast.emit("Repairs complete · +4 trust · Crew back at work")
	else:
		if e.district.found.has(key): return
		Neighbourhood.discover(e,key)
		Events.toast.emit(Neighbourhood.DISCOVERIES[key][3])
		points[key].queue_free()
		points.erase(key)
	quip(key)
	Events.sfx.emit("quest",Game.player.global_position)
	Game.save()
	timer = 0

func _process(dt: float) -> void:
	timer -= dt
	cooldown -= dt
	if timer > 0 or Game.player == null or Sim.world == null: return
	timer = .4
	var e: Dictionary = Sim.world.flags.estate
	var d: Dictionary = e.district
	if not waiting.is_empty() and cooldown <= 0 and not Game.player.input_locked:
		var sub := get_tree().get_first_node_in_group("subtitles")
		if not sub or not sub.is_busy():
			var id: String = waiting.pop_front()
			d.quips[id] = true
			cooldown = 10
			Events.subtitles_requested.emit(Data.resolve_lines([{"s":"Javier","t":BANTER[id][0]},{"s":"Lloyd","t":BANTER[id][1]}]))
	if not e.done.has("hall"): return
	for key in Neighbourhood.DISCOVERIES:
		if d.found.has(key) or points.has(key): continue
		var def: Array = Neighbourhood.DISCOVERIES[key]
		points[key] = _marker(key,_spot(def[0],def[1]),def[2],MODELS[key])
	if fault != d.fault:
		fault = d.fault
		if is_instance_valid(repair_site): repair_site.queue_free()
		if fault != "":
			var hearth := fault == "ondol"
			var place: String = Data.quests[Data.quest_index(fault)].at
			repair_site = _marker("repair",_spot(place,Vector2(1.6,1.4) if hearth else Vector2(10,0)),
				"Reseal the wet hearth" if hearth else "Clear the blocked ditch","clay_heap" if hearth else "wheelbarrow_earth")
			Events.toast.emit("Rain in the tavern flue · Return to the hearth" if hearth else "Flooded road · Clear the ditch to resume deliveries")
	if last_floors >= 0 and e.floors > last_floors and e.floors <= d.homes.size():
		Events.toast.emit("%s’s floor is warm · %d homes heated" % [d.homes[int(e.floors)-1].family,e.floors])
	last_floors = e.floors
	var next := Neighbourhood.milestone(e)
	if next != level:
		level = next
		for child in decorations.get_children(): child.queue_free()
		var lane: Vector3 = Game.world.place_position("lane")
		if level >= 1: EstateSkin.put(decorations,"firewood",Transform3D(Basis.IDENTITY,_spot("pub",Vector2(-2,2))),35)
		if level >= 2:
			for side in [-1,1]:
				EstateSkin.put(decorations,"street_lantern",Transform3D(Basis.IDENTITY,_spot("lane",Vector2(4*side,4))),55)
		if level >= 3: EstateSkin.put(decorations,"pennants",Transform3D(Basis.IDENTITY,lane+Vector3.UP*4),80)
