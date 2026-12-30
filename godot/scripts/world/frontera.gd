extends Node3D
## Front doors face local +Z. Geometry, furniture and collision use the same frame.
const TIMBER := Color("#493028")
const OAK := Color("#936039")
const LIME := Color("#eedab6")
const STONE := Color("#958c80")
const GLASS := Color("#ffca76")
const FLAG := Color("#20506b")
const BRASS := Color("#d69d48")
const RED := Color("#8b3031")
const SLATE := Color("#37485e")
const SHOP := {"pub":"THE COPPER STAG","manor":"FRONTERA","forge":"IRONWORKS","baker":"BAKERY","cloth":"WEAVER","potter":"POTTERY","books":"BOOKSELLER","guild":"GUILDHALL","chapel":"CHAPEL","town":"TOWN HALL","barracks":"GARRISON"}
var frame := Transform3D.IDENTITY
var batches := {}
var solids := StaticBody3D.new()
var detail := false
var walkers: Array = []
var elapsed := 0.0
## The open-world slice starts with mud streets, dark lanterns and its own
## townspeople; OpenTown switches these.
var crowd := true
var street_mats: Array[ShaderMaterial] = []   ## [Market Street and square, every other street]
var street_lamps: Array[OmniLight3D] = []

func _ready() -> void:
	name = "Frontera"
	add_child(solids)
	for b in Game.world.meta.buildings:
		frame = Transform3D(Basis(Vector3.UP,float(b[5] if b.size()>5 else 0)*PI/2),Vector3(b[1],Game.height_at(b[1],b[2]),b[2]))
		_house(b[0], b[3], b[4], absi(int(b[1]*13+b[2]*31)))
	frame = Transform3D.IDENTITY
	_fortifications()
	_streets()
	_residents()
	_tunnel()
	_flush()

func _piece(p: Vector3, size: Vector3, color: Color, roll := 0.0, roof := false, pitch := 0.0) -> void:
	var key := Vector4i(int(roof),floori(frame.origin.x/52),floori(frame.origin.z/52),int(detail))
	if not batches.has(key): batches[key] = []
	var basis := Basis(Vector3.BACK,roll)*Basis(Vector3.RIGHT,pitch)
	batches[key].append([frame*Transform3D(basis.scaled_local(size),p),color])

func _solid(p: Vector3, size: Vector3, pitch := 0.0) -> void:
	var col := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = size
	col.shape = box
	col.transform = frame*Transform3D(Basis(Vector3.RIGHT,pitch),p)
	solids.add_child(col)

func _block(p: Vector3, size: Vector3, color: Color) -> void:
	_piece(p,size,color)
	_solid(p,size)

func _light(p: Vector3, radius: float, power: float) -> OmniLight3D:
	var lamp := OmniLight3D.new()
	lamp.position = frame*p
	lamp.light_color = Color("#ffbd75")
	lamp.omni_range = radius
	lamp.light_energy = power
	lamp.distance_fade_enabled = true
	lamp.distance_fade_begin = 23
	lamp.distance_fade_length = 10
	lamp.shadow_enabled = false
	add_child(lamp)
	return lamp

func _sign(p: Vector3, title: String, width: float) -> void:
	_piece(p,Vector3(width,.69,.12),BRASS)
	_piece(p+Vector3.BACK*.045,Vector3(width-.08,.61,.12),TIMBER)
	var label := Label3D.new()
	label.text = title
	label.font_size = 48
	label.pixel_size = minf(.0078,width/(title.length()*35.0))
	label.modulate = Color("#ffdd94")
	label.outline_size = 2
	label.visibility_range_end = 39
	label.transform = frame*Transform3D(Basis.IDENTITY,p+Vector3.BACK*.115)
	add_child(label)

func _window(p: Vector3, trim: Color) -> void:
	_piece(p,Vector3(1.38,1.66,.2),TIMBER)
	_piece(p,Vector3(1.12,1.39,.245),GLASS)
	_piece(p,Vector3(.08,1.46,.28),TIMBER)
	_piece(p,Vector3(1.23,.08,.28),TIMBER)
	_piece(p-Vector3.UP*.86,Vector3(1.67,.14,.46),OAK)
	for s in [-1,1]:
		_piece(p+Vector3(.93*s,0,0),Vector3(.39,1.5,.14),trim)
		for y in [-.5,.5]:
			_piece(p+Vector3(.93*s,y,0),Vector3(.44,.09,.18),TIMBER)

