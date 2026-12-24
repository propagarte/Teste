// Moedas e cargas das partidas: giram, flutuam e crescem ao reaparecer. INSTANCE_CUSTOM.x = tamanho (0 some).
shader_type spatial;
render_mode specular_schlick_ggx;
uniform vec3 cor : source_color = vec3(1.0, 0.72, 0.22);
uniform float metal = 1.0;
uniform float aspereza = 0.24;
uniform float brilho = 0.35;
uniform float gira = 2.2;

void vertex() {
	vec3 o = MODEL_MATRIX[3].xyz;
	float f = fract(sin(dot(o.xz, vec2(12.9, 78.2))) * 437.5) * 6.28;
	float a = TIME * gira + f;
	mat2 r = mat2(vec2(cos(a), sin(a)), vec2(-sin(a), cos(a)));
	VERTEX *= INSTANCE_CUSTOM.x;
	VERTEX.xz = r * VERTEX.xz;
	NORMAL.xz = r * NORMAL.xz;
	VERTEX.y += sin(TIME * 1.7 + f) * 0.12;
}

void fragment() {
	float b = pow(1.0 - clamp(dot(normalize(NORMAL), normalize(VIEW)), 0.0, 1.0), 2.0);
	ALBEDO = cor;
	METALLIC = metal;
	ROUGHNESS = aspereza;
	EMISSION = cor * (brilho + b * brilho * 3.0);
}
