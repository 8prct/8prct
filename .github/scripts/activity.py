"""Rewrite the recent-activity block in README.md from the public GitHub events feed.

Runs in GitHub Actions; standard library only. Output is a monochrome,
terminal-style <pre> block with links, no emoji.
"""

import json
import os
import re
import sys
import urllib.request
from datetime import datetime

USER = os.environ.get("GH_USER", "8prct")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
README = os.environ.get("README_PATH", "README.md")
LIMIT = 8
START, END = "<!--ACTIVITY:START-->", "<!--ACTIVITY:END-->"


def fetch_events():
    req = urllib.request.Request(
        f"https://api.github.com/users/{USER}/events/public?per_page=100",
        headers={"Accept": "application/vnd.github+json", "User-Agent": "profile-activity"},
    )
    if TOKEN:
        req.add_header("Authorization", f"Bearer {TOKEN}")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def describe(ev):
    """Return (verb, target_text, target_url) or None to skip."""
    t, p, repo = ev["type"], ev.get("payload", {}), ev["repo"]["name"]
    repo_url = f"https://github.com/{repo}"
    if repo == f"{USER}/{USER}":
        return None  # the profile repo itself (including this bot's commits)
    if t == "PushEvent":
        return "push", repo, repo_url
    if t == "CreateEvent":
        kind = p.get("ref_type")
        if kind == "repository":
            return "create", repo, repo_url
        if kind == "tag":
            return "tag", f"{repo}@{p.get('ref')}", repo_url
        return None
    if t == "ReleaseEvent" and p.get("action") == "published":
        rel = p.get("release", {})
        return "release", f"{repo} {rel.get('tag_name', '')}".strip(), rel.get("html_url", repo_url)
    if t == "PullRequestEvent":
        pr = p.get("pull_request", {})
        action = "merge" if p.get("action") == "closed" and pr.get("merged") else p.get("action")
        if action not in ("opened", "merge"):
            return None
        return ("pr open" if action == "opened" else "pr merge"), f"{repo}#{pr.get('number')}", pr.get("html_url", repo_url)
    if t == "IssuesEvent" and p.get("action") in ("opened", "closed"):
        iss = p.get("issue", {})
        verb = "issue open" if p["action"] == "opened" else "issue close"
        return verb, f"{repo}#{iss.get('number')}", iss.get("html_url", repo_url)
    if t == "ForkEvent":
        return "fork", repo, repo_url
    if t == "PublicEvent":
        return "publish", repo, repo_url
    return None


def render(events):
    rows, seen = [], set()
    events = sorted(events, key=lambda e: e["created_at"], reverse=True)
    for ev in events:
        d = describe(ev)
        if not d:
            continue
        date = datetime.strptime(ev["created_at"], "%Y-%m-%dT%H:%M:%SZ").strftime("%Y-%m-%d")
        key = (date, d[0], d[1])
        if key in seen:  # collapse repeated pushes to the same repo on the same day
            continue
        seen.add(key)
        rows.append((date, *d))
        if len(rows) >= LIMIT:
            break
    if not rows:
        return "<pre>\n$ git log --author=8prct\n  (quiet for now)\n</pre>"
    lines = ["$ git log --author=8prct --oneline", ""]
    for date, verb, text, url in rows:
        lines.append(f'  {date}  {verb:<10}<a href="{url}">{text}</a>')
    return "<pre>\n" + "\n".join(lines) + "\n</pre>"


def main():
    with open(README, encoding="utf-8") as f:
        readme = f.read()
    block = f"{START}\n{render(fetch_events())}\n{END}"
    new = re.sub(re.escape(START) + r".*?" + re.escape(END), lambda _: block, readme, flags=re.S)
    if new == readme:
        print("no change")
        return 0
    with open(README, "w", encoding="utf-8") as f:
        f.write(new)
    print("updated")
    return 0


if __name__ == "__main__":
    sys.exit(main())
