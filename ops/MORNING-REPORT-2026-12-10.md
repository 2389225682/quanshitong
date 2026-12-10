# 全史通 · 晨间报告 2026-12-10（06:40 定稿）

> 00:05 主会话生成初稿；01:30 / 04:00 / 06:40 夜间接力三轮补入结果。本版为 06:40 时点的夜间工作最终版，覆盖初稿；后续 UI 优化见文末「起床后追加」。
> 本版数据来源：`git log` / `git show --stat`、`python ops/kb_check.py`、线上 HTTP 回读（两套独立机制交叉验证）。核验时间 2026-12-10 06:40，仓库 `D:/AI/Claw/quanshitong`，分支 `main`。
> 起床后追加：用户要求重新审视全史通架构 / UI 交互并优先做优化；本文第 8 行提到的「线上 `ops/NIGHT-SHIFT.md` 落后」是 06:40 时点事实，已在起床后 U1 批次 `cd54735` 随交接本补推修复。

## 一句话结论

今夜 5 个 commit 全部上线并验收通过：**历史硬错误 52 → 0**、历史风格项 **90 → 79 → 72**、全库 6.40 MB → 6.58 MB；三轮夜间接力无回退、无新增 FAIL、无失败步骤；线上 3 个代表页 + 1 个构建新鲜度探针 **4/4 与 `git show HEAD:path` 逐字节一致**。**唯一要如实告知的异常：线上 `ops/NIGHT-SHIFT.md` 仍落后于本地**（含第 1/2/3 轮记录未提交），本轮按指令只提交了本报告，未擅自扩大提交范围。

## 今夜批次明细（全部 commits）

时间边界：21:01–23:12 的 `4218677` / `1303b7e` / `4bdd3c4` / `6c675a4` 属今夜开始前的搭建期，不计入夜间接力批次；今夜从 23:32 的 A 批次起，共 **5 个 commit**。

| 批次 | commit / 时间 | 改动文件（`git show --stat`） | 改了什么 | 验收结论 |
|---|---|---|---|---|
| A | `465c702` 23:32:35 | 9 files，52+/52-：8 个 `finance/daily/2026-04-13`~`05-24.html` + `guns.html` | 修 52 项历史坏链：44 个财经日报目录漏 `#` 前缀 + 8 个 `guns.html` 中文锚点失配 | PASS：独立 HTMLParser 复算全库 456 个页内锚点 0 失配；线上 9/9 逐字节 IDENTICAL |
| B | `7c1fb5f` 23:46:25 | 7 files，286+/56-：`atlas/deep-topics.html`、`atlas/glossary.html`、`atlas/index.html`、`atlas/roadmap.html`、`ops/gen_glossary.py`、`ops/kb_check.py`、`quanshitong.html` | 落地「单卷 ≥40 条自动拆独立子页」阈值规则；修 roadmap 里「安史之乱已交付」的虚假陈述；体检工具补首页面包屑豁免 | PASS：临时目录触发测试（42 条 × 2 卷）463 条链接 0 不可达；`--strict` FAIL 0 |
| C | `7fc4856` 00:00:33 | 15 files，1725+/31-：13 个时期门户 `*/index.html` + `qing/tax.html` + `ops/gen_index_boost.py` | 13 个时期门户补「本朝速查」（站内原文摘录、零编造、全部 ≥25KB）；修清门户结构（成吉思汗引文错置 / 重复卡片 / footer 未闭合）、11 项风格错误 | PASS：摘录 284/284 逐字命中站内原文；`--strict` FAIL 0；线上累计 19/19 页逐字节 IDENTICAL |
| D 交接 | `a23988f` 00:06:28 | 3 files，199+：`ops/NIGHT-SHIFT.md`、`ops/MORNING-REPORT-2026-12-10.md`、`ops/fix_breadcrumb.py` | 夜间接力交接本、本报告初稿、可复用面包屑工具 | PASS：纯文档/工具，正文页面零改动 |
| E 接力1 | `cff8ff6` 01:35:19 | 7 files，7+/0-：`qin/index.html`、`yuan/diary.html`、`qing/{events,foreign,life,military,price}.html` | 补 7 页面包屑（`fix_breadcrumb.py --limit 10` 的安全候选只有 7 页，未为凑数制造改动） | PASS：HTMLParser 独立复算 div 全平衡、210 条 href 0 坏链、跨页锚点 0 失配、每页面包屑各 1 条且层级正确；`--strict` FAIL 0 / 退出码 0；等 55s 后线上 7/7 逐字节 IDENTICAL；风格项 79 → 72 |

