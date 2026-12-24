// Disco de hélice em rotação: borrão com as pontas coloridas.
shader_type spatial;
render_mode cull_disabled, depth_draw_never, shadows_disabled, diffuse_lambert;
uniform vec3 ponta : source_color = vec3(1.0, 0.35, 0.05);
uniform float giro = 1.0;
void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float r = length(p);
	float a = atan(p.y, p.x) + TIME * 17.0;
	float pa = pow(0.5 + 0.5 * cos(a * 3.0), 3.0);
	float m = smoothstep(1.0, 0.97, r) * smoothstep(0.07, 0.12, r);
	float t = smoothstep(0.945, 0.965, r);
	ALBEDO = mix(vec3(0.03), ponta, t);
	ROUGHNESS = 0.4;
	ALPHA = m * giro * (0.10 + 0.26 * pa + t * 0.05);
}
