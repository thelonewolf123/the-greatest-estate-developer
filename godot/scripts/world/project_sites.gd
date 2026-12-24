extends Node3D

# Reconstruct each site from the simulation so reloads never duplicate props.
var previous := ""
var crew: Array[CreatureModel] = []
var ground := Node3D.new()
var fitted := 0
var focus := Node3D.new()

func _ready() -> void:
	name = "EstateProjects"
	# Project rewards can settle on the same frame as a camera cut.
	# Read the frozen clock while paused so the film shows the finished site.
	process_mode = Node.PROCESS_MODE_ALWAYS
	add_child(ground)
	add_child(focus)
	for i in 4:
		var worker := CreatureModel.new()
		worker.process_mode = Node.PROCESS_MODE_PAUSABLE
		add_child(worker)
		worker.setup("res://assets/models/citizens/citizen_human.glb",1.7,{"Tunic":"=#406175" if i%2 else "=#a67940"})
		worker.play("Walk")
		crew.append(worker)
	for side in [-1,1]:
		for axis in [-1,1]:
			box(focus,Vector3(.55*side,.14,.55*axis),Vector3(.25,.04,.05),"ffc654")
			box(focus,Vector3(.65*side,.14,.45*axis),Vector3(.05,.04,.25),"ffc654")

func box(root: Node3D, p: Vector3, size: Vector3, color: String) -> void:
	var instance := MeshInstance3D.new()
	var shape := BoxMesh.new()
	shape.size = size
	instance.mesh = shape
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(color)
	instance.material_override = mat
	instance.position = p
	root.add_child(instance)

func _process(_delta: float) -> void:
	if not Sim.world or not Sim.world.flags.has("estate"): return
	var e: Dictionary = Sim.world.flags.estate
	if fitted != int(e.floors):
		var count := 0
		for b in Game.world.meta.buildings:
			if b[0] != "home": continue
			if count >= e.floors: break
			if count >= fitted:
				var room := Node3D.new()
				add_child(room)
				room.position = Vector3(b[1],Game.height_at(b[1],b[2]),b[2])
				room.rotation.y = float(b[5])*PI/2
				for j in 8:
					box(room,Vector3(0,.08,.2+j*.4),Vector3(2.11,.04,.38),"b87544" if j%2 else "c68950")
			count += 1
		fitted = int(e.floors)
	var q: Dictionary = Game.story.current()
	var key := str(q.get("id",""))
	var signature := key + "/" + str(int(e.stage))
	if previous != signature:
		previous = signature
		focus.visible = q.get("type") == "project"
		if focus.visible: focus.position = Game.story.work_point()
		for k in Game.Estate.COST:
			var stage := 4 if e.done.has(k) else (int(e.stage) if key == k else 0)
			var old := ground.get_node_or_null(NodePath(k))
			if old:
				if old.get_meta("stage") == stage: continue
				ground.remove_child(old)
				old.queue_free()
			if stage == 0: continue
			var root := Node3D.new()
			root.name = k
			root.set_meta("stage",stage)
			ground.add_child(root)
			root.position = Game.world.place_position(Data.quests[Data.quest_index(k)].at)
			match k:
				"ondol": heating(root,stage)
				"avenue": road(root,stage)
				"shield": tunnel(root,stage)
	for i in crew.size():
		var actor := crew[i]
		var at := Vector3.ZERO
		var leg := fposmod(float(Sim.world.clock.tick)*.14+i*2.7,12.0)
		var travel := absf(leg-6)-3
		var side := -1 if i%2 else 1
		if key == "avenue" or key == "shield" or key == "crew":
			at = Game.world.place_position(q.at)+Vector3(travel+i*2-3,0,side*2.6)
		elif e.workers and e.shift == "On shift":
			if e.done.has("return") and i*3 >= e.builders:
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

func heating(root: Node3D, stage: int) -> void:
	if stage < 4:
		box(root,Vector3(0,.03,0),Vector3(2.12,.023,5.65),"ac7045" if stage==1 else "653d29")
		for i in 5:
			box(root,Vector3(-.8+i*.4,.067,0),Vector3(.22 if stage>1 else .04,.037,5.6),"412725" if stage>1 else "fce197")
		for i in 4:
			box(root,Vector3(1.52,.09+i*.135,1.4),Vector3(.52,.12,2.1),"ac7448")
	if stage >= 3:
		for i in (14 if stage==4 else 7):
			box(root,Vector3(0,.094,-2.6+i*.4),Vector3(2.1,.042,.385),"c08956" if i%2 else "ae7047")
	if stage == 4:
		var glow := OmniLight3D.new()
		glow.position = Vector3(0,.65,0)
		glow.light_color = Color("ff9a48")
		glow.omni_range = 5
		glow.light_energy = 2
		root.add_child(glow)

func road(root: Node3D, stage: int) -> void:
	for i in range(-10,13):
		var x := root.position.x+i
		var y := Game.height_at(x,root.position.z)-root.position.y
		if stage >= 2:
			box(root,Vector3(i,y+.025,0),Vector3(.998,.06,5),"735039" if stage==2 else ("92877a" if i%2 else "a39787"))
		for s in [-1,1]:
			if stage < 4:
				if i%4==0: box(root,Vector3(i,y+.38,s*2.6),Vector3(.12,.9,.12),"dfac67")
			else:
				box(root,Vector3(i,y+.09,s*2.62),Vector3(.98,.18,.26),"615950")

func tunnel(root: Node3D, stage: int) -> void:
	for i in range(-6,9,3):
		for s in [-1,1]:
			box(root,Vector3(i,2.75,s*3.84),Vector3(.33,5.5,.34) if stage>=3 else Vector3(.1,1,.1),"597180" if stage>=3 else "f4ac43")
			if stage == 2:
				box(root,Vector3(i,.36,s*3.3),Vector3(2.9,.62,.5),"65767e")
			if stage == 4:
				box(root,Vector3(i,4.95,s*3.58),Vector3(.49,.58,.85),"c69b54")
		if stage >= 3:
			box(root,Vector3(i,5.35,0),Vector3(.36,.36,8),"718793")