- 接力2（04:00 全站巡检 + 幂等复跑）：**未制造 commit**，`gen_glossary.py` / `gen_index_boost.py` 均无写文件动作，确认无回退、无意外漂移。
- 接力3（06:40 本轮）：生成本定稿并提交，见文末「执行留痕」。
- **数字校正（不掩盖初稿笔误）**：初稿第 17 行写「历史风格项 91 → 79」，与交接本「90 → 79」不符。以交接本 + `kb_check.py` 实测为准，正确轨迹是 **90 → 79（主会话）→ 72（接力1）→ 72（本轮实测）**；初稿的 91 已在本版修正。
- 规模：全库 6.40 MB → 6.58 MB / 224 HTML；元数据一致性 PASS（14 时期 / 169 页）。

## 线上最终状态

比对基准一律用 `git show HEAD:path`（仓库 LF blob），**不用本地工作区文件**——`core.autocrlf=true` 会让本地是 CRLF，直接比字节数会假报差异。为排除 Pages 构建延迟（40~60s）导致的「只看 HTTP 200 读到旧构建」，采用「新版独有标记命中 + 构建新鲜度探针」双重判据。

主验收（`curl` 线上 vs `git show HEAD:path` + `cmp`）：

| 页面 | HTTP | 线上 / HEAD 字节 | cmp | sha256（前 20 位） |
|---|---|---|---|---|
| `atlas/glossary.html` | 200 | 55637 / 55637 B | IDENTICAL | `361e90454eb3c37af602` |
| `qing/index.html` | 200 | 26489 / 26489 B | IDENTICAL | `4e68bd4541bf9c19362e6e10` |
| `guns.html` | 200 | 33563 / 33563 B | IDENTICAL | `856518a959cb5ad53a48b7c1` |
| `qin/index.html`（新鲜度探针） | 200 | 27211 / 27211 B | IDENTICAL | `da13b0975e5369d93ddab02f` |

独立交叉验证（刻意换机制：Python `urllib` + `git cat-file -p` + `hashlib` + 首字节差异定位，不复用 curl/cmp/sha256sum/git show）：4/4 `IDENTICAL=True`、`firstdiff=None`，两套机制结论一致。

新版独有标记全部命中：`atlas/glossary.html` 拆页规则「40」文案、`qing/index.html` 的 `PERIOD-BOOST:START`、`guns.html` 的新锚点 `href="#_2"`；`qin/index.html` 的 `class="breadcrumb"` 是 `cff8ff6` 才引入的标记且逐字节一致 → 线上确为 `cff8ff6` 之后的新构建，排除旧构建。内容级复核：`guns.html` 新锚点在、`qing/index.html` 的「成吉思汗」误置已清除。

全量体检 `python ops/kb_check.py`：退出码 0，**FAIL 0 / 历史硬错误 0 / 历史风格项 72 个文件**，与接力2 基线完全一致 → 无回退。

**异常与如实说明**：① 页面内容层面 **无异常**，4/4 逐字节一致；② 唯一的非页面异常是 **`ops/NIGHT-SHIFT.md` 线上落后**——本地含第 1/2/3 轮记录（`git status` 显示 ` M ops/NIGHT-SHIFT.md`），因接力1 记录在 push 后追加、接力2 按硬约束未提交，一路累积；本轮第 5 步指定的 `git add` 只含本报告，故仍未随本次 push 上线；③ 本轮无失败步骤，无需补记失败。

## 遗留待办（不粉饰，均已实地复核）

