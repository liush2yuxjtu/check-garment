---
name: verify-changelog-ship-preview
description: Check the local changelog preview and selected-line export without publishing.
---

# 更新日志预览

在本技能目录运行。

```bash
python3 -B -m unittest discover -s .agents/skills/verify/scripts -v
python3 -B scripts/check_preview.py templates/PREVIEW.template.md --pick 1,4
```

核对编号和状态。读回选择的两条内容。🔍 导出结果不能包含内部线程链接。这里不执行发布。
