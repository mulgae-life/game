"""곁 사냥터 "구름 바다": 구름 양, 기러기, 구름 해파리, 천둥벌거숭이와 왕 별 세는 기린, 별자리 지도 노리개.

실행: python3 tools/art/den_cloudsea.py [--preview 폴더]
결과: public/assets/mobs_cloudsea.png/json(48x48, 다섯 칸씩 네 줄)
      public/assets/boss_stargazer.png/json(144x160, 일곱 칸)
몹의 칸은 서기, 숨쉬기, 이동·준비, 공격, 맞음. 모두 왼쪽을 본다.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Callable, Sequence

import numpy as np
from PIL import Image, ImageDraw

from boss_kit import Big, finish, plug, polar
from mob_kit import WHITE, Pt, Ramp, face, paint, spline
from pix import INK, PAL, Cv, off_palette, rgba, save, sheet

P = PAL
IV, HAIR, DIRT, PAPER, LACQ, RED = P["ivory"], P["hair"], P["dirt"], P["paper"], P["lacquer"], P["red"]
FIRE, ROSE, BRASS, BLUE, STEEL, NIGHT = P["fire"], P["rose"], P["brass"], P["blue"], P["steel"], P["night"]
SKIN, FF = P["skin"], P["foxfire"]

FW = FH = 48
FOOT = 45  # 몹의 발바닥 외곽선이 놓이는 줄
KW, KH = 144, 160
KFOOT = 157  # 왕의 구름 방석 밑 외곽선이 놓이는 줄
KING_X = 80

CLOUD = [NIGHT[4], STEEL[3], STEEL[4], WHITE]
STORM = [NIGHT[1], NIGHT[2], NIGHT[3], NIGHT[4]]
WOOD = [DIRT[1], DIRT[2], DIRT[4], DIRT[5]]


# ================================================================ 함께 쓰는 붓
def part(a: Big, pts: Sequence[Pt], rr: Sequence[float], ramp: Ramp, bias: float = 0) -> np.ndarray:
    """검은 테를 두른 덩어리"""
    return a.limb(pts, rr, ramp, sep=INK, full=True, bias=bias)


def blob(a: Big, x: float, y: float, rx: float, ry: float, ramp: Ramp, rot: float = 0, bias: float = 0) -> np.ndarray:
    return a.ell(x, y, rx, ry, ramp, rot=rot, sep=INK, full=True, bias=bias)


def slab(a: Big, pts: Sequence[Pt], ramp: Ramp, r: float = 4, smooth: bool = False, bias: float = 0) -> np.ndarray:
    return a.puff(a.shape(pts, smooth), ramp, r, sep=INK, full=True, bias=bias)


def over(a: Big, draw: Callable[[Big], object]) -> None:
    """다 그린 그림 위에 따로 외곽선을 두른 조각을 얹는다"""
    c = Big(a.w, a.h)
    draw(c)
    a.cv.paste(c.outline().cv, 0, 0)


def lay(a: Big, draw: Callable[[Big], object]) -> None:
    """그리는 도중에 조각을 얹는다. 바깥 외곽선은 finish가 두르므로 그림과 겹치는 자리에만 먹선을 넣는다"""
    c = Big(a.w, a.h)
    draw(c)
    a._sep(c._alpha(), INK, True)
    a.cv.paste(c.cv, 0, 0)


def streak(a: Big, lines: Sequence[Sequence[Pt]], c: str = WHITE) -> None:
    """외곽선 없는 움직임 선. 그림 위와 칸 가장자리 한 줄은 비운다"""
    clear = ~a._alpha() & (a.xx > 0) & (a.xx < a.w - 1) & (a.yy > 0) & (a.yy < a.h - 1)
    for ln in lines:
        a.line(ln, c, clear)


def star4(a: Big, x: int, y: int, c: str = BRASS[3], n: int = 1) -> None:
    a.cv.dots([(x + i, y) for i in range(-n, n + 1)] + [(x, y + i) for i in range(-n, n + 1)], c)


def drop(a: Big, x: int, y: int) -> None:
    """물방울"""
    a.cv.grid(x, y, [".k.", "kwk", "kbk", ".k."], {"k": INK, "w": WHITE, "b": BLUE[4]})


def mix(p: Pt, q: Pt, k: float) -> Pt:
    return (p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k)


def recolor(a: Big, m: np.ndarray, src: Ramp, dst: Ramp) -> None:
    """명암은 두고 빛깔만 바꾼다"""
    px = np.array(a.cv.im)
    old = px.copy()
    for c, d in zip(src, dst):
        px[m & (old == rgba(c)).all(-1)] = rgba(d)
    put_back(a, px)


def put_back(a: Big, px: np.ndarray) -> None:
    a.cv.im = Image.fromarray(px, "RGBA")
    a.cv.d = ImageDraw.Draw(a.cv.im)


def cloud(a: Big, balls: Sequence[tuple[float, float, float]], ramp: Ramp = CLOUD, bias: float = 0.14) -> np.ndarray:
    """뭉게구름. 뒤엣것부터 차례로 얹고, 덩이 사이는 먹선 대신 그늘빛으로 가른다"""
    solid = np.zeros((a.h, a.w), bool)
    for x, y, r in balls:
        cx, cy = a.at(x, y)
        solid |= np.hypot(a.xx - cx, a.yy - cy) <= r
    a._sep(solid, INK, True)
    for x, y, r in balls:
        a.ell(x, y, r, r, ramp, sep=ramp[0], bias=bias, clip=solid)
    return solid


def puffs(a: Big, items: Sequence[tuple[float, float, float]], ramp: Ramp = CLOUD) -> None:
    """떨어져 나온 구름 조각. 큰 덩이 하나에 작은 덩이 둘이 붙는다"""
    for x, y, r in items:
        over(a, lambda c, x=x, y=y, r=r: cloud(c, [(x + r * 0.9, y + r * 0.35, r * 0.62), (x - r * 0.85, y + r * 0.4, r * 0.55), (x, y, r)], ramp))


def bolt(a: Big, pts: Sequence[Pt], w: float = 1.6) -> None:
    """먹선을 두른 번개"""
    over(a, lambda c: [c.limb([p, q], [w0, w1], [FIRE[3], FIRE[4]], bias=0.2) for p, q, w0, w1 in zip(
        pts, pts[1:], np.linspace(w, w * 0.5, len(pts) - 1), np.linspace(w * 0.9, 0.5, len(pts) - 1))])


# ================================================================ 구름 양
SOOT = [HAIR[0], HAIR[1], HAIR[2]]
BARE = [ROSE[1], ROSE[2], SKIN[3], P["glow"][0]]
SHEEP_C = {"k": INK, "w": WHITE, "l": HAIR[3], "h": P["rock"][5], "p": ROSE[2], "m": RED[0], "t": ROSE[1], "e": PAPER[3]}
SHEEP = [
    "hhhhh.hhhh",
    "hhhhh.hhhh",
    "wkkww.kkww",
    "wkkww.kkww",
    "..........",
    "..........",
    ".pp.p.....",
    "..........",
    "..lll.....",
]
# 얼굴이 검어 눈꺼풀을 넓게 칠하면 물안경으로 보인다. 감은 눈은 밝은 선으로만 긋는다
SHEEP_SHUT = [
    "..........",
    "..........",
    "e...e.e..e",
    ".eee...ee.",
    "..........",
    "..........",
    ".pp.p.....",
    "..........",
    "..lll.....",
]
SHEEP_KEEN = [
    "l.......ll",
    "llll.llll.",
    "wwwll.lwww",
    "wkkww.kkww",
    "wkkww.kkww",
    "..........",
    ".pp.p.....",
    "..........",
    ".lllll....",
]
SHEEP_OUCH = [
    ".www..www.",
    "wwwww.wwww",
    "wwkww.wkww",
    "wwwww.wwww",
    ".www..www.",
    "..........",
    ".pp.p.....",
    ".wmmmw....",
    ".mmttm....",
    "..mmm.....",
]


def fence(a: Big, x: float, y: float, rot: float = 0) -> None:
    """작은 나무 울타리. x, y는 가운데. 끝이 뾰족한 말뚝 셋에 가로대 둘"""

    def draw(c: Big) -> None:
        c.pose(rot, (x, y))
        for q in (x - 6.6, x, x + 6.6):
            c.poly([(q - 1.4, y - 4), (q, y - 6.4), (q + 1.4, y - 4), (q + 1.4, y + 6), (q - 1.4, y + 6)], WOOD[2])
            c.line([(q - 1.4, y - 4), (q - 1.4, y + 6)], WOOD[3])
        # 가로대가 말뚝 앞을 지나야 널판이 아니라 울타리로 읽힌다
        for r in (-1.6, 3.4):
            m = c.poly([(x - 9, y + r - 0.5), (x + 9, y + r - 0.5), (x + 9, y + r + 0.6), (x - 9, y + r + 0.6)], WOOD[1], sep=WOOD[0], full=True)
            c.line([(x - 9, y + r - 0.5), (x + 9, y + r - 0.5)], WOOD[2], m)
            c.px([(q, y + r) for q in (x - 6.6, x, x + 6.6)], WOOD[0])

    lay(a, draw)


def sheep_leg(a: Big, hip: Pt, knee: Pt, foot: Pt, far: bool = False) -> None:
    c = SOOT[:2] if far else SOOT
    part(a, [hip, knee, foot], [1.8, 1.4, 1.3], c)
    part(a, [(foot[0] + 0.6, foot[1]), (foot[0] - 1.4, foot[1])], [1.2, 1.2], [HAIR[1], HAIR[3]] if not far else [HAIR[1], HAIR[2]])


def sheep_head(a: Big, x: float, y: float, rows: Sequence[str], ear: float = 0, cap: float = 1) -> None:
    """검은 얼굴. 귀는 옆으로 처지고 정수리에 구름 한 덩이가 앉았다"""
    part(a, [(x + 5, y - 3), (x + 10, y - 2 + ear), (x + 12.6, y + 1 + ear * 1.6)], [1.6, 2.2, 1.1], SOOT)
    a.line([(x + 8, y - 1.6 + ear), (x + 11, y - 0.4 + ear * 1.4)], ROSE[1])
    part(a, [(x - 4, y - 4), (x - 7.4, y - 4 + ear * 0.7)], [1.6, 1.2], SOOT)
    part(a, [(x + 1.4, y - 3), (x + 0.4, y + 1), (x - 1.6, y + 5)], [6.4, 6, 4.4], SOOT, bias=0.06)
    face(a, x - 0.4, y + 1.6, rows, SHEEP_C)
    if cap:
        cloud(a, [(x + 6.4, y - 6, 2.6), (x - 3.4, y - 6.6, 2.6), (x + 1.4, y - 7.6, 3.8)])


def cloudsheep(f: int) -> Big:
    a = Big(FW, FH)
    if f in (0, 1):
        b = f
        sheep_leg(a, (24, 35 + b), (24.4, 39), (24, 43.6), True)
        sheep_leg(a, (33, 35 + b), (33.4, 39), (33, 43.6), True)
        cloud(a, [(43.4, 24 + b * 2, 3)])
        sheep_leg(a, (19, 35 + b), (18.6, 39), (18, 43.6))
        sheep_leg(a, (38, 35 + b), (39, 39), (38.6, 43.6))
        w = b * 0.7
        cloud(a, [(39, 21 + b, 5.4), (40, 29 + b, 5.6), (32, 15.6 + b, 6 + w), (23, 17 + b, 5.6), (21, 26 + b, 6), (26, 33 + b, 5.6), (35, 33.4 + b, 5.6), (31, 25 + b, 8.4 + w)])
        # 울타리를 매단 새끼줄
        part(a, [(20, 24 + b), (17, 28 + b), (13, 30.6 + b * 2)], [0.9, 0.9, 0.9], [PAPER[1], PAPER[3]])
        sheep_head(a, 12, 18.6 + b * 1.4, SHEEP_SHUT if b else SHEEP, b * 2)
        fence(a, 12.4, 35 + b * 2, b * 5)
    elif f == 2:
        # 울타리를 앞에 세워 놓고 엉덩이를 씰룩거리며 폭을 잰다
        sheep_leg(a, (30, 38), (32, 41), (28, 43.6), True)
        sheep_leg(a, (42, 34), (45, 38), (42, 43.6), True)
        cloud(a, [(44, 19, 2.8)])
        cloud(a, [(41, 24, 5), (41, 32, 5), (35, 20, 5.6), (27, 24, 5.4), (25, 33, 5.6), (31, 37, 5), (38, 37, 4.6), (33, 29, 8)])
        sheep_leg(a, (27, 39), (23, 41), (26, 43.6))
        sheep_leg(a, (38, 38), (41, 40), (37, 43.6))
        sheep_head(a, 18, 20.4, SHEEP_KEEN, -3)
        fence(a, 12, 38)
    elif f == 3:
        # 제 울타리를 폴짝 넘으며 정수리로 들이받는다
        fence(a, 27, 38)
        sheep_leg(a, (37, 24), (42, 27), (45, 31), True)
        cloud(a, [(43, 11, 2.8)])
        sheep_leg(a, (27, 26), (22, 30), (26, 33), True)
        cloud(a, [(39, 13, 5), (39, 20, 5), (32, 10, 5.6), (24, 12, 5.4), (22, 21, 5.4), (28, 25, 5), (35, 25, 5), (30, 18, 8)])
        sheep_leg(a, (23, 26), (15, 29), (19, 33))
        sheep_leg(a, (35, 27), (40, 31), (45, 35))
        sheep_head(a, 11, 20, SHEEP_KEEN, -4)
    else:
        # 구름털이 몽땅 흩어졌다. 정수리 한 줌과 앙상한 맨몸뿐이다
        # 무릎이 서로 맞닿게 후들거린다. 바깥으로 벌리면 다리 두 짝이 고리로 보인다
        sheep_leg(a, (26, 32), (27.4, 37), (28, 43.6), True)
        sheep_leg(a, (35, 32), (33.4, 37), (33, 43.6), True)
        part(a, [(39, 26), (43, 24), (44, 21)], [1.2, 0.9, 0.8], BARE)
        m = part(a, [(22, 28), (29, 27.4), (37, 28.6)], [4.4, 4.2, 5], BARE)
        for x in (26, 29, 32):
            a.line([(x, 25), (x + 1, 27), (x, 30)], ROSE[1], m)
        sheep_leg(a, (21, 31), (23, 37), (20.4, 43.6))
        sheep_leg(a, (39, 32), (37, 37), (40.6, 43.6))
        part(a, [(19, 24), (17, 28), (12, 31)], [0.9, 0.9, 0.9], [PAPER[1], PAPER[3]])
        sheep_head(a, 13, 18, SHEEP_OUCH, -5)
        fence(a, 10, 36, -20)
    plug(a, 2)
    a = finish(a, FOOT)
    if f == 2:
        streak(a, [[(44, 12), (46, 9)], [(39, 11), (40, 8)]])
        streak(a, [[(6, 8), (9, 11)], [(3, 14), (6, 15)]], BRASS[3])
    elif f == 3:
        streak(a, [[(38, 37), (44, 41)], [(39, 42), (44, 44)], [(41, 4), (46, 6)]])
        streak(a, [[(2, 6), (5, 9)], [(1, 30), (4, 28)]], BRASS[3])
    elif f == 4:
        puffs(a, [(30, 6, 3.4), (34, 16, 2.8), (41, 9, 2.6)])
    return a


# ================================================================ 기러기
GOOSE = [DIRT[0], DIRT[1], DIRT[2], DIRT[3], DIRT[4]]
GOOSE_FAR = [DIRT[0], DIRT[0], DIRT[1], DIRT[2]]
CREAM = [PAPER[0], PAPER[2], PAPER[3], IV[3]]
BILL = [FIRE[1], FIRE[2], FIRE[3]]
GOOSE_C = {"k": INK, "w": WHITE, "l": DIRT[5], "d": DIRT[0], "p": RED[2]}
GEYE = ["kkkkk.", "wkkwkk", "wkkwww", ".www.."]
GEYE_SHUT = [".llll.", "llllll", "kllllk", ".kkkk."]
GEYE_KEEN = ["kk....", "wkkkk.", "wkkwkk", ".www.."]


def chart(a: Big, x: float, y: float, rot: float = 0, n: int = 3, w: float = 4, h: float = 10) -> None:
    """접었다 편 지도. 접힌 면마다 밝기가 다르고 길과 붉은 표시가 있다. x, y는 왼쪽 위"""

    def draw(c: Big) -> None:
        c.pose(rot, (x, y))
        for i in range(n):
            x0, x1 = x + i * w, x + (i + 1) * w
            d0, d1 = (0, 1.8) if i % 2 == 0 else (1.8, 0)
            c.poly([(x0, y + d0), (x1, y + d1), (x1, y + h + d1), (x0, y + h + d0)], (PAPER[3], PAPER[1])[i % 2])
        m = c._alpha()
        c.line([(x + 1, y + h * 0.75), (x + w * 0.9, y + h * 0.5), (x + w * 1.7, y + h * 0.7), (x + w * n - 1, y + h * 0.35)], BLUE[3], m)
        c.px([(x + w * n - 2, y + h * 0.3), (x + w * n - 3, y + h * 0.3), (x + w * n - 2, y + h * 0.3 + 1), (x + w * n - 3, y + h * 0.3 + 1)], RED[2])
        c.px([(x + 1.4, y + h * 0.3), (x + 2.4, y + h * 0.2 + 1), (x + w + 1.4, y + h * 0.3)], DIRT[3])

    lay(a, draw)


def compass(a: Big, x: float, y: float, deg: float = 60) -> None:
    """가슴에 매단 나침반"""
    blob(a, x, y, 3.6, 3.6, BRASS[1:])
    a.ell(x, y, 2.4, 2.4, [IV[3], WHITE])
    a.line([(x, y), polar((x, y), deg, 2)], RED[2])
    a.line([(x, y), polar((x, y), deg + 180, 2)], BLUE[1])


def wing(a: Big, sh: Pt, el: Pt, tips: Sequence[Pt], far: bool = False, w: float = 2) -> None:
    """깃이 부채처럼 갈라진 날개. tips는 바깥 깃부터"""
    c = GOOSE_FAR if far else GOOSE
    for i, t in enumerate(reversed(tips)):
        k = i / max(1, len(tips) - 1)
        root = mix(sh, el, 0.35 + 0.65 * k)
        m = part(a, [root, mix(root, t, 0.6), t], [w, w * 1.05, w * 0.55], c)
        a.line([mix(root, t, 0.8), t], DIRT[5] if not far else DIRT[3], m)
    m = part(a, [sh, mix(sh, el, 0.6), el], [3.6, 3.2, 2.2], c, bias=0.08)
    a.line([mix(sh, el, 0.2), mix(sh, el, 0.9)], c[-1], m)


def goose_head(a: Big, x: float, y: float, rows: Sequence[str], gape: float = 0, tilt: float = 0) -> None:
    a.pose(tilt, (x, y))
    if gape:
        part(a, [(x - 3, y + 2), (x - 8, y + 3 + gape), (x - 10, y + 3 + gape)], [1.6, 1.5, 0.9], BILL)
        part(a, [(x - 3, y + 1.4), (x - 7, y + 1.4 + gape * 0.5)], [1.4, 0.8], [RED[1]])
    m = part(a, [(x - 3, y + 0.6), (x - 7, y + 1.4 - gape * 0.4), (x - 10.4, y + 2.4 - gape * 0.6)], [2.6, 2, 1.1], BILL)
    a.px([(x - 10.4, y + 2 - gape * 0.6), (x - 10.4, y + 3 - gape * 0.6)], INK)
    a.px([(x - 6.4, y + 0.6 - gape * 0.4)], FIRE[0])
    if not gape:
        a.line([(x - 4, y + 2.6), (x - 9, y + 3.4)], FIRE[0], m)
    blob(a, x, y, 5, 4.6, GOOSE, bias=0.08)
    a.pose()
    ex, ey = a.ip(x, y)
    face(a, ex + 0.4, ey - 0.4, rows, GOOSE_C)


def goose_body(a: Big, chest: Pt, mid: Pt, tail: Pt) -> np.ndarray:
    """밤색 몸통. 배 밑은 희고 꽁지에 흰 단이 있다"""
    t = mix(mid, tail, 1.0)
    d = math.degrees(math.atan2(-(tail[1] - mid[1]), tail[0] - mid[0]))
    for k in (-20, 20, 0):
        m = part(a, [mid, polar(t, d + k, 3)], [3, 1.6], GOOSE_FAR)
        a.line([polar(t, d + k, 1.4), polar(t, d + k, 4)], WHITE, m)
    m = part(a, [chest, mid, mix(mid, tail, 0.6)], [6.4, 7, 4], GOOSE, bias=0.04)
    under = m & (a.yy > a.at(*mid)[1] + 3)
    paint(a, under, IV[2])
    paint(a, under & (a.yy < a.at(*mid)[1] + 4.6) & ((a.xx.astype(int) + a.yy.astype(int)) % 2 == 0), DIRT[4])
    return m


def feet(a: Big, x: float, y: float, dx: float, dy: float) -> None:
    for k in (4.4, 0):
        part(a, [(x + k, y), (x + k + dx * 0.5, y + dy * 0.6)], [0.9, 0.9], BILL[:2])
        part(a, [(x + k + dx * 0.5, y + dy * 0.6), (x + k + dx, y + dy)], [1.1, 1.8], BILL)


def wildgoose(f: int) -> Big:
    a = Big(FW, FH)
    if f in (0, 1):
        b = f * -2  # 날개를 내리칠 때 몸이 솟는다
        # 뒤 날개로는 지도를 펴 들고, 앞 날개로 젓는다
        feet(a, 32, 31 + b * 0.6, 4, 3)
        goose_body(a, (24, 27 + b), (32, 25.6 + b), (41, 23 + b))
        part(a, [(22, 27 + b), (18, 32 + b * 0.8), (13, 30 + b)], [2.4, 2.2, 1.4], GOOSE_FAR)
        part(a, [(22, 26 + b), (19, 19 + b), (16, 13 + b)], [4.8, 3.8, 3.6], GOOSE)
        if f:
            wing(a, (30, 23), (37, 28), [(46, 30), (45, 34), (40, 35.4), (34, 35)])
        else:
            wing(a, (30, 24), (34, 14), [(43, 3), (45, 7), (45, 11.6), (43, 16), (39, 19)])
        part(a, [(18, 22 + b), (20, 25 + b), (24, 21 + b)], [0.8, 0.8, 0.8], [RED[1], RED[2]])
        compass(a, 21, 27 + b, 60 - f * 50)
        goose_head(a, 15, 11 + b, GEYE_SHUT if f else GEYE)
        chart(a, 2, 20 + b * 0.4, 0)
        # 깃 끝이 지도 앞으로 넘어와야 떠 있지 않고 쥔 것으로 보인다
        for x, y in ((9, 25.4), (7, 28)):
            part(a, [(16, y + 3.6 + b), (x + 3.4, y + 2.6 + b * 0.7), (x, y + b * 0.4)], [1.7, 1.4, 0.9], GOOSE[1:])
    elif f == 2:
        # 지도는 등에 꽂고 두 날개로 바람을 그러모은다
        chart(a, 28, 8, 10, 2, 4, 11)
        wing(a, (29, 22), (38, 14), [(45, 3), (46, 8), (46, 13), (45, 18), (42, 22)], True)
        feet(a, 27, 32, 2, 3)
        goose_body(a, (25, 26), (31, 28), (40, 31))
        part(a, [(24, 25), (25, 18), (22, 13)], [5, 4, 3.8], GOOSE)
        wing(a, (22, 24), (12, 18), [(2, 6), (1.6, 11), (2, 16), (4, 21), (8, 24)])
        part(a, [(20, 21), (24, 24), (29, 21)], [0.8, 0.8, 0.8], [RED[1], RED[2]])
        compass(a, 24, 26, 100)
        goose_head(a, 22, 11, GEYE_KEEN, 0, -4)
    elif f == 3:
        # 두 날개를 앞으로 확 밀어 맞바람을 일으킨다. 위아래로 벌려야 두 날개가 한 덩어리로 붙지 않는다
        chart(a, 32, 9, 14, 2, 4, 11)
        feet(a, 40, 30, 4, 4)
        wing(a, (28, 20), (17, 11), [(9, 2), (4.6, 4), (2.4, 8), (3, 12.6)], True)
        goose_body(a, (28, 24), (35, 26), (43, 29))
        part(a, [(27, 23), (26, 16), (23, 10)], [5, 4, 3.8], GOOSE)
        part(a, [(23, 18), (25, 22), (31, 19)], [0.8, 0.8, 0.8], [RED[1], RED[2]])
        goose_head(a, 22, 8, GEYE_KEEN, 2.4)
        compass(a, 27, 24, 180)
        wing(a, (31, 26), (20, 28), [(5, 23), (3, 27), (4, 31), (8, 34), (13, 35)])
    else:
        # 지도가 얼굴에 철썩 붙었다
        wing(a, (30, 22), (39, 18), [(46, 8), (46, 13), (45, 18), (43, 23)], True)
        feet(a, 25, 31, -2, 4)
        goose_body(a, (25, 25), (31, 27), (40, 32))
        part(a, [(24, 24), (24, 17), (20, 12)], [5, 4, 3.8], GOOSE)
        wing(a, (22, 25), (13, 26), [(3, 20), (2, 25), (3, 30), (7, 33)])
        part(a, [(20, 20), (24, 23), (29, 20)], [0.8, 0.8, 0.8], [RED[1], RED[2]])
        compass(a, 26, 28, 210)
        goose_head(a, 19, 11, GEYE_SHUT)
        chart(a, 11, 4, -8, 3, 4.6, 11)
        # 종이 밑으로 삐져나온 부리
        part(a, [(12, 15), (7, 16)], [1.6, 1], BILL)
    plug(a, 2)
    a = finish(a, FOOT)
    if f == 2:
        streak(a, [[(8, 28), (13, 31), (18, 31)], [(6, 33), (12, 36)], [(36, 6), (33, 3), (28, 3)], [(41, 27), (45, 25)]])
    elif f == 3:
        # 끝이 말린 바람
        streak(a, [[(12, 18), (6, 18), (3, 19), (2, 21), (4, 22)], [(15, 38), (8, 39), (4, 38), (3, 36)]])
    elif f == 4:
        star4(a, 40, 6)
        star4(a, 5, 9)
        for q in ([(31, 8), (32.4, 11), (35.4, 13)], [(9, 34), (13, 35.6), (17, 34.4)]):
            over(a, lambda c, q=q: c.limb(q, [0.4, 1.2, 0.4], GOOSE[2:]))
    return a


# ================================================================ 구름 해파리
JELLY_C = {"k": INK, "w": WHITE, "b": BLUE[4], "n": NIGHT[0], "m": RED[0], "t": ROSE[1], "p": P["purple"][3]}
JELLY = [
    "kkk......kkk",
    "wwkkk..kkkww",
    "wwwww..wwwww",
    "wkkww..wkkww",
    "wkkww..wkkww",
    ".www....www.",
    "p..........p",
    "....kkkk....",
    "...k....k...",
]
JELLY_SHUT = [
    "............",
    "............",
    "............",
    "b...b..b...b",
    ".bbb....bbb.",
    "............",
    "p..........p",
    "....kkkk....",
    "...k....k...",
]
JELLY_MAD = [
    "kk........kk",
    "kkkk....kkkk",
    "wwkkk..kkkww",
    "wkkww..wkkww",
    "wkkww..wkkww",
    ".www....www.",
    "............",
    "..kkkkkkkk..",
    "..kwwkwwkk..",
    "..kkkkkkkk..",
]
JELLY_ROAR = [
    "kk........kk",
    "kkkk....kkkk",
    "wkkkk..kkkkw",
    "wkkww..wkkww",
    ".www....www.",
    "..kkkkkkkk..",
    "..kwwwwwwk..",
    "..kmmmmmmk..",
    "...kmttmk...",
    "....kkkk....",
]
JELLY_OUCH = [
    "kk......kk",
    "..kk..kk..",
    "..kk..kk..",
    "kk......kk",
    "...kkkk...",
    "...kttk...",
    "....tt....",
]
BOOT = ["yyyyo", "oyyyo", "yyyyo", "yyyyo", "wyyyyo", "wyyyyyo", "ssssss"]
BOOT_C = {"y": FIRE[3], "o": FIRE[2], "w": FIRE[4], "s": FIRE[0]}


def boot(a: Big, x: float, y: float, turn: int = 0) -> None:
    """고무장화. x, y는 발목의 가운데 위. turn 1이면 밑창이 앞을 본다(찬다)"""
    c = Cv(7, 7)
    for j, row in enumerate(BOOT):
        # 목은 뒤쪽에 서고 코가 앞으로 나온다
        c.grid(7 - len(row), j, [row], BOOT_C)
    im = c.im.rotate(-90 * turn, expand=True) if turn else c.im
    ox, oy = (math.floor(x + 0.5) - 4, math.floor(y + 0.5)) if not turn else (math.floor(x + 0.5) - 6, math.floor(y + 0.5) - 3)
    lay(a, lambda c: c.cv.paste(im, ox, oy))


def rainleg(a: Big, pts: Sequence[Pt], w: float = 1.2) -> None:
    """빗줄기 다리. 마디마다 물방울이 맺혀 끊길 듯 이어진다"""
    part(a, pts, [w] * len(pts), [BLUE[2], BLUE[3], BLUE[4]], bias=0.1)
    s = spline(pts, 12)
    for i in range(3, len(s) - 2, 7):
        a.px([(float(s[i][0]), float(s[i][1]))], WHITE)
        a.px([(float(s[i][0]), float(s[i][1]) + 2)], BLUE[2])


def cloudjelly(f: int) -> Big:
    a = Big(FW, FH)
    legs: Sequence[tuple[Sequence[Pt], Pt, int]]
    if f in (0, 1):
        b = f * 1.4
        up = (0, 3, 0, 3) if f == 0 else (3, 0, 3, 0)
        xs = (10, 19, 29, 39)
        for i, x in enumerate(xs):
            rainleg(a, [(x + (24 - x) * 0.25, 19 + b), (x + (1.4 if i % 2 else -1.4), 25), (x, 30 - up[i])])
            boot(a, x, 29 - up[i])
        cloud(a, [(9, 17 + b, 5), (39, 17 + b, 5), (14, 11 + b, 6), (34, 11 + b, 6), (24, 8 + b, 6.4), (17, 18 + b, 5), (31, 18 + b, 5), (24, 15 + b, 8.4)], STORM, 0.06)
        face(a, 23.4, 14.6 + b, JELLY_SHUT if f else JELLY, JELLY_C)
    elif f == 2:
        # 물을 잔뜩 머금어 시커멓게 부풀고 다리를 오그렸다
        for i, x in enumerate((13, 20, 28, 35)):
            rainleg(a, [(x, 25), (x + (2 if i % 2 else -2), 28), (x, 31)])
            boot(a, x, 29)
        cloud(a, [(7, 17, 5.6), (41, 17, 5.6), (12, 9, 6.6), (36, 9, 6.6), (24, 6.4, 6), (13, 22, 6), (35, 22, 6), (24, 24, 6), (24, 15, 10.4)], [NIGHT[0], NIGHT[1], NIGHT[2], NIGHT[3]], 0.06)
        face(a, 23.4, 14.6, JELLY_MAD, JELLY_C)
    elif f == 3:
        # 몸을 젖히고 비를 쏟으며 두 발로 찬다
        rainleg(a, [(36, 20), (39, 26), (40, 30)])
        boot(a, 40, 29)
        rainleg(a, [(30, 21), (31, 27), (30, 31)])
        boot(a, 30, 30)
        rainleg(a, [(24, 21), (17, 27), (10, 28)])
        rainleg(a, [(20, 15), (14, 18.6), (8, 17.6)], 1.5)
        cloud(a, [(17, 16, 5), (43, 15, 4), (21, 9, 6), (38, 8.6, 5.6), (30, 6.6, 6), (22, 19, 5), (37, 18, 5), (30, 14, 8.4)], STORM, 0.06)
        boot(a, 8, 28, 1)
        boot(a, 7, 17, 1)
        face(a, 28.4, 13.6, JELLY_ROAR, JELLY_C)
    else:
        # 물이 다 짜져 솜뭉치가 되었다. 장화만 그대로라 더 커 보인다
        for x, y, s in ((12, 28, -3), (19, 30, 1), (28, 30, -1), (36, 28, 3)):
            part(a, [(24 + (x - 24) * 0.3, 21), (x + s, 24), (x, y + 1)], [0.8, 0.7, 0.7], [STEEL[2], STEEL[3]])
            boot(a, x, y)
        cloud(a, [(18, 19, 3.4), (30, 19, 3.4), (19, 13, 3.6), (29, 13, 3.6), (24, 11, 3.6), (24, 17, 6)], [IV[1], IV[2], IV[3], WHITE])
        face(a, 23.6, 17, JELLY_OUCH, JELLY_C)
    plug(a, 2)
    a = finish(a, FOOT)
    if f in (0, 1):
        for x, y in ((14, 24), (24, 25), (34, 24), (24, 31), (5, 26), (43, 25)):
            streak(a, [[(x, y + f * 2), (x, y + 2 + f * 2)]], BLUE[4])
    elif f == 2:
        streak(a, [[(3, 6), (5, 8)], [(45, 6), (43, 8)], [(2, 28), (4, 27)], [(46, 28), (44, 27)]], BRASS[3])
    elif f == 3:
        for x, y in ((13, 32), (18, 30), (23, 27), (24, 33), (35, 27), (20, 36), (2, 25), (3, 34), (44, 24), (25, 39), (35, 33)):
            streak(a, [[(x, y), (x - 1, y + 3)]], BLUE[4])
        streak(a, [[(2, 12), (8, 11)], [(3, 40), (9, 40)]])
    elif f == 4:
        for x, y in ((9, 14), (38, 13), (23, 24), (13, 5), (34, 4)):
            drop(a, x, y)
    return a


# ================================================================ 천둥벌거숭이
PINK = [ROSE[0], ROSE[1], ROSE[2], SKIN[3]]
CHAR = [HAIR[0], HAIR[1], HAIR[2], HAIR[3]]
HIDE = [PAPER[1], PAPER[2], PAPER[3], IV[3]]
DOWN = [STEEL[2], STEEL[4]]
BARE_C = {"k": INK, "w": WHITE, "p": RED[3], "y": FIRE[3], "o": FIRE[2], "m": RED[0], "t": ROSE[1], "l": P["glow"][0]}
CHICK = [
    "kkk....kkk.",
    ".kkkk.kkkk.",
    "wwwww.wwwww",
    "wkkww.wkkww",
    "wkkww.wkkww",
    ".www...www.",
    ".yyyyyyy...",
    "ykkkkkkky..",
    ".ymttmy...p",
    "..ooo......",
]
CHICK_SHUT = [
    "...........",
    ".lll...lll.",
    "lllll.lllll",
    "kkkkk.kkkkk",
    "...........",
    "...........",
    ".yyyyyyy...",
    "okkkkkkko..",
    ".ooooooo..p",
    "...........",
]
CHICK_YELL = [
    "k........k.",
    "kkkk..kkkk.",
    "wwkkk.kkkww",
    "wkkww.wkkww",
    "wkkww.wkkww",
    ".yyyyyyy...",
    "ykkkkkkky..",
    "ymmmmmmmy..",
    ".ymtttmy...",
    "..ooooo....",
]
CHICK_OUCH = [
    ".www...www.",
    "wwwww.wwwww",
    "wwkww.wwkww",
    "wwwww.wwwww",
    ".www...www.",
    "...........",
    "...yyy.....",
    "..ykkky....",
    "..ykkko....",
    "...ooo.....",
]


def stick(a: Big, hand: Pt, deg: float, ln: float = 8) -> Pt:
    """둥근 솜머리가 달린 북채"""
    t = polar(hand, deg, ln)
    part(a, [polar(hand, deg + 180, 2), t], [0.8, 0.8], [DIRT[2], DIRT[4]])
    blob(a, *t, 2.2, 2.2, RED[1:])
    return t


def drum(a: Big, x: float, y: float, r: float = 10, rot: float = 0, torn: bool = False) -> None:
    """제 몸보다 큰 북. 가죽 면이 왼쪽 앞을 본다"""
    a.pose(rot, (x, y))
    d = 6
    side = slab(a, [(x - 1, y - r - 0.6), (x + d, y - r + 1), (x + d + 3, y - r * 0.5), (x + d + 4, y), (x + d + 3, y + r * 0.5), (x + d, y + r - 1), (x - 1, y + r + 0.6)], RED, 5, True)
    for k in (-0.62, -0.2, 0.24, 0.66):
        a.px([(x + d + 2.4 - abs(k) * 3, y + r * k)], BRASS[3])
    a.line([(x + d - 1, y - r), (x + d + 1.4, y), (x + d - 1, y + r)], RED[0], side)
    blob(a, x, y, r * 0.86, r, BRASS[1:])
    m = a.ell(x, y, r * 0.86 - 1.4, r - 1.4, HIDE, sep=LACQ[1], full=True, bias=0.1)
    if torn:
        # 가죽에 벼락 꼴 구멍이 났다. 둥글게 찢으면 이빨 난 입으로 보인다
        a.poly([(x + 3, y - 7), (x - 4, y + 1), (x - 0.6, y + 1), (x - 3, y + 7), (x + 4.4, y - 1.4), (x + 1, y - 1.4)], INK, sep=HIDE[0], full=True)
    else:
        # 세 빛깔 소용돌이 무늬
        rr = np.hypot((a.xx - a.at(x, y)[0]) / 0.86, a.yy - a.at(x, y)[1])
        t = np.degrees(np.arctan2(a.yy - a.at(x, y)[1], a.xx - a.at(x, y)[0]))
        w = (t + rr * 26 + rot) % 360
        disk = m & (rr < r * 0.6)
        for i, c in enumerate((RED[2], BLUE[2], BRASS[2])):
            paint(a, disk & (w >= i * 120) & (w < i * 120 + 120), c)
    a.pose()


def baby_head(a: Big, x: float, y: float, rows: Sequence[str], ramp: Ramp = PINK, tufts: Sequence[tuple[float, float]] = ((112, 6), (84, 8), (58, 6)), curl: float = 2) -> None:
    """솜털 몇 가닥뿐인 큰 머리"""
    for d, ln in tufts:
        p, q = polar((x + 0.6, y), d, 6), polar((x + 0.6, y), d, 6 + ln)
        part(a, [p, mix(p, q, 0.6), (q[0] + curl, q[1] + abs(curl) * 0.4)], [0.8, 0.9, 0.9], DOWN)
    blob(a, x, y, 8, 7, ramp, bias=0.12)
    face(a, x - 0.6, y + 0.8, rows, BARE_C)


def baby_body(a: Big, x: float, y: float, ramp: Ramp = PINK, legs: tuple[Pt, Pt] = ((-3, 13), (4, 13)), puff: float = 1) -> None:
    """앙상한 몸과 구름 기저귀. x, y는 가슴"""
    for dx, dy in reversed(legs):
        f = (x + dx, y + dy)
        for k in (-3, 2.4):
            part(a, [f, (f[0] + k, f[1] + 0.6)], [0.8, 0.7], BILL[:2])
        part(a, [(x + dx * 0.5, y + 7), f], [1.1, 0.9], BILL[:2])
    m = part(a, [(x, y - 3), (x + 0.6, y + 4)], [3.8, 4.8], ramp, bias=0.05)
    for k in (-2, 0.4):
        a.line([(x - 1, y + k), (x + 2.4, y + k + 0.6)], ramp[1], m)
    cloud(a, [(x - 3.6, y + 6, 3.2 * puff), (x + 5, y + 6, 3.4 * puff), (x + 0.6, y + 7.6, 3.8 * puff)])


def sling(a: Big, sh: Pt, rim: Pt) -> None:
    """어깨에서 북으로 건너가는 멜빵"""
    part(a, [sh, mix(sh, rim, 0.5), rim], [1, 1, 1], [BLUE[2], BLUE[3]])


def thunderbare(f: int) -> Big:
    a = Big(FW, FH)
    if f in (0, 1):
        b = f
        baby_body(a, 32, 30.6 + b * 0.6)
        sling(a, (34.6, 28 + b), (23, 36))
        baby_head(a, 31, 22 + b * 1.4, CHICK_SHUT if f else CHICK, curl=2 - b * 4.6)
        drum(a, 13.4, 33.4, 10.4)
        part(a, [(34, 28 + b), (38, 31 + b), (34, 34 + b)], [1.5, 1.4, 1.5], PINK)
        # 한 채는 어깨에 걸치고 한 채로는 북 위를 톡톡 두드린다
        stick(a, (34, 34 + b), 46 - f * 16, 11)
        t = (19, 20.6 - b * 3)
        part(a, [(27, 29 + b), (23.6, 26)], [1.4, 1.3], PINK)
        stick(a, (23, 25.6 - b), 128 - b * 14, 7)
    elif f == 2:
        baby_body(a, 31, 31, legs=((-5, 12.6), (6, 12.6)))
        sling(a, (34, 29), (23, 36))
        drum(a, 13.4, 33.4, 10.4)
        baby_head(a, 29.6, 23, CHICK_YELL, tufts=((118, 4), (62, 4)))
        for (x0, y0), el, h, d in (((26, 27), (17, 22), (15, 14), 78), ((36, 29), (41, 23), (41, 15), 102)):
            part(a, [(x0, y0), el, h], [1.5, 1.4, 1.5], PINK)
            stick(a, h, d, 8)
    elif f == 3:
        # 온몸으로 북을 내리친다
        baby_body(a, 38, 27, legs=((3, 14), (6, 9)))
        sling(a, (40, 25), (30, 34))
        baby_head(a, 34, 19, CHICK_YELL, tufts=((70, 6), (48, 7), (26, 6)), curl=3)
        drum(a, 21.4, 33.4, 10.4, -4)
        part(a, [(36, 28), (31, 32), (26, 32)], [1.5, 1.4, 1.5], PINK)
        stick(a, (27, 31), 190, 8)
        # 한 채는 치고 튀어 오른다. 둘 다 북에 대면 소용돌이 무늬에 묻힌다
        part(a, [(30, 25), (27, 21), (23.6, 18)], [1.5, 1.4, 1.5], PINK)
        stick(a, (23.4, 17.6), 118, 8)
    else:
        # 제 벼락에 제가 맞았다
        baby_body(a, 31, 31, CHAR, ((-6, 12.6), (6, 12.6)), 0.9)
        sling(a, (34, 29), (23, 36))
        drum(a, 12.6, 34, 9.8, -8, True)
        for (x0, y0), el, h, d in (((27, 29), (22, 26), (20, 21), 120), ((35, 29), (40, 27), (43, 22), 70)):
            part(a, [(x0, y0), el, h], [1.4, 1.3, 1.4], CHAR)
        baby_head(a, 31, 20, CHICK_OUCH, CHAR, tufts=[(d, ln) for d, ln in ((152, 6), (126, 8), (100, 9), (76, 9), (50, 8), (24, 6))], curl=0)
    plug(a, 2)
    a = finish(a, FOOT)
    if f == 1:
        streak(a, [[(13, 16), (12, 13)], [(20, 13), (21, 11)]], BRASS[3])
    elif f == 2:
        streak(a, [[(24, 5), (26, 9)], [(32, 5), (30, 9)], [(28, 2), (28, 7)]], BRASS[3])
    elif f == 3:
        bolt(a, [(12, 28), (5, 24), (9, 18), (2, 8)], 2.4)
        streak(a, [[(10, 34), (5, 35)], [(10, 40), (6, 42)]], BRASS[3])
        streak(a, [[(13, 19), (12, 16)], [(16, 17), (16, 14)]], BRASS[3])
    elif f == 4:
        bolt(a, [(4, 3), (13, 6), (9, 10), (19, 15)], 2)
        streak(a, [[(43, 12), (45, 9), (43, 6), (45, 3)], [(16, 19), (14, 17), (16, 14)]], STEEL[3])
    return a


MOBS: dict[str, Callable[[int], Big]] = {
    "cloudsheep": cloudsheep, "wildgoose": wildgoose, "cloudjelly": cloudjelly, "thunderbare": thunderbare,
}
AIR = {"wildgoose": (31, 37), "cloudjelly": (31, 37)}  # 떠 있는 몹의 아래 끝이 놓이는 줄


# ================================================================ 별 세는 기린
COAT = [DIRT[3], DIRT[4], DIRT[5], PAPER[3]]
SPOT = [LACQ[0], LACQ[1], LACQ[2], LACQ[3]]  # COAT와 단계가 짝을 이룬다
COAT_FAR = [DIRT[2], DIRT[3], DIRT[4]]
SPOT_FAR = [INK, LACQ[0], LACQ[1]]
MUZZLE = [PAPER[1], PAPER[3], IV[3], WHITE]
HOOF = [HAIR[0], HAIR[1], HAIR[2], HAIR[3]]
MAP = [BLUE[0], BLUE[0], BLUE[1], BLUE[2]]
EDGE = [PAPER[1], PAPER[2], PAPER[3]]
LINK, STAR = FIRE[4], WHITE
KING_C = {"k": INK, "w": WHITE, "l": DIRT[4], "h": PAPER[3], "b": BLUE[4], "n": BLUE[1]}
# 하늘을 세느라 눈동자가 위에 붙었다
KING_EYES = {
    "sky": ["..kkkkk..", ".kkkkwwkk", "kwkkkwwwk", "kwkbkwwwk", "kwwwwwwwk", ".kwwwwwk.", "..kkkkk.."],
    "count": [".........", "..hhhhh..", ".hhhhhhh.", "hhhhhhhhk", "kkhhhhhkk", ".kkkkkkk.", "..k.k.k.."],
    # 망원경을 댄 눈은 가려지고, 이쪽 눈은 질끈 감았다
    "wink": ["kkk......", "..kkk....", "....kkkk.", "....kkkk.", "..kkk....", "kkk......"],
    "keen": ["kkk......", "kkkkkkk..", ".kwkkkkkk", "kwkkkwwkk", "kwkkkwwk.", ".kwwwwwk.", "..kkkkk.."],
    "glad": ["..kkkkk..", ".kkkkkkk.", "kkk...kkk", "kk.....kk", ".........", ".........", "........."],
    "ouch": ["kk.....kk", ".kkk.kkk.", "...kkk...", "...kkk...", ".kkk.kkk.", "kk.....kk", "........."],
    "dizzy": ["..kkkkk..", ".kwwwwwk.", "kwkkkkwwk", "kwkwwkwwk", "kwkwkkwwk", "kwkwwwwkk", ".kwkkkkk.", "..kkkkk.."],
}


def dotted(a: Big, p: Pt, q: Pt, m: np.ndarray, c: str = LINK) -> None:
    a.line([p, q], c, m)


def spark(a: Big, p: Pt, m: np.ndarray, big: bool = True) -> None:
    """무늬 한가운데에 켜진 별"""
    x, y = a.ip(*p)
    for i, j in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)) if big else ((0, 0),):
        if 0 <= x + i < a.w and 0 <= y + j < a.h and m[y + j, x + i]:
            a.cv.px(x + i, y + j, STAR if (i, j) == (0, 0) else LINK)


def patch(a: Big, m: np.ndarray, u: np.ndarray, v: np.ndarray, cells: Sequence[Pt], gap: float, src: Ramp = COAT, dst: Ramp = SPOT, reach: float = 99) -> None:
    """그물무늬. 가까운 두 중심까지의 거리 차이가 gap보다 작은 자리를 바탕빛으로 남긴다"""
    d = np.sort(np.stack([np.hypot(u - x, v - y) for x, y in cells]), 0)
    recolor(a, m & (d[1] - d[0] > gap) & (d[0] < reach), src, dst)


def hide(a: Big, m: np.ndarray, cells: Sequence[Pt], links: Sequence[int], gap: float = 2.4, far: bool = False) -> None:
    """몸통과 다리의 무늬. cells는 자세를 따라 움직인다. links는 별을 잇는 차례"""
    q = [a.at(*c) for c in cells]
    patch(a, m, a.xx, a.yy, q, gap, *((COAT_FAR, SPOT_FAR) if far else (COAT, SPOT)))
    keep = a.ang, a.piv, a.off
    a.pose()
    for i, j in zip(links, links[1:]):
        dotted(a, q[i], q[j], m)
    for i in links:
        spark(a, q[i], m)
    a.ang, a.piv, a.off = keep


class Neck:
    """긴 목. 등뼈를 따라 잰 자리(t)와 옆으로 벗어난 만큼(v)으로 무늬와 지도를 두른다. v는 갈기 쪽이 양수"""

    def __init__(self, pts: Sequence[Pt], rr: Sequence[float]) -> None:
        self.pts, self.rr = pts, rr
        s = spline([(*p, r) for p, r in zip(pts, rr, strict=True)], 30)
        self.p, self.r = s[:, :2], s[:, 2]
        d = np.gradient(self.p, axis=0)
        d /= np.maximum(np.hypot(d[:, 0], d[:, 1]), 1e-6)[:, None]
        self.n = np.stack([-d[:, 1], d[:, 0]], -1)
        self.d = d
        self.s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(self.p, axis=0).T))])

    def at(self, s: float, v: float = 0) -> Pt:
        i = int(np.clip(np.searchsorted(self.s, s), 0, len(self.s) - 1))
        x, y = self.p[i] + self.n[i] * v
        return float(x), float(y)

    def rad(self, s: float) -> float:
        return float(np.interp(s, self.s, self.r))

    def draw(self, a: Big, cuts: Sequence[float] = ()) -> None:
        """cuts는 목이 제 몸을 넘어가는 자리(길이의 비율). 토막마다 차례로 얹어 위아래가 갈리게 한다"""
        end = float(self.s[-1])
        rng = np.random.default_rng(7)
        cells, step = [], 11.0
        for j in range(int(end / step) + 3):
            for side in (-1, 1):
                cells.append((j * step - 6 + side * 2.8 + float(rng.uniform(-1.4, 1.4)), side * 5 + float(rng.uniform(-1, 1))))
        q = [self.at(c, w * self.rad(c) / 9) for c, w in cells]
        on = [j * 2 + (j % 2) for j in range(len(cells) // 2) if 3 < cells[j * 2 + (j % 2)][0] < end - 7]
        edges = [0.0, *(c * end for c in cuts), end]
        for s0, s1 in zip(edges, edges[1:]):
            # 앞 토막과 이어지는 자리에는 테를 긋지 않는다
            before = np.array(a.cv.im)
            m0 = max(s0, 8)
            k = [m0 + (s1 - m0) * i / 6 for i in range(7)]
            a.limb([self.at(t, self.rad(t) + 0.8) for t in k], [2.6, *([3] * 5), 2.6], SPOT[1:], sep=INK, full=True, fur=(0.22, (s1 - m0) / 5))
            k = [s0 + (s1 - s0) * i / 8 for i in range(9)]
            m = part(a, [self.at(t) for t in k], [self.rad(t) for t in k], COAT, bias=0.04)
            if s0:
                x, y = self.at(s0)
                px = np.array(a.cv.im)
                back = (np.hypot(a.xx - x, a.yy - y) < self.rad(s0) + 1.8) & ~m & (before[..., 3] > 0)
                px[back] = before[back]
                put_back(a, px)
            live = (self.s >= s0 - 12) & (self.s <= s1 + 1)
            p, n, r, s = self.p[live], self.n[live], self.r[live], self.s[live]
            dx, dy = a.xx[..., None] - p[:, 0], a.yy[..., None] - p[:, 1]
            i = (np.hypot(dx, dy) / r).argmin(-1)
            v = (np.take_along_axis(dx, i[..., None], -1)[..., 0] * n[i, 0] + np.take_along_axis(dy, i[..., None], -1)[..., 0] * n[i, 1]) / r[i] * 9
            patch(a, m, s[i], v, cells, 2.6)
            # 별 넷마다 한 번 끊어 별자리 여럿으로 보이게 한다
            here = [i for i in on if s0 - 4 <= cells[i][0] <= s1 + 4]
            for i, j in zip(here, here[1:]):
                if (i // 2) % 5 != 4:
                    dotted(a, q[i], q[j], m)
            for i in here:
                spark(a, q[i], m)

    def wrap(self, a: Big, s: float, w: float = 4) -> None:
        """목에 감긴 지도 한 바퀴"""
        r = self.rad(s) + 2.4
        strip(a, [self.at(s + 1.4, -r), self.at(s - 2.6, -r * 0.4), self.at(s - 2.4, r * 0.4), self.at(s + 2, r)], w, 6)


def strip(a: Big, pts: Sequence[Pt], w: float, step: float = 9, roll: bool = False) -> None:
    """남빛 별 지도 한 자락. 양옆에 종이 테를 두르고 끝에는 나무 굴대를 단다"""
    part(a, pts, [w + 1.2] * len(pts), EDGE)
    m = a.limb(pts, [w] * len(pts), MAP, bias=0.1)
    n = Neck(pts, [w] * len(pts))
    q = [n.at(s, w * 0.45 * (1 if i % 2 else -1) * (1 if i % 3 else 0.2)) for i, s in enumerate(np.arange(step * 0.6, n.s[-1] - 1, step))]
    for i, (x, y) in enumerate(zip(q, q[1:])):
        if i % 4 != 3:
            a.line([x, y], BLUE[3], m)
    a.px(q, WHITE)
    if roll:
        # 둥글게 끝난 지도 자락을 굴대가 덮는다
        dx, dy = n.d[-1] * (w * 0.8)
        at = lambda v: (n.at(n.s[-1], v)[0] + float(dx), n.at(n.s[-1], v)[1] + float(dy))
        for v in (-w - 4.4, w + 4.4):
            blob(a, *at(v), 2.2, 2.2, BRASS[1:])
        part(a, [at(-w - 2), at(w + 2)], [2.8, 2.8], WOOD[1:])


def king_hoof(a: Big, x: float, y: float, deg: float, spread: float = 9, far: bool = False, ln: float = 7) -> None:
    """갈라진 발굽. 벌리면 손가락처럼 쓴다"""
    c = HOOF[:3] if far else HOOF
    for d in (spread, -spread):
        part(a, [(x, y), polar((x, y), deg + d, ln * 0.6), polar((x, y), deg + d, ln)], [3.8, 3.8, 2.8], c, bias=0.08)


def king_arm(a: Big, sh: Pt, el: Pt, wr: Pt, deg: float, spread: float = 9, far: bool = False, bare: bool = False) -> None:
    c = COAT_FAR if far else COAT
    m = part(a, [sh, el, wr], [7.6, 6, 4.8], c, bias=0.04)
    cells = [mix(sh, el, 0.1), mix(sh, el, 0.75), mix(el, wr, 0.35)]
    cells = [(cells[0][0] + 2, cells[0][1]), (cells[1][0] - 2, cells[1][1] + 1), (cells[2][0] + 1, cells[2][1])]
    patch(a, m, a.xx, a.yy, [*cells, mix(el, wr, 1.2)], 2.4, *((COAT_FAR, SPOT_FAR) if far else (COAT, SPOT)), 7)
    # 발목에는 무늬가 없다
    recolor(a, m & (np.hypot(a.xx - wr[0], a.yy - wr[1]) < 7), SPOT_FAR if far else SPOT, c)
    if not far:
        dotted(a, cells[1], cells[2], m)
        for q in cells[1:]:
            spark(a, q, m)
    king_hoof(a, *wr, deg, spread, far)


def scope(a: Big, x: float, y: float, deg: float, k: float = 1) -> None:
    """세 도막으로 뽑는 놋쇠 망원경. x, y는 눈을 대는 끝, deg는 보는 쪽"""
    q = lambda d: polar((x, y), deg, d * k)
    nx, ny = polar((0, 0), deg + 90, 1)

    def seg(d0: float, d1: float, w0: float, w1: float, ramp: Ramp) -> None:
        p, r = q(d0), q(d1)
        slab(a, [(p[0] + nx * w0, p[1] + ny * w0), (r[0] + nx * w1, r[1] + ny * w1), (r[0] - nx * w1, r[1] - ny * w1), (p[0] - nx * w0, p[1] - ny * w0)], ramp, max(w0, w1), bias=0.05)

    seg(0, 13, 2.8, 2.8, BRASS)
    seg(11, 26, 4, 4, RED[:3] + [RED[3]])
    seg(24, 40, 5.2, 5.8, BRASS)
    for d, w in ((0, 3.6), (12, 4.6), (25, 5.8), (39, 6.8)):
        seg(d - 1.2, d + 1.2, w, w, BRASS[1:])
    e = q(40.6)
    a.ell(*e, 2, 5, [FF[1], FF[2], FF[3]], rot=-deg, sep=INK, full=True)


def crescent(a: Big, x: float, y: float, r: float = 6.8, tilt: float = 0) -> None:
    """두 뿔 사이에 걸린 초승달. 누렇고 누운 꼴이면 바나나로 보여 희게 세우고 끝을 뾰족하게 뺀다"""
    m = np.hypot(a.xx - x, a.yy - y) <= r
    cx, cy = polar((x, y), 14 + tilt, r * 0.56)
    m &= np.hypot(a.xx - cx, a.yy - cy) > r * 0.86
    a._sep(m, INK, True)
    paint(a, m, FIRE[4])
    paint(a, m & (np.hypot(a.xx - x - 1.2, a.yy - y - 0.8) < r - 0.6), WHITE)
    paint(a, m & (a.yy > y + r * 0.55), BRASS[3])


def glasses(a: Big, x: float, y: float, rot: float = 0, stem: bool = True) -> None:
    """코끝에 걸친 동그란 안경. 알이 희거나 가운데에 점이 있으면 눈이 넷으로 보여, 물빛 알을 비스듬히 갈라 유리로 읽히게 한다"""
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    # 귀 쪽으로 넘어가는 다리
    if stem:
        a.line([(x + 7 * c + 1 * s, y + 7 * s - 1 * c), (x + 15 * c + 0.6 * s, y + 15 * s - 0.6 * c)], BRASS[1])
    for d in (-4.4, 4.4):
        gx, gy = x + d * c, y + d * s
        r = np.hypot(a.xx - gx, a.yy - gy)
        paint(a, (r <= 4.8) & (a._alpha() if stem else r > 0), INK)
        paint(a, r <= 3.9, BRASS[2])
        paint(a, r <= 2.7, FF[2])
        paint(a, (r <= 2.7) & (a.xx + a.yy < gx + gy - 0.6), FF[3])


def king_head(a: Big, x: float, y: float, rot: float, eye: str, mouth: str = "", specs: bool = True, moon: float = 0, ear: float = 0, puff: float = 0) -> None:
    """(x, y)는 머리통 가운데. moon은 초승달이 흔들린 정도"""
    a.pose(rot, (0, 0), (x, y))
    # 뒤쪽 귀와 뿔
    part(a, [(-7, -7), (-12, -12 + ear), (-16, -13 + ear * 1.5)], [2.4, 3, 1], COAT_FAR)
    for bx, tx in ((-5, -9), (5, 7)):
        part(a, [(bx, -7), (tx, -18)], [2.8, 2.3], COAT)
        blob(a, *((tx, -19.4)), 3.5, 3.2, HOOF, bias=0.1)
    p = a.at(-1 + moon, -19 + abs(moon) * 0.3)
    keep = a.ang, a.piv, a.off
    a.pose()
    crescent(a, *p, tilt=moon * 6)
    a.ang, a.piv, a.off = keep
    # 가까운 귀
    m = part(a, [(7, -5), (15, -8 + ear), (22, -6 + ear * 1.6)], [2.6, 4.2, 1.2], COAT)
    a.line([(10, -5.4 + ear * 0.5), (18, -6 + ear * 1.3)], ROSE[1], m)
    # 머리통과 긴 주둥이
    if mouth in ("open", "loll"):
        part(a, [(-4, 8), (-13, 15), (-19, 17)], [6, 5, 4], MUZZLE, bias=-0.05)
        a.limb([(-6, 8), (-12, 11.6), (-20, 13)], [3, 4, 3], [RED[0]], sep=INK, full=True)
        if mouth == "loll":
            part(a, [(-13, 13), (-19, 16), (-21, 23)], [2.8, 3, 2.8], ROSE)
        else:
            a.limb([(-10, 12), (-17, 14)], [2, 2], [ROSE[1], ROSE[2]])
    m = part(a, [(5, 2), (-3, 0), (-12, 5.4), (-22, 7.6)], [9, 10.6, 8.4, 7.4], COAT, bias=0.06)
    muz = a.shape([(-14, -4), (-32, -2), (-34, 18), (-13, 18), (-10.6, 8)], False) & m
    recolor(a, muz, COAT, MUZZLE)
    # 이마와 뺨의 무늬
    hide(a, m & ~muz, [(8, -5), (9, 5), (0, -9), (1, 9)], [2, 0, 1], 3.4)
    a.px([(-28, 7), (-27, 7), (-27, 8), (-24, 8), (-23, 8), (-23, 9)], LACQ[1])
    if mouth == "":
        a.line([(-28, 11), (-24, 12.4), (-16, 12), (-12, 9.6)], LACQ[1], m)
        a.px([(-11.4, 8.4)], LACQ[1])
    elif mouth == "firm":
        a.line([(-28, 11.4), (-15, 11.4)], INK, m)
    elif mouth == "blow":
        k = 1 + puff
        for d in (-1.8, 2):
            blob(a, -29, 9.4 + d, 2.4, 2.2, ROSE[1:])
        a.px([(-31, 9.4), (-30, 9.4), (-29, 9.4)], INK)
        blob(a, -12.6, 10, 8 * k, 7.4 * k, [ROSE[1], ROSE[2], SKIN[3], P["glow"][0]], bias=0.16)
    ex, ey = a.at(-2, -3.6)
    fx, fy = a.at(-12.4, -4)
    gx, gy = a.at(-20.4, 2.6)
    a.pose()
    if eye in ("wink", "ouch", "glad"):
        # 감은 눈은 얼룩무늬에 묻히므로 밝은 눈두덩을 깐다
        for x0, y0 in ((fx, fy), (ex, ey)):
            a.ell(x0, y0, 6, 5, COAT[2:], clip=a._alpha())
    if eye != "wink":
        face(a, fx, fy, KING_EYES[eye], KING_C)
    face(a, ex, ey, KING_EYES[eye], KING_C)
    if specs:
        glasses(a, gx, gy, rot)


def king_tail(a: Big, pts: Sequence[Pt]) -> None:
    part(a, pts, [2.4, 2.2, 1.9, 1.7][: len(pts)], COAT)
    x, y = pts[-1]
    d = math.degrees(math.atan2(-(y - pts[-2][1]), x - pts[-2][0]))
    for k in (26, -26, 0):
        part(a, [(x, y), polar((x, y), d + k, 6), polar((x, y), d + k * 1.2, 12)], [2, 3, 0.7], HOOF)


def seat(a: Big, back: bool, sway: float = 0) -> None:
    """깔고 앉은 구름"""
    s = sway
    if back:
        cloud(a, [(16, 147, 10), (128, 145, 13), (30, 140, 13), (112, 138, 13), (70, 140, 16), (50, 150, 12)])
    else:
        # 밑은 칸의 바닥선에서 반듯하게 잘린다. 고른 공을 늘어놓으면 구슬 목걸이로 보여 크기를 크게 달리한다
        cloud(a, [(9, 153, 6), (136, 153, 6), (122, 151 - s, 10), (21, 151, 11), (102, 154, 9), (39, 154 - s, 8), (84, 156, 9), (55, 156 - s * 0.5, 9), (70, 158, 9), (110, 158, 8), (30, 159, 8), (128, 159, 6)])


TRUNK = [(66, 88), (80, 82), (93, 88), (102, 104), (113, 122), (114, 140), (100, 150), (72, 150), (64, 136), (61, 112)]


def trunk(a: Big, rot: float = 0, off: Pt = (0, 0)) -> None:
    """앉은 몸통"""
    a.pose(rot, (88, 144), off)
    m = a.puff(a.shape(TRUNK), COAT, 16, sep=INK, full=True, bias=0.04)
    bx, by = a.at(59, 126)
    belly = m & (np.hypot((a.xx - bx) / 14, (a.yy - by) / 25) < 1)
    recolor(a, belly, COAT, [PAPER[1], PAPER[2], PAPER[3], IV[3]])
    for t in (-10, 0, 10):  # 앉아서 접힌 뱃살
        a.line([(62, 124 + t), (67, 125.6 + t), (72, 124.4 + t)], PAPER[1], belly)
    hide(a, m & ~belly, [(72, 92), (84, 90), (92, 100), (80, 104), (102, 112), (89, 116), (78, 118), (108, 128), (96, 130), (84, 132)], [1, 3, 5, 4, 7], 3)
    a.pose()


def king_leg(a: Big, hip: Pt, knee: Pt, foot: Pt, deg: float, far: bool = False) -> None:
    """앞으로 뻗은 뒷다리. 허벅지가 크고 종아리가 가늘다"""
    c = COAT_FAR if far else COAT
    m = part(a, [knee, foot], [7, 5.6], c)
    if far:
        patch(a, m, a.xx, a.yy, [mix(knee, foot, 0.3), mix(knee, foot, -0.5), mix(knee, foot, 1.0)], 2.4, COAT_FAR, SPOT_FAR, 7)
    else:
        q = mix(knee, foot, 0.42)
        patch(a, m, a.xx, a.yy, [q, mix(knee, foot, -0.5), mix(knee, foot, 1.1)], 2.4)
        recolor(a, m & (np.hypot(a.xx - foot[0], a.yy - foot[1]) < 7), SPOT, c)
        spark(a, q, m)
    king_hoof(a, *foot, deg, 8, far, 8)
    h = part(a, [hip, mix(hip, knee, 0.55), knee], [14, 12, 8], c, bias=0.04)
    if not far:
        x, y = hip
        hide(a, h, [(x - 2, y - 8), (x + 9, y - 1), (x - 1, y + 5), mix((x - 12, y - 3), knee, 0.15), mix((x - 14, y + 7), knee, 0.3)], [0, 1, 2, 3], 3)


KING_COLS = ("idle", "breathe", "ready", "strike", "cast", "hurt", "drop")
NR = [13, 10.4, 8.8, 8.2]


def stargazer(name: str) -> Big:
    a = Big(KW, KH)
    seat(a, True)
    if name in ("idle", "breathe"):
        b = 2 if name == "breathe" else 0
        king_tail(a, [(110, 128), (122, 122), (129, 110 + b), (124 + b * 2, 99 + b)])
        strip(a, [(86, 76 + b), (100, 84 + b), (110 + b, 102), (113 + b * 2, 122 + b)], 5.4, 9, True)
        king_leg(a, (76, 134), (58, 131), (44, 139), 190, True)
        if name == "idle":
            king_arm(a, (68, 96), (54, 110), (46, 120), 215, far=True)
        trunk(a, 0, (0, b * 0.6))
        n = Neck([(80, 94 + b), (87, 72 + b), (83, 49 + b * 1.4), (68, 32 + b * 2)], NR)
        n.draw(a)
        king_head(a, 61, 28 + b * 2, 8 if name == "idle" else -8, "count" if b else "sky", moon=b * 1.2, ear=b * 1.6)
        n.wrap(a, 26)
        n.wrap(a, 16)
        if name == "breathe":
            king_arm(a, (66, 100), (48, 99), (34, 78), 108, 32, far=True)
        # 굴대가 팔에 가리면 뼈다귀로 보여 팔 위에서 끝낸다
        strip(a, [(70, 78 + b), (66, 84 + b), (64 - b, 91 + b)], 6, 6, True)
        king_leg(a, (98, 134), (78, 136), (60, 142), 186)
        if name == "idle":
            scope(a, 62, 114, 142)
            king_arm(a, (88, 99), (82, 118), (55, 111), 160, 14)
        else:
            scope(a, 66, 119, 160)
            king_arm(a, (88, 101), (84, 121), (60, 118), 164, 14)
    elif name == "ready":
        king_tail(a, [(110, 128), (123, 126), (132, 116), (134, 104)])
        strip(a, [(90, 76), (104, 80), (116, 92), (122, 108)], 5.4, 9, True)
        king_leg(a, (76, 134), (58, 131), (44, 139), 190, True)
        king_arm(a, (66, 98), (44, 80), (27, 53), 100, 14, far=True)
        trunk(a)
        # 고개를 뒤로 물려 접안구에 눈을 맞춘다. 머리가 높으면 두 팔이 고무처럼 늘어난다
        n = Neck([(80, 94), (95, 80), (101, 64), (92, 50)], NR)
        n.draw(a)
        king_head(a, 84, 46, 4, "wink", "firm", moon=-1, ear=-3)
        n.wrap(a, 25)
        n.wrap(a, 15)
        strip(a, [(74, 82), (73, 94), (74, 110)], 6, 7, True)
        king_leg(a, (98, 134), (78, 136), (60, 142), 186)
        scope(a, 70, 42, 174, 1.24)
        king_arm(a, (85, 100), (64, 87), (44, 54), 104, 16)
    elif name == "strike":
        king_tail(a, [(112, 128), (124, 120), (134, 112), (137, 98)])
        strip(a, [(88, 74), (104, 66), (120, 68), (132, 60)], 5.4, 9, True)
        king_leg(a, (76, 134), (58, 131), (44, 139), 190, True)
        king_arm(a, (68, 98), (52, 116), (42, 130), 250, far=True)
        trunk(a, -4)
        n = Neck([(80, 96), (91, 70), (78, 46), (52, 45), (35, 66)], [13, 11, 9.6, 8.8, 8.2])
        n.draw(a)
        n.wrap(a, 30)
        n.wrap(a, 20)
        king_head(a, 29, 78, -58, "keen", "firm", moon=0, ear=4)
        king_leg(a, (98, 134), (78, 136), (60, 142), 186)
        scope(a, 116, 104, 60, 0.9)
        king_arm(a, (92, 98), (106, 110), (118, 98), 60, 14)
    elif name == "cast":
        king_tail(a, [(110, 128), (122, 122), (130, 110), (126, 98)])
        strip(a, [(88, 76), (102, 86), (112, 104), (115, 124)], 5.4, 9, True)
        king_leg(a, (76, 134), (58, 131), (44, 139), 190, True)
        # 뒤쪽 팔로는 구름을 부른다
        king_arm(a, (68, 98), (50, 105), (39, 94), 118, 24, far=True)
        trunk(a)
        n = Neck([(80, 94), (92, 73), (94, 52), (86, 37)], NR)
        n.draw(a)
        king_head(a, 82, 32, -4, "glad", "blow", moon=1, ear=-4, puff=0.2)
        n.wrap(a, 26)
        n.wrap(a, 16)
        strip(a, [(73, 80), (69, 87), (68, 95)], 6, 6, True)
        king_leg(a, (98, 134), (78, 136), (60, 142), 186)
        scope(a, 66, 120, 162, 0.9)
        king_arm(a, (90, 100), (86, 120), (60, 119), 166, 14)
    elif name == "hurt":
        king_tail(a, [(112, 128), (126, 126), (134, 116), (132, 102)])
        strip(a, [(92, 76), (108, 76), (120, 86), (132, 82)], 5.4, 9, True)
        king_leg(a, (76, 134), (60, 126), (46, 124), 160, True)
        king_arm(a, (70, 98), (50, 96), (40, 78), 110, 24, far=True)
        trunk(a, 4)
        n = Neck([(86, 96), (101, 77), (107, 56), (98, 41)], NR)
        n.draw(a)
        king_head(a, 92, 37, 16, "ouch", "open", specs=False, moon=3, ear=5)
        n.wrap(a, 26)
        n.wrap(a, 16)
        strip(a, [(78, 82), (68, 90), (60, 102)], 6, 7, True)
        king_leg(a, (100, 134), (80, 132), (62, 132), 170)
        king_arm(a, (94, 100), (110, 104), (122, 96), 40, 24)
    else:
        king_tail(a, [(114, 134), (128, 134), (136, 126), (134, 114)])
        king_leg(a, (76, 138), (54, 136), (36, 140), 190, True)
        trunk(a, 0, (6, 14))
        # 목이 나비 리본으로 묶였다. 왼쪽 고리, 오른쪽 고리를 돌아 앞으로 나온다
        n = Neck(
            [(96, 116), (92, 100), (76, 85), (57, 76), (51, 58), (63, 45), (79, 53), (90, 72), (104, 89), (122, 82), (124, 63), (108, 53), (94, 66), (84, 84), (68, 96), (48, 102)],
            [11, 9.2, 7.8, *([7.2] * 10), 7.4, 7.8, 8.2],
        )
        n.draw(a, (0.36, 0.7))
        # 매듭 한가운데를 별 지도가 묶었다
        strip(a, [(97, 84), (107, 98), (108, 116)], 5, 7, True)
        strip(a, [(84, 64), (92, 74), (95, 87)], 5.4, 7)
        king_head(a, 38, 104, -6, "dizzy", "loll", specs=False, moon=2, ear=6)
        king_leg(a, (104, 140), (84, 142), (66, 145), 186)
        # 맥없이 늘어뜨린 팔
        king_arm(a, (93, 113), (85, 126), (69, 129), 200, 16)
    seat(a, False)
    plug(a, 6)
    a = finish(a, KFOOT)
    king_air(a, name)
    return a


def five(a: Big, x: float, y: float, r: float, rot: float = 0) -> None:
    """하늘에서 떨어진 별"""
    pts = [polar((x, y), 90 + rot + i * 36, r if i % 2 == 0 else r * 0.5) for i in range(10)]
    a.puff(a.shape(pts, False), [BRASS[2], FIRE[3], FIRE[4]], r * 0.6, bias=0.2)


def king_air(a: Big, name: str) -> None:
    """몸 밖의 것과 움직임"""
    if name == "idle":
        for x, y, k in ((14, 14, 2), (28, 6, 1), (8, 30, 1)):
            star4(a, x, y, FIRE[4], k)
    elif name == "breathe":
        for x, y, k in ((14, 14, 1), (28, 6, 2), (8, 30, 2)):
            star4(a, x, y, FIRE[4], k)
        streak(a, [[(20, 62), (23, 66)], [(31, 57), (31, 62)], [(43, 62), (40, 66)]])
    elif name == "ready":
        star4(a, 10, 25, WHITE, 3)
        streak(a, [[(8, 36), (11, 37)], [(9, 50), (12, 47)]])
    elif name == "strike":
        # 목이 휩쓸고 간 자리
        for r, t0, t1, w in ((74, 74, 142, 1.8), (66, 92, 136, 1)):
            over(a, lambda c, r=r, t0=t0, t1=t1, w=w: c.limb([(80 + math.cos(math.radians(t)) * r, 92 - math.sin(math.radians(t)) * r) for t in np.linspace(t0, t1, 9)], [0.5, *([w] * 7), 0.5], [STEEL[4], WHITE]))
    elif name == "cast":
        # 입에서 나온 바람이 구름을 감아 온다
        for pts in ([(49, 41), (40, 43), (32, 40), (28, 33), (32, 27), (38, 30), (36, 34)], [(47, 46), (36, 49), (24, 47)], [(49, 50), (45, 58), (38, 63), (33, 60)]):
            over(a, lambda c, pts=pts: c.limb(pts, [0.5, *([1.1] * (len(pts) - 2)), 0.6], [STEEL[4], WHITE]))
        puffs(a, [(17, 38, 6), (15, 61, 10), (33, 71, 6)])
    elif name == "hurt":
        for x, y, k in ((30, 20, 2), (124, 18, 2), (22, 98, 1)):
            star4(a, x, y, BRASS[3], k)
        over(a, lambda c: scope(c, 20, 72, 70, 0.7))
        glasses(a, 44, 16, -24, False)
    else:
        over(a, lambda c: five(c, 30, 78, 10, 12))
        for x, y, k in ((12, 82, 1), (18, 64, 2), (12, 96, 1)):
            star4(a, x, y, BRASS[3], k)
        over(a, lambda c: scope(c, 34, 151, 176, 0.68))


# ================================================================ 노리개
def charm() -> Cv:
    """별자리 지도. 병풍처럼 세 번 접은 남빛 종이에 이어진 별 일곱. 24x24"""
    a = Big(24, 24)
    inner = np.zeros((24, 24), bool)
    # 접힌 면마다 기울기와 밝기가 갈려야 책장이 아니라 접은 지도로 읽힌다
    for i, (x, w) in enumerate(((2, 6), (8, 7), (15, 6))):
        d0, d1 = (0, 2) if i % 2 == 0 else (2, 0)
        paint(a, a.poly_mask([(x, 2 + d0), (x + w, 2 + d1), (x + w, 19 + d1), (x, 19 + d0)]), EDGE[2 - i % 2])
        m = a.poly_mask([(x + (i == 0), 4 + d0), (x + w - (i == 2), 4 + d1), (x + w - (i == 2), 17 + d1), (x + (i == 0), 17 + d0)])
        paint(a, m, BLUE[2 - i % 2])
        inner |= m
    dots = [(4, 7), (7, 10), (11, 8), (12, 12), (9, 16), (16, 16), (17, 11)]
    for p, q in zip(dots, dots[1:]):
        a.line([p, q], BLUE[4], inner)
    a.line([dots[-1], dots[3]], BLUE[4], inner)
    for x, y in dots:
        a.px([(x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1)], FIRE[4])
        a.px([(x, y)], WHITE)
    return a.outline().cv


# ================================================================ 저장
def zoom(im: Image.Image, k: int, bg: str) -> Image.Image:
    cell = Image.new("RGBA", im.size, rgba(bg))
    cell.alpha_composite(im)
    return cell.resize((im.width * k, im.height * k), Image.Resampling.NEAREST)


def inspect(name: str, cv: Cv, low: tuple[int, int]) -> None:
    """반투명, 잘림, 발바닥 높이를 본다"""
    px = np.array(cv.im)
    assert set(np.unique(px[:, :, 3])) <= {0, 255}, f"{name}: 반투명 픽셀"
    edge = np.concatenate([px[0], px[-1], px[:, 0], px[:, -1]])
    cut = (edge[:, 3] > 0) & (edge != rgba(INK)).any(-1)
    assert not cut.any(), f"{name}: 가장자리 잘림 {int(cut.sum())}px"
    # 외곽선 없는 비와 바람은 발바닥으로 치지 않는다
    y = int(np.nonzero((px == rgba(INK)).all(-1))[0].max())
    assert low[0] <= y <= low[1], f"{name}: 아래 끝 y={y}, 기대 {low}"


def main() -> None:
    mobs = {n: [d(f).cv for f in range(5)] for n, d in MOBS.items()}
    lord = [stargazer(n).cv for n in KING_COLS]
    small, big, icon = sheet(list(mobs.values()), FW, FH), sheet([lord], KW, KH), charm().im
    # 검사에 걸린 칸도 눈으로 보아야 하므로 미리보기를 먼저 뽑는다
    if "--preview" in sys.argv:
        gallery(Path(sys.argv[sys.argv.index("--preview") + 1]), small, big, icon)
    for n, row in mobs.items():
        for f, cv in enumerate(row):
            inspect(f"{n} {f}", cv, AIR.get(n, (FOOT, FOOT)))
    for n, cv in zip(KING_COLS, lord):
        inspect(f"stargazer {n}", cv, (KFOOT, KFOOT))
    for im in (small, big, icon):
        assert not off_palette(im), f"팔레트 밖 색 {off_palette(im)}"
    top = int(np.nonzero(np.array(lord[0].im)[:, :, 3])[0].min())
    save(small, "mobs_cloudsea.png", {"fw": FW, "fh": FH, "rows": list(mobs)})
    save(big, "boss_stargazer.png", {
        "fw": KW, "fh": KH, "ox": KING_X, "oy": KFOOT + 1, "tall": KFOOT + 1 - top, "rows": [{c: i for i, c in enumerate(KING_COLS)}],
    })


def gallery(to: Path, small: Image.Image, big: Image.Image, icon: Image.Image) -> None:
    """확대한 그림과 1배 그림, 검은 윤곽, 노리개를 밝은 바탕과 어두운 바탕에 모은다"""
    light, dark = "#606c3c", "#30281f"
    to.mkdir(parents=True, exist_ok=True)
    black = Image.new("RGBA", small.size, (0, 0, 0, 0))
    black.paste(Image.new("RGBA", small.size, rgba(INK)), (0, 0), small.getchannel("A"))
    half = KW * 4
    page = Image.new("RGBA", (half * 4, small.height * 4 + KH * 8 + KH * 2 + 12), rgba(dark))
    page.paste(zoom(small, 4, light), (0, 0))
    page.paste(zoom(small, 4, dark), (980, 0))
    x, y = 1960, 4
    for bg in (light, dark):
        page.paste(zoom(small, 1, bg), (x, y))
        y += small.height + 4
    page.paste(zoom(black, 1, light), (x, y))
    for i, (k, bg) in enumerate(((4, light), (4, dark), (1, light))):
        page.paste(zoom(icon, k, bg), (x + 244, 4 + i * 100))
    y = small.height * 4 + 4
    page.paste(zoom(big.crop((0, 0, half, KH)), 4, light), (0, y))
    page.paste(zoom(big.crop((half, 0, big.width, KH)), 4, dark), (0, y + KH * 4))
    page.paste(zoom(big, 1, light), (0, y + KH * 8 + 4))
    page.paste(zoom(big, 1, dark), (0, y + KH * 9 + 6))
    page.convert("RGB").save(to / "all.png")
    zoom(small, 6, light).convert("RGB").save(to / "mobs.png")
    zoom(small, 6, dark).convert("RGB").save(to / "mobs_dark.png")
    for i in range(KW * 0, big.width, KW * 2):
        zoom(big.crop((i, 0, min(big.width, i + KW * 2), KH)), 5, light).convert("RGB").save(to / f"king{i // (KW * 2)}.png")
    zoom(icon, 16, light).convert("RGB").save(to / "charm.png")


if __name__ == "__main__":
    main()
