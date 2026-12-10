# 夜间接力进度 · 2026-12-09 → 12-10

> 这是给夜间自动化任务读取的「交接本」。每轮开始先读本文件，结束把结果追加到文末「轮次记录」。

## 坐标与硬约束

- 仓库：`D:/AI/Claw/quanshitong`；远端 `2389225682/quanshitong`；分支 `main`
- 线上：`https://2389225682.github.io/quanshitong/`
- 凭据在 Windows 凭据管理器，push 用 `GIT_TERMINAL_PROMPT=0 GCM_INTERACTIVE=Never git push origin main`，无需 token
- **推送后 Pages 构建需 40~60 秒**。验收判据必须是「新版独有内容标记出现 + `git show HEAD:path` 与线上逐字节一致」，**只看 HTTP 200 会读到旧构建**
- `core.autocrlf=true`：本地 CRLF、仓库 LF，比对线上一律用 `git show HEAD:path`，不要用本地文件字节数
- 无 `.nojekyll`，Jekyll 会忽略 `_` 前缀目录/文件
- **绝对禁止**：编造史实、新造未经核验的正文、改动 finance/guns/xixi 的内容、无意义改动刷 commit

## 今夜已完成（主会话）

| 批次 | commit | 内容 | 验收 |
|---|---|---|---|
| A | `465c702` | 修 52 项历史硬错误：44 个财经日报目录漏 `#` + 8 个 guns.html 中文锚点失配 | 独立 HTMLParser 复算 456 锚点 0 失配；线上 9/9 逐字节 IDENTICAL |
| B | `7c1fb5f` | 落地「单卷 ≥40 条自动拆独立子页」规则；修 roadmap 里「安史之乱已交付」的虚假陈述；体检工具首页豁免 breadcrumb | 临时目录触发测试（42 条 × 2 卷）463 条链接 0 不可达；strict FAIL 0 |
| C | `7fc4856` | 13 个时期门户补「本朝速查」（站内原文摘录，零编造，全部 ≥25KB）；修清门户结构（成吉思汗引文错置、重复卡片、footer 未闭合）、11 项风格错误 | 摘录 284/284 逐字命中站内原文；strict FAIL 0；历史风格项 90→79 |

规模变化：全库 6.40 MB → 6.58 MB；历史硬错误 52 → 0。

## 可用工具（只调用这些，不要临场重写逻辑）

- `python ops/kb_check.py` — 全量体检（默认报告模式，不阻断）
- `python ops/kb_check.py --strict 文件...` — 发布卡口
- `python ops/gen_glossary.py` — 术语词典生成器（幂等，阈值 40 自动拆页）
- `python ops/gen_index_boost.py` — 时期门户速查生成器（幂等，默认只处理 <25KB 页）
- `python ops/fix_breadcrumb.py --limit N` — 批量补面包屑（幂等，只改结构安全的 14 时期目录页）
- `python ops/gen_period.py` — 时期 12 页骨架生成器
- `python ops/ui_scope.py` / `python ops/ui_scope.py --all` — 统一交互层作用域切换（pilot / all，幂等）
- `node ops/test_ui_logic.js` — 交互层纯逻辑单测；`node --check common.js kb-config.js kb-ui.js` — JS 语法检查
- `python ops/ui_matrix_probe.py` — 批量无头浏览器模拟探针（用于铺开前结构特殊页验证）

## 待办（不要夜里硬做）

- `xianqin/` 11 个主题页仍最薄（6–11KB），补它们需要先秦史料核验，**不能夜里赶工编内容**
- 深度专题第 02 期「安史之乱」仍是草稿，未上线；`atlas/` 三处悬空链接已指向 `deep-topics.html`
- 剩余 72 个历史风格项（01:30 接力1 由 79 降到 72），多数是标签不闭合，需要人工判断，不能自动平衡
- 可考虑新增「全站 169 页索引页」（程序化提取，零编造）
- 财经日报自 2026-05-24 停更、周报 W40~W50 缺失（需要新数据，不在全史通范围）
- 每周一 08:30 自动化周报任务重装后丢失，待重建

## 轮次记录

（每轮追加：时间、做了什么、验收结论、遗留）

