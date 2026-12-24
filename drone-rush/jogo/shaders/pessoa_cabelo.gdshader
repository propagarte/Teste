shader_type spatial;
render_mode diffuse_lambert_wrap, specular_schlick_ggx, cull_disabled;
#define SUAVE
#include "res://shaders/pessoa.gdshaderinc"

void fragment() {
	vec4 t = texture(t_cor, UV);
	ALBEDO = t.rgb;
	ALPHA = t.a;
	ALPHA_SCISSOR_THRESHOLD = 0.42;
	NORMAL = FRONT_FACING ? NORMAL : -NORMAL;
	EMISSION = ALBEDO * raio;
	ROUGHNESS = 0.55;
	SPECULAR = 0.4;
	RIM = 0.35;
	RIM_TINT = 0.7;
}
