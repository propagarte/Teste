// Monta quadros de vídeo a partir de quadros-chave com profundidade: leva cada pixel ao novo ponto de vista, junta os dois
// quadros-chave vizinhos e acumula o obturador (desfoque de movimento de verdade).  gcc -O3 -march=native -ffast-math -fopenmp -shared -fPIC
#include <math.h>
#include <stdlib.h>
#include <string.h>
#include <omp.h>
#define MIN(a,b) ((a)<(b)?(a):(b))
#define MAX(a,b) ((a)>(b)?(a):(b))

// quebra[i]: bit0 = descontinuidade para a direita, bit1 = para baixo. conf: confiança (borda de trás vale pouco)
void bordas(const float *z, const unsigned char *id, int w, int h, unsigned char *q, float *conf) {
	#pragma omp parallel for schedule(static)
	for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) {
		int i = y * w + x, f = 0;
		float a = 1.f / z[i];
		for (int e = 0; e < 2; e++) {
			int d = e ? w : 1;
			if (e ? y + 1 >= h : x + 1 >= w) continue;
			float b = 1.f / z[i + d], m = MAX(a, b), g = b - a;
			if (id[i] != id[i + d]) { f |= 1 << e; continue; }
			if (fabsf(g) < 0.012f * m) continue;
			float g0 = (e ? y > 0 : x > 0) ? a - 1.f / z[i - d] : 1e9f, g1 = (e ? y + 2 < h : x + 2 < w) ? 1.f / z[i + 2 * d] - b : 1e9f;
			if (fabsf(g - g0) > .55f * fabsf(g) && fabsf(g - g1) > .55f * fabsf(g)) f |= 1 << e;
			else if (fabsf(g) > .35f * m) f |= 1 << e;
		}
		q[i] = f; conf[i] = 1.f;
	}
	#pragma omp parallel for schedule(static)
	for (int y = 1; y < h - 1; y++) for (int x = 1; x < w - 1; x++) {
		int i = y * w + x; float zi = z[i] * .97f; int perto = 0;
		if ((q[i] & 1) && z[i + 1] < zi) perto = 1;
		if ((q[i] & 2) && z[i + w] < zi) perto = 1;
		if ((q[i - 1] & 1) && z[i - 1] < zi) perto = 1;
		if ((q[i - w] & 2) && z[i - w] < zi) perto = 1;
		if (perto) conf[i] = .06f;
	}
}

// o fundo colado na silhueta de algo bem mais perto vem misturado com a cor dele: troca pela cor limpa logo ao lado
void limpa(float *c, const float *z, float *conf, int w, int h) {
	int m = 0; int *l = malloc(4L * w * h); float *n;
	for (int y = 4; y < h - 4; y++) for (int x = 4; x < w - 4; x++) {
		int i = y * w + x; if (z[i] < 2.f) continue; float p = 1e9f;
		for (int j = -2; j <= 2; j++) for (int k = -2; k <= 2; k++) p = MIN(p, z[i + j * w + k]);
		if (p < 30.f && p < .45f * z[i]) l[m++] = i;
	}
	n = malloc(16L * (m + 1));
	#pragma omp parallel for schedule(dynamic, 256)
	for (int e = 0; e < m; e++) {
		int i = l[e], x = i % w, y = i / w; float s[3] = {0, 0, 0}, t = 0;
		for (int R = 4; R <= 7 && t < 1e-3f; R += 3) for (int j = -R; j <= R; j++) for (int k = -R; k <= R; k++) {
			int X = x + k, Y = y + j; if (X < 2 || Y < 2 || X >= w - 2 || Y >= h - 2) continue; int o = Y * w + X; if (z[o] < .75f * z[i]) continue;
			int ok = 1; for (int a = -2; a <= 2 && ok; a++) for (int b = -2; b <= 2; b++) { float q = z[o + a * w + b]; if (q < 30.f && q < .45f * z[o]) { ok = 0; break; } }
			if (!ok) continue; float g = 1.f / (1 + j * j + k * k); g *= g; for (int q = 0; q < 3; q++) s[q] += g * c[3 * o + q]; t += g;
		}
		n[4 * e + 3] = t; if (t > 0) for (int q = 0; q < 3; q++) n[4 * e + q] = s[q] / t;
	}
	for (int e = 0; e < m; e++) if (n[4 * e + 3] > 0) { for (int q = 0; q < 3; q++) c[3 * l[e] + q] = n[4 * e + q]; conf[l[e]] = MAX(conf[l[e]], .25f); }
	free(l); free(n);
}

