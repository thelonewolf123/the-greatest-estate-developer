extends Node
## Campaign abilities live in Game.state so the simulation, saves and HUD
## see the same RP balance. Skill costs without caption values are game tuning.
const TRACKS := {
	"survey": ["Surveying", 3, 12, "Reveal resources and measure slope. +10 m range per rank."],
	"shovel": ["Shoveling", 5, 40, "Increase shovel damage and shorten the swing."],
	"core": ["Asrahan Core", 11, 5, "Channel outside mana. Rank 11 forms a second circle."],
	"design": ["Design", 3, 20, "Increase summon range and the number of deposits collected."],
}
const MILESTONES := {
	"contract": {"approval":{"Javier":-1}},
	"ondol": {"approval":{"Javier":2}, "gain":36},
	"warrant": {"survey":1, "cost":10, "unlock":"survey"},
	"summon": {"design":1, "cost":10, "unlock":"summon"},
	"sleep": {"unlock":"footwork"},
	"drill": {"approval":{"Javier":1,"Baron":2,"Baroness":3}, "gain":81},
	"duel": {"shovel":1,"cost":40,"core":1},
	"letters": {"gain":582},
	"fuel": {"survey":2,"snake":true},
	"queen": {"approval":{"Javier":6}, "rescue":true},
	"escape": {"gain":500,"saving":true},
}
const DAILY := {"energy":600.0, "surge":20.0}

func initial() -> Dictionary:
	return {"rp":0, "approval":{"Javier":0,"Baron":0,"Baroness":0}, "ranks":{"survey":0,"shovel":0,"core":0,"design":0},
		"earned":{}, "snake":false, "companion":"Ppodong", "saving":false, "used":{}, "remaining":{}}

func stats() -> Dictionary:
	return Game.state.powers

func rank(key: String) -> int:
	return int(stats().ranks.get(key,0))

func restore(old: Dictionary) -> void:
	for pair in [["devoured","collected"],["eaten_ids","collected_ids"]]:
		if old.has(pair[0]):
			Game.state[pair[1]] = old[pair[0]]
			Game.state.erase(pair[0])
	for key in ["forms","form","organs"]:
		Game.state.erase(key)
	Game.state.skills = {"shovel":true}
	if not old.has("powers"):
		Game.state.powers = initial()
		for i in mini(int(Game.state.quest_index), Data.quests.size()):
			complete(str(Data.quests[i].id),true)
		# Earlier versions tracked the mine visit by position, not combat.
		if int(Game.state.quest_index) == Data.quest_index("queen"):
			Game.state.quest_progress = 0
	else:
		for event in stats().earned:
			var step: Dictionary = MILESTONES.get(event,{})
			if step.has("unlock"):
				Game.state.skills[step.unlock] = true

func earn(amount: int, reason: String) -> void:
	stats().rp = int(stats().rp) + amount
	Events.toast.emit("+%d RP  •  %s" % [amount, reason])
	Events.system_window.emit({"kind":"reward", "title":"Relationship Points", "body":reason,
		"rows":[["RP gained","+%d RP" % amount], ["Balance","%d RP" % int(stats().rp)]], "auto":2.5})

func complete(id: String, silent := false) -> void:
	if Game.mode == "novel":
		if id == "circle": stats().ranks.core = maxi(1,rank("core"))
		if id == "grade": stats().ranks.survey = maxi(2,rank("survey"))
		if id == "plans": stats().ranks.design = 3
		if id == "queen": return
		if id == "double": id = "queen"
	var p := stats()
	if not MILESTONES.has(id) or p.earned.has(id):
		return
	p.earned[id] = true
	var step: Dictionary = MILESTONES[id]
	var change := int(step.get("gain",0))-int(step.get("cost",0))
	p.rp = int(p.rp)+change
	for person in step.get("approval",{}):
		p.approval[person] = int(p.approval[person])+int(step.approval[person])
	var raised := []
	for key in TRACKS:
		if step.has(key):
			if int(step[key]) > rank(key):
				raised.append(key)
			p.ranks[key] = maxi(rank(key),int(step[key]))
	if step.has("unlock"):
		if silent:
			Game.state.skills[step.unlock] = true
		else:
			Game.unlock_skill(step.unlock)
	if step.has("snake"):
		p.snake = true
		p.companion = "Bangul"
	if step.has("rescue"):
		# The rescue spends only the missing ranks. Earlier investments count.
		p.rp = int(p.rp) - (11-rank("core"))*5
		p.ranks.core = 11
	if step.has("saving"):
		p.saving = true
	if not silent:
		var notice := {"warrant":"Survey unlocked • E", "summon":"Ppodong • Q to dig", "duel":"Asrahan Core • Single circle",
			"fuel":"Ground radar and Bangul unlocked", "queen":"Double circle • Energizer and Power Surge", "escape":"Power Saving Mode • +500 RP"}
		if id == "duel" and Game.mode == "novel": notice[id] = "Shoveling • Bayonet drill"
		var rows := []
		if change != 0:
			rows.append(["Relationship Points", ("+%d RP" if change > 0 else "%d RP") % change])
		for person in step.get("approval",{}):
			var v := int(step.approval[person])
			rows.append(["Approval · %s" % person, ("+%d" % v) if v > 0 else str(v)])
		for key in raised:
			rows.append([str(TRACKS[key][0]), core_title() if key == "core" else "Lv. %d" % rank(key)])
		if notice.has(id):
			rows.append(["Unlocked", notice[id]])
		if not rows.is_empty():
			Events.system_window.emit({"kind":"reward", "title":"Quest Reward", "rows":rows, "auto":3.5,
				"body":"" if notice.has(id) else "Press %s to open the status window." % Inputs.label("system")})

func available() -> int:
	# Protect the automatic story purchases, including the rescue upgrades.
	var reserve := 0
	if not stats().earned.has("summon"):
		reserve = 10 if stats().earned.has("warrant") else 20
	if stats().earned.has("drill") and not stats().earned.has("duel"):
		reserve = 40
	if stats().earned.has("letters"):
		reserve = (11-rank("core"))*5
	return maxi(0,int(stats().rp)-reserve)

func upgrade(key: String) -> bool:
	if not TRACKS.has(key) or rank(key)==0 or rank(key)>=int(TRACKS[key][1]):
		return false
	var cost := int(TRACKS[key][2])
	if (int(stats().rp) if key=="core" else available()) < cost:
		return false
	stats().rp -= cost
	stats().ranks[key] = rank(key)+1
	return true

func active(key: String) -> bool:
	return float(stats().remaining.get(key,0.0)) > 0

func activate(key: String) -> bool:
	if not DAILY.has(key) or rank("core")<11 or Sim.world==null:
		return false
	var day: int = Sim.world.clock.day()
	if int(stats().used.get(key,-1)) == day or active(key):
		Events.toast.emit("Available again after rest and a new day")
		return false
	stats().used[key] = day
	stats().remaining[key] = DAILY[key]
	Events.toast.emit("Energizer • 10 min" if key=="energy" else "Latent Power Surge • 20 s")
	return true

func tick(delta: float) -> void:
	for key in stats().remaining.keys():
		var left := float(stats().remaining[key])-delta
		if left <= 0:
			stats().remaining.erase(key)
		else:
			stats().remaining[key] = left

func multiplier() -> float:
	var level := rank("core")
	var factor := 2.0 if level==11 else 1.0+maxi(level-1,0)*.05
	return factor*(3.0 if active("surge") else 1.0)

func core_title() -> String:
	var level := rank("core")
	if level==0:
		return "Dormant"
	return "Double circle" if level==11 else "Single circle %d" % level
