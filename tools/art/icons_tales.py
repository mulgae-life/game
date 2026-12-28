"""곁 이야기를 마치면 받는 노리개와, 이야기가 있다는 표시의 아이콘(icons4.png).

실행: python3 tools/art/icons_tales.py [--preview 폴더]
"""
from __future__ import annotations

import sys
from collections.abc import Callable, Sequence
from pathlib import Path

import numpy as np

from boss_kit import Big, polar
from icons_new import ramp_legend, small
from mob_kit import WHITE, Pt, Ramp, paint
from pix import INK, PAL, Cv, atlas, off_palette, preview, rgba, save

P = PAL
IV, BRASS, RED, BLUE, ROSE, DIRT = P["ivory"], P["brass"], P["red"], P["blue"], P["rose"], P["dirt"]
STEEL, LEAF, LACQ, PAPER, HAIR, NIGHT = P["steel"], P["leaf"], P["lacquer"], P["paper"], P["hair"], P["night"]
FOX, HEAL, FIRE, ROCK = P["fox"], P["heal"], P["fire"], P["rock"]
WOOD = [LACQ[2], LACQ[3], LACQ[4], FOX[3]]
PALE = [ROCK[3], ROCK[4], ROCK[5], IV[2]]
NUT = [LACQ[3], LACQ[4], FOX[2], FOX[3]]
CUP = [DIRT[0], DIRT[1], DIRT[2], DIRT[3]]


# ---------- 함께 쓰는 붓 ----------

def part(a: Big, pts: Sequence[Pt], rr: Sequence[float], ramp: Ramp, bias: float = 0) -> np.ndarray:
    return a.limb(pts, rr, ramp, sep=INK, full=True, bias=bias)


def blob(a: Big, x: float, y: float, rx: float, ry: float, ramp: Ramp, bias: float = 0) -> np.ndarray:
    return a.ell(x, y, rx, ry, ramp, sep=INK, full=True, bias=bias)


def slab(a: Big, pts: Sequence[Pt], ramp: Ramp, r: float = 4, bias: float = 0) -> np.ndarray:
    return a.puff(a.shape(pts), ramp, r, sep=INK, full=True, bias=bias)


def close(a: Big) -> Cv:
    """칸 가장자리 한 줄을 비우고 외곽선을 두른다"""
    for r in ((0, 0, a.w, 1), (0, a.h - 1, a.w, 1), (0, 0, 1, a.h), (a.w - 1, 0, 1, a.h)):
        a.cv.rect(*r, None)
    return a.outline().cv


# 깍지가 아래, 위, 옆으로 놓인 도토리. 놓인 쪽이 섞여야 벽돌로 보이지 않는다
ACORN = {
    "up": ["...k...", "..khk..", ".khnmk.", "khnnmdk", "knnnmdk", "kkkkkkk", "kCcCcbk", ".kcbbk.", "..kkk.."],
    "down": ["..kkk..", ".kCcck.", "kCcCcbk", "kkkkkkk", "khnnmdk", "khnnmdk", ".knmdk.", "..kdk..", "...k..."],
    "side": ["...kkkkk.", ".kkCkhnkk", "kcCckhnnk", "kcccknnmk", "kbcbknmdk", ".kkbkmdk.", "...kkkk.."],
}
ACORN_C = {"k": INK, "h": FOX[3], "n": FOX[2], "m": LACQ[4], "d": LACQ[3], "C": DIRT[4], "c": DIRT[3], "b": DIRT[1]}


def acorn(cv: Cv, x: int, y: int, way: str = "up", flip: bool = False) -> None:
    """작은 도토리. (x, y)는 왼쪽 위"""
    rows = ACORN[way]
    cv.grid(x, y, [r[::-1] for r in rows] if flip else rows, ACORN_C)


# ---------- 노리개 ----------

