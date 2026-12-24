"""AeroInspect PDF defect report: header band, status stamp, annotated photo, report body and signature block."""
import io, os, re, html
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, Table, TableStyle,
                                Image as RLImage, KeepTogether)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

NAVY, CYAN, INK, MUTED = colors.HexColor('#071330'), colors.HexColor('#0EA5E9'), colors.HexColor('#0F172A'), colors.HexColor('#5B6B8C')
LINE, SOFT = colors.HexColor('#D6E4F5'), colors.HexColor('#F1F6FD')
PRI = {'High': colors.HexColor('#E11D48'), 'Medium': colors.HexColor('#D97706'), 'Low': colors.HexColor('#059669')}
STATUS = {'Approved': colors.HexColor('#059669'), 'Rejected': colors.HexColor('#E11D48'),
          'Re-inspection requested': colors.HexColor('#D97706'), 'Pending review': colors.HexColor('#64748B')}

FONT, BOLD = 'Helvetica', 'Helvetica-Bold'
for _d in ('/usr/share/fonts/truetype/dejavu', '/usr/share/fonts/dejavu'):
    try:
        pdfmetrics.registerFont(TTFont('DV', os.path.join(_d, 'DejaVuSans.ttf')))
        pdfmetrics.registerFont(TTFont('DVB', os.path.join(_d, 'DejaVuSans-Bold.ttf')))
        pdfmetrics.registerFontFamily('DV', normal='DV', bold='DVB', italic='DV', boldItalic='DVB')
        FONT, BOLD = 'DV', 'DVB'
        break
    except Exception:
        continue

S = {
    'h1': ParagraphStyle('h1', fontName=BOLD, fontSize=15, leading=19, textColor=INK, spaceBefore=4, spaceAfter=6),
    'h2': ParagraphStyle('h2', fontName=BOLD, fontSize=11.5, leading=15, textColor=NAVY, spaceBefore=10, spaceAfter=4),
    'body': ParagraphStyle('body', fontName=FONT, fontSize=9.5, leading=13.5, textColor=INK, spaceAfter=3),
    'bullet': ParagraphStyle('bullet', fontName=FONT, fontSize=9.5, leading=13.5, textColor=INK, leftIndent=12,
                             bulletIndent=2, spaceAfter=2),
    'note': ParagraphStyle('note', fontName=FONT, fontSize=8.5, leading=12, textColor=MUTED, spaceAfter=3),
    'cell': ParagraphStyle('cell', fontName=FONT, fontSize=9, leading=11.5, textColor=INK),
    'cellh': ParagraphStyle('cellh', fontName=BOLD, fontSize=9, leading=11.5, textColor=colors.white),
}


def _inline(t):
    """Escape text, then turn the report's **bold** and *italic* markdown into ReportLab tags."""
    t = html.escape(t, quote=False)
    t = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', t)
    t = re.sub(r'(?<![*\w])\*(?!\s)(.+?)(?<!\s)\*(?![*\w])', r'<i>\1</i>', t)
    return t


def _table(rows):
    pri_col = bool(rows and rows[0] and rows[0][-1].strip().lower() == 'priority')

    def cell(c, i, j):
        txt = _inline(c)
        if i > 0 and pri_col and j == len(rows[i]) - 1 and c.strip() in PRI:
            txt = f'<font color="{PRI[c.strip()].hexval().replace("0x", "#")}"><b>{txt}</b></font>'
        return Paragraph(txt, S['cellh'] if i == 0 else S['cell'])
    data = [[cell(c, i, j) for j, c in enumerate(r)] for i, r in enumerate(rows)]
    t = Table(data, repeatRows=1, hAlign='LEFT')
    style = [('BACKGROUND', (0, 0), (-1, 0), NAVY), ('GRID', (0, 0), (-1, -1), 0.4, LINE),
             ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, SOFT]), ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
             ('TOPPADDING', (0, 0), (-1, -1), 4), ('BOTTOMPADDING', (0, 0), (-1, -1), 4)]
    t.setStyle(TableStyle(style))
    return t


def markdown_flowables(md):
    """Convert AeroInspect's report markdown (headings, bullets, tables, bold/italic) to PDF flowables."""
    out, table, seen_h2 = [], [], False
    dup = ('**Aircraft:**', '**Zone:**', '**Inspector:**', '**Date (UTC):**')   # already in the header table
    for raw in md.splitlines() + ['']:
        line = raw.rstrip()
        if line.startswith('## '):
            seen_h2 = True
        if not seen_h2 and line.startswith('- ') and line[2:].startswith(dup):
            continue
        if line.startswith('|'):
            cells = [c.strip() for c in line.strip('|').split('|')]
            if not all(re.fullmatch(r':?-{2,}:?', c) for c in cells if c):
                table.append(cells)
            continue
        if table:
            out += [_table(table), Spacer(1, 6)]; table = []
        if not line.strip():
            continue
        if line.startswith('# '):
            continue                       # the header band replaces the H1
        if line.startswith('## '):
            out.append(Paragraph(_inline(line[3:]), S['h2']))
        elif line.startswith('---'):
            out.append(Spacer(1, 6))
        elif line.startswith('- '):
            out.append(Paragraph(_inline(line[2:]), S['bullet'], bulletText='•'))
        elif line.startswith('*') and line.endswith('*') and not line.startswith('**'):
            out.append(Paragraph(_inline(line), S['note']))
        else:
            out.append(Paragraph(_inline(line), S['body']))
    return out


