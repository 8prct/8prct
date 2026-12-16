"""Render every image on the profile README as soft monochrome SVG.

Static images (banner, headers, cards, about, experience, stack) are always
written. The live activity panel is written when a GitHub token is available
(GITHUB_TOKEN in Actions). Standard library only.
"""

import json
import os
import urllib.request
from datetime import datetime
from xml.sax.saxutils import escape

USER = os.environ.get("GH_USER", "8prct")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT = os.environ.get("OUT_DIR", "assets")

W = 880
PAD = 36
VAL_X = 168
R = 18  # corner radius

# soft monochrome
INK = "#ececec"
TEXT = "#b4b4b4"
MUTED = "#7c7c7c"
FAINT = "#3a3a3a"
EDGE = "#1e1e1e"
SURFACE = "#0e0e0e"

SANS = '"Helvetica Neue",Helvetica,Inter,"Segoe UI",Arial,sans-serif'
MONO = 'ui-monospace,"SF Mono",Menlo,Consolas,monospace'
STYLE = f"<style>.s{{font-family:{SANS}}}.m{{font-family:{MONO}}}</style>"


# ── primitives ──────────────────────────────────────────────────────────────

def t(x, y, s, size=14, fill=INK, weight=400, anchor="start", mono=False, track=0):
    a = f' text-anchor="{anchor}"' if anchor != "start" else ""
    w = f' font-weight="{weight}"' if weight != 400 else ""
    ls = f' letter-spacing="{track}"' if track else ""
    return (f'<text x="{x}" y="{y}" class="{"m" if mono else "s"}" font-size="{size}" '
            f'fill="{fill}"{w}{a}{ls}>{escape(s)}</text>')


def hair(y, x1=PAD, x2=W - PAD):
    return f'<line x1="{x1}" y1="{y}" x2="{x2}" y2="{y}" stroke="{EDGE}"/>'


def frame(w, h, body, aria, extra_defs=""):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{escape(aria)}">
{STYLE}
<defs>
  <linearGradient id="sheen" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#151515"/><stop offset="1" stop-color="{SURFACE}"/>
  </linearGradient>
  {extra_defs}
</defs>
<rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="{R}" fill="url(#sheen)" stroke="{EDGE}"/>
{body}
</svg>
'''


def write(name, svg):
    path = os.path.join(OUT, name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(svg)


def rows_block(rows, y=54, step=30):
    """Soft key/value list: sentence-case muted keys, light values."""
    body = []
    for row in rows:
        if row is None:
            body.append(hair(y - 12))
            y += 22
            continue
        k, parts = row
        if k:
            body.append(t(PAD, y, k, size=13, fill=MUTED))
        spans = "".join(f'<tspan fill="{c}">{escape(s)}</tspan>' for s, c in parts)
        body.append(f'<text x="{VAL_X}" y="{y}" class="s" font-size="14" xml:space="preserve">{spans}</text>')
        y += step
    return body, y


# ── banner ──────────────────────────────────────────────────────────────────

def banner():
    w, h = 1200, 340
    glow = '''<radialGradient id="glow" cx="0.5" cy="0.5" r="0.5">
    <stop offset="0" stop-color="#ffffff" stop-opacity=".07"/><stop offset="1" stop-color="#ffffff" stop-opacity="0"/>
  </radialGradient>'''
    body = f'''<style>
  .rise {{ animation: rise 1.4s cubic-bezier(.2,.7,.2,1) both; }}
  .late {{ animation-delay: .25s; }}
  @keyframes rise {{ from {{ opacity: 0; transform: translateY(6px); }} }}
  @media (prefers-reduced-motion: reduce) {{ .rise {{ animation: none; }} }}
</style>
<circle cx="930" cy="170" r="210" fill="url(#glow)"/>
<g class="rise">
  {t(64, 78, "8prct", 18, MUTED)}
  {t(64, 172, "Geonhee Park", 64, INK, 300, track=-1.5)}
  {t(68, 218, "박건희", 22, MUTED, 300, track=3)}
  {t(64, 270, "Computer science · development · design", 20, TEXT)}
  {t(64, 300, "Lancaster University · class of 2028 · KR / RU / UK", 17, MUTED)}
