# Перечень элементов ПЭ3 по ГОСТ 2.701 (A4, основная надпись форма 2 / 2а по ГОСТ 2.104).
import os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from parts import PARTS, GROUPS, DOC, DECIMAL

pdfmetrics.registerFont(TTFont('G', '/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Oblique.ttf'))
OUT = sys.argv[1]
TITLE = DOC['title_block']['title']
DESIG = f'{DECIMAL} ПЭ3'
THICK, THIN = 0.6, 0.25

# ---------------- строки перечня ----------------
ORDER = ['C', 'DA', 'DD', 'G', 'L', 'R', 'VD', 'XP', 'XT']

def key(ref):
    m = re.match(r'([A-Z]+)(\d+)', ref)
    return ORDER.index(m.group(1)), int(m.group(2))

def refs_text(run):
    if len(run) == 1:
        return run[0]
    if len(run) == 2:
        return f'{run[0]}, {run[1]}'
    return f'{run[0]}…{run[-1]}'

rows = []           # (поз, наименование, кол, примечание)
by_prefix = {}
for ref in sorted(PARTS, key=key):
    by_prefix.setdefault(re.match(r'[A-Z]+', ref).group(0), []).append(ref)
BLOCKS = [['C'], ['DA', 'DD'], ['G'], ['L'], ['R'], ['VD'], ['XP'], ['XT']]
for block in BLOCKS:
    refs = [r for pref in block for r in by_prefix.get(pref, [])]
    if not refs:
        continue
    runs = []
    for ref in refs:
        p = PARTS[ref]
        sig = (p['kind'], p['body'], p['note'])
        n = key(ref)[1]
        last = runs[-1][1][-1] if runs else None
        if runs and runs[-1][0] == sig and re.match(r'[A-Z]+', last).group(0) == re.match(r'[A-Z]+', ref).group(0) and key(last)[1] == n - 1:
            runs[-1][1].append(ref)
        else:
            runs.append((sig, [ref]))
    kinds = {sig[0] for sig, _ in runs}
    grouped = len(runs) > 1 and len(kinds) == 1 and next(iter(kinds)) in GROUPS
    if rows:
        rows.append(('', '', '', ''))
    if grouped:
        rows.append(('', GROUPS[next(iter(kinds))], '', ''))
    for (kind, body, note), run in runs:
        drop = grouped and GROUPS[kind].startswith(kind[:-1])
        name = body if drop else f'{kind} {body}'
        rows.append((refs_text(run), name, str(len(run)), note))

# ---------------- рисование ----------------
W, H = 210, 297
c = canvas.Canvas(OUT, pagesize=(W * mm, H * mm))
c.setTitle(f'{DESIG} {TITLE}')

def line(x1, y1, x2, y2, w=THIN):
    c.setLineWidth(w * mm / 0.3528 * 0.3528)
    c.setLineWidth(w / 0.3528)
    c.line(x1 * mm, y1 * mm, x2 * mm, y2 * mm)

def text(s, x, y, size=3.5, align='c', rot=0, maxw=None):
    pt = size / 0.3528 / 0.72   # высота прописных ≈ 0,72 кегля
    while maxw and pdfmetrics.stringWidth(s, 'G', pt) / mm * 1 > maxw and pt > 5:
        pt -= 0.25
    c.saveState()
    c.translate(x * mm, y * mm)
    c.rotate(rot)
    c.setFont('G', pt)
    yoff = -size * 0.5 * mm
    if align == 'c':
        c.drawCentredString(0, yoff, s)
    elif align == 'l':
        c.drawString(0, yoff, s)
    else:
        c.drawRightString(0, yoff, s)
    c.restoreState()

def frame_and_extra():
    c.setLineWidth(THICK / 0.3528)
    c.rect(20 * mm, 5 * mm, 185 * mm, 287 * mm)
    # графы 19–23
    c.rect(8 * mm, 5 * mm, 12 * mm, 145 * mm)
    line(13, 5, 13, 150, THICK)
    for y in (30, 65, 90, 115):
        line(8, y, 20, y, THICK)
    for s, y in (('Инв. № подл.', 17.5), ('Подп. и дата', 47.5), ('Взам. инв. №', 77.5),
                 ('Инв. № дубл.', 102.5), ('Подп. и дата', 132.5)):
        text(s, 10.5, y, 2.0, rot=90)

def stamp_common(H0, u2v):
    """H0 — высота надписи; координаты (u от левого края надписи, v от верха)."""
    def P(u, v):
        return 20 + u, 5 + H0 - v
    def L(u1, v1, u2, v2, thick=False):
        x1, y1 = P(u1, v1); x2, y2 = P(u2, v2)
        line(x1, y1, x2, y2, THICK if thick else THIN)
    def T(s, u, v, size=2.5, align='c', maxw=None):
        x, y = P(u, v)
        text(s, x, y, size, align, maxw=maxw)
    return P, L, T

