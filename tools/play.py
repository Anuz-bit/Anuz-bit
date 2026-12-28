#!/usr/bin/env python3
"""Keeps the README alive. Standard library only.

  play.py render    rebuild the README from state.json
  play.py play      apply every open "readme: break|fix|run" issue
  play.py nightly   repair everything and refresh pull request status
  play.py reply     answer and close the issues handled by the last run
"""
import json, os, re, sys, urllib.parse, urllib.request, zlib
import art, tinyc
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPO = os.environ.get("GITHUB_REPOSITORY", "Anuz-bit/Anuz-bit")
REPLIES = Path(os.environ.get("RUNNER_TEMP", "/tmp")) / "readme-replies.json"
ART = ".github/assets/turbo"
TITLE = re.compile(r"^readme: (break|fix) (list|yaml|cursor)$")
RUN = re.compile(r"^readme: run\b", re.I)
SHOWN = 5  # programs playing on the page
LOGIN = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})$")

BUGS = {
    "list": dict(art="orca", repo="stablyai/orca", pr=86204, name="The paragraph that joined the wrong step",
        text="In Orca's editor, a paragraph typed after a nested list could end up inside the nested step. I reworked the Markdown tokenizer so it stays with the step it belongs to, and added nine regression cases.",
        broken="A paragraph is pulled into nested step 1.2, where it does not belong.", fixed="A paragraph snaps back under step 1, where it belongs."),
    "yaml": dict(art="bat", repo="sharkdp/bat", pr=4344, name="The code block with no colours",
        text="bat left YAML blocks inside Markdown uncoloured. Now they are highlighted, whether the label says `yaml`, `YML` or anything between, and the Markdown after them still renders correctly.",
        broken="A highlighter scans a YAML block and it stays grey.", fixed="A highlighter scans a YAML block and colours appear line by line."),
    "cursor": dict(art="nvim", repo="neovim/neovim", pr=43503, name="The cursor that fell out of the window",
        text="In Neovim, when the bottom line wrapped, the cursor could end up below the window where you can't see it. My patch checks the scroll position again before drawing, with regression tests in Lua.",
        broken="A line wraps and the cursor drops out of the bottom of the window.", fixed="A line wraps, the window scrolls one row and the cursor stays visible."),
}


def api(path, method="GET", data=None):
    req = urllib.request.Request("https://api.github.com/" + path, method=method,
        data=json.dumps(data).encode() if data is not None else None,
        headers={"Accept": "application/vnd.github+json", "User-Agent": "readme",
                 "Authorization": "Bearer " + os.environ["GH_TOKEN"]})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


def load():
    return json.loads((ROOT / "state.json").read_text("utf-8"))


def today():
    n = datetime.now(timezone.utc)
    return f"{n.day} {n:%b %Y}"


def apply(state, verb, bug, login, when):
    """Change the state; returns the reply for the visitor."""
    b, want = state["bugs"][bug], verb == "break"
    if b["broken"] == want:
        return f"Someone got there first: this one is already {'broken' if want else 'repaired'}. Reload the page and try the other button."
    b.update(broken=want, by=login, on=when)
    state["breaks" if want else "repairs"] += 1
    if want and all(x["broken"] for x in state["bugs"].values()):
        return "That was the last one standing. The name at the top of the page has collapsed. Reload it to see, then please help lift it back up."
    if want:
        return "Broken. Reload the page to see it, for you and everyone else, until someone repairs it."
    return "Repaired. Thank you! Reload the page to see it."


def source(body):
    """The code in an issue: what is inside the fence, or everything if there is none."""
    body = (body or "").replace("\r\n", "\n")
    m = re.search(r"```[a-zA-Z+]*\n(.*?)(?:```|\Z)", body, re.S)
    return (m[1] if m else body).strip()