1. **`xianqin/` 11 个薄页需史料核验**：实测 `foreign.html` 6295 B ~ `events.html` 9043 B（6–9KB），`xianqin/index.html` 已由 C 批次扩到 25864 B 达标。补这 11 页必须先秦史料核验，夜里未赶工编内容。
2. **安史之乱草稿未上线**：`atlas/deep-topics.html` 标注「草稿（史实已核）」，`atlas/roadmap.html` 写明「暂不发布」；B 批次已修掉「已交付」的抢跑表述。
3. **剩余历史风格项 72 个文件**：初稿写 79，已由接力1 降到 72；多为标签不平衡 / 缺面包屑，工具按设计跳过 div 不平衡或 container 不唯一的页，需人工判断，不能自动平衡。
4. **财经日报 / 周报停更**：`finance/daily/` 最新为 `2026-05-24.html`（含 `2026-05-24-evening.html`）；`finance/weekly/` 最新为 `2026-W39.html`，W40~W50 缺失。需新数据，不属全史通范围。
5. **每周一 08:30 周报自动化待重建**：重装后任务丢失，本轮按硬约束未擅自新建自动化。
6. 补充（初稿已提、复核属实）：`atlas/index.html`（第 89/100 行）、`atlas/roadmap.html`（第 6/39/55/62/95/117 行）仍写 **157 页 / 83.4 万字 / 13 时期**，与门户现行 14 时期 / 169 页口径不一致，待统一校准。
7. 补充（本轮新发现）：`atlas/tax-line.html:188` 的链接文案「安史之乱深度专题」实际指向 `deep-topics.html` 专题索引页，名实不符；`atlas/` 多处悬空链接现均指向该索引页，属临时兜底。
8. 补充：线上交接本落后（见上），以及独立验证脚本置于仓库外 automation 工作区、未入库。

## 建议：该新增 / 该维持 / 该砍掉

**该新增**
- 把 `ops/NIGHT-SHIFT.md` 的轮次记录纳入每轮提交（或改为「先记录、后 push」）。现在的机制下线上交接本永远落后，下一轮读到的还是旧版，交接本就失去意义了——这是今夜真正该修却没修的一处。
- 一个「口径单一来源」文件：把 14 时期 / 169 页 / 6.58 MB / 224 HTML 集中存放，`atlas/index.html`、`roadmap.html`、各门户都引用它，从根上止住数字漂移（待办 6 的治本做法）。
- `atlas/full-index.html` 全站 169 页索引（程序化提取标题与字数，零编造）；以及每天一次自动体检 + 停更告警，避免再次出现「停更 69 天没人发现」。

**该维持**
- 「`git show HEAD:path` 逐字节比对 + 新版独有标记 + 构建新鲜度探针」这套验收判据：今夜两次证明它能挡住「读到旧构建」，别简化成只看 HTTP 200。
- 增量更新（只推改动目录）、生成器数据驱动而非手写 HTML、扩页只用站内原文摘录零编造——C 批次 284/284 逐字命中是这条约束有效的证据。
- 「夜里不碰史料核验类工作」的硬约束：`xianqin` 11 页、安史之乱草稿三轮都没被赶工，守住了。
- 幂等复跑确认「无回退」的做法，以及只用交接本列出的工具、不临场重写逻辑。

**该砍掉**
- 门户里「每日简报」等与实际停更不符的文案；`roadmap.html` 里「本轮已交付 X」这类抢跑表述，一律改成「已上线 / 草稿 / 规划中」三态标注。
- `atlas/index.html` / `roadmap.html` 里的 157 页 / 83.4 万字 / 13 时期旧基线数字，以及 `tax-line.html:188` 名不副实的链接文案。
- **说句不粉饰的**：04:00 接力2 是纯幂等复跑、零 commit，若目的只是「确认没回退」，完全可以并进 06:40 晨间轮一次做完。夜间接力从三轮砍到两轮（01:30 补面包屑 + 06:40 巡检并出报告），少一轮无人值守空转，产出不变。

## 本轮（06:40 接力3）执行留痕

- 读 `ops/NIGHT-SHIFT.md` 全部轮次记录 + 已有的 `ops/MORNING-REPORT-2026-12-10.md`（00:06 初稿，本版重写覆盖）。
- `git log --oneline -12` + 逐 commit `git show --stat --oneline`，另查时间线划定今夜边界。
- `python ops/kb_check.py`：FAIL 0 / 硬错误 0 / 风格项 72 / 退出码 0。
- 线上 HTTP 回读 3 个指定页 + 1 个新鲜度探针，主验收与独立交叉验证双机制均 4/4 PASS。
- 复核全部遗留待办，修正初稿「91 → 79」笔误，新增 2 项复核发现。
- 硬约束遵守：未编造史实、未新建正文页、未改 finance / guns / xixi 内容、未刷无意义 commit、未新建自动化；所有失败与异常均如实写出。

## 起床后追加：UI 交互与架构优化（U1 / U2）

