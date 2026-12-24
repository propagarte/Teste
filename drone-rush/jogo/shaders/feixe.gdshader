// Feixe volumétrico barato: cone aditivo com fumaça e queda ao longo do alcance.
shader_type spatial;
render_mode unshaded, blend_add, cull_back, depth_draw_never, shadows_disabled, fog_disabled;
uniform sampler2D t_ruido : filter_linear_mipmap, repeat_enable;
instance uniform vec4 cor = vec4(1.0);
varying float ao_longo;
varying vec3 mundo;
void vertex() {
	ao_longo = UV.y;
	mundo = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}
void fragment() {
	float f = pow(abs(dot(normalize(NORMAL), normalize(VIEW))), 2.2);
	float q = pow(1.0 - ao_longo, 1.7) * smoothstep(0.0, 0.015, ao_longo);
	float s = 0.55 + 0.9 * texture(t_ruido, mundo.xy * 0.035 + vec2(mundo.z * 0.021 + TIME * 0.02, TIME * 0.012)).r;
	float perto = 1.9 * smoothstep(0.6, 9.0, length(VERTEX)); // some ao voar por dentro do feixe
	ALBEDO = cor.rgb * f * q * s * cor.a * perto;
	ALPHA = 1.0;
}
