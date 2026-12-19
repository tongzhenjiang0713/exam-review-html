# 页面结构与编辑规范（html-conventions）

配套文件：`assets/review-template.html`（成品模板，直接复制改名后填内容）。

## 1. 文件结构

```
<HTML 所在目录>/
  <科目>期末复习知识点精讲.html
  标注保存服务/                      ← scripts/setup_annot_service.py 生成（可选但推荐）
    annot_server.py                本地保存服务（127.0.0.1:51803）
    启动标注保存服务.command        双击启动（前台，Ctrl+C 停）
    安装开机自启.command / 卸载开机自启.command
    com.mlannot.server.plist       LaunchAgent 配置（安装脚本复制到 ~/Library/LaunchAgents/）
    标注保存服务.app                AppleScript applet，处理 mlannot://start|reveal
    data/annotations.json          最新标注（含 serverSavedAt）
    data/backups/annotations-YYYYmmdd-HHMMSS.json（保留最近 80 份）
```

HTML 内部结构：

```
<!DOCTYPE html> … <head> … <style> 主样式（:root 变量 / 布局 / 卡片 / 表格 / box / practice / 打印样式） </style> </head>
<body>
  <div class="layout">
    <nav class="toc"> <h4>目录</h4> <a href="#s0">…</a> … </nav>
    <main>
      <div class="hero"> <h1>…</h1> <p>…</p> <div class="chips"><span class="chip">…</span></div> </div>
      <section class="card" id="s0"> … </section>
      <section class="card" id="s1"> … </section>
      …
      <footer>…</footer>
    </main>
  </div>
  <style> /* 插图 .fig + 标注系统样式 + 保存状态徽标/横幅/面板样式 */ </style>
  <!-- 内嵌标注快照：换端口 / 换浏览器时自动恢复 -->
  <script type="application/json" id="ml-ann-seed">{"v":1,"seq":0,"annotations":[],"notes":{}}</script>
  <script> /* 标注系统 IIFE：自建工具栏/弹层/抽屉/悬浮按钮/保存徽标/保存面板，读写 localStorage + 本地保存服务 */ </script>
</body>
```

要点：
- **只有一份文件**，CSS/JS/SVG 全内嵌，不引任何外部资源（保存服务只在本机 `127.0.0.1`，不是外链）。
- 标注系统的 UI（`#ann-toolbar / #ann-pop / #ann-drawer / #ann-fab / #ann-toast / #ann-file / #ann-save / #ann-save-banner / #save-panel`）由脚本 `createElement` 自建，**HTML 里不要手写这些元素**。
- 内嵌快照 `#ml-ann-seed` 是**手写在 HTML 里的** `<script type="application/json">`，位置在标注脚本之前；用 `scripts/refresh_seed.py` 刷新，不要手改坏 JSON。
- `var SVC_DIR_DEFAULT = '';` 在标注脚本配置区：未部署保存服务就留空（面板只提示）；`setup_annot_service.py` 会回填为 `标注保存服务` 的绝对路径（`file://` 打开时本来可按页面同级目录推导，回填是为了 http 预览端口也能显示入口）。
- `<title>` 与 `hero` 的文案要跟着科目改；`<html lang="zh-CN">` 保持不变。

## 2. 组件 snippet（可直接复制）