def stamp_form2(sheet, sheets):
    P, L, T = stamp_common(40, None)
    L(0, 0, 185, 0, True)
    L(7, 0, 7, 15, True)
    for u in (17, 40, 55, 65):
        L(u, 0, u, 40, True)
    L(135, 15, 135, 40, True)
    L(150, 15, 150, 25, True)
    L(165, 15, 165, 25, True)
    L(140, 20, 140, 25); L(145, 20, 145, 25)
    for v in (5, 10, 20, 25, 30, 35):
        L(0, v, 65, v)
    L(0, 15, 185, 15, True)
    L(135, 20, 185, 20, True)
    L(135, 25, 185, 25, True)
    for s, u in (('Изм.', 3.5), ('Лист', 12), ('№ докум.', 28.5), ('Подп.', 47.5), ('Дата', 60)):
        T(s, u, 12.5, 2.0)
    for s, v in (('Разраб.', 17.5), ('Пров.', 22.5), ('Н. контр.', 32.5), ('Утв.', 37.5)):
        T(s, 1, v, 2.0, 'l')
    T(DESIG, 125, 7.5, 5.0)
    T(TITLE, 100, 22.5, 3.5, maxw=66)
    T('Перечень элементов', 100, 30.5, 3.5, maxw=66)
    T('Лит.', 142.5, 17.5, 2.0); T('Лист', 157.5, 17.5, 2.0); T('Листов', 175, 17.5, 2.0)
    T(str(sheet), 157.5, 22.5, 2.5); T(str(sheets), 175, 22.5, 2.5)
    T(DOC['title_block']['company'], 160, 32.5, 3.5, maxw=48)

def stamp_form2a(sheet):
    P, L, T = stamp_common(15, None)
    L(0, 0, 185, 0, True)
    for u in (7, 17, 40, 55, 65, 175):
        L(u, 0, u, 15, True)
    L(0, 5, 65, 5); L(0, 10, 65, 10, True)
    L(175, 7, 185, 7)
    for s, u in (('Изм.', 3.5), ('Лист', 12), ('№ докум.', 28.5), ('Подп.', 47.5), ('Дата', 60)):
        T(s, u, 12.5, 2.0)
    T(DESIG, 120, 7.5, 5.0)
    T('Лист', 180, 3.5, 2.0)
    T(str(sheet), 180, 11, 2.5)

COLS = [20, 40, 150, 160, 205]
TOP = 292
HDR = 15
ROW = 8

def table(y_bottom, page_rows):
    line(20, TOP - HDR, 205, TOP - HDR, THICK)
    for x in COLS[1:-1]:
        line(x, TOP, x, y_bottom, THICK)
    text('Поз.', 30, TOP - 5, 3.0); text('обозна-', 30, TOP - 9, 3.0); text('чение', 30, TOP - 13, 3.0)
    text('Наименование', 95, TOP - 7.5, 3.5)
    text('Кол.', 155, TOP - 7.5, 3.0)
    text('Примечание', 182.5, TOP - 7.5, 3.5)
    y = TOP - HDR
    for r in page_rows:
        line(20, y - ROW, 205, y - ROW)
        yc = y - ROW / 2
        pos, name, qty, note = r
        text(pos, 21.5, yc, 3.0, 'l', maxw=18)
        if name and not pos and not qty:      # заголовок группы
            text(name, 95, yc, 3.5, 'c', maxw=106)
        else:
            text(name, 41.5, yc, 3.0, 'l', maxw=107)
        text(qty, 155, yc, 3.0, 'c')
        text(note, 161.5, yc, 3.0, 'l', maxw=42)
        y -= ROW

# раскладка по листам
first_cap = (TOP - HDR - 45) // ROW
next_cap = (TOP - HDR - 20) // ROW
pages = [rows[:first_cap]]
rest = rows[first_cap:]
while rest:
    pages.append(rest[:next_cap]); rest = rest[next_cap:]
total = len(pages)
for i, pr in enumerate(pages, 1):
    frame_and_extra()
    if i == 1:
        stamp_form2(1, total)
        table(45, pr + [('', '', '', '')] * (first_cap - len(pr)))
    else:
        stamp_form2a(i)
        table(20, pr + [('', '', '', '')] * (next_cap - len(pr)))
    text('Копировал', 110, 2.5, 2.5)
    text('Формат A4', 185, 2.5, 2.5)
    c.showPage()
c.save()
print('ПЭ3: строк', len(rows), 'листов', total)
