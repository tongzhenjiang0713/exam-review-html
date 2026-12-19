-- 标注保存服务.app（AppleScript applet）的处理脚本：
--   mlannot://start  → 打开同目录的「启动标注保存服务.command」（等同在访达双击，启动保存服务）
--   mlannot://reveal → 在访达中显示保存位置（open -R，文件已选中）
--   直接双击 app     → 等同 start
-- 注意：用 `path to me` 推导自身所在目录，所以整个「标注保存服务」文件夹可以整体移动。
--       不要直接 do shell script 去读写 Documents 里的文件（会被 TCC 拒绝），统一用 `open`。

on run
	my openStart()
	delay 0.2
	quit
end run

on open location theURL
	set u to theURL as text
	if u contains "reveal" then
		my revealInFinder()
	else
		my openStart()
	end if
	delay 0.2
	quit
end open location

on svcDir()
	set mePath to POSIX path of (path to me)
	if mePath ends with "/" then set mePath to text 1 thru -2 of mePath
	set parentDir to do shell script "dirname " & quoted form of mePath
	return parentDir
end svcDir

on openStart()
	set d to svcDir()
	do shell script "open " & quoted form of (d & "/启动标注保存服务.command")
end openStart

on revealInFinder()
	set d to svcDir()
	do shell script "open -R " & quoted form of (d & "/启动标注保存服务.command")
end revealInFinder
