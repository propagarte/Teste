// Mancha de sombra no pé de quem não projeta sombra de verdade: sem ela, de dia as pessoas parecem flutuar.
// Fica alongada no rumo contrário ao do sol e some à noite, quando a luz do palco domina.
shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, shadows_disabled, cull_disabled;
global uniform float g_noite;
global uniform vec3 g_sol; // direção de onde vem a luz
varying float forca;

void vertex() {
	vec3 pe = MODEL_MATRIX[3].xyz;
	float d = distance(pe, CAMERA_POSITION_WORLD);
	forca = mix(0.62, 0.30, g_noite) * smoothstep(75.0, 45.0, d);
	if (forca <= 0.0) {
		POSITION = vec4(2.0, 2.0, 2.0, 1.0);
	} else {
		vec2 h = -normalize(g_sol.xz + 1e-4);
		float comp = mix(clamp(1.5 * length(g_sol.xz) / max(g_sol.y, 0.05), 0.5, 2.6), 0.6, g_noite);
		vec2 q = UV - vec2(0.5, 0.12); // o pé fica perto da ponta de cá
		vec2 p = pe.xz + h * q.y * (comp + 0.55) + vec2(-h.y, h.x) * q.x * 0.85;
		POSITION = PROJECTION_MATRIX * (VIEW_MATRIX * vec4(p.x, pe.y + 0.02 + d * 0.0012, p.y, 1.0));
	}
}

void fragment() {
	vec2 q = (UV - vec2(0.5, 0.5)) * 2.0;
	float larg = mix(0.62, 0.95, UV.y);
	float a = smoothstep(1.0, 0.15, length(vec2(q.x / larg, q.y)));
	ALBEDO = vec3(0.012, 0.012, 0.02);
	ALPHA = a * forca * mix(1.0, 0.45, UV.y);
}
