// Vidraça: reflete o céu e acende por dentro à noite. A "sala" é simulada, sem custo de geometria.
shader_type spatial;
render_mode cull_disabled;

global uniform float g_lampada;
uniform sampler2D t_ruido : filter_linear_mipmap, repeat_enable;
instance uniform float lampada : instance_index(2) = 1.0;
varying vec3 mundo;

void vertex() {
	mundo = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 p = floor((mundo.xz + mundo.y * 0.31) * 3.1);
	float v = fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453);
	vec3 n = texture(t_ruido, mundo.xy * 0.35 + mundo.zz * 0.35).rgb;
	float casa = fract(sin(dot(floor(NODE_POSITION_WORLD.xz), vec2(3.17, 7.31))) * 971.3);
	float acesa = step(0.30, casa);
	NORMAL = normalize(NORMAL + (n - 0.5) * 0.05);
	ALBEDO = vec3(0.012, 0.016, 0.018);
	ROUGHNESS = 0.05 + 0.10 * n.g;
	METALLIC = 0.0;
	SPECULAR = 0.9;
	vec3 sala = vec3(1.0, 0.58, 0.24) * (0.45 + 0.7 * n.r + 0.12 * v);
	EMISSION = sala * acesa * lampada * mix(0.10, 1.35, g_lampada);
	ALPHA = 0.90;
}
