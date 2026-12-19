#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""给一份复习讲义部署「本地标注保存服务」（实时自动保存 + 双击启动入口）。

用法:
    python3 setup_annot_service.py <HTML 所在目录> [--no-app] [--label com.mlannot.server] [--scheme mlannot]

做的事（幂等，可重复运行；不会覆盖已有 data/annotations.json）:
    1. 在 <目录>/标注保存服务/ 写入 annot_server.py（固定 127.0.0.1:51803）与
       启动标注保存服务.command、安装开机自启.command、卸载开机自启.command、<label>.plist；
    2. macOS 上用 osacompile 生成「标注保存服务.app」（处理 mlannot://start|reveal），
       并 lsregister 注册（--no-app 可跳过；app 用 path to me 定位自身目录，可整体移动）；
    3. 把该目录下 HTML 里的 `var SVC_DIR_DEFAULT = '';` 回填为服务目录绝对路径
       （file:// 打开时页面本来就能按同级目录推导，回填是为了 http 预览端口也能显示入口）。

部署后：
    - 双击「标注保存服务/启动标注保存服务.command」启动服务（或双击「标注保存服务.app」）；
    - 验证：curl http://127.0.0.1:51803/api/ping 应返回 {"ok": true, ...}；
    - 刷新内嵌标注快照：python3 refresh_seed.py <file.html>（默认读服务端 data/annotations.json）。
"""
import glob
import os
import plistlib
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ASSET = os.path.normpath(os.path.join(HERE, "..", "assets", "annot-server"))
LSREG = "/System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister"

START_CMD = """#!/bin/bash
# 双击本文件即可启动「标注保存服务」（固定端口 127.0.0.1:51803）。
# 启动后不要关闭这个终端窗口；按 Ctrl+C 停止。
cd "$(dirname "$0")" || exit 1
exec /usr/bin/python3 annot_server.py
"""

INSTALL_CMD = """#!/bin/bash
# 双击一次：把「标注保存服务」注册为登录自启（LaunchAgent）。
# 以后每次开机 / 重新登录，服务都会自动在后台运行，不用再手动双击启动。
# 提示：如果 launchctl 报 error 5，请在系统「终端」里双击运行本文件（不要从助手沙箱里跑）。
set -e
LABEL="__LABEL__"
DIR="$(cd "$(dirname "$0")" && pwd)"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
mkdir -p "$HOME/Library/LaunchAgents"
cp "$DIR/$LABEL.plist" "$PLIST"
pkill -f "annot_server.py" 2>/dev/null || true
sleep 0.5
launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true
launchctl bootstrap "gui/$(id -u)" "$PLIST"
sleep 1
if curl -s --max-time 3 http://127.0.0.1:51803/api/ping >/dev/null; then
  echo "✅ 已安装开机自启，服务正在运行。以后不用再手动启动了。"
else
  echo "⚠️ 已写入配置但服务没起来，请把本窗口截图发给助手排查。"