def acorntop() -> Cv:
    """도토리 팽이. 비스듬히 서서 돈다"""
    a = Big(24, 24)
    a.pose(17, (11, 21))
    part(a, [(11, 5), (11, 1.6)], [1.2, 1], [DIRT[1], DIRT[3], DIRT[4]])
    m = slab(a, [(4.4, 9), (17.6, 9), (17, 13), (14, 17), (11, 21.4), (8, 17), (5, 13)], NUT, 6, bias=0.04)
    # 팽이채가 감기던 자리의 띠
    for v, c in ((12, BRASS[3]), (13, RED[2])):
        a.line([(3, v), (19, v)], c, m)
    cap = slab(a, [(3, 9.4), (4, 6), (8, 3.8), (14, 3.8), (18, 6), (19, 9.4), (11, 10.6)], CUP, 5, bias=0.08)
    for u, v in ((6, 7), (10, 6), (14, 7), (8, 9), (12, 9), (16, 9)):
        a.line([(u, v), (u + 1, v)], DIRT[0], cap)
    a.pose()
    cv = close(a)
    # 도는 자국
    cv.dots([(2, 18), (3, 19), (4, 20), (5, 20), (20, 17), (19, 18), (18, 19), (17, 20)], IV[3])
    return cv.dots([(6, 21), (7, 21), (16, 21), (15, 21)], IV[2])


def winterstash() -> Cv:
    """겨울 곳간. 도토리가 수북한 짚 둥지에 눈이 앉았다"""
    a = Big(24, 24)
    for x, y, way in ((5, 1, "up"), (11, 1, "up"), (2, 6, "down"), (14, 6, "down"), (8, 6, "down")):
        acorn(a.cv, x, y, way)
    m = slab(a, [(1.6, 13), (5, 14), (12, 15), (19, 14), (22.4, 13), (21, 18), (17, 21.6), (7, 21.6), (3, 18)], PAPER, 5, bias=0.05)
    # 엇갈려 엮은 짚
    for p, q in (((4, 16), (7, 18)), ((9, 16), (12, 18)), ((14, 16), (17, 18)), ((8, 20), (6, 21)), ((13, 20), (11, 21)), ((20, 16), (18, 18))):
        a.line([p, q], DIRT[2], m)
    for pts in ([(1.4, 13.4), (2.6, 12), (5, 13), (6, 14), (5, 15.6), (3, 15)], [(18, 14), (20, 12.4), (22.6, 12.4), (22, 14.4), (20, 15.6)]):
        slab(a, pts, [IV[2], WHITE], 3, bias=0.3)
    return close(a)


def lastcoin() -> Cv:
    """우물 맨 밑의 엽전. 이끼가 끼었다"""
    a = Big(24, 24)
    x, y, r = 11.5, 11.5, 10
    d = np.hypot(a.xx - x, a.yy - y)
    m = d <= r
    lit = -((a.xx - x) + (a.yy - y))
    a._put(m, np.select([(d > r - 1.7) & (lit > 0), d > r - 1.7, (d > r - 2.8) & (lit > 0)], [3, 1, 1], 2), BRASS)
    a.cv.rect(8, 8, 8, 8, BRASS[3]).rect(9, 9, 7, 7, BRASS[1]).rect(9, 9, 6, 6, INK)
    # 네 글자는 도드라진 획 둘씩으로만 적는다
    for q in ((10, 4, 4, 1), (11, 6, 2, 1), (10, 18, 4, 1), (11, 20, 2, 1), (4, 10, 1, 4), (6, 11, 1, 2), (18, 10, 1, 4), (20, 11, 1, 2)):
        a.cv.rect(*q, BRASS[0])
    moss = np.zeros((24, 24), bool)
    for mx, my, mr in ((17.6, 18, 3.6), (13.6, 20.4, 2.2), (20.4, 14, 2.2), (4.4, 5.6, 2.8), (7.6, 3, 1.6)):
        moss |= np.hypot(a.xx - mx, a.yy - my) <= mr
    a.puff(moss & m, [LEAF[1], LEAF[2], LEAF[3], LEAF[4]], 3)
    return close(a)


