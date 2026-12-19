---
name: exam-review-html
description: 把一门课的往年试卷/复习资料做成「单文件 HTML 复习讲义」（考频分析 + 逐章知识点精讲 + 公式/表格/SVG 插图 + 每章配套练习：原题与同难度新编题 + 答案折叠 + 页面内高亮/加粗/备注标注 + 自动保存：浏览器 localStorage / 本地保存服务 / 内嵌快照三层持久化，左下角保存状态面板未连接时可双击启动保存文件），并在用户读完后按他留下的标注逐条答疑（默认只在对话里回答、不主动改 HTML，除非用户明确要求修订文件）。当用户说「帮我复习 XX 科目」「根据往年题梳理知识点」「做一份期末复习资料/讲义/知识清单」「把这些资料做成复习网页」「去看我的备注然后回答我的疑问」「继续修订上一份复习材料」「标注丢了 / 自动保存 / 保存状态」时使用。
agent_created: true
---

# 期末复习 HTML 讲义（exam-review-html）

## 这个技能做什么

把「往年卷 + 教材/笔记」变成一份可离线打开的单文件 HTML 讲义：先按考频排章节，每章写「概念 → 原理/公式 → 常见考法 → 易混易错」，每章尾部挂一组「原卷原题 + 同难度新编题（答案折叠）」，并在页面里内置标注系统（高亮 / 加粗 / 备注）。

标注数据走**三层持久化**，避免「换端口 / 换浏览器 / 预览面板刷新」导致标注丢失：

| 层 | 位置 | 作用 |
|---|---|---|
| ① 浏览器本地存储 | `localStorage[KEY]` | 本来源即时读写；但按「协议+主机+端口」隔离，预览面板页面还可能不落盘 |
| ② 本地保存服务 | `标注保存服务/data/annotations.json`（`127.0.0.1:51803`） | 每次变更 250ms 防抖自动写磁盘，带滚动备份；页面左下角显示保存状态 |
| ③ 内嵌标注快照 | `<script type="application/json" id="ml-ann-seed">` | 当前来源没有数据（或比快照旧）时自动恢复；静态快照，改完标注用 `scripts/refresh_seed.py` 刷新 |

用户读完一节就留备注，助手按备注逐条回答——**回答默认只写在对话里，不主动改 HTML**；只有用户明确说「改文件 / 加进去 / 修订」才写回页面。

## 工作模式

| 模式 | 触发 | 做法 |
|---|---|---|
| **A. 从零建** | 用户给出新科目的试卷/资料 | 复制 `assets/review-template.html` → 填内容 → 部署保存服务 → 校验 → 交付 |
| **B. 答疑（默认）** | 用户说「看我的备注然后回答我的疑问」「我读完了第 N 节，有问题」 | 读标注数据（优先保存服务）→ 在对话里逐条回答：位置 / 原因 / 结论 → **不动 HTML** |
| **B′. 修订（需明确授权）** | 用户说「把这些回答补进文件」「按备注修订 HTML」「把这题加进配套练习」 | 备份 → 按铁律局部 patch（优先节末追加）→ 校验 + 标注回归 → 刷新快照 → 汇报 |
| **C. 维护保存/恢复** | 用户说「标注没了」「保存服务没启动」「刷新一下备份」 | 查 `data/annotations.json` 与快照 → 启动服务 / 双击入口 → `refresh_seed.py` → 回归 |

## 资源清单

