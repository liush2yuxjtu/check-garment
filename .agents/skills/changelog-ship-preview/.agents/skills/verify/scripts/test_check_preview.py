import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[4]
CHECKER = SKILL_DIR / "scripts" / "check_preview.py"
TEMPLATE = SKILL_DIR / "templates" / "PREVIEW.template.md"


class TestCheckPreview(unittest.TestCase):
    def run_checker(self, path: Path, extra=()):
        return subprocess.run(
            [sys.executable, str(CHECKER), str(path), *extra],
            capture_output=True,
            text=True,
        )

    def test_template_passes_and_pick_works(self):
        res = self.run_checker(TEMPLATE)
        self.assertEqual(res.returncode, 0, res.stderr + res.stdout)
        self.assertIn("共 5 条单行功能", res.stdout)

        picked = self.run_checker(TEMPLATE, ("--pick", "1,4"))
        self.assertEqual(picked.returncode, 0, picked.stderr)
        self.assertIn("- 你可以在图谱中查看新增的示例裁片。", picked.stdout)
        self.assertIn("- Agent 可以在图谱中检索新增的示例裁片。", picked.stdout)
        self.assertNotIn("t3-thread://", picked.stdout)
        self.assertNotIn("#1", picked.stdout)

    def test_rejects_missing_citation(self):
        bad = TEMPLATE.read_text(encoding="utf-8").replace(
            " · 来源：[示例顶层线程标题](t3-thread://v2/00000000-0000-0000-0000-000000000000/11111111-1111-1111-1111-111111111111)",
            "",
            1,
        )
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8") as f:
            f.write(bad)
            p = Path(f.name)
        try:
            res = self.run_checker(p)
            self.assertNotEqual(res.returncode, 0)
        finally:
            p.unlink(missing_ok=True)

    def test_rejects_dev_artifact_and_chained_actions(self):
        bad = TEMPLATE.read_text(encoding="utf-8").replace(
            "你可以在图谱中查看新增的示例裁片。",
            "你可以在 atlas.json 中导入裁片并导出净样。",
        )
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8") as f:
            f.write(bad)
            p = Path(f.name)
        try:
            res = self.run_checker(p)
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("remove engineering/dev artifact", res.stderr)
            self.assertIn("请把独立动作分开写", res.stderr)
        finally:
            p.unlink(missing_ok=True)

    def test_rejects_invalid_status_and_duplicate_id(self):
        bad = TEMPLATE.read_text(encoding="utf-8").replace(
            "**#2** · `子代理运行中`",
            "**#1** · `已上线`",
        )
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8") as f:
            f.write(bad)
            p = Path(f.name)
        try:
            res = self.run_checker(p)
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("duplicate cherry-pick id", res.stderr)
            self.assertIn("invalid status", res.stderr)
        finally:
            p.unlink(missing_ok=True)


if __name__ == "__main__":
    unittest.main()
