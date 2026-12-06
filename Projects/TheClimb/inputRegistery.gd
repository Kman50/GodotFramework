extends RefCounted


# Add your game's input bindings here. Called once by Main._ready().
static func register_inputs() -> void:
	# add_key(&"move_left", KEY_A)
	# add_key(&"move_right", KEY_D)
	# add_key(&"jump", KEY_SPACE)
	# add_mouse_button(&"attack", MOUSE_BUTTON_LEFT)
	# add_joypad_button(&"jump", JOY_BUTTON_A)
	pass


static func add_key(action: StringName, key: Key) -> void:
	var event: InputEventKey = InputEventKey.new()
	event.physical_keycode = key
	add_event(action, event)


static func add_mouse_button(action: StringName, button: MouseButton) -> void:
	var event: InputEventMouseButton = InputEventMouseButton.new()
	event.button_index = button
	add_event(action, event)


static func add_joypad_button(action: StringName, button: JoyButton) -> void:
	var event: InputEventJoypadButton = InputEventJoypadButton.new()
	event.button_index = button
	event.device = -1
	add_event(action, event)


static func add_joypad_axis(action: StringName, axis: JoyAxis, direction: float) -> void:
	var event: InputEventJoypadMotion = InputEventJoypadMotion.new()
	event.axis = axis
	event.axis_value = -1.0 if direction < 0.0 else 1.0
	event.device = -1
	add_event(action, event)


static func add_event(action: StringName, event: InputEvent) -> void:
	if not InputMap.has_action(action):
		InputMap.add_action(action)
	if not InputMap.action_has_event(action, event):
		InputMap.action_add_event(action, event)
