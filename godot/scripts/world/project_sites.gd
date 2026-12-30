extends Node3D

# Reconstruct each site from the simulation so reloads never duplicate props.
var previous := ""
var crew: Array[CreatureModel] = []
var ground := Node3D.new()
var fitted := 0
var plates := {}
var focus := Node3D.new()
var dug := "[]"                               ## where the land is open, as it was last drawn

func _ready() -> void:
	name = "EstateProjects"
	# Project rewards can settle on the same frame as a camera cut.
	# Read the frozen clock while paused so the film shows the finished site.
	process_mode = Node.PROCESS_MODE_ALWAYS
	add_child(ground)
	add_child(focus)
	Events.project_worked.connect(_on_worked)
	for i in 4:
		var worker := CreatureModel.new()
		worker.process_mode = Node.PROCESS_MODE_PAUSABLE
		add_child(worker)
		worker.setup(People.passerby(20+i,"man"),0.0)
		worker.play("Walk")
		# Moved every frame from simulation time, not by physics.
		worker.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
		crew.append(worker)
	for side in [-1,1]:
		for axis in [-1,1]:
			box(focus,Vector3(.55*side,.14,.55*axis),Vector3(.25,.04,.05),"ffc654")
			box(focus,Vector3(.65*side,.14,.45*axis),Vector3(.05,.04,.25),"ffc654")

## Feedback for one press of work, so each board and trench lands with weight.
func _on_worked(key: String, stage: int, _count: int, at: Vector3) -> void:
	var kind := str(Game.Estate.plan(key)[stage][0])
	var text := str(Game.Estate.plan(key)[stage][1])
	if kind == "attack":
		Events.sfx.emit("dig", at)
		Juice.burst(self, at + Vector3.UP * .1, Color("7a4a2c"), 18, 3.5, .07, .6, .9)
		Juice.dust_ring(self, at, .7)
	elif text.begins_with("Ask Javier") or text.begins_with("Direct Javier"):
		Events.sfx.emit("slice", at)
		Juice.burst(self, at + Vector3(-1.6, .6, -.4), Color("e2b47e"), 26, 4.0, .05, .8, 1.0)
	else:
		Events.sfx.emit("place", at)
		Juice.dust_ring(self, at, .45)
	if Game.player and Game.player.camera_rig:
		Game.player.camera_rig.shake(.08 if kind == "attack" else .04)


func box(root: Node3D, p: Vector3, size: Vector3, color: String) -> MeshInstance3D:
	var instance := MeshInstance3D.new()
	var shape := BoxMesh.new()
	shape.size = size
	instance.mesh = shape
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(color)
	instance.material_override = mat
	instance.position = p
	root.add_child(instance)
	return instance


