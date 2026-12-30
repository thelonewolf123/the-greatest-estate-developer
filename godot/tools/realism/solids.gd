extends Node
## Finds things one can see but walk through. Everything of the town and its places that stands between
## knee and chest is compared with the collision boxes there.
##   godot --headless --path godot res://tools/realism/solids.tscn -- [write]
## Prints what is missing by model. With "write" it closes the gaps: the boxes go to data/world/solids.json,
## which frontera.gd stands up beside its own.
## Run it again with "write" after moving furniture or houses.
const LOW := .42
const HIGH := 1.45
const CELL := .2
const SKIP := ["_far", "_shade", "dark_door", "win_", "tile_"]
## Soft or slight things people brush past.
const SOFT := ["washing_line", "ivy", "banner", "sign_", "bunting", "rope", "street_", "crop_", "flower_pot", "flower_box", "reed", "tuft", "gate_leaf", "smoke", "pennant", "wheat", "leaf", "vine", "flags_line", "prayer", "litter", "wash", "sill_", "posters"]
var _cells := {}


func _ready() -> void:
	if "shapes" in OS.get_cmdline_user_args(): return _shapes()
	Game.use_test_save_root("solids")
	var write := "write" in OS.get_cmdline_user_args()
	if write: _save([])                             # so that yesterday's boxes don't count
	var world := World.new()
	add_child(world)
	var town: Node = load("res://scripts/world/frontera.gd").new()
	world.add_child(town)
	for i in 4: await get_tree().physics_frame
	var space := world.get_world_3d().direct_space_state
	var ball := CylinderShape3D.new()               # somebody's shoulders
	ball.radius = .24
	ball.height = 1.06
	var q := PhysicsShapeQueryParameters3D.new()
	q.shape = ball
	q.collision_mask = 1
	var open := {}                                  # Vector2i of cells -> [low, high, id]
	var by := {}                                    # id -> [open cells, all cells, a place]
	for n: GeometryInstance3D in world.find_children("*", "GeometryInstance3D", true, false):
		if Crowd.here and Crowd.here.is_ancestor_of(n): continue
		var mesh: Mesh = null
		var ats: Array[Transform3D] = []
		if n is MeshInstance3D:
			mesh = n.mesh
			ats = [n.global_transform]
		elif n is MultiMeshInstance3D and n.multimesh:
			mesh = n.multimesh.mesh
			for i in n.multimesh.instance_count: ats.append(n.global_transform * n.multimesh.get_instance_transform(i))
		if mesh == null or not (mesh.resource_path.begins_with("res://assets/models/estate/") or mesh.resource_path.begins_with("res://assets/models/later/")): continue
		var id := mesh.resource_path.get_file().get_basename()
		if SKIP.any(func(s: String) -> bool: return s in id) or SOFT.any(func(s: String) -> bool: return s in id): continue
		var cells := _filled(id, mesh)
		if cells.is_empty(): continue
		for at in ats:
			for c: Vector3i in cells:
				var span: Vector2 = cells[c]
				var p := at * Vector3((c.x + .5) * CELL, 0, (c.z + .5) * CELL)
				q.transform.origin = p + Vector3.UP * .93
				var hit := space.intersect_shape(q, 1).size() > 0
				if not by.has(id): by[id] = [0, 0, p]
				by[id][1] += 1
				if hit: continue
				by[id][0] += 1
				by[id][2] = p
				var k := Vector2i(floori(p.x / CELL), floori(p.z / CELL))
				var top := span.y if span.y < 1.3 else 2.3
				if not open.has(k): open[k] = [p.y, top, id]
				else: open[k] = [minf(open[k][0], p.y), maxf(open[k][1], top), id]
	_standing(space)
	var list := by.keys().filter(func(id: String) -> bool: return by[id][0] > 2)
	list.sort_custom(func(a: String, b: String) -> bool: return by[a][0] > by[b][0])
	for id: String in list: print("S %-22s open %5d of %5d   near %.1f, %.1f, %.1f" % [id, by[id][0], by[id][1], by[id][2].x, by[id][2].y, by[id][2].z])
	print("S cells one can walk through: ", open.size())
	if "map" in OS.get_cmdline_user_args():          # for a picture: every cell of the town, 0 free 1 solid, and the open ones
		var f := FileAccess.open("/tmp/solids_map.json", FileAccess.WRITE)
		var hits := []
		for z in range(-560, 560):
			for x in range(-560, 560):
				q.transform.origin = Vector3((x + .5) * CELL, 6.93, (z + .5) * CELL)
				if space.intersect_shape(q, 1).size(): hits.append([x, z])
		f.store_string(JSON.stringify({"hits": hits, "open": open.keys().map(func(k: Vector2i) -> Array: return [k.x, k.y, open[k][2]])}))
	if write: _write(open)
	get_tree().quit()