def build(insp, report_md, annotated_path=None):
    """insp: inspection row (dict). Returns PDF bytes."""
    buf = io.BytesIO()
    status = insp.get('status') or 'Pending review'
    W, H = A4

    def header(c, doc):
        c.saveState()
        c.setFillColor(NAVY); c.rect(0, H - 30 * mm, W, 30 * mm, stroke=0, fill=1)
        c.setFillColor(CYAN); c.rect(0, H - 30 * mm, W, 1.2 * mm, stroke=0, fill=1)
        c.setFillColor(colors.white); c.setFont(BOLD, 18); c.drawString(18 * mm, H - 15 * mm, 'AeroInspect')
        c.setFont(FONT, 9); c.setFillColor(colors.HexColor('#9FC9F0'))
        c.drawString(18 * mm, H - 21 * mm, 'Aircraft surface damage report  ·  AI-assisted, engineer-approved')
        # status stamp
        col = STATUS.get(status, MUTED)
        c.setFillColor(col); c.roundRect(W - 78 * mm, H - 21 * mm, 60 * mm, 10 * mm, 2.5 * mm, stroke=0, fill=1)
        c.setFillColor(colors.white); c.setFont(BOLD, 10.5)
        c.drawCentredString(W - 48 * mm, H - 17.5 * mm, status.upper())
        # footer
        c.setFont(FONT, 7.5); c.setFillColor(MUTED)
        c.drawString(18 * mm, 10 * mm, f"Inspection #{insp.get('id', '-')}  ·  {insp.get('aircraft', '')}  ·  "
                                       f"generated by AeroInspect. Damage limits come from the aircraft SRM.")
        c.drawRightString(W - 18 * mm, 10 * mm, f'Page {doc.page}')
        c.restoreState()

    doc = BaseDocTemplate(buf, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=38 * mm,
                          bottomMargin=18 * mm, title=f"AeroInspect report #{insp.get('id', '')}", author='AeroInspect')
    doc.addPageTemplates([PageTemplate(id='p', frames=[Frame(doc.leftMargin, doc.bottomMargin, doc.width,
                                                             doc.height, id='f')], onPage=header)])
    story = []
    meta = [['Aircraft', insp.get('aircraft', ''), 'Zone', insp.get('zone', '')],
            ['Inspector', insp.get('inspector', ''), 'Created (UTC)', insp.get('created_at', '')]]
    mt = Table([[Paragraph(f'<b>{html.escape(str(a))}</b>', S['cell']), Paragraph(html.escape(str(b)), S['cell']),
                 Paragraph(f'<b>{html.escape(str(c))}</b>', S['cell']), Paragraph(html.escape(str(d)), S['cell'])]
                for a, b, c, d in meta], colWidths=[26 * mm, 58 * mm, 30 * mm, None])
    mt.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, -1), SOFT), ('BOX', (0, 0), (-1, -1), 0.5, LINE),
                            ('INNERGRID', (0, 0), (-1, -1), 0.3, LINE), ('TOPPADDING', (0, 0), (-1, -1), 5),
                            ('BOTTOMPADDING', (0, 0), (-1, -1), 5)]))
    story += [mt, Spacer(1, 8)]
    if annotated_path and os.path.exists(annotated_path):
        from PIL import Image as PILImage
        iw, ih = PILImage.open(annotated_path).size
        w = doc.width; h = w * ih / iw
        if h > 95 * mm:
            h = 95 * mm; w = h * iw / ih
        story += [RLImage(annotated_path, width=w, height=h),
                  Paragraph('Detections: numbered boxes match the findings below.', S['note']), Spacer(1, 4)]
    story += markdown_flowables(report_md)
    sig = [['Decision', status], ['Engineer', insp.get('engineer') or '-'],
           ['Signed (UTC)', insp.get('decided_at') or '-'], ['Engineer notes', insp.get('engineer_notes') or '-']]
    st = Table([[Paragraph(f'<b>{a}</b>', S['cell']), Paragraph(_inline(str(b)), S['cell'])] for a, b in sig],
               colWidths=[32 * mm, None])
    st.setStyle(TableStyle([('BOX', (0, 0), (-1, -1), 0.8, STATUS.get(status, MUTED)),
                            ('INNERGRID', (0, 0), (-1, -1), 0.3, LINE), ('BACKGROUND', (0, 0), (0, -1), SOFT),
                            ('TOPPADDING', (0, 0), (-1, -1), 5), ('BOTTOMPADDING', (0, 0), (-1, -1), 5)]))
    story += [Spacer(1, 10), KeepTogether([Paragraph('Engineer sign-off', S['h2']), st])]
    doc.build(story)
    return buf.getvalue()
