AtlanYuey-Sans 字体包

文件夹
  static\     静态字体，九个字重（Thin 到 Black）。日常使用、做字幕请装这些。
  variable\   可变字体，字重 100–900 可连续调节。名称带 "Variable"，可以和静态字体同时安装。
  OFL.txt     许可证（SIL Open Font License 1.1）

安装（Windows）
  1. 先关闭 Office、浏览器、设计软件等正在使用字体的程序。
  2. 如果装过旧版或测试版：双击 uninstall-atlanyuey-fonts.bat。
     它会列出所有 AtlanYuey 开头的字体，输入 Y 回车后删除。
     删除"所有用户"范围的字体时会弹出管理员权限确认。
     仍被占用的文件会在重启后删除，所以卸载后请重启一次电脑。
  3. 双击 install-atlanyuey-fonts.bat，安装本文件夹（含子文件夹）里的全部字体。
     默认只给当前用户安装，不需要管理员权限。
     想给所有用户安装：在 PowerShell 里运行
       powershell -ExecutionPolicy Bypass -File install-atlanyuey-fonts.ps1 -AllUsers
  不想装可变字体的话，安装前删掉 variable 文件夹即可。

字体名称
  AtlanYuey-Sans                简体中文（默认）
  AtlanYuey-Sans TC / HK        繁体中文（台湾 / 香港）
  AtlanYuey-Sans JP / KR        日文 / 韩文
  AtlanYuey-Sans Rounded ...    对应的圆体
  在 Word 里选 "AtlanYuey-Sans" 再按加粗得到 Bold；其他字重显示为
  "AtlanYuey-Sans Medium" 等单独的名字。

项目主页：https://github.com/AtlanYuey/AY-Fonts
