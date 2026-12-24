// Letreiros do atlas: aceso, com pequenas falhas elétricas em alguns.
shader_type spatial;
render_mode unshaded, cull_back;
global uniform float g_lampada;
uniform sampler2D t_atlas : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform float brilho = 3.4;
varying flat float f;

void vertex() {
	vec3 c = floor((MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz * 0.13);
	float s = fract(sin(dot(c, vec3(12.99, 78.23, 37.72))) * 4375.5);
	float t = TIME * (3.0 + s * 5.0) + s * 90.0;
	float pisca = step(0.93, s) * step(0.86, fract(sin(floor(t * 2.7)) * 437.5));
	f = (1.0 - 0.75 * pisca) * (0.97 + 0.03 * sin(TIME * 47.0 + s * 20.0));
}

void fragment() {
	vec3 c = texture(t_atlas, UV).rgb;
	float l = max(c.r, max(c.g, c.b));
	ALBEDO = c * (0.55 + brilho * l * l) * f * mix(0.42, 1.0, g_lampada);
}