func _process(_delta: float) -> void:
	if not Sim.world or not Sim.world.flags.has("estate"): return
	var e: Dictionary = Sim.world.flags.estate
	if fitted != int(e.floors):
		var buildings: Array = Game.world.meta.buildings.filter(func(b): return b[0] == "home")
		var capacity := Neighbourhood.LOCAL_LIMIT if Game.mode == "novel" else buildings.size()
		for count in range(fitted,mini(e.floors,capacity)):
			if not buildings.is_empty():
				var b: Array = buildings[count % buildings.size()]
				var wing := floori(count/float(buildings.size()))
				var room := Node3D.new()
				add_child(room)
				room.position = Vector3(b[1],Game.height_at(b[1],b[2]),b[2])
				room.rotation.y = float(b[5])*PI/2
				if Game.mode == "novel" and count < e.district.homes.size():
					var home: Dictionary = e.district.homes[count]
					var door := Vector3(.8,1.5,float(b[4])*.5+.12)
					if not plates.has(home.address):
						EstateSkin.put(room,"lantern",Transform3D(Basis.IDENTITY,door),32)
						var plaque := Label3D.new()
						plaque.text = "Nº %d · Heated rooms" % home.address
						plaque.position = door+Vector3(0,.55,.15)
						plaque.font_size = 24
						plaque.modulate = Color("ffda94")
						plaque.billboard = BaseMaterial3D.BILLBOARD_ENABLED
						plaque.visibility_range_end = 6
						room.add_child(plaque)
						plates[home.address] = plaque
					plates[home.address].text += "\n%d · %s" % [home.room,home.family]
				for j in 8:
					box(room,Vector3([0,-2.15,2.15][wing],.08,.2+j*.4),Vector3(2.11,.04,.38),"b87544" if j%2 else "c68950")
		fitted = int(e.floors)
	var q: Dictionary = Game.story.current()
	var key := str(q.get("id",""))
	var count := int(e.get("count", 0))
	var leak := str(e.get("district",{}).get("fault",""))
	var signature := key + "/" + str(int(e.stage)) + "/" + str(count) + leak
	if previous != signature:
		previous = signature
		if Game.mode == "novel":
			_novel_sites(e,key)
			_opening(e,key)
		focus.visible = q.get("type") == "project"
		if focus.visible: focus.position = Game.story.work_point()
		for k in Game.Estate.COST:
			var last: int = Game.Estate.plan(k).size()
			var stage := last if e.done.has(k) else (int(e.stage) if key == k else 0)
			var reps := count if key == k and not e.done.has(k) else 0
			var old := ground.get_node_or_null(NodePath(k))
			if old:
				if old.get_meta("fault","") == leak and old.get_meta("stage") == stage and int(old.get_meta("count", 0)) == reps: continue
				ground.remove_child(old)
				old.queue_free()
			if stage == 0: continue
			var root := Node3D.new()
			root.name = k
			root.set_meta("stage",stage)
			root.set_meta("fault",leak)
			root.set_meta("count",reps)
			ground.add_child(root)
			root.position = Game.world.place_position(Data.quests[Data.quest_index(k)].at)
			match k:
				"ondol": EstateWorks.heating(root,stage,reps)
				"avenue": EstateWorks.road(root,stage)
				"shield": EstateWorks.tunnel(root,stage)
	for i in crew.size():
		var actor := crew[i]
		var at := Vector3.ZERO
		var leg := fposmod(Sim.smooth_tick()*.14+i*2.7,12.0)
		var travel := absf(leg-6)-3
		var side := -1 if i%2 else 1
		if key in ["avenue","shield","crew","footing","seal","drain","reservoir","span","flow"]:
			at = Game.world.place_position(q.at)+Vector3(travel+i*2-3,0,side*2.6)
		elif e.workers and e.shift == "On shift":
			if e.done.has("friends" if Game.mode == "novel" else "return") and i*3 >= e.builders:
				at = Vector3(269+travel,23,-72+side*2.5)
			else:
				at = Vector3(-48+travel,6,23+side*(i+1))
		actor.visible = at != Vector3.ZERO and Game.player.global_position.distance_squared_to(at)<4900
		actor.set_paused(not actor.visible)
		if actor.visible:
			actor.play("Work" if e.remaining>0 else "Walk")
			at.y = Game.height_at(at.x,at.z)
			actor.position = at
			actor.rotation.y = PI/2 if leg>6 else -PI/2

## Where Lloyd stands while he works at a place, and where the story puts its people, measured from its middle.
func _marks(id: String) -> Array:
	var list := []
	for q: Dictionary in Data.quests:
		if q.type != "project" or q.at != id: continue
		var plan: Array = Game.Estate.plan(q.id)
		for step: Array in plan:
			for i in Game.Estate.step_count(step): list.append(Game.Estate.step_offset(q.id,step,i))
	for person: Dictionary in Data.raw.get("npcs", {}).values():
		for e: Dictionary in person.get("appears", []):
			if e.at == id and e.has("offset"): list.append(Vector2(e.offset[0], e.offset[1]))
	return list


