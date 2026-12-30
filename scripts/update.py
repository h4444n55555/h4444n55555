"""Redraws the skyline, language grid and commit log from public GitHub data. Runs daily in Actions."""
import json, os, sys, urllib.request
from datetime import date
import content, draw

USER = "h4444n55555"
SKIP = {USER, "kshetri_control", "Kshetri_Control_Website", "AI212-Project", "images"}   # never shown
SKIP_LANG = {"HTML", "Jupyter Notebook", "Batchfile", "Dockerfile"}                          # mostly generated

def call(url, body=None):
    r = urllib.request.Request("https://api.github.com/" + url, data=json.dumps(body).encode() if body else None,
                               headers={"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"], "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(r, timeout=30) as f: return json.load(f)

def live():
    q = 'query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{contributionCount}}}}}}'
    d = call("graphql", {"query": q, "variables": {"u": USER}})
    if d.get("errors"): sys.exit(str(d["errors"]))
    cal = d["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    draw.skyline([sum(k["contributionCount"] for k in w["contributionDays"]) for w in cal["weeks"]][-53:], f'{cal["totalContributions"]} contributions')
    repos = [r for r in call(f"users/{USER}/repos?per_page=100&sort=pushed") if not r["fork"] and not r["private"] and r["name"] not in SKIP]
    sizes, rows = {}, []
    for r in repos:
        for k, v in call(f'repos/{USER}/{r["name"]}/languages').items():
            if k not in SKIP_LANG: sizes[k] = sizes.get(k, 0) + v
        if r["size"]:
            for c in call(f'repos/{USER}/{r["name"]}/commits?author={USER}&per_page=30'):
                msg = c["commit"]["message"].splitlines()[0]
                if len(msg) > 4 and not msg.startswith("Merge "):
                    rows.append((c["commit"]["author"]["date"], c["sha"][:7], r["name"], msg)); break
    rows.sort(reverse=True); draw.languages(sizes)
    draw.log([(h, date.fromisoformat(t[:10]).strftime("%d %b"), n, m) for t, h, n, m in rows])

if __name__ == "__main__":
    draw.diff(content.DIFF); draw.graph(content.PROJECTS, content.PEOPLE)
    if "--static" not in sys.argv: live()
