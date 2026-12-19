#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""本地标注保存服务（只监听 127.0.0.1，不联网）。

用途：给复习讲义 HTML 的标注提供「实时自动保存」——页面每次标注变更后
250ms 防抖 POST 到这里，原子写入 data/annotations.json 并滚动备份。

接口：
  - GET  /api/annotations   读取最新标注 JSON（没有则 204）
  - POST /api/annotations   保存标注 JSON（校验 annotations 数组 + notes 对象）
  - GET  /api/ping          存活检查
  - 其余路径                静态文件服务（根目录 = 本目录的上一级，即 HTML 所在目录）

端口：固定 127.0.0.1:51803（页面里的 SAVE_URL 写死这个地址）；
      测试时可用环境变量 ANNOT_PORT 临时改端口。

目录约定（scripts/setup_annot_service.py 会自动生成）：
  <科目目录>/
    <科目>期末复习知识点精讲.html
    标注保存服务/
      annot_server.py            本文件
      启动标注保存服务.command   双击启动（前台运行，Ctrl+C 停止）
      安装开机自启.command / 卸载开机自启.command
      标注保存服务.app           AppleScript applet，处理 mlannot://start|reveal
      data/annotations.json      当前标注（含 serverSavedAt）
      data/backups/annotations-YYYYmmdd-HHMMSS.json（保留最近 80 份）
"""
import datetime
import json
import os
import sys
import threading
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

HOST = "127.0.0.1"
PORT = int(os.environ.get("ANNOT_PORT", "51803"))
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)          # HTML 所在目录
DATA = os.path.join(HERE, "data")
BACK = os.path.join(DATA, "backups")
CUR = os.path.join(DATA, "annotations.json")
MAX_BODY = 8 * 1024 * 1024
KEEP_BACKUPS = 80
LOCK = threading.Lock()


def atomic_write(path, data):
    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def save_payload(raw):
    obj = json.loads(raw.decode("utf-8"))
    if (not isinstance(obj, dict) or not isinstance(obj.get("annotations"), list)
            or not isinstance(obj.get("notes"), dict)):
        raise ValueError("payload 结构不对：需要 annotations 数组与 notes 对象")
    obj["serverSavedAt"] = int(time.time() * 1000)
    data = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    with LOCK:
        os.makedirs(BACK, exist_ok=True)
        atomic_write(CUR, data)
        ts = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
        atomic_write(os.path.join(BACK, "annotations-%s.json" % ts), data)
        files = sorted(f for f in os.listdir(BACK)
                       if f.startswith("annotations-") and f.endswith(".json"))
        for f in files[:-KEEP_BACKUPS]:
            try:
                os.remove(os.path.join(BACK, f))
            except OSError:
                pass
    return obj


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=ROOT, **k)

    def log_message(self, fmt, *args):
        sys.stderr.write("[%s] %s\n" % (time.strftime("%H:%M:%S"), fmt % args))
        sys.stderr.flush()

    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET,POST,OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Allow-Private-Network", "true")
        self.send_header("Access-Control-Max-Age", "600")

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def _json(self, code, obj):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self._cors()
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors()
        self.end_headers()

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path == "/api/ping":
            self._json(200, {"ok": True, "time": int(time.time() * 1000)})
            return
        if path == "/api/annotations":
            if not os.path.exists(CUR):
                self.send_response(204)
                self._cors()
                self.end_headers()
                return
            with LOCK:
                data = open(CUR, "rb").read()
            self.send_response(200)
            self._cors()
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        super().do_GET()

    def do_POST(self):
        path = self.path.split("?", 1)[0]
        if path != "/api/annotations":
            self._json(404, {"ok": False, "error": "not found"})
            return
        try:
            n = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            n = 0
        if n <= 0 or n > MAX_BODY:
            self._json(413, {"ok": False, "error": "bad length"})
            return
        raw = self.rfile.read(n)
        try:
            obj = save_payload(raw)
        except Exception as e:  # noqa: BLE001
            self._json(400, {"ok": False, "error": str(e)})
            return
        sys.stderr.write("[%s] 已保存：%d 条标注 / %d 条备注（%d 字节）\n" % (
            time.strftime("%H:%M:%S"), len(obj["annotations"]), len(obj["notes"]), len(raw)))
        sys.stderr.flush()
        self._json(200, {"ok": True, "savedAt": obj.get("savedAt"),
                         "serverSavedAt": obj["serverSavedAt"],
                         "count": len(obj["annotations"])})


def main():
    ThreadingHTTPServer.allow_reuse_address = True
    try:
        httpd = ThreadingHTTPServer((HOST, PORT), Handler)
    except OSError as e:
        sys.stderr.write("启动失败：端口 %d 被占用？%s\n" % (PORT, e))
        sys.exit(1)
    sys.stderr.write("标注保存服务已启动：http://%s:%d/\n" % (HOST, PORT))
    try:
        htmls = sorted(f for f in os.listdir(ROOT) if f.lower().endswith((".html", ".htm")))
    except OSError:
        htmls = []
    for h in htmls:
        sys.stderr.write("  - 页面地址：http://%s:%d/%s\n" % (HOST, PORT, h))
    sys.stderr.write("  - 数据文件：%s\n" % CUR)
    sys.stderr.write("按 Ctrl+C 停止。\n")
    sys.stderr.flush()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        sys.stderr.write("\n已停止。\n")


if __name__ == "__main__":
    main()
