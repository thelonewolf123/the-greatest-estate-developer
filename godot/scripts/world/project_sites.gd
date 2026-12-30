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
	Events.project_worked.connect(_on_worked)
	for i in 4:
		var worker := CreatureModel.new()
		worker.process_mode = Node.PROCESS_MODE_PAUSABLE
		add_child(worker)
		worker.setup("res://assets/models/citizens/citizen_human.glb",1.7,Townsfolk.tint(20+i))
		Townsfolk.accessorize(worker,20+i)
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


## A see-through glowing board or block: where the next piece goes.
func ghost(root: Node3D, p: Vector3, size: Vector3) -> MeshInstance3D:
	var g := box(root, p, size, "ffd76a")
	var mat := g.material_override as StandardMaterial3D
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.albedo_color = Color(1.0, .84, .42, .38)
	mat.emission_enabled = true
	mat.emission = Color(1.0, .7, .25)
	mat.emission_energy_multiplier = .7
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	g.set_meta("ghost", true)
	return g


func _process_ghosts(t: float) -> void:
	for node in ground.find_children("*", "MeshInstance3D", true, false):
		if node.has_meta("ghost"):
			var mat := (node as MeshInstance3D).material_override as StandardMaterial3D
			mat.albedo_color.a = .26 + .18 * sin(t * 4.0)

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
	_process_ghosts(Time.get_ticks_msec() / 1000.0)
	var count := int(e.get("count", 0))
	var signature := key + "/" + str(int(e.stage)) + "/" + str(count)
	if previous != signature:
		previous = signature
		if Game.mode == "novel": _novel_sites(e,key)
		focus.visible = q.get("type") == "project"
		if focus.visible: focus.position = Game.story.work_point()
		for k in Game.Estate.COST:
			var last: int = Game.Estate.plan(k).size()
			var stage := last if e.done.has(k) else (int(e.stage) if key == k else 0)
			var reps := count if key == k and not e.done.has(k) else 0
			var old := ground.get_node_or_null(NodePath(k))
			if old:
				if old.get_meta("stage") == stage and int(old.get_meta("count", 0)) == reps: continue
				ground.remove_child(old)
				old.queue_free()
			if stage == 0: continue
			var root := Node3D.new()
			root.name = k
			root.set_meta("stage",stage)
			root.set_meta("count",reps)
			ground.add_child(root)
			root.position = Game.world.place_position(Data.quests[Data.quest_index(k)].at)
			match k:
				"ondol": heating(root,stage,reps)
				"avenue": road(root,stage)
				"shield": tunnel(root,stage)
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

