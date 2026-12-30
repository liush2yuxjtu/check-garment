"""Validate per-feature-per-line changelog-ship-preview drafts and extract cherry-picked lines."""
import argparse
import importlib.util
from pathlib import Path
import re
import sys

ALLOWED_STATUSES = {
    "已合入待发日志",
    "本地未推送",
    "进行中",
    "子代理运行中",
    "待拍板",
    "未验证",
}

ALLOWED_EDITIONS = {
    "用户版（UX）": "CHANGELOG.md",
    "开发者版（DX）": "CHANGELOG.DX.md",
    "Agent 版（AX）": "CHANGELOG.AX.md",
}

FEATURE_LINE_RE = re.compile(
    r"^- \*\*#(\d+)\*\* · `([^`]+)` · ([^·\n]+?) · 来源：(.+)$"
)
THREAD_LINK_RE = re.compile(r"\[([^\]\n]+)\]\((t3-thread://[^()\s]+)\)")


def _load_changelog_ship_checker():
    sibling = (
        Path(__file__).resolve().parents[2]
        / "changelog-ship"
        / "scripts"
        / "check_changelogs.py"
    )
    if not sibling.is_file():
        return None
    spec = importlib.util.spec_from_file_location("changelog_ship_checker", sibling)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_SHIP = _load_changelog_ship_checker()

if _SHIP is not None:
    ARTIFACT = _SHIP.ARTIFACT
    sentence_issue = _SHIP.sentence_issue
else:
    ARTIFACT = re.compile(
        r"`|[<>\[\]{}|]|https?://|file:|github\.com|origin/main|refs/heads|"
        r"--[a-z]|(?<![a-z0-9])[a-f0-9]{7,40}(?![a-z0-9])|"
        r"\b(?:fix|chore|docs|feat|refactor|perf|test)(?:\([^)]*\))?:|"
        r"(?:^|\s)(?:git|npm|python3?|node)\s+(?=[-a-z./])|[a-z0-9]+_[a-z0-9_]+|"
        r"/(?:Users|tmp|home|var)/|\.(?:md|py|ts|yml|yaml|cjs|sh)\b",
        re.I,
    )

    def sentence_issue(text):
        if not re.fullmatch(r"[^。！？!?，,;；\r\n]+。", text) or not re.search(
            r"[\u4e00-\u9fff]", text
        ):
            return "请只写一句中文短句。"
        return None


def parse_and_validate(path: Path):
    if path.is_symlink() or not path.is_file():
        return ["expected a regular file"], []
    try:
        text = path.read_bytes().decode("utf-8")
    except UnicodeDecodeError:
        return ["invalid UTF-8"], []

    errors = []
    entries = []

    if "\r" in text or not text.endswith("\n") or text.endswith("\n\n"):
        errors.append("use LF and exactly one final newline")

    lines = text.splitlines()
    if not lines or not lines[0].startswith("# 即将发布更新日志预览"):
        errors.append("1: title must start with '# 即将发布更新日志预览'")
    if "changelog-ship" not in text:
        errors.append("must cite original changelog-ship skill")

    current_repo = None
    current_edition = None
    expected_num = 1
    seen_ids = set()

    for lineno, line in enumerate(lines, 1):
        if line != line.rstrip():
            errors.append(f"{lineno}: trailing whitespace")
        if line.startswith("## "):
            heading = line[3:].strip()
            if heading in ("关联工作单元盘点", "点选指引"):
                current_repo = None
                current_edition = None
            else:
                current_repo = heading
                current_edition = None
            continue
        if line.startswith("### "):
            ed = line[4:].strip()
            if current_repo is not None:
                if ed not in ALLOWED_EDITIONS:
                    errors.append(
                        f"{lineno}: edition heading must be one of {sorted(ALLOWED_EDITIONS)}"
                    )
                else:
                    current_edition = ed
            continue
        if line.startswith("- "):
            if current_repo is None or current_edition is None:
                errors.append(
                    f"{lineno}: feature bullet must appear under a repo '##' and edition '###' heading"
                )
                continue
            m = FEATURE_LINE_RE.match(line)
            if not m:
                errors.append(
                    f"{lineno}: line must match '- **#N** · `状态` · <中文短句>。 · 来源：[标题](t3-thread://...)'"
                )
                continue
            num = int(m.group(1))
            status = m.group(2).strip()
            sentence = m.group(3).strip()
            citation_part = m.group(4).strip()

            if num in seen_ids:
                errors.append(f"{lineno}: duplicate cherry-pick id #{num}")
            if num != expected_num:
                errors.append(
                    f"{lineno}: expected sequential id #{expected_num}, got #{num}"
                )
            seen_ids.add(num)
            expected_num = num + 1

            if status not in ALLOWED_STATUSES:
                errors.append(
                    f"{lineno}: invalid status '{status}'; allowed: {sorted(ALLOWED_STATUSES)}"
                )

            if ARTIFACT.search(sentence):
                errors.append(
                    f"{lineno}: remove engineering/dev artifact from feature sentence"
                )
            issue = sentence_issue(sentence)
            if issue:
                errors.append(f"{lineno}: {issue}")

            links = THREAD_LINK_RE.findall(citation_part)
            if not links:
                errors.append(
                    f"{lineno}: citation must include at least one verbatim [Title](t3-thread://...) link"
                )
            else:
                leftover = THREAD_LINK_RE.sub("", citation_part)
                leftover = re.sub(r"[\s·]+", "", leftover)
                if leftover:
                    errors.append(
                        f"{lineno}: citation area should contain only [Title](t3-thread://...) links separated by ' · '"
                    )

            entries.append(
                {
                    "id": num,
                    "repo": current_repo,
                    "edition": current_edition,
                    "target_file": ALLOWED_EDITIONS[current_edition],
                    "status": status,
                    "sentence": sentence,
                    "citations": links,
                }
            )

    if not entries:
        errors.append("no per-feature-per-line entries found")

    return errors, entries


def format_picked(entries, pick_ids):
    selected = [e for e in entries if e["id"] in pick_ids]
    missing = sorted(pick_ids - {e["id"] for e in selected})
    if missing:
        raise ValueError(f"unknown cherry-pick id(s): {missing}")
    out = []
    by_repo = {}
    for e in selected:
        by_repo.setdefault(e["repo"], {}).setdefault(e["target_file"], []).append(
            e["sentence"]
        )
    for repo, editions in by_repo.items():
        out.append(f"## {repo}")
        for target_file in ("CHANGELOG.md", "CHANGELOG.DX.md", "CHANGELOG.AX.md"):
            if target_file not in editions:
                continue
            out.append(f"### {target_file}")
            for sentence in editions[target_file]:
                out.append(f"- {sentence}")
    return "\n".join(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("preview_file", type=Path, help="Path to preview Markdown file")
    parser.add_argument(
        "--pick",
        help="Comma-separated cherry-pick IDs (e.g. 1,3,5) to emit stripped changelog-ship lines",
    )
    args = parser.parse_args()

    errors, entries = parse_and_validate(args.preview_file)
    if errors:
        sys.exit("\n".join(errors))

    if args.pick:
        pick_ids = {int(tok.strip().lstrip("#")) for tok in args.pick.split(",") if tok.strip()}
        try:
            print(format_picked(entries, pick_ids))
        except ValueError as exc:
            sys.exit(str(exc))
        return

    print(
        f"预览格式检查通过（共 {len(entries)} 条单行功能，全部附原样线程引用）。请另行核对事实与主语。"
    )


if __name__ == "__main__":
    main()
