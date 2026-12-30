class_name OpenFight
extends Node
## Lloyd with a sword: cuts that chain, a guard that costs breath, a parry for
## anyone who raises it at the right moment, and a dodge. He starts bad at it
## and gets better by doing it. Javier gives lessons. The player hands its
## attack, guard and dodge keys here in the open world.

const CUTS := {"a": [.46, 1.0, 1.05], "b": [.42, 1.0, 1.15], "c": [.62, 1.75, .6]}   ## seconds, damage, half arc
const CUT_COST := 7.0
const DODGE_COST := 16.0
const REACH := 2.35
const LEVELS := [0, 8, 20, 40]
const RANKS := ["Holds it by the right end", "Dangerous, mostly to others", "A swordsman, technically", "Somebody to stand behind"]

var story: OpenStory
var player: Player
var arm: SwordArm
var drawn := false
var foes := 0
var guard := false
var spar := false
var _cut := ""
var _t := 0.0
var _hit := false
var _queued := false
var _next := "a"
var _link := 0.0                 ## seconds in which the next cut still chains
var _guard_t := 9.0              ## seconds since the guard went up
var _safe := 0.0                 ## dodging: nothing lands
var _spent := 9.0
var _calm := 9.0
var _keep := 0.0
var _lock_held := false
var _tick := 0.0


func _ready() -> void:
	name = "OpenFight"
	add_to_group("open_fight")
	player = Game.player
	player.fight = self
	arm = SwordArm.attach(player.lloyd)
	Events.player_respawned.connect(_woken)
	Events.enemy_killed.connect(func(k: String, _at: Vector3) -> void: if k == "gravelback": learn(3))
	Events.enemy_blocked.connect(_blocked)
	_apply_level()


func st() -> Dictionary:
	return Game.state.open


# --- how good he is ---------------------------------------------------------------

func level() -> int:
	var xp := int(st().flags.get("sword_xp", 0))
	var n := 0
	for i in LEVELS.size():
		if xp >= LEVELS[i]: n = i
	return n


func learn(points: int) -> void:
	var before := level()
	st().flags["sword_xp"] = int(st().flags.get("sword_xp", 0)) + points
	if level() > before:
		_apply_level()
		Events.toast.emit("Sword: %s" % RANKS[level()].to_lower())


func _apply_level() -> void:
	Game.state.mana_max = 60.0 + 14.0 * level()
	Game.state.mana = minf(float(Game.state.mana), Game.state.mana_max)


func damage() -> float:
	return 10.0 + 3.0 * level()


func window() -> float:
	return .24 + .035 * level()


# --- what the player asks --------------------------------------------------------------

## True when the attack key belongs to the sword right now.
func armed() -> bool:
	return drawn and st().flags.has("sword")


func busy() -> bool:
	return _cut != ""


func pace() -> float:
	return .45 if guard else .5 if _cut != "" else 1.0


func attack_pressed() -> void:
	if spar: return
	if _cut != "":
		if _t > float(CUTS[_cut][0]) * .45: _queued = true
		return
	_begin(_next if _link > 0.0 else "a")


func _begin(c: String) -> void:
	var tired := float(Game.state.mana) < CUT_COST
	Game.state.mana = maxf(0.0, float(Game.state.mana) - CUT_COST)
	_spent = 0.0
	guard = false
	_cut = c
	_t = -.16 if tired else 0.0            # out of breath: the arm comes up late
	_hit = false
	_queued = false
	arm.move = c
	arm.at = 0.0
	var foe := nearest(4.6)
	var dir: Vector3 = player.camera_rig.forward_flat()
	if foe:
		var to := foe.global_position - player.global_position
		to.y = 0
		if to.length() > .1 and dir.angle_to(to.normalized()) < 1.5: dir = to.normalized()
		if to.length() > 1.9: player.velocity += dir * 4.5
	player.body.rotation.y = atan2(-dir.x, -dir.z)


func dodge() -> void:
	if player._dash_cool > 0.0 or not Input.is_action_just_pressed("dash"): return
	if float(Game.state.mana) < DODGE_COST * .5:
		Events.sfx.emit("ui_move", Vector3.INF)
		return
	Game.state.mana = maxf(0.0, float(Game.state.mana) - DODGE_COST)
	_spent = 0.0
	var v := Inputs.move_vector()
	var dir: Vector3 = player.camera_rig.right_flat() * v.x - player.camera_rig.forward_flat() * v.y
	if dir.length() < .2: dir = -player.facing()             # no direction: hop back
	player._dash_dir = dir.normalized() * .62
	player._dash_time = .2
	player._dash_cool = .55
	_safe = .34
	_cut = ""
	arm.move = ""
	Events.sfx.emit("dash", player.global_position)
	Juice.dust_ring(player.get_parent(), player.global_position, .3)


