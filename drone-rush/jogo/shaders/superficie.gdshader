// Superfícies do mundo: PBR com luz pré-calculada (céu + lâmpadas), tinta por instância e desgaste.
shader_type spatial;
render_mode cull_back, diffuse_lambert, specular_schlick_ggx;
#include "res://shaders/clarao.gdshaderinc"

global uniform float g_lampada;
uniform sampler2D t_cor : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D t_normal : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D t_orm : hint_default_white, filter_linear_mipmap, repeat_enable;
uniform sampler2D t_luz : hint_default_white, filter_linear_mipmap, repeat_disable;
uniform sampler2D t_ruido : hint_default_white, filter_linear_mipmap, repeat_enable;
uniform vec2 metros = vec2(1.0);
uniform vec3 cor : source_color = vec3(1.0);
uniform int tingir = 0; // 0 fixa, 1 parede, 2 esquadria
uniform float usa_luz = 0.0;
uniform float luz_neon = 0.0; // atlas do Distrito Neon: alfa = céu, RGB = luz colorida
uniform float metalico = 0.0;
uniform float rugosidade = 1.0;
uniform float relevo = 1.0;
uniform float sujeira = 0.0;
uniform float verniz = 0.0;
uniform vec3 emissao : source_color = vec3(0.0);
uniform float emissao_noite = 0.0;
uniform float usa_cor_vertice = 0.0;
uniform float patio = 0.0; // Porto Azul: a luz dos refletores vem do mapa do chão
uniform sampler2D t_patio : hint_default_black, filter_linear, repeat_disable;
uniform vec4 area_patio = vec4(40.0, 160.0, 420.0, 300.0);
instance uniform vec3 cor_parede : source_color, instance_index(0) = vec3(1.0);
instance uniform vec3 cor_tinta : source_color, instance_index(1) = vec3(1.0);
instance uniform float lampada : instance_index(2) = 1.0;

varying vec3 mundo;
varying vec3 raio;
varying float refletor;

void vertex() {
	mundo = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	vec3 n = normalize(mat3(MODEL_MATRIX) * NORMAL);
	raio = clarao(mundo, n);
	refletor = 0.0;
	if (patio > 0.0) {
		float l = textureLod(t_patio, (mundo.xz - area_patio.xy) / area_patio.zw, 0.0).g;
		refletor = l * l * smoothstep(46.0, 14.0, mundo.y) * (0.62 + 0.38 * n.y) * patio;
	}
}

void fragment() {
	vec2 uv = UV / metros;
	vec3 c = texture(t_cor, uv).rgb;
	vec3 orm = texture(t_orm, uv).rgb;
	vec3 tinta = tingir == 1 ? cor_parede : (tingir == 2 ? cor_tinta * 1.45 : vec3(1.0));
	c *= cor * tinta;
	c *= mix(vec3(1.0), COLOR.rgb, usa_cor_vertice);
	float rug = orm.g * rugosidade;
	vec4 atlas = texture(t_luz, UV2);
	atlas *= atlas;
	vec2 luz = mix(mix(vec2(1.0, 0.0), atlas.rg, usa_luz), vec2(atlas.a, 0.0), luz_neon);
	vec3 neon = atlas.rgb * luz_neon;
	if (sujeira > 0.0) {
		// escorridos e umidade: mais fortes perto do chão e onde a luz não chega
		vec3 r = texture(t_ruido, vec2((mundo.x + mundo.z) * 0.11, mundo.y * 0.035)).rgb;
		vec3 r2 = texture(t_ruido, (mundo.xy + mundo.zz) * 0.045).rgb;
		float pe = smoothstep(1.7, 0.1, mundo.y) * (0.35 + r.g);
		float s = clamp(smoothstep(0.55, 0.9, r.r) * 0.55 + pe * 0.6 + (1.0 - luz.r) * 0.25, 0.0, 1.0) * sujeira;
		c = mix(c, c * vec3(0.50, 0.46, 0.38), s);
		c *= 0.90 + 0.2 * r2.b;
	}
	ALBEDO = c;
	NORMAL_MAP = texture(t_normal, uv).rgb;
	NORMAL_MAP_DEPTH = relevo;
	ROUGHNESS = clamp(rug, 0.04, 1.0);
	METALLIC = metalico;
	SPECULAR = 0.5 * smoothstep(0.02, 0.5, luz.r + luz.g * 0.3 + neon.r + neon.b);
	AO = min(orm.r, 1.0) * luz.r;
	AO_LIGHT_AFFECT = 0.15;
	CLEARCOAT = verniz;
	CLEARCOAT_ROUGHNESS = 0.08;
	EMISSION = c * luz.g * vec3(1.0, 0.60, 0.27) * 1.9 * mix(0.30, 1.0, g_lampada) * lampada;
	EMISSION += c * neon * 3.2 * mix(0.25, 1.0, g_lampada);
	EMISSION += emissao * mix(1.0, g_lampada, emissao_noite) + c * raio * luz.r + c * refletor * vec3(1.0, 0.74, 0.46) * g_lampada;
}
