#!/usr/bin/env python3
"""
Generates a minimal, zero-text live Day/Night sky SVG strip synced to WITA (UTC+8, Kendari).
Pure SVG + SMIL animations (works reliably inside GitHub README <img> tags).
"""
import math
import os
import sys
from datetime import datetime, timezone, timedelta

WITA = timezone(timedelta(hours=8))

# (start_hour, end_hour, top_hex, mid_hex, horizon_hex, hill_back, hill_front, water_top, water_bot, mode)
PHASES = [
    # Deep Night (00:00 - 04:30)
    (0.0,  4.5,  "#060913", "#0c1224", "#151d36", "#0b1020", "#070b16", "#0a1020", "#05070e", "night"),
    # Dawn / Subuh (04:30 - 06:15)
    (4.5,  6.25, "#151a36", "#3d335c", "#e89476", "#1d1a33", "#121022", "#2b2545", "#141226", "dawn"),
    # Morning / Pagi (06:15 - 10:30)
    (6.25, 10.5, "#2b6cb0", "#63b3ed", "#cbe7f8", "#2d4c6b", "#1c334a", "#3a7ca5", "#1f4966", "day"),
    # Midday / Siang (10:30 - 15:30)
    (10.5, 15.5, "#1d5fa7", "#4da3e4", "#a8d8f7", "#24496a", "#17314a", "#2e73a8", "#194366", "day"),
    # Golden Hour / Senja (15:30 - 18:15)
    (15.5, 18.25, "#1f2247", "#8f3d5e", "#f6a262", "#281b38", "#181024", "#6b3151", "#1d142c", "sunset"),
    # Dusk / Maghrib (18:15 - 19:30)
    (18.25, 19.5, "#0d1229", "#27224d", "#804368", "#16142b", "#0d0c1c", "#241d40", "#0c0d1c", "dusk"),
    # Night (19:30 - 24:00)
    (19.5, 24.0, "#060913", "#0c1224", "#151d36", "#0b1020", "#070b16", "#0a1020", "#05070e", "night"),
]


def hex_to_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def rgb_to_hex(rgb: tuple[int, int, int]) -> str:
    return "#{:02x}{:02x}{:02x}".format(
        max(0, min(255, int(round(rgb[0])))),
        max(0, min(255, int(round(rgb[1])))),
        max(0, min(255, int(round(rgb[2])))),
    )


def lerp_hex(c1: str, c2: str, t: float) -> str:
    r1, g1, b1 = hex_to_rgb(c1)
    r2, g2, b2 = hex_to_rgb(c2)
    return rgb_to_hex((r1 + (r2 - r1) * t, g1 + (g2 - g1) * t, b1 + (b2 - b1) * t))


def pick_phase(hour_f: float):
    h = hour_f % 24.0
    for idx, p in enumerate(PHASES):
        if p[0] <= h < p[1]:
            # Smooth transition across the last 25% of each phase toward the next phase
            span = p[1] - p[0]
            pos = (h - p[0]) / span
            nxt = PHASES[(idx + 1) % len(PHASES)]
            if pos > 0.72:
                t = (pos - 0.72) / 0.28
                t = t * t * (3 - 2 * t)  # smoothstep
                return (
                    lerp_hex(p[2], nxt[2], t),
                    lerp_hex(p[3], nxt[3], t),
                    lerp_hex(p[4], nxt[4], t),
                    lerp_hex(p[5], nxt[5], t),
                    lerp_hex(p[6], nxt[6], t),
                    lerp_hex(p[7], nxt[7], t),
                    lerp_hex(p[8], nxt[8], t),
                    p[9],
                )
            return p[2], p[3], p[4], p[5], p[6], p[7], p[8], p[9]
    p = PHASES[-1]
    return p[2], p[3], p[4], p[5], p[6], p[7], p[8], p[9]