## The Ondol under the Copper Stag's floor, stage by stage:
## 1 chalk lines, 2 trenches dug (one per swing), 3 boards cut and stacked,
## 4 boards laid one by one over the channels, 5 sealed and burning.
func heating(root: Node3D, stage: int, count: int) -> void:
	var done := stage >= 5
	var dug := 5 if stage >= 2 else (mini(5, ceili(count * 5.0 / 3.0)) if stage == 1 else 0)
	var laid := 6 if stage >= 4 else (count if stage == 3 else 0)
	# Clay bed and the five flue lines (chalk, then trenches).
	if laid < 6:
		box(root,Vector3(0,.03,0),Vector3(2.12,.023,5.65),"ac7045" if dug == 0 else "8a5534")
		for i in 5:
			var trench := i < dug
			box(root,Vector3(-.8+i*.4,.067 if not trench else .045,0),Vector3(.22 if trench else .04,.037,5.6),"2e1c17" if trench else "fce197")
			if trench:
				# Spoil heaped beside each trench.
				box(root,Vector3(-.8+i*.4+.15,.07,-2.0+i*.9),Vector3(.12,.06,.3),"9a5d3a")
		if stage == 1:
			var next := mini(4, dug)
			ghost(root,Vector3(-.8+next*.4,.07,0),Vector3(.24,.05,5.6))
	# Stack of boards Javier cut, shrinking as they go down.
	if stage >= 3 and laid < 6:
		for i in 6 - laid:
			box(root,Vector3(-1.62,.06+i*.045,-1.6),Vector3(.42,.04,.84),"c08956" if i%2 else "b17a4a")
	if stage == 2:
		# Raw timber waiting for Javier's sword.
		for i in 3:
			box(root,Vector3(-1.62,.12+i*.22,-1.6),Vector3(.22,.22,1.9),"8b5a35")
	# The boards themselves, each covering two rows of the old pattern.
	for i in laid:
		var z := -2.2 + i * .88
		box(root,Vector3(0,.094,z-.2),Vector3(2.1,.042,.43),"c08956")
		box(root,Vector3(0,.094,z+.22),Vector3(2.1,.042,.42),"ae7047")
	if stage == 3 and laid < 6:
		ghost(root,Vector3(0,.1,-2.2+laid*.88),Vector3(2.12,.05,.86))
	# Firebox and flue stack beside the floor.
	for i in 4:
		box(root,Vector3(1.52,.09+i*.135,1.4),Vector3(.52,.12,2.1),"ac7448" if not done else "8f5f3a")
	box(root,Vector3(1.52,.72,.9),Vector3(.3,1.2,.3),"7a5a48")
	if stage == 4:
		ghost(root,Vector3(1.52,.3,1.4),Vector3(.56,.62,2.14))
	if done:
		var mouth := box(root,Vector3(1.26,.2,1.4),Vector3(.04,.18,.36),"ff8a2a")
		var mm := mouth.material_override as StandardMaterial3D
		mm.emission_enabled = true
		mm.emission = Color("ff7a1f")
		mm.emission_energy_multiplier = 2.5
		var glow := OmniLight3D.new()
		glow.position = Vector3(0,.65,0)
		glow.light_color = Color("ff9a48")
		glow.omni_range = 5
		glow.light_energy = 2
		root.add_child(glow)
		var smoke := CPUParticles3D.new()
		smoke.position = Vector3(1.52,1.35,.9)
		smoke.amount = 14
		smoke.lifetime = 3.5
		smoke.direction = Vector3.UP
		smoke.spread = 12
		smoke.initial_velocity_min = .3
		smoke.initial_velocity_max = .6
		smoke.gravity = Vector3(.05,.15,0)
		smoke.scale_amount_min = .25
		smoke.scale_amount_max = .6
		var puff := SphereMesh.new()
		puff.radius = .2
		puff.height = .4
		var pm := StandardMaterial3D.new()
		pm.albedo_color = Color(.75,.72,.7,.35)
		pm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		pm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		puff.material = pm
		smoke.mesh = puff
		root.add_child(smoke)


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

