// Copas: recorte suave, luz atravessando as folhas e vento em duas escalas.
shader_type spatial;
render_mode cull_disabled, diffuse_lambert, specular_schlick_ggx, alpha_to_coverage;
global uniform float g_vento;
global uniform float g_lampada;
global uniform vec3 g_drone;
uniform sampler2D t_cor : source_color, filter_linear_mipmap, repeat_disable;
uniform sampler2D t_normal : hint_normal, filter_linear_mipmap, repeat_disable;
uniform float corte = 0.42;
varying vec3 vcor;

void vertex() {
	vec3 m = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	vec3 o = MODEL_MATRIX[3].xyz;
	float f = COLOR.g;
	float t = TIME;
	vec3 d = vec3(sin(t * 0.9 + o.x * 0.21 + m.y * 0.15), 0.0, cos(t * 0.7 + o.z * 0.23)) * 0.10 * f;
	d += vec3(sin(t * 3.1 + m.x * 2.3 + m.z), sin(t * 2.7 + m.z * 2.1), cos(t * 3.4 + m.y * 2.7)) * 0.030 * f;
	vec3 p = m - g_drone; // sopro das hélices
	float s = exp(-dot(p, p) * 0.12) * f;
	d += (normalize(p + vec3(0.001)) * 0.16 + vec3(sin(t * 21.0 + m.x * 5.0), 0.0, cos(t * 19.0 + m.z * 5.0)) * 0.05) * s;
	VERTEX += (inverse(MODEL_MATRIX) * vec4(d * g_vento, 0.0)).xyz;
	vcor = COLOR.rgb;
}

void fragment() {
	vec4 c = texture(t_cor, UV);
	if (!FRONT_FACING) { NORMAL = -NORMAL; }
	vec3 alb = c.rgb * (0.82 + 0.36 * vcor.b);
	ALBEDO = alb;
	NORMAL_MAP = texture(t_normal, UV).rgb;
	NORMAL_MAP_DEPTH = 0.55;
	ROUGHNESS = 0.62;
	SPECULAR = 0.25;
	BACKLIGHT = alb * vec3(1.05, 1.0, 0.55) * 0.85 * vcor.r;
	AO = vcor.r;
	AO_LIGHT_AFFECT = 0.35;
	EMISSION = alb * vec3(1.0, 0.6, 0.27) * 0.05 * g_lampada * (1.0 - vcor.g);
	float nivel = textureQueryLod(t_cor, UV).x; // evita a copa sumir ao longe
	ALPHA = clamp(c.a * (1.0 + max(0.0, nivel) * 0.22), 0.0, 1.0);
	ALPHA_SCISSOR_THRESHOLD = corte;
	ALPHA_ANTIALIASING_EDGE = 0.25;
	ALPHA_TEXTURE_COORDINATE = UV * vec2(textureSize(t_cor, 0));
}
