// legal.cpp: legaliser for repeaters between large macros. stdin: "DW DH nBlock nCell nRow" (dbu), rows x0 y0 x1 orient(0 R0, 1 MX), blockages x0 y0 x1 y1, cells x y w p (lower left). Site 54, row 270.
// Cells already on a legal free site stay; the others go to the free position with the smallest |dx|+|dy|, narrow search first. stdout: x y row per cell.
#include <cstdio>
#include <vector>
#include <algorithm>
#include <cstdlib>
#include <cmath>
using namespace std; typedef long long L;
int main() {
  L W, H; int nb, nc, nr; if (scanf("%lld %lld %d %d %d", &W, &H, &nb, &nc, &nr) != 5) return 1; const int S = 54, R = 270; int NX = W/S, NY = H/R; vector<vector<char>> occ(NY, vector<char>(NX, 1)); vector<int> ro(NY, 0);
  for (int i = 0; i < nr; i++) { L a, b, c; int o; if (scanf("%lld %lld %lld %d", &a, &b, &c, &o) != 4) return 1; if (a % S || b % R) { fprintf(stderr, "row off grid\n"); return 1; } ro[b/R] = o; for (L x = a/S; x < min<L>(NX, c/S); x++) occ[b/R][x] = 0; }
  for (int i = 0; i < nb; i++) { L a, b, c, d; if (scanf("%lld %lld %lld %lld", &a, &b, &c, &d) != 4) return 1; for (int y = max(0LL, b/R); y < min<L>(NY, (d+R-1)/R); y++) for (int x = max(0LL, a/S); x < min<L>(NX, (c+S-1)/S); x++) occ[y][x] = 1; }
  // nb1[y][x]: next free / occupied skipping is done by direct scan, occupied stretches of macros are skipped with these tables
  vector<vector<int>> rt(NY, vector<int>(NX+1)), lt(NY, vector<int>(NX+1)); for (int y = 0; y < NY; y++) { rt[y][NX] = NX; for (int x = NX-1; x >= 0; x--) rt[y][x] = occ[y][x] ? rt[y][x+1] : x; int l = -1; for (int x = 0; x < NX; x++) { if (!occ[y][x]) l = x; lt[y][x] = l; } }
  struct C { L x, y; int w, id, p; }; vector<C> c(nc); for (int i = 0; i < nc; i++) { if (scanf("%lld %lld %d %d", &c[i].x, &c[i].y, &c[i].w, &c[i].p) != 4) return 1; c[i].w = (c[i].w+S-1)/S; c[i].id = i; } vector<pair<int, int>> out(nc, {-1, -1}); vector<int> todo;
  auto fr = [&](int y, int x, int w) { if (x < 0 || x+w > NX || y < 0 || y >= NY) return false; for (int i = 0; i < w; i++) if (occ[y][x+i]) return false; return true; };
  auto put = [&](int i, int y, int x) { for (int k = 0; k < c[i].w; k++) occ[y][x+k] = 1; out[i] = {x, y}; };
  double sum = 0, mx = 0; int fail = 0; size_t moved = 0; for (int pr = 1; pr >= 0; pr--) { todo.clear(); // cells with p = 1 (clock buffers, control flops and gates) first
  for (int i = 0; i < nc; i++) if (c[i].p == pr) { if (c[i].x % S == 0 && c[i].y % R == 0 && fr(c[i].y/R, c[i].x/S, c[i].w)) put(i, c[i].y/R, c[i].x/S); else todo.push_back(i); }
  sort(todo.begin(), todo.end(), [&](int a, int b) { return c[a].w != c[b].w ? c[a].w > c[b].w : c[a].x < c[b].x; });
  for (int i : todo) { L best = 1LL << 60; int bx = -1, by = -1; int y0 = min<L>(NY-1, max(0LL, (c[i].y+R/2)/R)), x0 = min<L>(NX-c[i].w, max(0LL, (c[i].x+S/2)/S)), w = c[i].w;
    for (int k = 0; k < 2*NY; k++) { int y = y0+((k & 1) ? (k+1)/2 : -(k/2)); L dy = llabs((L)y*R-c[i].y); if ((L)(k/2-1)*R > best) break; if (y < 0 || y >= NY || dy >= best) continue; 
      for (int x = x0; x+w <= NX; ) { if (dy+llabs((L)x*S-c[i].x) >= best) break; if (rt[y][x] > x) { x = rt[y][x]; continue; } if (fr(y, x, w)) { best = dy+llabs((L)x*S-c[i].x); bx = x; by = y; break; } x++; }
      for (int x = x0-1; x >= 0; ) { if (dy+llabs((L)x*S-c[i].x) >= best) break; if (lt[y][x] < x) { x = lt[y][x]; continue; } if (fr(y, x, w)) { best = dy+llabs((L)x*S-c[i].x); bx = x; by = y; break; } x--; } }
    if (bx < 0) { fail++; continue; } put(i, by, bx); sum += best; mx = max(mx, (double)best); }
  moved += todo.size(); }
  for (auto &p : out) printf("%d %d %d\n", p.first*S, p.second*R, p.second < 0 ? 0 : ro[p.second]);
  fprintf(stderr, "LEGAL %d cells, %zu moved, mean %.2f um, max %.1f um, failed %d\n", nc, moved, !moved ? 0 : sum/moved/1e3, mx/1e3, fail); return fail ? 2 : 0; }
