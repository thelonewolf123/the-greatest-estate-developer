extends Node
const Work = preload("res://scripts/player/field_work.gd")

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	Game.use_test_save_root("test_combat")
	var main = load("res://scenes/main.tscn").instantiate()
	get_parent().add_child.call_deferred(main)
	for i in 20: await get_tree().physics_frame
	main.menus._start(true)
	for i in 20: await get_tree().physics_frame
	var player = main.player
	var ant = main.story._spawn_enemy("wild_ant",player.global_position + Vector3.RIGHT*2,false)
	var hp: float = ant.hp
	for event in ["ondol","warrant","summon","drill","duel","letters"]:
		Powers.complete(event,true)
	Work.survey(player)
	var ok: bool = Work.summon(player) and ant.hp < hp and Powers.stats().rp==638
	Powers.complete("fuel",true)
	var mana: float = Game.state.mana
	ok = Work.summon(player) and Game.state.mana==mana-18 and ok
	Powers.complete("queen",true)
	ok = Powers.activate("energy") and Powers.activate("surge") and Powers.multiplier()==6 and ok
	Powers.tick(21)
	ok = not Powers.activate("surge") and Powers.active("energy") and Powers.multiplier()==2 and ok
	main.menus.open_journal()
	main.menus._toggle_system()
	main.menus._upgrade("shovel")
	main.menus._switch_companion()
	ok = Powers.rank("shovel")==2 and Powers.stats().companion=="Ppodong" and ok
	main.menus.close_journal()
	for i in 120: await get_tree().physics_frame
	print("PASS combat" if ok else "FAIL combat")
	get_tree().quit(0 if ok else 1)
