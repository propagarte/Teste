// Telão de rua: os anúncios se revezam com uma varredura; de perto aparecem os pontos de LED.
shader_type spatial;
render_mode unshaded, cull_back;
global uniform float g_noite;
uniform sampler2DArray t_anuncios : source_color, filter_linear_mipmap, repeat_disable;
uniform float brilho = 1.55;

void fragment() {
	float base = floor(UV.x);
	vec2 p = vec2(fract(UV.x), UV.y);
	float t = TIME / 11.0 + base * 0.37;
	float n = floor(t);
	float k = smoothstep(0.0, 0.09, fract(t));
	float corte = step(p.x + 0.06 * sin(p.y * 40.0) * (1.0 - k), k * 1.1);
	float i1 = mod(base + n, 6.0);
	float i0 = mod(base + n + 5.0, 6.0);
	vec2 px = vec2(320.0, 160.0);
	vec2 w = fwidth(p * px);
	float perto = 1.0 - smoothstep(0.22, 0.55, max(w.x, w.y));
	vec2 q = mix(p, (floor(p * px) + 0.5) / px, perto);
	float mip = max(0.0, log2(max(w.x * 1024.0 / px.x, w.y * 512.0 / px.y)));
	mip = mix(mip, 1.5, perto);
	vec3 c = textureLod(t_anuncios, vec3(q, corte > 0.5 ? i1 : i0), mip).rgb;
	vec2 g = fract(p * px) - 0.5;
	float led = smoothstep(0.46, 0.30, length(g));
	c *= mix(1.0, led * 1.75, perto);
	c += vec3(0.6, 0.8, 1.0) * smoothstep(0.03, 0.0, abs(p.x - k * 1.1)) * step(k, 0.98) * 0.6;
	ALBEDO = c * brilho * mix(0.9, 1.0, g_noite) * (0.96 + 0.04 * sin(p.y * 60.0 - TIME * 5.0));
}
