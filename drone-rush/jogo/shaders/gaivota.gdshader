// Gaivotas: roda, inclina na curva, plana e bate as asas. O alfa do vértice diz quanto cada ponta mexe.
shader_type spatial;
render_mode cull_back, diffuse_lambert_wrap, specular_disabled;
varying vec3 cor;

void vertex() {
	float raio = INSTANCE_CUSTOM.x;
	float t = TIME * INSTANCE_CUSTOM.y + INSTANCE_CUSTOM.z;
	float s = sign(INSTANCE_CUSTOM.y);
	vec3 frente = vec3(-sin(t), 0.0, cos(t)) * s;
	vec3 lado = vec3(-frente.z, 0.0, frente.x);
	float b = TIME * 8.5 * INSTANCE_CUSTOM.w + INSTANCE_CUSTOM.z * 9.0;
	float plana = smoothstep(-0.2, 0.5, sin(TIME * 0.55 + INSTANCE_CUSTOM.z * 5.0));
	float asa = COLOR.a * mix(sin(b - COLOR.a * 0.9) * 0.30, 0.09, plana);
	vec3 v = (VERTEX + vec3(0.0, asa, 0.0)) * INSTANCE_CUSTOM.w * 1.15;
	float inc = 0.42 * s;
	v.xy = mat2(vec2(cos(inc), sin(inc)), vec2(-sin(inc), cos(inc))) * v.xy;
	vec3 onde = vec3(cos(t) * raio, sin(TIME * 0.33 + INSTANCE_CUSTOM.z * 3.0) * 2.4, sin(t) * raio);
	VERTEX = onde + lado * v.x + vec3(0.0, 1.0, 0.0) * v.y - frente * v.z;
	NORMAL = normalize(lado * NORMAL.x + vec3(0.0, NORMAL.y, 0.0) - frente * NORMAL.z);
	cor = COLOR.rgb;
}

void fragment() {
	ALBEDO = cor;
	ROUGHNESS = 0.9;
	BACKLIGHT = cor * 0.35;
}
