class_name TownDressing
extends Node3D
## What people leave outside their doors: barrels, firewood, washing, weeds, smoke.
## Placed by rule from each building's own number, so a reload looks the same.
const CELL := 28.0
const ORDINARY := ["home","books","cloth","baker","potter"]
## Things with a body: [half width, height, half depth]. The rest can be walked through.
const BODY := {"barrel":[.34,.9,.34],"barrel_water":[.34,.9,.34],"barrel_apples":[.34,.9,.34],"crate":[.34,.45,.26],"crate_cabbages":[.34,.45,.26],"crate_carrots":[.34,.45,.26],"firewood":[.8,.95,.22],"bench":[1.0,.5,.2],"hay_heap":[.7,.6,.7],"cart":[.9,1.1,1.3],"cart_hay":[.9,1.6,1.3],"wagon":[1.0,1.2,1.9],"washtub":[.4,.45,.4],"trough":[.9,.5,.32],"chopping_block":[.3,.5,.3],"timber_pile":[1.4,.6,.5],"plank_pile":[1.2,.5,.45],"stone_pile":[.7,.5,.6],"brick_pile":[.6,.6,.4],"handcart":[.6,.9,1.0],"handcart_sacks":[.6,.9,1.0],"notice_board":[.8,1.9,.12],"stone_bench":[.8,.5,.25],"water_pump":[.4,1.2,.4],"hitching_post":[1.1,1.0,.1],"tool_rack":[.9,1.4,.2]}

var _lists := {}
var _body := StaticBody3D.new()
var _puffs: Array[CPUParticles3D] = []
var _tick := 0.0
var _taken: Array[Rect2] = []


func _ready() -> void:
	name = "TownDressing"
	add_child(_body)
	_measure()
	var list: Array = Game.world.meta.buildings
	for i in list.size():
		if list[i][0] in ORDINARY: _yard(list[i],i)
		_weeds(list[i],i)
	_square()
	_greens()
	_flush()
	for i in 7:
		var p := _smoke()
		p.emitting = false
		add_child(p)
		_puffs.append(p)


func _put(id: String, at: Transform3D, solid := true) -> void:
	var key := "%s|%d|%d" % [id,floori(at.origin.x/CELL),floori(at.origin.z/CELL)]
	if not _lists.has(key): _lists[key] = []
	_lists[key].append(at)
	if solid and BODY.has(id):
		var b: Array = BODY[id]
		var col := CollisionShape3D.new()
		var box := BoxShape3D.new()
		box.size = Vector3(b[0]*2,b[1],b[2]*2)
		col.shape = box
		col.transform = at.orthonormalized()*Transform3D(Basis.IDENTITY,Vector3(0,b[1]*.5,0))
		_body.add_child(col)


func _flush() -> void:
	for key: String in _lists:
		var id := key.get_slice("|",0)
		var small := not BODY.has(id)
		EstateSkin.scatter(self,id,_lists[key],38.0 if small else 58.0,not small)
	_lists.clear()


func _frame(b: Array) -> Transform3D:
	return Transform3D(Basis(Vector3.UP,float(b[5] if b.size()>5 else 0)*PI/2),Vector3(b[1],Game.height_at(b[1],b[2]),b[2]))


