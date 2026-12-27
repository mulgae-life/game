"""갯벌의 몹 넷(짱뚱어, 낙지, 소라게, 농게)과 왕 먹물 선생, 노리개 먹물 벼루.

실행: python3 tools/art/den_mudflat.py [--preview 폴더]
결과: public/assets/mobs_mudflat.png/json(48x48, 다섯 칸씩 일곱 줄. 낙지는 연장을 놓치고 소라게는 집을 잃는다),
      public/assets/boss_inkmaster.png/json(144x128, 한 줄 여덟 칸)
칸은 서기, 숨쉬기, 이동·준비, 공격, 맞음. 모두 왼쪽을 본다. 발바닥 외곽선은 y=45.
"""
from __future__ import annotations

import math
import sys
from contextlib import contextmanager
from pathlib import Path
from typing import Callable, Iterator, Sequence

import numpy as np
from PIL import Image

from boss_kit import Big, finish, plug, polar
from mob_kit import WHITE, Pt, Ramp, check, paint, spline
from pix import INK, PAL, Cv, off_palette, rgba, save, sheet

P = PAL
DIRT, PAPER, IV, BRASS, RED, ROSE = P["dirt"], P["paper"], P["ivory"], P["brass"], P["red"], P["rose"]
NIGHT, TEAL, PUR, BLUE, STEEL, ROCK = P["night"], P["teal"], P["purple"], P["blue"], P["steel"], P["rock"]
HAIR, LACQ, FF, FIRE, GLOW = P["hair"], P["lacquer"], P["foxfire"], P["fire"], P["glow"][0]

FOOT = 45  # 발바닥 외곽선이 놓이는 줄
MUD = [ROCK[2], ROCK[3], ROCK[4], ROCK[5]]
WOOD = [DIRT[0], DIRT[1], DIRT[3], DIRT[4]]


# ================================================================ 함께 쓰는 붓
def over(a: Big, draw: Callable[[Big], object]) -> None:
    """다 그린 그림 위에 따로 외곽선을 두른 조각을 얹는다"""
    c = Big(a.w, a.h)
    draw(c)
    a.cv.paste(c.outline().cv, 0, 0)


def streak(a: Big, lines: Sequence[Sequence[Pt]], c: str = WHITE) -> None:
    """외곽선 없는 움직임 선. 칸 가장자리 한 줄은 비운다"""
    inside = (a.xx > 0) & (a.xx < a.w - 1) & (a.yy > 0) & (a.yy < a.h - 1)
    for ln in lines:
        a.line(ln, c, inside)


def spark(a: Big, x: int, y: int, c: str = BRASS[3]) -> None:
    a.cv.dots([(x, y), (x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)], c)


def drop(a: Big, x: float, y: float, k: float = 1) -> None:
    """물방울이나 식은땀"""
    over(a, lambda c: c.limb([(x + 0.4, y - 2 * k), (x, y), (x, y + 1)], [0.6, 1.2 * k, 1.5 * k], [BLUE[3], BLUE[4], WHITE], bias=0.2))


def clod(a: Big, x: float, y: float, r: float, w: float = 1) -> None:
    """튀어 오른 펄 한 덩이"""
    over(a, lambda c: c.ell(x, y, r * w, r, MUD))


@contextmanager
def local(a: Big, x: float, y: float, rot: float = 0) -> Iterator[None]:
    """(x, y)를 원점으로 삼아 그린다"""
    keep = a.ang, a.piv, a.off
    a.pose(rot, (0, 0), (x, y))
    yield
    a.ang, a.piv, a.off = keep


# 자루나 정수리에 솟은 동그란 눈. s는 눈꺼풀 빛깔
EYES = {
    "open": [".kkkkk.", "kwwwwwk", "kwkkwwk", "kwkkwwk", "kwwwwwk", ".kkkkk."],
    "shut": [".kkkkk.", "ksssssk", "ksssssk", "kkkkkkk", "ksssssk", ".kkkkk."],
    "low": [".kkkkk.", "ksssssk", "kkkkkkk", "kwkkwwk", "kwwwwwk", ".kkkkk."],
    "madL": [".kkkkk.", "kwwsssk", "kwkkssk", "kwkkwwk", "kwwwwwk", ".kkkkk."],
    "madR": [".kkkkk.", "kssswwk", "kskkwwk", "kwkkwwk", "kwwwwwk", ".kkkkk."],
    "sadL": [".kkkkk.", "kssswwk", "kskkwwk", "kwkkwwk", "kwwwwwk", ".kkkkk."],
    "sadR": [".kkkkk.", "kwwsssk", "kwkkwsk", "kwkkwwk", "kwwwwwk", ".kkkkk."],
    "ouchL": [".kkkkk.", "kkwwwwk", "kwkkwwk", "kwwwkwk", "kwkkwwk", "kkwwwwk", ".kkkkk."],
    "ouchR": [".kkkkk.", "kwwwwkk", "kwwkkwk", "kwkwwwk", "kwwkkwk", "kwwwwkk", ".kkkkk."],
    "dot": [".kkkkk.", "kwwwwwk", "kwwkwwk", "kwwwwwk", "kwwwwwk", ".kkkkk."],
    "far": [".kkkkk.", "kwwwwwk", "kwwwkkk", "kwwwkkk", "kwwwwwk", ".kkkkk."],
}


def eye(a: Big, x: float, y: float, kind: str, lid: str) -> None:
    """(x, y)는 눈알 가운데. 둘레의 먹선은 이미 칠한 자리에만 긋는다. 빈 자리까지 그으면 외곽선과 겹쳐 물안경이 된다"""
    rows = EYES[kind]
    cx, cy = a.ip(x, y)
    solid = a._alpha()
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            px, py = cx - 3 + i, cy - 3 + j
            if ch == "." or not (0 <= px < a.w and 0 <= py < a.h):
                continue
            if (i in (0, 6) or j in (0, len(rows) - 1)) and not solid[py, px]:
                continue
            a.cv.px(px, py, {"k": INK, "w": WHITE, "s": lid}[ch])


def bulge(a: Big, x: float, y: float, kind: str, ramp: Ramp) -> None:
    """살갗째 솟은 눈두덩에 박힌 눈. 흰자 둘레에 살빛이 남는다"""
    a.ell(x, y, 4.3, 4.2, ramp, sep=INK, full=True, bias=0.1)
    cx, cy = a.ip(x, y)
    a.cv.grid(cx - 2, cy - 2, [r[1:6] for r in EYES[kind][1:-1]], {"k": INK, "w": WHITE, "s": ramp[-1]})


