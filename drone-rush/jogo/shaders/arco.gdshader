// Arcos da corrida: anel de luz com pulso correndo.
shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled;
instance uniform vec4 cor : source_color = vec4(0.1, 0.75, 1.0, 1.0);
varying float v;
void vertex() { v = atan(VERTEX.y, VERTEX.x); }
void fragment() {
	float f = 0.35 + 0.65 * pow(1.0 - abs(dot(normalize(NORMAL), normalize(VIEW))), 1.5);
	float p = 0.6 + 0.4 * sin(v * 6.0 - TIME * 5.0);
	ALBEDO = cor.rgb * (0.7 + 1.9 * f * p) * cor.a;
}
