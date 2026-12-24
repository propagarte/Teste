// Pessoas animadas na placa de vídeo: as matrizes dos ossos de cada quadro vêm de uma textura, então mil pessoas custam poucos desenhos.
// INSTANCE_CUSTOM: rgb = cor da camisa, a = animação + fase. COLOR: rgb = cor da calça, a = tom da pele.
#include "res://shaders/clarao.gdshaderinc"
#include "res://shaders/rua.gdshaderinc"
global uniform float g_batida;
uniform sampler2D t_cor : source_color, filter_linear_mipmap, repeat_disable;
uniform sampler2D t_normal : hint_normal, filter_linear_mipmap, repeat_disable;
uniform sampler2D t_ossos : filter_nearest, repeat_disable;
uniform float quadros = 48.0;
uniform float ritmo = 0.25; // voltas da animação por batida
uniform vec2 faixa = vec2(-1.0, 1.0e6); // de que distância até que distância da câmera este nível de detalhe aparece
varying vec3 cima;
varying vec4 baixo;
varying vec3 raio;

mat4 osso(int b, int linha) {
	return transpose(mat4(texelFetch(t_ossos, ivec2(b * 3, linha), 0), texelFetch(t_ossos, ivec2(b * 3 + 1, linha), 0), texelFetch(t_ossos, ivec2(b * 3 + 2, linha), 0), vec4(0.0, 0.0, 0.0, 1.0)));
}

mat4 junta(ivec4 b, vec4 w, int linha) {
#ifdef UM_OSSO
	return osso(w.x >= w.y ? b.x : b.y, linha);
#endif
	mat4 m = osso(b.x, linha) * w.x;
	m += osso(b.y, linha) * w.y;
#ifdef QUATRO_OSSOS
	if (w.z > 0.004) { m += osso(b.z, linha) * w.z; }
	if (w.w > 0.004) { m += osso(b.w, linha) * w.w; }
#else
	m /= max(w.x + w.y, 0.001);
#endif
	return m;
}

void vertex() {
	vec4 c = PROJECTION_MATRIX * (VIEW_MATRIX * vec4(MODEL_MATRIX[3].xyz + vec3(0.0, 0.9, 0.0), 1.0));
	float mx = 1.5 * PROJECTION_MATRIX[0][0];
	float my = 1.5 * abs(PROJECTION_MATRIX[1][1]);
	// a troca de nível é decidida aqui, pessoa por pessoa e com a mesma conta em todos os níveis: ninguém some nem aparece em dobro
	float longe = distance(MODEL_MATRIX[3].xyz + vec3(0.0, 1.0, 0.0), MAIN_CAM_INV_VIEW_MATRIX[3].xyz) * (0.90 + 0.20 * fract(MODEL_MATRIX[3].x * 3.7 + MODEL_MATRIX[3].z * 5.3));
	if (longe < faixa.x || longe >= faixa.y || abs(c.x) > abs(c.w) + mx || abs(c.y) > abs(c.w) + my || c.w < -1.5) { // fora da faixa ou da tela: nem consulta os ossos
		VERTEX = vec3(0.0);
		raio = vec3(0.0);
		cima = vec3(0.0);
		baixo = vec4(0.0);
	} else {
	float anim = floor(INSTANCE_CUSTOM.a);
	float q = fract(g_batida * ritmo + (INSTANCE_CUSTOM.a - anim) * 1.0001) * quadros;
	ivec4 b = ivec4(CUSTOM0 * 255.0 + 0.5);
	int base = int(anim * quadros);
	int f = int(q);
	mat4 m = junta(b, CUSTOM1, base + f);
#ifdef SUAVE
	float k = q - float(f);
	mat4 m2 = junta(b, CUSTOM1, base + (f + 1) % int(quadros));
	m = m * (1.0 - k) + m2 * k;
#endif
	VERTEX = (m * vec4(VERTEX, 1.0)).xyz;
	NORMAL = normalize(mat3(m) * NORMAL);
#ifdef COM_RELEVO
	TANGENT = normalize(mat3(m) * TANGENT);
	BINORMAL = normalize(mat3(m) * BINORMAL);
#endif
	cima = INSTANCE_CUSTOM.rgb;
	baixo = COLOR;
	vec3 pm = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	vec3 nm = normalize(mat3(MODEL_MATRIX) * NORMAL);
	raio = clarao(pm, nm) + luz_rua(pm, nm);
	}
}
