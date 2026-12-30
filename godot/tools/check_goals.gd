extends "res://tools/test_story.gd"
## Plays the novel like test_story, and each time the player has control again checks what a
## first-time player sees: a goal in the panel, a marker on the compass, a walkable way there from
## where Lloyd stands, and, for a work step, a spot he can stand on. Prints GOAL lines.
##   godot --headless res://tools/check_goals.tscn -- spare novel
var _seen := {}
var problems := 0
func _do(q: Dictionary) -> void:
	await f(4)
	if not _dlg_open():
		var key := "%s/%s/%s" % [q.id, str(G.state.quest_progress), str(Sim.world.flags.estate.get("stage", 0))]
		if not _seen.has(key):
			_seen[key] = true
			_look(q)
	await super._do(q)
func _look(q: Dictionary) -> void:
	var p: Vector3 = main.player.global_position
	var goal: Vector3 = main.story.marker()
	var text: String = main.hud._quest_objective.text
	var why := []
	if text.strip_edges() == "": why.append("no goal text")
	if not goal.is_finite(): why.append("no marker")
	else:
		var path: PackedVector3Array = Ways.route(p, goal) if Ways.here else PackedVector3Array()
		if path.size() < 2 and p.distance_to(goal) > 3.0: path = main.nav.find_path(p, goal, 900)
		if path.size() < 2 and p.distance_to(goal) > 3.0: why.append("no way from Lloyd to the marker (%.0f m)" % p.distance_to(goal))
		if q.type == "project" and not q.has("floor"):
			var w: Vector3 = main.story.work_point()
			if Ways.here and not Ways.clear(w): why.append("work spot inside something")
	var d := p.distance_to(goal) if goal.is_finite() else -1.0
	print("GOAL %-12s %-7s %5.0f m  %s%s" % [q.id, q.type, d, text.replace("\n", " | "), ("   <-- " + ", ".join(why)) if not why.is_empty() else ""])
	if not why.is_empty(): problems += 1
