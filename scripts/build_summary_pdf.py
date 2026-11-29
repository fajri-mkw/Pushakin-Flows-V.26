#!/usr/bin/env python3
"""
Pushakin Flows — Ringkasan Sistem (3 lembar A4)
Bahan presentasi: Nama & Tujuan + Fitur/Fungsi dengan screenshot.
"""

import os
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm, cm
from reportlab.lib import colors
from reportlab.lib.colors import HexColor
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    Image, KeepTogether, PageBreak, Flowable, BaseDocTemplate,
    PageTemplate, Frame, NextPageTemplate
)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase.pdfmetrics import registerFontFamily
from PIL import Image as PILImage

# ---------------------------------------------------------------------------
# Fonts — DejaVu Sans (Unicode-rich: supports Indonesian + symbols)
# ---------------------------------------------------------------------------
FONT_DIR = '/usr/share/fonts/truetype/dejavu'
pdfmetrics.registerFont(TTFont('Body',       f'{FONT_DIR}/DejaVuSans.ttf'))
pdfmetrics.registerFont(TTFont('Body-Bold',  f'{FONT_DIR}/DejaVuSans-Bold.ttf'))
# DejaVu Sans has no Oblique; alias to regular for italic fallback
pdfmetrics.registerFont(TTFont('Body-Oblique', f'{FONT_DIR}/DejaVuSans.ttf'))
pdfmetrics.registerFont(TTFont('Body-BoldOblique', f'{FONT_DIR}/DejaVuSans-Bold.ttf'))
registerFontFamily('Body', normal='Body', bold='Body-Bold',
                    italic='Body-Oblique', boldItalic='Body-BoldOblique')

# ---------------------------------------------------------------------------
# Colors — match app theme (violet/purple on slate)
# ---------------------------------------------------------------------------
VIOLET      = HexColor('#7C3AED')
PURPLE      = HexColor('#9333EA')
SLATE_900   = HexColor('#0F172A')
SLATE_700   = HexColor('#334155')
SLATE_500   = HexColor('#64748B')
SLATE_100   = HexColor('#F1F5F9')
SLATE_50    = HexColor('#F8FAFC')
AMBER       = HexColor('#F59E0B')
EMERALD     = HexColor('#10B981')
ROSE        = HexColor('#E11D48')
WHITE       = colors.white
BLACK       = colors.black

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
BASE_DIR    = '/home/z/my-project'
SHOTS       = f'{BASE_DIR}/award-screenshots'
OUTPUT_PDF  = f'{BASE_DIR}/Ringkasan-Pushakin-Flows.pdf'

# ---------------------------------------------------------------------------
# Page dimensions
# ---------------------------------------------------------------------------
PAGE_W, PAGE_H = A4
MARGIN_L = 14 * mm
MARGIN_R = 14 * mm
MARGIN_T = 12 * mm
MARGIN_B = 12 * mm
CONTENT_W = PAGE_W - MARGIN_L - MARGIN_R   # ≈ 182 mm

# ---------------------------------------------------------------------------
# Paragraph styles
# ---------------------------------------------------------------------------
ss = getSampleStyleSheet()

st_title = ParagraphStyle('Title', fontName='Body-Bold', fontSize=22,
    leading=26, textColor=WHITE, alignment=TA_LEFT, spaceAfter=0)
st_subtitle = ParagraphStyle('Subtitle', fontName='Body', fontSize=11,
    leading=13, textColor=HexColor('#E9D5FF'), alignment=TA_LEFT, spaceAfter=0)
st_meta = ParagraphStyle('Meta', fontName='Body', fontSize=8,
    leading=10, textColor=HexColor('#C4B5FD'), alignment=TA_LEFT)

st_h1 = ParagraphStyle('H1', fontName='Body-Bold', fontSize=14, leading=17,
    textColor=VIOLET, spaceBefore=4, spaceAfter=6)
st_h2 = ParagraphStyle('H2', fontName='Body-Bold', fontSize=10.5, leading=13,
    textColor=SLATE_900, spaceBefore=0, spaceAfter=2)

st_body = ParagraphStyle('Body', fontName='Body', fontSize=9, leading=12,
    textColor=SLATE_700, alignment=TA_JUSTIFY, spaceAfter=0)
st_body_s = ParagraphStyle('BodyS', fontName='Body', fontSize=8, leading=10.5,
    textColor=SLATE_700, alignment=TA_LEFT, spaceAfter=0)
st_bullet = ParagraphStyle('Bullet', fontName='Body', fontSize=8.2, leading=10.5,
    textColor=SLATE_700, leftIndent=10, bulletIndent=0, spaceAfter=1)
st_caption = ParagraphStyle('Cap', fontName='Body-Oblique', fontSize=7.2,
    leading=9, textColor=SLATE_500, alignment=TA_LEFT, spaceAfter=0)

st_table_h = ParagraphStyle('TH', fontName='Body-Bold', fontSize=9.5, leading=12,
    textColor=WHITE, alignment=TA_CENTER)
st_table_b = ParagraphStyle('TB', fontName='Body', fontSize=8.4, leading=11,
    textColor=SLATE_900, alignment=TA_LEFT)
st_table_b_em = ParagraphStyle('TBE', fontName='Body-Bold', fontSize=8.4, leading=11,
    textColor=EMERALD, alignment=TA_LEFT)
st_table_b_rm = ParagraphStyle('TBR', fontName='Body-Bold', fontSize=8.4, leading=11,
    textColor=ROSE, alignment=TA_LEFT)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def img_size(path, max_w, max_h):
    """Return (w,h) preserving aspect ratio."""
    with PILImage.open(path) as im:
        iw, ih = im.size
    ratio = min(max_w / iw, max_h / ih)
    return (iw * ratio, ih * ratio)