## One house's front and side. s is +1 or -1: which side of the door.
func _yard(b: Array, index: int) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = index*977+13
	var f := _frame(b)
	var x: float = b[3]*.5
	var z: float = b[4]*.5
	var kind: String = b[0]
	var p := func(id: String, px: float, pz: float, yaw := 0.0, y := 0.0) -> void: _put(id,f*Transform3D(Basis(Vector3.UP,yaw),Vector3(px,y,pz)))
	var trade: Array = {"baker":["sack_slumped","basket_bread","firewood"],"potter":["crate","jug","barrel_water"],"cloth":["basket_laundry","washtub","crate"],"books":["crate","flower_pot","stool"]}.get(kind,["bucket","basket_onions","flower_pot_2"])
	for s: int in [-1,1]:
		var pick := rng.randi_range(0,6)
		var mid: float = s*(x+1.22)*.5
		match pick:
			0:
				p.call("bench",mid,z+.52,0.0)
				p.call(trade[0],mid+s*.55,z+.95,rng.randf()*6)
			1:
				p.call("barrel_water",s*(x-.35),z+.62,rng.randf()*6)
				p.call("bucket",s*(x-.95),z+.70,rng.randf()*6)
			2:
				p.call("firewood",mid+s*.25,z+.50,0.0)
				p.call("chopping_block",mid-s*.9,z+1.0,rng.randf()*6)
			3:
				p.call("crate",s*(x-.5),z+.55,rng.randf_range(-.2,.2))
				p.call(["crate_cabbages","crate_carrots","crate"][rng.randi()%3],s*(x-1.2),z+.6,rng.randf_range(-.25,.25))
				p.call("sack",s*(x-.45),z+1.05,rng.randf()*6)
			4:
				p.call("barrel",s*(x-.42),z+.6,rng.randf()*6)
				p.call(trade[1],s*(x-1.05),z+.62,rng.randf()*6)
				p.call("broom",s*(x-1.45),z+.32,0.0)
			5:
				p.call("flower_pot",mid-.5,z+.5,rng.randf()*6)
				p.call("flower_pot_3",mid+.1,z+.55,rng.randf()*6)
				p.call("stool",mid+.7,z+.6,rng.randf()*6)
			6:
				p.call("washtub",mid+s*.5,z+.72,rng.randf()*6)
				p.call("basket_laundry",mid-s*.3,z+.62,rng.randf()*6)
		if rng.randf() < .42: p.call(["flower_box","flower_box_2","flower_box_3"][rng.randi()%3],s*(1.22+(x-1.22)*.5),z+.42,0.0,.93)
		# Along the side walls, out of everyone's way.
		if rng.randf() < .55:
			var id: String = ["firewood","ladder","timber_pile","hay_heap","barrel","tool_rack","plank_pile","wheelbarrow","handcart","stone_pile"][rng.randi()%10]
			var deep: float = {"ladder":.42,"timber_pile":.75,"hay_heap":.85,"plank_pile":.65,"wheelbarrow":.7,"handcart":.9,"stone_pile":.85}.get(id,.5)
			var turn := s*PI/2
			if id == "ladder": _put(id,f*Transform3D(Basis(Vector3.UP,turn)*Basis(Vector3.RIGHT,-.20),Vector3(s*(x+.95),0,rng.randf_range(-z*.5,z*.5))))
			else: p.call(id,s*(x+deep),rng.randf_range(-z*.55,z*.45),turn)


## Weeds where nobody sweeps, ivy on a few old walls.
func _weeds(b: Array, index: int) -> void:
	var f := _frame(b)
	var x: float = b[3]*.5+.26
	var z: float = b[4]*.5+.26
	var door := 2.6 if b[0]=="manor" else 1.6
	var kept := .35 if b[0] in ["manor","chapel","pub"] else .75
	var line := func(a: Vector3, c: Vector3, out: Vector3, k: float) -> void: Plants.skirt(self,f*a,f*c,f.basis*out,k,index)
	line.call(Vector3(-x,0,-z),Vector3(-x,0,z),Vector3.LEFT,kept)
	line.call(Vector3(x,0,-z),Vector3(x,0,z),Vector3.RIGHT,kept)
	line.call(Vector3(-x,0,-z),Vector3(x,0,-z),Vector3.FORWARD,kept)
	for s in [-1,1]: line.call(Vector3(s*(door+.2),0,z),Vector3(s*x,0,z),Vector3.BACK,kept*.55)
	if b[0] == "manor":
		for q in [[-19.0,1,6.0,7.5],[8.9,1,3.5,8.0],[18.6,1,3.0,5.0]]: Plants.climb(self,f*Vector3(q[0],0,z+.02),f.basis*Vector3.BACK,q[2],q[3],int(q[0])+30)
	elif b[0] == "chapel":
		Plants.climb(self,f*Vector3(-6.2,0,z+.02),f.basis*Vector3.BACK,3.0,6.0,5)
	elif b[0] in ORDINARY and index%4 == 1:
		var side := 1 if index%8 < 4 else -1
		Plants.climb(self,f*Vector3(side*(x-.9),0,z+.02),f.basis*Vector3.BACK,1.5,5.4 if index%3 else 3.2,index)


