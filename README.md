# exam-review-html

WorkBuddy 技能：把往年试卷 / 复习资料做成一份可离线打开的单文件 HTML 期末复习讲义。

## 功能

- 按考频排序的章节结构：考频分析、逐章知识点精讲（概念 → 原理/公式 → 常见考法 → 易混易错）
- 公式、表格与内嵌 SVG 插图
- 每章配套练习：原卷原题 + 同难度新编题，答案折叠
- 页面内标注系统：高亮 / 加粗 / 备注，支持导出 / 导入 JSON
- 标注三层持久化：浏览器 localStorage + 本地保存服务（`127.0.0.1:51803`）+ 内嵌快照 `#ml-ann-seed`
- 保存状态面板：未连接保存服务时可双击启动保存文件或打开保存位置（`mlannot://`）

## 目录结构

```
SKILL.md                              技能入口说明（触发条件、工作模式、资源清单、硬性要求）
assets/
  review-template.html                成品单文件 HTML 模板
  annot-server/
    annot_server.py                   本地标注保存服务（纯 stdlib）
    launcher.applescript              保存状态面板双击入口 applet 源码
references/
  content-playbook.md                 内容组织手册
  html-conventions.md                 页面结构 / 锚点 / 插图 / 自动保存 / 常见坑
scripts/
  setup_annot_service.py              一键部署本地保存服务
  refresh_seed.py                     刷新内嵌标注快照
  validate_review_html.py             结构校验
  check_annotation_regression.js      jsdom 标注回归检查
  pdf_dump.py                         PDF 逐页抽文本
  read_chrome_annotations.py          从 Chrome LevelDB 读取标注（备用）
```

## 安装

把本仓库内容复制到 WorkBuddy 技能目录：

```bash
cp -R . ~/.workbuddy-ai/skills/exam-review-html/
```

确保 `SKILL.md` 位于 `~/.workbuddy-ai/skills/exam-review-html/SKILL.md` 即可被识别。

## 使用

在 WorkBuddy 对话中直接说「帮我复习 XX 科目」「根据往年题梳理知识点」「去看我的备注然后回答我的疑问」等，技能会按 `SKILL.md` 的流程执行。

详细规范见 `SKILL.md`、`references/html-conventions.md` 与 `references/content-playbook.md`。