def shot(path, w, h, border=True):
    """Flowable image with subtle border + rounded shadow."""
    full = path if os.path.isabs(path) else f'{SHOTS}/{path}'
    if not os.path.exists(full):
        # placeholder if missing
        return Paragraph(f'<i>[gambar tidak ditemukan: {os.path.basename(full)}]</i>', st_caption)
    iw, ih = img_size(full, w, h)
    img = Image(full, width=iw, height=ih)
    img.hAlign = 'CENTER'
    if border:
        # wrap in a 1-cell table to draw a clean border
        tbl = Table([[img]], colWidths=[w], rowHeights=[h])
        tbl.setStyle(TableStyle([
            ('BOX',         (0, 0), (-1, -1), 0.5, SLATE_500),
            ('BACKGROUND',  (0, 0), (-1, -1), WHITE),
            ('VALIGN',      (0, 0), (-1, -1), 'MIDDLE'),
            ('LEFTPADDING',  (0, 0), (-1, -1), 0),
            ('RIGHTPADDING',(0, 0), (-1, -1), 0),
            ('TOPPADDING',  (0, 0), (-1, -1), 0),
            ('BOTTOMPADDING',(0, 0), (-1, -1), 0),
        ]))
        return tbl
    return img

def feature_card(num, title, desc, bullets, screenshot, accent=VIOLET):
    """A compact feature card: number badge + title + screenshot + bullets."""
    badge = Table([[Paragraph(f'<font color="white" size="10"><b>{num}</b></font>',
                              ParagraphStyle('Badge', fontName='Body-Bold',
                                             fontSize=10, leading=12,
                                             alignment=TA_CENTER))]],
                  colWidths=[6.5*mm], rowHeights=[6.5*mm])
    badge.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), accent),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('LEFTPADDING', (0,0), (-1,-1), 0),
        ('RIGHTPADDING', (0,0), (-1,-1), 0),
        ('TOPPADDING', (0,0), (-1,-1), 0),
        ('BOTTOMPADDING', (0,0), (-1,-1), 0),
    ]))

    title_para = Paragraph(f'<b>{title}</b>',
        ParagraphStyle('CardTitle', fontName='Body-Bold', fontSize=10.5,
                       leading=12, textColor=SLATE_900, spaceAfter=2))

    # description text
    desc_para = Paragraph(desc, ParagraphStyle('CardDesc', fontName='Body',
        fontSize=8, leading=10, textColor=SLATE_700, alignment=TA_LEFT,
        spaceAfter=3))

    bullet_paras = []
    for b in bullets:
        bullet_paras.append(Paragraph(
            f'<font color="#7C3AED">●</font>&nbsp; {b}',
            ParagraphStyle('CardB', fontName='Body', fontSize=7.8,
                leading=10, textColor=SLATE_700, leftIndent=0, spaceAfter=1)))

    # Screenshot — fixed width, auto height
    img_w = 86 * mm
    img_h = 36 * mm  # 1280x577 aspect ratio ≈ 2.22:1 → 86mm × 38.7mm — capped at 36mm
    img_flow = shot(screenshot, img_w, img_h)

    inner = [
        [badge, title_para],
    ]
    head = Table(inner, colWidths=[8*mm, img_w - 8*mm])
    head.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('LEFTPADDING', (0,0), (-1,-1), 0),
        ('RIGHTPADDING', (0,0), (-1,-1), 0),
        ('TOPPADDING', (0,0), (-1,-1), 0),
        ('BOTTOMPADDING', (0,0), (-1,-1), 0),
    ]))

    # Stack into a single cell
    cell_stack = Table(
        [[head], [desc_para], [img_flow]] + [[bp] for bp in bullet_paras],
        colWidths=[img_w]
    )
    cell_stack.setStyle(TableStyle([
        ('LEFTPADDING', (0,0), (-1,-1), 0),
        ('RIGHTPADDING', (0,0), (-1,-1), 0),
        ('TOPPADDING', (0,0), (-1,-1), 1),
        ('BOTTOMPADDING', (0,0), (-1,-1), 1),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
    ]))
    return cell_stack

def text_feature_card(num, title, desc, bullets, accent=VIOLET):
    """Smaller card without screenshot (for features without a captured UI)."""
    badge = Table([[Paragraph(f'<font color="white" size="10"><b>{num}</b></font>',
                              ParagraphStyle('Badge', fontName='Body-Bold',
                                             fontSize=10, leading=12,
                                             alignment=TA_CENTER))]],
                  colWidths=[6.5*mm], rowHeights=[6.5*mm])
    badge.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), accent),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('LEFTPADDING', (0,0), (-1,-1), 0),
        ('RIGHTPADDING', (0,0), (-1,-1), 0),
        ('TOPPADDING', (0,0), (-1,-1), 0),
        ('BOTTOMPADDING', (0,0), (-1,-1), 0),
    ]))

    title_para = Paragraph(f'<b>{title}</b>',
        ParagraphStyle('CardTitle2', fontName='Body-Bold', fontSize=10.5,
                       leading=12, textColor=SLATE_900, spaceAfter=2))

    desc_para = Paragraph(desc, ParagraphStyle('CardDesc2', fontName='Body',
        fontSize=8, leading=10, textColor=SLATE_700, alignment=TA_LEFT,
        spaceAfter=3))

    bullet_paras = []
    for b in bullets:
        bullet_paras.append(Paragraph(
            f'<font color="#7C3AED">●</font>&nbsp; {b}',
            ParagraphStyle('CardB2', fontName='Body', fontSize=8,
                leading=10, textColor=SLATE_700, spaceAfter=1)))

    head = Table([[badge, title_para]], colWidths=[8*mm, 78*mm])
    head.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('LEFTPADDING', (0,0), (-1,-1), 0),
        ('RIGHTPADDING', (0,0), (-1,-1), 0),
        ('TOPPADDING', (0,0), (-1,-1), 0),
        ('BOTTOMPADDING', (0,0), (-1,-1), 0),
    ]))

    cell_stack = Table(
        [[head], [desc_para]] + [[bp] for bp in bullet_paras],
        colWidths=[86*mm]
    )
    cell_stack.setStyle(TableStyle([
        ('LEFTPADDING', (0,0), (-1,-1), 0),
        ('RIGHTPADDING', (0,0), (-1,-1), 0),
        ('TOPPADDING', (0,0), (-1,-1), 1),
        ('BOTTOMPADDING', (0,0), (-1,-1), 1),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
    ]))
    return cell_stack