</g>
<g class="rise late">
  <text x="930" y="222" class="s" font-size="150" font-weight="200" letter-spacing="-4" fill="{INK}" text-anchor="middle">888</text>
</g>'''
    write("banner.svg", frame(w, h, body, "Geonhee Park (박건희) — computer science, development, design", glow))


# ── section headers ─────────────────────────────────────────────────────────

SECTIONS = {"01": "About", "02": "Selected work", "03": "Experience", "04": "Stack", "05": "Activity"}


def headers():
    for n, name in SECTIONS.items():
        write(f"headers/{n}.svg", f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} 40" width="{W}" height="40" role="img" aria-label="{name}">
{STYLE}
<circle cx="5" cy="21" r="3" fill="#8a8a8a"/>
<text x="20" y="26" class="s" font-size="16" fill="#8a8a8a">{escape(name)}</text>
</svg>
''')


# ── project cards ───────────────────────────────────────────────────────────

CARDS = [
    ("8control", "See and manage the environment variables that Claude Code, Codex and MCP servers use, then move the secrets into the OS keychain.", "Rust · TUI · macOS / Windows / Linux"),
    ("d1-router", "A local proxy that sends each Claude Code or Codex turn to the cheapest model and effort level that can do the job.", "Go · LLM routing · proxy"),
    ("atm-predictive-maintenance", "Predicts ATM failures within a 30‑day window from ~5 GB of operational data. Built during the Hyosung TNS internship.", "Python · LightGBM · XGBoost · private"),
    ("rovalra-firefox", "Firefox and Zen Browser port of the RoValra Roblox extension. Retired once upstream shipped Firefox support.", "JavaScript · web extension · archived"),
]


def wrap(s, n=56):
    out, line = [], ""
    for word in s.split(" "):
        if len(line) + len(word) + 1 > n:
            out.append(line)
            line = word
        else:
            line = f"{line} {word}".strip()
    return out + [line]


def cards():
    files = ["8control", "d1-router", "atm", "rovalra"]
    cw, ch = 432, 210
    for fn, (title, desc, meta) in zip(files, CARDS):
        lines = wrap(desc)
        spans = "".join(f'<tspan x="30" dy="{0 if i == 0 else 21}">{escape(l)}</tspan>' for i, l in enumerate(lines))
        body = f'''{t(30, 58, title, 22, INK, 500, track=-0.4)}
<text x="30" y="92" class="s" font-size="13.5" fill="{TEXT}">{spans}</text>
{t(30, 182, meta, 12.5, MUTED)}
<circle cx="{cw-34}" cy="52" r="4" fill="none" stroke="{MUTED}"/>'''
        write(f"work/{fn}.svg", frame(cw, ch, body, f"{title}: {desc}"))


# ── static panels ───────────────────────────────────────────────────────────

def about():
    rows = [
        ("Name", [("Geonhee Park", INK), ("   박건희", MUTED)]),
        ("Study", [("BSc Computer Science, Lancaster University", INK), ("   2028", MUTED)]),
        ("Route", [("Korea → Moscow → Lancaster", INK)]),
        ("Speaks", [("Korean, English, Russian", INK)]),
        ("Focus", [("AI tooling, machine learning, software engineering, interfaces", INK)]),
        None,
        ("Building", [("8control", INK), ("   env vars and secrets for Claude Code, Codex and MCP", MUTED)]),
        ("", [("d1-router", INK), ("   per-turn model routing for coding agents", MUTED)]),
        ("Running", [("Local LLMs", INK), ("   Ollama, Qwen, quantisation, MCP servers", MUTED)]),
        ("Studying", [("Networking, cryptography, ARM assembly", INK)]),
    ]
    body, y = rows_block(rows)
    write("panels/index.svg", frame(W, y + 8, "\n".join(body),
                                    "About: Geonhee Park, BSc Computer Science at Lancaster University (2028); "
                                    "building 8control and d1-router; running local LLMs"))


