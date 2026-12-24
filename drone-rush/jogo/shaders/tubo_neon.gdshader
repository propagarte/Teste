// Tubos e barras de luz: a cor vem da malha; o miolo queima para o branco.
shader_type spatial;
render_mode unshaded, cull_back;
global uniform float g_lampada;
uniform float brilho = 3.2;

void fragment() {
	float m = pow(max(dot(NORMAL, VIEW), 0.0), 2.0);
	vec3 c = COLOR.rgb;
	ALBEDO = (c + vec3(0.35) * m * m) * (0.6 + 0.4 * m) * brilho * mix(0.35, 1.0, g_lampada);
}
