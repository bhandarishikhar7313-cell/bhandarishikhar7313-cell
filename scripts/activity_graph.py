"""Render the last 31 days of GitHub contributions as an animated, themed SVG.

Usage: python scripts/activity_graph.py <username> <out.svg>   (needs GITHUB_TOKEN)
"""
import json, os, sys, urllib.request
from datetime import date

USER, OUT = sys.argv[1], sys.argv[2]
DAYS = 31
BG, GRID, TEAL, VIOLET, TEXT, MUTED = "#0b1020", "#1f2a4a", "#5eead4", "#a78bfa", "#e6edf3", "#8b949e"
MONO = "'SF Mono','Cascadia Code',Consolas,'Liberation Mono',monospace"

query = """query($login:String!){ user(login:$login){ contributionsCollection{ contributionCalendar{
  weeks{ contributionDays{ date contributionCount } } } } } }"""
req = urllib.request.Request(
    "https://api.github.com/graphql",
    data=json.dumps({"query": query, "variables": {"login": USER}}).encode(),
    headers={"Authorization": "bearer " + os.environ["GITHUB_TOKEN"], "Content-Type": "application/json"},
)
data = json.load(urllib.request.urlopen(req))
weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
days = [d for w in weeks for d in w["contributionDays"]][-DAYS:]
counts = [d["contributionCount"] for d in days]

W, H = 1200, 360
L, R, T, B = 70, 40, 70, 60
pw, ph = W - L - R, H - T - B
top = max(4, max(counts))
step = max(1, -(-top // 4))
top = step * 4

def xy(i, c):
    return L + pw * i / (len(counts) - 1), T + ph * (1 - c / top)

pts = [xy(i, c) for i, c in enumerate(counts)]
line = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
area = f"M{pts[0][0]:.1f},{T+ph} L" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts) + f" L{pts[-1][0]:.1f},{T+ph} Z"

grid = []
for k in range(5):
    v = step * k
    y = T + ph * (1 - v / top)
    grid.append(f'<line x1="{L}" y1="{y:.1f}" x2="{W-R}" y2="{y:.1f}" stroke="{GRID}" stroke-dasharray="3 6"/>')
    grid.append(f'<text x="{L-14}" y="{y+5:.1f}" text-anchor="end" fill="{MUTED}">{v}</text>')
labels = []
for i, d in enumerate(days):
    if i % 5 == 0 or i == len(days) - 1:
        x, _ = xy(i, 0)
        labels.append(f'<text x="{x:.1f}" y="{H-B+28}" text-anchor="middle" fill="{MUTED}">'
                      f'{date.fromisoformat(d["date"]).strftime("%d %b")}</text>')
dots = []
for i, (x, y) in enumerate(pts):
    delay = 0.3 + 1.8 * i / len(pts)
    dots.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="{BG}" stroke="{VIOLET if counts[i] else TEAL}" '
                f'stroke-width="2" class="dot" style="animation-delay:{delay:.2f}s"><title>{days[i]["date"]}: {counts[i]}</title></circle>')

total = sum(counts)
svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
<style>
text {{ font-family:{MONO}; font-size:13px; }}
.line {{ stroke-dasharray:4000; stroke-dashoffset:4000; animation:draw 2.2s ease-out .2s forwards; }}
@keyframes draw {{ to {{ stroke-dashoffset:0; }} }}
.area {{ opacity:0; animation:fade 1s ease-out 1.6s forwards; }}
@keyframes fade {{ to {{ opacity:1; }} }}
.dot {{ opacity:0; animation:fade .4s ease-out forwards; }}
</style>
<defs>
  <linearGradient id="a" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{TEAL}" stop-opacity=".35"/><stop offset="1" stop-color="{TEAL}" stop-opacity="0"/></linearGradient>
  <linearGradient id="l" gradientUnits="userSpaceOnUse" x1="{L}" y1="0" x2="{W-R}" y2="0"><stop offset="0" stop-color="{TEAL}"/><stop offset="1" stop-color="{VIOLET}"/></linearGradient>
</defs>
<rect width="{W}" height="{H}" rx="18" fill="{BG}"/>
<text x="{L-14}" y="40" fill="{TEAL}" style="font-size:18px;font-weight:700">contributions.last(31d)</text>
<text x="{W-R}" y="40" text-anchor="end" fill="{MUTED}" style="font-size:14px">total: <tspan fill="{TEXT}">{total}</tspan></text>
{''.join(grid)}
<path d="{area}" fill="url(#a)" class="area"/>
<polyline points="{line}" fill="none" stroke="url(#l)" stroke-width="3" stroke-linejoin="round" stroke-linecap="round" class="line"/>
{''.join(dots)}
{''.join(labels)}
</svg>'''
os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
open(OUT, "w", encoding="utf-8").write(svg)
print(f"wrote {OUT}: {len(days)} days, {total} contributions")
