# Changelog

本文件按提交哈希（Commit Hash）倒序记录 `liush2yuxjtu/check-garment` 主分支 `origin/main` 每个功能版本的变更。
所有入主分支时间均按北京时间（`Asia/Shanghai`）的 GitHub Activity API 记录核对。
每个版本按 **UX（用户体验）**、**DX（开发者体验）** 与 **AX（Agent 体验，同时覆盖 Agent as Developer 与 Agent as User）** 讲清楚真实变化，并附提交对比范围与直链。

## 5d6b001（2026-12-30 · 同步 `changelog-ship` 技能与日志模板）

基线范围：[提交对比 `662bd63...5d6b001`](https://github.com/liush2yuxjtu/check-garment/compare/662bd63f5d...5d6b0015e7)。

### DX · 开发者体验

- 同步 `t3-home-repo` 最新 `changelog-ship` 技能与 `templates/CHANGELOG.template.md`，统一简洁日志模板并禁止日志混入开发痕迹。

### AX · Agent 体验（Agent as Developer / Agent as User）

- **Agent as Developer**：仓内发版 Agent 可直接套用内置模板生成与全套仓库风格一致的更新日志。

### 提交清单

- [`5d6b001`](https://github.com/liush2yuxjtu/check-garment/commit/5d6b0015e77731efc8d85a20c8c1e0c4566314fb) chore(skills): sync changelog-ship skill and template from t3-home-repo

## 662bd63（2026-12-30 · 内置 `changelog-ship` 发版日志技能）

基线范围：[提交对比 `490ccc1...662bd63`](https://github.com/liush2yuxjtu/check-garment/compare/490ccc1614...662bd63f5d)。

### DX · 开发者体验

- 从 `t3-home-repo` 原样引入 `.agents/skills/changelog-ship/SKILL.md`，固化按入库时间核真、隔离工作区推送与远端读回流程。

### AX · Agent 体验（Agent as Developer / Agent as User）

- **Agent as Developer**：在 `check-garment` 仓内执行发版复盘的 Agent 可直接本地加载 `changelog-ship` 技能。

### 提交清单

- [`662bd63`](https://github.com/liush2yuxjtu/check-garment/commit/662bd63f5d49e16a9fb40a41668bd0ac3e2302db) feat(skills): add changelog-ship skill

## 490ccc1（2026-12-30 · v0.6.0：68 款八大品类成衣图库与 5mm 局部补丁）

基线范围：[提交对比 `b861695...490ccc1`](https://github.com/liush2yuxjtu/check-garment/compare/b8616951f1...490ccc1614)。

### UX · 用户体验

- 离线 3D 图库从 19 个局部结构扩充至 68 款八大品类分级成衣，支持中英文搜款、按厘米调尺寸、同比例四联对比及净样导出回导拆看单片。
- 给出目标成品尺寸后自动换算前后片改版量，紧身款缺弹力主动提醒，并明确标示仅作净样参考、合体复验需回 CLO 3D 上人台。
- 整衣开启 5 mm 物理时仅细分并稳定求解关键局部片区（如袖子、衣身或裤腿），避免多片拼接成衣畸变失稳。

### DX · 开发者体验

- 新增 `tools/build_wardrobe.py` 与 `tests/test_wardrobe.py` 统一生成并校验 Python 与浏览器双端版型一致，技能重复源码改为相对链接并提供 `tools/package_skill.py` 离线打包。
- 修复 `baker.py` 重复注入 Atelier Lite Viewer 时误裁换行的问题，实现字节级幂等注入，并补齐可选 Playwright 浏览器回归脚本。

### AX · Agent 体验（Agent as Developer / Agent as User）

- **Agent as User**：通过 `--garments`、`--group`、`--args sweep`、`--target-cm` 与 `--pattern-out` 完成品类浏览、同比例扫参、目标改版计算与净样导出回导闭环。
- **Agent as Developer**：借助 `build_wardrobe.py --check`、`test_wardrobe.py` 与 8 项 `verify_skill.py` 自动回归双端对齐与文案干净度。

### 提交清单

- [`490ccc1`](https://github.com/liush2yuxjtu/check-garment/commit/490ccc16147c9765a0906d8f879275471408af80) feat(v0.6.0): expand to 68 graded garment blocks across 8 categories, local 5mm solver step fix, and idempotent Lite Viewer bake

## b861695（2026-12-29 · v0.5.0：全格式真实生产纸样直导）

基线范围：[提交对比 `37b45d7...b861695`](https://github.com/liush2yuxjtu/check-garment/compare/37b45d7cc6...b8616951f1)。

### UX · 用户体验

- 命令行、技能与离线网页（点「导入」或拖拽）全面支持直接读取 `.dxf`、布易 ET `.prj`、CLO 3D `.zprj` / `.zpac`、`.svg` 与 `.json` / `.csv` 真实裁片，零 CAD 安装依赖。
- 导入后自动换算厘米尺寸并推断部位与 3D 变换方式，在 2D 面板绘制真实纸样轮廓并支持单值或四联对比。

### DX · 开发者体验

- 新增零第三方依赖的 `src/check_garment/importers.py` 与浏览器离线解析管线，并在 `geometry.py` 与单测中补齐真实多边形扫描网格化回归。

### AX · Agent 体验（Agent as Developer / Agent as User）

- **Agent as User**：通过 `--input`、`--list-pieces`、`--piece` 与 `--op` 先列出任意工厂纸样的裁片清单，再定向对单片跑快速或 5 mm 物理扫参。
- **Agent as Developer**：合成 DXF / SVG / JSON 单测让 Agent 无需私有样件即可稳定回归多格式导入与单位缩放。

### 提交清单

- [`b861695`](https://github.com/liush2yuxjtu/check-garment/commit/b8616951f1f0b9c0c3e16f277e33946f27ef10e4) feat(v0.5.0): universal custom pattern import (.dxf, ET .prj, CLO .zprj/.zpac, .svg, .json/.csv) across CLI, Skill, and Offline Baked HTML

## 37b45d7（2026-12-29 · v0.4.0：百倍级 5mm 物理与 3D 渲染提速）

基线范围：[提交对比 `df895c8...37b45d7`](https://github.com/liush2yuxjtu/check-garment/compare/df895c846b...37b45d7cc6)。

### UX · 用户体验

- 离线网页与命令行全面接入硬件加速与深度缓冲光栅化，5 mm 模式下拖拽旋转更顺滑，单图与批量出图等待时间大幅压缩。

### DX · 开发者体验

- 新增常驻原生加速库 `native/fast_engine/fast_engine.m`（消除子进程与着色器冷启动开销），并重构 Rust WASM 内核启用 SIMD128 与内置深度缓冲渲染。

### AX · Agent 体验（Agent as Developer / Agent as User）

- **Agent as User**：新增 `check-garment --bench` 实机压测命令，批量扫参前可先探测当前机器各加速后端吞吐。
- **Agent as Developer**：在同一条 `--bench` 基准下即可对比 Metal、Native、WASM 与光栅化改动耗时，及时拦住性能退化。

### 提交清单

- [`37b45d7`](https://github.com/liush2yuxjtu/check-garment/commit/37b45d7cc658ddb23b30688579d1b8436d4a1fdd) perf(v0.4.0): 100x+ speedup via zero-alloc persistent Metal GPU batch, native C11 Z-buffer, Rust SIMD128 WASM Z-buffer, and --bench

## df895c8（2026-12-29 · v0.3.0：双精度模式与本地 5mm 弹力褶皱物理）

基线范围：[提交对比 `9e83fca...df895c8`](https://github.com/liush2yuxjtu/check-garment/compare/9e83fca908...df895c846b)。

### UX · 用户体验

- 三端同步上线「快速」与「5mm」双精度切换：快速档秒级筛廓形并在橡筋抽褶处诚实拦截，一键切到 5 mm 档即可在本地跑出真实橡筋缩褶与四档弹力垂坠。
- 离线单文件网页优先启用 WebGPU 物理加速、否则自动回退内嵌轻量求解引擎，继续保持零外链双击即开。

### DX · 开发者体验

- 新增零依赖 Rust WASM 与 Apple Metal 5 mm XPBD 源码（`native/rust_wasm/`、`native/metal_gpu/`）及统一调度模块 `physics_5mm.py`，离线烘焙器同步支持高精度启动。

### AX · Agent 体验（Agent as Developer / Agent as User）

- **Agent as User**：通过 `--mode quick|gpu-5mm` 与 `--backend` 遇到橡筋拦截即可原地升档本地验证，JSON 回执补齐粒子距、后端与最大应变指标。
- **Agent as Developer**：扩展双模式与着色器自检用例，确保快速几何与 5 mm 物理两条链路持续对齐。

### 提交清单

- [`df895c8`](https://github.com/liush2yuxjtu/check-garment/commit/df895c846bdd4345057b9c4509703163d6c1533e) feat(v0.3.0): add dual-mode CPU Quick + WebGPU WGSL / Rust WASM / Apple Metal <=5mm XPBD physics across CLI, Skill, and Baked HTML

## 9e83fca（2026-12-29 · v0.2.0：首版发布，19 类服装结构 2D/3D 快验与离线展台）

基线范围：[初始基线 `9e83fca`](https://github.com/liush2yuxjtu/check-garment/commit/9e83fca908322e1b1800f867c8eeb2ab7d6672c0)。

### UX · 用户体验

- 无需安装商业 3D 软件即可秒级生成 2D 纸样 + 3D 廓形对照图，覆盖 5 类高频局部结构、《世界经典服装设计与纸样》14 类特种结构与四档工厂弹力分级。
- 按 2D 弧长守恒生成 3D 廓形，自动标红剔除自交失真方案并在橡筋抽褶处诚实拦截，同时提供零外链离线交互网页及 Atelier Lite Viewer 一键注入。

### DX · 开发者体验

- 交付零第三方依赖的 Python 3.9+ `check-garment` CLI 与模块骨架，配齐单元测试与 `verify_skill.py` 自检套件。

### AX · Agent 体验（Agent as Developer / Agent as User）

- **Agent as User**：发布独立 Agent Skill（`skill/lite-3d-pattern-checker/`）与结构化 `--json` 输出，支持中英文及教材别名解析，在调用重型 3D 软件前秒级筛掉劣质参数。
- **Agent as Developer**：通过 `verify_skill.py` 无依赖自动检查界面语法、零开发者术语、全结构计算与离线烘焙产物。

### 提交清单

- [`9e83fca`](https://github.com/liush2yuxjtu/check-garment/commit/9e83fca908322e1b1800f867c8eeb2ab7d6672c0) feat: initial release of check-garment CLI, standalone skill, and offline baked HTML playground

## 验收

- 本文件覆盖 2026-12-29 至 2026-12-30 全部 2 个有提交的工作日（共 7 条去重非合并提交），按提交哈希倒序索引。
- 每条提交的入分支时间与改动范围均已对照 GitHub Activity API `refs/heads/main` 与本地真实 `git diff` 核验。
- 本机 `--bench` 性能基准、Playwright 浏览器回归与 `gitlab/main` 同步状态未在本轮日志发布中复测（未验证）。
