extends Node3D
## The town of Frontera. Every building has a finished mesh (asset-src/realism) and, under it,
## the same plain collision boxes the story has always walked on. Front doors face local +Z.
const BRASS := Color("#d69d48")
const SHOP := {"pub":"THE COPPER STAG","manor":"FRONTERA","forge":"IRONWORKS","baker":"BAKERY","cloth":"WEAVER","potter":"POTTERY","books":"BOOKSELLER","guild":"GUILDHALL","chapel":"CHAPEL","town":"TOWN HALL","barracks":"GARRISON"}
const TRADE := {"baker":"sign_loaf","cloth":"sign_cloth","potter":"sign_pot","books":"sign_book"}
## Plot depth -> which of the three modelled footprints stands there, and how wide it was made.
const PLOT := {12:["a",8.5],10:["b",9.4],11:["c",8.95]}
const LIMEWASH := [Color("#fbf8f2"),Color("#f6ecd8"),Color("#efe2d4"),Color("#e6e6e0"),Color("#f3e3c8")]
const TILES := [Color("#ffffff"),Color("#efdccf"),Color("#ddd2c6")]
const NEAR := 46.0            ## full houses to here, plain ones beyond
const ROOM := 30.0            ## furnished rooms to here
const FAR := 430.0

var frame := Transform3D.IDENTITY
var solids := StaticBody3D.new()
var lids := StaticBody3D.new()                ## ceilings that only the camera minds
var walkers: Array = []
var elapsed := 0.0
## The open-world slice starts with mud streets, dark lanterns and its own
## townspeople; OpenTown switches these.
var crowd := true
var street_mats: Array[ShaderMaterial] = []   ## [Market Street and square, every other street]
var street_lamps: Array[OmniLight3D] = []
var lantern_views: Array = []                 ## per street lamp: [lit, dark]
var chimneys: Array[Vector3] = []
var _materials := {}
var _smoke: Array[CPUParticles3D] = []


func _ready() -> void:
	name = "Frontera"
	add_child(solids)
	lids.collision_layer = 128
	lids.collision_mask = 0
	add_child(lids)
	var n := 0
	for b in Game.world.meta.buildings:
		frame = Transform3D(Basis(Vector3.UP,float(b[5] if b.size()>5 else 0)*PI/2),Vector3(b[1],Game.height_at(b[1],b[2]),b[2]))
		_house(b[0], b[3], b[4], absi(int(b[1]*13+b[2]*31)), n)
		n += 1
	frame = Transform3D.IDENTITY
	_fortifications()
	_streets()
	_residents()
	_tunnel()
	add_child(TownDressing.new())


# --- collision ----------------------------------------------------------------

func _solid(p: Vector3, size: Vector3, pitch := 0.0, body: StaticBody3D = solids) -> void:
	var col := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = size
	col.shape = box
	col.transform = frame*Transform3D(Basis(Vector3.RIGHT,pitch),p)
	body.add_child(col)


## A lamp for people and loose things. The rooms themselves carry their light baked in.
func _light(p: Vector3, radius: float, power: float, indoors := true) -> OmniLight3D:
	var lamp := OmniLight3D.new()
	lamp.position = frame*p
	lamp.light_color = Color("#ffbd75")
	lamp.omni_range = radius
	lamp.light_energy = power
	lamp.distance_fade_enabled = true
	lamp.distance_fade_begin = 23
	lamp.distance_fade_length = 10
	lamp.shadow_enabled = false
	if indoors: lamp.light_cull_mask = 1       # rooms are on layer 2
	add_child(lamp)
	return lamp


# --- houses -------------------------------------------------------------------