# ---------------------------------------------------------------------------
# Page decorations
# ---------------------------------------------------------------------------
class HeaderBar(Flowable):
    """Top colored header bar with logo + title (drawn via canvas)."""
    def __init__(self, title, subtitle):
        super().__init__()
        self.title = title
        self.subtitle = subtitle
        self.width = CONTENT_W
        self.height = 22 * mm
    def draw(self):
        c = self.canv
        # Background gradient (simulate with two rectangles)
        c.setFillColor(SLATE_900)
        c.rect(0, 0, self.width, self.height, fill=1, stroke=0)
        c.setFillColor(PURPLE)
        c.rect(0, 0, self.width * 0.42, self.height, fill=1, stroke=0)
        c.setFillColor(VIOLET)
        c.rect(0, 0, self.width * 0.22, self.height, fill=1, stroke=0)
        # Logo circle (PlayCircle-inspired)
        cx, cy = 11*mm, self.height - 11*mm
        c.setFillColor(WHITE)
        c.circle(cx, cy, 7*mm, fill=1, stroke=0)
        c.setFillColor(VIOLET)
        c.circle(cx, cy, 5.2*mm, fill=1, stroke=0)
        # Play triangle
        c.setFillColor(WHITE)
        p = c.beginPath()
        p.moveTo(cx - 2*mm, cy - 2.6*mm)
        p.lineTo(cx - 2*mm, cy + 2.6*mm)
        p.lineTo(cx + 3*mm, cy)
        p.close()
        c.drawPath(p, fill=1, stroke=0)
        # Title text
        c.setFillColor(WHITE)
        c.setFont('Body-Bold', 18)
        c.drawString(22*mm, self.height - 9.5*mm, self.title)
        c.setFillColor(HexColor('#E9D5FF'))
        c.setFont('Body', 9)
        c.drawString(22*mm, self.height - 16*mm, self.subtitle)
        # Decorative right edge "tag" (wider so text isn't clipped)
        c.setFillColor(AMBER)
        c.rect(self.width - 50*mm, self.height - 4*mm, 50*mm, 4*mm, fill=1, stroke=0)
        c.setFillColor(SLATE_900)
        c.setFont('Body-Bold', 7.5)
        c.drawCentredString(self.width - 25*mm, self.height - 3*mm,
                            'RINGKASAN SISTEM  •  2026')

class StageStrip(Flowable):
    """Horizontal 5-stage workflow strip."""
    def __init__(self):
        super().__init__()
        self.width = CONTENT_W
        self.height = 16 * mm
        self.stages = [
            ('01', 'PERMOHONAN',  AMBER),
            ('02', 'PENUGASAN',   VIOLET),
            ('03', 'PRODUKSI',    PURPLE),
            ('04', 'PUBLIKASI',   HexColor('#6366F1')),
            ('05', 'EVALUASI',    EMERALD),
        ]
    def draw(self):
        c = self.canv
        n = len(self.stages)
        gap = 2 * mm
        seg_w = (self.width - gap * (n - 1)) / n
        for i, (num, label, col) in enumerate(self.stages):
            x = i * (seg_w + gap)
            # Background
            c.setFillColor(col)
            c.roundRect(x, 0, seg_w, self.height, 2*mm, fill=1, stroke=0)
            # Number
            c.setFillColor(WHITE)
            c.setFont('Body-Bold', 14)
            c.drawString(x + 4*mm, 7*mm, num)
            # Label
            c.setFont('Body-Bold', 7.5)
            c.drawString(x + 4*mm, 2.2*mm, label)
            # Arrow connector
            if i < n - 1:
                c.setFillColor(SLATE_500)
                p = c.beginPath()
                ax = x + seg_w + gap/2
                p.moveTo(ax - 1*mm, self.height/2)
                p.lineTo(ax + 1*mm, self.height/2 + 1.5*mm)
                p.lineTo(ax + 1*mm, self.height/2 - 1.5*mm)
                p.close()
                c.drawPath(p, fill=1, stroke=0)

# ---------------------------------------------------------------------------
# Page templates
# ---------------------------------------------------------------------------
def page_1_decoration(canvas, doc):
    canvas.saveState()
    # Footer
    canvas.setFillColor(SLATE_100)
    canvas.rect(MARGIN_L, MARGIN_B - 4*mm, CONTENT_W, 0.3*mm, fill=1, stroke=0)
    canvas.setFillColor(SLATE_500)
    canvas.setFont('Body', 7.5)
    canvas.drawString(MARGIN_L, MARGIN_B - 8*mm,
        'Pushakin Flows — Sistem Manajemen Produksi Kehumasan')
    canvas.drawRightString(PAGE_W - MARGIN_R, MARGIN_B - 8*mm,
        'Lembar 1 / 3')
    canvas.restoreState()