func _house(kind: String, w: float, d: float, seed: int) -> void:
	var manor := kind=="manor"
	var inn := kind=="pub"
	var tall := kind=="tower"
	var large := manor or inn
	var tribal := kind in ["hut","lodge"]
	var floors := 3 if tall else (1 if tribal or kind in ["shed","forge"] or (kind=="home" and seed%4==0) else 2)
	var h := floors*3.6
	var x := w/2
	var z := d/2
	var trim: Color = [FLAG,RED,Color("#396353"),OAK][seed%4]
	var tiles: Color = [Color("#883e2f"),Color("#a15136"),Color("#754539"),SLATE][seed%4]
	if manor or tall or kind=="chapel": tiles = SLATE
	if tribal: tiles = Color("#ba8843")
	var wall: Color = [LIME,Color("#e1bc89"),Color("#d8c4ae"),Color("#e8c9a6")][seed%4]
	if manor or tall: wall = Color("#c4b6a3")
	if tribal: wall = OAK
	var door := 2.25 if manor else (1.75 if inn else 1.22)
	# An uninterrupted path joins the street to the middle of the room.
	_block(Vector3(0,h/2,-z),Vector3(w,h,.32),wall)
	for s in [-1,1]:
		_block(Vector3(s*x,h/2,0),Vector3(.32,h,d),wall)
		_block(Vector3(s*(x+door)/2,h/2,z),Vector3(x-door,h,.32),wall)
		_piece(Vector3(s*door,1.5,z),Vector3(.24,3,.54),TIMBER)
		_piece(Vector3(s*(x+door)/2,.29,z),Vector3(x-door,.58,.54),STONE)
		_piece(Vector3(s*x,.29,0),Vector3(.52,.58,d),STONE)
		_piece(Vector3(s*(door-.1),1.34,z-1.11),Vector3(.12,2.66,1.85),OAK)
		for y in [.38,2.17]:
			_piece(Vector3(s*(door-.1),y,z-1.1),Vector3(.16,.13,1.86),TIMBER)
	_block(Vector3(0,(h+2.85)/2,z),Vector3(door*2,h-2.85,.34),wall)
	_piece(Vector3(0,2.85,z),Vector3(door*2+.6,.21,.6),TIMBER)
	_piece(Vector3(0,-.06,0),Vector3(w,.15,d),OAK)
	_block(Vector3(0,h,0),Vector3(w+.74,.22,d+.85),TIMBER)
	var rise := minf(4.8,w*.43)
	_piece(Vector3(0,h+rise/2,0),Vector3(w+1,rise,d+1.4),tiles,0,true)
	_piece(Vector3(0,h+rise,0),Vector3(.32,.28,d+1.65),TIMBER)
	if not tribal:
		_piece(Vector3(x*.56,h+rise*.565,-z*.47),Vector3(.84,rise*1.13,.94),STONE)
		_piece(Vector3(x*.56,h+rise*1.13,-z*.47),Vector3(1.08,.24,1.17),TIMBER)
	for s in [-1,1]:
		for f in floors:
			_piece(Vector3(0,f*3.6+.09,s*z),Vector3(w+.55,.24,.55),TIMBER)
			_piece(Vector3(s*x,f*3.6+.09,0),Vector3(.55,.24,d+.55),TIMBER)
		for j in 4:
			_piece(Vector3(x*s,h/2,d*(j/3.0-.5)),Vector3(.39,h,.39),TIMBER)
		var bays := maxi(1,roundi((x-door)/3.35))
		var span := (x-door)/bays
		for i in bays:
			var mid: float = s*(door+span*(i+.5))
			for face in [-z,z]:
				_piece(Vector3(s*(door+i*span),h/2,face),Vector3(.28,h,.48),TIMBER)
				for f in floors:
					_window(Vector3(mid,1.84+f*3.6,face+signf(face)*.19),trim)
			if span>2:
				_piece(Vector3(mid,.94,z+.2),Vector3(.14,span*.56,.17),TIMBER,-s*1.12)
		for f in floors:
			for j in [-1,1]:
				_piece(Vector3(s*x,1.9+3.6*f,j*z*.34),Vector3(.38,1.69,1.69),TIMBER)
				_piece(Vector3(s*x,1.9+3.6*f,j*z*.34),Vector3(.41,1.4,1.39),GLASS)
				_piece(Vector3(s*x,1.9+3.6*f,j*z*.34),Vector3(.43,1.48,.1),TIMBER)
				_piece(Vector3(s*x,1.9+3.6*f,j*z*.34),Vector3(.43,.1,1.46),TIMBER)
		_piece(Vector3(s*x*.5,h+rise*.5,z+.75),Vector3(.22,sqrt(x*x+rise*rise)+.65,.21),TIMBER,s*atan2(x,rise))
		for j in range(1,7):
			_piece(Vector3(s*(x+.5)*j/7,h+rise*(1-j/7.0),0),Vector3(.12,.09,d+1.53),tiles.darkened(.23))
	_piece(Vector3(0,h+.33*rise,z+.72),Vector3(.22,rise*.65,.18),TIMBER)
	# Exposed rafters, king post and collar ties on the street gable.
	for tier in [0.2,0.51]:
		_piece(Vector3(0,h+rise*tier,z+.734),Vector3(w*(1-tier),.17,.19),TIMBER)
	for j in range(1,ceili(x/1.65)):
		var gap := 1.65*j
		var timber_h := rise*(1-gap/(x+.5))
		for side in [-1,1]:
			_piece(Vector3(gap*side,h+timber_h*.5,z+.72),Vector3(.14,timber_h,.18),TIMBER)
	for side in [-1,1]:
		_piece(Vector3(side*x*.22,h+rise*.255,z+.81),Vector3(.16,sqrt(pow(x*.44,2)+pow(rise*.5,2)),.12),TIMBER,-side*atan2(x*.44,rise*.5))
		for j in range(0,ceili(h/.5)):
			if not large and not tall and j>1: break
			_piece(Vector3(side*(x-.08),.25+j*.5,z+.1),Vector3(.65+.23*(j%2),.466,.5),STONE.lightened((j%3)*.065))
	if floors>1: _window(Vector3(0,5.42,z+.19),trim)
	if SHOP.has(kind): _sign(Vector3(0,3.3,z+.43),SHOP[kind],5.25 if large else 3.2)
	if large or tall or kind=="chapel":
		for s in [-1,1]:
			var bx: float = s*(x-.66 if not manor else 6.8)
			_piece(Vector3(bx,4.72,z+.51),Vector3(1.21,3.95,.075),FLAG if not inn else RED)
			_piece(Vector3(bx,5.13,z+.56),Vector3(.62,.62,.06),BRASS,PI/4)
			_piece(Vector3(bx,6.78,z+.51),Vector3(1.62,.11,.16),BRASS)
	if manor:
		for side in [-1,1]:
			# A stepped cornice and capitals break up the portico silhouette.
			for j in 4:
				for y in [.16,3.16,3.33]:
					_piece(Vector3(3.25*side,y,z+1.05+j),Vector3(.73,.16,.74),LIME)
			_piece(Vector3(side*1.99,4.87,z+5.54),Vector3(4.68,.19,.25),OAK,-side*.488)
			_piece(Vector3(side*1.99,4.68,z+5.55),Vector3(4.58,.064,.24),BRASS,-side*.488)
			for j in 3:
				var planter := Vector3(side*(5.5+j*3.7),0,z+1.22)
				_piece(planter+Vector3.UP*.31,Vector3(3.55,.62,1.1),STONE)
				_piece(planter+Vector3.UP*.62,Vector3(3.67,.12,1.17),LIME)
				for k in 9:
					var leaf := planter+Vector3((k-4)*.38,.88+.063*sin(k*7.6),.12*cos(k))
					_piece(leaf,Vector3(.59,.54,.77),Color("#395f49") if k%2 else Color("#527449"),k*.17)
					for l in 3:
						_piece(leaf+Vector3(.13*(l-1),.29+.13*cos(l+k),.28*sin(k+l)),Vector3(.145,.17,.14),Color("#da7556") if (k+l)%3 else Color("#ffe2b6"),l*.51)
			_piece(Vector3(12*side,h+2.8,0),Vector3(11,5.6,d+2),SLATE,0,true)
			_piece(Vector3(12*side,h+1.5,z+1.02),Vector3(1.44,1.44,.11),BRASS,PI/4)
			for j in 4:
				_piece(Vector3(side*3.25,1.65,z+1.05+j),Vector3(.52,3.3,.52),STONE)
		for side in [-1,1]:
			for j in [0,1,2]:
				var u: float = side*(10.7+j*3.65)
				_piece(Vector3(u,4.5,z+.34),Vector3(.45,9,.7),STONE)
				_piece(Vector3(u,8.88,z+.34),Vector3(.88,.33,.88),LIME)
			_piece(Vector3(side*12,h+1.61,z+1.22),Vector3(2.45,2.45,.18),FLAG,PI/4)
			_piece(Vector3(side*12,h+1.61,z+1.36),Vector3(1.32,1.32,.18),BRASS,PI/4)
		_piece(Vector3(0,3.69,z+2.7),Vector3(7.6,.48,5.5),STONE)
		_piece(Vector3(0,4.84,z+2.7),Vector3(7.9,2.1,5.6),SLATE,0,true)
	if tall:
		_piece(Vector3(0,h+rise+1.28,0),Vector3(.1,3.4,.1),TIMBER)
		_piece(Vector3(1.22,h+rise+2.3,0),Vector3(2.4,1.12,.09),FLAG)
	if kind=="chapel":
		_piece(Vector3(0,h+rise+.74,z),Vector3(.25,2.8,.26),BRASS)
		_piece(Vector3(0,h+rise+1.22,z),Vector3(1.67,.21,.27),BRASS)
	if inn:
		for i in range(-9,10):
			_piece(Vector3(i,3.53,z+2.61),Vector3(.99,.49,.13),RED if i%2 else LIME)
		_piece(Vector3(0,3.87,z+1.3),Vector3(w,.22,2.66),RED,0,false,.14)
		for i in [-8,-4,4,8]: _piece(Vector3(i,1.86,z+2.45),Vector3(.23,3.72,.23),TIMBER)
	detail = true
	_furnish(kind,x,z,h,trim)
	detail = false

