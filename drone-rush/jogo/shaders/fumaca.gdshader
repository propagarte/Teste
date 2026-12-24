// Fumaça e vapor da locomotiva: rolos macios sempre de frente para a câmera, iluminados pelo céu.
shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled;
uniform float brilho = 0.0; // 0 = fumaça iluminada pelo céu, 1 = fogo com luz própria
uniform sampler2D t_ruido : filter_linear_mipmap, repeat_enable;
global uniform float g_noite;
varying float fase;

void vertex() {
	fase = fract(sin(float(INSTANCE_ID) * 12.9898) * 43758.5);
	float a = INSTANCE_CUSTOM.x;
	vec2 g = vec2(cos(a), sin(a));
	mat4 v = mat4(normalize(INV_VIEW_MATRIX[0]) * length(MODEL_MATRIX[0]), normalize(INV_VIEW_MATRIX[1]) * length(MODEL_MATRIX[0]), normalize(INV_VIEW_MATRIX[2]), MODEL_MATRIX[3]);
	VERTEX.xy = mat2(vec2(g.x, g.y), vec2(-g.y, g.x)) * VERTEX.xy;
	MODELVIEW_MATRIX = VIEW_MATRIX * v;
}

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float n = texture(t_ruido, UV * 0.55 + vec2(fase * 3.1, fase * 7.7 - TIME * 0.05)).g;
	float r = length(p) + (n - 0.5) * 0.75;
	float a = (1.0 - smoothstep(0.18, 0.86, r)) * (1.0 - smoothstep(0.72, 1.0, length(p)));
	float luz = mix(1.15, 0.12, g_noite) * (0.75 + 0.45 * (1.0 - UV.y) + (n - 0.5) * 0.5);
	vec3 c = COLOR.rgb * mix(luz, 0.55 + 1.3 * smoothstep(0.35, 0.75, n), brilho);
	ALBEDO = c / max(1.0, max(c.r, max(c.g, c.b)) / 1.95); // a imagem guarda até 2: passar disso mudaria a cor do fogo
	ALPHA = a * COLOR.a;
}