```html
<!-- 章标题（num 是圆形编号） -->
<section class="card" id="s3">
  <h2><span class="num">3</span>章节标题</h2>

  <!-- 小节标题 -->
  <h3>3.1 小节名</h3>
  <h4>① 更细的分层</h4>

  <!-- 段落 / 列表 -->
  <p>正文，<strong>关键句加粗</strong>。</p>
  <ul><li><b>要点</b>：……</li></ul>

  <!-- 公式块（不换行，可横向滚动） -->
  <span class="f">P = TP / (TP + FP)　　R = TP / (TP + FN)</span>

  <!-- 四类提示框 -->
  <div class="box q"><span class="tag q">计算模板（第二套·计算3）</span>① … ② … 得 <b>0.875</b>。</div>
  <div class="box w"><span class="tag w">易混</span>…</div>
  <div class="box k"><span class="tag k">记忆</span>…</div>
  <div class="box a"><b>结论：</b>…</div>

  <!-- 对照表（表头 th，宽度可用 style 控制） -->
  <table>
    <tr><th style="width:16%">对比项</th><th>A</th><th>B</th></tr>
    <tr><td><b>定义</b></td><td>…</td><td>…</td></tr>
  </table>

  <!-- 考频条（s0 用；width = 次数 ÷ 最高次数） -->
  <div class="bar-row"><div class="bar-label">考点名</div><div class="bar-track"><div class="bar-fill" style="width:70%"></div></div><div class="bar-val">7 处</div></div>

  <!-- 插图（figure 不在 BLOCK_SEL 内：插在块之间不会改变 data-bid） -->
  <figure class="fig">
    <svg viewBox="0 0 680 250" role="img" aria-label="简短说明">
      <title>图标题</title><desc>这张图讲什么</desc>
      ……
    </svg>
    <figcaption>图 3-1　图注：说明怎么看。</figcaption>
  </figure>

  <!-- 练习区（每章尾部一个） -->
  <div class="practice">
    <div class="p-title">📝 配套练习（知识点 3）</div>
    <div class="ex orig">
      <div class="src"><span class="badge o">原题</span> 第一套 · 计算 2</div>
      <p><b>1.</b>题干……</p>
      <details><summary>查看原题答案与解析</summary><div class="sol"><p><b>1.</b> 答案……</p></div></details>
    </div>
    <div class="ex newq">
      <div class="src"><span class="badge n">新编</span> 变式练习（换一组数据）</div>
      <p><b>1.</b>题干……</p>
      <details><summary>查看新题答案与解析</summary><div class="sol"><p><b>1.</b> 答案……</p></div></details>
    </div>
    <!-- 给已有节追加补充题：在 practice 末尾再加一个 div.ex newq，题号接着编（不要插进原题中间） -->
    <div class="ex newq">
      <div class="src"><span class="badge n">新编</span> 补充变式（反向问法，与第 1 题对照）</div>
      <p><b>2.</b>题干……</p>
      <details><summary>查看新题答案与解析</summary><div class="sol">
        <p><b>2.</b> 答案……</p>
        <span class="f">关键公式行……</span>
        <p><b>与第 1 题的区别：</b>……</p>
      </div></details>
    </div>
  </div>
</section>
```

## 3. 块锚点模型（标注系统怎么定位文字）

- 脚本在加载时把「最内层块」收集成 `allBlocks`，按所在 section 编号写进 `data-bid`：
  `s<section>-<序号>`，例如 `s2-14` = 第 2 节第 14 个块。
- 块选择器（模板内已写死，改动会改变编号，**不要改**）：
  `main p, main li, main td, main th, main h3, main h4, main .f, main .src, main .q-item, main .box`
  排除：`summary` 内的元素、包含其他块的嵌套元素。
- 标注 = `{bid, start, end, quote}`，`start/end` 是块内**纯文本**偏移；跨块选区拆成多条共享 `groupId`。
- 存储：`localStorage["review-guide-annotations-v1"]` =
  `{v:1, seq, savedAt?, annotations:[{id,bid,start,end,quote,type,color,groupId,noteId,created}], notes:{noteId:{text,created,updated}}}`
  `type` 取值 `highlight`（4 色）/ `bold` / `note`（黄色下划虚线 + 编号角标）。
- 自愈：加载时 `resolveAnnotations()` 先看原 bid 位置是否仍是同一段文字，不是就按 `quote` 先同节、再全文重定位；找不到标 `orphan` 但**不删数据**。
- 注意：`figure` 不是块（图里的文字不能标注，避免 SVG 文本被切碎），所以**插图插在块之间是安全的**，不会让后面块的 `data-bid` 后移；`figcaption` 也不是块；`div` 不是块（`<div class="box">` 本身是块）。

## 4. 改内容时怎么不弄坏旧标注（三条铁律）

**铁律 1：不删字。** 要改一句话，就把它包进 `<s>…</s>` 再在后面追加说明，原文文本一字不动：

```html
③ <s>正类定义互换时，P 和 R 的数值会互换。</s>【勘误】此说法有误——…，详见 2.8 节。
```

**铁律 2：插入新块要防止编号后移。** 块的 `data-bid` 是按文档顺序现算的：在某个 section 的中间插入块，后面所有块的序号会整体后移，旧标注就会错位（虽然会按 `quote` 重定位，但短引文可能匹配到前面同样的词，落到错误位置）。