func _table(p: Vector3, length: float, feast := false) -> void:
	_block(p+Vector3.UP*.79,Vector3(1.28,.15,length),OAK)
	for s in [-1,1]:
		for t in [-1,1]:
			_piece(p+Vector3(.46*s,.38,(length/2-.28)*t),Vector3(.14,.76,.14),TIMBER)
		if feast:
			_block(p+Vector3(1.06*s,.43,0),Vector3(.41,.18,length-.3),TIMBER)
			for t in [-1,1]:
				_piece(p+Vector3(1.06*s,.2,t*(length*.5-.45)),Vector3(.26,.41,.26),TIMBER)
			for i in floori(length):
				var q := p+Vector3(.38*s,.9,i-length/2+.5)
				_piece(q,Vector3(.33,.035,.34),LIME)
				_piece(q+Vector3(-.18*s,.1,.23),Vector3(.12,.23,.12),BRASS)

func _bed(p: Vector3, color: Color) -> void:
	_block(p+Vector3.UP*.31,Vector3(1.65,.62,2.44),TIMBER)
	_piece(p+Vector3.UP*.68,Vector3(1.61,.17,2.37),LIME)
	_piece(p+Vector3(0,.8,.31),Vector3(1.66,.13,1.68),color)
	_piece(p+Vector3(0,.85,-.83),Vector3(1.28,.22,.46),LIME)
	_piece(p+Vector3(0,.84,-1.22),Vector3(1.73,.9,.16),OAK)

