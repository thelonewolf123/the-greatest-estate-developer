extends Control
## A separate camera keeps the actor silhouettes readable in narrow tunnels
## and lets us cut away without moving the playable cast or their camera.
# Camera start, end, look target and field of view. Metres in Frontera.
const LOCATIONS := {
	"market":["THE COPPER STAG",Vector3(-51,9,32),Vector3(-48,8,26),Vector3(-48,9.5,9),50],
	"inn":["THE FIRST HEATED FLOOR",Vector3(-49,9,9),Vector3(-47.5,8.2,7.8),Vector3(-48,6.5,2),62],
	"court":["FRONTERA MANOR",Vector3(19,11,-54),Vector3(23,9,-60),Vector3(22,11,-88),53],
	"pass":["THE EASTERN ROAD",Vector3(125,22,-67),Vector3(132,21,-69),Vector3(154,17,-72),54],
	"tunnel":["THE COAL MINE",Vector3(263,25,-71),Vector3(270,24.7,-72),Vector3(300,25,-72),63]
}
var location_camera := Camera3D.new()
var previous_camera: Camera3D
var previous_shovel: Node3D
var hud: CanvasLayer
var view := TextureRect.new()
var stage := SubViewport.new()
var lens := Camera3D.new()
var cast := {}
var caption := Label.new()
var nameplate := Label.new()
var impact := Label.new()
var controls := Label.new()
var backdrop := ColorRect.new()
var pose := ""
var elapsed := 0.0
var actor: Node3D
var reverse := false
var duration := 0.0

func _ready() -> void:
	# Shots move on render frames while the physics clock is paused.
	lens.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	location_camera.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	hide()
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(backdrop)
	backdrop.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var ink := ShaderMaterial.new()
	ink.shader = Shader.new()
	ink.shader.code = """
shader_type canvas_item;
uniform vec4 tone : source_color;
uniform bool live;
uniform float side;
uniform float force;
void fragment(){
	vec2 p = (UV - vec2(side,.42))*vec2(1.78,1.);
	float r = length(p);
	float a = atan(p.y,p.x);
	float ray = pow(abs(sin(a*49.+sin(a*15.)*6.)),24.);
	float dots = smoothstep(.17,.23,length(fract(FRAGCOORD.xy/6.)-.5));
	float fade = smoothstep(.12,.85,r);
	vec3 c = mix(tone.rgb,vec3(.008,.011,.023),fade);
	c *= .87+.13*dots;
	c += force*ray*.19*smoothstep(.24,.66,r)*(1.-fade);
	if (UV.y<.08 || UV.y>.91) c=vec3(.003,.004,.009);
	COLOR=vec4(c,1.);
	if(live){
		float mask = smoothstep(.54,.89,UV.y)*.94;
		if(UV.y<.08 || UV.y>.91) mask=1.;
		COLOR=vec4(.003,.004,.009,mask);
	}
}"""
	backdrop.material = ink
	add_child(location_camera)
	location_camera.current = false
	add_child(view)
	view.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	view.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	stage.own_world_3d = true
	stage.transparent_bg = true
	stage.size = Vector2i(1280,720)
	stage.msaa_3d = Viewport.MSAA_2X
	stage.render_target_update_mode = SubViewport.UPDATE_DISABLED
	add_child(stage)
	view.texture = stage.get_texture()
	stage.add_child(lens)
	lens.current = true
	lens.fov = 31
	var env := Environment.new()
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("#ede4e2")
	env.ambient_light_energy = .56
	lens.environment = env
	for i in 2:
		var light := DirectionalLight3D.new()
		stage.add_child(light)
		light.rotation_degrees = Vector3(-24,-30,0) if i==0 else Vector3(-12,140,0)
		light.light_energy = .78 if i==0 else 1.1
		light.light_color = Color("#ffe8ce") if i==0 else Color("#b2dfff")
	var border := ColorRect.new()
	add_child(border)
	border.color = Color("#090b14")
	border.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE)
	border.anchor_top = .91
	for label in [nameplate,caption,impact,controls]:
		add_child(label)
		label.mouse_filter = Control.MOUSE_FILTER_IGNORE
		label.add_theme_color_override("font_outline_color",Color("#0b0e1b"))
		label.add_theme_constant_override("outline_size",4)
	caption.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	caption.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	controls.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	controls.modulate = Color("#e4d9c4")
	resized.connect(layout)

func layout() -> void:
	if size.x < 1 or size.y < 1: return
	var k := minf(size.x/1280,size.y/720)
	stage.size = Vector2i(roundi(720*size.aspect()),720)
	var start := size.x*(.09 if reverse else .54)
	var w := size.x*.385
	for pair in [[caption,33],[nameplate,18],[controls,16],[impact,58]]:
		pair[0].add_theme_font_size_override("font_size",maxi(12,roundi(pair[1]*k)))
	caption.position = Vector2(start,size.y*.34)
	caption.size = Vector2(w,size.y*.32)
	nameplate.position = Vector2(start,size.y*.3)
	controls.position = size*Vector2(.1,.936)
	controls.size = Vector2(size.x*.85,28*k)
	impact.position = Vector2(start,size.y*.709)
	impact.rotation = -.065
	if LOCATIONS.has(pose):
		caption.add_theme_font_size_override("font_size",roundi(24*k))
		caption.position = size*Vector2(.08,.728)
		caption.size = size*Vector2(.84,.16)
		nameplate.position = size*Vector2(.08,.70)

