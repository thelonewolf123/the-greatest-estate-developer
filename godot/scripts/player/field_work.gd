extends RefCounted
const Creature = preload("res://scripts/world/estate_creature.gd")

static func nearby(player: Node3D, radius: float) -> Array:
	var list := []
	for item in player.get_tree().get_nodes_in_group("field_pickups"):
		if item.available() and item.global_position.distance_to(player.global_position) <= radius:
			list.append(item)
	list.sort_custom(func(a,b): return player.global_position.distance_squared_to(a.global_position) < player.global_position.distance_squared_to(b.global_position))
	return list

static func survey(player: Node3D) -> void:
	var origin := player.global_position
	Events.surveyed.emit(origin)
	var radius := 10.0 + 10*Powers.rank("survey")
	var ahead: Vector3 = origin + player.facing()*10
	var grade := 10.0*(Game.height_at(ahead.x,ahead.z)-Game.height_at(origin.x,origin.z))
	var items := nearby(player,radius)
	for enemy in player.get_tree().get_nodes_in_group("enemies"):
		if enemy.hp > 0 and enemy.global_position.distance_to(origin) < radius and (Powers.rank("survey") >= 2 or player._clear_shot(enemy)):
			enemy.surveyed_until = Time.get_ticks_msec()+9000
	var root := Node3D.new()
	player.get_parent().add_child(root)
	if Game.mode == "novel":
		var street := player.get_tree().get_first_node_in_group("first_street")
		if street:
			for key in street.points:
				var point: Vector3 = street.points[key].global_position
				if point.distance_to(origin) > radius*2: continue
				var clue := Label3D.new()
				clue.text = Neighbourhood.DISCOVERIES[key][2]
				clue.billboard = BaseMaterial3D.BILLBOARD_ENABLED
				clue.no_depth_test = true
				clue.modulate = Color("ffda94")
				clue.font_size = 32
				root.add_child(clue)
				clue.global_position = point+Vector3.UP*2.2
	for item in items.slice(0,12):
		var label := Label3D.new()
		label.text = "%s  ·  %dm" % [item.display_name,roundi(origin.distance_to(item.global_position))]
		label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		label.no_depth_test = Powers.rank("survey") >= 2
		label.modulate = Color("#83f2ff")
		label.fixed_size = true
		label.pixel_size = .0013
		root.add_child(label)
		label.global_position = item.global_position + Vector3.UP*1.1
	for i in 11:
		var point: Vector3 = origin + player.facing()*i
		var peg := MeshInstance3D.new()
		var shape := BoxMesh.new()
		shape.size = Vector3(.065,.45,.065)
		peg.mesh = shape
		var material := StandardMaterial3D.new()
		material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		material.albedo_color = Color("#ffc076" if absf(grade)>15 else "#67f6dc")
		peg.material_override = material
		root.add_child(peg)
		peg.global_position = Vector3(point.x,Game.height_at(point.x,point.z)+.23,point.z)
	var tween := root.create_tween()
	tween.tween_interval(4)
	tween.tween_callback(root.queue_free)
	Events.toast.emit("Survey • %.1f%% grade over 10 m • %d finds" % [grade,items.size()])

static func summon(player: Node3D) -> bool:
	var p := Powers.stats()
	var project: bool = Game.story != null and Game.story.can_work("burst")
	var companion: String = p.companion
	if project: companion = "Ppodong" if Game.story.current().id == "avenue" else "Bangul"
	var hamster := companion == "Ppodong"
	if not project and hamster and Powers.available() < 1:
		Events.toast.emit("A seed pair costs 1 spare RP")
		return false
	if not hamster and not p.snake:
		return false
	var found := nearby(player,10.0+Powers.rank("design")*3)
	var targets := []
	for item in found:
		if not project and item.kind in ["clay","coal"]:
			targets.append(item)
	var enemies := []
	for enemy in player.get_tree().get_nodes_in_group("enemies"):
		if enemy.hp>0 and player.global_position.distance_to(enemy.global_position)<8:
			enemies.append(enemy)
	if not project and enemies.is_empty() and targets.is_empty():
		Events.toast.emit("Move closer to a deposit or wild ant")
		return false
	if hamster:
		if not project: p.rp -= 1 # The road contract provides the seeds.
	elif not Game.spend_mana(18):
		Events.toast.emit("Bangul needs 18 mana")
		return false
	var summon_node := Creature.new()
	player.get_parent().add_child(summon_node)
	summon_node.build(companion)
	var at: Vector3 = player.global_position + player.facing()*2.5
	if project:
		at = Game.story.work_point()
		Game.story.work("burst")
	if hamster and Crowd.here: Crowd.here.react("summon",at)
	summon_node.global_position = Vector3(at.x,Game.height_at(at.x,at.z),at.z)
	summon_node.scale = Vector3.ONE*.13
	var tw := summon_node.create_tween()
	tw.tween_property(summon_node,"scale",Vector3.ONE*(1.45 if hamster else 1.25),.32).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	for item in targets.slice(0,Powers.rank("design")+2):
		tw.tween_property(summon_node,"global_position",item.global_position,.33)
		tw.tween_callback(func():
			if is_instance_valid(item) and item.available() and is_instance_valid(player):
				item.collect(player))
	for enemy in enemies:
		enemy.take_hit((20 if hamster else 38) * Powers.multiplier(),"physical",player.global_position)
	tw.tween_interval(.85)
	tw.tween_property(summon_node,"scale",Vector3.ONE*.08,.3)
	tw.tween_callback(summon_node.queue_free)
	return true
