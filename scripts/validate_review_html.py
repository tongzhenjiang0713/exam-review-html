#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""校验「复习 HTML 讲义」的结构完整性。

用法:
    python3 validate_review_html.py <file.html> [--strict]

检查项:
    [E] 结构标签闭合、section id 连续唯一、目录链接有对应 section、data-bid 不重复、
        details 必须有 summary、figure 必须有 figcaption、svg 必须有 viewBox、
        标注脚本关键符号存在（collectBlocks / ann-fab / *-annotations-v1）、
        内嵌标注快照 ml-ann-seed 是合法 JSON、接入自动保存时关键符号齐全
    [W] 行内标签闭合、模板占位符 {{...}} 残留、某些 section 缺练习块、section 缺 h2、
        缺少内嵌快照 / 未接入本地保存服务（仅浏览器 localStorage）
退出码 0=通过（仅有警告），1=有错误。
"""
import json
import os
import re
import sys
from collections import Counter

STRUCT_TAGS = ["section", "div", "table", "tr", "td", "th", "ul", "ol", "li", "p",
               "h2", "h3", "h4", "details", "summary", "figure", "figcaption", "svg", "span"]
INLINE_TAGS = ["b", "strong", "i", "em", "sub", "sup", "s", "u", "code", "a"]


def strip_noise(html: str) -> str:
    """去掉 style / script / 注释，避免误统计。"""
    html = re.sub(r"<script\b.*?</script>", "", html, flags=re.S | re.I)
    html = re.sub(r"<style\b.*?</style>", "", html, flags=re.S | re.I)
    html = re.sub(r"<!--.*?-->", "", html, flags=re.S)
    return html


def count_tag(html: str, tag: str):
    opens = len(re.findall(r"<%s(?=[\s>/])" % tag, html, flags=re.I))
    opens -= len(re.findall(r"<%s\s*/>" % tag, html, flags=re.I))  # 自闭合
    closes = len(re.findall(r"</%s\s*>" % tag, html, flags=re.I))
    return opens, closes


def main():
    if len(sys.argv) < 2:
        print("用法: python3 validate_review_html.py <file.html> [--strict]")
        sys.exit(2)
    path = sys.argv[1]
    html = open(path, encoding="utf-8").read()
    body = strip_noise(html)
    errors, warns, infos = [], [], []

    # 1. 标签闭合
    for tag in STRUCT_TAGS:
        o, c = count_tag(body, tag)
        if o != c:
            errors.append("标签不闭合 <%s>：开 %d / 闭 %d" % (tag, o, c))
    for tag in INLINE_TAGS:
        o, c = count_tag(body, tag)
        if o != c:
            warns.append("行内标签不闭合 <%s>：开 %d / 闭 %d（检查是否误写或漏闭合）" % (tag, o, c))

    # 2. section 与目录
    ids = re.findall(r'<section[^>]*\bid="(s\d+)"', body)
    if not ids:
        errors.append("没有找到 <section class=\"card\" id=\"sN\"> 结构")
    dup = [k for k, v in Counter(ids).items() if v > 1]
    if dup:
        errors.append("section id 重复：%s" % dup)
    nums = [int(x[1:]) for x in ids]
    if nums and nums != list(range(len(nums))):
        warns.append("section 编号不连续：%s（建议 s0…sN 连续）" % nums)
    hrefs = re.findall(r'<a[^>]*href="#(s\d+)"', body)
    missing = [h for h in hrefs if h not in ids]
    if missing:
        errors.append("目录链接指向不存在的 section：%s" % missing)
    no_toc = [i for i in ids if i not in hrefs]
    if no_toc:
        warns.append("这些 section 没出现在目录里：%s" % no_toc)

    # 3. 每个 section 是否有 h2 / 练习
    for m in re.finditer(r'<section[^>]*\bid="(s\d+)"[^>]*>(.*?)</section>', body, flags=re.S):
        sid, seg = m.group(1), m.group(2)
        if "<h2" not in seg:
            warns.append("%s 没有 <h2> 章标题" % sid)
        if 'class="practice"' not in seg:
            infos.append("%s 没有配套练习（若为考频/答案/速记等辅助章可忽略）" % sid)

    # 4. 块锚点
    bids = re.findall(r'data-bid="([^"]+)"', body)
    dup_b = [k for k, v in Counter(bids).items() if v > 1]
    if dup_b:
        errors.append("data-bid 重复：%s" % dup_b[:10])

    # 5. details / figure / svg
    for m in re.finditer(r"<details\b[^>]*>(.*?)</details>", body, flags=re.S):
        if "<summary" not in m.group(1):
            errors.append("有 <details> 缺少 <summary>（折叠后无标题）")
            break
    figs = re.findall(r"<figure\b[^>]*>(.*?)</figure>", body, flags=re.S)
    for i, f in enumerate(figs, 1):
        if "<figcaption" not in f:
            warns.append("第 %d 个 figure 缺 figcaption" % i)
        for svg in re.findall(r"<svg\b[^>]*>", f):
            if "viewBox" not in svg:
                errors.append("第 %d 个 figure 的 svg 缺 viewBox" % i)
    for svg in re.findall(r"<svg\b[^>]*>", body):
        if "viewBox" not in svg:
            errors.append("存在缺 viewBox 的 svg")
        if "role=" not in svg:
            warns.append("存在没有 role=\"img\" 的 svg（无障碍提示）")

    # 6. 标注系统关键符号
    if "collectBlocks" not in html:
        errors.append("缺少标注脚本（未找到 collectBlocks）")
    if not re.search(r"['\"][\w-]*annotations-v\d+['\"]", html):
        warns.append("未找到 localStorage 的 *-annotations-vN 键名")
    if "ann-fab" not in html:
        warns.append("未找到悬浮标注按钮 ann-fab（抽屉入口）")

    # 6b. 内嵌标注快照 + 本地保存服务（自动保存）
    seed_count = None
    seed_notes = None
    m_seed = re.search(r'<script type="application/json" id="ml-ann-seed">(.*?)</script>', html, re.S)
    if m_seed:
        try:
            seed_obj = json.loads(m_seed.group(1))
            if (not isinstance(seed_obj, dict) or not isinstance(seed_obj.get("annotations"), list)
                    or not isinstance(seed_obj.get("notes"), dict)):
                errors.append("内嵌标注快照 ml-ann-seed 结构不对：需要 annotations 数组与 notes 对象")
            else:
                seed_count = len(seed_obj["annotations"])
                seed_notes = len(seed_obj["notes"])
                infos.append("内嵌标注快照：%d 条标注 / %d 条备注（seq=%s）"
                             % (seed_count, seed_notes, seed_obj.get("seq")))
        except Exception as e:  # noqa: BLE001
            errors.append("内嵌标注快照 ml-ann-seed 不是合法 JSON：%s" % e)
    else:
        warns.append("未找到内嵌标注快照 ml-ann-seed（换端口 / 换浏览器时无法自动恢复旧标注）")

    if "SAVE_URL" in html:
        for sym in ("saveInfo", "ann-save", "save-panel", "syncWithServer", "sendBeacon"):
            if sym not in html:
                errors.append("已接入自动保存但缺少关键符号：%s" % sym)
        if "mlannot://" not in html:
            warns.append("保存状态面板缺少 mlannot:// 双击入口（未连接时无法双击打开启动文件）")
        svc_py = os.path.join(os.path.dirname(os.path.abspath(path)), "标注保存服务", "annot_server.py")
        if os.path.exists(svc_py):
            infos.append("已部署本地保存服务：标注保存服务/annot_server.py（127.0.0.1:51803）")
        else:
            infos.append("未发现 标注保存服务/annot_server.py（部署脚本：scripts/setup_annot_service.py）")
    else:
        warns.append("未接入本地保存服务（仅浏览器 localStorage 持久化；部署见 references/html-conventions.md 第 6 节）")

    # 7. 占位符残留
    ph = sorted(set(re.findall(r"\{\{[^}]{1,40}\}\}", body)))
    if ph:
        warns.append("模板占位符未替换：%s%s" % (ph[:6], " …共 %d 处" % len(ph) if len(ph) > 6 else ""))

    # 统计
    stat = {
        "字符数": len(html),
        "section": len(ids),
        "h2": len(re.findall(r"<h2", body)),
        "h3": len(re.findall(r"<h3", body)),
        "h4": len(re.findall(r"<h4", body)),
        "练习块": body.count('class="practice"'),
        "折叠答案": len(re.findall(r"<details", body)),
        "提示框": len(re.findall(r'class="box', body)),
        "表格": len(re.findall(r"<table", body)),
        "插图": len(figs),
        "标注快照": ("%d 条" % seed_count) if seed_count is not None else "无",
    }
    print("== %s ==" % path)
    print("统计: " + " / ".join("%s %s" % (k, v) for k, v in stat.items()))
    for i in infos:
        print("  信息  " + i)
    for w in warns:
        print("  警告  " + w)
    for e in errors:
        print("  错误  " + e)
    if errors:
        print("结果: 未通过（%d 个错误，%d 个警告）" % (len(errors), len(warns)))
        sys.exit(1)
    print("结果: 通过（%d 个警告）" % len(warns))
    if "--strict" in sys.argv and warns:
        sys.exit(1)


if __name__ == "__main__":
    main()
