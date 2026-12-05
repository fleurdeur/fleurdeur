"""Generates rose-themed stats.svg and langs.svg using the GitHub API.
No third-party services: runs inside the workflow with GITHUB_TOKEN."""
import json, os, sys, urllib.request, urllib.parse
from xml.sax.saxutils import escape

USER = os.environ.get("GH_USER", "fleurdeur")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT = sys.argv[1] if len(sys.argv) > 1 else "dist"
PALETTE = ["#ff4d8d", "#e0124f", "#ff9dbb", "#c70f48", "#ffb3cb", "#a50a3a"]

def api(path, default=None):
    req = urllib.request.Request("https://api.github.com" + path)
    req.add_header("Accept", "application/vnd.github+json")
    if TOKEN:
        req.add_header("Authorization", f"Bearer {TOKEN}")
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)
    except Exception as e:
        print("API error", path, e, file=sys.stderr)
        return default

def collect():
    user = api(f"/users/{USER}", {}) or {}
    repos = api(f"/users/{USER}/repos?per_page=100&type=owner", []) or []
    langs = {}
    for r in repos:
        l = api(f"/repos/{USER}/{r['name']}/languages", {}) or {}
        for k, v in l.items():
            langs[k] = langs.get(k, 0) + v
    q = lambda s: (api("/search/" + s, {}) or {}).get("total_count", 0)
    return {
        "repos": user.get("public_repos", len(repos)),
        "followers": user.get("followers", 0),
        "stars": sum(r.get("stargazers_count", 0) for r in repos),
        "forks": sum(r.get("forks_count", 0) for r in repos),
        "commits": q(f"commits?q=author:{USER}"),
        "prs": q(f"issues?q=author:{USER}+type:pr"),
        "langs": langs,
    }

HEAD = '''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">
<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#10030a"/><stop offset=".6" stop-color="#2a0615"/><stop offset="1" stop-color="#4a0d26"/></linearGradient>
<linearGradient id="t" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#ffe3ec"/><stop offset="1" stop-color="#ff6fa3"/></linearGradient>
<path id="p" d="M0 0 C 5 -4, 7 -10, 0 -13 C -7 -10, -5 -4, 0 0 Z"/></defs>
<rect x="1" y="1" width="{w2}" height="{h2}" rx="14" fill="url(#bg)" stroke="#6b0a2e" stroke-width="2"/>
<g transform="translate({rx} 28)"><g><animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="18s" repeatCount="indefinite"/>
<g fill="#e0124f"><use href="#p"/><use href="#p" transform="rotate(72)"/><use href="#p" transform="rotate(144)"/><use href="#p" transform="rotate(216)"/><use href="#p" transform="rotate(288)"/></g>
<g fill="#ff9dbb" transform="rotate(36) scale(.6)"><use href="#p"/><use href="#p" transform="rotate(72)"/><use href="#p" transform="rotate(144)"/><use href="#p" transform="rotate(216)"/><use href="#p" transform="rotate(288)"/></g></g></g>
<text x="24" y="36" font-family="Georgia,serif" font-size="20" font-weight="700" fill="url(#t)">{title}</text>
'''

def fmt(n):
    return f"{n/1000:.1f}k" if n >= 1000 else str(n)

def stats_svg(d):
    items = [("Total stars", d["stars"]), ("Total forks", d["forks"]),
             ("Commits", d["commits"]), ("Pull requests", d["prs"]),
             ("Public repos", d["repos"]), ("Followers", d["followers"])]
    w, h = 420, 190
    s = HEAD.format(w=w, h=h, w2=w-2, h2=h-2, rx=w-30, title=escape(USER + " · stats"))
    for i, (label, val) in enumerate(items):
        col, row = i % 2, i // 2
        x, y = 24 + col * 200, 74 + row * 36
        s += (f'<g opacity="0"><animate attributeName="opacity" from="0" to="1" begin="{i*0.15:.2f}s" dur=".6s" fill="freeze"/>'
              f'<circle cx="{x+5}" cy="{y-5}" r="5" fill="{PALETTE[i % len(PALETTE)]}"/>'
              f'<text x="{x+18}" y="{y}" font-family="Segoe UI,Arial,sans-serif" font-size="14" fill="#f8d4e0">{escape(label)}</text>'
              f'<text x="{x+170}" y="{y}" text-anchor="end" font-family="Segoe UI,Arial,sans-serif" font-size="15" font-weight="700" fill="#ff6fa3">{fmt(val)}</text></g>\n')
    return s + "</svg>\n"

def langs_svg(d):
    langs = sorted(d["langs"].items(), key=lambda kv: -kv[1])[:6]
    total = sum(v for _, v in langs) or 1
    w, h = 420, 190
    s = HEAD.format(w=w, h=h, w2=w-2, h2=h-2, rx=w-30, title="Top languages")
    if not langs:
        s += '<text x="24" y="90" font-family="Segoe UI,Arial,sans-serif" font-size="14" fill="#f8d4e0">No language data yet</text>'
    for i, (name, v) in enumerate(langs):
        y = 66 + i * 20
        pct = v / total * 100
        bw = max(4, 220 * pct / 100)
        c = PALETTE[i % len(PALETTE)]
        s += (f'<text x="24" y="{y+10}" font-family="Segoe UI,Arial,sans-serif" font-size="12" fill="#f8d4e0">{escape(name)}</text>'
              f'<rect x="120" y="{y}" width="220" height="10" rx="5" fill="#3a0a1e"/>'
              f'<rect x="120" y="{y}" width="0" height="10" rx="5" fill="{c}"><animate attributeName="width" from="0" to="{bw:.1f}" begin="{i*0.15:.2f}s" dur="1s" fill="freeze"/></rect>'
              f'<text x="{w-24}" y="{y+10}" text-anchor="end" font-family="Segoe UI,Arial,sans-serif" font-size="12" fill="#ff9dbb">{pct:.1f}%</text>\n')
    return s + "</svg>\n"

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    data = json.load(open(sys.argv[2])) if len(sys.argv) > 2 else collect()
    open(os.path.join(OUT, "stats.svg"), "w", encoding="utf-8").write(stats_svg(data))
    open(os.path.join(OUT, "langs.svg"), "w", encoding="utf-8").write(langs_svg(data))
    print("done")
