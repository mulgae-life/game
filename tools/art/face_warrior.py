"""전사 삽살개의 대화창 얼굴. 그리는 법은 faces_kit.py, 파일로 저장하는 일은 faces_heroes.py가 맡는다"""
from __future__ import annotations

import math
from typing import Sequence

import numpy as np

from faces_kit import (INK, HAIR, STEEL, LACQ, BRASS, RED, BLUE, IVORY, FOX, FIRE, ROSE, DIRT, WHITE, YY, XX, area, along,
                       grow, Lay, Pts, Rows, NOD, saekdong, scatter, shade, eyes)
from pix import PAL

PAPER = PAL["paper"]
# 그늘·바탕·밝음·윤기
FUR = PAPER
FUR_LIT = [*PAPER[1:4], IVORY[3]]
FUR_TOP = [PAPER[1], PAPER[3], IVORY[3], IVORY[3]]
EAR = DIRT[0:4]
EAR_DIM = [DIRT[0], DIRT[1], DIRT[1], DIRT[2]]

WAR_LG = {"k": INK, "h": HAIR[0], "H": HAIR[1], "g": HAIR[2], "G": HAIR[3], "w": WHITE, "v": IVORY[3], "V": IVORY[2],
          "i": FOX[0], "I": FOX[1], "L": BLUE[4], "a": PAPER[0], "D": DIRT[2],
          "m": RED[0], "M": RED[1], "T": RED[3], "t": RED[2], "p": ROSE[2]}

# 가까운 눈은 x 25, 먼 눈은 x 47에서 찍는다
WAR_EYES: dict[str, tuple[Rows, Rows]] = {
    "normal": ([
        "..kkkkkk..",
        ".kkkkkkkk.",
        "kkkwwkkkkk",
        ".wkwwkkkw.",
        ".wkkkkkkw.",
        "..kkiIik..",
        "...kkkk...",
    ], [
        "..kkkkk..",
        ".kkkkkkk.",
        "kkkwwkkkk",
        ".wkwwkkw.",
        ".wkkkkkw.",
        "..kiIik..",
        "...kkk...",
    ]),
    "smile": ([
        "..........",
        "...kkkkk..",
        ".kkkkkkkk.",
        "kkkwwkkkkk",
        "k.kwwkkk.k",
        "..kkIIk...",
        ".DaaaaaaD.",
    ], [
        ".........",
        "..kkkkk..",
        ".kkkkkkk.",
        "kkkwwkkkk",
        "k.kwwkk.k",
        "..kkIIk..",
        ".DaaaaaD.",
    ]),
    "laugh": ([
        "..........",
        "...kkkk...",
        ".kkkkkkkk.",
        ".kk....kkk",
        "kk......kk",
        "k........k",
    ], [
        ".........",
        "...kkk...",
        ".kkkkkkk.",
        "kkk...kk.",
        "kk.....kk",
        "k.......k",
    ]),
    "surprise": ([
        "..kkkkkk..",
        ".kwwwwwwk.",
        "kwwwwwwwwk",
        "kwwwkkkwwk",
        "kwwwkkkwwk",
        "kwwwkkkwwk",
        "kvwwwwwwvk",
        ".kvwwwwvk.",
        "..kkkkkk..",
    ], [
        "..kkkkk..",
        ".kwwwwwk.",
        "kwwwwwwwk",
        "kwwwkkkwk",
        "kwwwkkkwk",
        "kwwwkkkwk",
        "kvwwwwwvk",
        ".kvwwwvk.",
        "..kkkkk..",
    ]),
    "sad": ([
        "......kk..",
        "...kkkkkk.",
        ".kkkkkkkkk",
        "kkkwwkkkwk",
        "k.kwwkkkw.",
        ".Lkkkkwkw.",
        ".LwkiIik..",
        "..LLwwLL..",
    ], [
        "..kk.....",
        ".kkkkk...",
        "kkkkkkkk.",
        "kwkwwkkkk",
        ".wkwwkk.k",
        ".wkkkwkL.",
        "..kiIkwL.",
        "..LLwLL..",
    ]),
    "angry": ([
        "kk........",
        "kkkkk.....",
        ".kkkkkkkk.",
        ".wwwkwkkkk",
        ".wwwkkkkk.",
        "..wwkIkw..",
        "...kkkkk..",
    ], [
        ".......kk",
        "....kkkkk",
        ".kkkkkkk.",
        "kkkwkwww.",
        ".kkkkwww.",
        "..wkIkw..",
        "..kkkkk..",
    ]),
}
WAR_EYE_Y = {"normal": 35, "smile": 34, "laugh": 35, "surprise": 34, "sad": 35, "angry": 35}

