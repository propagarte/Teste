// Árvores distantes: um plano por árvore com cor e normal renderizadas no Blender.
shader_type spatial;
render_mode cull_disabled, diffuse_lambert, specular_disabled, alpha_to_coverage;
uniform sampler2D t_cor : source_color, filter_linear_mipmap, repeat_disable;
uniform sampler2D t_normal : filter_linear_mipmap, repeat_disable;
varying float tom;

void vertex() {
	vec3 o = MODEL_MATRIX[3].xyz;
	float e = length(MODEL_MATRIX[1].xyz);
	vec3 f = normalize(vec3(CAMERA_POSITION_WORLD.x - o.x, 0.001, CAMERA_POSITION_WORLD.z - o.z));
	vec3 r = normalize(cross(vec3(0.0, 1.0, 0.0), f));
	vec3 m = o + (r * VERTEX.x + vec3(0.0, 1.0, 0.0) * VERTEX.y) * e;
	VERTEX = (inverse(MODEL_MATRIX) * vec4(m, 1.0)).xyz;
	NORMAL = normalize((inverse(MODEL_MATRIX) * vec4(f, 0.0)).xyz);
	UV = (UV + vec2(mod(INSTANCE_CUSTOM.x, 3.0), 1.0 - floor((INSTANCE_CUSTOM.x + 0.5) / 3.0))) * vec2(1.0 / 3.0, 0.5); // três colunas, duas linhas
	tom = INSTANCE_CUSTOM.y;
}

void fragment() {
	vec4 c = texture(t_cor, UV);
	vec3 n = texture(t_normal, UV).rgb * 2.0 - 1.0;
	NORMAL = normalize(vec3(n.xy, max(n.z, 0.15)) + vec3(0.0, 0.25, 0.0));
	ALBEDO = c.rgb * (0.72 + 0.5 * tom);
	BACKLIGHT = c.rgb * 0.45;
	ROUGHNESS = 1.0;
	ALPHA = c.a;
	ALPHA_SCISSOR_THRESHOLD = 0.35;
	ALPHA_ANTIALIASING_EDGE = 0.25;
	ALPHA_TEXTURE_COORDINATE = UV * vec2(1536.0, 1024.0);
}
