# Shared rules, round 3 (E7 onward). COMMON.md and COMMON2.md still apply except where changed here.

- Reference decoder is `u8` (see `dse/README.md`); amp 7 with x12/16 is kept only as the comparison.
- Reuse the E6 flow by copying it into your own folder. Do not edit other experiment folders, `sim/`, or shared docs.
  The E6 work directory in the scratchpad is read-only: copy from it, work in your own scratchpad directory.
- Compare designs only under the same flow, library, stimulus and seeds. Report timing at the achieved clock; never quote an unmet
  1 GHz as achieved.
- Save progress to files as you go, so the work can be resumed after an interruption (`PROGRESS.md` in your folder, short).
- CPU: 4 cores shared; 2 threads per experiment at most. Wall-clock target 4 hours. If short of time, cut scope and say so.
- No git commands, nothing published, no third-party files in the repository, no files over 1 MB.
- `PREREG.md` before deciding runs; `REPORT.md` in Traditional Chinese, conclusions first, under 150 lines; `dse_rows.csv`.
- Final message to the coordinator: under 40 lines, including what failed or was not done.
