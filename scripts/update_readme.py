"""Builds the progress section of README.md from the headers of the solution files.

Run: python scripts/update_readme.py
Also runs each solution file, so a broken solution fails CI.
Use --no-run to only rebuild the README.
"""
import re
import subprocess
import sys
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
START, END = "<!-- progress:start -->", "<!-- progress:end -->"
FIELDS = ("Problem", "Link", "Difficulty", "Date", "Approach", "Time", "Space")


def parse(path: Path) -> dict | None:
    text = path.read_text(encoding="utf-8")
    m = re.match(r'\s*"""(.*?)"""', text, re.S)
    if not m:
        return None
    info = {}
    for line in m.group(1).splitlines():
        if ":" in line:
            key, _, value = line.partition(":")
            if key.strip() in FIELDS:
                info[key.strip()] = value.strip()
    if not info.get("Problem") or info["Problem"].startswith("<"):
        return None
    info["topic"] = path.parent.name.split("-", 1)[-1].replace("-", " ").title()
    info["path"] = path.relative_to(ROOT).as_posix()
    return info


def solutions() -> list[dict]:
    files = [p for p in ROOT.glob("[0-9][0-9]-*/*.py") if "TEMPLATE" not in p.name]
    return [s for s in (parse(p) for p in sorted(files)) if s]


def streak(days: set[date], today: date) -> int:
    n, d = 0, today if today in days else today - timedelta(days=1)
    while d in days:
        n, d = n + 1, d - timedelta(days=1)
    return n


def render(items: list[dict], today: date) -> str:
    if not items:
        return "No problems solved yet. Copy `TEMPLATE.py` into a topic folder to add the first one."
    diff = Counter(i.get("Difficulty", "?") for i in items)
    topics = Counter(i["topic"] for i in items)
    days = set()
    for i in items:
        try:
            days.add(date.fromisoformat(i.get("Date", "")))
        except ValueError:
            pass
    out = [
        f"**Solved: {len(items)}** (Easy {diff.get('Easy', 0)}, Medium {diff.get('Medium', 0)}, Hard {diff.get('Hard', 0)})"
        f" · Active days: {len(days)} · Current streak: {streak(days, today)} day(s)",
        "",
        "| Topic | Solved |", "|---|---|",
        *[f"| {t} | {n} |" for t, n in sorted(topics.items())],
        "",
        "| Date | Problem | Topic | Difficulty | Time | Space | Approach |", "|---|---|---|---|---|---|---|",
    ]
    for i in sorted(items, key=lambda x: x.get("Date", ""), reverse=True):
        name = f"[{i['Problem']}]({i['Link']})" if i.get("Link", "").startswith("http") else i["Problem"]
        out.append(f"| {i.get('Date', '')} | {name} ([code]({i['path']})) | {i['topic']} | {i.get('Difficulty', '')} "
                   f"| {i.get('Time', '')} | {i.get('Space', '')} | {i.get('Approach', '').replace('|', '/')} |")
    return "\n".join(out)


def run_all(items: list[dict]) -> bool:
    ok = True
    for i in items:
        r = subprocess.run([sys.executable, "-I", i["path"]], cwd=ROOT, capture_output=True, text=True, timeout=60)
        if r.returncode != 0:
            ok = False
            print(f"FAILED: {i['path']}\n{r.stderr.strip()[-800:]}")
    return ok


def main() -> int:
    items = solutions()
    readme = ROOT / "README.md"
    text = readme.read_text(encoding="utf-8")
    new = text[: text.index(START) + len(START)] + "\n" + render(items, date.today()) + "\n" + text[text.index(END):]
    readme.write_text(new, encoding="utf-8")
    print(f"README updated: {len(items)} solution(s)")
    if "--no-run" not in sys.argv and not run_all(items):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
