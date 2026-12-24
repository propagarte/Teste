// Cômodo com fundo falso: um raio contra a caixa do quarto, lido de uma imagem do ambiente fotografado de frente.
uniform sampler2D t_quartos : source_color, filter_linear_mipmap, repeat_disable;

// p = posição no vão (0..1, y para cima), d = direção do olhar no espaço da parede (x direita, y cima, z para dentro), t = tamanho do cômodo
vec3 quarto(int i, vec2 p, vec3 d, vec3 t, float mip) {
	vec3 r = d / t;
	r.z = max(r.z, 0.02);
	vec2 k = (step(0.0, r.xy) - p) / (r.xy + vec2(1e-5) * sign(r.xy + vec2(1e-6)));
	float h = min(min(k.x, k.y), 1.0 / r.z);
	vec2 q = 0.5 + (p + r.xy * h - 0.5) / (1.0 + r.z * h);
	q.y = 1.0 - q.y;
	q = (clamp(q, 0.01, 0.99) + vec2(float(i % 4), float(i / 4))) * 0.25;
	return textureLod(t_quartos, q, mip).rgb;
}

float acaso(vec2 p) {
	p = fract(p * vec2(0.1031, 0.1030) + 0.137);
	p += dot(p, p.yx + 33.33);
	return fract((p.x + p.y) * p.x * 43.7);
}
