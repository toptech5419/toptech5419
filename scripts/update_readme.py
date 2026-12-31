"""Refresh the "Latest on GitHub" section of the profile README.

Runs daily from .github/workflows/update-readme.yml. Only the text between the
two activity markers is replaced; everything else is written by hand. If GitHub
returns an error or a marker is missing, the script fails and changes nothing.
"""

import json
import os
import urllib.request
from collections import Counter
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

LOGIN = "toptech5419"
README = Path(__file__).resolve().parent.parent / "README.md"
START = "<!-- activity starts -->"
END = "<!-- activity ends -->"
RECENT_PROJECTS = 4
TOP_LANGUAGES = 4
# Page markup, not programming languages.
MARKUP = {"HTML", "CSS"}

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection { contributionCalendar { totalContributions } }
    repositories(first: 100, privacy: PUBLIC, ownerAffiliations: OWNER, isFork: false,
                 orderBy: {field: PUSHED_AT, direction: DESC}) {
      nodes { name url pushedAt isArchived primaryLanguage { name } }
    }
  }
}
"""


def fetch_user(token: str) -> dict[str, Any]:
    """Read public profile data from GitHub's GraphQL API."""
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": LOGIN}}).encode(),
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = json.load(response)
    user = (payload.get("data") or {}).get("user")
    if payload.get("errors") or not user:
        raise RuntimeError(f"GitHub API error: {payload.get('errors')}")
    return user


def format_date(value: date) -> str:
    return f"{value.day} {value:%B %Y}"


def render(user: dict[str, Any], today: date) -> str:
    """Build the markdown for the activity section."""
    projects = [
        repo
        for repo in user["repositories"]["nodes"]
        # An empty repository can have no push date.
        if repo["name"] != LOGIN and not repo["isArchived"] and repo["pushedAt"]
    ]
    total = user["contributionsCollection"]["contributionCalendar"]["totalContributions"]
    languages = Counter(
        repo["primaryLanguage"]["name"]
        for repo in projects
        if repo["primaryLanguage"] and repo["primaryLanguage"]["name"] not in MARKUP
    )

    lines = [f"**{total:,} contributions** in the last year, including private work."]
    if languages:
        names = ", ".join(name for name, _ in languages.most_common(TOP_LANGUAGES))
        lines += ["", f"**Main languages in my public projects:** {names}"]
    if projects:
        lines += ["", "**Recently updated public projects**", ""]
        for repo in projects[:RECENT_PROJECTS]:
            pushed = datetime.fromisoformat(repo["pushedAt"].replace("Z", "+00:00")).date()
            lines.append(f"- [{repo['name']}]({repo['url']}), {format_date(pushed)}")
    lines += ["", f"<sub>This section updates itself every day. Last update: {format_date(today)}.</sub>"]
    return "\n".join(lines)


def replace_section(readme: str, content: str) -> str:
    """Swap the text between the markers, leaving the rest untouched."""
    if readme.count(START) != 1 or readme.count(END) != 1:
        raise ValueError("README must contain each activity marker exactly once")
    before, rest = readme.split(START)
    if END not in rest:
        raise ValueError("The end marker must come after the start marker")
    after = rest.split(END)[1]
    return f"{before}{START}\n{content}\n{END}{after}"


def main() -> None:
    user = fetch_user(os.environ["GITHUB_TOKEN"])
    content = render(user, datetime.now(timezone.utc).date())
    README.write_text(replace_section(README.read_text(encoding="utf-8"), content), encoding="utf-8")


if __name__ == "__main__":
    main()
