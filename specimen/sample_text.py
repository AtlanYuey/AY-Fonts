"""Sample texts shared by the specimen page and the rounded test subset."""

UI = [
    "设置 · 通知 · 账户与安全",
    "已下载 1,024 个文件（共 2.5 GB）",
    "下午 12:30　剩余 08:45　进度 67%",
    "搜索 Search　确定　取消　Il1 O0",
]

LONG = (
    "字体是文字的衣服。一款好的界面字体，要让 Il1、O0 这样容易混淆的字符一眼就能分清，"
    "也要让 2026 年 12 月 19 日、¥1,280.00 这样的数字整齐对齐。AtlanYuey-Sans 以 Inter 为西文骨架，"
    "以思源黑体为汉字基础，在中西文混排时保持相同的笔画粗细、字高与视觉重心，"
    "让长时间阅读的眼睛少一点疲劳。The quick brown fox jumps over the lazy dog — "
    "illegal Ill-1 figures: 0123456789."
)

SUBTITLES = [
    "我们明天 7:30 在 Gate 12 见，别迟到。",
    "Il1 这三个字符，你现在分得清吗？",
]

ROUND_EXTRA = "永国圆体黑字幕阅读界面体验"


def all_chars():
    text = "".join(UI) + LONG + "".join(SUBTITLES) + ROUND_EXTRA
    ascii_ = "".join(chr(c) for c in range(0x20, 0x7F))
    return sorted(set(text + ascii_))


if __name__ == "__main__":
    print("".join(all_chars()))