def marks(a: Big, x: float, y: float, rows: Sequence[str], legend: dict[str, str]) -> None:
    """글자 지도의 가운데를 (x, y)에 맞춘다"""
    cx, cy = a.ip(x, y)
    a.cv.grid(cx - len(rows[0]) // 2, cy - len(rows) // 2, rows, legend)


# ================================================================ 짱뚱어
SKIP = [NIGHT[1], NIGHT[2], NIGHT[3], NIGHT[4]]
SKIP_FAR = [NIGHT[1], NIGHT[2], NIGHT[3]]
SAIL = [BLUE[1], BLUE[2], BLUE[3], BLUE[4]]
CREAM = [PAPER[1], PAPER[3], IV[3], WHITE]
SHORTS = [RED[1], RED[2], RED[3]]


def sail(a: Big, base: tuple[Pt, Pt], tips: Sequence[Pt]) -> None:
    """돛처럼 세운 등지느러미. 살 사이는 패였고 푸른 점이 박혔다"""
    (x0, y0), (x1, y1) = base
    edge: list[Pt] = []
    n = len(tips) - 1
    for i, t in enumerate(tips):
        edge.append(t)
        if i < n:
            u = tips[i + 1]
            edge.append(((t[0] + u[0]) / 2 * 0.9 + (x0 + x1) / 2 * 0.1, (t[1] + u[1]) / 2 * 0.9 + (y0 + y1) / 2 * 0.1))
    m = a.puff(a.shape([base[0], *edge, base[1]], False), SAIL, 5, sep=INK, full=True, bias=0.04)
    for i, t in enumerate(tips):
        k = i / n
        b = (x0 + (x1 - x0) * k, y0 + (y1 - y0) * k)
        a.line([b, t], BLUE[1], m)
    for i in range(n):
        for k in (0.42, 0.74):
            u = (i + 0.5) / n
            bx, by = x0 + (x1 - x0) * u, y0 + (y1 - y0) * u
            tx, ty = (tips[i][0] + tips[i + 1][0]) / 2, (tips[i][1] + tips[i + 1][1]) / 2
            a.px([(bx + (tx - bx) * k, by + (ty - by) * k)], FF[3])


def sled(a: Big, x: float, y: float, rot: float = 0) -> None:
    """널배. 앞코가 들린 긴 널빤지. (x, y)는 널 가운데"""
    with local(a, x, y, rot):
        m = a.limb([(-20, -6), (-16.4, -1.6), (-9, 0), (6, 0), (19, -0.4)], [1.6, 1.8, 1.9, 1.9, 1.7], WOOD, sep=INK, full=True, bias=0.12)
        a.line([(-12, 1), (16, 1)], DIRT[1], m)


def skip_head(a: Big, x: float, y: float, eyes: tuple[str, str], mouth: str, pop: float = 0) -> None:
    """정수리에 눈이 튀어나온 넓적한 얼굴. pop은 눈이 솟은 정도"""
    m = a.shape([(x - 11, y + 1), (x - 9, y - 4), (x - 3, y - 6.6), (x + 5, y - 6), (x + 10, y - 1), (x + 9, y + 5), (x + 2, y + 7.4), (x - 7, y + 6.4)], n=6)
    a.puff(m, SKIP, 6, sep=INK, full=True, bias=0.1)
    a.puff(m & (a.yy > a.at(x, y + 2.4)[1]), CREAM, 4, bias=0.06)
    bulge(a, x + 4.6, y - 7.4 - pop, eyes[1], SKIP)
    bulge(a, x - 4.4, y - 6.4 - pop, eyes[0], SKIP)
    for dx, dy in ((4, -2), (0, -3), (1, -1)):
        a.px([(x + dx, y + dy)], FF[2])
    # 아가미 뚜껑. 이것이 없으면 개구리로 보인다
    a.line([(x + 6, y - 4), (x + 8, y - 1), (x + 8, y + 3), (x + 6, y + 6)], INK, m)
    a.line([(x + 7, y - 4), (x + 9, y - 1), (x + 9, y + 2)], BLUE[3], m)
    if mouth == "open":
        o = a.ell(x - 4, y + 3.4, 6, 3.6, [RED[0]], sep=INK, full=True)
        a.ell(x - 3, y + 5.6, 3.6, 1.8, [ROSE[1], ROSE[2]], clip=o)
        a.line([(x - 8, y + 1), (x, y + 1)], WHITE, o)
    elif mouth == "grit":
        marks(a, x - 3, y + 3, ["kkkkkkkkkkk", "kwwkwwkwwk.", ".kkkkkkkk.."], {"k": INK, "w": WHITE})
    elif mouth == "wail":
        marks(a, x - 2, y + 4, [".kkkkkk.", "kmmmmmmk", "kmttttmk", ".kttttk.", "..kttk..", "...kk..."], {"k": INK, "m": RED[0], "t": ROSE[2]})
    else:
        a.line([(x - 10, y + 1), (x - 8, y + 3), (x - 1, y + 3), (x + 4, y + 1), (x + 5, y)], INK)
        a.px([(x - 6, y + 4), (x - 5, y + 4)], WHITE)
    a.px([(x + 5, y + 3), (x + 6, y + 3)], ROSE[2])


def plank(a: Big, x: float, y: float, rot: float = 0) -> None:
    """날아간 널배. 윗면이 보여야 막대기가 아니라 널로 읽힌다"""
    with local(a, x, y, rot):
        a.poly([(-20, 1), (16, 1), (21, -4), (21, -2), (16, 4), (-20, 4)], DIRT[1])
        m = a.poly([(-20, 1), (-14, -4), (21, -4), (16, 1)], DIRT[4])
        a.line([(-13, -4), (20, -4)], DIRT[5], m)
        a.line([(-15, -1), (17, -1)], DIRT[3], m)
        for u in (-9, 9):
            for d in (0, 1):
                a.line([(u + d, 1), (u + 6 + d, -4)], DIRT[2], m)


def flipper(a: Big, pts: Sequence[Pt], far: bool = False) -> None:
    """팔 노릇을 하는 가슴지느러미"""
    a.limb(pts, [2.2, 1.9, 1.7][: len(pts)], SKIP_FAR if far else SKIP, sep=INK, full=True)
    # 손이 아니라 살이 벌어진 부채꼴 지느러미
    (px, py), (x, y) = pts[-2:]
    t = -math.degrees(math.atan2(y - py, x - px))
    fan = [polar((x, y), t + d, r) for d, r in ((66, 3), (36, 4.2), (0, 4.4), (-36, 4.2), (-66, 3))]
    m = a.puff(a.shape([polar((x, y), t + 180, 1.4), *fan], False), SAIL[:3] if far else SAIL[1:], 3, sep=INK, full=True, bias=0.1)
    a.line([(x, y), polar((x, y), t, 5)], BLUE[1], m)


def skip_leg(a: Big, hip: Pt, knee: Pt, foot: Pt, far: bool = False) -> None:
    a.limb([hip, knee, foot], [3, 2.4, 1.7], SKIP_FAR if far else SKIP, sep=INK, full=True)
    a.limb([hip, ((hip[0] + knee[0]) / 2, (hip[1] + knee[1]) / 2)], [3.8, 3.4], SHORTS[:2] if far else SHORTS, sep=INK, full=True)


def skip_tail(a: Big, pts: Sequence[Pt], tips: Sequence[Pt]) -> None:
    x, y = pts[-1]
    a.puff(a.shape([(x - 1, y + 1), *tips, (x + 1, y + 1)], False), SAIL[:3], 3, sep=INK, full=True)
    a.limb(pts, [4.4, 3, 1.7], SKIP, sep=INK, full=True)


def mudskipper(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        skip_tail(a, [(29, 36), (37, 36), (42, 31 + b * 2)], [(38, 26 + b * 3), (42, 23 + b * 3), (46, 27 + b * 2)])
        sail(a, ((23, 22 + b), (34, 33 + b)), [(27 + b * 2, 10 + b * 4), (33 + b * 2, 10 + b * 4), (38 + b, 14 + b * 3), (41, 20 + b * 2), (39, 26 + b)])
        flipper(a, [(19, 30 + b), (12, 32 + b), (6, 35)], True)
        sled(a, 23, 42.8)
        skip_leg(a, (30, 36), (33, 40), (38, 40.4), True)
        m = a.limb([(21, 28 + b), (28, 35 + b * 0.4)], [7, 6], SKIP, sep=INK, full=True)
        a.limb([(17, 30 + b), (23, 38)], [4, 3.6], CREAM, clip=m)
        # 한쪽 무릎은 널배 위에
        skip_leg(a, (28, 36.4), (21, 40), (29, 41))
        skip_head(a, 16, 21 + b * 2, ("shut", "shut") if b else ("open", "open"), "smile", 0.4)
        flipper(a, [(24, 30 + b), (18, 35 + b * 0.6), (10, 37)])
    elif f == 2:
        # 몸을 낮추고 뒷발로 펄을 민다
        skip_tail(a, [(30, 33), (37, 28), (41, 22)], [(36, 17), (41, 13), (45, 18)])
        sail(a, ((22, 26), (33, 33)), [(29, 12), (34, 15), (38, 20), (39, 26)])
        flipper(a, [(18, 32), (12, 34), (7, 36)], True)
        sled(a, 22, 42.8)
        m = a.limb([(21, 32), (30, 35)], [6.6, 6], SKIP, sep=INK, full=True)
        a.limb([(18, 35), (27, 39)], [4, 3.4], CREAM, clip=m)
        skip_leg(a, (31, 36), (37, 36), (43, 42.6))
        skip_leg(a, (27, 37), (20, 40), (27, 41))
        skip_head(a, 16, 27, ("madL", "madR"), "grit", 0.6)
        flipper(a, [(23, 34), (17, 38), (10, 38)])
    elif f == 3:
        # 앞코를 들고 미끄러진다
        skip_tail(a, [(33, 29), (40, 26), (43, 20)], [(38, 14), (43, 12), (46, 16)])
        sail(a, ((24, 18), (36, 26)), [(29, 2), (35, 3), (40, 8), (43, 15), (42, 21)])
        sled(a, 24, 38, 9)
        m = a.limb([(22, 23), (32, 30)], [6.8, 6], SKIP, sep=INK, full=True)
        a.limb([(19, 27), (28, 34)], [4, 3.6], CREAM, clip=m)
        skip_leg(a, (33, 31), (39, 35), (44, 38), True)
        skip_leg(a, (30, 32), (24, 36), (32, 37.6))
        skip_head(a, 14, 18, ("open", "open"), "open", 0)
        flipper(a, [(24, 25), (18, 30), (9, 31)])
    else:
        # 널배에 거꾸로 깔렸다가 엉덩방아를 찧었다
        skip_tail(a, [(29, 38), (37, 41), (42, 36)], [(39, 31), (44, 29), (46, 34)])
        sail(a, ((26, 24), (34, 36)), [(33, 18), (38, 18), (41, 23), (40, 30)])
        flipper(a, [(27, 32), (34, 28), (37, 22)], True)
        m = a.limb([(22, 30), (25, 38)], [6.8, 6.4], SKIP, sep=INK, full=True)
        a.limb([(19, 32), (22, 40)], [4, 4.2], CREAM, clip=m)
        skip_leg(a, (27, 40), (22, 41), (15, 40), True)
        skip_leg(a, (24, 41), (16, 42), (8, 41))
        flipper(a, [(17, 32), (9, 32), (5, 26)])
        skip_head(a, 20, 24, ("ouchL", "ouchR"), "wail", 0)
    plug(a, 3)
    a = finish(a, FOOT)
    if f == 0:
        a.cv.dots([(5, 30), (4, 29)], WHITE)
    elif f == 2:
        for x, y, r in ((44, 33, 1.6), (45, 27, 1)):
            clod(a, x, y, r)
        over(a, lambda c: c.puff(c.shape([(38, 44), (40, 41), (43, 42), (45, 38), (46, 44)], False) & (c.yy < 45), MUD, 3))
    elif f == 3:
        over(a, lambda c: c.puff(c.shape([(2, 44), (3, 37), (6, 40), (9, 33), (12, 39), (16, 38), (20, 42), (32, 43), (36, 44)], False), MUD, 4))
        for x, y, r in ((3, 30, 1.5), (7, 27, 1), (14, 33, 1.2)):
            clod(a, x, y, r)
        streak(a, [[(38, 42), (46, 43)], [(42, 40), (46, 40)]])
    elif f == 4:
        over(a, lambda c: plank(c, 24, 7.6, -7))
        streak(a, [[(8, 18), (5, 16)], [(38, 14), (41, 16)]])
        clod(a, 3, 14, 1.4)
        clod(a, 44, 12, 1.2)
    return a


# ================================================================ 낙지
# 잿빛은 젖어 번들거리는 밝은 면에만 쓴다. 중간 단계에 넣으면 살갗에 때가 낀 듯 얼룩진다
SQUID = [PUR[1], PUR[2], PUR[3], STEEL[4]]
SQUID_FAR = [PUR[1], PUR[2], PUR[3]]
BAND = [RED[1], RED[2], RED[3]]
PAIL = [STEEL[1], STEEL[2], STEEL[3], STEEL[4]]
RAKE = [PAPER[0], PAPER[2], PAPER[3]]


def hoe(a: Big, x: float, y: float, rot: float = 0) -> None:
    """호미. (x, y)는 쥔 자리, 날은 왼쪽을 본다"""
    with local(a, x, y, rot):
        a.puff(a.shape([(2, -12), (1, -9), (-3, -7), (-8, -2.6), (-7.6, -9), (-3, -12.6)], False), PAIL, 3, sep=INK, full=True, bias=0.1)
        a.limb([(0.6, -11), (1.4, -8), (0, -5)], [0.9, 0.9, 0.9], STEEL[2:4], sep=INK, full=True)
        a.limb([(0, -5), (0, 4)], [1.6, 1.8], WOOD, sep=INK, full=True)


def rake(a: Big, x: float, y: float, rot: float = 0) -> None:
    """갈퀴. 살 사이가 트여야 빗자루로 보이지 않는다"""
    with local(a, x, y, rot):
        a.limb([(0, 7), (0, -6)], [1.3, 1.3], WOOD, sep=INK, full=True)
        for d in (-4.4, 0, 4.4):
            a.limb([(d, -8), (d, -13)], [0.9, 0.7], RAKE[1:], sep=INK, full=True)
        a.limb([(-4.6, -7.6), (4.6, -7.6)], [1.3, 1.3], RAKE, sep=INK, full=True)


def pail(a: Big, x: float, y: float, rot: float = 0, full: bool = True) -> None:
    """양동이. (x, y)는 손잡이를 쥔 자리"""
    with local(a, x, y, rot):
        a.limb([(-4.4, 4), (-3, 0.4), (3, 0.4), (4.4, 4)], [0.7] * 4, STEEL[2:4], sep=INK, full=True)
        m = a.puff(a.shape([(-5.4, 4), (5.4, 4), (4, 12), (-4, 12)], False), PAIL, 4, sep=INK, full=True, bias=0.06)
        a.line([(-5, 7), (5, 7)], STEEL[1], m)
        a.ell(0, 4, 5, 1.6, [ROCK[1], ROCK[3]] if full else [STEEL[0]], sep=INK, full=True)


def tentacle(a: Big, pts: Sequence[Pt], r0: float, far: bool = False, side: int = 0, r1: float = 1.3) -> None:
    """가늘어지는 팔. side 쪽에 빨판이 한 줄 보인다"""
    n = len(pts) - 1
    a.limb(pts, [r0 + (r1 - r0) * i / n for i in range(n + 1)], SQUID_FAR if far else SQUID, sep=INK, full=True)
    if side:
        s = spline([a.at(*p) for p in pts], 12)
        for i in range(6, len(s) - 3, 5):
            dx, dy = s[i + 1] - s[i - 1]
            ln = math.hypot(dx, dy) or 1
            r = (r0 + (r1 - r0) * i / len(s)) * 0.5 * side
            a.cv.px(math.floor(s[i][0] - dy / ln * r + 0.5), math.floor(s[i][1] + dx / ln * r + 0.5), GLOW)


def squid_head(a: Big, x: float, y: float, eyes: tuple[str, str], mouth: str, lean: float = 5, tall: float = 18, knot: float = 0) -> None:
    """길쭉한 머리. (x, y)는 두 눈 사이, lean은 정수리가 뒤로 넘어간 정도"""
    m = a.limb([(x, y + 2), (x + lean * 0.35, y - tall * 0.45), (x + lean, y - tall + 6)], [8.4, 9, 6], [*SQUID[:3], PUR[4], STEEL[4]], sep=INK, full=True, bias=-0.06)
    # 물기가 도는 정수리
    a.limb([(x + lean * 0.5 - 4, y - tall * 0.62), (x + lean - 2.6, y - tall + 4)], [0.9, 1.1], [WHITE], clip=m)
    # 살갗의 점. 머리띠 위도 모자가 아니라 머리로 보이게 한다
    for k, dx in ((0.52, 5.4), (0.7, 3), (0.76, 6)):
        px, py = a.ip(x + lean * k + dx, y - tall * k)
        paint(a, m & (a.xx >= px) & (a.xx < px + 2) & (a.yy >= py) & (a.yy < py + 2), PUR[1])
    a.limb([(x - 12, y - 4), (x + 1, y - 7.4), (x + 12, y - 4)], [1.7, 1.8, 1.7], BAND, sep=INK, full=True, clip=m)
    a.limb([(x + 9, y - 5), (x + 14, y - 8 + knot), (x + 16, y - 6 + knot)], [1.4, 1.5, 0.8], BAND, sep=INK, full=True)
    a.limb([(x + 9, y - 5), (x + 14, y - 3 + knot), (x + 15, y + knot)], [1.4, 1.5, 0.8], BAND, sep=INK, full=True)
    eye(a, x - 5, y, eyes[0], PUR[4])
    eye(a, x + 4, y, eyes[1], PUR[4])
    a.px([(x - 8, y + 4), (x - 7, y + 4), (x + 7, y + 4), (x + 8, y + 4)], ROSE[2])
    k = {"k": INK, "m": RED[0], "t": ROSE[2], "w": WHITE, "s": IV[2]}
    if mouth == "hose":
        # 앞으로 쑥 나온 대롱 입
        a.limb([(x - 4, y + 4.6), (x - 9.4, y + 5.4)], [2.2, 2], SQUID[1:], sep=INK, full=True)
        a.px([(x - 11, y + 5), (x - 11, y + 6), (x - 10, y + 5), (x - 10, y + 6)], INK)
    elif mouth == "yell":
        marks(a, x - 1, y + 6, [".kkkkk.", "kmmmmmk", "kmtttmk", ".kkkkk."], k)
    elif mouth == "wavy":
        marks(a, x - 1, y + 6, [".kk.kk.", "k..k..k"], k)
    else:
        marks(a, x - 1, y + 6, ["k.....k", ".kkkkk."], k)


def curl(a: Big, x: float, y: float, s: int = 1, k: float = 1) -> None:
    """빈손이 된 팔을 돌돌 말아 넣은 모양"""
    pts = [(x + s * math.cos(t) * r * k, y + math.sin(t) * r * k) for t, r in ((-2.2, 7), (-0.9, 5.6), (0.4, 5), (1.7, 4.2), (3, 3.2), (4.4, 2.2), (5.6, 1))]
    a.limb(pts, [2.4, 2.2, 2, 1.7, 1.4, 1.2, 0.9], SQUID, sep=INK, full=True)


def feet(a: Big, x: float, spread: float = 1, lift: float = 0) -> None:
    """바닥을 짚은 네 다리"""
    y = 33 + lift
    tentacle(a, [(x + 3, y), (x + 9 * spread, 39), (x + 15 * spread, 43), (x + 18 * spread, 40)], 4, True)
    tentacle(a, [(x - 3, y), (x - 6 * spread, 40), (x - 10 * spread, 43), (x - 13 * spread, 41.6)], 4, True)
    tentacle(a, [(x + 2, y + 1), (x + 6 * spread, 40), (x + 9 * spread, 43.4), (x + 12 * spread, 42.6)], 4.4, side=-1)
    tentacle(a, [(x - 1, y + 1), (x - 2 * spread, 40), (x - 5 * spread, 43.4), (x - 8 * spread, 42.8)], 4.4, side=1)


def octolet(f: int, stage: int = 0) -> Big:
    """stage는 놓친 연장의 수. 양동이, 갈퀴 순으로 잃는다"""
    a = Big(48, 48)
    calm = [("open", "open"), ("sadL", "sadR"), ("dot", "dot")][stage]
    if f in (0, 1):
        b = f
        sway = b * 3
        if stage == 0:
            pail(a, 8, 31 - b)
        feet(a, 27, 0.86, 1)
        if stage < 2:
            tentacle(a, [(31, 35), (38, 36), (42, 30 + b), (41, 25 + b)], 3, side=1)
            rake(a, 41.4, 17 + b * 3, b * 6)
            tentacle(a, [(43, 22.6 + b * 3), (38.4, 21.6 + b * 3)], 1.6)
        else:
            curl(a, 40, 36 + b)
        squid_head(a, 25, 23 + b, ("shut", "shut") if b else calm, ["hose", "wavy", "wavy"][stage], 3 - b * 3, 20 - b, b * 2)
        if stage == 0:
            tentacle(a, [(21, 40), (16, 40), (13, 34 - b), (6, 31 - b)], 2.4)
            hoe(a, 9, 19 + b * 2, -6 - b * 8)
            tentacle(a, [(21, 36.6), (14, 34), (12, 26 + b), (7, 20 + b * 2)], 2.6, side=1)
        elif stage == 1:
            hoe(a, 8, 23 + b * 2, -6 - b * 8)
            tentacle(a, [(20, 35), (13, 35), (11, 28 + b), (6, 24 + b * 2)], 2.8, side=1)
            curl(a, 15, 39 + b * 0.6, -1, 0.66)
        else:
            # 하나 남은 호미를 두 팔로 꼭 쥔다
            hoe(a, 10, 24 + b * 2, -2 - b * 8)
            tentacle(a, [(20, 37), (14, 39), (11, 34 + b), (8, 29 + b * 2)], 2.6, side=1)
            tentacle(a, [(19, 34), (14, 33), (13, 28 + b), (7, 24 + b * 2)], 2.4)
    elif f == 2:
        # 남은 팔을 한꺼번에 치켜든다
        feet(a, 25, 1.05, 1)
        if stage < 2:
            tentacle(a, [(31, 34), (40, 33), (43, 24), (40, 18)], 3, side=1)
            rake(a, 40, 16, 6)
            tentacle(a, [(42, 18), (37.6, 17)], 1.6)
        else:
            tentacle(a, [(31, 34), (40, 33), (43, 25), (39, 22)], 3, side=1)
        if stage == 0:
            # 양동이는 머리 위로 거꾸로 치켜든다. 팔은 머리 뒤로 돈다
            pail(a, 24, 14.6, 184, False)
            tentacle(a, [(31, 28), (33, 20), (31, 14), (22, 14.6)], 2.4)
        squid_head(a, 24, 32, ("madL", "madR"), "smile" if stage == 0 else "wavy", 2, 16, 1)
        tentacle(a, [(18, 40), (9, 40), (4, 32), (8, 22)], 2.7, side=1)
        hoe(a, 9, 18, -14)
        tentacle(a, [(11, 21), (6, 18)], 1.6)
    elif f == 3:
        # 차례로 휘두른다. 호미가 앞, 갈퀴가 가운데, 양동이가 뒤따른다
        a.pose(-14, (26, 44), (3, 0))
        feet(a, 27, 1)
        a.pose()
        if stage < 2:
            tentacle(a, [(34, 28), (34, 10), (26, 5), (19, 9)], 3, side=-1)
            rake(a, 17, 12, -78)
            tentacle(a, [(20, 13), (17, 8.6)], 1.6)
        if stage == 0:
            tentacle(a, [(35, 30), (42, 28), (44, 20), (41, 14)], 2.8)
            pail(a, 39, 12, -150)
            tentacle(a, [(43, 12), (38, 11)], 1.6)
        elif stage == 2:
            tentacle(a, [(35, 30), (42, 28), (44, 20), (41, 15)], 2.8, side=1)
        a.pose(-14, (26, 44), (3, 0))
        squid_head(a, 27, 28, ("madL", "madR"), "yell", 6, 16, -2)
        a.pose()
        tentacle(a, [(20, 34), (13, 36), (9, 32)], 3, side=1)
        hoe(a, 10, 32, -70)
        tentacle(a, [(12, 34), (8, 30)], 1.6)
        if stage == 1:
            curl(a, 38, 33, 1, 0.7)
    else:
        a.pose(12, (26, 44), (-1, 0))
        feet(a, 25, 0.95)
        squid_head(a, 24, 27, ("ouchL", "ouchR"), "yell", 5, 17, -3)
        a.pose()
        if stage < 2:
            # 팔이 서로 엉켜 묶였다
            tentacle(a, [(16, 34), (22, 39), (31, 38), (36, 32), (42, 32)], 2.6, side=1)
            tentacle(a, [(33, 35), (26, 40), (17, 38), (11, 33), (6, 35)], 2.6)
            a.ell(24, 38.6, 3.2, 2.6, SQUID, sep=INK, full=True)
        else:
            # 마지막 호미마저 놓치고 두 팔을 허우적댄다
            tentacle(a, [(18, 36), (10, 39), (5, 33), (8, 26)], 2.8, side=1)
            tentacle(a, [(33, 36), (41, 38), (45, 31), (42, 24)], 2.8, side=-1)
    plug(a, 3)
    a = finish(a, FOOT)
    if f in (0, 1) and stage:
        drop(a, 13, 7 + f * 4)
        if stage == 2:
            drop(a, 40, 12 + f * 4)
    elif f == 2:
        if stage:
            streak(a, [[(17, 9), (15, 6)], [(24, 7), (24, 3)], [(31, 9), (33, 6)]])
    elif f == 3:
        streak(a, [[(2, 24), (1, 28)], [(5, 39), (8, 42)]])
    elif f == 4:
        over(a, lambda c: hoe(c, *((9, 28, 20) if stage < 2 else (15, 14, 40))))
        if stage < 2:
            over(a, lambda c: rake(c, 32, 8, 84))
        if stage == 0:
            over(a, lambda c: pail(c, 16, 1.6, 14, False))
        spark(a, *((4, 41) if stage < 2 else (36, 9)))
    return a


# ================================================================ 소라게
KETTLE = [BRASS[0], BRASS[1], BRASS[2], BRASS[3], FIRE[4]]
SHRIMP = [ROSE[0], ROSE[1], ROSE[2], GLOW]
SHRIMP_FAR = [ROSE[0], ROSE[1], ROSE[2]]
SOFT = [ROSE[1], ROSE[2], GLOW, WHITE]


def pincer(a: Big, x: float, y: float, rot: float = 0, gap: float = 1, k: float = 1, ramp: Ramp = SHRIMP, tip: str = WHITE) -> None:
    """집게. (x, y)는 손목이고 왼쪽으로 벌어진다. gap은 벌어진 정도"""
    with local(a, x, y, rot):
        a.limb([(-4 * k, 1.4 * k), (-8 * k, (2.4 + gap * 0.5) * k), (-12.4 * k, (0.6 + gap * 0.4) * k)], [2.8 * k, 2 * k, 0.7], ramp, sep=INK, full=True)
        a.limb([(-4 * k, -1.6 * k), (-8 * k, (-3 - gap) * k), (-12.4 * k, (-0.8 - gap) * k)], [2.8 * k, 2.1 * k, 0.7], ramp, sep=INK, full=True)
        a.ell(-3 * k, 0, 4 * k, 3.7 * k, ramp, sep=INK, full=True)
        a.ell(-4.6 * k, 0, 3 * k, 3 * k, ramp, bias=0.05)
        a.px([(-12 * k, (0.6 + gap * 0.4) * k), (-12 * k, (-0.8 - gap) * k)], tip)


def kettle(a: Big, x: float, y: float, rot: float = 0, bail: float = 0) -> None:
    """찌그러진 양은 주전자. (x, y)는 몸통 가운데. 주둥이가 앞이고 손잡이는 뒤로 젖혀졌다"""
    with local(a, x, y, rot):
        a.limb([(8, -9), (16, -13 + bail), (19, -6 + bail), (14, 1)], [1.2, 1.3, 1.3, 1.2], KETTLE[1:4], sep=INK, full=True)
        a.limb([(15.6, -12.4 + bail), (18.6, -8 + bail)], [1.8, 1.8], [HAIR[0], HAIR[1], HAIR[2]], sep=INK, full=True)
        a.limb([(-9, 4), (-16, 1), (-19, -6), (-21, -9)], [4.4, 3.2, 2.2, 2], KETTLE, sep=INK, full=True)
        a.ell(-21.4, -9.6, 2.6, 1.5, [BRASS[0], HAIR[0]], rot=-24, sep=INK, full=True)
        m = a.shape([(-15, 3), (-13, -5), (-8, -10), (7, -10), (12.4, -6), (13, -1), (15, 4), (12, 10), (0, 11), (-12, 10)], n=6)
        a.puff(m, KETTLE, 9, sep=INK, full=True, bias=0.02)
        # 우그러진 자리
        d = a.shape([(3, -4), (9, -6), (11, -1), (8, 3), (3, 2)], n=6) & m
        a.puff(d, KETTLE[:3], 4, bias=-0.3)
        a.line([(3, 2), (7, 4), (11, 1)], BRASS[3], m)
        a.line([(-13, 7), (0, 8), (13, 7)], BRASS[0], m)
        # 기운 자리에 붙인 반창고
        a.limb([(-7, 1), (-2, 5)], [1.6, 1.6], [PAPER[2], IV[3]], sep=BRASS[0], full=True)
        a.limb([(-2, 1), (-7, 5)], [1.6, 1.6], [PAPER[3], IV[3]], sep=BRASS[0], full=True)
        a.limb([(-9, -10), (0, -9), (8, -10)], [1.2, 1.3, 1.2], KETTLE[2:], sep=INK, full=True)


def lid(a: Big, x: float, y: float, rot: float = 0) -> None:
    with local(a, x, y, rot):
        a.ell(0, -4.4, 2, 1.8, [HAIR[0], HAIR[1], HAIR[3]], sep=INK, full=True)
        m = a.shape([(-10, 1), (-7, -2), (0, -3.4), (7, -2), (10, 1), (0, 2.4)], n=6)
        a.puff(m, KETTLE, 4, sep=INK, full=True, bias=0.1)


def stalks(a: Big, x: float, y: float, eyes: tuple[str, str], h: float = 6, gap: float = 4.4) -> None:
    """눈자루 둘. (x, y)는 눈알 높이"""
    for s, e in zip((-1, 1), eyes):
        a.limb([(x + s * gap * 0.7, y + h), (x + s * gap, y)], [1.5, 1.5], SHRIMP, sep=INK, full=True)
        eye(a, x + s * gap, y, e, ROSE[2])


def legs(a: Big, xs: Sequence[tuple[float, float]], y: float = 39, ramp: Ramp = SHRIMP, far: bool = False) -> None:
    """(뿌리 x, 발끝 x) 마디 다리"""
    for x0, x1 in xs:
        k = 1 if x1 > x0 else -1
        a.limb([(x0, y), (x1 + k * 0.4, y + 1), (x1, 44)], [2, 1.7, 0.8], ramp[:3] if far else ramp, sep=INK, full=True)


def hermit(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        legs(a, [(34, 38), (28, 31)], far=True)
        legs(a, [(37, 42), (22, 18)])
        # 뚜껑과 몸통 사이의 어둠
        a.poly([(18, 25 + b), (36, 25 + b), (35, 16 + b * 3), (19, 16 + b * 3)], HAIR[0])
        lid(a, 27, 12.4 + b * 2, -4 + b * 8)
        stalks(a, 26, 18 + b * 0.8, ("shut", "shut") if b else ("sadL", "sadR"), 6)
        kettle(a, 27, 31 + b * 0.6, 0, b * 3)
        a.limb([(17, 39), (13, 40)], [2.4, 2], SHRIMP, sep=INK, full=True)
        pincer(a, 13, 39 + b, -4, 0.6 + b, 0.8)
    elif f == 2:
        # 쏙 들어가 뚜껑을 눌러쓰고 틈으로 내다본다
        a.poly([(19, 25), (35, 25), (35, 18), (19, 18)], HAIR[0])
        lid(a, 27, 16.2)
        kettle(a, 27, 33.4, 0, 4)
        for x in (21, 28):
            a.cv.rect(x, 19, 5, 3, WHITE).rect(x + 1, 20, 2, 2, INK)
    elif f == 3:
        # 주둥이에서 집게가 튀어나와 꼬집는다
        legs(a, [(36, 41), (32, 35)], 37, far=True)
        legs(a, [(27, 23), (38, 44)], 37)
        a.poly([(24, 18), (40, 22), (40, 14), (27, 9)], HAIR[0])
        lid(a, 35, 7, 20)
        stalks(a, 32, 14, ("madL", "madR"), 7)
        kettle(a, 29, 28.4, 8, 3)
        a.limb([(13, 16.4), (10, 16)], [2.4, 2.6], SHRIMP, sep=INK, full=True)
        pincer(a, 15, 17, -14, 2.4, 1.02)
    else:
        # 뚜껑이 냄비처럼 튀고 집이 기우뚱한다
        legs(a, [(28, 22), (36, 40)], 39, far=True)
        legs(a, [(23, 14), (39, 45)], 39)
        a.poly([(12, 22), (30, 18), (29, 12), (14, 14)], HAIR[0])
        stalks(a, 21, 14, ("ouchL", "ouchR"), 8, 4.6)
        kettle(a, 26, 30, -12, 4)
        # 두 집게로 만세를 부른다
        a.limb([(14, 34), (7, 33), (6, 28)], [1.8, 1.8, 1.8], SHRIMP, sep=INK, full=True)
        pincer(a, 6, 28, 78, 2, 0.8)
        a.limb([(38, 33), (43, 32), (44, 26)], [1.8, 1.8, 1.8], SHRIMP, sep=INK, full=True)
        pincer(a, 43, 26, 98, 2, 0.8)
    plug(a, 3)
    a = finish(a, FOOT)
    if f == 0:
        drop(a, 41, 11)
    elif f == 1:
        drop(a, 42, 15)
    elif f == 2:
        # 주둥이 속의 두 눈
        streak(a, [[(18, 12), (16, 9)], [(27, 8), (27, 5)], [(36, 12), (38, 9)]])
    elif f == 3:
        streak(a, [[(1, 8), (3, 10)], [(1, 24), (3, 22)]], BRASS[3])
    elif f == 4:
        over(a, lambda c: lid(c, 30, 7, 24))
        spark(a, 8, 9)
        spark(a, 42, 12)
    return a


def bare_tail(a: Big, pts: Sequence[Pt]) -> None:
    """소라 속에 말려 있던 말랑한 배"""
    m = a.limb(pts, [4.6, 4.2, 3.2, 1.6], SOFT, sep=INK, full=True, bias=-0.04)
    s = spline([a.at(*p) for p in pts], 12)
    for i in (8, 15, 22, 29):
        x, y = s[i]
        dx, dy = s[i + 1] - s[i - 1]
        ln = math.hypot(dx, dy) or 1
        keep = a.ang, a.piv, a.off
        a.pose()
        a.line([(x - dy / ln * 4, y + dx / ln * 4), (x + dy / ln * 4, y - dx / ln * 4)], ROSE[2], m)
        a.ang, a.piv, a.off = keep


def bare_body(a: Big, x: float, y: float, eyes: tuple[str, str], mouth: str, up: float = 7.4, gap: float = 4.2) -> None:
    """집 없는 소라게의 얼굴과 가슴"""
    stalks(a, x, y - up, eyes, up - 2, gap)
    a.ell(x, y, 7, 5.6, SOFT, sep=INK, full=True, bias=-0.06)
    a.px([(x - 6, y + 1), (x - 5, y + 1), (x + 4, y + 1), (x + 5, y + 1)], RED[3])
    k = {"k": INK, "m": RED[0], "t": ROSE[2]}
    marks(a, x - 0.4, y + 1.6, {"shy": ["k.kk.k", ".k..k."], "yell": [".kkkk.", "kmmmmk", "kmttmk", ".kkkk."], "o": [".kk.", "kmmk", ".kk."]}[mouth], k)


def bare_hermit(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        bare_tail(a, [(27, 38 + b), (34, 40), (39, 36 + b), (36, 31 + b * 2)])
        legs(a, [(25, 29), (30, 34)], 41, far=True)
        legs(a, [(18, 14), (21, 19)], 41)
        bare_body(a, 21 - b, 32.4 + b, ("shut", "shut") if b else ("sadL", "far"), "shy", 8.6)
        # 두 집게를 마주 모아 배를 가린다. 겹치면 분홍 덩어리로 뭉개진다
        a.ell(21, 40.4, 8, 4, SOFT, sep=INK, full=True)
        pincer(a, 31.6, 41, 0, 0.5, 0.74, tip=ROSE[2])
        pincer(a, 10.6 - b, 41, 180, 0.5, 0.74, tip=ROSE[2])
    elif f == 2:
        # 눈을 질끈 감고 웅크려 떤다
        bare_tail(a, [(27, 39), (33, 41), (38, 38), (36, 34)])
        legs(a, [(16, 12), (28, 32)], 42)
        bare_body(a, 21, 37, ("ouchL", "ouchR"), "shy", 9)
        pincer(a, 13, 41, 80, 0, 0.72)
        pincer(a, 29, 41, 100, 0, 0.72)
    elif f == 3:
        # 에라 모르겠다 하고 집게부터 내민다
        bare_tail(a, [(30, 34), (37, 36), (43, 32), (42, 26)])
        legs(a, [(28, 34), (31, 39)], 38, far=True)
        legs(a, [(24, 20), (20, 15)], 38)
        bare_body(a, 23, 32, ("ouchL", "ouchR"), "yell")
        pincer(a, 15, 30, 14, 2.4, 0.95)
        pincer(a, 16, 38, -14, 2, 0.86)
    else:
        # 발라당 뒤집혔다
        bare_tail(a, [(27, 40), (34, 41), (40, 38), (39, 32)])
        for x0, x1, y1 in ((22, 19, 24), (27, 29, 25)):
            a.limb([(x0, 38), (x1, 32), (x1 + (x1 - x0) * 0.4, y1)], [1.9, 1.6, 0.7], SHRIMP_FAR, sep=INK, full=True)
        a.ell(23, 39.4, 8, 5.2, SOFT, sep=INK, full=True)
        for s, (x, y) in zip("LR", ((9, 32), (9, 40))):
            a.limb([(15, 38), (x + 3, y)], [1.5, 1.5], SHRIMP, sep=INK, full=True)
            eye(a, x, y, "ouch" + s, ROSE[2])
        marks(a, 19, 39, [".kk.", "kmmk", "kttk", ".kk."], {"k": INK, "m": RED[0], "t": ROSE[2]})
        pincer(a, 17, 34, 80, 2, 0.72)
        pincer(a, 31, 35, 110, 2, 0.72)
    plug(a, 3)
    a = finish(a, FOOT)
    if f == 0:
        drop(a, 33, 24)
    elif f == 1:
        drop(a, 34, 27)
    elif f == 2:
        streak(a, [[(8, 32), (6, 34), (8, 36)], [(42, 34), (44, 36), (42, 38)]])
    elif f == 3:
        streak(a, [[(41, 41), (46, 41)], [(43, 38), (46, 38)]])
        drop(a, 34, 21)
    elif f == 4:
        spark(a, 6, 25)
        spark(a, 38, 24)
    return a


# ================================================================ 농게
CRAB = [TEAL[0], TEAL[1], TEAL[2], TEAL[3]]
CRAB_FAR = [TEAL[0], TEAL[1], TEAL[2]]
SHEAR = [RED[0], RED[1], RED[2], RED[3], P["fox"][3]]
LINEN = [IV[0], IV[1], IV[2], IV[3], WHITE]


def shears(a: Big, x: float, y: float, rot: float, gap: float, k: float = 1) -> None:
    """제 몸만 한 붉은 집게. (x, y)는 손목이고 왼쪽으로 뻗는다"""
    with local(a, x, y, rot):
        # 아래 가락은 손바닥과 한 덩이, 위 가락은 가위 날처럼 벌어진다
        a.limb([(-7 * k, 3 * k), (-15 * k, (5.6 + gap * 0.4) * k), (-23 * k, (2 + gap * 0.5) * k)], [5 * k, 3.6 * k, 0.8], SHEAR, sep=INK, full=True)
        a.limb([(-8 * k, -3.6 * k), (-15 * k, (-7 - gap) * k), (-23.4 * k, (-1.6 - gap) * k)], [4.4 * k, 3.8 * k, 0.8], SHEAR, sep=INK, full=True)
        a.ell(-6 * k, 0, 7.4 * k, 6.8 * k, SHEAR, sep=INK, full=True)
        a.ell(-8 * k, 0.4, 6 * k, 5.6 * k, SHEAR, bias=0.04)
        for u, v in ((-3, -3), (-6, -4), (-2, 1), (-9, 3)):
            a.px([(u * k, v * k)], P["fox"][3])
        # 안쪽 날의 흰 톱니
        for u in (-13, -16, -19):
            a.px([(u * k, (3 + gap * 0.4) * k)], WHITE)
        for u in (-22, -23):
            a.px([(u * k, (-1.6 - gap) * k), (u * k, (2 + gap * 0.5) * k)], WHITE)


def comb(a: Big, x: float, y: float, rot: float = 0) -> None:
    """얼레빗"""
    with local(a, x, y, rot):
        m = a.shape([(-5, 0), (-4, -3), (4, -3), (5, 0)], False)
        a.puff(m, [P["fox"][1], P["fox"][2], P["fox"][3]], 3, sep=INK, full=True, bias=0.1)
        for u in (-4, -2, 0, 2, 4):
            a.line([(u, 1), (u, 3)], P["fox"][3])
            if u < 4:
                a.line([(u + 1, 1), (u + 1, 3)], INK)


def barber(a: Big, x: float, y: float, eyes: tuple[str, str], mouth: str, eye_at: tuple[Pt, Pt], sag: float = 0) -> None:
    """등딱지와 얼굴, 긴 눈자루, 목에 두른 흰 보자기. (x, y)는 등딱지 가운데"""
    for (ex, ey), s in zip(eye_at, (-1, 1)):
        a.limb([(x + s * 4, y - 6), (x + s * 5 + (ex - x - s * 5) * 0.5, (y - 7 + ey) / 2), (ex, ey)], [1.6, 1.4, 1.4], CRAB, sep=INK, full=True)
    m = a.shape([(x - 11, y - 3), (x - 7, y - 8), (x + 7, y - 8), (x + 11, y - 3), (x + 10, y + 6), (x + 4, y + 9), (x - 4, y + 9), (x - 10, y + 6)], n=6)
    a.puff(m, CRAB, 7, sep=INK, full=True, bias=0.06)
    a.line([(x - 6, y - 6), (x - 1, y - 7)], WHITE, m)
    for u, v in ((8, -4), (10, -2), (6, -6)):
        a.px([(x + u, y + v)], FF[3])
    # 보자기. 허리띠나 가운데 솔기가 있으면 속바지로 보이므로 밑단은 둥글고 주름은 목의 매듭에서 퍼진다
    c = a.shape([(x - 9, y + 4), (x, y + 5.4), (x + 9, y + 4), (x + 13 + sag, y + 9), (x + 8 + sag, y + 12.4), (x, y + 15.4), (x - 8, y + 13), (x - 13, y + 9.6)], n=6)
    a.puff(c, LINEN, 5, sep=INK, full=True, bias=0.16)
    up = np.roll(c, -2, axis=0)
    paint(a, up & c & ~np.roll(c, -3, axis=0), BLUE[3])
    for u in (-8, -4, 5, 9):
        a.line([(x - 1 + u * 0.4, y + 7), (x - 1 + u, y + 11)], IV[1], up & c)
    for s in (-1, 1):
        a.poly([(x - 1, y + 5), (x - 1 + s * 5, y + 3), (x - 1 + s * 5, y + 7)], BLUE[3 if s < 0 else 2], sep=INK, full=True)
    a.cv.rect(a.ip(x - 1, y + 5)[0] - 1, a.ip(x - 1, y + 5)[1] - 1, 3, 3, BLUE[4])
    k = {"k": INK, "m": RED[0], "t": ROSE[2], "w": WHITE, "b": P["fox"][3], "c": P["fox"][2]}
    # 끝을 말아 올린 콧수염. 먹빛으로만 그리면 감은 두 눈으로 보인다
    top = {
        "smirk": ["kk.........kk", "kbk.......kbk", "kbbkkkkkkkbbk", ".kbbbbkbbbbk.", "..kkcckcckk..", "....kmmmk....", ".....kkk....."],
        "snip": ["kk.........kk", "kbk.......kbk", "kbbkkkkkkkbbk", ".kbbbbkbbbbk.", "..kkcckcckk..", "..kwwwwwwwk..", "...kkkkkkk..."],
        "yell": ["kk.........kk", "kbk.......kbk", "kbbkkkkkkkbbk", ".kbbbbkbbbbk.", "..kkkkkkkkk..", "..kmmmmmmmk..", "..kmtttttmk..", "...kkkkkkk..."],
        "limp": ["....kkkkk....", "..kkbbkbbkk..", ".kbbckkkcbbk.", "kbckmmmmmkcbk", "kbkkmtttmkkbk", "kk..kkkkk..kk"],
    }[mouth]
    marks(a, x - 1, y - 0.6, top, k)
    a.px([(x - 8, y), (x - 9, y), (x + 7, y), (x + 8, y)], ROSE[2])
    for (ex, ey), e in zip(eye_at, eyes):
        eye(a, ex, ey, e, TEAL[3])


def fiddler(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        legs(a, [(35, 39), (27, 25)], 38, CRAB, True)
        legs(a, [(38, 44), (24, 20)], 38, CRAB)
        barber(a, 29, 27.4 + b, ("shut", "shut") if b else ("open", "low"), "smirk", ((24 - b, 8 + b * 3), (33 + b, 7 + b * 4)))
        a.limb([(39, 34 + b), (44, 34 + b), (44, 29 + b)], [2, 1.9, 1.8], CRAB, sep=INK, full=True)
        comb(a, 42, 17 + b * 3, 84)
        pincer(a, 44, 29 + b * 1.4, 84, 0.8, 0.7, CRAB)
        a.limb([(20, 34 + b), (15, 39), (12, 37 + b)], [3, 3, 3], SHEAR[:4], sep=INK, full=True)
        shears(a, 11, 36 + b, 76, 0.6 + b * 2.4, 0.98)
    elif f == 2:
        # 큰 집게를 머리 위로 쳐들어 싹둑거린다
        legs(a, [(33, 36), (25, 21)], 39, CRAB, True)
        legs(a, [(38, 44), (22, 15)], 39, CRAB)
        barber(a, 31, 30.4, ("madL", "madR"), "snip", ((29, 14), (37, 13)))
        a.limb([(40, 38), (44, 38), (44, 33)], [2, 1.9, 1.8], CRAB, sep=INK, full=True)
        comb(a, 43, 23, 70)
        pincer(a, 44, 34, 84, 0.8, 0.7, CRAB)
        a.limb([(20, 36), (13, 39), (12, 31)], [3, 3, 3], SHEAR[:4], sep=INK, full=True)
        shears(a, 13, 30, 80, 4.4, 0.98)
    elif f == 3:
        # 몸을 던져 크게 자른다
        legs(a, [(35, 38), (31, 31)], 38, CRAB, True)
        legs(a, [(41, 46), (27, 24)], 38, CRAB)
        barber(a, 32, 27, ("madL", "madR"), "yell", ((25, 9), (34, 8)))
        a.limb([(42, 32), (45, 28), (44, 22)], [2, 1.9, 1.7], CRAB, sep=INK, full=True)
        comb(a, 43, 10, 100)
        pincer(a, 44, 22, 84, 0.8, 0.7, CRAB)
        a.limb([(24, 33), (22, 34)], [3.4, 3.4], SHEAR[:4], sep=INK, full=True)
        shears(a, 25, 31, 4, 3, 1.0)
    else:
        # 빗이 머리에 꽂히고 두 눈자루가 꼬였다
        legs(a, [(27, 24), (34, 37)], 39, CRAB, True)
        legs(a, [(20, 13), (38, 45)], 39, CRAB)
        barber(a, 29, 29, ("ouchL", "ouchR"), "limp", ((33, 11), (24, 9)), 1)
        comb(a, 35, 20, 160)
        pincer(a, 42, 31, 130, 2, 0.6, CRAB)
        a.limb([(19, 34), (15, 35)], [3, 3], SHEAR[:4], sep=INK, full=True)
        shears(a, 13, 33, -40, 1, 0.72)
    plug(a, 3)
    a = finish(a, FOOT)
    if f == 2:
        streak(a, [[(3, 6), (1, 4)], [(20, 6), (22, 4)], [(12, 3), (12, 1)]])
    elif f == 3:
        streak(a, [[(2, 18), (5, 15), (9, 14)], [(2, 41), (6, 43)]])
        streak(a, [[(1, 28), (3, 28)]], BRASS[3])
    elif f == 4:
        spark(a, 14, 10)
        spark(a, 43, 14)
    return a


# ================================================================ 먹물 선생
KW, KH = 144, 128
KFOOT = KH - 3  # 발바닥 외곽선
COLS = ["idle", "breathe", "ready", "strike", "cast", "hurt", "stamp", "tea"]
# 그늘에 붉은색을 쓰면 턱이 통째로 벌린 입으로 보인다
SKIN = [PUR[0], PUR[1], ROSE[0], ROSE[1], ROSE[2]]
LEG = [PUR[0], ROSE[0], ROSE[1], ROSE[2]]
LEG_FAR = [PUR[0], PUR[1], ROSE[0], ROSE[1]]
HEMP = [INK, HAIR[0], HAIR[1], HAIR[2]]
GOWN = [IV[0], IV[1], IV[2], IV[3], WHITE]
BEARD = [IV[1], IV[2], IV[3], WHITE]
JADE = [TEAL[0], TEAL[1], TEAL[2], TEAL[3]]
CANE = [PAPER[0], PAPER[1], PAPER[2], PAPER[3]]
SOOT = [NIGHT[0], NIGHT[1], NIGHT[2], NIGHT[3]]


class King(Big):
    """칸이 커서 부위 둘레만 잘라 계산한다. 결과는 Big과 같다"""

    def limb(self, pts: Sequence[Pt], radii: Sequence[float], ramp: Ramp, sep: str | None = None, bias: float = 0, clip: np.ndarray | None = None, **kw: object) -> np.ndarray:
        q = [self.at(*p) for p in pts]
        pad = max(radii) + 4 + 0.2 * max(math.hypot(u[0] - v[0], u[1] - v[1]) for u, v in zip(q, q[1:]))
        x0, y0 = max(0, int(min(p[0] for p in q) - pad)), max(0, int(min(p[1] for p in q) - pad))
        x1, y1 = min(self.w, int(max(p[0] for p in q) + pad) + 1), min(self.h, int(max(p[1] for p in q) + pad) + 1)
        full = np.zeros((self.h, self.w), bool)
        if x1 <= x0 or y1 <= y0:
            return full
        part = Big(x1 - x0, y1 - y0)
        part.cv.im = self.cv.im.crop((x0, y0, x1, y1))
        cut = None if clip is None else clip[y0:y1, x0:x1]
        full[y0:y1, x0:x1] = Big.limb(part, [(p[0] - x0, p[1] - y0) for p in q], radii, ramp, sep=sep, bias=bias, clip=cut, **kw)
        self.cv.im.paste(part.cv.im, (x0, y0))
        return full


def leg(a: Big, pts: Sequence[Pt], r0: float = 7, r1: float = 3, far: bool = False, side: int = 0) -> None:
    """긴 다리. side 쪽으로 빨판이 줄지어 보인다"""
    n = len(pts) - 1
    rr = [r0 + (r1 - r0) * (i / n) ** 0.8 for i in range(n + 1)]
    m = a.limb(pts, rr, LEG_FAR if far else LEG, sep=INK, full=True)
    if not side:
        return
    s = spline([(*a.at(*p), r) for p, r in zip(pts, rr)], 40)
    keep = a.ang, a.piv, a.off
    a.pose()
    acc = 0.0
    for i in range(1, len(s) - 2):
        acc += math.hypot(s[i][0] - s[i - 1][0], s[i][1] - s[i - 1][1])
        r = s[i][2]
        if acc < r * 1.25 + 1:
            continue
        acc = 0
        dx, dy = s[i + 1][:2] - s[i - 1][:2]
        ln = math.hypot(dx, dy) or 1
        x, y = s[i][0] - dy / ln * r * 0.56 * side, s[i][1] + dx / ln * r * 0.56 * side
        k = max(1.0, r * 0.32)
        a.ell(x, y, k, k, [GLOW], sep=ROSE[0], full=True, clip=m)
    a.ang, a.piv, a.off = keep


def wrap(a: Big, x: float, y: float, deg: float, w: float = 4.6, r: float = 2.7, far: bool = False) -> None:
    """물건을 두 바퀴 감아 쥔 다리 끝. deg는 물건이 뻗은 쪽"""
    ramp = LEG_FAR if far else LEG
    for k in (-1, 1):
        c = polar((x, y), deg, k * r * 0.92)
        p, q = polar(c, deg + 78, w), polar(c, deg - 102, w)
        a.limb([p, polar(c, deg, 0.8), q], [r * 0.9, r, r * 0.8], ramp, sep=INK, full=True, bias=0.06)


def cane(a: Big, x: float, y: float, deg: float, ln: float = 50, bend: float = 4) -> None:
    """회초리. (x, y)는 쥔 자리, deg 쪽으로 낭창하게 휜다"""
    b, t = polar((x, y), deg + 180, 11), polar((x, y), deg, ln)
    mid = polar(polar((x, y), deg, ln * 0.5), deg + 90, bend)
    a.limb([b, (x, y), mid, t], [2, 1.9, 1.5, 0.9], CANE, sep=INK, full=True)
    for k in (0.3, 0.55, 0.8):
        p = polar(polar((x, y), deg, ln * k), deg + 90, bend * math.sin(k * math.pi))
        a.px([p], DIRT[1])


def big_brush(a: Big, x: float, y: float, deg: float, ln: float = 40, k: float = 1) -> None:
    """먹을 듬뿍 머금은 큰 붓. deg 쪽이 붓끝"""
    b, t = polar((x, y), deg + 180, ln * 0.42), polar((x, y), deg, ln * 0.5)
    a.limb([b, t], [2.2 * k, 2.2 * k], [LACQ[1], LACQ[2], LACQ[3], LACQ[4]], sep=INK, full=True)
    a.ell(*b, 2.6 * k, 2.6 * k, BRASS[1:], sep=INK, full=True)
    a.limb([t, polar(t, deg, 4 * k), polar(t, deg, 10 * k), polar(t, deg + 6, 17 * k)], [3 * k, 4.6 * k, 4.4 * k, 0.7], [IV[1], IV[2], IV[3]], sep=INK, full=True)
    a.limb([polar(t, deg, 7 * k), polar(t, deg, 11 * k), polar(t, deg + 6, 17 * k)], [4.4 * k, 4 * k, 0.7], SOOT)
    a.limb([polar(t, deg, -1), polar(t, deg, 2 * k)], [3 * k, 3 * k], BRASS[1:], sep=INK, full=True)


def book(a: Big, x: float, y: float, rot: float = 0, shut: bool = False) -> None:
    """푸른 표지의 책. 글자는 없고 줄만 있다"""
    with local(a, x, y, rot):
        if shut:
            a.puff(a.shape([(-15, 0), (13, 0), (13, 7), (-15, 7)], False), [IV[1], IV[2], IV[3]], 3, sep=INK, full=True)
            a.line([(-14, 3), (12, 3)], IV[1])
            a.line([(-14, 5), (12, 5)], IV[1])
            a.puff(a.shape([(-16, -4), (12, -4), (14, 0), (-15, 0)], False), BLUE[1:4], 3, sep=INK, full=True)
            a.limb([(14, -1), (15, 3), (14, 7)], [1.4] * 3, BLUE[1:4], sep=INK, full=True)
            return
        a.puff(a.shape([(-15, -8), (0, -5), (15, -9), (15, 8), (0, 12), (-15, 9)], False), BLUE[1:4], 4, sep=INK, full=True)
        for s in (-1, 1):
            m = a.puff(a.shape([(0, -5), (s * 6, -9), (s * 13, -9.6), (s * 13, 5.4), (s * 6, 6), (0, 9.6)], False), [IV[1], IV[2], IV[3], WHITE], 5, sep=INK, full=True, bias=0.16)
            for i, u in enumerate((4, 7, 10)):
                a.line([(s * u, -6 - i * 0.4), (s * u, (3, 1, 3)[i])], BLUE[1] if i != 1 else IV[0], m)
        a.line([(0, -4), (0, 9)], IV[0])


def seal(a: Big, x: float, y: float, rot: float = 0, k: float = 1) -> None:
    """옥 도장. (x, y)는 손잡이, 아래가 붉은 밑면"""
    with local(a, x, y, rot):
        m = a.puff(a.shape([(-7 * k, 3 * k), (7 * k, 3 * k), (7.6 * k, 15 * k), (-7.6 * k, 15 * k)], False), JADE, 5 * k, sep=INK, full=True, bias=0.06)
        a.limb([(-7 * k, 15 * k), (7 * k, 15 * k)], [1.5 * k, 1.5 * k], RED[1:], sep=INK, full=True)
        a.line([(-4 * k, 6 * k), (-4 * k, 11 * k)], WHITE, m)
        a.ell(0, -1 * k, 5 * k, 4.6 * k, JADE, sep=INK, full=True, bias=0.1)


def cup(a: Big, x: float, y: float, rot: float = 0, k: float = 1) -> None:
    """찻잔"""
    with local(a, x, y, rot):
        a.limb([(-2.4 * k, 6 * k), (2.4 * k, 6 * k)], [1.3, 1.3], TEAL[1:3], sep=INK, full=True)
        m = a.puff(a.shape([(-7 * k, -3 * k), (7 * k, -3 * k), (5.6 * k, 3 * k), (2.6 * k, 5.6 * k), (-2.6 * k, 5.6 * k), (-5.6 * k, 3 * k)], n=6), [TEAL[2], TEAL[3], FF[3], WHITE], 5, sep=INK, full=True, bias=0.05)
        a.ell(0, -3 * k, 6.6 * k, 2 * k, [FF[3]], sep=INK, full=True)
        a.ell(0, -2.6 * k, 5 * k, 1.2 * k, [PAPER[0], PAPER[1]])
        a.line([(-3 * k, 2 * k), (2 * k, 3 * k)], BLUE[3], m)


def steam(a: Big, x: float, y: float, s: float = 1) -> None:
    for dx, h in ((-3, 9), (3, 12)):
        over(a, lambda c, dx=dx, h=h: c.limb([(x + dx, y), (x + dx + 2 * s, y - h * 0.35), (x + dx - 1.4 * s, y - h * 0.7), (x + dx + s, y - h)], [0.8, 1, 0.9, 0.5], [IV[2], IV[3], WHITE], bias=0.3))


def inkstone(a: Big, x: float, y: float) -> None:
    """벼루. (x, y)는 밑면 가운데"""
    a.puff(a.shape([(x - 15, y - 5), (x + 15, y - 5), (x + 14, y), (x - 14, y)], False), STEEL[:3], 3, sep=INK, full=True)
    a.ell(x, y - 5, 15, 2.6, [STEEL[1], STEEL[2]], sep=INK, full=True)
    a.ell(x + 1, y - 5, 11.4, 1.7, [NIGHT[0]])
    a.line([(x - 7, y - 5), (x - 3, y - 5)], NIGHT[4])


def inkstick(a: Big, x: float, y: float, rot: float = 0) -> None:
    """먹. (x, y)는 닳은 아래 끝"""
    with local(a, x, y, rot):
        m = a.puff(a.shape([(-3.6, -20), (3.6, -20), (3.6, 0), (-3.6, 0)], False), SOOT, 3, sep=INK, full=True, bias=0.1)
        a.line([(-1, -17), (-1, -12)], BRASS[2], m)
        a.line([(1, -17), (1, -12)], BRASS[3], m)


def cushion(a: Big, x: float, y: float, w: float, h: float, rot: float = 0) -> None:
    """방석. 네 귀에 술이 달렸다. (x, y)는 가운데"""
    with local(a, x, y, rot):
        for s in (-1, 1):
            for t in (-1, 1):
                a.limb([(s * w * 0.92, t * h * 0.7), (s * (w + 3), t * h * 0.94)], [1.4, 2.1], BRASS[1:], sep=INK, full=True)
        m = a.puff(a.shape([(-w, -h * 0.8), (0, -h), (w, -h * 0.8), (w * 1.03, 0), (w, h * 0.8), (0, h), (-w, h * 0.8), (-w * 1.03, 0)], n=6), JADE, 6, sep=INK, full=True, bias=0.02)
        a.line([(-w, 0.6), (-w * 0.5, 1.4), (w * 0.5, 1.4), (w, 0.6)], BRASS[2], m)
        for u in (-0.66, -0.33, 0, 0.33, 0.66):
            a.px([(w * u, -h * 0.5), (w * u + 1, -h * 0.5 - 1), (w * u + 2, -h * 0.5), (w * u + 1, -h * 0.5 + 1)], TEAL[3])


def gown(a: Big, x: float, y: float, w: float = 1, swing: float = 0) -> np.ndarray:
    """검은 단을 댄 흰 유복. (x, y)는 목. 다리는 모두 이 밑에서 나온다"""
    s = swing
    m = a.shape([(x - 18, y - 2), (x + 18, y - 2), (x + 28 * w, y + 10), (x + 37 * w + s, y + 30), (x + 24 * w + s, y + 35), (x + 10 + s, y + 33), (x - 4 + s, y + 37), (x - 18 * w + s, y + 33), (x - 36 * w + s, y + 32), (x - 28 * w, y + 11)])
    a.puff(m, GOWN, 11, sep=INK, full=True, bias=0.04)
    for u0, u1, k in ((-12, -24, 1.4), (-6, -10, 1.2), (8, 14, 1.3), (14, 27, 1.5)):
        a.fold([(x + u0, y + 9), (x + (u0 + u1) / 2, y + 20), (x + u1 * w + s, y + 33)], m, GOWN, k)
    # 밑단의 검은 단. 옷 모양을 위로 밀어 겹치지 않는 아래쪽이 단이다
    up = np.roll(m, -6, axis=0)
    hem = m & ~up & (a.yy > a.at(x, y + 20)[1])
    a.puff(hem, [INK, HAIR[0], HAIR[1], STEEL[1]], 3, sep=INK, full=True)
    # 여민 깃
    a.limb([(x + 14, y - 2), (x + 4, y + 11), (x - 2, y + 22)], [3, 3, 2.6], HEMP, sep=INK, full=True, clip=m, bias=-0.1)
    a.limb([(x - 15, y - 2), (x - 6, y + 10), (x + 1, y + 18)], [3, 3, 2.6], HEMP, sep=INK, full=True, clip=m)
    return m


def cap(a: Big, x: float, y: float, rot: float = 0) -> None:
    """검은 유건. (x, y)는 이마 띠의 가운데. 뒤로 끈 두 가닥이 늘어진다"""
    with local(a, x, y, rot):
        for dx, dy in ((37, 15), (31, 22)):
            a.limb([(18, 2), (26, 4 + dy * 0.2), (dx, dy)], [1.7, 1.8, 1.4], HEMP[1:], sep=INK, full=True)
        # 양옆으로 접혀 뾰족하게 벌어진 귀
        ink = [INK, HAIR[0], HAIR[1], STEEL[1]]
        for pts in ([(13, 6), (32, 1), (15, -15)], [(-14, 6), (-29, 2), (-15, -14)]):
            m = a.puff(a.shape(pts, False), ink, 5, sep=INK, full=True, bias=0.04)
            a.line([pts[1], ((pts[0][0] + pts[2][0]) / 2, -6)], HAIR[0], m)
        # 위로 갈수록 좁아지는 앞판. 챙처럼 보이지 않게 이마 띠는 가늘고 검다
        m = a.shape([(-17, 7), (-16, -8), (-9, -19), (10, -19), (17, -8), (18, 7), (0, 5)], False)
        a.puff(m, ink, 7, sep=INK, full=True, bias=0.04)
        a.line([(-8, -18), (0, -9), (9, -18)], INK, m)
        a.line([(-7, -16), (0, -8), (0, 2)], HAIR[2], m)
        a.line([(1, -8), (1, 3)], INK, m)
        a.limb([(-17, 6), (-6, 4), (8, 4), (18, 6)], [1.3] * 4, [INK, HAIR[0], HAIR[2]], sep=INK, full=True, clip=m)


def lens(a: Big, x: float, y: float, r: float = 7.4) -> None:
    """돋보기 알. 눈 아래쪽 살갗이 비쳐 보이므로 테만 두르고 빛줄기를 긋는다"""
    d = np.hypot(a.xx - x, a.yy - y)
    paint(a, (d <= r + 1.1) & (d > r - 2.2), INK)
    paint(a, (d <= r) & (d > r - 1.2), BRASS[2])
    paint(a, (d <= r) & (d > r - 1.2) & (a.xx + a.yy < x + y - 3), BRASS[3])
    a.line([(x - 3, y + 2), (x, y - 1)], FF[3])
    a.line([(x - 1, y + 3), (x + 2, y)], FF[3])


def king_eye(a: Big, x: float, y: float, r: float, kind: str, s: int) -> None:
    """s는 바깥쪽. 왼쪽 눈은 -1. 문어라서 눈동자가 옆으로 길다"""
    if kind in ("shut", "happy"):
        a.ell(x, y, r, r * 0.86, [ROSE[2], GLOW], sep=ROSE[0], full=True, bias=0.1)
        # 눈 아래쪽은 돋보기가 가리므로 감은 금은 가운데보다 위에 긋는다
        end, mid = (-2, 0) if kind == "shut" else (1, -3)
        for d in (0, 1):
            a.line([(x - r + 1, y + end + d), (x - r * 0.4, y + mid + d), (x + r * 0.4, y + mid + d), (x + r - 1, y + end + d)], INK)
        return
    if kind == "ouch":
        a.ell(x, y, r, r, [ROSE[2], GLOW], sep=ROSE[0], full=True, bias=0.1)
        for d in (0, 1):
            a.line([(x + s * 4, y - 4 + d), (x - s * 3, y + d), (x + s * 4, y + 4 + d)], INK)
        return
    m = a.ell(x, y, r, r, [IV[3], WHITE], sep=INK, full=True, bias=0.4)
    look = {"calm": (-1.4, 1), "stern": (-1.6, 1.6), "wide": (-1.6, 0)}[kind]
    a.ell(x + look[0], y + look[1], r * 0.56, r * 0.36, [INK], clip=m)
    a.px([(x + look[0] - 2, y + look[1] - 1)], WHITE)
    if kind != "wide":
        cut = y - r * (0.42 if kind == "calm" else 0.24) + (a.xx - x) * (0.06 if kind == "calm" else -0.36) * s
        paint(a, m & (a.yy < cut), ROSE[2])
        paint(a, m & (np.abs(a.yy - cut) < 0.8), INK)


def whiskers(a: Big, x: float, y: float, sway: float = 0) -> None:
    """수염처럼 늘어진 짧은 다리들. 뿌리는 살빛이고 끝으로 갈수록 희다"""
    for dx, ln, c in ((-17, 15, -4), (17, 15, 4), (-10, 20, -3), (11, 20, 4), (-3.4, 24, -3), (4, 23, 3)):
        a.limb([(x + dx, y), (x + dx * 1.1 + sway * 0.3, y + ln * 0.45), (x + dx * 1.06 + sway, y + ln * 0.86), (x + dx * 1.06 + c + sway, y + ln)], [4.4, 3.8, 2.7, 1], LEG[1:], sep=INK, full=True, tip=(BEARD, 0.34))


def king_head(a: Big, x: float, y: float, rot: float = 0, eye_: str = "calm", mouth: str = "shut", sway: float = 0, brow: float = 0, glass: tuple[float, float] | None = (0, 0), hat: tuple[float, float, float] = (2, -22, 0)) -> None:
    """(x, y)는 두 눈 사이의 조금 뒤. brow는 눈썹이 솟은 정도, glass는 돋보기가 밀린 거리"""
    a.pose(rot, (x, y))
    whiskers(a, x - 3, y + 17, sway)
    m = a.shape([(x - 27, y + 5), (x - 29, y - 8), (x - 24, y - 22), (x - 10, y - 30), (x + 9, y - 30), (x + 25, y - 22), (x + 31, y - 7), (x + 27, y + 9), (x + 16, y + 21), (x - 3, y + 24), (x - 18, y + 19)])
    a.puff(m, SKIN, 18, sep=INK, full=True, bias=0.2)
    # 입이 그늘에 묻히지 않게 입가를 불룩하고 밝게 한다
    a.ell(x - 4, y + 14.6, 13, 7.6, SKIN[2:], clip=m, bias=0.16)
    # 벼루처럼 반질반질한 윤기
    a.limb([(x - 25, y - 3), (x - 25, y - 11), (x - 21, y - 18)], [0.8, 1.6, 1], [WHITE], clip=m)
    a.limb([(x + 18, y - 24), (x + 22, y - 19)], [1.1, 0.9], [WHITE], clip=m)
    for dx, dy, r in ((25, -11, 1.8), (21, -4, 1.2), (27, -3, 1.1)):
        a.ell(x + dx, y + dy, r, r, [ROSE[1]], clip=m)
    # 볼
    for dx in (-21, 19):
        a.ell(x + dx, y + 12, 3.4, 1.8, [ROSE[2]], clip=m)
    cx, cy = x - 3, y + 17
    if mouth == "shut":
        a.line([(cx - 5, cy), (cx - 2, cy + 1), (cx + 2, cy + 1), (cx + 5, cy)], INK)
        a.line([(cx - 2, cy + 3), (cx + 2, cy + 3)], ROSE[1])
    elif mouth == "smile":
        a.line([(cx - 6, cy - 1), (cx - 3, cy + 2), (cx + 3, cy + 2), (cx + 6, cy - 1)], INK)
        a.line([(cx - 5, cy - 1), (cx - 3, cy + 1), (cx + 3, cy + 1), (cx + 5, cy - 1)], INK)
    elif mouth == "sip":
        a.ell(cx - 3, cy, 2, 1.6, [RED[0]], sep=INK, full=True)
    else:
        w = 8 if mouth == "yell" else 6.6
        o = a.ell(cx, cy + 1, w, 5.6, [RED[0]], sep=INK, full=True)
        a.ell(cx + 1, cy + 4.6, w * 0.6, 2.6, [ROSE[1], ROSE[2]], clip=o)
    eyes = [(a.at(x - 14, y - 2), 6.2, -1), (a.at(x + 8, y - 2), 7, 1)]
    a.pose()
    for (ex, ey), r, s in eyes:
        king_eye(a, ex, ey, r, eye_, s)
    a.pose(rot, (x, y))
    if glass:
        gx, gy = glass
        ps = [a.at(x - 14.4 + gx, y + 8 + gy), a.at(x + 6.6 + gx, y + 8 + gy)]
        a.line([(x + 14 + gx, y + 6 + gy), (x + 29, y - 2)], INK, m)
        a.line([(x + 14 + gx, y + 7 + gy), (x + 29, y - 1)], BRASS[2], m)
        a.line([(x - 7 + gx, y + 6 + gy), (x - 1 + gx, y + 6 + gy)], INK)
        a.line([(x - 7 + gx, y + 7 + gy), (x - 1 + gx, y + 7 + gy)], BRASS[2])
        a.pose()
        for (lx, ly), r in zip(ps, (6.6, 7.4)):
            lens(a, lx, ly, r)
        a.pose(rot, (x, y))
    # 하얗게 센 눈썹
    for s, ex in ((-1, x - 14), (1, x + 9)):
        a.limb([(ex - s * 7, y - 9.6 + (brow if brow > 0 else -brow)), (ex, y - 12 - brow * 0.5), (ex + s * 8, y - 9 - brow)], [1.6, 2.5, 0.9], BEARD, sep=INK, full=True)
    hx, hy = a.at(x + hat[0], y + hat[1])
    a.pose()
    cap(a, hx, hy, rot + hat[2])


def inkmaster(name: str) -> Big:
    a = King(KW, KH)
    if name in ("idle", "breathe"):
        b = 1 if name == "breathe" else 0
        # 뒤쪽 다리: 큰 붓, 방석
        big_brush(a, 128, 58 + b * 2, 86 - b * 5, 44)
        leg(a, [(96, 88 + b), (112, 92 + b), (126, 80 + b), (127, 62 + b * 2)], 6.4, 3, True, 1)
        wrap(a, 128, 58 + b * 2, 86 - b * 5, 4.4, 2.6, True)
        cushion(a, 125, 114, 13, 9)
        leg(a, [(88, 100), (102, 114), (114, 110), (126, 104 + b), (133, 110)], 7, 2.6, False, 1)
        # 회초리를 든 다리
        cane(a, 21, 56 + b * 2, 98 + b * 5, 46, 3)
        leg(a, [(52, 86 + b), (38, 86 + b), (28, 74 + b), (22, 60 + b * 2)], 6.4, 3, True, -1)
        wrap(a, 21, 56 + b * 2, 98, 4.4, 2.6, True)
        # 먹을 가는 다리
        inkstone(a, 24, 124.4)
        inkstick(a, 20 + b * 6, 119, -6 + b * 14)
        leg(a, [(60, 102), (52, 116), (40, 119), (31 + b * 4, 113), (22 + b * 6, 109)], 7.4, 2.8, False, -1)
        wrap(a, 20 + b * 5, 108, 90, 4.6, 2.5)
        leg(a, [(74, 100), (74, 116), (84, 121.4), (97, 121), (104, 117)], 8, 2.6, False, -1)
        gown(a, 74, 67 + b * 1.4, 1, b)
        # 책을 든 다리
        leg(a, [(50, 101), (42, 106), (34, 103), (27, 95 + b * 2)], 6.2, 3, False, 0)
        book(a, 21, 84 + b * 2, -5)
        wrap(a, 24, 95 + b * 2, 84, 4, 2.5)
        # 도장을 든 다리. 다리가 위에서 내려와야 도장이 가리지 않는다
        leg(a, [(90, 105), (106, 110), (119, 102 + b), (118, 86 + b), (107, 79 + b * 3)], 6, 3, False, 0)
        seal(a, 104, 80 + b * 3, 4)
        wrap(a, 104, 78 + b * 3, 94, 5, 2.5)
        # 찻잔을 받친 다리
        cup(a, 72, 95 + b)
        leg(a, [(84, 108), (78, 112), (68, 109), (62, 101 + b), (66, 97 + b)], 5.4, 2.6, False, 0)
        king_head(a, 76, 44 + b * 2, 0, "shut" if b else "calm", "shut", b * 2, b * 1.4)
    elif name == "ready":
        big_brush(a, 131, 62, 78, 40)
        leg(a, [(96, 92), (112, 98), (126, 86), (130, 66)], 6.4, 3, True, 1)
        wrap(a, 131, 62, 78, 4.4, 2.6, True)
        cushion(a, 125, 114, 13, 9)
        leg(a, [(88, 102), (102, 116), (114, 110), (126, 104), (133, 110)], 7, 2.6, False, 1)
        # 회초리를 번쩍 쳐들었다
        cane(a, 22, 44, 62, 40, -5)
        leg(a, [(50, 92), (34, 96), (16, 82), (14, 62), (21, 48)], 7.4, 3.2, False, 1)
        wrap(a, 22, 44, 62, 4.6, 2.8)
        inkstone(a, 24, 124.4)
        inkstick(a, 22, 119, 8)
        leg(a, [(58, 104), (52, 117), (40, 119), (30, 113), (23, 110)], 7.4, 2.8, False, -1)
        wrap(a, 23, 108, 90, 4.6, 2.5)
        leg(a, [(74, 102), (74, 116), (84, 121.4), (97, 121), (104, 117)], 8, 2.6, False, -1)
        gown(a, 72, 72, 1.02, 0)
        leg(a, [(50, 106), (42, 110), (36, 108), (34, 103)], 6.4, 3, False, 0)
        book(a, 33, 96, -4, True)
        wrap(a, 33, 103, 90, 4, 2.5)
        leg(a, [(90, 108), (106, 112), (118, 104), (117, 90), (106, 84)], 6, 3, False, 0)
        seal(a, 103, 85, 4)
        wrap(a, 103, 83, 94, 5, 2.5)
        cup(a, 72, 100)
        leg(a, [(84, 111), (78, 115), (68, 113), (62, 105), (66, 102)], 5.4, 2.6, False, 0)
        king_head(a, 68, 51, -7, "stern", "shut", -2, -2.4, (-2, 1.4))
    elif name == "strike":
        # 온몸을 실어 회초리를 내리친다
        big_brush(a, 124, 48, 68, 38)
        leg(a, [(100, 88), (116, 84), (126, 70), (125, 52)], 6.4, 3, True, 1)
        wrap(a, 124, 48, 68, 4.4, 2.6, True)
        cushion(a, 128, 92, 11, 8, -24)
        leg(a, [(94, 102), (108, 110), (122, 108), (130, 98)], 7, 2.8, False, 1)
        wrap(a, 128, 92, 60, 7, 2.6)
        leg(a, [(86, 102), (98, 118), (112, 121.4), (122, 119)], 8, 2.6, False, -1)
        leg(a, [(66, 102), (64, 116), (74, 121.4), (86, 121), (92, 117)], 8, 2.6, False, -1)
        inkstone(a, 40, 124.4)
        inkstick(a, 46, 118.4, 14)
        leg(a, [(70, 104), (66, 114), (58, 114), (50, 108)], 6.4, 2.8, False, 0)
        wrap(a, 48.6, 108, 78, 4.6, 2.4)
        a.pose(-9, (76, 120), (-2, 1))
        gown(a, 76, 70, 1.04, 5)
        a.pose()
        leg(a, [(98, 104), (112, 104), (120, 92), (116, 78), (107, 73)], 6, 3, False, 0)
        seal(a, 104, 75, -10)
        wrap(a, 104, 73, 80, 5, 2.5)
        book(a, 92, 96, 10, True)
        leg(a, [(84, 108), (90, 112), (98, 108), (96, 102)], 5.4, 2.6, False, 0)
        king_head(a, 58, 48, -11, "stern", "yell", 7, -3, (-1, 0))
        cane(a, 29, 79, 229, 42, 6)
        leg(a, [(53, 88), (46, 99), (35, 95), (29, 81)], 7.6, 3.2, False, 1)
        wrap(a, 29, 79, 229, 4.6, 2.8)
        cup(a, 67, 98, 14)
        leg(a, [(76, 110), (68, 112), (60, 108), (60, 102)], 5.4, 2.6, False, 0)
    elif name == "cast":
        cushion(a, 126, 112, 13, 9)
        leg(a, [(90, 100), (104, 114), (114, 108), (126, 102), (134, 108)], 7, 2.6, False, 1)
        cane(a, 128, 56, 70, 40, -4)
        leg(a, [(98, 88), (114, 92), (128, 80), (128, 60)], 6.4, 3, True, 1)
        wrap(a, 128, 56, 70, 4.4, 2.6, True)
        leg(a, [(64, 102), (54, 116), (42, 121.4), (30, 120), (25, 115)], 7.6, 2.6, False, 1)
        leg(a, [(78, 102), (78, 116), (88, 121.4), (100, 121), (106, 117)], 8, 2.6, False, -1)
        leg(a, [(66, 88), (54, 92), (49, 82), (50, 68)], 7, 3.4, True, 0)
        a.pose(6, (76, 120), (2, 0))
        gown(a, 74, 67, 1.04, -4)
        a.pose()
        leg(a, [(94, 106), (108, 110), (121, 101), (121, 85), (112, 78)], 6, 3, False, 0)
        seal(a, 109, 79, 8)
        wrap(a, 109, 77, 98, 5, 2.5)
        cup(a, 78, 95, 8)
        leg(a, [(88, 108), (82, 112), (72, 108), (68, 100), (72, 97)], 5.4, 2.6, False, 0)
        king_head(a, 84, 42, 6, "wide", "smile", -6, 2)
        # 제 몸만 한 붓을 휘두른다
        big_brush(a, 41, 76, 222, 46, 1.5)
        wrap(a, 49.6, 68, 222, 5.6, 2.8, True)
        leg(a, [(66, 92), (59, 102), (47, 98), (41, 82)], 7.8, 3.2, False, 1)
        wrap(a, 41, 76, 222, 5.6, 3)
    elif name == "hurt":
        leg(a, [(92, 90), (110, 88), (122, 74), (134, 76)], 6.4, 2.6, True, 1)
        leg(a, [(54, 90), (38, 88), (26, 74), (14, 78)], 6.4, 2.6, True, -1)
        leg(a, [(92, 102), (108, 112), (122, 104), (134, 110)], 7, 2.6, False, 1)
        leg(a, [(58, 102), (44, 114), (28, 106), (16, 112)], 7, 2.6, False, -1)
        leg(a, [(84, 104), (92, 118), (106, 121.4), (118, 118)], 7.6, 2.6, False, -1)
        leg(a, [(66, 104), (58, 118), (46, 121.4), (34, 119)], 7.6, 2.6, False, 1)
        a.pose(8, (76, 120), (3, 0))
        gown(a, 74, 69, 1.04, -5)
        a.pose()
        leg(a, [(66, 108), (72, 116), (82, 116), (88, 110), (82, 106)], 5.6, 2.4, False, 0)
        leg(a, [(82, 110), (76, 120), (64, 120.6), (58, 114)], 5.6, 2.4, False, 0)
        king_head(a, 82, 48, 9, "ouch", "yell", -7, 3, None, (4, -23, 13))
    elif name == "stamp":
        big_brush(a, 131, 58, 84, 40)
        leg(a, [(98, 88), (114, 92), (128, 82), (130, 62)], 6.4, 3, True, 1)
        wrap(a, 131, 58, 84, 4.4, 2.6, True)
        cushion(a, 126, 114, 13, 9)
        leg(a, [(92, 102), (104, 116), (114, 110), (126, 104), (134, 110)], 7, 2.6, False, 1)
        cane(a, 112, 72, 64, 40, -4)
        leg(a, [(84, 102), (90, 117), (100, 121.4), (110, 119)], 8, 2.6, False, -1)
        leg(a, [(68, 102), (66, 116), (74, 121.4), (86, 121), (91, 117)], 8, 2.6, False, -1)
        a.pose(-5, (76, 120), (4, 1))
        gown(a, 78, 68, 0.84, 6)
        a.pose()
        leg(a, [(98, 104), (110, 106), (116, 94), (111, 78)], 6, 3, False, 1)
        wrap(a, 111.4, 72, 64, 4.4, 2.6)
        book(a, 94, 97, 6, True)
        leg(a, [(82, 110), (90, 114), (100, 110), (98, 103)], 5.4, 2.6, False, 0)
        cup(a, 72, 98, -4)
        leg(a, [(84, 111), (76, 114), (66, 110), (64, 102)], 5.4, 2.6, False, 0)
        # 두 다리로 도장을 내리찍는다
        king_head(a, 76, 44, -5, "stern", "shut", 4, -3, (-1, 1))
        seal(a, 26, 89, 0, 2.1)
        leg(a, [(60, 100), (52, 86), (41, 73), (28, 84)], 9, 3.6, False, -1)
        wrap(a, 26, 87, 90, 11, 3.2)
    else:
        # 붓과 회초리는 등 뒤에 세워 두고 방석에 퍼질러 앉는다
        cane(a, 122, 84, 82, 46, 3)
        big_brush(a, 112, 78, 74, 40)
        leg(a, [(94, 96), (108, 104), (120, 98), (118, 86)], 6.4, 3, True, 1)
        wrap(a, 118, 82, 80, 8, 2.8, True)
        cushion(a, 78, 117, 44, 7.4)
        book(a, 20, 117, 0, True)
        seal(a, 19, 97, 0, 0.98)
        inkstone(a, 130, 124.4)
        gown(a, 78, 72, 1.02, 0)
        # 방석 위로 접어 넣은 다리들. 방석이 보이도록 낮은 곳을 비운다
        for s in (1, -1):
            leg(a, [(78 + s * 18, 102), (78 + s * 32, 103), (78 + s * 37, 109), (78 + s * 24, 112), (78 + s * 15, 108)], 5.8, 2.6, False, 0)
        leg(a, [(92, 103), (86, 109), (76, 111), (68, 107)], 5.4, 2.6, False, -1)
        king_head(a, 80, 49, 0, "happy", "sip", 0, 2.4, (0, 2))
        # 찻잔은 두 다리로 받쳐 입가에 든다
        cup(a, 60, 73, -10)
        leg(a, [(52, 98), (40, 94), (43, 82), (55, 79)], 6, 3, False, 0)
        leg(a, [(90, 98), (86, 90), (76, 84), (65, 79)], 5.6, 2.8, False, 0)
    plug(a, 12)
    a = finish(a, KFOOT)
    flourish(a, name)
    return a


def flourish(a: Big, name: str) -> None:
    """몸에서 떨어진 것들: 먹물, 흩어진 물건, 움직임 선"""
    if name == "ready":
        streak(a, [[(8, 34), (4, 30)], [(6, 44), (1, 43)], [(12, 24), (10, 19)]])
    elif name == "strike":
        for q in ([(8, 26), (3, 44), (3, 62)], [(16, 34), (11, 48), (10, 60)]):
            a.limb(q, [0.6, 1.3, 0.5], [WHITE])
        streak(a, [[(5, 117), (5, 122)], [(9, 115), (13, 119)], [(1, 115), (2, 119)], [(11, 109), (16, 110)]], BRASS[3])
    elif name == "cast":
        # 휘두른 자리에 남은 먹물 줄기
        def splash(c: Big) -> None:
            c.limb([(17, 104), (9, 84), (11, 58), (26, 34), (46, 20)], [7, 6.4, 4.8, 3, 0.8], SOOT, bias=0.1)
            c.limb([(10, 62), (19, 44), (35, 29)], [0.8, 1, 0.6], [NIGHT[4]])
            for x, y, r in ((27, 117, 3.6), (9, 117, 2.6), (39, 116, 2), (32, 46, 2), (18, 24, 2.6), (34, 13, 1.7), (6, 40, 1.5)):
                c.ell(x, y, r, r, SOOT, bias=0.2)

        c = Big(a.w, a.h)
        splash(c)
        c.outline()
        c.cv.paste(a.cv, 0, 0)
        a.cv = c.cv
    elif name == "hurt":
        over(a, lambda c: cane(c, 10, 56, 70, 50, 3))
        over(a, lambda c: book(c, 20, 30, -24))
        over(a, lambda c: seal(c, 128, 30, 40, 0.8))
        over(a, lambda c: cup(c, 127, 57, 130))
        for x, y in ((121, 66), (125, 69)):
            over(a, lambda c, x=x, y=y: c.limb([(x, y - 2), (x, y)], [0.7, 1.3], PAPER[1:]))
        over(a, lambda c: big_brush(c, 122, 9, 166, 26, 0.8))
        # 벗겨진 돋보기
        streak(a, [[(49, 16), (52, 13)], [(50, 17), (53, 14)], [(51, 18), (54, 15)]], INK)
        for x, y in ((44, 21), (59, 9)):
            d = np.hypot(a.xx - x, a.yy - y)
            paint(a, (d < 7.6) & (d > 4.2), INK)
            paint(a, (d <= 6.6) & (d > 5.2), BRASS[3])
            streak(a, [[(x - 2, y + 1), (x + 1, y - 2)]], FF[3])
        streak(a, [[(50, 17), (53, 14)]], BRASS[3])
        spark(a, 38, 62)
        spark(a, 118, 92)
    elif name == "stamp":
        # 바닥에 번지는 붉은 인주
        over(a, lambda c: [c.limb([(26 + s * 17, 123), (26 + s * 21, 118), (26 + s * 24, 111)], [1.6, 1.4, 0.6], RED[1:]) for s in (-1, 1)])
        for x, y, r in ((3, 104, 1.4), (50, 106, 1.6), (6, 97, 1), (46, 98, 1)):
            over(a, lambda c, x=x, y=y, r=r: c.ell(x, y, r, r, RED[2:]))
        for x in (10, 20, 32, 42):
            streak(a, [[(x, 46 + (x % 4) * 3), (x, 60 - (x % 3) * 2)]])
    elif name == "tea":
        steam(a, 47, 68)


# ================================================================ 노리개
def charm() -> Cv:
    """먹물 벼루. 먹이 비스듬히 얹힌 작은 벼루. 24x24"""
    a = Big(24, 24)
    # 두께가 보이는 돌판과 먹물이 고인 못
    a.puff(a.shape([(2, 12), (4, 6), (19, 6), (21, 12), (21, 20), (2, 20)], False), [STEEL[0], STEEL[1], STEEL[2]], 4, bias=0.02)
    m = a.puff(a.shape([(2, 14), (4, 6), (19, 6), (21, 14), (20, 16), (3, 16)], False), STEEL[1:4], 4, sep=INK, bias=0.1)
    a.ell(11.4, 11, 7.4, 3.9, [NIGHT[0]], sep=STEEL[0], full=True, clip=m)
    a.ell(9.4, 12, 3.6, 1.6, [NIGHT[1], NIGHT[2]], clip=m)
    a.line([(5, 11), (7, 9)], NIGHT[4])
    a.line([(3, 18), (20, 18)], STEEL[1])
    # 금박 무늬가 든 먹. 양 끝이 반듯해야 붓자루나 절굿공이로 보이지 않는다
    s = a.poly([(8, 11), (17, 2), (20, 5), (11, 14)], HAIR[1], sep=INK, full=True)
    a.line([(8, 11), (17, 2)], NIGHT[4], s)
    a.line([(9, 11), (17, 3)], NIGHT[3], s)
    a.line([(12, 10), (17, 5)], BRASS[3], s)
    a.line([(11, 14), (20, 5)], HAIR[0], s)
    # 붉은 끈
    a.limb([(4, 17), (3, 20), (5, 21.6)], [0.9, 0.9, 0.9], RED[1:], sep=INK, full=True)
    a.ell(4.4, 17, 1.7, 1.6, RED[1:], sep=INK, full=True)
    return a.outline().cv


# ================================================================ 저장
MOBS: dict[str, Callable[[int], Big]] = {
    "mudskipper": mudskipper,
    "octolet": octolet,
    "octolet+1": lambda f: octolet(f, 1),
    "octolet+2": lambda f: octolet(f, 2),
    "hermit": hermit,
    "hermit+1": bare_hermit,
    "fiddler": fiddler,
}


def gallery(to: Path, small: Image.Image, big: Image.Image, icon: Image.Image) -> None:
    """밝은 바탕과 어두운 바탕, 1배, 검은 윤곽을 한 장에 모은다"""
    light, dark = "#606c3c", "#30281f"

    def on(im: Image.Image, k: int, bg: str) -> Image.Image:
        cell = Image.new("RGBA", im.size, rgba(bg))
        cell.alpha_composite(im)
        return cell.resize((im.width * k, im.height * k), Image.Resampling.NEAREST)

    def black(im: Image.Image) -> Image.Image:
        px = np.array(im)
        px[px[:, :, 3] > 0] = rgba(INK)
        return Image.fromarray(px, "RGBA")

    to.mkdir(parents=True, exist_ok=True)
    small.save(to / "mobs_raw.png")
    big.save(to / "king_raw.png")
    icon.save(to / "charm_raw.png")
    page = Image.new("RGBA", (KW * 12 + 260, small.height * 5 + KH * 6 + 20), rgba(dark))
    page.paste(on(small, 4, light), (0, 0))
    page.paste(on(small, 4, dark), (small.width * 4 + 10, 0))
    y = small.height * 4 + 10
    page.paste(on(big.crop((0, 0, KW * 4, KH)), 3, light), (0, y))
    page.paste(on(big.crop((KW * 4, 0, KW * 8, KH)), 3, dark), (0, y + KH * 3))
    for i, (k, bg) in enumerate(((10, light), (10, dark), (1, light), (1, dark))):
        page.paste(on(icon, k, bg), (KW * 12 + 10, y + (0, 250, 500, 530)[i]))
    y += KH * 6 + 10
    page.paste(on(big, 1, light), (0, y))
    page.paste(on(black(big), 1, light), (0, y + KH))
    for i, im in enumerate((small, black(small))):
        page.paste(on(im, 1, light), (KW * 8 + 10 + i * 250, y))
    page.convert("RGB").save(to / "all.png")


def main() -> None:
    mobs = {n: [draw(f).cv for f in range(5)] for n, draw in MOBS.items()}
    king = [inkmaster(n).cv for n in COLS]
    small, big, icon = sheet(list(mobs.values()), 48, 48), sheet([king], KW, KH), charm().im
    if "--preview" in sys.argv:
        gallery(Path(sys.argv[sys.argv.index("--preview") + 1]), small, big, icon)
    for name, row in mobs.items():
        check(name, sheet([row], 48, 48))
    for name, cv in zip(COLS, king):
        px = np.array(cv.im)
        assert set(np.unique(px[:, :, 3])) <= {0, 255}, f"{name}: 반투명 픽셀"
        edge = np.concatenate([px[0], px[-1], px[:, 0], px[:, -1]])
        cut = (edge[:, 3] > 0) & (edge != rgba(INK)).any(-1)
        assert not cut.any(), f"{name}: 가장자리 잘림 {int(cut.sum())}px"
        low = int(np.nonzero(px[:, :, 3])[0].max())
        assert low == KFOOT, f"{name}: 발바닥 y={low}, 기대 {KFOOT}"
    for im in (small, big, icon):
        assert not off_palette(im), f"팔레트 밖 색 {off_palette(im)}"
    top = int(np.nonzero(np.array(king[0].im)[:, :, 3])[0].min())
    save(small, "mobs_mudflat.png", {"fw": 48, "fh": 48, "rows": list(MOBS)})
    save(big, "boss_inkmaster.png", {
        "fw": KW, "fh": KH, "ox": 76, "oy": KFOOT + 1, "tall": KFOOT + 1 - top,
        "rows": [{c: i for i, c in enumerate(COLS)}],
    })


if __name__ == "__main__":
    main()
