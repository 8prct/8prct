"""Render every panel of the profile README as monochrome SVG.

Static panels (headers, about, experience, stack) are always written.
Live panels (activity, numbers) are written when a GitHub token is available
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
PAD = 32
KEY_X = PAD
VAL_X = 170
INK, MID, DIM, LINE, BG = "#e8e8e8", "#999999", "#666666", "#262626", "#080808"
MONO = 'ui-monospace,"SF Mono",SFMono-Regular,Menlo,Consolas,"Liberation Mono",monospace'
SANS = '"Helvetica Neue",Helvetica,Inter,Arial,sans-serif'


# ── primitives ──────────────────────────────────────────────────────────────

def t(x, y, s, size=13, fill=INK, mono=True, weight=400, track=0, anchor="start"):
    fam = "m" if mono else "s"
    a = f' text-anchor="{anchor}"' if anchor != "start" else ""
    ls = f' letter-spacing="{track}"' if track else ""
    w = f' font-weight="{weight}"' if weight != 400 else ""
    return f'<text x="{x}" y="{y}" class="{fam}" font-size="{size}" fill="{fill}"{w}{ls}{a}>{escape(s)}</text>'


def key(y, s):
    return t(KEY_X, y, s.upper(), size=10.5, fill=DIM, track=2.5)


def rule(y, x1=PAD, x2=W - PAD):
    return f'<line x1="{x1}" y1="{y}" x2="{x2}" y2="{y}" stroke="{LINE}"/>'


def panel(h, body, label="", right="", aria=""):
    """Framed black panel. Without a label the header row is dropped and content moves up."""
    if not label:
        body = f'<g transform="translate(0 -46)">{body}</g>'
        h -= 46
    ticks = (f'M0 10 V0 H10 M{W-10} 0 H{W} V10 M0 {h-10} V{h} H10 M{W-10} {h} H{W} V{h-10}')
    head = ""
    if label:
        head = (t(PAD, 40, label.upper(), size=10.5, fill=DIM, track=2.5)
                + (t(W - PAD, 40, right.upper(), size=10.5, fill=DIM, track=2.5, anchor="end") if right else "")
                + rule(56))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {h}" width="{W}" height="{h}" role="img" aria-label="{escape(aria or label)}">
<style>.m{{font-family:{MONO}}}.s{{font-family:{SANS}}}</style>
<rect width="{W}" height="{h}" fill="{BG}"/>
<rect x=".5" y=".5" width="{W-1}" height="{h-1}" fill="none" stroke="{LINE}"/>
<path d="{ticks}" fill="none" stroke="{MID}"/>
{head}
{body}
</svg>
'''


def write(name, svg):
    path = os.path.join(OUT, name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(svg)


# ── static panels ───────────────────────────────────────────────────────────

SECTIONS = [("01", "index"), ("02", "selected work"), ("03", "experience"),
            ("04", "stack"), ("05", "activity")]


def headers():
    for n, name in SECTIONS:
        T = name.upper()
        x = 68 + len(T) * 11.2 + 20
        write(f"headers/{n}.svg", f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} 44" width="{W}" height="44" role="img" aria-label="{n} {name}">
<style>text{{font-family:{MONO};font-size:13px;letter-spacing:3px;fill:#8a8a8a}}</style>
<text x="0" y="27">{n}</text><text x="44" y="27">⁄</text><text x="68" y="27" font-weight="700">{T}</text>
<line x1="{round(x)}" y1="22.5" x2="{W-8}" y2="22.5" stroke="#8a8a8a" stroke-opacity=".35"/>
<path d="M{W-8} 16.5 V28.5" stroke="#8a8a8a" stroke-opacity=".6"/>
</svg>
''')


def index():
    rows = [
        ("name", [("Geonhee Park", INK), ("  박건희", DIM)]),
        ("study", [("BSc Computer Science", INK), ("  —  Lancaster University  —  2028", MID)]),
        ("route", [("Korea → Moscow → Lancaster", INK)]),
        ("speaks", [("Korean · English · Russian", INK)]),
        ("focus", [("AI tooling · machine learning · software engineering · interfaces", INK)]),
        None,
        ("building", [("8control", INK), ("  env vars and secrets for Claude Code, Codex, MCP", MID)]),
        ("", [("d1-router", INK), ("  per-turn model routing for coding agents", MID)]),
        ("running", [("local LLMs", INK), ("  Ollama · Qwen · quantisation · MCP servers", MID)]),
        ("studying", [("networking · cryptography · ARM assembly", INK)]),
        ("long-term", [("engineering at Roblox", INK)]),
    ]
    y, body = 92, []
    for row in rows:
        if row is None:
            body.append(rule(y - 10))
            y += 22
            continue
        k, parts = row
        if k:
            body.append(key(y, k))
        spans = "".join(f'<tspan fill="{c}">{escape(s)}</tspan>' for s, c in parts)
        body.append(f'<text x="{VAL_X}" y="{y}" class="m" font-size="13" xml:space="preserve">{spans}</text>')
        y += 28
    write("panels/index.svg", panel(y + 6, "\n".join(body), "whoami", "@8prct",
                                    "whoami: Geonhee Park, BSc Computer Science at Lancaster University (2028); "
                                    "building 8control and d1-router; running local LLMs"))


def experience():
    roles = [
        ("Hyosung TNS", "Moscow, Russia", "Machine learning intern — predictive maintenance", [
            "ATM failure prediction within a 30-day window",
            "~4–5 GB of operational data: cleaning, preprocessing, feature engineering",
            "Gradient-boosted models (LightGBM, XGBoost) for preventive maintenance",
        ]),
        ("Roblox", "Independent", "Digital creator — UGC clothing", [
            "~700 clothing assets designed and published",
            "Catalogue still earns recurring revenue years after release",
        ]),
    ]
    y, body = 96, []
    for i, (org, where, role, points) in enumerate(roles):
        if i:
            body.append(rule(y - 14))
            y += 26
        body.append(t(PAD, y, org, size=20, weight=700, mono=False, track=-0.3))
        body.append(t(W - PAD, y, where.upper(), size=10.5, fill=DIM, track=2.5, anchor="end"))
        y += 26
        body.append(t(PAD, y, role, size=13, fill=MID))
        y += 30
        for p in points:
            body.append(f'<line x1="{PAD}" y1="{y-4.5}" x2="{PAD+12}" y2="{y-4.5}" stroke="{DIM}"/>')
            body.append(t(PAD + 24, y, p, size=13))
            y += 24
        y += 12
    write("panels/experience.svg", panel(y - 4, "\n".join(body), "", "",
                                         "Experience: Hyosung TNS machine learning intern (ATM predictive maintenance); "
                                         "Roblox digital creator (~700 clothing assets)"))


def stack():
    rows = [
        ("languages", "Python · C · JavaScript · Rust · Go · SQL · ARM assembly"),
        ("data", "pandas · NumPy · LightGBM · XGBoost"),
        ("ai", "Ollama · Qwen · local LLMs · MCP · agents"),
        ("infra", "Docker · Linux · Oracle Cloud · self-hosted servers"),
        ("networks", "DNS · Mininet · protocols"),
        ("security", "cryptography · AES · Ed25519 · web security"),
        ("design", "HCI · UI/UX · interface patterns · typography"),
        ("tools", "Git · VS Code · Codex · Claude Code"),
    ]
    y, body = 92, []
    for k, v in rows:
        body.append(key(y, k))
        body.append(t(VAL_X, y, v, size=13))
        y += 28
    write("panels/stack.svg", panel(y + 6, "\n".join(body), "", "",
                                    "Stack: " + "; ".join(f"{k}: {v}" for k, v in rows)))


# ── live panels ─────────────────────────────────────────────────────────────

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
        return "push", repo
    if tp == "CreateEvent" and p.get("ref_type") == "repository":
        return "create", repo
    if tp == "CreateEvent" and p.get("ref_type") == "tag":
        return "tag", f"{repo}@{p.get('ref')}"
    if tp == "ReleaseEvent" and p.get("action") == "published":
        return "release", f"{repo} {p.get('release', {}).get('tag_name', '')}".strip()
    if tp == "PullRequestEvent":
        pr = p.get("pull_request", {})
        if p.get("action") == "opened":
            return "pr open", f"{repo}#{pr.get('number')}"
        if p.get("action") == "closed" and pr.get("merged"):
            return "pr merge", f"{repo}#{pr.get('number')}"
    if tp == "IssuesEvent" and p.get("action") in ("opened", "closed"):
        return ("issue open" if p["action"] == "opened" else "issue close"), f"{repo}#{p.get('issue', {}).get('number')}"
    if tp == "ForkEvent":
        return "fork", repo
    if tp == "PublicEvent":
        return "publish", repo
    return None  # stars and everything else stay off the profile


def activity_rows(limit=6):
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
      repositories(ownerAffiliations:OWNER,privacy:PUBLIC,first:100){totalCount nodes{stargazerCount}}}}"""
    u = api("https://api.github.com/graphql", {"query": q, "variables": {"u": USER}})["data"]["user"]
    cal = u["contributionsCollection"]["contributionCalendar"]
    weeks = [[(d["date"], d["contributionCount"]) for d in w["contributionDays"]] for w in cal["weeks"]]
    days = [d for w in weeks for d in w]
    # current streak: today may still be empty, so start from yesterday in that case
    i = len(days) - 1
    if days and days[i][1] == 0:
        i -= 1
    cur = 0
    while i >= 0 and days[i][1] > 0:
        cur, i = cur + 1, i - 1
    best = run = 0
    for _, c in days:
        run = run + 1 if c else 0
        best = max(best, run)
    return {
        "total": cal["totalContributions"],
        "current": cur,
        "longest": best,
        "repos": u["repositories"]["totalCount"],
        "weeks": weeks,
    }


