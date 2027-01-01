#!/usr/bin/env python3
"""Regenerate assets/tiny-room.svg with real Islamabad time + weather.

Run hourly by .github/workflows/tiny-room.yml. A static GitHub SVG cannot
fetch live data in the browser, so this script bakes in the current
Asia/Karachi time and Open-Meteo weather; SMIL then advances the clock
hands at real speed (second hand 60s, minute 3600s, hour 43200s) until
the next hourly regeneration. Latest public commits come from GitHub API.
"""
import html
import json
import os
import re
import urllib.request
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
SVG = ROOT / "assets" / "tiny-room.svg"
TZ = ZoneInfo("Asia/Karachi")
USER = "usmanali-hub"

WMO = {
    0: "Clear sky", 1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast",
    45: "Fog", 48: "Fog", 51: "Light drizzle", 53: "Drizzle", 55: "Drizzle",
    56: "Freezing drizzle", 57: "Freezing drizzle", 61: "Light rain",
    63: "Rain", 65: "Heavy rain", 66: "Freezing rain", 67: "Freezing rain",
    71: "Light snow", 73: "Snow", 75: "Heavy snow", 77: "Snow grains",
    80: "Light showers", 81: "Showers", 82: "Heavy showers",
    85: "Snow showers", 86: "Snow showers", 95: "Thunderstorm",
    96: "Thunderstorm, hail", 99: "Thunderstorm, hail",
}


def fetch_json(url, token=None):
    req = urllib.request.Request(url, headers={"User-Agent": "tiny-room-updater"})
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def weather_scene(code, is_day):
    rain = code in (51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 80, 81, 82, 95, 96, 99)
    snow = code in (71, 73, 75, 77, 85, 86)
    fog = code in (45, 48)
    cloudy = code in (2, 3) or rain or snow or fog
    bg = "#38bdf8" if is_day else "#0b1026"
    if cloudy:
        bg = "#7dd3fc" if is_day else "#1e293b"
    if rain or fog:
        bg = "#64748b" if is_day else "#111827"
    out = [f'<rect x="90" y="90" width="300" height="260" fill="{bg}"/>']
    if is_day and code in (0, 1, 2):
        out.append('<circle cx="320" cy="145" r="30" fill="#facc15">'
                   '<animate attributeName="r" values="30;34;30" dur="2s" repeatCount="indefinite"/></circle>')
    if not is_day and code in (0, 1, 2, 3):
        for i, (x, y) in enumerate([(130,130),(180,110),(250,140),(150,200),(300,190),(210,170)]):
            out.append(f'<circle cx="{x}" cy="{y}" r="3" fill="#fff">'
                       f'<animate attributeName="opacity" values="1;.2;1" dur="{1.5+i*0.3:.1f}s" repeatCount="indefinite"/></circle>')
        out.append('<circle cx="320" cy="145" r="28" fill="#fde68a"/>'
                   f'<circle cx="308" cy="138" r="24" fill="{bg}"/>')
    if cloudy or code == 1:
        fill = "#f8fafc" if is_day else "#475569"
        out.append(f'<ellipse cx="200" cy="140" rx="80" ry="30" fill="{fill}">'
                   '<animate attributeName="cx" values="185;215;185" dur="7s" repeatCount="indefinite"/></ellipse>')
        if code == 3 or rain or snow:
            fill2 = "#e2e8f0" if is_day else "#334155"
            out.append(f'<ellipse cx="290" cy="135" rx="70" ry="28" fill="{fill2}">'
                       '<animate attributeName="cx" values="300;275;300" dur="8s" repeatCount="indefinite"/></ellipse>')
    if rain:
        for i, x in enumerate(range(110, 376, 15)):
            out.append(f'<line x1="{x}" y1="180" x2="{x-8}" y2="210" stroke="#93c5fd" stroke-width="3">'
                       f'<animateTransform attributeName="transform" type="translate" values="0 -20;0 160" '
                       f'dur="{0.7+(i%5)*0.12:.2f}s" repeatCount="indefinite"/></line>')
    if snow:
        for i, x in enumerate(range(115, 376, 22)):
            out.append(f'<circle cx="{x}" cy="180" r="4" fill="#fff">'
                       f'<animateTransform attributeName="transform" type="translate" values="0 -10;6 160" '
                       f'dur="{2.2+(i%4)*0.4:.1f}s" repeatCount="indefinite"/></circle>')
    if fog:
        for y in (180, 220, 260, 300):
            out.append(f'<rect x="90" y="{y}" width="300" height="16" fill="#cbd5e1" opacity=".45">'
                       '<animate attributeName="opacity" values=".25;.55;.25" dur="4s" repeatCount="indefinite"/></rect>')
    if code in (95, 96, 99):
        out.append('<polygon points="245,175 215,245 240,245 220,310 275,230 248,230 270,175" fill="#facc15">'
                   '<animate attributeName="opacity" values="1;.15;1;.15;1" dur="2.4s" repeatCount="indefinite"/></polygon>')
    return "".join(out)


