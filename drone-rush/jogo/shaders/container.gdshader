// Contêineres: uma malha só, com cor e marca por cópia. A cor de vértice separa lateral (R), moldura (G) e portas (B).
shader_type spatial;
render_mode cull_back, diffuse_lambert, specular_schlick_ggx;
#include "res://shaders/clarao.gdshaderinc"
uniform sampler2D t_cor : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D t_normal : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D t_orm : filter_linear_mipmap, repeat_enable;
uniform sampler2D t_ruido : filter_linear_mipmap, repeat_enable;
uniform sampler2D t_marcas : filter_linear_mipmap_anisotropic, repeat_disable;
uniform float metros = 3.0;
uniform float cais = 0.9;
global uniform float g_lampada;
uniform sampler2D t_patio : filter_linear, repeat_disable; // luz dos refletores, pintada no mapa do chão
uniform vec4 area_patio = vec4(40.0, 160.0, 420.0, 300.0);
varying float refletor;
varying vec3 mundo;
varying vec3 raio;
varying flat vec4 copia;

void vertex() {
	mundo = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	vec3 n = normalize(mat3(MODEL_MATRIX) * NORMAL);
	raio = clarao(mundo, n);
	float l = textureLod(t_patio, (mundo.xz - area_patio.xy) / area_patio.zw, 0.0).g;
	refletor = l * l * (0.70 + 0.45 * n.y + 0.16 * n.x) * smoothstep(-2.0, 7.0, mundo.y + 3.0);
	copia = INSTANCE_CUSTOM;
}

void fragment() {
	vec2 uv = UV / metros;
	float acaso = fract(copia.a) * 7.0;
	vec3 f = texture(t_cor, uv).rgb;
	vec3 orm = texture(t_orm, uv).rgb;
	vec3 r = texture(t_ruido, UV * vec2(0.071, 0.16) + acaso).rgb;
	vec3 r2 = texture(t_ruido, UV * vec2(0.55, 0.05) + acaso * 1.7).rgb;
	float liso = step(0.5, COLOR.g);
	vec3 c = copia.rgb * mix(clamp(dot(f, vec3(0.45, 0.45, 0.45)) * 2.4, 0.35, 1.5), 1.0, liso) * (0.80 + 0.40 * r.r);
	if (COLOR.r > 0.5 && copia.a >= 0.0) {
		vec2 q = (vec2(UV.x, 1.0 - UV.y) - vec2(3.0, 0.52)) / vec2(6.2, 1.55);
		if (q.x > 0.0 && q.x < 1.0 && q.y > 0.0 && q.y < 1.0) {
			float i = floor(copia.a);
			float k = texture(t_marcas, (vec2(mod(i, 2.0), floor(i * 0.5)) + vec2(q.x, 1.0 - q.y)) / vec2(2.0, 4.0)).r;
			vec3 tinta = dot(copia.rgb, vec3(0.3, 0.6, 0.1)) > 0.34 ? vec3(0.02, 0.05, 0.14) : vec3(0.74, 0.74, 0.72);
			c = mix(c, tinta * (0.85 + 0.3 * r.g), k * (0.94 - 0.35 * smoothstep(0.55, 0.8, r2.r)));
		}
	}
	// ferrugem nas quinas e escorridos de chuva
	float gasto = smoothstep(0.66, 0.86, r.b + liso * 0.05) * 0.75;
	c = mix(c, vec3(0.115, 0.045, 0.020) * (0.7 + r.g), gasto * 0.8);
	c *= 1.0 - 0.38 * smoothstep(0.50, 0.82, r2.g);
	ALBEDO = c;
	NORMAL_MAP = texture(t_normal, uv).rgb;
	NORMAL_MAP_DEPTH = mix(1.0, 0.15, liso);
	ROUGHNESS = mix(clamp(orm.g, 0.35, 0.8), 0.85, gasto);
	SPECULAR = 0.45;
	AO = mix(orm.r, 1.0, liso) * mix(0.62, 1.0, smoothstep(cais - 0.2, cais + 2.0, mundo.y));
	AO_LIGHT_AFFECT = 0.2;
	EMISSION = c * raio + c * refletor * vec3(1.0, 0.76, 0.50) * 1.5 * g_lampada;
}
