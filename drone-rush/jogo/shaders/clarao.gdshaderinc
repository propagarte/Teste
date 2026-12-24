// Clarão dos fogos: uma conta por vértice no lugar de uma lâmpada de 130 m. A quantidade de luzes não muda, então nada precisa ser recompilado no meio do voo.
global uniform vec4 g_clarao; // posição e força
global uniform vec4 g_clarao_cor;

vec3 clarao(vec3 p, vec3 n) {
	vec3 d = g_clarao.xyz - p;
	float r = length(d);
	return g_clarao_cor.rgb * (g_clarao.w * (0.25 + 0.75 * max(dot(n, d / r), 0.0)) / (1.0 + r * r * 0.0011));
}
