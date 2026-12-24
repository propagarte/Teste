// Quem está ao fundo: poucas dezenas de triângulos, um osso por vértice e a cor da textura borrada.
shader_type spatial;
render_mode diffuse_lambert_wrap, specular_disabled;
#define UM_OSSO
#include "res://shaders/pessoa.gdshaderinc"

void fragment() {
	vec4 t = texture(t_cor, UV);
	float m1 = smoothstep(0.80, 0.92, t.a);
	float m2 = smoothstep(0.20, 0.32, t.a) * (1.0 - smoothstep(0.48, 0.60, t.a));
	ALBEDO = t.rgb * mix(mix(vec3(baixo.a), baixo.rgb, m2), cima, m1);
	EMISSION = ALBEDO * raio;
	ROUGHNESS = 0.9;
}