## What Lloyd builds comes and goes with the story, so its boxes are kept by model, in the model's own space:
## data/world/shapes.json, which EstateSkin.wall_in stands up with the site.
const LOOSE := ["_in", "street_", "win_", "ondol_", "ice_tools", "sand_ring", "water", "_far", "_shade", "_out", "drape", "lac_floor", "lac_path", "lac_pav", "lac_roof", "circle", "trap_", "glass", "field_tile", "road_bed", "road_sett", "road_peg", "peat_", "sod", "pulp", "lilies", "dig_hole", "drain_hole", "dirt", "daub", "gutter", "ice_floor", "ice_skin", "ice_turf", "scum", "tarn", "swamp", "loaf", "mug", "tag", "gas_vent", "shore_peg", "survey", "aq_far", "aq_top", "aq_arch", "aq_shores", "ww_ditch", "ww_levee", "ww_race", "cat", "goat", "sheep", "onions", "cabbage", "pumpkin", "boots", "shovel", "pick", "rake", "hammer", "axe", "slot_", "curtain", "letters", "lantern", "headworks"]

func _shapes() -> void:
	var out := {"box_hedge": [[0, .42, 0, 2.4, .84, .54]], "box_bed": [[0, .2, 1.42, 3.05, .4, .24], [0, .2, -1.42, 3.05, .4, .24], [1.42, .2, 0, .24, .4, 2.6], [-1.42, .2, 0, .24, .4, 2.6], [0, .5, 0, .5, 1.0, .5]]}
	var n := 0
	for file in DirAccess.get_files_at("res://assets/models/estate"):
		var id := file.get_basename()
		if not file.ends_with(".res") or (SKIP + SOFT + LOOSE).any(func(s: String) -> bool: return s in id and not id in ["street_lantern", "lac_gate", "lac_goods"]): continue
		var cells := _filled(id, load("res://assets/models/estate/" + file))
		if cells.is_empty(): continue
		var open := {}
		for c: Vector3i in cells:
			var span: Vector2 = cells[c]
			open[Vector2i(c.x, c.z)] = [0.0, span.y if span.y < 1.3 else 2.4, id]
		out[id] = _boxes(open)
		n += out[id].size()
	var f := FileAccess.open("res://data/world/shapes.json", FileAccess.WRITE)
	f.store_string("{" + ",\n".join(out.keys().map(func(id: String) -> String: return '"%s":%s' % [id, JSON.stringify(out[id])])) + "}\n")
	var many := out.keys()
	many.sort_custom(func(a: String, b: String) -> bool: return out[a].size() > out[b].size())
	print("S models ", out.size(), " boxes ", n, "  most: ", many.slice(0, 14).map(func(id: String) -> String: return "%s %d" % [id, out[id].size()]))
	get_tree().quit()


## Can the people of data/world/market.json stand where it says?
func _standing(space: PhysicsDirectSpaceState3D) -> void:
	var body := CapsuleShape3D.new()
	body.radius = .33
	body.height = 1.3
	var q := PhysicsShapeQueryParameters3D.new()
	q.shape = body
	q.collision_mask = 1
	var bad := 0
	for m: Dictionary in TownDressing.market():
		for who: String in ["seller", "buyers"]:
			for p: Array in m.get(who, []):
				q.transform.origin = Vector3(p[0], Game.height_at(p[0], p[1]) + 1.05, p[1])
				if space.intersect_shape(q, 1).is_empty(): continue
				bad += 1
				var free := []
				for i in 200:
					var o := Vector2.from_angle(i * 2.4) * (.02 + i * .004)
					q.transform.origin = Vector3(p[0] + o.x, Game.height_at(p[0], p[1]) + 1.05, p[1] + o.y)
					if space.intersect_shape(q, 1).is_empty(): free = [snappedf(p[0] + o.x, .01), snappedf(p[1] + o.y, .01)]; break
				print("S no room for %s of %s at %s, free: %s" % [who, m.id, p, free])
	print("S standing places in the way: ", bad)