- 2026-12-10 00:05 主会话：批次 A / B / C 全部完成并推送；线上回读 19/19 页与 HEAD 逐字节 IDENTICAL，新旧标记全对（A 批次此前已 9/9 PASS）。全量体检 FAIL 0 / 历史硬错误 0 / 风格项 79。工作区已清空（本文件与工具一并提交）。
- 夜间接力自动化：01:30（补面包屑）、04:00（全站巡检 + 幂等复跑）、06:40（晨间报告），均在 07:00 前；三轮只允许调用本文件列出的工具，禁止临场写史实。
- 2026-12-10 01:30 夜间接力1（补面包屑）：`fix_breadcrumb.py --limit 10` 可安全补的候选仅 7 页，全部补完（未为凑数制造改动）——`qin/index.html`、`yuan/diary.html`、`qing/` 下 `events/foreign/life/military/price.html`；每页 +1 行、+195~241 B，正文零改动。`kb_check.py --strict` 本轮 FAIL 0 / 退出码 0，历史风格项 79→72。独立复算用 HTMLParser（不复用工具正则）：7 页 div 全平衡（open=close、深度 0、无提前闭合），210 条 href 实查 204 / 坏链 0 / 跨页 `#` 锚点失配 0，面包屑各 1 条且含完整 `</div>`、层级文本正确，且「新文件减面包屑 == `git show HEAD:path`」逐字节相等，A/B/C/D 全 PASS。commit `cff8ff6`（7 files changed, 7 insertions）已 push。等 55s 后线上回读 **7/7 PASS**：HTTP 200 + 新版独有标记 `class="breadcrumb"` 出现 + 与 `git show HEAD:path` 逐字节 IDENTICAL（27211/35343/28068/30889/34475/34428/38411 B），首次尝试即命中新构建。遗留：① 其余缺 breadcrumb 的页均因 div 不平衡 / container 不唯一被工具按设计跳过，需人工判断（风格项 72）；② 本条记录在 push 后追加，未随 `cff8ff6` 推送，线上交接本仍为旧版、本地工作区留 1 处未提交改动，留待 04:00 轮或人工提交；③ `xianqin/` 11 个薄页、安史之乱草稿、`atlas` 三处悬空链接按硬约束未触碰；④ 独立验证脚本置于仓库外 automation 工作区，未入库。**本轮无失败步骤。**
- 2026-12-10 04:00 夜间接力2（全站巡检 + 幂等复跑，重点「确认没有回退」）：**结论先行：无回退、无新增 FAIL、无意外漂移，全项 PASS；本轮不制造任何 commit。** ① `kb_check.py`（默认模式）本轮 FAIL 0 / 历史硬错误 0 / 历史风格项 72 个文件，退出码 0；对照主会话基线（0/0/79）与第 1 轮（0/0/72），风格项停在 72 未反弹、硬错误仍 0、FAIL 仍 0 → 无回退（若回退应见风格项回到 79 或硬错误 >0）。全库 224 HTML / 6.58 MB，元数据一致性 PASS（14 时期 / 169 页）。② 幂等复跑：`gen_glossary.py` → `OK glossary.html 55637 B / 15 卷 / 72 条 / 已拆 0 卷`，`gen_index_boost.py` → 「处理 0 个时期门户（目标 25600 B）」，均退出码 0、无写文件动作；`git status --short` 仅 ` M ops/NIGHT-SHIFT.md` 一处，无意外漂移。③ 线上三代表页 HTTP 200 且与 `git show HEAD:path` 逐字节 IDENTICAL：`atlas/glossary.html` 55637 B、`qing/index.html` 26489 B、`guns.html` 33563 B；比对基准一律用 git show（不用本地文件字节数，规避 `core.autocrlf=true`）。④ 独立交叉验证（刻意换机制：Python `urllib` 取线上 + `git cat-file -p` 取 blob + `hashlib` 算 sha256 + zip 定位首个字节差异，不复用主流程的 curl/cmp/sha256sum/git show）4/4 PASS，三页各自 A/B/C 批次引入的新版独有标记均命中（「单卷达 40 条自动拆页」/ `PERIOD-BOOST:START` / `href="#_2"`）；额外「构建新鲜度探针」`qin/index.html`（`cff8ff6` 才引入 `class="breadcrumb"`）逐字节一致、27211 B，与第 1 轮线上记录吻合 → 线上确为 `cff8ff6` 之后的新构建，排除「只看 200 读到旧构建」。⑤ 关于那 1 处 ` M ops/NIGHT-SHIFT.md`：已查明是第 1 轮自行预告的遗留（01:30 记录在 push 后追加、未随 `cff8ff6` 推送），**非意外漂移**；按硬约束未提交、未 push，本轮记录同样仅追加在本地，线上交接本仍为旧版，留待 06:40 晨间轮或人工一并提交。⑥ 硬约束遵守：未写任何新史实、未新建正文页、未改 finance/guns/xixi 内容、未刷无意义 commit；`xianqin/` 11 薄页、安史之乱草稿、atlas 三处悬空链接、剩余 72 项风格项按待办未触碰。⑦ 如实说明：第 1 轮记录为「本轮无失败步骤」，无需掩盖或补记失败；本轮同样无失败步骤。遗留：本地交接本含第 1+2 轮记录待提交（线上落后），验证脚本置于仓库外 automation 工作区未入库。
- 2026-12-10 06:40 夜间接力3（晨间报告）：**结论先行：今夜 5 个 commit 全部上线验收通过，无回退、无失败步骤；本轮只提交晨报 1 个文件。** ① 读本交接本全部轮次记录 + 00:06 晨报初稿，重写为 `ops/MORNING-REPORT-2026-12-10.md` 定稿（含一句话结论 / 5 批次明细 / 线上最终状态 / 8 项遗留 / 新增·维持·砍掉建议）。② `git log --oneline -12` + 逐 commit `git show --stat --oneline` 统计今夜 5 个 commit（`465c702`/`7c1fb5f`/`7fc4856`/`a23988f`/`cff8ff6`），并查时间线把 21:01–23:12 的 `4218677`/`1303b7e`/`4bdd3c4`/`6c675a4` 划为今夜前搭建期、不计入夜间批次。③ `kb_check.py` 本轮 FAIL 0 / 历史硬错误 0 / 历史风格项 72 / 退出码 0，与 04:00 基线一致 → 无回退。④ 线上主验收（`curl` + `git show HEAD:path` + `cmp`）4/4 IDENTICAL：`atlas/glossary.html` 55637 B、`qing/index.html` 26489 B、`guns.html` 33563 B，另加 `qin/index.html` 27211 B 作构建新鲜度探针（其 `class="breadcrumb"` 为 `cff8ff6` 才引入，命中且逐字节一致 → 排除旧构建）；新版独有标记全命中。⑤ 独立交叉验证（Python `urllib` + `git cat-file -p` + `hashlib` + 首字节差异定位，不复用 curl/cmp/sha256sum/git show）4/4 `IDENTICAL=True` / `firstdiff=None`，双机制结论一致。⑥ 复核全部遗留待办属实：`xianqin` 11 薄页实测 6295–9043 B、安史之乱仍为草稿、财经 daily 最新 05-24 / weekly 最新 W39、atlas 旧基线数字 157 页 / 83.4 万字 / 13 时期仍在；新发现 `atlas/tax-line.html:188` 链接文案与落点不符；修正初稿「风格项 91 → 79」笔误为 90 → 79 → 72。⑦ 如实说明：页面层面无异常；唯一非页面异常仍是线上交接本落后（本文件含第 1/2/3 轮记录未提交）——按第 5 步指定的 `git add` 范围只提交晨报，未擅自扩大提交、未提交本文件，留待人工或下轮一并推送。⑧ 硬约束遵守：未编造史实、未新建正文页、未改 finance/guns/xixi 内容、未刷无意义 commit、未新建自动化；无失败步骤需掩盖。

