// Parede do anel da batalha: malha de hexágonos que acende perto do chão, das bordas e do piloto.
shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled;
global uniform vec3 g_drone;
uniform vec3 cor : source_color = vec3(0.16, 0.62, 1.0);
varying vec3 mundo;

float hexa(vec2 p) {
	const vec2 s = vec2(1.0, 1.7320508);
	vec2 a = mod(p, s) - s * 0.5;
	vec2 b = mod(p - s * 0.5, s) - s * 0.5;
	vec2 g = dot(a, a) < dot(b, b) ? a : b;
	g = abs(g);
	return 0.5 - max(dot(g, s * 0.5), g.x);
}

void vertex() { mundo = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }

void fragment() {
	float raio = length(MODEL_MATRIX[0].xyz);
	vec2 p = vec2(UV.x * raio * 6.2831853, mundo.y) * 0.36;
	float linha = 1.0 - smoothstep(0.0, 0.045, hexa(p));
	float d = distance(mundo, g_drone);
	float perto = 1.0 - smoothstep(3.0, 26.0, d);
	float onda = 0.5 + 0.5 * sin(mundo.y * 0.55 - TIME * 2.4);
	float alto = 1.0 - smoothstep(4.0, 46.0, mundo.y);
	float a = linha * (0.16 + 0.75 * perto) + 0.035 + 0.05 * onda * onda + 0.10 * perto;
	ALBEDO = cor * a * alto * 1.5;
}