def build_stars(opacity_scale: float) -> str:
    if opacity_scale <= 0.05:
        return ""
    # Deterministic hand-placed star coordinates across upper sky (y: 8..68)
    coords = [
        (42, 16, 1.4, 3.8, 0.0), (96, 30, 1.1, 4.9, 0.7), (148, 12, 1.6, 3.2, 1.4),
        (205, 38, 1.0, 5.4, 0.3), (260, 18, 1.5, 4.1, 2.0), (318, 28, 1.1, 3.6, 1.1),
        (372, 14, 1.7, 4.7, 0.5), (428, 34, 1.0, 5.1, 1.9), (486, 19, 1.4, 3.5, 0.8),
        (542, 42, 1.1, 4.4, 2.3), (595, 15, 1.6, 3.9, 0.2), (648, 32, 1.2, 5.0, 1.5),
        (704, 18, 1.5, 3.4, 0.9), (758, 40, 1.0, 4.6, 2.1), (812, 16, 1.7, 4.2, 0.4),
        (864, 28, 1.2, 3.7, 1.6), (122, 54, 0.9, 4.8, 1.2), (344, 52, 0.9, 5.3, 0.6),
        (518, 56, 0.9, 4.5, 1.8), (678, 50, 1.0, 3.9, 2.5), (788, 55, 0.9, 5.1, 1.0),
        (232, 10, 1.2, 4.0, 2.2), (618, 48, 0.9, 4.3, 0.1), (456, 10, 1.3, 3.7, 1.3),
    ]
    out = [f'    <g opacity="{opacity_scale:.2f}">']
    for x, y, r, dur, begin in coords:
        lo = 0.18
        hi = 0.95
        out.append(
            f'      <rect x="{x}" y="{y}" width="{r*1.6:.1f}" height="{r*1.6:.1f}" rx="0.5" fill="#e2e8f0">'
            f'<animate attributeName="opacity" values="{lo};{hi};{lo}" dur="{dur}s" begin="{begin}s" repeatCount="indefinite"/>'
            f'</rect>'
        )
    # Subtle occasional shooting star during night
    if opacity_scale >= 0.7:
        out.append(
            '      <line x1="680" y1="14" x2="718" y2="30" stroke="#e2e8f0" stroke-width="1.2" stroke-linecap="round" opacity="0">'
            '<animate attributeName="opacity" values="0;0;0.9;0;0" keyTimes="0;0.74;0.78;0.84;1" dur="9s" repeatCount="indefinite"/>'
            '<animateTransform attributeName="transform" type="translate" values="0 0;0 0;-70 28;-70 28" keyTimes="0;0.74;0.84;1" dur="9s" repeatCount="indefinite"/>'
            '</line>'
        )
    out.append("    </g>")
    return "\n".join(out)


def build_celestial(hour_f: float, mode: str) -> tuple[str, float]:
    """Returns (SVG markup for sun/moon, horizontal x coordinate for water shimmer)."""
    h = hour_f % 24.0
    if 5.5 <= h <= 18.5:
        # Daytime sun arc: 05:30 (left x=110) -> 12:00 (top x=450) -> 18:30 (right x=790)
        frac = (h - 5.5) / 13.0
        cx = 110.0 + frac * 680.0
        cy = 82.0 - math.sin(frac * math.pi) * 54.0
        if mode in ("sunset", "dawn"):
            core = "#ffd18c"
            glow = "#ff8f5a"
            r = 16
        else:
            core = "#fffbeb"
            glow = "#fde68a"
            r = 14
        svg = f"""    <g>
      <circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r * 3.4:.1f}" fill="{glow}" opacity="0.18">
        <animate attributeName="r" values="{r*3.2:.1f};{r*3.7:.1f};{r*3.2:.1f}" dur="6s" repeatCount="indefinite"/>
      </circle>
      <circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r * 1.9:.1f}" fill="{glow}" opacity="0.28"/>
      <circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r}" fill="{core}"/>
    </g>"""
        return svg, cx
    else:
        # Nighttime moon arc: 18:30 (left x=120) -> 00:00 (top x=450) -> 05:30 (right x=780)
        night_h = (h - 18.5) if h >= 18.5 else (h + 5.5)
        frac = max(0.0, min(1.0, night_h / 11.0))
        cx = 120.0 + frac * 660.0
        cy = 78.0 - math.sin(frac * math.pi) * 48.0
        svg = f"""    <g>
      <circle cx="{cx:.1f}" cy="{cy:.1f}" r="42" fill="#c7d2fe" opacity="0.10">
        <animate attributeName="opacity" values="0.08;0.15;0.08" dur="7s" repeatCount="indefinite"/>
      </circle>
      <circle cx="{cx:.1f}" cy="{cy:.1f}" r="22" fill="#c7d2fe" opacity="0.14"/>
      <mask id="crescentMask">
        <rect x="0" y="0" width="900" height="120" fill="white"/>
        <circle cx="{cx + 6.5:.1f}" cy="{cy - 3.5:.1f}" r="11.5" fill="black"/>
      </mask>
      <circle cx="{cx:.1f}" cy="{cy:.1f}" r="12.5" fill="#f1f5f9" mask="url(#crescentMask)"/>
    </g>"""
        return svg, cx


def build_clouds(mode: str) -> str:
    if mode == "night":
        c_main, c_op = "#334155", "0.22"
    elif mode == "dusk":
        c_main, c_op = "#9d6b8f", "0.28"
    elif mode == "sunset":
        c_main, c_op = "#fbc4ab", "0.38"
    elif mode == "dawn":
        c_main, c_op = "#f5b8a4", "0.34"
    else:
        c_main, c_op = "#ffffff", "0.42"

    # Stepped minimalist pixel-like clouds gently drifting horizontally
    return f"""    <g fill="{c_main}" opacity="{c_op}">
      <g>
        <rect x="90" y="28" width="66" height="8" rx="4"/>
        <rect x="104" y="22" width="36" height="8" rx="4"/>
        <animateTransform attributeName="transform" type="translate" values="-30 0; 55 0; -30 0" dur="38s" repeatCount="indefinite"/>
      </g>
      <g>
        <rect x="470" y="20" width="84" height="9" rx="4.5"/>
        <rect x="492" y="13" width="42" height="9" rx="4.5"/>
        <animateTransform attributeName="transform" type="translate" values="35 0; -45 0; 35 0" dur="46s" repeatCount="indefinite"/>
      </g>
      <g>
        <rect x="705" y="40" width="58" height="7" rx="3.5"/>
        <rect x="718" y="35" width="28" height="7" rx="3.5"/>
        <animateTransform attributeName="transform" type="translate" values="-20 0; 40 0; -20 0" dur="34s" repeatCount="indefinite"/>
      </g>
    </g>"""


