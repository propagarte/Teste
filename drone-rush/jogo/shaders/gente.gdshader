// Público e artistas: pulam, balançam e erguem os braços no compasso da música (g_batida).
shader_type spatial;
render_mode diffuse_lambert, specular_schlick_ggx;
global uniform float g_batida;
uniform float animacao = 1.0;
varying vec3 roupa;
varying float marca;
varying vec3 corpo;
uniform sampler2D t_ruido : filter_linear_mipmap, repeat_enable;

void vertex() {
	float f = INSTANCE_CUSTOM.a;
	float b = g_batida + f * 0.35;
	float viva = animacao * (0.35 + 0.65 * fract(f * 7.13));
	float pulo = pow(abs(sin(b * PI)), 1.5) * 0.17 * viva;
	float y = VERTEX.y;
	VERTEX.y += pulo;
	VERTEX.x += sin(b * PI * 0.5 + f * 6.28) * 0.055 * viva * smoothstep(0.1, 1.4, y);
	VERTEX.z += sin(b * PI + f * 3.0) * 0.030 * viva * smoothstep(0.6, 1.6, y);
	float braco = smoothstep(1.42, 1.85, y) * smoothstep(0.13, 0.22, abs(VERTEX.x));
	VERTEX.x += sin(b * PI * 0.5 + f * 1.5) * 0.17 * braco * animacao;
	marca = COLOR.a;
	corpo = VERTEX + vec3(f * 7.0, 0.0, f * 3.0);
	roupa = mix(INSTANCE_CUSTOM.rgb, COLOR.rgb, COLOR.a);
}

void fragment() {
	// tecido: dobras e trama leves, cores menos chapadas, sombra própria nas pernas e debaixo dos braços
	float d1 = texture(t_ruido, corpo.xy * vec2(0.9, 0.35) + corpo.z * 0.5).g;
	float d2 = texture(t_ruido, corpo.yx * vec2(2.1, 2.7)).r;
	vec3 c = mix(roupa, vec3(dot(roupa, vec3(0.3, 0.55, 0.15))), 0.28 * (1.0 - marca * 0.7));
	c *= mix(0.62 + 0.55 * d1 + 0.18 * d2, 0.88 + 0.2 * d2, marca * 0.6);
	ALBEDO = c;
	AO = mix(0.45, 1.0, smoothstep(0.0, 1.0, corpo.y));
	AO_LIGHT_AFFECT = 0.25;
	ROUGHNESS = mix(0.88, 0.60, marca);
	SPECULAR = 0.3;
	RIM = 0.35;
	RIM_TINT = 0.5;
}
