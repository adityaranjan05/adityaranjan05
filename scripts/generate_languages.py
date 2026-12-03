
import json
import os
import urllib.request
import xml.sax.saxutils as xml

TOKEN = os.environ["GITHUB_TOKEN"]
USERNAME = os.environ["GITHUB_USERNAME"]

QUERY = """
query($login: String!) {
  user(login: $login) {
    repositories(
      first: 100
      privacy: PUBLIC
      isFork: false
      isArchived: false
      ownerAffiliations: OWNER
    ) {
      nodes {
        languages(first: 20, orderBy: {field: SIZE, direction: DESC}) {
          edges {
            size
            node {
              name
              color
            }
          }
        }
      }
    }
  }
}
"""

request = urllib.request.Request(
    "https://api.github.com/graphql",
    data=json.dumps({
        "query": QUERY,
        "variables": {"login": USERNAME}
    }).encode(),
    headers={
        "Authorization": f"Bearer {TOKEN}",
        "Content-Type": "application/json",
        "User-Agent": "GitHub-Profile-README"
    }
)

with urllib.request.urlopen(request) as response:
    result = json.loads(response.read())

if "errors" in result:
    raise RuntimeError(json.dumps(result["errors"], indent=2))

repositories = result["data"]["user"]["repositories"]["nodes"]

languages = {}

for repo in repositories:
    for edge in repo["languages"]["edges"]:
        name = edge["node"]["name"]
        color = edge["node"]["color"] or "#8B949E"

        if name not in languages:
            languages[name] = {"bytes": 0, "color": color}

        languages[name]["bytes"] += edge["size"]

ranked = sorted(
    languages.items(),
    key=lambda item: item[1]["bytes"],
    reverse=True
)[:8]

total = sum(item["bytes"] for _, item in ranked)

if total == 0:
    raise RuntimeError("No public repository language data was found.")

WIDTH = 846
ROW_HEIGHT = 65
TOP_PADDING = 85
BOTTOM_PADDING = 35

HEIGHT = TOP_PADDING + len(ranked) * ROW_HEIGHT + BOTTOM_PADDING

parts = [
    f'<svg xmlns="http://www.w3.org/2000/svg" '
    f'width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}">',
    '<rect width="100%" height="100%" rx="12" fill="#0D1117"/>',
    '<text x="28" y="35" fill="#A78BFA" font-size="13" '
    'font-family="monospace" letter-spacing="2">LANGUAGES</text>',
    f'<text x="{WIDTH-28}" y="35" text-anchor="end" '
    'fill="#8B949E" font-size="11" font-family="monospace">'
    f'{len(repositories)} PUBLIC SOURCE REPOSITORIES</text>'
]

for index, (name, data) in enumerate(ranked):
    y = TOP_PADDING + index * ROW_HEIGHT
    percent = data["bytes"] / total * 100
    color = xml.escape(data["color"])
    safe_name = xml.escape(name)

    parts.extend([
        f'<text x="28" y="{y}" fill="#C9D1D9" font-size="14" '
        f'font-family="Arial">{safe_name}</text>',
        f'<text x="{WIDTH-28}" y="{y}" text-anchor="end" '
        f'fill="#8B949E" font-size="13" font-family="monospace">'
        f'{percent:.1f}%</text>',
        f'<rect x="28" y="{y+12}" width="{WIDTH-56}" height="10" '
        'rx="3.5" fill="#30363D"/>',
        f'<rect x="28" y="{y+10}" '
        f'width="{(WIDTH-56)*percent/100:.2f}" height="10" '
        f'rx="3.5" fill="{color}"/>'
    ])

parts.append("</svg>")

os.makedirs("assets", exist_ok=True)

with open("assets/languages.dark.svg", "w", encoding="utf-8") as file:
    file.write("\n".join(parts))

print("Generated assets/languages.dark.svg")