- **安全做法 A（首选）**：把新内容**追加在该 section 的末尾**（练习之后）或练习区末尾的新卡片里，编号不变。
- **安全做法 B**：给已有节追加补充题——在 `div.practice` 末尾**再加一个 `div.ex.newq`**，题号接着编（如原 1–3 题后加第 4 题），不要插进原题中间。例：s6 原来 18 个块（1–3 题 + 答案），追加第 4 题卡片后新增 `s6-19…s6-26`，旧块 `s6-1…s6-18` 完全不动。
- **安全做法 C（在练习之前插入讲解时用）**：给插入点之后、且已有标注/需要稳定的块**在 HTML 里写死 `data-bid`**。
  模板的 `collectBlocks` 已支持固定锚点：

  ```js
  var cnt = {}, fixed = {};
  allBlocks.forEach(function(el){ var p = el.getAttribute('data-bid'); if (p) fixed[p] = 1; });
  allBlocks.forEach(function(el){
    if (el.getAttribute('data-bid')) return;            // 固定锚点保持不动
    var sec = el.closest('section[id]'); var sid = sec ? sec.id : 'x'; var bid;
    do { cnt[sid] = (cnt[sid] || 0) + 1; bid = sid + '-' + cnt[sid]; } while (fixed[bid]);
    el.setAttribute('data-bid', bid);
  });
  ```

  > ⚠️ 先检查目标文件的 `collectBlocks` 是否真的有这段固定锚点逻辑（模板有；部分早期生成的文件没有）。**没有固定锚点时只能用做法 A/B（末尾追加）**，否则写死的 `data-bid` 会被覆盖。

  操作步骤（有固定锚点时）：① 改文件**之前**，在浏览器控制台或 jsdom 里列出该节所有块的 bid：
  ```js
  [...document.querySelectorAll('#s2 [data-bid]')].map(e => e.getAttribute('data-bid') + ' | ' + e.textContent.trim().slice(0, 24)).join('\n')
  ```
  ② 给「插入点之后」的那些块在 HTML 源码里加上对应的 `data-bid="s2-xx"`（在开始标签里加属性即可，块内文字不变，所以锚点仍命中）；③ 再插入新块，新块会自动拿到「跳过固定编号之后」的新号。

**铁律 3：动过块就回归。** 改前备份（项目内 `.workbuddy-ai/backups/YYYYMMDD_before_<主题>.html`），改后运行现成脚本（需要 jsdom）：

```bash
NODE_PATH=<node_modules 路径> node scripts/check_annotation_regression.js <new.html> \
  --old <backup.html> --ann <标注保存服务/data/annotations.json>
```

脚本检查：① 按 `data-bid` 比对旧/新块文本 → 旧块 **0 缺失、0 文本改动**（新增块会列出来）；② 把标注 JSON 灌进 localStorage（临时移除内嵌快照，确保真用这份数据）→ `.ann` 正常渲染、抽屉组数一致、**orphan 0**、无运行时报错；③ 有失败退出码 1。最后再刷新内嵌快照：`python3 scripts/refresh_seed.py <file.html>`。

手写 jsdom 注入片段（需要自己控制细节时）：

```js
const { JSDOM } = require('jsdom');
const dom = new JSDOM(html, { runScripts: 'dangerously', pretendToBeVisual: true, url: 'http://localhost/t.html',
  beforeParse(w){ w.confirm=()=>true; w.alert=()=>false; w.localStorage.setItem('review-guide-annotations-v1', seed); w.addEventListener('error', e=>errs.push(e.message)); } });
```

## 5. 插图 SVG 规范

