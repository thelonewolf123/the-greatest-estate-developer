extends Node3D
## Root scene. Boot order:
##   1. World, sky, camera and menus (the title screen floats over the live world)
##   2. On New Game / Continue: load or reset Game.state, then build every
##      stateful system in dependency order and hand control to the Story.

var world: World
var nav: Nav
var daynight: DayNight
var rig: CameraRig
var menus: Menus
var player: Player
var hud: HUD
var dialogue: DialogueUI
var system_window: SystemWindow
var subtitles: Subtitles
var time_control: TimeControl
var story: Story
var npcs: NPCDirector
var spawner: Spawner

var _title_orbit := true
var _orbit_t := 0.0


func _ready() -> void:
	add_child(ExtraPacks.new())  # the web build's second part, fetched behind the title screen
	get_window().size_changed.connect(_fit_window)
	_fit_window()
	world = World.new()
	world.name = "World"
	add_child(world)
	var grass := Grass.new()
	grass.name = "Grass"
	world.add_child(grass)
	var villages := VillageView.new()
	villages.name = "Villages"
	world.add_child(villages)
	if world.places.has("manor"):
		world.add_child(preload("res://scripts/world/frontera.gd").new())
	var settings: Dictionary = Game.state.get("settings", {})
	grass.setup(world, Grass.count_for(float(settings.get("draw_distance", 700.0))))
	nav = Nav.new()
	nav.name = "Nav"
	add_child(nav)
	add_child(Ways.new())
	var fauna := preload("res://scripts/world/woodland.gd").new()
	fauna.name = "Wildlife"
	world.add_child(fauna)
	fauna.build(world,nav)
	daynight = DayNight.new()
	daynight.name = "DayNight"
	add_child(daynight)

	rig = CameraRig.new()
	rig.name = "CameraRig"
	add_child(rig)

	menus = Menus.new()
	menus.name = "Menus"
	add_child(menus)
	menus.apply_settings()
	menus.start_requested.connect(_start)
	menus.show_title()


## The window took another shape, went full screen, or the browser's zoom changed.
func _fit_window() -> void:
	var dense := maxf(DisplayServer.screen_get_scale(), 1.0) if OS.has_feature("web") else 1.0
	Lens.fit_ui(get_window(), dense)
	# Hi-DPI browsers would render the 3D scene at 2x (4x the pixels); render 3D at
	# CSS resolution and let the HUD stay crisp.
	var view := get_viewport()
	view.scaling_3d_mode = Viewport.SCALING_3D_MODE_BILINEAR
	view.scaling_3d_scale = clampf(1.0 / dense, 0.5, 1.0)


func _process(delta: float) -> void:
	if not _title_orbit:
		return
	# Slow orbit over the manor court behind the title screen.
	_orbit_t += delta * 0.05
	var c := world.place_position("manor" if world.places.has("manor") else "sinkhole")
	rig.global_position = c + Vector3(cos(_orbit_t) * 30.0, 14.0, sin(_orbit_t) * 30.0)
	rig.yaw = -_orbit_t + PI * 0.5
	rig.pitch = -0.28


## Where a new game wakes up (story.json "start"): the south road.
func _start_position() -> Vector3:
	var start: Dictionary = Data.raw.get("start", {})
	var at := world.place_position(str(start.get("place", "spawn")))
	var off: Array = start.get("offset", [0, 0])
	var x := at.x + float(off[0])
	var z := at.z + float(off[1])
	if start.has("y"):  # indoors, upstairs (Lloyd's room in the novel)
		return Vector3(x, float(start.y) + 1.0, z)
	return Vector3(x, world.height_at(x, z) + 1.0, z)