fi
echo "（按回车关闭本窗口）"
read -r _
"""

UNINSTALL_CMD = """#!/bin/bash
# 双击：取消开机自启并停止服务。
LABEL="__LABEL__"
launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true
rm -f "$HOME/Library/LaunchAgents/$LABEL.plist"
pkill -f "annot_server.py" 2>/dev/null || true
echo "已取消开机自启并停止服务。（已保存的标注不受影响）"
echo "（按回车关闭本窗口）"
read -r _
"""


def write_exec(path, text):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    os.chmod(path, 0o755)


def build_app(svc_dir, scheme, label):
    src = os.path.join(ASSET, "launcher.applescript")
    if not os.path.exists(src):
        print("  ! 缺少 assets/annot-server/launcher.applescript，跳过 app 构建")
        return False
    app = os.path.join(svc_dir, "标注保存服务.app")
    tmp_script = os.path.join(svc_dir, ".launcher.applescript")
    shutil.copyfile(src, tmp_script)
    try:
        if os.path.exists(app):
            shutil.rmtree(app)
        r = subprocess.run(["osacompile", "-o", app, tmp_script],
                           capture_output=True, text=True)
        if r.returncode != 0:
            print("  ! osacompile 失败：", (r.stderr or r.stdout).strip()[:200])
            return False
        info = os.path.join(app, "Contents", "Info.plist")
        d = plistlib.load(open(info, "rb"))
        d["CFBundleIdentifier"] = "com.mlannot.launcher"
        d["CFBundleName"] = "标注保存服务"
        d["CFBundleDisplayName"] = "标注保存服务"
        d["CFBundleURLTypes"] = [{"CFBundleURLName": "com.mlannot.launcher",
                                  "CFBundleURLSchemes": [scheme]}]
        d["LSUIElement"] = True
        plistlib.dump(d, open(info, "wb"))
    finally:
        if os.path.exists(tmp_script):
            os.remove(tmp_script)
    if os.path.exists(LSREG):
        subprocess.run([LSREG, "-f", "-R", app], capture_output=True)
        print("  ✓ 已生成并注册 标注保存服务.app（协议 %s://）" % scheme)
    else:
        print("  ✓ 已生成 标注保存服务.app（未找到 lsregister，请手动注册 URL 协议）")
    return True


def fill_html(html_dir, svc_dir):
    hits = 0
    for path in sorted(glob.glob(os.path.join(html_dir, "*.html")) + glob.glob(os.path.join(html_dir, "*.htm"))):
        try:
            s = open(path, encoding="utf-8").read()
        except Exception:
            continue
        changed = False
        for old in ("var SVC_DIR_DEFAULT = '';", 'var SVC_DIR_DEFAULT = "";',
                    "var SVC_DIR_DEFAULT = '{{保存服务目录}}';"):
            if old in s:
                s = s.replace(old, "var SVC_DIR_DEFAULT = '%s';" % svc_dir)
                changed = True
        if changed:
            open(path, "w", encoding="utf-8").write(s)
            hits += 1
            print("  ✓ 已回填 SVC_DIR_DEFAULT：%s" % os.path.basename(path))
    if not hits:
        print("  · 没有找到待回填的 SVC_DIR_DEFAULT（HTML 可能已是绝对路径或未接入保存服务）")


def main():
    argv = sys.argv[1:]
    pos, no_app, label, scheme = [], False, "com.mlannot.server", "mlannot"
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--no-app":
            no_app = True
        elif a in ("--label", "--scheme") and i + 1 < len(argv):
            if a == "--label":
                label = argv[i + 1]
            else:
                scheme = argv[i + 1]
            i += 1
        elif a in ("-h", "--help"):
            print(__doc__)
            sys.exit(0)
        elif not a.startswith("--"):
            pos.append(a)
        i += 1
    if not pos:
        print(__doc__)
        sys.exit(2)
    html_dir = os.path.abspath(pos[0])
    if not os.path.isdir(html_dir):
        print("目录不存在：%s" % html_dir)
        sys.exit(1)

    svc_dir = os.path.join(html_dir, "标注保存服务")
    os.makedirs(os.path.join(svc_dir, "data", "backups"), exist_ok=True)

    shutil.copyfile(os.path.join(ASSET, "annot_server.py"),
                    os.path.join(svc_dir, "annot_server.py"))
    os.chmod(os.path.join(svc_dir, "annot_server.py"), 0o755)
    write_exec(os.path.join(svc_dir, "启动标注保存服务.command"), START_CMD)
    write_exec(os.path.join(svc_dir, "安装开机自启.command"), INSTALL_CMD.replace("__LABEL__", label))
    write_exec(os.path.join(svc_dir, "卸载开机自启.command"), UNINSTALL_CMD.replace("__LABEL__", label))

    plist = {
        "Label": label,
        "ProgramArguments": ["/usr/bin/python3", os.path.join(svc_dir, "annot_server.py")],
        "WorkingDirectory": svc_dir,
        "RunAtLoad": True,
        "KeepAlive": True,
        "ThrottleInterval": 10,
        "StandardOutPath": os.path.join(svc_dir, "data", "server.log"),
        "StandardErrorPath": os.path.join(svc_dir, "data", "server.log"),
    }
    plistlib.dump(plist, open(os.path.join(svc_dir, label + ".plist"), "wb"))

    print("== 标注保存服务已部署到：%s ==" % svc_dir)
    if not no_app and sys.platform == "darwin":
        build_app(svc_dir, scheme, label)
    fill_html(html_dir, svc_dir)
    print("下一步：")
    print("  1) 双击 %s 启动服务（或双击 标注保存服务.app）" % os.path.join(svc_dir, "启动标注保存服务.command"))
    print("  2) 验证：curl -s http://127.0.0.1:51803/api/ping")
    print("  3) 用 http://127.0.0.1:51803/<文件名>.html 打开页面，或直接刷新预览；左下角徽标应显示 ✓ 已自动保存")
    print("  4) 需要开机自启时，在系统「终端」里双击 安装开机自启.command（不要从助手沙箱里跑）")
    print("  5) 刷新内嵌快照：python3 %s <file.html>" % os.path.join(HERE, "refresh_seed.py"))


if __name__ == "__main__":
    main()