- 根元素：`<svg viewBox="0 0 680 H" role="img" aria-label="…">`，首两个孩子是 `<title>` 和 `<desc>`；宽度由 CSS `.fig svg{width:100%}` 自适应，不用写 width/height。
- 画布：绘图区常用 `x 70–310`（左图）与 `x 380–620`（右图），`y 44–274`；标题文字放在 `y=22`。
- 字号：标题 13px/600，坐标轴标签 11–12px，数据标注 11px；字体统一 `-apple-system,PingFang SC,sans-serif`。
- 配色（页面是固定浅色主题，与既有插图保持一致）：坐标轴 `#cbd5e1`，主曲线 `#3b5bdb`，强调点 `#e8590c`，对照曲线 `#16a34a`，辅助线 `#64748b`（虚线），正文标签 `#334155`/`#475569`，刻度 `#94a3b8`。
- 文字不要压在线上：标签离线段 ≥ 8px，必要时换 `text-anchor="end"` 放到点左侧。
- **插图插在块之间**（如考法框之后、题干之后）：`figure/figcaption` 不在 `BLOCK_SEL` 内，不会改变 `data-bid`，旧标注不受影响；但仍建议跑一次回归确认。
- 常见插图类型与要点：
  - 函数曲线图（如 Sigmoid、`L = −ln h`）：标出关键点（如 `(1, 0)`、`h = 0.5` 时 `ln 2`）、渐近线（`h → 0` 时 `L → +∞` 用虚线）与单调性；图注写清定义域与关键值。
  - 选择题选项图（四张图 A/B/C/D）：2×2 小图，每格左上角放大写字母 A–D，避免与坐标轴标签重叠；若原卷坐标轴方向与常规不同（如 J 轴向下），**图注要说明「原卷 J 轴向下，此处统一向上重绘」**。
  - 对比图（欠拟合/合适/过拟合、复杂度-误差 U 形曲线）：用对照色区分曲线，标出验证误差最低点/分界。
- 画完一定用无头 Chrome 截图目检（见 SKILL.md 模式 A 第 8 步），重点看标签是否被线穿过、是否被裁切、选项字母是否与坐标轴重叠。

## 6. 自动保存与内嵌快照（三层持久化）

为什么需要：`localStorage` 按「协议 + 主机 + 端口」隔离，预览端口一变旧数据就读不到；WorkBuddy 预览面板页面的 `localStorage` 甚至不落盘（刷新即丢）。所以标注要落到**本地保存服务**的磁盘文件，并用**内嵌快照**兜底。

**三层与读写顺序**

| 层 | 位置 | 写入时机 | 读取 |
|---|---|---|---|
| 浏览器本地存储 | `localStorage[KEY]` | `save()` 立即写 | `load()` 读取；与快照用 `strictlyNewer()` 取新者 |
| 本地保存服务 | `data/annotations.json` | `save()` 后 250ms 防抖 `POST /api/annotations`；失败 `dirty` 每 5 秒重试；`pagehide`/`visibilitychange hidden` 用 `sendBeacon` 兜底 | 初始化 `syncWithServer()` 拉取：远端更新且 `!userDirty` 则采用并 toast「已从本地保存服务恢复最新标注（N 条）」；本端较新则 `queueServerSave()` 推上去 |
| 内嵌快照 | `<script type="application/json" id="ml-ann-seed">` | 人工/脚本刷新（`scripts/refresh_seed.py`） | `load()` 中 localStorage 无数据或比快照旧时采用，toast「已恢复 N 条标注（来自文件内备份）」 |

**比较规则 `stamp` / `strictlyNewer`**：`stamp = state.savedAt || 最大 created/updated`；`strictlyNewer` 依次比 `savedAt` → `seq` → 标注条数。`save()` 每次都会更新 `state.savedAt = Date.now()`。服务端保存时会额外写 `serverSavedAt`，**刷新快照时要删掉 `serverSavedAt`**（`refresh_seed.py` 已处理）。

**保存服务接口**（`assets/annot-server/annot_server.py`，纯 stdlib，只监听 `127.0.0.1`）

| 方法与路径 | 说明 |
|---|---|
| `GET /api/ping` | `{"ok": true, "time": ...}` 存活检查 |
| `GET /api/annotations` | 返回最新 JSON；没有数据时 204 |
| `POST /api/annotations` | 校验 `annotations` 数组 + `notes` 对象；原子写 `data/annotations.json` + `data/backups/annotations-YYYYmmdd-HHMMSS.json`（保留 80 份）；返回 `serverSavedAt` |
| 其余路径 | 静态文件服务，根目录 = 服务目录的上一级（HTML 所在目录），所以可直接开 `http://127.0.0.1:51803/<文件名>.html` |

