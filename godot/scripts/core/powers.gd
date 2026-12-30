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
## The novel campaign's own numbers, taken from the chapter texts (RP gains
## and costs, relationship changes, unlocks), keyed by novel quest id. When
## present, the scenes show the System's windows themselves.
## Running RP after each entry, as the book states it: 36, 61, 11, 29, 97, 192,
## 152, 659, 119, 49, 157, 7, 507, 561, 511, 611, 911, 931, 831, 1131, 1337, 1355.
## Approval starts at 0 for -31 (Javier) and -20 (Baron); only the changes count.
## Survey and design ranks: Basic levels 1-10; the tier-up to Intermediate is 10.
const NOVEL_MILESTONES := {
	# Ch 4: Javier +2. Surveying unlocks a chapter early: chapter 5's own steps use it.
	"orders": {"gain":36, "approval":{"Javier":2}, "unlock":"survey", "notice":"Surveying • press E"},
	# Ch 5: Basic Surveying 15 RP, Basic Design 20 RP; the baron +6.
	"warrant": {"cost":35, "gain":60, "approval":{"Baron":6}, "survey":1, "design":1},
	# Ch 6: the first draw, 50 RP. Ppodong.
	"summon": {"cost":50, "unlock":"summon", "notice":"Ppodong • press Q"},
	# Ch 10: Javier agrees to teach. Both skills reach Lv 2 on the ondol jobs (ch 19 recalls it).
	"sleep": {"survey":2, "design":2, "unlock":"footwork", "notice":"Footwork • press Alt to dash"},
	# Ch 11-13: Javier +1, then Javier +1, Baron +2, Baroness +3, then Javier +5 and the intimacy bonus.
	"drill": {"gain":18, "approval":{"Javier":1}},
	"lesson": {"gain":68, "approval":{"Javier":1,"Baron":2,"Baroness":3}},
	"circle": {"gain":95, "approval":{"Javier":5}},
	# Ch 14: Tool Mastery: Shovel bought for 40 RP; one circle learned from Javier.
	"stance": {"cost":40, "shovel":1, "core":1},
	# Ch 17 (totalled in ch 19): the duel day, Baron +20, Baroness +20, Javier +2 and others, 507 RP.
	"mouse": {"gain":507, "approval":{"Javier":2,"Baron":20,"Baroness":20}},
	# Ch 19: 540 RP takes Basic Lv 2 to Intermediate Lv 1 in both skills.
	"grade": {"cost":540, "survey":10, "design":10},
	# Ch 21: the second draw, 70 RP. Bangul.
	"fuel": {"cost":70, "snake":true},
	# Ch 26: Javier +6. Ch 27: awakening 15 RP, Single Lv 6-10 and the grade-up 135 RP.
	"trapped": {"gain":108, "approval":{"Javier":6}},
	"double": {"cost":150, "rescue":true},
	# Ch 28 (stated in ch 29): the estate's praise, 500 RP. Power Saving Mode.
	"escape": {"gain":500, "saving":true},
	# Ch 33: Javier +3. Ch 34: fifty seed packs. Ch 40: orcs unlocked. Ch 42: the rescue spreads.
	"quarry": {"gain":54, "approval":{"Javier":3}},
	"footing": {"cost":50},
	"friends": {"gain":100},
	"terms": {"gain":300},
	# Ch 43: the swamp picnic with the baron, 20 RP. Ch 44: the third draw, 100 RP.
	"bog": {"gain":20, "approval":{"Baron":2}},
	"drawing": {"cost":100},
	# Ch 47: the book says +450 but states a balance of 1,131 from 831, which later
	# chapters keep; the balance wins.
	"boundary": {"gain":300},
	# Ch 50: Baron +5, Baroness +5, Javier +3 and others, 206 RP; Shovel Mastery Lv 3.
	# Surveying and design reach Intermediate Lv 3, above this track's top rank.
	"plans": {"gain":206, "approval":{"Javier":3,"Baron":5,"Baroness":5}, "shovel":3, "survey":10, "design":10},
	# Ch 54: Javier -1 then +1, 18 RP.
	"span": {"gain":18},
}
const DAILY := {"energy":600.0, "surge":20.0}

## Highest rank of a track. The novel's surveying and design run to Lv 10.
static func max_rank(key: String) -> int:
	if Game.mode == "novel" and not NOVEL_MILESTONES.is_empty() and key in ["survey", "design"]:
		return 10
	return int(TRACKS[key][1])

static func milestones() -> Dictionary:
	return NOVEL_MILESTONES if Game.mode == "novel" and not NOVEL_MILESTONES.is_empty() else MILESTONES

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
			var step: Dictionary = milestones().get(event,{})
			if step.has("unlock"):
				Game.state.skills[step.unlock] = true

func earn(amount: int, reason: String) -> void:
	stats().rp = int(stats().rp) + amount
	Events.toast.emit("+%d RP  •  %s" % [amount, reason])
	Events.system_window.emit({"kind":"reward", "title":"Relationship Points", "body":reason,
		"rows":[["RP gained","+%d RP" % amount], ["Balance","%d RP" % int(stats().rp)]], "auto":2.5})

func complete(id: String, silent := false) -> void:
	var novel_table := Game.mode == "novel" and not NOVEL_MILESTONES.is_empty()
	if Game.mode == "novel" and not novel_table:
		if id == "circle": stats().ranks.core = maxi(1,rank("core"))
		if id == "grade": stats().ranks.survey = maxi(2,rank("survey"))
		if id == "plans": stats().ranks.design = 3
		if id == "queen": return
		if id == "double": id = "queen"
	var p := stats()
	var table := milestones()
	if not table.has(id) or p.earned.has(id):
		return
	p.earned[id] = true
	var step: Dictionary = table[id]
	var change := int(step.get("gain",0))-int(step.get("cost",0))
	p.rp = maxi(0, int(p.rp)+change)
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
		if not novel_table:
			p.rp = int(p.rp) - (11-rank("core"))*5
		p.ranks.core = 11
	if step.has("saving"):
		p.saving = true
	if not silent and novel_table:
		# The chapter's scenes show the System's own windows; only name what
		# the player can now press.
		if step.has("unlock"):
			Events.toast.emit(str(step.get("notice", "Unlocked: " + str(step.unlock))))
	elif not silent:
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
	if Game.mode == "novel" and not NOVEL_MILESTONES.is_empty():
		return int(stats().rp)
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
	if not TRACKS.has(key) or rank(key)==0 or rank(key)>=max_rank(key):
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
