extends OpenTown
## Lloyd's room for the novel campaign: the same room as the open slice's
## (mirror, wardrobe, a desk under unopened letters), with the creditors' red
## seizure notices pasted on everything instead of auction tags.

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


func _process(_delta: float) -> void:
	pass


func _exit_tree() -> void:
	pass