NOSE: Rows = [
    "...kkkkkkk...",
    ".kkHggGHhhkk.",
    "kHHgGwGgHhhhk",
    "khHHgGgHhhhhk",
    "khhhHHhhhhhhk",
    "kkkkhhhhhkkkk",
    ".kkkkhhhkkkk.",
    "..kkkkkkkkk..",
    ".....kkk.....",
]
WAR_MOUTH: dict[str, tuple[int, int, Rows]] = {
    "normal": (32, 50, [
        "k........k........k",
        "kk......kkk......kk",
        ".kkkkkkkk.kkkkkkkk.",
        "...DDDDD...DDDDD...",
    ]),
    "smile": (30, 49, [
        "k..........k..........k",
        "kk........kkk........kk",
        ".kkkkkkkkkkkkkkkkkkkkk.",
        "..kmmmmkTTTTtTTTkmmmk..",
        "...kkmmkTpTTtTTTkmkk...",
        ".....kkkTpTTtTTTkk.....",
        ".......kTpTTtTTTk......",
        ".......kTTTTtTTTk......",
        ".......kTTTTtTTtk......",
        ".......kTTTTTTTtk......",
        "........kTTTTTtk.......",
        ".........kkkkkk........",
    ]),
    "laugh": (29, 48, [
        "k...........k...........k",
        "kkk.......kkkkk.......kkk",
        ".kkkkkkkkkkkkkkkkkkkkkkk.",
        ".kwwkmmmmmmmmmmmmmmmkwwk.",
        "..kwkmmmmmmmmmmmmmmmkwk..",
        "..kkmmmmMMMMMMMMMmmmmkk..",
        "...kmmMTTTTTtTTTTTMmmk...",
        "...kkmTTppTTtTTTTTTmkk...",
        "....kkTTpTTTtTTTTTTkk....",
        ".....kTTpTTTtTTTTTtk.....",
        "......kTTTTTTTTTTtk......",
        ".......kkTTTTTTtkk.......",
        ".........kkkkkkk.........",
    ]),
    "surprise": (36, 49, [
        "...kkkkk...",
        "..kmmmmmk..",
        ".kmmmmmmmk.",
        ".kmmmmmmmk.",
        ".kmmMMMmmk.",
        ".kmMTTTMmk.",
        "..kTTTTTk..",
        "...kkkkk...",
    ]),
    "sad": (33, 50, [
        "........k........",
        "....kkkkkkkkk....",
        "..kkk.......kkk..",
        ".kk....DDD....kk.",
        "kk....D...D....kk",
        "k...............k",
    ]),
    "angry": (31, 48, [
        "...kkkkkkkkkkkkkkk...",
        ".kkkkwwwwwkwwwwwkkkk.",
        "kkkwkwwwwwkwwwwwkwkkk",
        "kwwwkkwwwkkkwwwkkwwwk",
        ".kwwkmkkkmmmkkkmkwwk.",
        ".kkwkmmmMMMMMmmmkwkk.",
        "..kkkkkkkkkkkkkkkkk..",
    ]),
}
# 눈썹 뼈대와 굵기. 안쪽에서 바깥쪽으로
WAR_BROWS: dict[str, tuple[Pts, Pts]] = {
    "normal": ([(35.5, 33), (30, 30.8), (23, 33.6)], [(46.5, 33), (51.5, 30.8), (57, 33.6)]),
    "smile": ([(35.5, 31), (29, 28.8), (22.5, 33)], [(46.5, 31), (52, 28.8), (57.5, 33)]),
    "laugh": ([(35.5, 32.2), (29, 29.6), (22.5, 34)], [(46.5, 32.2), (52, 29.6), (57.5, 34)]),
    "surprise": ([(35, 32), (29.5, 29.8), (22.5, 34)], [(47, 32), (52, 29.8), (57.5, 34)]),
    "sad": ([(36.5, 29.6), (30, 32.4), (22.5, 37)], [(45.5, 29.6), (51.5, 32.4), (57.5, 37)]),
    "angry": ([(38, 37.4), (31, 33.4), (22.5, 29.6)], [(44.5, 37.4), (50.5, 33.4), (57.5, 29.6)]),
}
# 귀 뼈대. 투구 테 밑에서 끝까지
WAR_EARS: dict[str, tuple[Pts, Pts]] = {
    "normal": ([(17, 24), (13.5, 35), (13, 46), (15.5, 55)], [(58, 24), (61.5, 35), (62, 45), (60, 53)]),
    "smile": ([(17, 24), (12.5, 34), (10.5, 45), (12, 54)], [(58, 24), (62, 34), (64, 44), (63, 52)]),
    "laugh": ([(18, 25), (11, 31), (7, 41), (6.5, 50)], [(57, 25), (63, 31), (66, 40), (66, 48)]),
    "surprise": ([(19, 26), (11, 27), (7.5, 34), (7.5, 43)], [(56, 27), (62, 32), (65, 39), (65, 46)]),
    "sad": ([(18, 24), (16.5, 36), (17, 48), (18, 59)], [(57, 24), (60.5, 36), (61, 47), (60, 57)]),
    "angry": ([(18, 24), (12, 32), (8.6, 41), (6.4, 48)], [(57, 24), (62.5, 32), (64.5, 40), (65.5, 46)]),
}


