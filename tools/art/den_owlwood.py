"""올빼미 숲의 몹 넷(올빼미, 소쩍새, 삵, 날다람쥐)과 왕 수리부엉이, 노리개.

실행: python3 tools/art/den_owlwood.py [--preview 폴더]
결과: public/assets/mobs_owlwood.png/json(48x48, 다섯 칸씩 네 줄), boss_eagleowl.png/json(144x128, 일곱 칸)
모두 왼쪽을 본다. 발바닥 외곽선은 몹 y=45, 왕 y=125. 날다람쥐는 떠 있다.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Callable, Sequence

import numpy as np
from PIL import Image

from boss_kit import Big, finish, plug, polar
from mob_kit import WHITE, Pt, Ramp, along, face, paint
from pix import INK, PAL, Cv, off_palette, rgba, save, sheet

P = PAL
DIRT, PAPER, IV, BRASS, ROCK = P["dirt"], P["paper"], P["ivory"], P["brass"], P["rock"]
RED, ROSE, NIGHT, STEEL, TEAL = P["red"], P["rose"], P["night"], P["steel"], P["teal"]
FOX, LACQ, BLUE, HAIR, FIRE = P["fox"], P["lacquer"], P["blue"], P["hair"], P["fire"]
LEAF, PURPLE, VOID = P["leaf"], P["purple"], P["void"]

FW = FH = 48
FOOT = 45  # 발바닥 외곽선이 놓이는 줄
MOB_COLS = 5


# ================================================================ 함께 쓰는 붓
def mix(p: Pt, q: Pt, k: float) -> Pt:
    return (p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k)


def over(a: Big, draw: Callable[[Big], object]) -> None:
    """다 그린 그림 위에 따로 외곽선을 두른 조각을 얹는다"""
    c = Big(a.w, a.h)
    draw(c)
    a.cv.paste(c.outline().cv, 0, 0)


def streak(a: Big, lines: Sequence[Sequence[Pt]], c: str = WHITE) -> None:
    for ln in lines:
        a.line(ln, c)


def plume(a: Big, x: float, y: float, deg: float, ln: float, ramp: Ramp, w: float = 1.6) -> None:
    """흩날리는 깃 하나"""
    over(a, lambda c: c.limb([(x, y), polar((x, y), deg + 10, ln * 0.55), polar((x, y), deg, ln)], [0.8, w, 0.6], ramp))


def quarter(rows: Sequence[str]) -> list[str]:
    """글자 지도를 왼쪽으로 90도 눕힌다"""
    n = max(map(len, rows))
    full = [r.ljust(n, ".") for r in rows]
    return ["".join(r[n - 1 - i] for r in full) for i in range(n)]


def toes(a: Big, x: float, y: float, ramp: Ramp, spread: Sequence[Pt] = ((-3.6, 0.6), (-0.6, 1), (2.6, 0.6)), r: float = 1.3) -> None:
    for dx, dy in spread:
        a.limb([(x, y), (x + dx, y + dy)], [r, r * 0.8], ramp, sep=INK, full=True)


# ================================================================ 올빼미
COAT = [DIRT[1], DIRT[2], DIRT[3], DIRT[5]]
COAT_FAR = [DIRT[0], DIRT[1], DIRT[2]]
DISC = [PAPER[1], PAPER[3], IV[3]]
GOLD = [BRASS[0], BRASS[1], BRASS[2], BRASS[3]]
SASH = [BLUE[1], BLUE[2], BLUE[3]]
WOOD = [LACQ[2], LACQ[4], FOX[3]]
CLAW = [BRASS[1], BRASS[2], BRASS[3]]

OWL = [
    "...........yyyyy..",
    "..kkkk....yYwwwoy.",
    ".kkkkkk..yYwwwwwoy",
    ".kwkkwk..ywwkkkwwy",
    ".kwkkwkB.ywwkskwwy",
    ".kwwwwkBbywwkkkwwy",
    "..kkkkBBbboywwwwy.",
    "......kBbk.ooooo..",
    ".......kk.........",
]
OWL_BLINK = [
    "...........yyyyy..",
    "..........yYwwwoy.",
    ".kkkkkk..yYwwwwwoy",
    ".kkkkkk..ywwwwwwwy",
    ".kddddkB.ykkkkkkky",
    "..kkkkkBbywwwwwwwy",
    "......BBbboywwwwy.",
    "......kBbk.ooooo..",
    ".......kk.........",
]
OWL_PEER = [
    "..........yyyyyyy...",
    ".........yYYwwwwwy..",
    "........yYwwwwwwwoy.",
    "k....k..yYwkkkkkwwoy",
    ".kkkk...ywwkkkkkwwoy",
    ".......Bywwkkskkwwoy",
    "......BBywwkkkkkwwoy",
    "......BBbywwwwwwwoy.",
    "......kBbkoywwwwoy..",
    ".......kk..ooooo....",
]
OWL_MAD = [
    "kk.........yyyyy..",
    ".kkkk....ykkwwwoy.",
    ".kkkkkk..ywwkkkkoy",
    ".kwwkwk..ywwwkkwwy",
    ".kwkkwkB.ywwkkkwwy",
    "..kkkkBBbywwwwwwwy",
    "....kBBBbkoywwwwy.",
    "....kBrrBbkooooo..",
    "....kkrrrbk.......",
    ".....kBBbk........",
    "......kkk.........",
]
OWL_HURT = [
    ".kkkk......kkkkk..",
    "kwwwwk....kwwwwwk.",
    "kwkwwkk..kwwkkwwwk",
    "kwwkwwk..kwkwwkwwk",
    "kwkwwwkBBkwkwkwkwk",
    "kwwwwkBBbkwwwkwwwk",
    ".kkkkBBBbbkwwwwwk.",
    "............kkk...",
]
OWL_C = {
    "k": INK, "w": WHITE, "y": BRASS[2], "Y": BRASS[3], "o": BRASS[1], "B": BRASS[3], "b": BRASS[1], "d": PAPER[1], "s": STEEL[4], "r": RED[2],
}


def flecks(a: Big, m: np.ndarray, spots: Sequence[Pt], c: str, tall: bool = True) -> None:
    """가슴과 등의 깃 무늬"""
    for x, y in spots:
        a.line([(x, y), (x, y + 1)] if tall else [(x, y), (x + 1, y)], c, m)


def clapper(a: Big, x: float, y: float, rot: float = 0, ln: float = 6) -> None:
    """딱따기 한 짝. (x, y)는 가운데"""
    a.pose(rot, (0, 0), (x, y))
    m = a.poly([(-1.6, -ln), (1.8, -ln), (1.8, ln), (-1.6, ln)], WOOD[1], sep=INK, full=True)
    a.line([(-1.6, -ln), (-1.6, ln)], WOOD[2], m)
    a.line([(1.8, -ln), (1.8, ln)], WOOD[0], m)
    a.pose()


def owl_head(a: Big, x: float, y: float, eyes: Sequence[str], rot: float = 0, at: Pt = (-2, 1)) -> None:
    """귀깃 없는 둥근 머리. (x, y)는 머리 가운데"""
    a.pose(rot, (x, y))
    m = a.ell(x, y, 13, 11.6, COAT, sep=INK, full=True, bias=0.05)
    for dx, dy in ((-3, -10), (1, -9), (5, -9), (8, -6), (10, -2), (10, 3), (4, -10), (-7, -8)):
        a.px([(x + dx, y + dy)], IV[3])
    # 두 눈을 둥글게 두른 얼굴판. 가운데가 부리 위에서 갈라진다
    d = a.ell(x - 7, y + 1.6, 5.6, 7.6, [DIRT[0]], clip=m) | a.ell(x + 3.4, y + 1.4, 8, 8.4, [DIRT[0]], clip=m)
    a.ell(x - 7, y + 1.6, 4.8, 6.8, DISC, clip=d, bias=0.2)
    a.ell(x + 3.4, y + 1.4, 7.2, 7.6, DISC, clip=d, bias=0.2)
    a.ell(x - 3, y + 5, 4.6, 4, DISC, clip=d, bias=0.2)
    a.pose()
    ex, ey = x + at[0], y + at[1]
    face(a, ex, ey, eyes, OWL_C)


def owl_body(a: Big, top: Pt, low: Pt) -> None:
    """가슴에 세로 무늬가 진 통통한 몸과 어깨띠"""
    m = a.limb([top, low], [10.4, 10], COAT, sep=INK, full=True)
    dx, dy = low[0] - top[0], low[1] - top[1]
    b = a.limb([(top[0] - 3, top[1] + 1), (low[0] - 2.4, low[1])], [7.4, 7.4], DISC, clip=m, bias=0.1)
    x, y = top
    flecks(a, b, [(x - 7, y + 4), (x - 3, y + 6), (x + 1, y + 3), (x - 6, y + 9), (x - 2, y + 11), (x + 2, y + 9), (x - 7, y + 14), (x + 1, y + 15), (x - 4, y + 16)], DIRT[3])
    s = a.limb([(x + 9, y - 2), (x + 1, y + 6), (x - 8 + dx, y + dy + 4)], [2.2, 2.2, 2.2], SASH, clip=m, sep=INK, full=True)
    a.line([(x + 9, y - 2), (x + 1, y + 6), (x - 8 + dx, y + dy + 4)], BLUE[4], s)
    # 순찰대 놋쇠 표
    a.ell(x + 1.4, y + 6, 2.6, 2.6, GOLD[1:], sep=INK, full=True)
    a.px([(x + 1.4, y + 6)], RED[2])


def owl_arm(a: Big, pts: Sequence[Pt], far: bool = False) -> None:
    """팔처럼 굽힌 날개. 아래로 깃이 늘어진다"""
    c = COAT_FAR if far else COAT
    s, e, h = pts
    for k, (dx, dy) in zip((0.25, 0.7), ((3, 7), (2, 6.4))):
        p = mix(s, e, k)
        a.limb([p, (p[0] + dx, p[1] + dy)], [2.4, 0.9], c, sep=INK, full=True)
    a.limb(pts, [3.8, 3, 2], c, sep=INK, full=True)
    a.ell(h[0], h[1], 1.9, 1.9, c, sep=INK, full=True)


def pinions(a: Big, root: Pt, wrist: Pt, tips: Sequence[Pt], ramp: Ramp, bar: str, r: float = 2) -> None:
    """편 날개. tips는 앞깃부터"""
    n = len(tips)
    row = [(mix(wrist, root, max(0, i - 1) / n), t) for i, t in enumerate(tips)]
    for p, t in reversed(row):
        m = a.limb([p, mix(p, t, 0.6), t], [r, r, 0.9], ramp, sep=INK, full=True)
        x, y = a.at(*mix(p, t, 0.78))
        paint(a, m & (np.hypot(a.xx - x, a.yy - y) < 1.2), bar)
    a.limb([root, wrist], [r * 1.9, r * 1.4], ramp, sep=ramp[0])


def owl(f: int) -> Big:
    a = Big(FW, FH)
    if f in (0, 1):
        b = f
        a.limb([(31, 36), (38, 42)], [3.4, 2.2], COAT_FAR, sep=INK, full=True)
        toes(a, 20, 43, CLAW)
        toes(a, 29, 43, CLAW)
        owl_arm(a, [(16, 27 + b), (11, 32 + b), (6 + b, 31 + b)], True)
        clapper(a, 4.6 + b * 1.4, 28 + b, -8 + b * 8)
        owl_body(a, (24, 27 + b), (24, 33))
        clapper(a, 11.6 - b, 28 + b, 10 - b * 10)
        a.limb([(5 + b, 35 + b), (8, 38), (11 - b, 35 + b)], [0.7] * 3, [RED[2]], sep=INK, full=True)
        # 어깨띠가 보이도록 가까운 날개는 배 아래로 돌린다
        a.limb([(34, 28 + b), (32, 36 + b), (22, 38 + b), (13, 34 + b)], [2.8, 2.8, 2.3, 1.8], COAT, sep=INK, full=True)
        owl_head(a, 22, 15 + b, OWL_BLINK if b else OWL)
    elif f == 2:
        # 몸은 그대로 두고 고개만 옆으로 꺾는다
        a.limb([(33, 36), (40, 42)], [3.4, 2.2], COAT_FAR, sep=INK, full=True)
        toes(a, 23, 43, CLAW)
        toes(a, 32, 43, CLAW)
        owl_body(a, (27, 28), (27, 33))
        owl_arm(a, [(35, 27), (41, 31), (41, 34)])
        # 딱따기는 소리 나지 않게 한 손에 모아 쥔다
        clapper(a, 38.6, 37, 14, 5.6)
        clapper(a, 43, 36.6, -12, 5.6)
        a.ell(41, 33.4, 2.8, 2.2, COAT, sep=INK, full=True)
        owl_head(a, 21, 19, quarter(OWL_PEER), -90, (-1, 1))
        # 턱을 괸 날개
        a.limb([(20, 37), (11, 39), (13, 33)], [2.8, 2.4, 1.8], COAT_FAR, sep=INK, full=True)
    elif f == 3:
        pinions(a, (22, 24), (13, 17), [(9, 2), (4, 5), (2, 11), (2, 17), (4, 23), (9, 27)], COAT_FAR, DIRT[3], 2.4)
        a.limb([(33, 31), (42, 35)], [3.4, 2.4], COAT_FAR, sep=INK, full=True)
        a.limb([(30, 33), (33, 42)], [3.4, 1.6], COAT, sep=INK, full=True)
        toes(a, 33, 43, CLAW)
        owl_body(a, (25, 24), (28, 29))
        a.limb([(21, 33), (12, 36)], [4, 2.4], COAT, sep=INK, full=True)
        toes(a, 11, 36, CLAW, ((-6, -3), (-7, 0.6), (-4, 4)), 1.6)
        pinions(a, (31, 24), (37, 16), [(36, 2), (42, 3), (46, 9), (46, 16), (45, 23), (41, 28)], COAT, DIRT[1], 2.4)
        owl_head(a, 23, 16, OWL_MAD)
    else:
        a.limb([(33, 36), (41, 39)], [3.4, 2.2], COAT_FAR, sep=INK, full=True)
        toes(a, 31, 43, CLAW)
        a.limb([(20, 36), (14, 40)], [2.4, 1.4], CLAW, sep=INK, full=True)
        toes(a, 13, 40, CLAW, ((-3, -2), (-3.4, 1), (-1, 3)))
        owl_arm(a, [(20, 26), (12, 32), (6, 29)], True)
        owl_body(a, (28, 28), (28, 33))
        owl_arm(a, [(36, 27), (42, 27), (44, 21)])
        owl_head(a, 27, 16, OWL_HURT, 8)
        # 제 딱따기에 부리를 집혔다
        clapper(a, 17, 21, 74, 6)
        clapper(a, 16, 26, 84, 6)
    plug(a, 3)
    a = finish(a, FOOT)
    if f == 1:
        streak(a, [[(8, 17), (8, 19)], [(3, 18), (4, 20)]], BRASS[3])
    if f == 3:
        streak(a, [[(1, 29), (3, 31)], [(1, 42), (4, 40)]])
    if f == 4:
        # 튕겨 나간 외알 돋보기와 끊어진 줄
        over(a, lambda c: (c.ell(7, 8, 4.4, 4.4, GOLD[1:]), c.ell(7, 8, 3, 3, [STEEL[3]]), c.line([(5, 9), (8, 6)], WHITE), c.line([(6, 10), (9, 7)], WHITE)))
        a.cv.dots([(10, 13), (11, 14), (11, 16), (10, 17), (11, 18)], BRASS[2])
        plume(a, 42, 8, 60, 5, COAT)
    return a


# ================================================================ 소쩍새
RUST = [LACQ[1], LACQ[3], LACQ[4], FOX[3]]
RUST_FAR = [LACQ[0], LACQ[1], LACQ[3]]
CREAM = [FOX[3], PAPER[3], IV[3]]
IRON = [HAIR[0], STEEL[0], STEEL[1], STEEL[3]]

# 눈썹이 처진 배고픈 눈
SCOPS = [
    "...kk......kk...",
    ".kk..........kk.",
    "..eee.....eeee..",
    ".eyyye...eyyyye.",
    "eykkkye.eykkkkye",
    "eykwkyekeykwkkye",
    "eykkkykBkykkkkye",
    ".eyyykBBbkyyyye.",
    "..eeekBBbkeeee..",
    ".cc..kBbbk...cc.",
    "......kbk.......",
]
SCOPS_BLINK = [
    "...kk......kk...",
    ".kk..........kk.",
    "................",
    "..eee.....eeee..",
    ".eddde...edddde.",
    "eddddddkedddddde",
    "eykkkykBkykkkkye",
    ".eyyykBBbkyyyye.",
    "..eeekBBbkeeee..",
    ".cc..kBbbk...cc.",
    "......kbk.......",
]
SCOPS_YUM = [
    "................",
    "..kkk.....kkkk..",
    ".kdddk...kddddk.",
    "k.....k.k......k",
    ".......Bk.......",
    "..ccc.BBb..ccc..",
    "..ccc.kkk..ccc..",
]
SCOPS_MAD = [
    "kk............kk",
    ".kkkk......kkkk.",
    "eykkkkk..kkkkkye",
    "eykwkye.eykwkkye",
    ".ekkkykBkykkkke.",
    "..eeekBBBkeeee..",
    "....kBBBBbk.....",
    "....kBrrrbk.....",
    ".....krrbk......",
    "......kkk.......",
]
SCOPS_CRY = [
    "..t..kkkkkk..t..",
    "..t.kByyyyBk.t..",
    ".tt.kBrrrrBk.tt.",
    ".t..krRRRRrk..t.",
    "....krRRRRrk....",
    ".....kByyBk.....",
    "......kkkk......",
]
SCOPS_C = {"k": INK, "w": WHITE, "e": LACQ[1], "y": BRASS[3], "d": LACQ[4], "B": BRASS[2], "b": BRASS[1], "c": RED[3], "r": RED[0], "R": ROSE[2], "t": BLUE[4]}


def cauldron(a: Big, x: float, y: float, rot: float = 0, k: float = 1.0) -> None:
    """뚜껑 없는 작은 무쇠솥. (x, y)는 솥 바닥. 속이 비었음이 보이게 아가리를 연다"""
    a.pose(rot, (0, 0), (x, y))
    # 둥근 밑이 보여야 모자로 읽히지 않는다
    m = a.puff(a.shape([(-6.4 * k, -10 * k), (-8 * k, -6 * k), (-6.6 * k, -2 * k), (-3 * k, 0.4), (3 * k, 0.4), (6.6 * k, -2 * k), (8 * k, -6 * k), (6.4 * k, -10 * k)]), IRON, 5, sep=INK, full=True)
    a.line([(-5.4 * k, -4.4 * k), (-4.4 * k, -2.6 * k)], STEEL[4], m)
    a.limb([(-10 * k, -6.4 * k), (0, -5.6 * k), (10 * k, -6.4 * k)], [1.2, 1.3, 1.2], [STEEL[0], STEEL[1], STEEL[2]], sep=INK, full=True)
    a.ell(0, -10 * k, 6.8 * k, 2.8 * k, [STEEL[1], STEEL[2], STEEL[3]], sep=INK, full=True)
    a.ell(0, -9.8 * k, 5.2 * k, 1.8 * k, [INK])
    # 바닥에 남은 밥풀 몇 알
    a.px([(-2, -10 * k), (1, -9 * k), (3, -10 * k)], WHITE)
    # 솥전 양쪽의 손잡이
    for s in (-1, 1):
        a.limb([(s * 9 * k, -6 * k), (s * 11 * k, -8.6 * k), (s * 8.6 * k, -9.4 * k)], [0.8, 0.8, 0.8], [STEEL[2]], sep=INK, full=True)
    a.pose()


def ladle(a: Big, hand: Pt, bowl: Pt, r: float = 4.6, back: float = 6, up: bool = True) -> None:
    """큰 놋국자. back은 손 뒤로 남는 자루 길이"""
    ln = math.hypot(bowl[0] - hand[0], bowl[1] - hand[1]) or 1
    ux, uy = (bowl[0] - hand[0]) / ln, (bowl[1] - hand[1]) / ln
    a.limb([(hand[0] - ux * back, hand[1] - uy * back), bowl], [1, 1], [BRASS[1], BRASS[2]], sep=INK, full=True)
    a.ell(bowl[0], bowl[1], r, r * 0.86, GOLD, sep=INK, full=True)
    if up:
        a.ell(bowl[0] - 0.4, bowl[1] - 1.2, r * 0.7, r * 0.42, [BRASS[0]])


def scops_head(a: Big, x: float, y: float, eyes: Sequence[str], rot: float = 0, pot: tuple[float, float, float] = (0.6, -5.4, 0), low: Pt = (-1, 1)) -> None:
    """솥 밑으로 귀깃이 삐져나온 작은 머리"""
    a.pose(rot, (x, y))
    for s, tip in ((-1, (x - 12.6, y - 7)), (1, (x + 13, y - 7.6))):
        a.limb([(x + s * 6, y - 2), mix((x + s * 6, y - 3), tip, 0.6), tip], [3.2, 2.2, 0.6], RUST if s > 0 else RUST_FAR, sep=INK, full=True)
    m = a.ell(x, y, 9.8, 8, RUST, sep=INK, full=True)
    # 두 눈을 따로 두른 짙은 테. 이마까지 희면 여우로 보인다
    for cx, rx, ry in ((-6, 5, 5.6), (4, 6, 6)):
        d = a.ell(x + cx, y + 2, rx, ry, [LACQ[0]], clip=m)
        a.ell(x + cx, y + 2, rx - 1, ry - 1, CREAM, clip=d, bias=0.12)
    a.pose()
    if pot[1] < -4:
        cauldron(a, x + pot[0], y + pot[1], pot[2] + rot)
        face(a, x + low[0], y + low[1], eyes, SCOPS_C)
    else:
        # 솥이 눈까지 내려와 부리만 보인다
        cauldron(a, x + pot[0], y + pot[1], pot[2] + rot, 1.36)
        face(a, x + low[0], y + low[1], eyes, SCOPS_C)


def scops_body(a: Big, top: Pt, low: Pt) -> None:
    """배가 홀쭉해 갈비가 비치는 몸"""
    pts = [top, mix(top, low, 0.55), low]
    m = a.limb(pts, [6.6, 4.8, 5.2], RUST, sep=INK, full=True)
    b = a.limb([(p[0] - 1.6, p[1]) for p in pts], [4.6, 3, 3.4], CREAM, clip=m)
    x, y = mix(top, low, 0.4)
    for k in (0, 2.4):
        a.line([(x - 4, y + k), (x + 0.6, y + k + 0.4)], LACQ[4], b)
    # 허리띠를 바짝 졸랐다
    x, y = mix(top, low, 0.72)
    a.limb([(x - 4.4, y), (x, y + 0.8), (x + 4.4, y)], [1.2] * 3, TEAL[1:3], sep=INK, full=True)
    a.limb([(x + 4, y), (x + 7, y + 3)], [0.9, 0.9], TEAL[1:3], sep=INK, full=True)


def scops_arm(a: Big, pts: Sequence[Pt], far: bool = False) -> None:
    c = RUST_FAR if far else RUST
    p = pts[1]
    a.limb([mix(pts[0], p, 0.5), (p[0] + 1.6, p[1] + 5)], [2, 0.8], c, sep=INK, full=True)
    a.limb(pts, [2.8, 2.3, 1.7], c, sep=INK, full=True)


def scops(f: int) -> Big:
    a = Big(FW, FH)
    if f in (0, 1):
        b = f
        a.limb([(28, 38), (34, 43)], [2.4, 1.2], RUST_FAR, sep=INK, full=True)
        toes(a, 21, 43.4, CLAW, ((-3, 0.4), (2, 0.4)), 1.1)
        toes(a, 27, 43.4, CLAW, ((-2.4, 0.4), (2.6, 0.4)), 1.1)
        ladle(a, (11, 35 + b), (8, 19 + b), 5.4, 6)
        scops_arm(a, [(19, 32 + b), (15, 36 + b), (11, 34 + b)], True)
        scops_body(a, (24, 32 + b), (24, 39))
        # 홀쭉한 허리가 보이게 팔을 몸에서 떼어 허리에 얹는다
        a.limb([(29, 31 + b), (36, 34 + b), (30, 38.4)], [2.4, 2, 1.5], RUST, sep=INK, full=True)
        scops_head(a, 24, 25 + b, SCOPS_BLINK if b else SCOPS)
    elif f == 2:
        a.limb([(30, 38), (37, 42)], [2.4, 1.2], RUST_FAR, sep=INK, full=True)
        toes(a, 23, 43.4, CLAW, ((-3, 0.4), (2, 0.4)), 1.1)
        toes(a, 30, 43.4, CLAW, ((-2.4, 0.4), (2.6, 0.4)), 1.1)
        scops_body(a, (27, 33), (27, 39))
        scops_head(a, 26, 25, SCOPS_YUM, 0, (1, -5.4, 6))
        ladle(a, (14, 38), (11, 27), 5.6, 5)
        # 국자를 핥는 혀
        a.limb([(23, 31), (18, 32), (14, 29)], [1.6, 1.7, 1.5], [ROSE[1], ROSE[2]], sep=INK, full=True)
        scops_arm(a, [(23, 35), (18, 39), (14, 37)], True)
        scops_arm(a, [(33, 32), (36, 37), (30, 38)])
    elif f == 3:
        a.limb([(35, 32), (43, 34)], [2.6, 1.2], RUST_FAR, sep=INK, full=True)
        a.limb([(33, 34), (39, 41)], [2.6, 1.2], CLAW, sep=INK, full=True)
        toes(a, 40, 42, CLAW, ((-2.6, 1.6), (2.4, 1.2)), 1.1)
        a.limb([(29, 36), (24, 42)], [2.6, 1.2], CLAW, sep=INK, full=True)
        toes(a, 23, 43.4, CLAW, ((-3, 0.4), (2, 0.4)), 1.1)
        scops_body(a, (27, 29), (33, 34))
        ladle(a, (19, 33), (7, 37), 6.4, 9)
        scops_arm(a, [(23, 31), (20, 35), (17, 34)], True)
        scops_arm(a, [(32, 28), (30, 34), (24, 32)])
        scops_head(a, 24, 21, SCOPS_MAD, -6, (0.4, -5.4, -4))
    else:
        a.limb([(30, 38), (37, 41)], [2.4, 1.2], RUST_FAR, sep=INK, full=True)
        toes(a, 29, 43.4, CLAW, ((-2.4, 0.4), (2.6, 0.4)), 1.1)
        a.limb([(24, 39), (18, 41)], [1.4, 1.2], CLAW, sep=INK, full=True)
        toes(a, 17, 41, CLAW, ((-2.4, -2), (-2.6, 1.4)), 1.1)
        scops_body(a, (26, 33), (28, 39))
        scops_arm(a, [(21, 33), (14, 32), (9, 27)], True)
        scops_arm(a, [(32, 32), (38, 31), (42, 26)])
        scops_head(a, 25, 26, SCOPS_CRY, 4, (0, 1.4, 0), (-1, 5.6))
    plug(a, 3)
    a = finish(a, FOOT)
    if f == 2:
        a.cv.dots([(7, 34), (7, 35), (6, 36), (7, 36)], BLUE[4])
        streak(a, [[(3, 20), (5, 22)], [(10, 17), (10, 19)]], BRASS[3])
    if f == 3:
        streak(a, [[(2, 24), (1, 29), (1, 33)], [(6, 25), (5, 28)]], BRASS[3])
    if f == 4:
        over(a, lambda c: ladle(c, (7, 16), (4.6, 8), 3.6, 4))
        streak(a, [[(19, 10), (17, 7)], [(27, 9), (27, 6)], [(35, 11), (38, 8)]], BRASS[3])
    return a


# ================================================================ 삵
SAND = [DIRT[1], DIRT[3], DIRT[4], DIRT[5]]
SAND_FAR = [DIRT[0], DIRT[2], DIRT[3]]
MUZZLE = [PAPER[2], IV[3], WHITE]
GREEN = [LEAF[1], LEAF[2], LEAF[3], LEAF[4]]
DEEP = [LEAF[0], LEAF[1], LEAF[2]]
AUTUMN = [LACQ[2], LACQ[4], FOX[2]]

# 이마의 흰 두 줄이 눈썹처럼 내려온다
CAT = [
    ".......WddW.......",
    "..d...WWddWW...d..",
    "..d...Wd..dW...d..",
    ".kkkkkWd..dWkkkkk.",
    "kyyyyykWddWkyyyyyk",
    "kyykkykWnnWkykkyyk",
    ".kykkkWnnnnWkkkyk.",
    "..kkkWWWkkWWWkkk..",
    "....WWkWWWWkWW....",
    ".....WWkkkkWW.....",
]
CAT_SIDE = [
    ".......WddW.......",
    "..d...WWddWW...d..",
    "..d...Wd..dW...d..",
    ".kkkkkWd..dWkkkkk.",
    "kyyyyykWddWkyyyyyk",
    "kkkyyykWnnWkkkyyyk",
    ".kkyykWnnnnWkkyyk.",
    "..kkkWWWkkWWWkkk..",
    "....WWWWkkWWWW....",
    "......WWWWWW......",
]
CAT_MEAN = [
    "kk.....WddW.....kk",
    ".kkk..WWddWW..kkk.",
    ".kkkkkWd..dWkkkkk.",
    ".kyykkkd..dkkkyyk.",
    "..kykkkWddWkkkyk..",
    "...kkkWWnnWWkkk...",
    "....WWWWkkWWWW....",
    "...WkkkkkkkkkkW...",
    "...WkwkwkkwkwkW...",
    "....WkkkkkkkkW....",
]
CAT_ROAR = [
    "kk.....WddW.....kk",
    ".kkk..WWddWW..kkk.",
    ".kkkkkWd..dWkkkkk.",
    ".kyykkkd..dkkkyyk.",
    "..kykkkWddWkkkyk..",
    "...kkkWWnnWWkkk...",
    "...WWkkkkkkkkWW...",
    "...WkwwrrrrwwkW...",
    "...WkwrrrrrrwkW...",
    "....kwrRRRRrwk....",
    "....WkkRRRRkkW....",
    "......kkkkkk......",
]
CAT_OUCH = [
    ".......WddW.......",
    ".kkkk.WWddWW.kkkk.",
    "kwwwwkWd..dWkwwwwk",
    "kwwkwkWd..dWkwkwwk",
    "kwwwwkWWddWWkwwwwk",
    ".kkkkWWWnnWWWkkkk.",
    "..ccWWWWkkWWWWcc..",
    "....WWkkkkkkWW....",
    ".....WkRRRRkW.....",
    "......kkkkkk......",
]
CAT_C = {"k": INK, "y": BRASS[3], "W": IV[3], "d": DIRT[0], "n": ROSE[1], "w": WHITE, "r": RED[0], "R": ROSE[2], "c": RED[3]}


def leaf(a: Big, x: float, y: float, deg: float, ln: float, ramp: Ramp, w: float = 2.6) -> None:
    """잎 하나. (x, y)는 잎자루"""
    m = a.limb([(x, y), polar((x, y), deg, ln * 0.42), polar((x, y), deg, ln)], [0.8, w, 0.6], ramp, sep=INK, full=True)
    a.line([(x, y), polar((x, y), deg, ln * 0.74)], ramp[0], m)


def thicket(a: Big, cx: float, cy: float, rx: float, ry: float, seed: int, gap: tuple[float, float, float, float] | None = None, lift: float = 0) -> None:
    """잎더미. 바깥에서 안으로 겹쳐 덮는다. gap은 얼굴이 드러날 구멍(가운데와 반지름)"""
    rng = np.random.default_rng(seed)
    for ring, n in ((1.0, 13), (0.66, 9), (0.3, 5)):
        for i in range(n):
            t = 188 - 196 * (i + 0.5) / n
            x, y = cx + math.cos(math.radians(t)) * rx * ring * 0.74, cy - math.sin(math.radians(t)) * ry * ring * 0.74
            if gap and ((x - gap[0]) / gap[2]) ** 2 + ((y - gap[1]) / gap[3]) ** 2 < 1:
                continue
            k = rng.integers(0, 10)
            ramp = AUTUMN if k == 0 else DEEP if k < 4 else GREEN
            leaf(a, x, y, t + rng.uniform(-24, 24) + lift, rng.uniform(7.4, 9.4), ramp, rng.uniform(2.6, 3.2))


def cat_tail(a: Big, pts: Sequence[Pt], r: float = 3) -> None:
    """굵은 고리무늬 꼬리"""
    a.limb(pts, [r * 0.8] + [r] * (len(pts) - 2) + [r * 0.8], SAND, sep=INK, full=True, tip=([DIRT[0], DIRT[0], DIRT[1]], 0.86))
    m, t = along(a, pts, [r] * len(pts))
    paint(a, m & ((t * 6.2) % 1.0 < 0.36) & (t > 0.1) & (np.array(a.cv.im)[:, :, :3] != np.array(rgba(INK))[:3]).any(-1), DIRT[0])


def cat_leg(a: Big, pts: Sequence[Pt], far: bool = False, claws: Sequence[Pt] = (), r: float = 2.8) -> None:
    c = SAND_FAR if far else SAND
    x, y = pts[-1]
    for dx, dy in claws:
        a.limb([(x + dx * 0.4, y + dy * 0.4), (x + dx, y + dy)], [1.2, 0.5], [IV[2], WHITE], sep=INK, full=True)
    a.limb(pts, [r * 1.25, r, r * 0.86][: len(pts)], c, sep=INK, full=True)
    a.ell(x, y, r, r * 0.86, c, sep=INK, full=True)
    k = mix(pts[-2], pts[-1], 0.4)
    a.px([(k[0] - 1, k[1]), (k[0], k[1]), (k[0] + 1, k[1])], DIRT[0])


def cat_head(a: Big, x: float, y: float, rows: Sequence[str], rot: float = 0, ears: bool = True, sprig: bool = True) -> None:
    a.pose(rot, (x, y))
    if ears:
        # 끝이 검고 살짝 둥근 세모 귀
        for s in (-1, 1):
            a.limb([(x + s * 6, y - 4), (x + s * 8.2, y - 9), (x + s * 9.6, y - 12.4)], [4.6, 3, 1.1], SAND if s < 0 else SAND_FAR, sep=INK, full=True, tip=([DIRT[0], DIRT[0], DIRT[1]], 0.72))
            a.limb([(x + s * 6.6, y - 6), (x + s * 8, y - 9)], [1.8, 0.9], [ROSE[1]])
    m = a.ell(x, y, 10.4, 8.6, SAND, sep=INK, full=True, bias=0.06)
    a.ell(x, y + 5.4, 7.4, 3.8, MUZZLE, clip=m, bias=0.2)
    if ears:
        # 볼을 가로지르는 줄무늬
        for s in (-1, 1):
            a.line([(x + s * 11, y + 1), (x + s * 8, y + 3)], DIRT[0], m)
            a.line([(x + s * 10, y + 4), (x + s * 7, y + 5)], DIRT[0], m)
            a.line([(x + s * 4, y - 9), (x + s * 3.4, y - 6)], DIRT[0], m)
    a.pose()
    face(a, x, y, rows, CAT_C)
    if sprig:
        leaf(a, x - 1, y - 7, 60, 7, GREEN)
        leaf(a, x, y - 7, 130, 6, DEEP)


def wildcat(f: int) -> Big:
    a = Big(FW, FH)
    if f in (0, 1):
        b = f
        # 꼬리를 나뭇가지처럼 세우고 끝에 잎을 꽂았다
        cat_tail(a, [(37, 38), (42, 34), (41, 27 + b), (43, 20 + b)], 2.8)
        leaf(a, 43, 19 + b, 128, 6.4, GREEN)
        leaf(a, 43, 19 + b, 50, 6, DEEP)
        a.ell(26, 37, 15, 7.4, [LEAF[0], LEAF[1]])
        thicket(a, 25, 37 + b * 0.6, 21, 17 - b, 5, (16, 34, 6, 7))
        cat_head(a, 17, 34 + b, CAT_SIDE if b else CAT, 0, True, False)
        # 이마와 턱을 덮은 잎. 눈과 잎인 척하는 귀 끝만 남는다
        for x, y, d, r in ((8, 29, 168, DEEP), (26, 29, 12, DEEP), (14, 28, 112, GREEN), (20, 28, 68, GREEN), (17, 28, 88, AUTUMN)):
            leaf(a, x, y + b, d, 8, r, 3)
        for x, y, d, r in ((8, 42, 176, GREEN), (13, 42.6, 186, DEEP), (28, 42, 4, GREEN), (36, 42, 8, GREEN), (24, 43, 178, DEEP), (17, 43, 170, GREEN)):
            leaf(a, x, y, d, 7, r, 2.8)
    elif f == 2:
        # 엉덩이를 치켜들고 씰룩거린다. 잎이 들떠 몸이 드러난다
        cat_tail(a, [(36, 27), (41, 22), (39, 14), (43, 8)], 2.8)
        leaf(a, 43, 8, 110, 5, GREEN)
        cat_leg(a, [(37, 32), (40, 38), (38, 43)], True)
        a.limb([(18, 36), (28, 33), (35, 29)], [6.4, 7, 7.4], SAND, sep=INK, full=True)
        cat_leg(a, [(34, 32), (31, 38), (33, 43)])
        thicket(a, 29, 30, 15, 13, 8, (15, 36, 8, 7), 8)
        cat_leg(a, [(24, 38), (18, 42), (13, 43)], False, ((-3.6, 0.4), (-3, -1.6)))
        cat_head(a, 15, 34, CAT_MEAN, 0)
    elif f == 3:
        cat_tail(a, [(37, 27), (42, 24), (43, 17), (45, 10)], 2.8)
        cat_leg(a, [(36, 28), (42, 33), (44, 40)], True)
        cat_leg(a, [(22, 24), (13, 18), (6, 13)], True, ((-4, -2.4), (-4.4, 1), (-1, -4.6)))
        m = a.limb([(20, 24), (28, 25), (36, 28)], [7, 6.8, 6.4], SAND, sep=INK, full=True)
        for x, y in ((28, 21), (32, 23), (36, 25), (30, 27), (34, 29), (39, 29), (26, 25)):
            a.stamp(x, y, [(0, 0), (1, 0), (0, 1)], DIRT[0])
        a.limb([(23, 30), (33, 32)], [2, 2], MUZZLE, clip=m)
        cat_leg(a, [(35, 31), (36, 38), (39, 43)])
        cat_leg(a, [(24, 28), (15, 34), (8, 36)], False, ((-4.8, -1.4), (-4.4, 1.8), (-1.6, 4)), 3)
        for x, y, d, r in ((28, 18, 120, GREEN), (33, 20, 70, DEEP), (37, 22, 40, GREEN)):
            leaf(a, x, y, d, 7, r)
        # 치켜든 앞발이 귀에 가리지 않을 만큼 머리를 물린다
        cat_head(a, 21.4, 21, CAT_ROAR, -4)
    else:
        # 잎이 다 떨어져 맨몸이 들통났다. 하나 남은 잎으로 가린다
        cat_tail(a, [(33, 41), (40, 42), (44, 38), (43, 31)], 3.4)
        cat_leg(a, [(30, 38), (36, 41), (33, 44)], True)
        m = a.limb([(25, 27), (26, 38)], [6, 7], SAND, sep=INK, full=True)
        a.limb([(24, 28), (24, 39)], [3.4, 4.6], MUZZLE, clip=m)
        for x, y in ((31, 30), (32, 34), (30, 37), (19, 36), (33, 38), (19, 32)):
            a.stamp(x, y, [(0, 0), (1, 0), (0, 1)], DIRT[0])
        cat_leg(a, [(21, 40), (16, 42), (12, 41)], False, (), 2.8)
        a.px([(10, 40), (10, 42)], ROSE[1])
        cat_leg(a, [(20, 28), (15, 33), (21, 36)], True, (), 2.4)
        leaf(a, 24, 33, -92, 11, GREEN, 4.6)
        cat_leg(a, [(31, 28), (35, 33), (27, 34)], False, (), 2.4)
        cat_head(a, 24, 21, CAT_OUCH, 6, sprig=False)
        # 놀라 곤두선 수염
        for s in (-1, 1):
            for dy in (-3, 1):
                a.line([(24 + s * 10, 25 + dy * 0.6), (24 + s * 14, 25 + dy * 1.6)], WHITE)
    plug(a, 3)
    a = finish(a, FOOT)
    if f == 2:
        streak(a, [[(23, 14), (25, 16)], [(29, 10), (30, 13)], [(34, 8), (34, 10)]])
    if f == 3:
        for x, y, d, r in ((26, 9, 30, GREEN), (36, 7, 150, AUTUMN), (18, 41, 200, DEEP), (28, 41, 20, GREEN)):
            over(a, lambda c, x=x, y=y, d=d, r=r: leaf(c, x, y, d, 6, r))
        streak(a, [[(1, 16), (3, 20), (2, 24)], [(3, 41), (6, 43)]])
    if f == 4:
        for x, y, d, r in ((8, 12, 150, GREEN), (7, 33, 210, DEEP), (40, 10, 40, GREEN), (40, 22, -30, AUTUMN), (23, 8, 80, DEEP)):
            over(a, lambda c, x=x, y=y, d=d, r=r: leaf(c, x, y, d, 6, r))
    return a


# ================================================================ 날다람쥐
FUR = [ROCK[2], ROCK[3], ROCK[4], ROCK[5]]
FUR_FAR = [ROCK[1], ROCK[2], ROCK[3]]
BELLY = [IV[2], IV[3], WHITE]
PATCH = [(PAPER[2], PAPER[3]), (ROSE[1], ROSE[2]), (TEAL[2], TEAL[3]), (BRASS[2], BRASS[3]), (PURPLE[3], PURPLE[4])]

# 잠자리 안경. 테가 얼굴보다 넓다
SQUIRREL = [
    "..rrrrr...rrrrrr..",
    ".rLLLLLr.rLLLLLLr.",
    "rLLwwwLRrRLwwwwLLr",
    "rLwkkwLLrLLwkkwwLR",
    "rLwkkwLR.RLwkkwwLR",
    ".RLwwLR...RLwwwLR.",
    "..RRRR.nnn.RRRRR..",
    "......mknkm.......",
    ".....mmkkkmm......",
    "......mwwm........",
]
SQUIRREL_BLINK = [
    "..rrrrr...rrrrrr..",
    ".rLLLLLr.rLLLLLLr.",
    "rLLLLLLRrRLLLLLLLr",
    "rLLkkkLLrLLkkkkLLR",
    "rLkLLLkR.RkLLLLkLR",
    ".RLLLLR...RLLLLLR.",
    "..RRRR.nnn.RRRRR..",
    "......mknkm.......",
    ".....mmkkkmm......",
    "......mwwm........",
]
SQUIRREL_MAD = [
    "..rrrrr...rrrrrr..",
    ".rkkLLLr.rLLLLkkr.",
    "rLwkkkLRrRLkkkwLLr",
    "rLwwkkLLrLLkkwwwLR",
    "rLwwwwLR.RLwwwwwLR",
    ".RLLLLR...RLLLLLR.",
    "..RRRR.nnn.RRRRR..",
    ".....kkkkkkkk.....",
    ".....kwwttwwk.....",
    "......kttttk......",
    ".......kkkk.......",
]
SQUIRREL_C = {
    "k": INK, "w": WHITE, "r": BRASS[3], "R": BRASS[1], "L": P["foxfire"][3], "n": ROSE[1], "m": IV[3], "t": RED[1],
}


def quilt(a: Big, pts: Sequence[Pt], edge: Ramp = FUR, w: float = 1.8, org: Pt = (24, 20), rot: float = 0) -> np.ndarray:
    """조각보처럼 기운 막. pts는 가장자리를 도는 점, 테두리는 털이다"""
    m = a.shape(pts, n=8)
    a._sep(m, INK, True)
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    u = (a.xx - org[0]) * c + (a.yy - org[1]) * s
    v = -(a.xx - org[0]) * s + (a.yy - org[1]) * c
    i, j = np.floor(u / 7.4).astype(int), np.floor(v / 6.4).astype(int)
    kind = (i * 2 + j * 3) % len(PATCH)
    for k, (dim, lit) in enumerate(PATCH):
        paint(a, m & (kind == k), lit)
        # 조각마다 오른쪽 아래가 그늘진다
        paint(a, m & (kind == k) & ((u / 7.4 - i > 0.74) | (v / 6.4 - j > 0.76)), dim)
    seam = ((np.floor(u) % 7 == 0) & (np.floor(v) % 2 == 0)) | ((np.floor(v) % 6 == 0) & (np.floor(u) % 2 == 0))
    q = [*pts, pts[0]]
    a.limb([mix(p, org, 0.03) for p in q], [w] * len(q), edge, clip=m)
    return m & seam


def squirrel_tail(a: Big, pts: Sequence[Pt], r: float = 4.4) -> None:
    """납작한 깃털 꼬리"""
    n = len(pts)
    a.limb(pts, [r * k for k in np.interp(np.linspace(0, 1, n), [0, 0.35, 0.8, 1], [0.5, 1, 0.9, 0.3])], FUR, sep=INK, full=True, fur=(0.12, 8))
    a.line([mix(pts[i], pts[i + 1], k) for i in range(n - 1) for k in (0.2, 0.8)], ROCK[2])


def mitt(a: Big, x: float, y: float, deg: float) -> None:
    """막 끝을 쥔 작은 손발"""
    for d in (-34, 0, 34):
        a.limb([(x, y), polar((x, y), deg + d, 2.8)], [1.1, 0.8], [ROSE[1], ROSE[2]], sep=INK, full=True)
    a.ell(x, y, 1.8, 1.8, [ROSE[1], ROSE[2]], sep=INK, full=True)


def squirrel_head(a: Big, x: float, y: float, rows: Sequence[str], rot: float = 0) -> None:
    a.pose(rot, (x, y))
    for s in (-1, 1):
        a.limb([(x + s * 6, y - 5), (x + s * 8.4, y - 9.4)], [2.8, 1.6], FUR if s < 0 else FUR_FAR, sep=INK, full=True)
        a.px([(x + s * 7, y - 7), (x + s * 7.4, y - 8)], ROSE[1])
    m = a.ell(x, y, 9.6, 8, FUR, sep=INK, full=True, bias=0.06)
    a.ell(x, y + 4.6, 6.4, 3.8, BELLY, clip=m, bias=0.2)
    # 뒤로 돌아간 안경 끈
    a.line([(x - 9.4, y - 1), (x + 9.4, y - 1)], LACQ[2], m)
    a.pose()
    face(a, x, y + 0.6, rows, SQUIRREL_C)


SQ_FOOT = {0: 36, 1: 37, 2: 35, 3: 36, 4: 37}


def flyingsq(f: int) -> Big:
    a = Big(FW, FH)
    if f in (0, 1):
        b = f
        squirrel_tail(a, [(26, 28), (31, 32 + b), (38, 33), (44, 29 - b)], 4)
        lift = -3 * b
        q = [(4, 14 + lift), (13, 14 + b), (24, 13 + b), (35, 13 + b), (44, 11 + lift), (41, 21), (37, 32 + b), (25, 29 + b), (12, 33 + b), (8, 23)]
        quilt(a, q, org=(24, 20 + b))
        for x, y, d in ((3.4, 13 + lift, 160), (44.4, 10.6 + lift, 20), (11.6, 32.4 + b, 230), (37, 31.4 + b, 310)):
            mitt(a, x, y, d)
        m = a.limb([(24, 19 + b), (24.4, 27 + b)], [6.4, 5.4], FUR, sep=INK, full=True)
        a.limb([(23.4, 19 + b), (24, 27 + b)], [4.6, 3.8], BELLY, clip=m)
        squirrel_head(a, 23, 12 + b, SQUIRREL_BLINK if b else SQUIRREL)
    elif f == 2:
        # 막으로 온몸을 싸 보따리가 된다
        squirrel_tail(a, [(30, 30), (37, 32), (41, 27), (39, 20)], 4)
        a.limb([(24, 11), (17, 8), (14, 3)], [2.4, 2.8, 1], [TEAL[2], TEAL[3]], sep=INK, full=True)
        a.limb([(25, 11), (31, 8), (35, 4)], [2.4, 2.8, 1], [ROSE[1], ROSE[2]], sep=INK, full=True)
        c = (24, 22)
        q = [polar(c, t, 12.6) for t in range(0, 360, 30)]
        m = quilt(a, q, [PAPER[1], PAPER[2], PAPER[3]], 1.2, (23, 21), 14)
        for t in (60, 84, 112, 134):
            a.line([(24.5, 11), polar(c, t, 6.6)], PAPER[0])
        a.ell(24.5, 11, 3, 2.4, [PAPER[1], PAPER[2], PAPER[3]], sep=INK, full=True)
        # 틈으로 안경만 내민다
        a.ell(21, 23.4, 10, 6, [ROCK[0]], sep=INK, full=True)
        a.ell(21, 24.4, 9.4, 5, FUR[:3])
        face(a, 21, 24, SQUIRREL_MAD[:7], SQUIRREL_C)
        for x in (15, 27):
            mitt(a, x, 30, 90)
    elif f == 3:
        # 이불을 활짝 펴 통째로 덮는다
        squirrel_tail(a, [(36, 27), (41, 29), (44, 23), (45, 15)], 4)
        q = [(3, 8), (13, 4), (25, 3), (36, 2), (45, 5), (42, 16), (41, 28), (31, 32), (18, 33), (6, 34), (4, 22)]
        quilt(a, q, org=(23, 18), rot=-8, w=2)
        for x, y, d in ((3.2, 7.6, 150), (43.6, 5.4, 30), (5.4, 33, 215), (40.6, 28.6, 320)):
            mitt(a, x, y, d)
        m = a.limb([(25, 19), (31, 26)], [6.6, 5], FUR, sep=INK, full=True)
        a.limb([(24, 20), (30, 27)], [4.6, 3.4], BELLY, clip=m)
        squirrel_head(a, 21, 16, SQUIRREL_MAD, -6)
    else:
        # 제 이불에 돌돌 말려 앞을 못 본다
        squirrel_tail(a, [(30, 28), (37, 31), (43, 27), (44, 19)], 4)
        a.limb([(21, 28), (17, 33)], [2.4, 1.8], FUR, sep=INK, full=True)
        mitt(a, 16, 34, 200)
        a.limb([(29, 28), (31, 33)], [2.4, 1.8], FUR, sep=INK, full=True)
        mitt(a, 31, 34, 300)
        q = [(13, 12), (18, 6), (26, 5), (33, 9), (36, 17), (37, 27), (31, 31), (24, 29), (17, 31), (11, 27), (12, 19)]
        m = quilt(a, q, FUR, 1.4, (23, 16), 20)
        # 이불에 비친 안경과 비명
        for x in (18, 28):
            a.ell(x, 15.6, 4.4, 4.2, [BRASS[1], BRASS[2], BRASS[3]], sep=INK, full=True)
            a.ell(x, 15.6, 3, 2.8, [P["foxfire"][3]])
            a.stamp(x, 15.6, [(-1, -1), (0, 0), (1, 1), (1, -1), (-1, 1)], INK)
        a.ell(22, 24, 3, 2.4, [RED[0]], sep=INK, full=True)
        a.ell(22, 25, 1.8, 1, [ROSE[2]])
        a.limb([(14, 20), (8, 17), (5, 12)], [2, 1.7, 1.4], FUR, sep=INK, full=True)
        mitt(a, 5, 11, 100)
    plug(a, 3)
    a = finish(a, SQ_FOOT[f])
    if f == 2:
        streak(a, [[(7, 16), (5, 14)], [(6, 22), (3, 22)], [(8, 29), (6, 31)]])
    if f == 3:
        streak(a, [[(45, 34), (43, 36)], [(37, 36), (32, 37)], [(27, 37), (21, 37)]])
    if f == 4:
        streak(a, [[(9, 6), (11, 8)], [(16, 1), (17, 3)], [(38, 5), (36, 7)], [(41, 12), (39, 13)]], BRASS[3])
    return a


# ================================================================ 수리부엉이
KW, KH, KFOOT = 144, 128, 125
BARK = [DIRT[0], DIRT[1], DIRT[2], DIRT[3]]
TAWNY = [DIRT[1], DIRT[2], DIRT[3], DIRT[4], DIRT[5]]
CHEST = [DIRT[2], DIRT[4], PAPER[2], PAPER[3]]
CLOAK = [NIGHT[1], NIGHT[2], NIGHT[3], NIGHT[4]]
CLOAK_FAR = [NIGHT[0], NIGHT[1], NIGHT[2], NIGHT[3]]
MOON = [BRASS[2], BRASS[3], FIRE[4], WHITE]
AMBER = [FOX[1], FIRE[2], FIRE[3], FIRE[4]]
HORNY = [HAIR[0], HAIR[1], HAIR[3], IV[1]]
FOOTC = [DIRT[2], DIRT[4], PAPER[3]]


def quill(a: Big, p: Pt, deg: float, ln: float, w: float, ramp: Ramp, bar: str | None = None, tip: str | None = None, edge: str = INK) -> None:
    """외투를 이루는 깃 한 장"""
    m = a.limb([p, polar(p, deg, ln * 0.5), polar(p, deg, ln * 0.84), polar(p, deg, ln)], [w * 0.8, w, w * 0.8, w * 0.3], ramp, sep=edge, full=True)
    d = np.hypot(a.xx - a.at(*p)[0], a.yy - a.at(*p)[1])
    if bar:
        for k in (0.5, 0.72):
            paint(a, m & (np.abs(d - ln * k) < 0.9), bar)
    if tip:
        paint(a, m & (d > ln * 0.9), tip)
    a.line([polar(p, deg, ln * 0.3), polar(p, deg, ln - 2)], ramp[0], m)


def mantle(a: Big, left: Sequence[Pt], right: Sequence[Pt], rows: int, w: float = 4.4, fan: float = 24, ln: float = 17, far: bool = False) -> None:
    """깃을 비늘처럼 겹쳐 짠 외투 자락. left와 right는 위에서 아래로 내려가는 두 옆선"""
    c = CLOAK_FAR if far else CLOAK
    a.poly([*left, *reversed(right)], c[0], sep=INK, full=True)
    for r in range(rows - 1, -1, -1):
        k = r / max(1, rows - 1)

        def side(q: Sequence[Pt]) -> Pt:
            i = min(len(q) - 2, int(k * (len(q) - 1)))
            return mix(q[i], q[i + 1], k * (len(q) - 1) - i)

        l, h = side(left), side(right)
        n = max(2, round(math.hypot(h[0] - l[0], h[1] - l[1]) / (w * 1.62)))
        for i in range(n):
            u = (i + (0.5 if r % 2 else 0.24)) / n
            p = mix(l, h, min(1, u))
            deg = -90 + (u - 0.5) * 2 * fan
            # 밑단은 긴 갈색 깃, 위는 밤빛 깃. 드문드문 남의 깃이 섞였다
            if r == rows - 1:
                quill(a, p, deg, ln * 1.1, w, BARK, DIRT[4], None)
            elif (r * 5 + i * 3) % 11 == 0:
                quill(a, p, deg, ln, w, TAWNY[:4], DIRT[0])
            else:
                quill(a, p, deg, ln, w, c, None, c[3])


def big_wing(a: Big, root: Pt, elbow: Pt, wrist: Pt, prim: Sequence[tuple[float, float]], sec: Sequence[tuple[float, float]], far: bool = False, w: float = 4.6) -> None:
    """펼친 날개. 갈색 긴 깃 위로 밤빛 외투가 덮인다. prim과 sec은 (각도, 길이)"""
    dark = [ROCK[0], DIRT[0], DIRT[1], DIRT[2]] if far else BARK
    c = CLOAK_FAR if far else CLOAK
    row = [(wrist, d, ln) for d, ln in prim]
    n = len(sec)
    for i, (d, ln) in enumerate(sec):
        k = (i + 0.7) / (n + 0.6)
        row.append((mix(wrist, elbow, k * 2) if k < 0.5 else mix(elbow, root, k * 2 - 1), d, ln))
    for p, d, ln in reversed(row):
        quill(a, p, d, ln, w, dark, DIRT[2] if far else DIRT[4])
    for p, d, ln in reversed(row):
        quill(a, p, d, ln * 0.56, w, c, None, c[3])
    # 앞전을 이루는 팔. 그 위를 짧은 덮깃이 비늘처럼 덮는다
    a.limb([root, elbow, wrist], [w * 1.7, w * 1.45, w * 1.15], c, sep=INK, full=True, bias=0.05)
    for p, d, ln in reversed(row):
        # 손목에서 여러 장이 모이므로 먹선 대신 짙은 남색으로 가른다
        quill(a, p, d, max(8.0, ln * 0.3), w * 0.86, c, None, c[3], c[0])


def crescent(a: Big, x: float, y: float, rot: float = 0, r: float = 12) -> None:
    """초승달 모양 징. (x, y)는 달의 가운데. 두 뿔이 위로 간다"""
    a.pose(rot, (0, 0), (x, y))
    m = a.shape([polar((0, 0), t, r) for t in range(0, 360, 20)]) & ~a.shape([polar((0, -r * 0.46), t, r * 0.7) for t in range(0, 360, 20)])
    # 부풀리면 바나나로 보인다. 납작한 쇠판에 테를 두르고 빛줄기를 비스듬히 긋는다
    a._sep(m, INK, True)
    paint(a, m, BRASS[2])
    x0, y0 = a.at(0, 0)
    glint = np.abs((a.xx - x0) + (a.yy - y0) + 1) % 11
    paint(a, m & (glint < 2.4), BRASS[3])
    paint(a, m & (glint > 3) & (glint < 4) & (a.xx < x0), BRASS[3])
    inner = m.copy()
    for _ in range(2):
        q = np.pad(inner, 1)
        inner &= q[:-2, 1:-1] & q[2:, 1:-1] & q[1:-1, :-2] & q[1:-1, 2:]
        if _ == 0:
            paint(a, m & ~inner & (a.xx + a.yy < x0 + y0 + 4), BRASS[3])
            paint(a, m & ~inner & (a.xx + a.yy >= x0 + y0 + 4), BRASS[1])
            band = inner.copy()
    paint(a, band & ~inner, BRASS[1])
    # 채로 치는 자리에 솟은 꼭지. 이것이 있어야 징으로 읽힌다
    a.ell(0, r * 0.62, r * 0.27, r * 0.27, [BRASS[1], BRASS[2], BRASS[3], WHITE], sep=BRASS[0], full=True)
    for s in (-1, 1):
        a.ell(s * r * 0.68, -r * 0.72, 1.9, 1.9, [RED[1], RED[2]], sep=INK, full=True)
    a.pose()


def mallet(a: Big, hand: Pt, deg: float, ln: float = 22) -> None:
    """붉은 천을 감은 징채"""
    e = polar(hand, deg, ln)
    a.limb([polar(hand, deg + 180, 8), e], [1.6, 1.6], [LACQ[1], LACQ[3], LACQ[4]], sep=INK, full=True)
    a.ell(*e, 5.6, 5.2, [RED[0], RED[1], RED[2], RED[3]], sep=INK, full=True)
    a.line([(e[0] - 4, e[1] + 2), (e[0] + 4, e[1] - 1)], BRASS[2])
    a.line([(e[0] - 4, e[1] + 3), (e[0] + 4, e[1])], BRASS[1])


def talons(a: Big, x: float, y: float, spread: Sequence[Pt], k: float = 1.0) -> None:
    """깃털 덮인 굵은 발"""
    for dx, dy in spread:
        t = (x + dx, y + dy)
        n = math.hypot(dx, dy) or 1
        a.limb([t, (t[0] + dx / n * 3 * k, t[1] + dy / n * 3 * k + 0.6), (t[0] + dx / n * 5 * k, t[1] + dy / n * 5 * k + 2 * k)], [2 * k, 1.6 * k, 0.5], HORNY[:3], sep=INK, full=True)
        a.limb([(x, y), (x + dx * 0.5, y + dy * 0.5 - 0.6), t], [3.4 * k, 3 * k, 2.4 * k], FOOTC, sep=INK, full=True)


def breast(a: Big, pts: Sequence[Pt], r: float = 14) -> None:
    """세로 줄무늬가 진 배"""
    m = a.puff(a.shape(pts), CHEST, r, sep=INK, full=True)
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    for j, y in enumerate(range(int(min(ys)) + 4, int(max(ys)), 7)):
        for x in range(int(min(xs)) + 3 + (j % 2) * 4, int(max(xs)), 8):
            drop = np.zeros_like(m)
            bx, by = a.ip(x, y)
            for i, h in ((0, 5), (1, 4)):
                drop[max(0, by) : by + h, bx + i] = True
            paint(a, drop & m, DIRT[1])


def ruffle(a: Big, x: float, y: float, w: float = 30, rot: float = 0, puffed: float = 0) -> None:
    """외투의 털깃. 목을 두르는 옅은 솜깃이다"""
    a.pose(rot, (x, y))
    # 끝이 뭉툭하게 한 줄로 늘어서면 이빨로 보인다. 뾰족한 깃을 두 겹으로 어긋나게 겹친다
    for n, ln, ramp, sep in ((10, 14, [IV[0], IV[1], IV[2]], INK), (9, 9, [IV[1], IV[2], IV[3], WHITE], IV[0])):
        for i in sorted(range(n), key=lambda k: -abs(k - (n - 1) / 2)):
            u = i / (n - 1) * 2 - 1
            p = (x + u * w * 0.8, y + (1 - u * u) * 6)
            q = (p[0] + u * 7 - 1, p[1] + ln + (1 - abs(u)) * 2 + puffed)
            a.limb([p, mix(p, q, 0.45), q], [4.8, 3.8, 0.4], ramp, sep=sep, full=True)
    a.pose()


def lid_eye(a: Big, x: float, y: float, r: float, lid: float, look: Pt = (-1.6, 0), pupil: float = 0.46, slant: float = 0, bag: bool = True, prop: bool = False) -> None:
    """호박색 큰 눈. lid는 눈꺼풀이 덮은 비율, slant는 눈꺼풀이 기운 정도, prop은 눈꺼풀을 괸 나뭇가지"""
    if bag:
        # 밤샘 그늘
        a.ell(x, y + 3.4, r + 1.6, r + 0.4, [PURPLE[1]])
        a.ell(x, y + 2, r + 1, r + 0.2, [PURPLE[2]])
    m = a.ell(x, y, r, r, AMBER, sep=INK, full=True, bias=0.1)
    ring = m & (np.hypot(a.xx - x, a.yy - y) > r - 1.4)
    paint(a, ring, FOX[1])
    a.ell(x + look[0], y + look[1], r * pupil, r * pupil, [INK], clip=m)
    a.stamp(x + look[0] - r * pupil * 0.5 - 1, y + look[1] - r * pupil * 0.5 - 1, [(0, 0), (1, 0), (0, 1), (1, 1)], WHITE)
    if lid > 0:
        cut = y - r + lid * 2 * r + (a.xx - x) * slant
        cover = m & (a.yy < cut)
        a.puff(cover, [DIRT[1], DIRT[2], DIRT[3]], 5)
        paint(a, m & (np.abs(a.yy - cut) < 0.9), INK)
    if prop:
        # 눈동자를 가리지 않게 눈꼬리 쪽에 괸다. 굽은 마디와 잎이 있어야 눈 속의 무늬가 아니라 나뭇가지로 보인다
        c = Big(a.w, a.h)
        c.limb([(x + 8.4, y + 5), (x + 12, y + 2), (x + 16, y + 1)], [1, 2.6, 0.6], [LEAF[2], LEAF[3], LEAF[4]])
        c.line([(x + 9, y + 4), (x + 14, y + 1.4)], LEAF[1])
        c.limb([(x + 5.6, y - r * 0.86), (x + 4.4, y - 1), (x + 6.4, y + 4), (x + 6, y + r * 1.24)], [1.3, 1.2, 1.4, 1.6], [DIRT[2], DIRT[4], PAPER[3]], sep=INK, full=True)
        a.cv.paste(c.outline().cv, 0, 0)


def shut_eye(a: Big, x: float, y: float, r: float, kind: str) -> None:
    if kind == "spin":
        a.ell(x, y, r, r, [FIRE[3], FIRE[4]], sep=INK, full=True)
        pts = [polar((x, y), t * 40, 0.8 + t * (r - 2) / 20) for t in range(20)]
        a.line(pts, INK)
    else:
        s = 1 if kind == ">" else -1
        a.ell(x, y, r, r, [DIRT[3], DIRT[4]], sep=INK, full=True)
        for d in (0, 1):
            a.line([(x - s * 4, y - 5 + d), (x + s * 4, y + d), (x - s * 4, y + 5 + d)], INK)


def king_head(a: Big, x: float, y: float, eyes: Callable[[Big, float, float], None], rot: float = 0, gape: float = 0, perk: float = 0) -> None:
    """(x, y)는 머리 가운데. perk는 귀깃이 서는 정도"""
    a.pose(rot, (x, y))
    # 귀깃. 눈썹에서 이어져 밖으로 치솟는다
    for s in (-1, 1):
        for dx, dy, w in ((14, -25 - perk, 5.4), (20, -20 - perk, 4.6), (24, -13 - perk * 0.6, 4)):
            q = (x + s * (dx + 9), y + dy - 6)
            a.limb([(x + s * dx * 0.7, y - 10), mix((x + s * dx * 0.7, y - 12), q, 0.6), q], [w, w * 0.9, 0.7], BARK if s < 0 else [ROCK[0], *BARK[:3]], sep=INK, full=True)
    m = a.puff(a.shape([(x - 29, y - 1), (x - 25, y - 14), (x - 12, y - 20), (x + 2, y - 21), (x + 16, y - 19), (x + 27, y - 11), (x + 31, y + 2), (x + 26, y + 15), (x + 12, y + 22), (x - 4, y + 23), (x - 19, y + 18)]),
               TAWNY, 13, sep=INK, full=True)
    for dx, dy in ((-6, -18), (0, -15), (6, -17), (3, -11), (-3, -11), (11, -16), (-11, -15), (24, 2), (25, 8), (21, 14), (27, -4)):
        a.stamp(x + dx, y + dy, [(0, 0), (1, 0), (0, 1), (1, 1), (0, 2)], DIRT[1])
    # 두 얼굴판과 결
    for cx, cy, rx, ry in ((-14, 2, 13.6, 14.4), (10, 2, 16, 15)):
        a.ell(x + cx, y + cy, rx, ry, [DIRT[0]], clip=m)
        d = a.ell(x + cx, y + cy, rx - 1.2, ry - 1.2, CHEST[1:], clip=m, bias=0.1)
        for t in range(0, 360, 24):
            c = (x + cx, y + cy)
            a.line([polar(c, t, rx * 0.72), polar(c, t, rx - 2)], DIRT[4], d)
    a.pose()
    eyes(a, *a.at(x, y)) if rot == 0 else eyes(a, x, y)
    a.pose(rot, (x, y))
    # 부리에서 귀깃까지 치솟은 흰 눈썹
    for s, far in ((1, 28), (-1, -25)):
        a.puff(a.shape([(x - 3, y + 1), (x + s * 7 - 1, y - 9), (x + far, y - 20 - perk * 0.5), (x + far * 0.62, y - 9.6), (x + s * 5 - 2, y - 3)], False),
               [IV[1], IV[2], IV[3], WHITE], 4, sep=INK, full=True, bias=0.06)
    # 부리와 그 밑의 흰 수염깃
    for dx, dy in ((-12, 17), (6, 17), (-8, 20), (2, 20), (-3, 22)):
        a.limb([(x - 3 + dx * 0.4, y + 9), (x - 3 + dx, y + dy + gape * 0.6)], [3.6, 0.8], [IV[1], IV[2], IV[3]], sep=IV[0], full=True)
    if gape:
        a.ell(x - 3, y + 12 + gape * 0.3, 5, 3 + gape * 0.5, [RED[0]], sep=INK, full=True)
        a.ell(x - 3, y + 13 + gape * 0.6, 3.2, 2, [ROSE[1], ROSE[2]])
    a.puff(a.shape([(x - 8, y + 3), (x - 4, y - 1), (x + 1, y + 2), (x + 1.6, y + 8), (x - 2, y + 15), (x - 5, y + 16), (x - 7.6, y + 10)]), HORNY, 5, sep=INK, full=True, bias=0.06)
    a.pose()


def eyes_idle(a: Big, x: float, y: float) -> None:
    lid_eye(a, x - 14, y + 2, 9, 0.44, (-1, 2))
    lid_eye(a, x + 9, y + 2, 10.6, 0.06, (-3, 0.6), 0.4, prop=True)


def eyes_nod(a: Big, x: float, y: float) -> None:
    lid_eye(a, x - 14, y + 2, 9, 0.78, (-1, 4))
    lid_eye(a, x + 9, y + 2, 10.6, 0.14, (-3, 2), 0.4, prop=True)


def eyes_glare(a: Big, x: float, y: float) -> None:
    lid_eye(a, x - 14, y + 2, 9.6, 0.28, (-1, 1), 0.36, 0.34)
    lid_eye(a, x + 9, y + 2, 11, 0.28, (-1.6, 1), 0.36, -0.34)


def eyes_wide(a: Big, x: float, y: float) -> None:
    lid_eye(a, x - 14, y + 2, 9.8, 0.0, (-1, 0), 0.28)
    lid_eye(a, x + 9, y + 2, 11.4, 0.0, (-1.4, 0), 0.28)


def eyes_hurt(a: Big, x: float, y: float) -> None:
    shut_eye(a, x - 14, y + 2, 9, ">")
    shut_eye(a, x + 9, y + 2, 10.6, "spin")


def hand_wing(a: Big, pts: Sequence[Pt], fingers: Sequence[tuple[float, float]]) -> None:
    """외투 소매 밖으로 나온 날개 손"""
    x, y = pts[-1]
    for d, ln in fingers:
        a.limb([(x, y), polar((x, y), d + 6, ln * 0.6), polar((x, y), d, ln)], [3, 2.8, 1.2], BARK, sep=INK, full=True)
    e = pts[1]
    a.limb(pts, [8, 6.6, 4.6], CLOAK, sep=INK, full=True)
    for p in (e, mix(e, pts[0], 0.45), mix(e, pts[0], 0.95)):
        quill(a, (p[0] + 1, p[1] - 1), -104, 9, 4, CLOAK, None, CLOAK[3])


def stand(a: Big, b: float) -> None:
    """외투를 여미고 선 몸"""
    mantle(a, [(80, 60 + b), (96, 84 + b), (102, 104)], [(92, 58 + b), (122, 82 + b), (128, 104)], 5, 5, 16, 18, True)
    a.poly([(38, 100), (80, 100), (80, 121), (38, 121)], CLOAK[0])
    breast(a, [(38, 62 + b), (60, 58 + b), (82, 64 + b), (86, 96), (78, 110), (58, 115), (40, 109), (34, 92)])
    # 발톱까지 외투 틈으로 나와야 발로 보인다
    for x in (49, 67):
        talons(a, x, 114, ((-7, 4), (6, 4), (-0.6, 5.4)), 0.8)
    mantle(a, [(34, 60 + b), (22, 80 + b), (17, 105)], [(46, 62 + b), (42, 84 + b), (39, 106)], 6, 4.6, 14, 17)
    mantle(a, [(72, 62 + b), (74, 84 + b), (75, 105)], [(94, 60 + b), (112, 82 + b), (119, 105)], 6, 4.6, 14, 17)


def eagleowl(name: str) -> Big:
    a = Big(KW, KH)
    if name in ("idle", "breathe", "dark"):
        b = 1 if name == "breathe" else 0
        stand(a, b)
        # 징을 건 붉은 끈
        for s in (-1, 1):
            a.limb([(58 + s * 15, 62 + b), (58 + s * 9, 80 + b)], [1.4, 1.4], RED[1:], sep=INK, full=True)
        crescent(a, 58, 90 + b, 0, 13)
        mallet(a, (22, 84 + b), 104 - b * 5, 24)
        hand_wing(a, [(38, 68 + b), (30, 84 + b), (23, 85 + b)], [(150, 6), (190, 7), (230, 6)])
        ruffle(a, 62, 58 + b, 33)
        king_head(a, 62, 37 + b * 2, eyes_nod if b else eyes_idle)
    elif name == "ready":
        # 등을 돌리고 선 채 고개만 한 바퀴 돌렸다
        mantle(a, [(48, 64), (30, 84), (22, 104)], [(98, 62), (120, 82), (127, 103)], 7, 5, 26, 18)
        # 외투 위로 부채처럼 편 꽁지가 나와야 등으로 보인다
        for d in (-128, -52, -115, -65, -102, -78, -90):
            quill(a, (75, 90), d, 33 - abs(d + 90) * 0.1, 5.4, TAWNY[:4], DIRT[0], IV[3])
        for x, d in ((66, -112), (84, -68), (75, -90)):
            quill(a, (x, 84), d, 16, 5, CLOAK, None, CLOAK[3])
        ruffle(a, 72, 60, 32)
        # 등 뒤로 뒷짐을 지고 징채를 쥐었다
        mallet(a, (76, 95), 44, 22)
        for s, sh, el in ((1, (107, 73), (113, 87)), (-1, (42, 75), (36, 88))):
            a.limb([sh, el, mix(el, (75, 96), 0.45), (75 + s * 9, 96)], [7.6, 6.8, 5.6, 4.2], CLOAK, sep=INK, full=True)
            for k in (0, 0.5, 0.95):
                p = mix(el, sh, k)
                quill(a, (p[0], p[1] - 2), -90 + s * 14, 10, 4.2, CLOAK, None, CLOAK[3])
            for d, ln in ((20, 9), (0, 10), (-20, 9)):
                t = d if s < 0 else 180 - d
                a.limb([(75 + s * 7, 97), polar((75 + s * 7, 97), t, ln)], [2.8, 1.4], BARK, sep=INK, full=True)
        king_head(a, 68, 40, eyes_glare, 0, 0, 3)
    elif name == "strike":
        big_wing(a, (64, 60), (48, 48), (34, 36), [(84, 30), (102, 33), (120, 33), (138, 32), (156, 31), (174, 29)], [(192, 28), (208, 28), (224, 26)], True, 5)
        for d in (-26, -56, -41):
            quill(a, (104, 88), d, 30, 6, BARK, DIRT[4])
        mantle(a, [(74, 62), (84, 80), (92, 98)], [(100, 54), (122, 74), (131, 92)], 6, 4.8, 12, 18)
        breast(a, [(52, 58), (76, 52), (98, 64), (106, 88), (96, 104), (76, 106), (58, 94), (48, 76)])
        for hip, ank, sp, k in (((86, 100), (72, 114), ((-11, -4), (-11, 5), (-3, 9)), 1.1), ((64, 90), (34, 98), ((-13, -9), (-15, 1), (-9, 10)), 1.3)):
            m = a.limb([hip, mix(hip, ank, 0.6), ank], [12, 8, 4.6], CHEST, sep=INK, full=True)
            # 허벅지에도 가슴과 같은 깃 무늬
            for u, v in ((0.05, -5), (0.1, 4), (0.32, -1), (0.36, 6), (0.55, -4), (0.6, 3)):
                p = mix(hip, ank, u)
                bx, by = a.ip(p[0], p[1] + v)
                drop = np.zeros_like(m)
                drop[by : by + 3, bx : bx + 2] = True
                paint(a, drop & m, DIRT[1])
            talons(a, *ank, sp, k)
        crescent(a, 84, 84, -30, 11)
        big_wing(a, (88, 64), (100, 52), (110, 38), [(98, 32), (80, 35), (62, 36), (44, 36), (26, 34), (8, 32)], [(-10, 32), (-28, 34), (-44, 34), (-60, 30)], False, 5.2)
        ruffle(a, 64, 58, 28, 8)
        king_head(a, 56, 44, eyes_wide, 0, 6, 1)
    elif name == "cast":
        # 뒤에 뜬 달을 두 날개로 덮는다
        a.ell(70, 32, 30, 30, MOON, sep=INK, full=True, bias=0.2)
        for x, y, r in ((62, 13, 4.4), (81, 24, 4), (76, 9, 2.4), (66, 28, 3), (55, 30, 3)):
            a.ell(x, y, r, r * 0.86, [BRASS[3]])
        talons(a, 58, 120, ((-9, 2), (-2, 3), (6, 2.4)))
        talons(a, 82, 120, ((-7, 2.4), (1, 3), (9, 2)))
        mantle(a, [(48, 78), (36, 92), (30, 106)], [(92, 78), (106, 92), (112, 106)], 4, 5, 22, 17, True)
        breast(a, [(48, 78), (70, 74), (92, 80), (96, 100), (86, 115), (68, 118), (52, 113), (45, 96)])
        for s in (-1, 1):
            a.limb([(70 + s * 12, 80), (70 + s * 8, 89)], [1.4, 1.4], RED[1:], sep=INK, full=True)
        crescent(a, 70, 98, 0, 12)
        big_wing(a, (46, 82), (31, 68), (30, 44), [(44, 38), (60, 41), (76, 41), (92, 39), (106, 37)], [(122, 34), (146, 27), (170, 25), (198, 26), (226, 28)], False, 5)
        big_wing(a, (94, 82), (109, 68), (110, 44), [(136, 38), (120, 41), (104, 41), (88, 39), (74, 37)], [(64, 34), (38, 27), (10, 25), (-18, 26), (-46, 28)], False, 5)
        ruffle(a, 70, 78, 28)
        king_head(a, 69, 60, eyes_wide, 0, 5, 0)
    else:
        for d in (-30, -58, -44):
            quill(a, (96, 96), d, 26, 6, BARK, DIRT[4])
        a.limb([(62, 104), (46, 108)], [9, 4.6], CHEST, sep=INK, full=True)
        talons(a, 42, 108, ((-8, -7), (-10, 1), (-4, 8)))
        mantle(a, [(86, 64), (98, 84), (104, 100)], [(102, 60), (126, 78), (133, 94)], 5, 5, 20, 18, True)
        breast(a, [(48, 64), (70, 60), (92, 66), (100, 94), (92, 109), (72, 114), (54, 108), (46, 90)])
        talons(a, 80, 113, ((-9, 4.4), (8, 4.4), (-0.6, 6)), 0.95)
        big_wing(a, (50, 70), (34, 72), (22, 64), [(120, 16), (146, 18), (170, 18), (194, 18)], [(214, 22), (236, 24), (256, 24)])
        big_wing(a, (94, 70), (110, 66), (120, 56), [(84, 20), (62, 20), (38, 21), (14, 20)], [(-8, 22), (-30, 26), (-50, 28)])
        for s in (-1, 1):
            a.limb([(70 + s * 16, 68), (62.5 + s * 8.5, 84 + s * 4)], [1.4, 1.4], RED[1:], sep=INK, full=True)
        crescent(a, 59, 92, 24, 13)
        ruffle(a, 72, 62, 30, 8, 2)
        king_head(a, 70, 40, eyes_hurt, 9, 8, 4)
    plug(a, 24)
    a = finish(a, KFOOT)
    if name == "dark":
        a = shadow(a)
    if name == "hurt":
        over(a, lambda c: mallet(c, (14, 34), 60, 13))
        over(a, lambda c: c.limb([(118, 22), (124, 14)], [1.2, 1.2], [DIRT[2], DIRT[5]]))
        for i, (x, y, d) in enumerate(((30, 18, 40), (134, 34, 110), (12, 108, 20))):
            plume(a, x, y, d, 11, CLOAK if i % 2 == 0 else BARK, 2.4)
    if name == "ready":
        streak(a, [[(28, 40), (26, 48), (30, 56)], [(110, 36), (113, 44), (110, 52)]], IV[2])
    return a


def shadow(a: Big) -> Big:
    """몸을 밤빛 두세 단계로 눌러 그림자로 만들고 두 눈만 켠다"""
    px = np.array(a.cv.im)
    solid = px[:, :, 3] > 0
    lum = px[:, :, :3] @ np.array([0.3, 0.59, 0.11])
    b = Big(a.w, a.h)
    b._put(solid, (lum > 70).astype(int) + (lum > 170), [VOID[0], NIGHT[0], NIGHT[1]])
    # 어두운 숲에서도 윤곽이 남게 왼쪽 위에 달빛 한 줄
    inner = solid & np.roll(solid, 1, 0) & np.roll(solid, 1, 1)
    edge = inner & ~(np.roll(inner, 1, 0) & np.roll(inner, 1, 1))
    paint(b, edge, NIGHT[2])
    for x, y, r in ((48, 39, 9.4), (71, 39, 11)):
        b.ell(x, y, r + 2, r + 2, [FOX[0]])
        b.ell(x, y, r + 0.6, r + 0.6, [FOX[1]])
        b.ell(x, y, r - 0.6, r - 0.6, [FIRE[2], FIRE[3], FIRE[4]], bias=0.16)
        b.ell(x - 1, y, r * 0.34, r * 0.34, [INK])
        b.stamp(x - 4, y - 5, [(0, 0), (1, 0), (0, 1), (1, 1)], WHITE)
    return b


KING_COLS = ("idle", "breathe", "ready", "strike", "cast", "hurt", "dark")
MOBS: dict[str, Callable[[int], Big]] = {"owl": owl, "scops": scops, "wildcat": wildcat, "flyingsq": flyingsq}


# ================================================================ 노리개
def charm() -> Cv:
    """부엉이 눈. 호박 구슬을 박은 둥근 노리개"""
    a = Big(24, 24)
    # 술
    for x, e in ((8, 21), (16, 21), (12, 22)):
        a.limb([(12, 15), (x, e)], [1.2, 1.4], RED[1:], sep=INK, full=True)
    # 귀깃처럼 솟은 놋쇠 장식
    for s in (-1, 1):
        a.limb([(12 + s * 4, 5), (12 + s * 7, 1.6)], [2, 0.6], GOLD[:3] if s > 0 else GOLD[1:], sep=INK, full=True)
    a.ell(12, 10, 7.8, 7.8, GOLD, sep=INK, full=True)
    a.ell(12, 10, 6.2, 6, [DIRT[0]])
    a.ell(12, 10, 5.4, 5.2, AMBER, bias=0.16)
    a.stamp(11, 8, [(0, 0), (1, 0), (-1, 1), (0, 1), (1, 1), (2, 1), (-1, 2), (0, 2), (1, 2), (2, 2), (-1, 3), (0, 3), (1, 3), (2, 3), (0, 4), (1, 4)], INK)
    a.stamp(9, 7, [(0, 0), (1, 0), (0, 1)], WHITE)
    a.stamp(15, 13, [(0, 0)], FIRE[4])
    a.outline()
    return a.cv


# ================================================================ 저장
AIR = {"owl": (0, 0), "scops": (0, 0), "wildcat": (0, 0), "flyingsq": (8, 14)}


def inspect(name: str, cv: Cv, low: tuple[int, int]) -> None:
    """반투명, 잘림, 발바닥 높이를 본다"""
    px = np.array(cv.im)
    assert set(np.unique(px[:, :, 3])) <= {0, 255}, f"{name}: 반투명 픽셀"
    edge = np.concatenate([px[0], px[-1], px[:, 0], px[:, -1]])
    cut = (edge[:, 3] > 0) & (edge != rgba(INK)).any(-1)
    assert not cut.any(), f"{name}: 가장자리 잘림 {int(cut.sum())}px"
    y = int(np.nonzero(px[:, :, 3])[0].max())
    assert low[0] <= y <= low[1], f"{name}: 아래 끝 y={y}, 기대 {low}"


def main() -> None:
    mobs = {n: [draw(f).cv for f in range(MOB_COLS)] for n, draw in MOBS.items()}
    lord = [eagleowl(n).cv for n in KING_COLS]
    small, big, icon = sheet(list(mobs.values()), FW, FH), sheet([lord], KW, KH), charm()
    if "--preview" in sys.argv:
        gallery(Path(sys.argv[sys.argv.index("--preview") + 1]), small, big, icon.im)
    for n, row in mobs.items():
        lo, hi = AIR[n]
        for f, cv in enumerate(row):
            inspect(f"{n} {f}", cv, (FOOT - hi, FOOT - lo))
    for n, cv in zip(KING_COLS, lord):
        inspect(f"eagleowl {n}", cv, (KFOOT, KFOOT))
    for im in (small, big, icon.im):
        assert not off_palette(im), f"팔레트 밖 색 {off_palette(im)}"
    top = int(np.nonzero(np.array(lord[0].im)[:, :, 3])[0].min())
    save(small, "mobs_owlwood.png", {"fw": FW, "fh": FH, "rows": list(mobs)})
    save(big, "boss_eagleowl.png", {
        "fw": KW, "fh": KH, "ox": 66, "oy": KFOOT + 1, "tall": KFOOT + 1 - top, "rows": [{c: i for i, c in enumerate(KING_COLS)}],
    })


def gallery(to: Path, small: Image.Image, big: Image.Image, icon: Image.Image) -> None:
    """4배 그림과 1배 그림, 검은 윤곽, 노리개를 밝은 바탕과 어두운 바탕에 모은다"""
    light, dark = "#606c3c", "#30281f"
    page = Image.new("RGBA", (KW * 16, 192 * 4 + KH * 8 + 150), rgba(dark))

    def put(im: Image.Image, x: int, y: int, k: int, bg: str, to_: Image.Image = page) -> None:
        cell = Image.new("RGBA", im.size, rgba(bg))
        cell.alpha_composite(im)
        to_.paste(cell.resize((im.width * k, im.height * k), Image.Resampling.NEAREST), (x, y))

    def black(im: Image.Image) -> Image.Image:
        out = Image.new("RGBA", im.size, (0, 0, 0, 0))
        out.paste(Image.new("RGBA", im.size, rgba(INK)), (0, 0), im.getchannel("A"))
        return out

    n = len(KING_COLS)
    put(small, 0, 0, 4, light)
    put(small, 970, 0, 4, dark)
    put(icon, 1940, 0, 8, light)
    put(icon, 1940, 200, 8, dark)
    put(icon, 1940, 400, 1, light)
    for i in range(n):
        put(big.crop((i * KW, 0, (i + 1) * KW, KH)), i % 4 * KW * 4, 768 + i // 4 * KH * 4, 4, light if i % 2 == 0 else dark)
    # 남는 칸에는 어둠에 숨은 모습을 밝은 바탕과 견주어 둔다
    put(big.crop((6 * KW, 0, 7 * KW, KH)), 3 * KW * 4, 768 + KH * 4, 4, dark)
    y = 768 + KH * 8 + 10
    put(big.crop((0, 0, KW * 4, KH)), 0, y, 1, light)
    put(big.crop((KW * 4, 0, KW * n, KH)), 580, y, 1, dark)
    for r in range(4):
        put(small.crop((0, r * FH, 240, (r + 1) * FH)), 1165 + r % 2 * 245, y + r // 2 * 50, 1, light if r < 2 else dark)
        put(black(small).crop((0, r * FH, 144, (r + 1) * FH)), 1665 + r % 2 * 150, y + r // 2 * 50, 1, light)
    put(black(big).crop((0, 0, KW * 2, KH)), 1970, y, 1, light)
    to.mkdir(parents=True, exist_ok=True)
    page.convert("RGB").save(to / "all.png")
    for file, im, k in (("mobs.png", small, 6), ("king_a.png", big.crop((0, 0, KW * 3, KH)), 5), ("king_b.png", big.crop((KW * 3, 0, KW * n, KH)), 4)):
        one = Image.new("RGBA", (im.width * k, im.height * k))
        put(im, 0, 0, k, light if file != "king_b.png" else dark, one)
        one.convert("RGB").save(to / file)


if __name__ == "__main__":
    main()
