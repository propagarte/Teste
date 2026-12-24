// Casas vistas de longe: uma malha leve por casa, com a cor média de cada material no vértice e as fileiras de telhas desenhadas por conta.
// UV.x: 0 cor fixa, 1 parede, 2 esquadria, 3 lâmpada, 4 telhado
shader_type spatial;
render_mode cull_disabled, diffuse_lambert, specular_disabled;
#include "res://shaders/clarao.gdshaderinc"
global uniform float g_lampada;
instance uniform vec3 cor_parede : source_color, instance_index(0) = vec3(1.0);
instance uniform vec3 cor_tinta : source_color, instance_index(1) = vec3(1.0);
instance uniform float lampada : instance_index(2) = 1.0;
varying vec3 raio;
varying float fila;

void vertex() {
	vec3 p = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	vec3 n = normalize(mat3(MODEL_MATRIX) * NORMAL);
	raio = clarao(p, n);
	vec2 h = normalize(n.xz + 1e-4);
	fila = dot(p.xz, vec2(-h.y, h.x)) / 0.22; // atravessado à queda da água
}

void fragment() {
	int s = int(UV.x + 0.5);
	vec3 c = COLOR.rgb * (s == 1 ? cor_parede : (s == 2 ? cor_tinta * 1.45 : vec3(1.0)));
	if (s == 4) {
		float w = fwidth(fila);
		c *= 1.30 + 0.50 * cos(fila * TAU) * smoothstep(0.75, 0.2, w);
	}
	ALBEDO = c;
	ROUGHNESS = 1.0;
	NORMAL = s == 4 ? NORMAL * (FRONT_FACING ? 1.0 : -1.0) : NORMAL;
	EMISSION = c * raio + (s == 3 ? vec3(3.2, 1.7, 0.6) * g_lampada : c * vec3(1.0, 0.60, 0.27) * (s == 4 ? 0.0 : 0.10) * g_lampada) * lampada;
}
