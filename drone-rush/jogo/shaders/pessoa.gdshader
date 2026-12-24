shader_type spatial;
render_mode diffuse_lambert_wrap, specular_schlick_ggx;
#define QUATRO_OSSOS
#define SUAVE
#define COM_RELEVO
#include "res://shaders/pessoa.gdshaderinc"

void fragment() {
	vec4 t = texture(t_cor, UV);
	float m1 = smoothstep(0.80, 0.92, t.a);
	float m2 = smoothstep(0.20, 0.32, t.a) * (1.0 - smoothstep(0.48, 0.60, t.a));
	float pano = max(m1, m2);
	ALBEDO = t.rgb * mix(mix(vec3(baixo.a), baixo.rgb, m2), cima, m1);
	NORMAL_MAP = texture(t_normal, UV).rgb;
	NORMAL_MAP_DEPTH = 1.0;
	EMISSION = ALBEDO * raio;
	ROUGHNESS = mix(0.52, 0.92, pano);
	SPECULAR = mix(0.45, 0.25, pano);
	RIM = 0.30;
	RIM_TINT = 0.6;
}