def samecoins() -> Cv:
    """끈에 꿴 엽전 꾸러미. 옆으로 겹쳐 두께가 보인다"""
    a = Big(24, 24)
    cord = [BLUE[2], BLUE[3], BLUE[4]]
    part(a, [(20, 13), (22, 8), (18, 4), (12, 4), (7, 6), (5, 9)], [0.8] * 6, cord)
    for x in (18.4, 15.4, 12.4, 9.4):
        m = blob(a, x, 14, 4.2, 7.2, [BRASS[1], BRASS[2]], bias=0.2)
        paint(a, m & (np.hypot((a.xx - x) / 3.2, (a.yy - 14) / 6.2) > 1) & (a.yy < 15), BRASS[3])
    f = blob(a, 6.4, 14, 4.2, 7.2, [BRASS[1], BRASS[3]], bias=0.1)
    paint(a, f & (np.hypot((a.xx - 6.4) / 3.2, (a.yy - 14) / 6) <= 1), BRASS[2])
    a.cv.rect(5, 12, 3, 5, INK).rect(8, 12, 1, 5, BRASS[3])
    part(a, [(6, 16), (5.6, 19), (6.6, 22)], [0.8, 0.8, 0.8], cord)
    # 풀리지 않게 묶은 고
    for q in ([(14, 4), (10, 1.6), (9.4, 5.4), (14, 4)], [(14, 4), (18, 1.6), (18.6, 5.4), (14, 4)]):
        part(a, q, [0.7] * 4, cord)
    blob(a, 14, 4, 1.4, 1.4, cord)
    return close(a)


def silkshoe() -> Cv:
    """비단 꽃신 한 짝. 코가 위로 들렸다"""
    a = Big(24, 24)
    a.cv.poly([(3, 14), (6, 20), (21, 20), (21, 14)], IV[3]).rect(6, 20, 15, 1, IV[1])
    m = slab(a, [(2, 3.4), (4.6, 7.4), (8, 10), (12, 9.6), (16, 7.4), (20, 6), (22, 8), (22, 14), (20.6, 17.4), (12, 18), (6, 17), (2.4, 13), (1.4, 8)],
             [ROSE[0], RED[1], RED[2], RED[3]], 5, bias=0.02)
    # 발이 드는 자리와 흰 안감
    a.ell(16.6, 9.6, 5.4, 2.9, [IV[3]], rot=-16, clip=m)
    a.ell(17, 10.2, 4.2, 1.9, [HAIR[1]], rot=-16, clip=m)
    # 코에 댄 금빛 테
    a.line([(2, 4), (3, 7), (6, 10)], BRASS[3], m)
    a.line([(2, 6), (3, 9), (5, 11)], BRASS[2], m)
    # 수놓은 꽃
    a.cv.grid(7, 12, [".pp.pp.", ".ppypp.", "..yyy..", ".ppypp.", ".pp.pp."], {"p": WHITE, "y": BRASS[3]})
    a.cv.dots([(15, 15), (16, 14), (17, 14), (16, 15), (5, 14), (5, 15), (4, 13)], HEAL[2])
    return close(a)


