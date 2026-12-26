"""벼랑 둥지의 몹 넷(산양, 매, 둥지 알, 제비)과 왕 수리 어미, 노리개.

실행: python3 tools/art/den_cliffnest.py [--preview 폴더]
결과: public/assets/mobs_cliffnest.png/json(48x48, 다섯 칸씩 네 줄), boss_eagle.png/json(144x128, 여덟 칸)
모두 왼쪽을 본다. 발바닥 외곽선은 몹 y=45, 왕 y=125. 매와 제비는 떠 있다.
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
FOX, LACQ, BLUE, HAIR, SKIN = P["fox"], P["lacquer"], P["blue"], P["hair"], P["skin"]
WATER, FIRE, LEAF, GLOW = P["water"], P["fire"], P["leaf"], P["glow"][0]

FW = FH = 48
FOOT = 45  # 발바닥 외곽선이 놓이는 줄
MOB_COLS = 5


# ================================================================ 함께 쓰는 붓
def mix(p: Pt, q: Pt, k: float) -> Pt:
    return (p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k)


def over(a: Big, draw: Callable[[Big], None]) -> None:
    """다 그린 그림 위에 따로 외곽선을 두른 조각을 얹는다"""
    c = Big(a.w, a.h)
    draw(c)
    a.cv.paste(c.outline().cv, 0, 0)


def streak(a: Big, lines: Sequence[Sequence[Pt]], c: str = WHITE) -> None:
    """외곽선 없는 움직임 선"""
    for ln in lines:
        a.line(ln, c)


def plume(a: Big, x: float, y: float, deg: float, ln: float, ramp: Ramp, w: float = 1.6) -> None:
    """흩날리는 깃 하나"""
    over(a, lambda c: c.limb([(x, y), polar((x, y), deg + 10, ln * 0.55), polar((x, y), deg, ln)], [0.8, w, 0.6], ramp))


SHELL = [WATER[3], WATER[4], P["foxfire"][3], WHITE]


def speckle(a: Big, m: np.ndarray, spots: Sequence[tuple[float, float, int]]) -> None:
    """알 껍데기의 갈색 점. 셋째 값은 점의 크기"""
    kinds = {
        1: [(0, 0)],
        2: [(0, 0), (1, 0), (0, 1)],
        3: [(0, 0), (1, 0), (2, 0), (0, 1), (1, 1), (2, 1), (1, 2)],
        4: [(1, 0), (2, 0), (0, 1), (1, 1), (2, 1), (3, 1), (0, 2), (1, 2), (2, 2), (3, 2), (1, 3), (2, 3)],
    }
    dot = np.zeros_like(m)
    for x, y, k in spots:
        bx, by = a.ip(x, y)
        for i, j in kinds[k]:
            if 0 <= by + j < a.h and 0 <= bx + i < a.w:
                dot[by + j, bx + i] = True
    paint(a, dot & m, DIRT[2])


# ================================================================ 산양
WOOL = [ROCK[4], IV[2], IV[3], WHITE]
WOOL_FAR = [ROCK[3], ROCK[4], IV[2]]
HORN = [DIRT[1], DIRT[2], DIRT[3], DIRT[5]]
VEST = [RED[0], RED[1], RED[2], RED[3]]
CORD = [PAPER[0], PAPER[1], PAPER[3]]
GOAT = [
    "....WWWWWWWw....",
    "..WWWWWWWWWwwg..",
    ".WWWWWWWWWWWwwg.",
    ".kkkkkkWkkkkkkg.",
    ".WyyyyWWWyyyywg.",
    ".WkkkyWWWkkkywg.",
    ".WyyyyWWWyyyywg.",
    ".WWWWWWWWWWWwwg.",
    "..mmmmmmmWWwwg..",
    ".mmmmmmmmmwwg...",
    ".mkmmmkmmmwwg...",
    ".mmmmmmmmmwg....",
    ".nmkkkkkmnwg....",
    "..nmmmmmnng.....",
    "...nnnnnng......",
]
GOAT_MAD = [
    "....WWWWWWWw....",
    "..WWWWWWWWWwwg..",
    ".WWWWWWWWWWWwwg.",
    ".kkWWWWWWWWkkwg.",
    ".WkkkWWWWkkkwwg.",
    ".WykkkWWkkkywwg.",
    ".WyyykWWkyyywwg.",
    ".WWWWWWWWWWWwwg.",
    "..mmmmmmmWWwwg..",
    ".mmmmmmmmmwwg...",
    ".mkkmmkkmmwwg...",
    ".mmmmmmmmmwg....",
    ".kkkkkkkkkwg....",
    "..tktktktkg.....",
    "...nnnnnng......",
]
GOAT_FAINT = [
    "....WWWWWWWw....",
    "..WWWWWWWWWwwg..",
    ".WWWWWWWWWWWwwg.",
    ".kkkkkWWkkkkkwg.",
    "kyyyyykkyyyyykg.",
    "kyyyyykkyyyyykg.",
    "kyykyykkyykyykg.",
    "kyyyyykkyyyyykg.",
    ".kkkkkmmkkkkkg..",
    ".mmmmmmmmmwwg...",
    ".mkmmmkmmmwwg...",
    ".mmmmmmmmmwg....",
    ".nmmkkkmmnwg....",
    "..nmkrkrnng.....",
    "...nnrrnng......",
]
GOAT_C = {"W": IV[3], "w": IV[2], "g": ROCK[4], "k": INK, "y": BRASS[3], "m": SKIN[3], "n": SKIN[2], "t": WHITE, "r": ROSE[1]}


def horn(a: Big, pts: Sequence[Pt], far: bool = False, w: float = 3.4) -> None:
    """마디가 진 말린 뿔"""
    n = len(pts) - 1
    rr = [w - (w - 0.9) * (i / n) ** 1.4 for i in range(n + 1)]
    m = a.limb(pts, rr, HORN[:3] if far else HORN, sep=INK, full=True)
    _, t = along(a, pts, rr)
    a.tone(m & ((t * 7.5) % 1.0 < 0.24), HORN, -1)


def curl(cx: float, cy: float, s: float, k: float = 1.0) -> list[Pt]:
    """뿔이 말리는 길. s는 도는 쪽(1 오른쪽, -1 왼쪽)"""
    return [(cx + s * x * k, cy + y * k) for x, y in ((0, 0), (4.6, -4.4), (10.4, -2.6), (12, 4), (8.4, 8.4), (4.6, 6), (6.6, 3.2))]


def hoof(a: Big, hip: Pt, foot: Pt, far: bool = False, up: float = 0) -> None:
    """털 다리와 갈라진 발굽. up은 발굽이 들린 각도"""
    c = WOOL_FAR if far else WOOL
    x, y = foot
    ank = (x + 0.6, y - 3)
    a.limb([hip, mix(hip, ank, 0.6), ank], [3.4, 2.6, 2], c, sep=INK, full=True)
    toe = polar((x, y - 1), 180 + up, 2.2)
    a.limb([(x + 1, y - 1), toe], [1.8, 1.5], [HAIR[0], HAIR[1], HAIR[2]], sep=INK, full=True)


def coil(a: Big, x: float, y: float, rot: float = 0) -> None:
    """등에 진 밧줄 꾸러미. 가운데를 질끈 묶고 쇠갈고리를 달았다"""
    a.pose(rot, (0, 0), (x, y))
    for dx, r in ((3, 7.6), (0, 8.4)):
        m = a.ell(dx, 0, 5.2, r, CORD, sep=INK, full=True)
        for k in (0.74, 0.48):
            e = (((a.xx - a.at(dx, 0)[0]) / (5.2 * k)) ** 2 + ((a.yy - a.at(dx, 0)[1]) / (r * k)) ** 2) <= 1
            edge = e & ~(np.roll(e, 1, 0) & np.roll(e, -1, 0) & np.roll(e, 1, 1) & np.roll(e, -1, 1))
            paint(a, edge & m, DIRT[2] if k > 0.6 else DIRT[1])
        paint(a, e & ~edge & m, DIRT[0])
        # 꼰 밧줄의 비스듬한 골
        paint(a, m & ~e & ~edge & ((a.xx + a.yy) % 4 == 0) & (a.xx > a.at(dx, 0)[0] - 1), DIRT[3])
    a.limb([(-4.4, 0.4), (2, 1), (7, 0.4)], [1, 1.1, 1], [BLUE[2], BLUE[3]], sep=INK, full=True)
    a.pose()


def jerkin(a: Big, pts: Sequence[Pt], rr: Sequence[float]) -> None:
    """붉은 조끼. 아래로 털 배가 비어져 나온다"""
    m = a.limb(pts, rr, WOOL, sep=INK, full=True)
    _, t = along(a, pts, rr)
    v = m & (t < 0.7)
    a.limb(pts, rr, VEST, clip=v)
    paint(a, m & (t >= 0.7) & (t < 0.78), BRASS[2])


def arm(a: Big, pts: Sequence[Pt], far: bool = False) -> None:
    a.limb(pts, [2.6, 2.4, 1.9], WOOL_FAR if far else WOOL, sep=INK, full=True)
    x, y = pts[-1]
    a.ell(x, y, 1.9, 1.8, [HAIR[0], HAIR[1], HAIR[2]], sep=INK, full=True)


def goat_head(a: Big, x: float, y: float, rows: Sequence[str], beard: Pt = (-1, 8), k: float = 1.0) -> None:
    """(x, y)는 얼굴 가운데"""
    horn(a, curl(x - 3, y - 6, -1, k * 0.84), True, 2.8)
    horn(a, curl(x + 2.6, y - 6, 1, k), False, 3.3)
    # 말린 뿔 속으로 보이는 귀
    a.limb([(x + 5, y), (x + 8, y + 0.6), (x + 10.4, y + 2)], [1.6, 1.9, 0.8], [IV[1], IV[2], IV[3]], sep=INK, full=True)
    bx, by = beard
    a.limb([(x - 3, y + 5), (x - 3 + bx * 0.3, y + 6 + by * 0.5), (x - 3 + bx, y + 7 + by)], [3.4, 2.8, 0.5], WOOL, sep=INK, full=True)
    a.line([(x - 2, y + 7), (x - 3 + bx * 0.6, y + 6 + by * 0.8)], ROCK[4])
    face(a, x, y, rows, GOAT_C, rim=15)
    # 뿔 사이의 곱슬 앞머리
    for dx, dy in ((3, -6.6), (-3.4, -6.4), (-0.4, -7.4)):
        a.ell(x + dx, y + dy, 2.6, 2, WOOL[1:], sep=IV[1])


def stalk(a: Big, x: float, y: float, d: float = 0) -> None:
    """입에 문 풀대"""
    a.line([(x, y), (x - 4, y + 1), (x - 7, y - 1 + d)], INK)
    a.line([(x, y - 1), (x - 4, y), (x - 7, y - 2 + d)], LEAF[4])
    a.stamp(x - 9, y - 4 + d, [(0, 0), (1, 0), (0, 1), (1, 1), (2, 1)], LEAF[4])


def goat(f: int) -> Big:
    a = Big(FW, FH)
    if f in (0, 1):
        b = f
        coil(a, 35, 30 + b, 6)
        # 벼랑 턱에 선 버릇으로 두 발을 바짝 모은다
        hoof(a, (27, 37), (28, 45), True)
        hoof(a, (21, 37), (21, 45))
        jerkin(a, [(23, 27 + b), (23.6, 31 + b * 0.6), (24, 34.6)], [6.6, 7.8, 7.2])
        a.line([(29, 25 + b), (17, 34 + b)], INK)
        a.line([(29, 24 + b), (17, 33 + b)], PAPER[3])
        a.line([(29, 23 + b), (17, 32 + b)], PAPER[2])
        arm(a, [(29, 28 + b), (32, 33 + b), (27, 34 + b)])
        goat_head(a, 20, 18 + b, GOAT, k=0.94)
        stalk(a, 12, 23 + b, -b)
    elif f == 2:
        # 뒤로 물러나 뿔을 숙인다
        coil(a, 37.6, 24, 16)
        hoof(a, (37, 37), (42, 45), True)
        hoof(a, (30, 38), (24, 44), False, -24)
        jerkin(a, [(28, 30), (32, 32), (35, 35)], [6.6, 8, 6.8])
        a.line([(36, 25), (27, 37)], PAPER[1])
        a.line([(37, 25), (28, 37)], PAPER[3])
        arm(a, [(35, 30), (40, 35), (36, 38)])
        goat_head(a, 23, 26, GOAT_MAD, (3, 6), 0.94)
    elif f == 3:
        coil(a, 35, 21, 60)
        hoof(a, (37, 31), (45, 39), True, 60)
        hoof(a, (33, 33), (38, 45), False, 30)
        jerkin(a, [(22, 26), (28, 28), (35, 31)], [6.4, 7.4, 5.6])
        arm(a, [(26, 30), (28, 37), (22, 39)])
        goat_head(a, 14, 25, GOAT_MAD, (8, 4))
    else:
        # 놀라면 뻣뻣하게 굳어 그대로 넘어간다
        coil(a, 37.4, 38, 84)
        hoof(a, (21, 36), (7, 41), True, -60)
        hoof(a, (22, 32), (6, 32), False, -80)
        jerkin(a, [(31, 32), (27, 34), (22, 35)], [6.6, 7.4, 6.6])
        arm(a, [(28, 29), (22, 25), (16, 24)])
        goat_head(a, 30, 18, GOAT_FAINT, (-7, 3), 0.86)
    plug(a, 3)
    a = finish(a, FOOT)
    if f == 2:
        for x, y in ((11, 34), (7, 30)):
            over(a, lambda c, x=x, y=y: c.ell(x, y, 2.2, 1.8, [IV[2], WHITE]))
        a.cv.dots([(18, 43), (15, 41), (13, 44)], DIRT[4])
    if f == 3:
        streak(a, [[(1, 12), (4, 15)], [(1, 22), (2, 22)], [(1, 33), (4, 31)]], BRASS[3])
    if f == 4:
        streak(a, [[(18, 5), (20, 8)], [(26, 1), (26, 3)], [(14, 12), (17, 13)]], WHITE)
    return a


# ================================================================ 매
SLATE = [STEEL[0], STEEL[1], STEEL[2], STEEL[3]]
SLATE_FAR = [NIGHT[2], STEEL[0], STEEL[1]]
CREAM = [IV[1], PAPER[3], IV[3]]
SHANK = [BRASS[1], BRASS[2], BRASS[3]]
HAWK = [
    "....SSSSss.....",
    "..sSLLSSSSss...",
    ".sSLSSSSSSSss..",
    ".kkkkSSSkkkksd.",
    ".kwwwkSkwwwwkd.",
    "ykwwkkykwwkkkd.",
    "ykwwkkykwwkkkd.",
    "yykkkyyykkkksd.",
    "BByyyyCkCCksd..",
    "BBBBbCCkCCkk...",
    ".kBbCCCkCCCk...",
    "..kbCCCCCCC....",
]
HAWK_AIM = [
    "....SSSSss.....",
    "..sSLLSSSSss...",
    ".sSLSSSSSSSss..",
    ".kkSSSSSSSkksd.",
    ".kkkkSSkkkkksd.",
    ".kywkkkkywkksd.",
    "yykwwkykwwkssd.",
    "yyykkyyykkkksd.",
    "BByyyyCkCCksd..",
    "BBBBbCCkCCkk...",
    ".kBbCCCkCCCk...",
    "..kbCCCCCCC....",
]
HAWK_HURT = [
    "...S.SSs.s.....",
    "..sSLLSSSSss...",
    ".sSLSSSSSSSss..",
    ".wwSSSSSSwwssd.",
    ".SwwkSSwwkSssd.",
    ".kkwwSkwwkkssd.",
    ".SwwkykSwwkSsd.",
    "ywwkyyyykwwssd.",
    "BByyyyCkCCksd..",
    "BBrrrkCkCCkk...",
    ".kBrrkCkCCCk...",
    "..BBbCCCCCC....",
]
HAWK_C = {
    "S": STEEL[1], "s": STEEL[0], "L": STEEL[2], "d": NIGHT[1], "k": INK, "w": WHITE, "y": BRASS[2], "B": STEEL[2], "b": STEEL[0],
    "C": IV[3], "r": RED[1],
}


def quills(a: Big, root: Pt, elbow: Pt, tips: Sequence[Pt], far: bool = False, r: float = 1.9) -> None:
    """편 날개. 앞깃부터 차례로 겹치고 덮깃이 뿌리를 가린다"""
    c = SLATE_FAR if far else SLATE
    n = len(tips)
    row = [(mix(elbow, root, max(0, i - 1) / n), t) for i, t in enumerate(tips)]
    for p, t in reversed(row):
        m = a.limb([p, mix(p, t, 0.6), t], [r, r, 0.8], c, sep=INK, full=True)
        # 매의 깃에 도는 가로 띠
        for k in (0.62, 0.82):
            x, y = a.at(*mix(p, t, k))
            paint(a, m & (np.hypot(a.xx - x, a.yy - y) < 1), c[0])
    for p, t in reversed(row):
        a.limb([p, mix(p, t, 0.42)], [r, r * 0.9], c[:3] if far else [STEEL[1], STEEL[2], STEEL[3], STEEL[4]], sep=c[0])
    a.limb([root, elbow], [r * 1.5, r * 1.2], c, sep=c[0])


def barred(a: Big, chest: Pt, hip: Pt, r0: float, r1: float) -> None:
    """줄무늬가 든 배와 잿빛 등"""
    m = a.limb([chest, hip], [r0, r1], CREAM, sep=INK, full=True)
    _, t = along(a, [chest, hip], [r0, r1])
    ux, uy = hip[0] - chest[0], hip[1] - chest[1]
    ln = math.hypot(ux, uy) or 1
    v = (a.xx - chest[0]) * ux / ln + (a.yy - chest[1]) * uy / ln
    s = (a.xx - chest[0]) * uy / ln - (a.yy - chest[1]) * ux / ln
    bar = (np.floor(v) % 3 == 0) & (v > -1) & ((np.floor(s) + np.floor(v / 3)) % 4 != 0)
    paint(a, m & bar, ROCK[3])


def talon(a: Big, hip: Pt, foot: Pt, toes: Sequence[Pt], far: bool = False) -> None:
    """깃 바지와 노란 발. toes는 발에서 발톱 끝까지"""
    c = SHANK[:2] if far else SHANK
    a.limb([hip, foot], [1.2, 1.1], c, sep=INK, full=True)
    for dx, dy in toes:
        a.limb([foot, (foot[0] + dx, foot[1] + dy)], [1.1, 0.7], c, sep=INK, full=True)
        a.px([(foot[0] + dx, foot[1] + dy)], INK)
    k = mix(hip, foot, 0.45)
    a.limb([hip, k], [3, 2], CREAM, sep=INK, full=True)


def tag(a: Big, x: float, y: float, rot: float = 0) -> None:
    """꼬리에서 떼어 든 시치미. (x, y)는 끈을 쥔 곳. 이름 자리는 획만 보인다"""
    a.pose(rot, (0, 0), (x, y))
    a.line([(0, 0), (0, 3)], RED[2])
    m = a.puff(a.shape([(-3, 2.4), (3, 2.4), (3.4, 5), (3.4, 10.4), (-3.4, 10.4), (-3.4, 5)], False), [PAPER[2], PAPER[3], IV[3]], 3, sep=INK, full=True, bias=0.3)
    a.px([(0, 4)], INK)
    # 글자로 읽히지 않게 흘려 쓴 획만 남긴다
    for p in ([(1, 5), (1, 6)], [(-1, 6), (0, 7)], [(1, 8), (1, 9)], [(-1, 8), (-1, 9)]):
        a.line(p, RED[1], m)
    a.pose()


def strap(a: Big, x: float, y: float, sway: float = 0) -> None:
    """발목의 끊어진 가죽끈"""
    a.limb([(x, y), (x + 3, y + 1.4 - sway), (x + 6, y - 0.4 + sway)], [0.6, 0.6, 0.6], [RED[3]], sep=INK, full=True)
    a.limb([(x - 1.2, y), (x + 1.2, y)], [0.9, 0.9], [RED[2]], sep=INK, full=True)


def hawk_tail(a: Big, root: Pt, tips: Sequence[Pt]) -> None:
    for t in tips:
        m = a.limb([root, t], [1.8, 1.8], SLATE, sep=INK, full=True)
        for k in (0.5, 0.78):
            x, y = mix(root, t, k)
            paint(a, m & (np.hypot(a.xx - x, a.yy - y) < 1.3), STEEL[0])
        a.px([t], IV[3])


HAWK_FOOT = {0: 36, 1: 37, 2: 36, 3: 36, 4: 37}


def hawk(f: int) -> Big:
    a = Big(FW, FH)
    if f in (0, 1):
        b = f
        if b:
            quills(a, (17, 18), (10, 15), [(1, 11), (2, 16), (5, 20), (10, 23)], True)
        else:
            quills(a, (17, 16), (11, 11), [(2, 3), (1, 8), (3, 13), (8, 18)], True)
        hawk_tail(a, (30, 26 + b), [(38, 33 + b), (34, 34 + b)])
        talon(a, (26, 27 + b), (23, 33 + b), [(-2.8, 1.4), (2.2, 1.6)], True)
        strap(a, 23.6, 31 + b, b)
        barred(a, (24, 18 + b), (27, 25 + b), 7.2, 5.6)
        if b:
            quills(a, (30, 17), (38, 14), [(46, 10), (46, 15), (44, 20), (39, 23), (34, 25)])
        else:
            quills(a, (30, 15), (37, 10), [(45, 2), (46, 7), (45, 12), (42, 17), (37, 21)])
        face(a, 21, 12 + b, HAWK, HAWK_C, rim=12)
        talon(a, (21, 26 + b), (13, 25 + b), [(-2.4, -1.2), (-2.6, 1), (0, 2)])
        tag(a, 11, 25 + b)
    elif f == 2:
        # 높이 떠서 두 날개로 버티고 내려다본다
        quills(a, (19, 14), (9, 4), [(1, 13), (4, 18), (8, 20), (12, 20)], True)
        hawk_tail(a, (28, 23), [(36, 27), (33, 29)])
        talon(a, (26, 24), (27, 29), [(-2.6, 1.4), (2.4, 1.4)], True)
        strap(a, 27, 27, 2)
        barred(a, (24, 17), (26, 22), 7.2, 5.6)
        quills(a, (30, 14), (39, 4), [(46, 13), (45, 18), (42, 22), (38, 23), (34, 22)])
        face(a, 19, 15, HAWK_AIM, HAWK_C, rim=12)
        tag(a, 15, 28, 70)
        talon(a, (22, 24), (17, 28), [(-2.8, 0.6), (-0.6, 2.4), (2.2, 1.6)])
    elif f == 3:
        # 날개를 접고 화살처럼 내리꽂힌다
        hawk_tail(a, (35, 12), [(45, 4), (42, 2)])
        quills(a, (24, 14), (29, 7), [(39, 1), (36, 1), (32, 2)], True)
        barred(a, (22, 20), (32, 13), 6.8, 4.4)
        quills(a, (27, 21), (34, 19), [(46, 11), (46, 15), (43, 19), (38, 23)])
        # 뒷발에 쥔 시치미가 바람에 뒤로 눕는다
        tag(a, 24, 31, -82)
        talon(a, (28, 23), (21, 32), [(-4, -0.4), (-2.4, 3)], True)
        talon(a, (21, 25), (9, 31), [(-4.6, -2), (-5, 1.6), (-1.4, 3.6)])
        face(a, 15, 19, HAWK_AIM, HAWK_C, rim=12)
    else:
        quills(a, (18, 22), (11, 24), [(2, 21), (2, 26), (5, 30), (10, 32)], True)
        hawk_tail(a, (31, 27), [(41, 28), (39, 32)])
        talon(a, (29, 29), (34, 35), [(-1, 2), (3, 0)], True)
        strap(a, 33, 33, 2)
        barred(a, (25, 20), (28, 26), 7.2, 5.6)
        quills(a, (31, 18), (38, 17), [(46, 11), (46, 17), (45, 22), (41, 26)])
        talon(a, (22, 28), (15, 34), [(-3, -0.6), (-2, 2), (1, 2)])
        face(a, 23, 14, HAWK_HURT, HAWK_C, rim=12)
    plug(a, 3)
    a = finish(a, HAWK_FOOT[f])
    if f == 3:
        streak(a, [[(20, 6), (25, 1)], [(39, 29), (45, 23)]])
    if f == 4:
        over(a, lambda c: tag(c, 10, 5, 30))
        plume(a, 40, 9, 60, 6, SLATE)
        plume(a, 32, 5, 20, 5, SLATE)
    return a


# ================================================================ 둥지 알
TWIG = [[DIRT[0], DIRT[2], DIRT[3]], [LACQ[1], LACQ[2], LACQ[4]], [ROCK[1], ROCK[3], ROCK[4]], [DIRT[1], DIRT[3], DIRT[4]]]
BILL = [BRASS[1], BRASS[2], BRASS[3], FIRE[4]]
DOWN = [BRASS[2], BRASS[3], FIRE[4]]
FREE = [(-7, -5, 3), (-2, -9.4, 2), (4, -8, 3), (6.6, -1, 2), (3.4, 5.6, 3), (-6, 5, 2), (-3.4, 9, 1), (7, 4, 1), (0.4, -5, 1), (-8, 1, 1)]


def nest_back(a: Big, x: float, y: float) -> None:
    """알 뒤로 보이는 둥지의 안쪽 테"""
    a.ell(x, y, 16, 4, [ROCK[0], DIRT[0], DIRT[1]], sep=INK, full=True)
    for x0, y0, x1, y1, k in ((-15, 1, -21, -4, 0), (-9, -2, -14, -7, 1), (10, -2, 16, -7, 2), (15, 0, 21, -3, 3)):
        a.limb([(x + x0, y + y0), (x + x1, y + y1)], [1.4, 0.8], TWIG[k], sep=INK, full=True)


def nest_front(a: Big, x: float, y: float, squash: float = 0) -> None:
    """굵은 나뭇가지를 얼기설기 엮은 사발. (x, y)는 테의 가운데"""
    w, h = 16 + squash, 10 - squash
    a.puff(a.shape([(x - w, y),(x - w * 0.5, y + 2), (x + w * 0.5, y + 2), (x + w, y), (x + w * 0.84, y + h * 0.66), (x + w * 0.6, y + h), (x - w * 0.6, y + h), (x - w * 0.84, y + h * 0.66)], False),
               [ROCK[0], DIRT[0], DIRT[1]], 5, sep=INK, full=True)
    sticks = [
        (-0.7, 0.98, 0.4, 0.9, 2), (-0.2, 0.96, 0.74, 0.78, 0), (-0.9, 0.62, 0.1, 0.84, 1), (0.0, 0.8, 1.0, 0.44, 3), (-1.0, 0.36, 0.2, 0.6, 0),
        (-0.3, 0.56, 0.96, 0.2, 1), (-1.16, 0.0, -0.2, 0.34, 3), (-0.4, 0.3, 0.6, 0.34, 2), (0.2, 0.32, 1.2, -0.12, 0),
    ]
    for x0, y0, x1, y1, k in sticks:
        a.limb([(x + x0 * w, y + y0 * h), (x + x1 * w, y + y1 * h)], [1.5, 1.1], TWIG[k], sep=ROCK[0], full=True)
    # 잔가지에 남은 잎
    a.limb([(x + w * 1.06, y), (x + w * 1.24, y - 3)], [1.6, 0.6], LEAF[2:], sep=INK, full=True)
    a.limb([(x - w * 0.96, y + h * 0.4), (x - w * 1.2, y + h * 0.62)], [1.6, 0.6], LEAF[1:4], sep=INK, full=True)

def egg(a: Big, x: float, y: float, rot: float = 0, rx: float = 10.4, ry: float = 12.6, spots: Sequence[tuple[float, float, int]] = FREE) -> np.ndarray:
    """위가 갸름한 점박이 알"""
    a.pose(rot, (0, 0), (x, y))
    m = a.puff(a.shape([(0, -ry), (rx * 0.62, -ry * 0.76), (rx * 0.96, -ry * 0.12), (rx * 0.92, ry * 0.46), (rx * 0.5, ry * 0.9), (0, ry), (-rx * 0.5, ry * 0.9), (-rx * 0.92, ry * 0.46), (-rx * 0.96, -ry * 0.12), (-rx * 0.62, -ry * 0.76)]),
               SHELL, 8, sep=INK, full=True, bias=0.06)
    speckle(a, m, spots)
    a.pose()
    return m


HOLE = {
    # 깨진 구멍 속에서 내다보는 눈
    "peek": [".kk..kk..kk.", "kkkkkkkkkkkk", "kkwwwkkwwwwk", "kkkwwkkkkwwk", "kkkwwkkkkwwk", "kkwwwkkwwwwk", ".kkkkkkkkkk.", "..kkk..kkk.."],
    "aim": [".kk..kk..kk.", "kkkkkkkkkkkk", "kkkkkkkkkkkk", "kkwkkkkkkwwk", "kkkwkkkkwwwk", "kkwwwkkwwwwk", ".kkkkkkkkkk.", "..kkk..kkk.."],
    "ouch": [".kkkk..kkkk.", "kkkkkkkkkkkk", "kwkkkkkkkkwk", "kkwwkkkkwwkk", "kkkkwkkwkkkk", "kkwwkkkkwwkk", "kwkkkkkkkkwk", ".kkkk..kkkk."],
}
HOLE_C = {"k": INK, "w": WHITE}


def nib(a: Big, x: float, y: float, k: float = 1.0, gape: float = 0) -> None:
    """껍데기를 뚫고 나온 짧고 굵은 부리"""
    if gape:
        a.limb([(x + 1, y + 2 * k), (x - 5 * k, y + 2 * k + gape)], [1.8 * k, 0.6], BILL[:3], sep=INK, full=True)
        a.limb([(x, y + 1), (x - 3 * k, y + 1 + gape * 0.4)], [1.2, 0.8], [RED[1]])
    a.limb([(x + 1, y), (x - 3 * k, y), (x - 7 * k, y + 2.4 * k)], [2.6 * k, 2.2 * k, 0.6], BILL, sep=INK, full=True)


def chick_foot(a: Big, hip: Pt, foot: Pt, up: float = 1) -> None:
    a.limb([hip, foot], [1.3, 1.2], BILL[:3], sep=INK, full=True)
    for dx, dy in ((-4, 0), (3, 0), (-1.6, 2.2 * -up)) if up > 0 else ((-3, -3), (0, -4), (3, -3)):
        a.limb([foot, (foot[0] + dx, foot[1] + dy)], [1.1, 0.8], BILL[:3], sep=INK, full=True)


def nestegg(f: int) -> Big:
    a = Big(FW, FH)
    if f in (0, 1):
        b = f
        nest_back(a, 24, 35)
        egg(a, 24, 29 + b * 0.6, -3 + b * 5)
        a.grid(16, 21 + b, HOLE["peek"], HOLE_C)
        nib(a, 18, 30 + b)
        nest_front(a, 24, 35)
    elif f == 2:
        # 껍데기가 들썩이고 금이 간다
        nest_back(a, 24, 35)
        egg(a, 26, 27, 13)
        a.grid(18, 19, HOLE["aim"], HOLE_C)
        nib(a, 20, 28)
        a.line([(30, 23), (32, 21), (32, 25), (35, 24), (35, 28)], INK)
        a.line([(27, 15), (29, 17), (28, 19)], INK)
        nest_front(a, 24, 35, 1)
    elif f == 3:
        # 둥지를 치마처럼 걸친 채 두 발로 튀어나와 쫀다
        chick_foot(a, (33, 32), (40, 43))
        chick_foot(a, (26, 34), (24, 43))
        a.pose(-20, (24, 30))
        nest_back(a, 27, 27)
        a.pose()
        egg(a, 23, 19, -26)
        a.grid(11, 13, HOLE["aim"], HOLE_C)
        nib(a, 13, 22, 1.35, 4)
        a.pose(-20, (24, 30))
        nest_front(a, 27, 27, 1)
        a.pose()
    else:
        # 거꾸로 박혀 두 발만 버둥거린다
        nest_back(a, 24, 35)
        egg(a, 24, 27, 176)
        chick_foot(a, (20, 15), (14, 8), -1)
        chick_foot(a, (28, 15), (32, 7), -1)
        a.grid(16, 25, HOLE["ouch"], HOLE_C)
        # 뒤집힌 부리. 아래턱이 위로 온다
        a.limb([(18, 20), (13, 17)], [1.8, 0.7], BILL[:3], sep=INK, full=True)
        a.limb([(18, 22), (14, 20.6)], [1.4, 1], [RED[1]])
        a.limb([(19, 23), (14.6, 23), (10, 21)], [2.4, 2, 0.6], BILL, sep=INK, full=True)
        nest_front(a, 24, 35, 1)
    plug(a, 3)
    a = finish(a, FOOT)
    if f == 2:
        streak(a, [[(12, 16), (10, 13)], [(39, 17), (42, 14)], [(11, 21), (8, 20)], [(40, 22), (43, 21)]])
    if f == 3:
        streak(a, [[(2, 18), (4, 20)], [(1, 34), (3, 32)]], BRASS[3])
        over(a, lambda c: c.limb([(44, 24), (46, 21)], [1, 0.8], TWIG[3]))
    if f == 4:
        over(a, lambda c: c.limb([(6, 26), (3, 23)], [1, 0.8], TWIG[3]))
        over(a, lambda c: c.limb([(41, 24), (44, 20)], [1, 0.8], TWIG[1]))
        streak(a, [[(7, 6), (9, 8)], [(39, 5), (37, 7)]])
    return a


# ================================================================ 제비
SWIFT = [BLUE[0], BLUE[1], BLUE[2], BLUE[4]]
SWIFT_FAR = [BLUE[0], BLUE[1], BLUE[2]]
SHIRT = [STEEL[3], STEEL[4], WHITE]
GAUZE = [PAPER[1], PAPER[3], IV[3]]
MARTIN = [
    ".....BBBBb....",
    "...BHHBBBBbb..",
    "..BHBBBBBBBbd.",
    ".BBBBBBBBBBbd.",
    ".BkkkBBkkkBbd.",
    ".kwwkkkwwwkbd.",
    ".kwkkBkwkkkbd.",
    ".rkkkrkkkkbbd.",
    ".rrrrrrrrRbd..",
    "..rrrrrrRRd...",
    "...rrrRRR.....",
]
MARTIN_AIM = [
    ".....BBBBb....",
    "...BHHBBBBbb..",
    "..BHBBBBBBBbd.",
    ".kkBBBBBBkkbd.",
    ".BkkkBBkkkBbd.",
    ".kwwkkkwwkbbd.",
    ".kkwkBkkwkbbd.",
    ".rrrrrrrrBbbd.",
    ".rrrrrrrrRbd..",
    "..rrrrrrRRd...",
    "...rrrRRR.....",
]
MARTIN_HURT = [
    "...B.BBB.b....",
    "...BHHBBBBbb..",
    "..BHBBBBBBBbd.",
    ".wwBBBBBwwBbd.",
    ".BwwBBBwwBBbd.",
    ".BBwwBwwBBbbd.",
    ".BwwBBBwwBbbd.",
    ".wwrrrrrwwbbd.",
    ".rrrrrrrrRbd..",
    "..rrrrrrRRd...",
    "...rrrRRR.....",
]
MARTIN_C = {"B": BLUE[2], "b": BLUE[1], "H": BLUE[3], "d": BLUE[0], "k": INK, "w": WHITE, "r": FOX[2], "R": FOX[1]}


def scythe(a: Big, root: Pt, bend: Pt, tip: Pt, trail: Sequence[Pt], far: bool = False) -> None:
    """낫처럼 휜 긴 날개. trail은 뒷전을 이루는 짧은 깃의 끝"""
    c = SWIFT_FAR if far else SWIFT
    for i, t in enumerate(reversed(trail)):
        k = 1 - i / len(trail)
        p = mix(root, bend, k)
        a.limb([p, t], [1.9, 0.9], SWIFT_FAR if far else SWIFT[:3], sep=INK, full=True)
    a.limb([root, bend, mix(bend, tip, 0.5), tip], [2.6, 2.5, 1.9, 0.6], c, sep=INK, full=True)


def tailcoat(a: Big, root: Pt, one: Sequence[Pt], two: Sequence[Pt]) -> None:
    """연미복 자락처럼 둘로 갈라진 긴 꼬리"""
    for i, pts in enumerate((one, two)):
        a.limb([root, *pts], [2.8, *([2.2] * (len(pts) - 1)), 0.6], SWIFT if i else SWIFT_FAR, sep=INK, full=True)


def dress(a: Big, pts: Sequence[Pt], rr: Sequence[float], up: Pt) -> None:
    """등은 남빛, 배는 흰 셔츠. up은 등 쪽 방향"""
    m = a.limb(pts, rr, SWIFT, sep=INK, full=True)
    dx, dy = up
    a.limb([(x - dx * r * 0.62, y - dy * r * 0.62) for (x, y), r in zip(pts, rr)], [r * 0.72 for r in rr], SHIRT, clip=m, bias=0.15)


def bowtie(a: Big, x: float, y: float, rot: float = 0) -> None:
    a.pose(rot, (0, 0), (x, y))
    for s in (-1, 1):
        a.poly([(0, 0), (s * 3.2, -2), (s * 3.2, 2)], TEAL[2] if s < 0 else TEAL[1], sep=INK, full=True)
    a.px([(0, 0), (0, -1)], TEAL[3])
    a.pose()


def splint(a: Big, hip: Pt, foot: Pt, tail: float = 0) -> None:
    """붕대를 칭칭 감은 다리. 매듭 끝이 나풀거린다"""
    a.limb([foot, (foot[0] - 3.4, foot[1] + 1)], [1, 0.8], [LACQ[3]], sep=INK, full=True)
    a.limb([hip, foot], [2.2, 2.5], GAUZE, sep=INK, full=True)
    for k in (0.45, 0.8):
        x, y = mix(hip, foot, k)
        a.line([(x - 2, y + 1), (x + 2, y - 1)], GAUZE[0])
    x, y = mix(hip, foot, 0.6)
    a.limb([(x + 2, y), (x + 5 + tail, y - 1 + tail * 0.4)], [1, 0.8], GAUZE[1:], sep=INK, full=True)


def twig_leg(a: Big, hip: Pt, foot: Pt) -> None:
    a.limb([hip, foot], [0.9, 0.9], [LACQ[3]], sep=INK, full=True)
    a.limb([foot, (foot[0] - 2.6, foot[1] + 0.8)], [0.8, 0.7], [LACQ[3]], sep=INK, full=True)


def seed(a: Big, x: float, y: float, rot: float = 0) -> None:
    """박씨"""
    a.pose(rot, (0, 0), (x, y))
    m = a.puff(a.shape([(0, -3.4), (2, -1), (2.2, 1.6), (0, 3.4), (-2.2, 1.6), (-2, -1)]), [PAPER[2], PAPER[3], IV[3]], 3, sep=INK, full=True, bias=0.2)
    a.line([(0, -1), (0, 2)], PAPER[1], m)
    a.pose()


def peck(a: Big, x: float, y: float, gape: float = 0) -> None:
    """짧고 납작한 부리"""
    if gape:
        a.limb([(x, y + 1), (x - 4, y + 1 + gape)], [1.4, 0.6], [HAIR[0], HAIR[1]], sep=INK, full=True)
        a.px([(x - 1, y + 1), (x - 2, y + 2)], RED[2])
    a.limb([(x, y), (x - 4.6, y + 0.8)], [1.6, 0.6], [HAIR[0], HAIR[1], HAIR[2]], sep=INK, full=True)


MARTIN_FOOT = {0: 36, 1: 37, 2: 35, 3: 35, 4: 37}


def martin(f: int) -> Big:
    a = Big(FW, FH)
    if f in (0, 1):
        b = f
        if b:
            scythe(a, (19, 18), (13, 10), (5, 4), [(9, 13), (12, 16)], True)
        else:
            scythe(a, (19, 17), (16, 8), (11, 1), [(12, 10), (14, 14)], True)
        tailcoat(a, (31, 24 + b), [(38, 21 + b), (46, 15 + b)], [(38, 28 + b), (45, 34 + b)])
        twig_leg(a, (27, 27 + b), (29, 34 + b))
        dress(a, [(18, 18 + b), (24, 20.6 + b), (31, 23 + b)], [6, 6.4, 3.4], (0.3, -0.95))
        splint(a, (21, 26 + b), (18, 33 + b), b)
        if b:
            scythe(a, (25, 18), (34, 9), (45, 5), [(42, 12), (37, 15), (32, 18)])
        else:
            scythe(a, (25, 17), (31, 7), (41, 1), [(39, 9), (35, 13), (31, 17)])
        face(a, 15, 14 + b, MARTIN, MARTIN_C, rim=11)
        bowtie(a, 17, 23 + b, 10)
        peck(a, 8, 16 + b)
        seed(a, 4, 20 + b, 14)
    elif f == 2:
        # 공중에서 한 바퀴 돈다. 배가 하늘을 본다
        tailcoat(a, (31, 14), [(39, 11), (46, 16)], [(36, 6), (45, 4)])
        scythe(a, (17, 19), (10, 13), (2, 13), [(5, 19), (10, 21)], True)
        twig_leg(a, (22, 14), (17, 6))
        dress(a, [(18, 24), (24, 18), (31, 14)], [6, 6.6, 3.4], (0.6, 0.8))
        splint(a, (26, 12), (25, 5), 1)
        scythe(a, (26, 22), (35, 24), (45, 31), [(41, 32), (36, 31), (31, 29)])
        face(a, 15, 27, MARTIN_AIM[::-1], MARTIN_C, rim=11)
        peck(a, 8, 25)
        seed(a, 4, 27, 20)
    elif f == 3:
        # 날개를 칼처럼 세워 스친다
        tailcoat(a, (33, 21), [(39, 17), (46, 13)], [(39, 22), (46, 24)])
        scythe(a, (22, 16), (30, 9), (41, 5), [(36, 13), (31, 16)], True)
        dress(a, [(16, 20), (24, 21), (33, 21)], [5.8, 5.8, 3], (0.1, -1))
        splint(a, (27, 25), (34, 28), 3)
        scythe(a, (22, 22), (13, 29), (2, 33), [(9, 34 - 1), (15, 32), (21, 30)])
        face(a, 13, 17, MARTIN_AIM, MARTIN_C, rim=11)
        peck(a, 6, 19)
        seed(a, 4, 22, 60)
    else:
        scythe(a, (20, 21), (12, 20), (3, 25), [(6, 28), (12, 27)], True)
        tailcoat(a, (31, 27), [(39, 28), (46, 25)], [(38, 31), (45, 35)])
        twig_leg(a, (27, 30), (31, 34))
        dress(a, [(20, 19), (25, 24), (31, 27)], [6, 6.6, 3.4], (0.5, -0.85))
        a.limb([(22, 29), (17, 33)], [1.1, 1], [LACQ[3], LACQ[4]], sep=INK, full=True)
        a.limb([(17, 33), (13, 32)], [0.9, 0.8], [LACQ[4]], sep=INK, full=True)
        a.limb([(20, 31), (23, 34), (26, 33), (29, 35), (32, 34)], [1.2, 1.1, 1.1, 1.1, 0.8], GAUZE, sep=INK, full=True)
        scythe(a, (27, 18), (35, 14), (44, 17), [(41, 21), (37, 22), (33, 23)])
        face(a, 18, 14, MARTIN_HURT, MARTIN_C, rim=11)
        bowtie(a, 20.6, 23.4, 40)
        peck(a, 11, 15, 3)
    plug(a, 3)
    a = finish(a, MARTIN_FOOT[f])
    if f == 2:
        streak(a, [[(30, 36 - 2), (24, 35), (18, 35)], [(3, 24), (1, 20), (2, 16)]])
    if f == 3:
        streak(a, [[(20, 34), (32, 32), (42, 28)], [(40, 9), (46, 8)], [(38, 30 + 3), (45, 31)]])
    if f == 4:
        over(a, lambda c: seed(c, 6, 8, -30))
        plume(a, 33, 6, 40, 5, SWIFT)
        plume(a, 42, 7, 100, 5, SWIFT)
    return a


# ================================================================ 수리 어미
EW, EH, EFOOT = 144, 128, 125
PLUM = [DIRT[0], DIRT[1], DIRT[2], DIRT[3]]
PLUM_FAR = [ROCK[0], DIRT[0], DIRT[1], DIRT[2]]
SNOW = [IV[1], IV[2], IV[3], WHITE]
SNOW_FAR = [IV[0], IV[1], IV[2], IV[3]]
HOOK = [BRASS[1], BRASS[2], BRASS[3], FIRE[4]]
CLAW = [HAIR[0], HAIR[1], HAIR[3]]
QUILT = [ROSE[0], ROSE[1], ROSE[2], GLOW]
APRON = [IV[1], IV[2], IV[3], WHITE]

EAGLE_EYES = {
    "stern": [
        "................wwww.",
        "ww...........wwwwwwww",
        "wwww......wwwwwwwwwW.",
        "wwwwww..wwwwwwwWWKK..",
        ".WWwwwwwwwwWWKKyyyyK.",
        ".KKKWWwwWKKKKyyyyyyK.",
        ".KyKKK..KyyKKKyyyyyK.",
        ".KyKKK..KyyKKKyyyyK..",
        ".KyyyK..KyyyKyyyyyK..",
        "..KKK....KKyyyyyKK...",
        "...........KKKKK.....",
    ],
    "fierce": [
        "w...............wwwww",
        "wwww.........wwwwwwww",
        "wwwwww.....wwwwwwwww.",
        ".wwwwww..wwwwwwwWWK..",
        "..WWwwwwwwwwWWKKyyyK.",
        ".KKKWWwwWKKKKyyyyyyK.",
        ".KyyKK..KyyKKyyyyyyK.",
        ".KyyyK..KyyyyyyyyyK..",
        "..KKKK...KKyyyyyKK...",
        "...........KKKKK.....",
        ".....................",
    ],
    "down": [
        ".....................",
        "...............www...",
        "www.........wwwwwwww.",
        "wwwwww...wwwwwwwwwwW.",
        ".WWwwwwwwwwwwWWWWWK..",
        ".KKKKWwwWKKKKKKKKKKK.",
        ".KKKKK..KKKKKKKKKKKK.",
        ".KyyyK..KyyyyyyyyyyK.",
        ".KKKyK..KyKKKyyyyyK..",
        "..KKK....KKKKyyyKK...",
        "...........KKKKK.....",
    ],
    "ouch": [
        "..wwww......www......",
        "wwwww......wwwwwww...",
        "ww...........wwwwwww.",
        ".KKKKK...KKKKKKK.www.",
        "KKyyyyK.KyyyyyKKK..w.",
        "KyKKyyKKyyyKKKyyyK...",
        "KyyyKyKKyKKyyyyyyK...",
        "KyKKyyKKyyyKKKyyyK...",
        "KKyyyyK.KyyyyyKKK....",
        ".KKKKK...KKKKKKK.....",
        ".....................",
    ],
    "dizzy": [
        ".....................",
        "..KKKK...KKKKKKK.....",
        ".KyyyyK.KyyyyyyyKK...",
        "KyKKKyyKyyKKKKKyyyK..",
        "KyKyyKyKyKKyyyKKyyK..",
        "KyKyKKyKyKyyKyyKyyK..",
        "KyKKyyyKyKyyKKKKyyK..",
        ".KyyyyK.KyKKyyyyyyK..",
        "..KKKK...KyyKKKKyK...",
        "..........KKKKKKK....",
        ".....................",
    ],
}
EAGLE_C = {"W": IV[2], "w": WHITE, "K": INK, "y": BRASS[3]}

Fan = tuple[float, float, int, float, float]  # 첫 각도, 끝 각도, 깃 수, 첫 길이, 끝 길이


def spread(f: Fan) -> list[tuple[float, float]]:
    d0, d1, n, l0, l1 = f
    return [(d0 + (d1 - d0) * i / max(1, n - 1), l0 + (l1 - l0) * i / max(1, n - 1)) for i in range(n)]


def broad_wing(a: Big, root: Pt, elbow: Pt, wrist: Pt, prim: Fan, sec: Fan, far: bool = False, w: float = 4.4) -> None:
    """넓은 날개. 끝깃은 손가락처럼 벌어지고, 어깨는 참수리처럼 희다"""
    dark = PLUM_FAR if far else PLUM
    lit = SNOW_FAR if far else SNOW
    row = [(wrist, d, ln) for d, ln in spread(prim)]
    n = sec[2]
    for i, (d, ln) in enumerate(spread(sec)):
        k = (i + 0.7) / (n + 0.6)
        row.append((mix(wrist, elbow, k * 2) if k < 0.5 else mix(elbow, root, k * 2 - 1), d, ln))
    for p, d, ln in reversed(row):
        m = a.limb([p, polar(p, d, ln * 0.5), polar(p, d, ln * 0.82), polar(p, d + 3, ln)], [w * 0.7, w, w * 0.8, w * 0.3], dark, sep=INK, full=True)
        a.line([polar(p, d, ln * 0.55), polar(p, d, ln - 2)], dark[0], m)
    for p, d, ln in reversed(row):
        a.limb([p, polar(p, d, ln * 0.34), polar(p, d, ln * 0.52)], [w, w, w * 0.55], [dark[1], dark[2], dark[3], DIRT[2] if far else DIRT[4]], sep=dark[0], full=True, bias=-0.05)
    for p, d, ln in reversed(row):
        a.limb([p, polar(p, d, ln * 0.14), polar(p, d, ln * 0.27)], [w, w, w * 0.6], lit, sep=IV[0], full=True)
    a.limb([root, elbow, wrist], [w * 1.7, w * 1.45, w * 1.15], lit, bias=0.08)


def locks(a: Big, items: Sequence[tuple[Pt, Pt, Pt, float]], ramp: Ramp, edge: str = INK) -> None:
    """한 덩어리로 모여 끝만 갈라지는 깃"""
    t = Big(a.w, a.h).pose(math.degrees(a.ang), a.piv, a.off)
    m = np.zeros((a.h, a.w), bool)
    for p, q, e, w in items:
        m |= t.limb([p, q, e], [w, w * 0.8, 0.5], ramp)
    a._sep(m, edge, True)
    a.tufts(items, ramp, sep=ramp[0])


def raptor_leg(a: Big, hip: Pt, ankle: Pt, toes: Sequence[Pt], far: bool = False, k: float = 1.0) -> None:
    """깃 바지를 입은 굵은 다리. toes는 발목에서 발가락 끝까지의 거리"""
    c = HOOK[:3] if far else HOOK
    for dx, dy in toes:
        tip = (ankle[0] + dx, ankle[1] + dy)
        ln = math.hypot(dx, dy) or 1
        ux, uy = dx / ln, dy / ln
        # 발톱은 발가락 끝에서 아래로 휜다
        a.limb([tip, (tip[0] + ux * 3.4 * k, tip[1] + uy * 3.4 * k + 0.4), (tip[0] + ux * 5 * k, tip[1] + uy * 5 * k + 2.6 * k)], [2 * k, 1.6 * k, 0.5], CLAW, sep=INK, full=True)
        a.limb([ankle, (ankle[0] + dx * 0.5, ankle[1] + dy * 0.5 - 0.6), tip], [2.8 * k, 2.6 * k, 2.2 * k], c, sep=INK, full=True)
    knee = mix(hip, ankle, 0.56)
    a.limb([knee, ankle], [3.4 * k, 3.2 * k], c, sep=INK, full=True)
    dark = PLUM_FAR if far else PLUM
    a.limb([hip, mix(hip, ankle, 0.3), mix(hip, ankle, 0.5)], [11, 8.6, 5.4], dark, sep=INK, full=True)
    ang = math.degrees(math.atan2(-(ankle[1] - hip[1]), ankle[0] - hip[0]))
    p = mix(hip, ankle, 0.34)
    locks(a, [(polar(p, ang + 90 * s, 4 * abs(s)), polar(p, ang + 44 * s, 6), polar(p, ang + 26 * s, 9.4), 3) for s in (-1, 0, 1)], dark)


FLAT = ((-11, 3.6), (-6, 4), (7, 3.8))
CURLED = ((-7, 4), (-3, 6.4), (3, 5.6))


def loc(org: Pt, rot: float, p: Pt) -> Pt:
    t = math.radians(rot)
    return (org[0] + math.cos(t) * p[0] - math.sin(t) * p[1], org[1] + math.sin(t) * p[0] + math.cos(t) * p[1])


def fan_tail(a: Big, org: Pt, rot: float, deg: float, ln: float = 26) -> None:
    """희고 짧은 부채 꽁지"""
    p = loc(org, rot, (26, 46))
    for i, d in enumerate((-26, 26, -9, 9)):
        e = polar(p, deg + d, ln - abs(d) * 0.1)
        m = a.limb([p, mix(p, e, 0.6), e], [4, 4.8, 2.6], SNOW_FAR if i < 2 else SNOW, sep=INK, full=True)
        a.line([mix(p, e, 0.5), mix(p, e, 0.96)], IV[1], m)


BABY = [(-6, -7, 3), (0, -11, 2), (5, -8, 3), (-1, -4, 2), (7, -2, 2), (-8, -1, 1), (2, 1, 3)]


def bundle(a: Big, org: Pt, rot: float, dx: float = 0, dy: float = 0, tilt: float = 0, peek: str | None = None) -> None:
    """포대기에 업힌 알. 등에 업혀 고개를 내민다"""
    x, y = loc(org, rot, (38 + dx, 10 + dy))
    r = rot + 8 + tilt
    hx, hy = loc((x, y), r, (1, -18))
    egg(a, hx, hy, r, 12, 15.4, BABY)
    # 배냇모자
    a.pose(r, (0, 0), (hx, hy))
    cap = a.puff(a.shape([(-9.6, -7), (-7, -14), (0, -17.4), (7, -14), (9.8, -7), (0, -9.6)]), [BRASS[1], BRASS[2], BRASS[3], FIRE[4]], 5, sep=INK, full=True)
    for k in (-5, 0, 5):
        a.line([(k, -9), (k * 0.4, -17)], BRASS[1], cap)
    a.ell(0, -17.6, 2.8, 2.6, [RED[1], RED[2], RED[3]], sep=INK, full=True)
    a.pose()
    if peek:
        ex, ey = loc((hx, hy), r, (-3, -1))
        a.cv.grid(round(ex) - 5, round(ey) - 3, HOLE[peek], HOLE_C)
    a.pose(r, (0, 0), (x, y))
    m = a.puff(a.shape([(-15, -14), (-6, -10), (4, -9), (14, -13), (18, -2), (17, 12), (8, 21), (-6, 21), (-15, 10)]), QUILT[:3], 10, sep=INK, full=True, bias=0.04)
    # 누빈 줄과 꽃무늬
    for k in (-20, -10, 0, 10, 20):
        a.line([(k - 16, -16), (k + 16, 22)], ROSE[1], m)
        a.line([(k + 16, -16), (k - 16, 22)], ROSE[1], m)
    for px_, py in ((-7, 0), (3, 2), (12, 0), (-2, 11), (8, 11)):
        a.stamp(px_, py, [(0, -1), (-1, 0), (1, 0), (0, 1)], GLOW)
        a.stamp(px_, py, [(0, 0)], BRASS[2])
    a.limb([(-15, -13), (-6, -9), (4, -8), (14.6, -12)], [2.2] * 4, [IV[1], IV[2], IV[3]], sep=INK, full=True)
    a.pose()


def torso(a: Big, org: Pt, rot: float, sway: float = 0, lift: float = 0) -> None:
    """목 뿌리가 원점인 몸통. 포대기 띠와 앞치마를 두른다. lift는 앞치마가 들리는 정도"""
    a.pose(rot, (0, 0), org)
    m = a.puff(a.shape([(-9, 1), (-18, 14), (-21, 32), (-17, 48), (-4, 57), (14, 57), (28, 49), (33, 32), (30, 14), (20, 1), (5, -5)]), PLUM, 16, sep=INK, full=True)
    # 가슴의 밝은 깃 끝
    for x, y in ((-12, 14), (-6, 9), (-3, 17), (4, 10), (9, 18), (16, 12), (-14, 20), (22, 20), (24, 34), (26, 42), (21, 28), (20, 40), (22, 49)):
        a.line([(x - 2, y), (x, y + 2), (x + 2, y)], DIRT[4], m)
    s, h = sway, lift
    ap = a.puff(a.shape([(-20, 24), (-6, 28), (12, 27), (17, 38), (18 + s, 55 - h), (8 + s, 58 - h), (-4 + s, 59 - h), (-16 + s, 59 - h), (-26 + s, 55 - h), (-24 + s * 0.4, 38)]), APRON, 9, sep=INK, full=True, bias=0.06)
    for p in ([(-16, 29), (-18 + s * 0.4, 42), (-19 + s, 58 - h)], [(-4, 31), (-6 + s * 0.4, 44), (-7 + s, 58 - h)], [(9, 30), (9 + s * 0.4, 44), (9 + s, 57 - h)]):
        a.fold(p, ap, APRON, 1.2)
    # 밑단의 옥빛 두 줄
    for k, c in ((3, TEAL[2]), (5, TEAL[1])):
        up = np.roll(ap, -k, 0) if math.cos(math.radians(rot)) > 0 else np.roll(ap, k, 0)
        up1 = np.roll(ap, -k + 1, 0) if math.cos(math.radians(rot)) > 0 else np.roll(ap, k - 1, 0)
        paint(a, ap & ~up & up1 & (np.abs((a.xx - org[0]) * math.sin(math.radians(rot)) * -1 + (a.yy - org[1]) * math.cos(math.radians(rot))) > 49 - h), c)
    # 주머니와 거기 꽂은 딸랑이
    x, y = -4 + s * 0.5, 40 - h * 0.6
    a.limb([(x + 5, y + 2), (x + 7, y - 6)], [1, 1], [LACQ[3], LACQ[4]], sep=INK, full=True)
    a.ell(x + 7.6, y - 8, 3, 3, [RED[1], RED[2], RED[3]], sep=INK, full=True)
    pk = a.puff(a.shape([(x - 5, y - 1), (x + 9, y - 2), (x + 9, y + 7), (x + 2, y + 10), (x - 5, y + 8)], False), [TEAL[1], TEAL[2], TEAL[3]], 4, sep=INK, full=True)
    a.line([(x - 4, y + 1), (x + 8, y)], TEAL[0], pk)
    # 앞치마 말기
    a.limb([(-20, 24), (-6, 28), (12, 27), (33, 24)], [2, 2.2, 2.2, 2], [IV[1], IV[2], IV[3]], sep=INK, full=True)
    # 포대기 띠와 매듭
    a.limb([(-17, 13), (-4, 18), (14, 17), (31, 8)], [3.4, 3.8, 3.8, 3.4], QUILT[:3], sep=INK, full=True)
    a.line([(-16, 13), (-4, 18), (14, 17), (30, 8)], GLOW)
    for e in ((-14 + s, 32), (-3 + s, 35)):
        a.limb([(-8, 18), mix((-8, 18), e, 0.6), e], [2, 2.8, 2.4], QUILT[:3], sep=INK, full=True)
    a.limb([(-8, 17), (-15, 13), (-14, 19), (-8, 17)], [1.8, 2.4, 2.4, 1.8], QUILT[:3], sep=INK, full=True)
    a.limb([(-8, 17), (0, 14), (0, 21), (-8, 17)], [1.8, 2.4, 2.4, 1.8], QUILT[:3], sep=INK, full=True)
    a.ell(-8, 17, 2.8, 2.8, QUILT, sep=INK, full=True)
    a.pose()


def eagle_head(a: Big, x: float, y: float, nod: float = 0, gape: float = 0, eye: str = "stern", ruff: float = 0) -> None:
    """(x, y)는 머리 가운데. nod가 음수면 부리가 숙여진다. ruff는 목깃이 부푼 정도"""
    a.pose(nod, (0, 0), (x, y))
    # 뒤통수의 뻗친 깃
    locks(a, [((8, -8), (16, -11 - ruff), (22, -10 - ruff), 3.4), ((9, -3), (18, -4 - ruff * 0.6), (25, -1 - ruff * 0.6), 3.6), ((8, 3), (17, 5), (23, 9), 3.8)], [DIRT[0], DIRT[2], DIRT[3], DIRT[5]])
    # 목깃
    locks(a, [((-6, 9), (-10, 16), (-15 - ruff, 22), 4), ((14, 8), (20, 14), (25 + ruff, 19), 4), ((8, 10), (12, 18), (14, 25), 4.4), ((0, 11), (0, 19), (-2, 27), 4.6), ((-4, 11), (-6, 18), (-9, 25), 4.2)],
          [DIRT[0], DIRT[2], DIRT[3], DIRT[5]])
    a.ell(1, 0, 15.6, 14.4, [DIRT[0], DIRT[1], DIRT[2], DIRT[3], DIRT[4]], sep=INK, full=True)
    # 이마의 흰 깃
    a.puff(a.shape([(-12.6, -7), (-9, -11), (-3, -14), (4, -14), (1, -11.4), (-3, -9.6), (-8, -8.4)]), SNOW, 4, sep=DIRT[1], full=True, bias=0.1)
    # 아래턱, 입속, 위턱
    a.pose(nod - gape, (0, 0), (x, y))
    a.puff(a.shape([(-2, 5), (-12, 7), (-20, 8.6), (-19, 11), (-10, 13), (-2, 11)]), HOOK[:3], 4, sep=INK, full=True)
    low, root = a.at(-17, 8.6), a.at(-3, 8)
    a.pose(nod, (0, 0), (x, y))
    if gape:
        top, base = a.at(-19, 6), a.at(-2, 4)
        a.pose()
        a.poly([top, low, root, base], RED[0], sep=INK, full=True)
        a.limb([mix(base, root, 0.7), mix(mix(top, low, 0.7), root, 0.2)], [2, 1.4], [RED[2], RED[3]])
        a.pose(nod, (0, 0), (x, y))
    up = a.puff(a.shape([(-4, -3), (-11, -6), (-20, -5), (-27, 1), (-29.6, 9), (-28, 16), (-25, 10), (-20, 7.4), (-12, 7.4), (-2, 8)]), HOOK, 7, sep=INK, full=True, bias=0.04)
    a.line([(-10, -4), (-19, -3), (-25, 2)], FIRE[4], up)
    a.stamp(-14, 0, [(0, 0), (1, 0), (1, -1)], INK)
    ex, ey = a.at(1.6, -3.4)
    a.pose()
    face(a, ex, ey, EAGLE_EYES[eye], EAGLE_C)


def wag(a: Big, pts: Sequence[Pt], fingers: Sequence[tuple[float, float]], far: bool = True) -> None:
    """팔처럼 쓰는 날개. 끝깃이 손가락이 된다"""
    x, y = pts[-1]
    e = pts[1]
    # 팔꿈치 아래로 늘어진 깃. 흰 팔이 그 위를 덮어야 팔이 끊겨 보이지 않는다
    locks(a, [(mix(pts[0], e, 0.7), (e[0] + 2, e[1] + 8), (e[0] + 5, e[1] + 15), 4), (e, (e[0] - 3, e[1] + 8), (e[0] - 3, e[1] + 16), 4), (mix(e, pts[-1], 0.5), (mix(e, pts[-1], 0.5)[0] - 3, mix(e, pts[-1], 0.5)[1] + 7), (mix(e, pts[-1], 0.5)[0] - 6, mix(e, pts[-1], 0.5)[1] + 12), 3.4)],
          PLUM_FAR if far else PLUM)
    a.limb(pts, [6.4, 5, 3.4], SNOW_FAR if far else SNOW, sep=INK, full=True)
    for d, ln in fingers:
        a.limb([(x, y), polar((x, y), d + 5, ln * 0.6), polar((x, y), d, ln)], [2.6, 2.6, 1.2], PLUM_FAR[1:] + [DIRT[4]] if far else PLUM, sep=INK, full=True)


def cradle(a: Big, sh: Pt, elbow: Pt, wrist: Pt, lift: float = 0) -> None:
    """뒤로 돌려 포대기를 받친 날개. 긴 깃이 등 뒤로 늘어진다"""
    row = [(0.96, -28, 30), (0.84, -40, 33), (0.7, -50, 35), (0.54, -60, 34), (0.38, -70, 31), (0.2, -80, 27), (0.04, -90, 22)]
    for k, d, ln in reversed(row):
        p = mix(elbow, wrist, k)
        d += lift
        m = a.limb([p, polar(p, d, ln * 0.55), polar(p, d, ln)], [3.6, 4.4, 1.6], PLUM, sep=INK, full=True)
        a.line([polar(p, d, ln * 0.55), polar(p, d, ln - 2)], DIRT[0], m)
    for k, d, ln in reversed(row):
        p = mix(elbow, wrist, k)
        a.limb([p, polar(p, d + lift, ln * 0.3), polar(p, d + lift, ln * 0.5)], [4, 4.2, 2], [DIRT[1], DIRT[2], DIRT[3], DIRT[4]], sep=DIRT[0], full=True, bias=-0.05)
    # 어깨의 흰 덮깃. 끝이 비늘처럼 들쭉날쭉하게 갈색 깃을 덮는다
    arm_ = [mix(sh, elbow, k) for k in (0.1, 0.45, 0.8)] + [mix(elbow, wrist, k) for k in (0.2, 0.5, 0.8, 1.0)]
    fall = [(-8, 12), (-7, 13), (-5, 14), (-1, 14), (3, 12), (6, 10), (8, 7)]
    locks(a, [(p, (p[0] + dx * 0.5, p[1] + dy * 0.6), (p[0] + dx, p[1] + dy), 4.6) for p, (dx, dy) in zip(arm_, fall)], SNOW)
    a.limb([sh, elbow, wrist], [8.6, 7.4, 4.6], SNOW, bias=0.06)
    for x, y in ((0, 6), (5, 3), (4, 11), (9, 8), (9, 15), (14, 13)):
        a.line([(sh[0] + x - 2, sh[1] + y), (sh[0] + x, sh[1] + y + 2), (sh[0] + x + 2, sh[1] + y)], IV[1])


def gust(a: Big, x: int, y: int, ln: int, r: int) -> None:
    """왼쪽으로 부는 바람 한 줄기. 끝이 말린다"""
    pts = [(x + ln, y), (x + ln * 0.5, y - 1.5), (x, y)] + [(x - math.sin(t) * r, y + r - math.cos(t) * r) for t in np.linspace(0.4, 4.4, 8)]
    over(a, lambda c: c.limb(pts, [0.6] + [1.2] * (len(pts) - 2) + [0.6], [STEEL[3], WHITE]))


def rubble(a: Big, spots: Sequence[tuple[float, float, float]]) -> None:
    for x, y, r in spots:
        a.ell(x, y, r, r * 0.8, [DIRT[1], DIRT[2], DIRT[4]], sep=INK, full=True)


def eagle(name: str) -> Big:
    a = Big(EW, EH)
    foot = EFOOT
    if name in ("idle", "breathe"):
        b = 1 if name == "breathe" else 0
        org, rot = (62, 50 + b), 0
        fan_tail(a, org, rot, -48)
        raptor_leg(a, (58, 100), (52, 119), FLAT, True)
        bundle(a, org, rot, 0, b * 0.5, b * 2)
        wag(a, [(50, 60 + b), (36, 74 + b), (27, 64 + b)], [(100 + b * 14, 14), (200, 6), (225, 6)])
        torso(a, org, rot, b)
        raptor_leg(a, (80, 101), (80, 119), FLAT)
        cradle(a, (86, 62 + b), (94, 80 + b), (113, 85 + b), b * 2)
        eagle_head(a, 57, 34 + b)
    elif name == "ready":
        org, rot = (66, 58), -6
        broad_wing(a, (54, 64), (40, 52), (32, 38), (96, 160, 5, 28, 25), (176, 226, 4, 24, 20), True)
        fan_tail(a, org, rot, -30)
        raptor_leg(a, (60, 104), (52, 119), FLAT, True)
        # 포대기를 띠보다 나중에 그려 띠 끝이 그 뒤로 들어간다
        torso(a, org, rot, 3)
        bundle(a, org, rot, -6, -12, 0)
        raptor_leg(a, (82, 104), (88, 119), FLAT)
        broad_wing(a, (89, 74), (107, 73), (118, 62), (64, 2, 6, 28, 23), (-12, -60, 5, 24, 23))
        eagle_head(a, 57, 44, -4, 0, "fierce", 3)
    elif name == "strike":
        org, rot = (72, 48), 14
        broad_wing(a, (60, 58), (46, 46), (37, 34), (96, 160, 5, 27, 25), (178, 222, 4, 24, 20), True)
        fan_tail(a, org, rot, -30)
        raptor_leg(a, (72, 98), (78, 119), FLAT, True)
        torso(a, org, rot, 8, 12)
        bundle(a, org, rot, -5, -12, -12)
        raptor_leg(a, (60, 88), (26, 84), ((-13, -9), (-15, 1), (-9, 11), (4, 12)), False, 1.3)
        broad_wing(a, (91, 68), (107, 69), (118, 60), (62, 0, 6, 27, 23), (-14, -62, 5, 24, 21))
        eagle_head(a, 62, 34, 4, 18, "fierce", 4)
    elif name == "cast":
        org, rot = (72, 48), 4
        broad_wing(a, (84, 56), (102, 46), (112, 32), (100, 24, 6, 26, 24), (10, -44, 5, 24, 22), True)
        fan_tail(a, org, rot, -46)
        raptor_leg(a, (66, 99), (56, 119), FLAT, True)
        bundle(a, org, rot, 0, 0, 6)
        torso(a, org, rot, -5, 3)
        raptor_leg(a, (88, 100), (92, 119), FLAT)
        eagle_head(a, 65, 32, 4, 16, "fierce", 5)
        broad_wing(a, (84, 62), (66, 72), (48, 70), (156, 222, 6, 36, 34), (236, 286, 5, 32, 24))
    elif name == "hurt":
        org, rot = (76, 52), 12
        broad_wing(a, (66, 60), (52, 58), (42, 66), (140, 206, 5, 24, 24), (222, 256, 3, 22, 18), True)
        fan_tail(a, org, rot, -20)
        raptor_leg(a, (68, 100), (54, 112), ((-9, -3), (-6, 5), (4, 6)), True)
        bundle(a, org, rot, -6, -8, 0, "ouch")
        torso(a, org, rot, -6, 4)
        raptor_leg(a, (84, 101), (88, 119), FLAT)
        broad_wing(a, (96, 70), (108, 72), (119, 68), (60, 4, 5, 22, 21), (-12, -56, 4, 22, 22))
        eagle_head(a, 66, 34, 12, 24, "ouch", 6)
    elif name == "fly":
        foot = 95
        # 몸을 눕혀 난다. 업은 알이 등 위에 온다
        org, rot = (58, 34), -26
        broad_wing(a, (48, 40), (36, 30), (30, 20), (96, 168, 5, 18, 26), (184, 236, 4, 27, 24), True)
        fan_tail(a, org, rot, -14, 24)
        raptor_leg(a, (70, 72), (54, 81), CURLED, True, 0.9)
        torso(a, org, rot, -4, 19)
        bundle(a, org, rot, -4, 12, 0)
        raptor_leg(a, (92, 74), (82, 83), CURLED, False, 0.9)
        broad_wing(a, (84, 50), (101, 54), (115, 45), (62, 0, 6, 26, 25), (-14, -64, 5, 25, 20))
        eagle_head(a, 46, 34, -16, 0, "down", 2)
    else:
        # 알만은 멀쩡하게 업은 채 얼굴로 떨어졌다
        fan_tail(a, (94, 72), 60, 30, 24)
        broad_wing(a, (62, 100), (50, 92), (38, 92), (120, 176, 5, 22, 28), (196, 214, 3, 26, 22), True)
        raptor_leg(a, (116, 100), (128, 86), ((-6, -8), (3, -10), (9, -4)), True, 0.9)
        torso(a, (56, 106), -78, 2, 0)
        raptor_leg(a, (108, 108), (124, 104), ((-1, -10), (7, -7), (9, 2)), False, 0.9)
        bundle(a, (56, 106), -78, -14, 6, 74, "peek")
        broad_wing(a, (70, 110), (82, 115), (94, 116), (20, -10, 4, 28, 28), (-14, -26, 2, 24, 20))
        eagle_head(a, 40, 110, -34, 0, "dizzy", 5)
        rubble(a, [(8, 122, 4), (16, 123, 5), (24, 123, 4), (60, 123, 4.4), (68, 124, 3)])
    plug(a, 24)
    a = finish(a, foot)
    decorate(a, name)
    return a


def decorate(a: Big, name: str) -> None:
    """몸 밖의 바람, 깃털, 움직임 선"""
    if name == "strike":
        streak(a, [[(6, 110), (14, 111), (22, 109), (29, 105)], [(14, 117), (22, 116), (30, 113), (36, 108)]])
    if name == "cast":
        for x, y, ln, r in ((8, 30, 26, 5), (8, 104, 30, 5), (5, 50, 14, 3)):
            gust(a, x, y, ln, r)
    spots = {
        "cast": ((26, 18, 30), (34, 116, 160)),
        "hurt": ((24, 24, 40), (134, 104, 120), (12, 104, 10)),
        "crash": ((20, 58, 40), (58, 40, 130), (124, 52, 70), (108, 34, 160)),
    }.get(name, ())
    for i, (x, y, d) in enumerate(spots):
        plume(a, x, y, d, 11, SNOW if i % 2 else [DIRT[1], DIRT[2], DIRT[4]], 2.4)


EAGLE_COLS = ("idle", "breathe", "ready", "strike", "cast", "hurt", "fly", "crash")
MOBS: dict[str, Callable[[int], Big]] = {"goat": goat, "hawk": hawk, "nestegg": nestegg, "martin": martin}


# ================================================================ 노리개
def charm() -> Cv:
    """붉은 실로 묶은 큰 수리 깃"""
    a = Big(24, 24)
    m = a.shape([(6, 17), (4.6, 12), (6.4, 7.4), (11, 3.8), (17, 2.2), (22, 1.6), (20.4, 6), (17, 10.4), (13, 14), (9, 17)])
    # 깃 가장자리가 갈라진 자리
    m &= ~(a.poly_mask([(4, 9), (8, 9), (5, 11)]) | a.poly_mask([(20, 9), (15, 9), (18, 12)]) | a.poly_mask([(15, 15), (11, 13), (13, 16)]))
    a.puff(m, [DIRT[1], DIRT[2], DIRT[3], DIRT[4]], 4, bias=-0.05)
    tip = m & (a.xx - a.yy > 9 + ((a.xx + a.yy) % 4 < 2))
    a.puff(tip, [IV[2], IV[3], WHITE], 4)
    for p in ([(9, 12), (8, 8)], [(12, 9), (12, 5)], [(10, 12), (14, 11)], [(13, 9), (17, 8)]):
        a.line(p, DIRT[1], m & ~tip)
    # 깃대
    a.line([(3, 21), (7, 15), (12, 9), (20, 3)], IV[3])
    a.line([(3, 22), (6, 18)], IV[2])
    a.limb([(4.4, 15.4), (8.6, 18.6)], [1.4, 1.4], RED[1:], sep=INK, full=True)
    a.limb([(8, 18), (12, 20), (15, 19)], [0.8, 0.8, 0.8], RED[1:3], sep=INK, full=True)
    a.limb([(8, 18), (10.4, 21.6)], [0.8, 0.8], RED[1:3], sep=INK, full=True)
    a.outline()
    return a.cv


# ================================================================ 저장
AIR = {"goat": (0, 0), "nestegg": (0, 0), "hawk": (8, 14), "martin": (8, 14)}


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
    for n, row in mobs.items():
        lo, hi = AIR[n]
        for f, cv in enumerate(row):
            inspect(f"{n} {f}", cv, (FOOT - hi, FOOT - lo))
    lord = [eagle(n).cv for n in EAGLE_COLS]
    for n, cv in zip(EAGLE_COLS, lord):
        inspect(f"eagle {n}", cv, (EFOOT - 30, EFOOT - 30) if n == "fly" else (EFOOT, EFOOT))
    small, big, icon = sheet(list(mobs.values()), FW, FH), sheet([lord], EW, EH), charm()
    for im in (small, big, icon.im):
        assert not off_palette(im), f"팔레트 밖 색 {off_palette(im)}"
    top = int(np.nonzero(np.array(lord[0].im)[:, :, 3])[0].min())
    save(small, "mobs_cliffnest.png", {"fw": FW, "fh": FH, "rows": list(mobs)})
    save(big, "boss_eagle.png", {
        "fw": EW, "fh": EH, "ox": 68, "oy": EFOOT + 1, "tall": EFOOT + 1 - top, "rows": [{c: i for i, c in enumerate(EAGLE_COLS)}],
    })
    if "--preview" in sys.argv:
        gallery(Path(sys.argv[sys.argv.index("--preview") + 1]), small, big, icon.im)


def gallery(to: Path, small: Image.Image, big: Image.Image, icon: Image.Image) -> None:
    """4배 그림과 1배 그림, 검은 윤곽, 노리개를 밝은 바탕과 어두운 바탕에 모은다"""
    light, dark = "#606c3c", "#30281f"
    page = Image.new("RGBA", (EW * 16, 192 * 4 + EH * 8 + 150), rgba(dark))

    def put(im: Image.Image, x: int, y: int, k: int, bg: str, to_: Image.Image = page) -> None:
        cell = Image.new("RGBA", im.size, rgba(bg))
        cell.alpha_composite(im)
        to_.paste(cell.resize((im.width * k, im.height * k), Image.Resampling.NEAREST), (x, y))

    def black(im: Image.Image) -> Image.Image:
        out = Image.new("RGBA", im.size, (0, 0, 0, 0))
        out.paste(Image.new("RGBA", im.size, rgba(INK)), (0, 0), im.getchannel("A"))
        return out

    put(small, 0, 0, 4, light)
    put(small, 970, 0, 4, dark)
    put(icon, 1940, 0, 8, light)
    put(icon, 1940, 200, 8, dark)
    put(icon, 1940, 400, 1, light)
    for i in range(4):
        put(big.crop((i * EW, 0, (i + 1) * EW, EH)), i * EW * 4, 768, 4, light if i % 2 == 0 else dark)
        put(big.crop(((i + 4) * EW, 0, (i + 5) * EW, EH)), i * EW * 4, 768 + EH * 4, 4, dark if i % 2 == 0 else light)
    y = 768 + EH * 8 + 10
    put(big.crop((0, 0, EW * 4, EH)), 0, y, 1, light)
    put(big.crop((EW * 4, 0, EW * 8, EH)), 580, y, 1, dark)
    for n in range(4):
        put(small.crop((0, n * FH, 240, (n + 1) * FH)), 1165 + n % 2 * 245, y + n // 2 * 50, 1, light if n < 2 else dark)
        put(black(small).crop((0, n * FH, 144, (n + 1) * FH)), 1665 + n % 2 * 150, y + n // 2 * 50, 1, light)
    put(black(big).crop((0, 0, EW * 2, EH)), 1970, y, 1, light)
    to.mkdir(parents=True, exist_ok=True)
    page.convert("RGB").save(to / "all.png")
    for file, im, k in (("mobs.png", small, 6), ("king_a.png", big.crop((0, 0, EW * 4, EH)), 4), ("king_b.png", big.crop((EW * 4, 0, EW * 8, EH)), 4)):
        one = Image.new("RGBA", (im.width * k, im.height * k))
        put(im, 0, 0, k, light if file != "king_b.png" else dark, one)
        one.convert("RGB").save(to / file)


if __name__ == "__main__":
    main()
