# Changelog

## 1.0.0 — 2026-06-07

Initial release.

- Add-In polls `<bridge_root>/queue/` for `.py` files
- Scripts run on Fusion's main thread via a custom event
- Stdout/stderr/return value captured into `<bridge_root>/logs/<id>.json`
- Scripts archived to `<bridge_root>/done/` after execution
- `claude-fusion` CLI submits scripts and prints back the result
- Works with Fusion 360 Personal license (no external services)