def newstraw() -> Cv:
    """새로 삼은 짚신 한 짝. 붉은 끈을 꿰었다"""
    a = Big(24, 24)
    a.pose(32, (12, 12), (0, 1))
    # 뒤축에서 고를 지은 끈
    for s in (-1, 1):
        part(a, [(12, 3), (12 + s * 3, 0.6), (12 + s * 4, 3), (12, 3)], [0.7] * 4, RED[2:])
    m = slab(a, [(8, 4.4), (12, 2.4), (16, 4.4), (16.4, 10), (18, 16), (16, 20.4), (12, 22), (8, 20.4), (6, 16), (7.6, 10)],
             [BRASS[1], PAPER[1], BRASS[3], FIRE[4]], 4, bias=0.05)
    hole = blob(a, 12, 9.4, 2.9, 4.8, [DIRT[0], DIRT[1]])
    # 앞코를 엮은 결
    for v in (17, 19, 21):
        a.line([(6, v - 1.6), (12, v), (18, v - 1.6)], PAPER[0], m & ~hole)
    for s in (-1, 1):
        a.line([(12 + s * 4, 5), (12 + s * 4.2, 10), (12 + s * 3.4, 14.6)], RED[2], m)
    a.line([(8.6, 14.6), (15.4, 14.6)], RED[2], m)
    a.line([(8.6, 15.4), (15.4, 15.4)], RED[3], m)
    blob(a, 12, 3, 1.4, 1.4, RED[2:])
    return close(a)


BLOOM = [".kkkkk.", "khmkhmk", "kmmhmdk", "kkhyykk", "kmmyydk", "kmdkmdk", ".kkkkk."]
BUD = [".kkk.", "khmmk", "kmymk", "kmmdk", ".kkk."]


def paperflower() -> Cv:
    """어사화. 휘어진 가지에 종이꽃이 달렸다"""
    a = Big(24, 24)
    part(a, [(4.6, 22), (3.6, 14), (6, 7), (12, 3), (18, 5), (20.6, 12), (19, 20.6)], [1.3, 1.1, 1, 1, 1, 0.9, 0.6], LEAF[2:])
    # 가지가 보이게 꽃 사이를 띄운다
    for rows, x, y, c in ((BLOOM, 2, 7, RED[1:]), (BLOOM, 10, 1, [IV[2], IV[3], WHITE]), (BUD, 18, 8, BLUE[2:]), (BUD, 18, 16, RED[1:])):
        a.cv.grid(x, y, rows, {"k": INK, "d": c[0], "m": c[1], "h": c[2], "y": BRASS[3]})
    # 밑동을 감은 종이
    part(a, [(4.4, 19), (4.6, 21.6)], [1.8, 1.8], RED[1:])
    return close(a)


def inkstub() -> Cv:
    """닳아서 몽당이 된 먹. 먹색은 어두운 바탕에 묻히므로 종이와 그 위의 획으로 읽히게 한다"""
    a = Big(24, 24)
    m = a.poly([(1, 5), (19, 2), (22, 18), (4, 22)], PAPER[3], sep=INK, full=True)
    a.line([(4, 21), (22, 17)], PAPER[1], m)
    a.limb([(4.4, 8), (4.8, 13), (8, 17), (13, 17.6), (18.6, 15)], [0.6, 1.3, 1.9, 1.4, 0.4], [HAIR[0]], clip=m)
    a.pose(45, (13.5, 9))
    f = a.poly([(11, 0), (16, 0), (16, 13), (11, 11)], NIGHT[1], sep=INK, full=True)
    a.poly([(17, 1), (18, 1), (18, 14), (17, 14)], NIGHT[0], sep=INK, full=True)
    # 닳아 비스듬한 끝은 젖어 번들거린다
    a.line([(16, 0), (11, 0), (11, 11), (16, 13)], NIGHT[4], f)
    a.line([(13.5, 2), (13.5, 9)], BRASS[3], f)
    a.line([(12.4, 4), (15, 4)], BRASS[3], f)
    return close(a)


def mask(wood: Ramp, rows: Sequence[str], lg: dict[str, str]) -> Cv:
    """양옆에 끈이 달린 나무 탈. rows는 (4, 4)부터 찍는 눈코입"""
    a = Big(24, 24)
    for s in (-1, 1):
        part(a, [(11.5 + s * 8, 9), (11.5 + s * 10, 12), (11.5 + s * 9, 17)], [0.8, 0.8, 0.8], RED[1:3])
    slab(a, [(4, 4), (8, 1.8), (15, 1.8), (19, 4), (19.6, 11), (17.4, 17.6), (11.5, 22), (5.6, 17.6), (3.4, 11)], wood, 6, bias=0.06)
    a.cv.grid(4, 4, rows, {"k": INK, "w": IV[3], **lg})
    return close(a)


