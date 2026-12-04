#!/usr/bin/env python3
"""Generate activity.svg (GitHub stats card) for a user. Stdlib only.
Usage: GITHUB_TOKEN=... python3 scripts/generate_activity.py <login> <out.svg>
       python3 scripts/generate_activity.py --demo <out.svg>   (fake data, for preview)"""
import json, os, sys, urllib.request, datetime as dt
from html import escape

FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI','Inter','Helvetica Neue',Arial,sans-serif"
LANG_COLORS = {"JavaScript":"#f1e05a","TypeScript":"#3178c6","Python":"#3572A5","CSS":"#7c3aed","HTML":"#e34c26","Java":"#b07219","Kotlin":"#A97BFF","Swift":"#F05138","Shell":"#89e051","Dart":"#00B4AB"}

QUERY = """query($login:String!){user(login:$login){
 contributionsCollection{totalCommitContributions contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}
 repositories(ownerAffiliations:OWNER,privacy:PUBLIC,isFork:false,first:100){totalCount nodes{languages(first:8,orderBy:{field:SIZE,direction:DESC}){edges{size node{name}}}}}}}"""

def fetch(login, token):
    req = urllib.request.Request("https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json", "User-Agent": "profile-activity"})
    d = json.load(urllib.request.urlopen(req))
    if "errors" in d: raise SystemExit(d["errors"])
    u = d["data"]["user"]; cc = u["contributionsCollection"]; cal = cc["contributionCalendar"]
    days = [(x["date"], x["contributionCount"]) for w in cal["weeks"] for x in w["contributionDays"]]
    langs = {}
    for r in u["repositories"]["nodes"]:
        for e in r["languages"]["edges"]:
            langs[e["node"]["name"]] = langs.get(e["node"]["name"], 0) + e["size"]
    return dict(total=cal["totalContributions"], commits=cc["totalCommitContributions"],
                repos=u["repositories"]["totalCount"], days=days, langs=langs)

def demo():
    today = dt.date.today(); import random; random.seed(3)
    days = [((today - dt.timedelta(days=i)).isoformat(), random.choice([0,0,1,2,5,9])) for i in range(364, -1, -1)]
    return dict(total=sum(c for _, c in days), commits=120, repos=12, days=days,
                langs={"JavaScript":70,"TypeScript":20,"CSS":6,"HTML":4})

def streaks(days):
    today = dt.date.today().isoformat(); best = cur = run = 0
    for d, c in days:
        run = run + 1 if c else 0; best = max(best, run)
    cur = 0
    for d, c in reversed(days):
        if d > today: continue
        if c: cur += 1
        elif d == today: continue   # today not over yet
        else: break
    return cur, best

