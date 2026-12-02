extends Node

const BANNER_PATH := "res://branding/banner.png"
# Use the original banner unchanged; an atlas selects its yellow subtitle bar.
const BAR_REGION := Rect2(284, 486, 862, 96)
var _bar_texture: AtlasTexture

func _enter_tree() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	get_tree().node_added.connect(_node_added)

func _node_added(node: Node) -> void:
	if node is Control and node.name == &"TitleScreen":
		_attach_badge.call_deferred(node)

func _attach_badge(screen: Node) -> void:
	if not is_instance_valid(screen):
		return
	var logo := screen.get_node_or_null("Logo") as Control
	if logo == null or logo.has_node("ClassicControlsBadge"):
		return
	if _bar_texture == null:
		var image := Image.load_from_file(BANNER_PATH)
		if image == null or image.is_empty():
			push_warning("Classic Controls banner could not be loaded")
			return
		_bar_texture = AtlasTexture.new()
		_bar_texture.atlas = ImageTexture.create_from_image(image)
		_bar_texture.region = BAR_REGION
		_bar_texture.filter_clip = true
	var badge := TextureRect.new()
	badge.name = "ClassicControlsBadge"
	badge.texture = _bar_texture
	badge.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	badge.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	badge.mouse_filter = Control.MOUSE_FILTER_IGNORE
	badge.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	logo.add_child(badge)
	_layout_badge(logo, badge)
	logo.resized.connect(_layout_badge.bind(logo, badge))

func _layout_badge(logo: Control, badge: TextureRect) -> void:
	if not is_instance_valid(logo) or not is_instance_valid(badge):
		return
	badge.position = Vector2(0, logo.size.y + 3)
	badge.size = Vector2(logo.size.x, logo.size.x * BAR_REGION.size.y / BAR_REGION.size.x)
