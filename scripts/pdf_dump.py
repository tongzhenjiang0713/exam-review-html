#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 PDF 逐页抽成文本，供梳理考点用。

用法:
    python3 pdf_dump.py <file.pdf> [--out text.md] [--max-pages N]

说明:
    - 依赖 pypdf（缺失时会提示安装命令）。
    - 扫描件（图片型 PDF）抽不出文字：脚本会提示改用「渲染成 PNG 再读图」的方式。
"""
import sys


def main():
    args = [a for a in sys.argv[1:]]
    if not args:
        print(__doc__)
        sys.exit(2)
    pdf = args[0]
    out = None
    max_pages = None
    for i, a in enumerate(args):
        if a == "--out" and i + 1 < len(args):
            out = args[i + 1]
        if a == "--max-pages" and i + 1 < len(args):
            max_pages = int(args[i + 1])

    try:
        from pypdf import PdfReader
    except ImportError:
        print("缺少 pypdf，请先执行: python3 -m pip install pypdf")
        sys.exit(1)

    reader = PdfReader(pdf)
    pages = reader.pages[:max_pages] if max_pages else reader.pages
    chunks, empty = [], 0
    for n, page in enumerate(pages, 1):
        try:
            text = (page.extract_text() or "").strip()
        except Exception as e:  # noqa: BLE001
            text = ""
            print("[warn] 第 %d 页抽取失败: %s" % (n, e), file=sys.stderr)
        if not text:
            empty += 1
        chunks.append("<!-- ===== page %d ===== -->\n%s" % (n, text))
    doc = "\n\n".join(chunks)
    if out:
        open(out, "w", encoding="utf-8").write(doc)
        print("已写入 %s（%d 页，%d 字符）" % (out, len(chunks), len(doc)))
    else:
        print(doc)
    if empty == len(chunks) or empty > len(chunks) * 0.5:
        print("\n[hint] 超过一半的页面没有抽到文字，可能是扫描件/图片型 PDF。"
              "改用渲染成 PNG 后逐页读图（如 workbuddy-pdf 的 -f png 模式），再人工整理考点。",
              file=sys.stderr)


if __name__ == "__main__":
    main()