func _house(kind: String, w: float, d: float, seed: int, index: int) -> void:
	var manor := kind=="manor"
	var inn := kind=="pub"
	var tribal := kind in ["hut","lodge"]
	var floors := 3 if kind=="tower" else (1 if tribal or kind in ["shed","forge"] or (kind=="home" and seed%4==0) else 2)
	var h := floors*3.6
	var x := w/2
	var z := d/2
	var door := 2.25 if manor else (1.75 if inn else 1.22)
	# An uninterrupted path joins the street to the middle of the room.
	_solid(Vector3(0,h/2,-z),Vector3(w,h,.32))
	for s in [-1,1]:
		_solid(Vector3(s*x,h/2,0),Vector3(.32,h,d))
		_solid(Vector3(s*(x+door)/2,h/2,z),Vector3(x-door,h,.32))
	_solid(Vector3(0,(h+2.85)/2,z),Vector3(door*2,h-2.85,.34))
	_solid(Vector3(0,h,0),Vector3(w+.74,.22,d+.85))
	_furnish(kind,x,z,h)
	_dress(kind,w,d,seed,index,floors,door)


func _dress(kind: String, w: float, d: float, seed: int, index: int, floors: int, door: float) -> void:
	var z := d*.5
	var id := "%s_%dx%d" % [kind,int(w),int(d)]
	var room := id
	var wide := 1.0
	var style := ""
	if EstateSkin.mesh(id+"_out") == null:
		var plot: Array = PLOT.get(int(d),PLOT[11])
		wide = w/float(plot[1])
		style = (["cot","low"][(seed/4)%2] if floors == 1 else ["oak","lime","stone"][(index+seed/5)%3]) as String
		id = "%s_%s" % [style,plot[0]]
		room = "%s_%s" % [kind,plot[0]]
	var paint := _paint(seed,style != "")
	var at := frame*Transform3D(Basis.from_scale(Vector3(wide,1,1)),Vector3.ZERO)
	var reach := maxf(w,d)*.5
	var near := EstateSkin.put(self,id+"_out",at,NEAR+reach,paint,false)
	if near == null: return
	var tiles: Color = TILES[(seed/11)%TILES.size()] if style != "" else Color.WHITE
	for r in near.mesh.get_meta("roofs",[]): EstateSkin.roof(self,r,at,NEAR+reach,tiles)
	var panes: Dictionary = near.mesh.get_meta("windows",{}).duplicate(true)
	var colour := Color(str(near.mesh.get_meta("paint","#5b4a35")))
	if kind == "manor":                              # Lloyd's middle window stands open; from afar nobody sees
		for unit in panes:
			for i in panes[unit].size():
				var p: Array = panes[unit][i]
				if Vector3(p[0],p[1],p[2]).distance_to(Vector3(-14.675,5.44,z)) < .6:
					EstateSkin.windows(self,{unit:[p]},at,NEAR+reach,colour,LloydRoom.SEEN)
					panes[unit].remove_at(i)
					break
	EstateSkin.windows(self,panes,at,NEAR+reach,colour)
	var far := EstateSkin.put(self,id+"_far",at,FAR,paint,false)
	far.visibility_range_begin = NEAR+reach
	var shade := EstateSkin.put(self,id+"_shade",at,130.0,null,true)
	shade.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	var inside := EstateSkin.put(self,room+"_in",at,ROOM+reach,EstateSkin.room(room+"_in"),false)
	if inside:
		inside.layers = 2
		for s in inside.mesh.get_meta("solids",[]):
			_solid(Vector3(s[0][0]*wide,s[0][1],s[0][2]),Vector3(s[1][0],s[1][1],s[1][2]))
		if kind == "manor":
			var chamber := LloydRoom.new()
			chamber.transform = at
			add_child(chamber)
		var top := float(inside.mesh.get_meta("ceiling",99.0))
		if top < floors*3.6-.3: _solid(Vector3(0,top+.1,0),Vector3(w,.2,d),0,lids)
	# From further off the open door shows only a dark hall.
	var dark := EstateSkin.put(self,"dark_door",frame*Transform3D(Basis.from_scale(Vector3(door/1.22,1,1)),Vector3(0,0,d*.5-.30)),NEAR+reach+90,null,false)
	if dark: dark.visibility_range_begin = ROOM+reach-1.0
	if near.mesh.has_meta("smoke"):
		var s: Array = near.mesh.get_meta("smoke")
		chimneys.append(at*Vector3(s[0],s[1],s[2]))
	_signs(kind,w,d,door,style)


