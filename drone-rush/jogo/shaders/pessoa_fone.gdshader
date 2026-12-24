// Telefone erguido na mão: corpo escuro e a tela mostrando o palco.
shader_type spatial;
render_mode diffuse_lambert, specular_schlick_ggx;
#include "res://shaders/pessoa.gdshaderinc"

void fragment() {
	ALBEDO = vec3(0.012);
	ROUGHNESS = 0.25;
	if (UV.y < 1.5) {
		vec2 q = abs(UV - 0.5);
		float t = step(q.x, 0.46) * step(q.y, 0.475);
		float palco = exp(-pow((UV.y - 0.45) * 5.0, 2.0)) * (0.4 + 0.6 * step(0.35, fract(UV.x * 7.0 + g_batida * 0.5)));
		vec3 c = mix(vec3(0.05, 0.04, 0.12), vec3(1.0, 0.55, 0.75), palco) + vec3(0.1, 0.35, 0.6) * smoothstep(0.6, 0.0, UV.y) * 0.5;
		EMISSION = c * t * 1.6;
	}
}