def clock_group(now):
    sec = now.second + now.microsecond / 1e6
    minute = now.minute + sec / 60
    hour = (now.hour % 12) + minute / 60
    ha, ma, sa = hour * 30, minute * 6, sec * 6

    def hand(angle, length, width, color, dur):
        return (f'<line x1="455" y1="135" x2="455" y2="{135-length}" stroke="{color}" '
                f'stroke-width="{width}" stroke-linecap="round">'
                f'<animateTransform attributeName="transform" type="rotate" '
                f'from="{angle:.2f} 455 135" to="{angle+360:.2f} 455 135" '
                f'dur="{dur}s" repeatCount="indefinite"/></line>')

    ticks = ""
    for a in range(0, 360, 30):
        ticks += (f'<line x1="455" y1="100" x2="455" y2="107" stroke="#64748b" stroke-width="3" '
                  f'transform="rotate({a} 455 135)"/>')
    return (
        '<g><circle cx="455" cy="135" r="42" fill="#f8fafc" stroke="#92400e" stroke-width="6"/>'
        + ticks
        + hand(ha, 22, 6, "#111827", 43200)
        + hand(ma, 32, 4, "#111827", 3600)
        + hand(sa, 36, 2, "#dc2626", 60)
        + '<circle cx="455" cy="135" r="5" fill="#dc2626"/></g>'
        f'<text x="455" y="198" text-anchor="middle" font-family="monospace" font-size="17" '
        f'font-weight="bold" fill="#bbf7d0">{now:%H:%M} PKT</text>'
        f'<text x="455" y="218" text-anchor="middle" font-family="monospace" font-size="13" '
        f'fill="#94a3b8">{now:%a %d %b %Y}</text>'
    )


def latest_commits():
    token = os.environ.get("GITHUB_TOKEN")
    lines = []
    try:
        repos = fetch_json(
            f"https://api.github.com/users/{USER}/repos?sort=pushed&per_page=8", token)
        for repo in repos:
            name = repo["name"]
            commits = fetch_json(
                f"https://api.github.com/repos/{USER}/{name}/commits?per_page=1", token)
            if commits:
                msg = commits[0]["commit"]["message"].splitlines()[0].strip()
                if msg:
                    lines.append(f"{name}: {msg}")
    except Exception as e:  # keep room alive on API hiccup
        print(f"commit fetch failed: {e}")
    if not lines:
        lines = ["agentbench: drift check", "shopperos: cart verify"]
    lines = [ln[:34] for ln in lines[:8]]
    while len(lines) < 8:
        lines.append(lines[len(lines) % max(1, len(lines))])
    out = []
    for rep in range(2):  # duplicate for seamless scroll loop
        for i, ln in enumerate(lines):
            y = 230 + (rep * 8 + i) * 25
            out.append(f'<text x="560" y="{y}">&gt; {html.escape(ln)}</text>')
    return "".join(out)


def replace_between(svg, name, content):
    pattern = rf"(<!--{name}_START-->).*?(<!--{name}_END-->)"
    new, n = re.subn(pattern, lambda m: m.group(1) + content + m.group(2),
                     svg, flags=re.S)
    if n != 1:
        raise SystemExit(f"marker {name} not found exactly once")
    return new


def main():
    now = datetime.now(TZ)
    data = fetch_json(
        "https://api.open-meteo.com/v1/forecast?latitude=33.7294&longitude=73.0931"
        "&current=temperature_2m,weather_code,is_day&timezone=Asia%2FKarachi")
    cur = data["current"]
    code, is_day, temp = cur["weather_code"], cur["is_day"], cur["temperature_2m"]
    label = f"Islamabad {temp:.1f}°C {WMO.get(code, 'Weather')}"
    svg = SVG.read_text()
    svg = replace_between(svg, "WEATHER", weather_scene(code, is_day))
    svg = replace_between(svg, "WEATHER_LABEL", html.escape(label))
    svg = replace_between(svg, "CLOCK", clock_group(now))
    svg = replace_between(svg, "COMMITS", latest_commits())
    SVG.write_text(svg)
    print(f"Islamabad {now:%Y-%m-%d %H:%M:%S %Z} | {label} | code={code} is_day={is_day}")


if __name__ == "__main__":
    main()
