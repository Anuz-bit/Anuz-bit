#!/usr/bin/env python3
"""Refresh public GitHub profile data using only the standard library."""
import argparse
import html
import json
import os
import re
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from urllib.parse import urlencode, urlsplit, quote
from urllib.request import Request, urlopen
from urllib.error import HTTPError

ROOT = Path(__file__).resolve().parents[1]
API = "https://api.github.com"
REPO = re.compile(r"^[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9_.-]+$")
USER = re.compile(r"^[A-Za-z0-9][A-Za-z0-9-]*$")
MARKERS = ("OSS", "PROJECTS")

def repo_name(value):
    if not isinstance(value, str) or not REPO.fullmatch(value):
        raise ValueError("Invalid repository name")
    if any(part in (".", "..") for part in value.split("/")):
        raise ValueError("Invalid repository path")
    return value

def md(value):
    """Render API text as plain Markdown, not executable markup or links."""
    value = " ".join(str(value).split())
    value = html.escape(value, quote=False)
    return re.sub(r"([\\`*_\[\]()|~!])", r"\\\1", value)

def date(value):
    if not isinstance(value, str):
        raise ValueError("Missing date")
    return datetime.fromisoformat(value.replace("Z", "+00:00")).strftime("%d %b %Y").lstrip("0")

def api(path, params=None):
    if not path.startswith("/") or path.startswith("//"):
        raise ValueError("Invalid API path")
    url = API + path + ("?" + urlencode(params) if params else "")
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "Anuz-bit-profile"}
    token = os.environ.get("GH_TOKEN")
    if token:
        headers["Authorization"] = "Bearer " + token
    req = Request(url, headers=headers)
    with urlopen(req, timeout=30) as response:
        if urlsplit(response.geturl()).netloc != "api.github.com":
            raise ValueError("Unexpected API redirect")
        return json.load(response)

def public_repo(name, fetch=api):
    name = repo_name(name)
    try:
        result = fetch("/repos/" + quote(name, safe="/"))
    except HTTPError as error:
        if error.code in (404, 410):
            return None
        raise
    if result.get("private") is not False or result.get("visibility", "public") != "public":
        return None
    canonical = repo_name(result["full_name"])
    if canonical.lower() != name.lower():
        # Preserve curated links and avoid mislabeling transferred repositories.
        return None
    return result

def source_repo(item):
    url = urlsplit(item.get("repository_url", ""))
    if url.scheme != "https" or url.netloc != "api.github.com" or not url.path.startswith("/repos/"):
        raise ValueError("Unexpected repository URL")
    return repo_name(url.path[len("/repos/"):])

def collect(config, fetch=api):
    user = config["username"]
    if not USER.fullmatch(user):
        raise ValueError("Invalid username")
    result = {"merged": [], "open": [], "projects": {}}
    cache = {}
    def get_repo(name):
        key = name.lower()
        if key not in cache:
            cache[key] = public_repo(name, fetch)
        return cache[key]
    for state, qualifier in (("merged", "is:merged"), ("open", "is:open")):
        query = f"is:pr author:{user} is:public -user:{user} {qualifier}"
        response = fetch("/search/issues", {"q": query, "sort": "updated", "order": "desc", "per_page": 30})
        if response.get("incomplete_results") or not isinstance(response.get("items"), list):
            raise ValueError("Incomplete GitHub search; keeping last known snapshot")
        for item in response["items"]:
            if len(result[state]) >= config["max_" + state]:
                break
            if not item.get("pull_request") or item.get("user", {}).get("login", "").lower() != user.lower():
                continue
            name = source_repo(item)
            if name.split("/")[0].lower() == user.lower():
                continue
            metadata = get_repo(name)
            if not metadata or metadata.get("fork"):
                continue
            number = item.get("number")
            if not isinstance(number, int) or number < 1:
                raise ValueError("Invalid pull request number")
            # Verify the PR state using the canonical endpoint; search can be briefly stale.
            try:
                pr = fetch(f"/repos/{name}/pulls/{number}")
            except HTTPError as error:
                if error.code in (404, 410):
                    continue
                raise
            if pr.get("user", {}).get("login", "").lower() != user.lower():
                continue
            if state == "merged" and not pr.get("merged_at"):
                continue
            if state == "open" and (pr.get("state") != "open" or pr.get("merged_at")):
                continue
            stamp = pr["merged_at"] if state == "merged" else pr["created_at"]
            result[state].append({"repo": name, "number": number, "title": pr["title"], "date": stamp,
                                  "draft": bool(pr.get("draft"))})
    result["merged"].sort(key=lambda p: p["date"], reverse=True)
    result["open"].sort(key=lambda p: p["date"], reverse=True)
    for project in config["projects"]:
        name = repo_name(project["repo"])
        if name.split("/")[0].lower() != user.lower():
            raise ValueError("Selected projects must belong to the profile owner")
        metadata = get_repo(name)
        if not metadata:
            # Do not publish metadata for a private or transferred project.
            result["projects"][name] = {"available": False}
            continue
        result["projects"][name] = {
            "available": True, "archived": bool(metadata.get("archived")),
            "pushed_at": metadata.get("pushed_at"),
            "language": metadata.get("language")
        }
    return result