| 路径 | 用途 |
|---|---|
| `assets/review-template.html` | **成品模板**：含全部 CSS、标注脚本、自动保存（`SAVE_URL` / `saveInfo` / 保存状态面板 / `ml-ann-seed` 快照占位）、示例章节（s0 考频 / s1 完整零件演示 / s2 空壳）。复制改名后把 `{{占位符}}` 换掉 |
| `assets/annot-server/annot_server.py` | 本地标注保存服务（纯 stdlib，固定 `127.0.0.1:51803`，静态托管 HTML 所在目录 + `GET/POST /api/annotations` + `/api/ping`，原子写 + 最近 80 份备份） |
| `assets/annot-server/launcher.applescript` | 「标注保存服务.app」的 AppleScript 源码（处理 `mlannot://start|reveal`，用 `path to me` 定位自身目录，可整体移动） |
| `scripts/setup_annot_service.py` | **一键部署保存服务**：生成 `标注保存服务/`（服务、启动/自启脚本、plist、app），并回填 HTML 里的 `SVC_DIR_DEFAULT` |
| `scripts/refresh_seed.py` | 把最新标注 JSON（默认 `data/annotations.json`）写入 HTML 的 `ml-ann-seed` 快照；`--check` 只比较 |
| `scripts/check_annotation_regression.js` | jsdom 回归：按 `data-bid` 比对旧/新块文本（0 缺失 0 改动）+ 灌入标注 JSON 查 `.ann` / orphan / 报错 |
| `references/content-playbook.md` | 内容怎么写：考点清单表、三层结构、每节四件事、练习双轨制与追加变式卡片、数值验算、勘误写法、收尾三章、迭代闭环、自检清单 |
| `references/html-conventions.md` | 页面怎么写：文件结构、组件 snippet、块锚点模型与 data-bid 稳定性、插图 SVG 规范、自动保存三层机制、保存状态面板与双击入口、常见坑 |
| `scripts/validate_review_html.py` | 结构校验（标签闭合 / section 与目录对应 / data-bid 重复 / 占位符残留 / 标注脚本与快照 / 自动保存符号） |
| `scripts/pdf_dump.py` | PDF 逐页抽文本（pypdf；扫描件会提示改走渲染成 PNG 再读图） |
| `scripts/read_chrome_annotations.py` | 从 Chrome/Edge 的 Local Storage（LevelDB WAL）里读出用户标注 JSON（最后手段） |

## 模式 A：从零建

1. **收资料**。确认：哪门课、几套往年卷（年份/卷别/题型/分值）、有没有老师划的重点或作业。PDF 用 `python3 scripts/pdf_dump.py <file.pdf> --out <text.md>`；抽不出字（扫描件）就渲染成 PNG 逐页读图。有官方参考答案就一并收好——**先核对答案属于哪一套卷**，别把 B 卷答案配给 A 卷。
2. **拆考点清单**。逐题列出：考点 / 题型（选择/填空/简答/计算）/ 来源（第几套第几题）/ 分值。汇总成考频表，这是目录的依据。
3. **定骨架**。按「考频 × 分值」排序合并成 10–15 章；固定保留三章收尾：`大题解题模板`、`参考答案`、`易混对照 & 速记卡`；第 0 章固定是 `试卷结构与考频分析`。目录顺序 = 复习优先级。
4. **建文件**。`cp assets/review-template.html <目标目录>/<科目>期末复习知识点精讲.html`，然后按 references/html-conventions.md 的组件清单替换内容。每写完一章立刻把 `<nav class="toc">` 里加一行、正文加一个 `<section class="card" id="sN">`（id 与编号必须一致）。
5. **写正文**（每章固定四件事）：基本概念 → 关键原理/公式 → 常见考法（原题怎么问）→ 易混易错。能算的给 `.box.q` 计算模板，能画图的画 `figure.fig`（内嵌 SVG；`figure` 不在 `BLOCK_SEL` 内，插在块之间不会改变 `data-bid`），能对比的用 `table`。细节见 content-playbook.md。
6. **配练习**。每章尾部一个 `div.practice`：`div.ex.orig` 放原卷原题（`div.src` 标「第几套 · 题型 题号」），`div.ex.newq` 放 1–2 道同考点同难度的新编题（换数据/换问法/反向问），答案全部放 `<details>`。**新编题必须自己先算一遍并验算**（四个格子和 = 总数、概率和为 1、代回原式）。给已有节追加补充题时，在 practice 末尾**再加一个 `div.ex.newq`**，题号接着编，不要插进原题中间（见 html-conventions.md 第 4 节）。
7. **部署自动保存（推荐，macOS 双击可用）**。在 HTML 所在目录运行：
   `python3 scripts/setup_annot_service.py <目标目录>`
   会生成 `标注保存服务/`（`annot_server.py`、`启动标注保存服务.command`、`安装开机自启.command`、`卸载开机自启.command`、`标注保存服务.app`），并把 HTML 里的 `var SVC_DIR_DEFAULT = '';` 回填成绝对路径。启动服务：双击 `启动标注保存服务.command`（或 `标注保存服务.app`）；验证 `curl -s http://127.0.0.1:51803/api/ping`。**端口 51803 是页面写死的，同一时间只运行一个科目的服务**；不部署也能用（仅 localStorage + 内嵌快照，面板只给提示不给双击入口）。
