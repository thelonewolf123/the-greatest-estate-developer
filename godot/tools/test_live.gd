extends Node

## Windowed live test: boots the real game with a real renderer, plays the
## simulation for 600 frames, writes screenshots + a perf report, then checks
## that save/continue rebuilds the sim at (or past) the saved tick and position.
##
## Run: godot res://tools/test_live.tscn --resolution 1280x720 -- <out_dir>
## The first user arg is the output directory (default "user://test_live").

var failures: int = 0
var G
var main
var out_dir: String = "user://test_live"

const PERF_FRAMES := 600


func f(n: int) -> void:
	for i in n:
		await get_tree().process_frame


func pf(n: int) -> void:
	for i in n:
		await get_tree().physics_frame


## Press an action so the real controller path sees it, let one physics frame
## consume the press, then release and let the release settle.
func tap_action(action: String) -> void:
	Input.action_press(action)
	await pf(2)
	Input.action_release(action)
	await pf(2)


func check(name: String, ok: bool, detail: String = "") -> void:
	if ok:
		print("T PASS %s" % name)
	else:
		failures += 1
		print("T FAIL %s: %s" % [name, detail])


func shot(name: String) -> void:
	var img: Image = get_viewport().get_texture().get_image()
	var path: String = out_dir.path_join(name)
	var err: Error = img.save_png(path)
	if err != OK:
		print("T WARN screenshot %s failed: %s" % [path, error_string(err)])
	else:
		print("S screenshot ", path)


func boot() -> void:
	if main:
		main.queue_free()
		await f(5)
	main = load("res://scenes/main.tscn").instantiate()
	get_parent().add_child.call_deferred(main)
	await f(20)


func measure_perf() -> void:
	var start_ms: int = Time.get_ticks_msec()
	var start_tick: int = Sim.world.clock.tick
	var sum_fps: float = 0.0
	var sum_process: float = 0.0
	var max_process: float = 0.0
	var sum_draw: float = 0.0
	for _i in range(PERF_FRAMES):
		await get_tree().process_frame
		var process_ms: float = Performance.get_monitor(Performance.TIME_PROCESS) * 1000.0
		sum_fps += Engine.get_frames_per_second()
		sum_process += process_ms
		max_process = maxf(max_process, process_ms)
		sum_draw += Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)
	var elapsed_s: float = float(Time.get_ticks_msec() - start_ms) / 1000.0
	var ticks_advanced: int = Sim.world.clock.tick - start_tick
	var allowance: float = maxf(15.0, elapsed_s * 10.0 * 0.25)
	check(
		"sim_realtime",
		ticks_advanced > 0 and absf(float(ticks_advanced) - elapsed_s * 10.0) <= allowance,
		"ticks_advanced=%d expected=%.1f elapsed_s=%.3f" % [ticks_advanced, elapsed_s * 10.0, elapsed_s]
	)
	var report := {
		"avg_fps": sum_fps / float(PERF_FRAMES),
		"avg_process_ms": sum_process / float(PERF_FRAMES),
		"max_process_ms": max_process,
		"avg_draw_calls": sum_draw / float(PERF_FRAMES),
		"static_memory_mb": Performance.get_monitor(Performance.MEMORY_STATIC) / 1048576.0,
		"node_count": Performance.get_monitor(Performance.OBJECT_NODE_COUNT),
		"frames": PERF_FRAMES,
		"renderer": RenderingServer.get_video_adapter_name(),
	}
	var report_path: String = out_dir.path_join("perf.json")
	var file := FileAccess.open(report_path, FileAccess.WRITE)
	if file:
		file.store_string(JSON.stringify(report, "  "))
		file.close()
	print("PERF " + JSON.stringify(report))
	shot("play.png")


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	var args: PackedStringArray = OS.get_cmdline_user_args()
	if args.size() > 0 and args[0] != "":
		out_dir = args[0]
	DirAccess.make_dir_recursive_absolute(out_dir)

	G = get_tree().root.get_node("Game")
	G.use_test_save_root("test_live")

	await boot()
	await f(60)
	if DisplayServer.get_name() != "headless": shot("title.png")

	main.menus._start(true)
	await f(30)
	check("no survival tools", not main.player.has_node("Stake") and not main.player.has_node("Carry"))
	check("no settlement",not Sim.world.flags.has("settlement"))
	main.subtitles.hide()
	main.story.debug_jump("contract")
	check("off-site contract refused",not main.story.work("stake"))
	main.player.teleport(main.story.work_point()+Vector3(0,.2,1.7))
	main.rig.yaw = 0
	main.rig.pitch = -.4
	await pf(12)
	check("sign",main.story.work("stake"))
	await pf(15)
	check("on-site flues",main.story.work("stake"))
	await pf(142)
	var balance: int = Sim.world.flags.estate.cash
	var saved_tick: int = Sim.world.clock.tick
	var saved_pos: Vector3 = Game.player.global_position
	Game.save()
	if DisplayServer.get_name() != "headless":
		shot("flues.png")
		if not args.has("quick"): await measure_perf()
	await boot()
	main.menus._start(false)
	await pf(25)
	check("restore time",Sim.world.clock.tick>=saved_tick)
	check("restore position",Game.player.global_position.distance_to(saved_pos)<2)
	check("restore delivery once",Sim.world.flags.estate.cash==balance and main.story.project_step()[0]=="attack")
	check("restore flues",main.get_node("EstateProjects").ground.has_node("ondol"))
	main.menus.open_journal()
	main.menus._on_people_toggle()
	await f(10)
	if DisplayServer.get_name() != "headless": shot("estate.png")
	main.menus.close_journal()
	var w := SimWorld.new(9)
	w.flags.settlement = {"stockpile":12}
	G.Estate.prepare(w,Data.quest_index("arash"))
	var e: Dictionary = w.flags.estate
	check("legacy migration",not w.flags.has("settlement") and e.done.has("shield") and e.workers==12)
	var system = G.Estate.new()
	w.clock.tick += w.clock.ticks_per_day
	var cash: int = e.cash
	system.tick(w)
	check("orders, coal and payroll",e.cash==cash+42 and e.orders==6 and e.floors==2)
	system.tick(w)
	check("once per day",e.cash==cash+42)
	G.Estate.repay(e)
	check("repayment",e.cash==cash-58 and e.debt==1100)
	print("Estate failures ",failures)
	get_tree().quit(1 if failures else 0)