def page_2_3_decoration(canvas, doc):
    canvas.saveState()
    # Top violet accent strip
    canvas.setFillColor(VIOLET)
    canvas.rect(0, PAGE_H - 6*mm, PAGE_W, 6*mm, fill=1, stroke=0)
    canvas.setFillColor(AMBER)
    canvas.rect(0, PAGE_H - 6*mm, PAGE_W * 0.18, 6*mm, fill=1, stroke=0)
    # Small "logo" in the top strip
    canvas.setFillColor(WHITE)
    canvas.setFont('Body-Bold', 8.5)
    canvas.drawString(MARGIN_L, PAGE_H - 4.2*mm, 'Pushakin Flows')
    canvas.setFont('Body', 7.5)
    canvas.drawCentredString(PAGE_W / 2, PAGE_H - 4.2*mm,
        'Ringkasan Sistem — Bahan Presentasi 2026')
    # Footer
    canvas.setFillColor(SLATE_100)
    canvas.rect(MARGIN_L, MARGIN_B - 4*mm, CONTENT_W, 0.3*mm, fill=1, stroke=0)
    canvas.setFillColor(SLATE_500)
    canvas.setFont('Body', 7.5)
    canvas.drawString(MARGIN_L, MARGIN_B - 8*mm,
        'Pushakin Flows — Sistem Manajemen Produksi Kehumasan')
    page_num = 2 if doc.page == 2 else 3
    canvas.drawRightString(PAGE_W - MARGIN_R, MARGIN_B - 8*mm,
        f'Lembar {page_num} / 3')
    canvas.restoreState()

# Build doc with custom page templates
doc = BaseDocTemplate(
    OUTPUT_PDF,
    pagesize=A4,
    leftMargin=MARGIN_L, rightMargin=MARGIN_R,
    topMargin=MARGIN_T, bottomMargin=MARGIN_B,
    title='Ringkasan Pushakin Flows — Bahan Presentasi',
    author='Pushakin Flows',
    subject='Ringkasan Sistem Manajemen Produksi Kehumasan',
    creator='Pushakin Flows',
)

frame_full = Frame(MARGIN_L, MARGIN_B, CONTENT_W,
                   PAGE_H - MARGIN_T - MARGIN_B,
                   id='full', showBoundary=0,
                   leftPadding=0, rightPadding=0,
                   topPadding=0, bottomPadding=0)

doc.addPageTemplates([
    PageTemplate(id='P1', frames=[frame_full], onPage=page_1_decoration),
    PageTemplate(id='P23', frames=[frame_full], onPage=page_2_3_decoration),
])

story = []

# ===========================================================================
# PAGE 1 — Nama & Tujuan
# ===========================================================================
story.append(HeaderBar('Pushakin Flows',
    'Sistem Manajemen Produksi Kehumasan — Pusat Hubungan Masyarakat'))
story.append(Spacer(1, 4*mm))

# Section heading 1
story.append(Paragraph('1.&nbsp;&nbsp;Nama dan Tujuan', st_h1))
story.append(Spacer(1, 1*mm))

# Purpose paragraph
purpose_text = (
    '<b>Pushakin Flows</b> adalah aplikasi web manajemen alur kerja (workflow) '
    'produksi kehumasan yang menggabungkan manajemen surat, penugasan tim, '
    'produksi konten, publikasi, hingga evaluasi dalam satu platform terpadu. '
    'Aplikasi ini dibangun untuk Pusat Hubungan Masyarakat dan Keterbukaan '
    'Informasi (Humas) dengan tujuan utama menggantikan praktik kerja manual '
    'yang tersebar di banyak aplikasi menjadi alur digital yang terstruktur, '
    'terlacak, dan transparan.'
)
story.append(Paragraph(purpose_text, st_body))
story.append(Spacer(1, 3*mm))

# Before/After table
sebelum = [
    '<font color="#E11D48">✗</font> Permohonan masuk via WhatsApp/email, '
    'sulit dilacak.',
    '<font color="#E11D48">✗</font> Penugasan tim manual lewat chat, '
    'status pekerjaan tidak jelas.',
    '<font color="#E11D48">✗</font> File kerja tersebar di Google Drive '
    'pribadi &amp; folder acak.',
    '<font color="#E11D48">✗</font> Tidak ada visibilitas progres untuk '
    'pimpinan.',
    '<font color="#E11D48">✗</font> Laporan kegiatan disusun manual di '
    'akhir tahun — rawan hilang.',
    '<font color="#E11D48">✗</font> Tidak ada jejak audit (siapa kapan '
    'menyetujui/menolak).',
]
sesudah = [
    '<font color="#10B981">✓</font> Permohonan tercatat otomatis dengan '
    'nomor &amp; status real-time.',
    '<font color="#10B981">✓</font> Penugasan otomatis ke tim produksi '
    'berdasarkan peran (role).',
    '<font color="#10B981">✓</font> Google Drive otomatis dibuatkan '
    'folder per tahap &amp; per anggota tim.',
    '<font color="#10B981">✓</font> Dashboard &amp; Statistik memantau '
    'progres semua kegiatan.',
    '<font color="#10B981">✓</font> Laporan kegiatan bisa diunduh kapan '
    'saja (PDF/Excel).',
    '<font color="#10B981">✓</font> Jejak approval lengkap untuk audit '
    'internal &amp; LPSE.',
]