# 투구 장식. 처음 옷은 꼭지, 승급한 옷은 이마판
WAR_CREST: dict[int, tuple[tuple[int, int], Rows]] = {
    1: ((38, 2), [".zz.", "zyyx", "yyxx", "zyyx"]),
    2: ((36, 20), ["....w....", "..ww443..", "ww4bb4332", "w44bb3332", "..44332..", "....2...."]),
    3: ((36, 18), ["....z....", "...zyx...", "..zoRyx..", "zzyRRryxx", "yyyRrryxx", "..yrryx..", "...yyx...", "....x...."]),
    4: ((34, 16), [
        "......z......",
        ".....zzy.....",
        "z...zzyyx...y",
        "zz.zzoRyyx.yx",
        ".zzzoRRryyyx.",
        ".zyzRRRryxyx.",
        "..zyyRryyxx..",
        "...zyyyyxx...",
        ".....yyx.....",
        "......x......",
    ]),
}
# pad는 어깨 갑옷, far는 먼 쪽 어깨, hem은 끝단
WAR_WEAR = {
    1: dict(coat=LACQ[0:4], collar=IVORY, plume=RED, dome=STEEL, band=BRASS, rivet=BRASS[3],
            pad=LACQ[1:5], far=LACQ[0:4], hem=BRASS),
    2: dict(coat=STEEL[1:5], collar=BLUE[0:4], plume=BLUE[1:5], dome=STEEL, band=BLUE[0:4], rivet=STEEL[4],
            pad=STEEL[1:5], far=STEEL[0:4], hem=BLUE[0:4]),
    3: dict(coat=BRASS, collar=RED, plume=FIRE[1:5], dome=[BRASS[0], *BRASS], band=RED, rivet=BRASS[3],
            pad=BRASS, far=[BRASS[0], BRASS[0], BRASS[1], BRASS[2]], hem=RED),
    4: dict(coat=[LACQ[0], RED[0], RED[1], RED[2]], dome=[BRASS[0], *BRASS], band=RED, rivet=BRASS[3],
            pad=RED, far=[LACQ[0], RED[0], RED[1], RED[2]]),
}


