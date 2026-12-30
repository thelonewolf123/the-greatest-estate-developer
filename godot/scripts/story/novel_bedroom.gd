extends OpenTown
## Lloyd's room for the novel campaign: the same room as the open slice's
## (mirror, wardrobe, a desk under unopened letters), with the creditors' red
## seizure notices pasted on everything instead of auction tags.

var notices := {}

func _ready() -> void:
	name = "NovelBedroom"
	_bedroom()


func _tag(root: Node3D, at: Vector3, _number: String, yaw := 0.0) -> void:
	var paper := MeshInstance3D.new()
	var q := QuadMesh.new()
	q.size = Vector2(.24, .32)
	paper.mesh = q
	var m := StandardMaterial3D.new()
	m.albedo_color = Color("b8241f")
	m.emission_enabled = true
	m.emission = Color("b8241f")
	m.emission_energy_multiplier = .18
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	paper.material_override = m
	paper.position = at
	paper.rotation = Vector3(0, yaw, randf_range(-.08, .08))
	root.add_child(paper)
	var l := Label3D.new()
	l.text = "SEIZED\n\nby order of the\ncreditors of\nHouse Frontera"
	l.font_size = 22
	l.pixel_size = .0011
	l.outline_size = 0
	l.modulate = Color("fff0e4")
	l.position = at + Vector3(sin(yaw), 0, cos(yaw)) * .004
	l.rotation.y = yaw
	l.visibility_range_end = 12
	root.add_child(l)
	notices[_number] = [paper,l]


func _process(_delta: float) -> void:
	if not Game.story or not Sim.world: return
	var e: Dictionary = Sim.world.flags.estate
	var read := 4 if e.done.has("road") else 0
	if Game.story.current().get("id","") == "road": read = 3 if e.stage else int(e.count)
	for id in notices:
		var n := ["20","24","23","22"].find(id)
		var shown: bool = e.debt > 0 and not e.done.has("return") and (n < 0 or n >= read)
		for item in notices[id]: item.visible = shown


func _exit_tree() -> void:
	pass