typedef struct { float x, y, z; } P3;

static inline void cub(float t, float *w) {
	float a = -.5f, t2 = t * t, t3 = t2 * t;
	w[0] = a * (t3 - 2 * t2 + t); w[1] = (a + 2) * t3 - (a + 3) * t2 + 1; w[2] = -(a + 2) * t3 + (2 * a + 3) * t2 - a * t; w[3] = a * (t2 - t3);
}

// cor em float RGB; amostra bicúbica limitada aos vizinhos (sem halos) e só entre pontos da mesma profundidade (sem vazar a silhueta)
static inline void amostra(const float *c, const float *z, int w, int h, float u, float v, float *o) {
	int x = (int)floorf(u), y = (int)floorf(v), rx = MIN(MAX((int)floorf(u + .5f), 0), w - 1), ry = MIN(MAX((int)floorf(v + .5f), 0), h - 1); float wx[4], wy[4]; cub(u - x, wx); cub(v - y, wy);
	float s[3] = {0, 0, 0}, mn[3] = {1e9f, 1e9f, 1e9f}, mx[3] = {-1e9f, -1e9f, -1e9f}, zb = z[ry * w + rx], lo = zb * .72f, hi = zb * 1.39f, t = 0; const float *b = c + 3 * (ry * w + rx);
	for (int j = 0; j < 4; j++) { int yy = MIN(MAX(y + j - 1, 0), h - 1);
		for (int i = 0; i < 4; i++) { int xx = MIN(MAX(x + i - 1, 0), w - 1), n = yy * w + xx; if (z[n] < lo || z[n] > hi) continue; const float *p = c + 3 * n; float k = wx[i] * wy[j]; t += k;
			for (int q = 0; q < 3; q++) { s[q] += k * p[q]; if ((i == 1 || i == 2) && (j == 1 || j == 2)) { mn[q] = MIN(mn[q], p[q]); mx[q] = MAX(mx[q], p[q]); } } } }
	if (t < .25f || mx[0] < -1e8f) { for (int q = 0; q < 3; q++) o[q] = b[q]; return; }
	for (int q = 0; q < 3; q++) o[q] = MIN(MAX(s[q] / t, mn[q]), mx[q]);
}