def pauldron(cx: float, cy: float, rx: float, far: bool, tier: int) -> Lay:
    """찰갑을 단으로 겹친 어깨 보호대"""
    p = Lay()
    st = WAR_WEAR[tier]
    ramp, hem = st["far" if far else "pad"], st["hem"]
    if tier == 3:  # 바깥으로 솟은 금빛 뿔과 안쪽의 작은 깃
        side = 1 if far else -1
        for pts, w in (([(2, -9), (3.5, -13), (2.6, -16)], [2.4, 1.6, 0.4]), ([(6.4, -6), (8.8, -11), (7.4, -17.5)], [3.4, 2.2, 0.5])):
            horn = [(cx + side * x * rx / 12, cy + y) for x, y in pts]
            m, _, s = along(horn, w)
            part = Lay().fill(m, ramp[2])
            part.fill(m & (s > 0.2), ramp[3])
            part.fill(m & (s < -0.6), ramp[1])
            p.put(part.rim())
    m = ((XX + 0.5 - cx) / rx) ** 2 + ((YY + 0.5 - cy) / 13) ** 2 <= 1
    shade(p, m, (cx, cy), (rx, 13), ramp, (-0.05, 0.42, 0.78))
    for k in (4.5, 9.5):
        y = cy - 13 + k
        p.band([(cx - rx - 1, y + 3), (cx, y), (cx + rx + 1, y + 3)], [0.8, 0.8, 0.8], ramp[0] if tier != 2 else hem[1], p.on)
        p.band([(cx - rx * 0.7, y + 3), (cx - 1, y + 1.4)], [0.5, 0.5], ramp[3], p.on)
    y = cy + 1.5
    p.band([(cx - rx - 1, y + 3), (cx, y), (cx + rx + 1, y + 3)], [1.4, 1.4, 1.4], hem[1], p.on)
    p.band([(cx - rx, y + 2), (cx, y - 1)], [0.6, 0.6], hem[2 if far else 3], p.on)
    return p.rim()


def festal_pad(cx: float, cy: float, rx: float, far: bool) -> Lay:
    """4벌: 붉은 두정갑 어깨에 금 덮개를 얹고 색동 단을 둘렀다"""
    p = Lay()
    ramp = WAR_WEAR[4]["far" if far else "pad"]
    gold = [BRASS[0], BRASS[0], BRASS[1], BRASS[2]] if far else BRASS
    m = ((XX + 0.5 - cx) / rx) ** 2 + ((YY + 0.5 - cy) / 14) ** 2 <= 1
    shade(p, m, (cx, cy), (rx, 14), ramp, (-0.05, 0.42, 0.86))

    def ring(y: float, w: float) -> tuple[Pts, list[float]]:
        return [(cx - rx - 1, y + 3), (cx, y), (cx + rx + 1, y + 3)], [w, w, w]

    p.band(*ring(cy + 2, 4), gold[2], p.on)
    p.band(*ring(cy + 2.6, 3.8), gold[1], p.on)
    saekdong(p, *ring(cy + 2.6, 3), 8 if not far else 6.6, 4, p.on)
    # 금 덮개. 아래 끝이 구름처럼 물결친다
    cap = m & (YY + 0.5 < cy - 9.6 + ((XX - cx) / rx) ** 2 * 3 + 1.2 * np.abs(np.sin((XX + 0.5 - cx) * 0.55)))
    shade(p, cap, (cx, cy - 2), (rx, 12), gold, (0.1, 0.5, 0.86))
    p.fill(grow(cap) & ~cap & m, INK)
    for x in (-7, -3, 1, 5, 9):  # 금 못머리
        px, py = round(cx + x * rx / 12), round(cy - 5.6 + (x / 12) ** 2 * 5)
        p.map(px, py, ["Zz", "zx"], {"Z": gold[3], "z": gold[2], "x": LACQ[0]}, p.on)
    return p.rim()


def fur_collar(side: int) -> Lay:
    """4벌: 목을 두른 흰 털 깃. side는 -1이 가까운 쪽"""
    c = Lay()
    for x, y, r in ((22, 3, 3.4), (18, 6.4, 3.8), (13, 10, 3.8), (7.6, 13, 3.6)):
        cx, cy = 40.5 + side * x, 54 + y
        tips = [(cx + math.cos(a) * r * k, cy + math.sin(a) * r * k, 1) for i in range(14)
                for a, k in ((i * math.pi / 7, 1.18 if i % 2 else 0.9),)]
        lump = Lay().blob(tips, IVORY[3])
        shade(lump, lump.on, (cx, cy), (r * 1.1, r * 1.1), [IVORY[2], IVORY[3], WHITE], (0.0, 0.55) if side < 0 else (0.25, 0.8))
        c.fill(grow(lump.on) & ~lump.on & c.on, IVORY[1])
        c.put(lump)
    return c.rim()


