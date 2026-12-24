shader_type spatial;
render_mode cull_disabled, diffuse_lambert;
global uniform float g_vento;
varying vec3 c;
void vertex() {
	vec3 m = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float k = COLOR.a * g_vento;
	VERTEX.z += (sin(TIME * 5.0 + m.x * 2.6 + m.z * 2.1) * 0.075 + sin(TIME * 2.1 + m.x) * 0.05) * k;
	c = COLOR.rgb;
}
void fragment() {
	ALBEDO = c;
	ROUGHNESS = 0.85;
	BACKLIGHT = c * 0.75;
}
