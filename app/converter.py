# -*- coding: utf-8 -*-
"""
AnyDoc2Obsidian 转换核心。

把常见文档格式转换成 Obsidian 能直接使用的 Markdown：
  - 保持原文件夹目录结构
  - 文档里的图片抽出来放到同名 _assets 目录，Markdown 用相对路径引用
  - 纯文本类（.md/.txt）保持内容原样
"""
from __future__ import annotations

import csv
import io
import os
import re
import shutil
import subprocess
import sys
import zipfile
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

# ---------------------------------------------------------------------------
# 支持的类型
# ---------------------------------------------------------------------------

IMAGE_EXTS = {
    ".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp", ".svg", ".tif", ".tiff",
}

DOC_EXTS = {
    ".docx", ".doc",
    ".pdf",
    ".html", ".htm", ".xhtml",
    ".txt", ".text", ".log",
    ".md", ".markdown",
    ".epub",
    ".xlsx", ".xls",
    ".pptx", ".ppt",
    ".csv", ".tsv",
    ".rtf",
    ".odt",
    ".json", ".xml",
}

TEXT_EXTS = {".txt", ".text", ".log", ".json", ".xml"}
MD_EXTS = {".md", ".markdown"}
LEGACY_OFFICE = {".doc", ".xls", ".ppt"}

# 原样复制、不做转换的附件
PASSTHROUGH_EXTS = IMAGE_EXTS

SUPPORTED_EXTS = DOC_EXTS | IMAGE_EXTS


# ---------------------------------------------------------------------------
# 数据结构
# ---------------------------------------------------------------------------

@dataclass
class Asset:
    """一张要从文档里抽出来的图片。"""
    data: bytes
    filename: str


@dataclass
class ConvertResult:
    markdown: str = ""
    assets: list[Asset] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


class ConvertError(Exception):
    pass


# ---------------------------------------------------------------------------
# 小工具
# ---------------------------------------------------------------------------

_INVALID_NAME = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


def safe_name(name: str, fallback: str = "untitled") -> str:
    """把字符串变成 Windows 上合法、Obsidian 里好用的文件名。"""
    name = _INVALID_NAME.sub("_", name).strip().strip(".")
    return name or fallback


_MAGIC = [
    (b"\x89PNG\r\n\x1a\n", ".png"),
    (b"\xff\xd8\xff", ".jpg"),
    (b"GIF87a", ".gif"),
    (b"GIF89a", ".gif"),
    (b"BM", ".bmp"),
    (b"II*\x00", ".tif"),
    (b"MM\x00*", ".tif"),
    (b"RIFF", ".webp"),
]


def guess_image_ext(data: bytes, hint: str = "") -> str:
    for magic, ext in _MAGIC:
        if data.startswith(magic):
            if ext == ".webp" and data[8:12] != b"WEBP":
                break
            return ext
    txt = data[:400].lstrip().lower()
    if txt.startswith(b"<svg") or b"<svg" in txt:
        return ".svg"
    if hint and hint.startswith("."):
        return hint
    return ".png"


