# Shared rules, round 2 (E4-E6). COMMON.md still applies except where changed here.

- Read first: `00-overview.md` section 1, `dse/README.md`, and the reports of E1-E3 that touch your task.
- Targets are DEFAULTS, not a fixed spec: 4KB, rate 0.89, dv=4, UBER 1e-15 (FER about 3.3e-11). Architectures A (CL2 + min-sum) and
  B (single layered min-sum) are both kept. Expose every parameter in `dse/README.md` as an option; never hard-code one.
- Emit `dse_rows.csv` in the format of `dse/README.md`, besides your own tables.
- Main soft channel is now Student-t nu=10 (`*_t10_*`, `sim/channels_measured_tail.py`); report MI with RBER. Hard read: BSC.
- Write pass/fail criteria to `PREREG.md` before the runs that decide them. Log any later change with the reason. A criterion that
  was missed is reported as missed, even narrowly.
- Tune with seed 7; discovery and validation use other, distinct seeds. Many configs compared at once: re-run the winner on a fresh seed.
- IS covers listed trapping sets only. Never present an IS value as proof that a target is met. Every changed decoder or code needs
  its own list check: collect direct-MC failures and report the share the list missed.
- The E3 tools need `build.sh` (AVX-512 VBMI). Copy tools from other experiments into your folder; do not edit other folders or `sim/`.
- CPU: 4 cores shared. E4: 2 threads, E5: 1, E6: 1. Run long jobs in the background. Total wall-clock target: about 4 hours; if short
  of time, cut scope and say so.
- No git commands, nothing published, no files over 1 MB in your folder unless needed to reproduce (compress lists; no raw dumps).
  Keep downloaded third-party files (PDK, libraries, OSS) in the scratchpad, not the repository; give source and licence in the report.
- Report in Traditional Chinese (`REPORT.md`, English technical terms), conclusions first, under about 200 lines. Mark measured / IS /
  synthesised / modelled / assumed. Final message to the coordinator: under 40 lines.
