#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从 Chrome / Edge 的 Local Storage（LevelDB）里读出页面上留下的标注数据。

用法:
    python3 read_chrome_annotations.py [--dir <leveldb 目录>] [--key <键名子串>] [--out ann.json] [--list]

默认目录（macOS）:
    ~/Library/Application Support/Google/Chrome/Default/Local Storage/leveldb
    ~/Library/Application Support/Microsoft Edge/Default/Local Storage/leveldb

说明:
    - 取标注的优先顺序：① 本地保存服务（<HTML目录>/标注保存服务/data/annotations.json，
      或 curl http://127.0.0.1:51803/api/annotations，最新）；② 页面右下角「标注」抽屉
      点「导出 JSON」；③ 本脚本（最后手段，用于确认浏览器 LevelDB 里到底存了什么）。
    - 只读，不修改任何文件。若浏览器正在运行，最新的写入可能还在 .log 里，脚本按
      LevelDB 的 WAL 记录格式（32KB block + 7 字节记录头 + WriteBatch）解析，
      解析不到时退化为原始字节扫描（UTF-16LE 的 JSON）。
"""
import glob
import json
import os
import re
import struct
import sys

DEFAULT_DIRS = [
    os.path.expanduser("~/Library/Application Support/Google/Chrome/Default/Local Storage/leveldb"),
    os.path.expanduser("~/Library/Application Support/Google/Chrome/Profile 1/Local Storage/leveldb"),
    os.path.expanduser("~/Library/Application Support/Microsoft Edge/Default/Local Storage/leveldb"),
    os.path.expanduser("~/Library/Application Support/Google/Chrome/Default/Local Storage/leveldb"),
]
BLOCK = 32768
HEADER = 7


def read_varint(buf, i):
    shift = 0
    val = 0
    while i < len(buf):
        b = buf[i]
        i += 1
        val |= (b & 0x7F) << shift
        if not (b & 0x80):
            break
        shift += 7
    return val, i


def iter_log_records(path):
    """按 LevelDB WAL 记录格式产出完整 record 的 payload。"""
    data = open(path, "rb").read()
    pos = 0
    pending = b""
    n = len(data)
    while pos + HEADER <= n:
        block_off = pos % BLOCK
        if BLOCK - block_off < HEADER:          # 跳到下一个 block
            pos += BLOCK - block_off
            continue
        _crc, length, rtype = struct.unpack("<IHB", data[pos:pos + HEADER])
        pos += HEADER
        if rtype == 0 and length == 0:          # 预分配的零填充
            pos += BLOCK - (pos % BLOCK) if pos % BLOCK else BLOCK
            continue
        payload = data[pos:pos + length]
        pos += length
        if rtype == 1:                          # FULL
            pending = b""
            yield payload
        elif rtype == 2:                        # FIRST
            pending = payload
        elif rtype == 3:                        # MIDDLE
            pending += payload
        elif rtype == 4:                        # LAST
            pending += payload
            yield pending
            pending = b""


def parse_write_batch(batch):
    """产出 (key, value|None) —— WriteBatch: seq(8) count(4) 后跟若干条 tag(1)+key+[value]。"""
    if len(batch) < 12:
        return
    count = struct.unpack("<I", batch[8:12])[0]
    i = 12
    for _ in range(count):
        if i >= len(batch):
            return
        tag = batch[i]
        i += 1
        klen, i = read_varint(batch, i)
        key = batch[i:i + klen]
        i += klen
        val = None
        if tag == 1:
            vlen, i = read_varint(batch, i)
            val = batch[i:i + vlen]
            i += vlen
        yield key, val


def decode_value(raw):
    if raw is None:
        return None
    try:
        if raw[:1] == b"\x00":
            return raw[1:].decode("utf-16-le", "ignore")
        if raw[:1] == b"\x01":
            return raw[1:].decode("latin-1", "ignore")
        return raw.decode("utf-8", "ignore")
    except Exception:  # noqa: BLE001
        return None


def scan_logs(ldb_dir, key_sub):
    """主路径：解析 .log 里的 WriteBatch，按写入顺序取最后一次赋值。"""
    found = {}
    files = sorted(glob.glob(os.path.join(ldb_dir, "*.log")), key=os.path.getmtime)
    for f in files:
        try:
            for rec in iter_log_records(f):
                for k, v in parse_write_batch(rec):
                    ks = k.decode("latin-1", "ignore")
                    if key_sub in ks:
                        found[ks] = (decode_value(v), f)
        except Exception:  # noqa: BLE001
            continue
    return found


def scan_raw(ldb_dir):
    """兜底：在 .log/.ldb 里直接找 UTF-16LE 的 JSON 对象（以 "annotations" 为特征）。"""
    cands = []
    files = glob.glob(os.path.join(ldb_dir, "*"))
    files.sort(key=os.path.getmtime, reverse=True)
    for f in files:
        if not re.search(r"\.(log|ldb|sst)$", f):
            continue
        data = open(f, "rb").read()
        for m in re.finditer(b"\x00\x7b\x00\x22|\x7b\x22", data):
            start = m.start()
            try:
                tail = data[start:start + 4 * 1024 * 1024].decode("utf-16-le", "ignore")
            except Exception:  # noqa: BLE001
                continue
            idx = tail.find("{")
            if idx < 0:
                continue
            depth, in_str, esc, end = 0, False, False, -1
            for j in range(idx, min(len(tail), 2 * 1024 * 1024)):
                ch = tail[j]
                if in_str:
                    if esc:
                        esc = False
                    elif ch == "\\":
                        esc = True
                    elif ch == '"':
                        in_str = False
                else:
                    if ch == '"':
                        in_str = True
                    elif ch == "{":
                        depth += 1
                    elif ch == "}":
                        depth -= 1
                        if depth == 0:
                            end = j + 1
                            break
            if end < 0:
                continue
            try:
                obj = json.loads(tail[idx:end])
            except Exception:  # noqa: BLE001
                continue
            if isinstance(obj, dict) and "annotations" in obj:
                cands.append((os.path.getmtime(f), f, obj))
    return cands


def main():
    argv = sys.argv[1:]
    ldb_dir, key_sub, out = None, "annotations-v", None
    for i, a in enumerate(argv):
        if a == "--dir" and i + 1 < len(argv):
            ldb_dir = argv[i + 1]
        if a == "--key" and i + 1 < len(argv):
            key_sub = argv[i + 1]
        if a == "--out" and i + 1 < len(argv):
            out = argv[i + 1]
    if not ldb_dir:
        for d in DEFAULT_DIRS:
            if os.path.isdir(d):
                ldb_dir = d
                break
    if not ldb_dir or not os.path.isdir(ldb_dir):
        print("找不到 leveldb 目录，请用 --dir 指定（Chrome: ~/Library/Application Support/Google/Chrome/Default/Local Storage/leveldb）")
        sys.exit(1)

    found = scan_logs(ldb_dir, key_sub)
    data, src = None, None
    if found:
        k, (v, f) = list(found.items())[-1]
        try:
            data = json.loads(v)
            src = "WAL 解析：%s ← key=%s" % (os.path.basename(f), k[:80])
        except Exception:  # noqa: BLE001
            data = None
    if data is None:
        cands = scan_raw(ldb_dir)
        if cands:
            mt, f, obj = cands[0]
            data, src = obj, "原始字节扫描：%s" % os.path.basename(f)
    if data is None:
        print("没找到标注数据（可能该浏览器里没有打开过这份页面，或已被清空）。")
        sys.exit(1)

    anns = data.get("annotations", [])
    notes = data.get("notes", {})
    if "--list" in argv:
        print("来源：%s" % src)
        print("annotations=%d notes=%d seq=%s" % (len(anns), len(notes), data.get("seq")))
        for a in anns:
            t = a.get("noteId") and notes.get(a["noteId"], {}).get("text", "") or ""
            print("- [%s] %s @%s[%d:%d] %r %s" % (
                a.get("type"), a.get("bid"), a.get("bid"), a.get("start", -1), a.get("end", -1),
                (a.get("quote") or "")[:24], ("备注: " + t[:60]) if t else ""))
    if out:
        open(out, "w", encoding="utf-8").write(json.dumps(data, ensure_ascii=False, indent=1))
        print("已写入 %s（%d 条标注 / %d 条备注）" % (out, len(anns), len(notes)))
    elif "--list" not in argv:
        print(json.dumps(data, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
