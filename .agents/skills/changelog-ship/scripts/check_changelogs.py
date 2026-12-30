"""Validate the three reader editions. Facts and audience fit still need review."""
import argparse
from datetime import date
from pathlib import Path
import re
import sys

NAMES = ("CHANGELOG.md", "CHANGELOG.DX.md", "CHANGELOG.AX.md")
TEMPLATES = Path(__file__).resolve().parents[1] / "templates"
ARTIFACT = re.compile(
    r"`|[<>\[\]{}|]|https?://|file:|github\.com|origin/main|refs/heads|"
    r"--[a-z]|(?<![a-z0-9])[a-f0-9]{7,40}(?![a-z0-9])|"
    r"\b(?:fix|chore|docs|feat|refactor|perf|test)(?:\([^)]*\))?:|"
    r"(?:^|\s)(?:git|npm|python3?|node)\s+(?=[-a-z./])|[a-z0-9]+_[a-z0-9_]+|"
    r"(?-i:(?<![A-Za-z])[a-z][a-z0-9_-]*\.[a-z][a-z0-9_-]*)|"
    r"(?:[a-z0-9_.-]+/)+[a-z0-9_.-]+\.[a-z]+|/(?:Users|tmp|home|var)/|"
    r"\.(?:md|py|ts|yml|yaml|cjs|sh)\b|"
    r"^### (?:[UDA]X\b|验收|提交)|Agent as (?:Developer|User)|"
    r"基线范围|提交清单|提交对比|次提交|验收结果|本轮未|线上状态未|暂无(?:变化|更新|变更)|"
    r"\d+\s*(?:个文件|行代码)|Activity API|SHA-?256|\b(?:TODO|TBD|FIXME)\b", re.I)


def sections(text):
    """Slice by complete dates so earlier words and whitespace stay intact."""
    parts = re.split(r"(?m)^## (\d{4}-\d{2}-\d{2})\n", text)
    return {day: section.removesuffix("\n\n") if section.endswith("\n\n") else section.removesuffix("\n")
            for day, section in zip(parts[1::2], parts[2::2])}


def check(path):
    if path.is_symlink() or not path.is_file():
        return ["expected a regular file"]
    try:
        text = path.read_bytes().decode("utf-8")
    except UnicodeDecodeError:
        return ["invalid UTF-8"]
    errors = []
    if "\r" in text or not text.endswith("\n") or text.endswith("\n\n"):
        errors.append("use LF and exactly one final newline")
    lines = text.splitlines()
    template = TEMPLATES / path.name.replace(".md", ".template.md")
    sample = template.read_text(encoding="utf-8")
    if lines[:3] != sample.splitlines()[:3]:
        errors.append("check title and links to the two other editions")
    if sample.strip() == text.strip():
        errors.append("replace the template example")
    last = None
    have_item = False
    seen = set()
    topic = None
    for number, line in enumerate(lines[3:], 4):
        if not line:
            continue
        if line != line.rstrip():
            errors.append(f"{number}: trailing whitespace")
        if line.startswith("## "):
            if last and not have_item:
                errors.append(f"{number}: empty date or feature")
            try:
                day = date.fromisoformat(line[3:])
                if day.isoformat() != line[3:]:
                    raise ValueError
            except ValueError:
                errors.append(f"{number}: expected YYYY-MM-DD")
                continue
            if last and day >= last:
                errors.append(f"{number}: duplicate or out-of-order day")
            last, have_item, seen, topic = day, False, set(), None
            continue
        if not last:
            errors.append(f"{number}: missing date")
        if ARTIFACT.search(line):
            errors.append(f"{number}: remove engineering or audit detail")
        if line.startswith("### ") and line[4:].strip():
            if not have_item and seen:
                errors.append(f"{number}: empty feature heading")
            topic = line
            have_item = False
        elif line.startswith("- ") and re.search(r"[\u4e00-\u9fff]", line):
            if not re.fullmatch(r"- [^。！？!?，,;；]+。", line) or re.search("(?<!暂)且", line):
                errors.append(f"{number}: use one short Chinese sentence per bullet")
            have_item = True
        else:
            errors.append(f"{number}: use a feature heading or Chinese bullet")
        key = (topic, line)
        if key in seen:
            errors.append(f"{number}: repeated text in this section")
        seen.add(key)
    if last and not have_item:
        errors.append("empty final day or feature")
    return errors


def audit(directory, previous=None, days=()):
    errors = []
    has_days = False
    for name in NAMES:
        path = directory / name
        issues = check(path)
        if issues:
            errors.extend(f"{name}: {msg}" for msg in issues)
            continue
        current = sections(path.read_bytes().decode("utf-8"))
        has_days |= bool(current)
        if previous is not None:
            old = previous / name
            if not old.is_file() or old.is_symlink() or old.samefile(path):
                errors.append(f"{name}: use a separate, complete baseline")
                continue
            prior = sections(old.read_bytes().decode("utf-8"))
            for day in (current.keys() | prior.keys()) - set(days):
                if current.get(day) != prior.get(day):
                    errors.append(f"{name}: changed outside the requested days: {day}")
    if not has_days:
        errors.append("no reader updates")
    for name in ("CHANGELOG.UX.md", "CHANEGLOG.DX.md"):
        if (directory / name).exists() or (directory / name).is_symlink():
            errors.append(f"unexpected alias: {name}")
    return errors


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, nargs="?", default=Path("."))
    parser.add_argument("--previous", type=Path, help="Directory with prior split editions")
    parser.add_argument("--day", type=date.fromisoformat, action="append", default=[],
                        help="Editable Shanghai date, repeat for each date")
    args = parser.parse_args()
    if bool(args.previous) != bool(args.day):
        parser.error("use --previous and --day together for incremental updates")
    problems = audit(args.directory, args.previous, [d.isoformat() for d in args.day])
    if problems:
        sys.exit("\n".join(problems))
    print("Three editions checked. Verify facts, audience and active voice separately.")
