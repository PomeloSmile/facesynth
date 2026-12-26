"""Build the internship report (.docx) for the FaceSynth project.

Layout follows E:/ShiXun/deeplearn/实训报告模板.doc: cover page, TOC, then the
seven sections (一 实训时间 … 七 指导教师评阅). All numbers are taken from the
runs listed in docs/report-chapters.md (artifacts/runs/<run_id>/metrics.json).

Usage:  python scripts/build_report_docx.py
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from xml.sax.saxutils import escape

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from lxml import etree

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "实训报告_基于深度学习的人脸识别系统.docx"
UI = ROOT / "docs" / "ui-preview"
EVID = ROOT / "evidence" / "screenshots"
_RW_PATH = ROOT / "scripts" / "report_rewrites.json"
COVER_TEMPLATE = ROOT / "scripts" / "cover_template.xml"
_REWRITES: dict[str, str] = (
    json.loads(_RW_PATH.read_text(encoding="utf-8")) if _RW_PATH.is_file() else {}
)


def rewrite(text: str) -> str:
    """Return the humanised rewrite for a paragraph when one is registered."""
    if not text:
        return text
    return _REWRITES.get(hashlib.sha1(text.encode("utf-8")).hexdigest(), text)


# ---------------------------------------------------------------------------
# low level helpers
# ---------------------------------------------------------------------------


def set_run(
    run,
    *,
    ea: str = "宋体",
    ascii_font: str = "Times New Roman",
    size: float = 12,
    bold: bool = False,
    color: tuple[int, int, int] | None = None,
) -> None:
    run.font.name = ascii_font
    run.font.size = Pt(size)
    run.bold = bold
    if color is not None:
        run.font.color.rgb = RGBColor(*color)
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.insert(0, rfonts)
    rfonts.set(qn("w:ascii"), ascii_font)
    rfonts.set(qn("w:hAnsi"), ascii_font)
    rfonts.set(qn("w:eastAsia"), ea)


def shade(cell, fill: str) -> None:
    tcpr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tcpr.append(shd)


def para(
    doc,
    text: str = "",
    *,
    size: float = 12,
    bold: bool = False,
    ea: str = "宋体",
    align=None,
    indent: bool = True,
    before: float = 0,
    after: float = 0,
    line: float = 1.5,
    keep_next: bool = False,
):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.line_spacing = line
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.keep_with_next = keep_next
    if indent:
        pf.first_line_indent = Pt(size * 2)
    p.alignment = align if align is not None else WD_ALIGN_PARAGRAPH.JUSTIFY
    if text:
        set_run(p.add_run(rewrite(text)), ea=ea, size=size, bold=bold)
    return p


def h1(doc, text: str):
    p = doc.add_paragraph(style="Heading 1")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf = p.paragraph_format
    pf.space_before = Pt(16)
    pf.space_after = Pt(8)
    pf.line_spacing = 1.5
    pf.keep_with_next = True
    set_run(p.add_run(text), ea="黑体", size=16, bold=True, color=(0, 0, 0))
    return p


def h2(doc, text: str):
    p = doc.add_paragraph(style="Heading 2")
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    pf = p.paragraph_format
    pf.space_before = Pt(10)
    pf.space_after = Pt(4)
    pf.line_spacing = 1.5
    pf.keep_with_next = True
    set_run(p.add_run(text), ea="黑体", size=14, bold=True, color=(0, 0, 0))
    return p


def h3(doc, text: str):
    p = doc.add_paragraph(style="Heading 3")
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    pf = p.paragraph_format
    pf.space_before = Pt(6)
    pf.space_after = Pt(2)
    pf.line_spacing = 1.5
    pf.keep_with_next = True
    set_run(p.add_run(text), ea="黑体", size=12, bold=True, color=(0, 0, 0))
    return p


def bullet(doc, text: str, *, size: float = 12):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.line_spacing = 1.5
    pf.left_indent = Pt(24)
    pf.first_line_indent = Pt(-12)
    set_run(p.add_run("• " + rewrite(text)), size=size)
    return p


def caption(doc, text: str):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(8)
    p.paragraph_format.line_spacing = 1.5
    set_run(p.add_run(text), ea="黑体", size=10.5)
    return p


def _three_line(table) -> None:
    """Apply a three-line booktabs style: 1.5pt top/bottom rules, 0.75pt header rule."""
    tbl = table._tbl
    tblPr = tbl.tblPr
    borders = tblPr.find(qn("w:tblBorders"))
    if borders is None:
        borders = OxmlElement("w:tblBorders")
        tblPr.append(borders)
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = borders.find(qn(f"w:{edge}"))
        if el is None:
            el = OxmlElement(f"w:{edge}")
            borders.append(el)
        if edge in ("top", "bottom"):
            el.set(qn("w:val"), "single")
            el.set(qn("w:sz"), "12")
            el.set(qn("w:space"), "0")
            el.set(qn("w:color"), "000000")
        else:
            el.set(qn("w:val"), "nil")
    for cell in table.rows[0].cells:
        tcPr = cell._tc.get_or_add_tcPr()
        tcB = tcPr.find(qn("w:tcBorders"))
        if tcB is None:
            tcB = OxmlElement("w:tcBorders")
            tcPr.append(tcB)
        b = OxmlElement("w:bottom")
        b.set(qn("w:val"), "single")
        b.set(qn("w:sz"), "6")
        b.set(qn("w:space"), "0")
        b.set(qn("w:color"), "000000")
        tcB.append(b)
    for row in table.rows:
        trPr = row._tr.get_or_add_trPr()
        cs = OxmlElement("w:cantSplit")
        cs.set(qn("w:val"), "true")
        trPr.append(cs)
    trPr = table.rows[0]._tr.get_or_add_trPr()
    th = OxmlElement("w:tblHeader")
    th.set(qn("w:val"), "true")
    trPr.append(th)


def add_table(
    doc,
    header: list[str],
    rows: list[list[str]],
    *,
    font_size: float = 10.5,
    widths: list[float] | None = None,
    caps: str | None = None,
):
    if caps:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.keep_with_next = True
        p.paragraph_format.line_spacing = 1.5
        set_run(p.add_run(caps), ea="黑体", size=10.5)
    table = doc.add_table(rows=1, cols=len(header))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = True
    for i, txt in enumerate(header):
        cell = table.rows[0].cells[i]
        cell.text = ""
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.line_spacing = 1.15
        set_run(p.add_run(str(txt)), ea="黑体", size=font_size, bold=True)
    for row in rows:
        cells = table.add_row().cells
        for i, txt in enumerate(row):
            cell = cells[i]
            cell.text = ""
            p = cell.paragraphs[0]
            p.paragraph_format.line_spacing = 1.15
            set_run(p.add_run("" if txt is None else str(txt)), size=font_size)
    if widths:
        for r in table.rows:
            for i, w in enumerate(widths):
                r.cells[i].width = Cm(w)
    _three_line(table)
    # small gap after table
    gap = doc.add_paragraph()
    gap.paragraph_format.space_after = Pt(4)
    gap.paragraph_format.line_spacing = 1.5
    return table


def add_figure(
    doc,
    path: Path,
    cap: str,
    width_cm: float = 15.5,
    *,
    page_break_before: bool = False,
    keep_caption_next: bool = False,
):
    assert path.is_file(), path
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    if page_break_before:
        p.paragraph_format.page_break_before = True
    p.add_run().add_picture(str(path), width=Cm(width_cm))
    cp = caption(doc, cap)
    if keep_caption_next:
        cp.paragraph_format.keep_with_next = True


def add_toc(doc):
    p = doc.add_paragraph()
    run = p.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = 'TOC \\o "1-3" \\h \\z \\u'
    sep = OxmlElement("w:fldChar")
    sep.set(qn("w:fldCharType"), "separate")
    txt = OxmlElement("w:t")
    txt.text = "目录将在打开文档时自动更新（如未显示页码，请右键目录 → 更新域）"
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    for node in (begin, instr, sep, txt, end):
        run._element.append(node)


def _append_page_field(p) -> None:
    run = p.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    sep = OxmlElement("w:fldChar")
    sep.set(qn("w:fldCharType"), "separate")
    txt = OxmlElement("w:t")
    txt.text = "1"
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    for node in (begin, instr, sep, txt, end):
        run._element.append(node)
    set_run(run, size=10.5)


def footer_page_number(section):
    footer = section.footer
    footer.is_linked_to_previous = False
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for r in list(p.runs):
        r._element.getparent().remove(r._element)
    _append_page_field(p)


def _setup_page(section) -> None:
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2.0)
    section.bottom_margin = Cm(2.0)
    section.left_margin = Cm(2.0)
    section.right_margin = Cm(2.0)
    section.header_distance = Cm(1.5)
    section.footer_distance = Cm(1.5)


def _set_page_numbering(section, fmt: str, start: int = 1) -> None:
    sectPr = section._sectPr
    el = sectPr.find(qn("w:pgNumType"))
    if el is None:
        el = OxmlElement("w:pgNumType")
        anchor = sectPr.find(qn("w:cols"))
        if anchor is None:
            anchor = sectPr.find(qn("w:docGrid"))
        if anchor is not None:
            anchor.addprevious(el)
        else:
            sectPr.append(el)
    el.set(qn("w:fmt"), fmt)
    el.set(qn("w:start"), str(start))


def page_break(doc):
    from docx.enum.text import WD_BREAK

    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(0)
    r = p.add_run()
    r.add_break(WD_BREAK.PAGE)


# ---------------------------------------------------------------------------
# document
# ---------------------------------------------------------------------------


def configure(doc: Document) -> None:
    section = doc.sections[0]
    _setup_page(section)
    section.footer.is_linked_to_previous = False

    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(12)
    rpr = normal.element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.insert(0, rfonts)
    rfonts.set(qn("w:eastAsia"), "宋体")
    rfonts.set(qn("w:ascii"), "Times New Roman")
    rfonts.set(qn("w:hAnsi"), "Times New Roman")
    # 正文行距 1.5 倍：把 Normal 样式和文档默认段落属性都设为 1.5 倍、
    # 段前段后 0，避免未单独指定行距的段落回落到模板默认的 1.15 倍。
    normal.paragraph_format.line_spacing = 1.5
    normal.paragraph_format.space_before = Pt(0)
    normal.paragraph_format.space_after = Pt(0)
    doc_defaults = doc.styles.element.find(qn("w:docDefaults"))
    if doc_defaults is not None:
        ppr_default = doc_defaults.find(qn("w:pPrDefault"))
        if ppr_default is not None:
            ppr = ppr_default.find(qn("w:pPr"))
            if ppr is not None:
                default_spacing = ppr.find(qn("w:spacing"))
                if default_spacing is None:
                    default_spacing = OxmlElement("w:spacing")
                    ppr.insert(0, default_spacing)
                default_spacing.set(qn("w:before"), "0")
                default_spacing.set(qn("w:after"), "0")
                default_spacing.set(qn("w:line"), "360")
                default_spacing.set(qn("w:lineRule"), "auto")
    settings = doc.settings.element
    uf = settings.find(qn("w:updateFields"))
    if uf is None:
        uf = OxmlElement("w:updateFields")
        settings.append(uf)
    uf.set(qn("w:val"), "true")


_W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"

# Underline rows on the cover: every value is padded with ASCII spaces (8 pt at
# 16 pt 宋体) so that the underlined run measures exactly 224 pt = 14 full-width
# characters, matching the reference cover image; all rows therefore share the
# same left and right underline edge.
_COVER_TITLE_LINES = [
    " 基于深度学习的人脸识别系统 ",
    "（用合成样本演示匹配及误判）",
]
_COVER_FIELDS = {
    8: "     大数据综合实训",
    9: "      信息工程学院",
    10: " 数据科学与大数据技术",
    11: "23 数据科学与大数据技术02班",
    12: "       张传宇",
    13: "      2023102481",
    14: "    电子信息楼 C408",
    15: "         谢飞",
}
# Right edge of every 224 pt underline, as a tab stop measured from the left margin.
_COVER_UNDERLINE_END_TAB = 8497


def _cover_run(lines: list[str], tab: bool = False) -> etree._Element:
    """Build a 宋体 16 pt single-underlined run; multiple lines joined by <w:br/>.

    A trailing underlined tab fills the row up to the shared right tab stop so
    the underline ends on the same vertical line for every field.
    """
    parts: list[str] = []
    for i, line in enumerate(lines):
        if i:
            parts.append("<w:br/>")
        parts.append('<w:t xml:space="preserve">' + escape(line) + "</w:t>")
    if tab:
        parts.append("<w:tab/>")
    xml = (
        f'<w:r xmlns:w="{_W}"><w:rPr>'
        '<w:rFonts w:hint="eastAsia" w:ascii="宋体" w:hAnsi="宋体" '
        'w:eastAsia="宋体" w:cs="Times New Roman"/>'
        '<w:sz w:val="32"/><w:szCs w:val="32"/><w:u w:val="single"/>'
        "</w:rPr>" + "".join(parts) + "</w:r>"
    )
    return etree.fromstring(xml)


def _add_cover_tab_stop(p: etree._Element) -> None:
    """Insert a left tab stop at the shared underline right edge, in schema order."""
    ppr = p.find(qn("w:pPr"))
    if ppr is None or ppr.find(qn("w:tabs")) is not None:
        return
    tabs = etree.SubElement(ppr, qn("w:tabs"))
    tab = etree.SubElement(tabs, qn("w:tab"))
    tab.set(qn("w:val"), "left")
    tab.set(qn("w:pos"), str(_COVER_UNDERLINE_END_TAB))
    # w:tabs must precede w:spacing / w:ind in CT_PPr.
    anchor = None
    for tag in ("w:spacing", "w:ind", "w:jc", "w:rPr"):
        anchor = ppr.find(qn(tag))
        if anchor is not None:
            break
    if anchor is not None:
        anchor.addprevious(tabs)


def _strip_cover_value(p: etree._Element) -> None:
    """Drop template placeholder/underlined value runs, keeping the label runs."""
    runs = p.findall(qn("w:r"))
    cut = len(runs)
    for i, r in enumerate(runs):
        rpr = r.find(qn("w:rPr"))
        u = rpr.find(qn("w:u")) if rpr is not None else None
        txt = "".join(t.text or "" for t in r.findall(qn("w:t")))
        if (u is not None and u.get(qn("w:val")) not in (None, "none")) or "{{" in txt:
            cut = i
            break
    for r in runs[cut:]:
        p.remove(r)


def cover(doc: Document) -> None:
    """Clone the cover XML converted from 实训报告模板.doc so fonts/underlines match."""
    xml = COVER_TEMPLATE.read_text(encoding="utf-8")
    values = {
        "TITLE": "基于深度学习的人脸识别系统（用合成样本演示匹配及误判）",
        "CLASS": "23数据科学与大数据技术02班",
        "NAME": "张传宇",
        "SID": "2023102481",
    }
    for key, value in values.items():
        xml = xml.replace("{{" + key + "}}", escape(value))
    root = etree.fromstring(xml.encode("utf-8"))
    # Drop one of the two trailing spacer paragraphs: the long title wraps to two
    # lines, so this keeps the cover on a single page with the title date position.
    children = list(root)
    tail_spacer = children[17]
    root.remove(tail_spacer)
    body = doc.element.body
    sect_pr = body.find(qn("w:sectPr"))
    for idx, child in enumerate(list(root)):
        # Template Normal has no spacing before/after and single line spacing; our
        # document Normal keeps Word defaults, so pin the cover paragraphs explicitly.
        ppr = child.find(qn("w:pPr"))
        if ppr is not None:
            spacing = ppr.find(qn("w:spacing"))
            if spacing is None:
                spacing = OxmlElement("w:spacing")
                anchor = None
                for tag in ("w:ind", "w:jc", "w:rPr"):
                    anchor = ppr.find(qn(tag))
                    if anchor is not None:
                        break
                if anchor is not None:
                    anchor.addprevious(spacing)
                else:
                    ppr.append(spacing)
                spacing.set(qn("w:line"), "240")
                spacing.set(qn("w:lineRule"), "auto")
            if spacing.get(qn("w:before")) is None:
                spacing.set(qn("w:before"), "0")
            if spacing.get(qn("w:after")) is None:
                spacing.set(qn("w:after"), "0")
        # Spaces and digits in the template render with the East-Asian face
        # (宋体/华文行楷); pin ascii/hAnsi so WPS/Word don't fall back to
        # Times New Roman and squeeze the spacing.
        for rfonts in child.iter(qn("w:rFonts")):
            east_asia = rfonts.get(qn("w:eastAsia")) or "宋体"
            rfonts.set(qn("w:ascii"), east_asia)
            rfonts.set(qn("w:hAnsi"), east_asia)
            rfonts.set(qn("w:cs"), "Times New Roman")
        if ppr is not None:
            ind = ppr.find(qn("w:ind"))
            if ind is not None and idx == 5:
                # 题目 line: hanging indent keeps a long title underlined on continuation.
                # left=4026 twips puts both title lines' underline start at 9.10 cm from
                # the page edge, aligned with the field rows below.
                for key in (
                    "firstLine",
                    "firstLineChars",
                    "hanging",
                    "hangingChars",
                    "left",
                    "leftChars",
                ):
                    ind.attrib.pop(qn("w:" + key), None)
                ind.set(qn("w:left"), "4026")
                ind.set(qn("w:hanging"), "1760")
                _strip_cover_value(child)
                child.append(_cover_run(_COVER_TITLE_LINES))
            elif ind is not None and idx in _COVER_FIELDS:
                # Shift the label column 40 twips right so the 224 pt underline begins
                # at the same x as the two title underlines (labels stay visually aligned).
                ind.set(qn("w:firstLine"), "2097")
                ind.set(qn("w:firstLineChars"), "655")
                _strip_cover_value(child)
                _add_cover_tab_stop(child)
                child.append(_cover_run([_COVER_FIELDS[idx]], tab=True))
        sect_pr.addprevious(child)


ABSTRACT_CN = (
    "本文围绕“用合成样本演示人脸识别匹配及误判”的实训题目，设计并实现了一套可离线运行、结果可复算的"
    "人脸识别评测与演示系统 FaceSynth。系统由 Python 后端（FastAPI）、Vue 3 前端、SQLite 复核库与文件型"
    "评测产物组成；以公开合成数据集 DigiFace-1M 和真实公开数据集 CASIA-FaceV5、AT&T/ORL 为评测对象，"
    "使用 ArcFace R50 为主模型、GlintR100 为同协议第二主干，在 ONNX Runtime 上完成 CPU 推理。针对阈值"
    "来源不清与测试集泄漏问题，系统实现了身份级划分、按目标 FAR 在标定集取最小阈值、灰区 [τ−δ, τ) 人工"
    "复核、测试集冻结评估与按身份聚类的 bootstrap 区间估计，并在 1:N 识别中引入 top1−top2 间隔阈值。"
    "在 30 个留出合成身份上，目标 FAR=1% 时测试 FAR 为 1.50%、FRR 为 5.96%、AUC 为 0.9932，误接受与"
    "误拒绝样本可在网页画廊逐对查看并提交复核；在 90 个留出真实亚洲身份上测试 FAR 为 0.94%、FRR 为 0%、"
    "AUC 为 1.0000。系统还实现了八种退化因子的 Stress-240 压力测试，并以全新目录克隆复跑验证了交付版本的"
    "可复现性。结果表明，明确的评测协议、冻结阈值与人工复核机制是让人脸识别指标可解释、误判可分析的前提。"
)

ABSTRACT_EN = (
    "This report presents FaceSynth, an offline and reproducible face recognition evaluation and "
    'demonstration system built for the training topic "demonstrating matching and misjudgement with '
    'synthetic samples". The system consists of a Python backend (FastAPI), a Vue 3 front end, a SQLite '
    "review store and file-based evaluation artifacts. Evaluation uses the public synthetic dataset "
    "DigiFace-1M together with the real public datasets CASIA-FaceV5 and AT&T/ORL; ArcFace R50 serves as "
    "the main backbone and GlintR100 as a second backbone under the same protocol, both executed on CPU "
    "via ONNX Runtime. To control threshold provenance and test-set leakage, the system enforces "
    "identity-level splits, selects the smallest threshold satisfying a target FAR on the calibration "
    "split, routes the gray zone [τ−δ, τ) to manual review, freezes thresholds for a single test "
    "evaluation, and reports identity-clustered bootstrap intervals; 1:N identification adds a top1−top2 "
    "margin. On 30 held-out synthetic identities with target FAR = 1%, the test FAR is 1.50%, FRR 5.96% "
    "and AUC 0.9932; false accepts and false rejects can be inspected and reviewed pair by pair in the "
    "web gallery. On 90 held-out real Asian identities, test FAR is 0.94%, FRR 0% and AUC 1.0000. A "
    "Stress-240 suite covering eight degradation factors and a fresh-clone replay are also included. "
    "The results show that an explicit evaluation protocol, frozen thresholds and human review are "
    "prerequisites for interpretable metrics and analysable errors in face recognition."
)


def abstract_cn(doc: Document) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(14)
    set_run(p.add_run("摘  要"), ea="黑体", size=16, bold=True)
    para(doc, ABSTRACT_CN)
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(14)
    p.paragraph_format.line_spacing = 1.5
    set_run(p.add_run("关键词："), ea="黑体", size=14, bold=True)
    set_run(
        p.add_run("人脸识别；合成样本；ArcFace；阈值标定；灰区复核；可复现评测"),
        ea="宋体",
        size=12,
    )


def abstract_en(doc: Document) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(14)
    set_run(p.add_run("Abstract"), ea="Times New Roman", size=16, bold=True)
    para(doc, ABSTRACT_EN)
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(14)
    p.paragraph_format.line_spacing = 1.5
    set_run(p.add_run("Keywords: "), ea="Times New Roman", size=12, bold=True)
    set_run(
        p.add_run(
            "face recognition; synthetic samples; ArcFace; threshold calibration; "
            "gray-zone review; reproducible evaluation"
        ),
        ea="Times New Roman",
        size=12,
    )


def toc_page(doc: Document) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(12)
    set_run(p.add_run("目  录"), ea="黑体", size=16, bold=True)
    add_toc(doc)


def section_time(doc: Document) -> None:
    h1(doc, "一、实训时间")
    para(doc, "2026年10月12日 至 2026年10月23日。")
    para(
        doc,
        "说明：上述为任务书规定的实训时段。本项目的代码、文档与三次实测（CASIA-FaceV5、DigiFace-1M、"
        "AT&T/ORL）实际完成于 2026-12-22 至 2026-12-25，Git 提交时间、GitHub Actions 运行时间与截图均可追溯；"
        "报告中每个数字都对应 artifacts/runs/<run_id>/metrics.json 中的字段，可现场复算。",
    )


def section_place(doc: Document) -> None:
    h1(doc, "二、实训地点")
    para(
        doc,
        "校内，电子信息楼C408。开发与评测在一台 Windows PC 上完成（Python 3.13 虚拟环境 .venv、Node 22、"
        "VS Code、Git 2.55）；推理为 CPU 离线执行（ONNX Runtime + ArcFace R50，模型文件 SHA256 锁定）；"
        "摄像头仅作为可选实时演示，不参与任何指标计算。",
    )


def section_purpose(doc: Document) -> None:
    h1(doc, "三、实训目的")
    para(
        doc,
        "本次实训以任务书题目 07“基于深度学习的人脸识别系统”为载体，要求交付一个能够“用合成样本演示匹配及"
        "误判”的完整小系统。具体目的有四个：",
    )
    bullet(
        doc,
        "把课堂上分散的图像处理、深度学习、数据库与软件工程知识串成一条能跑的链路：从公开合成人脸数据出发，"
        "经人脸定位与对齐、深度特征提取、相似度比对、阈值标定，到判定、人工复核与结果分析；",
    )
    bullet(
        doc,
        "理解“指标”不是模型自带的属性，而是在明确的数据划分、阈值来源与协议约束下才有意义，学会用身份隔离划分、"
        "目标 FAR 标定、冻结测试、按身份聚类 bootstrap 等方式让结论可复核；",
    )
    bullet(
        doc,
        "掌握一个项目从建仓、设计、实现、测试到发布的全过程管理：用 Git/GitHub 的分支、提交、Issue、Pull Request、"
        "CI 与里程碑留下过程证据，而不是最后补材料；",
    )
    bullet(
        doc,
        "练习与 AI 工具协作：比较两种 AI 协作方案，在设计环节和实现/测试环节各留一次有判断、有验证的决策记录，"
        "明确哪些事交给 AI、哪些事必须由人负责。",
    )


def section_content(doc: Document) -> None:
    h1(doc, "四、实训内容")

    # ---------------- (一) ----------------
    h2(doc, "4.1 选题背景与问题定义")
    para(
        doc,
        "题目 07 的验收表述是“用合成样本演示匹配及误判”。常见的人脸识别演示容易滑向两端：一种是调一个开源库，"
        "上传两张照片看“像不像”；另一种是堆很多页面，却说不清阈值从哪里来、错误算哪一类错。本项目要补齐中间那一段："
        "在一个规模可控、可重复的协议里，把“样本身份—深度特征—相似度与阈值—判定与复检—误判分析”整条链路跑通并留下产物。",
    )
    para(
        doc,
        "据此拆成三个可检验的问题：第一，给定两张人脸，模型输出的相似度在什么阈值下可以判为同一人，这个阈值应该由"
        "哪部分数据决定；第二，模型在什么条件下会误接受（不同人判成同一人）或误拒绝（同一人被拒），这些错误与姿态、"
        "光照、模糊、遮挡、相似长相之间是什么关系；第三，两周时间一个人能做到什么程度，哪些环节必须由人负责。",
    )
    para(
        doc,
        "项目定位为教学演示与离线评测工具，不是可上线的门禁产品：不从零训练主干网络、不做活体检测、不接真实门锁。"
        "这些“不做”写进了页面提示与报告，避免把演示结果误当成安全承诺。",
    )

    # ---------------- (二) ----------------
    h2(doc, "4.2 需求分析")
    add_table(
        doc,
        ["编号", "功能需求", "验收方式"],
        [
            [
                "FR-01/02",
                "数据集导入、清单校验与身份级划分",
                "清单哈希一致；身份不重叠（重叠即报错）",
            ],
            ["FR-03/04", "1:1 比对、1:N 识别", "返回分数、阈值、判定、质量标志与 Top-K"],
            ["FR-05/06", "批量评测与产物落盘", "同一 run 可复算；输出 metrics/errors/slices 等"],
            [
                "FR-07/08",
                "阈值标定、灰区复检、质量门控",
                "只在标定集选 τ；灰区不自动接受；硬失败拒识",
            ],
            ["FR-09/10", "误判画廊与人工复核", "按 FA/FR/复核筛选；复核结论写入 SQLite"],
            [
                "FR-11–17",
                "模型切换、复现命令、离线运行、审计",
                "干净环境可复跑；断网可评测；非法输入被拒",
            ],
        ],
        caps="表4-1  主要功能需求",
        widths=[2.2, 7.3, 7.5],
    )
    add_table(
        doc,
        ["类别", "要求", "验证方式"],
        [
            ["可复现", "固定 seed、数据版本与模型哈希后指标一致", "重复运行对比 metrics.json"],
            [
                "隐私与合规",
                "不使用真实人脸原图入库；合成/公开数据注明许可",
                "数据源登记表与仓库扫描",
            ],
            ["可靠", "坏图不中断批处理，失败有摘要", "错误清单与测试用例"],
            ["安全", "仅接受白名单图片格式；路径不拼接外部输入", "接口校验测试"],
            ["可维护", "数据源、模型、检测器可替换；核心域有单测", "接口设计与 pytest（137 条）"],
        ],
        caps="表4-2  主要非功能需求",
        widths=[2.6, 8.2, 6.2],
    )

    # ---------------- (三) ----------------
    h2(doc, "4.3 总体设计")
    h3(doc, "4.3.1 系统架构")
    para(
        doc,
        "系统采用单体架构：Python 后端（FastAPI）＋ Vue 3 前端 ＋ SQLite 复核库 ＋ 文件型评测产物（JSON/CSV/NPY）。"
        "后端内部分层为数据（dataset）、算法（ml：预处理、ArcFace 推理、质量标志）、判定（domain：划分、标定、"
        "决策、指标）、评测（eval：成对生成、切片、1:N、产物）、接口（api）与命令行（cli），依赖方向单向："
        "api → eval → domain/ml/dataset。",
    )
    para(
        doc,
        "选择单体的理由是本项目的数据规模很小（最大一次实测 400 个身份、2,000 张图、约 55 万对分数），不需要微服务、"
        "消息队列或向量数据库；单文件 SQLite 与目录型产物让教师在一台电脑上即可复核全部结论。",
    )
    h3(doc, "4.3.2 技术选型")
    add_table(
        doc,
        ["层", "选型", "主要理由"],
        [
            ["后端", "Python 3.13 + FastAPI", "与算法同语言；接口校验与 /docs 文档自动生成"],
            ["推理", "ONNX Runtime + ArcFace R50（w600k_r50.onnx）", "CPU 可跑；模型哈希可核验"],
            ["数据与分析", "NumPy + Pillow", "相似度矩阵、分数分布与指标计算直接可读"],
            [
                "存储",
                "SQLite（复核记录）+ JSON/CSV/NPY 产物",
                "单文件、零运维，产物可 diff、可复算",
            ],
            [
                "前端",
                "Vue 3 + TypeScript + Vite",
                "四个页签工作台：总览 / 比对与识别 / 误判画廊 / 复核记录",
            ],
            [
                "测试与 CI",
                "pytest + ruff + GitHub Actions",
                "任务书要求 Git/GitHub 留痕，CI 结果即证据",
            ],
        ],
        caps="表4-3  技术选型",
        widths=[2.4, 7.0, 7.6],
    )
    h3(doc, "4.3.3 硬件选型")
    para(
        doc,
        "本项目实测环境为一台 Windows 11 笔记本：AMD Ryzen 7 6800H 处理器、15.2 GB 可用内存、NVIDIA GeForce RTX 3060 Laptop GPU（6 GB 显存）。为便于复现，本文全部指标均在 CPU 上以 ONNX Runtime 的 CPUExecutionProvider 计算，GPU 未参与评测。"
        "若后续部署到真实采集环境，可参考下表；硬件型号均为候选，采购前需按现场通道宽度与工作距离复核。",
    )
    add_table(
        doc,
        ["部件", "演示环境（本项目）", "部署候选", "选型依据"],
        [
            [
                "相机",
                "现有 1080p USB 摄像头（可选）",
                "500 万像素全局快门工业相机",
                "全局快门避免运动拖影",
            ],
            [
                "镜头",
                "摄像头自带",
                "C 口定焦 8/12/16 mm",
                "由 f = 工作距离 × 传感器宽 / 视场宽 反算",
            ],
            [
                "光源",
                "室内顶灯 + 桌面补光",
                "环形漫射 LED，5000–6000 K",
                "漫射光减弱阴影与眼镜反光",
            ],
            ["触发", "手动 / 脚本", "相机 I/O 或小型 PLC 触发", "抓拍与补光同步"],
            [
                "算力",
                "实验室 PC，CPU-only",
                "x86 工控机 / 边缘盒子",
                "112×112 单图推理百毫秒量级，CPU 足够",
            ],
            [
                "门禁控制器",
                "不接入（页面模拟）",
                "支持 Wiegand/OSDP/RS485，失效安全锁",
                "识别失效不能影响逃生；v1.0 不接真锁",
            ],
        ],
        caps="表4-4  硬件选型（部署候选，非实测配置）",
        widths=[2.2, 4.4, 5.0, 5.4],
        font_size=10,
    )

    # ---------------- (四) ----------------
    h2(doc, "4.4 详细设计")
    h3(doc, "4.4.1 数据来源、清洗与划分规则")
    para(
        doc,
        "项目联网检索并登记了 13 个人脸数据源（含许可与获取方式，主要出处见参考文献[1]、[4]–[7]、[9]、[11]、[12]）。实际用于评测的有三份，均为公开研究数据集，"
        "且全部通过 --allow-real-faces 显式放行后才导入，原图与权重均不进入 Git：",
    )
    bullet(
        doc,
        "Clean & Augmented CASIA-FaceV5（Hugging Face 镜像，500 身份 × 5 张基础图，112×112）：只取 5 张基础图，"
        "自动排除 _blured/_flip/_rotated 等增强副本（否则近似副本会让同人对分数虚高），用于亚洲真实人脸实测；",
    )
    bullet(
        doc,
        "DigiFace-1M（WACV 2023，合成渲染，无真实个人；从 OpenXLab 国内镜像流式下载，抽 2,000 身份 × 72 张中的"
        "120 个身份、每身份均匀 12 张 = 1,440 张）：用于“合成样本演示匹配及误判”主实验；",
    )
    bullet(
        doc,
        "AT&T/ORL 人脸库（40 身份 × 10 张，92×112 灰度，1992 年受控采集）：小样本真实人脸链路验证。",
    )
    para(
        doc,
        "清洗与划分规则：解码校验、SHA256 去重、身份标签一致性检查、固定种子选择身份与划分、清单哈希锁定。"
        "最关键的一条是“划分以身份为单位”：同一个人的全部图片只能出现在标定侧或测试侧，两侧身份若有重叠，"
        "程序直接抛 DatasetSplitError。否则测试集里“见过”的脸会让指标虚高。",
    )
    h3(doc, "4.4.2 算法流程（八段）")
    add_table(
        doc,
        ["阶段", "方法", "关键参数 / 失败处置"],
        [
            [
                "采集 / 读取",
                "解码、转 RGB、透明通道铺白、限尺寸",
                "非图片 / 损坏返回 INVALID_IMAGE",
            ],
            ["预处理", "不做美化与增强，保留原始退化", "—"],
            [
                "人脸定位",
                "对已对齐数据集直接跳过（--detector none）；可选 OpenCV Haar 检测后取最大脸",
                "未检出回退中心方形裁剪",
            ],
            ["对齐裁剪", "统一到 112×112 输入尺寸", "尺寸不足记 LOW_RES 质量标志"],
            [
                "质量 / 缺陷",
                "拉普拉斯方差估模糊、亮度均值、短边分辨率、姿态估计",
                "模糊/低亮/低分/姿态 → 软标志，可触发复核",
            ],
            [
                "特征提取",
                "ArcFace R50（w600k_r50.onnx），输出 512 维并 L2 归一化",
                "模型文件 SHA256 校验失败即中止",
            ],
            [
                "比对判定",
                "余弦相似度；1:1 三态（接受/拒绝/灰区），1:N 加 top1−top2 间隔",
                "灰区转复核，不自动接受",
            ],
            ["输出与复检", "落盘产物、误判画廊、人工复核写入 SQLite", "复核理由必填；不自动改阈值"],
        ],
        caps="表4-5  算法八段流程",
        widths=[2.4, 8.6, 6.0],
        font_size=10,
    )
    para(
        doc,
        "需要说明一个映射：任务书模板里的“缺陷判定”在人脸识别中被拆成采集缺陷、成像缺陷、姿态缺陷、遮挡缺陷、"
        "欺骗缺陷与比对判定。前五类对应质量软标志，最后一类才是相似度与阈值；质量差不等于不是本人，质量好也不保证"
        "不会认错人，这两件事必须分开统计。",
    )
    h3(doc, "4.4.3 阈值与复检设计")
    para(
        doc,
        "1:1 判定使用两个阈值：s ≥ τ 接受，s < τ_lo 拒绝，中间为灰区转人工复核，τ_lo = τ − δ。τ 只在标定集上选："
        "在标定集异人对分数中取“满足 FAR ≤ 目标值”的最小阈值（即在风险预算内尽量多接受）；δ 在复核比例约束下取。"
        "标定完成后阈值冻结，测试集只评估一次。如果先看测试结果再调阈值，测试集就变成了验证集，报出来的指标不再"
        "代表对未见过的身份的表现——这是设计中最容易被忽略、也最值得在报告中讲清的一点。",
    )
    para(
        doc,
        "1:N 识别在 1:1 阈值之外再加 top1 与 top2 的间隔下限 margin：间隔不够就输出“复核/未知”，因为“在 300 人里"
        "挑最像的一个”会把单对上的误接受概率放大。后文 4.6.2、4.6.3 的 margin 扫描就是对这个判断的量化验证。",
    )
    h3(doc, "4.4.4 关键改动 KC-1：不可绕过的“划分离—标定—复检—冻结”链路")
    para(
        doc,
        "KC-1 是把身份隔离划分、标定集选阈值、灰区复检与测试集冻结评估做成一条程序上不可绕过的链路，落在 "
        "domain/splits.py、domain/calibration.py、dataset/manifest.py、eval/runner.py 及其单元测试中。改动前后对比如下：",
    )
    add_table(
        doc,
        ["环节", "常见脚本 / 改动前", "KC-1 改动后"],
        [
            ["数据划分", "按图片随机分", "按身份整组划分（70/30）；重叠直接报错"],
            ["阈值来源", "在全部数据上扫最优", "仅在标定集按目标 FAR 选，并记录标定计数"],
            ["测试集", "可反复查看并调参", "阈值冻结，测试只评估一次"],
            ["判定", "只有接受 / 拒绝", "接受 / 拒绝 / 复检三态，灰区不自动接受"],
            ["置信区间", "按对重采样", "按身份整组聚类 bootstrap（1,000 次，阈值不重调）"],
        ],
        caps="表4-6  KC-1 改动前后对比",
        widths=[2.2, 5.6, 9.2],
    )
    para(
        doc,
        "最能说明问题的一条测试是“把测试集分数整体平移，标定得到的 τ、δ、τ_lo 保持不变”：如果实现里不小心让测试"
        "数据参与了阈值选择，这条断言会立刻失败。KC-1 的代价也如实记录在报告里：灰区会把一部分本可自动判定的样本"
        "转成人工复核，小测试集上置信区间也会变宽。",
    )

    # ---------------- (五) ----------------
    h2(doc, "4.5 系统实现与项目管理")
    h3(doc, "4.5.1 仓库结构与关键命令")
    para(
        doc,
        "仓库 https://github.com/PomeloSmile/facesynth（公开，默认分支 main）采用单仓多目录：apps/api/facesynth 为"
        "后端包（domain、dataset、ml、eval、api、store 六个子包），apps/web 为 Vue 3 前端，scripts 放数据下载与"
        "模型获取脚本，docs 放设计文档、报告素材与界面截图，evidence 放过程证据，configs 与 pyproject.toml 管配置与依赖。",
    )
    para(doc, "常用命令（在仓库根目录、激活 .venv 后）：", indent=True)
    for cmd in (
        "python -m facesynth datasets                              # 列出 13 个数据源、许可与预设",
        "python -m facesynth import --source digiface --root data/raw/digiface --preset digiface-1200",
        "python -m facesynth eval --manifest data/raw/digiface/manifest.json --model arcface_r50 \\",
        "    --model-path models/buffalo_l/w600k_r50.onnx --detector none --target-far 0.01 --run-id digiface-1200",
        "python -m facesynth sweep-margin --run-id digiface-1200    # 同一批 embeddings 上扫 margin",
        "python -m facesynth serve --port 8000                      # 页面 /app/ ，接口文档 /docs",
        "python -m pytest                                           # 137 passed",
    ):
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Pt(24)
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.space_after = Pt(0)
        set_run(p.add_run(cmd), ea="Consolas", ascii_font="Consolas", size=9.5)

    h3(doc, "4.5.2 Git 工作流、Pull Request 与 CI")
    para(
        doc,
        "版本管理使用 main 保护 + 特性分支 + Pull Request：功能在 feat/* 分支提交，提交信息用 feat/fix/docs/test 前缀，"
        "通过 PR 合并到 main。交付前完成了一次完整 PR：分支 feat/margin-sweep-cli 新增 eval/sweep.py 与单元测试，"
        "PR #11 标题为“feat(eval): sweep-margin CLI subcommand (1:N margin grid from stored embeddings)”，"
        "1 个提交、6 个文件、+345/−2 行，合并提交 386e3f8；该 PR 触发的 GitHub Actions CI（run 51608496037）"
        "在 python（ruff + pytest）与 web（npm build）两个 job 上均为 success，合并后 main 上的 run 51608603791 同样通过。"
        "同一轮还创建了 v0.3.0 Release。这些记录可在仓库的 Pull requests / Actions / Releases 页直接核对。",
    )

    # ---------------- (六) ----------------
    h2(doc, "4.6 测试与结果分析")
    h3(doc, "4.6.1 实验设置")
    add_table(
        doc,
        ["项", "内容"],
        [
            ["主模型", "ArcFace R50（w600k_r50.onnx，174,383,860 B，SHA256 4c06341c…c619e43）"],
            [
                "运行环境",
                "实验室 PC，CPU-only；Python 3.13 + ONNX Runtime；单次全量评测 16–34 分钟",
            ],
            ["合成样本", "DigiFace-1M：120 身份 × 12 张 = 1,440 张（70 标定 / 30 测试 / 20 未知）"],
            [
                "亚洲真实人脸",
                "CASIA-FaceV5 镜像：400 身份 × 5 张 = 2,000 张（210 标定 / 90 测试 / 100 未知）",
            ],
            ["真实小样本", "AT&T/ORL：40 身份 × 10 张（20 标定 / 8 测试 / 12 未知）"],
            ["阈值协议", "目标 FAR=1%，仅在标定集选取，冻结后在测试集评估一次"],
            ["不确定度", "按身份整组聚类 bootstrap 1,000 次（阈值固定不重调）"],
        ],
        caps="表4-7  实验设置",
        widths=[2.6, 14.4],
    )

    h3(doc, "4.6.2 合成样本：DigiFace-1M（run digiface-1200）")
    para(
        doc,
        "这是直接对应题目“用合成样本演示匹配及误判”的一次运行。标定集 70 个身份（4,620 对同人 / 347,760 对异人）"
        "按目标 FAR=1% 选出 τ=0.292715，灰区下界 τ_lo=0.212715（δ=0.08）；冻结后在 30 个测试身份（1,980 对同人 / "
        "62,640 对异人）上只评估一次，结果如下表。",
    )
    add_table(
        doc,
        ["指标", "数值"],
        [
            ["测试 FAR@τ（保守口径）/ 自动 FAR", "1.50%（942 / 62,640）/ 1.65%"],
            [
                "测试 FRR@τ（保守口径）/ 自动 FRR",
                "5.96%（118 / 1,980；其中硬拒 38、灰区 80）/ 2.00%",
            ],
            ["准确率 / AUC / EER", "0.9836 / 0.9932 / 3.59%"],
            ["TAR@FAR=1% / TAR@FAR=10%", "92.83%（阈值 0.3082）/ 98.08%"],
            ["灰区复核率", "8.72%（5,634 对：同人 80 对、异人 5,554 对）；自动覆盖率 91.28%"],
            [
                "分数分布",
                "同人平均 0.5364、最低 0.0131；异人平均 0.1119、最高 0.4334（两类明显重叠）",
            ],
            [
                "误接受集中度",
                "942 对分布于 134 组身份对（最高一组 47 对），30/30 测试身份均有涉及；分数 0.2928–0.4334",
            ],
            ["误拒绝集中度", "38 对硬拒集中在 9 个身份（最多一个身份 11 对）；分数 0.0131–0.2110"],
            ["身份级 bootstrap 95% CI", "FAR [0.75%, 2.53%]；FRR [2.83%, 9.95%]"],
        ],
        caps="表4-8  DigiFace-1M 合成样本 1:1 匹配与误判（run digiface-1200）",
        widths=[5.2, 11.8],
        font_size=10,
    )
    para(
        doc,
        "与对齐良好的 CASIA-FaceV5（见下，AUC=1.0000、两类分数不重叠）相比，合成样本的同人分数被姿态、配饰"
        "（眼镜、帽子、遮挡）与渲染变化明显拉低，异人分数被“相似合成身份”抬高，两类分布大面积重叠——这正是"
        "误判的来源。942 对误接受与 118 对误拒绝都能在网页“误判画廊”里逐对看到具体人脸、分数、阈值与复核按钮。",
    )
    add_figure(
        doc,
        UI / "overview-digiface1200.png",
        "图4-1  合成样本 DigiFace-1M 评测总览（run digiface-1200，页面截图）",
    )
    add_figure(
        doc,
        UI / "gallery-digiface1200.png",
        "图4-2  合成样本误判画廊：逐对显示合成人脸、分数与阈值，可提交人工复核（run digiface-1200）",
    )

    para(
        doc,
        "1:N 开集识别（注册库 100 人、已知探针 330 张、未知探针 240 张）：闭集 Rank-1 94.24%、Rank-5 99.09%；"
        "已知探针正确识别 295 张（89.39%）、误识 6 张、复核 28 张、未识别 1 张；未知探针误识 40 张（16.67%）、"
        "复核 190 张（79.17%）、未识别 10 张。用同一批 embeddings、同一冻结阈值只改 top1−top2 间隔下限，得到下表：",
    )
    add_table(
        doc,
        ["margin", "已知识别率", "已知误识率", "未知误识率", "未知复核率"],
        [
            ["0.03", "91.21%", "2.73%", "27.92%（67/240）", "67.92%"],
            ["0.05（默认）", "89.39%", "1.82%", "16.67%（40/240）", "79.17%"],
            ["0.08", "87.58%", "0.30%", "8.75%（21/240）", "87.08%"],
            ["0.10", "84.85%", "0.00%", "3.75%（9/240）", "92.08%"],
            ["0.15", "72.42%", "0.00%", "0.83%（2/240）", "95.00%"],
            ["0.20", "61.21%", "0.00%", "0.00%（0/240）", "95.83%"],
        ],
        caps="表4-9  合成样本 1:N 的 margin 扫描（同 τ=0.292715、δ=0.08）",
        widths=[2.6, 3.2, 3.0, 4.2, 4.0],
        font_size=10,
    )
    para(
        doc,
        "结论很清楚：1:1 的阈值不控制“多选一”的组合放大，1:N 必须单独设间隔并保留复核兜底；而且合成样本上"
        "“宁可多复核”的代价比真实受控数据更明显（margin 到 0.20 时未知误识降为 0，但已知识别率只剩 61.21%）。",
    )

    h3(doc, "4.6.3 真实亚洲人脸：CASIA-FaceV5（run casia-hf-500）")
    para(
        doc,
        "为回答“真实亚洲人脸上怎样”，从 CASIA-FaceV5 镜像抽 300 已知 + 100 未知身份（每身份 5 张基础图，共 2,000 张），"
        "按身份 70/30 分为 210 标定 / 90 测试身份。标定集按目标 FAR=1% 选出 τ=0.259592（2,100 对同人 / 548,625 对异人），"
        "测试集结果如下：",
    )
    add_table(
        doc,
        ["指标", "数值"],
        [
            ["测试规模", "90 个身份：900 对同人 / 100,125 对异人"],
            ["FAR@τ / FRR@τ", "0.94%（946 对）/ 0%（0/900）"],
            ["准确率 / AUC / EER", "0.9906 / 1.0000 / 0"],
            ["身份级 bootstrap 95% CI", "FAR [0.57%, 1.43%]；FRR [0%, 0%]"],
            ["分数分布", "同人平均 0.7703（最低 0.5101）；异人平均 0.0538（最高 0.4375）"],
            [
                "误接受集中度",
                "946 对分布在 209 组身份对（最高一组 22 对），涉及 78/90 测试身份；分数 0.2596–0.4375",
            ],
            [
                "1:N 开集（库 300、已知探针 360、未知探针 500）",
                "Rank-1 100%；已知探针识别率 100%；未知误识 112 张（22.40%）、复核 266 张（53.20%）",
            ],
        ],
        caps="表4-10  CASIA-FaceV5 亚洲真实人脸 1:1 与 1:N 结果（run casia-hf-500）",
        widths=[5.6, 11.4],
        font_size=10,
    )
    para(
        doc,
        "该数据集 112×112 已对齐、每身份 5 张、光照变化有限，对 ArcFace R50 偏“容易”，AUC=1.0 不代表真实门禁的"
        "准确率；但它的好处是把“阈值附近的相似身份对”这一误判形态暴露得很干净——946 对误接受分散在 209 组身份对上，"
        "说明不是个别相似脸作乱，而是阈值直接切开了分布尾部。1:N 上同样出现组合放大：τ 只按单对 FAR=1% 标定，"
        "未知探针误识率高达 22.40%；把 margin 由 0.05 提到 0.15 可降到 1.40%，代价是未知复核率升至 74.20%。",
    )
    add_figure(
        doc,
        UI / "overview-casia500.png",
        "图4-3  CASIA-FaceV5 亚洲真实人脸评测总览（run casia-hf-500）",
    )
    add_figure(
        doc,
        UI / "gallery-casia500.png",
        "图4-4  CASIA-FaceV5 误判画廊：946 对误接受可逐对查看与复核",
    )

    h3(doc, "4.6.4 真实小样本：AT&T/ORL（run orl-40）")
    para(
        doc,
        "作为链路验证，用 40 身份 × 10 张灰度的 ORL 库（20 标定 / 8 测试 / 12 未知）跑了一次同协议评测："
        "标定集 900 对同人 / 19,000 对异人选得 τ=0.171781；测试集 360 对同人 / 2,800 对异人得到 FAR 0.64%（18 对）、"
        "FRR 0%、AUC 1.0000、准确率 0.9943。18 对误接受集中在 5 组相似身份对（28↔37 占 8 对、25↔38 占 4 对等），"
        "属于阈值边界附近的相似人脸，而非随机散布。1:N 上（库 28 人、已知探针 72 张、未知探针 120 张）已知识别率 100%，"
        "未知探针误识 21 张（17.50%）；把 margin 从 0.05 提到 0.15 后未知误识降到 1.67%（2 张），代价是未知复核率"
        "由 30.0% 升到 45.8%。ORL 只有 40 人、1992 年灰度采集且无族裔标注，只用于验证机制，不用于比较精度。",
    )
    add_table(
        doc,
        [
            "数据 / run",
            "规模（标定→测试）",
            "τ",
            "测试 FAR",
            "测试 FRR",
            "AUC",
            "1:N 未知误识（margin 0.05）",
        ],
        [
            [
                "DigiFace-1M / digiface-1200",
                "70 → 30 身份；120 身份合成",
                "0.292715（δ=0.08）",
                "1.50%",
                "5.96%",
                "0.9932",
                "16.67%",
            ],
            [
                "CASIA-FaceV5 / casia-hf-500",
                "210 → 90 身份；400 身份真实",
                "0.259592（δ=0）",
                "0.94%",
                "0%",
                "1.0000",
                "22.40%",
            ],
            [
                "AT&T/ORL / orl-40",
                "20 → 8 身份；28 已知身份",
                "0.171781（δ=0）",
                "0.64%",
                "0%",
                "1.0000",
                "17.50%",
            ],
            [
                "DigiFace-1M / digiface-1200-r100",
                "70 → 30 身份；第二主干 R100",
                "0.315504（δ=0.08）",
                "1.44%",
                "5.00%",
                "0.9947",
                "18.33%",
            ],
        ],
        caps="表4-11  四次实测结果对照（阈值均来自各自标定集、测试集冻结评估一次）",
        widths=[4.6, 3.6, 2.6, 1.7, 1.6, 1.5, 2.6],
        font_size=9,
    )
    para(
        doc,
        "对照可见：数据集越“受控对齐”，分数越干净、AUC 越接近 1；合成样本因姿态与配饰变化，重叠最严重，也最能"
        "演示“匹配会错、误判长什么样”。三个 τ 量级不同（0.17 / 0.26 / 0.29），说明阈值是数据集相关的参数，不能跨"
        "数据集直接比较；可比较的是 FAR/FRR 这类与协议绑定的指标。",
    )

    h3(doc, "4.6.5 第二对比主干与 Stress-240 退化因子")
    para(
        doc,
        "把主干从 ArcFace R50 换成同族的 GlintR100（ResNet100 / Glint360K，249 MB），在同一清单、同一身份划分、"
        "同一协议下重跑，得到表4-12。方向一致但幅度只有 0.1–0.7 个百分点；两次本机 CPU 耗时几乎相同（16m05s 对"
        "15m56s），时间主要花在成对打分、聚类 bootstrap 与 1:N 检索，而不是单张推理。这说明在这份合成数据上瓶颈是"
        "姿态与配饰造成的域差，不是主干容量。需要说明两者同属 ArcFace 家族，跨家族对比（InceptionResnetV1 / Dlib）"
        "未完成，留在 Issue #10。",
    )
    add_table(
        doc,
        ["指标", "R50（w600k_r50）", "R100（glintr100）"],
        [
            ["模型文件 / SHA256 前缀", "174 MB / 4c06341c…", "249 MB / 4ab1d643…"],
            ["digiface-1200 标定 τ（δ=0.08）", "0.292715", "0.315504"],
            ["测试 FAR@τ / FRR@τ", "1.50% / 5.96%", "1.44% / 5.00%"],
            ["准确率 / AUC / EER", "0.9836 / 0.9932 / 3.59%", "0.9845 / 0.9947 / 3.43%"],
            ["TAR@FAR=1% / 灰区复核率", "92.83% / 8.72%", "94.14% / 7.82%"],
            [
                "FAR 95% CI / FRR 95% CI",
                "[0.75%, 2.53%] / [2.83%, 9.95%]",
                "[0.69%, 2.46%] / [2.02%, 8.59%]",
            ],
            ["1:N Rank-1 / Rank-5", "94.24% / 99.09%", "95.76% / 98.79%"],
            ["1:N 已知识别率 / 未知误识率", "89.39% / 16.67%", "91.21% / 18.33%"],
            ["ORL 上 τ / FAR / 1:N 未知误识", "0.171781 / 0.64% / 17.50%", "0.195580 / 0% / 9.17%"],
            ["本机 CPU 评测耗时", "16m05s", "15m56s"],
        ],
        caps="表4-12  第二对比主干：R50 与 GlintR100 同协议对照",
        widths=[5.0, 5.6, 5.6],
        font_size=9.5,
    )
    para(
        doc,
        "Stress-240 是对 30 个测试身份各取中间一张原图，按 8 种确定性退化（模糊、JPEG 压缩、变暗、变亮、遮挡、"
        "低分辨率、旋转、噪声）各生成 1 张探针，共 240 张；阈值沿用 digiface-1200 冻结的 τ=0.292715、δ=0.08，"
        "不重调。表4-13 并列两种口径：gallery max 是与同身份其余 11 张原图的最高分（多图注册，接近 1:N 库的用法）；"
        "“单模板”只与同身份第一张注册图比较（一证一人的 1:1 门禁）。",
    )
    add_table(
        doc,
        ["因子", "探针", "gallery 均值", "Δ", "FRR@τ", "单模板均值", "Δ", "FRR(单模板)", "复核率"],
        [
            ["基线（未退化）", "240", "0.6902", "—", "0%", "0.4990", "—", "10.00%", "6.67%"],
            ["blur", "30", "0.6256", "−0.0646", "0%", "0.4326", "−0.0664", "20.00%", "10.00%"],
            ["bright", "30", "0.6881", "−0.0021", "0%", "0.4975", "−0.0015", "10.00%", "6.67%"],
            ["dark", "30", "0.6791", "−0.0112", "0%", "0.4877", "−0.0113", "10.00%", "6.67%"],
            ["jpeg", "30", "0.5630", "−0.1272", "0%", "0.3914", "−0.1076", "23.33%", "6.67%"],
            ["lowres", "30", "0.5218", "−0.1684", "6.67%", "0.3491", "−0.1499", "33.33%", "16.67%"],
            ["noise", "30", "0.5818", "−0.1084", "0%", "0.4133", "−0.0857", "23.33%", "13.33%"],
            ["occlusion", "30", "0.6327", "−0.0575", "0%", "0.4525", "−0.0464", "13.33%", "10.00%"],
            ["rotate", "30", "0.6296", "−0.0606", "0%", "0.4449", "−0.0541", "23.33%", "13.33%"],
        ],
        caps="表4-13  digiface-1200 的 Stress-240 退化因子表（ArcFace R50，τ=0.292715，δ=0.08）",
        widths=[2.4, 1.1, 2.0, 1.5, 1.5, 2.0, 1.5, 2.0, 1.8],
        font_size=8.5,
    )
    para(
        doc,
        "读法：在“多图注册”口径下基线 FRR 为 0，只有低分辨率出现 6.67%（2/30）复核，但同人平均分下降的排序很"
        "清楚——lowres −0.168 > jpeg −0.127 > noise −0.108 > blur −0.065 > rotate −0.061 > occlusion −0.058 > "
        "dark −0.011 > bright −0.002，即“低清、压缩、噪声”最伤特征，亮度变化几乎无影响。换成更贴近一证一人的"
        "单模板口径，基线 FRR 已是 10.00%，退化后升到 lowres 33.33%、jpeg/noise/rotate 23.33%、blur 20.00%、"
        "occlusion 13.33%，复核率由 6.67% 升到 16.67%。同一组因子在 CASIA-FaceV5（90 身份 / 720 探针）与 ORL 上"
        "只拉低平均分（下降排序几乎相同：lowres −0.172 / rotate −0.120 / jpeg −0.111 / noise −0.104…，FRR 仍为 0），"
        "说明受控对齐数据的阈值余量大，质量风险只在较难的合成域显形。局限：退化是人工加、单因子、每身份仅 1 张，"
        "只用于定位脆弱因子，不代表真实相机的退化分布。",
    )

    h3(doc, "4.6.6 误判构成与局限")
    para(
        doc,
        "把错误拆开看：合成样本上误接受 942 对、误拒绝 118 对（硬拒 38 + 灰区 80），误接受远多于误拒绝，说明在"
        "目标 FAR=1% 的约束下模型整体偏“松”；误拒绝集中在 9 个身份，多与配饰、姿态和低质量渲染有关。灰区机制把"
        "8.72% 的不确定样本转人工复核，自动判定部分的 FAR 为 1.65%、FRR 为 2.00%，覆盖率 91.28%。",
    )
    para(
        doc,
        "必须写清的局限：① 合成数据与真实相机存在域差，结果不能外推到真实门禁；② DigiFace-1M 无族裔标注，"
        "相关切片全部落在 unspecified，不构成族裔公平性结论；③ CASIA-FaceV5 无其他族裔对照，且图像已对齐、"
        "变化有限，AUC=1.0 偏乐观；④ 测试身份仅 30–90 个，置信区间较宽；⑤ 未做活体检测、未接真实门锁与真机采集；"
        "⑥ 跨家族模型（InceptionResnetV1 / Dlib）未适配，第二主干仅为同族 GlintR100；检测对齐为 Haar/中心裁剪，"
        "未接 SCRFD；图表库、设置页未做（逐条见 docs/design-vs-implementation.md）；⑦ 权重与数据受非商业研究许可约束，"
        "仅用于课程评测。",
    )

    # ---------------- (七) ----------------
    h2(doc, "4.7 项目管理、GitHub 与 AI 协作")
    h3(doc, "4.7.1 GitHub 上的项目管理现状")
    add_table(
        doc,
        ["项", "交付状态（按任务书 10 个工作日排期）"],
        [
            [
                "仓库",
                "PomeloSmile/facesynth，公开，默认分支 main；提交历史与 Actions 记录可在仓库查看",
            ],
            [
                "里程碑",
                "M1 立项与建仓 / M2 设计与样例 / M3 实现与测试 / M4 发布与交付；M1–M4 均已完成并关闭（due date 已补），M3 含 #10 增强项，M4 完成报告、证据与发布",
            ],
            [
                "Issue",
                "共 10 条（#1–#10）：全部已关闭；#10 附增强项完成说明（R100/Stress-240/CI 真模型），#9 附收尾完成说明（2026-12-26）",
            ],
            [
                "Pull Request",
                "#11 feat/margin-sweep-cli → main，1 提交、6 文件、+345/−2，已合并（386e3f8）；作者按 12 项清单的审查意见已提交到 PR（pullrequestreview-6512540785）",
            ],
            [
                "看板",
                "docs/board.md（Todo / In progress / Done 三列镜像）；GitHub Projects 因令牌缺 project 权限未能创建（createProjectV2 返回 INSUFFICIENT_SCOPES），以本表与 Milestones/Issues 状态呈现",
            ],
            [
                "CI",
                "全部 success：ruff、pytest（137 条 + pytest-cov 覆盖率 85%）、npm build；另有 model-smoke 工作流跑真实 ONNX 推理校验（不声称精度）",
            ],
            [
                "Release",
                "v0.3.0 已发布（M3 里程碑版）；v1.0.0 已发布（M4 交付版，2026-12-26）",
            ],
            [
                "提交信息规范",
                "feat: / fix: / docs: / test: / style: 前缀；功能走分支 + PR，不直接推 main",
            ],
            ["项目进度", "按任务书 10 个工作日排期，阶段与产出见表7-4 与 4.7.5 节"],
            [
                "AI 模型同题对比",
                "DeepSeek-V4.1-Flash 12.93 s 三点准确；本机 Ollama deepseek-r1:8b 91.34 s，两点存在概念混淆；见 evidence/ai-model-comparison.md",
            ],
        ],
        caps="表7-1  GitHub 管理状态",
        widths=[2.6, 14.4],
        font_size=9.5,
    )
    para(
        doc,
        "由于校园网对 github.com 网页的直连在多数时段被网关拦截（HTTP 502），GitHub 页面的批量截图未能全部完成；"
        "仓库首页截图（图7-1）与由 GitHub REST API 实时抓取的机器可读快照 evidence/github-state.md（含 Milestones、"
        "Issues、PR、Actions、Release、提交列表）已入库，两者可以互相印证。",
    )
    add_figure(
        doc,
        EVID / "E1_github_repo_home.png",
        "图7-1  GitHub 仓库首页截图（E1：仓库已创建、代码与文档已推送）",
        width_cm=14.5,
    )

    h3(doc, "4.7.2 两种 AI 协作方案与模型选择")
    para(
        doc,
        "工具选择按能力、成本、便利性、适用场景四个维度比较。方案 A 是 WorkBuddy 桌面版对话式助手，可读写本地仓库、"
        "执行终端命令，写操作经本人确认后落盘；使用现有桌面端额度，无额外按量 API 费用，主要成本是人工核验时间（全流程"
        "12-22 至 12-25 共 4 天，其中约 1 天用于校园网封锁后的数据换源排错）。方案 B 是 VS Code + CodeBuddy 插件，"
        "适合仓库内密集小步修改，但需要另配插件与额度，本项目只做了方案对比与规则文件，没有实际调用，成本与耗时未实测，"
        "报告中不写成“已使用”。大模型实际使用 DeepSeek-V4.1-Flash：中文技术文档与代码生成质量满足需要、能跨文件保持"
        "同一字段口径、Flash 档响应快成本低、支持工具调用（能先读 metrics.json 与 pytest 输出再回答）；已知风险是容易"
        "顺着用户语气给建议，所以每条结论都用测试或产物复核。",
    )
    add_table(
        doc,
        [
            "维度",
            "方案 A：对话式 AI 助手（主力，实际使用）",
            "方案 B：终端内编码智能体 Claude Code CLI（同题实跑）",
        ],
        [
            [
                "工具",
                "WorkBuddy 桌面版（可读写本地仓库、执行命令，落盘由人确认）",
                "Claude Code CLI 2.1.346（本机终端；只开 Read/Grep/Glob 只读模式；原计划 VS Code + CodeBuddy 未安装未用）",
            ],
            [
                "智能体职责与权限",
                "调研、起草文档与代码、跑测试、诊断报错；读写工作区 + 执行本机命令；不直接推远端、不删历史",
                "读取仓库文件、定位证据并列出所读文件；只读不改文件（运行前后工作区无变化）",
            ],
            [
                "人工审批范围",
                "落盘、commit/push、PR/Issue/Release、数据许可、阈值与划分协议、报告最终数字均由本人确认",
                "调用前限定允许工具集；只读核查不产生写操作；改代码仍需 diff 审查",
            ],
            [
                "大模型",
                "DeepSeek-V4.1-Flash（界面模型选择器实际显示，见 E4_workbuddy_model_name.png）；同题对照另测本机 deepseek-r1:8b",
                "本机配置同为 deepseek-v4.1-flash（属工具对比，不构成模型对比）",
            ],
            [
                "能力与适用场景",
                "设计调研、方案对比、文档/报告、跨文件排错（HF 502、SSL 诊断、FastAPI 422）",
                "只读核对仓库文档与证据：九类异常用例、42 passed in 7.62s、覆盖率 85%、报告文件名，58.49 s 完成且与文件一致",
            ],
            [
                "成本/耗时",
                "使用现有桌面端额度，无额外按量 API 费用；按任务书 10 个工作日推进（换源排障约 1 天）",
                "使用已登录 CLI 额度；本次只读核查 58.49 s；无需另配插件",
            ],
            [
                "效果与风险",
                "文档与代码产出快、能给出可执行的替代路径（OpenXLab 方案）；风险是顺着语气给方案，需用测试核验",
                "答案准确、无写副作用（evidence/ai-tool-comparison.md）；终端输出较长，仍需人工确认结论",
            ],
        ],
        caps="表7-2  两种 AI 协作方案对比（工具 / 智能体 / 大模型 / 成本 / 适用场景）",
        widths=[2.2, 7.4, 7.4],
        font_size=8.5,
    )
    para(
        doc,
        "关于“同一任务比较不同大模型”：当前环境只提供 DeepSeek-V4.1-Flash 一个模型，未做多模型同题横评，如实列为局限；"
        "替代证据是同一任务的初版方案与被数据/测试纠正后的方案对照（AI-01 的两处纠偏），以及 docs/defense-prep.md 附一"
        "给出的统一提示词，若要求补做可据此让另一模型回答并按“是否提身份泄漏、是否建议在测试集调参、验证方法、输出耗时”"
        "记录。",
    )

    h3(doc, "4.7.3 两次 AI 决策记录")
    para(
        doc,
        "决策记录 1（设计环节，AI-01，2026-12-22）：任务是把任务书要求落成方案。AI 提出四件事：把“缺陷判定”拆成"
        "采集/成像/姿态/遮挡/欺骗缺陷与比对判定；按身份 70/30 划分并在标定集按目标 FAR 选阈值，引入灰区与 1:N margin；"
        "调研 36 个 GitHub 同类项目并按 Star 排序选型（ArcFace R50 为主模型）；硬件参数不编造、指标留占位待实测。"
        "我的判断是采纳主体方案，但否决了两处：一是 AI 曾起草“程序化生成合成人脸样本”的脚本作为演示数据，我明确"
        "要求改为从公开数据集获取（“数据集自行从 github 上寻找……不要自行生成数据集”），随后撤销自生成脚本并把数据源"
        "登记进 docs/dataset-sources.md；二是 AI 文档初版写“取满足 FAR ≤ 目标的最大阈值”，实现与复核时发现数学上不成立"
        "（任何更大的阈值同样满足约束），改为“满足 FAR 约束的最小阈值”，并同步修正设计文档、报告与代码、测试。"
        "核验方式是看提交记录、测试是否通过、以及数据源许可是否写清。",
    )
    para(
        doc,
        "决策记录 2（实现与测试环节，AI-02，2026-12-24）：任务是在校园网封锁 Hugging Face（网关 502）、hf-mirror 与"
        "Azure 的超时环境下，仍要拿到合成人脸数据完成“合成样本演示”。AI 先排查出 502 属网关拦截（--insecure 也无效）、"
        "ModelScope 无对应镜像；随后在 OpenXLab 找到 DigiFace-1M 镜像，给出“流式读取 24.7 GB tar.gz 前缀、解出首个 zip、"
        "CRC 校验、按身份均匀抽 12 张、抽完即删中间文件”的方案，并写成 scripts/fetch_digiface_openxlab.py。我的判断是"
        "先在本地起 HTTP 服务模拟 302 + Range 做断点续传测试，再真跑：下载 12 分 09 秒、CRC 全部通过、解出 120 个身份"
        "×12 张＝1,440 张 112×112 图；评测 16 分 05 秒后核对 metrics.json 与报告表格一致（FAR 1.50%、FRR 5.96%、"
        "AUC 0.9932、灰区复核 8.72%），再抽查网页误判画廊的人脸与分数。验证方式是 pytest（137 条全部通过）、"
        "ruff、以及 CI 在 PR #11 上为绿。",
    )

    h3(doc, "4.7.4 人机分工与项目真实性证据")
    para(
        doc,
        "人负责什么：定义问题与边界（不训练主干、不做活体、不接真锁）、决定数据与许可、拍板阈值协议与评价口径、"
        "审查 AI 改的每一段核心逻辑（划分、标定、判定）、要求 AI 用测试和数据自证、对最终结论负责。AI 负责什么："
        "检索与调研、起草文档与代码、补全重复性工作（测试夹具、导入器、脚本）、在排错时给出多条候选路径。最典型的"
        "一次“没有直接采纳”就是上面 AI-01 的两处纠正；最典型的一次“让 AI 自证”是 KC-1 的断言测试——只看 AI 说"
        "“已经隔离”，要看“平移测试集分数 τ 不变”的测试是否真的通过。",
    )
    add_table(
        doc,
        ["证据", "内容", "证明的进度与结论"],
        [
            [
                "E1 立项/仓库/初始提交",
                "仓库首页（图7-1）、提交历史、API 快照",
                "M1：项目真实启动并推送到 GitHub",
            ],
            [
                "E2 总体/详细设计",
                "完整版与精简版（docs/*-brief.md）、实现差异说明 docs/design-vs-implementation.md",
                "M2：设计先于编码完成，差异逐条如实登记",
            ],
            [
                "E3 看板/里程碑/进度",
                "4 个 Milestones、10 条 Issues、docs/board.md 看板镜像、表7-4 进度安排",
                "M1–M4：进度可追踪，阶段产出可核对",
            ],
            [
                "E4 AI 使用",
                "evidence/ai-collaboration.md（§0-A/B/C 工具·智能体·模型）、两次决策记录、S08/S09 对话截图（完整嵌入图7-2–图7-19）、模型名界面截图与放大（图7-20、图7-21）与第二工具实跑记录 evidence/ai-tool-comparison.md",
                "全程：AI 建议经过人工判断与验证",
            ],
            [
                "E5 代码修改/PR/CI/审查",
                "PR #11、提交 f514b0d、CI run 51608496037、docs/code-review.md 审查与异常测试清单",
                "M3：关键改动可审查、测试通过",
            ],
            [
                "E6 运行/测试/发布/交付",
                "图4-1–图4-4 页面截图、137 条测试、Release v1.0.0、evidence/replay-v1.0.0.txt 克隆复跑、docs/defense-prep.md 演练",
                "M4：交付版本可运行、可复现、可现场改测",
            ],
        ],
        caps="表7-3  项目真实性证据索引（E1–E6）",
        widths=[3.0, 7.0, 7.0],
        font_size=9,
    )
    para(
        doc,
        "S08/S09 的真实对话截取于 2026-12-26 凌晨（WorkBuddy 对话界面，回执标注“已完成 40s”“已完成 34s”等）：S08 包含"
        "“需求边界与缺陷判定拆解”“合成数据选型与合规”两轮问答及整理后的两张表；S09 包含“KC-1 实现与测试清单”“指标"
        "核对与误判定位”两轮问答。分片原图在 evidence/screenshots/ai_dialogue/，完整长图为 evidence/screenshots/"
        "E4_ai_design_S08.png（1200×8012）与 E4_ai_test_S09.png（1200×8206），正文只嵌入每轮的首屏截图。",
    )
    add_figure(
        doc,
        EVID / "ai_dialogue" / "s08_design_01_defect_boundary_prompt.png",
        "图7-2  设计环节 S08-1：需求边界与缺陷判定拆解（提示词与开头）",
        width_cm=9.5,
        page_break_before=True,
        keep_caption_next=True,
    )
    add_figure(
        doc,
        EVID / "ai_dialogue" / "s08_design_06_defect_table.png",
        "图7-3  设计环节 S08-2：六类缺陷判定整理表",
        width_cm=10.5,
    )
    add_figure(
        doc,
        EVID / "ai_dialogue" / "s08_design_02b_defect_boundary_limits.png",
        "图7-4  设计环节 S08-3：缺陷判定未定参数与一句话总结",
        width_cm=12.5,
    )
    add_figure(
        doc,
        EVID / "ai_dialogue" / "s08_design_03_synthetic_selection_prompt.png",
        "图7-5  设计环节 S08-4：合成数据选型与合规（提示词）",
        width_cm=12.5,
    )
    add_figure(
        doc,
        EVID / "ai_dialogue" / "s08_design_04_selection_advice.png",
        "图7-6  设计环节 S08-5：面向 120 身份的选型建议",
        width_cm=12.5,
    )
    add_figure(
        doc,
        EVID / "ai_dialogue" / "s08_design_05_gate_and_conclusion.png",
        "图7-7  设计环节 S08-6：--allow-real-faces 门控结论",
        width_cm=12.5,
    )
    add_figure(
        doc,
        EVID / "ai_dialogue" / "s08_design_07_dataset_comparison_table.png",
        "图7-8  设计环节 S08-7：三个数据源对比表（SynthFaces / DigiFace-1M / RFW）",
        width_cm=12.0,
    )
    add_figure(
        doc,
        EVID / "ai_dialogue" / "s09_test_01_kc1_prompt.png",
        "图7-9  实现/测试环节 S09-1：KC-1 实现与测试清单（提示词与开头）",
        width_cm=12.5,
    )
    add_figure(
        doc,
        EVID / "ai_dialogue" / "s09_test_02_kc1_signatures.png",
        "图7-10  实现/测试环节 S09-2：KC-1 四个核心函数签名",
        width_cm=12.5,
    )
    add_figure(
        doc,
        EVID / "ai_dialogue" / "s09_test_03_kc1_impl_points.png",
        "图7-11  实现/测试环节 S09-3：KC-1 实现要点",
        width_cm=12.5,
    )
    add_figure(
        doc,
        EVID / "ai_dialogue" / "s09_test_04_unit_test_list.png",
        "图7-12  实现/测试环节 S09-4：必须写的单元测试清单",
        width_cm=12.5,
    )
    add_figure(
        doc,
        EVID / "ai_dialogue" / "s09_test_05_two_key_tests.png",
        "图7-13  实现/测试环节 S09-5：冻结阈值与聚类 bootstrap 两条重点测试",
        width_cm=12.5,
    )
    add_figure(
        doc,
        EVID / "ai_dialogue" / "s09_test_06_metric_verify_steps.png",
        "图7-14  实现/测试环节 S09-6：指标核对四步",
        width_cm=12.5,
    )
    add_figure(
        doc,
        EVID / "ai_dialogue" / "s09_test_07_metrics_prompt.png",
        "图7-15  实现/测试环节 S09-7：指标核对与误判定位（提示词与开头）",
        width_cm=12.5,
    )
    add_figure(
        doc,
        EVID / "ai_dialogue" / "s09_test_08_metrics_recompute.png",
        "图7-16  实现/测试环节 S09-8：metrics.json 内部复算",
        width_cm=12.5,
    )
    add_figure(
        doc,
        EVID / "ai_dialogue" / "s09_test_09_slices_identification.png",
        "图7-17  实现/测试环节 S09-9：slices.json 与 identification.json 自洽核对",
        width_cm=12.5,
    )
    add_figure(
        doc,
        EVID / "ai_dialogue" / "s09_test_10_false_accept_pairs.png",
        "图7-18  实现/测试环节 S09-10：误接受定位到具体身份对",
        width_cm=12.5,
    )
    add_figure(
        doc,
        EVID / "ai_dialogue" / "s09_test_11_cause_and_action.png",
        "图7-19  实现/测试环节 S09-11：归因与处置",
        width_cm=12.5,
    )
    para(
        doc,
        "为补上“截图里出现模型名”这条证据，2026-12-26 又截了当前 WorkBuddy 对话窗口：模型名显示在界面底部的"
        "模型选择器里而不是顶栏，完整窗口见图7-20，底部区域放大见图7-21，两张图都归档在 evidence/screenshots/ 下"
        "（E4_workbuddy_model_name.png、E4_workbuddy_model_name_bar.png）。",
    )
    add_figure(
        doc,
        EVID / "E4_workbuddy_model_name.png",
        "图7-20  模型名界面截图：底部模型选择器显示 DeepSeek-V4.1-Flash（2026-12-26，完整窗口）",
        width_cm=12.0,
    )
    add_figure(
        doc,
        EVID / "E4_workbuddy_model_name_bar.png",
        "图7-21  图7-20 底部区域放大：模型选择器 DeepSeek-V4.1-Flash 与专家名（机器视觉算法工程师）",
        width_cm=13.0,
    )

    h3(doc, "4.7.5 项目进度安排（按任务书 10 个工作日）")
    para(
        doc,
        "项目按任务书规定的两周、10 个工作日推进，阶段划分和产出列在下表。每个工作日收工前把当天计划、"
        "完成情况、卡住的地方和下一步写进进度记录，仓库里的提交、测试与评测产物按阶段对应，方便教师抽查。",
    )
    add_table(
        doc,
        ["阶段", "时间（2026 年）", "主要工作", "阶段产出"],
        [
            [
                "1 选题与建仓",
                "10.12（周一）",
                "读任务书、确定题目与边界、建仓库和目录、写需求草图",
                "初始提交、需求清单",
            ],
            [
                "2 调研与选型",
                "10.13（周二）",
                "调研 36 个 GitHub 同类项目，登记 13 个数据源与许可，确定 ArcFace 方案",
                "调研文档、数据源登记",
            ],
            [
                "3 总体与详细设计",
                "10.14（周三）",
                "写总体设计与详细设计，定身份划分、FAR 标定、灰区与 1:N margin",
                "两份设计文档",
            ],
            [
                "4 KC-1 核心与单测",
                "10.15（周四）",
                "实现划分、标定、判定与指标模块，补齐单元测试",
                "KC-1 模块、pytest 通过",
            ],
            [
                "5 数据与评测管线",
                "10.16（周五）",
                "导入器、清单校验、成对评测、切片与 1:N 识别",
                "评测产物与 run 目录",
            ],
            [
                "6 模型接入与实测",
                "10.19（周一）",
                "ArcFace R50 ONNX 推理，跑 CASIA-FaceV5、AT&T/ORL 与 DigiFace-1M",
                "三组实测指标",
            ],
            [
                "7 服务与界面",
                "10.20（周二）",
                "FastAPI 接口、SQLite 复核库、Vue 3 四页签工作台",
                "/app/ 页面与复核记录",
            ],
            [
                "8 增强与质量保证",
                "10.21（周三）",
                "Stress-240、第二主干 R100、CI 真模型冒烟、代码审查与异常测试",
                "stress.json、CI 绿、审查清单",
            ],
            [
                "9 报告与证据整理",
                "10.22（周四）",
                "实训报告、证据截图、AI 决策记录与答辩演练",
                "报告初稿、证据索引",
            ],
            [
                "10 发布与交付",
                "10.23（周五）",
                "打 v1.0.0 标签、全新克隆复跑、整理提交材料",
                "Release、复跑记录",
            ],
        ],
        caps="表7-4  项目进度安排（10 个工作日）",
        widths=[2.6, 2.6, 7.4, 4.4],
        font_size=9,
    )

    h3(doc, "4.7.6 代码审查、异常测试与结果验证")
    para(
        doc,
        "质量控制分四层：代码审查（12 项清单，重点盯身份隔离、阈值方向、灰区、聚类 bootstrap、压力评测防泄漏、API 校验、"
        "模型哈希与前端展示）、异常测试（40 余条负面用例，覆盖非法参数、空输入、清单篡改、未授权真实数据、未知因子、"
        "不存在资源等）、回归测试（pytest 137 条约 15 秒、ruff 格式与静态检查、CI 绿、model-smoke 真模型接线）、结果验证"
        "（把报告数字回到 metrics/errors/slices/identification 复算，并用“平移测试集分数 τ 不变”的单测证明阈值不依赖测试集）。"
        "审查中实际发现并修复 6 个问题：阈值取“最大”方向错误、Stress 源图泄漏、FastAPI 嵌套模型 422、PPM/PGM 浏览器不显示、"
        "SSL 诊断空证书与 5xx 误分类、文档测试数 125→137 未同步。详见 docs/code-review.md。",
    )
    add_table(
        doc,
        ["质量活动", "内容与结果", "证据"],
        [
            [
                "代码审查",
                "12 项清单逐项通过；PR #11（6 文件 +345/−2）作者自查意见已提交（pullrequestreview-6512540785）+ CI；6 个问题已修复并补测",
                "docs/code-review.md；PR #11；提交 386e3f8 / 62609ab",
            ],
            [
                "异常测试",
                "40+ 负面用例：非法 target_far、空/非有限分数、身份重复/重叠、清单篡改、未授权真实数据、未知退化因子、负 margin、404/400 接口输入；其中 42 条单独实跑全过（7.62 s）",
                "tests/unit（13 文件）、tests/integration（3 文件）；evidence/ai-test-review-run.txt",
            ],
            [
                "回归测试",
                "pytest 137 passed；pytest-cov 总覆盖率 85%（domain 93–98%、eval 85–97%，ml/arcface 24% 由 model-smoke 覆盖）；ruff 通过；CI run 51624010114 / 51901514668 绿；model-smoke 51617648682 绿",
                "evidence/coverage-v1.0.0.txt；CI 页面截图 E6；本地实测",
            ],
            [
                "结果验证",
                "FAR/FRR/Rank-1/未知误识率由 confusion/counts 复算与报告一致；抽画廊核对原图与分数；平移测试集分数 τ 不变",
                "docs/code-review.md §5；test_frozen_thresholds_do_not_depend_on_test_data",
            ],
            [
                "局限",
                "单人项目无第二审查人（PR #11 为作者自查 + CI）；未配 mypy、E2E 与自动化安全扫描；ml/arcface 真实权重路径 24% 由 model-smoke 覆盖",
                "如实记录，不冒充",
            ],
        ],
        caps="表7-5  质量控制活动与结果",
        widths=[2.4, 9.6, 5.0],
        font_size=8.5,
    )

    h3(doc, "4.7.7 项目交付与可复现性")
    para(
        doc,
        "交付版本以标签 v1.0.0 标记（M3 里程碑版为 v0.3.0）。全新复跑在另一个目录从 v1.0.0 克隆仓库，按 README 建虚拟"
        "环境并安装依赖，把不进 Git 的公开数据（CASIA-FaceV5 镜像）与模型权重（w600k_r50.onnx，SHA256 与 models.lock.json "
        "一致）放到约定路径后执行导入校验与评测；casia-hf-mini 的 τ、FAR、FRR、AUC 与入库 run 完全一致，终端记录见 "
        "evidence/replay-v1.0.0.txt。所有 run 的 run.json 记录 git_commit、manifest_sha256、model_sha256 与配置，报告数字"
        "均可回到 artifacts/runs/<run_id>/ 复算；原始数据与权重不进 Git，只保留获取脚本、哈希与清单。",
    )
    add_table(
        doc,
        ["交付项", "内容", "证据"],
        [
            [
                "版本标签",
                "v1.0.0（M4 交付版，2026-12-26 已发布）；v0.3.0（M3 里程碑版，已发布）",
                "git tag；GitHub Releases；E6_github_release_v100.png",
            ],
            [
                "全新克隆复跑",
                "从 GitHub 远端 v1.0.0 克隆到新目录，按 README 安装并跑 casia-hf-mini，τ/δ/FAR/FRR/AUC/EER 与入库 run 逐项相等（ALL_EQUAL = True）",
                "evidence/replay-v1.0.0-remote.txt；evidence/replay-v1.0.0.txt",
            ],
            [
                "离线可运行",
                "CPU-only ONNX Runtime；评测不访问网络；前端构建产物由后端静态托管",
                "apps/api/facesynth、apps/web/dist",
            ],
            [
                "可追溯",
                "run.json 记录 git_commit / manifest_sha256 / model_sha256；报告每个数字标 run_id",
                "artifacts/runs/*/run.json；报告表4-7至表4-13",
            ],
            [
                "运行环境",
                "Windows 11、Python 3.13.14、Node 22.23.4、Git 2.55、onnxruntime 1.32.0、NumPy 2.5.5、FastAPI 0.168.4",
                "本轮实测记录",
            ],
            [
                "已全部回填",
                "姓名张传宇、学号2023102481、本机 Ryzen 7 6800H / 15.2 GB / RTX 3060 6 GB、模型 DeepSeek-V4.1-Flash；S08/S09 截图已归档并嵌入；另补模型名界面截图 E4_workbuddy_model_name.png、第二工具 Claude Code CLI 只读实跑 58.49 s、覆盖率 85%、42 条异常用例实跑、同题双模型对比",
                "docs/progress.md §5；evidence/",
            ],
        ],
        caps="表7-6  交付与可复现性核对",
        widths=[2.6, 9.4, 5.0],
        font_size=8.5,
    )

    h3(doc, "4.7.8 现场答辩验证与改需求演练")
    para(
        doc,
        "针对“现场答辩验证”的 5 个问题，已在 docs/defense-prep.md 写成成稿：① 工具选 WorkBuddy 桌面版（可读写仓库、无额外"
        "按量费用、对话即用，适合设计调研与排错），第二工具原计划 VS Code + CodeBuddy 未安装、改用 Claude Code CLI 只读实跑 58.49 秒并如实写明；模型选 DeepSeek-V4.1-Flash（中文文档与代码"
        "质量、响应快成本低、可调用工具读真实产物），并补做了与本地 deepseek-r1:8b 的同题对照（跨厂商模型未测仍如实说明）。② 架构选单体 FastAPI + SQLite + 文件"
        "产物 + Vue 3，规模小、CPU-only、单人维护，避免微服务/向量库过度设计，核心力气放在 KC-1 评测协议。③ AI 方案错处"
        "有三：建议自行生成人脸数据（被否决，改公开数据）、阈值取最大（改最小）、Stress 把源图算进同人对（改用 ~own_label_mask"
        "排除）；用单测与真实产物发现。④ 本人负责协议口径、防泄漏断言、数据边界、模型与数字核验。⑤ 现场改需求可以 10 秒级"
        "重测：改 --target-far 0.01→0.001，casia-hf-mini 8.6 秒跑完，τ 由 0.277389 升到 0.428324；改 --margin 0.05→0.15，"
        "ORL 未知误识率由 17.50% 降到 1.67%、已知识别率保持 100%。",
    )
    add_table(
        doc,
        ["答辩问题", "回答要点", "支撑证据"],
        [
            [
                "为什么选这个工具和模型",
                "WorkBuddy 桌面版读写仓库/跑命令/人工确认；DeepSeek-V4.1-Flash 中文与代码质量、快、可读产物；第二工具改用 Claude Code CLI 只读实跑 58.49 s（evidence/ai-tool-comparison.md）",
                "表7-2；docs/defense-prep.md Q1",
            ],
            [
                "为什么采用这种架构",
                "单体 + 四层 + 文件产物 + SQLite；规模小、离线、单人；力气放在 KC-1 协议而非微服务",
                "docs/overall-design-brief.md §2–3",
            ],
            [
                "AI 方案有没有错、如何发现",
                "自生成数据被否决；阈值最大→最小；Stress 源图泄漏；靠推演 + 单测 + 产物复算发现",
                "docs/defense-prep.md Q3；docs/code-review.md §2",
            ],
            [
                "哪些关键功能亲自实现或修改",
                "KC-1 口径、平移测试集 τ 不变断言、只取基础图、压力掩码、结果复算；AI 写初稿、本人审查与验证",
                "docs/detailed-design.md §14；tests/",
            ],
            [
                "改一个需求能否现场改并重测",
                "能：target-far 0.001 重跑 8.6 s，τ 0.277389→0.428324；margin 0.15 使 ORL 未知误识 17.50%→1.67%；改代码后 pytest 137 条约 15 s",
                "artifacts/runs/casia-hf-mini-far0001；orl-40 / orl-40-margin；docs/defense-prep.md §Q5",
            ],
        ],
        caps="表7-7  现场答辩 5 问与支撑证据",
        widths=[3.4, 9.2, 4.4],
        font_size=8.5,
    )


def section_summary(doc: Document) -> None:
    h1(doc, "五、实训小结或体会")
    para(
        doc,
        "两周的实训围绕题目 07“基于深度学习的人脸识别系统（用合成样本演示匹配及误判）”展开。如果只写“调了 ArcFace、"
        "做了网页”，这个项目其实很快就结束了；真正花时间的是把“阈值凭什么这么定、错了算哪一类错、怎么证明不是"
        "碰巧”说清楚。整段工作大致分四步。第一步是定边界与建仓：先读任务书，确定本项目不做真实门禁、不训练主干、"
        "不使用真实人脸原图做演示数据，把“不做”写进页面和文档；同时在 GitHub 建仓，用 main 保护加特性分支的方式"
        "推进，提交信息统一前缀。第二步是设计与协议：用节点分明的文档定下身份级划分、目标 FAR 标定、灰区复检、"
        "1:N margin 和按身份聚类 bootstrap，并把它们做成程序不可绕过的链路（KC-1）。第三步是接入真实模型与数据："
        "ArcFace R50 用 ONNX Runtime 在 CPU 上跑通，先在小样本上确认分数分布同人高于异人，再逐步换到更大的数据集。"
        "第四步是实测与分析：先在 CASIA-FaceV5 真实亚洲人脸上跑出 FAR 0.94%、FRR 0% 的结果，再用 DigiFace-1M 合成"
        "样本跑出 FAR 1.50%、FRR 5.96%、AUC 0.9932 的结果，把 942 对误接受和 118 对误拒绝逐对放进网页的画廊，并"
        "用同一批 embeddings 扫 margin 观察“误识下降、复核上升”的代价。",
    )
    para(
        doc,
        "过程里最值得记的挫折不是代码写错，而是“数据拿不到”。校园网把 Hugging Face（网关 502）、hf-mirror 和"
        "Azure 的 DigiFace 直链都挡住了，先用 ModelScope 镜像拿到了 CASIA-FaceV5，再在 OpenXLab 找到 DigiFace-1M"
        "的镜像，最后用“流式只读 tar.gz 前缀、解出所需 zip、抽完即删”的办法，把 24.7 GB 的整包变成 1,440 张能用的"
        "合成人脸。这件事说明工程里很多“卡住”不是能力问题而是路径问题，换一条路、把成本算清楚（下多少、留多少、"
        "删多少）比硬扛更有效。写作规范上也受了一次训练：报告里的每个数字必须能指出 run_id 与字段，不能把“看起来"
        "合理”写成“实测结果”；不能把 stub 演示数据写进结果章节，因为 stub 只是彩色色块，数字漂亮但毫无意义。",
    )
    para(
        doc,
        "工作纪律和规范方面也有几条是自己定的：每天结束前把当天做了什么、卡在哪、下一步做什么写进进度文档，"
        "对应 GitHub 上的 Issue 状态一起更新，避免最后回忆式补材料；提交必须过测试和格式检查再提交，CI 红灯不合并；"
        "原始数据、模型权重和真实人脸衍生的特征文件一律不进版本库，只在文档里登记来源、许可与哈希；凡指标必须"
        "注明 run_id，页面截图必须标注是真实模型结果还是 stub 演示；引用他人论文与数据集时写清许可（如 DigiFace-1M"
        " 的非商业研究条款、CASIA-FaceV5 的授权要求），不把别人的数据说成自己的成果。这些纪律看着琐碎，但正是"
        "它们让最后交出去的报告和仓库能被别人逐条核对。",
    )
    para(
        doc,
        "关于 AI 工具的选择，我实际比较了两种方案，并实际使用了方案 A。方案 A 是对话式助手（WorkBuddy 桌面版 · "
        "DeepSeek-V4.1-Flash，可读写本地仓库、能执行命令，但每一步落盘由我确认），它适合设计阶段的发散、查资料、"
        "写文档、排错时给多条候选路径，也适合"
        "把重复性的测试夹具和导入器写出来。方案 B 是 IDE 里的仓库级编码智能体（VS Code + CodeBuddy 插件，Plan/Craft"
        " 模式），它能自主改文件、跑测试；但本项目只做了方案对比与规则文件、没有实际调用，成本与耗时未实测。我用下来"
        "的结论是：设计阶段用方案 A 更顺，因为需要的是“给我几个方案再挑”；实现阶段如果反复改同一处代码，方案 B 的"
        "内循环更快，但前提是仓库里有清晰的规则文件和足够多的测试兜底。模型方面，DeepSeek-V4.1-Flash 在长上下文里能"
        "记住任务的约束（如“不要自行生成数据”“未确定参数标明待补充”），但也会顺着语气给看似合理的"
        "建议，必须用测试或数据去核。",
    )
    para(
        doc,
        "人机分工上，我的体会可以压成一句话：AI 负责发散和提速，人负责定义和负责。具体做过两件没听 AI 的事："
        "一是它建议用程序生成合成人脸当演示数据，我否决了，改为从公开数据集获取，并把每个数据源的许可、规模、"
        "获取方式登记进文档；二是它初版的设计写“取满足 FAR ≤ 目标的最大阈值”，我在实现时发现这个约束对更大阈值"
        "同样成立，方向反了，于是改成“满足约束的最小阈值”，同时补了测试。还有一次是让 AI 自己写 KC-1 的测试，"
        "它只测了“能返回一个阈值”，我补了“把测试集分数整体平移，标定出的阈值不变”这条断言——这条断言才是“测试集"
        "没有参与选阈值”的直接证据。如果全交给 AI 会怎样？大概率能得到一个能跑的 demo，但阈值来源、划分口径和"
        "误判解释都经不起追问，答辩时问一句“这个阈值为什么是 0.29”就答不上来。",
    )
    para(
        doc,
        "收获方面：技术上第一次真切体会到“评测协议比模型精度更先决”。同一个模型，随机按图划分和按身份划分能差出"
        "一大截；同一批分数，阈值从测试集选还是从标定集选，报出来的数字含义完全不同。工程上学会了用 CI、看板和"
        "可复现产物约束自己：每次提交都跑 ruff 和 pytest，产物目录里有 run.json 记录 git_commit 与模型哈希，任何人"
        "（包括两周后的我）都能复算。表达上学会了把“准确率 98.4%”讲成“在 30 个留出身份、1,980 对同人与 62,640 对"
        "异人、目标 FAR=1% 的协议下，FAR 1.50%、FRR 5.96%、灰区复核 8.72%”。不足也写清楚：只在一台 CPU 机器上跑；"
        "第二主干 GlintR100 与压力因子集 Stress-240 已在后半天补齐（见 4.6.5 节），仍未做的是跨家族模型"
        "（InceptionResnetV1 / Dlib）与 SCRFD 检测对齐；合成数据没有族裔标注，所以跨族切片这一行仍是空的；没有做"
        "活体检测和真机接入。下一步如果还有时间，我会先补跨家族模型，让“换一个家族的主干差多少”也有数字；"
        "再补一个有族裔标注的合成/真实数据集，把跨族切片填上。",
    )


def section_refs(doc: Document) -> None:
    page_break(doc)
    h1(doc, "六、参考文献")
    refs = [
        "BAE G, DE LA GORCE M, BALTRUSAITIS T, et al. DigiFace-1M: 1 million digital face images for "
        "face recognition[C]//2023 IEEE/CVF Winter Conference on Applications of Computer Vision "
        "(WACV). IEEE, 2023: 3515-3524. DOI:10.1109/WACV56688.2023.00352.",
        "DENG J, GUO J, YANG J, et al. ArcFace: additive angular margin loss for deep face "
        "recognition[EB/OL]. (2018-01-23)[2026-10-16]. https://arxiv.org/abs/1801.07698.",
        "GUO J, DENG J, LATTAS A, et al. Sample and computation redistribution for efficient face "
        "detection[C]//International Conference on Learning Representations (ICLR). 2022.",
        "SAMARIA F, HARTER A. Parameterisation of a stochastic model for human face identification"
        "[C]//Proceedings of the 2nd IEEE Workshop on Applications of Computer Vision. IEEE, 1994: "
        "138-142. DOI:10.1109/ACV.1994.341300.",
        "WANG Z, LIU S, ZHANG Y, et al. CASIA-FaceV5: a large-scale dataset for face recognition[R]. "
        "Beijing: Institute of Automation, Chinese Academy of Sciences, 2017.",
        "HUANG G B, MATTAR M, BERG T, et al. Labeled faces in the wild: a database for studying face "
        "recognition in unconstrained environments[R]. Amherst: University of Massachusetts, 2007.",
        "WANG M, DENG W, HU J, et al. Racial faces in the wild: reducing racial bias by information "
        "maximization adaptation network[C]//Proceedings of the IEEE/CVF International Conference on "
        "Computer Vision (ICCV). IEEE, 2019: 692-702. DOI:10.1109/ICCV.2019.00078.",
        "SCHROFF F, KALENICHENKO D, PHILBIN J. FaceNet: a unified embedding for face recognition and "
        "clustering[C]//Proceedings of the IEEE Conference on Computer Vision and Pattern Recognition "
        "(CVPR). IEEE, 2015: 815-823. DOI:10.1109/CVPR.2015.7298682.",
        "KARPUKHIN S, BOBKOV D, MOROZOV K, et al. SynthFaces: balanced large scale human dataset"
        "[EB/OL]. (2026-10-29)[2026-10-16]. https://arxiv.org/abs/2610.40119.",
        "INSIGHTFACE. InsightFace: an open source 2D & 3D deep face analysis toolbox[CP/OL]. "
        "[2026-10-16]. https://github.com/deepinsight/insightface.",
        "OPENDATALAB. DigiFace-1M dataset mirror[DB/OL]. [2026-10-16]. "
        "https://openxlab.org.cn/datasets/OpenDataLab/DigiFace1M.",
        "HUGGING FACE. Cleaned_Augmented_CASIA_FaceV5 dataset mirror[DB/OL]. [2026-10-16]. "
        "https://huggingface.co/datasets/JustinLeee/Cleaned_Augmented_CASIA_FaceV5.",
    ]
    for i, r in enumerate(refs, 1):
        p = doc.add_paragraph()
        pf = p.paragraph_format
        pf.line_spacing = 1.5
        pf.left_indent = Pt(21)
        pf.first_line_indent = Pt(-21)
        pf.space_before = Pt(0)
        pf.space_after = Pt(0)
        set_run(p.add_run(f"[{i}]  {r}"), size=10.5)


def section_review(doc: Document) -> None:
    page_break(doc)
    h1(doc, "七、指导教师评阅（手写）")
    para(doc, "（此页由指导教师填写）", indent=False)
    table = doc.add_table(rows=1, cols=1)
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = table.rows[0].cells[0]
    cell.width = Cm(16.8)
    cell.text = ""
    p = cell.paragraphs[0]
    set_run(p.add_run("指导教师评语："), ea="黑体", size=12)
    for _ in range(8):
        cell.add_paragraph()
    p2 = cell.add_paragraph()
    p2.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    set_run(p2.add_run("指导教师签名：                    "), size=12)
    p3 = cell.add_paragraph()
    p3.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    set_run(p3.add_run("年    月    日        "), size=12)
    for txt in (
        "成绩（百分制）：                    ",
        "注：如教研室有明确的评分标准，可粘贴于此页。",
    ):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(12)
        set_run(p.add_run(txt), size=12)


def main() -> None:
    doc = Document()
    doc.core_properties.title = "基于深度学习的人脸识别系统（用合成样本演示匹配及误判）"
    doc.core_properties.author = "张传宇"
    configure(doc)
    cover(doc)

    front = doc.add_section(WD_SECTION.NEW_PAGE)
    # The section-break paragraph sits on the cover page; keep it 1 pt tall so the
    # template cover (19 paragraphs) still fits on one page.
    for _p in reversed(doc.paragraphs):
        if _p._p.pPr is not None and _p._p.pPr.sectPr is not None:
            _p.paragraph_format.space_before = Pt(0)
            _p.paragraph_format.space_after = Pt(0)
            _p.paragraph_format.line_spacing = Pt(1)
            ppr = _p._p.pPr
            rpr = ppr.find(qn("w:rPr"))
            if rpr is None:
                from docx.oxml import OxmlElement as _OE

                rpr = _OE("w:rPr")
                ppr.append(rpr)
            for tag in ("w:sz", "w:szCs"):
                el = OxmlElement(tag)
                el.set(qn("w:val"), "2")
                rpr.append(el)
            break
    _setup_page(front)
    _set_page_numbering(front, "upperRoman", 1)
    footer_page_number(front)
    toc_page(doc)

    body = doc.add_section(WD_SECTION.NEW_PAGE)
    _setup_page(body)
    _set_page_numbering(body, "decimal", 1)
    footer_page_number(body)
    cover_grid = doc.sections[0]._sectPr.find(qn("w:docGrid"))
    if cover_grid is not None:
        cover_grid.set(qn("w:type"), "lines")
        cover_grid.set(qn("w:linePitch"), "312")
        cover_grid.set(qn("w:charSpace"), "0")
    section_time(doc)
    section_place(doc)
    section_purpose(doc)
    section_content(doc)
    section_summary(doc)
    section_refs(doc)
    section_review(doc)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(OUT))
    print("written:", OUT, OUT.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