// m: por objeto (id), matriz 3x4 que leva (pixel_x*z, pixel_y*z, z, 1) da origem a (x*z, y*z, z) do destino
void leva(const float *z, const unsigned char *id, const unsigned char *q, int w, int h, const float *m, float esc, int W, int H, const int *xa, const int *xb, float *oz, float *ou, float *ov, P3 *pt) {
	#pragma omp parallel for schedule(static)
	for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) {
		int i = y * w + x; float d = z[i], a = (x + .5f) * d, b = (y + .5f) * d; const float *k = m + 12 * id[i];
		float zz = k[8] * a + k[9] * b + k[10] * d + k[11];
		if (zz < .02f || id[i] == 255) { pt[i].z = -1; continue; } // 255: anteparo dos cantos
		float r = 1.f / zz;
		pt[i].x = (k[0] * a + k[1] * b + k[2] * d + k[3]) * r; pt[i].y = (k[4] * a + k[5] * b + k[6] * d + k[7]) * r; pt[i].z = zz;
	}
	#pragma omp parallel
	{
		int nt = omp_get_num_threads(), me = omp_get_thread_num();
		int faixas = nt * 6;
		#pragma omp for schedule(dynamic, 1)
		for (int fx = 0; fx < faixas; fx++) {
			int y0 = (int)((long)H * fx / faixas), y1 = (int)((long)H * (fx + 1) / faixas);
			for (int i = y0 * W; i < y1 * W; i++) { oz[i] = 1e30f; }
			for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) {
				int i = y * w + x; P3 A = pt[i];
				if (A.z < 0) continue;
				if (A.y < y0 - 40 || A.y > y1 + 40) continue;
				int bd = q[i] | (x > 0 ? q[i - 1] & 1 : 0) | (y > 0 ? q[i - w] & 2 : 0);
				if (bd) { // pixel de silhueta: um quadradinho do tamanho dele
					float s = .5f * esc * MIN(3.f, z[i] / A.z) + .03f;
					int ax = MAX(0, (int)ceilf(A.x - s - .5f)), bx = MIN(W - 1, (int)floorf(A.x + s - .5f)), ay = MAX(y0, (int)ceilf(A.y - s - .5f)), by = MIN(y1 - 1, (int)floorf(A.y + s - .5f));
					for (int Y = ay; Y <= by; Y++) for (int X = ax; X <= bx; X++) { int o = Y * W + X; if (A.z < oz[o]) { oz[o] = A.z; float e = z[i] > 0 ? A.z / z[i] / esc : 1; ou[o] = x + MIN(MAX((X + .5f - A.x) * e, -.49f), .49f); ov[o] = y + MIN(MAX((Y + .5f - A.y) * e, -.49f), .49f); } }
				}
				if (x + 1 >= w || y + 1 >= h || (q[i] & 3) || (q[i + 1] & 2) || (q[i + w] & 1)) continue;
				P3 B = pt[i + 1], C = pt[i + w], D = pt[i + w + 1];
				if (B.z < 0 || C.z < 0 || D.z < 0) continue;
				float mnx = MIN(MIN(A.x, B.x), MIN(C.x, D.x)), mxx = MAX(MAX(A.x, B.x), MAX(C.x, D.x)), mny = MIN(MIN(A.y, B.y), MIN(C.y, D.y)), mxy = MAX(MAX(A.y, B.y), MAX(C.y, D.y));
				int ax = MAX(0, (int)ceilf(mnx - .5f)), bx = MIN(W - 1, (int)floorf(mxx - .5f)), ay = MAX(y0, (int)ceilf(mny - .5f)), by = MIN(y1 - 1, (int)floorf(mxy - .5f));
				if (ax > bx || ay > by || bx - ax > 300 || by - ay > 300) continue;
				for (int t = 0; t < 2; t++) {
					P3 a = A, b = t ? D : B, c = t ? C : D; float bu = 1, bv = t ? 1 : 0, cu = t ? 0 : 1, cv = 1;
					float ar = (b.x - a.x) * (c.y - a.y) - (b.y - a.y) * (c.x - a.x);
					if (fabsf(ar) < 1e-9f) continue;
					float inv = 1.f / ar;
					for (int Y = ay; Y <= by; Y++) for (int X = ax; X <= bx; X++) {
						float px = X + .5f - a.x, py = Y + .5f - a.y;
						float e1 = (px * (c.y - a.y) - py * (c.x - a.x)) * inv, e2 = ((b.x - a.x) * py - (b.y - a.y) * px) * inv;
						if (e1 < -1e-4f || e2 < -1e-4f || e1 + e2 > 1.0001f) continue;
						int o = Y * W + X; float Z = a.z + e1 * (b.z - a.z) + e2 * (c.z - a.z);
						if (Z < oz[o]) { oz[o] = Z; ou[o] = x + e1 * bu + e2 * cu; ov[o] = y + e1 * bv + e2 * cv; }
					}
				}
			}
		}
	}
}

