// Que gesto cada pessoa faz agora. a < 20: sempre a mesma animação. De 20 em diante: um repertório de quatro gestos, trocados de tempos em tempos
// em momentos diferentes para cada pessoa, sempre no fim de uma volta da animação.
global uniform float g_batida;
uniform sampler2D t_ossos : filter_nearest, repeat_disable;
uniform float quadros = 48.0;
uniform float ritmo = 0.25; // voltas da animação por batida
const int REP[24] = int[](0, 10, 1, 2,  4, 1, 5, 10,  6, 13, 4, 10,  7, 14, 7, 6,  3, 11, 11, 3,  10, 12, 2, 0);

mat4 osso(int b, int linha) {
	return transpose(mat4(texelFetch(t_ossos, ivec2(b * 3, linha), 0), texelFetch(t_ossos, ivec2(b * 3 + 1, linha), 0), texelFetch(t_ossos, ivec2(b * 3 + 2, linha), 0), vec4(0.0, 0.0, 0.0, 1.0)));
}

float sorteio(vec2 p) {
	return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453);
}

// x = gesto de agora, y = gesto anterior, z = quanto o de agora já tomou conta, w = ponto da volta (0 a 1)
vec4 gesto(float a, vec2 pe) {
	float anim = floor(a);
	float v = g_batida * ritmo + (a - anim) * 1.0001;
	if (anim < 19.5) {
		return vec4(anim, anim, 1.0, fract(v));
	}
	int r = (int(anim) - 20) * 4;
	float s = sorteio(floor(pe * 50.0));
	float n = anim > 22.5 && anim < 24.5 ? 5.0 : 2.0; // conversa e telefone duram mais
	float c = floor(v) + floor(s * 97.0);
	float k = floor(c / n);
	int g1 = REP[r + int(sorteio(vec2(k, s * 31.0)) * 3.999)];
	int g0 = REP[r + int(sorteio(vec2(k - 1.0, s * 31.0)) * 3.999)];
	float w = c - k * n < 0.5 ? smoothstep(0.0, 0.17, fract(v)) : 1.0;
	return vec4(float(g1), float(g0), w, fract(v));
}