# Late campaign landmarks. Only rebuild a site when the work that changes it moves on.
func _novel_sites(e: Dictionary, active: String) -> void:
	var bare := []                                  # no grass grows through a floor
	var holes := []
	for id: String in EstateSteps.JOBS:
		var at: Vector3 = Game.world.place_position(id)
		var state := EstateSteps.state_of(id, e, active)
		var look := EstateSteps.look(id, e, active)
		bare.append_array(EstateSteps.bare(id, state, e, at))
		holes.append_array(EstateSteps.holes(id, e, active, at))
		var node_name := "novel_"+id
		var old := ground.get_node_or_null(NodePath(node_name))
		if old:
			if old.get_meta("state") == state and old.get_meta("look") == look: continue
			ground.remove_child(old)
			old.queue_free()
		var root := Node3D.new()
		root.name = node_name
		root.set_meta("state",state)
		root.set_meta("look",look)
		ground.add_child(root)
		root.position = at
		EstateSteps.site(id,state,root,e,active)
		EstateSkin.wall_in(root,_marks(id))
	var traces := EstateTraces.now(e, active)
	var lying := ground.get_node_or_null(^"novel_traces")
	if lying == null or lying.get_meta("look") != str(traces):
		if lying:
			ground.remove_child(lying)
			lying.queue_free()
		lying = Node3D.new()
		lying.name = "novel_traces"
		lying.set_meta("look",str(traces))
		ground.add_child(lying)
		for left: Array in traces: EstateTraces.lay(lying,left[0],left[1],left[2])
	if str(holes) != dug:
		dug = str(holes)
		EstateSteps.open_ground(holes)
	var grass := Game.world.get_node_or_null("Grass") as Grass
	if grass: grass.set_clear_rects(bare,"works")

# Physical evidence survives loading part way through a job.
func _opening(e: Dictionary, key: String) -> void:
	var old := ground.get_node_or_null("FirstJob")
	if old:
		ground.remove_child(old)
		old.queue_free()
	if key not in ["road","contract","ondol","span","drill"]: return
	var props := Node3D.new()
	props.name = "FirstJob"
	ground.add_child(props)
	var base: Vector3 = Game.world.place_position(Game.story.current().at)
	match key:
		"road":
			# The first envelope lies under the wardrobe until Lloyd reads it.
			if not e.stage and not e.count:
				EstateSkin.put(props,"letters",Transform3D(Basis.IDENTITY,Vector3(3.85,9.63,-89.1)),14)
			var read := 3 if e.stage else int(e.count)
			for i in read:
				EstateSkin.put(props,"letters",Transform3D(Basis(Vector3.UP,float(i)*.35),Vector3(12.4,10.35+.014*i,-94.0)),15)
		"contract":
			if e.stage == 1:
				EstateSkin.put(props,"ledger",Transform3D(Basis.IDENTITY,base+Vector3(.9,.07,0)),18)
		"ondol":
			if e.stage == 0: EstateSkin.put(props,"ondol_spoil",Transform3D(Basis.IDENTITY,base+Vector3(0,.03,-4)),28)
			if e.stage < 4 or e.count == 0:
				EstateSkin.put(props,"hay_heap",Transform3D(Basis.IDENTITY.scaled(Vector3(.19,.22,.19)),base+Vector3(1.52,1.31,.9)),24)
		"drill":
			if e.stage == 2: EstateSkin.put(props,"bucket",Transform3D(Basis.IDENTITY,base+Vector3(.8,0,3)),22)
		"span":
			if e.stage != 1: return
			var step: Array = Game.Estate.plan("span")[1]
			for i in int(e.count):
				var off: Vector2 = Game.Estate.step_offset("span",step,i)
				var at := base+Vector3(off.x,0,off.y)
				at.y = Game.height_at(at.x,at.z)
				box(props,at+Vector3(.4,.48,0),Vector3(.08,.96,.08),"b98554")
				box(props,at+Vector3(.4,.9,0),Vector3(.3,.12,.1),"ffbe56")