// junta dois quadros-chave já levados ao destino e soma em ac (acumulador RGB)
void junta(const float *ca, const float *cb, const float *pa, const float *pb, const float *fa, const float *fb, int w, int h, const float *za, const float *ua, const float *va, const float *zb, const float *ub, const float *vb, float s, int W, int H,
	const int *xa, const int *xb, float *ac, float *zs, float peso) {
	#pragma omp parallel for schedule(dynamic, 16)
	for (int y = 0; y < H; y++) {
		for (int x = xa[y]; x < xb[y]; x++) {
			int o = y * W + x; float A[3], B[3], p = 0, r = 0; int ta = za[o] < 1e29f, tb = zb && zb[o] < 1e29f;
			if (ta && tb) { float d = (za[o] - zb[o]) / MIN(za[o], zb[o]); if (d > .06f) ta = 0; else if (d < -.06f) tb = 0; }
			if (ta) { int xx = MIN(MAX((int)(ua[o] + .5f), 0), w - 1), yy = MIN(MAX((int)(va[o] + .5f), 0), h - 1); p = (1 - s + .002f) * fa[yy * w + xx]; amostra(ca, pa, w, h, ua[o], va[o], A); }
			if (tb) { int xx = MIN(MAX((int)(ub[o] + .5f), 0), w - 1), yy = MIN(MAX((int)(vb[o] + .5f), 0), h - 1); r = (s + .002f) * fb[yy * w + xx]; amostra(cb, pb, w, h, ub[o], vb[o], B); }
			float t = p + r;
			if (t <= 0) { zs[o] = -1; continue; }
			t = 1.f / t; zs[o] = ta && tb ? MIN(za[o], zb[o]) : (ta ? za[o] : zb[o]);
			for (int q = 0; q < 3; q++) ac[4 * o + q] += peso * t * ((p > 0 ? p * A[q] : 0) + (r > 0 ? r * B[q] : 0));
			ac[4 * o + 3] += peso;
		}
	}
}

// desfoque de lente: disco de amostras em espiral, com o de trás sem invadir o da frente
void lente(const float *c, const float *z, int W, int H, const int *xa, const int *xb, float foco, float forca, float maximo, float *o) {
	enum { N = 56 }; float dx[N], dy[N], dr[N];
	for (int i = 0; i < N; i++) { float r = sqrtf((i + .5f) / N), a = i * 2.399963f; dx[i] = r * cosf(a); dy[i] = r * sinf(a); dr[i] = r; }
	float *k = malloc(sizeof(float) * W * H);
	#pragma omp parallel for
	for (int i = 0; i < W * H; i++) { float v = forca * (1.f / foco - 1.f / z[i]); k[i] = MIN(MAX(v, -maximo), maximo); }
	// alcance: o maior borrão da frente nas redondezas
	int bl = 16, bw = (W + bl - 1) / bl, bh = (H + bl - 1) / bl; float *g = calloc(bw * bh, 4), *g2 = calloc(bw * bh, 4);
	for (int y = 0; y < H; y++) for (int x = xa[y]; x < xb[y]; x++) { float v = fabsf(k[y * W + x]); int j = (y / bl) * bw + x / bl; if (k[y * W + x] < 0 && v > g[j]) g[j] = v; }
	int al = (int)ceilf(maximo / bl);
	for (int y = 0; y < bh; y++) for (int x = 0; x < bw; x++) { float m = 0; for (int j = -al; j <= al; j++) for (int i = -al; i <= al; i++) { int a = x + i, b = y + j; if (a >= 0 && b >= 0 && a < bw && b < bh) m = MAX(m, g[b * bw + a]); } g2[y * bw + x] = m; }
	#pragma omp parallel for schedule(dynamic, 8)
	for (int y = 0; y < H; y++) for (int x = xa[y]; x < xb[y]; x++) {
		int i = y * W + x; float r = MAX(fabsf(k[i]), g2[(y / bl) * bw + x / bl]);
		if (r < .6f) { memcpy(o + 3 * i, c + 3 * i, 12); continue; }
		float s[3] = {c[3 * i], c[3 * i + 1], c[3 * i + 2]}, t = 1.f, ki = fabsf(k[i]);
		float rot = fmodf(52.9829189f * fmodf(.06711056f * x + .00583715f * y, 1.f), 1.f) * 6.2832f, cr = cosf(rot), sr = sinf(rot);
		if (ki > 1) { s[0] *= .3f; s[1] *= .3f; s[2] *= .3f; t = .3f; }
		for (int n = 0; n < N; n++) {
			float px = r * (dx[n] * cr - dy[n] * sr), py = r * (dx[n] * sr + dy[n] * cr); int X = (int)(x + px + .5f), Y = (int)(y + py + .5f);
			if (Y < 0 || Y >= H || X < xa[Y] || X >= xb[Y]) continue;
			int j = Y * W + X; float kj = k[j], d = r * dr[n], rj = fabsf(kj);
			if (z[j] > z[i] * 1.02f) rj = MIN(rj, ki); // o fundo não vaza por cima do que está em foco
			float a = MIN(MAX(rj - d + 1.f, 0.f), 1.f) / MAX(rj * rj, 1.f) * r * r;
			if (a <= 0) continue;
			a = MIN(a, 24.f); s[0] += a * c[3 * j]; s[1] += a * c[3 * j + 1]; s[2] += a * c[3 * j + 2]; t += a;
		}
		t = 1.f / t; for (int q = 0; q < 3; q++) o[3 * i + q] = s[q] * t;
	}
	free(k); free(g); free(g2);
}