> 用户判断：旧架构 / UI 交互未必是最优解，尤其在「极大扩充全史通」目标下，要扩充、调整、优化。经一次问清后，方向定为 **先优化 UI 交互**，节奏定为 **先样板验证 → 脚本化铺开**；全站检索 / 全站索引 / 共享骨架等「地基」按排序放下一轮。

### 一句话结论

**没有重写 176 页 HTML。** 改为在 `common.js` 末尾挂一个渐进增强引导器，运行时加载 3 个共享资源；先把交互层限制在样板页（U1），线上验收通过后再把作用域切到全站（U2）。最终真实引用 `common.js` 的 **175 页**获得统一交互，HTML 文件仍为零改动；U1 / U2 线上资源均 7/7 与 `git show HEAD:path` 逐字节一致，线上真实浏览器 8/8 页挂载 / 零污染正确。

### 架构诊断（实测，不凭感觉）

| 瓶颈 | 实测 | 100 倍规模下的后果 |
|---|---|---|
| 导航块 | 176 页含 `<nav>`，却有 108 种不同版本 | 改一次导航要动上万个文件 |
| 面包屑 | 172 页硬编码 | 返回路径不一致，改一次同样全站扫 |
| 资源引用 | 174 页手写 `../common.css` + `../common.js` | 路径深度敏感，目录一搬就断链 |
| 页内目录 | 1846 个 `h2` 里仅 379 个带 id（20.5%） | 长页没有稳定目录锚点，运行时必须幂等补 id |
| 移动端 | `common.css` 有 6 个响应式断点，但 `position:fixed` 规则为 0 | 没有底部固定单手工具栏 |
| 检索能力 | 0 个全站索引，只有搜 8 个模块名的框 | 1.5 万页时「找不到」比「没有」更致命 |
| 两套体系 | `common.js`（通用）与 `kb-article.js`（阅读型 47 页）并存，另有 48 页不引用 `common.js` | 增强层必须避开阅读器地盘，避免两个底部栏打架 |

### 新增文件与交互能力

| 文件 | 作用 |
|---|---|
| `kb-config.js` | 最小单一真源：14 时期顺序 + 11 主题顺序 + 名称 / 图标，全部取自站内现有文案，零编造 |
| `kb-ui.js` | 统一交互层：长页自动目录（只给没有 id 的标题补 `kbui-sec-*`）、同一主题跨时期 / 同时期跨主题前后页、移动端底部单手工具栏、统一返回路径、缺面包屑补全 |
| `kb-ui.css` | `.kbui-` 前缀隔离样式，沿用现有 CSS 变量，跟随亮 / 暗主题；含 `max-width` 兜底，避免无 `.container` 页面导航块全宽失控 |
| `common.js` 末尾引导器 | 按当前 script 路径推导资源位置，加载上面三个文件；`KB_UI_SCOPE` 可切 `pilot` / `all`，幂等且 JS 挂掉时正文仍可读 |

移动端底部工具栏 5 个按钮：`◀ 返回`、`☰ 目录`、`🏠 门户`、`🧭 门户/线索`（按页面类型）、`↑ 顶部`；桌面端提供右侧目录浮动按钮与可筛选目录面板。目录面板交互已实测：打开、点条目自动收起、遮罩关闭、关键词筛选、dock 目录按钮联动全部正常。

### 上线批次与验收

| 批次 | commit | 改动 | 验收 |
|---|---|---|---|
| U1 样板 | `cd54735` | 新增 `kb-config.js` / `kb-ui.js` / `kb-ui.css`，改 `common.js` 引导器为 `pilot`；新增 `ops/ui_scope.py`、`ops/test_ui_logic.js`；顺手补推 `ops/NIGHT-SHIFT.md` 线上落后内容 | 174 页 HTML 零改动；Node 语法检查 3/3；纯逻辑单测 47/47；真实 Edge DOM 6/6（4 样板挂载、2 对照零污染）；U1 线上 7/7 逐字节一致 |
| U2 铺开 | `e18392d` | 只把 `KB_UI_SCOPE` 从 `pilot` 切到 `all`；新增 `ops/ui_matrix_probe.py` 批量模拟探针 | 精确口径下 175 页资源路径全部可解析、HTML 仍零改动；批量本地模拟 29/29；线上文件 7/7 逐字节一致；线上真实浏览器 8/8 页挂载 / 零污染正确 |

