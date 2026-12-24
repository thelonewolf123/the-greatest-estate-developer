extends Node

var failed := false

func check(value: bool, label: String) -> void:
	print(("PASS " if value else "FAIL ") + label)
	failed = failed or not value

func _ready() -> void:
	Game.use_test_save_root("test_powers")
	Game.reset()
	Game.state.quest_index = Data.quest_index("duel")
	Powers.restore({"forms":["slime"], "devoured":{"coal":2}, "eaten_ids":["a"]})
	check(Game.state.collected.coal==2 and Game.state.collected_ids==["a"],"Pickup migration")
	check(Powers.stats().rp==97 and Powers.available()==57 and Game.state.skills.summon,"Training and duel reserve")
	check(Powers.upgrade("design") and Powers.upgrade("design") and not Powers.upgrade("design"),"Rank limits")
	Powers.complete("duel",true)
	Powers.complete("duel",true)
	check(Powers.stats().rp==17 and Powers.rank("core")==1,"Single charge for duel")
	Powers.complete("letters",true)
	check(Powers.upgrade("core"),"Manual core purchase")
	Powers.complete("queen",true)
	check(Powers.stats().rp==549 and Powers.multiplier()==2.0,"Rescue credits purchased ranks")
	get_tree().quit(1 if failed else 0)