// tapa os buracos que nenhum quadro-chave viu, com o vizinho mais distante
int tapa(float *ac, float *zs, int W, int H, const int *xa, const int *xb) {
	int falta = 0;
	for (int v = 0; v < 60; v++) {
		int n = 0; float *z2 = malloc(4L * W * H); memcpy(z2, zs, 4L * W * H);
		#pragma omp parallel for reduction(+:n)
		for (int y = 0; y < H; y++) for (int x = xa[y]; x < xb[y]; x++) { int i = y * W + x;
			if (ac[4 * i + 3] > 0) continue;
			float m = -1, s[3] = {0, 0, 0}, t = 0;
			for (int j = -1; j <= 1; j++) for (int k = -1; k <= 1; k++) { int X = x + k, Y = y + j; if (Y < 0 || Y >= H || X < xa[Y] || X >= xb[Y]) continue; int o = Y * W + X; if (z2[o] > 0 && z2[o] > m) m = z2[o]; }
			if (m < 0) { n++; continue; }
			for (int j = -1; j <= 1; j++) for (int k = -1; k <= 1; k++) { int X = x + k, Y = y + j; if (Y < 0 || Y >= H || X < xa[Y] || X >= xb[Y]) continue; int o = Y * W + X; if (z2[o] > m * .9f && ac[4 * o + 3] > 0) { for (int q = 0; q < 3; q++) s[q] += ac[4 * o + q] / ac[4 * o + 3]; t++; } }
			if (t > 0) { ac[4 * i] = s[0] / t * 1e-3f; ac[4 * i + 1] = s[1] / t * 1e-3f; ac[4 * i + 2] = s[2] / t * 1e-3f; ac[4 * i + 3] = 1e-3f; zs[i] = m; } else n++;
		}
		free(z2); if (!v) falta = n; if (!n) break;
	}
	return falta;
}

