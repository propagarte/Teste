// Terreno: cinco camadas por bairro em array de texturas, misturadas pela altura (a grama nasce nas juntas das pedras).
shader_type spatial;
render_mode diffuse_lambert, specular_schlick_ggx;
#include "res://shaders/clarao.gdshaderinc"

global uniform float g_lampada;
uniform sampler2DArray t_cor : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2DArray t_normal : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2DArray t_orm : filter_linear_mipmap, repeat_enable;
uniform sampler2D t_mapa : filter_linear_mipmap, repeat_disable;
uniform sampler2D t_luz : filter_linear_mipmap, repeat_disable;
uniform sampler2D t_ruido : filter_linear_mipmap, repeat_enable;
uniform vec4 area = vec4(-160.0, -480.0, 640.0, 640.0);
uniform float agua = -1.7;
uniform int camada_r = 1; // que textura cada canal do mapa usa
uniform int camada_g = 2;
uniform vec3 tom_areia = vec3(1.0);
uniform vec3 fundo = vec3(0.03, 0.045, 0.035);
varying vec3 mundo;
varying vec3 raio;

const float METROS[7] = {2.2, 2.2, 1.8, 1.5, 1.7, 2.7, 3.0};

void vertex() {
	mundo = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	raio = clarao(mundo, NORMAL);
	TANGENT = vec3(1.0, 0.0, 0.0);
	BINORMAL = vec3(0.0, 0.0, 1.0);
}

void fragment() {
	vec2 q = (mundo.xz - area.xy) / area.zw;
	vec4 m = texture(t_mapa, q);
	float w[5];
	w[1] = m.r; w[2] = m.g; w[3] = m.b; w[4] = m.a;
	w[0] = max(0.0, 1.0 - m.r - m.g - m.b - m.a);
	int a = 0; int b = 1;
	if (w[1] > w[0]) { a = 1; b = 0; }
	for (int i = 2; i < 5; i++) {
		if (w[i] > w[a]) { b = a; a = i; } else if (w[i] > w[b]) { b = i; }
	}
	float wa = w[a];
	float wb = w[b];
	a = a == 1 ? camada_r : (a == 2 ? camada_g : a);
	b = b == 1 ? camada_r : (b == 2 ? camada_g : b);
	vec2 xz = mundo.xz;
	vec2 gx = dFdx(xz) / 2.0; // derivadas contínuas: a troca de camada não pode mudar o mip
	vec2 gy = dFdy(xz) / 2.0;
	vec3 r = texture(t_ruido, xz * 0.021).rgb;
	vec3 ua = vec3(xz / METROS[a], float(a));
	vec3 oa = textureGrad(t_orm, ua, gx, gy).rgb;
	vec3 c = textureGrad(t_cor, ua, gx, gy).rgb;
	vec3 n = textureGrad(t_normal, ua, gx, gy).rgb;
	float ca = a == 4 ? 1.0 : 0.0;
	if (wb > 0.02) {
		vec3 ub = vec3(xz / METROS[b], float(b));
		vec3 ob = textureGrad(t_orm, ub, gx, gy).rgb;
		float ha = wa + oa.b * 0.55;
		float hb = wb + ob.b * 0.55;
		float k = smoothstep(-0.10, 0.10, hb - ha);
		c = mix(c, textureGrad(t_cor, ub, gx, gy).rgb, k);
		n = mix(n, textureGrad(t_normal, ub, gx, gy).rgb, k);
		oa = mix(oa, ob, k);
		ca = mix(ca, b == 4 ? 1.0 : 0.0, k);
	}
	vec2 l = texture(t_luz, q).rg;
	l.g *= l.g;
	c *= (0.72 + 0.56 * r.r) * mix(vec3(1.0), tom_areia, ca);
	if (a == 5) { // juntas entre as placas de concreto do cais
		vec2 j = (0.5 - abs(fract(xz / 6.0) - 0.5)) * 6.0;
		float l = 0.012 + length(gx + gy) * 1.4;
		c *= 1.0 - 0.36 * smoothstep(l * 1.6, l * 0.5, min(j.x, j.y)) * smoothstep(0.35, 0.05, l) * smoothstep(0.5, 0.9, wa);
	}
	if (a == 0) { c = mix(c * vec3(0.80, 1.06, 0.72), c * vec3(1.18, 1.08, 0.70), smoothstep(0.55, 0.9, r.b)); }
	// margem molhada
	float mol = smoothstep(agua + 0.75, agua + 0.12, mundo.y + (r.g - 0.5) * 0.3);
	c *= mix(1.0, 0.45, mol);
	c = mix(c, fundo, smoothstep(agua, agua - 1.6, mundo.y));
	ALBEDO = c;
	NORMAL_MAP = n;
	NORMAL_MAP_DEPTH = 0.85;
	ROUGHNESS = mix(oa.g, 0.22, mol * 0.8);
	SPECULAR = 0.42;
	AO = oa.r * l.r;
	AO_LIGHT_AFFECT = 0.1;
	EMISSION = c * l.g * vec3(1.0, 0.60, 0.27) * 1.7 * g_lampada + c * raio * l.r;
}