tbl_data = [[
    Paragraph('<b>KONDISI SEBELUM</b>', st_table_h),
    Paragraph('<b>KONDISI SESUDAH</b>', st_table_h),
]]
for s, d in zip(sebelum, sesudah):
    tbl_data.append([Paragraph(s, st_table_b), Paragraph(d, st_table_b)])

col_w = (CONTENT_W - 4*mm) / 2
ba_tbl = Table(tbl_data, colWidths=[col_w, col_w])
ba_tbl.setStyle(TableStyle([
    ('BACKGROUND', (0, 0), (-1, 0), SLATE_900),
    ('TEXTCOLOR', (0, 0), (-1, 0), WHITE),
    ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
    ('VALIGN', (0, 0), (-1, -1), 'TOP'),
    ('LEFTPADDING', (0, 0), (-1, -1), 5),
    ('RIGHTPADDING', (0, 0), (-1, -1), 5),
    ('TOPPADDING', (0, 0), (-1, -1), 4),
    ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
    ('ROWBACKGROUNDS', (0, 1), (-1, -1), [SLATE_50, WHITE]),
    ('LINEABOVE', (0, 1), (-1, 1), 0.5, SLATE_500),
    ('LINEBELOW', (0, -1), (-1, -1), 0.5, SLATE_500),
    ('LINEBEFORE', (1, 0), (1, -1), 0.5, SLATE_500),
]))
story.append(ba_tbl)
story.append(Spacer(1, 4*mm))

# 5-stage workflow strip
story.append(Paragraph('<b>Alur 5 Tahap Produksi Kehumasan</b>',
    ParagraphStyle('StripTitle', fontName='Body-Bold', fontSize=10,
                   textColor=SLATE_900, spaceAfter=2)))
story.append(StageStrip())
story.append(Spacer(1, 3*mm))

# Tujuan strategis
story.append(Paragraph('<b>Tiga Tujuan Strategis</b>',
    ParagraphStyle('ObjTitle', fontName='Body-Bold', fontSize=10,
                   textColor=SLATE_900, spaceAfter=3)))

obj_data = [
    [Paragraph('<font color="#7C3AED" size="14"><b>1</b></font>', st_body_s),
     Paragraph('<b>Terlacak</b><br/>Setiap permohonan, dokumen, dan approval '
               'tercatat dengan waktu &amp; penanggung jawab. Tidak ada '
               'pekerjaan yang hilang.', st_body_s),
     Paragraph('<font color="#7C3AED" size="14"><b>2</b></font>', st_body_s),
     Paragraph('<b>Terpadu</b><br/>Surat, penugasan, file Drive, publikasi, '
               'dan laporan dalam satu sistem. Tim cukup login satu aplikasi.',
               st_body_s),
     Paragraph('<font color="#7C3AED" size="14"><b>3</b></font>', st_body_s),
     Paragraph('<b>Transparan</b><br/>Pimpinan &amp; publik dapat memantau '
               'progres kegiatan via dashboard &amp; public tracker '
               'real-time.', st_body_s)],
]
obj_tbl = Table(obj_data,
    colWidths=[8*mm, (CONTENT_W - 24*mm)/3, 8*mm, (CONTENT_W - 24*mm)/3,
               8*mm, (CONTENT_W - 24*mm)/3])
obj_tbl.setStyle(TableStyle([
    ('VALIGN', (0,0), (-1,-1), 'TOP'),
    ('LEFTPADDING', (0,0), (-1,-1), 2),
    ('RIGHTPADDING', (0,0), (-1,-1), 2),
    ('TOPPADDING', (0,0), (-1,-1), 3),
    ('BOTTOMPADDING', (0,0), (-1,-1), 3),
    ('BACKGROUND', (0,0), (-1,-1), SLATE_50),
    ('BOX', (0,0), (-1,-1), 0.5, SLATE_500),
    ('LINEBEFORE', (2,0), (2,-1), 0.3, SLATE_500),
    ('LINEBEFORE', (4,0), (4,-1), 0.3, SLATE_500),
]))
story.append(obj_tbl)
story.append(Spacer(1, 4*mm))

# Integrasi eksternal strip — fill the bottom of page 1 with a meaningful
# visual element showing what systems Pushakin Flows connects to.
story.append(Paragraph('<b>Integrasi Eksternal</b>',
    ParagraphStyle('IntTitle', fontName='Body-Bold', fontSize=10,
                   textColor=SLATE_900, spaceAfter=3)))
story.append(Paragraph(
    'Pushakin Flows tidak berdiri sendiri — sistem ini terhubung dengan '
    'beberapa layanan eksternal untuk otomasi end-to-end.',
    st_body_s))
story.append(Spacer(1, 2*mm))

def integ_chip(label, desc, color):
    """A small integration chip with colored icon area."""
    icon_tbl = Table([[Paragraph('<font color="white" size="11"><b>&#9679;</b></font>',
        ParagraphStyle('Ico', fontName='Body-Bold', fontSize=11, alignment=TA_CENTER))]],
        colWidths=[8*mm], rowHeights=[8*mm])
    icon_tbl.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), color),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('LEFTPADDING', (0,0), (-1,-1), 0),
        ('RIGHTPADDING', (0,0), (-1,-1), 0),
        ('TOPPADDING', (0,0), (-1,-1), 0),
        ('BOTTOMPADDING', (0,0), (-1,-1), 0),
    ]))
    txt = Paragraph(
        f'<b>{label}</b><br/><font size="7" color="#64748B">{desc}</font>',
        ParagraphStyle('ChipTxt', fontName='Body', fontSize=8.5,
                       leading=10.5, textColor=SLATE_900))
    cell = Table([[icon_tbl, txt]], colWidths=[10*mm, 38*mm])
    cell.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('LEFTPADDING', (0,0), (-1,-1), 0),
        ('RIGHTPADDING', (0,0), (-1,-1), 4),
        ('TOPPADDING', (0,0), (-1,-1), 2),
        ('BOTTOMPADDING', (0,0), (-1,-1), 2),
    ]))
    return cell

