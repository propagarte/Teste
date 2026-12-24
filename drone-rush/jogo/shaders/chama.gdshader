// Jato dos propulsores: brilho que nasce no bocal e some para trás.
shader_type spatial;
render_mode unshaded, blend_add, cull_back, depth_draw_never, shadows_disabled, fog_disabled;
uniform vec3 cor : source_color = vec3(0.25, 0.72, 1.0);
instance uniform float forca = 0.5;
varying float z;
void vertex() {
	z = UV.y;
	VERTEX.xz *= 0.92 + 0.08 * sin(TIME * 61.0 + UV.y * 9.0);
}
void fragment() {
	float b = pow(max(dot(normalize(NORMAL), normalize(VIEW)), 0.0), 1.6);
	float q = pow(1.0 - z, 1.8);
	ALBEDO = mix(cor, vec3(1.0), q * 0.55 * b) * b * q * (0.5 + 2.4 * forca);
	ALPHA = 1.0;
}
