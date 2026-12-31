extends Node
## Shows all eight Bubble kinds in a 4x2 grid on grey and saves a PNG.
## Run: godot --rendering-driver opengl3 --path . res://tools/shot_bubbles.tscn --resolution 1600x900 -- /tmp/bubbles.png

const BACKDROP_COLOR := Color("#9fb4c4")

func _ready() -> void:
	var bg := ColorRect.new()
	bg.color = BACKDROP_COLOR
	bg.anchor_right = 1.0
	bg.anchor_bottom = 1.0
	bg.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(bg)

	var samples := {
		"say": "We leave at dawn, before the guards change.",
		"shout": "GET DOWN!",
		"think": "Why is the door already open?",
		"loud": "BANG!",
		"weak": "I... I can still walk.",
		"beat": "...",
		"caption": "Three days later, the road ran out.",
		"system": "A new quest has been issued.",
	}
	var cell := Vector2(400.0, 450.0)
	for i in Bubble.KINDS.size():
		var k: String = Bubble.KINDS[i]
		var col := i % 4
		var row := i / 4
		var bub := Bubble.new()
		add_child(bub)
		bub.setup(k, samples.get(k, "..."), 240.0)
		var mid := Vector2(col * cell.x + 200.0, row * cell.y + 125.0)
		bub.position = mid - bub.size * 0.5
		bub.point_at(mid + Vector2(46.0, 118.0))

	for i in 40:
		await get_tree().process_frame
	await RenderingServer.frame_post_draw
	var args := OS.get_cmdline_user_args()
	var out := "/tmp/bubbles.png"
	if args.size() > 0:
		out = args[0]
	var img := get_viewport().get_texture().get_image()
	img.save_png(out)
	print("saved ", out, " ", img.get_size())
	get_tree().quit()