- 所有响应带 `Access-Control-Allow-Origin: *`、`Cache-Control: no-store`；`OPTIONS` 预检 204；端口固定 **51803**（页面 `SAVE_URL` 写死；测试可用环境变量 `ANNOT_PORT` 临时改）。
- 页面状态机 `saveInfo = {local, server, inflight, dirty, timer, lastOkAt, err, bannerClosed, userDirty, syncing}`；`saveStateText()` 输出四种状态：

| 条件 | 徽标文字 | 类 |
|---|---|---|
| `inflight || dirty` | `◌ 保存中…` | `syncing` |
| `server === true` | `✓ 已自动保存 HH:MM:SS` | `ok` |
| `local === true` | `⚠ 已存浏览器，未连保存服务` | `warn` |
| `server === null` | `◌ 正在连接保存服务…` | `syncing` |
| 其余（local 也不可用） | `⚠ 未保存到磁盘！点此查看` | `err`（同时顶部显示 `#ann-save-banner`，可点「知道了」关闭） |

- 初始化 `setInterval(..., 5000)`：`dirty && !inflight` 就补发 `flushServerSave()`；`server === false && !userDirty` 就 `syncWithServer()` 重连。
- **部署**：`python3 scripts/setup_annot_service.py <HTML 所在目录>`（幂等；不覆盖 `data/annotations.json`）。之后双击 `启动标注保存服务.command` 或 `标注保存服务.app`；`curl -s http://127.0.0.1:51803/api/ping` 验证。
- **刷新快照**：`python3 scripts/refresh_seed.py <file.html>`（默认读同级 `标注保存服务/data/annotations.json`；`--from` 指定文件，`--from-server` 拉接口，`--check` 只比较不写入）。**快照是静态的**：用户新加标注后要重跑才会进快照；没跑之前，新来源靠保存服务 `syncWithServer()` 恢复，或旧快照先兜底再由服务端更新。
- **备份/恢复**：服务端每次保存都在 `data/backups/` 留一份；需要回滚时把某份 backup 复制回 `data/annotations.json`（先停服务或直接 POST 该 JSON），再刷新快照。

## 7. 保存状态面板与双击入口（未连接时）

- 点左下角 `#ann-save` 徽标 → `openSavePanel()` 打开 `#save-panel`（自定义弹层，**不是 alert**）；点遮罩 / 右上角 `✕` / `Esc` 关闭；面板打开期间 `updateSaveBadge()` 会实时 `renderSavePanel()` 重绘。
- 面板上半部分信息行：浏览器本地存储（可用/不可用/未知）、本地保存服务（已连接/未连接+错误/检测中）、当前标注条数/备注条数、最近一次变更时间。
- **触发条件**：仅 `saveInfo.server === false`（未连接）时渲染可双击条目：
  - `#sp-start` 📄 `启动标注保存服务.command`（显示绝对路径 `svcPaths().cmd`）→ 双击调用 `openLocalEntry('start')` → 页面动态创建 `<a href="mlannot://start">` 并 click；
  - `#sp-reveal` 📁 `标注保存服务（保存位置）`（显示 `svcPaths().dir`）→ 双击 `openLocalEntry('reveal')` → `mlannot://reveal`。
  - **单击只 toast「双击即可打开」，不触发**；双击才打开。首次浏览器会询问「要打开“标注保存服务”吗？」，点「打开」即可。
  - 若 `SVC_DIR_DEFAULT` 为空且不是 `file://`（没部署服务），不渲染条目，只显示「未配置本地保存服务目录…」提示。
