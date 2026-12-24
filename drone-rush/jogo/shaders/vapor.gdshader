// Vapor que sai dos bueiros, tingido pelos letreiros da rua.
shader_type spatial;
render_mode unshaded, blend_mix, cull_disabled, depth_draw_never, shadows_disabled;
global uniform float g_noite;
uniform sampler2D t_ruido : filter_linear_mipmap, repeat_enable;
instance uniform vec3 cor : source_color = vec3(0.8, 0.5, 0.7);

void vertex() {
	vec3 o = MODEL_MATRIX[3].xyz;
	vec3 f = CAMERA_POSITION_WORLD - o;
	f.y = 0.0;
	f = normalize(f + vec3(0.0001));
	vec3 l = vec3(f.z, 0.0, -f.x);
	VERTEX = l * VERTEX.x + vec3(0.0, VERTEX.y, 0.0) + vec3(0.6, 0.0, 0.3) * pow(1.0 - UV.y, 2.0);
}

void fragment() {
	float h = 1.0 - UV.y;
	float x = UV.x * 2.0 - 1.0;
	float w = 0.22 + 0.62 * h;
	float n = textureLod(t_ruido, vec2(UV.x * 0.11, UV.y * 0.15 + TIME * 0.030), 2.0).r * 0.6 + textureLod(t_ruido, vec2(UV.x * 0.22 + TIME * 0.006, UV.y * 0.30 + TIME * 0.052), 2.0).r * 0.4;
	float a = smoothstep(w, 0.0, abs(x)) * smoothstep(0.30, 0.78, n) * smoothstep(0.0, 0.08, h) * pow(1.0 - h, 1.3);
	ALBEDO = mix(vec3(0.62, 0.60, 0.60), cor * 0.55 + 0.05, g_noite);
	ALPHA = a * 0.34;
}