验收刻意换三套机制：① Node 纯逻辑单测（不碰 DOM）；② 无头 Edge 真实 DOM / 截图 / 布局探针；③ 线上 HTTP 回读与 `git show HEAD:path` 逐字节比对。期间修正了 4 个真实观感问题：目录点击后不自动收起、门户页自指链接、时期页 `footer` 在 `.container` 外导致导航块 1094px 失控、全史通门户无 `.container` 时导航块落到版权信息之后；也排除了两个测量假象：无头 Edge 的 `--window-size=393,852` 实际 CSS 视口是 492×710，以及 `finance/daily/2026-04-13.html` 被 8000 字节阈值误判（改用内容判据后 PASS）。

### 本轮没做（不粉饰）

- **没有**把 176 页旧 HTML 全量重构；这是按你选的「先样板后铺开」刻意避免一次性风险。
- **没有**做 `site-config.js` 全站口径真源、`search.html` 全站检索、`atlas/full-index.html` 全站索引、`ops/layout.py` 共享骨架；这些是排序里的「下一轮地基」。
- **没有**新增或改写任何史实内容；`xianqin/` 11 个薄页、安史之乱草稿、72 个历史风格项、atlas 旧基线数字仍按 06:40 遗留待办处理。
- **没有**改动 `kb-article.js` 阅读型页与 `finance/daily` 等不引用 `common.js` 的页面；线上对照组验证零污染。

### UI 批次的建议：新增 / 维持 / 砍掉

- **新增**：下一轮做全站索引与检索；把 `kb-config.js` 扩展为构建期也可读的站点真源；给增强层加一个常驻 smoke test（每次 Pages 构建后自动跑那 8 个代表页）。
- **维持**：`common.js` 单点引导器、`.kbui-` 前缀隔离、渐进增强、先样板后铺开、HTML 零改动路径、`git show HEAD:path` 逐字节验收。
- **砍掉**：以后不再逐页手写导航 / 面包屑 / 返回按钮；不再靠「把门户灌到 25KB+」当作 UI 优化；不再使用「只看 HTTP 200」或「只看 dump 字节数」这类易误判的验收判据。

### 收尾状态

本地 8899 静态预览服务已关闭、端口释放；仓库外临时探针页 `_kbui_*.html` 已清理；工作区干净。最终体检：本轮 FAIL 0 / 历史硬错误 0 / 历史风格项 72 个文件。本文追加段与 `ops/NIGHT-SHIFT.md` 的白班记录只改 Markdown，不触碰站点代码；其提交 hash 以最终 `git log -1` 为准。

---

## 白班追加 2：右上角朝代导航小屏修复（U4 `5685b23`）

### 一句话结论

用户报「右上角朝代导航不能上下滑动、屏幕也没办法显示出所有朝代」。定位为**共享层 CSS 缺滚动约束 + 移动端 flex 折列 + 40 页缺「先秦」入口**三类问题；只改 `common.css` / `common.js` / `song/index.html` 3 个共享文件，41 个 HTML 零逐页改写。线上 4/4 与 `HEAD` 逐字节一致，线上真实浏览器 4/4 页运行时补全与交互层挂载正常。

### 诊断（量化）

- 393×852 下 `.dynasty-dropdown`：`clientHeight=678`、`scrollHeight=678`、`overflowY=visible`、`top=268`、`bottom=948`，最后「民国」`lastBottom=939 > innerHeight=852` → 内容在屏幕外且无滚动容器
- `common.css` 原 `.dynasty-dropdown` 为 `position:absolute; right:0; min-width:180px`，无 `max-height` / `overflow-y:auto`
- 移动端 `.nav` 固定高度，菜单容器继承桌面 `flex-wrap: wrap`；`.dynasty-switcher` 与第一个菜单项同为 `top=130`（折到第二列），导致下拉 DOM 存在却整块不在流内绘制
- 静态复算 41 个含 `.dynasty-switcher` 的页面：仅 `quanshitong.html` 静态含「先秦（源头）」，其余 40 页缺
- `song/index.html` 有内联 `.dynasty-switcher:hover .dynasty-dropdown { display:block; }`，会覆盖共享规则

### 改动（3 files / +128 −7）

