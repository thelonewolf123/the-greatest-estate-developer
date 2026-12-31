class_name Chatter
extends CanvasLayer
## Speech over people's heads while the game goes on: nothing stops, nothing has to be pressed.

static var me: Chatter
var _on := {}                            ## Figure -> [Bubble, seconds left]


func _ready() -> void:
	me = self
	layer = 7
	process_mode = Node.PROCESS_MODE_PAUSABLE


func _exit_tree() -> void:
	if me == self: me = null


## A short line over somebody's head. False when they cannot be seen (say it some other way).
static func say(who: Figure, text: String, kind := "say", seconds := 0.0) -> bool:
	if me == null or not is_instance_valid(who): return false
	var r := Director.rect_of(who, me.get_viewport().get_camera_3d())
	if not r.has_area(): return false
	me.hush(who)
	var b := Bubble.new()
	me.add_child(b)
	b.setup(kind, text.to_upper() if kind != "system" else text, 300.0)
	b.scale = Vector2.ONE
	me._on[who] = [b, seconds if seconds > 0.0 else 1.2 + text.length() * .045]
	me._place(who, b)
	b.pop()
	return true


func hush(who: Figure) -> void:
	if _on.has(who):
		if is_instance_valid(_on[who][0]): _on[who][0].queue_free()
		_on.erase(who)


func clear() -> void:
	for who in _on.keys():
		if is_instance_valid(_on[who][0]): _on[who][0].queue_free()
	_on.clear()


func _place(who: Figure, b: Bubble) -> void:
	var r := Director.rect_of(who, get_viewport().get_camera_3d())
	b.visible = r.has_area()
	if not b.visible: return
	var page := get_viewport().get_visible_rect().size
	var at := Vector2(r.get_center().x - b.size.x * .3, r.position.y - b.size.y - 26.0)
	if at.y < 60.0: at = Vector2(r.end.x + 24.0 if r.end.x + 30.0 + b.size.x < page.x else r.position.x - b.size.x - 24.0, 64.0)
	b.position = at.clamp(Vector2(16, 60), (page - b.size - Vector2(16, 90)).max(Vector2(17, 61)))
	b.point_at(r.get_center())


func _process(delta: float) -> void:
	for who in _on.keys():
		_on[who][1] -= delta
		if _on[who][1] <= 0.0 or not is_instance_valid(who):
			if is_instance_valid(_on[who][0]): _on[who][0].queue_free()
			_on.erase(who)
			continue
		_place(who, _on[who][0])