integ_row = Table([[
    integ_chip('Google Drive', 'Folder otomatis per tahap &amp; tim', VIOLET),
    integ_chip('WhatsApp', 'Notifikasi chat &amp; status', EMERALD),
    integ_chip('Email', 'Notifikasi approval &amp; surat', AMBER),
    integ_chip('Public Tracker', 'Halaman publik tanpa login', HexColor('#6366F1')),
]], colWidths=[CONTENT_W/4]*4)
integ_row.setStyle(TableStyle([
    ('VALIGN', (0,0), (-1,-1), 'TOP'),
    ('LEFTPADDING', (0,0), (-1,-1), 1),
    ('RIGHTPADDING', (0,0), (-1,-1), 1),
    ('TOPPADDING', (0,0), (-1,-1), 3),
    ('BOTTOMPADDING', (0,0), (-1,-1), 3),
    ('BOX', (0,0), (-1,-1), 0.4, SLATE_500),
    ('INNERGRID', (0,0), (-1,-1), 0.3, SLATE_500),
    ('BACKGROUND', (0,0), (-1,-1), WHITE),
]))
story.append(integ_row)
story.append(Spacer(1, 4*mm))

# Peran Pengguna section — fill remaining bottom of page 1 with role badges
story.append(Paragraph('<b>Peran Pengguna</b>',
    ParagraphStyle('RoleTitle', fontName='Body-Bold', fontSize=10,
                   textColor=SLATE_900, spaceAfter=3)))
story.append(Paragraph(
    'Sistem membedakan hak akses berdasarkan peran tim. Setiap peran melihat '
    'menu dan dokumen yang relevan saja — kerja tetap fokus dan aman.',
    st_body_s))
story.append(Spacer(1, 2*mm))

# 9 role badges in a 5-2-2 layout (or 5x2 + 1)
def role_chip(label, color):
    cell = Table([[Paragraph(
        f'<font color="white" size="8"><b>{label}</b></font>',
        ParagraphStyle('RT', fontName='Body-Bold', fontSize=8,
                       alignment=TA_CENTER, leading=10))]],
        colWidths=[33*mm], rowHeights=[7*mm])
    cell.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), color),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('LEFTPADDING', (0,0), (-1,-1), 2),
        ('RIGHTPADDING', (0,0), (-1,-1), 2),
        ('TOPPADDING', (0,0), (-1,-1), 0),
        ('BOTTOMPADDING', (0,0), (-1,-1), 0),
        ('ROUNDEDCORNERS', [4,4,4,4]),
    ]))
    return cell

roles = [
    ('Admin',              HexColor('#DC2626')),   # red — full access
    ('Manager',            VIOLET),                # purple
    ('Reviewer',           HexColor('#6366F1')),   # indigo
    ('Reporter',           HexColor('#0891B2')),   # cyan
    ('Photographer',       HexColor('#059669')),   # emerald
    ('Videographer',       HexColor('#16A34A')),   # green
    ('Content Creator',    HexColor('#0EA5E9')),   # sky
    ('Audio',              HexColor('#9333EA')),   # purple
    ('Publisher Web',      AMBER),
    ('Publisher Sosmed',   HexColor('#EA580C')),   # orange
]
# 5 chips per row, 2 rows
role_rows = []
for i in range(0, len(roles), 5):
    chunk = roles[i:i+5]
    role_rows.append([role_chip(lbl, col) for lbl, col in chunk])
    # pad short rows with empty cells
    while len(role_rows[-1]) < 5:
        role_rows[-1].append('')

role_tbl = Table(role_rows,
    colWidths=[CONTENT_W/5]*5,
    rowHeights=[8*mm]*len(role_rows))
role_tbl.setStyle(TableStyle([
    ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
    ('ALIGN', (0,0), (-1,-1), 'CENTER'),
    ('LEFTPADDING', (0,0), (-1,-1), 1),
    ('RIGHTPADDING', (0,0), (-1,-1), 1),
    ('TOPPADDING', (0,0), (-1,-1), 1),
    ('BOTTOMPADDING', (0,0), (-1,-1), 1),
]))
story.append(role_tbl)

# Force next page on page 2 template
story.append(NextPageTemplate('P23'))
story.append(PageBreak())

# ===========================================================================
# PAGE 2 — Fitur & Fungsi (Bagian 1)
# ===========================================================================
story.append(Paragraph('2.&nbsp;&nbsp;Fitur dan Fungsi', st_h1))
story.append(Paragraph(
    'Berikut fitur utama Pushakin Flows beserta tangkapan layar sebagai bukti '
    'implementasi. Setiap peran (Admin, Manager, Reviewer, Reporter, '
    'Photographer, Videographer, Content Creator, Audio, Publisher) memiliki '
    'hak akses yang berbeda pada setiap fitur.',
    st_body_s))
story.append(Spacer(1, 3*mm))

# Build 2x3 grid of feature cards (6 features)
card_w = (CONTENT_W - 4*mm) / 2

