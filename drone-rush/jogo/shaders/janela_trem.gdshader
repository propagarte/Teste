// Janelas do monotrilho: interior aceso com bancos, barras e passageiros em silhueta.
shader_type spatial;
render_mode cull_back;
global uniform float g_lampada;

void fragment() {
	vec2 p = vec2(UV.x, 1.0 - UV.y);
	float v = fract(p.x / 1.733);
	float vid = smoothstep(0.03, 0.045, v) * smoothstep(0.97, 0.955, v) * step(0.06, p.y) * step(p.y, 1.24);
	float i = floor(p.x / 1.733);
	vec3 e = mix(vec3(0.70, 0.62, 0.50), vec3(1.0, 0.96, 0.88), smoothstep(0.2, 1.2, p.y));
	e *= 1.0 - 0.45 * step(p.y, 0.42);
	float h = fract(sin(i * 91.7) * 43.5);
	for (int k = 0; k < 2; k++) {
		float x = (0.28 + 0.42 * float(k) + 0.1 * h) * 1.733;
		float a = fract(h * 7.3 + float(k) * 0.37);
		vec2 q = vec2(v * 1.733 - x, p.y);
		float g = step(0.35, a) * max(smoothstep(0.13, 0.115, length(q - vec2(0.0, 0.80 + 0.08 * a))), smoothstep(0.23, 0.215, length((q - vec2(0.0, 0.34)) * vec2(1.0, 0.62))));
		e = mix(e, vec3(0.05, 0.04, 0.06) + 0.12 * vec3(a, 0.4, 1.0 - a), g);
	}
	e *= 1.0 - 0.7 * smoothstep(0.02, 0.012, abs(v * 1.733 - 0.86));
	ALBEDO = vec3(0.012);
	ROUGHNESS = 0.08;
	EMISSION = e * vid * 1.25 * mix(0.35, 1.0, g_lampada);
}