func _paint(seed: int, washed: bool) -> ShaderMaterial:
	if not washed: return EstateSkin.material()
	var a := (seed/3)%LIMEWASH.size()
	var b := (seed/11)%TILES.size()
	var key := a*10+b
	if not _materials.has(key): _materials[key] = EstateSkin.material(LIMEWASH[a],TILES[b])
	return _materials[key]


## A painted board over the door and, for a trade, its emblem on an iron bracket.
func _signs(kind: String, w: float, d: float, door: float, style: String) -> void:
	if not SHOP.has(kind): return
	var large := kind in ["manor","pub"]
	var p := Vector3(0,3.12,d*.5+1.16)
	if style in ["cot"] or kind in ["forge","barracks"]: p = Vector3(0,3.22,d*.5+.34)
	if kind == "barracks": p.z += .84
	if kind == "pub": p = Vector3(0,3.44,d*.5+2.92)
	if kind == "manor": p = Vector3(0,3.66,d*.5+5.38)
	if kind == "chapel": p = Vector3(0,3.24,d*.5+.34)
	_board(p,SHOP[kind],5.0 if large else 3.1)
	if TRADE.has(kind):
		EstateSkin.put(self,TRADE[kind],frame*Transform3D(Basis(Vector3.UP,PI/2),Vector3(w*.5-.55,3.32,d*.5+.20)),42.0)


func _board(p: Vector3, title: String, width: float) -> void:
	EstateSkin.put(self,"shop_board",frame*Transform3D(Basis.from_scale(Vector3(width/3.2,1,1)),p),70.0)
	var label := Label3D.new()
	label.text = title
	label.font_size = 64
	label.pixel_size = minf(.0056,width/(title.length()*52.0))
	label.modulate = Color("#e8c787")
	label.outline_size = 0
	label.shaded = false
	label.visibility_range_end = 39
	label.transform = frame*Transform3D(Basis.IDENTITY,p+Vector3.BACK*.055)
	add_child(label)


func _table(p: Vector3, length: float, feast := false) -> void:
	_solid(p+Vector3.UP*.79,Vector3(1.28,.15,length))
	if feast:
		for s in [-1,1]: _solid(p+Vector3(1.06*s,.43,0),Vector3(.41,.18,length-.3))

func _bed(p: Vector3) -> void: _solid(p+Vector3.UP*.31,Vector3(1.65,.62,2.44))
func _shelf(p: Vector3) -> void: _solid(p+Vector3.UP*1.18,Vector3(2.9,2.36,.47))
func _barrel(p: Vector3, k: float) -> void: _solid(p+Vector3.UP*.55*k,Vector3.ONE*1.04*k)

func _fire(p: Vector3) -> void:
	_solid(p+Vector3.UP*1.4,Vector3(2.55,2.8,.73))
	_light(p+Vector3(0,1,1.1),6,2.4)


## Boxes for what interiors.py furnishes, in the same places.
func _furnish(kind: String, x: float, z: float, _h: float) -> void:
	var manor := kind=="manor"
	var inn := kind=="pub"
	if manor or inn:
		_gallery(x,z,manor)
		for s in [-1,1]:
			_table(Vector3(s*3.48,0,0),8 if manor else 4,true)
			if manor:
				_shelf(Vector3(s*11,0,-z+.45))
				_bed(Vector3(s*16,0,-z+2))
				_table(Vector3(s*12,0,3),3)
				# Two doorways in each partition lead to the private wings.
				for side in [-1,1]: _solid(Vector3(s*8.6,1.8,side*(z-2)),Vector3(.28,3.6,4))
				_solid(Vector3(s*8.6,1.8,0),Vector3(.28,3.6,6))
				_light(Vector3(s*13,2.6,1),10,1.9)
		_fire(Vector3(-4.6,0,-z+.63))
		_light(Vector3(0,4,0),13,2.9)
		_light(Vector3(0,3,z-2),8,1.6)
		if inn:
			_solid(Vector3(0,.57,-4.4),Vector3(6.8,1.14,.94))
			for k in [-2,-1,0,1,2]: _barrel(Vector3(k*1.14,.14,-z+.85),.9)
			for i in 4: _barrel(Vector3(8.8,0,-6+i*1.58),1.2)
		else:
			_solid(Vector3(0,.53,-z+2),Vector3(2.2,1.06,1.8))
	elif kind=="chapel":
		for side in [-1,1]:
			for j in 6: _solid(Vector3(side*4,.45,j*2-4),Vector3(4,.35,.61))
		_fire(Vector3(0,0,-z+.65))
		_light(Vector3(0,4,0),13,3)
	else:
		_bed(Vector3(-x+1.39,0,-z+1.99))
		_table(Vector3(x-1.34,0,1),2.45)
		_shelf(Vector3(x-1.87,0,-z+.49))
		if kind in ["forge","baker","guild","town","lodge"]: _fire(Vector3(-.68,0,-z+.6))
		if kind in ["town","guild","lodge","barracks"]: _table(Vector3(3.3,0,-.29),3.1,true)
		_light(Vector3(0,2.75,0),8,1.62)


