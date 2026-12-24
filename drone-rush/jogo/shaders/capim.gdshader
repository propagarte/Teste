// Capim 3D: vento, sopro das hélices e encolhimento suave com a distância.
shader_type spatial;
render_mode cull_disabled, diffuse_lambert, specular_schlick_ggx;
global uniform float g_vento;
global uniform vec3 g_drone;
global uniform float g_lampada;
global uniform float g_capim_alcance;
uniform sampler2D t_ruido : filter_linear_mipmap, repeat_enable;
uniform sampler2D t_luz : filter_linear_mipmap, repeat_disable;
uniform vec4 area = vec4(-160.0, -480.0, 320.0, 640.0);
varying vec3 v;
varying vec3 tom;
varying vec2 luz;

void vertex() {
	vec3 o = MODEL_MATRIX[3].xyz;
	float d = distance(o, CAMERA_POSITION_WORLD);
	float k = smoothstep(g_capim_alcance, g_capim_alcance * 0.62, d);
	VERTEX *= mix(0.0, 1.0, k);
	vec3 m = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float h = COLOR.g;
	vec2 r = texture(t_ruido, m.xz * 0.022 - TIME * vec2(0.040, 0.016)).rg - 0.45;
	vec3 e = vec3(r.x, 0.0, r.y) * 0.62 * g_vento;
	e += vec3(sin(TIME * 4.1 + m.x * 3.0), 0.0, cos(TIME * 3.7 + m.z * 3.0)) * 0.018;
	vec3 p = m - g_drone;
	float alt = max(0.0, g_drone.y - m.y);
	float s = exp(-dot(p.xz, p.xz) * 0.35) * smoothstep(5.0, 0.8, alt);
	e += (vec3(p.x, 0.0, p.z) / (length(p.xz) + 0.15) * 0.75 + vec3(sin(TIME * 26.0 + m.x * 9.0), 0.0, cos(TIME * 23.0 + m.z * 9.0)) * 0.16) * s;
	e *= h * 0.55;
	e.y = -dot(e.xz, e.xz) * 1.1;
	VERTEX = (inverse(MODEL_MATRIX) * vec4(m + e, 1.0)).xyz;
	vec3 n = texture(t_ruido, o.xz * 0.021).rgb;
	vec3 base = mix(vec3(0.036, 0.085, 0.014), vec3(0.100, 0.180, 0.030), INSTANCE_CUSTOM.x);
	base = mix(base, vec3(0.26, 0.215, 0.070), smoothstep(0.55, 0.9, n.b) * 0.40 + COLOR.b * 0.18);
	tom = base * mix(0.75, 1.55, COLOR.r);
	v = COLOR.rgb;
	luz = textureLod(t_luz, (o.xz - area.xy) / area.zw, 0.0).rg;
	NORMAL = normalize(mix((inverse(MODEL_MATRIX) * vec4(0.0, 1.0, 0.0, 0.0)).xyz, NORMAL, 0.1));
}

void fragment() {
	if (!FRONT_FACING) { NORMAL = -NORMAL; }
	ALBEDO = tom;
	ROUGHNESS = 0.70;
	SPECULAR = 0.22;
	BACKLIGHT = tom * vec3(1.2, 1.1, 0.5) * v.r * 0.9;
	AO = mix(0.25, 1.0, v.r) * luz.r;
	AO_LIGHT_AFFECT = 0.5;
	EMISSION = tom * luz.g * luz.g * vec3(1.0, 0.60, 0.27) * 1.7 * g_lampada * v.r;
}
