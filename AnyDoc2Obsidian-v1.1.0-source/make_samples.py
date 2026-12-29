# -*- coding: utf-8 -*-
"""生成一批测试样本，用来验证转换效果（不是交付物的一部分）。"""
from __future__ import annotations

import os
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent / "samples"
SUB = ROOT / "子文件夹 带空格"


def make_png(path: Path, color=(60, 120, 200), text="图") -> None:
    from PIL import Image, ImageDraw

    img = Image.new("RGB", (320, 180), color)
    d = ImageDraw.Draw(img)
    d.rectangle([10, 10, 310, 170], outline=(255, 255, 255), width=3)
    d.text((24, 80), str(text), fill=(255, 255, 255))
    img.save(path)


def make_docx(path: Path, png: Path) -> None:
    from docx import Document
    from docx.shared import Pt

    doc = Document()
    doc.add_heading("项目周报", level=0)
    doc.add_heading("一、本周进展", level=1)
    doc.add_paragraph("完成了 Obsidian 转换工具的核心模块，")
    doc.add_paragraph("并跑通了 docx / pdf / html 三条转换链路。")
    doc.add_heading("二、待办事项", level=2)
    doc.add_paragraph("修复图片路径问题", style="List Bullet")
    doc.add_paragraph("补充 Excel 表格转换", style="List Bullet")
    doc.add_paragraph("提升 PDF 标题识别准确率", style="List Bullet")

    p = doc.add_paragraph("下面是架构图：")
    p.runs[0].bold = True
    doc.add_picture(str(png))

    table = doc.add_table(rows=3, cols=3)
    table.style = "Table Grid"
    data = [["模块", "负责人", "状态"],
            ["解析器", "小王", "已完成"],
            ["渲染器", "小李", "进行中"]]
    for i, row in enumerate(data):
        for j, val in enumerate(row):
            table.cell(i, j).text = val

    doc.add_paragraph("参考链接：https://obsidian.md")
    doc.save(str(path))


def make_pdf(path: Path, png: Path) -> None:
    import pymupdf

    doc = pymupdf.open()
    page = doc.new_page()

    # 标题（大字号）
    page.insert_text((72, 90), "Quarterly Report 2026", fontsize=24,
                     fontname="helv")
    page.insert_text((72, 130), "1. Overview", fontsize=16, fontname="helv")
    body = [
        "This document is a demo of the PDF to Markdown converter. It contains",
        "several paragraphs so that line joining can be verified. The converter",
        "should merge these lines into a single paragraph in the output file.",
    ]
    y = 165
    for line in body:
        page.insert_text((72, y), line, fontsize=11, fontname="helv")
        y += 16

    page.insert_text((72, y + 20), "2. Key Figures", fontsize=16, fontname="helv")
    items = ["- Revenue grew by 18% year over year",
             "- Customer count reached 1,240",
             "- Churn dropped to 2.1%"]
    y += 50
    for it in items:
        page.insert_text((80, y), it, fontsize=11, fontname="helv")
        y += 16

    page.insert_image(pymupdf.Rect(72, y + 20, 300, y + 160), filename=str(png))
    page.insert_text((72, y + 190), "Figure 1: architecture overview",
                     fontsize=9, fontname="helv")

    page2 = doc.new_page()
    page2.insert_text((72, 90), "3. Appendix", fontsize=16, fontname="helv")
    page2.insert_text((72, 120), "Second page body text for structure testing.",
                      fontsize=11, fontname="helv")
    doc.save(str(path))


def make_html(path: Path, png: Path) -> None:
    html = f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>HTML 样本</title>
<style>body{{font-family:sans-serif}}</style></head>
<body>
<h1>网页文章标题</h1>
<p>这是一段<strong>加粗</strong>和<em>斜体</em>的正文，含一个<a href="https://example.com">外部链接</a>。</p>
<h2>小节</h2>
<ul><li>第一项</li><li>第二项</li></ul>
<ol><li>步骤一</li><li>步骤二</li></ol>
<table>
  <tr><th>名称</th><th>数量</th></tr>
  <tr><td>苹果</td><td>3</td></tr>
  <tr><td>香蕉</td><td>5</td></tr>
