AtlanYuey Sans 字体包

安装（Windows）
  1. 先关闭 Office、浏览器、设计软件等正在使用字体的程序。
  2. 装过旧版本的话，先在 设置 → 个性化 → 字体 里搜索 AtlanYuey，把旧版本卸载，然后重启电脑。
  3. 双击 install.bat，按提示选择：
       地区      简体 / 繁体（台湾）/ 繁体（香港）/ 日文 / 韩文，可多选，也可全选
       字体      黑体、圆体，或两个都装
       可变字体  一般不需要
       装给谁    所有用户（推荐，会弹出管理员权限确认）或只给当前用户
     每一步直接按回车就是推荐的选项：简体、黑体和圆体、不装可变字体、所有用户。
     字体包里只有一种可选的问题会自动跳过。
  不想用 install.bat 的话：打开 static 文件夹，全选，右键（Windows 11 先点"显示更多选项"）
  选"为所有用户安装"。

装给所有用户还是当前用户
  所有用户：字体放进 C:\Windows\Fonts，所有程序都能看到，替换系统字体也需要这样装。
  当前用户：不需要管理员权限，但少数老程序、以管理员身份运行的程序看不到。

文件夹
  static\     静态字体，九个字重（Thin 到 Black）。日常使用、Office、字幕、替换系统字体用这些。
  variable\   可变字体：一个文件包含 100–900 之间的所有字重，主要给网页和设计软件用。
              名称带 "Variable"，可以和静态字体同时安装。
  合集包（All、Complete）里每个地区、每种字体各有一个文件夹，里面同样是 static 和 variable。

选哪个地区
  平时写简体中文，装简体（SC）就够了，繁体字、日文假名也能显示。其他地区的版本只在想要
  那个地区的汉字写法时才需要；韩文字母只有 KR 版有。字体里没有的字，Windows 会自动用
  系统字体补上。

字体名称
  AtlanYuey Sans SC                 简体中文
  AtlanYuey Sans TC / HK            繁体中文（台湾 / 香港）
  AtlanYuey Sans JP / KR            日文 / 韩文
  AtlanYuey Sans R SC ...           对应的圆体（R = Rounded）
  AtlanYuey Sans SC Variable ...    可变字体
  在 Word 里选 "AtlanYuey Sans SC" 再按加粗得到 Bold；其他字重显示为
  "AtlanYuey Sans SC Medium" 这样的单独名字。

项目主页：https://github.com/AtlanYuey/AY-Fonts
