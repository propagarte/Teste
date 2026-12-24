// Sombra das árvores: um recorte de duas faces virado para o sol, no lugar de milhares de folhas.
shader_type spatial;
render_mode cull_disabled, unshaded;
uniform sampler2D t_cor : source_color, filter_linear_mipmap, repeat_disable;

void vertex() {
	vec3 o = MODEL_MATRIX[3].xyz;
	float e = length(MODEL_MATRIX[1].xyz);
	vec3 f = normalize(vec3(INV_VIEW_MATRIX[2].x, 0.0, INV_VIEW_MATRIX[2].z) + vec3(0.0001, 0.0, 0.0));
	vec3 r = normalize(cross(vec3(0.0, 1.0, 0.0), f));
	vec3 m = o + (r * VERTEX.x + vec3(0.0, 1.0, 0.0) * VERTEX.y) * e;
	VERTEX = (inverse(MODEL_MATRIX) * vec4(m, 1.0)).xyz;
	UV = (UV + vec2(mod(INSTANCE_CUSTOM.x, 3.0), 1.0 - floor((INSTANCE_CUSTOM.x + 0.5) / 3.0))) * vec2(1.0 / 3.0, 0.5); // três colunas, duas linhas
}

void fragment() {
	ALPHA = texture(t_cor, UV).a;
	ALPHA_SCISSOR_THRESHOLD = 0.40;
}
