AtlanYuey Sans {VERSION}：以 Inter 为西文、思源黑体（Noto Sans CJK）为汉字的界面与阅读字体，另有以黑体为底的圆体 AtlanYuey Sans R。

## 下载哪个

不确定就下载 **`AtlanYuey-Sans-Complete-{VERSION}.zip`**：里面是全部字体，解压后双击 `install.bat`，选要装的地区和字体就行，每一步直接回车是推荐选项（简体、黑体和圆体、所有用户）。

| 文件 | 内容 |
|---|---|
| `AtlanYuey-Sans-Complete-{VERSION}.zip` | 全部：黑体和圆体，五个地区，安装时选择 |
| `AtlanYuey-Sans-All-{VERSION}.zip` | 黑体，五个地区 |
| `AtlanYuey-Sans-R-All-{VERSION}.zip` | 圆体，五个地区 |
| `AtlanYuey-Sans-SC-{VERSION}.zip` / `AtlanYuey-Sans-R-SC-{VERSION}.zip` | 简体中文，黑体 / 圆体 |
| `AtlanYuey-Sans-TC-{VERSION}.zip` / `AtlanYuey-Sans-R-TC-{VERSION}.zip` | 繁体中文（台湾） |
| `AtlanYuey-Sans-HK-{VERSION}.zip` / `AtlanYuey-Sans-R-HK-{VERSION}.zip` | 繁体中文（香港） |
| `AtlanYuey-Sans-JP-{VERSION}.zip` / `AtlanYuey-Sans-R-JP-{VERSION}.zip` | 日文 |
| `AtlanYuey-Sans-KR-{VERSION}.zip` / `AtlanYuey-Sans-R-KR-{VERSION}.zip` | 韩文 |

字体名称是 `AtlanYuey Sans SC`、`AtlanYuey Sans R SC`、`AtlanYuey Sans TC` 这样，地区代码在最后；可变字体名称后面再加 `Variable`。

简体版（SC）覆盖 GB2312、GBK、通用规范汉字表 8105 字和 Big5，繁体字、日文假名也能显示，中日韩混排时优先用简体版。韩文字母只有 KR 版有。每个地区的文件夹里有：

- `static/`：Thin 到 Black 共 9 个字重
- `variable/`：可变字体（一个文件包含所有字重，主要给网页和设计软件用）

压缩包最外层是 `install.bat`、`OFL.txt`（许可证）和 `README.txt`。

## 字形

- g 单层，a 双层。
- I 是无衬线竖线，l 带尾，两者可区分。
- 数字等宽（0.600 em），`pnum` 可切回比例数字。
- 1 用弯旗写法、没有底横；6、9 开口；4 封口；3 圆顶。`cv01`、`cv03`、`cv04` 可换回直旗 1 和封口 6、9。
- 汉字字面比思源黑体略收紧。中西文标点按上下文自动切换。

## 清晰度

- 静态字体的西文用 ttfautohint 做了 hinting，Windows 小字号下更清楚。
- 汉字不加 hinting，与思源原版一致。
- 可变字体不带 hinting。替换系统字体或在小字号下使用时，建议安装静态字体。

## 安装（Windows）

1. 关闭正在使用字体的程序。装过旧版本的话，先在 设置 → 个性化 → 字体 里卸载旧版本并重启。
2. 解压，双击 `install.bat`，依次选择：地区（可多选）、黑体 / 圆体、是否加装可变字体、装给所有用户还是当前用户。直接回车就是推荐选项。包里只有一种可选的问题会自动跳过。
3. 选"所有用户"时会弹出管理员权限确认，点"是"。

也可以不用 `install.bat`：打开 `static` 文件夹全选，右键"为所有用户安装"。

安装程序还没有在真实的 Windows 上运行过（只在 PowerShell 7 里检查过语法和选择逻辑）。

## 许可

SIL Open Font License 1.1。"AtlanYuey" 是保留字体名：修改后再发布的版本需要换一个名字。上游：Inter © The Inter Project Authors；Source Han Sans / Noto Sans CJK © Adobe。