def compile_reply(login, code, programs):
    """Compile a visitor's program. Returns the reply, in the old compiler's voice."""
    name = login.upper() + ".CPP"
    try:
        shapes = tinyc.run(code)
    except tinyc.CompileError as e:
        warn = e.text.startswith("Warning")
        where = f"{name} {e.line}" if e.line else name
        return (f"```\nCompiling {name}:\n{'' if warn else 'Error '}{where}: {e.text}\n*** {'0 errors, 1 warning' if warn else '1 errors in Compile'} ***\n```\n"
                "Fix it and open a new one. The compiler has not aged well, but it is fair.")
    programs.append({"by": login, "code": code})
    return (f"```\nCompiling {name}:\nLines: {code.count(chr(10)) + 1}   Shapes drawn: {len(shapes)}   Errors: 0\nSuccess : Press any key\n```\n"
            f"Your program is now running on the page. It plays first, until {SHOWN} newer ones push it off.")


def play_link(code):
    body = f"Change the code, then press the green button. It will compile and run on the README in about a minute.\n\n```cpp\n{code}\n```"
    return f"https://github.com/{REPO}/issues/new?" + urllib.parse.urlencode({"title": "readme: run", "body": body})


def link(verb, bug):
    q = urllib.parse.urlencode({"title": f"readme: {verb} {bug}",
                                "body": "Press the green button to submit this. The README will change in about a minute."})
    return f"https://github.com/{REPO}/issues/new?{q}"


def person(login):
    return f"[{login}](https://github.com/{login})" if login else "the nightly repair"


STARTERS = {
    "Tunnel": "for (int r = 10; r < 400; r += 12) {\n  setcolor(r / 12 % 15 + 1);\n  circle(320, 240, r);\n}",
    "Star": "for (int a = 0; a < 360; a += 5) {\n  setcolor(a / 5 % 6 + 9);\n  line(320, 240,\n       320 + 230 * cos(a), 240 + 230 * sin(a));\n}",
    "City at night": "for (int x = 0; x < 640; x += 40) {\n  int h = 80 + random(260);\n  setfillstyle(SOLID_FILL, BLUE);\n  bar(x, 480 - h, x + 36, 480);\n  setfillstyle(SOLID_FILL, YELLOW);\n  for (int y = 490 - h; y < 470; y += 20)\n    if (random(2)) bar(x + 8, y, x + 16, y + 10);\n}",
}


def runs(programs):
    latest = programs[::-1][:SHOWN]
    # A new name for every new program, so GitHub's image cache never shows an old run.
    name = f"run-{len(programs)}-{zlib.crc32(json.dumps(latest).encode()):08x}.svg"
    if not (ROOT / ART / name).exists():
        for old in (ROOT / ART).glob("run-*.svg"):
            old.unlink()
        art.programs([(p["by"], p["code"], tinyc.run(p["code"])) for p in latest], name)
    n, who = len(programs), list(dict.fromkeys(p["by"] for p in programs[::-1]))[:10]
    starters = " · ".join(f"[{k}]({play_link(c)})" for k, c in STARTERS.items())
    return f"""<p><img src="{ART}/{name}" width="100%" alt="An old Turbo C++ screen compiles and draws programs written by visitors, one after another"></p>

<a href="{play_link("circle(320, 240, 100);")}"><img src="{ART}/btn-run.svg" alt="Write code" height="39"></a> &nbsp;or start from: {starters}

{n} program{'s' if n != 1 else ''} so far. Latest from {', '.join(person(w) for w in who)}."""