## 白班追加：UI 交互优化（2026-12-10 起床后）

- 用户指出：旧架构 / UI 交互未必最优，尤其在「极大扩充全史通」目标下要扩充、调整、优化。经确认，本轮优先「UI 交互优化」，节奏「先样板后铺开」；全站检索 / 索引 / 共享骨架等地基放下一轮。
- 诊断：224 HTML / 6.58 MB / 约 112.8 万字；176 页含 `<nav>` 但 108 种导航版本；172 页面包屑硬编码；1846 个 `h2` 仅 379 个带 id；`common.css` 无 `position:fixed` 底部工具栏；两套交互体系 `common.js` / `kb-article.js` 并存，增强层必须避开阅读型页。
- 架构决策：**不重写 175 页 HTML**，在已被真实引用的 `common.js` 末尾加渐进增强引导器，运行时加载 `kb-config.js` / `kb-ui.js` / `kb-ui.css`。这样改一次全局交互只动共享入口，扩到 1.5 万页仍可维护；JS 或 CSS 挂掉时正文照常可读。
- U1 样板 `cd54735`：`KB_UI_SCOPE='pilot'`，新增长页自动目录、同主题跨时期 / 同时期跨主题前后页、移动端底部单手工具栏、统一返回路径与面包屑补全；Node 语法 3/3、纯逻辑单测 47/47、真实浏览器 6/6、线上 7/7 逐字节一致。顺手把本文件（含夜间 1/2/3 轮记录）补推上线，修复 06:40 晨报记录的「线上交接本落后」异常。
- U2 铺开 `e18392d`：只把作用域从 `pilot` 切成 `all`，精确口径下 175 页资源路径全可达、HTML 仍零改动；本地批量模拟 29/29、线上文件 7/7 逐字节一致、线上真实浏览器 8/8 页挂载 / 零污染正确。
- 修正的观感问题：目录点条目不收起、门户页自指链接、时期页导航块 1094px 全宽失控、门户无 `.container` 时导航块落到版权后；排除的测量假象：无头 Edge `--window-size=393,852` 实际 CSS 视口 492×710、finance 页 dump 长度低于 8000 被误判。
- 收尾：本地 8899 静态服务已关闭、端口释放、临时 `_kbui_*.html` 探针页清理；工作区干净；最终体检 FAIL 0 / 历史硬错误 0 / 历史风格项 72。
- 下一轮地基待办（本轮按排序未做）：`site-config.js` 全站口径单一真源、`search.html` 全站检索、`atlas/full-index.html` 全站索引、`ops/layout.py` 构建期共享骨架；`xianqin/` 11 薄页、安史之乱草稿、72 项历史风格项与 atlas 旧基线数字仍按原遗留待办处理。
- 本段为白班记录，不冒充夜间接力轮次；本次文档留痕只改 Markdown，不触碰站点代码，提交 hash 以最终 `git log -1` 为准。

