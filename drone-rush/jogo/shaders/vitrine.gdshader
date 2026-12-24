// Vitrine: a loja inteira atrás do vidro. A parte inteira de U escolhe o ambiente.
shader_type spatial;
render_mode cull_back, diffuse_lambert, specular_schlick_ggx;
#include "res://shaders/quarto.gdshaderinc"

global uniform float g_lampada;
uniform float brilho = 1.55;
varying vec3 dir;

void vertex() {
	vec3 m = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	vec3 n = normalize(mat3(MODEL_MATRIX) * NORMAL);
	vec3 t = normalize(cross(vec3(0.0, 1.0, 0.0), n));
	vec3 v = m - CAMERA_POSITION_WORLD;
	dir = vec3(dot(v, t), v.y, -dot(v, n));
}

void fragment() {
	int i = int(floor(UV.x));
	vec2 p = vec2(fract(UV.x), 1.0 - UV.y);
	float mip = clamp(log2(max(fwidth(UV.y), 0.0005) * 512.0), 0.0, 7.0);
	vec3 amb = quarto(i, p, normalize(dir), vec3(4.4, 2.87, 4.6), mip);
	ALBEDO = vec3(0.010, 0.013, 0.016);
	ROUGHNESS = 0.05;
	SPECULAR = 0.55;
	EMISSION = amb * brilho * mix(0.35, 1.0, g_lampada);
}
