"""Rebuild the Word reading copy from the Markdown specification.

Run with the Python runtime returned by Codex workspace dependencies.
No third-party Markdown renderer is required; supports this specification's
headings, paragraphs, lists, fenced code, pipe tables and inline code/links.
"""
from pathlib import Path
import re
from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.style import WD_STYLE_TYPE
from docx.opc.constants import RELATIONSHIP_TYPE as RT

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'OCCT.CSharp.Wrapper_Implementation_Spec.md'
OUTPUT = SOURCE.with_suffix('.docx')


def font(style, name, size, east='Noto Sans SC'):
    style.font.name = name
    style.font.size = Pt(size)
    style.font.color.rgb = RGBColor(0, 0, 0)
    style.element.get_or_add_rPr().get_or_add_rFonts().set(qn('w:eastAsia'), east)


def inline(p, text):
    for part in re.split(r'(`[^`]+`|https?://\S+)', text):
        if part.startswith('http'):
            h = OxmlElement('w:hyperlink')
            h.set(qn('r:id'), p.part.relate_to(part, RT.HYPERLINK, is_external=True))
            r = OxmlElement('w:r')
            props = OxmlElement('w:rPr')
            color = OxmlElement('w:color'); color.set(qn('w:val'), '245782')
            props.append(color); r.append(props)
            t = OxmlElement('w:t'); t.text = part; r.append(t); h.append(r)
            p._p.append(h)
        elif part.startswith('`'):
            r = p.add_run(part[1:-1]); r.font.name = 'Consolas'; r.font.size = Pt(8)
        else:
            p.add_run(part.replace('**', ''))


def main():
    d = Document(OUTPUT) if OUTPUT.exists() else Document()
    for child in list(d.element.body):
        if child.tag != qn('w:sectPr'):
            d.element.body.remove(child)
    for sec in d.sections:
        sec.page_width = Cm(21); sec.page_height = Cm(29.7)
        sec.top_margin = sec.bottom_margin = Cm(1.7)
        sec.left_margin = sec.right_margin = Cm(1.7)
        for block in (sec.header, sec.footer):
            for p in block.paragraphs:
                p.clear()
    for name, size in [('Normal', 10), ('Title', 22), ('Heading 1', 15), ('Heading 2', 12)]:
        s = d.styles[name]; font(s, 'Noto Sans SC', size)
        s.paragraph_format.space_after = Pt(6)
        s.paragraph_format.line_spacing = 1.15
        for border in list(s.element.xpath('./w:pPr/w:pBdr')):
            border.getparent().remove(border)
    for name in ('Heading 1', 'Heading 2'):
        s = d.styles[name]
        s.paragraph_format.space_before = Pt(14)
        s.paragraph_format.keep_with_next = True
    for name, size in [('Code Block', 8), ('Reference', 8), ('Table Body', 8.5)]:
        if name not in d.styles:
            d.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
        s = d.styles[name]; font(s, 'Consolas' if name == 'Code Block' else 'Noto Sans SC', size)
        s.paragraph_format.space_after = Pt(2)
        s.paragraph_format.line_spacing = 1.08
    code = d.styles['Code Block'].paragraph_format
    code.left_indent = code.right_indent = Cm(.2)
    lines = SOURCE.read_text(encoding='utf-8').splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1; continue
        if line.startswith('```'):
            i += 1
            while i < len(lines) and not lines[i].startswith('```'):
                p = d.add_paragraph(style='Code Block'); p.add_run(lines[i])
                p.paragraph_format.keep_with_next = i + 1 < len(lines) and not lines[i + 1].startswith('```')
                i += 1
            i += 1; continue
        if line.startswith('|'):
            rows = []
            while i < len(lines) and lines[i].startswith('|'):
                cells = [v.strip() for v in lines[i].strip('|').split('|')]
                if not all(re.fullmatch(r':?-+:?', c) for c in cells):
                    rows.append(cells)
                i += 1
            table = d.add_table(rows=0, cols=len(rows[0])); table.style = 'Table Grid'
            table.autofit = False
            widths = ([3.2, 6.1, 8.3] if len(rows[0]) == 3 else [5.2, 12.4])
            for col, width in zip(table.columns, widths):
                col.width = Cm(width)
            for idx, cells in enumerate(rows):
                row = table.add_row()
                no_split = OxmlElement('w:cantSplit'); row._tr.get_or_add_trPr().append(no_split)
                if idx == 0:
                    row._tr.get_or_add_trPr().append(OxmlElement('w:tblHeader'))
                for cell, value, width in zip(row.cells, cells, widths):
                    cell.width = Cm(width)
                    p = cell.paragraphs[0]; p.style = d.styles['Table Body']; inline(p, value)
                    if idx == 0:
                        p.paragraph_format.keep_with_next = True
                        for r in p.runs: r.bold = True
                        sh = OxmlElement('w:shd'); sh.set(qn('w:fill'), 'EDF1F5')
                        cell._tc.get_or_add_tcPr().append(sh)
            d.add_paragraph().paragraph_format.space_after = Pt(0)
            continue
        if line.startswith('# '):
            p = d.add_paragraph(line[2:], style='Title')
        elif line.startswith('## '):
            p = d.add_paragraph(line[3:], style='Heading 1')
        elif line.startswith('### '):
            p = d.add_paragraph(line[4:], style='Heading 2')
        else:
            p = d.add_paragraph(style='Reference' if 'https://' in line else 'Normal')
            inline(p, line)
        i += 1
    d.core_properties.title = 'OCCT CSharp Wrapper 实施规格书'
    d.core_properties.subject = 'SWIG OCCT 8.0.1 net6.0;netstandard2.0 (.NET 6-11 / .NET Standard 2.0 / .NET Framework 4.6.2-4.8.1) Windows x64'
    d.core_properties.comments = 'Generated from the adjacent Markdown specification.'
    d.save(OUTPUT)
    print(f'Synchronized {OUTPUT}; {len(d.paragraphs)} paragraphs; {len(d.tables)} tables')


if __name__ == '__main__':
    main()
