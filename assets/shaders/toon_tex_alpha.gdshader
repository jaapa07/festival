shader_type spatial;
render_mode cull_disabled, depth_prepass_alpha;

#define TOON_TEXTURE
#define TOON_ALPHA
#include "res://assets/shaders/toon_common.gdshaderinc"
