// Pintura automotiva: cor por veículo, flocos metálicos, verniz e gotas de chuva.
shader_type spatial;
render_mode cull_back, diffuse_lambert, specular_schlick_ggx;
global uniform float g_lampada;
uniform sampler2D t_ruido : filter_linear_mipmap, repeat_enable;
instance uniform vec3 cor : source_color, instance_index(0) = vec3(0.6, 0.62, 0.65);
varying vec3 loc;
varying float alto;

void vertex() {
	loc = VERTEX;
	alto = NORMAL.y;
}

void fragment() {
	vec3 r = texture(t_ruido, loc.xz * 2.3).rgb;
	vec3 r2 = texture(t_ruido, loc.zy * 2.7 + loc.x).rgb;
	float gota = smoothstep(0.70, 0.78, mix(r2.g, r.g, step(0.5, alto)));
	vec3 cor2 = cor * COLOR.rgb;
	ALBEDO = cor2 * (0.85 + 0.15 * r.r) * mix(1.0, 0.55, smoothstep(0.55, 0.22, loc.y));
	METALLIC = 0.35;
	ROUGHNESS = mix(0.34, 0.12, gota);
	CLEARCOAT = 1.0;
	CLEARCOAT_ROUGHNESS = 0.05;
	EMISSION = cor2 * mix(vec3(0.5, 0.08, 0.26), vec3(0.06, 0.3, 0.5), step(0.0, loc.x)) * 0.10 * g_lampada;
}