def read_text(path: Path) -> str:
    """读文本，自动在 utf-8 / gbk / latin-1 之间兜底。"""
    raw = path.read_bytes()
    for enc in ("utf-8-sig", "utf-8", "gb18030", "big5", "cp1252", "latin-1"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def md_escape_cell(value: object) -> str:
    s = "" if value is None else str(value)
    s = s.replace("\\", "\\\\").replace("|", "\\|")
    s = s.replace("\r\n", "\n").replace("\r", "\n").replace("\n", "<br>")
    return s.strip()


def rows_to_markdown_table(rows: list[list[str]]) -> str:
    """二维字符串数组 -> Markdown 表格。"""
    rows = [r for r in rows if any(c.strip() for c in r)]
    if not rows:
        return ""
    width = max(len(r) for r in rows)
    rows = [r + [""] * (width - len(r)) for r in rows]
    header = rows[0]
    body = rows[1:]
    out = ["| " + " | ".join(md_escape_cell(c) for c in header) + " |"]
    out.append("| " + " | ".join("---" for _ in header) + " |")
    for r in body:
        out.append("| " + " | ".join(md_escape_cell(c) for c in r) + " |")
    return "\n".join(out)


def link_target(path: str) -> str:
    """Markdown 链接目标：含空格或括号时用 <> 包起来，Obsidian 也认。"""
    if re.search(r"[\s()<>]", path):
        return f"<{path}>"
    return path


_BAD_LINK = re.compile(r"\]\(([^)<>\n]*?[ ()][^)<>\n]*?)\)")


def normalize_links(md: str) -> str:
    """给含空格的本地链接补上 <>，避免 Markdown 解析断掉。"""
    def _fix(m: re.Match) -> str:
        target = m.group(1)
        if target.startswith(("http://", "https://", "data:", "mailto:")):
            return m.group(0)
        return "](" + link_target(target) + ")"

    return _BAD_LINK.sub(_fix, md)


def count_words(text: str) -> int:
    cn = len(re.findall(r"[\u4e00-\u9fff]", text))
    en = len(re.findall(r"[A-Za-z0-9_]+", text))
    return cn + en


# ---------------------------------------------------------------------------
# 转换上下文：负责收集图片、生成资源目录名
# ---------------------------------------------------------------------------

class Context:
    def __init__(self, md_path: Path):
        self.md_path = md_path
        self.md_dir = md_path.parent
        self.asset_dirname = safe_name(md_path.stem + "_assets")
        self.assets: list[Asset] = []
        self.warnings: list[str] = []
        self._used_names: set[str] = set()

    @property
    def asset_dir(self) -> Path:
        return self.md_dir / self.asset_dirname

    def add_image(self, data: bytes, ext_hint: str = "", prefix: str = "img") -> str:
        """存一张图，返回 Markdown 里使用的相对路径。"""
        ext = guess_image_ext(data, ext_hint)
        n = len(self.assets) + 1
        while True:
            name = f"{prefix}_{n:04d}{ext}"
            if name not in self._used_names:
                break
            n += 1
        self._used_names.add(name)
        self.assets.append(Asset(data=data, filename=name))
        return f"{self.asset_dirname}/{name}"

    def warn(self, msg: str) -> None:
        self.warnings.append(msg)


# ---------------------------------------------------------------------------
# DOCX
# ---------------------------------------------------------------------------

def _docx_style_map(path: Path) -> str:
    """Word 的 Title 样式 mammoth 默认不认，这里补上规则。

    文档里如果用了 Title（文档大标题），就把 Heading 1-6 整体降一级，
    免得大标题和一级标题在 Obsidian 大纲里平级。
    """
    has_title = False
    try:
        with zipfile.ZipFile(path) as zf:
            xml = zf.read("word/document.xml").decode("utf-8", "ignore")
        has_title = bool(re.search(r'w:val="(Title|标题)"', xml))
    except Exception:
        pass

    rules = [
        "p[style-name='Title'] => h1:fresh",
        "p[style-name='标题'] => h1:fresh",
        "p[style-name='Subtitle'] => p",
        "p[style-name='副标题'] => p",
    ]
    if has_title:
        for n in range(1, 7):
            for name in (f"Heading {n}", f"heading {n}", f"标题 {n}"):
                rules.append(f"p[style-name='{name}'] => h{n + 1}:fresh")
    return "\n".join(rules)


def _convert_docx(path: Path, ctx: Context) -> str:
    import mammoth
    from markdownify import markdownify

    def save_image(image):
        with image.open() as fh:
            data = fh.read()
        rel = ctx.add_image(data, os.path.splitext(image.content_type or "")[1])
        return {"src": rel}

    result = mammoth.convert_to_html(
        str(path),
        convert_image=mammoth.images.img_element(save_image),
        style_map=_docx_style_map(path),
    )
    for msg in result.messages:
        if msg.type == "warning":
            ctx.warn(f"docx: {msg.message}")

    md = markdownify(
        result.value,
        heading_style="ATX",
        bullets="-",
        strip=["script", "style"],
    )
    return normalize_links(_clean_md(md))


# ---------------------------------------------------------------------------
# 老版 Office（.doc/.xls/.ppt）：借用本机 Office 转成新格式
# ---------------------------------------------------------------------------

_COM_FORMAT = {
    ".doc": ("Word.Application", "docx", 16),
    ".xls": ("Excel.Application", "xlsx", 51),
    ".ppt": ("PowerPoint.Application", "pptx", 24),
}


def _convert_legacy_office(path: Path, ctx: Context) -> str:
    if sys.platform != "win32":
        raise ConvertError("老版 Office 格式只能在 Windows 上转换")
    try:
        import win32com.client  # noqa: F401
    except Exception as exc:  # pragma: no cover
        raise ConvertError(
            "转换 .doc/.xls/.ppt 需要本机安装 Microsoft Office 或 WPS"
        ) from exc

    import win32com.client as win32

    prog_id, new_ext, fmt = _COM_FORMAT[path.suffix.lower()]
    out_path = ctx.md_path.with_name(ctx.md_path.stem + f".__tmp__.{new_ext}")
    app = None
    try:
        app = win32.Dispatch(prog_id)
        if prog_id == "Word.Application":
            app.Visible = False
            doc = app.Documents.Open(str(path.resolve()))
            doc.SaveAs2(str(out_path.resolve()), FileFormat=fmt)
            doc.Close(False)
        elif prog_id == "Excel.Application":
            app.Visible = False
            app.DisplayAlerts = False
            wb = app.Workbooks.Open(str(path.resolve()))
            wb.SaveAs(str(out_path.resolve()), FileFormat=fmt)
            wb.Close(False)
        else:
            app.Visible = False
            pres = app.Presentations.Open(str(path.resolve()), WithWindow=False)
            pres.SaveAs(str(out_path.resolve()), format=fmt)
            pres.Close()
    finally:
        if app is not None:
            try:
                if prog_id == "Word.Application":
                    app.Quit()
                elif prog_id == "Excel.Application":
                    app.Quit()
                else:
                    app.Quit()
            except Exception:
                pass

    try:
        if new_ext == "docx":
            return _convert_docx(out_path, ctx)
        if new_ext == "xlsx":
            return _convert_xlsx(out_path, ctx)
        return _convert_pptx(out_path, ctx)
    finally:
        try:
            out_path.unlink()
        except OSError:
            pass


# ---------------------------------------------------------------------------
# PDF
# ---------------------------------------------------------------------------

def _body_font_size(doc) -> float:
    """估算正文字号：取出现最多的字号。"""
    sizes: Counter = Counter()
    pages = min(len(doc), 25)
    for i in range(pages):
        try:
            blocks = doc[i].get_text("dict")["blocks"]
        except Exception:
            continue
        for b in blocks:
            if b.get("type") != 0:
                continue
            for line in b.get("lines", []):
                for span in line.get("spans", []):
                    text = span.get("text", "").strip()
                    if len(text) >= 6:
                        sizes[round(float(span.get("size", 0)), 1)] += len(text)
    if not sizes:
        return 10.0
    return sizes.most_common(1)[0][0] or 10.0


_BULLET_RE = re.compile(r"^\s*[•·▪◦●○■□◆◇\-–—*]\s+")
_CN_END = "。！？；：，、）》」』】"


def _join_text_lines(lines: list[str]) -> str:
    """把 PDF 里硬换行的一行行文字重新拼成自然段落。"""
    if not lines:
        return ""
    out = lines[0].strip()
    for nxt in lines[1:]:
        nxt = nxt.strip()
        if not nxt:
            continue
        if not out:
            out = nxt
            continue
        if out.endswith("-") and len(out) > 1 and out[-2].isascii() and out[-2].isalpha():
            out = out[:-1] + nxt
        elif out[-1] in _CN_END or nxt[0] in "，。！？；：、）》」』】":
            out += nxt
        else:
            out += " " + nxt
    return out


def _page_to_md(page, ctx: Context, base_size: float, page_no: int) -> list[str]:
    """一页 PDF -> Markdown 片段列表。"""
    import pymupdf

    chunks: list[str] = []
    try:
        data = page.get_text("dict", sort=True)
    except Exception as exc:
        ctx.warn(f"第 {page_no} 页文字提取失败：{exc}")
        return chunks

    # 图片：bbox -> xref
    img_by_bbox: dict[tuple, dict] = {}
    try:
        for info in page.get_image_info(xrefs=True):
            bbox = tuple(round(v) for v in info.get("bbox", ()))
            if info.get("xref"):
                img_by_bbox[bbox] = info
    except Exception:
        pass

    used_xrefs: set[int] = set()

    for block in data.get("blocks", []):
        if block.get("type") == 1:
            info = None
            key = tuple(round(v) for v in block.get("bbox", ()))
            for cand_key, cand in img_by_bbox.items():
                if cand.get("xref") in used_xrefs:
                    continue
                if all(abs(a - b) <= 3 for a, b in zip(cand_key, key)):
                    info = cand
                    break
            if not info:
                for cand in img_by_bbox.values():
                    if cand.get("xref") not in used_xrefs:
                        info = cand
                        break
            if not info or not info.get("xref"):
                ctx.warn(f"第 {page_no} 页有图片未能定位")
                continue
            xref = int(info["xref"])
            if xref in used_xrefs:
                continue
            used_xrefs.add(xref)
            try:
                raw = page.parent.extract_image(xref)
                rel = ctx.add_image(raw["image"], "." + raw.get("ext", "png"),
                                    prefix=f"p{page_no}_img")
                chunks.append(f"![图片]({link_target(rel)})")
            except Exception as exc:
                ctx.warn(f"第 {page_no} 页图片提取失败：{exc}")
            continue

        if block.get("type") != 0:
            continue

        lines = block.get("lines", [])
        if not lines:
            continue

        line_info: list[tuple[str, float, bool]] = []
        for line in lines:
            parts = []
            size = 0.0
            is_bold = False
            for span in line.get("spans", []):
                parts.append(span.get("text", ""))
                size = max(size, float(span.get("size", 0)))
                font = (span.get("font") or "").lower()
                if "bold" in font or "black" in font or "heavy" in font:
                    is_bold = True
            line_info.append(("".join(parts), size, is_bold))

        # 一个 block 里常塞着好几条项目符号，按符号再切段
        groups: list[list[tuple[str, float, bool]]] = []
        current: list[tuple[str, float, bool]] = []
        for item in line_info:
            if _BULLET_RE.match(item[0]) and current:
                groups.append(current)
                current = [item]
            else:
                current.append(item)
        if current:
            groups.append(current)

        for group in groups:
            text = _join_text_lines([g[0] for g in group]).strip()
            if not text:
                continue

            # 页码 / 页眉页脚过滤
            if re.fullmatch(r"[-–—\s]*\d{1,4}[-–—\s]*", text):
                continue
            if re.fullmatch(r"第?\s*\d{1,4}\s*页?(/共\s*\d+\s*页)?", text):
                continue

            max_size = max(g[1] for g in group)
            bold = any(g[2] for g in group)
            ratio = (max_size / base_size) if base_size else 1.0

            if len(text) <= 120 and ratio >= 1.12 and not _BULLET_RE.match(text):
                level = 1 if ratio >= 1.75 else 2 if ratio >= 1.4 else 3
                chunks.append("#" * level + " " + text)
                continue

            if _BULLET_RE.match(text):
                chunks.append("- " + _BULLET_RE.sub("", text).strip())
                continue

            if bold and len(text) <= 60 and ratio >= 1.02:
                chunks.append(f"**{text}**")
                continue

            chunks.append(text)

    # 连续的项目符号合并成同一个列表块，避免每项之间空一行
    merged: list[str] = []
    for chunk in chunks:
        if merged and chunk.startswith("- ") and merged[-1].startswith("- "):
            merged[-1] += "\n" + chunk
        else:
            merged.append(chunk)
    return merged


def _convert_pdf(path: Path, ctx: Context) -> str:
    import pymupdf

    try:
        doc = pymupdf.open(path)
    except Exception as exc:
        raise ConvertError(f"PDF 打不开：{exc}") from exc

    if doc.needs_pass:
        doc.close()
        raise ConvertError("PDF 有密码，无法读取")

    base_size = _body_font_size(doc)
    out: list[str] = []
    total = len(doc)
    for i in range(total):
        page = doc[i]
        chunks = _page_to_md(page, ctx, base_size, i + 1)
        if chunks:
            out.append("\n\n".join(chunks))
    doc.close()

    md = "\n\n".join(out)
    md = re.sub(r"\n{3,}", "\n\n", md)
    return normalize_links(md)


# ---------------------------------------------------------------------------
# HTML
# ---------------------------------------------------------------------------

def _local_image_to_asset(src: str, base_dir: Path, ctx: Context) -> str | None:
    """把 HTML 里引用的本地图片搬进 assets 目录，返回新相对路径。"""
    if not src:
        return None
    if src.startswith("data:"):
        m = re.match(r"data:image/([a-zA-Z0-9.+-]+);base64,(.*)", src, re.S)
        if not m:
            return None
        import base64

        try:
            data = base64.b64decode(m.group(2))
        except Exception:
            return None
        return ctx.add_image(data, "." + m.group(1).split("+")[0])

    if src.startswith(("http://", "https://", "//")):
        return None
    if src.startswith("file://"):
        src = src[7:]

    candidate = (base_dir / src.replace("/", os.sep)).resolve()
    try:
        if candidate.is_file():
            return ctx.add_image(candidate.read_bytes(),
                                 candidate.suffix.lower())
    except OSError:
        return None
    return None


def _convert_html(path: Path, ctx: Context) -> str:
    from bs4 import BeautifulSoup
    from markdownify import markdownify

    raw = read_text(path)
    soup = BeautifulSoup(raw, "lxml")

    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()

    for img in soup.find_all("img"):
        src = img.get("src", "") or ""
        new = _local_image_to_asset(src, path.parent, ctx)
        if new:
            img["src"] = new
        elif src and not src.startswith(("http://", "https://", "data:", "//")):
            ctx.warn(f"本地图片找不到：{src}")

    for a in soup.find_all("a"):
        href = a.get("href", "")
        if href.startswith("file://"):
            a["href"] = href[7:]

    body = soup.body or soup
    md = markdownify(
        str(body),
        heading_style="ATX",
        bullets="-",
        strip=["script", "style"],
    )
    return normalize_links(_clean_md(md))


# ---------------------------------------------------------------------------
# EPUB
# ---------------------------------------------------------------------------

def _convert_epub(path: Path, ctx: Context) -> str:
    import ebooklib
    from bs4 import BeautifulSoup
    from ebooklib import epub
    from markdownify import markdownify

    book = epub.read_epub(str(path))
    parts: list[str] = []

    # 书名
    try:
        title_meta = book.get_metadata("DC", "title")
        if title_meta:
            parts.append("# " + title_meta[0][0].strip())
    except Exception:
        pass

    spine_ids = [iid for iid, _ in book.spine]
    items = {}
    for item in book.get_items():
        items[item.get_id()] = item

    nav_type = getattr(ebooklib, "ITEM_NAV", None)
    ordered = []
    for iid in spine_ids:
        it = items.get(iid)
        if it is None:
            continue
        name = (it.get_name() or "").lower()
        if nav_type is not None and it.get_type() == nav_type:
            continue
        if "nav." in name or "toc." in name:
            continue
        ordered.append(it)
    if not ordered:
        ordered = [i for i in book.get_items()
                   if i.get_type() == ebooklib.ITEM_DOCUMENT]

    for item in ordered:
        try:
            raw = item.get_content().decode("utf-8", errors="replace")
        except Exception:
            continue
        soup = BeautifulSoup(raw, "lxml")
        for tag in soup(["script", "style"]):
            tag.decompose()

        # 书内章节互链在单文件输出里没有意义，退化成纯文本
        for a in soup.find_all("a"):
            href = a.get("href", "") or ""
            if href and not href.startswith(("http://", "https://", "mailto:", "#")):
                if re.search(r"\.(x?html?|xhtml)$", href, re.I):
                    a.replace_with(a.get_text())
        for img in soup.find_all("img"):
            src = img.get("src", "")
            if not src:
                continue
            target = None
            base = os.path.dirname(item.get_name())
            full = os.path.normpath(os.path.join(base, src))
            for cand in (full, src, os.path.basename(src)):
                it2 = book.get_item_with_href(cand)
                if it2 is not None:
                    target = it2
                    break
            if target is not None:
                try:
                    rel = ctx.add_image(target.get_content(),
                                        os.path.splitext(target.get_name())[1])
                    img["src"] = rel
                except Exception:
                    pass

        body = soup.body or soup
        md = markdownify(str(body), heading_style="ATX", bullets="-",
                         strip=["script", "style"])
        md = _clean_md(md).strip()
        if md:
            parts.append(md)

    return normalize_links("\n\n".join(parts))


# ---------------------------------------------------------------------------
# XLSX / CSV
# ---------------------------------------------------------------------------

def _convert_xlsx(path: Path, ctx: Context) -> str:
    from openpyxl import load_workbook

    wb = load_workbook(filename=str(path), read_only=True, data_only=True)
    parts: list[str] = []
    for ws in wb.worksheets:
        rows: list[list[str]] = []
        for i, row in enumerate(ws.iter_rows(values_only=True)):
            if i >= 5000:
                ctx.warn(f"工作表 {ws.title} 超过 5000 行，已截断")
                break
            rows.append([md_escape_cell(v) for v in list(row)[:200]])
        table = rows_to_markdown_table(rows)
        parts.append(f"## {ws.title}")
        parts.append(table if table else "_(空工作表)_")
    wb.close()
    return "\n\n".join(parts)


def _convert_csv(path: Path, ctx: Context) -> str:
    raw = read_text(path)
    sample = raw[:4096]
    delimiter = ","
    try:
        delimiter = csv.Sniffer().sniff(sample, delimiters=",;\t|").delimiter
    except Exception:
        delimiter = "\t" if path.suffix.lower() == ".tsv" else ","
    reader = csv.reader(io.StringIO(raw), delimiter=delimiter)
    rows = [[md_escape_cell(c) for c in r] for r in reader]
    return rows_to_markdown_table(rows)


# ---------------------------------------------------------------------------
# PPTX
# ---------------------------------------------------------------------------

def _convert_pptx(path: Path, ctx: Context) -> str:
    from pptx import Presentation
    from pptx.enum.shapes import MSO_SHAPE_TYPE

    prs = Presentation(str(path))
    parts: list[str] = []

    for idx, slide in enumerate(prs.slides, 1):
        title = ""
        try:
            if slide.shapes.title is not None:
                title = (slide.shapes.title.text or "").strip()
        except Exception:
            pass
        parts.append(f"## {title or f'第 {idx} 页'}")

        for shape in slide.shapes:
            if shape.has_text_frame:
                text = "\n\n".join(
                    p.text for p in shape.text_frame.paragraphs if p.text.strip()
                ).strip()
                if text and text != title:
                    parts.append(text)
            if shape.shape_type == MSO_SHAPE_TYPE.PICTURE:
                try:
                    image = shape.image
                    rel = ctx.add_image(
                        image.blob,
                        "." + (image.ext or "png"),
                        prefix=f"s{idx}_img",
                    )
                    parts.append(f"![图片]({link_target(rel)})")
                except Exception as exc:
                    ctx.warn(f"第 {idx} 页图片提取失败：{exc}")

        if slide.has_notes_slide:
            notes = (slide.notes_slide.notes_text_frame.text or "").strip()
            if notes:
                parts.append("> " + notes.replace("\n", "\n> "))

    return normalize_links("\n\n".join(parts))


# ---------------------------------------------------------------------------
# RTF / ODT / 纯文本
# ---------------------------------------------------------------------------

def _convert_rtf(path: Path, ctx: Context) -> str:
    from striprtf.striprtf import rtf_to_text

    return rtf_to_text(read_text(path), errors="ignore").strip()


def _convert_odt(path: Path, ctx: Context) -> str:
    from bs4 import BeautifulSoup

    with zipfile.ZipFile(path) as zf:
        xml = zf.read("content.xml").decode("utf-8", errors="replace")
    soup = BeautifulSoup(xml, "xml")
    parts: list[str] = []
    for node in soup.find_all(["text:p", "text:h"]):
        style = (
            node.get("text:style-name")
            or node.get("style-name")
            or ""
        ).replace("_20_", " ")
        text = node.get_text().strip()
        if not text:
            continue
        is_heading = (
            node.name.endswith(":h")
            or "heading" in style.lower()
            or style.startswith("标题")
        )
        if is_heading:
            m = re.search(r"(?:heading|标题)[\s_]*(\d)", style, re.I)
            level = min(int(m.group(1)), 6) if m else 2
            parts.append("#" * max(level, 1) + " " + text)
        else:
            parts.append(text)
    return "\n\n".join(parts)


def _convert_plain_text(path: Path, ctx: Context) -> str:
    return read_text(path)


def _convert_markdown(path: Path, ctx: Context) -> str:
    return read_text(path)


# ---------------------------------------------------------------------------
# 清洗 markdownify 产物
# ---------------------------------------------------------------------------

def _fix_empty_table_headers(md: str) -> str:
    """Word/HTML 的表格常常没有表头，markdownify 会补一行空表头。

    把这种空表头去掉，用真正的第一行数据当表头。
    """
    lines = md.split("\n")
    out: list[str] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        if not line.lstrip().startswith("|"):
            out.append(line)
            i += 1
            continue

        j = i
        while j < len(lines) and lines[j].lstrip().startswith("|"):
            j += 1
        block = lines[i:j]

        def cells(row: str) -> list[str]:
            return [c.strip() for c in row.strip().strip("|").split("|")]

        if len(block) >= 3 and re.fullmatch(r"[|\s:\-]+", block[1]):
            if all(not c for c in cells(block[0])):
                body = block[2:]
                if body:
                    ncols = len(cells(body[0]))
                    sep = "| " + " | ".join("---" for _ in range(ncols)) + " |"
                    block = [body[0], sep] + body[1:]

        out.extend(block)
        i = j
    return "\n".join(out)


def _clean_md(md: str) -> str:
    md = md.replace("\r\n", "\n").replace("\r", "\n")
    md = re.sub(r"[ \t]+\n", "\n", md)
    md = _fix_empty_table_headers(md)
    md = re.sub(r"\n{3,}", "\n\n", md)
    md = re.sub(r"^\s*<!--.*?-->\s*$", "", md, flags=re.M)
    return md.strip() + "\n"


# ---------------------------------------------------------------------------
# 分发
# ---------------------------------------------------------------------------

_DISPATCH = {
    ".docx": _convert_docx,
    ".pdf": _convert_pdf,
    ".html": _convert_html,
    ".htm": _convert_html,
    ".xhtml": _convert_html,
    ".epub": _convert_epub,
    ".xlsx": _convert_xlsx,
    ".pptx": _convert_pptx,
    ".csv": _convert_csv,
    ".tsv": _convert_csv,
    ".rtf": _convert_rtf,
    ".odt": _convert_odt,
}


def convert_file(src: Path, dst_md: Path) -> tuple[int, list[str], str]:
    """转换单个文件。

    返回 (图片数, 警告列表, markdown 文本)。
    """
    ext = src.suffix.lower()
    ctx = Context(dst_md)

    if ext in LEGACY_OFFICE:
        md = _convert_legacy_office(src, ctx)
    elif ext in MD_EXTS:
        md = _convert_markdown(src, ctx)
    elif ext in TEXT_EXTS:
        md = _convert_plain_text(src, ctx)
    elif ext in _DISPATCH:
        md = _DISPATCH[ext](src, ctx)
    else:
        raise ConvertError(f"不支持的格式：{ext}")

    dst_md.parent.mkdir(parents=True, exist_ok=True)
    dst_md.write_text(md, encoding="utf-8")

    if ctx.assets:
        ctx.asset_dir.mkdir(parents=True, exist_ok=True)
        for asset in ctx.assets:
            (ctx.asset_dir / asset.filename).write_bytes(asset.data)

    return len(ctx.assets), ctx.warnings, md


# ---------------------------------------------------------------------------
# 批量：递归目录
# ---------------------------------------------------------------------------

@dataclass
class BatchReport:
    ok: int = 0
    skipped: int = 0
    failed: int = 0
    images: int = 0
    failures: list[tuple[str, str]] = field(default_factory=list)
    elapsed: float = 0.0
    out_dir: str = ""

    def summary(self) -> str:
        lines = [
            f"转换完成：成功 {self.ok} 个，跳过 {self.skipped} 个，失败 {self.failed} 个",
            f"抽出图片 {self.images} 张",
            f"输出目录：{self.out_dir}",
        ]
        if self.failures:
            lines.append("")
            lines.append("失败列表：")
            lines.extend(f"  - {name}：{reason}" for name, reason in self.failures[:50])
            if len(self.failures) > 50:
                lines.append(f"  ... 另有 {len(self.failures) - 50} 个")
        return "\n".join(lines)


def _iter_source_files(root: Path, recursive: bool):
    if recursive:
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = sorted(
                d for d in dirnames
                if d not in {"__pycache__", ".git", ".svn", "node_modules", ".obsidian"}
            )
            for name in sorted(filenames):
                yield Path(dirpath) / name
    else:
        for p in sorted(root.iterdir()):
            if p.is_file():
                yield p


def _unique_path(p: Path) -> Path:
    if not p.exists():
        return p
    stem, suffix, parent = p.stem, p.suffix, p.parent
    i = 2
    while True:
        cand = parent / f"{stem} ({i}){suffix}"
        if not cand.exists():
            return cand
        i += 1


def convert_tree(
    src: Path,
    out_dir: Path,
    recursive: bool = True,
    overwrite: bool = True,
    progress=None,
    log=None,
) -> BatchReport:
    """把一个文件或整个目录转换成 Obsidian 笔记。"""
    import time

    t0 = time.time()
    src = Path(src)
    out_dir = Path(out_dir)
    report = BatchReport(out_dir=str(out_dir))

    def _log(msg: str) -> None:
        if log:
            log(msg)

    def _progress(done: int, total: int, current: str) -> None:
        if progress:
            progress(done, total, current)

    if src.is_file():
        base_dir = src.parent
        files = [src]
        out_root = out_dir
    elif src.is_dir():
        base_dir = src
        files = list(_iter_source_files(src, recursive))
        out_root = out_dir
    else:
        raise ConvertError(f"找不到路径：{src}")

    targets = [f for f in files if f.suffix.lower() in SUPPORTED_EXTS]
    report.skipped = len(files) - len(targets)
    total = len(targets)
    if total == 0:
        report.elapsed = time.time() - t0
        _log("没有找到可转换的文件")
        return report

    out_dir.mkdir(parents=True, exist_ok=True)

    for i, f in enumerate(targets, 1):
        try:
            rel = f.relative_to(base_dir)
        except ValueError:
            rel = Path(f.name)

        ext = f.suffix.lower()
        if ext in PASSTHROUGH_EXTS:
            # 图片等附件：原样搬过去，保持目录结构
            dst = out_dir / rel
            if dst.exists() and not overwrite:
                report.skipped += 1
                _progress(i, total, f.name)
                continue
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst = _unique_path(dst) if not overwrite else dst
            shutil.copy2(f, dst)
            report.ok += 1
            _log(f"[复制] {rel}")
            _progress(i, total, f.name)
            continue

        dst_md = out_dir / rel.with_suffix(".md")
        if dst_md.exists() and not overwrite:
            report.skipped += 1
            _log(f"[跳过] {rel}")
            _progress(i, total, f.name)
            continue
        if dst_md.exists():
            dst_md = _unique_path(dst_md)

        try:
            images, warnings, _ = convert_file(f, dst_md)
            report.ok += 1
            report.images += images
            for w in warnings[:5]:
                _log(f"    ! {rel}：{w}")
            _log(f"[完成] {rel} -> {dst_md.name}"
                 + (f"（{images} 张图）" if images else ""))
        except Exception as exc:
            report.failed += 1
            report.failures.append((str(rel), str(exc)))
            _log(f"[失败] {rel}：{exc}")

        _progress(i, total, f.name)

    report.elapsed = time.time() - t0
    return report
