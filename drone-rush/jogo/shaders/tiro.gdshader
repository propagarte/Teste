// Tiro de energia: traço brilhante sempre de frente para a câmera, ao longo do eixo Z da instância.
shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled;
varying vec3 cor;

void vertex() {
	vec3 c = MODEL_MATRIX[3].xyz;
	vec3 e = normalize(MODEL_MATRIX[2].xyz);
	vec3 l = normalize(cross(e, CAMERA_POSITION_WORLD - c));
	vec3 w = c + e * VERTEX.y * 2.6 + l * VERTEX.x * (0.30 + 0.004 * distance(c, CAMERA_POSITION_WORLD)) * INSTANCE_CUSTOM.x;
	VERTEX = (inverse(MODEL_MATRIX) * vec4(w, 1.0)).xyz;
	cor = COLOR.rgb;
}

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float m = exp(-p.x * p.x * 26.0) * (1.0 - smoothstep(0.35, 1.0, abs(p.y)));
	float h = exp(-p.x * p.x * 5.0) * (1.0 - abs(p.y));
	ALBEDO = vec3(1.0) * m * 1.6 + cor * h * 1.3;
}
