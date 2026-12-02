extends Node

# Keep Android's Back gesture inside the game instead of exiting its Activity.
var _back_pending := false

func _enter_tree() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	get_tree().quit_on_go_back = false

func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_GO_BACK_REQUEST and not _back_pending:
		_back_pending = true
		_pause_from_back.call_deferred()

func _pause_from_back() -> void:
	_back_pending = false
	var manager = get_node_or_null("/root/GameManager")
	if manager == null or not manager.can_pause:
		return
	var level = manager.current_level
	var map = manager.current_map
	var scene: Node = null
	if is_instance_valid(level):
		var coop = get_node_or_null("/root/CoopManager")
		if coop != null and not is_instance_valid(coop.call("get_first_any_player")):
			return
		scene = level
	elif is_instance_valid(map):
		if not manager.game_paused and not map.can_move:
			return
		scene = map
	if scene == null:
		return
	# Respect cutscenes and other pause owners. Back only opens this menu;
	# another swipe never resumes play accidentally.
	if get_tree().paused or manager.game_paused:
		return
	var menu := _find_pause_menu(scene)
	if menu != null:
		menu.call("pause_game")

func _find_pause_menu(node: Node) -> Node:
	if node.has_method("pause_toggle") and node.has_method("pause_game") and node.has_method("resume_game"):
		return node
	for child in node.get_children():
		var found := _find_pause_menu(child)
		if found != null:
			return found
	return null
