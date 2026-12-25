// O brilho da lanterna do telefone de quem está com o braço no alto: um clarão por pessoa, preso à mão, visível de longe à noite.
shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
#include "res://shaders/gesto.gdshaderinc"
global uniform float g_noite;
uniform vec3 ponto;      // onde o telefone fica no corpo em repouso
uniform int osso_mao = 0;
varying float forca;

void vertex() {
	vec3 pe = MODEL_MATRIX[3].xyz;
	vec4 g = gesto(INSTANCE_CUSTOM.a, pe.xz);
	float acesa = g.x == 11.0 ? g.z : (g.y == 11.0 ? 1.0 - g.z : 0.0);
	acesa *= mix(0.25, 1.0, g_noite);
	if (acesa < 0.02) {
		POSITION = vec4(2.0, 2.0, 2.0, 1.0);
		forca = 0.0;
	} else {
		float q = g.w * quadros;
		int l = int(g.x == 11.0 ? g.x : g.y) * int(quadros);
		int f = int(q);
		vec3 a = (osso(osso_mao, l + f) * vec4(ponto, 1.0)).xyz;
		vec3 b = (osso(osso_mao, l + (f + 1) % int(quadros)) * vec4(ponto, 1.0)).xyz;
		vec4 p = VIEW_MATRIX * (MODEL_MATRIX * vec4(mix(a, b, q - float(f)), 1.0));
		float d = length(p.xyz);
		// a luz sai pelas costas do aparelho, virada para o palco
		vec3 frente = normalize((VIEW_MATRIX * vec4(normalize(MODEL_MATRIX[2].xyz), 0.0)).xyz);
		float vira = dot(frente, -p.xyz / max(d, 0.001));
		forca = acesa * mix(0.22, 1.0, smoothstep(-0.2, 0.7, vira)) * smoothstep(260.0, 160.0, d);
		float tam = max(0.20, d * 0.0075) * (0.75 + 0.25 * vira);
		p.xy += VERTEX.xy * tam;
		p.xyz -= p.xyz / max(d, 0.001) * 0.04;
		POSITION = PROJECTION_MATRIX * p;
	}
}

void fragment() {
	vec2 q = (UV - 0.5) * 2.0;
	float r = length(q);
	float nucleo = exp(-r * r * 26.0) * 1.5;
	float halo = pow(max(0.0, 1.0 - r), 2.5) * 0.32;
	float risco = exp(-abs(q.y) * 30.0) * max(0.0, 1.0 - abs(q.x)) * 0.30;
	ALBEDO = vec3(0.86, 0.93, 1.0) * (nucleo + halo + risco) * forca * 1.7;
}
