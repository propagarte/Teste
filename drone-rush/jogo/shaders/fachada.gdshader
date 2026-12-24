// Fachada do Distrito Neon: janelas com moldura recuada e um cômodo diferente atrás de cada vidro, tudo em um único plano.
shader_type spatial;
render_mode cull_back, diffuse_lambert, specular_schlick_ggx;
#include "res://shaders/clarao.gdshaderinc"
#include "res://shaders/quarto.gdshaderinc"

global uniform float g_lampada;
global uniform float g_noite;
uniform sampler2D t_cor : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D t_normal : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D t_orm : hint_default_white, filter_linear_mipmap, repeat_enable;
uniform sampler2D t_ruido : filter_linear_mipmap, repeat_enable;
uniform vec2 metros = vec2(2.0);
uniform vec3 cor : source_color = vec3(1.0);
uniform vec2 celula = vec2(3.0, 3.6);
uniform vec4 vao = vec4(0.06, 0.18, 0.94, 0.92); // x0 y0 x1 y1 dentro da célula
uniform float recuo = 0.14;
uniform float acesas = 0.5;
uniform vec4 quais = vec4(8.0, 9.0, 10.0, 13.0); // cômodos sorteados
uniform float cortina = 0.4;
uniform vec3 moldura : source_color = vec3(0.05, 0.052, 0.058);
uniform float brilho = 1.5;
uniform float divisa = 0.0; // caixilhos por vão
varying vec3 mundo;
varying vec3 raio;
varying flat float seme;
varying vec3 dir;

void vertex() {
	mundo = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	vec3 n = normalize(mat3(MODEL_MATRIX) * NORMAL);
	raio = clarao(mundo, n);
	vec3 t = normalize(cross(vec3(0.0, 1.0, 0.0), n));
	vec3 v = mundo - CAMERA_POSITION_WORLD;
	dir = vec3(dot(v, t), v.y, -dot(v, n));
	seme = floor(dot(MODEL_MATRIX[3].xz, vec2(0.37, 0.71)) * 3.0);
	TANGENT = t * mat3(MODEL_MATRIX);
	BINORMAL = vec3(0.0, 1.0, 0.0);
}

void fragment() {
	vec2 uvm = vec2(UV.x, 1.0 - UV.y); // metros, de baixo para cima
	vec2 g = uvm / celula;
	vec2 c = floor(g);
	vec2 f = g - c;
	vec2 px = fwidth(g);
	float perto = 1.0 - smoothstep(0.10, 0.32, max(px.x, px.y));
	vec3 d = normalize(dir);
	// parede
	vec2 uv = uvm / metros;
	vec3 alb = texture(t_cor, uv).rgb * cor;
	vec3 orm = texture(t_orm, uv).rgb;
	vec3 r2 = texture(t_ruido, vec2((mundo.x + mundo.z) * 0.07, mundo.y * 0.022)).rgb;
	alb *= 0.62 + 0.55 * r2.r;
	float rug = orm.g;
	// vão: o vidro fica recuado; a lateral do recuo aparece conforme o ângulo
	vec2 tam = (vao.zw - vao.xy) * celula;
	vec2 p0 = (f - vao.xy) / (vao.zw - vao.xy);
	vec2 bor = px / (vao.zw - vao.xy);
	vec2 e = smoothstep(vec2(0.0), bor, p0) * smoothstep(vec2(0.0), bor, 1.0 - p0);
	float janela = mix((vao.z - vao.x) * (vao.w - vao.y), e.x * e.y, smoothstep(0.0, 0.25, 1.0 - max(px.x, px.y)));
	vec2 p = p0 + d.xy / max(d.z, 0.12) * recuo / tam;
	vec2 dv = min(p, 1.0 - p) * tam;
	float lateral = perto * (1.0 - smoothstep(-0.01, 0.01, min(dv.x, dv.y)));
	float cx = 0.045;
	float caix = 1.0 - smoothstep(cx, cx + max(px.x * celula.x, 0.004), min(dv.x, dv.y));
	if (divisa > 0.5) {
		float m = abs(fract(p.x * divisa + 0.5) - 0.5) / divisa * tam.x;
		caix = max(caix, 1.0 - smoothstep(cx * 0.6, cx * 0.6 + max(px.x * celula.x, 0.004), m));
	}
	caix *= perto;
	// quem mora aqui
	float a = acaso(c + seme);
	float b = acaso(c * 1.7 + seme + 11.3);
	float s = acaso(c * 2.3 + seme + 47.1);
	float luz = step(a, acesas) * mix(0.55, 1.25, b);
	int q = int(quais[int(b * 3.999)]);
	float mip = clamp(log2(max(px.x, px.y) * 512.0), 0.0, 8.0);
	vec3 amb = quarto(q, clamp(p, 0.0, 1.0), d, vec3(tam, max(tam.x, tam.y) * 1.15), mip);
	// cortina: fechada, meio aberta ou recolhida
	float fecha = s < cortina ? 0.30 + 0.75 * fract(s * 17.0) : 0.0;
	float tec = step(abs(p.x - 0.5) * 2.0, 1.0) * smoothstep(1.0 - fecha - 0.01, 1.0 - fecha + 0.01, p.y * 0.0 + max(p.x, 1.0 - p.x) * 2.0 - 1.0 + step(1.0, fecha));
	vec3 pano = mix(vec3(0.95, 0.72, 0.44), vec3(0.80, 0.84, 0.95), step(0.6, b)) * (0.42 + 0.13 * sin(p.x * tam.x * 26.0) * perto);
	amb = mix(amb, pano, tec * 0.92);
	vec3 emi = amb * luz * brilho * mix(0.16, 1.0, g_lampada);
	float vidro = janela * (1.0 - lateral) * (1.0 - caix);
	float mold = janela * (1.0 - lateral) * caix;
	alb = mix(alb, alb * 0.55, janela * lateral);
	alb = mix(alb, moldura, mold);
	alb = mix(alb, vec3(0.012, 0.016, 0.020), vidro);
	// a rua acende a parte baixa dos prédios
	float r3 = texture(t_ruido, mundo.xz * 0.006 + mundo.y * 0.004).g;
	vec3 rua = mix(vec3(1.0, 0.16, 0.48), vec3(0.10, 0.62, 1.0), smoothstep(0.38, 0.62, r3)) * exp(-mundo.y * 0.055) * 0.42 + vec3(0.11, 0.05, 0.16) * exp(-mundo.y * 0.016);
	ALBEDO = alb;
	NORMAL_MAP = mix(texture(t_normal, uv).rgb, vec3(0.5, 0.5, 1.0), janela);
	ROUGHNESS = mix(clamp(rug, 0.05, 1.0), 0.06 + 0.03 * a, vidro);
	SPECULAR = mix(0.4, 0.62, vidro);
	METALLIC = 0.0;
	EMISSION = emi * vidro + alb * rua * g_lampada * (1.0 - vidro) + alb * raio;
}
