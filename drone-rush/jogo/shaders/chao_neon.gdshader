// Asfalto e calçada do Distrito Neon depois da chuva: poças, faixas pintadas, luz colorida dos letreiros e reflexo das fachadas.
shader_type spatial;
render_mode diffuse_lambert, specular_schlick_ggx, specular_occlusion_disabled; // o motor apagaria o reflexo onde a luz ambiente é pouca
#include "res://shaders/clarao.gdshaderinc"
#include "res://shaders/reflexo.gdshaderinc"

global uniform float g_lampada;
global uniform float g_noite;
uniform sampler2D t_cor : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D t_normal : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D t_orm : filter_linear_mipmap, repeat_enable;
uniform sampler2D t_cor2 : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D t_mapa : filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D t_luz : filter_linear_mipmap, repeat_disable;
uniform sampler2D t_onda : hint_normal, filter_linear_mipmap, repeat_enable;
uniform vec3 centro = vec3(290.0, 0.0, -300.0);
uniform float meia = 120.0;
uniform float metros = 3.0;
uniform float calcada = 0.0;
varying vec3 mundo;
varying vec3 raio;

void vertex() {
	mundo = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	raio = clarao(mundo, vec3(0.0, 1.0, 0.0));
	TANGENT = vec3(1.0, 0.0, 0.0);
	BINORMAL = vec3(0.0, 0.0, 1.0);
}

void fragment() {
	vec3 p = mundo - centro;
	vec2 q = p.xz / (2.0 * meia) + 0.5;
	vec4 m = texture(t_mapa, q);
	vec4 l = texture(t_luz, q);
	l *= l;
	vec2 uv = mundo.xz / metros;
	vec3 c = texture(t_cor, uv).rgb;
	vec3 orm = texture(t_orm, uv).rgb;
	vec3 n = texture(t_normal, uv).rgb * 2.0 - 1.0;
	float poca = m.b;
	if (calcada < 0.5) {
		vec3 c2 = texture(t_cor2, mundo.xz / 4.1).rgb;
		c = mix(c, c2, smoothstep(0.45, 0.75, m.a));
		float w = fwidth(q.x) * 2048.0;
		float f = mix(smoothstep(0.42, 0.58, m.r), m.r, clamp(w * 0.5, 0.0, 1.0));
		f *= 0.62 + 0.38 * smoothstep(0.25, 0.6, orm.g * orm.r + 0.2 - m.a * 0.35);
		c = mix(c, mix(vec3(0.62, 0.62, 0.60), vec3(0.70, 0.45, 0.06), m.g), f * 0.85);
	} else {
		poca = smoothstep(0.35, 1.0, poca) * 0.7;
		c *= 0.75 + 0.4 * m.a;
	}
	// molhado: escurece e alisa; a poça cobre os grãos do asfalto
	float cobre = smoothstep(0.0, 0.30, poca - 0.32 + (0.5 - orm.g) * 0.25);
	c *= mix(calcada > 0.5 ? 0.72 : 0.62, 0.36, cobre);
	vec2 on = (texture(t_onda, mundo.xz * 0.35 + TIME * vec2(0.012, 0.009)).rg * 2.0 - 1.0) * 0.012;
	vec2 g = mix(n.xy * (calcada > 0.5 ? 0.30 : 0.42), on, cobre);
	vec3 N = normalize(vec3(g.x, 1.0, g.y));
	vec3 V = normalize(mundo - CAMERA_POSITION_WORLD);
	float rug = mix(calcada > 0.5 ? 0.34 : 0.26, 0.035, cobre);
	float noite = mix(0.10, 1.0, g_noite) * mix(0.35, 1.0, g_lampada);
	if (tem_pano > 0.5) {
		vec3 N2 = normalize(vec3(g.x * 0.55, 1.0, g.y * 0.55)); // o borrão vertical do piso molhado vem do relevo, não de amostras extras
		vec4 r = reflexo(p, reflect(V, N2), rug * 8.0);
		vec3 dia = vec3(0.30, 0.26, 0.26) * (1.0 - g_noite);
		RADIANCE = vec4(r.rgb * noite * 1.7 + dia * r.a, r.a);
	}
	ALBEDO = c;
	NORMAL = normalize((VIEW_MATRIX * vec4(N, 0.0)).xyz);
	ROUGHNESS = rug;
	SPECULAR = mix(0.55, 0.75, cobre);
	AO = l.a;
	AO_LIGHT_AFFECT = 0.1;
	EMISSION = (c + 0.012) * (l.rgb * 2.0) * 3.4 * mix(0.30, 1.0, g_lampada) + c * raio * l.a;
}