def laughmask() -> Cv:
    """웃는 탈"""
    return mask(WOOD, [
        ".ddd........ddd.",
        "ddddd......ddddd",
        "................",
        "..kkk..hh..kkk..",
        ".kkkkk.hh.kkkkk.",
        "kk...kkhhkk...kk",
        ".......hh.......",
        "......hhhd......",
        ".rr...dddd...rr.",
        ".rr..........rr.",
        "..kk........kk..",
        "...kkkkkkkkkk...",
        "...kwwwwwwwwk...",
        "....kkkkkkkk....",
        ".....kkkkkk.....",
    ], {"d": LACQ[1], "h": FOX[3], "r": RED[2]})


def crymask() -> Cv:
    """우는 탈"""
    return mask(PALE, [
        ".....dd..dd.....",
        "...ddd....ddd...",
        ".ddd........ddd.",
        "................",
        "...kk.hh..kk....",
        "..kkk.hh..kkk...",
        ".kkk..hh...kkk..",
        ".kb...hh....kk..",
        "..bb.hhhd.......",
        ".wbb.dddd.......",
        ".bbb............",
        ".bbb..kkkk......",
        "..b..kkkkkk.....",
        "....kk....kk....",
        "....k......k....",
    ], {"d": DIRT[1], "h": IV[3], "b": BLUE[3]})


def bowbell() -> Cv:
    """세배 방울. 색동 고름에 단 방울 하나"""
    a = Big(24, 24)
    wing = ["kkkk.....", "krykkkk..", "krygwbkkk", "krygwbrrk", "krygwbrrk", "krygwbrrk", "krygwbkkk", "krykkkk..", "kkkk....."]
    tail = ["...kkk", "..kwwk", "..kggk", ".kyyk.", ".krrk.", "kbbk..", "kwwk..", ".kk..."]
    lg = {"k": INK, "r": RED[2], "y": BRASS[3], "g": HEAL[1], "w": IV[3], "b": BLUE[3]}
    for rows, x, y in ((tail, 2, 9), (wing, 1, 1)):
        a.cv.grid(x, y, rows, lg)
        a.cv.grid(24 - x - len(rows[0]), y, [r[::-1] for r in rows], lg)
    m = blob(a, 11.5, 16.4, 5.4, 5.4, BRASS, bias=0.05)
    a.line([(4, 16), (19, 16)], BRASS[3], m)
    a.line([(4, 17), (19, 17)], BRASS[0], m)
    a.cv.rect(11, 19, 2, 2, INK).rect(8, 13, 2, 1, WHITE).rect(8, 14, 1, 1, WHITE)
    part(a, [(11.5, 9), (11.5, 11)], [1.2, 1.2], BRASS[1:3])
    blob(a, 11.5, 5.4, 2.6, 2.9, RED[1:])
    return close(a)


def bentnail() -> Cv:
    """콩알처럼 구부러진 쇠못. 씹은 자국이 있다"""
    a = Big(24, 24)
    c = (11, 13.6)

    def curl(turn: Sequence[Pt], rr: Sequence[float], bias: float = 0) -> None:
        part(a, [polar(c, d, r) for d, r in turn], rr, STEEL, bias)

    # 뾰족한 끝이 목 밑으로 파고들어 고리가 닫힌다
    curl([(300, 6.4), (340, 6), (20, 5), (70, 3.4), (120, 2)], [2.2, 2.2, 1.9, 1.4, 0.5])
    curl([(36, 6.8), (75, 6.8), (120, 6.6), (165, 6.6), (210, 6.6), (255, 6.6), (300, 6.4)], [2, 2.2, 2.3, 2.3, 2.3, 2.3, 2.2], 0.05)
    part(a, [(15, 8.4), (18, 5)], [2, 1.7], STEEL, 0.1)
    # 납작한 못대가리
    part(a, [(15.4, 2.6), (20.6, 7.4)], [1.5, 1.5], STEEL[1:], 0.15)
    # 잇자국
    for d in (130, 172, 214):
        x, y = polar(c, d, 7.4)
        a.stamp(x, y, [(0, 0), (1, 0)], STEEL[0])
        a.stamp(x, y + 1, [(0, 0), (1, 0)], STEEL[4])
    return close(a)