func _shelf(p: Vector3) -> void:
	_block(p+Vector3.UP*1.18,Vector3(2.9,2.36,.47),TIMBER)
	for i in 3:
		for j in 11:
			var h := .34+.04*((j*7+i)%6)
			_piece(p+Vector3(-1.23+.246*j,.31+i*.68+h*.5,.23),Vector3(.19,h,.17),[RED,FLAG,OAK,BRASS][(i+j*3)%4])

func _fire(p: Vector3) -> void:
	_block(p+Vector3.UP*1.4,Vector3(2.55,2.8,.73),STONE)
	_piece(p+Vector3(0,.83,.38),Vector3(1.77,1.65,.1),Color("#251a18"))
	_piece(p+Vector3(0,1.8,.44),Vector3(2.85,.22,.5),TIMBER)
	for j in 6:
		_piece(p+Vector3((j-2.5)*.24,.32,.54),Vector3(.23,.65+(j%3)*.16,.26),GLASS,(j-2.5)*.2)
	_light(p+Vector3(0,1,1.1),6,2.4)

func _furnish(kind: String, x: float, z: float, h: float, trim: Color) -> void:
	var manor := kind=="manor"
	var inn := kind=="pub"
	var large := manor or inn
	for j in range(1,ceili(2*z)):
		_piece(Vector3(0,.018,j-z),Vector3(2*x,.012,.026),TIMBER)
	for j in range(1,ceili(2*z),3):
		_piece(Vector3(0,h-.27,j-z),Vector3(x*2,.43,.28),OAK)
	if not inn:
		_piece(Vector3(0,.031,0),Vector3(2.11,.022,2*z-.4),trim if not large else RED)
		for s in [-1,1]:
			_piece(Vector3(s*.97,.046,0),Vector3(.05,.012,2*z-.44),BRASS)
	if large:
		_gallery(x,z,manor)
		for s in [-1,1]:
			_table(Vector3(s*3.48,0,0),8 if manor else 4,true)
			if manor:
				_shelf(Vector3(s*11,0,-z+.45))
				_bed(Vector3(s*16,0,-z+2),FLAG)
				_table(Vector3(s*12,0,3),3)
				# Two doorways in each partition lead to the private wings.
				for side in [-1,1]:
					_block(Vector3(s*8.6,1.8,side*(z-2)),Vector3(.28,3.6,4),LIME)
				_block(Vector3(s*8.6,1.8,0),Vector3(.28,3.6,6),LIME)
				_light(Vector3(s*13,2.6,1),10,1.9)
		_fire(Vector3(-4.6,0,-z+.63))
		for side in [-1,1]:
			for j in [-2,0,2]:
				var f := Vector3(side*(8.25 if manor else 5.35),3.31,j*2.32)
				_piece(f,Vector3(.09,2.36,1.3),FLAG if manor else RED)
				_piece(f+Vector3(-side*.068,.26,0),Vector3(.1,.64,.64),BRASS,0,false,PI/4)
			for j in range(-6,7,3):
				_piece(Vector3(side*1.08,.036,j),Vector3(.15,.022,.15),BRASS,0,false,0)
		_light(Vector3(0,4,0),13,2.9)
		_light(Vector3(0,3,z-2),8,1.6)
		for j in [-2.6,2.6]:
			_piece(Vector3(0,5.85,j),Vector3(.06,2.6,.06),TIMBER)
			_piece(Vector3(0,4.5,j),Vector3(3.4,.11,.15),BRASS)
			for i in [-1.53,-.73,.73,1.53]:
				_piece(Vector3(i,4.7,j),Vector3(.14,.39,.14),GLASS)
		if inn:
			_block(Vector3(0,.57,-4.4),Vector3(6.8,1.14,.94),TIMBER)
			_piece(Vector3(0,1.19,-4.4),Vector3(7.16,.16,1.26),OAK)
			for k in [-2,-1,0,1,2]:
				_barrel(Vector3(k*1.14,.14,-z+.85),.9)
			_piece(Vector3(0,1.31,-z+.8),Vector3(6.28,.16,1.41),TIMBER)
			for i in 19:
				var bottle := Vector3(i*.31-2.8,1.62,-z+.89)
				var glass := [Color("#285447"),Color("#64302d"),Color("#bb8243")][i%3] as Color
				_piece(bottle,Vector3(.19,.43,.19),glass)
				_piece(bottle+Vector3.UP*.25,Vector3(.085,.24,.085),glass)
				_piece(bottle+Vector3.UP*.42,Vector3(.095,.085,.095),BRASS)
			for i in 4:
				var seat := Vector3(-2.42+i*1.59,0,-3.32)
				_piece(seat+Vector3.UP*.69,Vector3(.64,.14,.64),OAK)
				for side in [-1,1]:
					_piece(seat+Vector3(.21*side,.32,0),Vector3(.1,.64,.5),TIMBER)
			for i in 7:
				_piece(Vector3(-2.7+i*.9,1.41,-4.4),Vector3(.2,.32,.2),BRASS)
			for i in 4:
				_barrel(Vector3(8.8,0,-6+i*1.58),1.2)
		else:
			_block(Vector3(0,.53,-z+2),Vector3(2.2,1.06,1.8),OAK)
			_piece(Vector3(0,1.62,-z+1.25),Vector3(2.4,3.24,.31),RED)
			for side in [-1,1]:
				_piece(Vector3(side*1.18,1.86,-z+1.26),Vector3(.24,3.72,.34),BRASS)
				_piece(Vector3(side*1.11,1.14,-z+2),Vector3(.24,.34,1.72),TIMBER)
				_piece(Vector3(side*2.43,2.14,-z+.34),Vector3(1.54,3.84,.19),FLAG)
				_piece(Vector3(side*2.43,2.51,-z+.48),Vector3(.76,.76,.18),BRASS,PI/4)
			_piece(Vector3(0,2.58,-z+1.44),Vector3(.65,.65,.07),BRASS,PI/4)
	elif kind=="chapel":
		for side in [-1,1]:
			for j in 6:
				_block(Vector3(side*4,.45,j*2-4),Vector3(4,.35,.61),OAK)
		_fire(Vector3(0,0,-z+.65))
		_light(Vector3(0,4,0),13,3)
	else:
		_bed(Vector3(-x+1.39,0,-z+1.99),trim)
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
	_block(Vector3(-x+1.58,3.49,(z+front-.6)*.5),Vector3(3.16,.22,z-front+.6),OAK)
	_block(Vector3(0,3.49,-z+1.8),Vector3(x*2,.22,3.6),OAK)
	for side in [-1,1]:
		var outside := x if side==1 else x-3.16
		_block(Vector3(side*(outside+edge)/2,3.49,1.8),Vector3(outside-edge,.22,2*z-3.6),OAK)
		for i in range(ceil(rear),floor(z),3):
			_piece(Vector3(side*edge,2.25,i),Vector3(.28,4.5,.28),TIMBER)
		_block(Vector3(side*edge,4.1,1.8),Vector3(.15,1,2*z-3.6),TIMBER)
		_bed(Vector3(side*(edge+1.52),3.6,z-2.2),RED if manor else FLAG)
		_light(Vector3(side*(edge+1.3),5.4,0),8,1.35)
	_block(Vector3(0,4.07,rear),Vector3(edge*2,.94,.13),TIMBER)
	if manor:
		_shelf(Vector3(3.6,3.6,-z+.5))
		_table(Vector3(14,3.6,2),3.2,true)
		_shelf(Vector3(14,3.6,-z+.5))
		_bed(Vector3(-12,3.6,-3),RED)
		_block(Vector3(-13,1.75,front+1.8),Vector3(3,3.5,.24),LIME)
	_light(Vector3(0,5.75,-z+2),12,1.5)
	# Low risers are visual. One matching ramp avoids snagging the capsule.
	for i in 20:
		var top := (i+1)*.18
		_piece(Vector3(stair_x,top-.14,front-(i+.5)*.4),Vector3(2.65,.27,.42),OAK)
		_piece(Vector3(stair_x,top-.05,front-i*.4),Vector3(2.66,.09,.055),BRASS)
	var pitch := atan2(3.6,8)
	_solid(Vector3(stair_x,1.71,front-3.64),Vector3(2.65,.17,sqrt(76.96)),pitch)
	_piece(Vector3(stair_x+1.31,2.7,front-4),Vector3(.14,.16,sqrt(76.96)),TIMBER,0,false,pitch)
	for i in 6:
		_piece(Vector3(stair_x+1.31,.45+i*.72,front-i*1.6),Vector3(.13,.9,.13),TIMBER)
	_piece(Vector3(stair_x-1.42,1.62,front),Vector3(.17,3.24,.17),TIMBER)
	_piece(Vector3(stair_x,3.15,front),Vector3(3.02,.15,.18),TIMBER)
	_sign(Vector3(stair_x,2.72,front), "PRIVATE ROOMS" if manor else "GUEST ROOMS",2.9)

