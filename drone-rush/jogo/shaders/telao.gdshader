// Telões de LED: três animações originais que trocam a cada 16 tempos, com a malha de LEDs visível de perto.
shader_type spatial;
render_mode unshaded;
global uniform float g_batida;
global uniform float g_noite;
uniform sampler2D t_ruido : filter_linear_mipmap, repeat_enable;
uniform vec2 pixels = vec2(352.0, 144.0);
uniform float brilho = 1.7;
uniform float modo_fixo = -1.0;

vec3 poente(vec2 u, float t) {
	vec2 p = (u - vec2(0.5, 0.46)) * vec2(2.4, 1.0);
	vec3 c = mix(vec3(0.95, 0.22, 0.38), vec3(0.10, 0.03, 0.30), smoothstep(0.35, 1.0, u.y));
	float r = length(p);
	float sol = smoothstep(0.315, 0.305, r);
	float fx = step(0.0, sin(p.y * 70.0 + t * 1.6) + 0.35 + p.y * 7.0);
	c = mix(c, mix(vec3(1.0, 0.24, 0.40), vec3(1.0, 0.85, 0.25), u.y * 1.4 - 0.1), sol * fx);
	c += vec3(1.0, 0.35, 0.3) * exp(-r * 4.0) * 0.4;
	float hz = 0.34;
	if (u.y < hz) {
		float z = 0.10 / (hz - u.y + 0.012);
		vec2 g = vec2((u.x - 0.5) * z * 9.0, z * 3.0 + t * 1.5);
		vec2 l = smoothstep(vec2(0.10), vec2(0.0), abs(fract(g) - 0.5) - 0.40);
		c = mix(vec3(0.03, 0.01, 0.12), vec3(0.10, 0.85, 1.0), (1.0 - l.x * l.y) * smoothstep(0.0, 0.25, hz - u.y + 0.05));
	}
	float mt = hz + 0.05 + 0.10 * texture(t_ruido, vec2(u.x * 0.7, 0.3)).r + 0.05 * texture(t_ruido, vec2(u.x * 2.3, 0.7)).g;
	if (u.y > hz && u.y < mt) { c = vec3(0.05, 0.015, 0.12); }
	return c;
}

vec3 aurora(vec2 u, float t) {
	vec3 c = vec3(0.01, 0.015, 0.05);
	for (int i = 0; i < 4; i++) {
		float f = float(i);
		float n = texture(t_ruido, vec2(u.x * 0.35 + f * 0.21 + t * 0.015, f * 0.17 + t * 0.008)).r;
		float y = 0.22 + n * 0.55 + f * 0.03;
		float k = smoothstep(0.0, 0.02, u.y - y) * exp(-(u.y - y) * (4.5 + f));
		float rai = 0.55 + 0.45 * texture(t_ruido, vec2(u.x * 3.0 + t * 0.05, f * 0.3)).g;
		c += mix(vec3(0.05, 1.0, 0.55), vec3(0.75, 0.15, 1.0), clamp((u.y - y) * 2.6 + f * 0.12, 0.0, 1.0)) * k * rai * 0.9;
	}
	return c;
}

vec3 pulso(vec2 u, float b) {
	vec2 p = (u - 0.5) * vec2(2.4, 1.0);
	float r = length(p), a = atan(p.y, p.x);
	float o = sin(r * 26.0 - b * 6.283) * 0.5 + 0.5;
	float pet = sin(a * 6.0 + b * 0.8) * 0.5 + 0.5;
	vec3 c = mix(vec3(1.0, 0.45, 0.05), vec3(1.0, 0.05, 0.45), pet) * pow(o, 5.0);
	c += vec3(0.05, 0.75, 1.0) * pow(1.0 - o, 9.0) * (0.4 + pet);
	return c * (0.55 + 0.7 * exp(-fract(b) * 3.5)) * smoothstep(1.35, 0.2, r);
}

void fragment() {
	vec2 u = vec2(UV.x, UV.y);
	vec2 g = u * pixels;
	vec2 up = (floor(g) + 0.5) / pixels;
	float fw = max(fwidth(g.x), fwidth(g.y));
	u = mix(up, u, smoothstep(0.35, 1.0, fw));
	float t = g_batida * 0.48;
	float k = modo_fixo < 0.0 ? mod(floor(g_batida / 16.0), 3.0) : modo_fixo;
	vec3 c = k < 0.5 ? poente(u, t) : (k < 1.5 ? aurora(u, t) : pulso(u, g_batida));
	vec2 q = abs(fract(g) - 0.5);
	float led = smoothstep(0.48, 0.30, max(q.x, q.y)) * 1.6;
	c *= mix(led, 1.0, smoothstep(0.25, 0.7, fw));
	ALBEDO = c * brilho * mix(0.75, 1.35, g_noite);
}