func _start(new_game: bool) -> void:
	Data.select_campaign(Game.mode)
	if new_game or not Game.load_save():
		Game.reset()
		Game.state.time = float(Data.raw.get("start", {}).get("hour", 9.0))
	if Game.open_mode() and new_game:
		Game.state.time = 7.4
	_title_orbit = false
	Game.begin_sim()
	menus.apply_settings()

	story = OpenStory.new() if Game.open_mode() else Story.new()
	story.name = "Story"
	add_child(story)

	player = Player.new()
	player.name = "Player"
	player.camera_rig = rig
	var interactor := Interactor.new()
	interactor.name = "Interactor"
	player.add_child(interactor)
	add_child(player)
	rig.target = player

	var spawn := _start_position()
	var pos := spawn
	if Game.state.position is Array and Game.state.position.size() == 3:
		pos = Vector3(Game.state.position[0], Game.state.position[1] + 0.5, Game.state.position[2])
	player.teleport(pos)
	player.respawn_point = spawn
	if new_game:
		# Wake facing the pub.
		var mouth := world.place_position("pub" if world.places.has("pub") else "sinkholeMouth")
		var look := mouth - pos
		rig.yaw = atan2(-look.x, -look.z)
		rig.pitch = -0.22
	if Game.open_mode():
		_start_open(new_game)
		return
	npcs = NPCDirector.new()
	npcs.name = "NPCs"
	add_child(npcs)
	spawner = Spawner.new()
	spawner.name = "Spawner"
	add_child(spawner)

	add_child(preload("res://scripts/world/project_sites.gd").new())
	add_child(Builder.new())
	if Game.mode == "novel":
		var guide := preload("res://scripts/world/wayfinding.gd").new()
		guide.name = "Wayfinding"
		guide.nav = nav
		add_child(preload("res://scripts/world/groves.gd").new())
		add_child(guide)
		add_child(preload("res://scripts/story/novel_bedroom.gd").new())
		add_child(PrologueSet.new())
		add_child(NovelLedger.new())
		add_child(SiteBoard.new())
		add_child(preload("res://scripts/world/first_street.gd").new())

	var weather := WeatherView.new()
	weather.name = "Weather"
	add_child(weather)

	var ambience := AmbienceView.new()
	ambience.name = "Ambience"
	add_child(ambience)

	hud = HUD.new()
	add_child(hud)
	var place_banner := PlaceBanner.new()
	place_banner.name = "PlaceBanner"
	add_child(place_banner)
	dialogue = DialogueUI.new()
	add_child(dialogue)
	system_window = SystemWindow.new()
	system_window.name = "SystemWindow"
	add_child(system_window)
	subtitles = Subtitles.new()
	subtitles.name = "Subtitles"
	add_child(subtitles)
	time_control = TimeControl.new()
	time_control.name = "TimeControl"
	add_child(time_control)

	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	Events.game_started.emit(new_game)
	story.start(new_game or not Game.flag("story_started"))
	Game.set_flag("story_started")


## The open-world slice: its own people, town, companion and books on the same
## world, player, weather and interface.
func _start_open(new_game: bool) -> void:
	rig.first_person = false
	add_child(OpenTown.new())
	add_child(OpenFolk.new())
	add_child(OpenCompanion.new())
	add_child(OpenSite.new())
	add_child(Builder.new())
	if Game.mode == "novel":
		var guide := preload("res://scripts/world/wayfinding.gd").new()
		guide.name = "Wayfinding"
		guide.nav = nav
		add_child(preload("res://scripts/world/groves.gd").new())
		add_child(guide)
	var weather := WeatherView.new()
	weather.name = "Weather"
	add_child(weather)
	hud = HUD.new()
	add_child(hud)
	add_child(OpenHud.new())
	var place_banner := PlaceBanner.new()
	place_banner.name = "PlaceBanner"
	add_child(place_banner)
	dialogue = DialogueUI.new()
	add_child(dialogue)
	system_window = SystemWindow.new()
	system_window.name = "SystemWindow"
	add_child(system_window)
	subtitles = Subtitles.new()
	subtitles.name = "Subtitles"
	add_child(subtitles)
	time_control = TimeControl.new()
	time_control.name = "TimeControl"
	add_child(time_control)
	add_child(OpenBoard.new())
	add_child(OpenBook.new())
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	Events.game_started.emit(new_game)
	story.start(new_game)