## A blow is about to land. `who` may have a parried() to call.
func take_blow(amount: float, who: Node3D) -> void:
	_calm = 0.0
	if _safe > 0.0:
		Events.toast.emit("Dodged")
		return
	var to := who.global_position - player.global_position
	to.y = 0
	var facing_it: bool = player.facing().dot(to.normalized()) > -.1
	if guard and facing_it:
		if _guard_t <= window():
			_parry(who)
			return
		var cost := amount * 1.5
		var held := float(Game.state.mana) >= cost
		Game.state.mana = maxf(0.0, float(Game.state.mana) - cost)
		_spent = 0.0
		amount *= .2 if held else .7
		Events.sfx.emit("place", player.global_position)
		Juice.burst(player.get_parent(), player.global_position + player.facing() * .8 + Vector3.UP * 1.2, Color("ffe2a0"), 8, 3.5, .04, .25)
		if not held: Events.toast.emit("Out of breath")
	else:
		player.velocity += -to.normalized() * 6.0
	if amount >= .5: Game.damage(amount)


func _parry(who: Node3D) -> void:
	arm.flinch = 1.0
	Game.state.mana = minf(Game.state.mana_max, float(Game.state.mana) + 18.0)
	Events.sfx.emit("slice", player.global_position)
	Juice.burst(player.get_parent(), player.global_position + player.facing() * .9 + Vector3.UP * 1.35, Color("fff2c0"), 22, 6.5, .05, .4)
	Juice.hitstop(.09)
	player.camera_rig.shake(.16)
	Inputs.rumble(.5, .4, .12)
	st().flags["parries"] = int(st().flags.get("parries", 0)) + 1
	learn(2 if not spar else 1)
	_link = .9
	_next = "c"                            # the opening is for the heavy one
	if who.has_method("parried"): who.parried()
	if not spar: story.javier.remark("parry")


func _strike() -> void:
	var foe_hit := false
	var dir := player.facing()
	var amount := damage() * float(CUTS[_cut][1]) * (.6 if float(Game.state.mana) <= 0.0 else 1.0)
	for e in get_tree().get_nodes_in_group("enemies"):
		if not e is Enemy or e.hp <= 0.0: continue
		var to: Vector3 = e.global_position - player.global_position
		if absf(to.y) > 2.0: continue
		to.y = 0
		if to.length() > REACH + e.model_height * .4: continue
		if to.length() > .5 and dir.angle_to(to.normalized()) > float(CUTS[_cut][2]): continue
		e.take_hit(amount, "physical", player.global_position)
		foe_hit = true
	Events.sfx.emit("slice" if foe_hit else "dash", player.global_position)
	if foe_hit:
		player.camera_rig.shake(.09)
		Inputs.rumble(.2, .35, .07)


## Everyone near enough to matter, closest first.
func nearest(within: float) -> Enemy:
	var best: Enemy = null
	for e in get_tree().get_nodes_in_group("enemies"):
		if not e is Enemy or e.hp <= 0.0 or e.dormant: continue
		var d: float = e.global_position.distance_to(player.global_position)
		if d < within:
			within = d
			best = e
	return best


# --- every frame -------------------------------------------------------------------------

func _physics_process(delta: float) -> void:
	if player == null or story == null or player._dead: return
	_link = maxf(0.0, _link - delta)
	_safe = maxf(0.0, _safe - delta)
	_guard_t += delta
	_spent += delta
	_calm += delta
	_keep = maxf(0.0, _keep - delta)
	_tick -= delta
	if _tick <= 0.0:
		_tick = .2
		_count()
	if _spent > .75: Game.state.mana = minf(Game.state.mana_max, float(Game.state.mana) + (9.0 if guard else 24.0) * delta)
	if _calm > 7.0 and Game.state.hp < Game.state.hp_max: Game.heal(5.0 * delta)
	var free: bool = not player.input_locked and not player.building()
	var want := free and (drawn or spar) and Input.is_action_pressed("lock_on") and _cut == ""
	if want and not guard: _guard_t = 0.0 if Input.is_action_just_pressed("lock_on") or _guard_t > .5 else _guard_t
	guard = want
	_hold_view(want)
	if _cut != "":
		var row: Array = CUTS[_cut]
		_t += delta
		arm.at = clampf(_t / float(row[0]), 0, 1)
		if not _hit and arm.at >= .44:
			_hit = true
			_strike()
		if arm.at >= 1.0:
			_next = {"a": "b", "b": "c", "c": "a"}[_cut]
			_link = .45
			_cut = ""
			arm.move = ""
			if _queued: _begin(_next)
	elif guard: arm.move = "guard"
	else: arm.move = ""
	arm.on = drawn or spar


## Facing the thing while the guard is up, and letting go of it afterwards.
func _hold_view(on: bool) -> void:
	var rig := player.camera_rig
	if on:
		var foe: Node3D = story.javier if spar else nearest(14.0)
		if foe and not _lock_held:
			_lock_held = true
			rig.lock_target = foe
		if foe:
			var to := foe.global_position - player.global_position
			player.body.rotation.y = lerp_angle(player.body.rotation.y, atan2(-to.x, -to.z), .3)
	elif _lock_held:
		_lock_held = false
		rig.lock_target = null


