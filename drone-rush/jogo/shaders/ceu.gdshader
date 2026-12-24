// Céu: espalhamento aproximado, nuvens iluminadas pelo poente, estrelas e lua.
shader_type sky;
render_mode use_half_res_pass;
uniform sampler2D t_ruido : filter_linear_mipmap, repeat_enable;
uniform vec3 sol = vec3(-0.9, 0.17, 0.3);
uniform float noite = 0.0;   // 0 dia, 1 noite
uniform float quente = 1.0;  // 1 poente, 0 manhã clara
uniform vec3 lua = vec3(0.45, 0.50, -0.55);
uniform float energia = 1.0;
uniform vec3 rumo_cidade = vec3(1.0, 0.0, 0.0); // direção do bairro e, no y, a força do clarão no horizonte
uniform float cidade = 0.0;  // clarão do Distrito Neon

float fbm(vec2 p) {
	vec3 a = textureLod(t_ruido, p, 0.0).rgb;
	vec3 b = textureLod(t_ruido, p * 3.1 + 0.37, 0.0).rgb;
	vec3 c = textureLod(t_ruido, p * 9.7 + 0.71, 0.0).rgb;
	return a.r * 0.62 + b.g * 0.27 + c.g * 0.11;
}

vec3 fundo(vec3 d, float cs) {
	float h = max(d.y, 0.0);
	float ar = exp(-h * 3.6);
	float ar2 = exp(-h * 9.0);
	vec3 zen = mix(vec3(0.115, 0.255, 0.56), vec3(0.095, 0.195, 0.42), quente);
	vec3 hor = mix(vec3(0.56, 0.70, 0.84), vec3(0.74, 0.50, 0.40), quente);
	vec3 pert = mix(vec3(0.95, 0.86, 0.70), vec3(1.75, 0.70, 0.19), quente);
	vec3 c = mix(zen, hor, ar * 0.92);
	float lado = pow(max(cs * 0.5 + 0.5, 0.0), 3.5);
	c = mix(c, pert, lado * ar2 * 0.95);
	c += pert * pow(max(cs, 0.0), 7.0) * 0.38 * exp(-h * 2.2);
	c += pert * pow(max(cs, 0.0), 90.0) * 0.85;
	c = mix(c, vec3(0.50, 0.36, 0.43), quente * (1.0 - lado) * smoothstep(0.02, 0.13, h) * exp(-h * 7.0) * 0.75);
	return c;
}

void sky() {
	vec3 d = EYEDIR;
	vec3 s = normalize(sol);
	float cs = dot(d, s);
	vec3 dia = fundo(d, cs);
	vec3 nt = mix(vec3(0.0030, 0.0055, 0.0150), vec3(0.018, 0.017, 0.030), exp(-max(d.y, 0.0) * 5.0));
	nt += vec3(0.055, 0.018, 0.030) * exp(-max(d.y, 0.0) * 9.0) * pow(max(cs * 0.5 + 0.5, 0.0), 2.0);
	float bx = exp(-max(d.y, 0.0) * 4.2);
	nt += mix(vec3(0.115, 0.022, 0.085), vec3(0.016, 0.070, 0.115), 0.5 + 0.5 * sin(atan(d.z, d.x) * 2.0 + 0.6)) * bx * cidade;
	nt += vec3(0.150, 0.040, 0.115) * pow(max(dot(normalize(d.xz + 1e-5), rumo_cidade.xz), 0.0), 7.0) * exp(-max(d.y, 0.0) * 7.0) * rumo_cidade.y;
	vec3 L = normalize(lua);
	float cl = dot(d, L);
	vec3 c = mix(dia, nt, noite);
	if (!AT_CUBEMAP_PASS && !AT_HALF_RES_PASS) {
		// céu e nuvens vêm prontos em meia resolução; aqui entram só os detalhes finos
		vec4 meia = HALF_RES_COLOR;
		c = vec3(0.0);
		c += vec3(24.0, 14.0, 6.0) * smoothstep(0.99985, 0.99994, cs) * (1.0 - noite);
		if (noite > 0.05 && d.y > 0.0) {
			vec3 g = d * 190.0;
			vec3 ig = floor(g);
			float r = fract(sin(dot(ig, vec3(127.1, 311.7, 74.7))) * 43758.5453);
			float br = step(0.9955, r) * smoothstep(0.42, 0.05, length(fract(g) - 0.5)) * (0.4 + 2.2 * fract(r * 917.0));
			c += vec3(0.85, 0.92, 1.0) * br * noite * smoothstep(0.02, 0.25, d.y);
		}
		c += vec3(1.0, 0.96, 0.86) * smoothstep(0.99940, 0.99962, cl) * noite * 1.5;
		COLOR = (meia.rgb + c * (1.0 - meia.a) * step(0.0, d.y)) * energia;
	} else {
	float cobre = 0.0;
	c += vec3(0.10, 0.12, 0.17) * pow(max(cl, 0.0), 220.0) * noite;
	if (d.y > 0.012) {
		vec2 p = d.xz / (d.y + 0.11);
		vec2 u = p * 0.052 + vec2(0.13, 0.41);
		float n = fbm(u + (textureLod(t_ruido, u * 0.6, 0.0).rg - 0.5) * 0.12);
		float cob = smoothstep(0.50, 0.74, n);
		float den = smoothstep(0.50, 0.95, n);
		float prox = fbm(u + normalize(s.xz + 0.001) * 0.022);
		float borda = clamp((n - prox) * 5.0 + 0.55, 0.0, 1.0);
		float hf = smoothstep(0.012, 0.16, d.y);
		vec3 luz = mix(vec3(1.05, 1.0, 0.95), mix(vec3(1.10, 0.52, 0.42), vec3(2.10, 0.86, 0.30), pow(max(cs * 0.5 + 0.5, 0.0), 2.5)), quente);
		vec3 som = mix(vec3(0.42, 0.48, 0.58), vec3(0.27, 0.25, 0.31), quente);
		vec3 nu = mix(som, luz, borda * (1.0 - den * 0.55));
		nu += luz * pow(max(cs, 0.0), 14.0) * (1.0 - den) * 0.9;
		nu = mix(nu, vec3(0.016, 0.018, 0.030) + vec3(0.05, 0.055, 0.07) * borda * pow(max(cl, 0.0), 3.0), noite);
		nu += mix(vec3(0.060, 0.016, 0.055), vec3(0.014, 0.034, 0.060), n) * exp(-d.y * 2.6) * cidade * borda;
		cobre = cob * hf * mix(0.90, 0.62, noite);
		c = mix(c, nu, cobre);
		// cirros finos no alto
		float ci = fbm(vec2(p.x * 0.012 + p.y * 0.006, p.y * 0.060) + 0.77);
		c += luz * smoothstep(0.52, 0.86, ci) * 0.20 * hf * (1.0 - noite) * (1.0 - cob);
	}
	if (d.y < 0.0) {
		vec3 solo = mix(mix(vec3(0.15, 0.16, 0.11), vec3(0.14, 0.105, 0.075), quente), vec3(0.004, 0.005, 0.008), noite);
		c = mix(c, solo, smoothstep(0.0, -0.10, d.y));
	}
	COLOR = c;
	ALPHA = cobre;
	if (AT_CUBEMAP_PASS) { COLOR = c * energia; ALPHA = 1.0; }
	}
}
