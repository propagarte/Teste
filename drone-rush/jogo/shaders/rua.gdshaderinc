// Luz colorida das ruas do Distrito Neon sobre o que se move (pessoas e carros): uma consulta por vértice ao mapa de luz do chão.
global uniform sampler2D g_rua : filter_linear_mipmap, repeat_disable;
global uniform float g_lampada;

vec3 luz_rua(vec3 p, vec3 n) {
	vec2 q = (p.xz + n.xz * 1.5 - vec2(290.0, -300.0)) / 240.0 + 0.5;
	if (q != clamp(q, vec2(0.0), vec2(1.0))) { return vec3(0.0); }
	vec3 l = textureLod(g_rua, q, 1.0).rgb;
	return l * l * (3.4 * g_lampada * exp(-max(p.y, 0.0) * 0.05) * (1.0 - 0.35 * n.y));
}