## 白班追加 2：朝代导航小屏可滚动修复（U4 `5685b23`）

- 用户报「右上角朝代导航不能上下滑动，屏幕也没办法显示出所有朝代」。**结论先行**：只改共享层 3 个文件，41 个 HTML 零逐页改写；线上 4/4 逐字节一致、线上真实浏览器 4/4 页运行时补全与交互层挂载生效。
- 诊断（量化）：393×852 下 `.dynasty-dropdown` 高 678px、`bottom=948`、最后「民国」`bottom=939 > 852`、`overflow-y:visible`；`common.css` 原浮层无 `max-height` / `overflow-y:auto`；移动端菜单继承桌面 `flex-wrap: wrap` 导致 `.dynasty-switcher` 与首项同为 `top=130`（折列，下拉 DOM 存在却整块不绘制）；41 页含切换器，仅门户静态含「先秦」，其余 40 页缺；`song/index.html` 有内联 hover 覆盖共享规则。
- 改动（3 files / +128 −7）：`common.css` 加 `72dvh` 上限 / 滚动 / 触屏惯性 / 滚动条 / `box-sizing`、移动端 `flex-wrap:nowrap` 与 dock 避让、下拉改流内 `position:relative` + `isolation:isolate` 并禁毛玻璃；`common.js` 加 `setDynastyExpanded()`（ARIA 同步）、`sharedResourcePrefix()`（从 script src 推导前缀）、`ensurePreqinDynastyLinks()`（幂等补 40 页「先秦（源头）」）；`song/index.html` 用 `git show HEAD:` 取回原始 CRLF 字节后删 3 行内联 hover，零行尾污染。
- 验收：Node 语法 3/3、纯逻辑单测 47/47、`git diff --check` OK、strict 与全量体检均 FAIL 0 / 历史硬错误 0 / 历史风格项 72；静态复算 41 页前置条件错误 0；真实浏览器 DOM 探针 9/9 PASS（5 移动 393×852 + 3 桌面短屏 1100×620 + 1 桌面正常 1100×852，最后「民国」在 dock 上方）；截图复核通过。线上 U4 后 4 资源 HTTP 200、新标记命中、旧标记消失，4/4 与 `git show HEAD:path` 逐字节 IDENTICAL；线上真实浏览器 4/4（`data-kbui-preqin="done"` / 「先秦（源头）」/ `kb-ui.css` / dock-toc 全命中）。
- 踩坑（判据级）：视觉探针发现下拉 DOM 存在但截图空白，根因不是 `display:none`，而是 `column` 方向继承 `flex-wrap:wrap` 折到第二列；移动端滚到底最后一项被底部 dock 压住，靠 `padding-bottom` 而非改 dock 层级解决。再次印证「无头窗口尺寸 ≠ CSS 视口」，需 iframe / JS 探针量真值；也再次印证「只看 HTTP 200 会读到旧构建」，必须看新版独有标记 + 旧标记消失。
- 硬约束遵守：未编造史实、未新建正文页、未改 finance/guns/xixi 内容、未刷无意义 commit。临时 8898 服务与仓库外 `_dynasty_nav_*.html` 探针已清理，端口释放（`Port8898Listening=False`，进程 0），工作区干净。
- 本段为白班记录，不冒充夜间接力轮次；只改 Markdown 不触碰站点代码，提交 hash 以最终 `git log -1` 为准。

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
