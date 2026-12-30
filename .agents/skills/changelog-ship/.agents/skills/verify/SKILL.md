---
name: verify-changelog-ship
description: Check audience separation, incremental edits, evidence and single-action Chinese summaries offline.
---

# 更新日志

从仓库根目录运行。测试只使用临时 Git 仓库和草稿。

```bash
python3 -B -m unittest discover -s .agents/skills/changelog-ship/.agents/skills/verify/scripts -v
python3 -B .agents/skills/changelog-ship/scripts/check_changelogs.py --lead '我已起草三份更新日志。'
```

核对三个读者版本和历史日期。确认每项功能都有提交依据。🔍 用 `我已拆分并发布日志。` 替换首段时应返回 1。格式通过不代表事实已核实。这里不发布。