| 文件 | 改动 |
|---|---|
| `common.css` | 桌面浮层 `max-height: min(72dvh,560px)` / `overflow-y:auto` / `overscroll-behavior: contain` / `-webkit-overflow-scrolling: touch` / 滚动条样式 / `box-sizing`；`.dynasty-dropdown a` 改 `min-height:40px`；移动端 `.nav` 高度自适应、`.nav > div.open` 可滚动且 `flex-wrap:nowrap`、`padding-bottom` 避让 dock；移动端下拉改 `position:relative` 流内独立层、`isolation:isolate`、禁用毛玻璃 |
| `common.js` | `setDynastyExpanded()` 同步 `aria-haspopup` / `aria-expanded`；`sharedResourcePrefix()` 从 `common.js` 的 `src` 推导 `''` / `../`；`ensurePreqinDynastyLinks()` 幂等给 40 个旧下拉补「先秦（源头）」；Escape 关闭同步状态 |
| `song/index.html` | 删除 3 行内联 hover 覆盖；用 `git show HEAD:song/index.html` 取回原始 CRLF 字节后再删，零行尾污染 |

### 验收

- Node 语法 3/3、纯逻辑单测 47/47、`git diff --check` OK
- `kb_check.py --strict common.css common.js song/index.html`：本轮 FAIL 0；全量体检 FAIL 0 / 历史硬错误 0 / 历史风格项 72
- 静态复算 41 页：1 页静态含先秦、40 页由运行时补全、前置条件错误 0
- 真实浏览器 DOM 探针 **9/9 PASS**：5 个 393×852 移动页（最后「民国」`lastBottomAfter=773`、`navBottom=846`，在 dock 上方）、3 个 1100×620 桌面短屏、1 个 1100×852 桌面正常页
- 截图复核：移动端未滚动可见「朝代导航 ▼」与前几项，滚到底可见「先秦」到「民国」；桌面短屏右上角下拉在视口内且有滚动空间，「民国」完整露出
- **线上（U4 push 后）**：`common.css` 60898B / `common.js` 14637B / `song/index.html` 34919B / `quanshitong.html` 33821B 全部 HTTP 200；`72dvh`、`ensurePreqinDynastyLinks` 新标记命中、旧内联 hover 消失，4/4 与 `git show HEAD:path` 逐字节 IDENTICAL，未改页零污染
- **线上真实浏览器 4/4**：`quanshitong.html` / `han/index.html` / `qing/index.html` / `song/index.html` 均 `body` 存在、`data-kbui-preqin="done"` 1 处、「先秦（源头）」1 处、`kb-ui.css` 注入、dock/toc 挂载 11 处 → 新 JS 在新构建上确实生效

### 本轮没做（不粉饰）

- 未逐页改 41 个 HTML；40 页「先秦」由运行时幂等补全，避免又一次整页行尾污染
- 未新增任何史实内容；`xianqin/` 11 薄页、安史草稿、72 项历史风格项、atlas 旧基线数字仍按原遗留待办处理
- 未做地基层（全站检索 / 全站索引 / 共享骨架 / 口径单一真源）

### 建议：新增 / 维持 / 砍掉

- **新增**：把「393 宽下拉可滚动 + 最后一项不被 dock 遮挡」加进常驻 smoke test；共享层改动一律配一组「移动端 + 桌面短屏」探针
- **维持**：共享入口单点修复、运行时幂等补全替代逐页改写、`git show HEAD:path` 逐字节验收、改前先取原始 CRLF 字节
- **砍掉**：不再在单页写 `.dynasty-*` 内联覆盖；不再用「只看 HTTP 200」判断构建新鲜度

### 收尾

临时 8898 静态服务已关闭、端口释放（`Port8898Listening=False`，进程 0），仓库外 `_dynasty_nav_*.html` 探针页已清理；工作区干净。本段与交接本「白班追加 2」只改 Markdown，不触碰站点代码，其提交 hash 以最终 `git log -1` 为准。

---

## 白班追加 3：团队化并行批次（4 部门）· 2026-12-10

> 本段只记录**本地已验证的事实**（部门划分、职责边界、唯一发布权、口径基线），**不含任何线上验收结论**；上线结果由队长线上验收后在 `ops/RELEASE-CHECKLIST-2026-12-10.md` 回填。本段为白班团队化批次记录，不冒充夜间接力轮次。

