// Reflexo das ruas: panoramas fotografados dentro do próprio jogo, em 65 pontos, corrigidos pela posição (os prédios ficam no lugar certo).
// O alfa guarda onde há construção; onde é céu, vale o reflexo do céu de verdade.
uniform sampler2DArray t_pano : filter_linear_mipmap, repeat_enable;
uniform float tem_pano = 0.0;
uniform vec4 nos[90]; // x, z do ponto e camada, por [direção da rua, linha, posição]
const float LINHAS[5] = {-113.0, -62.0, 0.0, 62.0, 113.0};
const float POS[9] = {-113.0, -88.0, -62.0, -31.0, 0.0, 31.0, 62.0, 88.0, 113.0};
const float LARG_E[5] = {8.0, 8.2, 13.2, 8.2, 8.0};
const float LARG_N[5] = {8.0, 8.2, 12.2, 8.2, 8.0};

vec4 _pano(vec3 d, float camada, float mip) {
	vec2 q = vec2(atan(d.z, d.x) * 0.15915494 + 0.5, 1.0 - sqrt(clamp(asin(clamp(d.y, 0.0, 1.0)) * 0.63661977, 0.0, 1.0)));
	q.y = clamp(q.y, 0.02, 0.985);
	vec4 c = textureLod(t_pano, vec3(q, camada), mip);
	c.rgb *= c.rgb * 6.0;
	return c;
}

int _linha(float v) {
	return v < -87.5 ? 0 : (v < -31.0 ? 1 : (v < 31.0 ? 2 : (v < 87.5 ? 3 : 4)));
}

vec4 _rua(int dir, int l, float eixo, float ao_longo, vec3 p, vec3 r, float larg, float mip) {
	int i = 0;
	for (int k = 1; k < 8; k++) { if (ao_longo > POS[k]) { i = k; } }
	float t = clamp((ao_longo - POS[i]) / (POS[i + 1] - POS[i]), 0.0, 1.0);
	// o raio anda até a linha das fachadas (ou até o fim da rua)
	float rt = dir == 0 ? r.z : r.x;
	float pt = (dir == 0 ? p.z : p.x) - eixo;
	float d = min((sign(rt) * larg - pt) / (abs(rt) > 0.002 ? rt : 0.002), 140.0);
	vec3 h = p + r * max(d, 0.5);
	vec4 a = nos[dir * 45 + l * 9 + i];
	vec4 b = nos[dir * 45 + l * 9 + i + 1];
	vec4 ca = _pano(normalize(h - vec3(a.x, 1.7, a.y)), a.z, mip);
	vec4 cb = _pano(normalize(h - vec3(b.x, 1.7, b.y)), b.z, mip);
	return mix(ca, cb, smoothstep(0.2, 0.8, t));
}

// p: posição relativa ao centro do distrito; r: direção refletida
vec4 reflexo(vec3 p, vec3 r, float mip) {
	r.y = max(r.y, 0.01);
	r = normalize(r);
	int le = _linha(p.z);
	int ln = _linha(p.x);
	float de = abs(p.z - LINHAS[le]) / LARG_E[le];
	float dn = abs(p.x - LINHAS[ln]) / LARG_N[ln];
	float k = smoothstep(-0.18, 0.18, de - dn); // 0: rua leste-oeste, 1: rua norte-sul
	vec4 c = vec4(0.0);
	if (k < 0.999) { c += _rua(0, le, LINHAS[le], p.x, p, r, LARG_E[le], mip) * (1.0 - k); }
	if (k > 0.001) { c += _rua(1, ln, LINHAS[ln], p.z, p, r, LARG_N[ln], mip) * k; }
	return c;
}