func _gallery(x: float, z: float, manor: bool) -> void:
	# Open well over the hall. Rear landing connects the two galleries.
	var edge := 8.5 if manor else 5.5
	var rear := -z+3.6
	var front := rear+8
	var stair_x := -x+1.76
	# Continue the bedroom floor over the foot of the stairs.
	_solid(Vector3(-x+1.58,3.49,(z+front-.6)*.5),Vector3(3.16,.22,z-front+.6))
	_solid(Vector3(0,3.49,-z+1.8),Vector3(x*2,.22,3.6))
	for side in [-1,1]:
		var outside := x if side==1 else x-3.16
		_solid(Vector3(side*(outside+edge)/2,3.49,1.8),Vector3(outside-edge,.22,2*z-3.6))
		if manor and side == -1: _chamber(z)
		else:
			_solid(Vector3(side*edge,4.1,1.8),Vector3(.15,1,2*z-3.6))
			_bed(Vector3(side*(edge+1.52),3.6,z-2.2))
		_light(Vector3(side*(edge+1.3),5.4,0),8,1.35)
	_solid(Vector3(0,4.07,rear),Vector3(edge*2,.94,.13))
	if manor:
		_shelf(Vector3(3.6,3.6,-z+.5))
		_table(Vector3(14,3.6,2),3.2,true)
		_shelf(Vector3(14,3.6,-z+.5))
		_solid(Vector3(-13,1.75,front+1.8),Vector3(3,3.5,.24))
	_light(Vector3(0,5.75,-z+2),12,1.5)
	# Low risers are visual. One matching ramp avoids snagging the capsule.
	_solid(Vector3(stair_x,1.71,front-3.64),Vector3(2.65,.17,sqrt(76.96)),atan2(3.6,8))


## Lloyd's room, upstairs in the west wing: walls and furniture of asset-src/realism/bedroom.py.
func _chamber(z: float) -> void:
	var y := 5.35
	_solid(Vector3(-8.5,4.1,(-z+3.6-4.35)*.5),Vector3(.15,1,-4.35+z-3.6))            # what is left of the gallery's rail
	_solid(Vector3(-8.5,y,(z-4.35)*.5),Vector3(.34,3.5,z+4.35))                      # to the hall
	for part in [[-16.85,-16.25],[-14.75,-8.5]]: _solid(Vector3((part[0]+part[1])*.5,y,-4.21),Vector3(part[1]-part[0],3.5,.34))
	_solid(Vector3(-15.5,6.5,-4.21),Vector3(1.5,1.2,.34))                            # over the door
	_solid(Vector3(-16.85,y,-2.1),Vector3(.34,3.5,4.5))                              # round the stairs
	_solid(Vector3(-18.4,y,0),Vector3(3.2,3.5,.34))
	_solid(Vector3(-18.22,4.5,.5),Vector3(2.4,1.8,.72))                              # hearth
	_solid(Vector3(-9.86,4.1,7.6),Vector3(2.4,1.0,2.12))                             # bed
	_solid(Vector3(-19.33,4.75,6.4),Vector3(.76,2.3,2.0))                            # wardrobe
	_solid(Vector3(-8.92,4.95,-1.3),Vector3(.48,2.7,2.7))                            # books
	_solid(Vector3(-9.1,4.0,1.6),Vector3(.8,.8,1.5))                                 # writing desk
	_solid(Vector3(-16.4,4.5,-1.2),Vector3(.3,1.8,.95))                              # mirror
	_solid(Vector3(-11.95,3.97,4.45),Vector3(.7,.74,.7))
	_solid(Vector3(-13,3.88,10.32),Vector3(1.1,.56,.5))
	_solid(Vector3(-17,4.0,10.36),Vector3(.8,.8,.5))