func get_actor(key: String) -> Node3D:
	if not cast.has(key):
		if key in ["lloyd","javier"]:
			var model := CreatureModel.new()
			stage.add_child(model)
			model.setup("res://assets/models/citizens/"+key+".glb",1.85,{},true)
			cast[key] = model
		else:
			var creature := preload("res://scripts/world/estate_creature.gd").new()
			stage.add_child(creature)
			creature.build(key)
			cast[key] = creature
	return cast[key]

func play_line(line: Dictionary, hold: float) -> void:
	pose = line.cut.pose
	elapsed = 0
	duration = hold
	reverse = pose in ["javier","deadpan","sleep"]
	var live := LOCATIONS.has(pose)
	view.visible = not live
	backdrop.material.set_shader_parameter("live",live)
	controls.text = "A   Next       Menu   Skip scene" if Inputs.mode=="gamepad" else "Y   Next       Esc   Skip scene"
	if live:
		previous_camera = get_viewport().get_camera_3d()
		if Game.player is Player and Game.player.shovel.visible:
			previous_shovel = Game.player.shovel
			previous_shovel.hide()
		hud = get_tree().get_first_node_in_group("estate_hud") as CanvasLayer
		if hud and hud.visible: hud.hide()
		else: hud = null
		location_camera.fov = Lens.fit(LOCATIONS[pose][4], Lens.aspect_of(get_viewport()), .35)
		location_camera.make_current()
		caption.text = line.text
		nameplate.text = LOCATIONS[pose][0] + "    /    " + str(line.speaker).to_upper()
		nameplate.modulate = Color("#ffd28b")
		impact.hide()
		layout()
		show()
		animate(0)
		return
	var key := "javier" if reverse else "lloyd"
	if pose == "giant": key = "Ppodong"
	if pose == "snake": key = "Bangul"
	actor = get_actor(key)
	for model in cast.values():
		model.visible = model==actor
		model.process_mode = Node.PROCESS_MODE_INHERIT if model==actor else Node.PROCESS_MODE_DISABLED
	var quiet := pose=="quiet"
	var tone := Color("#305981") if reverse else Color("#a44630")
	if quiet: tone = Color("#384054")
	if key=="Ppodong": tone = Color("#d38935")
	if key=="Bangul": tone = Color("#25716e")
	backdrop.material.set_shader_parameter("tone",tone)
	backdrop.material.set_shader_parameter("side",.72 if reverse else .28)
	backdrop.material.set_shader_parameter("force",0.0 if quiet else 1.0)
	caption.text = line.text
	nameplate.text = str(line.speaker).to_upper()
	nameplate.modulate = Color("#9fe2ff") if reverse else Color("#ffd28b")
	impact.text = line.cut.impact
	impact.modulate = Color("#ffcf79")
	layout()
	actor.rotation = Vector3.ZERO
	if actor is CreatureModel:
		actor.rotation.y = -.31 if reverse else .31
		actor.play("Idle" if quiet or pose in ["sleep","deadpan"] or line.speaker!=key.capitalize() else "Talk",.1)
		for face in actor.find_children("Expression","Node",true,false):
			face.reaction = 1.0 if pose in ["grin","deadpan"] else 0.0
			face.sleeping = pose=="sleep"
	stage.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	show()
	animate(0)

func animate(dt: float) -> void:
	elapsed += dt
	var t := clampf(elapsed/duration,0,1)
	if LOCATIONS.has(pose):
		var path: Array = LOCATIONS[pose]
		var start: Vector3 = path[1]
		location_camera.position = start.lerp(path[2],smoothstep(0,1,t))
		location_camera.look_at(path[3])
		return
	var hit := 1.0-exp(-elapsed*15)
	var distance := 1.45-.065*t
	var height := 1.615
	if pose in ["grin","deadpan"]: distance -= .32*hit
	if pose=="quiet": distance = 1.55-.34*t
	if pose=="sleep":
		actor.rotation.z = -.17*smoothstep(.05,.35,t)
		height -= .04*smoothstep(.05,.35,t)
	if pose in ["giant","snake"]:
		height = 1.24
		distance = 4.65 if pose=="giant" else 4.05
		if pose=="giant":
			var grow := smoothstep(.26,.82,elapsed)
			# Pull back as Ppodong grows past ten metres.
			var s := .23+grow*4.35
			distance *= s/(.23+grow)
			height *= s/(.23+grow)
			actor.scale = Vector3.ONE*s
			actor.position.y = height-1.24*s
			distance += sin(elapsed*43)*.10*grow*exp(-maxf(0,elapsed-.85)*7)
	var offset := distance*.223*size.aspect()/(16.0/9.0) * (1 if reverse else -1)
	lens.position = Vector3(-offset+actor.position.x,height,distance)
	if pose=="sleep": lens.position.x += .27*smoothstep(.05,.35,t)
	impact.visible = elapsed > minf(.65,duration*.34)
	impact.scale = Vector2.ONE*(1+.22*exp(-maxf(0,elapsed-.65)*12))

func stop() -> void:
	if not visible: return
	hide()
	if LOCATIONS.has(pose):
		if is_instance_valid(previous_camera): previous_camera.make_current()
		else: location_camera.clear_current(false)
		if is_instance_valid(hud): hud.show()
		if is_instance_valid(previous_shovel): previous_shovel.show()
		previous_shovel = null
	stage.render_target_update_mode = SubViewport.UPDATE_DISABLED
	for model in cast.values():
		model.hide()
		model.process_mode = Node.PROCESS_MODE_DISABLED