func _fortifications() -> void:
	for r in Game.world.meta.ramparts:
		var center := Vector3(r[0],8.7,r[1])
		_block(center,Vector3(r[2],5.4,r[3]),STONE)
		_piece(center+Vector3.UP*2.65,Vector3(r[2]+.36,.35,r[3]+.36),TIMBER)
		var length := maxf(r[2],r[3])
		var axis := Vector3.RIGHT if r[2]>r[3] else Vector3.BACK
		for j in floori(length/2.4):
			_piece(center+Vector3.UP*3.27+axis*(j*2.4-length/2+1.2),Vector3(1.43,1.2,1.43),STONE)
	for gate in [[-48,88,0],[-52,-120,2],[-84,-78,3],[-84,-22,3],[84,-66,1]]:
		frame = Transform3D(Basis(Vector3.UP,gate[2]*PI/2),Vector3(gate[0],6,gate[1]))
		for s in [-1,1]:
			var p := Vector3(s*7,0,0)
			_block(p+Vector3.UP*4.6,Vector3(5.6,9.2,6),STONE)
			_piece(p+Vector3.UP*9.15,Vector3(6.36,.36,6.75),TIMBER)
			_piece(p+Vector3.UP*10.9,Vector3(6.34,3.5,6.74),SLATE,0,true)
			for t in [-1,1]:
				for i in 17:
					var y := .27+i*.52
					_piece(p+Vector3(t*2.52,y,0),Vector3(.83+(i%2)*.4,.49,6.16),STONE.lightened(.06*(i%3)))
				for y in [1.01,7.8,8.8]:
					_piece(p+Vector3(0,y,0),Vector3(5.95,.26,6.36),TIMBER)
				for j in [-1,1]:
					_piece(p+Vector3(j*1.49,5.1,t*3.06),Vector3(.33,1.86,.15),TIMBER)
				_piece(p+Vector3(0,5,t*3.04),Vector3(1.72,5,.15),FLAG)
				_piece(p+Vector3(0,5.3,t*3.14),Vector3(.88,.88,.05),BRASS,PI/4)
				_piece(Vector3(s*3.84,4.55,t*1.14),Vector3(.62,3.67,.45),TIMBER,s*.65)
		_block(Vector3(0,6.75,0),Vector3(9,2.34,3.75),STONE)
		_piece(Vector3(0,7.97,0),Vector3(10,.34,4.2),TIMBER)
		for j in range(-7,8):
			_piece(Vector3(j*.53,5.67,1.72),Vector3(.16,1.56,.15),TIMBER)
		_sign(Vector3(0,6.66,1.96),"FRONTERA",6)
	frame = Transform3D.IDENTITY