# --- walls and gates ------------------------------------------------------------

func _fortifications() -> void:
	for r in Game.world.meta.ramparts:
		_solid(Vector3(r[0],8.7,r[1]),Vector3(r[2],5.4,r[3]))
		var along := Vector3.RIGHT if r[2]>r[3] else Vector3.BACK
		var length := maxf(r[2],r[3])
		var n := maxi(1,roundi(length/6.0))
		var turn := Basis(Vector3.UP,0.0 if r[2]>r[3] else PI/2)
		var out := (Vector3(r[0],0,r[1])-Vector3(0,0,-16)).dot(turn*Vector3.BACK) < 0       # the walk is on the town's side
		if out: turn = Basis(Vector3.UP,PI)*turn
		var spots := {}
		for j in n:
			var at := Vector3(r[0],6,r[1])+along*((j+.5)*length/n-length*.5)
			var key := [j%3,floori(j/6.0)]
			if not spots.has(key): spots[key] = []
			spots[key].append(Transform3D(turn*Basis.from_scale(Vector3(length/n/6.0,1,1)),at))
		for key in spots:
			for part in [["wall_%d" % key[0],0.0,75.0,true],["wall_%d_far" % key[0],75.0,FAR,false]]:
				var row := EstateSkin.scatter(self,part[0],spots[key],part[2],part[3])
				if row: row.visibility_range_begin = part[1]
	for gate in [[-48,88,0],[-52,-120,2],[-84,-78,3],[-84,-22,3],[84,-66,1]]:
		frame = Transform3D(Basis(Vector3.UP,gate[2]*PI/2),Vector3(gate[0],6,gate[1]))
		for s in [-1,1]: _solid(Vector3(s*7,4.6,0),Vector3(5.6,9.2,6))
		_solid(Vector3(0,6.75,0),Vector3(9,2.34,3.75))
		EstateSkin.put(self,"gate_out",frame,85.0,null,true)
		var far := EstateSkin.put(self,"gate_far",frame,FAR,null,false)
		if far: far.visibility_range_begin = 85.0
		_board(Vector3(0,6.72,2.06),"FRONTERA",5.4)
	frame = Transform3D.IDENTITY


# --- streets ----------------------------------------------------------------------

func _streets() -> void:
	# The ground stays flat for walking; ruts, crown and puddles are only seen.
	for i in 2:
		var each := ShaderMaterial.new()
		each.shader = preload("res://assets/shaders/street.gdshader")
		EstateSkin.dress(each)
		each.set_shader_parameter("clouds_",Plants.clouds())
		each.set_shader_parameter("town_sky",EstateSkin.town_sky())
		street_mats.append(each)
	for i in 400:
		var shape := EstateSkin.mesh("street_%d" % i)
		if shape == null: break
		var road := MeshInstance3D.new()
		road.mesh = shape
		road.name = "Street_%d" % i
		road.material_override = street_mats[int(shape.get_meta("group",1))]
		road.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		road.visibility_range_end = 330
		add_child(road)
	for i in 3:
		EstateSkin.put(self,"training_dummy",Transform3D(Basis.IDENTITY,Vector3(-59+7*i,6,-87)),60.0)
	var goods := ["stall_vegetables","stall_bread","stall_cloth","stall_pots","stall_fish"]
	var n := 0
	for side in [-1,1]:
		for i in 4:
			var p := Vector3(-48+side*8,6,17+i*6 if i<2 else 47+(i-2)*18)
			if i==1 and side==1: continue
			_solid(p+Vector3.UP*.52,Vector3(3.4,1.04,1.22))
			EstateSkin.put(self,goods[n%goods.size()],Transform3D(Basis.IDENTITY,p),62.0)
			n += 1
		for i in 5:
			var p := Vector3(-48+side*5.6,6,34+i*11)
			var turn := Basis(Vector3.UP,-side*PI/2)
			var lit := EstateSkin.put(self,"street_lantern",Transform3D(turn,p),110.0)
			var dark := EstateSkin.put(self,"street_lantern_dark",Transform3D(turn,p),110.0)
			if dark: dark.visible = false
			lantern_views.append([lit,dark])
			street_lamps.append(_light(p+turn*Vector3(0,2.95,.45),7.5,1.2,false))
	for loc in [Vector3(-56,6,31),Vector3(33,6,-74),Vector3(-278,9,-127)]:
		EstateSkin.put(self,"well",Transform3D(Basis(Vector3.UP,.4),loc),75.0)
		_solid(loc+Vector3.UP*.45,Vector3(1.5,.9,1.5))