def live():
    rows = activity_rows()
    s = contributions()

    body, y = [], 98
    # numbers
    stats = [(f'{s["total"]}', "contributions · 12 mo"), (f'{s["current"]}d', "current streak"),
             (f'{s["longest"]}d', "longest streak"), (f'{s["repos"]}', "public repos")]
    col = (W - 2 * PAD) / 4
    for i, (n, label) in enumerate(stats):
        x = PAD + i * col
        if i:
            body.append(f'<line x1="{x - 16:.1f}" y1="{y - 30}" x2="{x - 16:.1f}" y2="{y + 18}" stroke="{LINE}"/>')
        body.append(t(round(x), y, n, size=34, weight=700, mono=False, track=-1))
        body.append(t(round(x), y + 20, label.upper(), size=10, fill=DIM, track=2))
    y += 52

    # weekly bars, last 12 months
    weeks = s["weeks"]
    totals = [sum(c for _, c in w) for w in weeks]
    peak = max(totals) or 1
    bh, n = 64, len(weeks)
    step = (W - 2 * PAD) / n
    base = y + bh
    for i, (w, v) in enumerate(zip(weeks, totals)):
        x = PAD + i * step
        if v == 0:
            body.append(f'<rect x="{x:.1f}" y="{base - 1}" width="{step - 4:.1f}" height="1" fill="{LINE}"/>')
            continue
        h = max(3, round(bh * v / peak))
        shade = INK if i == n - 1 else (MID if v >= peak * 0.5 else "#5e5e5e")
        body.append(f'<rect x="{x:.1f}" y="{base - h}" width="{step - 4:.1f}" height="{h}" fill="{shade}"/>')
    last_month = None
    for i, w in enumerate(weeks):
        m = w[0][0][:7]
        if m != last_month and i < n - 2:
            if last_month is not None:
                label = datetime.strptime(m, "%Y-%m").strftime("%b").upper()
                body.append(t(round(PAD + i * step), base + 18, label, size=9.5, fill=DIM, track=1.5))
            last_month = m
    y = base + 48

    # activity log
    body.append(rule(y - 18))
    body.append(key(y + 8, "recent"))
    y += 8
    if not rows:
        body.append(t(VAL_X, y, "quiet for now", fill=MID))
        y += 28
    for day, verb, target in rows:
        body.append(t(VAL_X, y, day, fill=DIM))
        body.append(t(VAL_X + 112, y, verb.upper(), size=10.5, fill=MID, track=2))
        body.append(t(VAL_X + 232, y, target))
        y += 26
    write("panels/activity.svg", panel(y + 10, "\n".join(body), "activity", "last 12 months",
                                       f'{s["total"]} contributions in the last year; current streak {s["current"]} days; '
                                       + "; ".join(f"{d} {v} {tg}" for d, v, tg in rows)))


if __name__ == "__main__":
    headers()
    index()
    experience()
    stack()
    if TOKEN:
        live()
    else:
        print("no GITHUB_TOKEN: skipped live panels")