def build_water_shimmer(cx: float, mode: str) -> str:
    if mode in ("sunset", "dawn"):
        color = "#ffd6a5"
        op = "0.45"
    elif mode == "day":
        color = "#e0f2fe"
        op = "0.38"
    else:
        color = "#cbd5e1"
        op = "0.28"

    lines = [f'    <g fill="{color}" opacity="{op}">']
    specs = [
        (0, 96, 54, 1.8, 3.2, 0.0),
        (-8, 101, 38, 1.6, 3.8, 0.6),
        (6, 106, 28, 1.4, 4.1, 1.2),
        (-4, 111, 18, 1.2, 3.5, 0.3),
    ]
    for dx, y, w, h, dur, beg in specs:
        x = max(24.0, min(876.0 - w, cx - w / 2.0 + dx))
        lines.append(
            f'      <rect x="{x:.1f}" y="{y}" width="{w}" height="{h}" rx="1">'
            f'<animate attributeName="opacity" values="0.35;0.95;0.35" dur="{dur}s" begin="{beg}s" repeatCount="indefinite"/>'
            f'</rect>'
        )
    lines.append("    </g>")
    return "\n".join(lines)


def generate_svg(hour_f: float) -> str:
    top_c, mid_c, hor_c, hill_b, hill_f, water_t, water_b, mode = pick_phase(hour_f)

    star_opacity = {
        "night": 0.95,
        "dusk": 0.55,
        "dawn": 0.40,
        "sunset": 0.12,
        "day": 0.0,
    }[mode]

    stars_svg = build_stars(star_opacity)
    celestial_svg, cx = build_celestial(hour_f, mode)
    clouds_svg = build_clouds(mode)
    shimmer_svg = build_water_shimmer(cx, mode)

    border_color = "#ffffff" if mode in ("night", "dusk", "sunset", "dawn") else "#0f172a"
    border_op = "0.10" if mode in ("night", "dusk") else "0.14"

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 120" width="900" height="120" role="img" aria-label="Live Sky">
  <defs>
    <linearGradient id="skyGrad" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="{top_c}"/>
      <stop offset="58%" stop-color="{mid_c}"/>
      <stop offset="100%" stop-color="{hor_c}"/>
    </linearGradient>

    <linearGradient id="waterGrad" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="{water_t}"/>
      <stop offset="100%" stop-color="{water_b}"/>
    </linearGradient>

    <clipPath id="frameClip">
      <rect x="0.5" y="0.5" width="899" height="119" rx="14"/>
    </clipPath>
  </defs>

  <g clip-path="url(#frameClip)">
    <!-- Sky -->
    <rect x="0" y="0" width="900" height="92" fill="url(#skyGrad)"/>

    <!-- Stars -->
{stars_svg}

    <!-- Sun or Moon -->
{celestial_svg}

    <!-- Drifting Minimal Clouds -->
{clouds_svg}

    <!-- Distant Coastal Hills Silhouette (pixel-minimalist layered ridge) -->
    <path d="M0,92 L0,78 L55,74 L115,64 L180,72 L245,68 L310,77 L380,82 L470,84 L550,75 L625,63 L705,71 L785,62 L855,70 L900,66 L900,92 Z" fill="{hill_b}" opacity="0.82"/>
    <path d="M0,92 L0,84 L80,80 L150,74 L225,83 L325,87 L440,90 L575,85 L665,76 L755,81 L840,74 L900,80 L900,92 Z" fill="{hill_f}"/>

    <!-- Calm Sea / Water Strip -->
    <rect x="0" y="91" width="900" height="29" fill="url(#waterGrad)"/>
    <rect x="0" y="91" width="900" height="1" fill="{hor_c}" opacity="0.35"/>

    <!-- Moon / Sun Reflection Ripples -->
{shimmer_svg}
  </g>

  <rect x="0.5" y="0.5" width="899" height="119" rx="14" fill="none" stroke="{border_color}" stroke-opacity="{border_op}" stroke-width="1"/>
</svg>
"""


def main():
    out_path = sys.argv[1] if len(sys.argv) > 1 else "dist/sky.svg"
    if len(sys.argv) > 2:
        hour_f = float(sys.argv[2])
    else:
        now = datetime.now(WITA)
        hour_f = now.hour + now.minute / 60.0

    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    svg = generate_svg(hour_f)
    with open(out_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(svg)
    print(f"Generated {out_path} for WITA hour={hour_f:.2f} ({len(svg)} bytes)")


if __name__ == "__main__":
    main()