</table>
<pre><code class="language-python">print("hello")
</code></pre>
<p><img src="{png.name}" alt="示意图"></p>
</body></html>"""
    path.write_text(html, encoding="utf-8")


def make_xlsx(path: Path) -> None:
    from openpyxl import Workbook

    wb = Workbook()
    ws = wb.active
    ws.title = "销售数据"
    ws.append(["月份", "销售额", "同比"])
    ws.append(["1月", 12000, "12%"])
    ws.append(["2月", 15000, "18%"])
    ws2 = wb.create_sheet("备注")
    ws2.append(["说明"])
    ws2.append(["数据为示例"])
    wb.save(str(path))


def make_pptx(path: Path, png: Path) -> None:
    from pptx import Presentation
    from pptx.util import Inches

    prs = Presentation()
    slide = prs.slides.add_slide(prs.slide_layouts[1])
    slide.shapes.title.text = "产品路线图"
    slide.placeholders[1].text = "2026 Q1：完成基础转换\n2026 Q2：支持 OCR"

    slide2 = prs.slides.add_slide(prs.slide_layouts[5])
    slide2.shapes.title.text = "界面预览"
    slide2.shapes.add_picture(str(png), Inches(1), Inches(1.6), height=Inches(3))
    slide2.notes_slide.notes_text_frame.text = "演讲备注：这里放截图"
    prs.save(str(path))


def make_epub(path: Path, png: Path) -> None:
    from ebooklib import epub

    book = epub.EpubBook()
    book.set_identifier("id-123")
    book.set_title("电子书样本")
    book.set_language("zh")
    book.add_author("测试作者")

    c1 = epub.EpubHtml(title="第一章", file_name="ch1.xhtml", lang="zh")
    c1.content = f"<h1>第一章 开始</h1><p>这是第一章的正文内容。</p><img src='{png.name}'/>"
    c2 = epub.EpubHtml(title="第二章", file_name="ch2.xhtml", lang="zh")
    c2.content = "<h1>第二章 继续</h1><p>这是第二章的正文内容，含<strong>重点</strong>。</p>"
    book.add_item(c1)
    book.add_item(c2)
    book.add_item(epub.EpubItem(uid="img1", file_name=png.name,
                                media_type="image/png",
                                content=png.read_bytes()))
    book.toc = (c1, c2)
    book.spine = ["nav", c1, c2]
    book.add_item(epub.EpubNcx())
    book.add_item(epub.EpubNav())
    epub.write_epub(str(path), book)


def make_rtf(path: Path) -> None:
    rtf = r"{\rtf1\ansi\ansicpg936\deff0{\fonttbl{\f0 SimSun;}}"
    rtf += r"\f0\fs24 This is an RTF sample.\par "
    rtf += r"Second paragraph with \b bold \b0 text.\par }"
    path.write_text(rtf, encoding="ascii")


def make_odt(path: Path) -> None:
    content = """<?xml version="1.0" encoding="UTF-8"?>
<office:document-content
  xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0"
  xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0"
  xmlns:style="urn:oasis:names:tc:opendocument:xmlns:style:1.0"
  office:version="1.3">
 <office:body><office:text>
   <text:h text:style-name="Heading_20_1">ODT 标题</text:h>
   <text:p>这是 ODT 文档的正文段落。</text:p>
   <text:p>第二段内容。</text:p>
 </office:text></office:body>
</office:document-content>"""
    manifest = """<?xml version="1.0" encoding="UTF-8"?>
<manifest:manifest xmlns:manifest="urn:oasis:names:tc:opendocument:xmlns:manifest:1.0">
 <manifest:file-entry manifest:full-path="/" manifest:media-type="application/vnd.oasis.opendocument.text"/>
 <manifest:file-entry manifest:full-path="content.xml" manifest:media-type="text/xml"/>
</manifest:manifest>"""
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("mimetype", "application/vnd.oasis.opendocument.text",
                    compress_type=zipfile.ZIP_STORED)
        zf.writestr("content.xml", content)
        zf.writestr("META-INF/manifest.xml", manifest)


def main() -> None:
    ROOT.mkdir(parents=True, exist_ok=True)
    SUB.mkdir(parents=True, exist_ok=True)

    png = ROOT / "diagram.png"
    make_png(png, text="demo")
    # HTML 里引用的是同目录图片，复制一份过去
    (SUB / png.name).write_bytes(png.read_bytes())

    make_docx(SUB / "周报.docx", png)
    make_pdf(ROOT / "report.pdf", png)
    make_html(SUB / "article.html", png)
    make_xlsx(ROOT / "data.xlsx")
    make_pptx(ROOT / "slides.pptx", png)
    make_epub(ROOT / "book.epub", png)
    make_rtf(ROOT / "note.rtf")
    make_odt(ROOT / "doc.odt")
    (ROOT / "notes.txt").write_text("纯文本第一行\n纯文本第二行\n", encoding="utf-8")
    (ROOT / "已有笔记.md").write_text("# 已存在\n\n这是 Markdown 原文。\n",
                                  encoding="utf-8")
    (ROOT / "table.csv").write_text("姓名,城市\n张三,北京\n李四,上海\n",
                                    encoding="utf-8-sig")
    (ROOT / "忽略我.exe").write_bytes(b"MZ\x00\x00")
    print("samples ->", ROOT)


if __name__ == "__main__":
    main()