def render(state, readme, programs=None):
    programs = json.loads((ROOT / "programs.json").read_text("utf-8")) if programs is None else programs
    down = [k for k, b in state["bugs"].items() if b["broken"]]
    if len(down) == 3:
        hero = f'<p><img src="{ART}/hero-crashed.svg" width="100%" alt="Anuj Wankhede. The letters of the name lie in a heap: visitors have broken all three bugs. Repair one below to lift it back up."></p>'
    else:
        hero = f'<p><img src="{ART}/hero.svg" width="100%" alt="Anuj Wankhede, software developer, agentic AI and open source, Pune. Animation: three bugs knock the letters of the name to the floor and three patches lift them back."></p>'
    out = []
    for k, m in BUGS.items():
        b, bad = state["bugs"][k], state["bugs"][k]["broken"]
        st = "broken" if bad else "fixed"
        verb = "fix" if bad else "break"
        who = f" {'Broken' if bad else 'Repaired'} by {person(b['by'])} on {b['on']}." if b["on"] else ""
        out.append(f"""### {m['name']}

<p><img src="{ART}/{m['art']}-{st}.svg" width="100%" alt="{m[st]}"></p>

{m['text']} [{m['repo']} #{m['pr']}](https://github.com/{m['repo']}/pull/{m['pr']}) · **{state['prs'][k]}**

<a href="{link(verb, k)}"><img src="{ART}/btn-{verb}.svg" alt="{'Fix it' if bad else 'Break it'}" height="39"></a>{who}
""")
    n = lambda c, w: f"{c} {w}" + ("" if c == 1 else "s")
    if state["breaks"] or state["repairs"]:
        out.append(f"So far: {n(state['breaks'], 'break')}, {n(state['repairs'], 'repair')}.\n")
    for tag, body in (("HERO", hero), ("RUN", runs(programs)), ("BUGS", "\n".join(out).strip())):
        readme, hits = re.subn(rf"(<!-- {tag}:START -->).*?(<!-- {tag}:END -->)",
                               lambda x: f"{x[1]}\n{body}\n{x[2]}", readme, flags=re.S)
        if hits != 1:
            raise SystemExit(f"README.md needs exactly one {tag} marker pair")
    return readme


def save(state):
    p = ROOT / "README.md"
    p.write_text(render(state, p.read_text("utf-8")), "utf-8")
    (ROOT / "state.json").write_text(json.dumps(state, indent=2) + "\n", "utf-8")


def play(state):
    # Read all waiting issues, not only the one that started this run: GitHub drops
    # queued runs when several visitors press buttons at once.
    replies = []
    programs = json.loads((ROOT / "programs.json").read_text("utf-8"))
    for i in api(f"repos/{REPO}/issues?state=open&sort=created&direction=asc&per_page=100"):
        m, login = TITLE.match(i["title"].strip()), i["user"]["login"]
        if m and LOGIN.match(login) and "pull_request" not in i:
            replies.append([i["number"], apply(state, m[1], m[2], login, today())])
        elif RUN.match(i["title"].strip()) and LOGIN.match(login) and "pull_request" not in i:
            replies.append([i["number"], compile_reply(login, source(i.get("body")), programs)])
    (ROOT / "programs.json").write_text(json.dumps(programs, indent=1) + "\n", "utf-8")
    REPLIES.write_text(json.dumps(replies))


def nightly(state):
    for b in state["bugs"].values():
        if b["broken"]:
            b.update(broken=False, by=None, on=today())
            state["repairs"] += 1
    for k, m in BUGS.items():
        try:
            pr = api(f"repos/{m['repo']}/pulls/{m['pr']}")
            state["prs"][k] = "merged" if pr["merged"] else "draft" if pr["draft"] and pr["state"] == "open" else pr["state"]
        except Exception as e:  # keep the last known status
            print("could not refresh", m["repo"], e)


def reply():
    for number, text in json.loads(REPLIES.read_text()) if REPLIES.exists() else []:
        api(f"repos/{REPO}/issues/{number}/comments", "POST", {"body": f"{text}\n\nhttps://github.com/{REPO.split('/')[0]}"})
        api(f"repos/{REPO}/issues/{number}", "PATCH", {"state": "closed"})


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "render"
    if cmd == "reply":
        reply()
    else:
        s = load()
        if cmd == "nightly":
            nightly(s)
        elif cmd == "play":
            play(s)
        elif cmd != "render":
            raise SystemExit(__doc__)
        save(s)