def plume() -> Lay:
    """4벌: 투구 꼭대기에서 높이 솟았다가 양옆으로 쏟아지는 붉은 상모"""
    f = Lay()
    for pts, w in (([(42, 9), (49, 4.6), (56, 7), (60, 14)], [1.6, 2.8, 2.6, 0.4]), ([(39, 9), (31, 4.6), (22, 6.4), (16, 14)], [1.6, 2.8, 2.6, 0.4]),
                   ([(42, 9), (47, 4.4), (52, 7), (54, 12.6)], [1.6, 2.6, 2.4, 0.4]), ([(39, 9), (34, 4.4), (28, 6.6), (24.6, 13)], [1.6, 2.6, 2.6, 0.4]),
                   ([(41.6, 9), (45, 5), (49, 3)], [1.6, 2.4, 0.5]), ([(39.4, 9), (36, 5), (31.6, 3)], [1.6, 2.4, 0.5]),
                   ([(40.5, 10), (39.4, 6), (41, 2.6)], [2, 3, 0.8])):
        f.lock(pts, w, RED, [0.42, 0.12], RED[0])
    return f.rim()


def phoenix() -> Lay:
    """3벌: 투구 위에 내려앉은 봉황. 꼬리깃이 술을 대신한다"""
    b = Lay()
    # 꼬리깃
    for pts, w in (([(35, 12), (25, 9.5), (14, 15), (9.5, 27)], [2, 2.6, 3, 0.5]), ([(35, 10), (24, 6), (11, 8.5), (3.5, 21)], [2, 3, 3.4, 0.5])):
        b.lock(pts, w, FIRE[1:5], [0.45, 0.14], FIRE[0])
    b.rim()
    # 날개
    w = Lay()
    for pts in ([(39, 14), (31, 10), (22.5, 2.6)], [(39.5, 13.5), (34, 8.5), (28.5, 2.4)], [(40.5, 13), (37.5, 8), (35, 2.4)]):
        w.lock(pts, [2, 3, 0.4], FIRE[1:5], [], FIRE[0])
    b.put(w.rim())
    # 몸과 목
    n = Lay()
    n.lock([(34, 13.5), (40, 15), (45.5, 12), (46, 6)], [1.4, 3.4, 2.8, 2], FIRE[1:5], [0.45, 0.16])
    n.map(43, 2, ["..Z.Z...", "..ZZ....", ".OZZO...", ".OZkZWW.", ".OOZZw..", "..OOO..."],
          {"Z": FIRE[3], "O": FIRE[2], "k": INK, "W": FIRE[4], "w": BRASS[2]})
    n.rim().dots([(42, 8), (42, 9)], INK)  # 날개와 목 사이로 비치는 투구를 막는다
    return b.put(n)


def ear(pts: Pts, far: bool) -> Lay:
    """늘어진 귀. 끝은 털 세 가닥으로 갈라지고 결을 따라 줄이 간다"""
    e = Lay()
    ramp = EAR_DIM if far else EAR
    (ax, ay), (bx, by) = pts[-2], pts[-1]
    for k in (-3.2, 3, 0):
        e.lock([(ax + k * 0.6, ay), (bx + k * 0.7, by), (bx + (bx - ax) * 0.3 + k * 1.1, by + 4.6 - abs(k) * 0.6)], [3, 2.6, 0.4], ramp, [], ramp[0])
    e.lock(pts, [3.4, 5.2, 5.4, 4] if not far else [3, 4.2, 4.4, 3.2], ramp)
    for k, c in ((-2.6, ramp[3]), (-0.4, ramp[0]), (2.2, ramp[0])):
        e.band([(x + k, y + 4 + abs(k)) for x, y in pts], [0.3, 0.55, 0.5, 0.3], c, e.on)
    return e.rim()


