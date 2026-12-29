[README.md](https://github.com/user-attachments/files/36963986/README.md)
# AnyDoc2Obsidian
把一个文件夹里的各种文档，一次性转成 Obsidian 能直接打开的 Markdown 笔记：
**保持原来的文件夹层级**，文档里的图片自动抽出来放进同级 `xxx_assets` 目录。

---

## 一、怎么用

### 图形界面（推荐）

1. 双击 `AnyDoc2Obsidian.exe`
2. **输入**：点「选文件夹」，选你要转的那个文件夹（也可以点「选文件」只转一个文件）
3. **输出**：会自动填一个 `原文件夹名_obsidian`，也可以自己选
4. 点「开始转换」，下面会实时显示每个文件的转换结果
5. 转完后点「打开输出目录」，或者在 Obsidian 里「打开文件夹作为仓库」选中它

> 也可以直接把文件夹**拖到 exe 图标上**，路径会自动填好。

### 悬浮版（常驻桌面）

另外还有一个 `Obsidian转换工具-悬浮版.exe`，功能和上面一样，但会**常驻桌面**：

- 桌面右下角有个蓝色「转」字悬浮球，可以拖到任意位置
- 点主窗口右上角的 X，或点「收起到悬浮球」→ 主窗口收起，只留悬浮球
- 点一下悬浮球 → 主窗口回来
- 右键悬浮球 → 打开窗口 / 选择文件夹 / 退出
- 主窗口还能点「紧凑窗口」缩成一条窄窄的小窗，方便贴着桌面角落用

> 两个版本互相独立，用哪个都行；悬浮版更适合想让它一直挂在桌面、随手丢个文件夹进去的场景。

### 命令行（批量 / 定时任务用）

```bat
AnyDoc2Obsidian.exe --in "D:\资料" --out "D:\我的仓库\资料"
```

| 参数 | 说明 |
| --- | --- |
| `-i, --in` | 输入文件或文件夹（必填） |
| `-o, --out` | 输出文件夹（必填） |
| `--no-recursive` | 只转当前这一层，不进子文件夹 |
| `--no-overwrite` | 遇到同名文件不覆盖，直接跳过 |
| `--quiet` | 只打印最后汇总 |
| `--list-formats` | 列出支持的格式 |

### 设置（开机自启动等）

点主窗口右上角的「**设置**」按钮，可以调整：

| 设置项 | 说明 |
| --- | --- |
| 开机自动启动 | 勾选后开机自动运行本工具（写入注册表启动项） |
| 自启动后直接收起到悬浮球 | 仅悬浮版有；勾选后开机只出悬浮球，不弹主窗口 |
| 默认包含子文件夹 | 每次打开时的初始勾选状态 |
| 默认覆盖同名文件 | 每次打开时的初始勾选状态 |

> 设置保存在 `%APPDATA%\AnyDoc2Obsidian\config.json`，开机自启动写在注册表的当前用户启动项里，都是本机单用户生效。

---

## 二、支持哪些格式

| 类型 | 扩展名 | 说明 |
| --- | --- | --- |
| PDF | `.pdf` | 抽取文字 + 图片，按字号识别标题 |
| Word | `.docx` | 标题、列表、表格、图片都会保留 |
| Word（旧版） | `.doc` | 需要本机装了 Office 或 WPS |
| Excel | `.xlsx` | 每个工作表转成一张 Markdown 表格 |
| Excel（旧版） | `.xls` | 需要本机装了 Office 或 WPS |
| PPT | `.pptx` | 每页一节，含图片和演讲备注 |
| PPT（旧版） | `.ppt` | 需要本机装了 Office 或 WPS |
| 网页 | `.html` `.htm` `.xhtml` | 正文、链接、表格、代码块 |
| 电子书 | `.epub` | 按章节顺序合并成一个 md |
| 纯文本 | `.txt` `.log` `.json` `.xml` | 原样转成 md |
| Markdown | `.md` `.markdown` | 直接复制过去 |
| 表格数据 | `.csv` `.tsv` | 转成 Markdown 表格 |
| 富文本 | `.rtf` | 抽出纯文字 |
| OpenDocument | `.odt` | 段落和标题 |
| 图片 | `.png` `.jpg` `.gif` `.webp` `.svg` 等 | 原样复制，保持目录 |

其它格式会被跳过（不算失败）。

---

## 三、输出长什么样

输入：

```
D:\资料\
├── 周报.docx
├── 报告.pdf
└── 2025\
    └── 总结.docx
```

输出：

```
D:\资料_obsidian\
├── 周报.md
├── 周报_assets\
│   └── img_0001.png
├── 报告.md
├── 报告_assets\
│   └── p1_img_0001.png
└── 2025\
    └── 总结.md
```

笔记里的图片用相对路径引用（`周报_assets/img_0001.png`），
所以**把整个输出文件夹作为一个仓库打开**，图片就能正常显示；
单独把 md 文件拷走会丢图，这点要注意。

---

## 四、常见问题

**扫描版 PDF 转出来是空的？**
扫描件里没有文字层，只有图片。本工具不做 OCR，转出来会只有页面图片。
需要文字的话，先用别的工具 OCR 一遍再转。

**GitHub 上的 Markdown 表格为什么没对齐？**
Markdown 表格本来就只是文本，Obsidian 渲染时会自动对齐。

**链接为什么是 `[文字](网址)` 而不是 `[[双链]]`？**
文档里的链接大多是外部网址，用标准 Markdown 链接在 Obsidian 里同样能点开。
转进来的笔记之间没有建立双链关系，需要的话自己在 Obsidian 里补。

**转换失败了怎么办？**
窗口下方日志会写「[失败] 文件名：原因」。常见原因：
- `.doc/.xls/.ppt` 需要 Office 或 WPS 才能读
- PDF 有密码
- 文件正被别的程序占用

**会不会改动原文件？**
不会。只读取原文件，所有输出都写到你指定的输出文件夹。

---

## 五、开发者备注

```
ObsidianConverter/
├── main.py              # 入口（GUI / CLI 分流）—— 原版
├── main_float.py        # 入口 —— 悬浮版
├── app/
│   ├── converter.py     # 转换核心
│   ├── gui.py           # tkinter 界面（含紧凑模式、收起/恢复）
│   ├── float_ball.py    # 桌面悬浮球 + 悬浮版组装
│   └── cli.py           # 命令行
├── tests/
│   ├── make_samples.py  # 生成测试样本
│   └── samples/         # 样本
├── build.ps1            # 打包原版
└── build_float.ps1      # 打包悬浮版
```

从源码运行：

```bat
python -m pip install pymupdf mammoth markdownify beautifulsoup4 ebooklib ^
    openpyxl python-pptx odfpy striprtf
python main.py                    :: 原版界面
python main_float.py              :: 悬浮版界面
python main.py --in A --out B     :: 命令行
```

重新打包：

```bat
powershell -ExecutionPolicy Bypass -File build.ps1        :: 原版
powershell -ExecutionPolicy Bypass -File build_float.ps1  :: 悬浮版
```
