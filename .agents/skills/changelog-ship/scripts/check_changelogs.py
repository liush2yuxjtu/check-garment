"""Check the three changelogs or a proposed opening sentence. Review meaning separately."""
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

# These are editing cues, not a Chinese parser. Avoid splitting 并排, 合并, 一并 or 并行.
ACTION = (r"(?:生成|起草|拆分|整理|改写|更新|发布|推送|提交|上传|下载|发送|"
          r"导入|导出|打开|保存|关闭|创建|删除|恢复|显示|标出|检查|核对|读回|比对|"
          r"验证|测试|切换|选择|推荐|记录|修复|同步|添加|移除|运行|执行|完成|标记)")
CHAIN = re.compile(
    r"(?<![暂姑尚])且|然后|随后"
    rf"|(?<![合兼归吞一购])并(?=(?:已(?:经)?|可(?:以)?|会|需要|应)?(?:把|将|{ACTION}))"
    rf"|先.+?再(?={ACTION})|{ACTION}了.+?同时(?={ACTION})"
    rf"|(?:可以|能够|需要|会).+?也(?:可以|能|需要|会)(?={ACTION})")


def sentence_issue(text):
    if not re.fullmatch(r"[^。！？!?，,;；\r\n]+。", text) or not re.search(r"[\u4e00-\u9fff]", text):
        return "请只写一句中文短句。"
    if CHAIN.search(text):
        return "请把独立动作分开写。"
    if re.search(r"(?:已|会|将|可|能)被|被" + ACTION, text):
        return "请改用主动语态。"
    if re.match(rf"(?:已(?:经)?|现可|现在可以|支持){ACTION}(?!的)", text):
        return "请写出动作主语。"
    return None


def lead_issue(text):
    # Only the link label is visible to the reader. A URL may contain punctuation.
    visible = re.sub(r"\[([^\]\n]+)\]\([^()\n]+\)", r"\1", text.strip())
    return sentence_issue(visible.replace("**", ""))


def sections(text):
    """Slice by complete dates so earlier words and whitespace stay intact."""
    parts = re.split(r"(?m)^## (\d{4}-\d{2}-\d{2})\n", text)
    return {day: section.removesuffix("\n\n") if section.endswith("\n\n") else section.removesuffix("\n")
            for day, section in zip(parts[1::2], parts[2::2])}


def check(path, style_days=None):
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
        elif line.startswith("- "):
            if style_days is None or (last and last.isoformat() in style_days):
                issue = sentence_issue(line[2:])
                if issue:
                    errors.append(f"{number}: {issue}")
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
    # Preserve historical wording. The date comparison below still protects every other day.
    style_days = set(days) if previous is not None else None
    for name in NAMES:
        path = directory / name
        issues = check(path, style_days)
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
    parser.add_argument("directory", type=Path, nargs="?",
                        help="Changelog directory. Defaults to . unless checking only --lead")
    parser.add_argument("--lead", help="First paragraph of a progress update or delivery message")
    parser.add_argument("--previous", type=Path, help="Directory with prior split editions")
    parser.add_argument("--day", type=date.fromisoformat, action="append", default=[],
                        help="Editable Shanghai date, repeat for each date")
    args = parser.parse_args()
    if bool(args.previous) != bool(args.day):
        parser.error("use --previous and --day together for incremental updates")
    problems = []
    if args.directory is not None or args.previous or args.lead is None:
        problems = audit(args.directory or Path("."), args.previous, [d.isoformat() for d in args.day])
    if args.lead is not None:
        issue = lead_issue(args.lead)
        if issue:
            problems.append(f"首段: {issue}")
    if problems:
        sys.exit("\n".join(problems))
    print("格式检查通过。请另行核对事实、主语和动作。")