8. **校验**。`python3 scripts/validate_review_html.py <file.html>`，必须 0 错误；有占位符残留、缺练习、缺 h2 的警告要处理掉。刷新快照：`python3 scripts/refresh_seed.py <file.html>`（`--check` 可确认一致）。再用无头 Chrome 截一张图自查版式：
   `"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --no-sandbox --disable-gpu --hide-scrollbars --window-size=1150,2200 --screenshot=/tmp/preview.png <file.html>`
9. **交付**。`present_files` 呈现 HTML，并用中文说明：章节结构、考频结论、哪几类大题必须能手算、标注怎么用（选中 → 浮层；右下角「✎ 标注」抽屉可导出/导入/清空；左下角保存状态：已连接显示 `✓ 已自动保存`，未连接时点开面板可双击「启动标注保存服务.command」或保存位置）。

## 模式 B：答疑（默认，不改文件）

1. **拿到标注**。按可靠性从高到低：
   - **本地保存服务（首选，最新）**：`curl -s http://127.0.0.1:51803/api/annotations` 或直接读 `<HTML目录>/标注保存服务/data/annotations.json`；字段 `annotations[]`（`bid/start/end/quote/type/color/groupId/noteId/created`）与 `notes{noteId:{text,created,updated}}`，按 `bid` 节号（如 `s12-`）筛选并排序；备注文本在 `notes[noteId].text`。
   - 让用户在页面右下角「✎ 标注」抽屉点「导出 JSON」并把文件给你。
   - 用 `python3 scripts/read_chrome_annotations.py --list`（或 `--out ann.json`）从浏览器 LevelDB 里读，并说明数据来源。
   - 内嵌快照 `ml-ann-seed`（兜底，可能比服务端旧）。
   若服务端与快照不一致，先说明以哪份为准（通常服务端 `savedAt` 更新）。
2. **按节归类，逐条回答**。每条备注只可能是三类之一，回答时都要说清「位置（第几节/哪句话）→ 为什么 → 结论」：
   - **页面有错**（写错、抄漏、缺图、答案错）→ 明确指出「原文是什么、错在哪、正确说法是什么」，并给出建议的改法（改哪句、补什么图/小节），但**先不改文件**，问用户要不要改；
   - **页面没说清**（概念没讲透、缺推导、缺图）→ 在对话里把推导、算例、图讲清楚，并说明可以补在哪一节；
   - **用户理解偏了或填空填错**（如把「查全率」填成「查准率」）→ 直接纠正并说明为什么。
3. **不要动 HTML**。不新增小节、不改原句、不加图；回答只留在对话里，由用户自行决定是否补进文件。用户明确授权后再进入模式 B′。

## 模式 B′：修订（仅在用户明确要求「改文件」时）

1. 改前**先备份**到项目备份目录（不要只放 `/tmp`）：
   `mkdir -p .workbuddy-ai/backups && cp <file> .workbuddy-ai/backups/YYYYMMDD_before_<主题>.html`
2. 遵守三条铁律（详见 html-conventions.md 第 4 节）：
   - 原句**不删字**：要勘误就在原句外套 `<s>…</s>` 并追加【勘误】说明，保留原文文本，用户备注的文本锚点才不会失效；
   - **优先在节末追加**：补充题在 `div.practice` 末尾追加新的 `div.ex.newq`；讲解/图插在块之间（`figure` 不是块，不占 `data-bid`）；必须插在中间时先给后面的块写死 `data-bid`（模板支持固定锚点；**旧文件若 `collectBlocks` 没有固定锚点逻辑，只能末尾追加**）；
   - 改完跑 `validate_review_html.py` + 标注回归 + 刷新快照：
     `NODE_PATH=<jsdom路径> node scripts/check_annotation_regression.js <new.html> --old <backup.html> --ann <标注保存服务/data/annotations.json>`
     （要求：旧块 0 缺失、0 文本改动，`.ann` 正常渲染，orphan 0，无运行时报错）；
   - `python3 scripts/refresh_seed.py <file.html>` 把内嵌快照刷新到最新。