def tufts(lay: Lay, locks: Sequence[tuple[Pts, Sequence[float], Sequence[str]]]) -> None:
    """털 뭉치를 차례로 겹친다. 뒤의 것이 앞에 온다"""
    for pts, w, ramp in locks:
        lay.lock(pts, w, ramp, [], PAPER[0])


def beard(lay: Lay, drop: float) -> None:
    """갑옷 깃을 덮는 턱털. drop은 입이 벌어진 만큼 내려가는 길이"""
    tips = ((26, 58, FUR_LIT), (56.5, 57, FUR), (30.5, 63.5, FUR_LIT), (52.5, 62.5, FUR), (35, 67, FUR_TOP), (48, 66.5, FUR_LIT), (41.5, 69.5, FUR_TOP))
    tufts(lay, [([(41.5 + (x - 41.5) * 0.6, 47), (41.5 + (x - 41.5) * 0.85, 55 + drop), (x, y + drop * 0.4)], [4, 4, 0.5], ramp)
                for x, y, ramp in tips])


def cheeks(lay: Lay) -> None:
    """얼굴 바탕과 밖으로 삐친 볼털. 눈가는 앞머리 그늘이 진다"""
    tufts(lay, [([(40 + (x - 40) * 0.6, y - 18), (40 + (x - 40) * 0.9, y - 8), (x, y)], [4, 4.6, 0.5], ramp) for x, y, ramp in (
        (22, 55, FUR_LIT), (60, 53, FUR), (18.5, 49, FUR_LIT), (62, 47, FUR))])
    lay.blob([(20, 25), (59, 25), (58, 40), (52, 48), (42, 53), (30, 50), (21, 41)], PAPER[2])
    lay.inn([(18, 22), (62, 22), (60, 38), (50, 41), (32, 41), (20, 39)], PAPER[1])


def muzzle(lay: Lay) -> None:
    """콧등과 양옆으로 갈라져 늘어진 콧수염"""
    tufts(lay, [
        ([(45, 45), (52, 44), (59, 51)], [2.6, 4.4, 0.5], FUR), ([(45, 46), (51, 47), (55.5, 57)], [2.6, 4.6, 0.5], FUR),
        ([(38, 45), (30, 43.6), (22, 51.5)], [2.6, 4.6, 0.5], FUR_LIT), ([(38, 46), (31, 47), (26.5, 57.5)], [2.6, 4.8, 0.5], FUR_LIT),
        ([(43, 45), (48, 44.6), (52, 50)], [3, 4.8, 1.8], FUR_LIT), ([(40, 45), (34.5, 44.6), (30.5, 50)], [3, 5, 1.8], FUR_TOP)])
    lay.lock([(41, 32), (41.4, 38), (41.5, 44)], [2.4, 3.4, 4.4], FUR_TOP)


# 앞머리 가닥의 끝점. back은 눈 뒤, side는 눈초리 앞, mid는 눈썹 앞에 온다
WAR_BANGS = {
    "back": ((25, 37, FUR_LIT), (55, 36, FUR), (34, 37, FUR_LIT), (48.5, 36.5, FUR_LIT), (29.5, 36.5, FUR_TOP), (52, 36, FUR_LIT)),
    "side": ((19.6, 46, FUR_LIT), (60.8, 45, FUR), (23.2, 42.5, FUR_TOP), (57.6, 41.5, FUR_LIT)),
    "mid": ((44.6, 39.5, FUR_LIT), (37.6, 40, FUR_TOP), (41, 38, FUR_TOP)),
}


def bangs(lay: Lay, part: str) -> None:
    """투구 밑에서 늘어진 앞머리"""
    tufts(lay, [([(40 + (x - 40) * 0.9, 23), (x + (x - 40) * 0.08, 30), (x, y)], [2.4, 2.4, 0.4], ramp) for x, y, ramp in WAR_BANGS[part]])