def experience():
    roles = [
        ("Hyosung TNS", "Moscow, Russia", "Machine learning intern, predictive maintenance", [
            "ATM failure prediction within a 30-day window",
            "~4–5 GB of operational data: cleaning, preprocessing, feature engineering",
            "Gradient-boosted models (LightGBM, XGBoost) for preventive maintenance",
        ]),
        ("Roblox", "Independent", "Digital creator, UGC clothing", [
            "~700 clothing assets designed and published",
            "The catalogue still earns recurring revenue years after release",
        ]),
    ]
    y, body = 58, []
    for i, (org, where, role, points) in enumerate(roles):
        if i:
            body.append(hair(y - 16))
            y += 22
        body.append(t(PAD, y, org, 19, INK, 500, track=-0.3))
        body.append(t(W - PAD, y, where, 13, MUTED, anchor="end"))
        y += 24
        body.append(t(PAD, y, role, 14, TEXT))
        y += 30
        for p in points:
            body.append(f'<circle cx="{PAD + 3}" cy="{y - 4.5}" r="2" fill="{FAINT}"/>')
            body.append(t(PAD + 18, y, p, 13.5, TEXT))
            y += 24
        y += 14
    write("panels/experience.svg", frame(W, y - 6, "\n".join(body),
                                         "Experience: Hyosung TNS machine learning intern (ATM predictive maintenance); "
                                         "Roblox digital creator (~700 clothing assets)"))


def stack():
    rows = [
        ("Languages", "Python, C, JavaScript, Rust, Go, SQL, ARM assembly"),
        ("Data", "pandas, NumPy, LightGBM, XGBoost"),
        ("AI", "Ollama, Qwen, local LLMs, MCP, agents"),
        ("Infra", "Docker, Linux, Oracle Cloud, self-hosted servers"),
        ("Networks", "DNS, Mininet, protocols"),
        ("Security", "Cryptography, AES, Ed25519, web security"),
        ("Design", "HCI, UI/UX, interface patterns, typography"),
        ("Tools", "Git, VS Code, Codex, Claude Code"),
    ]
    body, y = rows_block([(k, [(v, INK)]) for k, v in rows])
    write("panels/stack.svg", frame(W, y + 8, "\n".join(body),
                                    "Stack: " + "; ".join(f"{k}: {v}" for k, v in rows)))


# ── live panel ──────────────────────────────────────────────────────────────

