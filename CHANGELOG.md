# Changelog

本文件按 **Commit Hash ID（7 位短哈希）** 作为主索引，倒序记录 `liush2yuxjtu/check-garment` 主分支 `origin/main` 每次入库提交的逐功能详细变更。
所有入主分支时间均按 GitHub Branch Activity API（`refs/heads/main`）记录的北京时间（`Asia/Shanghai`，`+08:00`）核对，不以提交作者时间充当入库证明。
每个索引条目均对照真实 `git diff` 展开 **UX（用户体验）**、**DX（开发者体验）** 与 **AX（Agent 体验，同时覆盖 Agent as Developer 与 Agent as User）**，并附核心模块改动证据与 GitHub 提交直链。

## Commit Hash 索引总表

| Commit Hash（索引） | 版本 / 功能里程碑 | 入 `main` 时间（`+08:00`） | 基线对比 | 改动规模 |
| --- | --- | --- | --- | --- |
| [`662bd63`](#662bd63) · [提交](https://github.com/liush2yuxjtu/check-garment/commit/662bd63f5d49e16a9fb40a41668bd0ac3e2302db) | `skills`：引入 `changelog-ship` 发版日志技能 | `2026-12-30 10:19`（周三） | [`490ccc1...662bd63`](https://github.com/liush2yuxjtu/check-garment/compare/490ccc1614...662bd63f5d) | `1 文件 (+125)` |
| [`490ccc1`](#490ccc1) · [提交](https://github.com/liush2yuxjtu/check-garment/commit/490ccc16147c9765a0906d8f879275471408af80) | `v0.6.0`：68 款 8 大品类分级成衣库、5mm 局部补丁修复与幂等烘焙 | `2026-12-30 10:11`（周三） | [`b861695...490ccc1`](https://github.com/liush2yuxjtu/check-garment/compare/b8616951f1...490ccc1614) | `44 文件 (+3,236 / -10,159)` |
| [`b861695`](#b861695) · [提交](https://github.com/liush2yuxjtu/check-garment/commit/b8616951f1f0b9c0c3e16f277e33946f27ef10e4) | `v0.5.0`：全格式真实生产纸样导入（DXF / ET `.prj` / CLO `.zprj`/`.zpac` / SVG / JSON / CSV） | `2026-12-29 18:03`（周二） | [`37b45d7...b861695`](https://github.com/liush2yuxjtu/check-garment/compare/37b45d7cc6...b8616951f1) | `23 文件 (+4,572 / -55)` |
| [`37b45d7`](#37b45d7) · [提交](https://github.com/liush2yuxjtu/check-garment/commit/37b45d7cc658ddb23b30688579d1b8436d4a1fdd) | `v0.4.0`：进程内常驻 Metal GPU 批处理、C11/Rust SIMD128 Z-buffer 提速与 `--bench` | `2026-12-29 17:46`（周二） | [`df895c8...37b45d7`](https://github.com/liush2yuxjtu/check-garment/compare/df895c846b...37b45d7cc6) | `29 文件 (+2,143 / -491)` |
| [`df895c8`](#df895c8) · [提交](https://github.com/liush2yuxjtu/check-garment/commit/df895c846bdd4345057b9c4509703163d6c1533e) | `v0.3.0`：双精度引擎（CPU Quick + WebGPU WGSL / Rust WASM / Apple Metal `<= 5mm` XPBD） | `2026-12-29 17:36`（周二） | [`9e83fca...df895c8`](https://github.com/liush2yuxjtu/check-garment/compare/9e83fca908...df895c846b) | `39 文件 (+7,541 / -707)` |
| [`9e83fca`](#9e83fca) · [提交](https://github.com/liush2yuxjtu/check-garment/commit/9e83fca908322e1b1800f867c8eeb2ab7d6672c0) | `v0.2.0`：初始发布（19 类局部与经典结构 CLI、独立 Skill 与离线 HTML 展台） | `2026-12-29 17:00`（周二） | 初始基线 [`9e83fca`](https://github.com/liush2yuxjtu/check-garment/commit/9e83fca908322e1b1800f867c8eeb2ab7d6672c0) | `34 文件 (+11,733)` |

---

<a id="662bd63"></a>
## 662bd63（skills · 2026-12-30 10:19 +08:00 · 引入 `changelog-ship` 发版日志技能）

基线范围：[提交对比 `490ccc1...662bd63`](https://github.com/liush2yuxjtu/check-garment/compare/490ccc1614...662bd63f5d)（Activity API `push`：`2026-12-30 10:19:12 +08:00`；改动 `1` 文件，`+125` 行）。

### DX · 开发者体验

- **项目内置标准发版日志规程**：以前 `check-garment` 仓库缺少仓库级变更日志发布技能，维护者每次整理更新日志只能手工翻看提交记录，容易把未合入草稿、作者时间或脏工作区改动混入发布提交。本次从 `t3-home-repo` 逐字原样安装 `.agents/skills/changelog-ship/SKILL.md`（SHA-256 逐字节一致），固定了 GitHub Activity API 入库时间核真、真实 `git diff` 审读、隔离临时 worktree 安全推送以及远端 SHA-256 逐字节读回验收四步流程。

### AX · Agent 体验（Agent as Developer / Agent as User）

- **Agent as Developer**：在 `check-garment` 仓内执行复盘与发版任务的 Agent 现在可直接加载本地 `.agents/skills/changelog-ship/SKILL.md`，无需依赖外部绝对路径，即可执行只读 `draft`、`ship` 仅推 `CHANGELOG.md` 或公开 `web` 去术语过滤三种模式。

### 核心功能模块改动

- `.agents/skills/changelog-ship/SKILL.md`（+125 行）：自 `t3-home-repo/.agents/skills/changelog-ship/SKILL.md` 原样安装。

### 提交清单

- [`662bd63`](https://github.com/liush2yuxjtu/check-garment/commit/662bd63f5d49e16a9fb40a41668bd0ac3e2302db) feat(skills): add changelog-ship skill

---

<a id="490ccc1"></a>
## 490ccc1（v0.6.0 · 2026-12-30 10:11 +08:00 · 68 款 8 大品类分级成衣库、5mm 局部补丁修复与幂等烘焙）

基线范围：[提交对比 `b861695...490ccc1`](https://github.com/liush2yuxjtu/check-garment/compare/b8616951f1...490ccc1614)（Activity API `push`：`2026-12-30 10:11:19 +08:00`；改动 `44` 文件，`+3,236 / -10,159` 行）。

### UX · 用户体验

- **68 款 8 大品类分级成衣库与离线 3D 选款图库**：以前 `check-garment` 只有 19 个局部细节与教材单项结构，设计师想快速对比整件衣服的成衣尺寸变化时无从下手。本次扩展新增 68 款分级成衣样板（保留原 19 个局部结构，全库共 87 个规范结构与 249 条中英文别名），覆盖 `tops`（基础上衣 8 款）、`shirts`（衬衫罩衫 8 款）、`knits`（针织卫衣 8 款）、`outerwear`（外套大衣 8 款）、`skirts`（半裙 8 款）、`dresses`（连衣裙 10 款）、`pants`（长裤短裤 12 款）与 `onepiece`（连体裤 6 款）。每款围绕 1 个独立成衣尺寸（厘米单位，涵盖 `chest`/`hem`/`leg`/`cuff`/`waist`/`length`/`inseam`/`skirt`/`sleeve` 9 类尺寸）提供连续分级及 4 档预设同比例四联对比（`_comparison_span` 共享比例尺）。离线 HTML 默认以分页图库开屏（每页 8 款），支持中英文检索（如 `jeans`、`阔腿裤`）、滑杆微调、点击 2D 裁片小窗展开大图，以及一键导出单款净样 JSON 后直接回导拆看每一片裁片。
- **目标尺寸带符号改版量与诚实合体边界**：以前四联对比缺少相对目标成衣尺寸的定量指引，也容易让看图人把参数化示意轮廓误读成完整试穿结论。本次支持显式传入 `--target-cm` 计算带符号差值 `target_delta_cm` 与按片分配改版量 `adjustment_cm`（如阔腿裤单腿脚口目标 `80 cm`、最接近档 `78 cm` 时，余量 `+2 cm` 对应前后裤片下摆各加 `1 cm`）；紧身品类（`leggings`、`unitard`、`bike-shorts`）在无弹或微弹面料下自动触发 `WARN_EXTREME` / `CHECK STRETCH` 提醒；全部成衣块明确标记 `fit_verified: false`、`seam_allowance: false`，PNG 徽章区分 `DRAFT ONLY`、`SILHOUETTE` 与 `LOCAL 5MM / <part>`，清楚划定“净样廓形参考”与“CLO 3D 缝合人台试身验证”的边界。
- **整衣 `<= 5mm` 局部补丁求解步进修复**：以前直接对整件多片拼接成衣套用自由悬垂的大重力冲量或跨裁片单网格求解，会在三边/四边钉固的小片区上引发数值发散或畸变。本次仅在款式焦点部位（`focus`，如袖子、衣身或裤腿）按最大边长 `<= 4.9 mm` 细分单个连通前片补丁（`<= 64×64`），并在 `physics_5mm.py` 针对侧边钉固小补丁按最短静止边动态限定时间步长 `dt_ms = sqrt(min(rest)/0.49)`、反向校准各后端重力倍率并沿双向网格边重算真实 `max_strain_pct`，同时禁止将弹力抽褶标志 `--has-elastic` 误用于整衣非弹力局部补丁。

### DX · 开发者体验

- **单一真源版型生成器与 Python / 浏览器双端数学等价验证**：新增 `tools/build_wardrobe.py`（430 行）统一生成 Python（`src/check_garment/wardrobe.py`，243 行）与浏览器（`src/check_garment/assets/wardrobe.js`，291 行）共用的 `src/check_garment/assets/wardrobe.json`，支持 `python3 tools/build_wardrobe.py --check` 校验生成产物无漂移。新增 `tests/test_wardrobe.py`（184 行），逐一断言 68 款成衣 4 档分级共 272 组 3D 网格拓扑唯一、2D 净样零自交且从真实多边形几何反推受控尺寸误差 `<= 0.001 cm`、Python 与 Node.js 浏览器引擎 272 组顶点数/坐标（误差 `< 1e-5`）/尺寸完全一致、JSON 导出回导无损，以及真实 5mm 局部补丁钉固边界与应变范围。
- **独立技能源码去重、零符号链接打包与字节级幂等注入修复**：以前 `skill/lite-3d-pattern-checker/` 下复制了整套 Python 源码与 JS/CSS/WASM 资产，每次改版都要同步多份副本。本次将 `skill/lite-3d-pattern-checker/assets` 与 `scripts/check_garment` 改为指向 `src/check_garment` 的相对符号链接（单次净删 `10,159` 行冗余副本），并新增 `tools/package_skill.py`（38 行）解引用打包含 `LICENSE` 的离线分发 ZIP；同步修复 `src/check_garment/baker.py` 中 `inject_into_lite_viewer` 重复注入时 `rstrip("\n")`/`lstrip("\n")` 误裁周边换行的问题，改为 `removesuffix("\n")`/`removeprefix("\n")` 实现真正字节级幂等注入；将 `/dist/`、`/examples/`、`/build/` 写入 `.gitignore`，并补齐可选 Playwright 离线浏览器全量回归脚本 `tests/browser-wardrobe.cjs`（136 行，含 68 款全量 5mm 补丁校验、390px 手机视口与可选 `WEBGPU=1` SwiftShader 路径；本轮未实跑浏览器回归，标为 `未验证`）。

### AX · Agent 体验（Agent as Developer / Agent as User）

- **Agent as User**：CLI 新增 `--garments`、`--group`（支持 8 大品类英文 slug 或中文类名过滤）、`--args sweep`（4 档预设同比例扫参）、`--target-cm`（显式目标尺寸差值与 `best_candidate` 筛选，未传或超量程时返回 `null` 不胡乱推荐）及 `--pattern-out`（导出 `check_garment.block.v1` 净样 JSON，可直接喂给 `--input` 拆片复验）；`--list --json` 补齐 `param_label`、`group_label`、`scope`、`sweep`、`measurement`、`focus`、`garment_count` 与 `groups`；参数越界改为退出码 `2` 的清晰错误信息而不再泄露 Python Traceback；`physics` 遥测新增 `scope: "local_patch"`、`part`、`context_vertex_count`、`time_step_ms` 与 `max_rest_edge_mm`；`skill/lite-3d-pattern-checker/SKILL.md` 与 `scripts/lite_pattern_checker.py` 同步更新为 `0.6.0` 图库优先工作流。
- **Agent as Developer**：`skill/lite-3d-pattern-checker/tests/verify_skill.py` 扩展至 8 项校验（新增 68 款成衣块校验），结合 `tools/build_wardrobe.py --check`、`tests/test_wardrobe.py` 与 `tests/browser-wardrobe.cjs`，Agent 扩充版型目录或调整求解器后可直接跑完构建一致、双端数值对齐、零开发者术语泄露与离线浏览器验收。

### 核心功能模块改动

- 新增：`tools/build_wardrobe.py`、`tools/package_skill.py`、`src/check_garment/wardrobe.py`、`src/check_garment/assets/wardrobe.json`、`src/check_garment/assets/wardrobe.js`、`src/check_garment/assets/check-garment-metal-gpu`、`src/check_garment/assets/libcheck_garment_fast.dylib`、`tests/test_wardrobe.py`、`tests/browser-wardrobe.cjs`。
- 核心修改：`src/check_garment/cli.py`、`src/check_garment/catalog.py`、`src/check_garment/geometry.py`、`src/check_garment/importers.py`、`src/check_garment/physics_5mm.py`、`src/check_garment/renderer.py`、`src/check_garment/baker.py`、`src/check_garment/assets/lite_pattern_checker_ui.js`、`src/check_garment/assets/lite_pattern_checker_ui.css`、`skill/lite-3d-pattern-checker/SKILL.md`、`skill/lite-3d-pattern-checker/scripts/lite_pattern_checker.py`、`skill/lite-3d-pattern-checker/tests/verify_skill.py`、`.gitignore`、`README.md`、`pyproject.toml`（`0.5.0 -> 0.6.0`）。
- 去重改为符号链接：`skill/lite-3d-pattern-checker/assets` 与 `skill/lite-3d-pattern-checker/scripts/check_garment`（移除重复源码与资产副本）。

### 提交清单

- [`490ccc1`](https://github.com/liush2yuxjtu/check-garment/commit/490ccc16147c9765a0906d8f879275471408af80) feat(v0.6.0): expand to 68 graded garment blocks across 8 categories, local 5mm solver step fix, and idempotent Lite Viewer bake

---

<a id="b861695"></a>
## b861695（v0.5.0 · 2026-12-29 18:03 +08:00 · 全格式真实生产纸样导入）

基线范围：[提交对比 `37b45d7...b861695`](https://github.com/liush2yuxjtu/check-garment/compare/37b45d7cc6...b8616951f1)（Activity API `push`：`2026-12-29 18:03:56 +08:00`；改动 `23` 文件，`+4,572 / -55` 行）。

### UX · 用户体验

- **五大生产纸样格式直导（零 CLO 3D / ET CAD 依赖）**：以前只能测试仓库预置的 19 类参数化模板，无法直接验证版房实际打出的生产纸样。本次在 CLI、独立 Skill 与离线 HTML（顶栏 `导入` 按钮及整页拖拽上传）全端打通真实裁片导入，无需安装任何商业 CAD 软件即可解析 5 大类文件：
  - ASTM / AAMA / R12 `.dxf`（支持 `BLOCK`、`POLYLINE`/`VERTEX`、`LWPOLYLINE` 与 `LINE` 线段闭合串联）。
  - 布易 ET CAD `.prj`（兼容经典 GBK 与现代 v2020+ 496 字节交错 UTF-8，自动解交错并串联裁片轮廓）。
  - CLO 3D `.zprj` / `.zpac`（直接读取包内 `.pac` 中的 `mapShape2D` 与 `v2Position` 轮廓）。
  - `.svg`（支持 `<polygon>`、`<polyline>`、`<rect>` 与 `<path>`）及 `.json` / `.csv` 自定义坐标多边形。
- **自动单位归一化、裁片角色推断与真实轮廓 3D 变换**：导入后自动识别单位（mm/cm/inch）归一化到厘米，按裁片名称与长宽比自动推断 `role` 与默认 3D 变换算子（`--op auto|tube|drape|pleat|elastic`）。2D 面板直接绘制导入裁片的真实多边形轮廓而非示意线，支持单值检验与 4 档多值对比图（`render_custom_piece_png` / `render_custom_sweep_png`），可直接对真件裁片运行 `CPU Quick` 与 `<= 5mm` 弹力抽褶/悬垂物理；随仓附带 4 张真实纸样 5mm 渲染示例图（Factory DXF 袖片、ET `.prj` 弹力袖、CLO `.zprj` 前片、`Vesper.zprj` C4 四联扫参）。

### DX · 开发者体验

- **Python 与离线浏览器双端零依赖解析引擎**：Python 端新增 `src/check_garment/importers.py`（701 行），仅用标准库实现多格式二进制/文本解析、`_deinterleave_et_prj` 解交错、`_chain_et_segments` 线段闭合、`_auto_scale_to_cm` 单位归一化、`load_pattern_pieces` 与 `select_piece`（按名称或序号选片）。浏览器端在 `lite_pattern_checker_ui.js` 新增 +470 行纯 JS 离线解析器（基于浏览器原生 `DecompressionStream` 实现 `inflateZipRaw`/`readZipEntriesBrowser`，外加 `parseDxfTextBrowser`、`parseCloZprjBrowser`、`parseEtPrjBrowser` 与 `parseUploadedPatternFile`），单文件 HTML 离线即可本地解包 `.zprj` 与 `.prj`。
- **真实多边形扫描线 3D 网格化与单测覆盖**：`src/check_garment/geometry.py` 新增 `build_custom_piece_mesh`（+195 行），通过 `_scanline_x_bounds` 沿真实裁片轮廓逐行截取局部宽度生成 `tube`/`elastic`/`pleat`/`drape` 3D 网格；`src/check_garment/renderer.py` 新增 2D 轮廓覆写与自定义单图/四联图渲染（+138 行）；`tests/test_check_garment.py` 新增合成 R12 DXF（验证 mm 自动缩放为 cm）、SVG、JSON 解析与 5mm 渲染断言及条件式真实 ET `.prj` / CLO `.zprj` 检出测试。

### AX · Agent 体验（Agent as Developer / Agent as User）

- **Agent as User**：CLI 新增 `--input/-i`、`--list-pieces`、`--piece/-p` 与 `--op` 四个参数及机器可读 JSON 输出（`mode: "custom_single"` / `"custom_sweep"`，返回 `piece_name`、`piece_role`、`width_cm`、`height_cm`、`perimeter_cm`、`area_cm2`、`source_format`、`source_file`）。打版 Agent 先跑 `check-garment --input <file> --list-pieces --json` 拿到整套纸样全部裁片清单，再选定单片定向执行 `<= 5mm` 物理扫参并审图；`skill/lite-3d-pattern-checker/SKILL.md` 同步补充真实纸样导入工作流。
- **Agent as Developer**：新增的纯合成多格式单测无需挂载外部私有样板目录即可回归导入、单位缩放与 5mm 网格粒子距约束。

### 核心功能模块改动

- 新增：`src/check_garment/importers.py`（701 行）、`examples/custom_dxf_sleeve_5mm.png`、`examples/custom_et_prj_sleeve_elastic_5mm.png`、`examples/custom_clo_zprj_front_5mm.png`、`examples/custom_clo_vesper_c4_sweep.png`。
- 核心修改：`src/check_garment/cli.py`、`src/check_garment/geometry.py`、`src/check_garment/renderer.py`、`src/check_garment/assets/lite_pattern_checker_ui.js`、`tests/test_check_garment.py`、`skill/lite-3d-pattern-checker/SKILL.md`、`README.md`、`pyproject.toml`（`0.4.0 -> 0.5.0`）、离线烘焙示例 HTML。

### 提交清单

- [`b861695`](https://github.com/liush2yuxjtu/check-garment/commit/b8616951f1f0b9c0c3e16f277e33946f27ef10e4) feat(v0.5.0): universal custom pattern import (.dxf, ET .prj, CLO .zprj/.zpac, .svg, .json/.csv) across CLI, Skill, and Offline Baked HTML

---

<a id="37b45d7"></a>
## 37b45d7（v0.4.0 · 2026-12-29 17:46 +08:00 · 进程内常驻 Metal GPU 批处理、C11/Rust SIMD128 Z-buffer 提速与 `--bench`）

基线范围：[提交对比 `df895c8...37b45d7`](https://github.com/liush2yuxjtu/check-garment/compare/df895c846b...37b45d7cc6)（Activity API `push`：`2026-12-29 17:46:48 +08:00`；改动 `29` 文件，`+2,143 / -491` 行）。

### UX · 用户体验

- **离线浏览器 5mm 交互与渲染大幅提速**：以前在离线 HTML 的 `5mm` 模式下，浏览器端软开方 WASM 求解和约 5,000 次 JS Canvas 逐三角形绘制容易造成拖动旋转掉帧。本次在 Rust WASM 内开启 `+simd128` 硬件 `f32.sqrt` 与正弦查找表，并直接内置 WASM 内存深度缓冲光栅化器 `render_rgba_zbuf`，由浏览器单次 `ctx.putImageData` 整帧上屏；WebGPU 路径同步切换为持久零分配 GPU 缓冲，显著提升旋转与调参流畅度。
- **CLI 端到端出图耗时压缩**：CLI 端 5mm 求解与 3D 渲染告别每次调用拉起子进程与纯 Python 画家算法，改走进程内常驻 Apple Metal GPU 与原生 C11 Z-buffer，并同步重绘 8 张仓库示例 PNG。作者在当时 `README.md` 中记录的 Apple M5 实测基线为：64 件 5mm XPBD 批处理 `0.418 ms/件`（`2,394 garments/s`）、单件 5mm 求解 `1.38 ms` GPU 内核 / `1.56 ms` 墙钟、11,776 三角形 C11 Z-buffer `0.31 ms`、端到端 2D+3D 5mm PNG `16.91 ms`、浏览器 WASM 求解 `3.60 ms` + Z-buffer 渲染 `0.74 ms`（上述基准数字引自仓库 `README.md`，本轮未在本机重测，标为 `未验证`）。

### DX · 开发者体验

- **新增进程内常驻原生加速库 `native/fast_engine/fast_engine.m`（690 行）**：可单条 `clang` 编译为 `libcheck_garment_fast.dylib` 并由 Python `ctypes` 直接常驻加载，彻底消除 `subprocess` 进程启动和 Metal Shader 重复编译开销。库内维护单次初始化的持久 `MTLDevice`/`MTLCommandQueue`/`MTLComputePipelineState` 与共享内存零分配缓冲池（`gBufA`/`gBufB`/`gBufPrev`/`gBufRU`/`gBufRV`/`gBufPin`/`gBufLut`），同时提供 64 件零分配 Metal GPU 批处理、原生 C11 SIMD 求解器以及原生 C11 Z-buffer 3D 光栅化器。
- **重构 Rust WASM 内核并新增 `native` 后端**：重构 `native/rust_wasm/src/lib.rs`，新增导出 `get_flags_ptr`、`get_rgba_ptr`、`get_max_pixels` 与 `render_rgba_zbuf`，重编 `cloth_xpbd_5mm.wasm`（体积 `7,570 B -> 9,160 B`）；`src/check_garment/physics_5mm.py` 扩展 `--backend` 选项加入 `native`（回退顺序 `metal -> native -> wasm -> cpu`），将默认 XPBD 收敛步数由 `90` 优化调整为 `36` 子步；`src/check_garment/renderer.py` 接入原生 Z-buffer 与快速 PNG 压缩。

### AX · Agent 体验（Agent as Developer / Agent as User）

- **Agent as User & Agent as Developer**：CLI 新增 `--bench` 实时硬件压测入口（调用 `benchmark_batch_metal` 与多后端对比），Agent 与开发者可在目标机器上直接获取 Metal 批处理、C11 Native、Rust WASM 与光栅化实测耗时，据此自动判断批量扫参成本或验证性能回归。

### 核心功能模块改动

- 新增：`native/fast_engine/fast_engine.m`（690 行）。
- 核心修改：`native/rust_wasm/src/lib.rs`、`src/check_garment/assets/cloth_xpbd_5mm.wasm`、`src/check_garment/physics_5mm.py`、`src/check_garment/renderer.py`、`src/check_garment/cli.py`、`src/check_garment/assets/lite_pattern_checker_ui.js`、`tests/test_check_garment.py`、`README.md`、`pyproject.toml`（`0.3.0 -> 0.4.0`）、示例 PNG 与离线烘焙 HTML。

### 提交清单

- [`37b45d7`](https://github.com/liush2yuxjtu/check-garment/commit/37b45d7cc658ddb23b30688579d1b8436d4a1fdd) perf(v0.4.0): 100x+ speedup via zero-alloc persistent Metal GPU batch, native C11 Z-buffer, Rust SIMD128 WASM Z-buffer, and --bench

---

<a id="df895c8"></a>
## df895c8（v0.3.0 · 2026-12-29 17:36 +08:00 · 双精度引擎：CPU Quick + WebGPU / Rust WASM / Apple Metal `<= 5mm` XPBD）

基线范围：[提交对比 `9e83fca...df895c8`](https://github.com/liush2yuxjtu/check-garment/compare/9e83fca908...df895c846b)（Activity API `push`：`2026-12-29 17:36:36 +08:00`；改动 `39` 文件，`+7,541 / -707` 行）。

### UX · 用户体验

- **CLI / Skill / 离线 HTML 三端统一双精度模式（`快速` vs `5mm`）**：以前碰到橡筋抽褶袖口（`elastic-cuff`）只能触发 fail-closed 拦截提示去外部 3D 软件，无法在本地直接查看细密弹力褶皱。本次三端同步上线双精度切换：默认 `快速` 模式（`--mode quick` / 顶栏 `快速`）继续以约 `15 mm` 网格做快速廓形扫参并在 `elastic-cuff` 诚实拦截，拦截卡片提供一键切到 `5mm` 按钮；切换 `5mm` 高精模式（`--mode gpu-5mm` / 顶栏 `5mm`）后直接在本地运行 `<= 5.0 mm` 粒子距（`3,000–6,045` 顶点）XPBD 布料物理，真实模拟橡筋径向收缩微褶、4 档弹力重力垂坠与逐顶点应变。
- **离线单文件浏览器 WebGPU + 内嵌 Rust WASM 双引擎**：离线 HTML 优先启用浏览器原生 WebGPU（`WGSL_XPBD_COMPUTE` 计算管线 + `WGSL_RENDER` 深度缓冲渲染），无 WebGPU 环境自动无缝回退到内嵌 Base64 编码的零依赖 `cloth_xpbd_5mm.wasm`（`7,570` 字节），继续保持零 CDN、严格离线 CSP（仅增 `'wasm-unsafe-eval'`）与 `file://` 双击即开；新增默认 `5mm` 模式烘焙页 `dist/check-garment-5mm-playground.html` 与 3 张 Metal GPU / Rust WASM `<= 5mm` 对比示例图（`elastic-cuff`、`flare-sleeve`）。

### DX · 开发者体验

- **多平台 `<= 5mm` XPBD 物理求解栈**：
  - `native/rust_wasm/src/lib.rs`（337 行）：零第三方依赖 `#![no_std]` Rust 编译目标 `wasm32-unknown-unknown`（预编译为 `src/check_garment/assets/cloth_xpbd_5mm.wasm`），基于 `6,400` 顶点静态线性内存池实现经纬结构约束、2-hop 弯曲刚度、重力伸长、橡筋带径向收缩微褶与平均粒子距/最大应变/收敛遥测。
  - `native/metal_gpu/metal_xpbd_5mm.m`（313 行）：原生 macOS Apple Silicon Metal GPU 计算求解器（无需 Xcode，单条 `clang` 命令可重编）。
  - `src/check_garment/physics_5mm.py`（337 行）：实现自动后端探测（`detect_available_backends`）与统一调度（`simulate_mesh_5mm`，`metal -> wasm -> cpu`），并在 `src/check_garment/geometry.py` 为全部 19 类结构补充 `precision="gpu-5mm"` 高密网格分辨率（如 `elastic-cuff` `92×64`、`pleated-collar` `108×30`、`hem-drape` `96×62`）。
- **离线烘焙与自动化验收升级**：`src/check_garment/baker.py` 新增 `precision` 启动参数与 `_wasm_bootstrap_script` 内联注入；`tests/test_check_garment.py` 与 `skill/lite-3d-pattern-checker/tests/verify_skill.py` 扩展验证 WGSL `@compute` 着色器、WASM 载入、5mm 粒子距与双精度判定一致性。

### AX · Agent 体验（Agent as Developer / Agent as User）

- **Agent as User**：CLI 新增 `--mode/-m quick|gpu-5mm`、`--backend/-b`、`--precision` 参数，`--list --json` 汇报当前机器 `available_5mm_backends`；JSON 契约升级为 `check_garment.v2`，返回 `precision_mode` 与完整 `physics` 遥测对象（`backend`、`particle_distance_mm`、`vertex_count`、`triangle_count`、`substeps`、`max_strain_pct`、`solve_ms`、`wall_ms`、`converged`），Agent 收到 `ESCALATE_5MM_PHYSICS` 后可直接原地升档 `--mode gpu-5mm` 闭环验证；浏览器全局暴露 `window.__LITE_PATTERN_CHECKER__.getEngineInfo()` 与 `setPrecision()` 便于程序化驱动。
- **Agent as Developer**：`verify_skill.py` 升级为 7 项离线校验，覆盖 JS 语法、零开发者术语、WGSL 管线、双模式求值、CLI 5mm 门禁与幂等注入。

### 核心功能模块改动

- 新增：`native/rust_wasm/src/lib.rs`（337 行）、`native/metal_gpu/metal_xpbd_5mm.m`（313 行）、`src/check_garment/physics_5mm.py`（337 行）、`src/check_garment/assets/cloth_xpbd_5mm.wasm`（`7,570` B）、`dist/check-garment-5mm-playground.html`、`examples/elastic-cuff_2.0_gpu5mm.png`、`examples/elastic-cuff_2.0_wasm5mm.png`、`examples/flare-sleeve_2.2_gpu5mm.png`。
- 核心修改：`src/check_garment/cli.py`、`src/check_garment/geometry.py`、`src/check_garment/renderer.py`、`src/check_garment/baker.py`、`src/check_garment/assets/lite_pattern_checker_ui.js`（+830 行 WGSL 计算/渲染与 WASM 桥接）、`src/check_garment/assets/lite_pattern_checker_ui.css`、`tests/test_check_garment.py`、`skill/lite-3d-pattern-checker/SKILL.md`、`skill/lite-3d-pattern-checker/tests/verify_skill.py`、`README.md`、`pyproject.toml`（`0.2.0 -> 0.3.0`）。

### 提交清单

- [`df895c8`](https://github.com/liush2yuxjtu/check-garment/commit/df895c846bdd4345057b9c4509703163d6c1533e) feat(v0.3.0): add dual-mode CPU Quick + WebGPU WGSL / Rust WASM / Apple Metal <=5mm XPBD physics across CLI, Skill, and Baked HTML

---

<a id="9e83fca"></a>
## 9e83fca（v0.2.0 · 2026-12-29 17:00 +08:00 · 初始发布：19 类结构 CLI、独立 Skill 与离线 HTML 展台）

基线范围：[初始基线提交 `9e83fca`](https://github.com/liush2yuxjtu/check-garment/commit/9e83fca908322e1b1800f867c8eeb2ab7d6672c0)（Activity API `branch_creation`：`2026-12-29 17:00:02 +08:00`；初始建仓 `34` 文件，`+11,733` 行）。

### UX · 用户体验

- **19 类局部与经典特种服装结构的无依赖 2D+3D 快验**：面向版师、设计师与服装工程师，无需安装 CLO 3D 或搭建人台即可在秒级预览单个纸样数值变动对应的 3D 廓形变化。首版内置 5 类核心局部快验结构（`flare-sleeve` 喇叭袖展开比、`pleated-collar` 荷叶/褶皱领条、`local-pleat` 局部刀褶吃势、`hem-drape` 4 档弹力裙摆垂坠、`elastic-cuff` 橡筋抽褶袖口）以及覆盖《世界经典服装设计与纸样》4 卷 22 个求解器的 14 类经典特种结构（Vol.1–2：`dart-transfer`、`collar-stand`、`collarless-contour`、`sleeve-setin`、`sleeve-raglan`、`hood-draft`；Vol.3–4：`skirt-flare`、`trouser-crotch`、`dress-princess`、`suit-lapel`、`coat-outerwear`、`bra-corset`、`lingerie-swim`、`evening-qipao`），配合 4 档工厂弹力分级（`non_stretch` 无弹 / `low_stretch` 微弹 / `mid_stretch` 中弹 / `high_stretch` 高弹）。
- **弧长守恒波浪求解、失真自动剔除与诚实物理门禁**：针对波浪袖、褶皱领等展开结构采用单调二分法求解严格守恒 2D 纸样弧长的 3D 波浪振幅（`solve_wave_amplitude`），支持单值 2D+3D 双栏验收图与逗号分隔多值 2×2 四联扫参对比图（如 `--args 1.5,1.8,2.2,3.0`）。对径向波峰自交或相邻刀褶叠压的劣质候选自动输出 `REJECT_DISTORTED` / `WARN_EXTREME`；遇到橡筋抽褶（`elastic-cuff` / `--has-elastic`）时 fail-closed 拦截至 `ESCALATE_5MM_PHYSICS`，避免用粗几何误导版师。
- **零 CDN 离线交互展台与 Atelier Lite Viewer 插件注入**：提供开箱即用的离线单文件交互展台（`dist/check-garment-playground.html`，零外链、严格离线 CSP、零开发者术语中文界面，支持 3D 拖拽旋转、2D 纸样小窗与单/四联切换），并支持通过 `--base-lite-viewer` 将检查器幂等烘焙注入现有 Atelier Lite Viewer 单文件 HTML；附带 6 张代表性结构示例 PNG（`examples/*.png`）。

### DX · 开发者体验

- **纯 Python 3.9+ 零第三方依赖工程骨架**：通过 `pyproject.toml`（`check-garment` `v0.2.0`、`dependencies = []`、MIT 协议）发布 CLI 入口 `check-garment = "check_garment.cli:main"`。核心拆分清晰：`catalog.py`（782 行，19 类结构元数据、教材 `svgKey` 别名表 `ALL_ALIASES`、评估与扫参逻辑）、`geometry.py`（551 行，19 类 3D 网格与 2D 展开线生成器）、`renderer.py`（543 行，纯 Python `CanvasRGB` 光栅化器、内置 5×7 ASCII 位图字体与 PNG 编码器）、`baker.py`（80 行，离线单文件烘焙与幂等注入）、`cli.py`（178 行）及离线前端单文件资产 `lite_pattern_checker_ui.css`（586 行）与 `lite_pattern_checker_ui.js`（1,110 行）。
- **基础回归测试与独立技能验收**：新增 `tests/test_check_garment.py`（108 行，覆盖 19 类结构与别名渲染、弧长守恒与失真剔除、扫参 JSON、离线烘焙与幂等注入、JS 语法与零开发者术语检查）和 `skill/lite-3d-pattern-checker/tests/verify_skill.py`（109 行）。

### AX · Agent 体验（Agent as Developer / Agent as User）

- **Agent as User**：首版同步交付独立 Agent Skill（`skill/lite-3d-pattern-checker/SKILL.md`、`scripts/lite_pattern_checker.py`、`references/geometry-and-routing.md`）与 CLI `--json` 机器可读契约，支持 `kebab-case`、`snake_case` 及教材 `svgKey` 别名自动解析，返回 `image_path`、`verdict`（`RECOMMENDED` / `VALID` / `WARN_EXTREME` / `REJECT_DISTORTED` / `ESCALATE_5MM_PHYSICS`）、`requires_5mm_physics` 与 `arc_length_error_pct`，让服装打版 Agent 在调用重型 3D 仿真前即可秒级筛选参数并按物理红线自动分流。
- **Agent as Developer**：通过 `verify_skill.py` 的 6 项离线自检（JS 语法、零开发者术语、19 类 JS 引擎求值、CLI PNG 与 5mm 门禁、独立烘焙、幂等注入），Agent 可在无外部依赖环境下验证代码与打包完整性。

### 核心功能模块改动

- 新增：`pyproject.toml`（`0.2.0`）、`LICENSE`、`README.md`、`.gitignore`、`src/check_garment/{__init__,catalog,geometry,renderer,baker,cli}.py`、`src/check_garment/assets/lite_pattern_checker_ui.{css,js}`、`skill/lite-3d-pattern-checker/{SKILL.md,references/geometry-and-routing.md,scripts/lite_pattern_checker.py,tests/verify_skill.py}`、`tests/test_check_garment.py`、`dist/check-garment-playground.html`、`examples/{dart-transfer_18,elastic-cuff_2.0,evening-qipao_28,flare-sleeve_2.2,flare-sleeve_sweep,trouser-crotch_5.0}.png`。

### 提交清单

- [`9e83fca`](https://github.com/liush2yuxjtu/check-garment/commit/9e83fca908322e1b1800f867c8eeb2ab7d6672c0) feat: initial release of check-garment CLI, standalone skill, and offline baked HTML playground

---

## 验收与核真说明

- **覆盖范围**：覆盖 `liush2yuxjtu/check-garment` `origin/main` 自建仓以来的全部 6 条非日志提交（`2026-12-29` 至 `2026-12-30`，共 2 个有提交的工作日），以 7 位 Commit Hash ID 倒序作为唯一主索引。
- **事实依据**：所有入主分支时间均来自 GitHub Branch Activity API（`refs/heads/main`）；所有功能点、CLI 参数、模块路径、数据结构与测试条目均逐提交对照本地真实 `git diff` 核实。
- **未验证项**：`37b45d7` 所载 Apple M5 硬件基准数据引自仓库 `README.md` 既有记录，本轮日志发布未重跑 `--bench`（未验证）；`tests/browser-wardrobe.cjs` Playwright 无头浏览器回归与 `gitlab/main` 远端同步状态未在本轮复测或推送（未验证）。
