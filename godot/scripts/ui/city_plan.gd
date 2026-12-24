extends Control
## North-up survey. One metre on the street is two pixels at design resolution.
const ORIGIN := Vector2(260,290)
const INK := Color("#372c25")
const PAPER := Color("#ddc596")
const LINES := Color("#b49871")
const NAMES := {"pub":"The Copper Stag","manor":"Frontera Manor","home":"Town house","cloth":"Weaver","books":"Bookseller","forge":"Smithy","potter":"Pottery","baker":"Bakery","guild":"Guildhall"}
var plots := []
var label := "Move over a building to identify it"

func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_STOP
	for b in Game.world.meta.buildings:
		if absf(b[1])>84 or absf(b[2]+16)>105: continue
		var size_m := Vector2(b[3],b[4])
		var angle := float(b[5] if b.size()>5 else 0)*PI/2
		var size_px := size_m if is_zero_approx(sin(angle)) else Vector2(size_m.y,size_m.x)
		var center := ORIGIN+Vector2(b[1],b[2])*2
		var entry := center+Vector2(sin(angle),cos(angle))*size_m.y
		plots.append([Rect2(center-size_px,size_px*2),entry,b[0]])
	mouse_exited.connect(func():
		label = "Move over a building to identify it"
		queue_redraw())

func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion:
		label = "Move over a building to identify it"
		for plot in plots:
			if plot[0].grow(1).has_point(event.position):
				label = NAMES.get(plot[2],str(plot[2]).capitalize())
				break
		queue_redraw()

func _caption(at: Vector2, value: String, font_size := 13, color := INK) -> void:
	var font := ThemeDB.fallback_font
	var x := font.get_string_size(value,HORIZONTAL_ALIGNMENT_LEFT,-1,font_size).x/2
	draw_string_outline(font,at-Vector2(x,0),value,HORIZONTAL_ALIGNMENT_LEFT,-1,font_size,4,PAPER)
	draw_string(font,at-Vector2(x,0),value,HORIZONTAL_ALIGNMENT_LEFT,-1,font_size,color)

func _draw() -> void:
	draw_rect(Rect2(Vector2.ZERO,size),PAPER)
	for i in range(20,520,20):
		draw_line(Vector2(i,0),Vector2(i,520),Color(LINES,.25))
		draw_line(Vector2(0,i),Vector2(520,i),Color(LINES,.25))
	for p in Game.world.meta.get("streets",[]):
		if p[0]<-100: continue
		var span := Vector2(p[2],p[3])
		draw_rect(Rect2(ORIGIN+Vector2(p[0],p[1])*2-span,span*2),Color("#faeacf"))
	for p in Game.world.meta.ramparts:
		var span := Vector2(p[2],p[3])
		draw_rect(Rect2(ORIGIN+Vector2(p[0],p[1])*2-span,span*2),INK)
	for row in plots:
		var rect: Rect2 = row[0]
		var color := Color("#496078") if row[2] in ["manor","tower","chapel"] else Color("#a65b43")
		draw_rect(rect,color if not rect.has_point(get_local_mouse_position()) else Color("#d39938"))
		draw_rect(rect,INK,false,1)
		draw_circle(row[1],2.5,Color("#fff0cc"))
	for p in [[22,-77,"Manor"],[-52,-74,"Training yard"],[-48,20,"Copper Stag"],[0,4,"Commons"],[22,34,"Chapel"],[-48,101,"South Gate"],[-47,-49,"Guildhall"],[-51,53,"Market"]]:
		_caption(ORIGIN+Vector2(p[0],p[1])*2,p[2])
	_caption(Vector2(260,30),"F R O N T E R A",21)
	_caption(Vector2(476,51),"↑ N",16)
	_caption(Vector2(260,511),label,14)
	if is_instance_valid(Game.story):
		var m: Vector3 = Game.story.marker()
		var mark := ORIGIN+Vector2(m.x,m.z)*2
		if mark.is_finite() and Rect2(Vector2.ZERO,size).has_point(mark):
			draw_circle(mark,8,INK)
			draw_circle(mark,6,Color("#ffbb30"))
	if is_instance_valid(Game.player):
		var pos := Game.player.global_position
		var dot := ORIGIN+Vector2(pos.x,pos.z)*2
		if Rect2(Vector2.ZERO,size).has_point(dot):
			draw_circle(dot,6,Color.WHITE)
			draw_circle(dot,4,Color("#007e93"))