func _streets() -> void:
	# Paved streets follow the same axes as the plots. Rectangles share a
	# world-space stone pattern. No colliders or changes to ground elevation.
	var shader := Shader.new()
	shader.code = """
shader_type spatial;
uniform float mud = 0.0;
uniform float wet = 0.0;
varying vec2 road;
float hash(vec2 p){ return fract(sin(dot(p,vec2(41.3,289.1)))*43758.54); }
float blot(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f);
 return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+vec2(1,1)),f.x),f.y); }
void vertex(){ road=(MODEL_MATRIX*vec4(VERTEX,1.)).xz; }
void fragment(){
 vec2 uv=road*vec2(1.9,3.0);
 uv.x+=mod(floor(uv.y),2.)*.5;
 vec2 cell=floor(uv);
 float n=fract(sin(dot(cell,vec2(12.989,78.233)))*43758.54);
 vec2 p=abs(fract(uv)-.5);
 float seam=1.-smoothstep(.43,.49,max(p.x,p.y)+.1*min(p.x,p.y));
 float fade=1.-smoothstep(9.,36.,length(VERTEX));
 ALBEDO=mix(vec3(.42,.385,.34),mix(vec3(.22,.2,.18),vec3(.41,.38,.35)+.13*n,seam),fade);
 ROUGHNESS=.95;
 // Mud over the old stones: ruts along the longer way, puddles in the blots.
 float n1=blot(road*.55)*.6+blot(road*1.9)*.4;
 float cover=smoothstep(1.02-mud*1.06,1.18-mud*1.06,n1+.02);
 float puddle=smoothstep(.60,.68,blot(road*.34+7.))*cover*(.45+.55*wet);
 vec3 dirt=mix(vec3(.19,.125,.075),vec3(.33,.235,.15),n1)*(1.-.3*wet);
 ALBEDO=mix(ALBEDO,mix(dirt,vec3(.17,.17,.165),puddle),cover);
 ROUGHNESS=mix(ROUGHNESS,mix(.93,.12,puddle),cover);
}"""
	for i in 2:
		var each := ShaderMaterial.new()
		each.shader = shader
		street_mats.append(each)
	var paths: Array = Game.world.meta.streets
	for i in paths.size():
		var rect: Array = paths[i]
		var road := MeshInstance3D.new()
		var plane := PlaneMesh.new()
		plane.size = Vector2(rect[2],rect[3])
		road.mesh = plane
		road.name = "Street_%d" % i
		road.material_override = street_mats[0 if i < 2 else 1]
		road.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		road.position = Vector3(rect[0],(9 if rect[0]<-200 else 6)+.008+i*.00045,rect[1])
		add_child(road)
	for i in 3:
		var p := Vector3(-59 + 7*i,6,-87)
		_piece(p+Vector3.UP,Vector3(.18,2,.18),TIMBER)
		_piece(p+Vector3.UP*1.35,Vector3(1.6,.16,.16),OAK)
		_piece(p+Vector3.UP*1.65,Vector3(.55,.85,.55),Color("#d5a853"))
	for side in [-1,1]:
		for i in 4:
			var p := Vector3(-48+side*8,6,17+i*6 if i<2 else 47+(i-2)*18)
			if i==1 and side==1: continue
			_stall(p,[RED,FLAG,Color("#427060"),BRASS][(i+side+4)%4])
		for i in 5:
			var p := Vector3(-48+side*5.6,6,34+i*11)
			_piece(p+Vector3.UP*1.8,Vector3(.16,3.6,.16),TIMBER)
			_piece(p+Vector3.UP*3.6,Vector3(.85,.2,.85),TIMBER)
			_piece(p+Vector3.UP*3.15,Vector3(.48,.67,.48),GLASS)
			street_lamps.append(_light(p+Vector3.UP*3,6,1.2))
	for loc in [Vector3(-56,6,31),Vector3(33,6,-74),Vector3(-278,9,-127)]:
		var well := preload("res://assets/models/village/well.glb").instantiate()
		add_child(well)
		well.position = loc

