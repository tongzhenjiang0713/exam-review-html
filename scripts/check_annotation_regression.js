#!/usr/bin/env node
/*
 * 标注回归检查：改过 HTML 的块之后，确认「旧块文本零改动 + 旧标注全部命中」。
 *
 * 用法:
 *   node check_annotation_regression.js <new.html> [--old <old.html>] [--ann <ann.json>] [--wait 900]
 *
 * 依赖 jsdom：先在任意目录 `npm i jsdom`，再 `NODE_PATH=<node_modules 路径> node ...`。
 * 说明:
 *   - --old：按 data-bid 逐一比对旧文件与新文件的所有可标注块；有缺失 / 文本改动即失败（退出码 1）。
 *     追加新块（added）不算失败——例如在练习区末尾追加补充题。
 *   - --ann：把标注 JSON（服务端 data/annotations.json 或导出的 JSON）灌进 localStorage，
 *     并临时移除页面内嵌快照，确保真正用这份数据渲染；检查 .ann 渲染数量、抽屉组数、
 *     orphan 数量（原文找不到的标注）与运行时报错。
 */
'use strict';
const fs = require('fs');
let JSDOM, VirtualConsole;
try {
  ({ JSDOM, VirtualConsole } = require('jsdom'));
} catch (e) {
  console.error('需要 jsdom：请先 `npm i jsdom`，或用 NODE_PATH 指向已安装的 node_modules');
  process.exit(2);
}

const args = process.argv.slice(2);
if (!args.length) {
  console.log('用法: node check_annotation_regression.js <new.html> [--old <old.html>] [--ann <ann.json>] [--wait 900]');
  process.exit(2);
}
const opt = { newHtml: args[0], oldHtml: null, ann: null, wait: 900 };
for (let i = 1; i < args.length; i++) {
  if (args[i] === '--old') opt.oldHtml = args[++i];
  else if (args[i] === '--ann') opt.ann = args[++i];
  else if (args[i] === '--wait') opt.wait = parseInt(args[++i], 10) || 900;
}

function loadPage(file, annObj) {
  let html = fs.readFileSync(file, 'utf8');
  const keyMatch = html.match(/['"]([\w-]*annotations-v\d+)['"]/);
  const key = keyMatch ? keyMatch[1] : 'review-guide-annotations-v1';
  if (annObj) {
    // 移除内嵌快照，确保用传入的 ann 渲染
    html = html.replace(/<script type="application\/json" id="ml-ann-seed">[\s\S]*?<\/script>/i, '');
  }
  const errors = [];
  const vc = new VirtualConsole();
  vc.on('jsdomError', (e) => errors.push(String(e && e.message || e)));
  vc.on('error', (...a) => errors.push(a.map(String).join(' ')));
  const dom = new JSDOM(html, {
    runScripts: 'dangerously',
    url: 'http://127.0.0.1:39990/regression-check.html',
    pretendToBeVisual: true,
    virtualConsole: vc,
    beforeParse(w) {
      w.addEventListener('error', (e) => errors.push(String(e.message || e.error)));
      if (annObj) {
        try { w.localStorage.setItem(key, JSON.stringify(annObj)); } catch (e) { /* ignore */ }
      }
    }
  });
  return new Promise((resolve) => setTimeout(() => resolve({ dom, errors, key }), opt.wait));
}

function blockMap(doc) {
  const m = new Map();
  doc.querySelectorAll('[data-bid]').forEach((el) => m.set(el.getAttribute('data-bid'), el.textContent));
  return m;
}

(async () => {
  let failed = false;
  let annObj = null;
  if (opt.ann) {
    annObj = JSON.parse(fs.readFileSync(opt.ann, 'utf8'));
    if (annObj && Array.isArray(annObj.annotations)) annObj = { ...annObj };
  }
  const cur = await loadPage(opt.newHtml, annObj);
  const doc = cur.dom.window.document;
  const curMap = blockMap(doc);
  console.log('新文件：' + opt.newHtml);
  console.log('  可标注块 ' + curMap.size + ' 个');

  if (cur.errors.length) {
    console.log('  ✗ 运行时报错 ' + cur.errors.length + ' 条：' + cur.errors.slice(0, 3).join(' | '));
    failed = true;
  }

  if (opt.oldHtml) {
    const old = await loadPage(opt.oldHtml, null);
    const oldMap = blockMap(old.dom.window.document);
    let missing = 0, changed = 0;
    oldMap.forEach((v, k) => {
      if (!curMap.has(k)) { missing++; if (missing <= 5) console.log('  ✗ 缺失块 ' + k); }
      else if (curMap.get(k) !== v) { changed++; if (changed <= 5) console.log('  ✗ 文本改动 ' + k); }
    });
    const added = [...curMap.keys()].filter((k) => !oldMap.has(k));
    console.log('旧文件：' + opt.oldHtml);
    console.log('  旧块 ' + oldMap.size + ' 个 → 缺失 ' + missing + ' / 文本改动 ' + changed + ' / 新增 ' + added.length
      + (added.length ? '（' + added.slice(0, 8).join(', ') + (added.length > 8 ? ' …' : '') + '）' : ''));
    if (missing || changed) failed = true;
  }

  if (annObj) {
    const anns = annObj.annotations || [];
    const gids = new Set(anns.map((a) => a.groupId || a.id));
    const rendered = doc.querySelectorAll('.ann').length;
    let items = 0, orphans = 0;
    const fab = doc.getElementById('ann-fab');
    if (fab) {
      fab.click();
      const dr = doc.getElementById('ann-drawer');
      items = dr ? dr.querySelectorAll('.dr-item').length : 0;
      orphans = dr ? dr.querySelectorAll('.dr-item.orphan').length : 0;
    }
    console.log('标注回归：' + opt.ann);
    console.log('  标注 ' + anns.length + ' 条 / 组 ' + gids.size + ' → 渲染 .ann ' + rendered + ' 个，抽屉条目 ' + items
      + '，orphan ' + orphans);
    if (orphans > 0) { console.log('  ✗ 有 ' + orphans + ' 组标注找不到原文（orphan）'); failed = true; }
    if (anns.length && rendered === 0) { console.log('  ✗ 一条标注都没有渲染出来'); failed = true; }
  }

  console.log(failed ? '结果：未通过 ✗' : '结果：通过 ✓');
  process.exit(failed ? 1 : 0);
})();
