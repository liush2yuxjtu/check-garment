# Changelog

本文件按提交哈希（Commit Hash）倒序记录 `liush2yuxjtu/check-garment` 主分支 `origin/main` 每个功能版本的变更。
所有入主分支时间均按北京时间（`Asia/Shanghai`，`+08:00`）的 GitHub Activity API 记录核对。
每个版本按 **UX（用户体验）**、**DX（开发者体验）** 与 **AX（Agent 体验，同时覆盖 Agent as Developer 与 Agent as User）** 讲清楚真实变化，并附提交对比范围与直链。

## 662bd63（2026-12-30 · 引入 `changelog-ship` 发版日志技能）

基线范围：[提交对比 `490ccc1...662bd63`](https://github.com/liush2yuxjtu/check-garment/compare/490ccc1614...662bd63f5d)。

### DX · 开发者体验

- 维护者更新日志时不再需要手工翻提交记录或担心误伤并行开发中的工作区。仓库原样内置了 `.agents/skills/changelog-ship/SKILL.md`，统一按 GitHub 实际入 `main` 时间和真实代码差异生成日志，并支持隔离工作区安全推送与远端逐字节复核。

### AX · Agent 体验（Agent as Developer / Agent as User）

- **Agent as Developer**：在 `check-garment` 仓内执行发版复盘的 Agent 可直接加载本地 `changelog-ship` 技能，独立完成草稿审计、仅推送 `CHANGELOG.md` 与远端读回验收。

### 提交清单

- [`662bd63`](https://github.com/liush2yuxjtu/check-garment/commit/662bd63f5d49e16a9fb40a41668bd0ac3e2302db) feat(skills): add changelog-ship skill

## 490ccc1（2026-12-30 · v0.6.0：68 款八大品类成衣图库、目标尺寸改版指引与 5mm 局部补丁）

基线范围：[提交对比 `b861695...490ccc1`](https://github.com/liush2yuxjtu/check-garment/compare/b8616951f1...490ccc1614)。

### UX · 用户体验

- 以前工具里只有 19 个局部细节结构，设计师想直观对比整件衣服尺寸放缩后的廓形变化时无从下手。本次在离线 3D 图库中一口气扩展了 68 款分级成衣（保留原有 19 个局部结构），覆盖基础上衣、衬衫罩衫、针织卫衣、外套大衣、半裙、连衣裙、长裤短裤与连体裤八大品类；每款可按厘米微调核心成品尺寸（胸围、腰围、下摆围、脚口围、袖口围、衣长、裙长、内长、袖长），并在同一比例尺下并排对比 4 档样衣。打开离线网页即可按中英文搜款、分页翻阅、滑杆调尺寸、点开 2D 裁片大图，还可以把选中的单款净样导出后再次导入，逐片单独检查。
- 以前并排看图只能目测尺寸差距，也容易把示意廓形误当作完整试穿定稿。现在给出目标成品尺寸后，工具会直接算出与最接近档位相差多少厘米、前后片各该加减多少厘米（例如阔腿裤单腿脚口目标 80 cm、最接近档 78 cm 时，余量 +2 cm 对应前后片下摆各加 1 cm）；遇到紧身裤、骑行短裤、运动连体衣等强依赖弹力的款式却选了无弹或微弹面料时，会自动提醒检查弹力与回弹，并明确标示当前仅为不含缝份的净样参考，完整合体试穿仍需在 CLO 3D 上人台复验。
- 以前对整件成衣开启 5 mm 物理仿真时，容易因为把多片不相连裁片当成整块布或沿用自由悬垂大步长而失稳畸变。现在系统只对每款衣服的焦点部位（如袖子、衣身或裤腿）自动细分为 5 mm 以内的独立局部布料补丁进行稳态求解，既保住整衣廓形，又能看清关键部位的褶皱与垂坠表现。

### DX · 开发者体验

- 维护者以前要分别维护 Python 与离线浏览器两套几何逻辑，且 `skill/lite-3d-pattern-checker/` 内复制了整套源码与前端资源。本次新增 `tools/build_wardrobe.py` 作为单一真源，同时生成 Python 与浏览器共用的成衣版型数据，并新增 `tests/test_wardrobe.py` 验证 68 款 × 4 档的 3D 网格唯一性、2D 轮廓零自交、轮廓反推尺寸精度及 Python 与浏览器双端坐标完全一致。
- 技能目录内的重复源码与静态资产全部改为指向 `src/check_garment` 的相对符号链接，新增 `tools/package_skill.py` 一键解引用打出可离线分发的独立 ZIP；同时修复了 `baker.py` 重复向 Atelier Lite Viewer 烘焙注入时误裁换行的问题，实现真正的字节级幂等注入，并补齐了可选 Playwright 浏览器回归脚本 `tests/browser-wardrobe.cjs`。

### AX · Agent 体验（Agent as Developer / Agent as User）

- **Agent as User**：打版与选款 Agent 现在可以通过 `--garments`、`--group`、`--args sweep`、`--target-cm` 与 `--pattern-out` 完成「列出品类 → 同比例四联扫参 → 计算目标改版量 → 导出净样 JSON → 回导拆片检验」全闭环；未指定目标或目标超出量程时不胡乱推荐最优档，越界参数返回清晰错误码而非异常堆栈，`physics` 字段也诚实汇报局部补丁范围、部位和实际后端。
- **Agent as Developer**：借助 `tools/build_wardrobe.py --check`、`tests/test_wardrobe.py`、8 项 `verify_skill.py` 校验与 `tests/browser-wardrobe.cjs`，Agent 扩充版型或修改求解器后可自动回归双端一致性、零开发者术语泄露与离线渲染链路。

### 提交清单

- [`490ccc1`](https://github.com/liush2yuxjtu/check-garment/commit/490ccc16147c9765a0906d8f879275471408af80) feat(v0.6.0): expand to 68 graded garment blocks across 8 categories, local 5mm solver step fix, and idempotent Lite Viewer bake

## b861695（2026-12-29 · v0.5.0：全格式真实生产纸样直导）

基线范围：[提交对比 `37b45d7...b861695`](https://github.com/liush2yuxjtu/check-garment/compare/37b45d7cc6...b8616951f1)。

### UX · 用户体验

- 以前只能用工具内置的参数化模板看效果，版房实际打出的生产纸样无法直接验证。现在无论是在命令行、独立技能还是离线网页（点击顶栏「导入」或直接把文件拖进页面），都不需要安装 CLO 3D 或 ET CAD，即可直接读取五大类真实纸样：工业标准 `.dxf`、布易 ET CAD `.prj`（同时兼容新旧版本）、CLO 3D `.zprj` / `.zpac`、`.svg` 矢量轮廓以及 `.json` / `.csv` 坐标文件。
- 导入后工具会自动把毫米或英寸换算成厘米，按裁片名称与长宽比识别袖片、衣身、裙片或裤片并匹配默认 3D 变换方式（筒状展开、自然悬垂、局部刀褶或 5 mm 弹力抽褶）。2D 预览区会直接画出导入裁片的真实纸样轮廓，并支持单值检验与 4 档参数并排对比。

### DX · 开发者体验

- 新增零第三方依赖的 Python 导入模块 `src/check_garment/importers.py` 与浏览器端纯离线解析管线，单文件离线 HTML 无需后端服务就能本地解包并解析 `.zprj` 与 `.prj` 二进制纸样；同时在 `geometry.py` 补齐按真实多边形轮廓逐行扫描生成 3D 网格的能力，并在 `tests/test_check_garment.py` 增加了多格式解析与 5 mm 渲染回归测试。

### AX · Agent 体验（Agent as Developer / Agent as User）

- **Agent as User**：服装 Agent 通过 `--input`、`--list-pieces`、`--piece` 与 `--op` 参数即可先列出任意工厂纸样里的全部裁片尺寸与推荐变换，再定向挑出其中一片跑快速或 5 mm 物理扫参并拿到带真实 2D 轮廓与 3D 效果的验收图。
- **Agent as Developer**：合成 DXF / SVG / JSON 单元测试让 Agent 在没有私有版房样件的环境中也能稳定回归纸样导入与单位缩放逻辑。

### 提交清单

- [`b861695`](https://github.com/liush2yuxjtu/check-garment/commit/b8616951f1f0b9c0c3e16f277e33946f27ef10e4) feat(v0.5.0): universal custom pattern import (.dxf, ET .prj, CLO .zprj/.zpac, .svg, .json/.csv) across CLI, Skill, and Offline Baked HTML

## 37b45d7（2026-12-29 · v0.4.0：百倍级 5mm 物理与 3D 渲染提速及本机压测）

基线范围：[提交对比 `df895c8...37b45d7`](https://github.com/liush2yuxjtu/check-garment/compare/df895c846b...37b45d7cc6)。

### UX · 用户体验

- 以前在离线网页切换到 5 mm 高精度模式后，拖拽旋转和实时调参容易因为纯脚本逐面绘制而掉帧；命令行每次运行 5 mm 求解也要反复拉起子进程，成批扫参等待偏久。本次为网页端与命令行全面换上硬件加速与深度缓冲光栅化，旋转和拉滑杆明显更顺滑，命令行单图与批量出图等待时间大幅压缩。

### DX · 开发者体验

- 新增进程内常驻原生加速库 `native/fast_engine/fast_engine.m`（编译后由 Python 直接加载），消除了每次调用拉起外部进程与重复编译 Metal 着色器的冷启动开销，同时提供零分配 Metal GPU 批处理、原生 C11 求解与 C11 深度缓冲光栅化。
- 重构 `native/rust_wasm/src/lib.rs` 启用 SIMD128 加速并将深度缓冲渲染移入 WASM 内核，新增 `--backend native` 选项并优化默认收敛步数，简化了跨平台性能调优链路。

### AX · Agent 体验（Agent as Developer / Agent as User）

- **Agent as User**：新增 `check-garment --bench` 实机基准命令，Agent 在执行大批量参数扫描前可先探测当前机器各加速后端的实际吞吐，合理安排扫参粒度。
- **Agent as Developer**：开发者与优化 Agent 可在同一条 `--bench` 命令下直接量化对比 Metal、Native、WASM 与光栅化改动前后的真实耗时，避免性能退化。

### 提交清单

- [`37b45d7`](https://github.com/liush2yuxjtu/check-garment/commit/37b45d7cc658ddb23b30688579d1b8436d4a1fdd) perf(v0.4.0): 100x+ speedup via zero-alloc persistent Metal GPU batch, native C11 Z-buffer, Rust SIMD128 WASM Z-buffer, and --bench

## df895c8（2026-12-29 · v0.3.0：双精度模式与本地 5mm 弹力褶皱物理）

基线范围：[提交对比 `9e83fca...df895c8`](https://github.com/liush2yuxjtu/check-garment/compare/9e83fca908...df895c846b)。

### UX · 用户体验

- 以前遇到橡筋抽褶袖口等强弹力结构，工具只能停在拦截提示上，版师还得切到重型 3D 软件才能看到褶皱效果。本次在命令行、独立技能与离线网页同步推出「快速」与「5mm」双精度切换：默认「快速」档继续秒级筛选廓形并在橡筋结构处诚实拦截，拦截提示上可直接一键切到「5mm」高精模式，在本地跑出细密的橡筋缩褶、四档弹力垂坠与局部受力表现。
- 离线单文件网页在支持 WebGPU 的浏览器中自动启用 GPU 物理加速，在普通浏览器中自动无缝回退到内嵌轻量求解引擎，依然保持零外链、双击即开；仓库同时新增默认开启 5 mm 模式的离线演示页与对比样图。

### DX · 开发者体验

- 补齐多平台 5 mm XPBD 布料物理后端：新增零依赖 Rust WASM 源码（`native/rust_wasm/src/lib.rs`）、macOS Apple Silicon Metal 计算源码（`native/metal_gpu/metal_xpbd_5mm.m`，无需 Xcode 即可用 `clang` 重编）以及统一后端探测与调度模块 `src/check_garment/physics_5mm.py`。
- 离线烘焙器 `baker.py` 支持默认高精度模式启动与求解引擎内联打包，`verify_skill.py` 与单元测试同步覆盖双精度求解与粒子距核验。

### AX · Agent 体验（Agent as Developer / Agent as User）

- **Agent as User**：命令行新增 `--mode quick|gpu-5mm` 与 `--backend` 选项，JSON 返回结果补充精度档位、实际执行后端、粒子距与最大应变指标。Agent 在快速模式遇到橡筋结构拦截后，可直接原地升档 `--mode gpu-5mm` 完成本地高精度验收；网页端也暴露状态查询与精度切换接口方便自动化驱动。
- **Agent as Developer**：新增双模式与着色器校验用例，保障后续迭代同时兼容快速几何与 5 mm 物理两条路径。

### 提交清单

- [`df895c8`](https://github.com/liush2yuxjtu/check-garment/commit/df895c846bdd4345057b9c4509703163d6c1533e) feat(v0.3.0): add dual-mode CPU Quick + WebGPU WGSL / Rust WASM / Apple Metal <=5mm XPBD physics across CLI, Skill, and Baked HTML

## 9e83fca（2026-12-29 · v0.2.0：首版发布，19 类经典结构 2D/3D 快验与离线展台）

基线范围：[初始基线 `9e83fca`](https://github.com/liush2yuxjtu/check-garment/commit/9e83fca908322e1b1800f867c8eeb2ab7d6672c0)。

### UX · 用户体验

- 以前版师想确认喇叭袖展开比、荷叶领抽褶倍率、刀褶吃势或不同弹力面料的裙摆垂坠长度，每次改动都要打开重型 3D 软件搭人台试穿。首版无需安装任何 3D 商业软件，即可在几秒内生成 2D 纸样 + 3D 廓形对照图，一次覆盖 5 类高频局部结构（喇叭袖、褶皱领条、局部刀褶、裙摆弹力悬垂、橡筋抽褶袖口）以及《世界经典服装设计与纸样》四卷中的 14 类经典特种结构（省道转移、立领、无领、装袖、插肩袖、连帽、摆裙、裤裆、公主线连衣裙、西装驳领、大衣外套、文胸紧身衣、泳衣内衣、晚礼服旗袍）和四档工厂弹力分级。
- 工具严格按 2D 纸样弧长守恒生成 3D 波浪廓形，支持单值检验与 4 档参数并排扫参；对过度展开导致自交变形或刀褶叠压的劣质方案自动标红剔除，遇到需要 5 mm 物理的橡筋抽褶主动拦截不硬算。同时提供零外链离线交互网页（支持 3D 拖拽旋转、2D 裁片小窗与单/四联切换），并支持一键嵌入现有 Atelier Lite Viewer 离线包。

### DX · 开发者体验

- 以零第三方依赖的纯 Python 3.9+ 包架构完成首版交付（`pyproject.toml` 注册 `check-garment` 命令），清晰拆分目录管理、几何生成、纯 Python 光栅化出图、离线烘焙与命令行入口，并配套单元测试与技能自检脚本（覆盖全结构出图、弧长守恒、失真剔除、幂等注入与界面零开发者术语检查）。

### AX · Agent 体验（Agent as Developer / Agent as User）

- **Agent as User**：同步发布独立 Agent Skill（`skill/lite-3d-pattern-checker/`）与结构化 `--json` 输出，支持中英文及教材别名自动解析，直接返回验收图路径、推荐/剔除/升级物理裁决与弧长误差，让打版 Agent 在调用重型 3D 软件前就能秒级筛掉劣质参数。
- **Agent as Developer**：通过内置 `verify_skill.py` 自检套件，Agent 可在零外部依赖环境下自动验证界面语法、文案干净度、全结构计算与离线烘焙产物。

### 提交清单

- [`9e83fca`](https://github.com/liush2yuxjtu/check-garment/commit/9e83fca908322e1b1800f867c8eeb2ab7d6672c0) feat: initial release of check-garment CLI, standalone skill, and offline baked HTML playground

## 验收

- 本文件覆盖 `2026-12-29` 至 `2026-12-30` 全部 6 条去重非合并提交，按提交哈希倒序索引。
- 每条提交的入分支时间与改动范围均已对照 GitHub Activity API `refs/heads/main` 与本地真实 `git diff` 核验。
- 本机 `--bench` 性能基准、Playwright 浏览器回归与 `gitlab/main` 同步状态未在本轮日志发布中复测（未验证）。