- **连接中**（`server === null`）：只显示「正在连接保存服务…」；**已连接**（`server === true`）：不渲染条目，显示绿色说明「✓ 已连接本地保存服务，无需打开启动文件；标注已实时写入 …/data/annotations.json」；`openLocalEntry` 还有兜底：`server !== false` 时 toast「保存服务已连接，无需打开启动文件」。
- **协议处理**：`标注保存服务.app` 是 `osacompile` 生成的 AppleScript applet（`CFBundleIdentifier=com.mlannot.launcher`，`CFBundleURLSchemes=[mlannot]`，`LSUIElement=true` 无 Dock 图标）。`on open location`：URL 含 `reveal` → `open -R 启动标注保存服务.command`（访达中显示并选中），否则 → `open 启动标注保存服务.command`（等同在访达双击启动）；直接双击 app 也等同 start。脚本用 `path to me` 取自身目录，**整个 `标注保存服务/` 可整体移动**；`setup_annot_service.py` 负责编译 + `lsregister -f -R` 注册。
- **TCC 注意**：applet 不要直接 `do shell script "cd … && python3 annot_server.py"` 去读「文稿」里的脚本（会被 TCC 拒绝 `Operation not permitted`）；统一用 `open` 交给 LaunchServices / 终端打开。测试 applet 时放在用户目录（`/tmp` 下的 app 不会被 LaunchServices 认领 URL scheme）。
- **开机自启**：`安装开机自启.command` 把 `<label>.plist` 复制到 `~/Library/LaunchAgents/` 并 `launchctl bootstrap gui/$(id -u)`；`卸载开机自启.command` 反向操作。**在助手沙箱 shell 里跑 `launchctl bootstrap` 可能报 `Bootstrap failed: 5: Input/output error`**（最小 plist 也一样），所以自启注册要由用户在系统「终端」里双击 `.command` 完成；服务本身仍可由助手后台启动或双击启动。

## 8. 常见坑

| 现象 | 原因 / 对策 |
|---|---|
| 旧备注全跑到了别的段落 | 在它前面插了新块，块编号后移 → 按铁律 2 固定 `data-bid`，或改用末尾追加 |
| 追加一道补充题后旧标注错位 | 插进了原题中间 → 改到 `div.practice` 末尾新增 `div.ex.newq` 卡片（旧块编号不动） |
| 标注后页面文字变了 | 角标不要用 `textContent` 写数字，模板用 `data-n` + CSS `::before{content:attr(data-n)}`，不要改 |
| `summary` 里的字选不中 | 设计如此（避免和折叠交互冲突），把要标注的话放到 `p` 里 |
| 一张大表插进去后编号全乱 | 每个 `td/th` 都是块；表格插在练习前同样触发后移 → 用铁律 2 |
| 换了 localStorage key | 用户旧标注读不出来；同一科目文件不要中途改 key |
| 标注「不见了」/ 换端口读不到 | localStorage 按来源隔离 → 看内嵌快照 `#ml-ann-seed`（`refresh_seed.py` 刷新）+ 启动保存服务（`syncWithServer()` 会拉回最新） |
| 预览面板里新加的标注刷新就丢 | 预览面板页面的 localStorage 不落盘 → 必须启动保存服务（徽标变 `✓ 已自动保存`），只靠 localStorage 不够 |
| 徽标一直是 `⚠ 已存浏览器，未连保存服务` | 保存服务没启动或端口被占 → 点徽标，面板里双击 `启动标注保存服务.command`；页面 5 秒内自动重连并补存 |
| 徽标显示 `⚠ 未保存到磁盘！点此查看` | localStorage 也不可用（如某些 file:// / 隔离环境）→ 启动保存服务；或抽屉「导出 JSON」手动备份 |
| 双击面板条目没反应 | 单击只提示；要双击；首次需在浏览器确认打开 `标注保存服务`；确认 `标注保存服务.app` 已注册（`lsregister -f -R`）且未被移到废纸篓 |
| 服务已连接但面板没有双击条目 | 设计如此：已连接只显示绿色说明，不需要打开启动文件 |
| `launchctl bootstrap` 报 error 5 | 助手沙箱限制 → 让用户在系统「终端」里双击 `安装开机自启.command` |
| 快照比服务端旧 | 快照是静态的 → 改完标注/交付前跑 `python3 scripts/refresh_seed.py <file.html>`；`--check` 可检查 |
| 刷新快照后页面出现 `</script>` 截断 | 标注文本里含 `</script` → `refresh_seed.py` 会把 `</` 转义为 `<\/`；不要手写快照 |
| 页面在 `file://` 下标注不保存 | 极少数浏览器对 `file://` 的 localStorage 限制 → 用 `http://127.0.0.1:51803/<文件>.html` 打开（保存服务自带静态托管） |
| 标注数据在 Chrome 里找不到 | 先读 `标注保存服务/data/annotations.json`；再抽屉「导出 JSON」；最后才用 `scripts/read_chrome_annotations.py` 读 LevelDB |
| 多个科目同时用保存服务 | 端口固定 51803，同一时间只能一个服务占端口；页面与 `SVC_DIR_DEFAULT` 指向对应科目目录，切换时先停旧服务 |
