# AnyDoc2Obsidian

> 把一整个文件夹里的各种文档，一次性转换成 Obsidian 能直接打开的 Markdown 笔记：**保持原有文件夹层级，文档里的图片自动抽到同级 `xxx_assets` 目录**，笔记用相对路径引用图片。

![Platform](https://img.shields.io/badge/platform-Windows-0078D4?style=flat-square)
![Python](https://img.shields.io/badge/python-3.9%2B-3776AB?style=flat-square)
![License](https://img.shields.io/badge/license-MIT-green?style=flat-square)
![Release](https://img.shields.io/badge/release-v1.1.0-4d7cfe?style=flat-square)

---

## ✨ 亮点

- **格式覆盖广**：PDF、Word、Excel、PPT、HTML、EPUB、TXT、Markdown、CSV/TSV、RTF、ODT、JSON/XML 以及常见图片格式，共 30+ 扩展名。
- **结构与图片都不丢**：完整保留目录树；图片自动抽出到 `文档名_assets/`，在 Obsidian 中以相对路径正常显示。
- **深色圆角界面（v1.1.0）**：统一深色主题、蓝色强调、圆角卡片、黄昏山景横幅、深色标题栏与自定义提示弹窗，视觉清爽统一。
- **三种使用方式**：桌面 GUI、常驻桌面的悬浮版、命令行批处理；轻松拖放文件夹到 exe 图标即可自动填入路径。
- **实用细节**：实时转换日志与进度、紧凑小窗口、开机自启动、默认包含子文件夹/覆盖同名文件可配置。

---

## 📥 下载

前往 [Releases](https://github.com/yubao5645/AnyDoc2Obsidian/releases/latest) 下载两个单文件 exe（无需安装 Python，由 GitHub Actions 在 Windows 环境自动构建）：

| 文件 | 说明 |
| --- | --- |
| `AnyDoc2Obsidian.exe` | 标准版：双击打开主窗口 |
| `AnyDoc2Obsidian-Float.exe` | 悬浮版：常驻桌面右下角蓝色「转」字悬浮球，点一下唤出窗口 |

> 首次运行若被 Windows Defender / 杀毒软件误报，请选择「仍要运行」（PyInstaller 打包的 exe 常见误报）。

---

## 🚀 快速上手

### 图形界面（推荐）

1. 双击 `AnyDoc2Obsidian.exe`
2. **输入**：点「选文件夹」选整个目录，或点「选文件」只转单个文件（也可以直接把文件夹拖到 exe 图标上）
3. **输出**：自动填为 `原文件夹名_obsidian`，可自行修改
4. 勾选「包含子文件夹」「覆盖同名文件」，点「开始转换」
5. 下方实时显示每个文件的转换结果；完成后点「打开输出目录」，在 Obsidian 中「打开文件夹作为仓库」选中它

### 悬浮版

- 桌面右下角蓝色圆角「转」字悬浮球，可拖动到任意位置
- 点主窗口右上角 X 或「收起到悬浮球」→ 主窗口收起，只留悬浮球；点悬浮球唤回
- 右键悬浮球 → 打开窗口 / 选择文件夹 / 退出
- 「紧凑窗口」可缩成窄条小窗，贴着桌面角落使用

### 命令行（批量 / 定时任务）

```bat
AnyDoc2Obsidian.exe --in "D:\资料" --out "D:\我的仓库\资料"
```

| 参数 | 说明 |
| --- | --- |
| `-i, --in` | 输入文件或文件夹（必填） |
| `-o, --out` | 输出文件夹（必填） |
| `--no-recursive` | 只转当前层，不进子文件夹 |
| `--no-overwrite` | 同名文件不覆盖，直接跳过 |
| `--quiet` | 只打印最后汇总 |
| `--list-formats` | 列出支持的扩展名 |
| `--version` | 显示版本号 |

### 设置（开机自启动等）

点主窗口「设置」按钮，可调整：开机自动启动（仅打包 exe 后可用）、自启动后直接收起到悬浮球（仅悬浮版）、默认包含子文件夹、默认覆盖同名文件。

> 设置保存在 `%APPDATA%\AnyDoc2Obsidian\config.json`，开机自启写入当前用户注册表 Run 键，仅本机生效。

---

## 📄 支持的格式

| 类型 | 扩展名 | 说明 |
| --- | --- | --- |
| PDF | `.pdf` | 抽取文字 + 图片，按字号识别标题 |
| Word | `.docx` | 标题、列表、表格、图片保留 |
| Word（旧版） | `.doc` | 需要本机安装 Office 或 WPS |
| Excel | `.xlsx` | 每个工作表转成一张 Markdown 表格 |
| Excel（旧版） | `.xls` | 需要本机安装 Office 或 WPS |
| PPT | `.pptx` | 每页一节，含图片和演讲备注 |
| PPT（旧版） | `.ppt` | 需要本机安装 Office 或 WPS |
| 网页 | `.html` `.htm` `.xhtml` | 正文、链接、表格、代码块、本地图片 |
| 电子书 | `.epub` | 按章节顺序合并成一个 md |
| 纯文本 | `.txt` `.log` `.json` `.xml` | 原样转成 md |
| Markdown | `.md` `.markdown` | 直接复制过去 |
| 表格数据 | `.csv` `.tsv` | 转成 Markdown 表格 |
| 富文本 | `.rtf` | 抽出纯文字 |
| OpenDocument | `.odt` | 段落和标题 |
| 图片 | `.png` `.jpg` `.jpeg` `.gif` `.bmp` `.webp` `.svg` `.tif` `.tiff` | 原样复制，保持目录 |

其它格式会被跳过（不算失败）。

---

## 🗂 输出示例

输入：

```text
D:\资料\
├── 周报.docx
├── 报告.pdf
└── 2025\
    └── 总结.docx
```

输出：

```text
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

笔记里的图片使用相对路径（如 `周报_assets/img_0001.png`），因此**把整个输出文件夹作为一个仓库打开**即可正常显示；单独拷走 md 文件会丢图。

---

## ❓ 常见问题

**扫描版 PDF 转出来是空的？**
扫描件没有文字层，只有图片。本工具不做 OCR，转出来只有页面图片；需要文字请先 OCR 一遍。

**Markdown 表格为什么没对齐？**
Markdown 表格本质只是文本，Obsidian 渲染时会自动对齐。

**链接为什么是 `[文字](网址)` 而不是 `[[双链]]`？**
文档里的链接大多是外部网址，用标准 Markdown 链接在 Obsidian 里同样可点开；笔记间双链需自行补充。

**转换失败怎么办？**
窗口下方日志会写「[失败] 文件名：原因」。常见原因：`.doc/.xls/.ppt` 未安装 Office/WPS、PDF 有密码、文件被其它程序占用。

**会不会改动原文件？**
不会。只读取原文件，所有输出写入指定输出目录。

---

## 🛠 开发者备注

从源码运行（Python 3.9+）：

```bat
python -m pip install -r requirements.txt
python main.py                    :: 标准版界面
python main_float.py              :: 悬浮版界面
python main.py --in A --out B     :: 命令行
```

本地打包：

```bat
powershell -ExecutionPolicy Bypass -File build.ps1        :: 标准版
powershell -ExecutionPolicy Bypass -File build_float.ps1  :: 悬浮版
```

云端打包：推送到 `main` 分支会触发 `.github/workflows/release.yml`，在 `windows-latest` 上自动安装依赖、运行 PyInstaller，并把两个 exe 发布为 Release `v1.1.0` 的附件；也可在 Actions 页面手动触发。

```text
├── main.py                   # 入口（GUI / CLI 分流）
├── main_float.py             # 入口（悬浮版）
├── app/
│   ├── converter.py          # 转换核心
│   ├── gui.py                # tkinter 界面（深色主题、紧凑模式、收起/恢复）
│   ├── theme.py              # 统一深色圆角视觉主题
│   ├── float_ball.py         # 桌面悬浮球 + 悬浮版组装
│   ├── cli.py                # 命令行
│   └── settings.py           # 配置与开机自启动
├── tests/make_samples.py     # 生成测试样本
├── .github/workflows/        # 自动构建与发布
├── build.ps1                 # 打包标准版
└── build_float.ps1           # 打包悬浮版
```

---

## 📜 License

[MIT](LICENSE) © 2026 yubao5645
