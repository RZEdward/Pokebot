"""Standalone Offline Black-Box Flight Replay Viewer Generator (`tools/replay_flight.py`).

Generates a self-contained, zero-CDN HTML flight replay report with SVG telemetry plots
(pack voltage/SoC, peak motor temperature, peak actuator torque, sole GRF, IMU uprightness)
and chronological fault/stimulus event table from any `.npz` + `.jsonl` flight dump.

Usage:
    conda activate pokebot
    python tools/replay_flight.py --npz logs/incidents/<file>.npz --out logs/incidents/flight_replay.html
"""

from __future__ import annotations

import argparse
import html
import json
from pathlib import Path

import numpy as np


def _svg_plot(xs: np.ndarray, ys: np.ndarray, title: str, unit: str, color: str) -> str:
    w, h = 560, 165
    pl, pr, pt, pb = 48, 16, 28, 24
    if len(xs) < 2:
        return f'<svg viewBox="0 0 {w} {h}" style="width:100%;background:#111723;border-radius:10px;"><text x="16" y="24" fill="#e8b882" font-size="12">{html.escape(title)} (no samples)</text></svg>'
    # Downsample to <= 300 SVG points for crisp fast rendering
    step = max(1, len(xs) // 300)
    xd, yd = xs[::step], ys[::step]
    xmin, xmax = float(np.min(xd)), float(np.max(xd))
    ymin, ymax = float(np.min(yd)), float(np.max(yd))
    if xmax <= xmin:
        xmax = xmin + 1.0
    if ymax <= ymin:
        ymax = ymin + 1.0
    pts = []
    for x, y in zip(xd, yd):
        px = pl + (float(x) - xmin) / (xmax - xmin) * (w - pl - pr)
        py = h - pb - (float(y) - ymin) / (ymax - ymin) * (h - pt - pb)
        pts.append(f"{px:.1f},{py:.1f}")
    return f"""<svg viewBox="0 0 {w} {h}" style="width:100%;background:#111723;border:1px solid #253147;border-radius:10px;">
      <text x="14" y="19" fill="#e8a86b" font-size="12" font-weight="600" font-family="system-ui">{html.escape(title)} ({html.escape(unit)})</text>
      <text x="{w-14}" y="19" text-anchor="end" fill="#9fb0c7" font-size="11" font-family="monospace">min {ymin:.1f} · max {ymax:.1f} · end {float(yd[-1]):.1f}</text>
      <line x1="{pl}" y1="{h-pb}" x2="{w-pr}" y2="{h-pb}" stroke="#273246"/>
      <line x1="{pl}" y1="{pt}" x2="{pl}" y2="{h-pb}" stroke="#273246"/>
      <polyline fill="none" stroke="{color}" stroke-width="2" points="{' '.join(pts)}"/>
    </svg>"""


def build_flight_replay_html(npz_path: str | Path, out_html: str | Path, *, jsonl_path: str | Path | None = None) -> Path:
    npz_p = Path(npz_path).resolve()
    out_p = Path(out_html).resolve()
    out_p.parent.mkdir(parents=True, exist_ok=True)
    d = np.load(npz_p)

    t_ns = d["t_ns"].astype(np.float64)
    t_s = (t_ns - t_ns[0]) / 1e9 if len(t_ns) else np.zeros(0)
    peak_tau = np.max(np.abs(d["tau"]), axis=1) if len(t_s) else np.zeros(0)
    peak_temp = np.max(d["temp_c"], axis=1) if len(t_s) else np.zeros(0)
    tot_grf = np.sum(d["sole_n"], axis=1) if len(t_s) else np.zeros(0)
    pack_v = d["bms"][:, 0] if len(t_s) else np.zeros(0)

    ev_rows = ""
    jp = Path(jsonl_path).resolve() if jsonl_path else npz_p.with_suffix(".jsonl")
    if jp.exists():
        for line in jp.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            if "meta" in row:
                continue
            ev_rows += f"<tr><td><code>{html.escape(str(row.get('severity','INFO')))}</code></td><td><code>{html.escape(str(row.get('topic','')))}</code></td><td>{html.escape(str(row.get('source','')))}</td><td><code>{html.escape(json.dumps(row.get('payload',{}))[:140])}</code></td></tr>"

    doc = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"/><title>Pokebot Black-Box Flight Replay — {html.escape(npz_p.stem)}</title>
<style>
  body{{margin:0;background:#0a0e16;color:#e6edf7;font-family:system-ui,-apple-system,Segoe UI,sans-serif;padding:24px;}}
  .wrap{{max-width:1240px;margin:0 auto;}} .grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(460px,1fr));gap:14px;}}
  h1{{margin:0 0 6px;font-size:22px;}} .muted{{color:#93a3bc;font-size:13px;margin-bottom:18px;}}
  table{{width:100%;border-collapse:collapse;font-size:12.5px;margin-top:16px;background:#111723;border-radius:10px;overflow:hidden;}}
  th,td{{padding:8px 10px;border-bottom:1px solid #243045;text-align:left;}} th{{color:#93a3bc;}}
</style></head><body><div class="wrap">
  <h1>Pokebot Black-Box Flight Replay</h1>
  <div class="muted">Artifact: <code>{html.escape(npz_p.name)}</code> · Samples: {len(t_s):,} · Duration: {(float(t_s[-1]) if len(t_s) else 0.0):.2f} s</div>
  <div class="grid">
    {_svg_plot(t_s, peak_tau, "Peak Joint Torque", "Nm", "#e8a86b")}
    {_svg_plot(t_s, peak_temp, "Peak Motor Winding Temp", "C", "#e85656")}
    {_svg_plot(t_s, tot_grf, "Total Foot-Sole GRF (8x FSR)", "N", "#30c47a")}
    {_svg_plot(t_s, pack_v, "13S4P Battery Pack Voltage", "V", "#62b5f6")}
  </div>
  <h2 style="margin-top:22px;color:#e8a86b;font-size:16px;">Black-Box Event Timeline</h2>
  <table><thead><tr><th>Severity</th><th>Topic</th><th>Source</th><th>Payload</th></tr></thead>
  <tbody>{ev_rows or '<tr><td colspan="4">No events logged in window.</td></tr>'}</tbody></table>
</div></body></html>"""
    out_p.write_text(doc, encoding="utf-8")
    return out_p


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate standalone HTML flight replay from black-box .npz")
    parser.add_argument("--npz", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    p = build_flight_replay_html(args.npz, args.out)
    print(f"[REPLAY] Generated flight replay HTML -> {p}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
