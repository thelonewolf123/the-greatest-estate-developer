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

static var taste := 0.0                   ## degrees, from the Field of view setting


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