cards_p2 = [
    feature_card(
        1, 'Dashboard',
        'Ringkasan status kegiatan &amp; dokumen menunggu approval.',
        [
            'Jumlah kegiatan aktif &amp; selesai',
            'Notifikasi dokumen pending review',
            'Quick access ke semua modul',
        ],
        'full-01-dashboard.png'
    ),
    feature_card(
        2, 'Statistik &amp; Progress',
        'Visualisasi progres setiap tahapan produksi kehumasan.',
        [
            'Pie/bar chart distribusi status',
            'Filter per tahap &amp; per tim',
            'Indikator keterlambatan otomatis',
        ],
        'full-06-statistik.png'
    ),
    feature_card(
        3, 'Manajemen Surat',
        'Pencatatan &amp; pengarsipan surat masuk/keluar.',
        [
            'Nomor surat otomatis (anti-bentrok)',
            'Upload scan + klasifikasi',
            'Pencarian &amp; rekapitulasi cepat',
        ],
        'focus-12-surat.png'
    ),
    feature_card(
        4, 'Program Kegiatan',
        'Penyusunan &amp; tracking program kerja tahunan.',
        [
            'Form program dengan multi-tahap',
            'Penetapan PIC &amp; target selesai',
            'Status real-time per program',
        ],
        '03-create-project-tahap.png'
    ),
    feature_card(
        5, 'Inbox Surat Tugas',
        'Kotak masuk personal untuk surat tugas &amp; notifikasi.',
        [
            'Surat tugas otomatis dari sistem',
            'Notifikasi approval / penolakan',
            'Tandai dibaca / arsipkan',
        ],
        'fullpage-11-inbox.png'
    ),
    feature_card(
        6, 'Laporan Kegiatan',
        'Ekspor laporan individual atau tim dalam PDF/Excel.',
        [
            'Filter periode &amp; jenis kegiatan',
            'Export Excel (semua kolom)',
            'Export PDF (ringkas, siap cetak)',
        ],
        'full-05-laporan.png'
    ),
]

# Arrange as 2 columns x 3 rows
grid_p2 = Table(
    [
        [cards_p2[0], cards_p2[1]],
        [cards_p2[2], cards_p2[3]],
        [cards_p2[4], cards_p2[5]],
    ],
    colWidths=[card_w, card_w]
)
grid_p2.setStyle(TableStyle([
    ('VALIGN', (0,0), (-1,-1), 'TOP'),
    ('LEFTPADDING', (0,0), (-1,-1), 1),
    ('RIGHTPADDING', (0,0), (-1,-1), 1),
    ('TOPPADDING', (0,0), (-1,-1), 2),
    ('BOTTOMPADDING', (0,0), (-1,-1), 4),
    ('BOX', (0,0), (-1,-1), 0.4, SLATE_500),
    ('INNERGRID', (0,0), (-1,-1), 0.3, SLATE_500),
    ('BACKGROUND', (0,0), (-1,-1), WHITE),
]))
story.append(grid_p2)

# Force page 3
story.append(PageBreak())

# ===========================================================================
# PAGE 3 — Fitur & Fungsi (Bagian 2) + Penutup
# ===========================================================================
story.append(Paragraph('2.&nbsp;&nbsp;Fitur dan Fungsi <font size="9" '
    'color="#64748B">(lanjutan)</font>', st_h1))
story.append(Spacer(1, 2*mm))

cards_p3 = [
    feature_card(
        7, 'Manajemen Inventaris',
        'Pengelolaan barang inventaris humas (kamera, tripod, dsb.).',
        [
            'Stok, peminjaman, &amp; pembagian',
            'Foto bukti via kamera webcam',
            'Riwayat transaksi per barang',
        ],
        'full-07-inventaris.png'
    ),
    feature_card(
        8, 'Manajemen Relasi',
        'Database relasi/kerjasama eksternal (media, komunitas, instansi).',
        [
            'Profil &amp; dokumen kerjasama',
            'Kategorisasi &amp; pencarian',
            'Upload contoh hasil kerjasama',
        ],
        'full-08-relasi.png'
    ),
    feature_card(
        9, 'Statistik Evaluasi',
        'Analisis mendalam performa tim &amp; program (Manager/Admin).',
        [
            'Produktivitas per anggota tim',
            'Statistik keberhasilan program',
            'Identifikasi bottleneck tahap',
        ],
        'fullpage-06-statistik.png'
    ),
    text_feature_card(
        10, 'Manajemen User',
        'Pengaturan akun, peran, dan hak akses setiap pengguna.',
        [
            'Tambah/edit/hapus user',
            'Reset &amp; ubah password',
            'Mode impersonasi untuk debug',
        ]
    ),
    text_feature_card(
        11, 'Pengaturan &amp; Notifikasi',
        'Konfigurasi sistem, provider WA, dan preferensi notifikasi.',
        [
            'Multi-provider WhatsApp (UltraMsg/CallMeBot)',
            'Pengaturan auto-approval per tahap',
            'Email &amp; WA notification preferences',
        ]
    ),
    feature_card(
        12, 'Public Tracker',
        'Halaman publik pelacakan kegiatan (tanpa login).',
        [
            'Status kegiatan real-time',
            'Estimasi tanggal selesai',
            'Transparansi untuk publik',
        ],
        '09-public-tracker.png'
    ),
]

