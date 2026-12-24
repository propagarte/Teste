// Fitas de LED: correm pelas bordas do palco e pelos raios da roda-gigante.
shader_type spatial;
render_mode unshaded;
global uniform float g_batida;
global uniform float g_noite;
uniform float modo = 0.0;
varying vec3 l;
void vertex() { l = VERTEX; }
vec3 matiz(float h) { return clamp(abs(fract(h + vec3(0.0, 0.667, 0.333)) * 6.0 - 3.0) - 1.0, 0.0, 1.0); }
void fragment() {
	float a = atan(l.y, l.x) / TAU;
	float r = length(l.xy);
	float f = modo < 0.5 ? l.x * 0.035 + l.z * 0.03 - g_batida * 0.125 : a * 2.0 + r * 0.05 - g_batida * 0.0625;
	vec3 c = mix(matiz(f), vec3(1.0, 0.45, 0.75), 0.18);
	float p = 0.55 + 0.45 * sin((modo < 0.5 ? l.x * 1.3 : r * 1.1 + a * 25.0) - g_batida * PI);
	ALBEDO = c * p * mix(0.7, 2.6, g_noite);
}