// revelação: tabela 3D em log2, com grão e vinheta
void revela(const float *c, int W, int H, const int *xa, const int *xb, const float *lut, int N, float la, float lb, float grao, float vin, unsigned semente, float sat, unsigned short *o) {
	#pragma omp parallel for schedule(static)
	for (int y = 0; y < H; y++) {
		unsigned r = semente * 2654435761u ^ (unsigned)(y * 7919 + 13);
		for (int x = xa[y]; x < xb[y]; x++) {
			int i = y * W + x; float p[3], X = (x + .5f) / W * 2 - 1, Y = (y + .5f) / H * 2 - 1, v = 1.f - vin * (X * X + Y * Y);
			int q0[3]; float fr[3];
			for (int q = 0; q < 3; q++) { float a = (log2f(MAX(c[3 * i + q] * v, 1e-7f)) - la) / (lb - la) * (N - 1); a = MIN(MAX(a, 0), N - 1.001f); q0[q] = (int)a; fr[q] = a - q0[q]; p[q] = 0; }
			for (int b = 0; b < 2; b++) for (int g = 0; g < 2; g++) for (int a = 0; a < 2; a++) {
				const float *l = lut + 3 * (((long)(q0[2] + b) * N + q0[1] + g) * N + q0[0] + a); float k = (a ? fr[0] : 1 - fr[0]) * (g ? fr[1] : 1 - fr[1]) * (b ? fr[2] : 1 - fr[2]);
				p[0] += k * l[0]; p[1] += k * l[1]; p[2] += k * l[2];
			}
			float lum = .2126f * p[0] + .7152f * p[1] + .0722f * p[2];
			float g = 0; for (int k = 0; k < 3; k++) { r = r * 1664525u + 1013904223u; g += (r >> 8) * (1.f / 16777216.f) - .5f; }
			g *= grao * (.35f + 1.3f * sqrtf(MAX(lum, 0)) * (1.f - .75f * lum));
			for (int q = 0; q < 3; q++) { float t = lum + (p[q] - lum) * sat + g; o[3 * i + q] = (unsigned short)(MIN(MAX(t, 0), 1) * 65535.f + .5f); }
		}
	}
}

// névoa com queda por altura. m: câmera->mundo (3x4, colunas x,y,z,pos), sol: direção para o sol
void nevoa(float *c, const float *z, int w, int h, float f, const float *m, float beta, float alt, float z0, const float *ar, const float *sol, const float *cs, float g, float ceu) {
	#pragma omp parallel for schedule(static)
	for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) {
		int i = y * w + x; float a = (x + .5f - w * .5f) / f, b = -(y + .5f - h * .5f) / f, l = sqrtf(a * a + b * b + 1);
		float d[3]; for (int q = 0; q < 3; q++) d[q] = (m[4 * q] * a + m[4 * q + 1] * b - m[4 * q + 2]) / l;
		int s = z[i] > 9e4f; float D = s ? ceu : z[i] * l, dz = d[2] * D, h0 = m[11] - z0, u = dz / alt, t;
		t = beta * expf(-MAX(h0, -20.f) / alt) * D * (fabsf(u) < 1e-3f ? 1.f : (1.f - expf(-u)) / u);
		t = expf(-MIN(t, 20.f));
		float mu = d[0] * sol[0] + d[1] * sol[1] + d[2] * sol[2], fa = (1 - g * g) / powf(1 + g * g - 2 * g * mu, 1.5f) * .25f;
		for (int q = 0; q < 3; q++) c[3 * i + q] = c[3 * i + q] * t + (ar[q] + cs[q] * fa) * (1 - t);
	}
}