# Grid: row1 = card7 | card8, row2 = card9 | card10, row3 = card11 | card12
grid_p3 = Table(
    [
        [cards_p3[0], cards_p3[1]],
        [cards_p3[2], cards_p3[3]],
        [cards_p3[4], cards_p3[5]],
    ],
    colWidths=[card_w, card_w]
)
grid_p3.setStyle(TableStyle([
    ('VALIGN', (0,0), (-1,-1), 'TOP'),
    ('LEFTPADDING', (0,0), (-1,-1), 1),
    ('RIGHTPADDING', (0,0), (-1,-1), 1),
    ('TOPPADDING', (0,0), (-1,-1), 2),
    ('BOTTOMPADDING', (0,0), (-1,-1), 4),
    ('BOX', (0,0), (-1,-1), 0.4, SLATE_500),
    ('INNERGRID', (0,0), (-1,-1), 0.3, SLATE_500),
    ('BACKGROUND', (0,0), (-1,-1), WHITE),
]))
story.append(grid_p3)
story.append(Spacer(1, 3*mm))

# Closing bar + Developer card (combined)
# Left side: developer card (avatar circle with initials + name + role)
# Right side: kesimpulan text

# Avatar circle with initials "F" (Fajrianor)
class AvatarCircle(Flowable):
    """A circular avatar with initials, drawn on canvas."""
    def __init__(self, initials='F', size=16*mm, bg=AMBER, fg=WHITE):
        super().__init__()
        self.initials = initials
        self.size = size
        self.bg = bg
        self.fg = fg
        self.width = size
        self.height = size
    def draw(self):
        c = self.canv
        c.setFillColor(self.bg)
        c.setStrokeColor(WHITE)
        c.setLineWidth(1.5)
        c.circle(self.size/2, self.size/2, self.size/2, fill=1, stroke=1)
        c.setFillColor(self.fg)
        c.setFont('Body-Bold', 16)
        # Center text baseline — fontSize 16 ≈ 11pt above baseline
        c.drawCentredString(self.size/2, self.size/2 - 5.5, self.initials)

avatar = AvatarCircle(initials='F', size=16*mm, bg=AMBER, fg=WHITE)

dev_name_style = ParagraphStyle('DevName', fontName='Body-Bold', fontSize=11,
    leading=13, textColor=WHITE, alignment=TA_LEFT, spaceAfter=0)
dev_role_style = ParagraphStyle('DevRole', fontName='Body', fontSize=8.5,
    leading=10.5, textColor=HexColor('#FCE7C3'), alignment=TA_LEFT, spaceAfter=0)
dev_label_style = ParagraphStyle('DevLabel', fontName='Body-Bold', fontSize=7.5,
    leading=9.5, textColor=AMBER, alignment=TA_LEFT, spaceAfter=1)

dev_info = Table([
    [Paragraph('PENGEMBANG', dev_label_style)],
    [Paragraph('Fajrianor', dev_name_style)],
    [Paragraph('Koordinator Humas &amp; Keterbukaan Informasi', dev_role_style)],
    [Paragraph('UIN Antasari Banjarmasin 2026', dev_role_style)],
], colWidths=[55*mm])
dev_info.setStyle(TableStyle([
    ('LEFTPADDING', (0,0), (-1,-1), 0),
    ('RIGHTPADDING', (0,0), (-1,-1), 0),
    ('TOPPADDING', (0,0), (-1,-1), 1),
    ('BOTTOMPADDING', (0,0), (-1,-1), 1),
    ('VALIGN', (0,0), (-1,-1), 'TOP'),
]))

dev_card = Table([[avatar, dev_info]],
    colWidths=[18*mm, 55*mm])
dev_card.setStyle(TableStyle([
    ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
    ('LEFTPADDING', (0,0), (-1,-1), 0),
    ('RIGHTPADDING', (0,0), (-1,-1), 4),
    ('TOPPADDING', (0,0), (-1,-1), 0),
    ('BOTTOMPADDING', (0,0), (-1,-1), 0),
]))

# Conclusion text (right side)
closing_text = (
    '<b>Kesimpulan:</b> Pushakin Flows mengubah kerja humas yang awalnya '
    'manual, tersebar, dan sulit dilacak menjadi alur digital 5-tahap yang '
    'terstruktur, transparan, dan dapat diaudit. Dengan 12+ modul '
    'terintegrasi, sistem ini meningkatkan efisiensi tim produksi '
    'kehumasan secara signifikan.'
)
conclusion_para = Paragraph(closing_text,
    ParagraphStyle('Close', fontName='Body', fontSize=8.5, leading=11.5,
        textColor=WHITE, alignment=TA_JUSTIFY))

# Combine into one combined bar (2 columns: dev card | conclusion)
combined_bar = Table(
    [[dev_card, conclusion_para]],
    colWidths=[75*mm, CONTENT_W - 75*mm - 4*mm]
)
combined_bar.setStyle(TableStyle([
    ('BACKGROUND', (0,0), (-1,-1), VIOLET),
    ('LEFTPADDING', (0,0), (-1,-1), 6),
    ('RIGHTPADDING', (0,0), (-1,-1), 6),
    ('TOPPADDING', (0,0), (-1,-1), 7),
    ('BOTTOMPADDING', (0,0), (-1,-1), 7),
    ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
    ('ALIGN', (0,0), (-1,-1), 'LEFT'),
    # Subtle separator line between dev card and conclusion
    ('LINEAFTER', (0,0), (0,0), 0.5, HexColor('#A78BFA')),
]))
story.append(combined_bar)

# ---------------------------------------------------------------------------
# Build
# ---------------------------------------------------------------------------
doc.build(story)

# Verify
from pypdf import PdfReader
reader = PdfReader(OUTPUT_PDF)
size_kb = os.path.getsize(OUTPUT_PDF) / 1024
print(f'OK: {OUTPUT_PDF}')
print(f'Pages: {len(reader.pages)}')
print(f'Size: {size_kb:.1f} KB')