def render(s):
    cur, best = streaks(s["days"]); last = s["days"][-30:]; mx = max([c for _, c in last] + [1])
    updated = dt.datetime.now(dt.timezone.utc).strftime("Updated %d %b %Y, %H:%M UTC")
    tiles = [("Contributions", s["total"], "this year", "#22d3ee"), ("Commits", s["commits"], "this year", "#a855f7"),
             ("Current streak", cur, "days in a row", "#10b981"), ("Longest streak", best, "days", "#f59e0b"),
             ("Repositories", s["repos"], "public", "#ec4899")]
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="560" viewBox="0 0 1200 560">',
         '<defs><linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0c1122"/><stop offset="1" stop-color="#06080f"/></linearGradient>'
         '<radialGradient id="gl" cx="10%" cy="0%" r="70%"><stop offset="0" stop-color="#10b981" stop-opacity="0.22"/><stop offset="1" stop-color="#10b981" stop-opacity="0"/></radialGradient></defs>',
         '<rect width="1200" height="560" rx="20" fill="url(#bg)"/><rect width="1200" height="560" rx="20" fill="url(#gl)"/><rect x="0.5" y="0.5" width="1199" height="559" rx="20" fill="none" stroke="#1f2740"/>']
    tw = (1120 - 4 * 14) / 5
    for i, (lab, val, sub, col) in enumerate(tiles):
        x = 40 + i * (tw + 14)
        o.append(f'<rect x="{x:.1f}" y="36" width="{tw:.1f}" height="108" rx="14" fill="#ffffff" fill-opacity="0.03" stroke="#1f2740"/>'
                 f'<polygon points="{x+16:.1f},58 {x+24:.1f},54 {x+32:.1f},58 {x+24:.1f},62" fill="{col}"/><polygon points="{x+16:.1f},58 {x+24:.1f},62 {x+24:.1f},71 {x+16:.1f},67" fill="{col}" fill-opacity="0.55"/><polygon points="{x+32:.1f},58 {x+24:.1f},62 {x+24:.1f},71 {x+32:.1f},67" fill="{col}" fill-opacity="0.35"/>'
                 f'<text x="{x+42:.1f}" y="66" font-family="{FONT}" font-size="13" font-weight="600" fill="#9aa3b8">{lab}</text>'
                 f'<text x="{x+16:.1f}" y="112" font-family="{FONT}" font-size="40" font-weight="800" fill="#eef1f8">{val}</text>'
                 f'<text x="{x+16:.1f}" y="132" font-family="{FONT}" font-size="12" fill="#5b6478">{sub}</text>')
    o.append(f'<text x="40" y="190" font-family="{FONT}" font-size="16" font-weight="700" fill="#eef1f8">Daily activity</text>'
             f'<text x="148" y="190" font-family="{FONT}" font-size="13" fill="#6b7489">last 30 days</text>'
             f'<text x="1160" y="190" text-anchor="end" font-family="{FONT}" font-size="13" fill="#9aa3b8">{sum(c for _, c in last)} contributions</text>')
    base, top, step = 410, 230, 1120 / 30
    o.append(f'<rect x="40" y="{base}" width="1120" height="6" rx="3" fill="#ffffff" fill-opacity="0.05"/>')
    for i, (d, c) in enumerate(last):
        x = 40 + i * step + 8; w = step - 20
        if c == 0:
            o.append(f'<rect x="{x:.1f}" y="{base-2}" width="{w:.1f}" height="4" rx="2" fill="#2a3350"/>'); continue
        h = max(8, (base - top) * c / mx); y = base - h
        o.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="#1c8ea0"/><polygon points="{x+w:.1f},{y:.1f} {x+w+6:.1f},{y-4:.1f} {x+w+6:.1f},{y+h-4:.1f} {x+w:.1f},{y+h:.1f}" fill="#126270"/><polygon points="{x:.1f},{y:.1f} {x+6:.1f},{y-4:.1f} {x+w+6:.1f},{y-4:.1f} {x+w:.1f},{y:.1f}" fill="#22d3ee"/>')
    for idx in (0, 10, 20, 29):
        dd = dt.date.fromisoformat(last[idx][0]); o.append(f'<text x="{40+idx*step+8:.0f}" y="440" font-family="{FONT}" font-size="11" fill="#5b6478">{dd.strftime("%d %b")}</text>')
    o.append(f'<text x="40" y="488" font-family="{FONT}" font-size="16" font-weight="700" fill="#eef1f8">Languages</text>')
    tot = sum(s["langs"].values()) or 1; items = sorted(s["langs"].items(), key=lambda kv: -kv[1])[:6]; x = 160
    for n, v in items:
        w = 1000 * v / tot
        o.append(f'<rect x="{x:.1f}" y="478" width="{max(w,2):.1f}" height="14" rx="3" fill="{LANG_COLORS.get(n,"#64748b")}"/>'); x += w
    x = 160
    for n, v in items:
        o.append(f'<rect x="{x:.0f}" y="512" width="9" height="9" rx="2" fill="{LANG_COLORS.get(n,"#64748b")}"/><text x="{x+15:.0f}" y="521" font-family="{FONT}" font-size="12" fill="#9aa3b8">{escape(n)} {round(100*v/tot)}%</text>')
        x += 40 + len(n) * 7 + 30
    o.append(f'<text x="1160" y="540" text-anchor="end" font-family="{FONT}" font-size="10" fill="#4b5468">{updated}</text></svg>')
    return "".join(o)

if __name__ == "__main__":
    if sys.argv[1] == "--demo": stats, out = demo(), sys.argv[2]
    else: stats, out = fetch(sys.argv[1], os.environ["GITHUB_TOKEN"]), sys.argv[2]
    open(out, "w").write(render(stats))