def contribution_line(pr, state, notes):
    name = repo_name(pr["repo"])
    number = pr["number"]
    if not isinstance(number, int) or number < 1:
        raise ValueError("Invalid PR number")
    key = f"{name}#{number}"
    title = md(pr["title"])
    label = "Merged" if state == "merged" else ("Draft" if pr.get("draft") else "Open")
    published = "" if state == "merged" else "Opened "
    line = f"- [**{md(key)}**](https://github.com/{name}/pull/{number}) — {title}\\\n  `{label}` · {published}{date(pr['date'])}"
    if key in notes:
        line += " · " + md(notes[key])
    return line

def oss_block(config, data):
    parts = []
    for state, heading in (("merged", "**Merged upstream**"), ("open", "**Open pull requests**")):
        rows = [contribution_line(p, state, config.get("contribution_notes", {})) for p in data[state]]
        if state == "merged" or rows:
            parts.append(heading + "\n\n" + ("\n".join(rows) if rows else "No public merged upstream pull requests found."))
    return "\n\n".join(parts)

def projects_block(config, data):
    project_lines, notes = [], []
    for project in config["projects"]:
        name = repo_name(project["repo"])
        meta = data["projects"].get(name)
        if not meta or not meta.get("available"):
            continue
        link = f"[**{md(project['name'])}**](https://github.com/{name})"
        category = md(project["category"])
        if meta.get("archived"):
            category += " · Archived"
        project_lines.append(f"### {link}\n\n<sub>{category}</sub>\n\n{md(project['description'])}\n\n`{project['stack']}`")
        last = "Last push: " + date(meta["pushed_at"]) if meta.get("pushed_at") else "Last push not available"
        language = " · Primary language: " + md(meta["language"]) if meta.get("language") else ""
        notes.append(f"- **{md(project['name'])}:** {md(project['notes'])}\\\n  {last}{language} · [Source](https://github.com/{name})")
    if not project_lines:
        return "No selected public projects are currently available."
    details = "<details>\n<summary>Explore project notes &amp; repository activity</summary>\n\n" + "\n".join(notes) + "\n\n</details>"
    return "\n\n".join(project_lines + [details])

def patch(original, blocks):
    updated = original
    for marker in MARKERS:
        start, end = f"<!-- {marker}:START -->", f"<!-- {marker}:END -->"
        if updated.count(start) != 1 or updated.count(end) != 1 or updated.index(start) > updated.index(end):
            raise ValueError(f"Invalid or missing marker pair: {marker}")
        before, rest = updated.split(start, 1)
        _, after = rest.split(end, 1)
        updated = before + start + "\n" + blocks[marker] + "\n" + end + after
    return updated

def render(config, data, original):
    return patch(original, {"OSS": oss_block(config, data), "PROJECTS": projects_block(config, data)})

def atomic_write(path, content):
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n", dir=path.parent, delete=False) as temp:
        temp.write(content)
        temporary = Path(temp.name)
    try:
        os.chmod(temporary, 0o644)
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--snapshot", type=Path, help="Use a local snapshot instead of requesting GitHub (offline testing)")
    parser.add_argument("--check", action="store_true", help="Check output without modifying README")
    args = parser.parse_args()
    config = json.loads((ROOT / "profile.json").read_text(encoding="utf-8"))
    target = ROOT / "README.md"
    original = target.read_text(encoding="utf-8")
    data = json.loads(args.snapshot.read_text(encoding="utf-8")) if args.snapshot else collect(config)
    updated = render(config, data, original)
    if args.check:
        print("README is up to date" if updated == original else "README would change")
        return 0 if updated == original else 1
    if updated != original:
        atomic_write(target, updated)
        print("README refreshed")
    else:
        print("No changes")
    return 0

if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:
        print(f"Profile update failed; previous README preserved ({type(error).__name__}): {error}", file=sys.stderr)
        sys.exit(1)