func _square() -> void:
	var g := func(id: String, x: float, z: float, yaw := 0.0) -> void: _put(id,Transform3D(Basis(Vector3.UP,yaw),Vector3(x,Game.height_at(x,z),z)))
	# Round the market stalls.
	for q in [["crate_cabbages",-58.2,18.4,.3],["sack_grain",-58.3,17.5,1.0],["basket_onions",-54.0,16.1,.4],["barrel_apples",-58.0,24.0,0.0],["crate",-58.3,22.9,.2],["basket_eggs",-54.0,24.1,.0],["crate_carrots",-38.0,18.0,-.2],["sack",-38.0,17.2,.4],["barrel",-42.0,16.2,.0],
			["handcart_sacks",-60.4,20.6,1.2],["wagon",-38.2,24.6,1.45],["hay_bale",-36.4,26.6,.3],["notice_board",-55.6,14.2,.35],["stone_bench",-52.4,29.6,PI],["stone_bench",-43.6,29.6,PI],["water_pump",-57.6,28.6,.8],["trough",-59.0,30.4,.1],["hitching_post",-41.5,13.6,.0],["hay_heap",-60.6,16.0,.0],
			["milestone",-51.2,91.6,0.0],["cart_hay",-58.6,84.2,.5],["barrel",-54.6,86.0,0.0],["crate",-54.7,85.1,.2],["timber_pile",-41.4,84.8,1.5],
			["cart",-34.0,-62.2,1.5],["trough",5.0,-61.6,0.0],["hitching_post",7.6,-61.5,0.0],["stone_bench",10.4,-83.0,0.0],["stone_bench",33.6,-83.0,0.0],["archery_target",-66.0,-90.2,.0],["archery_target",-63.6,-90.2,.0],["weapon_rack",-47.0,-90.0,.0],
			["stone_bench",16.6,31.2,0.0],["stone_bench",31.4,31.2,0.0],["scaffold",-41.2,44.6,PI/2]]:
		g.call(q[0],q[1],q[2],q[3])
	for q in [[-42.2,41.6,1.57,3.0],[-29.0,53.0,1.57,3.0],[-66.6,52.5,1.57,3.0],[6.6,-45.0,0.0,3.0],[40.0,3.6,1.57,3.0],[-18.0,-45.0,0.0,3.0],[70.0,-37.6,0.0,3.0]]:
		_put("washing_line",Transform3D(Basis(Vector3.UP,q[2]),Vector3(q[0],6,q[1])))


## Rectangles that must stay clear of trees and bushes.
func _measure() -> void:
	for b in Game.world.meta.buildings:
		var turned: bool = b.size()>5 and int(b[5])%2 != 0
		var size := Vector2(b[4],b[3]) if turned else Vector2(b[3],b[4])
		_taken.append(Rect2(Vector2(b[1],b[2])-size*.5,size))
	for s in Game.world.meta.streets: _taken.append(Rect2(s[0]-s[2]*.5,s[1]-s[3]*.5,s[2],s[3]))
	for r in Game.world.meta.ramparts: _taken.append(Rect2(r[0]-r[2]*.5,r[1]-r[3]*.5,r[2],r[3]))


func _room_at(p: Vector2) -> float:
	var best := INF
	for r in _taken:
		var q := p.clamp(r.position,r.end)
		best = minf(best,p.distance_to(q))
		if best < .6: return best
	return best