def brow(lay: Lay, pts: Pts, far: bool) -> None:
    """굵은 눈썹. 바깥 끝은 붓처럼 갈라진다"""
    side = 1 if far else -1
    x, y = pts[-1]
    for dx, dy in ((0.4, 3), (1.8, 1)):
        lay.lock([pts[1], (x, y), (x + side * dx, y + dy)], [1.8, 1.4, 0.3], EAR)
    lay.lock(pts, [1.5, 2.7, 1.5], EAR)
    m, _, s = along(pts, [1.5, 2.7, 1.5])
    hair = (2 * XX - side * YY) % 7
    lay.fill(m & (hair < 2) & (s < 0), EAR[0]).fill(m & (hair > 4) & (s > 0.1), EAR[2])


def head(mood: str) -> Lay:
    """투구를 뺀 얼굴"""
    f = Lay()
    beard(f, {"laugh": 4, "surprise": 3, "smile": 1}.get(mood, 0))
    cheeks(f)
    muzzle(f)
    bangs(f, "back")
    face = f.on
    near, far_eye = WAR_EYES[mood]
    eyes(f, WAR_EYE_Y[mood], (25, near), (47, far_eye), WAR_LG)
    if mood != "surprise":  # 놀라면 눈이 앞머리 밖으로 튀어나온다
        bangs(f, "side")
    for pts, far in zip(WAR_BROWS[mood], (False, True)):
        brow(f, pts, far)
    bangs(f, "mid")
    f.fill(~face, None).rim()
    if mood == "angry":  # 콧잔등 주름
        f.map(38, 37, ["D.....D", ".DDDDD.", "D.....D", ".DDDDD."], WAR_LG)
    f.map(35, 41, NOSE, WAR_LG)
    return f.map(*WAR_MOUTH[mood], WAR_LG)