// feixe de luz na fumaça: luz espalhada ao longo de um cone. o, a: origem e direção (mundo); m: câmera->mundo 3x4
void feixe(float *c, const float *z, int W, int H, const int *xa, const int *xb, float f, const float *m, const float *o, const float *a, float r0, float tg, float alc, const float *cor, const float *ru, int N, float t) {
	#pragma omp parallel for schedule(dynamic, 16)
	for (int y = 0; y < H; y++) for (int x = xa[y]; x < xb[y]; x++) {
		float u = (x + .5f - W * .5f) / f, v = -(y + .5f - H * .5f) / f, l = sqrtf(u * u + v * v + 1), d[3], w[3];
		for (int q = 0; q < 3; q++) { d[q] = (m[4 * q] * u + m[4 * q + 1] * v - m[4 * q + 2]) / l; w[q] = m[4 * q + 3] - o[q]; }
		float b = d[0] * a[0] + d[1] * a[1] + d[2] * a[2], dw = d[0] * w[0] + d[1] * w[1] + d[2] * w[2], aw = a[0] * w[0] + a[1] * w[1] + a[2] * w[2], den = MAX(1 - b * b, .02f);
		float s = (aw - b * dw) / den, k = (b * aw - dw) / den; // pontos mais próximos: s no feixe, k no raio
		if (s <= 0) { s = 0; k = -dw; } if (s > alc) { s = alc; k = b * alc - dw; }
		if (k < 0) { k = 0; s = MIN(MAX(aw, 0), alc); }
		float zr = z[y * W + x] * l; if (k > zr) { k = zr; s = MIN(MAX(aw + b * k, 0), alc); }
		float p[3], e = 0; for (int q = 0; q < 3; q++) { p[q] = w[q] + d[q] * k; float g = p[q] - a[q] * s; e += g * g; }
		float r = r0 + s * tg, g = e / (r * r); if (g > 6) continue;
		float i = expf(-2.2f * g) / r * (r0 + .25f) / sqrtf(den) * expf(-s / (alc * .55f)) * MIN(1.f, (alc - s) / (alc * .3f)) * MIN(1.f, k / 3.f);
		float nx = (o[0] + a[0] * s) * .045f + t * .021f + p[2] * .06f, ny = (o[1] + a[1] * s) * .045f + p[2] * .08f + t * .013f; nx -= floorf(nx); ny -= floorf(ny);
		int ix = (int)(nx * N) % N, iy = (int)(ny * N) % N; i *= .45f + 1.3f * ru[iy * N + ix];
		for (int q = 0; q < 3; q++) c[3 * (y * W + x) + q] += cor[q] * i;
	}
}

// partículas: imagem (cor pré-multiplicada + alfa) virada para a câmera. p = {x, y, prof, raio, giro, r, g, b, alfa, soma, qual}
void particulas(float *c, const float *z, int W, int H, const int *xa, const int *xb, const float *tex, int T, const float *p, int n, float mole) {
	#pragma omp parallel for schedule(dynamic, 8)
	for (int fy = 0; fy < H; fy += 32) for (int i = 0; i < n; i++) {
		const float *q = p + 11 * i; if (q[2] <= .05f) continue;
		float r = q[3]; int y0 = MAX(fy, (int)(q[1] - r)), y1 = MIN(MIN(fy + 32, H), (int)(q[1] + r) + 1); if (y0 >= y1) continue;
		float cs = cosf(q[4]) / r, sn = sinf(q[4]) / r; const float *tx = tex + (long)q[10] * T * T * 4;
		for (int y = y0; y < y1; y++) for (int x = MAX(xa[y], (int)(q[0] - r)); x < MIN(xb[y], (int)(q[0] + r) + 1); x++) {
			float dx = x + .5f - q[0], dy = y + .5f - q[1], u = (dx * cs + dy * sn) * .5f + .5f, v = (-dx * sn + dy * cs) * .5f + .5f;
			if (u < 0 || v < 0 || u >= 1 || v >= 1) continue;
			float a = MIN(MAX((z[y * W + x] - q[2]) / mole + 1.f, 0), 1); if (a <= 0) continue;
			float X = u * T - .5f, Y = v * T - .5f; int ix = (int)floorf(X), iy = (int)floorf(Y); float fx = X - ix, fyy = Y - iy, s[4] = {0, 0, 0, 0};
			for (int j = 0; j < 2; j++) for (int k = 0; k < 2; k++) { int a_ = ix + k, b_ = iy + j; if (a_ < 0 || b_ < 0 || a_ >= T || b_ >= T) continue; const float *e = tx + 4 * (b_ * T + a_); float w = (k ? fx : 1 - fx) * (j ? fyy : 1 - fyy); for (int g = 0; g < 4; g++) s[g] += w * e[g]; }
			float al = MIN(1.f, s[3] * q[8] * a); float *o = c + 3 * (y * W + x);
			for (int g = 0; g < 3; g++) o[g] = o[g] * (1 - al * (1 - q[9])) + s[g] * q[5 + g] * q[8] * a;
		}
	}
}
