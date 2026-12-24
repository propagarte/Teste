// Frente iluminada da máquina de bebidas: prateleiras de latas, botões e bandeja.
shader_type spatial;
render_mode cull_back;
global uniform float g_lampada;
uniform sampler2D t_ruido : filter_linear_mipmap, repeat_enable;

void fragment() {
	vec2 p = vec2(UV.x, 1.0 - UV.y);
	vec3 c = vec3(0.55, 0.03, 0.04);
	vec3 e = vec3(0.0);
	vec2 q = (p - vec2(0.08, 0.36)) / vec2(0.84, 0.58);
	if (q.x > 0.0 && q.x < 1.0 && q.y > 0.0 && q.y < 1.0) {
		vec2 g = q * vec2(7.0, 4.0);
		vec2 i = floor(g);
		vec2 f = fract(g);
		float h = fract(sin(dot(i, vec2(12.9, 78.2))) * 437.5);
		vec3 lata = 0.5 + 0.5 * cos(6.283 * (h + vec3(0.0, 0.33, 0.67)));
		float l = smoothstep(0.36, 0.30, abs(f.x - 0.5)) * step(0.16, f.y) * step(f.y, 0.86);
		float vol = 1.0 - pow(abs(f.x - 0.5) * 2.4, 2.0);
		e = mix(vec3(0.75, 0.88, 1.0) * (0.5 + 0.3 * f.y), lata * (0.25 + 0.9 * vol) + vec3(0.25) * step(abs(f.y - 0.5), 0.10) * vol, l);
		e = mix(e, vec3(0.9, 0.95, 1.0), step(f.y, 0.05));
		c = vec3(0.01);
	} else if (p.y > 0.26 && p.y < 0.33 && p.x > 0.08 && p.x < 0.92) {
		float g = fract(p.x / 0.84 * 7.0 - 0.67);
		e = vec3(0.2, 0.9, 1.0) * step(abs(g - 0.5), 0.22) * 1.4;
	} else if (p.y > 0.07 && p.y < 0.19 && p.x > 0.18 && p.x < 0.82) {
		c = vec3(0.01);
	}
	ALBEDO = c;
	ROUGHNESS = 0.16;
	EMISSION = e * 1.3 * mix(0.45, 1.0, g_lampada);
}
