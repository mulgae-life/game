"""참새 떼 논의 몹 넷(참새, 거머리, 미꾸라지, 까치)과 왕 황새 어른, 노리개.

실행: python3 tools/art/den_ricefield.py [--preview 폴더]
결과: public/assets/mobs_ricefield.png/json(48x48, 다섯 칸씩 네 줄), boss_stork.png/json(128x128, 여덟 칸)
모두 왼쪽을 본다. 발바닥 외곽선은 몹 y=45, 왕 y=125.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Callable, Sequence

import numpy as np
from PIL import Image

from boss_kit import Big, polar
from mob_kit import WHITE, Pt, Ramp, along, done, face, paint
from pix import INK, PAL, Cv, off_palette, preview, rgba, save, sheet

P = PAL
DIRT, PAPER, IV, BRASS = P["dirt"], P["paper"], P["ivory"], P["brass"]
RED, ROSE, NIGHT, STEEL, TEAL = P["red"], P["rose"], P["night"], P["steel"], P["teal"]
FOX, LACQ, BLUE, HAIR = P["fox"], P["lacquer"], P["blue"], P["hair"]
MUD = [P["rock"][0], DIRT[0], DIRT[1], DIRT[2]]

FW = FH = 48
FOOT = 45  # 발바닥 외곽선이 놓이는 줄
MOB_COLS = 5


def plug(a: Big, most: int) -> None:
    """부위 사이에 갇힌 작은 틈을 둘레에서 가장 흔한 색으로 메운다"""
    open_ = ~a._alpha()
    seen = np.zeros_like(open_)
    for y0, x0 in np.argwhere(open_):
        if seen[y0, x0]:
            continue
        seen[y0, x0] = True
        blob = [(int(y0), int(x0))]
        edge: list[tuple[int, ...]] = []
        for y, x in blob:
            for j, i in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if not (0 <= j < a.h and 0 <= i < a.w):
                    continue
                if not open_[j, i]:
                    edge.append(a.cv.im.getpixel((i, j)))
                elif not seen[j, i]:
                    seen[j, i] = True
                    blob.append((j, i))
        if len(blob) <= most:
            a.cv.dots([(x, y) for y, x in blob], max(sorted(set(edge)), key=edge.count))


def finish(a: Big, foot: int) -> Big:
    """바닥선 아래와 칸 가장자리 한 줄을 비우고 외곽선을 두른다. 가장자리를 비워야 외곽선이 끊기지 않는다"""
    px = np.array(a.cv.im)
    px[foot:] = px[0] = px[:, 0] = px[:, -1] = 0
    b = Big(a.w, a.h)
    b.cv.paste(Image.fromarray(px, "RGBA"), 0, 0)
    done(b)
    return b


def mix(p: Pt, q: Pt, k: float) -> Pt:
    return (p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k)


# ---------------------------------------------------------------- 참새
SP_BELLY = [PAPER[0], PAPER[2], PAPER[3]]
SP_WING = [DIRT[0], DIRT[1], DIRT[2], DIRT[4]]
SPARROW = [
    ".....hhHHhhh.....",
    "...hhHHHHHhhhd...",
    "..hHHHHHHhhhhhd..",
    ".sSsSsSsSsSsSsSs.",
    ".SsSsSsSsSsSsSsu.",
    ".hkkkhhhhkkkkhdd.",
    "WkwwkhhhkkwwwkWd.",
    "WwkkkyyWWkkkwkWWd",
    "WwkkYYyyWkkkwWWWd",
    ".WkkYyyyoWkkWqqWd",
    "..rrYyyooWWWqqqw.",
    "...Wookk.WWWWqw..",
    "....qqqqqqWWww...",
]
SPARROW_PECK = [
    ".....hhHHhhh.....",
    "...hhHHHHHhhhd...",
    "..hHHHHHHhhhhhd..",
    ".sSsSsSsSsSsSsSs.",
    ".kkSsSsSsSkkSsSu.",
    ".hkkkhhhkkkkhhdd.",
    "WwkkkkkkkkwwkWWd.",
    "WwkkwyykwkkwkWWWd",
    "WwwkYYyywkkwwWWWd",
    ".yyYYYyyyWkkWqqWd",
    "mmmmmmyyyWWWqqqw.",
    ".ooooooooWWWWqw..",
    "....qqqqqWWWww...",
]
SPARROW_HURT = [
    ".....hhHHhhh.....",
    "...hhHHHHHhhhd...",
    "..hHHHHHHhhhhhd..",
    ".sSsSsSsSsSsSsSs.",
    ".SsSsSsSsSsSsSsu.",
    ".hhhHhhhhhhhhhdd.",
    ".kWWkhhWkWWWkWWd.",
    "WWkkWyyWWkkkWWWWd",
    ".kWWyYyykWWWkWWWd",
    ".WWyyyyyyWWWWqqWd",
    "..rymmmmyWrrWqqw.",
    "...oyttyoWWWWww..",
    "....ooookkWWww...",
]
SPARROW_C = {
    "h": LACQ[2], "H": LACQ[3], "d": LACQ[1], "s": PAPER[1], "S": PAPER[3], "u": PAPER[0], "k": INK, "w": WHITE,
    "W": IV[3], "y": BRASS[2], "Y": BRASS[3], "o": BRASS[1], "r": ROSE[2], "m": RED[0], "t": ROSE[1], "q": HAIR[0],
}


def ear(a: Big, pts: Sequence[Pt], n: int = 5) -> None:
    """부리에 문 벼 이삭. 고개를 숙인 줄기에 낟알이 두 줄로 달린다"""
    a.limb(pts, [0.7] * len(pts), [BRASS[1]], sep=INK, full=True)
    (x0, y0), (x1, y1) = pts[-2], pts[-1]
    for i in range(n):
        x, y = mix((x0, y0), (x1, y1), i / max(1, n - 1))
        s = 1 if i % 2 else -1
        a.ell(x + s * 1.3, y + 0.5, 1.5, 1.7, [BRASS[1], BRASS[2], BRASS[3]], sep=INK, full=True)


def sparrow_leg(a: Big, hip: Pt, foot: Pt, far: bool = False) -> None:
    c = [LACQ[2], LACQ[3]] if far else [LACQ[3], LACQ[4]]
    x, y = foot
    a.limb([hip, foot], [1, 0.8], c[1:], sep=INK, full=True)
    a.line([(x - 3, y), (x + 2, y)], c[1])


def sparrow_wing(a: Big, root: Pt, tips: Sequence[Pt], far: bool = False, r: float = 1.9) -> None:
    """편 날개. 갈색 칼깃 위에 흰 띠가 든 덮깃을 얹는다"""
    c = SP_WING[:3] if far else SP_WING
    for t in reversed(tips):
        a.limb([root, mix(root, t, 0.6), t], [r, r, 0.8], c, sep=INK, full=True)
    for t in reversed(tips):
        a.limb([root, mix(root, t, 0.5)], [r, r], [DIRT[0], DIRT[1]] if far else [LACQ[1], LACQ[2], DIRT[2]], sep=DIRT[0])
        if not far:
            a.px([mix(root, t, 0.62)], IV[3])


def shut_wing(a: Big, x: float, y: float) -> None:
    """접은 날개. 등에서 꽁지로 비스듬히 눕는다"""
    m = a.limb([(x, y), (x + 5, y + 3), (x + 11, y + 7)], [3.4, 3.8, 1], SP_WING, sep=INK, full=True)
    a.line([(x - 2, y + 2), (x + 4, y - 2)], IV[3], m)
    a.line([(x + 2, y + 4), (x + 9, y + 6)], DIRT[0], m)
    a.line([(x + 4, y + 2), (x + 10, y + 5)], DIRT[0], m)


def straw_tie(a: Big, x: float, y: float, sway: float = 0) -> None:
    """머리띠 매듭에서 뻗친 지푸라기"""
    for dx, dy in ((5, -5), (7, -1.6), (5.4, 2)):
        a.limb([(x, y), (x + dx, y + dy + sway)], [1, 0.6], [PAPER[1], PAPER[3]], sep=INK, full=True)
    a.ell(x, y, 1.8, 1.8, [PAPER[0], PAPER[2], PAPER[3]], sep=INK, full=True)


def sparrow(f: int) -> Big:
    a = Big(FW, FH)
    if f in (0, 1):
        b = f
        a.limb([(30, 34 + b), (37, 32), (43, 28 + b)], [3, 2.4, 1.6], SP_WING, sep=INK, full=True)
        sparrow_leg(a, (27, 39), (28, 44), True)
        sparrow_leg(a, (21, 39), (20, 44))
        a.ell(24, 34 + b * 0.6, 9.4, 7.6, SP_BELLY, sep=INK, full=True)
        shut_wing(a, 27, 30 + b)
        straw_tie(a, 28, 20 + b, b)
        face(a, 19, 24 + b, SPARROW, SPARROW_C)
        ear(a, [(15, 29 + b), (9, 29 + b), (6, 31 + b), (5, 37 + b)], 4)
    elif f == 2:
        # 두 날개를 치켜들고 통 튀어 오른다
        sparrow_wing(a, (20, 27), [(10, 9), (14, 7), (18, 8)], True)
        a.limb([(31, 32), (38, 34), (44, 35)], [3, 2.4, 1.6], SP_WING, sep=INK, full=True)
        sparrow_leg(a, (28, 36), (33, 41), True)
        sparrow_leg(a, (22, 37), (24, 44))
        a.ell(25, 31, 9.4, 7.4, SP_BELLY, sep=INK, full=True)
        sparrow_wing(a, (31, 28), [(35, 9), (39, 11), (42, 14), (45, 18), (45, 23)])
        straw_tie(a, 27, 17, -1)
        face(a, 19, 21, SPARROW, SPARROW_C)
        ear(a, [(15, 26), (9, 26), (6, 28), (5, 34)], 4)
    elif f == 3:
        sparrow_wing(a, (26, 24), [(20, 7), (24, 5), (28, 6)], True)
        a.limb([(33, 27), (39, 24), (45, 19)], [3, 2.4, 1.4], SP_WING, sep=INK, full=True)
        sparrow_leg(a, (33, 34), (41, 41), True)
        sparrow_leg(a, (27, 35), (28, 44))
        a.limb([(20, 30), (28, 30), (34, 28)], [6.4, 7.6, 5], SP_BELLY, sep=INK, full=True)
        sparrow_wing(a, (30, 25), [(33, 6), (38, 7), (42, 10), (45, 15)])
        straw_tie(a, 25, 21, -1)
        face(a, 15, 27, SPARROW_PECK, SPARROW_C)
        a.limb([(10, 31), (7, 31.8), (4, 33)], [2.8, 1.6, 0.4], BRASS[1:], sep=INK, full=True)
    else:
        a.limb([(33, 35), (40, 37), (45, 41)], [3, 2.4, 1.4], SP_WING, sep=INK, full=True)
        sparrow_wing(a, (22, 30), [(12, 20), (9, 24), (9, 28)], True)
        sparrow_leg(a, (31, 39), (34, 44), True)
        sparrow_leg(a, (24, 39), (18, 41))
        a.ell(28, 34, 9.4, 7.6, SP_BELLY, sep=INK, full=True)
        sparrow_wing(a, (33, 31), [(41, 18), (44, 22), (45, 27)])
        straw_tie(a, 33, 19, -2)
        face(a, 25, 23, SPARROW_HURT, SPARROW_C)
    a = finish(a, FOOT)
    if f in (3, 4):
        # 튀는 낟알
        for x, y in {3: [(4, 38), (9, 41), (2, 25)], 4: [(8, 12), (14, 8), (5, 17), (10, 36)]}[f]:
            a.cv.grid(x - 2, y - 2, [".kk.", "kYyk", "kyok", ".kk."], {"k": INK, "Y": BRASS[3], "y": BRASS[2], "o": BRASS[1]})
    return a


# ---------------------------------------------------------------- 거머리
SLIME = [P["purple"][0], RED[0], RED[1], ROSE[1]]
SLIME_FULL = [RED[0], RED[1], RED[2], RED[3]]
LEECH_EYES = {
    "calm": [".kkk...kkk.", "kLRRk.kLRRk", "kRRRk.kRRRk", "kkkkkRkkkkk", "kwkwkRkwkwk", "kwwwkRkwwwk", ".kkkRRRkkk."],
    "aim": [".kkk...kkk.", "kLRRk.kLRRk", "kkkRkRkRkkk", "kwkkkRkkkwk", "kwkwkRkwkwk", "kwwwkRkwwwk", ".kkkRRRkkk."],
    "wide": [".kkkk..kkkk.", "kwwwwkkwwwwk", "kwkkwkkwkkwk", "kwkkwkkwkkwk", "kwwwwkkwwwwk", ".kkkkRRkkkk."],
    "hurt": [".kkkk..kkkk.", "kwwkkkkkkwwk", "kkwwkkkkwwkk", "kkkwwkkwwkkk", "kkwwkkkkwwkk", "kwwkkkkkkwwk", ".kkkkRRkkkk."],
}
LEECH_C = {"k": INK, "w": WHITE, "R": RED[2], "L": FOX[3]}


def leech_body(a: Big, pts: Sequence[Pt], rr: Sequence[float], full: tuple[float, float] | None) -> None:
    """고리 진 몸. full은 피가 비쳐 붉은 자리(길이 비율)"""
    m = a.limb(pts, rr, SLIME, sep=INK, full=True)
    _, t = along(a, pts, rr)
    if full:
        on = m & (t > full[0]) & (t < full[1])
        px = np.array(a.cv.im)
        for c, d in zip(SLIME, SLIME_FULL):
            paint(a, on & (px == rgba(c)).all(-1), d)
    ring = (t * 11) % 1.0 < 0.2
    px = np.array(a.cv.im)
    for ramp in (SLIME, SLIME_FULL):
        for i in range(1, 4):
            paint(a, m & ring & (px == rgba(ramp[i])).all(-1), ramp[i - 1])


def sucker(a: Big, x: float, y: float, rx: float, ry: float, rot: float = 0) -> None:
    """동그란 빨판 입. 잔니가 빙 둘러 났다"""
    a.ell(x, y, rx, ry, [ROSE[0], ROSE[1], ROSE[2]], rot, sep=INK, full=True)
    a.ell(x, y, rx - 1.6, ry - 1.6, [INK], rot)
    a.ell(x + 0.4, y + 0.6, max(0.8, rx - 3), max(0.8, ry - 3), [RED[0]], rot)
    t = math.radians(rot)
    n = 8 if ry > 6 else 6
    for i in range(n):
        g = math.tau * (i + 0.5) / n
        u, v = math.cos(g) * (rx - 2), math.sin(g) * (ry - 2)
        a.px([(x + u * math.cos(t) - v * math.sin(t), y + u * math.sin(t) + v * math.cos(t))], IV[3])


def base_sucker(a: Big, x: float) -> None:
    a.ell(x, 43.4, 7, 2.4, [RED[0], ROSE[0], ROSE[1]], sep=INK, full=True)


def bib(a: Big, x: float, y: float, dx: float = 0) -> None:
    """목에 두른 흰 턱받이. 먹을 채비가 늘 되어 있다"""
    a.limb([(x + 6, y - 3), (x + 9, y - 6)], [1.2, 0.7], IV[1:], sep=INK, full=True)
    a.limb([(x + 6, y - 3), (x + 10, y - 2)], [1.2, 0.7], IV[1:], sep=INK, full=True)
    m = a.puff(a.shape([(x - 6, y - 1), (x + 6, y - 4), (x + 4 + dx, y + 5), (x - 2 + dx, y + 8), (x - 6 + dx, y + 5)]), IV[1:], 4, sep=INK, full=True, bias=0.1)
    a.line([(x - 6, y), (x + 6, y - 3)], IV[1], m)
    a.stamp(x - 2 + dx, y + 3, [(0, 0), (1, 0), (0, 1), (1, 1), (2, 1)], RED[2])


def leech(f: int) -> Big:
    a = Big(FW, FH)
    if f in (0, 1):
        s = f * 2
        base_sucker(a, 31)
        leech_body(a, [(33, 43), (37, 39), (31, 33), (25, 23), (21 - s, 15 + f)], [3.4, 5.4, 9.4, 4.8, 6], (0.2, 0.62))
        bib(a, 23 - f, 24 + f)
        sucker(a, 14.4 - s, 18 + f, 4.2, 5.8, 18)
        a.grid(16 - s, 6 + f, LEECH_EYES["calm"], LEECH_C)
        # 배에 도는 윤
        a.stamp(25, 34, [(0, 0), (0, 1), (1, -1)], FOX[3])
    elif f == 2:
        # 몸을 납작하게 옹크려 튀어 나갈 힘을 모은다
        base_sucker(a, 34)
        leech_body(a, [(34, 43), (41, 38), (34, 32), (24, 37), (17, 31)], [4, 5, 7, 7, 6.6], (0.25, 0.62))
        bib(a, 21, 37, 1)
        sucker(a, 10.4, 33, 4.2, 5.6, 6)
        a.grid(12, 21, LEECH_EYES["aim"], LEECH_C)
    elif f == 3:
        base_sucker(a, 38)
        leech_body(a, [(39, 43), (43, 36), (37, 28), (25, 23), (12, 23)], [3.4, 4, 5, 3.4, 6.4], (0.3, 0.6))
        bib(a, 22, 25, 3)
        sucker(a, 7, 24, 5.6, 8.6, 0)
        a.grid(10, 12, LEECH_EYES["wide"], LEECH_C)
    else:
        base_sucker(a, 31)
        leech_body(a, [(31, 43), (25, 37), (32, 30), (39, 23), (32, 15)], [4, 6.4, 7.6, 5.4, 6.4], (0.1, 0.5))
        bib(a, 31, 24, 2)
        sucker(a, 24, 15, 3.4, 3.8, 0)
        a.grid(26, 8, LEECH_EYES["hurt"], LEECH_C)
    a = finish(a, FOOT)
    if f == 4:
        for x, y in ((16, 7), (12, 17), (17, 27)):
            a.cv.grid(x - 2, y - 2, [".k..", "kRk.", "kRrk", ".kk."], {"k": INK, "R": RED[3], "r": RED[2]})
    return a


# ---------------------------------------------------------------- 미꾸라지
LOACH = [P["rock"][0], P["rock"][2], P["rock"][3], P["rock"][4]]
LOACH_LOW = [PAPER[0], PAPER[1], PAPER[3]]
LOACH_HEAD = [
    "........LLLLLL......",
    "......LLDDsDDDDd....",
    ".....LDDDDDDDDsDdd..",
    "....LkkkkDDkkkkDDdd.",
    "...LDkkkkkDkkkkkDsd.",
    "..LDDkwkwkDkwkwkDDdd",
    ".LDDDkwwkDDkwwkDDDdd",
    "LDkDkDDDDDDDDDDDkDdd",
    "DDDDDDDDDDDDDDDkDDdd",
    "ckkDDDDDDDDDkkkcDDdd",
    "ccckkkkkkkkkccccDdd.",
    ".cccccccccccccccoo..",
    "...cccccccccooo.....",
]
LOACH_GRIN = [
    "........LLLLLL......",
    "......LLDDsDDDDd....",
    ".....LDDDDDDDDsDdd..",
    "....LDkkDDDkkDDDDdd.",
    "...LDkDDkDkDDkDDDsd.",
    "..LDDDDDDDDDDDDDDDdd",
    ".LDDDDDDDDDDDDDDDDdd",
    "LDkDkDDDDDDDDDDDkDdd",
    "DDDDDDDDDDDDDDDkDDdd",
    "ckkkkkkkkkkkkkkcDDdd",
    "cckwwkwwkwwkwkccDdd.",
    ".cckmmtttmmkkcccoo..",
    "...cckkkkkccooo.....",
]
LOACH_HURT = [
    "........LLLLLL......",
    "......LLDDsDDDDd....",
    ".....LDDDDDDDDsDdd..",
    "....LkkDDDDDkkDDDdd.",
    "...LDDkkDDDkkDDDDsd.",
    "..LDDDDkkDkkDDDDDDdd",
    ".LDDDDkkDDDkkDDDDDdd",
    "LDkDkkDDDDDDkkDDDDdd",
    "DDDDDDDDDDDDDDDDDDdd",
    "cccDkkkkkkkkkDDDDDdd",
    "ccckmmmmmmmmmkccDdd.",
    ".cckmmtttttmmkccoo..",
    "...ckkkkkkkkkoo.....",
]
LOACH_C = {
    "D": P["rock"][3], "L": P["rock"][4], "d": P["rock"][2], "s": P["rock"][1], "c": PAPER[2], "o": PAPER[0], "k": INK, "w": WHITE, "m": RED[0], "t": ROSE[1],
}


def whisker(a: Big, pts: Sequence[Pt], far: bool = False) -> None:
    a.limb(pts, [0.55] * len(pts), [BRASS[1]] if far else [BRASS[3]], sep=INK, full=True)


def loach_body(a: Big, pts: Sequence[Pt], rr: Sequence[float], belly: float) -> None:
    """미끈하고 긴 몸. belly는 배가 보이는 쪽(-1 왼쪽, 1 오른쪽)"""
    m = a.limb(pts, rr, LOACH, sep=INK, full=True)
    a.limb([(x + belly * r * 0.55, y) for (x, y), r in zip(pts[:-1], rr)], [r * 0.5 for r in rr[:-1]], LOACH_LOW, clip=m)
    spot = ((a.xx * 3 + a.yy * 5) % 17 < 2) & ((a.xx + a.yy) % 3 != 0)
    px = np.array(a.cv.im)
    back = m & ((px == rgba(LOACH[2])).all(-1) | (px == rgba(LOACH[3])).all(-1))
    paint(a, back & spot, P["rock"][0])


FIN = [P["rock"][2], P["rock"][4], PAPER[1], PAPER[2]]


def loach_tail(a: Big, root: Pt, deg: float, ln: float = 10) -> None:
    """살이 보이는 둥근 꼬리지느러미. 살이 짙거나 끝이 갈라지면 주먹처럼 보인다"""
    wide = 40
    edge = [polar(root, deg + wide * k, ln * q) for k, q in ((-1, 0.72), (-0.75, 0.94), (-0.4, 1.06), (0, 1.1), (0.4, 1.06), (0.75, 0.94), (1, 0.72))]
    m = a.puff(a.shape([polar(root, deg + 90, 1), polar(root, deg - 90, 1), *edge], False), FIN, 3, sep=INK, full=True, bias=0.3)
    for k in (-0.5, 0, 0.5):
        a.line([polar(root, deg + wide * k, 4), polar(root, deg + wide * k, ln * 0.92)], FIN[1], m)


def mud_stain(a: Big, x: float, y: float) -> None:
    """등에 말라붙은 진흙"""
    m = a._alpha()
    a.ell(x, y, 2.8, 1.7, [DIRT[0], DIRT[1]], -20, clip=m)
    a.line([(x + 1, y + 1), (x + 1, y + 3)], DIRT[0], m)


def paddle(a: Big, root: Pt, tip: Pt, far: bool = False) -> None:
    """가슴지느러미. 손으로 보이지 않게 마디와 손가락 없이 한 장의 둥근 잎으로 그린다"""
    c = [PAPER[0], PAPER[1]] if far else [PAPER[0], PAPER[1], PAPER[2], PAPER[3]]
    m = a.limb([root, mix(root, tip, 0.65), tip], [1.3, 3, 1.8], c, sep=INK, full=True)
    a.line([mix(root, tip, 0.35), mix(root, tip, 1.1)], c[0], m)


def towel(a: Big, x: float, y: float, sway: float = 0) -> None:
    """목에 질끈 맨 수건"""
    a.limb([(x + 4, y + 1), (x + 8, y + 5), (x + 9 + sway, y + 10)], [1.6, 2, 1.4], TEAL[:3], sep=INK, full=True)
    a.limb([(x - 6, y - 1), (x, y + 1.6), (x + 6, y)], [1.9, 2.2, 1.9], TEAL, sep=INK, full=True)


def mud_blob(a: Big, x: float, y: float, r: float) -> None:
    a.ell(x, y, r, r * 0.9, MUD[1:], sep=INK, full=True)


def mudfish(f: int) -> Big:
    a = Big(FW, FH)
    if f in (0, 1):
        b = f
        loach_tail(a, (38, 38), 48 + b * 10)
        loach_body(a, [(17, 15 + b), (20, 25 + b), (27, 33), (27, 40), (33, 42), (39, 37)], [5.4, 5.8, 5.4, 4.6, 3.2, 2], -1)
        whisker(a, [(21, 17 + b), (27, 19 + b), (30, 15 + b)], True)
        towel(a, 18, 21 + b)
        face(a, 17, 11 + b, LOACH_HEAD, LOACH_C)
        mud_stain(a, 23, 7 + b)
        mud_stain(a, 30, 36)
        whisker(a, [(11, 15 + b), (6, 17 + b), (2, 13 + b), (4, 9 + b), (6, 11 + b)])
        whisker(a, [(13, 17 + b), (10, 20 + b), (5, 20 + b)])
        # 지느러미로 수염을 꼰다
        paddle(a, (17, 27 + b), (7, 23 + b))
    elif f == 2:
        loach_tail(a, (41, 21), 70)
        loach_body(a, [(17, 24), (22, 34), (30, 40), (38, 38), (40, 30), (41, 22)], [5.4, 6, 5, 4, 3, 2], -1)
        whisker(a, [(21, 26), (27, 27), (30, 23)], True)
        paddle(a, (25, 32), (33, 28), True)
        towel(a, 18, 30, 1)
        face(a, 16, 20, LOACH_HEAD, LOACH_C)
        mud_stain(a, 22, 16)
        mud_stain(a, 38, 38)
        whisker(a, [(10, 24), (5, 25), (2, 21), (4, 18)])
        whisker(a, [(12, 26), (8, 30), (4, 31)])
        paddle(a, (19, 35), (9, 38))
    elif f == 3:
        # 몸을 뒤로 젖히며 꼬리를 앞으로 걷어 올린다
        loach_body(a, [(34, 16), (37, 26), (32, 36), (22, 40), (13, 35), (9, 27)], [5.4, 6, 6, 4.8, 3.4, 2], -1)
        loach_tail(a, (9, 27), 104, 12)
        whisker(a, [(38, 18), (43, 19), (46, 15)], True)
        towel(a, 34, 22, 1)
        face(a, 33, 12, LOACH_GRIN, LOACH_C)
        mud_stain(a, 39, 8)
        mud_stain(a, 35, 36)
        whisker(a, [(28, 16), (23, 15), (21, 11)])
        whisker(a, [(29, 18), (25, 21), (21, 20)])
        paddle(a, (33, 27), (23, 27))
    else:
        loach_tail(a, (17, 38), 150)
        loach_body(a, [(30, 17), (26, 25), (31, 32), (30, 40), (22, 42), (17, 38)], [5.4, 5.6, 5.4, 4.6, 3.2, 2], 1)
        whisker(a, [(34, 19), (40, 16), (45, 18)], True)
        paddle(a, (32, 27), (42, 24), True)
        towel(a, 28, 22, 3)
        face(a, 30, 13, LOACH_HURT, LOACH_C)
        mud_stain(a, 36, 9)
        mud_stain(a, 22, 40)
        whisker(a, [(25, 17), (19, 15), (14, 18)])
        whisker(a, [(26, 19), (21, 21), (16, 24)])
        paddle(a, (25, 27), (15, 29))
    a = finish(a, FOOT)
    if f == 3:
        for x, y, r in ((4, 11, 2.6), (12, 6, 1.8), (3, 21, 1.6), (17, 13, 1.4)):
            c = Big(FW, FH)
            mud_blob(c, x, y, r)
            a.cv.paste(c.outline().cv, 0, 0)
    elif f == 4:
        for x, y, r in ((8, 10, 1.6), (6, 26, 1.5), (43, 34, 1.6)):
            c = Big(FW, FH)
            mud_blob(c, x, y, r)
            a.cv.paste(c.outline().cv, 0, 0)
    return a


# ---------------------------------------------------------------- 까치
JET = [NIGHT[0], NIGHT[1], NIGHT[1], NIGHT[2]]
SHEEN = [NIGHT[0], BLUE[1], BLUE[2], BLUE[3]]
SNOW = [STEEL[3], STEEL[4], WHITE]
SACK = [P["purple"][1], P["purple"][2], P["purple"][3], P["purple"][4]]
MAG_LEG = [STEEL[0], STEEL[1], STEEL[2]]
MAGPIE = [
    "......nnnnnn....",
    "....nnbbbnnnn...",
    "...nbbbnnnnnnn..",
    "..nkkkkkknnnnn..",
    "..nnkkkkkkknnn..",
    "..nkwwwwkkknnnn.",
    "..nkwkkwwwknnnn.",
    "..nnkkkwwknnnn..",
    "...nnnkkknnnnn..",
    "...nnnnnnnnnn...",
    "....nnnnnnnn....",
]
MAGPIE_GRAB = [
    "......nnnnnn....",
    "....nnbbbnnnn...",
    "...nbbbnnnnnnn..",
    "..nkkknnnnnnnn..",
    "..nnkkkkkkknnn..",
    "..nnkwwwkkknnnn.",
    "..nkwwkkwwknnnn.",
    "..nkwwkkwwknnn..",
    "...nkkwwkknnnn..",
    "...nnnkknnnnn...",
    "....nnnnnnnn....",
]
MAGPIE_HURT = [
    "...n..nn.nn.....",
    "....nnbbbnnnn...",
    "...nbbbnnnnnnn..",
    "..nnnnnnnnnnnn..",
    "..wwnnnnwwnnnn..",
    "..nwwnnwwnnnnnn.",
    "..nnwwwwnnnnnnn.",
    "..nwwnnwwnnnnn..",
    "..wwnnnnwwnnnn..",
    "...nnnnnnnnnn...",
    "....nnnnnnnn....",
]
MAGPIE_C = {"n": NIGHT[1], "b": NIGHT[3], "k": INK, "w": WHITE}


def mag_beak(a: Big, x: float, y: float, gape: float = 0, tilt: float = 0) -> None:
    """굵고 날카로운 부리. (x, y)는 뿌리"""
    a.limb([(x, y + 1.6), polar((x, y + 1.6), 180 + gape + tilt, 8)], [2, 0.6], STEEL[:3], sep=INK, full=True)
    if gape:
        a.poly([(x, y - 1), polar((x, y), 180 - gape * 0.3 + tilt, 6), polar((x, y + 1), 180 + gape + tilt, 6), (x, y + 2)], RED[1])
    a.limb([(x, y - 0.6), polar((x, y - 0.6), 180 - gape * 0.4 + tilt, 5), polar((x, y), 180 - gape * 0.4 + tilt + 3, 10)], [2.6, 1.8, 0.6], STEEL[1:4], sep=INK, full=True)


def mag_leg(a: Big, hip: Pt, foot: Pt, far: bool = False) -> None:
    c = MAG_LEG[:2] if far else MAG_LEG
    x, y = foot
    knee = (mix(hip, foot, 0.4)[0] + 1.6, mix(hip, foot, 0.4)[1])
    a.limb([hip, knee], [3, 1.8], JET, sep=INK, full=True)
    a.limb([knee, foot], [1.1, 1], c, sep=INK, full=True)
    a.limb([(x - 4, y), (x + 2.4, y)], [0.8, 0.8], c[-1:], sep=INK, full=True)


def mag_tail(a: Big, root: Pt, *tips: Pt) -> None:
    """길고 층진 꽁지"""
    for i, t in enumerate(tips):
        a.limb([root, mix(root, t, 0.6), t], [2.2, 2.2, 0.9], SHEEN if i == len(tips) - 1 else JET, sep=INK, full=True)


def loot(a: Big, x: float, y: float, r: float = 7) -> None:
    """등에 진 보따리. 매듭 틈으로 훔친 것이 반짝인다"""
    for s in (-1, 1):
        a.limb([(x, y - r + 1), (x + s * 3, y - r - 3), (x + s * 5.4, y - r - 2.4)], [1.4, 1.8, 0.8], SACK, sep=INK, full=True)
    m = a.puff(a.shape([(x, y - r), (x + r * 0.8, y - r * 0.5), (x + r, y + r * 0.3), (x + r * 0.5, y + r), (x - r * 0.5, y + r), (x - r, y + r * 0.3), (x - r * 0.8, y - r * 0.5)]),
               SACK, r * 0.8, sep=INK, full=True)
    a.line([(x, y - r + 1), (x - 1, y - 1)], SACK[0], m)
    a.line([(x + 1, y - r + 1), (x + 4, y - 1)], SACK[0], m)
    a.ell(x, y - r + 0.6, 1.8, 1.5, SACK[1:], sep=INK, full=True)
    a.stamp(x - 3, y + 2, [(0, 0), (1, 0), (0, 1), (1, 1)], BRASS[3])


def coins(a: Big, pts: Sequence[Pt]) -> None:
    """목에 건 엽전"""
    for x, y in pts:
        a.ell(x, y, 2.3, 2.3, BRASS[1:], sep=INK, full=True)
        a.px([(x, y)], INK)


def mag_wing(a: Big, root: Pt, tips: Sequence[Pt], far: bool = False) -> None:
    """편 날개. 푸른 칼깃 가운데가 희다"""
    for i, t in reversed(list(enumerate(tips))):
        a.limb([root, mix(root, t, 0.6), t], [2, 2.4, 1], JET[1:] if far else SHEEN, sep=INK, full=True)
        if i < 3:
            a.limb([mix(root, t, 0.55), mix(root, t, 0.82)], [1, 0.9], [STEEL[3]] if far else [WHITE])
    for t in reversed(tips):
        a.limb([root, mix(root, t, 0.35)], [2.6, 2], JET, sep=NIGHT[0])


def mag_body(a: Big, chest: Pt, hip: Pt) -> None:
    """검은 가슴과 흰 배"""
    m = a.limb([chest, hip], [6.4, 7.4], SNOW, sep=INK, full=True)
    (x0, y0), (x1, y1) = chest, hip
    ln = math.hypot(x1 - x0, y1 - y0)
    d = ((a.xx - x0) * (x1 - x0) + (a.yy - y0) * (y1 - y0)) / ln
    top = m & (d < ln * 0.28 + ((a.xx + a.yy) % 3 == 0) * 1.4)
    lit = (a.xx - x0) * 0.6 + (a.yy - y0) < -1
    a._put(top, lit.astype(int), [NIGHT[1], NIGHT[2]])


def mag_shut(a: Big, x: float, y: float, dx: float = 13, dy: float = 12) -> None:
    """접은 날개. 어깨의 흰 깃 뒤로 푸른 윤이 돈다"""
    m = a.limb([(x, y), (x + dx * 0.45, y + dy * 0.5), (x + dx, y + dy)], [3.6, 4, 0.9], SHEEN, sep=INK, full=True)
    a.limb([(x - 1, y), (x + 3, y + 5)], [2, 1.4], SNOW, clip=m)
    a.line([(x + 4, y + 3), (x + dx - 1, y + dy - 1)], NIGHT[0], m)


def magpie(f: int) -> Big:
    a = Big(FW, FH)
    if f in (0, 1):
        b = f
        mag_tail(a, (29, 33 + b), (41, 43), (44, 41 + b), (45, 38 + b))
        mag_leg(a, (27, 36), (28, 44), True)
        mag_leg(a, (22, 37), (21, 44))
        loot(a, 34, 19 + b, 7.4)
        mag_body(a, (20, 23 + b), (24, 32 + b * 0.6))
        # 보자기 끈은 가슴을 가로질러 목 앞에서 맨다
        mag_shut(a, 27, 25 + b, 12, 12)
        a.limb([(29, 17 + b), (25, 21 + b)], [1.4, 1.5], SACK[1:], sep=INK, full=True)
        coins(a, [(14.6, 23 + b), (24.4, 22 + b), (19, 26 + b)])
        mag_beak(a, 11, 13 + b)
        face(a, 18, 12 + b, MAGPIE, MAGPIE_C)
    elif f == 2:
        # 몸을 낮추고 살금살금 다가간다
        mag_tail(a, (33, 34), (44, 27), (46, 30), (46, 34))
        mag_leg(a, (30, 37), (33, 44), True)
        mag_leg(a, (24, 38), (19, 44))
        loot(a, 34, 22, 7.4)
        mag_body(a, (19, 30), (28, 34))
        mag_shut(a, 27, 30, 14, 5)
        a.limb([(29, 24), (24, 28), (19, 32)], [1.4, 1.5, 1.4], SACK[1:], sep=INK, full=True)
        coins(a, [(13, 30), (22.6, 30), (17.4, 33)])
        mag_beak(a, 9, 22)
        face(a, 16, 20, MAGPIE, MAGPIE_C)
    elif f == 3:
        mag_wing(a, (25, 20), [(20, 4), (24, 3), (28, 4)], True)
        mag_tail(a, (36, 29), (45, 38), (46, 34), (46, 31))
        mag_leg(a, (34, 33), (42, 40), True)
        mag_leg(a, (29, 34), (32, 44))
        mag_body(a, (22, 25), (31, 28))
        loot(a, 38, 19, 6.4)
        mag_wing(a, (30, 23), [(29, 4), (34, 4), (39, 6), (43, 10)])
        a.limb([(31, 21), (26, 26), (21, 30)], [1.4, 1.5, 1.4], SACK[1:], sep=INK, full=True)
        coins(a, [(17, 29), (24, 30), (19.6, 33)])
        mag_beak(a, 11, 23, 24)
        face(a, 17, 21, MAGPIE_GRAB, MAGPIE_C)
        coins(a, [(4, 25.4)])
    else:
        mag_tail(a, (33, 34), (43, 42), (45, 39), (45, 35))
        mag_leg(a, (31, 36), (33, 44), True)
        mag_leg(a, (25, 37), (19, 42))
        loot(a, 38, 32, 6)
        mag_body(a, (25, 24), (28, 32))
        mag_wing(a, (24, 25), [(12, 17), (10, 22), (11, 27)], True)
        mag_wing(a, (32, 25), [(41, 12), (45, 16), (46, 21), (45, 26)])
        coins(a, [(22, 25), (29, 23.6)])
        mag_beak(a, 18, 14, 30, -14)
        face(a, 25, 12, MAGPIE_HURT, MAGPIE_C)
    a = finish(a, FOOT)
    if f == 4:
        for x, y in ((6, 9), (12, 5), (4, 33), (13, 36)):
            c = Big(FW, FH)
            coins(c, [(x, y)])
            a.cv.paste(c.outline().cv, 0, 0)
    return a


# ================================================================ 황새 어른
SW, SH, SFOOT = 128, 128, 125
ROBE = [IV[1], IV[2], IV[3], WHITE]
ROBE_FAR = [IV[0], IV[1], IV[2], IV[3]]
QUILL = [NIGHT[0], NIGHT[1], NIGHT[2], NIGHT[3]]
TRIM = [NIGHT[0], NIGHT[1], NIGHT[2]]
BILL = [STEEL[0], STEEL[1], STEEL[2], STEEL[3]]
SHANK = [RED[0], RED[1], RED[2], RED[3]]
STEM = [LACQ[1], LACQ[3], LACQ[4]]
HATC = [INK, HAIR[0], HAIR[1], HAIR[2]]

STORK_EYES = {
    "calm": ["..rrrrrrr...", ".rrRRRRRrrr.", "rKKKKKKKKKr.", "rKwwKKKwwwKr", "RrKwKKKwwKr.", ".RrKKKKKKr..", "..RRrrrRR..."],
    "stern": ["KKrrr.......", "rKKKKKrrrr..", "rKwKKKKKKrr.", "rKwKKKwwwKKr", "RrKwKKwwKrr.", ".RrKKKKKrr..", "..RRrrrRR..."],
    "dive": ["..rrrrrr..", ".rRRRRKKr.", "rKKKKKKKKr", "rKwwKKKwwr", "rwwKKKKwwr", "rwwKKKwwwr", ".rwwwwwwr.", "..rrrrrr.."],
    "down": ["..rrrrrrr...", ".rrRRRRRrrr.", "rKKKKKKKKKr.", "rKwwwwwwwwKr", "rKKKwwwwwKr.", "RrKKKwwKKr..", ".RRKKKKrR..."],
    "ouch": [".rrrrrrrrr..", "rrKKwwwwwrr.", "rwwKKKwwwwr.", "rwwwwKKKwwr.", "rwwwwKKKwwr.", "rwwKKKwwwwr.", "rRKKwwwwwRr.", ".RRRrrrrRR.."],
    "dizzy": ["..rrrrrr..", ".rwwwwwwr.", "rwKKKKKwwr", "rwKwwwKKwr", "rwKwKwwKwr", "rwKwKKKKwr", ".rwKwwwwr.", "..rrKKrr.."],
}
STORK_C = {"W": WHITE, "w": IV[3], "r": RED[2], "R": RED[1], "K": INK}


Fan = tuple[float, float, int, float, float]  # 첫 각도, 끝 각도, 깃 수, 첫 길이, 끝 길이


def fan_wing(a: Big, root: Pt, elbow: Pt, wrist: Pt, prim: Fan, sec: Fan, far: bool = False, w: float = 3.5) -> None:
    """편 날개. 손목에서 나는 칼깃(prim)과 팔을 따라 나는 깃(sec)은 검고, 그 위를 흰 덮깃이 두 겹으로 덮는다"""
    white = ROBE_FAR if far else ROBE
    black = QUILL[:3] if far else QUILL

    def spread(f: Fan) -> list[tuple[float, float]]:
        d0, d1, n, l0, l1 = f
        return [(d0 + (d1 - d0) * i / max(1, n - 1), l0 + (l1 - l0) * i / max(1, n - 1)) for i in range(n)]

    row = [(wrist, d, ln) for d, ln in spread(prim)]
    n = sec[2]
    for i, (d, ln) in enumerate(spread(sec)):
        k = (i + 0.7) / (n + 0.6)
        row.append((mix(wrist, elbow, k * 2) if k < 0.5 else mix(elbow, root, k * 2 - 1), d, ln))
    for p, d, ln in reversed(row):
        m = a.limb([p, polar(p, d, ln * 0.55), polar(p, d, ln)], [w * 0.8, w, w * 0.45], black, sep=INK, full=True)
        a.line([polar(p, d, ln * 0.6), polar(p, d, ln - 1)], NIGHT[2] if far else NIGHT[3], m)
    for p, d, ln in reversed(row):
        a.limb([p, polar(p, d, ln * 0.36), polar(p, d, ln * 0.6)], [w, w, w * 0.5], white, sep=IV[0], full=True)
    for p, d, ln in reversed(row):
        a.limb([p, polar(p, d, ln * 0.2), polar(p, d, ln * 0.33)], [w, w, w * 0.6], white, sep=IV[1], bias=0.06)
    a.limb([root, elbow, wrist], [w * 1.7, w * 1.35, w * 1.1], white, bias=0.1)


def locks(a: Big, items: Sequence[tuple[Pt, Pt, Pt, float]], ramp: Ramp, edge: str = INK) -> None:
    """한 덩어리로 모여 끝만 갈라지는 털"""
    t = Big(a.w, a.h).pose(math.degrees(a.ang), a.piv, a.off)
    m = np.zeros((a.h, a.w), bool)
    for p, q, e, w in items:
        m |= t.limb([p, q, e], [w, w * 0.8, 0.5], ramp)
    a._sep(m, edge, True)
    a.tufts(items, ramp, sep=IV[1])


def stork_leg(a: Big, hip: Pt, joint: Pt, foot: Pt, far: bool = False, toes: str = "flat") -> None:
    """길고 붉은 다리. 새의 발목은 뒤로 꺾인다. toes는 땅을 디딘 발(flat), 늘어진 발(hang), 하늘로 편 발(up)"""
    c = SHANK[:3] if far else SHANK
    x, y = foot
    spread = {
        "flat": [((x + 6, y), 1.4), ((x - 5, y + 0.4), 1.6), ((x - 12, y + 0.4), 1.6)],
        "hang": [((x + 5, y + 6), 1.3), ((x, y + 9), 1.5), ((x - 5, y + 7), 1.5)],
        "up": [((x + 7, y - 5), 1.4), ((x, y - 8), 1.5), ((x - 7, y - 5), 1.5)],
    }[toes]
    for t, w in spread:
        a.limb([foot, t], [1.6, w * 0.8], c, sep=INK, full=True)
    a.limb([hip, joint], [2.2, 1.9], c, sep=INK, full=True)
    a.limb([joint, foot], [1.9, 1.7], c, sep=INK, full=True)
    a.ell(*joint, 2.8, 2.6, c, sep=INK, full=True)
    # 넓적다리의 흰 깃
    k = mix(hip, joint, 0.42)
    a.limb([hip, k], [5.4, 2.8], ROBE_FAR if far else ROBE, sep=INK, full=True)


def pipe(a: Big, x: float, y: float, deg: float, fore: float, back: float) -> Pt:
    """긴 담뱃대. (x, y)는 쥔 곳, deg는 대통 쪽. 대통 자리를 돌려준다"""
    b, t = polar((x, y), deg, fore), polar((x, y), deg + 180, back)
    a.limb([t, b], [1.3, 1.3], STEM, sep=INK, full=True)
    a.limb([t, polar(t, deg, 5)], [1.2, 1.4], BRASS[1:], sep=INK, full=True)
    a.limb([polar(b, deg + 180, 4), b], [1.6, 1.9], BRASS[1:], sep=INK, full=True)
    up = deg - 90 if math.cos(math.radians(deg)) < 0 else deg + 90
    top = polar(b, up, 4.4)
    a.limb([b, top], [2, 2.6], BRASS, sep=INK, full=True)
    a.px([top, (top[0] - 1, top[1])], P["fire"][2])
    return top


def smoke(a: Big, x: float, y: float, k: int = 0) -> None:
    """대통에서 오르는 연기"""
    for i, (dx, dy, r) in enumerate(((0, -5, 1.5), (-2.4 + k, -11, 2.2), (0.6 - k, -18, 3))):
        a.ell(x + dx, y + dy, r, r * 0.85, [IV[1], IV[2], IV[3]], sep=INK, full=True)


def claws(a: Big, x: float, y: float, fingers: Sequence[tuple[float, float]]) -> None:
    """손가락처럼 쓰는 검은 날개 끝깃"""
    for d, ln in fingers:
        a.limb([(x, y), polar((x, y), d + 6, ln * 0.6), polar((x, y), d, ln)], [1.7, 1.9, 0.8], [NIGHT[1], NIGHT[2], NIGHT[3], NIGHT[4]], sep=INK, full=True)


def gown(a: Big, org: Pt, rot: float, sway: float = 0, tail: float = 0) -> None:
    """두루마기 같은 몸깃. 목 뿌리가 원점이고 아래로 42px. 검은 깃과 단을 둘렀다"""
    a.pose(rot, (0, 0), org)
    # 짧은 꽁지
    for i, d in enumerate((-62, -48, -34)):
        a.limb([(12, 32), polar((12, 32), d + tail, 12), polar((12, 32), d + tail, 21 - i)], [3, 3.4, 1.4], ROBE_FAR, sep=INK, full=True)
    s = sway
    m = a.puff(a.shape([
        (-6, -2), (4, -5), (13, 2), (19, 14), (21, 28), (22 + s, 41), (16 + s, 40), (11 + s, 43), (5 + s, 41), (-1 + s, 44), (-7 + s, 41), (-13 + s, 43), (-18 + s, 40),
        (-18, 28), (-16, 14), (-12, 4),
    ]), ROBE, 11, sep=INK, full=True, bias=0.05)
    for p in ([(-6, 24), (-9 + s * 0.5, 33), (-10 + s, 43)], [(1, 26), (0 + s * 0.5, 34), (2 + s, 43)], [(8, 24), (10 + s * 0.5, 33), (13 + s, 42)]):
        a.fold(p, m, ROBE, 1.2)
    # 가슴의 깃털 결
    for x, y in ((-12, 14), (-9, 19), (-13, 22), (-3, 27), (-14, 29)):
        a.line([(x, y), (x + 1, y + 2), (x + 3, y + 1)], ROBE[1], m)
    # 밑단
    hem = m & ~np.roll(m, -3, 0)
    a._put(hem, np.zeros(hem.shape, int), [NIGHT[1]])
    lit = hem & ~(m & ~np.roll(m, -2, 0))
    a._put(lit, np.zeros(hem.shape, int), [NIGHT[2]])
    # 검은 깃과 옥빛 술띠
    a.limb([(9, -2), (2, 9), (-10, 21)], [2.2, 2.2, 2], TRIM, sep=INK, clip=m)
    a.line([(6, -2), (0, 7), (-11, 18)], IV[3], m)
    a.limb([(-17, 22), (-4, 25), (20, 21)], [1.5, 1.7, 1.5], TEAL[:3], sep=INK, full=True, clip=m)
    a.pose()


def tassel(a: Big, org: Pt, rot: float, sway: float = 0) -> None:
    """허리띠 앞에 늘어진 술"""
    a.pose(rot, (0, 0), org)
    x, y = a.at(-8, 24)
    a.pose()
    for dx, ln in ((0, 13), (4, 10)):
        t = (x + dx + sway, y + ln)
        a.limb([(x + dx * 0.4, y), t], [0.9, 0.9], TEAL[1:3], sep=INK, full=True)
        a.limb([t, (t[0] + sway * 0.4, t[1] + 5)], [1.5, 2], TEAL[1:], sep=INK, full=True)
    a.ell(x, y, 2.6, 2.3, TEAL, sep=INK, full=True)


def neck(a: Big, pts: Sequence[Pt], rr: Sequence[float], beard: Sequence[tuple[Pt, Pt, Pt, float]] = ()) -> None:
    """긴 목과, 앞섶에 수염처럼 늘어진 깃"""
    a.limb(pts, rr, ROBE, sep=INK, full=True, bias=0.05)
    if beard:
        locks(a, beard, ROBE, IV[0])


def hat(a: Big, x: float, y: float, rot: float) -> None:
    """정자관. 말총으로 짠 두 층이 저마다 山 모양으로 굽고 귀가 옆으로 뻗는다. (x, y)는 밑단 가운데"""
    a.pose(rot, (0, 0), (x, y))
    inner = a.puff(a.shape([(-8, -4), (-8.4, -11), (-12, -15), (-7, -14.6), (-3, -15.4), (0, -18), (3, -15.4), (7, -14.6), (12, -15), (8.4, -11), (8, -4)], False), HATC, 6, sep=INK, full=True)
    a.line([(-11, -14.6), (-7, -13.6), (-3, -14.4), (0, -17), (3, -14.4), (7, -13.6), (11, -14.6)], HAIR[2], inner)
    outer = a.puff(a.shape([(-10.4, 1), (-11, -4), (-13, -7), (-18, -10), (-11, -9.4), (-4, -8.6), (0, -12), (4, -8.6), (11, -9.4), (18, -10), (13, -7), (11, -4), (10.4, 1), (0, 2.6)], False), HATC, 6, sep=INK, full=True)
    a._put(outer & ((a.xx + a.yy) % 4 == 0) & (a.yy % 2 == 0), np.zeros(outer.shape, int), [INK])
    a.line([(-17, -9.4), (-11, -8.4), (-4, -7.6), (0, -11), (4, -7.6), (11, -8.4), (17, -9.4)], HAIR[2], outer)
    a.line([(0, -10), (0, -2)], INK, outer)
    a.limb([(-10.4, 0.4), (0, 1.8), (10.4, 0.4)], [1.3, 1.3, 1.3], HAIR[:3], sep=INK, full=True)
    a.pose()


def stork_head(a: Big, x: float, y: float, nod: float = 0, gape: float = 0, eye: str = "calm", cap: tuple[float, float, float] | None = (0, 0, 0), chin: bool = True) -> None:
    """옆얼굴. nod가 음수면 부리가 숙여진다. cap은 관이 밀린 자리와 기운 각도"""
    a.pose(nod, (0, 0), (x, y))
    if chin:
        locks(a, [((-1, 6), (-1, 12), (-5, 18), 2.6), ((3, 6), (3, 13), (0, 21), 2.6)], ROBE)
    a.ell(1, -0.4, 10.4, 9.6, ROBE, sep=INK, full=True, bias=0.08)
    # 부리: 아래턱, 입속, 위턱 차례
    a.pose(nod - gape, (0, 0), (x, y))
    a.puff(a.shape([(-5, 2), (-20, 3.4), (-35, 4.6), (-20, 6.8), (-6, 7)]), BILL[:3], 3, sep=INK, full=True)
    a.pose(nod, (0, 0), (x, y))
    if gape:
        # 입속은 부리 뿌리 쪽에만 보인다. 끝까지 칠하면 부리가 상자처럼 막힌다
        top, base = a.at(-19, 2), a.at(-6, 0)
        a.pose(nod - gape, (0, 0), (x, y))
        low, root = a.at(-19, 5), a.at(-7, 6)
        a.pose()
        mid = mix(mix(top, low, 0.5), mix(base, root, 0.5), 0.5)
        a.poly([top, mid, low, root, base], RED[0], sep=INK, full=True)
        a.limb([mix(base, root, 0.7), mix(mid, low, 0.6)], [1.5, 1], [RED[2], RED[3]])
        a.pose(nod, (0, 0), (x, y))
    up = a.puff(a.shape([(-5, -4.6), (-14, -3.4), (-26, -0.4), (-37, 3.6), (-26, 3.8), (-14, 3.4), (-5, 3.4)]), BILL, 4, sep=INK, full=True)
    a.line([(-8, -3), (-16, -2), (-26, 1)], STEEL[4], up)
    a.line([(-12, 0), (-15, 0.6)], INK)
    a.pose()
    a.pose(nod, (0, 0), (x, y))
    ex, ey = a.at(-0.6, 0.8)
    a.pose()
    face(a, ex, ey, STORK_EYES[eye], STORK_C)
    # 관자놀이로 뻗친 흰 눈썹
    if eye not in ("dizzy", "dive"):
        a.pose(nod, (0, 0), (x, y))
        lift = {"stern": 1.6, "ouch": -1.4}.get(eye, 0)
        locks(a, [((-6, -4.4 + lift), (1, -5.8), (13.6, -3.6 - lift), 1.8), ((3, -5), (8, -4.4), (14.4, 1 - lift), 1.7)], [IV[2], IV[3], WHITE])
    if cap:
        a.pose(nod, (0, 0), (x, y))
        cx, cy = a.at(1.6 + cap[0], -9.4 + cap[1])
        a.pose()
        hat(a, cx, cy, nod * 0.6 + cap[2])


def folded(a: Big, sx: float, sy: float, lift: float = 0) -> None:
    """뒷짐 지듯 등 뒤로 접은 날개. 흰 덮깃 밑으로 검은 칼깃이 층져 나온다"""
    for (x0, y0), (x1, y1), r in (
        ((-3, 18), (0, 36), 3.4), ((1, 21), (5, 41), 3.6), ((6, 23), (11, 46), 3.6), ((10, 24), (17, 50), 3.6), ((13, 22), (23, 51), 3.4), ((15, 18), (27, 47), 3),
    ):
        p, t = (sx + x0, sy + y0 - lift), (sx + x1, sy + y1 - lift)
        m = a.limb([p, mix(p, t, 0.6), t], [r, r, 1.1], QUILL, sep=INK, full=True)
        a.line([mix(p, t, 0.55), t], NIGHT[3], m)
    a.limb([(sx, sy), (sx + 5, sy + 11), (sx + 10, sy + 20 - lift)], [8, 9, 7.4], ROBE, sep=INK, full=True)
    # 덮깃 세 줄
    for row, n, w in ((21, 5, 3.2), (14, 5, 3), (7, 4, 2.8)):
        for i in reversed(range(n)):
            x, y = sx - 7 + row * 0.42 + i * 4.2, sy + row + (i - 1) * 1.0 - lift * (row > 10)
            a.limb([(x, y - 3), (x + 1.4, y + 2), (x + 2.6, y + 6)], [w, w, 0.8], ROBE, sep=IV[1], full=False, bias=0.1 - i * 0.06)


def splash(a: Big, spots: Sequence[tuple[float, float, float]]) -> None:
    """튀어 오르는 논흙"""
    for x, y, r in spots:
        a.ell(x, y, r, r, MUD[1:], sep=INK, full=True)


def puddle(a: Big, x: float, w: float, h: float) -> None:
    a.ell(x, SFOOT, w, h, MUD, sep=INK, full=True)
    a.line([(x - w * 0.6, SFOOT - h * 0.62), (x - w * 0.1, SFOOT - h * 0.86)], DIRT[3])


def gust(a: Cv, x: int, y: int, ln: int, r: int) -> None:
    """왼쪽으로 부는 바람 한 줄기. 끝이 말린다"""
    pts = [(x + ln, y), (x + ln * 0.5, y - 1.5), (x, y)] + [(x - math.sin(t) * r, y + r - math.cos(t) * r) for t in np.linspace(0.4, 4.4, 8)]
    b = Big(a.w, a.h)
    b.limb(pts, [0.6] + [1.1] * (len(pts) - 2) + [0.6], [STEEL[3], WHITE])
    a.paste(b.outline().cv, 0, 0)


def stork(name: str) -> Big:
    a = Big(SW, SH)
    foot = SFOOT
    if name in ("idle", "breathe"):
        b = 1 if name == "breathe" else 0
        stork_leg(a, (58, 91), (62, 107), (54, 123), True)
        stork_leg(a, (70, 92), (76, 107), (70, 123))
        org = (62, 53 + b)
        gown(a, org, 0)
        # 앞날개로 담뱃대를 쥔다
        a.limb([(54, 59 + b), (47, 69 + b), (39, 73 + b)], [5.4, 5.6, 4.4], ROBE_FAR, sep=INK, full=True)
        bx, by = pipe(a, 34, 73 + b, 160, 22, 17)
        claws(a, 37, 73 + b, [(150, 8), (178, 9), (205, 8)])
        neck(a, [(63, 56 + b), (67, 46 + b), (60, 38 + b), (57, 31 + b)], [8, 6.4, 5.4, 6],
             [((57, 47 + b), (54, 54 + b), (49, 62 + b), 3), ((61, 48 + b), (58, 56 + b), (54, 66 + b), 3), ((65, 49 + b), (63, 57 + b), (60, 66 + b), 3)])
        folded(a, 74, 60 + b, b)
        tassel(a, org, 0, b)
        stork_head(a, 55, 30 + b)
        smoke(a, bx, by, b)
    elif name == "ready":
        fan_wing(a, (60, 66), (48, 54), (40, 40), (98, 156, 5, 30, 29), (172, 214, 4, 25, 20), True)
        stork_leg(a, (58, 98), (72, 104), (56, 123), True)
        stork_leg(a, (74, 99), (92, 105), (78, 123))
        org = (62, 64)
        gown(a, org, -10, 3, 14)
        neck(a, [(62, 68), (68, 58), (61, 52), (56, 48)], [8, 6.6, 5.6, 6],
             [((56, 60), (52, 66), (48, 74), 3), ((62, 61), (59, 68), (55, 77), 3)])
        tassel(a, org, -10, 2)
        fan_wing(a, (74, 70), (88, 58), (95, 42), (98, 30, 6, 34, 30), (16, -40, 6, 30, 26))
        stork_head(a, 53, 46, -4, 0, "stern")
    elif name == "strike":
        fan_wing(a, (56, 60), (60, 44), (56, 30), (134, 84, 4, 24, 26), (74, 40, 2, 26, 24), True)
        stork_leg(a, (92, 88), (112, 98), (108, 123), True)
        stork_leg(a, (80, 92), (84, 108), (66, 123))
        org = (52, 66)
        gown(a, org, -52, 4, 10)
        neck(a, [(54, 68), (43, 66), (36, 74), (34, 84)], [8, 6.6, 5.6, 6],
             [((47, 72), (46, 79), (45, 88), 3), ((53, 74), (53, 80), (53, 88), 3)])
        fan_wing(a, (68, 66), (78, 50), (88, 36), (88, 22, 6, 32, 30), (8, -44, 6, 30, 26))
        stork_head(a, 33, 86, -60, 0, "dive")
        puddle(a, 14, 12, 5)
        splash(a, [(4, 112, 2), (2.6, 104, 1.5), (10, 103, 1.7), (28, 112, 2.2), (31, 119, 1.6)])
    elif name == "cast":
        fan_wing(a, (76, 60), (92, 50), (99, 36), (102, 28, 6, 30, 26), (14, -40, 5, 27, 24), True)
        stork_leg(a, (62, 90), (60, 107), (48, 123), True)
        stork_leg(a, (75, 91), (84, 106), (82, 123))
        org = (66, 52)
        gown(a, org, 5, -5)
        neck(a, [(67, 55), (72, 44), (66, 35), (63, 28)], [8, 6.4, 5.4, 6],
             [((62, 47), (58, 52), (52, 57), 3), ((68, 48), (65, 54), (60, 61), 3)])
        stork_head(a, 61, 29, 6, 14, "stern")
        fan_wing(a, (76, 62), (64, 74), (50, 72), (164, 228, 6, 34, 34), (240, 286, 5, 30, 24))
    elif name == "hurt":
        fan_wing(a, (62, 62), (50, 60), (40, 66), (146, 206, 5, 24, 26), (222, 256, 3, 23, 18), True)
        stork_leg(a, (64, 90), (52, 101), (40, 108), True, "hang")
        stork_leg(a, (78, 92), (88, 107), (83, 123))
        org = (74, 54)
        gown(a, org, 9, -3, 10)
        neck(a, [(74, 57), (81, 47), (77, 38), (72, 32)], [8, 6.4, 5.4, 6],
             [((69, 50), (64, 55), (58, 59), 3), ((74, 51), (71, 58), (66, 65), 3)])
        fan_wing(a, (86, 62), (97, 54), (104, 44), (88, 20, 5, 25, 21), (4, -48, 5, 22, 22))
        tassel(a, org, 9, -5)
        stork_head(a, 70, 32, 14, 24, "ouch", (5, -2, 20))
    elif name == "fly":
        foot = 95
        fan_wing(a, (54, 46), (40, 40), (30, 26), (96, 156, 5, 21, 27), (170, 220, 5, 26, 22), True)
        gown_at = (66, 38)
        stork_leg(a, (62, 76), (74, 82), (56, 84), True, "hang")
        stork_leg(a, (74, 77), (88, 82), (72, 86), False, "hang")
        gown(a, gown_at, -4, 5, 16)
        tassel(a, gown_at, -4, 5)
        fan_wing(a, (78, 46), (92, 40), (99, 26), (94, 18, 6, 22, 26), (4, -58, 6, 28, 24))
        neck(a, [(66, 44), (66, 36), (58, 32), (52, 32)], [8, 6.6, 5.8, 6],
             [((60, 41), (58, 47), (55, 55), 3), ((66, 43), (65, 50), (63, 58), 3)])
        stork_head(a, 50, 34, -26, 0, "down")
    else:
        # 부리가 논바닥에 박혀 거꾸로 섰다
        stork_leg(a, (74, 50), (90, 36), (84, 16), True, "up")
        stork_leg(a, (60, 48), (48, 32), (56, 12), False, "up")
        fan_wing(a, (76, 84), (90, 88), (100, 98), (22, -28, 5, 22, 24), (-42, -76, 3, 22, 18), True)
        org = (58, 88)
        gown(a, org, 170, 3, 0)
        neck(a, [(58, 84), (58, 94), (50, 97), (45, 98)], [8, 6.6, 5.8, 6])
        stork_head(a, 44, 99, -84, 0, "dizzy", None, False)
        fan_wing(a, (50, 78), (38, 72), (27, 76), (150, 206, 5, 22, 24), (218, 250, 3, 23, 18))
        puddle(a, 46, 22, 8)
        splash(a, [(24, 110, 2.2), (16, 117, 1.7), (31, 104, 1.6), (70, 113, 2.2), (77, 118, 1.6), (72, 104, 1.5)])
        hat(a, 100, 123, 0)
    plug(a, 24)
    a = finish(a, foot)
    if name == "hurt":
        c = Big(SW, SH)
        pipe(c, 17, 13, 200, 12, 12)
        a.cv.paste(c.outline().cv, 0, 0)
    if name == "cast":
        for x, y, ln, r in ((10, 44, 30, 5), (10, 100, 26, 5), (6, 62, 14, 3)):
            gust(a.cv, x, y, ln, r)
    if name in ("hurt", "crash", "cast"):
        for x, y, d in {"hurt": ((30, 90, 30), (116, 88, 120)), "crash": ((20, 48, 40), (108, 60, 130)), "cast": ((28, 60, 20), (30, 116, 150))}[name]:
            c = Big(SW, SH)
            c.limb([(x, y), polar((x, y), d, 5), polar((x, y), d, 10)], [1, 2, 0.8], ROBE)
            a.cv.paste(c.outline().cv, 0, 0)
    return a


STORK_COLS = ("idle", "breathe", "ready", "strike", "cast", "hurt", "fly", "crash")


MOBS: dict[str, Callable[[int], Big]] = {"sparrow": sparrow, "leech": leech, "mudfish": mudfish, "magpie": magpie}


# ================================================================ 노리개
def charm() -> Cv:
    """황새 다리 나막신. 굽 대신 황새 다리가 달렸다"""
    a = Big(24, 24)
    for x, far in ((17, True), (9, False)):
        c = SHANK[:3] if far else SHANK
        a.limb([(x, 10), (x + 1.8, 15.6)], [1.1, 1.1], c, sep=INK, full=True)
        a.limb([(x + 1.8, 15.6), (x, 21)], [1.1, 1], c, sep=INK, full=True)
        a.ell(x + 1.8, 15.6, 1.6, 1.6, c, sep=INK, full=True)
        a.line([(x - 4, 22), (x + 2, 22)], c[2])
        a.ell(x, 10.8, 2.8, 2.2, ROBE, sep=INK, full=True)
    wood = [DIRT[1], DIRT[2], DIRT[3], DIRT[4], DIRT[5]]
    # 코가 들린 몸통. 신 안쪽은 뒤축에 가려 위만 보인다
    m = a.puff(a.shape([(1.6, 2), (4, 4.6), (8, 4.2), (13, 3.2), (18, 3), (21.6, 4.6), (22, 7), (20, 9.6), (14, 10.4), (8, 10), (3.6, 8.2), (1.6, 5.4)]), wood, 6, sep=INK, full=True, bias=0.05)
    a.ell(15.6, 5.4, 5.2, 2, [DIRT[0]], clip=m)
    a.ell(15.6, 6, 4.2, 1.2, [INK], clip=m)
    a.line([(10.4, 7), (13, 8), (18, 8), (21, 6.6)], DIRT[5], m)
    a.line([(4, 7), (8, 8.6), (13, 9)], DIRT[2], m)
    a.outline()
    return a.cv


# ================================================================ 저장
def inspect(name: str, cv: Cv, low: tuple[int, int]) -> None:
    """반투명, 잘림, 발바닥 높이를 본다"""
    px = np.array(cv.im)
    assert set(np.unique(px[:, :, 3])) <= {0, 255}, f"{name}: 반투명 픽셀"
    rim = np.concatenate([px[0], px[-1], px[:, 0], px[:, -1]])
    cut = (rim[:, 3] > 0) & (rim != rgba(INK)).any(-1)
    assert not cut.any(), f"{name}: 가장자리 잘림 {int(cut.sum())}px"
    y = int(np.nonzero(px[:, :, 3])[0].max())
    assert low[0] <= y <= low[1], f"{name}: 아래 끝 y={y}, 기대 {low}"


def main() -> None:
    mobs = {n: [draw(f).cv for f in range(MOB_COLS)] for n, draw in MOBS.items()}
    for n, row in mobs.items():
        for f, cv in enumerate(row):
            inspect(f"{n} {f}", cv, (FOOT, FOOT))
    lord = [stork(n).cv for n in STORK_COLS]
    for n, cv in zip(STORK_COLS, lord):
        inspect(f"stork {n}", cv, (SFOOT - 30, SFOOT - 30) if n == "fly" else (SFOOT, SFOOT))
    small, big, icon = sheet(list(mobs.values()), FW, FH), sheet([lord], SW, SH), charm()
    for im in (small, big, icon.im):
        assert not off_palette(im), f"팔레트 밖 색 {off_palette(im)}"
    top = int(np.nonzero(np.array(lord[0].im)[:, :, 3])[0].min())
    save(small, "mobs_ricefield.png", {"fw": FW, "fh": FH, "rows": list(mobs)})
    save(big, "boss_stork.png", {
        "fw": SW, "fh": SH, "ox": 64, "oy": SFOOT + 1, "tall": SFOOT + 1 - top, "rows": [{c: i for i, c in enumerate(STORK_COLS)}],
    })
    if "--preview" in sys.argv:
        gallery(Path(sys.argv[sys.argv.index("--preview") + 1]), small, big, icon.im)


def gallery(to: Path, small: Image.Image, big: Image.Image, icon: Image.Image) -> None:
    """4배 그림과 1배 그림, 검은 윤곽, 노리개를 밝은 바탕과 어두운 바탕에 모은다"""
    light, dark = "#606c3c", "#30281f"
    page = Image.new("RGBA", (SW * 16, 192 * 4 + SH * 8 + 150), rgba(dark))

    def put(im: Image.Image, x: int, y: int, k: int, bg: str) -> None:
        cell = Image.new("RGBA", im.size, rgba(bg))
        cell.alpha_composite(im)
        page.paste(cell.resize((im.width * k, im.height * k), Image.Resampling.NEAREST), (x, y))

    shape = Image.new("RGBA", small.size, (0, 0, 0, 0))
    shape.paste(Image.new("RGBA", small.size, rgba(INK)), (0, 0), small.getchannel("A"))
    put(small, 0, 0, 4, light)
    put(small, 970, 0, 4, dark)
    put(icon, 1936, 0, 4, light)
    put(icon, 1936, 100, 4, dark)
    put(icon, 1936, 200, 1, light)
    for i in range(4):
        put(big.crop((i * SW, 0, (i + 1) * SW, SH)), i * SW * 4, 768, 4, light if i % 2 == 0 else dark)
        put(big.crop(((i + 4) * SW, 0, (i + 5) * SW, SH)), i * SW * 4, 768 + SH * 4, 4, dark if i % 2 == 0 else light)
    y = 768 + SH * 8 + 10
    put(big.crop((0, 0, SW * 5, SH)), 0, y, 1, light)
    put(big.crop((SW * 4, 0, SW * 8, SH)), 650, y, 1, dark)
    for n in range(4):
        put(small.crop((0, n * FH, 240, (n + 1) * FH)), 1170 + n % 2 * 245, y + n // 2 * 50, 1, light if n < 2 else dark)
        put(shape.crop((0, n * FH, 144, (n + 1) * FH)), 1670 + n % 2 * 150, y + n // 2 * 50, 1, light)
    to.mkdir(parents=True, exist_ok=True)
    page.convert("RGB").save(to / "all.png")


if __name__ == "__main__":
    main()
