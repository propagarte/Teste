// Luz dos faróis no asfalto: um desenho somado ao chão, sem lâmpada real por carro.
shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled;
global uniform float g_noite;

void fragment() {
	vec2 p = vec2(UV.x * 2.0 - 1.0, UV.y);
	float a = 0.0;
	for (int i = 0; i < 2; i++) {
		float x = p.x - (float(i) - 0.5) * 0.62;
		float w = 0.13 + 0.55 * p.y;
		a += exp(-x * x / (w * w)) * smoothstep(0.0, 0.10, p.y) * pow(1.0 - p.y, 2.4) * 0.16 / w;
	}
	ALBEDO = vec3(0.95, 0.90, 0.78) * a * smoothstep(1.0, 0.7, abs(p.x)) * 0.30 * g_noite;
}
