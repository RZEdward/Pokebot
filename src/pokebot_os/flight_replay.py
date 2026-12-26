"""Standalone Offline Black-Box Flight Replay Viewer Generator (`src/pokebot_os/flight_replay.py`).

Generates a self-contained, zero-CDN HTML flight replay report with SVG telemetry plots
(pack voltage/SoC, peak motor temperature, peak actuator torque, sole GRF) with accurate
min/max headers (never fabricating peaks on constant signals), Y-axis ticks, X-axis time
labels, and a timestamped chronological fault/stimulus event table.
"""

from __future__ import annotations

import html
import json
from pathlib import Path

import numpy as np


def _svg_plot(xs: np.ndarray, ys: np.ndarray, title: str, unit: str, color: str) -> str:
    w, h = 580, 185
    pl, pr, pt, pb = 54, 18, 30, 30
    if len(xs) < 2:
        return (
            f'<svg viewBox="0 0 {w} {h}" style="width:100%;background:#111723;border:1px solid #253147;border-radius:10px;">'
            f'<text x="16" y="24" fill="#e8b882" font-size="12">{html.escape(title)} (no samples)</text></svg>'
        )
    step = max(1, len(xs) // 320)
    xd, yd = xs[::step], ys[::step]
    xmin, xmax = float(np.min(xd)), float(np.max(xd))
    real_ymin, real_ymax = float(np.min(yd)), float(np.max(yd))
    real_end = float(yd[-1])

    plot_xmin, plot_xmax = xmin, (xmax if xmax > xmin else xmin + 1.0)
    if real_ymax > real_ymin:
        pad = 0.08 * (real_ymax - real_ymin)
        plot_ymin = max(0.0, real_ymin - pad) if real_ymin >= 0.0 else (real_ymin - pad)
        plot_ymax = real_ymax + pad
    else:
        pad = max(0.5, abs(real_ymin) * 0.05)
        plot_ymin = max(0.0, real_ymin - pad) if real_ymin >= 0.0 else (real_ymin - pad)
        plot_ymax = real_ymax + pad

    pts = []
    for x, y in zip(xd, yd):
        px = pl + (float(x) - plot_xmin) / (plot_xmax - plot_xmin) * (w - pl - pr)
        py = h - pb - (float(y) - plot_ymin) / (plot_ymax - plot_ymin) * (h - pt - pb)
        pts.append(f"{px:.1f},{py:.1f}")

    ymid = 0.5 * (plot_ymin + plot_ymax)
    xmid = 0.5 * (plot_xmin + plot_xmax)
    y_top_px = pt
    y_mid_px = pt + 0.5 * (h - pt - pb)
    y_bot_px = h - pb

    return f"""<svg viewBox="0 0 {w} {h}" style="width:100%;background:#111723;border:1px solid #253147;border-radius:10px;">
      <text x="14" y="19" fill="#e8a86b" font-size="12" font-weight="600" font-family="system-ui">{html.escape(title)} ({html.escape(unit)})</text>
      <text x="{w-14}" y="19" text-anchor="end" fill="#9fb0c7" font-size="11" font-family="monospace">min {real_ymin:.2f} · max {real_ymax:.2f} · end {real_end:.2f}</text>
      <line x1="{pl}" y1="{y_top_px}" x2="{w-pr}" y2="{y_top_px}" stroke="#1d2739" stroke-dasharray="3,3"/>
      <line x1="{pl}" y1="{y_mid_px:.1f}" x2="{w-pr}" y2="{y_mid_px:.1f}" stroke="#1d2739" stroke-dasharray="3,3"/>
      <line x1="{pl}" y1="{y_bot_px}" x2="{w-pr}" y2="{y_bot_px}" stroke="#2c3a52"/>
      <line x1="{pl}" y1="{pt}" x2="{pl}" y2="{y_bot_px}" stroke="#2c3a52"/>
      <text x="{pl-6}" y="{y_top_px+4}" text-anchor="end" fill="#7f91ac" font-size="10" font-family="monospace">{plot_ymax:.1f}</text>
      <text x="{pl-6}" y="{y_mid_px+4:.1f}" text-anchor="end" fill="#7f91ac" font-size="10" font-family="monospace">{ymid:.1f}</text>
      <text x="{pl-6}" y="{y_bot_px+3}" text-anchor="end" fill="#7f91ac" font-size="10" font-family="monospace">{plot_ymin:.1f}</text>
      <text x="{pl}" y="{h-9}" text-anchor="start" fill="#7f91ac" font-size="10" font-family="monospace">{plot_xmin:.2f}s</text>
      <text x="{(pl + w - pr)/2:.1f}" y="{h-9}" text-anchor="middle" fill="#7f91ac" font-size="10" font-family="monospace">{xmid:.2f}s</text>
      <text x="{w-pr}" y="{h-9}" text-anchor="end" fill="#7f91ac" font-size="10" font-family="monospace">{plot_xmax:.2f}s</text>
      <polyline fill="none" stroke="{color}" stroke-width="2.1" stroke-linejoin="round" points="{' '.join(pts)}"/>
    </svg>"""


def build_flight_replay_html(
    npz_path: str | Path,
    out_html: str | Path,
    *,
    jsonl_path: str | Path | None = None,
    source_label: str | None = None,
) -> Path:
    """Render a standalone zero-CDN HTML flight replay report from `.npz` + `.jsonl`."""
    npz_p = Path(npz_path).resolve()
    out_p = Path(out_html).resolve()
    out_p.parent.mkdir(parents=True, exist_ok=True)
    with np.load(npz_p) as d:
        t_ns = d["t_ns"].astype(np.float64)
        t0_ns = float(t_ns[0]) if len(t_ns) else 0.0
        t_s = (t_ns - t0_ns) / 1e9 if len(t_ns) else np.zeros(0)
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
            ev_t_ns = row.get("t_ns")
            if ev_t_ns is not None and len(t_ns):
                rel_s = (float(ev_t_ns) - t0_ns) / 1e9
                t_str = f"t {rel_s:+.3f}s"
            else:
                t_str = "—"
            ev_rows += (
                f"<tr><td><code>{html.escape(t_str)}</code></td>"
                f"<td><code>{html.escape(str(row.get('severity', 'INFO')))}</code></td>"
                f"<td><code>{html.escape(str(row.get('topic', '')))}</code></td>"
                f"<td>{html.escape(str(row.get('source', '')))}</td>"
                f"<td><code>{html.escape(json.dumps(row.get('payload', {}))[:160])}</code></td></tr>"
            )

    display_src = source_label or npz_p.name
    doc = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"/><title>Pokebot Black-Box Flight Replay — {html.escape(display_src)}</title>
<style>
  body{{margin:0;background:#0a0e16;color:#e6edf7;font-family:system-ui,-apple-system,Segoe UI,sans-serif;padding:24px;}}
  .wrap{{max-width:1260px;margin:0 auto;}} .grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(480px,1fr));gap:14px;}}
  h1{{margin:0 0 6px;font-size:22px;}} .muted{{color:#93a3bc;font-size:13px;margin-bottom:18px;}}
  table{{width:100%;border-collapse:collapse;font-size:12.5px;margin-top:16px;background:#111723;border-radius:10px;overflow:hidden;}}
  th,td{{padding:8px 10px;border-bottom:1px solid #243045;text-align:left;}} th{{color:#93a3bc;}}
</style></head><body><div class="wrap">
  <h1>Pokebot Black-Box Flight Replay</h1>
  <div class="muted">Source: <code>{html.escape(display_src)}</code> · Samples: {len(t_s):,} · Duration: {(float(t_s[-1]) if len(t_s) else 0.0):.2f} s</div>
  <div class="grid">
    {_svg_plot(t_s, peak_tau, "Peak Joint Torque", "Nm", "#e8a86b")}
    {_svg_plot(t_s, peak_temp, "Peak Motor Winding Temp", "C", "#e85656")}
    {_svg_plot(t_s, tot_grf, "Total Foot-Sole GRF (8x FSR)", "N", "#30c47a")}
    {_svg_plot(t_s, pack_v, "13S4P Battery Pack Voltage", "V", "#62b5f6")}
  </div>
  <h2 style="margin-top:22px;color:#e8a86b;font-size:16px;">Black-Box Event Timeline</h2>
  <table><thead><tr><th>Time</th><th>Severity</th><th>Topic</th><th>Source</th><th>Payload</th></tr></thead>
  <tbody>{ev_rows or '<tr><td colspan="5">No events logged in window.</td></tr>'}</tbody></table>
</div></body></html>"""
    out_p.write_text(doc, encoding="utf-8")
    return out_p
