"""Refresh the "Latest Activity" part of README.md from public GitHub and Hugging Face data."""
import json
import os
import re
import urllib.request
from pathlib import Path

# ---- Settings ----
OWNERS = ["users/gloomcheng", "orgs/RikaiDev", "orgs/WeeMed", "orgs/FANSEE-LAB"]
SKIP = {"gloomcheng", ".github", "homebrew-tap", "charlotte-vibe-games", "ben-vide-games"}
MODEL_OWNER = "weemed"
MAX_REPOS = 6
MAX_MODELS = 5

README = Path(__file__).resolve().parent.parent / "README.md"


def fetch(url):
    headers = {"User-Agent": "profile-readme"}
    if url.startswith("https://api.github.com/") and os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as response:
        return json.load(response)


def short(text, limit=110):
    text = " ".join(text.split())
    first = re.split(r"(?<=[.。])\s", text)[0].rstrip(".")
    return first if len(first) <= limit else first[:limit].rsplit(" ", 1)[0] + "…"


def repo_lines():
    repos = []
    for owner in OWNERS:
        repos += fetch(f"https://api.github.com/{owner}/repos?type=public&sort=pushed&per_page=50")
    shown = [r for r in repos if r["description"] and not (r["private"] or r["fork"] or r["archived"])
             and r["name"] not in SKIP and not r["name"].endswith(".github.io")]
    shown.sort(key=lambda r: r["pushed_at"], reverse=True)
    return [f"- **[{r['name']}]({r['html_url']})**: {short(r['description'])} ({r['pushed_at'][:10]})" for r in shown[:MAX_REPOS]]


def model_lines():
    models = fetch(f"https://huggingface.co/api/models?author={MODEL_OWNER}&full=true&limit=50")
    models = [m for m in models if not m["id"].endswith("/README")]
    models.sort(key=lambda m: m["lastModified"], reverse=True)
    return [f"- [{m['id'].split('/')[1]}](https://huggingface.co/{m['id']}) ({m['lastModified'][:10]})" for m in models[:MAX_MODELS]]


def main():
    repos, models = repo_lines(), model_lines()
    if not repos or not models:
        raise SystemExit("A source returned nothing; README.md was left as it is.")
    block = "\n".join(["**Projects**", "", *repos, "", "**Models**", "", *models])
    text = README.read_text(encoding="utf-8")
    new, count = re.subn(r"(<!-- latest:start -->\n).*?(<!-- latest:end -->)", lambda m: m[1] + block + "\n" + m[2], text, flags=re.S)
    if count != 1:
        raise SystemExit("The latest:start and latest:end markers are missing from README.md.")
    README.write_text(new, encoding="utf-8")


if __name__ == "__main__":
    main()
