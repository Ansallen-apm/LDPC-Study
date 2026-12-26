// fp.cpp: macro placement by simulated annealing on rows of equal height. Double-height macros occupy fixed sites and are only permuted.
// in: "W R H gx gy  nitems nnets npinnets seed moves(M)" ; items: "w dbl" ; sites of double items: "ns" then "x row" (left edge, lower row)
//     nets: "weight k i1..ik" (bus level) ; pin nets: "k (item dx dy)*" (bit level, offsets from the lower left corner, used for the choice of the orientation)
// out: per item "x y orient" (lower left corner of the outline), then statistics on stderr. Original work.
#include <bits/stdc++.h>
using namespace std; typedef double D; static uint64_t S; static inline uint64_t rn() { S ^= S << 13; S ^= S >> 7; S ^= S << 17; return S; } static inline D ru() { return (rn() >> 11)*0x1p-53; }
struct Seg { int row; D x0, len; vector<int> it; D used = 0; };
int main() {
  D W, H, gx, gy; int R, ni, nn, np; long seed, mv; if (scanf("%lf %d %lf %lf %lf %d %d %d %ld %ld", &W, &R, &H, &gx, &gy, &ni, &nn, &np, &seed, &mv) != 10) return 1; S = seed*7919+12345; mv *= 1000000;
  vector<D> w(ni); vector<int> dbl(ni); for (int i = 0; i < ni; i++) scanf("%lf %d", &w[i], &dbl[i]);
  int ns; scanf("%d", &ns); vector<pair<D, int>> site(ns); for (auto &s : site) scanf("%lf %d", &s.first, &s.second);
  vector<D> wt(nn), cost(nn); vector<vector<int>> nt(nn), in(ni); for (int n = 0; n < nn; n++) { int k; scanf("%lf %d", &wt[n], &k); nt[n].resize(k); for (int &i : nt[n]) { scanf("%d", &i); in[i].push_back(n); } }
  vector<vector<array<float, 3>>> pn(np); for (auto &p : pn) { int k; scanf("%d", &k); p.resize(k); for (auto &q : p) scanf("%f %f %f", &q[0], &q[1], &q[2]); }
  // E14: timing terms "limit weight ka kb centre a.. b..": f = max distance centre-a + max distance centre-b; cost = weight*((f-limit)/100)^2 above the limit
  int n0 = nn, nt2 = 0; scanf("%d", &nt2); vector<D> lim(nn, 0); vector<int> ka(nn, 0); for (int q = 0; q < nt2; q++) { D l, z; int a, b, c; scanf("%lf %lf %d %d %d", &l, &z, &a, &b, &c); vector<int> v{c}; for (int i = 0; i < a+b; i++) { int t; scanf("%d", &t); v.push_back(t); } for (int t : v) in[t].push_back(nn); nt.push_back(v); wt.push_back(z); cost.push_back(0); lim.push_back(l); ka.push_back(a); nn++; }
  vector<D> x(ni), y(ni); vector<int> sg(ni, -1), st(ni, -1), D2, S1; for (int i = 0; i < ni; i++) (dbl[i] ? D2 : S1).push_back(i);
  assert((int)D2.size() <= ns); D pitch = H+gy; vector<vector<pair<D, D>>> cut(R); vector<int> siteit(ns, -1);
  for (size_t k = 0; k < D2.size(); k++) { int i = D2[k]; st[i] = k; siteit[k] = i; }
  D wd = 0; for (int i : D2) wd = max(wd, w[i]+gx); for (size_t k = 0; k < D2.size(); k++) for (int r = 0; r < 2; r++) cut[site[k].second+r].push_back({site[k].first, site[k].first+wd});
  auto putd = [&](int i) { x[i] = site[st[i]].first+wd/2; y[i] = (site[st[i]].second+1)*pitch; }; for (int i : D2) putd(i);
  vector<Seg> sq; for (int r = 0; r < R; r++) { sort(cut[r].begin(), cut[r].end()); D p = 0; for (auto &c : cut[r]) { if (c.first-p > 5) { Seg s; s.row = r; s.x0 = p; s.len = c.first-p; sq.push_back(s); } p = c.second; } if (W-p > 5) { Seg s; s.row = r; s.x0 = p; s.len = W-p; sq.push_back(s); } }
  shuffle(S1.begin(), S1.end(), mt19937(seed)); stable_sort(S1.begin(), S1.end(), [&](int a, int b) { return w[a] > w[b]; });
  for (int i : S1) { int b = -1; for (size_t s = 0; s < sq.size(); s++) if (b < 0 || sq[s].len-sq[s].used > sq[b].len-sq[b].used) b = s; sq[b].it.push_back(i); sq[b].used += w[i]+gx; sg[i] = b; }
  auto pack = [&](Seg &s) { D sl = (s.len-s.used)/max<size_t>(1, s.it.size()), p = s.x0; for (int i : s.it) { D q = w[i]+gx+sl; x[i] = p+q/2; y[i] = (s.row+.5)*pitch; p += q; } }; for (auto &s : sq) { shuffle(s.it.begin(), s.it.end(), mt19937(seed)); pack(s); }
  auto tf = [&](int n) { auto &v = nt[n]; D f[2] = {0, 0}; for (size_t k = 1; k < v.size(); k++) { D q = fabs(x[v[k]]-x[v[0]])+fabs(y[v[k]]-y[v[0]]); D &g = f[(int)k > ka[n]]; g = max(g, q); } return f[0]+f[1]; };
  auto hp = [&](int n) { if (n >= n0) { D e = max(0., tf(n)-lim[n])/100; return wt[n]*e*e; } D a = 1e18, b = -1e18, c = 1e18, d = -1e18; for (int i : nt[n]) { a = min(a, x[i]); b = max(b, x[i]); c = min(c, y[i]); d = max(d, y[i]); } return wt[n]*(b-a+d-c); };
  D tot = 0; for (int n = 0; n < nn; n++) tot += cost[n] = hp(n); D ini = tot; vector<int> mark(nn, 0); int mk = 0; vector<int> af; vector<D> nc; vector<int> ch;
  auto over = [&](const Seg &s) { return max(0., s.used-s.len); }; D PEN = tot/ni*.2, T = tot/ni*.3, T0 = T, Te = T*1e-4; D ov = 0; for (auto &s : sq) ov += over(s);
  auto eval = [&]() { mk++; af.clear(); nc.clear(); D d = 0; for (int i : ch) for (int n : in[i]) if (mark[n] != mk) { mark[n] = mk; af.push_back(n); D c = hp(n); nc.push_back(c); d += c-cost[n]; } return d; };
  auto take = [&](D d) { for (size_t k = 0; k < af.size(); k++) cost[af[k]] = nc[k]; tot += d; };
  time_t t0 = time(0);
  for (long m = 0; m < mv; m++) { if (m%1024 == 0) T = T0*pow(Te/T0, (D)m/mv); ch.clear(); D u = ru();
    if (D2.size() > 1 && u < .1) { int a = D2[rn()%D2.size()], b = D2[rn()%D2.size()]; if (a == b) continue; swap(st[a], st[b]); putd(a); putd(b); ch = {a, b}; D d = eval(); if (d <= 0 || ru() < exp(-d/T)) take(d); else { swap(st[a], st[b]); putd(a); putd(b); } continue; }
    if (u < .8) { int a = S1[rn()%S1.size()], b = S1[rn()%S1.size()]; if (a == b) continue; int sa = sg[a], sb = sg[b]; Seg &A = sq[sa], &B = sq[sb]; bool eq = fabs(w[a]-w[b]) < 1e-6; if (!eq && ru() > .15) continue;
      int pa = find(A.it.begin(), A.it.end(), a)-A.it.begin(), pb = find(B.it.begin(), B.it.end(), b)-B.it.begin(); D o0 = over(A)+(sa != sb ? over(B) : 0); auto sw = [&]() { swap(A.it[pa], B.it[pb]); swap(sg[a], sg[b]); };
      if (eq) { sw(); swap(x[a], x[b]); swap(y[a], y[b]); ch = {a, b}; D d = eval(); if (d <= 0 || ru() < exp(-d/T)) take(d); else { sw(); swap(x[a], x[b]); swap(y[a], y[b]); } continue; }
      D ua = A.used, ub = B.used; sw(); if (sa != sb) { A.used += w[b]-w[a]; B.used += w[a]-w[b]; } pack(A); if (sa != sb) pack(B); ch = A.it; if (sa != sb) ch.insert(ch.end(), B.it.begin(), B.it.end()); D o1 = over(A)+(sa != sb ? over(B) : 0); D d = eval()+PEN*(o1-o0);
      if (d <= 0 || ru() < exp(-d/T)) { take(d-PEN*(o1-o0)); ov += o1-o0; } else { sw(); A.used = ua; B.used = ub; pack(A); if (sa != sb) pack(B); } }
    else { int a = S1[rn()%S1.size()], sa = sg[a], sb = rn()%sq.size(); if (ru() > .15) continue; Seg &A = sq[sa], &B = sq[sb]; vector<int> ia = A.it, ib = B.it; D ua = A.used, ub = B.used, o0 = over(A)+(sa != sb ? over(B) : 0);
      A.it.erase(find(A.it.begin(), A.it.end(), a)); B.it.insert(B.it.begin()+rn()%(B.it.size()+1), a); A.used -= w[a]+gx; B.used += w[a]+gx; sg[a] = sb; pack(A); if (sa != sb) pack(B); ch = B.it; if (sa != sb) ch.insert(ch.end(), A.it.begin(), A.it.end());
      D o1 = over(A)+(sa != sb ? over(B) : 0), d = eval()+PEN*(o1-o0); if (d <= 0 || ru() < exp(-d/T)) { take(d-PEN*(o1-o0)); ov += o1-o0; } else { A.it = ia; B.it = ib; A.used = ua; B.used = ub; sg[a] = sa; pack(A); if (sa != sb) pack(B); } } }
  { D wl = 0, wx = 0; for (int n = 0; n < n0; n++) wl += hp(n); for (int n = n0; n < nn; n++) wx = max(wx, tf(n)-lim[n]); if (nt2) fprintf(stderr, "wire cost %.4g, worst timing term %.0f um over its limit\n", wl, wx); }
  fprintf(stderr, "bus HPWL %.4g -> %.4g um*bit, row overflow %.2f um, %ld s\n", ini, tot, ov, (long)(time(0)-t0));
  // orientation: 0 R0, 1 MY (x mirrored), 2 MX (y mirrored), 3 R180
  vector<int> o(ni, 0); vector<vector<int>> pi(ni); for (int n = 0; n < np; n++) for (auto &q : pn[n]) if (pi[(int)q[0]].empty() || pi[(int)q[0]].back() != n) pi[(int)q[0]].push_back(n);
  auto ph = [&](int n) { D a = 1e18, b = -1e18, c = 1e18, d = -1e18; for (auto &q : pn[n]) { int i = q[0]; D hh = dbl[i] ? 2*H+gy : H, X = x[i]-w[i]/2+(o[i]&1 ? w[i]-q[1] : q[1]), Y = y[i]-hh/2+(o[i]&2 ? hh-q[2] : q[2]); a = min(a, X); b = max(b, X); c = min(c, Y); d = max(d, Y); } return b-a+d-c; };
  D p0 = 0; for (int n = 0; n < np; n++) p0 += ph(n); for (int z = 0; z < 3; z++) for (int i = 0; i < ni; i++) { D b = 1e18; int bo = 0; for (int k = 0; k < 4; k++) { o[i] = k; D c = 0; for (int n : pi[i]) c += ph(n); if (c < b) { b = c; bo = k; } } o[i] = bo; }
  D p1 = 0; for (int n = 0; n < np; n++) p1 += ph(n); fprintf(stderr, "pin HPWL %.5g -> %.5g um after orientation\n", p0, p1);
  for (int i = 0; i < ni; i++) printf("%.3f %.3f %d\n", x[i]-w[i]/2, y[i]-(dbl[i] ? H+gy/2 : H/2), o[i]); return ov > 1e-6 ? 3 : 0; }
