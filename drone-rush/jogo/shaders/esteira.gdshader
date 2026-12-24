// Rastro de espuma do rebocador: turbulência atrás da hélice e as duas ondas em V.
shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_back, diffuse_lambert, specular_disabled, shadows_disabled;
uniform sampler2D t_ruido : filter_linear_mipmap, repeat_enable;
varying vec3 mundo;

void vertex() {
	mundo = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float v = UV.y;
	float x = abs(UV.x - 0.5) * 2.0;
	float r = texture(t_ruido, mundo.xz * 0.11 + TIME * 0.01).g;
	float r2 = texture(t_ruido, mundo.xz * 0.34 - TIME * 0.015).r;
	float meio = smoothstep(0.16 + v * 0.16, 0.05, x + (r - 0.5) * 0.12) * smoothstep(0.15, 0.24, v) * pow(1.0 - v, 1.3);
	float braco = smoothstep(0.075, 0.0, abs(x - (0.10 + v * 0.95)) - 0.02) * smoothstep(0.0, 0.06, v) * pow(1.0 - v, 1.6);
	float e = max(meio, braco * 0.85);
	ALBEDO = vec3(0.70, 0.75, 0.76);
	ROUGHNESS = 0.9;
	ALPHA = clamp(e * smoothstep(0.62 - e * 0.55, 0.85 - e * 0.35, r * 0.6 + r2 * 0.4), 0.0, 0.9) * 0.9;
}