def warrior(mood: str, tier: int = 1) -> Lay:
    st = WAR_WEAR[tier]
    coat, collar, dome_c, band_c = st["coat"], st.get("collar"), st["dome"], st["band"]
    dy = NOD[mood]
    art = Lay()
    if tier == 3:  # 등 뒤 망토
        art.put(Lay().blob([(14, 66), (22, 55), (56, 54), (64, 66)], RED[1]).rim())
    # 갑옷 몸통
    b = Lay()
    b.blob([(10, 78), (12, 66), (24, 61), (50, 61), (62, 66), (64, 78)], coat[2])
    b.inn([(44, 60), (66, 64), (66, 78), (46, 78)], coat[1])
    for y in (64, 69):
        b.band([(10, y), (38, y + 3), (64, y)], [0.5, 0.5, 0.5], coat[0], b.on)
        b.band([(12, y + 1), (30, y + 3.6)], [0.5, 0.5], coat[3], b.on)
    for k in range(16, 62, 5):
        b.band([(k, 62), (k, 74)], [0.5, 0.5], coat[0], b.on)
    if tier == 4:  # 금 못머리
        scatter(b, b.on, ["Zz", "zx"], {"Z": BRASS[3], "z": BRASS[2], "x": BRASS[0]}, (3, 1), (8, 4))
    art.put(b.rim())
    # 목털과 속깃
    art.put(Lay().blob([(29, 48), (50, 48), (50, 62), (40, 68), (29, 62)], PAPER[0]))
    if tier < 4:
        c = Lay()
        c.lock([(23, 57), (31, 64), (41, 67)], [2.4, 3, 2.4], collar, [], INK)
        c.lock([(57, 57), (50, 64), (39, 68)], [2.4, 3, 2.6], collar, [], INK)
        art.put(c.rim())
    if tier == 3:  # 깃을 여민 호심경
        art.put(Lay().map(36, 63, ["..zZZz..", ".zZkkzy.", "zZkoRkzy", "zZkRrkzy", "zykRqkyy", ".zykkyy.", "..yyyx.."],
                          {"Z": BRASS[3], "z": BRASS[2], "y": BRASS[1], "x": BRASS[0], "k": RED[0], "o": FIRE[4], "R": FIRE[2], "r": FIRE[1],
                           "q": FIRE[1]}).rim())
    if tier < 4:
        art.put(pauldron(13.5, 69, 12, False, tier)).put(pauldron(60.5, 70, 9.5, True, tier))
    else:
        art.put(festal_pad(13.5, 67, 12, False)).put(festal_pad(60.5, 67.6, 9.5, True)).put(fur_collar(1)).put(fur_collar(-1))
    # 투구 술
    f = Lay()
    if tier < 3:
        f.lock([(39, 6.5), (28, 4.5), (16, 7), (7.5, 15), (4.5, 28)], [1.2, 2.4, 4.2, 4, 0.5], st["plume"], [0.36, 0.12])
        f.band([(34, 6.5), (24, 6), (14, 11.5), (7.5, 21)], [0.3, 0.6, 0.7, 0.3], st["plume"][0], f.on)
        f.rim()
    near, far = WAR_EARS[mood]
    f.put(ear(far, True)).put(head(mood)).put(ear(near, False))
    # 투구
    h = Lay()
    low = 0 if tier == 1 else 3  # 꼭대기 장식이 들어갈 자리만큼 낮춘다
    dome = area([(13, 25, 1), (13, 17), (19, 9 + low * 0.7), (31, 5 + low), (42, 4.8 + low), (52, 8.5 + low * 0.7), (58.5, 17), (59, 25, 1)])
    if tier == 4:  # 상모가 설 자리만큼 어깨를 깎아 뾰족하게 한다
        dome = area([(13, 25, 1), (13.6, 19), (20, 14), (30, 10.6), (40, 9), (50, 11), (56, 15.4), (58.8, 20), (59, 25, 1)])
    shade(h, dome, (36.5, 28), (25, 24), dome_c, (0.02, 0.3, 0.62, 0.86))
    for pts in ([(38, 5), (28, 11), (24, 28)], [(40, 5), (43, 13), (43, 28)], [(43, 5), (53, 12), (55.5, 28)]):
        if pts[-1][0] < 50:
            h.line([(x + 1, y) for x, y in pts], dome_c[4], h.on)
        h.line(pts, dome_c[1] if pts[-1][0] < 50 else dome_c[0], h.on)
    h.rim()
    band = Lay()
    band.blob([(11, 20, 1), (30, 22.8), (46, 22.8), (61, 20, 1), (61, 24.6, 1), (46, 27.4), (30, 27.4), (11, 24.6, 1)], band_c[1])
    band.band([(11, 21.4), (30, 24.1), (44, 24.1), (54, 22.7)], [0.8, 0.9, 0.8, 0.4], band_c[2], band.on)
    band.band([(12, 21), (28, 23.5)], [0.5, 0.5], band_c[3], band.on)
    band.band([(30, 27.2), (46, 27.2), (63, 24.2)], [0.5, 0.6, 0.8], band_c[0], band.on)
    if tier == 4:  # 띠 아래의 금단
        band.band([(11, 24.2), (30, 27), (46, 27), (61, 24.2)], [0.7, 0.7, 0.7, 0.7], BRASS[2], band.on)
        band.band([(46, 27), (61, 24.2)], [0.7, 0.7], BRASS[1], band.on)
    for x, y in ((17, 22), (30, 24), (52, 23)):
        band.dots([(x, y)], st["rivet"])
        band.dots([(x + 1, y + 1), (x, y + 1), (x + 1, y)], band_c[0])
    h.put(band.rim())
    lg = {"z": BRASS[3], "y": BRASS[2], "x": BRASS[1], "4": STEEL[4], "3": STEEL[3], "2": STEEL[1], "w": WHITE, "b": BLUE[3],
          "o": FIRE[4], "R": FIRE[2], "r": FIRE[1]}
    at, rows = WAR_CREST[tier]
    h.put(Lay().map(*at, rows, lg).rim())
    if tier == 2:
        h.put(Lay().map(38, 2, ["..4..", "..4..", ".442.", ".zzx.", "zyyyx", ".xxx."], lg).rim())
    elif tier == 3:
        h.put(phoenix())
    elif tier == 4:
        h.put(plume()).put(Lay().map(38, 8, [".zy.", "zzyx", "zyyx", ".zy.", "zyyx"], lg).rim())
    f.put(h)
    return art.put(f, 0, dy)
