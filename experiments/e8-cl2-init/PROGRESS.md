# E8 PROGRESS
- RTL options ISO/LATCH/WP/DMX + constant-shift lanes (gen_e8.py) written; quick check bf0, bf_n: 0 mismatch.
- Work dir /tmp/claude-0/s/274633766428/scratchpad/e8 ; chain logs in /tmp/claude-0/s/274633766428/scratchpad/e8/log. Next: dump+flow for bf0,bf_g,bf_n,bf_d; verify.sh full; path timing (rtl/bf_path.sv); analysis; REPORT.
- 09:35: added bf_r (radix-4 shifters), bf_d (+DMX); latch gate fixed (NOR2x2); weight pipeline LS=6 meets +38 ps @1 GHz, +1 cycle/iter. path.py: write path slack 262 (E6) -> 164 ps with latch.
- Chains: c1 = bf0,bf_g,bf_d flow; c2 = verify all; c3 = bf_r,bf_n flow (after c2). Then: analyze8.py, ab_energy.py, REPORT.
bf_d init 0.46x (C1 pass), area -2.5%, decode 0.52-0.56x. bf_g 0.61 (C1 miss). waiting c2 verify, c3 (bf_r,bf_n flow), c4 glitch composites
- DONE: all runs finished, REPORT.md written. Optional follow-ups: 4-stage weight pipeline, P&R of the write lanes, wire sensitivity.
