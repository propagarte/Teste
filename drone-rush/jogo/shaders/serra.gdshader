// Montanhas ao longe: mata fechada com variação de cor, sem texturas grandes.
shader_type spatial;
render_mode diffuse_lambert, specular_disabled;
uniform sampler2D t_ruido : filter_linear_mipmap, repeat_enable;
varying vec3 mundo;
varying float inc;

void vertex() {
	mundo = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	inc = NORMAL.y;
}

void fragment() {
	vec3 a = texture(t_ruido, mundo.xz * 0.0021).rgb;
	vec3 b = texture(t_ruido, mundo.xz * 0.013).rgb;
	vec3 d = texture(t_ruido, mundo.xz * 0.061).rgb;
	float copa = d.g * 0.6 + b.g * 0.4;
	vec3 c = mix(vec3(0.030, 0.052, 0.018), vec3(0.085, 0.115, 0.036), smoothstep(0.25, 0.75, copa));
	c = mix(c, vec3(0.13, 0.135, 0.050), smoothstep(0.55, 0.8, a.r) * 0.45);
	c = mix(c, vec3(0.17, 0.155, 0.13), smoothstep(0.74, 0.62, inc) * 0.75);
	c = mix(vec3(0.30, 0.25, 0.17), c, smoothstep(-0.8, 1.4, mundo.y));
	vec3 g = vec3(texture(t_ruido, (mundo.xz + vec2(6.0, 0.0)) * 0.061).g - d.g, 0.0, texture(t_ruido, (mundo.xz + vec2(0.0, 6.0)) * 0.061).g - d.g);
	NORMAL = normalize(NORMAL - (VIEW_MATRIX * vec4(g * 2.6, 0.0)).xyz);
	ALBEDO = c;
	ROUGHNESS = 1.0;
	AO = 0.55 + 0.45 * copa;
}