func _stall(p: Vector3, color: Color) -> void:
	for s in [-1,1]:
		for t in [-1,1]:
			_piece(p+Vector3(1.64*s,1.35,1.13*t),Vector3(.13,2.7,.13),TIMBER)
	_block(p+Vector3.UP*.52,Vector3(3.4,1.04,1.22),OAK)
	for i in 9:
		var c := color if i%2==0 else LIME
		_piece(p+Vector3((i-4)*.45,2.8,0),Vector3(.45,.14,3.1),c,0,false,.11)
		_piece(p+Vector3((i-4)*.45,2.47,1.53),Vector3(.45,.38,.09),c)
		for j in 3:
			_piece(p+Vector3((i-4)*.34,1.15,j*.31-.3),Vector3(.24,.23,.23),[BRASS,RED,Color("#689649")][i/3],i*.4)

func _barrel(p: Vector3, scale_factor: float) -> void:
	for band in [[.55,1.1,.51,OAK],[.55,.55,.56,OAK],[.31,.074,.58,TIMBER],[.79,.074,.58,TIMBER],[1.05,.066,.53,TIMBER]]:
		var item := MeshInstance3D.new()
		var barrel := CylinderMesh.new()
		barrel.radial_segments = 12
		barrel.top_radius = band[2]*scale_factor
		barrel.bottom_radius = barrel.top_radius
		barrel.height = band[1]*scale_factor
		var material := StandardMaterial3D.new()
		material.albedo_color = band[3]
		barrel.material = material
		item.mesh = barrel
		item.position = frame*(p+Vector3.UP*band[0]*scale_factor)
		item.visibility_range_end = 46
		add_child(item)
	_solid(p+Vector3.UP*.55*scale_factor,Vector3.ONE*1.04*scale_factor)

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