## Cells of .2 m (x, z) that a model fills between knee and chest, with how low and how high.
func _filled(id: String, mesh: Mesh) -> Dictionary:
	if _cells.has(id): return _cells[id]
	var out := {}
	for s in mesh.get_surface_count():
		var a := mesh.surface_get_arrays(s)
		var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
		var ix: PackedInt32Array = a[Mesh.ARRAY_INDEX]
		var col: PackedColorArray = a[Mesh.ARRAY_COLOR] if a[Mesh.ARRAY_COLOR] != null else PackedColorArray()
		for t in range(0, ix.size(), 3):
			var p := v[ix[t]]
			var q := v[ix[t + 1]]
			var r := v[ix[t + 2]]
			if minf(p.y, minf(q.y, r.y)) > HIGH or maxf(p.y, maxf(q.y, r.y)) < LOW: continue
			if col.size() and int(roundf(col[ix[t]].a * 255.0)) in [34, 60, 61, 62, 63]: continue      # cloth, glass, fire
			var n := clampi(ceili(maxf(p.distance_to(q), maxf(q.distance_to(r), r.distance_to(p))) / .11), 1, 60)
			for i in n + 1:
				for j in n + 1 - i:
					var w := p + (q - p) * (i / float(n)) + (r - p) * (j / float(n))
					if w.y < LOW or w.y > HIGH: continue
					var k := Vector3i(floori(w.x / CELL), 0, floori(w.z / CELL))
					if out.has(k): out[k] = Vector2(minf(out[k].x, w.y), maxf(out[k].y, w.y))
					else: out[k] = Vector2(w.y, w.y)
	_cells[id] = out
	return out


## Cells to boxes: runs along x first, then equal runs one behind the other joined.
func _write(open: Dictionary) -> void:
	var out := _boxes(open)
	print("S boxes: ", out.size())
	_save(out)


func _boxes(open: Dictionary) -> Array:
	var rows := {}
	for k: Vector2i in open:
		if not rows.has(k.y): rows[k.y] = []
		rows[k.y].append(k.x)
	var boxes := []                                  # [x0, x1, z0, z1, floor, top]
	var live := []
	var zs := rows.keys()
	zs.sort()
	for z: int in zs:
		var xs: Array = rows[z]
		xs.sort()
		var runs := []
		for x: int in xs:
			var o: Array = open[Vector2i(x, z)]
			var last: Array = runs[-1] if runs.size() else []
			if last.size() and x - last[1] <= 2 and absf(o[0] - last[4]) < .5 and absf(o[1] - last[5]) < .5: last[1] = x; last[5] = maxf(last[5], o[1])
			else: runs.append([x, x, z, z, o[0], o[1]])
		var next := []
		for r: Array in runs:
			var joined := false
			for b: Array in live:
				if z - b[3] <= 2 and absi(b[0] - r[0]) <= 1 and absi(b[1] - r[1]) <= 1 and absf(b[4] - r[4]) < .5 and absf(b[5] - r[5]) < .5 and not next.has(b):
					b[3] = z
					b[0] = mini(b[0], r[0])
					b[1] = maxi(b[1], r[1])
					next.append(b)
					joined = true
					break
			if not joined:
				boxes.append(r)
				next.append(r)
		live = live.filter(func(b: Array) -> bool: return z - b[3] < 2 and not next.has(b)) + next
	var out := []
	for b: Array in boxes:
		var x0: float = b[0] * CELL
		var x1: float = (b[1] + 1) * CELL
		var z0: float = b[2] * CELL
		var z1: float = (b[3] + 1) * CELL
		out.append([snappedf((x0 + x1) / 2, .01), snappedf(b[4] + b[5] / 2, .01), snappedf((z0 + z1) / 2, .01), snappedf(x1 - x0 - .06, .01), snappedf(b[5], .01), snappedf(z1 - z0 - .06, .01)])
	return out


func _save(boxes: Array) -> void:
	var f := FileAccess.open("res://data/world/solids.json", FileAccess.WRITE)
	f.store_string("[" + ",\n".join(boxes.map(func(b: Array) -> String: return JSON.stringify(b))) + "]\n")
