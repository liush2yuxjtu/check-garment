"""Offline regression tests: python3 -B -m unittest discover -s evals."""
from datetime import date
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from check_changelogs import audit, lead_issue, NAMES, TEMPLATES
from landings import evidence, repo_name, ZERO


class Editions(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.ux = self.root / NAMES[0]
        self.intro = {}
        for name in NAMES:
            sample = (TEMPLATES / name.replace(".md", ".template.md")).read_text(encoding="utf-8")
            self.intro[name] = sample.split("## ")[0].rstrip() + "\n"
            (self.root / name).write_text(self.intro[name], encoding="utf-8")
        self.head = self.intro[NAMES[0]] + "\n## 2026-12-30\n\n### 查看尺寸\n\n"
        self.valid = self.head + "- 你可以按 80 cm 的目标尺寸选款。\n"
        self.ux.write_text(self.valid, encoding="utf-8")

    def test_audience_without_changes_needs_no_fake_day(self):
        self.assertEqual(audit(self.root), [])
        self.ux.write_text(self.intro[NAMES[0]], encoding="utf-8")
        self.assertTrue(audit(self.root))

    def test_product_names_and_file_formats(self):
        self.ux.write_text(self.valid + "- 图谱支持 DXF 和 SVG 格式。\n", encoding="utf-8")
        name = NAMES[1]
        (self.root / name).write_text(self.intro[name] + "\n## 2026-12-30\n\n- 绘图工具需要 Node.js 22。\n- 开发者可以用 Python 3.9 搜索图谱。\n", encoding="utf-8")
        self.assertFalse(audit(self.root))

    def test_leaks_and_compound_steps(self):
        for text in ("Agent 查看 X_TRACE_ID。", "工具返回 physics.scope。", "你可以用--check查错。",
                     "这次修改 18 个文件。", "本轮未验证。", "你可以导入纸样且可以导出图片。",
                     "你可以选款，工具会推荐尺寸。", "开发者查看 /tmp/test.json。",
                     "检查 981a7fc。", "TODO。", "暂无变化。", "。"):
            with self.subTest(text=text):
                self.ux.write_text(self.head + "- " + text + "\n", encoding="utf-8")
                self.assertTrue(audit(self.root))

    def test_invalid_history_and_aliases(self):
        for bad in (self.valid.replace("12-30", "02-30"), self.valid.replace("AX.md", "UX.md"),
                    self.valid + "\n## 2026-12-30\n\n- 你可以搜款。\n",
                    self.valid + "\n## 2026-12-31\n\n- 你可以搜款。\n",
                    self.valid + "\n### 导出\n", self.valid + "\n", self.valid.replace("\n", "\r\n")):
            with self.subTest(example=bad):
                self.ux.write_text(bad, encoding="utf-8")
                self.assertTrue(audit(self.root))
        self.ux.write_text(self.valid, encoding="utf-8")
        for name in ("CHANGELOG.UX.md", "CHANEGLOG.DX.md"):
            alias = self.root / name
            alias.write_text(self.valid, encoding="utf-8")
            self.assertTrue(audit(self.root))
            alias.unlink()

    def test_same_action_for_different_conditions(self):
        note = "- Agent 应保留原净样。\n"
        text = self.head + note + "\n### 缺少肩部支撑\n\n" + note
        self.ux.write_text(text, encoding="utf-8")
        self.assertFalse(audit(self.root))
        self.ux.write_text(text + note, encoding="utf-8")
        self.assertTrue(audit(self.root))

    def test_independent_actions_and_voice(self):
        for text in ("你可以导入纸样并导出净样。", "你可以选款然后导出纸样。",
                     "你可以先确认单位再导入纸样。", "纸样已被导入。", "已发布三份更新日志。",
                     "你可以导入纸样也可以导出净样。", "工具核对了单位同时标记错误。"):
            with self.subTest(text=text):
                self.ux.write_text(self.head + "- " + text + "\n", encoding="utf-8")
                self.assertTrue(audit(self.root))
        lines = ("你可以并排查看四个尺寸。", "工具会合并重复条目。", "工具会一并导出四个尺寸。",
                 "你可以并行运行检查。", "图谱可以同时显示四个尺寸。", "Agent 不再推荐样衣。",
                 "你可以查看被套的净样。", "Agent 暂且保留草稿。", "更新日志同时显示三个版本。",
                 "已更新的图谱包含 74 个设计。", "纸样台会将更新记录同时显示在三个页面。")
        self.ux.write_text(self.head + "".join("- " + line + "\n" for line in lines), encoding="utf-8")
        self.assertEqual(audit(self.root), [])

    def test_progress_and_delivery_opening(self):
        for lead in ("我已将更新日志拆成三份并发布到 GitHub。", "我读回了文件并核对了日期。",
                     "我已拆分并完成发布。", "我已核对日期并已发布日志。",
                     "我已完成拆分。我已发布日志。", "我已读回文件。\n我已核对日期。",
                     "我已核对日期，稍后发布。", "日志已被发布。", "已起草三份日志。", ""):
            with self.subTest(lead=lead):
                self.assertIsNotNone(lead_issue(lead))
        for lead in ("我已发布三份更新日志。", "我已起草三份更新日志。",
                     "我已核对[主分支记录](https://example.org/history?from=1&to=2)。",
                     "我已核对 **Node.js 22** 的版本要求。"):
            with self.subTest(lead=lead):
                self.assertIsNone(lead_issue(lead))

    def test_lead_cli_alone_and_with_drafts(self):
        script = TEMPLATES.parent / "scripts/check_changelogs.py"

        def run(*args):
            return subprocess.run([sys.executable, "-B", str(script), *args], cwd=self.root,
                                  text=True, capture_output=True)

        self.assertEqual(run(".", "--lead", "我已起草三份更新日志。").returncode, 0)
        self.assertIn("首段", run(".", "--lead", "我已拆分并发布日志。").stderr)
        self.ux.unlink()
        self.assertEqual(run("--lead", "我已核对日期。").returncode, 0)
        self.assertNotEqual(run(".", "--lead", "我已核对日期。").returncode, 0)
        self.assertNotEqual(run().returncode, 0)

    def test_stricter_prose_checks_do_not_require_rewriting_history(self):
        prior = self.root / "before"
        prior.mkdir()
        old = self.head + "- 你可以导入纸样并导出净样。\n"
        self.ux.write_text(old, encoding="utf-8")
        for name in NAMES:
            (prior / name).write_bytes((self.root / name).read_bytes())
        new = self.valid.replace("2026-12-30", "2026-12-31") + "\n## " + old.split("## ", 1)[1]
        self.ux.write_text(new, encoding="utf-8")
        self.assertTrue(audit(self.root))
        self.assertFalse(audit(self.root, prior, ["2026-12-31"]))
        self.ux.write_text(new.replace("并导出", "并保存"), encoding="utf-8")
        self.assertTrue(audit(self.root, prior, ["2026-12-31"]))
        self.ux.write_text(new.replace("选款。", "选款并保存草稿。"), encoding="utf-8")
        self.assertTrue(audit(self.root, prior, ["2026-12-31"]))

    def test_untouched_history(self):
        prior = self.root / "before"
        prior.mkdir()
        for name in NAMES:
            (prior / name).write_bytes((self.root / name).read_bytes())
        days = ["2026-12-31"]
        new = self.valid.replace("## 2026-12-30", "## 2026-12-31\n\n- 你可以搜款。\n\n## 2026-12-30")
        self.ux.write_text(new, encoding="utf-8")
        self.assertFalse(audit(self.root, prior, days))
        for broken in (new.replace("80 cm", "85 cm"), new.split("\n\n## 2026-12-30")[0] + "\n"):
            self.ux.write_text(broken, encoding="utf-8")
            self.assertTrue(audit(self.root, prior, days))


class Activity(unittest.TestCase):
    def test_repo(self):
        for url in ("https://github.com/org/project.git", "git@github.com:org/project.git"):
            self.assertEqual(repo_name(url), "org/project")
        with self.assertRaises(ValueError):
            repo_name("https://example.com/org/project")

    def test_real_git_ranges(self):
        with tempfile.TemporaryDirectory() as td:
            def git(*args):
                return subprocess.check_output(["git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                                                "-c", "commit.gpgSign=false", "-c", "core.hooksPath=/dev/null", *args],
                                               cwd=td, text=True).strip()

            git("init", "-q")
            events = []
            before = ZERO
            for t, names in (("15:59:59", ["catalog"]), ("16:00:00", NAMES),
                             ("16:00:01", [NAMES[1]]), ("16:00:02", [NAMES[2], "catalog"])):
                for name in names:
                    (Path(td) / name).write_text(t, encoding="utf-8")
                git("add", "--", *names)
                git("commit", "-q", "-m", "An intentionally uninformative title")
                sha = git("rev-parse", "HEAD")
                events.insert(0, dict(ref="refs/heads/main", timestamp=f"2026-12-30T{t}Z",
                                      before=before, after=sha, activity_type="push" if events else "branch_creation"))
                before = sha
            first, last = date(2026, 12, 30), date(2026, 12, 31)
            with patch("landings.git", side_effect=git):
                rows = evidence([events[0], *events], sha, first, last)
                self.assertEqual([r["day"] for r in rows], [first.isoformat(), last.isoformat()])
                self.assertEqual([r["commits"] for r in rows], [[events[-1]["after"]], [sha]])
                self.assertEqual(evidence(events, sha, last, last), rows[1:])
                for broken in (events[1:], events[:-1], [events[0], *events[2:]], []):
                    with self.assertRaises(ValueError):
                        evidence(broken, sha, first, last)


if __name__ == "__main__":
    unittest.main()
