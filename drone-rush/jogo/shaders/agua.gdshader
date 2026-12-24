// Canal, baía e mar aberto: ondas em três escalas, profundidade, espuma na margem, arrebentação na praia e reflexo do céu.
shader_type spatial;
render_mode cull_disabled, specular_schlick_ggx, diffuse_lambert, depth_draw_always;
global uniform float g_noite;
uniform sampler2D t_onda : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D t_luz : filter_linear, repeat_disable;
uniform sampler2D t_ruido : filter_linear_mipmap, repeat_enable;
uniform vec4 area = vec4(-160.0, -480.0, 640.0, 640.0);
uniform sampler2D t_luz2 : filter_linear, repeat_disable; // Vale dos Trilhos
uniform vec4 area2 = vec4(-480.0, -200.0, 320.0, 360.0);
uniform sampler2D t_luz3 : filter_linear, repeat_disable; // Porto Azul
uniform vec4 area3 = vec4(40.0, 160.0, 420.0, 300.0);
varying vec3 mundo;

void vertex() {
	mundo = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	TANGENT = vec3(1.0, 0.0, 0.0);
	BINORMAL = vec3(0.0, 0.0, 1.0);
}

void fragment() {
	vec2 p = mundo.xz;
	float t = TIME;
	float dist = length(VERTEX);
	vec2 a = texture(t_onda, p * 0.31 + vec2(t * 0.045, t * 0.021)).xy;
	vec2 b = texture(t_onda, p * 0.117 - vec2(t * 0.022, -t * 0.017)).xy;
	vec2 c = texture(t_onda, p * 0.023 + vec2(t * 0.006, t * 0.004)).xy;
	vec2 n = (a * 0.38 + b * 0.40 + c * 0.42) - 0.6;
	float mar = smoothstep(195.0, 290.0, p.y);
	vec2 g = texture(t_onda, p * 0.0085 + vec2(t * 0.0035, -t * 0.0050)).xy - 0.5;
	n += g * 0.55 * mar;
	n *= mix(0.85, mix(0.20, 0.34, mar), smoothstep(10.0, 420.0, dist));
	NORMAL = normalize((VIEW_MATRIX * vec4(normalize(vec3(n.x, 1.0, -n.y)), 0.0)).xyz);
	vec2 q = (p - area.xy) / area.zw;
	float dentro = step(0.0, min(min(q.x, q.y), min(1.0 - q.x, 1.0 - q.y)));
	float prof = mix(3.3, texture(t_luz, q).b * 5.0, dentro);
	vec2 q2 = (p - area2.xy) / area2.zw;
	prof = mix(prof, texture(t_luz2, q2).b * 5.0, step(0.0, min(min(q2.x, q2.y), min(1.0 - q2.x, 1.0 - q2.y))));
	vec2 q3 = (p - area3.xy) / area3.zw;
	prof = mix(mix(prof, 6.0, mar), texture(t_luz3, q3).b * 5.0, step(0.0, min(min(q3.x, q3.y), min(1.0 - q3.x, 1.0 - q3.y))));
	float raso = exp(-prof * mix(1.1, 0.62, mar));
	vec3 cor = mix(vec3(0.006, 0.030, 0.034), vec3(0.085, 0.115, 0.075), raso);
	cor = mix(cor, mix(vec3(0.006, 0.046, 0.078), vec3(0.060, 0.260, 0.240), raso) * (1.0 + (g.x + g.y) * 1.2), mar);
	float r = texture(t_ruido, p * 0.16 + n * 0.12 + t * 0.012).g;
	float esp = smoothstep(0.50, 0.0, prof + (r - 0.5) * 0.9 + sin(t * 0.9 + p.x * 0.4) * 0.07) * smoothstep(0.38, 0.62, r);
	// arrebentação: linhas de espuma que andam para a areia e se desfazem
	float beira = prof + (r - 0.5) * 0.35;
	float onda = sin(beira * 5.4 + t * 0.95 + texture(t_ruido, p * 0.017).r * 7.0);
	esp = max(esp, mar * smoothstep(0.35, 0.95, onda) * smoothstep(1.45, 0.20, beira) * smoothstep(0.30, 0.58, texture(t_ruido, p * 0.09 - t * 0.008).r));
	ALBEDO = mix(cor, vec3(0.62, 0.64, 0.62), esp * 0.7);
	ROUGHNESS = mix(0.055 + 0.13 * smoothstep(20.0, 500.0, dist), 0.7, esp);
	SPECULAR = 0.55;
	METALLIC = 0.0;
	ALPHA = clamp(smoothstep(0.02, 0.9, prof) * 0.35 + 0.62 + esp, 0.0, 1.0) * smoothstep(-0.02, 0.10, prof);
}
