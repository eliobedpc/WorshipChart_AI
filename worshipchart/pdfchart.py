"""Printable, multipage lead-sheet PDF. ReportLab is a light web dependency."""
from io import BytesIO
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.utils import ImageReader
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.pagesizes import letter
from .printchart import cue_text

NAVY = HexColor('#17314A')
TEAL = HexColor('#008C91')
GRAY = HexColor('#607185')
BG = HexColor('#F0F5F8')


def _fonts():
    """Embed Unicode fonts if installed, otherwise rely on core PDF fonts."""
    candidates = [
        ('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
         '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'),
        ('/Library/Fonts/Arial Unicode.ttf', None),
    ]
    for regular, bold in candidates:
        if Path(regular).exists():
            try:
                pdfmetrics.registerFont(TTFont('WC-Regular', regular))
                if bold and Path(bold).exists():
                    pdfmetrics.registerFont(TTFont('WC-Bold', bold))
                else:
                    return 'WC-Regular', 'WC-Regular'
                return 'WC-Regular', 'WC-Bold'
            except Exception:
                pass
    return 'Helvetica', 'Helvetica-Bold'


def render_pdf(data):
    buff = BytesIO()
    c = Canvas(buff, pagesize=letter, pageCompression=1)
    regular, bold = _fonts()
    width, height = letter
    left, right, top, bottom = 47, 47, 46, 52
    usable = width - left - right
    page = 0
    y = 0

    def new_page():
        nonlocal y, page
        if page: c.showPage()
        page += 1
        logo_path = Path(__file__).resolve().parents[1] / 'static' / 'images' / 'worshipchart_ai_logo.png'
        if logo_path.exists():
            c.drawImage(ImageReader(str(logo_path)), left, height-32, width=21, height=21, preserveAspectRatio=True, mask='auto')
        c.setFillColor(NAVY)
        c.setFont(bold, 9)
        c.drawString(left+27, height-29, 'WORSHIPCHART AI')
        c.setStrokeColor(HexColor('#D5E0E8'))
        c.line(left, height-35, width-right, height-35)
        c.setFillColor(GRAY)
        c.setFont(regular, 8)
        c.drawRightString(width-right, 29, f'Page {page}  ·  Review chords before performance')
        y = height-top-24

    def ensure(height_needed):
        if y-height_needed < bottom:
            new_page()

    new_page()
    c.setFillColor(NAVY)
    c.setFont(bold, 20)
    title = data['title']
    # Wrap long titles without overflowing the page.
    title_words = title.split()
    lines=[]; buf=''
    for word in title_words:
        trial = (buf+' '+word).strip()
        if pdfmetrics.stringWidth(trial,bold,20)>usable and buf:
            lines.append(buf); buf=word
        else: buf=trial
    if buf: lines.append(buf)
    for line in lines[:3]:
        ensure(26); c.drawString(left,y,line); y-=26
    y-=5
    c.setFont(regular,10)
    c.setFillColor(GRAY)
    c.drawString(left,y,f"Key: {data['key']}     Meter: {data['time_signature']}     Tempo: {data['bpm']} BPM")
    y-=15
    c.setFont(regular,8)
    c.drawString(left,y,f"Unaligned chord cues show grid positions ({data['unit']}).")
    y-=23
    previous_section = None
    for bar in data['bars']:
        section = bar['section']
        if section and section != previous_section:
            ensure(36)
            y-=5
            c.setFont(bold,10);c.setFillColor(TEAL)
            c.drawString(left,y,section.upper()[:65])
            y-=17
            previous_section=section
        # Wrap the word chips based on chord widths and lyric widths.
        lines=[]; current=[]; xx=0
        for token in bar['words']:
            chordline=' / '.join(token['chords'])
            word=token['word']
            advance=max(pdfmetrics.stringWidth(word,regular,11),pdfmetrics.stringWidth(chordline,bold,10))+11
            # Long tokens can exceed a page; display at full readable size and clip only extreme input.
            advance=min(max(advance,18),usable)
            if current and xx+advance>usable-24:
                lines.append(current);current=[];xx=0
            current.append((token,advance));xx+=advance
        if current:lines.append(current)
        cues=bar['cues']
        # If lyrics are missing, all changes are represented as measure cues.
        block_h=14 + (27*len(lines)) + (17 if cues else 0) + 10
        ensure(min(block_h, 110))
        c.setFillColor(BG)
        c.roundRect(left,y-10,usable,18,4,fill=1,stroke=0)
        c.setFillColor(NAVY);c.setFont(bold,9)
        incomplete = ' · partial bar' if not bar['is_complete'] else ''
        c.drawString(left+8,y-4,f"BAR {bar['bar']}{incomplete}")
        y-=21
        if lines:
            for line in lines:
                ensure(34)
                xx=left+8
                for token,adv in line:
                    chord=' / '.join(token['chords'])
                    if chord:
                        c.setFillColor(TEAL);c.setFont(bold,10)
                        c.drawString(xx,y,chord)
                    c.setFillColor(NAVY);c.setFont(regular,11)
                    c.drawString(xx,y-14,token['word'])
                    xx+=adv
                y-=29
        if cues:
            cue_line='Unaligned / instrumental: '+ '  |  '.join(cue_text(x) for x in cues)
            # Wrap cues rather than silently dropping chord changes.
            segments=[]; group=''
            for chunk in cue_line.split('  |  '):
                trial=(group+'  |  '+chunk) if group else chunk
                if pdfmetrics.stringWidth(trial,regular,8)>usable-18 and group:
                    segments.append(group);group=chunk
                else:group=trial
            if group:segments.append(group)
            for segment in segments:
                ensure(16)
                c.setFont(regular,8);c.setFillColor(GRAY)
                c.drawString(left+8,y,segment[:180]);y-=13
        y-=12
    c.save()
    return buff.getvalue()
