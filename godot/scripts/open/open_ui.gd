class_name OpenUi
extends RefCounted
## Shared look for the open world's own screens: parchment on dark wood.

const INK := Color("2c2119")
const FADED := Color("7a6650")
const PAPER := Color("efe2c4")
const PAPER_DARK := Color("e0cfa8")
const WOOD := Color("33241a")
const GOLD := Color("b9812f")
const GOOD := Color("4f8a4a")
const FAIR := Color("c08a2c")
const BAD := Color("b0483a")
const UNKNOWN := Color("a39678")
const BLUE := Color("35607c")


static func panel(color := PAPER, radius := 10, pad := 14, border := Color(0, 0, 0, 0), width := 0) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = color
	s.set_corner_radius_all(radius)
	s.set_content_margin_all(pad)
	s.border_color = border
	s.set_border_width_all(width)
	return s


static func text(t: String, size := 16, color := INK, wrap := true) -> Label:
	var l := Label.new()
	l.text = t
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", color)
	if wrap: l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return l


static func button(t: String, cb: Callable, size := 16, primary := false) -> Button:
	var b := Button.new()
	b.text = t
	b.focus_mode = Control.FOCUS_ALL
	b.add_theme_font_size_override("font_size", size)
	style_button(b, primary, false)
	b.pressed.connect(cb)
	return b


static func style_button(b: Button, primary: bool, on: bool) -> void:
	var base := GOLD if primary else (BLUE if on else PAPER_DARK)
	var ink := Color("fff6e2") if primary or on else INK
	for state in ["normal", "hover", "pressed", "focus", "disabled"]:
		var s := panel(base, 7, 8)
		s.content_margin_left = 12
		s.content_margin_right = 12
		match state:
			"hover": s.bg_color = base.lightened(.12)
			"pressed": s.bg_color = base.darkened(.12)
			"disabled": s.bg_color = Color(base, .45)
			"focus":
				s.draw_center = false
				s.border_color = INK
				s.set_border_width_all(2)
		b.add_theme_stylebox_override(state, s)
	for c in ["font_color", "font_hover_color", "font_pressed_color", "font_focus_color", "font_hover_pressed_color"]:
		b.add_theme_color_override(c, ink)
	b.add_theme_color_override("font_disabled_color", Color(ink, .6))


static func grade_color(v: int) -> Color:
	return UNKNOWN if v < 0 else BAD if v < OpenWorks.PASS else FAIR if v < 72 else GOOD


## A labelled bar for one measure. Unknown ones are hatched with a question.
static func measure(title: String, v: int, remark: String) -> Control:
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 2)
	var row := HBoxContainer.new()
	box.add_child(row)
	var l := text(title, 17, INK, false)
	l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	row.add_child(l)
	row.add_child(text("?" if v < 0 else str(v), 17, grade_color(v), false))
	var bar := ProgressBar.new()
	bar.show_percentage = false
	bar.custom_minimum_size.y = 10
	bar.value = 100 if v < 0 else v
	bar.add_theme_stylebox_override("background", panel(Color("cdb98f"), 4, 0))
	bar.add_theme_stylebox_override("fill", panel(Color(UNKNOWN, .45) if v < 0 else grade_color(v), 4, 0))
	box.add_child(bar)
	if remark != "": box.add_child(text(remark, 15, FADED))
	return box


static func title(t: String, size := 24) -> Label:
	var l := text(t, size, INK)
	return l


static func line() -> HSeparator:
	var s := HSeparator.new()
	var st := StyleBoxLine.new()
	st.color = Color(INK, .22)
	st.thickness = 1
	s.add_theme_stylebox_override("separator", st)
	return s


static func clear(n: Node) -> void:
	for c in n.get_children():
		n.remove_child(c)
		c.queue_free()
