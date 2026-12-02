extends Node

class Manager:
	extends Node
	var can_pause := true
	var game_paused := false
	var current_level: Node = null
	var current_map: Node = null

class MapScene:
	extends Node
	var can_move := true

class PauseMenu:
	extends Node
	var count := 0
	func pause_toggle() -> void:
		pass
	func resume_game() -> void:
		get_tree().paused = false
	func pause_game() -> void:
		count += 1
		get_tree().paused = true
		get_node("/root/GameManager").game_paused = true

var checks: Array[String] = []

func _ready() -> void:
	_run.call_deferred()

func check(ok: bool, label: String) -> void:
	if not ok:
		FileAccess.open("res://../../output/validation-failed.txt", FileAccess.WRITE).store_string(label)
		push_error(label)
		get_tree().quit(1)
	assert(ok, label)
	checks.append(label)

func _run() -> void:
	var manager := Manager.new()
	manager.name = "GameManager"
	get_tree().root.add_child(manager)
	var fix = load("res://HandheldFix.gd").new()
	get_tree().root.add_child(fix)
	check(not get_tree().quit_on_go_back, "Android Back auto-quit disabled")
	var level := Node.new()
	add_child(level)
	manager.current_level = level
	var menu := PauseMenu.new()
	level.add_child(menu)
	fix.notification(NOTIFICATION_WM_GO_BACK_REQUEST)
	await get_tree().process_frame
	check(menu.count == 1 and get_tree().paused and manager.game_paused, "Back opens level pause menu")
	fix.notification(NOTIFICATION_WM_GO_BACK_REQUEST)
	await get_tree().process_frame
	check(menu.count == 1 and get_tree().paused, "Repeated Back does not resume or restart")
	get_tree().paused = false
	manager.game_paused = false
	manager.can_pause = false
	fix.notification(NOTIFICATION_WM_GO_BACK_REQUEST)
	await get_tree().process_frame
	check(menu.count == 1 and not get_tree().paused, "Back respects disabled pausing")
	manager.can_pause = true
	manager.current_level = null
	var map := MapScene.new()
	add_child(map)
	manager.current_map = map
	var map_menu := PauseMenu.new()
	map.add_child(map_menu)
	map.can_move = false
	fix.notification(NOTIFICATION_WM_GO_BACK_REQUEST)
	await get_tree().process_frame
	check(map_menu.count == 0, "Back respects map transitions")
	map.can_move = true
	fix.notification(NOTIFICATION_WM_GO_BACK_REQUEST)
	await get_tree().process_frame
	check(map_menu.count == 1 and get_tree().paused, "Back opens world-map pause menu")
	get_tree().paused = false
	manager.game_paused = false
	manager.current_map = null
	fix.notification(NOTIFICATION_WM_GO_BACK_REQUEST)
	await get_tree().process_frame
	check(not get_tree().paused, "Back outside gameplay does not quit or pause")
	var file := FileAccess.open("res://../../output/project.binary", FileAccess.READ)
	check(file.get_buffer(4).get_string_from_ascii() == "ECFG", "Patched project header valid")
	var settings := {}
	for i in file.get_32():
		var key := file.get_buffer(file.get_32()).get_string_from_utf8()
		settings[key] = bytes_to_var_with_objects(file.get_buffer(file.get_32()))
	check(settings["autoload/HandheldFix"] == "*res://patch/HandheldFix.gd", "Patch autoload decodes in Godot")
	var a_spin := false
	for event in settings["input/spin_jump_0"].events:
		if event is InputEventJoypadButton and event.button_index == JOY_BUTTON_B:
			a_spin = true
	check(a_spin, "East face button (Retroid Nintendo A) maps to spin jump")
	for player in 1:
		for event in settings["input/jump_%d" % player].events:
			check(not (event is InputEventJoypadButton and event.button_index == JOY_BUTTON_B), "A removed from normal jump P%d" % (player + 1))
	var branding = load("res://ClassicBranding.gd").new()
	get_tree().root.add_child(branding)
	var title := Control.new()
	title.name = "TitleScreen"
	title.size = Vector2(480, 270)
	var logo := TextureRect.new()
	logo.name = "Logo"
	logo.position = Vector2(142, 31)
	logo.size = Vector2(196, 91)
	title.add_child(logo)
	add_child(title)
	await get_tree().process_frame
	var badge := logo.get_node_or_null("ClassicControlsBadge") as TextureRect
	check(badge != null, "Title-screen Classic Controls badge attaches")
	check(badge.texture is AtlasTexture, "Subtitle uses the supplied banner atlas")
	check(badge.position.y >= logo.size.y and badge.position.y + badge.size.y + logo.position.y < 156, "Subtitle fits between original logo and menu")
	check(badge.mouse_filter == Control.MOUSE_FILTER_IGNORE, "Subtitle does not intercept menu input")
	logo.hide()
	check(not badge.is_visible_in_tree(), "Subtitle hides with logo during player setup")
	logo.show()
	check(badge.is_visible_in_tree(), "Subtitle returns with title logo")
	branding.call("_attach_badge", title)
	check(logo.get_child_count() == 1, "Title badge is not duplicated")
	var report := "PASS: %d checks\n" % checks.size() + "\n".join(checks)
	FileAccess.open("res://../../output/validation.txt", FileAccess.WRITE).store_string(report + "\n")
	print(report)
	get_tree().quit()
