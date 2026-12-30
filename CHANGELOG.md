# Changelog

本文件按北京时间（`Asia/Shanghai`）记录 `liush2yuxjtu/check-garment` 主分支 `origin/main` 每个有提交的工作日变更。
所有日期分组均按 GitHub Activity API 记录的实际入 `main` 时间核对，无提交的自然日不单列。
每个工作日按 **UX（用户体验）**、**DX（开发者体验）** 与 **AX（Agent 体验，同时覆盖 Agent as Developer 与 Agent as User）** 讲清楚真实变化，并附当日去重提交直链。

## 2026-12-30（周三 · 3 次提交）

基线范围：[提交对比 `b861695...5d6b001`](https://github.com/liush2yuxjtu/check-garment/compare/b8616951f1...5d6b0015e7)。

### UX · 用户体验

- 版师可以用中文或英文在离线图库中搜索 8 个品类的 68 款成衣。图库按同一比例并排展示同款的四种尺寸。
- 版师可以按厘米调整成品尺寸。选定尺寸后可导出不含缝份的净样供逐片复查。
- 5 mm 模式只模拟高亮部位的布料变形。版师仍需在 CLO 中用匹配的人台复核整衣合体性。

### DX · 开发者体验

- 命令行和离线页面共用一套版型数据。开发者可用 `python3 tools/build_wardrobe.py --check` 检查图库是否与生成规则一致。
- 开发者可用 `python3 tools/package_skill.py --out checker.zip` 打包纸样检查技能。解压后即可离线运行。

### AX · Agent 体验（Agent as Developer / Agent as User）

- **Agent as User**：用 `--name wide-leg-pants --args sweep --target-cm 80` 可选出最接近目标脚口围的 78 cm 预设。前后裤片的脚口宽各需增加 1 cm。
- **Agent as Developer**：仓内新增 `changelog-ship` 技能与配套模板。发布时可按变更实际进入主分支的日期整理更新日志。

### 提交清单

- [`5d6b001`](https://github.com/liush2yuxjtu/check-garment/commit/5d6b0015e77731efc8d85a20c8c1e0c4566314fb) chore(skills): sync changelog-ship skill and template from t3-home-repo
- [`662bd63`](https://github.com/liush2yuxjtu/check-garment/commit/662bd63f5d49e16a9fb40a41668bd0ac3e2302db) feat(skills): add changelog-ship skill
- [`490ccc1`](https://github.com/liush2yuxjtu/check-garment/commit/490ccc16147c9765a0906d8f879275471408af80) feat(v0.6.0): expand to 68 graded garment blocks across 8 categories, local 5mm solver step fix, and idempotent Lite Viewer bake

## 2026-12-29（周二 · 4 次提交）

基线范围：[初始基线 `9e83fca`](https://github.com/liush2yuxjtu/check-garment/commit/9e83fca908)。

### UX · 用户体验

- 版师可以在离线页面对照 19 种局部结构的 2D 纸样与 3D 廓形。查看橡筋袖口时可从快速预览切换到 5 mm 模式观察抽褶。
- 版师可以直接拖入 DXF、布易 ET、CLO、SVG、JSON 或 CSV 文件。选中一块裁片后可并排比较四组参数下的 3D 效果。

### DX · 开发者体验

- 开发者可以用 `check-garment --bake preview.html` 生成单文件离线页面。加上 `--base-lite-viewer` 可将预览嵌入现有的 Atelier Lite Viewer 页面。
- 开发者可以用 Metal 批量运行 5 mm 模拟。同一进程只需加载一次计算引擎。

### AX · Agent 体验（Agent as Developer / Agent as User）

- **Agent as User**：先用 `--input` 和 `--list-pieces` 读取纸样中的裁片清单。再用 `--piece` 指定要检查的裁片。
- **Agent as Developer**：可用 `check-garment --bench` 分别测量快速出图和本机支持的 5 mm 模拟耗时。

### 提交清单

- [`b861695`](https://github.com/liush2yuxjtu/check-garment/commit/b8616951f1f0b9c0c3e16f277e33946f27ef10e4) feat(v0.5.0): universal custom pattern import (.dxf, ET .prj, CLO .zprj/.zpac, .svg, .json/.csv) across CLI, Skill, and Offline Baked HTML
- [`37b45d7`](https://github.com/liush2yuxjtu/check-garment/commit/37b45d7cc658ddb23b30688579d1b8436d4a1fdd) perf(v0.4.0): 100x+ speedup via zero-alloc persistent Metal GPU batch, native C11 Z-buffer, Rust SIMD128 WASM Z-buffer, and --bench
- [`df895c8`](https://github.com/liush2yuxjtu/check-garment/commit/df895c846bdd4345057b9c4509703163d6c1533e) feat(v0.3.0): add dual-mode CPU Quick + WebGPU WGSL / Rust WASM / Apple Metal <=5mm XPBD physics across CLI, Skill, and Baked HTML
- [`9e83fca`](https://github.com/liush2yuxjtu/check-garment/commit/9e83fca908322e1b1800f867c8eeb2ab7d6672c0) feat: initial release of check-garment CLI, standalone skill, and offline baked HTML playground

## 验收

- 本文件覆盖 2026-12-29 至 2026-12-30 全部 2 个有提交的工作日（共 7 条去重非合并提交）。
- 每个工作日的起止范围均已对照 GitHub Activity API `refs/heads/main` 与本地真实 `git diff` 核验。
- 相关线上站点与外部服务实时状态未在本轮日志发布中复测（未验证）。
