// Estouro de brilho ao pegar moeda ou carga: um clarão em estrela, um anel que abre e cintilas que rodopiam. Uma malha só, animada pela idade.
shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
instance uniform float idade = 1.0; // 0 = acabou de pegar, 1 = sumiu
instance uniform vec3 cor : source_color = vec3(1.0, 0.72, 0.22);
varying float forca;
varying flat float tipo;

void vertex() {
	float s = UV2.x;
	tipo = UV2.y;
	float t = idade;
	vec3 c = vec3(0.0);
	float tam = 0.0;
	float gira = 0.0;
	if (tipo < 0.5) { // cintila
		float a = t * (2.6 + 2.0 * s) * (s > 0.5 ? 1.0 : -1.0);
		vec3 d = vec3(NORMAL.x * cos(a) - NORMAL.z * sin(a), NORMAL.y, NORMAL.x * sin(a) + NORMAL.z * cos(a));
		c = d * (0.25 + 1.35 * (1.0 - exp(-t * 4.5)) * (0.55 + 0.6 * s));
		c.y += 0.55 * t - 0.7 * t * t;
		float pisca = 0.65 + 0.35 * sin(t * 40.0 + s * 60.0);
		tam = (0.075 + 0.085 * fract(s * 7.3)) * pisca * smoothstep(0.0, 0.06, t) * (1.0 - smoothstep(0.45 + 0.4 * s, 1.0, t));
		gira = s * 3.0 + t * 2.0;
		forca = 1.6;
	} else if (tipo < 1.5) { // clarão
		tam = 0.95 * smoothstep(0.0, 0.05, t) * (1.0 - smoothstep(0.05, 0.42, t));
		gira = t * 1.6;
		forca = 1.7;
	} else { // anel
		tam = 0.25 + 1.35 * (1.0 - exp(-t * 6.0));
		forca = 0.8 * (1.0 - smoothstep(0.08, 0.5, t));
	}
	if (idade >= 1.0 || tam * forca < 0.001) {
		POSITION = vec4(2.0, 2.0, 2.0, 1.0);
	} else {
		vec4 p = VIEW_MATRIX * (MODEL_MATRIX * vec4(c, 1.0));
		vec2 q = VERTEX.xy * tam;
		p.xy += vec2(q.x * cos(gira) - q.y * sin(gira), q.x * sin(gira) + q.y * cos(gira));
		POSITION = PROJECTION_MATRIX * p;
	}
}

void fragment() {
	vec2 q = (UV - 0.5) * 2.0;
	float r = length(q);
	float v;
	if (tipo > 1.5) {
		v = smoothstep(0.62, 0.86, r) * smoothstep(1.0, 0.88, r) * 0.8;
	} else {
		// estrela de quatro pontas
		vec2 a = abs(q);
		v = max(0.0, 1.0 - r) * (0.055 / (a.x * a.y * 9.0 + 0.045 + r * 0.10)) + exp(-r * r * 22.0);
		v *= max(0.0, 1.0 - r);
	}
	ALBEDO = mix(cor, vec3(1.0), clamp(v * 0.55 - 0.25, 0.0, 0.8)) * v * forca;
}
