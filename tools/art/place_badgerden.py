"""오소리 굴(족제비 대감의 전당포)의 타일, 소품, 전투 배경을 그린다.

실행: python3 tools/art/place_badgerden.py [미리보기 폴더]
- 출력: public/assets/의 tiles_badgerden·props_badgerden(png)과 bg_badgerden.png, tools/art/sheets/의 json
- 미리보기 폴더를 주면 확대 그림, 예시 지도, 예시 전투를 그곳에 저장
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from pix import INK, OUT, PAL, Cv, atlas, preview, rgba, save
from place_snakepit import ball, coin_roll, over, seam, timber
from region_goblin import cell, shade_oval
from region_lake import smooth
from world import BH, BW, HORIZON, T, alpha, check, chest, clean, clipped, fbm, flat_top, gate, ground_uv, ink, lay, mesh, paste_in, rng, spots

ID = "badgerden"
HAIR, ROCK, DIRT, PAPER, IVORY, SKIN = PAL["hair"], PAL["rock"], PAL["dirt"], PAL["paper"], PAL["ivory"], PAL["skin"]
STEEL, BRASS, RED, NIGHT, FIRE, BLUE = PAL["steel"], PAL["brass"], PAL["red"], PAL["night"], PAL["fire"], PAL["blue"]
LACQ, FOX, TEAL, PURPLE, ROSE, FOXF, LEAF = PAL["lacquer"], PAL["fox"], PAL["teal"], PAL["purple"], PAL["rose"], PAL["foxfire"], PAL["leaf"]
WHITE = PAL["mono"][2]

# 어두운 색에서 밝은 색 순서
CLAY = [LACQ[0], LACQ[1], FOX[0], LACQ[3], LACQ[4], FOX[2]]
WOOD = [HAIR[0], LACQ[0], LACQ[1], DIRT[1], DIRT[2], DIRT[3]]
GOLD = [BRASS[0], BRASS[1], BRASS[2], BRASS[3], FIRE[4]]
DRAPE = [BLUE[0], BLUE[1], BLUE[1], BLUE[2], BLUE[3]]


# ---------------------------------------------------------------- 맡긴 물건

# 물건 글자 지도의 색
KEY = {
    "k": INK, "h": HAIR[1], "H": HAIR[2], "n": NIGHT[1], "N": NIGHT[3], "M": NIGHT[4], "w": WHITE,
    "i": IVORY[3], "j": IVORY[2], "l": IVORY[1], "L": IVORY[0], "o": RED[3], "r": RED[2], "R": RED[1], "q": RED[0],
    "C": BLUE[4], "c": BLUE[3], "b": BLUE[2], "B": BLUE[1], "D": BLUE[0], "u": TEAL[3], "t": TEAL[2], "T": TEAL[1], "U": TEAL[0],
    "y": BRASS[3], "Y": BRASS[2], "z": BRASS[1], "Z": BRASS[0], "v": PURPLE[3], "p": PURPLE[2], "P": PURPLE[1],
    "x": ROSE[2], "e": ROSE[1], "E": ROSE[0], "S": DIRT[5], "s": DIRT[4], "g": DIRT[3], "d": DIRT[2], "G": DIRT[1],
    "O": LACQ[4], "f": LACQ[3], "F": LACQ[2], "Q": LACQ[1], "m": PAPER[3], "a": PAPER[2], "A": PAPER[1],
    "1": FIRE[1], "2": FIRE[2], "3": FIRE[3], "4": FIRE[4],
}

ITEMS = {
    "gat": ["....Nnnn.....", "....MNnn.....", "....MNnn.....", "...MNnnnn....", "MNNMNNNNNNNNn", ".nnnnnnnnnnn.", "..3.......2..", "...2.3.2.3..."],
    "vase": ["..utT..", "...t...", "..utT..", ".uuttT.", "uuuttTT", "uuittTT", "uuiittT", ".uitTT.", ".uttTT.", "..tTT..", "..TTU.."],
    "moonjar": ["...jil...", "..jiijl..", ".wiiijcl.", "wiiiibjll", "iiibbijjl", "iibicbjll", ".iiibijl.", "..ijjll..", "...jll..."],
    "books": ["CcccccccbB.", "mmmmmmmmaB.", ".OffffffFQ.", ".mmmmmmmaQ.", "CcccccccbbB", "mmmmmmmmmaB", "cccccccccbB"],
    "quilts": [".iiiiijjjjl.", "iiijjjjjjjlL", "eeeeeeeeeeEE", "xeeeeeeeeeEE", "CccccccccbbB", "cccccccccbbB", "yYYYYYYYYYzz", "YYYYYYYYYzzZ", ".ttttttttTT."],
    "box": ["OOOOOOffffF", "fffffffffFF", "QQQQQQQQQQQ", "OfffyYfffFF", "OfffYkfffFF", "OfffzzfffFQ", "yfffffffFFz", "YzFFFFFFFzZ"],
    "fan": ["..orrcc..", ".orrcccb.", "orrrccccb", "orrrccbbb", "rryyYYbbb", "yyyYYYzzb", ".yYYYYzz.", "..YYzzz..", "...OF....", "...OF....", "...OF...."],
    "drum": ["ij.........jl", "ijor.....rRjl", "ijyorr.rrRyjl", "ijorrrYrrRRjl", "ijyrrrYrRRyjl", "ijrrrRzRRRRjl", "ijyrR...RRyjl", "ijrR.....RRjl", "ij.........jl"],
    "mask": [".orrrrR.", "oorrrrRR", "okkkrkkk", "rriirriR", "rrkirrkR", "orrooRRR", "oriiiiRR", ".rkkkkR.", ".orrrRR.", "..rRR..."],
    "shoe": ["x......e.", "xe....eE.", "xxeyyeeEE", "xeeeeeeEE", "iiijjjjll"],
    "shoes": ["x...e.x...e.", "xe.eeExe.eeE", "xeeeyExeeeyE", "iijjjliijjjl"],
    "gourd": ["...d...", "..Ssg..", "..Sggd.", "...sg..", "..orR..", ".SssgG.", "SSssggG", "SsssggG", "SsssggG", ".ssggG.", "..gGG.."],
    "mirror": ["..yyYYz..", ".yCCcczz.", "yCwCcccbz", "yCwCccbbz", "YCCcccbbz", "YcccccbBZ", ".YccbbBZ.", "..zzzZZ..", "...fF....", "..OffFF.."],
    "teapot": ["....yz.....", "...uttT....", "u.uttttT.TT", "tuutttttT.T", ".tuttttTT.T", "..uttttTTT.", "..tttttTU..", "...TTTU...."],
    "candle": ["..3..", ".343.", ".243.", "..2..", ".wij.", ".wij.", ".wij.", ".yYz.", "yYYzz"],
    "coins": ["..yYYz...", ".yYkYYz..", ".YYYYzz..", "yYzyYYYz.", "YkYYYkYzz", "YYzzYYzzZ"],
    "urn": ["..OOff...", "..QQQQ...", ".OfffFF..", "OOffffFF.", "OffffffFQ", "OfyyyffFQ", "fffffffFQ", ".fffffFQ.", "..FFFQQ.."],
    "cage": ["....y....", "..yYYYz..", ".y.Y.Y.z.", "y..Y.Y..z", "y..3.Y..z", "y.33rY..z", "yzzYYYzzz", "YYYYYYzzZ"],
    "scroll": ["Oi......lF", "Oimmmmmalf", "OimrrmmalF", "Oi......lF"],
}
# 보자기의 빛깔. 밝은 색부터
WRAPS = {
    "rose": (ROSE[2], ROSE[1], ROSE[0], RED[0]), "teal": (TEAL[3], TEAL[2], TEAL[1], TEAL[0]), "blue": (BLUE[4], BLUE[3], BLUE[2], BLUE[1]),
    "plum": (PURPLE[3], PURPLE[2], PURPLE[1], PURPLE[0]), "gold": (BRASS[3], BRASS[2], BRASS[1], BRASS[0]), "ivory": (IVORY[3], IVORY[2], IVORY[1], IVORY[0]),
    "red": (RED[3], RED[2], RED[1], RED[0]),
}


def item(cv: Cv, name: str, x: int, foot: int, line: str = INK) -> None:
    """물건 하나를 왼쪽 끝 x, 바닥 foot에 얹고 둘레에 선을 두른다"""
    rows = ITEMS[name]
    one = Cv(max(map(len, rows)) + 2, len(rows) + 2)
    one.grid(1, 1, rows, KEY)
    paste_in(cv, one.outline(line), x - 1, foot - len(rows) - 1)


def bundle(cv: Cv, cx: float, foot: float, w: float, h: float, wrap: str, seed: int = 0, line: str = INK, tag: bool = False) -> None:
    """보자기로 싸서 꼭대기를 묶은 보따리"""
    c = WRAPS[wrap]
    ramp = [c[3], c[2], c[1], c[1], c[0]]
    one = Cv(cv.w, cv.h)
    x, y = mesh(cv.w, cv.h)
    top = foot - h
    nx, v = (x - cx) / (w / 2), (y - top) / h
    # 아래로 갈수록 퍼지고 바닥은 눌려 납작하다
    half = np.interp(v, [0, 0.12, 0.4, 0.75, 1.0], [0.16, 0.52, 0.93, 1.0, 0.84])
    m = (np.abs(nx) <= half) & (v >= 0) & (v <= 1)
    lev = 4.1 - nx * 1.35 - v * 1.9
    # 매듭에서 부챗살로 퍼지는 주름. 골은 어둡고 왼쪽 등은 밝다
    at = nx / np.maximum(half, 0.1)
    for k, f in enumerate((-0.62, -0.12, 0.42)):
        gap = at - f * np.clip(v * 1.6 + 0.2, 0, 1) - math.sin(seed + k) * 0.08
        deep = v < (0.72, 0.55, 0.8)[(k + seed) % 3]
        lev = lev - 1.3 * ((gap >= 0) & (gap < 2.2 / w) & deep) + 0.7 * ((gap < 0) & (gap > -3.0 / w) & deep)
    lay(one, np.clip(np.floor(lev), 0, 4), ramp, m)
    # 매듭과 두 귀
    kx, ky, e = round(cx), round(top), max(2, round(w * 0.24))
    one.poly([(kx, ky + 1), (kx - e, ky - e), (kx - e - 1, ky - 1), (kx - 1, ky + 2)], c[1]).line([(kx - e, ky - e), (kx - e - 1, ky - 1)], c[0])
    one.poly([(kx, ky + 1), (kx + e, ky - e), (kx + e + 1, ky), (kx + 1, ky + 2)], c[2]).line([(kx + 1, ky), (kx + e, ky - e)], c[1])
    one.rect(kx - 1, ky, 3, 2, c[0]).px(kx + 1, ky + 1, c[2])
    over(cv, one, line)
    if tag:
        paper_tag(cv, kx + 2, ky + 3, 1)


def paper_tag(cv: Cv, x: int, y: int, thread: int, big: bool = False, line: str = INK) -> None:
    """맡긴 물건에 단 꼬리표. 붉은 도장이 찍혔다"""
    w, h = (6, 9) if big else (4, 6)
    cv.line([(x + w // 2, y), (x + w // 2, y + thread)], RED[2])
    one = Cv(w + 2, h + 2)
    one.rect(1, 1, w, h, PAPER[3]).rect(w, 1, 1, h, PAPER[1]).rect(1, h, w, 1, PAPER[1])
    if big:
        one.rect(2, 3, 3, 1, HAIR[2]).rect(2, 5, 2, 1, HAIR[2]).rect(3, 6, 3, 3, RED[2])
    else:
        one.rect(2, 2, 2, 1, HAIR[2]).rect(2, 4, 2, 2, RED[2])
    paste_in(cv, one.outline(line), x - 1, y + thread - 1)


# ---------------------------------------------------------------- 타일

FLOOR = HAIR[3]
FLECKS = [["mmm."], [".mm", "mm."], ["mmmmm", ".mmm."], ["mmmm"], ["..mmm", "mmmm."], ["mm"]]


def floor(var: int, plain: bool = False) -> Cv:
    """반질반질 닳은 흙마루. 손때 묻은 윤기는 밝기가 비슷한 구릿빛으로만 얹어 그 위의 몹이 돋보인다"""
    cv = Cv(T, T)
    cv.rect(0, 0, T, T, FLOOR)
    r = rng(7020, var)
    for i, (x, y) in enumerate(spots(7011 + var, 8, 0, T, 6)):
        rows = FLECKS[int(r.integers(len(FLECKS)))]
        cv.grid(min(x, T - 5), min(y, T - 2), rows, {"m": (SKIN[1], ROCK[3], ROCK[4], ROCK[3], ROCK[4])[i % 5]})
    if plain:
        return cv
    # 손때 묻은 윤기. 길이가 다른 가로 줄을 겹쳐 비질한 자국처럼 흐르게 한다
    for k in range(1 + var % 2):
        # 높이를 변종마다 고르게 나눈다. 한쪽에 몰리면 넓게 깔았을 때 가로띠가 보인다
        x, y, ln = int(r.integers(1, T - 11)), (var * 4 + k * 11 + 1) % 22, int(r.integers(5, 10))
        cv.line([(x, y), (x + ln, y)], ROCK[4]).line([(x + 2, y + 1), (x + ln + 1, y + 1)], (DIRT[3], SKIN[1])[k])
    return cv


def extra(var: int) -> Cv:
    cv = floor(var + 6, plain=True)
    if var == 0:
        # 짚으로 엮은 둥근 깔개에 떨어진 엽전. 네모난 깔개는 타일의 칸으로 보인다
        x, y = mesh(T, T)
        d = np.hypot((x - 11.5) / 10.4, (y - 12.5) / 6.6)
        cv.oval(1, 7, 22, 14, HAIR[2])
        lay(cv, np.floor(d * 6.6) % 2, [DIRT[3], ROCK[3]], d < 1)
        lay(cv, x * 0, [NIGHT[3]], (d >= 0.84) & (d < 1))
        lay(cv, x * 0, [STEEL[1]], (d >= 0.84) & (d < 1) & (y < 9))
        for a, b in ((6, 9), (12, 12)):
            cv.rect(a + 1, b + 5, 5, 1, DIRT[1])
            cv.grid(a, b, [".yYz.", "yYzzZ", "YzkzZ", "YzzzZ", ".ZZZ."], KEY)
        return cv
    # 짝 잃은 꽃신 한 짝. 발이 드나드는 속이 보이고 코가 들렸다
    cv.rect(5, 16, 14, 1, HAIR[2])
    cv.grid(4, 8, [
        ".............kk.",
        ".kkkkkkk....kek.",
        "kxqqqqqqkkkkeEk.",
        "kxeqqqqeeyeeeEk.",
        "kexeeeeyyyeeEEk.",
        "kiexeeeeyeeEEik.",
        ".kiiiiiiiiijjk..",
        "..kkkkkkkkkkk...",
    ], KEY)
    return cv


# 네 변의 같은 자리(왼쪽과 오른쪽 y 6·18, 위와 아래 x 13)를 같은 굵기로 지나야 어느 칸과도 이어진다. 뒤의 것이 위에 얹힌다
ROOTS = [
    [[(-5, 6, 1), (0, 6, 1), (6, 8, 1.2), (15, 5, 1.4), (23, 6, 1), (28, 6, 1)],
     [(-5, 18, 1.5), (0, 18, 1.5), (7, 18, 2), (12, 21, 2.6), (13, 24, 2.8), (13, 28, 2.8)],
     [(13, -5, 2.8), (13, 0, 2.8), (14, 7, 2.6), (18, 15, 2), (23, 18, 1.5), (28, 18, 1.5)]],
    [[(-5, 6, 1), (0, 6, 1), (5, 5, 1), (11, 9, 1.2), (18, 8, 1.2), (23, 6, 1), (28, 6, 1)],
     [(-5, 18, 1.5), (0, 18, 1.5), (6, 20, 1.2), (17, 16, 1.2), (23, 18, 1.5), (28, 18, 1.5)],
     [(13, -5, 2.8), (13, 0, 2.8), (10, 6, 3), (9, 14, 3.4), (12, 21, 3), (13, 24, 2.8), (13, 28, 2.8)]],
]


def wall_top(var: int) -> Cv:
    """굵은 뿌리가 얽힌 흙. 지도의 절반을 덮으므로 두 단계 안에서만 갈라 둔다"""
    cv = Cv(T, T)
    cv.rect(0, 0, T, T, INK)
    x, y = mesh(T, T)
    for i, j in spots(7105 + var, 8, 0, T - 3, 5):
        cv.rect(i, j, 2, 1, HAIR[0])
    for k, pts in enumerate(ROOTS[var]):
        best, up = np.full(x.shape, 9.0), np.zeros(x.shape)
        for a, b, rad in smooth(pts, 12):
            d = np.hypot(x - a, y - b) - rad
            up = np.where(d < best, (x - a) * 0.6 + y - b, up)
            best = np.minimum(d, best)
        lay(cv, x * 0, [INK], best < 1)
        # 윗등은 군데군데만 밝힌다. 줄로 이으면 그물로 보인다
        lit = (up < -0.6) & (fbm(x + k * 9, y, 5, 4, 7110 + var, 1) > 0.58)
        lay(cv, lit + 0.0, [HAIR[0], LACQ[0]], best < 0)
    return cv


def drape_at(i: int, wide: int = 12, deep: int = 4) -> tuple[int, float]:
    """늘어진 휘장의 처진 깊이와 주름의 밝기(0~4)"""
    p = (i % wide) / wide
    return round(math.sin((i % wide + 0.5) / wide * math.pi) * deep), 2.6 + math.cos(p * math.pi * 4) * 1.5 - p * 0.9


def valance(cv: Cv, y0: int, x0: int, x1: int, tall: int, wide: int = 12, deep: int = 4) -> None:
    """금술을 단 남색 휘장"""
    for i in range(x0, x1):
        dip, lit = drape_at(i - x0, wide, deep)
        low = y0 + tall + dip
        for j in range(y0, low):
            # 처진 천의 가로 주름
            crease = ((j - y0 - dip * (j - y0) / tall) % 4 < 1) and (i - x0) % wide not in (0, wide - 1)
            lev = lit - (1.0 if crease else 0) - (0.8 if j == y0 else 0)
            cv.px(i, j, DRAPE[min(4, max(0, math.floor(lev)))])
        cv.px(i, low, BRASS[3] if (i - x0) % 2 else BRASS[2]).px(i, low + 1, BRASS[1] if (i - x0) % 2 else INK).px(i, low + 2, INK)
        if (i - x0) % wide == 0:
            cv.rect(i, y0, 1, tall, BLUE[0])


def niche(cv: Cv, x0: int, y0: int, x1: int, y1: int, glow: float = 0.0) -> None:
    """흙벽을 파낸 선반 칸. 위 모서리가 둥글고 안쪽은 그늘에 잠긴다. y1은 물건이 놓이는 바닥의 바로 아래"""
    x, y = mesh(cv.w, cv.h)
    m = (x >= x0) & (x <= x1) & (y >= y0) & (y < y1)
    for sx, cx in ((-1, x0 + 3), (1, x1 - 3)):
        m &= ~((np.sign(x - cx) == sx) & (y < y0 + 3) & (np.hypot(x - cx, y - y0 - 3) > 3.4))
    lev = 0.6 + (y - y0) / (y1 - y0) * 1.7 + glow * np.clip(1.6 - np.abs(x - (x0 + x1) / 2) / 6, 0, 1.4)
    lay(cv, np.clip(np.floor(lev), 0, 4), [INK, HAIR[0], LACQ[0], LACQ[1], FOX[0]], m)
    a = np.zeros(m.shape, bool)
    a[1:, 1:] = m[1:, 1:] & ~m[:-1, :-1]
    lay(cv, x * 0, [INK], a)
    # 파낸 자리의 오른쪽과 아래 턱이 등불을 받는다
    r = np.zeros(m.shape, bool)
    r[:, 1:] = m[:, :-1] & ~m[:, 1:]
    lay(cv, x * 0, [CLAY[4]], r)


# 변종마다 (위 칸의 물건, 아래 칸의 물건). 칸은 (왼쪽, 오른쪽)
STOCK = [
    ([(2, 10), (13, 21)], [("vase", 3), ("fan", 13)], [(2, 21)], [("books", 3), ("moonjar", 13)]),
    ([(2, 21)], [("quilts", 3), ("candle", 16)], [(2, 10), (13, 21)], [("urn", 2), ("gourd", 14)]),
    ([], [], [(2, 21)], [("box", 3), ("mask", 14)]),
]


def wall_column(var: int) -> tuple[Cv, Cv]:
    """벽 두 칸을 한 번에 그려 나눈다. 휘장, 가운데 턱, 발치의 높이가 모든 변종에서 같아 아무 번호나 이어진다"""
    h = T * 2
    cv = Cv(T, h)
    x, y = mesh(T, h)
    n = fbm(x, y, 5, 4, 7210 + var, 2) - 0.5
    # 좌우 끝의 밝기는 변종과 상관없이 같다
    edge = np.clip(np.minimum(x, T - 1 - x) / 3, 0, 1)
    lev = 3.3 + n * 2.2 * edge - np.clip((y - 40) / 8, 0, 1) * 0.6
    lay(cv, clean(np.clip(np.floor(lev), 2, 4)), CLAY)
    up_cells, up_items, dn_cells, dn_items = STOCK[var]
    for a, b in up_cells:
        niche(cv, a, 10, b, 23, 0.9 if var == 1 else 0.3)
    for name, px in up_items:
        item(cv, name, px, 23)
    if var == 2:
        safe(cv, 3, 12)
    # 가운데 턱. 두 칸의 경계를 덮는다
    for j, c in enumerate((CLAY[5], CLAY[4], CLAY[3], CLAY[1])):
        cv.rect(0, 23 + j, T, 1, c)
    for i in ((4, 5, 6, 15, 16), (9, 10, 19, 20), (1, 2, 12, 13, 14))[var]:
        cv.px(i, 23, CLAY[4]).px(i, 24, CLAY[3])
    for a, b in dn_cells:
        niche(cv, a, 28, b, 41, 0.5)
    for name, px in dn_items:
        item(cv, name, px, 41)
    # 턱에 매단 꼬리표. 아래 칸 안에서 시작해 끝난다
    for px, ln in (((12, 1),), ((17, 1),), ((13, 1),))[var]:
        paper_tag(cv, px, 26, ln)
    # 손이 닿아 닳은 발치
    for j, c in enumerate((CLAY[5], CLAY[4], CLAY[3], CLAY[2], CLAY[2], CLAY[1], INK)):
        cv.rect(0, 41 + j, T, 1, c)
    r = rng(7230, var)
    for _ in range(5):
        a, j = int(r.integers(1, T - 7)), int(r.integers(1, 5))
        cv.rect(a, 41 + j, int(r.integers(2, 6)), 1, CLAY[max(1, 3 - j + int(r.integers(0, 2)))])
    # 처마처럼 내민 흙과 휘장
    cv.rect(0, 0, T, 1, DIRT[0]).rect(0, 1, T, 1, CLAY[4]).rect(0, 2, T, 1, CLAY[2])
    for i in range(T):
        if (i * 5 + var * 3) % 11 < 3 and 1 < i < T - 2:
            cv.px(i, 1, CLAY[5])
    valance(cv, 3, 0, T, 4, 12, 3)
    up, dn = Cv(T, T), Cv(T, T)
    up.paste(cv.im.crop((0, 0, T, T)), 0, 0)
    dn.paste(cv.im.crop((0, T, T, h)), 0, 0)
    return up, dn


def safe(cv: Cv, x: int, y: int) -> None:
    """벽에 박은 작은 금고 문. 놋 장식과 자물쇠를 채웠다. 18x11"""
    cv.rect(x - 1, y - 3, 20, 14, INK)
    cv.rect(x, y - 2, 18, 13, LACQ[2])
    for a in (x, x + 9):
        cv.rect(a, y - 2, 9, 13, RED[1]).rect(a, y - 2, 1, 13, RED[2]).rect(a + 8, y - 2, 1, 13, RED[0]).rect(a + 2, y + 1, 5, 7, RED[0]).rect(a + 2, y + 7, 5, 1, RED[2])
    cv.rect(x + 9, y - 2, 1, 13, INK)
    for a in (x, x + 15):
        for b in (y + 1, y + 8):
            cv.rect(a, b, 3, 2, BRASS[2]).px(a, b, BRASS[3])
    cv.rect(x + 5, y + 3, 9, 6, INK).rect(x + 6, y + 4, 7, 4, BRASS[2]).rect(x + 6, y + 4, 7, 1, BRASS[3]).rect(x + 6, y + 7, 7, 1, BRASS[1]).rect(x + 9, y + 5, 1, 2, INK)


def tiles() -> dict[str, Cv]:
    out = {f"{ID}_top{i}": wall_top(i) for i in range(2)}
    for i in range(3):
        out[f"{ID}_face{i}"], out[f"{ID}_base{i}"] = wall_column(i)
    return out | {f"{ID}_floor{i}": floor(i) for i in range(6)} | {f"{ID}_extra{i}": extra(i) for i in range(2)}


# ---------------------------------------------------------------- 소품

def plank(cv: Cv, x: int, y: int, w: int, h: int, ramp: list[str] = WOOD, bias: int = 0) -> None:
    """윗면이 빛을 받는 널. ramp는 여섯 단계"""
    c = lambda k: ramp[min(5, max(0, k + bias))]
    cv.rect(x, y, w, h, c(3)).rect(x, y, w, 1, c(5))
    if h > 2:
        cv.rect(x, y + 1, w * 2 // 3, 1, c(4)).rect(x, y + h - 1, w, 1, c(2))


def shelf() -> Cv:
    """맡긴 물건이 빼곡한 선반. 세 층마다 꼬리표가 달렸다"""
    w, h = 54, 58
    cv = Cv(w, h)
    cv.rect(5, 14, 44, 42, HAIR[0]).rect(5, 36, 44, 1, LACQ[0])
    x, y = mesh(w, h)
    lay(cv, (y.astype(int) % 14) / 5, [HAIR[0], HAIR[0], LACQ[0]], (x >= 5) & (x < 49) & (y >= 14) & (y < 54))
    rows = [(26, [("quilts", 7), ("vase", 21), ("mask", 30), ("urn", 39)]), (39, [("books", 7), ("moonjar", 20), ("cage", 30), ("gourd", 40)]),
            (52, [("box", 7), ("mirror", 22), ("teapot", 35)])]
    for foot, things in rows:
        for name, px in things:
            item(cv, name, px, foot)
        cv.rect(4, foot - 1, 46, 5, INK)
        plank(cv, 4, foot, 46, 3)
    for px in (2, 48):
        cv.rect(px - 1, 11, 6, 46, INK).rect(px, 11, 4, 45, WOOD[3]).rect(px, 11, 1, 45, WOOD[5]).rect(px + 3, 11, 1, 45, WOOD[2])
        for b in (25, 38, 51):
            cv.rect(px, b + 1, 4, 3, BRASS[1]).rect(px, b + 1, 3, 1, BRASS[3])
    cv.rect(0, 9, 54, 6, INK)
    plank(cv, 1, 10, 52, 3)
    item(cv, "gat", 4, 10)
    item(cv, "drum", 20, 10)
    bundle(cv, 42, 9, 13, 5, "gold", 1)
    for px, py in ((16, 29), (17, 42), (33, 42)):
        paper_tag(cv, px, py, 1)
    return ink(cv)


def pan(cv: Cv, cx: int, top: int, rim: int, half: int) -> None:
    """저울 접시와 세 가닥 사슬"""
    for s in (-1, 0, 1):
        for j in range(top, rim):
            i = round(cx + s * half * (j - top) / (rim - top) * 0.92)
            cv.px(i, j, BRASS[3] if (j + s) % 2 else BRASS[1])
    one = Cv(cv.w, cv.h)
    x, y = mesh(cv.w, cv.h)
    m = (np.hypot((x - cx) / half, (y - rim) / (half * 0.62)) < 1) & (y >= rim)
    lay(one, np.clip(np.floor(2.7 - (x - cx) / half * 1.3 - (y - rim) / half * 1.6), 0, 3), GOLD, m)
    one.rect(cx - half, rim, half * 2 + 1, 1, BRASS[3])
    over(cv, one)


def scale() -> Cv:
    """큰 놋저울. 신 한 짝이 엽전 더미보다 가볍다고 우긴다"""
    w, h = 50, 54
    cv = Cv(w, h)
    # 받침
    one = Cv(w, h)
    one.poly([(12, 52), (15, 47), (34, 47), (37, 52)], BRASS[1]).rect(15, 47, 19, 1, BRASS[3]).rect(12, 51, 26, 2, BRASS[0]).rect(13, 50, 16, 1, BRASS[2])
    one.poly([(19, 47), (22, 42), (27, 42), (30, 47)], BRASS[2]).line([(20, 46), (22, 42)], BRASS[3]).line([(27, 42), (29, 46)], BRASS[0])
    over(cv, one)
    # 기둥
    one = Cv(w, h)
    one.rect(23, 9, 4, 34, BRASS[2]).rect(23, 9, 1, 34, FIRE[4]).rect(26, 9, 1, 34, BRASS[0]).rect(25, 9, 1, 34, BRASS[1])
    for b in (16, 28, 39):
        one.rect(22, b, 6, 3, BRASS[2]).rect(22, b, 5, 1, BRASS[3]).rect(22, b + 2, 6, 1, BRASS[0])
    over(cv, one)
    # 대. 엽전 쪽이 내려간다
    one = Cv(w, h)
    for i in range(6, 44):
        b = round(11 + (i - 25) * 0.16)
        one.rect(i, b, 1, 3, BRASS[1]).px(i, b, BRASS[3]).px(i, b + 2, BRASS[0])
        if i % 4 == 0:
            one.px(i, b + 1, BRASS[0])
    for i, b in ((5, 8), (43, 14)):
        one.oval(i - 1, b - 1, 5, 5, BRASS[2]).px(i, b, FIRE[4]).px(i + 1, b + 1, INK)
    over(cv, one)
    ball(one := Cv(w, h), 24.5, 8, 4.2, 4.2, GOLD[:4], 0.12)
    one.rect(23, 1, 4, 4, RED[2]).rect(23, 1, 2, 2, RED[3]).px(26, 4, RED[1])
    over(cv, one)
    for cx, top, low, name, px in ((7, 12, 31, "shoe", 3), (42, 18, 39, "coins", 38)):
        pan(cv, cx, top, low, 6)
        item(cv, name, px, low)
        cv.rect(cx - 6, low, 13, 1, BRASS[3])
    return ink(cv)


def lamp(k: int) -> Cv:
    """옻칠한 다리에 얹은 네모난 종이등. 장마다 불빛의 크기가 다르다"""
    w, h = 24, 40
    cv = Cv(w, h)
    # 다리
    for a, b in ((5, 3), (18, 20), (11, 11)):
        cv.line([(a, 28), (b, 38)], WOOD[4], 2)
    cv.rect(4, 33, 16, 1, WOOD[5]).rect(4, 34, 16, 1, WOOD[2])
    # 종이에 비친 불빛
    x, y = mesh(w, h)
    d = np.hypot((x - 11.5) / 8.4, (y - 18.5) / 11)
    lev = (4.0, 5.2)[k] - d * (3.2, 3.1)[k]
    lay(cv, np.clip(np.floor(lev), 0, 4), [FOX[1], FOX[2], FIRE[3], BRASS[3], FIRE[4]], (x >= 4) & (x <= 19) & (y >= 9) & (y <= 27))
    # 창살과 전당포의 엽전 무늬
    for a in (3, 19):
        cv.rect(a, 7, 2, 22, LACQ[1]).rect(a, 7, 1, 22, LACQ[3])
    for b in (7, 27):
        cv.rect(3, b, 18, 2, LACQ[2]).rect(3, b, 18, 1, LACQ[4])
    cv.grid(7, 13, ["..zzzzzz..", ".zzzzzzzz.", "zzzzzzzzzz", "zzz....zzz", "zzz....zzz", "zzz....zzz", "zzz....zzz", "zzzzzzzzzz", ".zzzzzzzz.", "..zzzzzz.."], {"z": LACQ[3]})
    cv.rect(10, 16, 4, 4, (BRASS[3], WHITE)[k])
    # 지붕과 고리
    cv.poly([(1, 7), (6, 3), (17, 3), (22, 7)], BLUE[1]).line([(6, 3), (17, 3)], BLUE[3]).line([(1, 7), (22, 7)], BRASS[2]).line([(3, 6), (6, 4)], BLUE[3])
    cv.rect(10, 1, 4, 2, BRASS[2]).px(10, 1, BRASS[3])
    for a in (1, 21):
        cv.rect(a, 8, 2, 3, RED[2]).px(a, 11, RED[1])
    return ink(cv)


def pile() -> Cv:
    """갓, 악기, 우산, 보따리가 쌓인 더미"""
    w, h = 60, 46
    cv = Cv(w, h)
    x, y = mesh(w, h)
    # 뒤에 펴 놓은 기름종이 우산. 살마다 밝기가 다르다
    one = Cv(w, h)
    cx, cy = 39, 25
    a = np.arctan2(x - cx, cy + 6 - y) / 1.32
    rib = np.floor((a + 1) * 4).astype(int)
    rimy = cy - 3 * np.abs(np.sin((a + 1) * 4 * math.pi)) + 2
    m = (np.hypot((x - cx) / 19.5, (y - cy) / 22) < 1) & (y < rimy) & (np.abs(a) < 1)
    lay(one, np.clip(5.2 - rib * 0.55 - np.hypot(x - 34, y - 6) / 12, 0, 4), [FOX[0], FOX[1], FOX[2], FOX[3], FIRE[4]], m)
    lay(one, x * 0, [LACQ[2]], m & (np.abs((a + 1) * 4 - np.round((a + 1) * 4)) < 0.09))
    lay(one, x * 0, [RED[2]], m & (np.abs(np.hypot((x - cx) / 19.5, (y - cy) / 22) - 0.62) < 0.045))
    one.rect(38, 2, 4, 3, HAIR[1]).rect(38, 2, 2, 1, HAIR[3])
    over(cv, one)
    # 벽에 기대 세운 가야금
    one = Cv(w, h)
    one.poly([(2, 41), (8, 5), (11, 3), (17, 4), (18, 7), (14, 43)], WOOD[4]).line([(2, 41), (8, 5), (11, 3)], WOOD[5]).poly([(16, 5), (18, 7), (14, 43), (12, 43)], WOOD[2])
    one.line([(8, 7), (17, 8)], LACQ[1]).line([(8, 6), (17, 7)], IVORY[3])
    for k in range(3):
        one.line([(9 + k * 3, 8), (5 + k * 3, 38)], PAPER[3])
        one.rect(7 + k * 3, 13 + k * 5, 3, 2, IVORY[3]).rect(7 + k * 3, 15 + k * 5, 3, 1, LACQ[1])
    over(cv, one)
    bundle(cv, 49, 44, 18, 15, "teal", 2, tag=True)
    # 장구. 허리가 잘록하고 흰 줄을 엇걸었다
    one = Cv(w, h)
    half = 3.4 + np.abs(x - 15) / 12 * 5.4
    m = (np.abs(x - 15) <= 11) & (np.abs(y - 35) <= half)
    lay(one, np.clip(np.floor(2.9 - (y - 35) / half * 1.7), 0, 4), [RED[0], RED[1], RED[2], RED[2], RED[3]], m)
    lay(one, x * 0, [BRASS[2]], m & ((np.abs(x - 11) < 1) | (np.abs(x - 19) < 1)))
    for s in (-1, 1):
        for p, q in ((0, 6), (-5, 1), (4, -3)):
            one.line([(15 + s * 11, 35 + p), (15 + s * 2, 35 + q // 3)], PAPER[3])
    one.oval(1, 26, 7, 19, IVORY[1]).oval(1, 26, 6, 19, IVORY[3]).oval(23, 26, 6, 19, IVORY[2]).rect(26, 29, 2, 12, IVORY[1])
    over(cv, one)
    # 맨 앞의 갓. 넓은 양태와 좁은 대우, 호박 끈
    one = Cv(w, h)
    one.oval(16, 35, 32, 7, NIGHT[1]).oval(16, 34, 32, 6, NIGHT[2])
    lay(one, x * 0, [NIGHT[3]], alpha(one) & ((x + y) % 3 == 0) & (y < 40))
    one.line([(20, 36), (26, 35)], NIGHT[4]).poly([(27, 37), (28, 28), (35, 28), (36, 37)], NIGHT[1]).rect(28, 29, 2, 7, NIGHT[3]).rect(28, 28, 8, 1, NIGHT[4]).line([(27, 37), (31, 38), (36, 37)], NIGHT[0])
    over(cv, one)
    for i in range(9):
        px, py = 23 + i * 2, 40 + round(math.sin(i / 8 * math.pi) * 3)
        cv.rect(px, py, 2, 2, (FIRE[2], FIRE[3])[i % 2])
    paper_tag(cv, 47, 14, 1)
    return ink(cv)


def coffer() -> Cv:
    """서랍이 층층이 달린 장. 사슬을 엇걸고 꼬리표를 달아 두었다. 여는 보물 상자로 보이지 않게 뚜껑과 자물쇠를 두지 않는다"""
    w, h = 42, 34
    cv = Cv(w, h)
    # 양 끝이 들린 천판
    cv.rect(4, 5, 34, 3, WOOD[4]).rect(4, 5, 34, 1, WOOD[5]).rect(4, 7, 34, 1, WOOD[1])
    for a, s in ((1, 1), (38, -1)):
        cv.poly([(a, 2), (a + 3, 2), (a + 3 + (s > 0) * 2, 7), (a - (s < 0) * 2, 7)], WOOD[4]).rect(a, 2, 3, 1, WOOD[5])
    # 몸통과 다리
    cv.rect(4, 8, 34, 21, WOOD[2]).rect(4, 8, 1, 21, WOOD[4]).rect(37, 8, 1, 21, WOOD[1])
    for a in (4, 34):
        cv.rect(a, 29, 4, 4, WOOD[2]).rect(a, 29, 1, 4, WOOD[4])
    cv.poly([(8, 29), (34, 29), (31, 31), (11, 31)], WOOD[1])
    # 층마다 폭이 다른 서랍. 고리 손잡이가 하나씩 달렸다
    for top, high, cells in ((10, 5, ((6, 9), (16, 10), (27, 9))), (17, 5, ((6, 14), (21, 15))), (24, 4, ((6, 30),))):
        for a, wide in cells:
            cv.rect(a, top, wide, high, INK).rect(a + 1, top + 1, wide - 2, high - 2, WOOD[4]).rect(a + 1, top + 1, wide - 2, 1, WOOD[5])
            m = a + wide // 2
            cv.rect(m - 2, top + 1, 4, 1, BRASS[2]).px(m - 2, top + 1, BRASS[3]).px(m - 2, top + 2, BRASS[1]).px(m + 1, top + 2, BRASS[1]).rect(m - 1, top + 3, 2, 1, BRASS[3])
    # 엇걸어 감은 사슬
    one = Cv(w, h)
    for path in ([(6, 6), (20, 17), (36, 28)], [(35, 6), (21, 17), (5, 28)]):
        for (x0, y0), (x1, y1) in zip(path, path[1:]):
            steps = max(abs(x1 - x0), abs(y1 - y0)) // 3
            for k in range(steps + 1):
                a, b = round(x0 + (x1 - x0) * k / steps), round(y0 + (y1 - y0) * k / steps)
                if k % 2:
                    one.rect(a - 1, b - 1, 3, 3, STEEL[2]).px(a - 1, b - 1, STEEL[4]).px(a + 1, b + 1, STEEL[1]).px(a, b, INK)
                else:
                    one.rect(a - 1, b - 1, 3, 2, STEEL[3]).px(a + 1, b, STEEL[1])
    over(cv, one)
    # 사슬이 만나는 자리의 고리와 꼬리표
    cv.oval(18, 14, 6, 6, STEEL[3]).oval(19, 15, 4, 4, INK).px(19, 14, STEEL[4])
    paper_tag(cv, 18, 19, 2)
    return ink(cv)


def desk() -> Cv:
    """장부를 펴 놓은 책상. 붉은 도장, 벼루, 주판"""
    w, h = 52, 38
    cv = Cv(w, h)
    # 다리와 서랍
    one = Cv(w, h)
    one.rect(5, 23, 42, 9, WOOD[2]).rect(5, 23, 42, 1, INK)
    for a in (8, 21, 34):
        one.rect(a, 24, 11, 7, INK).rect(a + 1, 25, 9, 5, WOOD[3]).rect(a + 1, 25, 9, 1, WOOD[5]).rect(a + 4, 27, 3, 2, BRASS[3]).px(a + 6, 28, BRASS[1])
    for a, s in ((3, -1), (45, 1)):
        one.rect(a, 23, 4, 11, WOOD[3]).rect(a, 23, 1, 11, WOOD[5]).rect(a + (s > 0) - (s < 0), 33, 5, 3, WOOD[3]).rect(a + (s > 0) - (s < 0), 35, 5, 1, WOOD[1])
        one.rect(a, 24, 4, 2, BRASS[2]).rect(a, 24, 2, 1, BRASS[3])
    over(cv, one)
    # 윗판
    one = Cv(w, h)
    one.poly([(1, 20), (6, 11), (45, 11), (50, 20)], WOOD[4]).line([(6, 11), (45, 11)], WOOD[5]).rect(1, 20, 50, 3, WOOD[3]).rect(1, 20, 50, 1, WOOD[5]).rect(1, 22, 50, 1, WOOD[2])
    one.line([(5, 14), (30, 14)], WOOD[3]).line([(12, 17), (47, 17)], WOOD[3])
    over(cv, one)
    # 펼친 장부
    one = Cv(w, h)
    one.poly([(12, 18), (15, 8), (23, 7), (24, 17)], PAPER[3]).poly([(24, 17), (23, 7), (31, 8), (34, 18)], IVORY[3]).line([(12, 18), (24, 17), (34, 18)], BLUE[2]).line([(23, 8), (24, 17)], PAPER[0])
    for k in range(3):
        one.line([(16 + k * 2, 10), (15 + k * 2, 15)], HAIR[1]).line([(26 + k * 2, 10), (27 + k * 2, 12 + k)], HAIR[1])
    one.rect(28, 14, 4, 3, RED[2]).px(29, 15, IVORY[3])
    over(cv, one)
    # 인감 도장
    one = Cv(w, h)
    one.rect(38, 12, 7, 6, RED[2]).rect(38, 12, 7, 1, RED[3]).rect(43, 13, 2, 5, RED[1]).rect(39, 6, 5, 6, IVORY[3]).rect(42, 7, 2, 5, IVORY[1]).oval(38, 3, 7, 5, IVORY[3]).rect(43, 5, 2, 2, IVORY[1])
    over(cv, one)
    # 벼루와 붓
    one = Cv(w, h)
    one.rect(4, 15, 7, 4, STEEL[0]).rect(4, 15, 7, 1, STEEL[2]).rect(6, 16, 4, 2, INK)
    over(cv, one)
    one = Cv(w, h)
    one.line([(8, 16), (3, 3)], PAPER[1], 2).line([(3, 3), (3, 1)], RED[2]).rect(8, 14, 2, 3, HAIR[1])
    over(cv, one)
    return ink(cv)


# 자개. 어두운 색부터
PEARL = [TEAL[1], FOXF[1], STEEL[3], FOXF[3], WHITE]
SEAT = (156, 124)


def crane(cv: Cv, x: int, y: int, flip: bool = False) -> None:
    """자개로 박은 두루미. 한 폭에 들어가는 13x12"""
    rows = ["....ab.......", "....bcd......", ".....ccd.....", "r....dcdd....", "ee...ddde....", ".eee.ddeeb...", "...eeeeeeccb.", "....eeedcccba", "...ddcc...baa", "..ddcb.......", "..dcb........", ".cba........."]
    if flip:
        rows = [r.ljust(13, ".")[::-1] for r in rows]
    cv.grid(x, y, rows, {"a": PEARL[0], "b": PEARL[1], "c": PEARL[2], "d": PEARL[3], "e": PEARL[4], "r": RED[2]})


def screen(cv: Cv, x0: int, y0: int, n: int, w: int, h: int) -> None:
    """자개 병풍. 검은 옻칠에 달, 두루미, 솔, 산을 조개껍데기로 박았다. 폭마다 번갈아 꺾인다"""
    total = n * w
    # 그림은 한 장으로 그린 뒤 폭마다 위아래로 밀어 꺾는다
    art = Cv(total, h)
    x, y = mesh(total, h)
    # 검정에 가까우면 왕의 검은 정자관이 묻힌다
    art.rect(0, 0, total, h, BLUE[0])
    lay(art, x * 0, [BLUE[1]], fbm(x, y, 22, 9, 7401, 2) > 0.45)
    r = rng(7402)
    at = lambda k: k * w + w / 2 - 0.5
    # 가운데 두 폭의 달과 해. 한 폭에 하나씩 들어가야 창밖이 아니라 병풍으로 보인다
    d = np.hypot(x - at(2), y - 19)
    sun = np.hypot(x - at(3), y - 19)
    shine = 3.4 - (y - 19) * 0.22 + (fbm(x, y, 3, 3, 7403, 1) - 0.5) * 3
    lay(art, np.clip(np.floor(shine - (x - at(2)) * 0.2), 0, 4), [STEEL[2], FOXF[2], STEEL[3], FOXF[3], WHITE], d < 6.2)
    lay(art, np.clip(np.floor(shine - (x - at(3)) * 0.2), 0, 4), [RED[1], RED[2], RED[2], RED[3], ROSE[2]], sun < 6.2)
    # 먼 산. 결마다 무지갯빛이 돈다
    for k, (off, amp, base) in enumerate(((0.3, 15, 60), (2.1, 12, 74))):
        line = base - np.abs(np.sin(x / (15 + k * 4) + off)) * amp
        band = np.floor(y - line).astype(int)
        lay(art, (band // 2) % 5, [PEARL[2 - k], PURPLE[2], TEAL[1], BLUE[2], FOXF[0]], (band >= 0) & (band < 26) & (band % 2 == 0))
        lay(art, x * 0, [PEARL[3 - k]], band == 0)
    # 구름
    for k, b in ((1, 31), (2, 31), (3, 33), (4, 9)):
        art.grid(k * w + 4, b, ["...bbb.....", "..b...bbb..", "bbb.b.b..b.", "....bb..bbb", ".aaaaaaaa.."], {"a": PEARL[0], "b": PEARL[2]})
    crane(art, w + 4, 11)
    crane(art, w * 4 + 3, 19, True)
    # 양 끝 폭의 솔. 부챗살 같은 솔잎을 층층이 얹었다
    for s in (0, 1):
        to = lambda i: total - 1 - i if s else i
        art.line([(to(6), 66), (to(9), 50), (to(6), 38), (to(12), 26), (to(10), 14)], BRASS[1], 2)
        for px, py, rad in ((10, 14, 6), (7, 24, 5), (13, 31, 5), (7, 39, 5), (12, 47, 5)):
            up = np.hypot((x - to(px)) / rad, (y - py) / (rad * 0.85))
            ray = np.floor(np.arctan2(y - py - 1, x - to(px)) * 4).astype(int) % 2
            lay(art, ray + (up < 0.5) + (up > 0.8) * -1.0 + 1, [TEAL[0], TEAL[1], TEAL[2], PEARL[2]], (up < 1) & (y <= py))
            art.rect(to(px) - rad + 2, py + 1, rad * 2 - 3, 1, TEAL[1])
    for _ in range(40):
        a, b = int(r.integers(2, total - 2)), int(r.integers(5, 46))
        if min(d[b, a], sun[b, a]) > 9 and art.im.getpixel((a, b))[:3] in (rgba(BLUE[0])[:3], rgba(BLUE[1])[:3]):
            art.px(a, b, PEARL[int(r.integers(1, 5))])
    for k in range(n):
        a, dy = x0 + k * w, (0, 3)[k % 2]
        one = Cv(cv.w, cv.h)
        slope = lambda i: dy + round((3 - 2 * dy) * i / (w - 1))
        for i in range(w):
            col = art.im.crop((k * w + i, 0, k * w + i + 1, h))
            one.im.paste(col, (a + i, y0 + slope(i)))
            top = y0 + slope(i)
            side = i < 2 or i >= w - 2
            for j in range(h):
                if side or j < 3 or j >= h - 4:
                    c = LACQ[1] if side and j % 9 else LACQ[2]
                    c = BRASS[2] if j == 0 else c
                    c = LACQ[3] if i == 0 else LACQ[0] if i == w - 1 else c
                    c = BRASS[1] if j == h - 1 else c
                    one.px(a + i, top + j, c)
                elif i == 2 or i == w - 3 or j == 3 or j == h - 5:
                    one.px(a + i, top + j, BRASS[1])
        # 놋 귀장식
        for i, s in ((0, 1), (w - 1, -1)):
            for b in (0, h - 6):
                one.rect(a + min(i, i + s * 3), y0 + slope(i) + b, 4, 5, BRASS[2]).rect(a + min(i, i + s * 3), y0 + slope(i) + b, 4, 1, BRASS[3]).px(a + i + s, y0 + slope(i) + b + 2, BRASS[0])
        over(cv, one)


def cushion(cv: Cv, x0: int, y0: int, w: int, h: int, ramp: list[str], trim: str = BRASS[2], bias: float = 0.0) -> None:
    """솜을 두어 볼록한 비단 방석"""
    x, y = mesh(cv.w, cv.h)
    u, v = (x - x0) / (w - 1), (y - y0) / (h - 1)
    q = np.clip(np.abs(2 * u - 1), 0, 1)
    m = (np.abs(2 * v - 1) <= 1.02 * (1 - q**8) ** 0.5) & (u >= 0) & (u <= 1)
    lev = 3.7 + bias - v * 2.6 - u * 0.8
    one = lay(Cv(cv.w, cv.h), np.clip(np.floor(lev), 0, len(ramp) - 1), ramp, m)
    lay(one, x * 0, [trim], m & (np.abs(y - y0 - round(h * 0.66)) < 0.5))
    over(cv, one)


def bolster(cv: Cv, x0: int, y0: int, s: int, ramp: list[str]) -> None:
    """네모난 팔 받침. 마구리에 수를 놓았다"""
    one = Cv(cv.w, cv.h)
    one.poly([(x0 + 3, y0), (x0 + s + 2, y0), (x0 + s - 1, y0 + 4), (x0, y0 + 4)], ramp[4]).rect(x0, y0 + 4, s, s - 3, ramp[2]).poly([(x0 + s + 2, y0), (x0 + s + 2, y0 + s - 3), (x0 + s - 1, y0 + s), (x0 + s - 1, y0 + 4)], ramp[1])
    one.rect(x0, y0 + 4, s, 1, BRASS[2]).rect(x0, y0 + s, s, 1, BRASS[1]).rect(x0, y0 + 4, 1, s - 3, BRASS[2]).rect(x0 + s - 1, y0 + 4, 1, s - 3, BRASS[1])
    c = (x0 + s // 2, y0 + 4 + (s - 3) // 2)
    one.oval(c[0] - 4, c[1] - 4, 8, 8, BRASS[2]).oval(c[0] - 3, c[1] - 3, 6, 6, ramp[1]).rect(c[0] - 1, c[1] - 1, 2, 2, BRASS[3])
    over(cv, one)


def seat() -> Cv:
    """자개 병풍 앞의 비단 보료와 산처럼 쌓인 보따리. 왕의 몸에 가리지 않게 병풍은 높이고 보따리는 양 끝에 쌓는다"""
    w, h = SEAT
    cv = Cv(w, h)
    screen(cv, 18, 6, 6, 20, 96)
    silk = [RED[0], RED[1], RED[2], RED[2], RED[3]]
    # 등을 기대는 안석과 보료
    cushion(cv, 48, 78, 60, 26, [PURPLE[0], TEAL[0], TEAL[1], TEAL[2], TEAL[3]], bias=0.2)
    one = Cv(w, h)
    for a in (62, 78, 94):
        one.oval(a - 4, 84, 9, 9, BRASS[2]).oval(a - 3, 85, 7, 7, TEAL[1]).rect(a - 1, 87, 3, 3, BRASS[3])
    cv.paste(one, 0, 0)
    cushion(cv, 22, 100, 112, 12, silk, bias=0.3)
    cushion(cv, 16, 108, 124, 14, [BLUE[0], BLUE[1], BLUE[2], BLUE[2], BLUE[3]], bias=0.2)
    for i in range(24, 134, 11):
        cv.grid(i, 111, [".y.", "yry", ".y."], KEY)
    for a in (34, 107):
        bolster(cv, a, 88, 15, silk)
    # 왼쪽 산
    for a in ((9, 122, 24, 19, "gold", 0), (25, 122, 21, 16, "plum", 1), (8, 103, 18, 16, "rose", 2), (21, 105, 17, 15, "teal", 3), (13, 88, 18, 15, "blue", 4), (14, 73, 13, 11, "gold", 5)):
        bundle(cv, a[0] + 4, a[1], a[2] - (4 if a[0] < 10 else 0), a[3], a[4], a[5], tag=a[5] in (1, 2, 4))
    # 오른쪽 산. 위에 갓과 백자를 얹었다
    for a in ((143, 122, 21, 18, "teal", 1), (127, 122, 20, 16, "rose", 2), (145, 104, 17, 16, "plum", 4), (132, 105, 17, 15, "gold", 3), (140, 88, 19, 14, "red", 6)):
        bundle(cv, *a, tag=a[5] in (2, 3, 6))
    item(cv, "moonjar", 142, 73)
    item(cv, "gat", 130, 74)
    # 앞에 흘린 엽전
    one = Cv(w, h)
    coin_roll(one, 40, 116, 11)
    coin_roll(one, 45, 111, 9, 0.1)
    coin_roll(one, 103, 116, 12)
    over(cv, one)
    return ink(cv)


def props() -> dict[str, Cv]:
    out = {"shelf": shelf(), "scale": scale(), "lamp0": lamp(0), "lamp1": lamp(1), "pile": pile(), "chest": coffer(), "desk": desk(), "seat": seat()}
    return {f"{ID}_{n}": c for n, c in out.items()}


# ---------------------------------------------------------------- 전투 배경

# 안쪽으로 물러나는 선반 벽. (바깥 끝, 안쪽 끝, 발치, 칸의 폭과 높이, 흙빛, 물건의 그늘)
RACKS = [
    (0, 78, 117, 26, 20, CLAY, 0),
    (78, 126, 110, 16, 13, [HAIR[0], LACQ[0], LACQ[1], FOX[0], LACQ[3], LACQ[4]], 1),
    (126, 156, 106, 10, 9, [INK, HAIR[0], LACQ[0], LACQ[1], LACQ[2], FOX[0]], 2),
    (156, 174, 104, 6, 6, [INK, HAIR[0], HAIR[0], LACQ[0], LACQ[1], LACQ[2]], 3),
]
GLOW = [FOX[1], FOX[2], BRASS[2], FIRE[3], BRASS[3], FIRE[4]]
SHADE = LACQ[0]
# 양탄자의 무늬 실과 바탕. 바탕이 더 짙으면 남색 솜옷을 입은 오소리가 묻히고, 무늬까지 푸르면 물로 보인다
RUG = [ROCK[4], STEEL[2]]


def mini(cv: Cv, x: int, foot: int, w: int, h: int, r: np.random.Generator, dim: int) -> None:
    """멀리 있는 선반의 물건. 덩어리와 빛 받는 모서리만 남긴다"""
    wraps = list(WRAPS.values())
    c = wraps[int(r.integers(len(wraps)))]
    a, b, d = c[dim - 1 if dim < 3 else 2], c[min(3, dim)], c[3]
    kind = int(r.integers(4))
    if w < 4:
        cv.rect(x, foot - h, w, h, b).px(x, foot - h, a)
    elif kind == 0:
        # 갠 이불
        for j in range(h):
            q = wraps[(j // 2 + int(foot)) % len(wraps)]
            cv.rect(x, foot - 1 - j, w, 1, q[min(3, dim + j % 2)])
    elif kind == 1:
        cv.oval(x, foot - h + 1, w, h - 1, b).rect(x + 1, foot - h + 2, max(1, w // 3), max(1, h // 3), a).rect(x + w // 2 - 1, foot - h, 2, 2, a).rect(x + 1, foot - 1, w - 2, 1, d)
    elif kind == 2:
        cv.rect(x, foot - h + 1, w, h - 1, b).rect(x, foot - h + 1, w, 1, a).rect(x + w - 1, foot - h + 2, 1, h - 2, d).px(x + w // 2, foot - h // 2, BRASS[max(0, 3 - dim)])
    else:
        n = max(2, w // 2)
        cv.rect(x + (w - n) // 2, foot - h, n, h, b).rect(x + (w - n) // 2, foot - h, 1, h, a).rect(x, foot - h // 2 - 1, w, h // 2 + 1, b).px(x, foot - h // 2 - 1, a)


def rack(k: int, side: int) -> Cv:
    """선반 벽 한 장. side가 1이면 오른쪽에 뒤집어 세울 것이라 물건의 차례를 달리한다"""
    x0, x1, foot, cw, ch, ramp, dim = RACKS[k]
    w = x1 - x0
    cv = Cv(w, foot)
    x, y = mesh(w, foot)
    r = rng(7500, k, side)
    lit = np.clip((x - w * 0.3) / w, 0, 1) * 0.9
    lev = 2.9 + (fbm(x, y, 7, 5, 7510 + k, 2) - 0.5) * 2.0 + lit - np.clip((26 - y) / 26, 0, 1) * 2.0
    lay(cv, clean(np.clip(np.floor(lev), 0, 4)), ramp)
    pool = ["quilts", "vase", "books", "moonjar", "box", "fan", "drum", "mask", "gourd", "mirror", "teapot", "urn", "cage", "gat", "candle"]
    order = [pool[i] for i in r.permutation(len(pool))] * 2
    top = foot - (6 if k == 0 else 4)
    n = 0
    for row in range(top // ch + 1):
        base = top - row * ch
        for a in range(w - cw - (3, 3, 2, 1)[k], -cw, -cw):
            m = Cv(w, foot)
            q0, q1, t = a + 2, a + cw - (2 if k < 2 else 1), base - ch + (4 if k < 2 else 2)
            m.rect(q0, t, q1 - q0, base - t, HAIR[0] if k < 3 else INK).rect(q0 + 1, base - 3, q1 - q0 - 1, 3, LACQ[0] if k < 2 else HAIR[0])
            if k < 2:
                m.px(q0, t, ramp[2]).px(q1 - 1, t, ramp[2])
            cv.paste(m, 0, 0)
            if k == 0:
                name = order[n % len(order)]
                iw = max(map(len, ITEMS[name]))
                paste = q0 + 1 + (int(r.integers(0, 3)) if iw < 12 else 0)
                item(cv, name, paste, base)
                if q1 - paste - iw > 8:
                    item(cv, ("gourd", "mask", "candle", "vase")[n % 4], paste + iw + 2, base)
                n += 1
            else:
                at = q0 + 1
                while at < q1 - 2:
                    iw = int(r.integers(2, 4)) if k > 1 else int(r.integers(4, 8))
                    iw = min(iw, q1 - at)
                    if r.random() < 0.88:
                        mini(cv, at, base, iw, int(r.integers(max(2, (base - t) // 2), base - t)), r, dim)
                    at += iw + 1
            cv.rect(max(0, q0 - 1), base, q1 - q0 + 2, 1, ramp[5]).rect(max(0, q0 - 1), base + 1, q1 - q0 + 2, 1, ramp[3])
            if k < 2 and r.random() < 0.6:
                paper_tag(cv, q0 + 2 + int(r.integers(0, max(1, cw - 10))), base + 1, 1)
    # 안쪽에서 새는 금빛을 받는 모서리
    e = (4, 3, 2, 1)[k]
    for j, c in enumerate(([LACQ[4], FOX[2], BRASS[2], FIRE[3]], [LACQ[3], FOX[2], BRASS[2]], [LACQ[3], FOX[2]], [FOX[1]])[k]):
        cv.rect(w - e + j, 0, 1, foot, c)
    cv.rect(w - e - 1, 0, 1, foot, INK if k < 2 else LACQ[0])
    cv.rect(0, foot - 1, w, 1, INK)
    return cv


def lord(cv: Cv) -> None:
    """금빛 장지에 비친 족제비 대감과 큰 저울의 그림자. 기와집이 엽전 한 닢보다 가볍다"""
    one = Cv(BW, BH)
    x, y = mesh(BW, BH)
    c = SHADE

    def limb(pts: list[tuple[float, float, float]]) -> None:
        for a, b, rad in smooth(pts, 14):
            lay(one, x * 0, [c], np.hypot(x - a, y - b) < rad)
    # 뒤로 휘어 올라간 꼬리, 길고 가는 허리와 목
    limb([(192, 101, 4), (182, 99, 4), (178, 91, 3.4), (179, 83, 2.6), (183, 79, 1)])
    limb([(200, 100, 11), (198, 90, 9), (197, 84, 7.4), (198, 76, 5.6), (198, 64, 5)])
    one.poly([(186, 104), (190, 88), (206, 88), (214, 104)], c)
    # 치켜든 팔과 거기서 늘어진 소매. 접시를 가리지 않게 팔꿈치 안쪽에서 끝난다
    limb([(200, 88, 5), (217, 86, 4.4), (230, 76, 3.4), (236, 58, 2.6), (247, 41, 2.2), (268, 31, 2.4)])
    one.poly([(202, 96), (202, 86), (222, 82), (232, 68), (236, 69), (236, 84), (231, 96), (224, 93), (214, 98)], c)
    # 머리. 뾰족한 주둥이 끝의 둥근 코, 뒤통수의 둥근 귀, 양 끝이 말려 올라간 수염
    limb([(196, 60, 6.8), (203, 61, 5.4), (211, 63, 3.2), (216, 64, 2)])
    one.oval(214, 60, 6, 6, c).oval(184, 55, 8, 8, c)
    limb([(208, 67, 1.3), (213, 71.5, 1.7), (219, 72, 1.6), (223.5, 69, 1.3), (224, 65, 1.1), (222, 63.5, 1)])
    # 두 층으로 솟은 정자관. 층마다 가운데가 가장 높고 양 끝이 뾰족하게 들린다. 왕의 머리에 있는 것과 같은 꼴이다
    one.poly([(189, 54), (187, 49), (183, 44), (184, 42), (188, 44), (188, 38), (187, 36), (189, 35), (193, 37), (197, 31), (199, 31), (203, 37), (207, 35), (209, 36), (208, 38), (208, 44), (212, 42), (213, 44), (209, 49), (207, 54)], c)
    # 손끝의 끈에 매달린 저울대. 엽전 쪽이 내려갔다
    one.rect(272, 31, 1, 13, c)
    for i in range(249, 295):
        one.rect(i, 46 + round((i - 272) * 0.15), 1, 3, c)
    one.oval(269, 43, 8, 8, c)
    for a, b, low, s in ((250, 45, 80, 11), (293, 50, 91, 11)):
        one.line([(a, b), (a - s, low)], c).line([(a, b), (a + s, low)], c)
        one.poly([(a - s - 1, low), (a + s + 1, low), (a + s - 4, low + 5), (a - s + 4, low + 5)], c)
    # 가벼운 접시의 기와집, 무거운 접시의 엽전 한 닢
    one.poly([(241, 70), (245, 64), (255, 64), (259, 70)], c).line([(239, 68), (242, 70)], c).line([(261, 68), (258, 70)], c).rect(243, 70, 15, 10, c)
    one.oval(286, 76, 15, 15, c)
    cv.paste(one, 0, 0)
    # 그림자 속에서도 읽히는 것. 관의 층, 눈, 창호, 엽전 구멍
    cv.line([(189, 53), (207, 53)], FIRE[3]).line([(188, 45), (193, 46), (198, 40), (203, 46), (208, 45)], BRASS[2]).rect(202, 58, 4, 2, FIRE[3])
    cv.rect(245, 72, 4, 8, FIRE[3]).rect(252, 72, 4, 4, FIRE[3]).rect(291, 81, 5, 5, FIRE[3])


def hall(cv: Cv) -> None:
    """선반 사이의 빛나는 안쪽"""
    x, y = mesh(BW, BH)
    d = np.hypot((x - 240) / 82, (y - 62) / 58)
    lev = 5.7 - d * 4.4 + (fbm(x, y, 12, 9, 7601, 2) - 0.5) * 0.9
    m = (np.abs(x - 240) < 70) & (y < 104)
    lay(cv, clean(np.clip(np.floor(lev), 0, 5), 2), GLOW, m)
    # 장지문의 살. 한 단계만 어둡게
    dark = np.array(cv.recolor(dict(zip(GLOW[1:], GLOW))).im)
    dark[~(m & (((x - 240) % 23 == 0) | ((y - 4) % 20 == 0)))] = 0
    cv.paste(Image.fromarray(dark, "RGBA"), 0, 0)
    lord(cv)


def swag(cv: Cv, x0: int, x1: int, y0: int, dip: int, tall: int) -> None:
    """천장에 걸린 휘장 한 자락. 양 끝에서 모이고 가운데가 늘어진다"""
    w = x1 - x0
    for i in range(w):
        t = i / (w - 1)
        s = math.sin(t * math.pi)
        low = y0 + tall * (0.45 + 0.55 * s) + dip * s
        up = y0
        for j in range(round(up), round(low)):
            v = (j - up) / (low - up)
            # 처진 주름이 아래 선을 따라 흐른다
            f = math.sin(v * 13 + s * 1.2)
            lev = 2.3 + f * 1.3 - t * 0.9 + s * 0.4 - 3 * max(0, 1 - v / 0.35)
            cv.px(x0 + i, j, DRAPE[min(4, max(0, math.floor(lev)))])
        b = round(low)
        cv.px(x0 + i, b, BRASS[2]).px(x0 + i, b + 1, BRASS[3] if i % 2 else BRASS[1]).px(x0 + i, b + 2, BRASS[1] if i % 2 else INK).px(x0 + i, b + 3, INK)


def tassel(cv: Cv, x: int, y: int, ln: int) -> None:
    one = Cv(cv.w, cv.h)
    one.oval(x - 3, y, 7, 6, BRASS[2]).rect(x - 2, y + 1, 2, 2, FIRE[4]).rect(x - 2, y + 6, 5, 2, RED[2])
    for i in range(-2, 3):
        one.rect(x + i, y + 8, 1, ln - abs(i) % 2, BRASS[3] if i in (-2, 0) else BRASS[1])
    over(cv, one)


def curtain(cv: Cv, right: bool) -> None:
    """양옆에 묶어 둔 긴 휘장"""
    one = Cv(60, 130)
    x, y = mesh(60, 130)
    half = np.interp(y, [0, 30, 62, 78, 84, 100, 118], [40, 34, 22, 11, 11, 17, 21])
    m = (x < half) & (y < 116 + np.sin(x * 0.9) * 2)
    u = x / half
    lev = 2.5 + np.sin(u * 17 + np.sin(y / 23) * 0.8) * 1.5 - (1 - u) * 1.0 - 3 * np.clip(1 - y / 12, 0, 1)
    lay(one, np.clip(np.floor(lev), 0, 4), DRAPE, m)
    lay(one, y.astype(int) % 2, [BRASS[1], BRASS[3]], m & (x >= half - 1.5))
    for i in range(22):
        if m[113, i]:
            one.rect(i, 112, 1, 3, BRASS[2] if i % 2 else BRASS[1])
    one.outline(INK)
    one.rect(0, 77, 13, 6, INK).rect(0, 78, 12, 4, BRASS[2]).rect(0, 78, 12, 1, BRASS[3]).rect(0, 81, 12, 1, BRASS[1])
    tassel(one, 10, 82, 12)
    one = one.flip() if right else one
    paste_in(cv, one, BW - 60 if right else 0, 0)


def hanging(cv: Cv, x: int, y0: int, drops: tuple[int, ...], big: bool) -> None:
    """천장에서 내려온 줄과 거기 매달린 꼬리표"""
    cv.line([(x, y0), (x, y0 + drops[-1])], RED[1])
    for k, d in enumerate(drops):
        paper_tag(cv, x - 3 if big else x - 2, y0 + d, 0, big)


def lantern(cv: Cv, cx: int, y: int, cord: int) -> None:
    """천장에 매단 둥근 종이등"""
    cv.line([(cx, cord), (cx, y)], BRASS[1])
    one = Cv(cv.w, cv.h)
    x, yy = mesh(cv.w, cv.h)
    d = np.hypot((x - cx) / 10.5, (yy - y - 12) / 10)
    lev = 5.2 - np.hypot((x - cx + 1.5) / 10, (yy - y - 13) / 9) * 3.9 - (np.abs(np.sin((x - cx) / 10.5 * 1.5) * 3 % 1 - 0.5) < 0.1)
    lay(one, np.clip(np.floor(lev), 0, 5), [FOX[1], FOX[2], FIRE[3], BRASS[3], FIRE[4], WHITE], d < 1)
    one.rect(cx - 5, y, 11, 3, BLUE[1]).rect(cx - 5, y, 11, 1, BRASS[2]).rect(cx - 5, y + 21, 11, 2, BLUE[1]).rect(cx - 5, y + 22, 11, 1, BRASS[1])
    one.rect(cx, y + 23, 1, 2, RED[2]).rect(cx - 1, y + 25, 3, 6, RED[2]).rect(cx - 1, y + 25, 1, 6, RED[3])
    over(cv, one)


def ground(cv: Cv) -> None:
    """닳은 흙마루와 그 위의 커다란 양탄자. 싸우는 자리는 빛깔만 조금 다른 무늬로 채워 잔잔하다"""
    x, _ = mesh(BW, BH)
    u, v, y = ground_uv()
    n = fbm(u, v, 24, 3.4, 7701, 3) - 0.5
    fine = fbm(u, v, 6, 1.1, 7702, 2) - 0.5
    away = np.clip(np.hypot((x - 240) / 262, (y - 160) / 92) - 0.62, 0, 1)
    glow = np.clip(1.25 - np.abs(x - 240) / (70 + (y - 104) * 1.5), 0, 1) * np.clip(1 - (y - 104) / 26, 0, 1)
    lev = 3.3 + n * 2.4 + fine * 1.1 - away * 3.6 + glow * 2.4
    lay(cv, clean(np.clip(np.floor(lev), 0, 6), 2), [ROCK[1], HAIR[2], ROCK[3], HAIR[3], SKIN[1], LACQ[4], FOX[2]], y >= HORIZON + 6)
    # 양탄자
    half = 168 + (y - 118) * 0.36
    q = ((np.abs(x - 240) / half) ** 7 + (np.abs(y - 176.5) / 59) ** 7) ** (1 / 7)
    e = 1 - q
    lay(cv, x * 0, [ROCK[1]], q < 1.012)
    # 양 끝의 술. 가장자리에서 두 줄에 한 올씩 짧게 나오고 길이가 들쭉날쭉하다
    tip = np.abs(x - 240) - half * (1 - np.clip(np.abs(y - 176.5) / 59, 0, 1) ** 7) ** (1 / 7)
    row = y.astype(int)
    thread = (tip >= 0) & (tip < 4 + row // 2 % 3) & (np.abs(y - 176.5) < 50)
    lay(cv, (row % 2) + 0.0, [ROCK[1]], thread)
    lay(cv, (tip > 3) + 0.0, [PAPER[2], PAPER[0]], thread & (row % 2 == 0))
    bands = [(0.014, BRASS[1]), (0.046, BLUE[1]), (0.056, BRASS[2]), (0.092, ROSE[0]), (0.102, BRASS[1])]
    inside = 0.0
    for lim, c in bands:
        m = (e >= inside) & (e < lim)
        lay(cv, x * 0, [c], m)
        if c == BLUE[1]:
            lay(cv, x * 0, [BRASS[1]], m & (np.abs((x + y) % 14 - 7) < 1.2) & (np.abs(e - 0.030) < 0.008))
        inside = lim
    # 바탕 무늬. 얼룩을 얹으면 물결로 보이므로 또렷한 무늬만 밝기가 거의 같은 빛깔로 짜 넣는다
    pu, pv = (x - 240) / half, (y - 176.5) / 59
    # 네 귀와 가운데의 큰 꽃. 테두리가 매끈한 동그라미면 운동장의 금으로 보여 꽃잎으로 굴린다
    def bloom(a: np.ndarray, b: np.ndarray, ru: float, rv: float, petals: int) -> np.ndarray:
        return np.hypot(a / ru, b / rv) / (0.84 + 0.16 * np.abs(np.sin(np.arctan2(b / rv, a / ru) * petals / 2)))
    corner = lambda a, b: bloom(np.abs(a) - 0.94, np.abs(b) - 0.94, 0.3, 0.72, 12)
    middle = lambda a, b: bloom(a, b, 0.36, 0.64, 12)
    # 잔꽃은 엇갈려 놓되 한 송이가 통째로 들어갈 자리에만 둔다
    cw = np.round(pv * 5) / 5
    slip = np.where(np.round(pv * 5).astype(int) % 2, 0.5, 0)
    cu = (np.round(pu * 11 - slip) + slip) / 11
    room = (np.abs(cu) < 0.9) & (np.abs(cw) < 0.85) & (corner(cu, cw) > 1.12) & (middle(cu, cw) > 1.1)
    lev = np.where(room & (np.abs(pu - cu) * 11 + np.abs(pv - cw) * 5 < 0.24), 0, 1)
    far, near = corner(pu, pv), middle(pu, pv)
    for d, a, b in ((far, 0.86, 1.0), (far, 0.0, 0.5), (near, 0.9, 1.0), (near, 0.42, 0.74)):
        lev = np.where((d >= a) & (d < b), 0, lev)
    # 꽃술은 전당포의 엽전처럼 네모나다
    lev = np.where((np.abs(pu) < 0.05) & (np.abs(pv) < 0.1), 0, lev)
    lay(cv, clean(lev.astype(float), 1), RUG, e >= inside)
    lay(cv, x * 0, [RUG[0]], (e >= inside) & (e < inside + 0.012))


def bg() -> Cv:
    cv = Cv(BW, BH)
    cv.rect(0, 0, BW, BH, INK)
    hall(cv)
    ground(cv)
    for k in range(len(RACKS) - 1, -1, -1):
        x0, x1, foot = RACKS[k][:3]
        for side in (0, 1):
            one = rack(k, side)
            cv.rect(x0 if side == 0 else BW - x1, foot, x1 - x0, 3 - k // 2, ROCK[0])
            cv.paste(one.flip() if side else one, BW - x1 if side else x0, 0)
    # 선반 발치에 쌓인 보따리
    heap = [(136, 112, 13, 10, "plum"), (150, 111, 12, 9, "gold"), (163, 109, 10, 8, "rose"), (143, 104, 11, 8, "blue"), (156, 103, 9, 7, "teal"),
            (343, 112, 13, 10, "teal"), (329, 111, 12, 9, "red"), (317, 109, 10, 8, "blue"), (336, 104, 11, 8, "gold"), (323, 103, 9, 7, "ivory")]
    for i, (a, b, w, h, c) in enumerate(sorted(heap, key=lambda q: q[1])):
        bundle(cv, a, b, w, h, c, i)
    # 천장의 어둠과 휘장
    for a in (0, 120, 240, 360):
        swag(cv, a, a + 120, 2, 9, 17)
    for a in (120, 240, 360):
        tassel(cv, a, 8, 9)
    for a, y0, drops, big in ((92, 24, (9, 21, 34), False), (138, 18, (14, 27), True), (170, 27, (6, 18), False), (311, 27, (8, 22), False), (346, 18, (12, 26), True), (389, 24, (10, 20, 35), False)):
        hanging(cv, a, y0, drops, big)
    lantern(cv, 112, 38, 16)
    lantern(cv, 368, 38, 16)
    curtain(cv, False)
    curtain(cv, True)
    x, y = mesh(BW, BH)
    # 화면이 높으면 게임이 맨 위의 빛깔을 위로 잇는다. 휘장이 그대로 올라가 보인다
    lay(cv, x * 0, [BLUE[0]], y < 3)

    def near(one: Cv, px: int, py: int) -> None:
        cv.oval(px + 1, py + one.h - 5, one.w - 2, 7, ROCK[1])
        paste_in(cv, one, px, py)
    ps = props()
    near(ps[f"{ID}_scale"], 2, 98)
    near(ps[f"{ID}_desk"], 425, 108)
    near(ps[f"{ID}_lamp1"], 6, 158)
    near(ps[f"{ID}_lamp1"], 450, 158)
    near(ps[f"{ID}_pile"], -2, 194)
    near(ps[f"{ID}_chest"], 440, 206)
    return cv


# ---------------------------------------------------------------- 예시 화면과 검사

PLAN = ["####################", "####################", "####............####", "###..............###", "###..............###", "#.................##",
        "#......####.......##", "#......####.......##", "#.................##", "##...............###", "###......##.....####", "####################", "####################"]
# 몹 그림이 아직 없을 때 대신 세우는 것
MOBS = f"mobs_{ID}.png" if (OUT / f"mobs_{ID}.png").exists() else "mobs_anthill.png"
KING = ("boss_weaselking.png", 128) if (OUT / "boss_weaselking.png").exists() else ("boss_housesnake.png", 128)


def mob(k: int) -> Image.Image:
    rows = Image.open(OUT / MOBS).height // 48
    return cell(MOBS, 0, k % rows, 48, 48)


def demo(ts: dict[str, Cv], ps: dict[str, Cv]) -> Cv:
    ch, cw = len(PLAN), len(PLAN[0])
    cv = Cv(cw * T, ch * T)
    r = rng(7900)
    solid = lambda i, j: not (0 <= i < cw and 0 <= j < ch) or PLAN[j][i] == "#"
    dark = Image.new("RGBA", cv.im.size, (0, 0, 0, 0))
    for j in range(ch):
        for i in range(cw):
            if solid(i, j):
                name = f"base{r.integers(3)}" if not solid(i, j + 1) else f"face{r.integers(3)}" if not solid(i, j + 2) else f"top{r.integers(2)}"
            else:
                name = f"extra{r.integers(2)}" if r.random() < 0.07 else f"floor{r.integers(6)}"
                for hit, box in ((solid(i, j - 1), (T, 5)), (solid(i - 1, j), (2, T))):
                    if hit:
                        dark.paste((24, 16, 16, 82), (i * T, j * T, i * T + box[0], j * T + box[1]))
            cv.paste(ts[f"{ID}_{name}"], i * T, j * T)
    cv.im.alpha_composite(dark)
    put = [(ps[f"{ID}_{n}"].im, i, j) for n, i, j in (
        ("seat", 13.5, 3), ("shelf", 4, 3), ("scale", 8, 3), ("lamp0", 2, 6), ("lamp1", 17, 6), ("desk", 5, 5), ("pile", 3, 9), ("chest", 15, 8),
        ("shelf", 12, 9), ("lamp1", 7, 9), ("pile", 7, 10), ("chest", 2, 8), ("desk", 13, 10))]
    put += [(gate().im, 6, 2), (chest(False).im, 9, 8)]
    put += [(cell("heroes_field.png", 0, k * 3, 48, 48), i, j) for k, (i, j) in enumerate(((9, 4), (9, 5), (4, 7), (9, 9)))]
    put += [(mob(k), i, j) for k, (i, j) in enumerate(((5, 7), (7, 4), (14, 7), (10, 10), (12, 6)))]
    king = cell(KING[0], 0, 0, KING[1], 112)
    put.append((king, 13.5, 4))
    for im, i, j in sorted(put, key=lambda q: q[2]):
        px, py = round(i * T) + 12, j * T + 21
        if im.size == (48, 48):
            shade_oval(cv, px, py, 18, 6)
            py += 3
        elif im is king:
            shade_oval(cv, px, py, 56, 12)
            py += 2
        paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - im.width // 2, py - im.height + 1)
    return cv


def battle(back: Cv, king: int) -> Cv:
    """king이 0보다 작으면 몹 다섯, 아니면 그 모습의 왕"""
    cv = back.copy()
    who = [(cell("heroes_battle.png", 0, k, 64, 64), px, py, 32, 61) for k, (px, py) in enumerate(((190, 150), (198, 212), (128, 134), (136, 194)))]
    if king < 0:
        who += [(mob(k), px, py, 24, 45) for k, (px, py) in enumerate(((280, 150), (272, 212), (336, 136), (332, 178), (376, 220)))]
    else:
        who.append((cell(KING[0], king, 0, KING[1], 112), 318, 196, 68, 110))
    for im, px, py, ox, oy in sorted(who, key=lambda q: q[2]):
        shade_oval(cv, px, py, 60 if oy == 110 else 26, 14 if oy == 110 else 8)
        paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - ox, py - oy)
    return cv


def plain_field(ts: dict[str, Cv]) -> Cv:
    """바닥과 벽 윗면을 넓게 깔아 되풀이되는 무늬가 보이는지 본다"""
    cv, r = Cv(20 * T, 8 * T), rng(7950)
    for j in range(8):
        for i in range(20):
            cv.paste(ts[f"{ID}_top{r.integers(2)}" if i >= 10 else f"{ID}_floor{r.integers(6)}"], i * T, j * T)
    return cv


def gather(out: Path, names: list[str]) -> None:
    """미리보기를 두 줄로 모아 한 장(all.png)에 담는다"""
    ims = [Image.open(out / f"{n}.png") for n in names]
    cols = [ims[0::2], ims[1::2]]
    big = Image.new("RGB", (sum(max(i.width for i in c) + 12 for c in cols), max(sum(i.height + 12 for i in c) for c in cols)), rgba(NIGHT[1])[:3])
    x = 0
    for c in cols:
        y = 0
        for im in c:
            big.paste(im, (x, y))
            y += im.height + 12
        x += max(i.width for i in c) + 12
    big.save(out / "all.png")


SIZES = {"shelf": (54, 58), "scale": (50, 54), "lamp0": (24, 40), "lamp1": (24, 40), "pile": (60, 46), "chest": (42, 34), "desk": (52, 38), "seat": SEAT}


def main() -> None:
    ts, ps, back = tiles(), props(), bg()
    tim, tpos = atlas(ts, width=264, pad=1)
    pim, ppos = atlas(ps, width=160, pad=1)
    if len(sys.argv) > 1:
        out = Path(sys.argv[1])
        preview(tim, out / "tiles.png", 5, bg="#ffffff")
        preview(pim, out / "props.png", 6, bg=ROCK[2])
        preview(back.im, out / "bg.png", 3)
        preview(battle(back, -1).im, out / "battle.png", 3)
        preview(battle(back, 0).im, out / "battle_king.png", 3)
        preview(demo(ts, ps).im, out / "map.png", 3)
        preview(plain_field(ts).im, out / "field.png", 3)
        gather(out, ["map", "battle", "bg", "battle_king", "props", "tiles", "field"])
    want = {f"{ID}_{k}{i}" for k, n in (("top", 2), ("face", 3), ("base", 3), ("floor", 6), ("extra", 2)) for i in range(n)}
    if want != set(ts):
        raise ValueError(f"타일 이름이 규격과 다름 {want ^ set(ts)}")
    for n, c in ts.items():
        if not alpha(c).all() or (c.w, c.h) != (T, T):
            raise ValueError(f"타일 {n}: 빈 픽셀 또는 크기 오류")
    if {n: (c.w, c.h) for n, c in ps.items()} != {f"{ID}_{n}": s for n, s in SIZES.items()}:
        raise ValueError("소품 이름 또는 크기가 규격과 다름")
    for n, c in ps.items():
        ys = np.nonzero(alpha(c).any(1))[0]
        if len(ys) == 0 or c.h - 1 - ys[-1] > 2:
            raise ValueError(f"소품 {n}: 비었거나 아래 여백이 2px 초과")
        if clipped(c):
            raise ValueError(f"소품 {n}: 캔버스 끝에서 잘림")
    if not alpha(back).all() or (back.w, back.h) != (BW, BH):
        raise ValueError(f"bg_{ID}: 빈 픽셀 또는 크기 오류")
    flat_top(back, f"bg_{ID}")
    for im, n in ((tim, "tiles"), (pim, "props"), (back.im, "bg")):
        check(im, f"{n}_{ID}")
    save(tim, f"tiles_{ID}.png", tpos)
    save(pim, f"props_{ID}.png", ppos)
    save(back.im, f"bg_{ID}.png")


if __name__ == "__main__":
    main()
