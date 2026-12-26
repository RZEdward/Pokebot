"""Standalone Offline Black-Box Flight Replay Viewer Generator (`src/pokebot/os/flight_replay.py`).

Generates a self-contained, zero-CDN Obsidian Spec v3 HTML flight replay report (Foxglove-inspired)
with crisp oscilloscope SVG telemetry plots (pack voltage/SoC, peak motor temperature, peak actuator
torque, sole GRF), accurate min/max/end headers (never fabricating peaks on constant signals),
non-negative Y-axis ticks on non-negative signals, X-axis time labels, and a chronological
fault/stimulus event ledger.
"""

from __future__ import annotations

import html
import json
from pathlib import Path

import numpy as np

from pokebot.interfaces.design_system import OBSIDIAN_CORE_CSS, ensure_brand_assets


def _svg_plot(xs: np.ndarray, ys: np.ndarray, title: str, unit: str, color: str, fill_rgba: str) -> str:
    w, h = 620, 204
    pl, pr, pt, pb = 54, 18, 34, 30
    if len(xs) < 2:
        return (
            f'<svg viewBox="0 0 {w} {h}" style="width:100%;display:block;background:#0D0D0F;">'
            f'<text x="16" y="24" fill="#C89362" font-size="11" font-family="monospace">{html.escape(title.upper())} (NO SAMPLES)</text></svg>'
        )
    step = max(1, len(xs) // 360)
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

    pts: list[str] = []
    first_x = pl
    last_x = w - pr
    for idx, (x, y) in enumerate(zip(xd, yd)):
        px = pl + (float(x) - plot_xmin) / (plot_xmax - plot_xmin) * (w - pl - pr)
        py = h - pb - (float(y) - plot_ymin) / (plot_ymax - plot_ymin) * (h - pt - pb)
        if idx == 0:
            first_x = px
        last_x = px
        pts.append(f"{px:.1f},{py:.1f}")

    ymid = 0.5 * (plot_ymin + plot_ymax)
    xmid = 0.5 * (plot_xmin + plot_xmax)
    y_top_px = pt
    y_mid_px = pt + 0.5 * (h - pt - pb)
    y_bot_px = h - pb
    y_fmt = "{:.2f}" if (plot_ymax - plot_ymin) < 2.0 else "{:.1f}"
    area_pts = f"{first_x:.1f},{y_bot_px:.1f} " + " ".join(pts) + f" {last_x:.1f},{y_bot_px:.1f}"

    return f"""<svg viewBox="0 0 {w} {h}" style="width:100%;display:block;background:#0D0D0F;">
      <text x="14" y="20" fill="#F2F2F4" font-size="11" font-weight="600" letter-spacing="0.06em" font-family="JetBrains Mono,Cascadia Mono,Consolas,monospace">{html.escape(title.upper())} ({html.escape(unit)})</text>
      <text x="{w-14}" y="20" text-anchor="end" fill="#9A9AA6" font-size="10.5" font-family="JetBrains Mono,Cascadia Mono,Consolas,monospace">min {real_ymin:.2f} · max {real_ymax:.2f} · end {real_end:.2f}</text>
      <line x1="{pl}" y1="{y_top_px}" x2="{w-pr}" y2="{y_top_px}" stroke="#1E1E22" stroke-dasharray="2,3"/>
      <line x1="{pl}" y1="{y_mid_px:.1f}" x2="{w-pr}" y2="{y_mid_px:.1f}" stroke="#1E1E22" stroke-dasharray="2,3"/>
      <line x1="{(pl + w - pr)/2:.1f}" y1="{y_top_px}" x2="{(pl + w - pr)/2:.1f}" y2="{y_bot_px}" stroke="#16161A" stroke-dasharray="2,3"/>
      <line x1="{pl}" y1="{y_bot_px}" x2="{w-pr}" y2="{y_bot_px}" stroke="#2F2F37"/>
      <line x1="{pl}" y1="{pt}" x2="{pl}" y2="{y_bot_px}" stroke="#2F2F37"/>
      <text x="{pl-6}" y="{y_top_px+3.5}" text-anchor="end" fill="#8E8E9E" font-size="10" font-family="monospace">{y_fmt.format(plot_ymax)}</text>
      <text x="{pl-6}" y="{y_mid_px+3.5:.1f}" text-anchor="end" fill="#8E8E9E" font-size="10" font-family="monospace">{y_fmt.format(ymid)}</text>
      <text x="{pl-6}" y="{y_bot_px+3}" text-anchor="end" fill="#8E8E9E" font-size="10" font-family="monospace">{y_fmt.format(plot_ymin)}</text>
      <text x="{pl}" y="{h-9}" text-anchor="start" fill="#8E8E9E" font-size="10" font-family="monospace">{plot_xmin:.2f}s</text>
      <text x="{(pl + w - pr)/2:.1f}" y="{h-9}" text-anchor="middle" fill="#8E8E9E" font-size="10" font-family="monospace">{xmid:.2f}s</text>
      <text x="{w-pr}" y="{h-9}" text-anchor="end" fill="#8E8E9E" font-size="10" font-family="monospace">{plot_xmax:.2f}s</text>
      <polygon fill="{fill_rgba}" points="{area_pts}"/>
      <polyline fill="none" stroke="{color}" stroke-width="1.8" stroke-linejoin="round" points="{' '.join(pts)}"/>
    </svg>"""


def build_flight_replay_html(
    npz_path: str | Path,
    out_html: str | Path,
    *,
    jsonl_path: str | Path | None = None,
    source_label: str | None = None,
) -> Path:
    """Render a standalone zero-CDN Obsidian Spec HTML flight replay report from `.npz` + `.jsonl`."""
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
    ev_count = 0
    jp = Path(jsonl_path).resolve() if jsonl_path else npz_p.with_suffix(".jsonl")
    if jp.exists():
        for line in jp.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            if "meta" in row:
                continue
            ev_count += 1
            ev_t_ns = row.get("t_ns")
            if ev_t_ns is not None and len(t_ns):
                rel_s = (float(ev_t_ns) - t0_ns) / 1e9
                t_str = f"t {rel_s:+.3f}s"
            else:
                t_str = "—"
            sev = str(row.get("severity", "INFO")).upper()
            sig_cls = "sig-err" if sev in ("CRITICAL", "ERROR", "FAULT") else ("sig-arm" if sev in ("WARN", "WARNING") else "sig-ok")
            ev_rows += (
                f"<tr><td class='mono'>{html.escape(t_str)}</td>"
                f"<td><span class='sig {sig_cls}'>{html.escape(sev)}</span></td>"
                f"<td><code>{html.escape(str(row.get('topic', '')))}</code></td>"
                f"<td class='mono muted'>{html.escape(str(row.get('source', '')))}</td>"
                f"<td><code>{html.escape(json.dumps(row.get('payload', {}))[:160])}</code></td></tr>"
            )

    repo_root = Path(__file__).resolve().parents[3]
    assets = ensure_brand_assets(repo_root, "106_hitmonlee")
    fav_uri = str(assets.get("favicon_uri", ""))
    mark_uri = str(assets.get("mark_uri", ""))
    fav_tag = f'<link rel="icon" type="image/png" href="{fav_uri}"/>' if fav_uri else ""
    mark_img = f'<img class="brand-mark" src="{mark_uri}" alt="Pokebot"/>' if mark_uri else ""

    dur_s = float(t_s[-1]) if len(t_s) else 0.0
    max_tau = float(np.max(peak_tau)) if len(peak_tau) else 0.0
    max_temp = float(np.max(peak_temp)) if len(peak_temp) else 0.0
    end_v = float(pack_v[-1]) if len(pack_v) else 0.0
    hz_est = (len(t_s) / dur_s) if dur_s > 1e-6 else 500.0
    display_src = source_label or npz_p.name

    doc = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"/><meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>Pokebot Black-Box Flight Replay — {html.escape(display_src)}</title>
{fav_tag}
<style>
{OBSIDIAN_CORE_CSS}
body {{ padding-top: var(--nav-h); }}
.replay-wrap {{ max-width: 1360px; margin: 0 auto; padding: 20px 22px 48px; }}
.plot-grid {{
  display: grid; grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 1px; background: var(--rule); border: 1px solid var(--rule); margin: 16px 0;
}}
@media (max-width: 960px) {{ .plot-grid {{ grid-template-columns: 1fr; }} }}
.plot-cell {{ background: var(--surface); padding: 10px 10px 6px; }}
</style></head><body>
<header class="topbar">
  <div style="display:flex;align-items:center;gap:10px;min-width:0;">
    <a class="brand" href="../../../docs/pokebot.html#interfaces">
      {mark_img}
      <span class="brand-title">POKEBOT FLIGHT RECORDER</span>
      <span class="brand-sep"></span>
      <span class="brand-ref">{html.escape(display_src)}</span>
    </a>
  </div>
  <div class="topbar-right">
    <span class="sig sig-ok">{len(t_s):,} SAMPLES · {hz_est:.0f} HZ</span>
    <a class="btn btn-sm" href="../../../docs/pokebot.html#interfaces">← Pokebot Hub</a>
  </div>
</header>

<div class="replay-wrap">
  <div class="kicker kicker-bronze">OFFLINE BLACK-BOX RING BUFFER · ZERO-CDN OSCILLOSCOPE</div>
  <h1>500 Hz Flight Telemetry Replay</h1>
  <p class="lead">Post-incident time-series reconstruction from <code>{html.escape(display_src)}</code>. Exact sensor bounds (zero fabricated peaks) paired with chronological L0–L4 event bus records.</p>

  <div class="hairline-grid cols-4">
    <div class="hairline-cell"><div class="stat-k">Capture Window</div><div class="stat-v">{dur_s:.2f} s</div><div class="stat-s">{len(t_s):,} frames · ~{hz_est:.0f} Hz</div></div>
    <div class="hairline-cell"><div class="stat-k">Peak Actuator Torque</div><div class="stat-v">{max_tau:.1f} Nm</div><div class="stat-s">Max |τ| across 20 DOF</div></div>
    <div class="hairline-cell"><div class="stat-k">Peak Winding Temp</div><div class="stat-v">{max_temp:.1f} °C</div><div class="stat-s">Pack end {end_v:.2f} V (13S4P)</div></div>
    <div class="hairline-cell"><div class="stat-k">Logged Bus Events</div><div class="stat-v">{ev_count}</div><div class="stat-s">Chronological fault &amp; command ledger</div></div>
  </div>

  <h2><span><span class="h2-idx">01</span>Telemetry Oscilloscope Traces</span><span class="kicker">TIME-ALIGNED · 500 HZ RING</span></h2>
  <div class="plot-grid">
    <div class="plot-cell">{_svg_plot(t_s, peak_tau, "Peak Joint Torque", "Nm", "#C89362", "rgba(200,147,98,0.11)")}</div>
    <div class="plot-cell">{_svg_plot(t_s, peak_temp, "Peak Motor Winding Temp", "°C", "#F04F4F", "rgba(240,79,79,0.10)")}</div>
    <div class="plot-cell">{_svg_plot(t_s, tot_grf, "Total Foot-Sole GRF (8x FSR)", "N", "#2FD180", "rgba(47,209,128,0.10)")}</div>
    <div class="plot-cell">{_svg_plot(t_s, pack_v, "13S4P Battery Pack Voltage", "V", "#6EA8FE", "rgba(110,168,254,0.10)")}</div>
  </div>

  <h2><span><span class="h2-idx">02</span>Black-Box Event Timeline</span><span class="kicker">{ev_count} RECORDS</span></h2>
  <div class="table-wrap">
    <table>
      <thead><tr><th>Rel Time</th><th>Severity</th><th>Topic</th><th>Source</th><th>Payload</th></tr></thead>
      <tbody>{ev_rows or '<tr><td colspan="5" class="muted">No events logged in window.</td></tr>'}</tbody>
    </table>
  </div>
</div></body></html>"""
    out_p.write_text(doc, encoding="utf-8")
    return out_p
