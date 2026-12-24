// Pintura automotiva: cor por veículo, verniz com gotas de chuva, luz da rua e reflexo dos letreiros.
shader_type spatial;
render_mode cull_back, diffuse_lambert, specular_schlick_ggx, specular_occlusion_disabled;
#include "res://shaders/rua.gdshaderinc"
#include "res://shaders/reflexo.gdshaderinc"
uniform sampler2D t_ruido : filter_linear_mipmap, repeat_enable;
instance uniform vec3 cor : source_color, instance_index(3) = vec3(1.0); // 0 a 2 são das outras peças do carro
varying vec3 loc;
varying vec3 mundo;
varying vec3 rua;
varying float alto;

void vertex() {
	loc = VERTEX;
	alto = NORMAL.y;
	mundo = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	rua = luz_rua(mundo, normalize(mat3(MODEL_MATRIX) * NORMAL)) + vec3(0.030, 0.026, 0.040) * g_lampada;
}

void fragment() {
	vec3 r = texture(t_ruido, loc.xz * 2.3).rgb;
	vec3 r2 = texture(t_ruido, loc.zy * 2.7 + loc.x).rgb;
	float gota = smoothstep(0.70, 0.78, mix(r2.g, r.g, step(0.5, alto)));
	vec3 c = cor * COLOR.rgb * (0.85 + 0.15 * r.r) * mix(1.0, 0.55, smoothstep(0.55, 0.22, loc.y));
	ALBEDO = c;
	METALLIC = 0.25;
	ROUGHNESS = mix(0.24, 0.08, gota);
	SPECULAR = 0.7;
	if (tem_pano > 0.5) {
		vec3 n = normalize((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
		vec3 d = reflect(normalize(mundo - CAMERA_POSITION_WORLD), n);
		vec4 p = reflexo(mundo - vec3(290.0, 0.0, -300.0), d, 1.5);
		RADIANCE = vec4(p.rgb * mix(0.35, 1.0, g_lampada) * smoothstep(-0.25, 0.05, d.y), p.a);
	}
	EMISSION = c * rua;
}
