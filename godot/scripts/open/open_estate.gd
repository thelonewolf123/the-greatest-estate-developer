class_name OpenEstate
extends SimSystem
## Runs OpenRules once per game hour from the simulation clock and hands what
## happened to the story. Registered instead of the campaign's Estate system.

signal hour_passed(day: int, hour: int, events: Array)


func _init() -> void:
	id = "open_estate"
	cadence = 45                    # ten checks an hour; hours are counted below


## Hours since midnight before day one. Day one is the first day of play.
static func now(world: SimWorld) -> int:
	return int(floor(world.clock.total_hours()))


static func day(world: SimWorld) -> int:
	return world.clock.day() + 1


func tick(world: SimWorld) -> void:
	if not Game.state.has("open"):
		return
	var s: Dictionary = Game.state.open
	var h := now(world)
	if int(s.hour) < 0 or int(s.hour) > h:
		s.hour = h
	while int(s.hour) < h:
		s.hour += 1
		var events := []
		var d := int(s.hour) / 24 + 1
		OpenRules.hourly(s, d, int(s.hour) % 24, events)
		set_weather(world, d)
		hour_passed.emit(d, int(s.hour) % 24, events)


static func set_weather(world: SimWorld, d: int) -> void:
	var sky := OpenRules.weather_on(d, world.world_seed)
	world.flags["weather"] = {"rain": sky > 0, "since": world.clock.tick, "day": world.clock.day()}