- **组织变更（本地事实）**：2026-12-10 白班起，由单人串行改为 4 部门并行 + 队长统一发布：eng（工程部）、qa（质量部）、content（内容部）、release（发布部），另设 team-lead（队长）。
- **部门职责与品质归属**：eng 主责「效率高」（全站索引 / 全站检索收尾、地基层接入）；qa 主责「产品好」（全站独立复算、体检卡口增强，只判定不改内容）；content 主责「可信赖」（先秦 11 薄页史料核验、以史通今对表复核）；release 主责「善于自我成长」并共担「可信赖」（流程沉淀、章程 / 上线清单 / 文档留痕）。队长对四项总负责并最终守门。
- **唯一发布权**：只有队长可执行 `git add` / `git commit` / `git push` 与线上验收、口径定夺、结论回填；4 部门只交付「改动清单 + 本地自测 + 遗留说明」，不得执行任何 git 写操作，不得预写「已通过 / 已上线」结论，涉及线上结果一律占位「待队长线上验收后填」。
- **文件所有权（不跨界改文件）**：`kb-config.js` 为口径单一真源、全队只读；各部门只写归属自己的文件，既有 Markdown 只允许末尾追加且保持实测行尾，禁止整页重写、禁止行尾污染；完整矩阵见 `ops/TEAM-CHARTER.md` §2。
- **本部门（release）本地产出**：新建 `ops/TEAM-CHARTER.md`（部门 / 所有权 / 发布权 / 七步上线流程 / 7 条判据级踩坑 / 独立复算 / 零编造 / 工具清单 / 成长机制 / 遗留待办 / 复盘记录）与 `ops/RELEASE-CHECKLIST-2026-12-10.md`（待提交文件按部门分组、验收资源、每批新版独有标记、结论栏全部占位），并在晨报与本交接本末尾各追加本段；未改站点代码、未改 `kb-config.js`、未执行任何 git 写操作。
- **口径基线（本地读 `kb-config.js` 核实，version `2026-12-10-2`）**：15 时期 / 11 主题 / **181 页**（`periods × (topics + 1) + specials = 15 × 12 + 1`）/ **6 条脉络** / 1 矩阵外专题（靖康之耻）；对外统一写「15 时期 / 181 页 / 6 条脉络」。本文正文中的 14 时期 / 169 页 / 224 HTML / 6.58 MB 等为旧批次时点值，不覆盖现行配置口径。
- **上线流程与判据（已固化为章程，本地事实）**：本地卡口 → commit → push → 等 Pages 全量重建 → 新版独有标记命中 + 新资源 200 + 旧标记消失 + `git show HEAD:path` 逐字节 IDENTICAL → 线上浏览器抽查 → 文档 / 记忆留痕；只看 HTTP 200 不作数。
- **待办 / 占位**：eng / qa / content 的最终交付文件清单与独有标记待其回报、队长核对后填入上线清单；全部线上结论栏标注「待队长线上验收后填」，本段不写线上结论。

---

## 队长线上验收回填（U8 `35eee23`）

四部门并行批次已由队长统一发布并线上验收：27 个资源与 `git show HEAD:path` **27/27 逐字节 IDENTICAL**；新版独有标记（七类内容 / 15 座孤岛 / 243 页 22 分类 / 重大事件深度专题卷 / 22 个 #vol- 分卷锚点 / XIANQIN-BOOST）全命中，旧标记（五类内容 / 13 座孤岛）全消失；索引页 h2 由 189 降到 24。线上无头浏览器抽查 7 页，交互层、dock、分卷锚点、检索框均正常。

本地卡口：单测 60/60、`kb_check.py` 全量 FAIL 0 / 历史硬错误 0 / 历史风格项 72、`--strict` 27 文件 FAIL 0、独立复算 6037 内链 0 坏链、Node 语法 4/4、`cr-at-eol diff --check` PASS。质量部实测全站 244 HTML / 6.86 MB / 中文正文 1,165,559 字。

U9 追加 13 文件口径校准（内容部 11 页 + 队长修 `ops/gen_period.py:63` 生成器根因与 `xianqin/index.html:118`），全站「其他 13 个时期 / 13 座孤岛 / 14 个时期的同一条」残留 **0**。文档留痕：`ops/RELEASE-CHECKLIST-2026-12-10.md` 34 处占位与 `ops/TEAM-CHARTER.md` §11 6 处占位已回填销项。