func _residents() -> void:
	# Market extras never consume estate jobs, block entrances or affect saves.
	for route in [[-51,73,-51,21],[-45,28,-45,79],[-50,19,-50,35],[-40,25,14,25],[-24,-61,-24,19],[20,17,20,-75],[25,-74,25,12],[-55,18,-55,18],[-41,46,-41,46],[-48,-3.9,-48,-3.9],[24,-102,24,-102],[-290,-129,-266,-129]]:
		var actor := CreatureModel.new()
		add_child(actor)
		var n := walkers.size()
		# Each resident gets their own skin, hair, clothes and hat (Townsfolk).
		actor.setup("res://assets/models/citizens/citizen_human.glb",1.64+n%4*.06,Townsfolk.tint(n))
		Townsfolk.accessorize(actor,n)
		var y := 9.0 if route[0]<-200 else 6.0
		var a := Vector3(route[0],y,route[1])
		var b := Vector3(route[2],y,route[3])
		actor.position = a
		actor.play("Idle" if a==b else "Walk")
		walkers.append([actor,a,b])


func _process(delta: float) -> void:
	elapsed += delta
	for i in walkers.size():
		var row: Array = walkers[i]
		var actor := row[0] as CreatureModel
		var a: Vector3 = row[1]
		var b: Vector3 = row[2]
		if a!=b:
			var leg := fposmod(elapsed*1.38/a.distance_to(b)+i*.37+.22,2.0)
			actor.position = a.lerp(b,1.0-absf(leg-1.0))
			var dir := b-a if leg<1 else a-b
			actor.rotation.y = atan2(dir.x,dir.z)
		var cam := get_viewport().get_camera_3d()
		if cam:
			var hour := Sim.world.clock.hour() if Sim.world else 12
			var on_duty := (hour>=7 and hour<18) if i in [7,8] else (hour>=6 and hour<22)
			if i==9: on_duty = hour>=6 or hour<2
			if i==10: on_duty = true
			actor.visible = crowd and on_duty and actor.position.distance_squared_to(cam.global_position)<3600
			actor.set_paused(not actor.visible)


# --- the mine -----------------------------------------------------------------------

func _tunnel() -> void:
	# An east-west adit with six metres of headroom and a continuous roof.
	_solid(Vector3(312,31,-72),Vector3(104,4,16))
	for side in [-1,1]: _solid(Vector3(312,26,-72+side*5.8),Vector3(104,7,2))
	_solid(Vector3(364,26,-72),Vector3(1,7,12))
	for i in 13:
		var x := 264.0+i*8
		EstateSkin.put(self,"adit_%d" % (i%3),Transform3D(Basis.IDENTITY,Vector3(x,23,-72)),90.0,null,true)
		if i%2 == 0: _light(Vector3(x,26.6,-72),9.5,1.5,false)
	EstateSkin.put(self,"adit_end",Transform3D(Basis.IDENTITY,Vector3(363.4,23,-72)),90.0)
	EstateSkin.put(self,"adit_mouth",Transform3D(Basis.IDENTITY,Vector3(260,23,-72)),220.0)