## Kitchen gardens, bushes and a few trees on ground nobody walks over.
func _greens() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 7741
	var lists := {}
	var trees: Array[Vector2] = []
	for i in 2600:
		var p := Vector2(rng.randf_range(-81,81),rng.randf_range(-117,85))
		var free := _room_at(p)
		if free < .9: continue
		var y := Game.height_at(p.x,p.y)
		var id := "wall_grass"
		if free > 4.6 and trees.size() < 16 and trees.all(func(t): return t.distance_to(p) > 13.0):
			trees.append(p)
			Plants.tree(self,["CommonTree_1","CommonTree_2","CommonTree_4","CommonTree_5"][trees.size()%4],Transform3D(Basis(Vector3.UP,rng.randf()*TAU).scaled(Vector3.ONE*rng.randf_range(.62,.85)),Vector3(p.x,y-.05,p.y)))
			continue
		var roll := rng.randf()
		if free > 2.4 and roll < .05: id = "Bush_Common"
		elif free > 2.4 and roll < .08: id = "Bush_Common_Flowers"
		elif roll < .30: id = "wall_weeds"
		elif roll < .44: id = "wall_flowers"
		elif roll > .92 and free < 2.0: continue
		var key := "%s|%d|%d" % [id,floori(p.x/CELL),floori(p.y/CELL)]
		if not lists.has(key): lists[key] = []
		lists[key].append(Transform3D(Basis(Vector3.UP,rng.randf()*TAU).scaled(Vector3.ONE*rng.randf_range(.7,1.25)),Vector3(p.x,y,p.y)))
	for key: String in lists: Plants.scatter(self,key.get_slice("|",0),lists[key],40.0)


# --- smoke --------------------------------------------------------------------------

func _process(delta: float) -> void:
	_tick -= delta
	if _tick > 0: return
	_tick = 1.7
	var cam := get_viewport().get_camera_3d()
	if cam == null: return
	var tops: Array[Vector3] = get_parent().chimneys.duplicate()
	var eye := cam.global_position
	tops.sort_custom(func(a,b): return a.distance_squared_to(eye) < b.distance_squared_to(eye))
	for i in _puffs.size():
		var p := _puffs[i]
		var want: bool = i < tops.size() and tops[i].distance_to(eye) < 95.0
		if want and p.position.distance_to(tops[i]) > .1 and not tops.slice(0,_puffs.size()).has(p.position):
			p.position = tops[i]
			p.restart()
		p.emitting = want


static func _smoke() -> CPUParticles3D:
	var p := CPUParticles3D.new()
	p.amount = 20
	p.lifetime = 7.5
	p.preprocess = 6.0
	p.local_coords = false
	p.emission_shape = CPUParticles3D.EMISSION_SHAPE_SPHERE
	p.emission_sphere_radius = .12
	p.direction = Vector3(.12,1,.05)
	p.spread = 7.0
	p.gravity = Vector3(.16,.03,.06)
	p.initial_velocity_min = .75
	p.initial_velocity_max = 1.15
	p.damping_min = .04
	p.damping_max = .10
	p.angle_max = 360.0
	p.angular_velocity_min = -14.0
	p.angular_velocity_max = 14.0
	var grow := Curve.new()
	grow.max_value = 4.0
	grow.add_point(Vector2(0,.45))
	grow.add_point(Vector2(1,3.4))
	p.scale_amount_curve = grow
	var fade := Gradient.new()
	fade.set_color(0,Color(1,1,1,0))
	fade.add_point(.08,Color(1,1,1,.34))
	fade.add_point(.45,Color(1,1,1,.15))
	fade.set_color(fade.get_point_count()-1,Color(1,1,1,0))
	p.color_ramp = fade
	var quad := QuadMesh.new()
	quad.size = Vector2(.8,.8)
	var m := ShaderMaterial.new()
	m.shader = preload("res://assets/shaders/smoke.gdshader")
	m.set_shader_parameter("clouds_",Plants.clouds())
	quad.material = m
	p.mesh = quad
	p.visibility_range_end = 130
	return p