# Late campaign landmarks. Only rebuild a site when its own stage changes.
func _novel_sites(e: Dictionary, active: String) -> void:
	for id in ["ice","quarry","flog","cave","marez","farm","ditch","radona","lacona","dye","capua","cistern","arches","filter"]:
		var state := 0
		var steps: Array = {"ice":["footing","seal"],"marez":["hamang","drain","migration","ceremony"],"farm":["boundary","migration"],"ditch":["drain","migration"],"cistern":["reservoir"],"arches":["span","flow"],"filter":["flow"],"cave":["traps","asleep","reckoning"],"radona":["river","flow"]}.get(id,[])
		for step in steps:
			if e.done.has(step): state += 10
			elif active == step: state += int(e.stage)*2+mini(1,int(e.count))
		var node_name := "novel_"+str(id)
		var old := ground.get_node_or_null(NodePath(node_name))
		if old:
			if old.get_meta("state") == state: continue
			ground.remove_child(old)
			old.queue_free()
		var root := Node3D.new()
		root.name = node_name
		root.set_meta("state",state)
		ground.add_child(root)
		root.position = Game.world.place_position(id)
		var stone := "908579"
		var wood := "764528"
		var water := "4389ac"
		match id:
			"quarry","flog","cave":
				for s in [-1,1]:
					for i in 7:
						var h := 2.4+absf(sin(i*2.1))*5
						box(root,Vector3((i-3)*2,h/2-.4,s*6),Vector3(2.2,h,2.7),stone if i%2 else "696366")
				if id=="cave":
					box(root,Vector3(0,6,0),Vector3(12,1,11),stone)
					for i in 5:
						box(root,Vector3(4,.5+i*.85,0),Vector3(.5,.72,9),"583952" if state<20 else "524852").visible = state<20
						box(root,Vector3(-4+i*2,.04,0),Vector3(.18,.06,8),"cc5679").visible = state<10
			"ice":
				for s in [-1,1]:
					box(root,Vector3(5*s,.15,0),Vector3(.2,.3,12),wood)
					if state<1: continue
					var h := 1.0 if state<4 else 4.1
					box(root,Vector3(5*s,h/2,0),Vector3(.72,h,12),stone)
					box(root,Vector3(3.35*s,h/2,6),Vector3(3.5,h,.64),stone)
					if state>=10:
						box(root,Vector3(3.35*s,.55,0),Vector3(1.4,1.1,8),"a9ebef" if state>=20 else "655647")
				if state>=4:
					box(root,Vector3(0,2,-6),Vector3(10,4,.72),stone)
					box(root,Vector3(0,4.2,0),Vector3(11,.5,13),"608444" if state>=12 else wood)
			"marez","ditch","farm":
				var drained: bool = e.done.has("drain")
				if id=="marez" and not drained:
					box(root,Vector3(0,.025,0),Vector3(32,.04,29),"4c877c" if state<10 else "66523d")
				for i in range(-5,6):
					var dry: bool = id=="farm" or drained
					box(root,Vector3(i*2,.075,0),Vector3(1.48 if dry else .22,.09,17),"74442f" if dry else "947b47")
					if dry and e.done.has("migration"):
						box(root,Vector3(i*2,.22,0),Vector3(.8,.2,16),"94ac46")
					if id=="ditch" and state>0:
						box(root,Vector3(i*2,.14,2),Vector3(.36,.24,.36),"dec17c")
			"arches":
				for i in range(-5,6):
					var x := i*6.0
					var h := 7.0-x*.028
					if state<1:
						box(root,Vector3(x,.55,-4),Vector3(.2,1.1,.2),wood)
						continue
					box(root,Vector3(x,h/2-1,-4),Vector3(1.3,h+2,2.6),stone)
					if state<3: continue
					for j in 7:
						var a := (j+.5)*PI/7
						box(root,Vector3(x+3-3*cos(a),h-3.6+3*sin(a),-4),Vector3(1.43,.82,2.6),"cab593").rotation.z = PI/2-a
					box(root,Vector3(x+3,h,-4),Vector3(6.08,.58,2.5),stone).rotation.z = -.028
					if state>=20: box(root,Vector3(x+3,h+.32,-4),Vector3(6.08,.1,1.7),water).rotation.z = -.028
			"capua","filter","cistern","radona","dye":
				var basin: bool = id=="filter" or id=="cistern"
				if basin and state==0: continue
				var tint := water if id!="dye" and (id!="radona" or not e.get("polluted",false)) else "793d69"
				box(root,Vector3(0,.065,4),Vector3(14,.11,6),tint if not basin or state>=10 else "694233")
				for s in [-1,1]:
					box(root,Vector3(7*s,.35,4),Vector3(.5,.7,6),stone)
					if basin: box(root,Vector3(0,.37,4+3*s),Vector3(14,.74,.36),stone)
				if id=="dye":
					for i in 6: box(root,Vector3(-5+i*2,1.8,-3),Vector3(1.5,2.8,.1),"884871" if i%2 else "315787")
			"lacona":
				box(root,Vector3(0,.035,0),Vector3(3,.05,16),"772843")
				for s in [-1,1]:
					for i in 5:
						box(root,Vector3(s*5,3,i*4-8),Vector3(.8,6,.8),"e4d6bd")
						box(root,Vector3(s*5,5.8,i*4-8),Vector3(1.4,.6,1.4),"bb8841")
				box(root,Vector3(0,6.3,0),Vector3(13,.6,19),"43526a")
				box(root,Vector3(0,3,-9),Vector3(11,6,.5),stone)
				box(root,Vector3(0,.6,-5),Vector3(4,1.2,1.6),wood)
		for item in root.get_children():
			if item is GeometryInstance3D: item.visibility_range_end = 125
