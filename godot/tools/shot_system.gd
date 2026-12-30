extends Node
# Renders every System window kind over a dusky, out-of-focus backdrop at
# 1280x720 to /mnt/project-files/previews/estate-realistic/story/system-<kind>.png.
# Run: xvfb-run -a godot --rendering-driver opengl3 --path . res://tools/shot_system.tscn
const OUT := "/mnt/project-files/previews/estate-realistic/story/"
const BACKDROP := """
shader_type canvas_item;
float blob(vec2 uv, vec2 c, float r) { return exp(-pow(length((uv - c) * vec2(1.78, 1.0)) / r, 2.0)); }
void fragment() {
	vec2 uv = UV;
	vec3 sky = mix(vec3(0.95, 0.62, 0.38), vec3(0.18, 0.26, 0.42), smoothstep(0.0, 0.62, 1.0 - uv.y + 0.25));
	float ground = smoothstep(0.6, 0.66, uv.y);
	vec3 col = mix(sky, mix(vec3(0.2, 0.24, 0.14), vec3(0.08, 0.1, 0.07), (uv.y - 0.6) * 2.5), ground);
	// Blurred roofs and trees.
	col = mix(col, vec3(0.16, 0.12, 0.1), blob(uv, vec2(0.18, 0.6), 0.12) * 0.85);
	col = mix(col, vec3(0.22, 0.15, 0.12), blob(uv, vec2(0.8, 0.58), 0.15) * 0.8);
	col = mix(col, vec3(0.1, 0.16, 0.1), blob(uv, vec2(0.5, 0.63), 0.2) * 0.6);
	// Warm lantern bokeh.
	col += vec3(1.0, 0.7, 0.35) * blob(uv, vec2(0.3, 0.55), 0.02) * 0.9;
	col += vec3(1.0, 0.75, 0.4) * blob(uv, vec2(0.7, 0.52), 0.025) * 0.8;
	col += vec3(1.0, 0.8, 0.5) * blob(uv, vec2(0.88, 0.62), 0.015) * 0.8;
	COLOR = vec4(col, 1.0);
}
"""
var w: SystemWindow
func f(n: int) -> void:
	for i in n: await get_tree().process_frame
func wait(s: float) -> void:
	await get_tree().create_timer(s, true, false, true).timeout
func _ready() -> void:
	DirAccess.make_dir_recursive_absolute(OUT)
	get_window().size = Vector2i(1280, 720)
	get_window().content_scale_size = Vector2i(1600, 900)
	var under := CanvasLayer.new()
	under.layer = -1
	add_child(under)
	var bg := ColorRect.new()
	bg.anchor_right = 1.0
	bg.anchor_bottom = 1.0
	var mat := ShaderMaterial.new()
	mat.shader = Shader.new()
	mat.shader.code = BACKDROP
	bg.material = mat
	under.add_child(bg)
	var G = get_tree().root.get_node("Game")
	if not (G.state.get("powers") is Dictionary):
		G.state.powers = Powers.initial()
	G.state.powers.rp = 128
	G.state.powers.ranks.survey = 2
	G.state.powers.ranks.shovel = 1
	G.state.powers.ranks.core = 3
	G.state.powers.ranks.design = 1
	G.state.powers.approval = {"Javier": 6, "Baron": 2, "Baroness": 3}
	w = SystemWindow.new()
	add_child(w)
	await f(5)
	var specs := {
		"quest": {"kind": "quest", "title": "Quest", "body": "Repay the debts of House Frontera before the seizure date. Use whatever means are available to you.", "reward": "Skill Shop access", "penalty": "Death", "time": "30 days"},
		"notice": {"kind": "notice", "title": "Notice", "body": "The System has been activated. Kim Suho, you now hold the body of Lloyd Frontera."},
		"reward": {"kind": "reward", "title": "Quest Reward", "rows": [["Relationship Points", "+81 RP"], ["Approval · Javier", "+1"], ["Approval · Baron", "+2"], ["Approval · Baroness", "+3"]]},
		"penalty": {"kind": "penalty", "title": "Warning", "body": "Failing to repay the debt will result in the death of the host."},
		"skill": {"kind": "skill", "title": "Surveying  Lv. 1", "body": "Reveals buried resources and measures slope within 10 m. Your civil engineering knowledge has been converted into a skill."},
		"shop": {"kind": "shop", "title": "Skill Shop", "rows": [["Surveying (Basic)", "10 RP"], ["Random Summon", "10 RP"], ["Shoveling (Basic)", "40 RP"], ["Asrahan Core", "5 RP"]], "pick": "Random Summon"},
		"summon": {"kind": "summon", "title": "Random Summon", "result": "Ppodong", "grade": "Rare", "body": "A hamster excavator. Grows with a red sunflower seed, shrinks with a blue one."},
		"status": {"kind": "status"},
	}
	for kind in specs:
		w.show_window(specs[kind])
		var t := 0.0
		while not w.settled() and t < 8.0:
			await wait(0.05)
			t += 0.05
		await wait(0.5 if kind != "summon" else 0.35)
		await RenderingServer.frame_post_draw
		var img := get_viewport().get_texture().get_image()
		img.save_png(OUT + "system-%s.png" % kind)
		print("saved ", OUT + "system-%s.png" % kind, " ", img.get_size())
		w.close()
		while w.pending() > 0:
			await wait(0.05)
	# Mid-unfold frame, to check the opening motion.
	w.show_window(specs.notice)
	await wait(0.16)
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(OUT + "system-opening.png")
	w.close()
	while w.pending() > 0:
		await wait(0.05)
	# A System line in the dialogue box with its window.
	var d := DialogueUI.new()
	add_child(d)
	await f(2)
	Events.dialogue_requested.emit(Data.resolve_lines([{"s": "System", "t": "A new [Quest] has been issued.", "sys": specs.quest}]), null)
	await wait(2.4)
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(OUT + "system-dialogue.png")
	print("done")
	get_tree().quit()