def paintbrush() -> Cv:
    """서기의 붓. 끝에 물감 세 색이 묻었다"""
    a = Big(24, 24)
    part(a, [(12, 11), (21, 2)], [1.6, 1.4], [DIRT[1], DIRT[3], DIRT[4], DIRT[5]])
    # 대나무 마디
    for x, y in ((18, 5), (15, 8)):
        a.line([(x - 1, y - 1), (x + 1, y + 1)], DIRT[1])
    part(a, [(10.4, 12.6), (12, 11)], [2.4, 2.2], BRASS[1:])
    pts, rr = [(10, 13), (7, 16), (2.6, 20.6)], [2.8, 3.6, 0.6]
    m = part(a, pts, rr, IV[1:])
    s = a.yy - a.xx
    for lo, hi, ramp in ((5, 8, RED[1:]), (8, 11, BRASS[1:]), (11, 99, BLUE[1:4])):
        a.limb(pts, rr, ramp, clip=m & (s > lo) & (s <= hi))
    # 떨어진 물감
    for x, y, c in ((12, 20, RED[2]), (16, 18, BRASS[3]), (17, 21, BLUE[3])):
        blob(a, x, y, 1.3, 1.1, [c])
    return close(a)


CHARMS: dict[str, Callable[[], Cv]] = {
    "acorntop": acorntop, "winterstash": winterstash, "lastcoin": lastcoin, "samecoins": samecoins, "silkshoe": silkshoe,
    "newstraw": newstraw, "paperflower": paperflower, "inkstub": inkstub, "laughmask": laughmask, "crymask": crymask,
    "bowbell": bowbell, "bentnail": bentnail, "paintbrush": paintbrush,
}
TINY = {
    # 점 셋을 담은 말풍선
    "ui_tale": ([
        ".33333333.",
        "3333333332",
        "3333333332",
        "3##3##3##2",
        "3##3##3##2",
        "3333333332",
        "3333333332",
        ".22332222.",
        "..332.....",
        "..32......",
    ], ramp_legend(PAPER)),
}


# ---------- 내보내기 ----------

def check(name: str, c: Cv, size: int) -> None:
    assert (c.w, c.h) == (size, size), f"{name}: 크기 {c.w}x{c.h}"
    assert not (bad := off_palette(c.im)), f"{name}: 공용 색이 아니다 {bad}"
    px = np.array(c.im)
    assert set(np.unique(px[:, :, 3])) <= {0, 255}, f"{name}: 반투명 픽셀"
    edge = np.concatenate([px[0], px[-1], px[:, 0], px[:, -1]])
    assert not ((edge[:, 3] > 0) & (edge != rgba(INK)).any(-1)).any(), f"{name}: 가장자리에서 잘렸다"


def main() -> None:
    items = {f"ch_{n}": draw() for n, draw in CHARMS.items()}
    tiny = {n: small(rows, lg) for n, (rows, lg) in TINY.items()}
    for n, c in items.items():
        check(n, c, 24)
    for n, c in tiny.items():
        check(n, c, 12)
    im, pos = atlas({**items, **tiny}, 124)
    if "--preview" in sys.argv:
        out = Path(sys.argv[sys.argv.index("--preview") + 1])
        for bg in ("#4c5c2c", "#2c2420", "#d8c090"):
            preview(im, out / f"icons4_{bg[1:]}.png", 8, bg)
    save(im, "icons4.png", pos)


if __name__ == "__main__":
    main()
