extends Node
## Stills of the title screen and its "Earlier versions" page.
##   godot --rendering-driver opengl3 res://tools/shot_title.tscn --resolution 1280x720 -- <outdir>
func f(n: int) -> void:
	for i in n: await get_tree().process_frame
func _ready() -> void:
	var out: String = OS.get_cmdline_user_args()[0]
	get_tree().root.get_node("Game").use_test_save_root("shot_title")
	var main = load("res://scenes/main.tscn").instantiate()
	get_parent().add_child.call_deferred(main)
	await f(120)
	var names := []
	for b in main.menus._title_buttons.get_children(): names.append(b.text)
	print("TITLE ", names)
	get_viewport().get_texture().get_image().save_png(out + "/title.png")
	main.menus._on_earlier(true)
	await f(10)
	names = []
	for b in main.menus._title_buttons.get_children(): names.append(b.text)
	print("EARLIER ", names)
	get_viewport().get_texture().get_image().save_png(out + "/title-earlier.png")
	main.menus._on_back()
	await f(5)
	print("BACK ", main.menus._earlier_open)
	get_tree().quit()