def api(url, body=None):
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body else None,
                                 headers={"Accept": "application/vnd.github+json",
                                          "User-Agent": "profile-render",
                                          "Authorization": f"Bearer {TOKEN}"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def describe(ev):
    tp, p, repo = ev["type"], ev.get("payload", {}), ev["repo"]["name"]
    if repo == f"{USER}/{USER}":
        return None
    if tp == "PushEvent":
        return "pushed to", repo
    if tp == "CreateEvent" and p.get("ref_type") == "repository":
        return "created", repo
    if tp == "CreateEvent" and p.get("ref_type") == "tag":
        return "tagged", f"{repo}@{p.get('ref')}"
    if tp == "ReleaseEvent" and p.get("action") == "published":
        return "released", f"{repo} {p.get('release', {}).get('tag_name', '')}".strip()
    if tp == "PullRequestEvent":
        pr = p.get("pull_request", {})
        if p.get("action") == "opened":
            return "opened PR", f"{repo}#{pr.get('number')}"
        if p.get("action") == "closed" and pr.get("merged"):
            return "merged PR", f"{repo}#{pr.get('number')}"
    if tp == "IssuesEvent" and p.get("action") in ("opened", "closed"):
        return f"{p['action']} issue", f"{repo}#{p.get('issue', {}).get('number')}"
    if tp == "ForkEvent":
        return "forked", repo
    if tp == "PublicEvent":
        return "published", repo
    return None  # stars and everything else stay off the profile


def activity_rows(limit=5):
    events = api(f"https://api.github.com/users/{USER}/events/public?per_page=100")
    rows, seen = [], set()
    for ev in sorted(events, key=lambda e: e["created_at"], reverse=True):
        d = describe(ev)
        if not d:
            continue
        day = ev["created_at"][:10]
        if (day, *d) in seen:
            continue
        seen.add((day, *d))
        rows.append((day, *d))
        if len(rows) >= limit:
            break
    return rows


def contributions():
    q = """query($u:String!){user(login:$u){
      contributionsCollection{contributionCalendar{totalContributions
        weeks{contributionDays{date contributionCount}}}}
      repositories(ownerAffiliations:OWNER,privacy:PUBLIC,first:100){totalCount}}}"""
    u = api("https://api.github.com/graphql", {"query": q, "variables": {"u": USER}})["data"]["user"]
    cal = u["contributionsCollection"]["contributionCalendar"]
    weeks = [[(d["date"], d["contributionCount"]) for d in w["contributionDays"]] for w in cal["weeks"]]
    days = [d for w in weeks for d in w]
    i = len(days) - 1
    if days and days[i][1] == 0:  # today may still be empty
        i -= 1
    cur = 0
    while i >= 0 and days[i][1] > 0:
        cur, i = cur + 1, i - 1
    best = run = 0
    for _, c in days:
        run = run + 1 if c else 0
        best = max(best, run)
    return {"total": cal["totalContributions"], "current": cur, "longest": best,
            "repos": u["repositories"]["totalCount"], "weeks": weeks}


def activity():
    rows = activity_rows()
    s = contributions()
    body, y = [], 78

    stats = [(f'{s["total"]}', "contributions this year"), (f'{s["current"]}', "day current streak"),
             (f'{s["longest"]}', "day longest streak"), (f'{s["repos"]}', "public repositories")]
    col = (W - 2 * PAD) / 4
    for i, (n, label) in enumerate(stats):
        x = round(PAD + i * col)
        body.append(t(x, y, n, 36, INK, 300, track=-1))
        body.append(t(x, y + 24, label, 12.5, MUTED))
    y += 64

    weeks = s["weeks"]
    totals = [sum(c for _, c in w) for w in weeks]
    peak = max(totals) or 1
    bh, n = 60, len(weeks)
    step = (W - 2 * PAD) / n
    base = y + bh
    for i, v in enumerate(totals):
        x = PAD + i * step
        h = max(4, round(bh * v / peak)) if v else 4
        fill = INK if (i == n - 1 and v) else ("#8a8a8a" if v >= peak * 0.5 else ("#4c4c4c" if v else "#1c1c1c"))
        body.append(f'<rect x="{x + 1:.1f}" y="{base - h}" width="{step - 5:.1f}" height="{h}" rx="2" fill="{fill}"/>')
    last = None
    for i, w in enumerate(weeks):
        m = w[0][0][:7]
        if m != last:
            if last is not None and i < n - 2:
                body.append(t(round(PAD + i * step), base + 20,
                              datetime.strptime(m, "%Y-%m").strftime("%b"), 11.5, MUTED))
            last = m
    y = base + 56

    body.append(hair(y - 22))
    y += 6
    if not rows:
        body.append(t(PAD, y, "Quiet for now.", 14, MUTED))
        y += 28
    for day, verb, target in rows:
        d = datetime.strptime(day, "%Y-%m-%d").strftime("%-d %b")
        body.append(t(PAD, y, d, 13, MUTED))
        body.append(t(PAD + 90, y, verb, 13.5, TEXT))
        body.append(t(PAD + 200, y, target, 13.5, INK))
        y += 28
    write("panels/activity.svg", frame(W, y + 6, "\n".join(body),
                                       f'{s["total"]} contributions in the last year; current streak {s["current"]} days; '
                                       + "; ".join(f"{d} {v} {tg}" for d, v, tg in rows)))


if __name__ == "__main__":
    banner()
    headers()
    cards()
    about()
    experience()
    stack()
    if TOKEN:
        activity()
    else:
        print("no GITHUB_TOKEN: skipped activity panel")
