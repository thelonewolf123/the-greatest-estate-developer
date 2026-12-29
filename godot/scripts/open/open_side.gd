class_name OpenSide
extends Node
## The small troubles of the town. Nobody announces them: they are seen, heard
## or walked into. State is Game.state.open.side[id] = {"st": step, ...}.

var story: OpenStory


func _ready() -> void:
	name = "OpenSide"


func st() -> Dictionary:
	return Game.state.open


## [title, what to do next, finished] for the notebook.
func journal() -> Array:
	return []


## True when a side story had something to say to this person.
func talk(_key: String) -> bool:
	return false


func on_hour(_hour: int) -> void:
	pass


func on_kill(_kind: String, _at: Vector3) -> void:
	pass


func spawn_gravelbacks(_at: Vector3, _n: int) -> void:
	pass