3. **汇报**。逐条列出「改了什么 → 在哪个块 → 为什么」，说明备份在哪、块数变化（如 1009 → 1017）、新增块编号范围、校验/回归结果。

## 自动保存与保存状态面板（速查）

- **保存流程**：`save()` → `state.savedAt = Date.now()` → `persistLocal()` 写 localStorage → `queueServerSave()` 250ms 防抖 `POST /api/annotations`；失败保留 `dirty` 每 5 秒重试；`pagehide` / `visibilitychange hidden` 用 `navigator.sendBeacon` 兜底。
- **加载流程**：`load()` 在 localStorage 与 `#ml-ann-seed` 之间用 `strictlyNewer()` 取新者（`savedAt` → `seq` → 条数）；`syncWithServer()` 异步拉服务端最新（`!userDirty` 且远端更新则采用并 toast），或把较新的本地推上去；初始化 `setInterval` 每 5 秒重连/补存。
- **状态徽标** `#ann-save`（左下角）：`✓ 已自动保存 HH:MM:SS`（ok）/ `◌ 保存中…`（syncing）/ `⚠ 已存浏览器，未连保存服务`（warn）/ `⚠ 未保存到磁盘！点此查看`（err，且 localStorage 也不可用时顶部显示 `#ann-save-banner`）。抽屉底部 `#dr-save` 同步显示。
- **保存状态面板** `#save-panel`（点徽标打开）：仅 `saveInfo.server === false`（未连接）时显示两个可双击条目 `#sp-start`（→ `mlannot://start`，打开 `启动标注保存服务.command`）与 `#sp-reveal`（→ `mlannot://reveal`，访达显示保存位置）；单击只 toast「双击即可打开」；连接中/已连接不显示条目，已连接显示绿色说明「✓ 已连接本地保存服务，无需打开启动文件…」。
- **协议处理**：`标注保存服务.app`（osacompile 生成的 AppleScript applet，`CFBundleURLSchemes=[mlannot]`，`LSUIElement`）；内部用 `open` / `open -R` 打开 `.command`，**不要直接 `python3 annot_server.py` 读文稿目录（会被 TCC 拒）**。`setup_annot_service.py` 已负责编译 + `lsregister -f -R` 注册。
- **开机自启**：`安装开机自启.command` / `卸载开机自启.command` 操作 `~/Library/LaunchAgents/<label>.plist`；若从助手沙箱里 `launchctl bootstrap` 报 `Bootstrap failed: 5`，让用户在系统「终端」里双击运行。

## 硬性要求（不要省）

- **单文件、零外部依赖**：CSS/JS 内嵌，SVG 内嵌，不引 CDN、不外链图片，断网可读。
- **每章都要有练习**（除 s0 考频、答案、速记等辅助章），原题必须来自真实试卷并标注出处。
- **计算题一律验算**，答案写代入过程；不确定的宁可不写也不要编。
- **标注系统的 key**：模板用 `review-guide-annotations-v1`；同一科目的文件不要中途换 key，否则用户旧标注读不出来。
- **三层持久化缺一不可**：保留 `#ml-ann-seed` 快照（别删、别写坏 JSON）；部署了保存服务就要在改完标注后跑 `refresh_seed.py`；`SVC_DIR_DEFAULT` 未部署时留空、部署后回填绝对路径；`BLOCK_SEL`、`data-bid`、角标 `::before` 机制不要改。
- **版式**：正文用「每节 3–8 个 h3 小节」的粒度，长段落拆成 `ul/li`；公式用 `.f`；颜色语义固定（q=计算模板、w=易混、k=记忆、a=结论），不要混用。
- **中文交付**，术语首次出现给英文全称（如 查全率 Recall）。
- **答疑默认不改文件**：用户说「看我的备注然后回答我的疑问」时，回答与结论只写在对话里；要改 HTML 必须等用户明确说「改文件 / 加进去 / 修订」。
