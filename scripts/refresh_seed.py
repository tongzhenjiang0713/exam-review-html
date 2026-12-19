#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把最新的标注数据写入 HTML 的「内嵌标注快照」<script id="ml-ann-seed">。

为什么需要它：localStorage 按来源（协议 + 主机 + 端口）隔离，换端口 / 换浏览器读不到旧标注；
预览面板页面的 localStorage 还可能不落盘。页面打开时如果当前来源没有数据（或比快照旧），
会自动用快照恢复。快照是静态的，用户新增标注后要重新跑本脚本刷新，才能带到新来源。

用法:
    python3 refresh_seed.py <file.html> [--from <annotations.json>] [--from-server URL]
                            [--check] [--dry-run]

数据源（优先级）:
    --from <path>       指定的标注 JSON（服务端 data/annotations.json 或导出的 JSON 均可）
    --from-server URL   从保存服务拉取（默认 http://127.0.0.1:51803/api/annotations）
    默认                同目录下「标注保存服务/data/annotations.json」

写入内容 = 源 JSON 去掉 serverSavedAt（保留 v / seq / savedAt / annotations / notes）。
--check 只比较不写入，快照与源一致时退出码 0，不一致时 1（适合放进收尾检查）。
"""
import datetime
import json
import os
import re
import sys
import urllib.request

SEED_RE = re.compile(r'(<script type="application/json" id="ml-ann-seed">)(.*?)(</script>)', re.S)
SCRIPT_RE = re.compile(r'(<script>\s*\(function\(\)\s*\{\s*[\'"]use strict[\'"];)', re.S)


def fmt_ts(ms):
    try:
        return datetime.datetime.fromtimestamp(int(ms) / 1000).strftime("%Y-%m-%d %H:%M:%S")
    except Exception:
        return "—"


def load_source(args, html_path):
    src = None
    for i, a in enumerate(args):
        if a == "--from" and i + 1 < len(args):
            src = ("file", args[i + 1])
        if a == "--from-server" and i + 1 < len(args):
            src = ("url", args[i + 1])
    if src is None:
        p = os.path.join(os.path.dirname(os.path.abspath(html_path)),
                         "标注保存服务", "data", "annotations.json")
        if not os.path.exists(p):
            print("找不到默认数据文件：%s\n请先启动保存服务并产生一次保存，或用 --from / --from-server 指定。"
                  % p)
            sys.exit(2)
        src = ("file", p)
    kind, target = src
    if kind == "file":
        with open(target, encoding="utf-8") as f:
            return json.load(f), target
    with urllib.request.urlopen(target, timeout=5) as r:
        if r.status == 204:
            print("保存服务里还没有数据（HTTP 204）")
            sys.exit(2)
        return json.loads(r.read().decode("utf-8")), target


def main():
    args = sys.argv[1:]
    if not args or args[0].startswith("--"):
        print(__doc__)
        sys.exit(2)
    html_path = args[0]
    data, src = load_source(args, html_path)
    if not isinstance(data, dict) or not isinstance(data.get("annotations"), list) \
            or not isinstance(data.get("notes"), dict):
        print("数据源结构不对：需要 dict，且包含 annotations 数组与 notes 对象")
        sys.exit(2)
    payload_obj = {k: v for k, v in data.items() if k != "serverSavedAt"}
    payload = json.dumps(payload_obj, ensure_ascii=False, separators=(",", ":"))
    payload = payload.replace("</", "<\\/")   # 避免提前闭合 </script>（JSON 里合法）

    html = open(html_path, encoding="utf-8").read()
    m = SEED_RE.search(html)
    if m:
        old = json.loads(m.group(2))
        old_txt = m.group(2)
        new_html = html[:m.start(2)] + payload + html[m.end(2):]
    else:
        old = None
        old_txt = None
        ins = SCRIPT_RE.search(html)
        if not ins:
            print("HTML 里既没有 ml-ann-seed 快照，也找不到标注脚本入口，无法插入")
            sys.exit(1)
        tag = ('<!-- 标注快照：localStorage 按来源隔离，换端口 / 换浏览器时自动恢复；'
               '用 scripts/refresh_seed.py 刷新 -->\n'
               '<script type="application/json" id="ml-ann-seed">' + payload + '</script>\n\n')
        new_html = html[:ins.start()] + tag + html[ins.start():]

    n_ann, n_note = len(payload_obj["annotations"]), len(payload_obj["notes"])
    print("数据源：%s" % src)
    print("  seq=%s savedAt=%s（%s）标注 %d 条 / 备注 %d 条"
          % (payload_obj.get("seq"), payload_obj.get("savedAt"),
             fmt_ts(payload_obj.get("savedAt")), n_ann, n_note))
    if old is not None:
        print("原快照：seq=%s savedAt=%s（%s）标注 %d 条 / 备注 %d 条"
              % (old.get("seq"), old.get("savedAt"), fmt_ts(old.get("savedAt")),
                 len(old.get("annotations", [])), len(old.get("notes", {}))))
    else:
        print("原快照：无（将插入到标注脚本之前）")

    same = (old_txt == payload)
    if "--check" in args:
        print("一致" if same else "不一致（需要刷新）")
        sys.exit(0 if same else 1)
    if "--dry-run" in args:
        print("dry-run：未写入（新快照 %d 字符）" % len(payload))
        return
    if same:
        print("快照已是最新，无需改动。")
        return
    open(html_path, "w", encoding="utf-8").write(new_html)
    print("已写入快照：%s（HTML %d → %d 字符）" % (html_path, len(html), len(new_html)))


if __name__ == "__main__":
    main()
