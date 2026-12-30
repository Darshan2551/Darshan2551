"""Build the profile graphic from public GitHub data. Uses the GitHub CLI."""
import json
import subprocess
from collections import Counter
from html import escape
from pathlib import Path
from xml.etree import ElementTree

QUERY = """
query {
  user(login:"Darshan2551") {
    contributionsCollection {
      contributionCalendar { weeks { contributionDays { contributionCount date } } }
    }
    repositories(first:100, privacy:PUBLIC, ownerAffiliations:OWNER,
                 isFork:false, orderBy:{field:PUSHED_AT, direction:DESC}) {
      nodes { name isArchived primaryLanguage { name } }
    }
  }
}
"""


def render(user):
    weeks = user["contributionsCollection"]["contributionCalendar"]["weeks"][-26:]
    days = [day for week in weeks for day in week["contributionDays"]]
    counts = [day["contributionCount"] for day in days]
    best = run = 0
    for n in counts:
        run = run + 1 if n else 0
        best = max(run, best)
    repos = [r for r in user["repositories"]["nodes"]
             if not r["isArchived"] and r["name"] != "Darshan2551"]
    languages = Counter(r["primaryLanguage"]["name"] for r in repos if r["primaryLanguage"])
    top = " · ".join(escape(name) for name, _ in languages.most_common(3))
    recent = "   /   ".join(escape(r["name"][:30]) for r in repos[:2])
    out = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 340" width="1000" height="340">',
           '<title>GitHub activity over the last 26 calendar weeks</title>',
           '<rect width="1000" height="340" rx="22" fill="#090b14"/>',
           '<g font-family="Arial,sans-serif" fill="#f7faff">',
           f'<text x="36" y="50" font-size="21" fill="#87eaff">26 WEEKS  ·  {days[-1]["date"]}</text>',
           f'<text x="36" y="107" font-size="36" font-weight="bold">{sum(counts):,} contributions</text>',
           f'<text x="36" y="149" font-size="24">Longest streak · {best} days</text>',
           '<text x="36" y="205" font-size="19" fill="#abaec7">TOP LANGUAGES BY PUBLIC REPO</text>',
           f'<text x="36" y="241" font-size="23">{top}</text>',
           f'<text x="36" y="305" font-size="21" fill="#cecfff">Recent pushes   /   {recent}</text></g>']
    points = []
    for i, week in enumerate(weeks):
        column = []
        for j, day in enumerate(week["contributionDays"]):
            x, y = 448 + 20*i, 82 + 20*j
            n = day["contributionCount"]
            color = ["#222538", "#464695", "#7868ef", "#629bff", "#6cf9ef"][min(4, n.bit_length())]
            out.append(f'<rect x="{x}" y="{y}" width="16" height="16" rx="4" fill="{color}"/>')
            column.append(f"{x+8},{y+8}")
        points.extend(column[::-1] if i % 2 else column)
    path = "M" + " L".join(points)
    out.append(f'<path d="{path}" id="snake" pathLength="1000" stroke="#e6ffff" fill="none" stroke-width="9" stroke-linecap="round" stroke-dasharray="36 1000" opacity="0"/>')
    out.append("""<style>@media (prefers-reduced-motion:no-preference){
      #snake{opacity:.9;animation:travel 18s linear infinite}
      @keyframes travel{from{stroke-dashoffset:36}to{stroke-dashoffset:-1000}}
    }</style></svg>""")
    svg = "\n".join(out)
    ElementTree.fromstring(svg)
    return svg


if __name__ == "__main__":
    data = subprocess.check_output(["gh", "api", "graphql", "-f", "query=" + QUERY])
    Path("assets/activity.svg").write_text(render(json.loads(data)["data"]["user"]))
