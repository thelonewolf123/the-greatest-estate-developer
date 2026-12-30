class_name Lens
extends RefCounted
## Fields of view that suit the window they are seen in. Godot keeps the vertical angle
## fixed, so a wide browser window shows a hundred degrees and more from side to side:
## what stands in the middle shrinks, what stands at the sides is pulled out of shape.
## A lens here is named by its vertical angle in a 16:9 window. In any other window the
## change is shared between height and width, and people's own taste (Settings) comes on top.

const SHAPE := 16.0 / 9.0
const TALLEST := 86.0                     ## a phone held upright
const WIDEST := 112.0                     ## from side to side, on two screens' width

static var taste := 0.0                   ## degrees up or down, from the Field of view setting


## The setting speaks of the angle from side to side in a 16:9 window; 90 is as designed.
static func set_width(degrees: float) -> void:
	var up := func(w: float) -> float: return rad_to_deg(atan(tan(deg_to_rad(clampf(w, 60.0, 120.0)) * .5) / SHAPE)) * 2.0
	taste = up.call(degrees) - up.call(90.0)


static func aspect_of(at: Viewport) -> float:
	var s := at.get_visible_rect().size
	return clampf(s.x / maxf(s.y, 1.0), .3, 6.0)


## share: how much of a wider window is taken from the height (0 none, 1 all of it).
static func fit(base: float, aspect: float, share := .5) -> float:
	var t := tan(deg_to_rad(base) * .5) * pow(SHAPE / aspect, share)
	t = minf(t, tan(deg_to_rad(WIDEST) * .5) / aspect)
	return clampf(rad_to_deg(atan(t)) * 2.0, 10.0, maxf(TALLEST, base))


## For walking about, with the player's own setting.
static func play(base: float, aspect: float) -> float:
	return fit(clampf(base + taste, 40.0, 90.0), aspect)


## Text and panels are drawn for a window of 1600 by 900 and shrink with a smaller one. In a small
## window, or half of a big one, that leaves them too small to read, so they shrink less there: as far
## as the widest panels still fit (ROOM). dense: how many real pixels make one of the browser's.
const ROOM := Vector2(980, 780)
const UPRIGHT := Vector2(700, 1050)       ## the same for a phone or tablet held upright, where panels are narrower
const READABLE := .80

static func fit_ui(window: Window, dense: float) -> void:
	var s := Vector2(window.size)
	if s.x < 8.0 or s.y < 8.0: return
	var base := minf(s.x / 1600.0, s.y / 900.0)
	var room := UPRIGHT if s.x < s.y * .8 else ROOM
	var most := maxf(1.0, minf(s.x / room.x, s.y / room.y) / base)
	var k := clampf(READABLE * dense / base, 1.0, most)
	if absf(k - window.content_scale_factor) > .002: window.content_scale_factor = k


## Keeps a panel inside the window, now and whenever the window changes: as wide as drawn, or as the room allows.
static func keep_within(panel: Control, width: float, margin := 24.0) -> void:
	var fit_it := func() -> void: panel.custom_minimum_size.x = minf(width, panel.get_viewport_rect().size.x - margin * 2.0)
	var start := func() -> void:
		fit_it.call()
		var at := panel.get_viewport()
		if not at.size_changed.is_connected(fit_it): at.size_changed.connect(fit_it)
	panel.custom_minimum_size.x = width
	panel.tree_exiting.connect(func() -> void: if panel.get_viewport().size_changed.is_connected(fit_it): panel.get_viewport().size_changed.disconnect(fit_it))
	if panel.is_inside_tree(): start.call()
	panel.tree_entered.connect(start)
