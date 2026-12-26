// gr.cpp: small 2-D negotiated-congestion global router for the floorplan sweeps (OpenROAD's router is used for the check of selected points).
// in : "W H g niter nm nn capHc capVc capHm capVm" (track capacity per um: channel, above macros), nm "x y w h", nn "k x y ..." (driver first)
// out: per net "length  dist(sink1) dist(sink2) ..." (um, along the routed tree); stderr: summary. Original work.
#include <bits/stdc++.h>
using namespace std; typedef float F; struct P { F x, y; }; struct E { int e; }; // edge id: 2*cell (to the right), 2*cell+1 (up)
int NX, NY; double g; vector<F> cap, hist; vector<int> use; double pf;
static inline double ec(int e) { double c = cap[e], u = use[e]+1; double o = u > c ? (u-c)/max<double>(4., c)*pf*8+pf*.2 : 0; double r = u/max(1., c); return (1+hist[e])*(1+o)+ (r > .7 ? (r-.7)*1.0 : 0); }
struct Net { vector<P> p; vector<int> cell; vector<int> ed; };
int main(int argc, char **argv) {
  double W, H; int nit, nm, nn; double chc, cvc, chm, cvm; if (scanf("%lf %lf %lf %d %d %d %lf %lf %lf %lf", &W, &H, &g, &nit, &nm, &nn, &chc, &cvc, &chm, &cvm) != 10) return 1; NX = ceil(W/g); NY = ceil(H/g); int NC = NX*NY; vector<double> cov(NC, 0);
  for (int m = 0; m < nm; m++) { double x, y, w, h; scanf("%lf %lf %lf %lf", &x, &y, &w, &h); for (int i = max(0., floor(x/g)); i < NX && i*g < x+w; i++) for (int j = max(0., floor(y/g)); j < NY && j*g < y+h; j++) cov[j*NX+i] += max(0., min(x+w, (i+1)*g)-max(x, i*g))*max(0., min(y+h, (j+1)*g)-max(y, j*g))/g/g; }
  cap.assign(2*NC, 0); use.assign(2*NC, 0); hist.assign(2*NC, 0); for (int c = 0; c < NC; c++) { double m = min(1., cov[c]); int i = c%NX, j = c/NX; if (i+1 < NX) cap[2*c] = g*(chc*(1-m)+chm*m); if (j+1 < NY) cap[2*c+1] = g*(cvc*(1-m)+cvm*m); }
  vector<Net> N(nn); for (auto &n : N) { int k; scanf("%d", &k); n.p.resize(k); n.cell.resize(k); for (int i = 0; i < k; i++) { scanf("%f %f", &n.p[i].x, &n.p[i].y); int a = min(NX-1, max(0, (int)(n.p[i].x/g))), b = min(NY-1, max(0, (int)(n.p[i].y/g))); n.cell[i] = b*NX+a; } }
  vector<double> dist(NC, 1e30); vector<int> from(NC, -1), st(NC, 0), intree(NC, 0); int stamp = 0; vector<int> tree;
  auto route = [&](Net &n, double marg, bool pat = false) { n.ed.clear(); stamp++; int T = stamp; tree.clear(); auto add = [&](int c) { if (intree[c] != T) { intree[c] = T; tree.push_back(c); } }; add(n.cell[0]); vector<int> todo; for (size_t i = 1; i < n.cell.size(); i++) if (n.cell[i] != n.cell[0]) todo.push_back(n.cell[i]); sort(todo.begin(), todo.end()); todo.erase(unique(todo.begin(), todo.end()), todo.end());
    if (todo.empty()) return; int x0 = 1e9, x1 = -1, y0 = 1e9, y1 = -1; for (int c : n.cell) { x0 = min(x0, c%NX); x1 = max(x1, c%NX); y0 = min(y0, c/NX); y1 = max(y1, c/NX); } int mg = 1+marg*(1+((x1-x0)+(y1-y0))*.15); if (marg == 0) mg = 0; x0 = max(0, x0-mg); y0 = max(0, y0-mg); x1 = min(NX-1, x1+mg); y1 = min(NY-1, y1+mg);
    while (!todo.empty()) { // nearest remaining pin (grid distance to the tree)
      size_t b = 0; int bd = 1e9; if (todo.size() > 1 || tree.size() > 1) for (size_t i = 0; i < todo.size(); i++) { int cx = todo[i]%NX, cy = todo[i]/NX; for (int t : tree) { int d = abs(t%NX-cx)+abs(t/NX-cy); if (d < bd) { bd = d; b = i; } } }
      int tg = todo[b]; todo.erase(todo.begin()+b); if (intree[tg] == T) continue; int tx = tg%NX, ty = tg/NX;
      if (pat) { // first pass: best of all L and Z shapes from the nearest tree cell
        int sc_ = -1, d0 = 1e9; for (int t : tree) { int d = abs(t%NX-tx)+abs(t/NX-ty); if (d < d0) { d0 = d; sc_ = t; } } int sx = sc_%NX, sy = sc_/NX; double bc = 1e30; vector<int> be, ce; auto seg = [&](int ax, int ay, int bx, int by, double &c) { if (ay == by) for (int i = min(ax, bx); i < max(ax, bx); i++) { ce.push_back(2*(ay*NX+i)); c += ec(2*(ay*NX+i)); } else for (int j = min(ay, by); j < max(ay, by); j++) { ce.push_back(2*(j*NX+ax)+1); c += ec(2*(j*NX+ax)+1); } };
        int stx = max(1, abs(sx-tx)/6), sty = max(1, abs(sy-ty)/6); for (int m = min(sx, tx); m <= max(sx, tx); m += stx) { ce.clear(); double c = m == sx || m == tx ? 0 : .15; seg(sx, sy, m, sy, c); seg(m, sy, m, ty, c); seg(m, ty, tx, ty, c); if (c < bc) { bc = c; be = ce; } } for (int m = min(sy, ty); m <= max(sy, ty); m += sty) { ce.clear(); double c = m == sy || m == ty ? 0 : .15; seg(sx, sy, sx, m, c); seg(sx, m, tx, m, c); seg(tx, m, tx, ty, c); if (c < bc) { bc = c; be = ce; } }
        for (int e : be) { add(e/2); add((e&1) ? e/2+NX : e/2+1); n.ed.push_back(e); } sort(n.ed.begin(), n.ed.end()); n.ed.erase(unique(n.ed.begin(), n.ed.end()), n.ed.end()); continue; }
      static int S2 = 0; static vector<int> vis; if (vis.empty()) vis.assign(NC, 0); S2++;
      priority_queue<pair<double, int>, vector<pair<double, int>>, greater<>> q; static vector<char> done; if (done.empty()) done.assign(NC, 0); static vector<int> dn; if (dn.empty()) dn.assign(NC, 0);
      for (int t : tree) { vis[t] = S2; dist[t] = 0; from[t] = -1; q.push({1.3*(abs(t%NX-tx)+abs(t/NX-ty)), t}); }
      while (!q.empty()) { int c = q.top().second; q.pop(); if (dn[c] == S2) continue; dn[c] = S2; if (c == tg) break; int i = c%NX, j = c/NX; auto rel = [&](int d, int e) { if (dn[d] == S2) return; double nd = dist[c]+ec(e); if (from[c] >= 0 && ((from[c]^e)&1)) nd += .15; if (vis[d] != S2 || nd < dist[d]) { vis[d] = S2; dist[d] = nd; from[d] = e; q.push({nd+1.3*(abs(d%NX-tx)+abs(d/NX-ty)), d}); } };
        if (i < x1) rel(c+1, 2*c); if (i > x0) rel(c-1, 2*(c-1)); if (j < y1) rel(c+NX, 2*c+1); if (j > y0) rel(c-NX, 2*(c-NX)+1); }
      int c = tg; add(c); while (from[c] >= 0) { int e = from[c]; n.ed.push_back(e); int a = e/2, b2 = (e&1) ? a+NX : a+1; c = (c == a) ? b2 : a; add(c); } }
    for (int e : n.ed) use[e]++; };
  vector<int> ord(nn); iota(ord.begin(), ord.end(), 0); auto bb = [&](int k) { int a = 1e9, b = -1, c = 1e9, d = -1; for (int q : N[k].cell) { a = min(a, q%NX); b = max(b, q%NX); c = min(c, q/NX); d = max(d, q/NX); } return b-a+d-c; }; vector<int> bs(nn); for (int k = 0; k < nn; k++) bs[k] = bb(k); stable_sort(ord.begin(), ord.end(), [&](int a, int b) { return bs[a] < bs[b]; });
  double ab = getenv("GRAB") ? atof(getenv("GRAB")) : .04; // give up after 3 iterations above this overflow
  double mxm = getenv("GRMG") ? atof(getenv("GRMG")) : 1e9; // E14: limit of the search window around a net (bounded detours)
  pf = .5; for (int k : ord) route(N[k], .5, true); double t0 = clock(); double ov = 0; long wl = 0; int it;
  for (it = 0;; it++) { ov = 0; wl = 0; for (int e = 0; e < 2*NC; e++) { wl += use[e]; if (use[e] > cap[e]) { ov += use[e]-cap[e]; } } fprintf(stderr, "it %d wl %.4g um overflow %.0f (%.3f%% of use)\n", it, wl*g, ov, 100*ov/wl); if (it >= nit || ov < 1 || (it >= 3 && ov > ab*wl)) break;
    for (int e = 0; e < 2*NC; e++) if (use[e] > cap[e]) hist[e] += min(1., .3*(use[e]-cap[e])/max<double>(4, cap[e])+.05); pf *= 1.5; if (pf > 60) pf = 60;
    for (int k : ord) { bool h = false; for (int e : N[k].ed) if (use[e] > cap[e]) { h = true; break; } if (!h) continue; for (int e : N[k].ed) use[e]--; route(N[k], min(mxm, 1+it*.5)); } }
  double sc = 0, su = 0, mx = 0; int full = 0, ne = 0; for (int e = 0; e < 2*NC; e++) if (cap[e] > 0) { sc += cap[e]; su += use[e]; ne++; mx = max(mx, use[e]/(double)cap[e]); full += use[e] > .9*cap[e]; }
  fprintf(stderr, "RESULT wl_um %.6g overflow_pct %.4f overflow %.0f mean_use %.4f full90 %.4f max %.2f iters %d\n", wl*g, 100*ov/wl, ov, su/sc, full/(double)ne, mx, it);
  // lengths: tree distance from the driver, plus the offsets inside the end cells
  vector<int> dd(NC), sv(NC, -1); vector<vector<int>> dummy; unordered_map<int, vector<int>> adj; for (int k = 0; k < nn; k++) { Net &n = N[k]; adj.clear(); for (int e : n.ed) { int a = e/2, b = (e&1) ? a+NX : a+1; adj[a].push_back(b); adj[b].push_back(a); } deque<int> q{n.cell[0]}; sv[n.cell[0]] = k; dd[n.cell[0]] = 0; while (!q.empty()) { int c = q.front(); q.pop_front(); for (int d : adj[c]) if (sv[d] != k) { sv[d] = k; dd[d] = dd[c]+1; q.push_back(d); } }
    auto man = [&](int a, int b) { return fabs(n.p[a].x-n.p[b].x)+fabs(n.p[a].y-n.p[b].y); }; double hx0 = 1e9, hx1 = -1, hy0 = 1e9, hy1 = -1; for (auto &p : n.p) { hx0 = min<double>(hx0, p.x); hx1 = max<double>(hx1, p.x); hy0 = min<double>(hy0, p.y); hy1 = max<double>(hy1, p.y); } double hp = hx1-hx0+hy1-hy0, len = n.p.size() == 2 ? 0 : max(hp, n.ed.size()*g); if (n.p.size() == 2) { int mn = abs(n.cell[0]%NX-n.cell[1]%NX)+abs(n.cell[0]/NX-n.cell[1]/NX); len = man(0, 1)+max(0, (int)n.ed.size()-mn)*g; } printf("%.1f", len);
    for (size_t i = 1; i < n.p.size(); i++) { int mn = abs(n.cell[0]%NX-n.cell[i]%NX)+abs(n.cell[0]/NX-n.cell[i]/NX); printf(" %.1f", man(0, i)+(sv[n.cell[i]] == k ? dd[n.cell[i]]-mn : 0)*g); } puts(""); }
}