func _tunnel() -> void:
	# An east-west adit with six metres of headroom and a continuous roof.
	var rock := Color("#463f43")
	_piece(Vector3(312,31,-72),Vector3(104,4,16),rock)
	_solid(Vector3(312,31,-72),Vector3(104,4,16))
	for side in [-1,1]:
		var z: float = -72+side*5.8
		_piece(Vector3(312,26,z),Vector3(104,7,2),rock)
		_solid(Vector3(312,26,z),Vector3(104,7,2))
		_piece(Vector3(312,23.1,-72+side),Vector3(104,.14,.14),STONE)
		for x in range(260,365,8):
			_piece(Vector3(x,26,-72+side*4.45),Vector3(.54,6,.54),OAK)
			_piece(Vector3(x,27,-72+side*4.1),Vector3(.32,.6,.32),GLASS)
	for x in range(260,365,8):
		_piece(Vector3(x,28.6,-72),Vector3(.65,.7,10),TIMBER)
	for x in range(260,365,2):
		_piece(Vector3(x,23.04,-72),Vector3(.32,.1,3.4),TIMBER)
	_piece(Vector3(364,26,-72),Vector3(1,7,12),rock)
	_solid(Vector3(364,26,-72),Vector3(1,7,12))

func _flush() -> void:
	for key in batches:
		var mesh: PrimitiveMesh = PrismMesh.new() if key.x else BoxMesh.new()
		var material := ShaderMaterial.new()
		material.shader = preload("res://assets/shaders/painted.gdshader")
		material.set_shader_parameter("srgb_vertices",true)
		material.set_shader_parameter("dab",2.3)
		mesh.material = material
		var instances := MultiMesh.new()
		instances.transform_format = MultiMesh.TRANSFORM_3D
		instances.use_colors = true
		instances.mesh = mesh
		instances.instance_count = batches[key].size()
		for i in instances.instance_count:
			instances.set_instance_transform(i,batches[key][i][0])
			instances.set_instance_color(i,batches[key][i][1])
		var view := MultiMeshInstance3D.new()
		view.multimesh = instances
		view.visibility_range_end = 90 if key.w else 370
		add_child(view)
	batches.clear()