func _count() -> void:
	foes = 0
	for e in get_tree().get_nodes_in_group("enemies"):
		if e is Enemy and e.hp > 0.0 and not e.dormant and e._is_engaged() and e.global_position.distance_to(player.global_position) < 18.0: foes += 1
	# Where Javier would carry him.
	player.respawn_point = OpenTown.STAG + Vector3(0, .3, 13.5) if st().works.floor.st == "done" else Vector3(22, 6.3, -78)
	if foes > 0:
		_keep = 3.5
		_calm = 0.0
	var was := drawn
	drawn = _keep > 0.0
	if drawn and not was:
		if not st().flags.has("sword"):
			st().flags["sword"] = true
			story.aside([["Javier", "Sir. Catch."], ["Lloyd", "That's a sword."], ["Javier", "One end of it is. Hold the other."]])
		st().flags["fights"] = int(st().flags.get("fights", 0)) + 1


## The keys, for anyone who hasn't fought much yet. "" when there's no need.
func hint() -> String:
	if spar: return "%s the moment his sword comes down" % Inputs.label("lock_on")
	if not drawn or int(st().flags.get("fights", 0)) > 3: return ""
	return "%s cut   •   %s guard, or tap it as they strike to parry   •   %s dodge" % [Inputs.label("attack"), Inputs.label("lock_on"), Inputs.label("dash")]


func _blocked(_e: Node) -> void:
	if st().flags.has("saw_shell"): return
	st().flags["saw_shell"] = true
	story.aside([["Lloyd", "It's like hitting a wall!"], ["Javier", "It is a wall, sir. It's eaten several. Go round, or turn it over."], ["Lloyd (thought)", "It rushes in a straight line. Parry that and it's on its back. Basic statics."]])


## He went down. Javier carried him in.
func _woken() -> void:
	for e in get_tree().get_nodes_in_group("enemies"):
		if e is Enemy and e.hp > 0.0: e._set_state(Enemy.State.RETURN)
	drawn = false
	_keep = 0.0
	_cut = ""
	var fee := mini(6, int(st().cash))
	if fee > 0: story.pay(-fee, "Sister Amabel, bandages")
	var n := int(st().flags.get("knocked", 0))
	st().flags["knocked"] = n + 1
	story.aside([[["Javier", "You were winning, sir. Then you weren't."], ["Lloyd", "Did I drop anything?"], ["Javier", "Me, briefly."]],
		[["Javier", "I've started keeping a sack in the cart for this."], ["Lloyd", "For the beasts?"], ["Javier", "For you."]],
		[["Javier", "The plan was sound, sir. It just had you in the middle of it."]]][n % 3])


# --- lessons ----------------------------------------------------------------------------------

func can_teach() -> bool:
	return story.past("floor_light") and int(st().flags.get("lesson_day", 0)) != story.day() and level() < 3 and foes == 0


func lesson() -> void:
	st().flags["lesson_day"] = story.day()
	st().flags["sword"] = true
	var first: bool = not st().flags.has("lesson")
	st().flags["lesson"] = true
	story.scene([
		["Javier", "This is a sword. That's the end for other people."],
		["Lloyd", "I'm an engineer. I understand levers."],
		["Javier", "Good. I'm going to swing a lever at your head. When it comes down, put yours in the way. Not before, sir. Not after."],
		["Lloyd", "What happens after?"],
		["Javier", "Bandages. Three clean ones and I'll buy you a drink with your own money."],
	] if first else [
		["Javier", "Again, then. A little faster."],
		["Lloyd", "I thought I was getting good."],
		["Javier", "You were, sir. That's why it's faster."],
	], func(_c: String) -> void: _spar(), story.javier)


func _spar() -> void:
	spar = true
	story.refresh_objective()
	var good := 0
	var tries := 0
	while good < 3 and tries < 14 and is_inside_tree() and foes == 0:
		tries += 1
		var before := int(st().flags.get("parries", 0))
		var landed: int = await story.javier.swing_at(player, lerpf(1.0, .62, level() / 3.0))
		if landed < 0: break                                # Lloyd walked off
		if int(st().flags.get("parries", 0)) > before:
			good += 1
			Events.toast.emit("Parried  %d of 3" % good)
		elif tries % 3 == 1: story.aside([[["Javier", "Early, sir. I hadn't started."], ["Lloyd", "I was being prepared."]], [["Javier", "That was your ear. They're quite hard to replace."]], [["Javier", "Watch the shoulder, not the blade. The blade lies."]]][mini(tries / 3, 2)])
	spar = false
	story.javier.sheathe()
	if good >= 3:
		learn(6)
		story.aside([["Javier", "Three. I counted twice."], ["Lloyd", "Was that a compliment?"], ["Javier", "It was arithmetic, sir. But I enjoyed it."]])
	else: story.aside([["Javier", "We'll call that a warm-up."]])
	story.refresh_objective()
