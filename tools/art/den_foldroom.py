"""접어 둔 방. 색종이로 접힌 몹 넷과 종이 호랑이.

실행: python3 tools/art/den_foldroom.py [--preview 폴더]
결과: public/assets/mobs_foldroom.png(48x48, 5칸 x 5줄), boss_papertiger.png(160x128, 6칸 x 3줄).
몹의 줄: 종이학, 소원을 접는 종이학, 딱지, 종이개구리, 실 전화기. 왼쪽을 본다.
왕의 줄: 팽팽하다, 허풍(강아지 발이 보인다), 구겨졌다. charm()은 노리개 24x24를 돌려준다.
"""
from __future__ import annotations

import math
import sys
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Callable, Sequence

import numpy as np
from PIL import Image, ImageDraw

from boss_kit import Big, finish, plug, polar
from mob_kit import WHITE, Pt, Ramp, paint, spline
from pix import INK, PAL, Cv, off_palette, rgba, save, sheet
from tiger_clocktiger import Rig as Joint

P = PAL
IV, BRASS, RED, BLUE, ROSE, SKIN = P["ivory"], P["brass"], P["red"], P["blue"], P["rose"], P["skin"]
FOX, HEAL, PUR, TEAL, HAIR = P["fox"], P["heal"], P["purple"], P["teal"], P["hair"]
PAPER, LACQ, FIRE, FF = P["paper"], P["lacquer"], P["fire"], P["foxfire"]
GLOW = P["glow"][0]

FW = FH = 48
FOOT = 45
KW, KH = 160, 128
KFOOT = 125

Pane = tuple  # (꼭짓점들, 빛깔[, 첫 변에 걸린 빛])


# ================================================================ 함께 쓰는 붓
class Rig(Joint):
    def cut(self, m: np.ndarray) -> None:
        """가위로 오려 낸다"""
        px = np.array(self.cv.im)
        px[m] = 0
        self.cv.im = Image.fromarray(px, "RGBA")
        self.cv.d = ImageDraw.Draw(self.cv.im)


def fold(a: Big, panes: Sequence[Pane], sep: str | None = INK) -> np.ndarray:
    """납작한 면 여럿을 한 장으로 접은 부위. 면끼리는 빛깔로만 갈리고, 먼저 그린 부위와는 외곽선으로 갈린다"""
    masks = [a.poly_mask(p[0]) for p in panes]
    whole = np.any(masks, axis=0)
    a._sep(whole, sep, True)
    for m, p in zip(masks, panes):
        paint(a, m, p[1])
    for m, p in zip(masks, panes):
        if len(p) > 2:
            a.line(p[0][:2], p[2], whole)
    return whole


def crease(a: Big, p: Pt, q: Pt, lit: str, dim: str, m: np.ndarray) -> None:
    """접었다 편 금. 밝은 마루 곁에 어두운 골이 붙는다"""
    flat = abs(q[0] - p[0]) > abs(q[1] - p[1])
    d = (0, 1) if flat else (1, 0)
    a.line([(p[0] + d[0], p[1] + d[1]), (q[0] + d[0], q[1] + d[1])], dim, m)
    a.line([p, q], lit, m)


def over(a: Big, draw: Callable[[Rig], object]) -> None:
    """다 그린 그림 위에 따로 외곽선을 두른 조각을 얹는다"""
    c = Rig(a.w, a.h)
    draw(c)
    a.cv.paste(c.outline().cv, 0, 0)


def dash(a: Big, lines: Sequence[Sequence[Pt]], c: str = WHITE) -> None:
    """외곽선 없는 움직임 선. 칸 가장자리 한 줄은 비운다"""
    inside = (a.xx > 0) & (a.xx < a.w - 1) & (a.yy > 0) & (a.yy < a.h - 1)
    for ln in lines:
        a.line(ln, c, inside)


def star(a: Big, x: int, y: int, c: str = BRASS[3], n: int = 1) -> None:
    for i in range(-n, n + 1):
        a.cv.px(x + i, y, c).px(x, y + i, c)


def arc(x: float, y: float, rx: float, ry: float, t0: float, t1: float, n: int = 14) -> list[Pt]:
    return [(x + math.cos(math.radians(t)) * rx, y - math.sin(math.radians(t)) * ry) for t in np.linspace(t0, t1, n)]


def thread(a: Big, pts: Sequence[Pt], c: Ramp = (RED[2], RED[3]), w: float = 0.75) -> np.ndarray:
    return a.limb(pts, [w] * len(pts), c, sep=INK, full=True)


def stamp_grid(a: Big, x: float, y: float, rows: Sequence[str], legend: dict[str, str]) -> None:
    """(x, y)가 가운데가 되게 찍는다. 자세가 기울어도 눈은 반듯하다"""
    cx, cy = a.ip(x, y)
    a.cv.grid(cx - max(map(len, rows)) // 2, cy - len(rows) // 2, rows, legend)


EYE = {"k": INK, "w": WHITE, "r": RED[2], "t": ROSE[2], "g": GLOW, "y": BRASS[3], "o": BRASS[2], "b": BLUE[4], "i": IV[2]}

# ================================================================ 종이학
CRANE = {
    "hold": [".kkkk.kkkk.", "kkkwkkkkwwk", "kkkwkkkkwwk", "kwwwkkwwwwk", "kwwwkkwwwwk", ".kkkk.kkkk."],
    "droop": ["...........", "...........", "kwwwk.wwwwk", "kkkkk.kkkkk", ".kkk...kkk.", "..........."],
    "aim": ["kk......kkk", ".kkkk.kkkk.", "kkkwk.kkkwk", "kkkwkkkkwwk", ".kkk..kkkk.", "..........."],
    "dash": ["kk.......kk", ".kkk...kkk.", "kwkkkkkkwwk", "kkkwkkkkwwk", "kkkwkkkkwwk", ".kkk..kkkk."],
    "ouch": ["kk...k...kk", ".kk.kk.kk..", "..kk...kk..", "..kk...kk..", ".kk.kk.kk..", "kk...k...kk"],
    # 소원이 이루어질 생각에 눈에 별이 떴다
    "wish": [".kk....kkk.", "kwwk..kwwkk", "kwwk..kwwkk", "kkkk..kkkkk", "kkwk..kkkwk", ".kk....kkk."],
    "bliss": ["...........", ".kkk...kkk.", "kk.kk.kk.kk", "k...k.k...k", "...........", "..........."],
}
PINK = [ROSE[0], ROSE[1], ROSE[2], GLOW]
APRI = [SKIN[1], SKIN[2], SKIN[3], GLOW]


def crane_head(a: Rig, x: float, y: float, rot: float, mood: str, gape: float = 0) -> None:
    """안쪽으로 접어 내린 머리. (x, y)는 눈 사이"""
    a.push(rot, (0, 0), (x, y))
    if gape:
        fold(a, [([(-5, 2), (-13, 5 + gape), (-2, 5)], APRI[1])])
    fold(a, [
        ([(-6, -2), (-15.4, 2.6), (-5, 4)], FOX[2]),
        ([(-6, -2), (-15.4, 2.6), (-5, 1)], FOX[3]),
    ])
    fold(a, [
        ([(-6.4, -3), (-1, -6.4), (8, -4), (8, 4), (3, 5.6), (-6, 4)], PINK[2]),
        ([(-6.4, -3), (-1, -6.4), (8, -4), (2, -2.6)], PINK[3]),
        ([(8, -4), (8, 4), (3, 5.6), (4.6, 1)], PINK[1]),
    ])
    stamp_grid(a, 0.6, 0, CRANE[mood], EYE)
    a.pop()


def crane_body(a: Rig, tail: Pt = (45.6, 13), dip: float = 0) -> None:
    """꽁지와 배. 배는 아래로 뾰족한 배 모양이다"""
    d = dip
    fold(a, [
        ([(31, 25 + d), tail, (37, 31 + d)], PINK[1]),
        ([(31, 25 + d), tail, (34, 27 + d)], PINK[2], PINK[3]),
    ])
    fold(a, [
        ([(18, 27 + d), (38, 28 + d), (29, 35 + d)], PINK[1]),
        ([(18, 27 + d), (29, 35 + d), (27, 27 + d)], PINK[2]),
        ([(18, 27 + d), (28, 24 + d), (38, 28 + d)], PINK[3]),
    ])


def sail(a: Rig, tip: Pt, dip: float = 0) -> None:
    """돛처럼 선 날개. 뒷전에 종이의 흰 뒷면이 비어져 나온다"""
    p, q, r = (24, 26 + dip), (34, 28 + dip), (42, 27 + dip)
    m = fold(a, [
        ([q, tip, r], IV[3]),
        ([q, tip, (39, 27 + dip)], APRI[1]),
        ([p, tip, q], APRI[2], APRI[3]),
    ])
    crease(a, q, tip, GLOW, SKIN[1], m)


def neck(a: Rig, base: float, top: Pt, bend: Pt) -> None:
    (x, y), (bx, by) = top, bend
    fold(a, [
        ([(19, base + 1), (27, base), (bx + 2.6, by), (bx - 2, by)], PINK[2]),
        ([(23, base + 1), (27, base), (bx + 2.6, by), (bx + 0.6, by)], PINK[1]),
        ([(bx - 2, by), (bx + 2.6, by), (x + 2, y), (x - 2.4, y + 1)], PINK[3]),
        ([(bx + 0.6, by), (bx + 2.6, by), (x + 2, y), (x, y)], PINK[2]),
    ])


def arm_wing(a: Rig, sh: Pt, elbow: Pt, tip: Pt, wide: float = 4.6) -> None:
    """손처럼 앞으로 접은 날개"""
    (sx, sy), (ex, ey), (tx, ty) = sh, elbow, tip
    fold(a, [
        ([(sx, sy - wide * 0.6), (sx + 1, sy + wide), (ex, ey + 1)], APRI[1]),
        ([(sx, sy - wide * 0.6), (ex, ey + 1), (sx + 0.4, sy + 1)], APRI[2], APRI[3]),
    ])
    vx, vy = tx - ex, ty - ey
    n = math.hypot(vx, vy) or 1
    nx, ny = -vy / n, vx / n
    fold(a, [
        ([(ex - nx * 3.6, ey - ny * 3.6), (ex + nx * 3.6, ey + ny * 3.6), tip], WHITE),
        ([(ex, ey), (ex + nx * 3.6, ey + ny * 3.6), tip], IV[2]),
    ])


def tag_thread(a: Rig, x: float, y: float, sway: float, ln: float = 4) -> None:
    """매달아 두던 실과 구슬"""
    thread(a, [(x, y), (x + sway * 0.4, y + ln * 0.6), (x + sway, y + ln)])
    a.ell(x + sway, y + ln, 1.5, 1.5, [BRASS[2], BRASS[3]], sep=INK, full=True)


# 꺾인 머리, 뒤로 누운 세모 날개, 낮은 꽁지. 목과 꽁지의 높이가 같으면 왕관으로 보인다
TINY = ["........w....", ".hh....ww....", "bhh...wwl....", "..hh..wwl....", "...h.wwwl...t", "...hhwwwl.ttt", "....hhhssst..", "......ss....."]
HUES = (
    (RED[3], RED[2], RED[1]), (BRASS[3], BRASS[2], BRASS[1]), (HEAL[3], HEAL[2], HEAL[1]),
    (BLUE[4], BLUE[3], BLUE[2]), (PUR[4], PUR[3], PUR[2]), (WHITE, IV[3], IV[2]),
)


def tiny(a: Rig, x: float, y: float, hue: int, back: bool = False) -> None:
    lit, mid, dim = HUES[hue]
    rows = [r[::-1] for r in TINY] if back else TINY
    a.cv.grid(round(x) - 6, round(y) - 4, rows,{"h": mid, "w": lit, "l": mid, "s": dim, "t": dim, "b": BRASS[3]})


# 칸마다 여섯 마리의 자리 (x, y, 학보다 뒤인가). 시계 방향으로 돈다. 뒤로 도는 학은 오른쪽을 본다
RING: dict[int, list[tuple[float, float, bool]]] = {
    0: [(8, 6, True), (24, 5, True), (40, 7, True), (40, 38, False), (24, 41, False), (8, 39, False)],
    1: [(16, 5, True), (32, 5, True), (40, 14, True), (36, 41, False), (22, 41, False), (7, 37, False)],
    2: [(7, 5, True), (24, 5, True), (40, 6, True), (40, 34, False), (27, 41, False), (11, 41, False)],
    3: [(23, 6, True), (39, 5, True), (38, 41, False), (22, 39, False), (8, 33, False), (8, 9, True)],
    4: [(7, 5, True), (27, 5, False), (37, 41, False), (22, 41, False), (7, 38, False), (7, 22, True)],
}


def foldcrane(f: int, ring: bool = False) -> Big:
    a = Rig(FW, FH)
    spots = [(x, y, i, back) for i, (x, y, back) in enumerate(RING[f])] if ring else []
    if f in (0, 1) and ring:
        # 도는 학들의 자리를 비우느라 고개와 날개를 낮춘다
        b = f
        sail(a, (45, 19) if b else (42, 13), b)
        crane_body(a, (45.6, 29) if b else (45.6, 23), b)
        neck(a, 28 + b, (18, 18 + b * 2), (24, 16 + b * 2))
        crane_head(a, 16.6, 16 + b * 3, -10 * b, "bliss" if b else "wish")
        arm_wing(a, (25, 28 + b), (13, 31 + b * 2), (11.4, 21 + b * 4))
    elif f in (0, 1):
        b = f
        sail(a, (44, 7) if b else (39, 1.6), b)
        crane_body(a, (45.6, 24) if b else (45.6, 18), b)
        neck(a, 28 + b, (18, 14 + b * 3), (24, 12 + b * 2))
        crane_head(a, 16.6, 11.6 + b * 5, -16 * b, "droop" if b else "hold")
        arm_wing(a, (25, 28 + b), (13, 30 + b * 2), (11.6, 16.6 + b * 7))
        tag_thread(a, 36.4, 31, -2 + 4 * b, 3)
    elif f == 2:
        # 새 색종이의 귀를 접는다
        d = 5 if ring else 0
        sail(a, (43, 3 + d * 2))
        crane_body(a, (45.6, 19 + d))
        neck(a, 28, (24, 10 + d), (30, 11 + d))
        crane_head(a, 22.6, 9.4 + d, -12, "bliss" if ring else "aim")
        m = fold(a, [
            ([(11, 18), (19, 18), (19, 34), (2, 34), (2, 27)], FF[2]),
            ([(2, 27), (2, 34), (19, 34)], FF[1]),
        ])
        crease(a, (19, 18), (2, 34), FF[3], FF[0], m)
        # 접어 넘긴 귀. 흰 뒷면이 보인다
        fold(a, [([(11, 18), (2, 27), (11, 27)], WHITE), ([(2, 27), (11, 27), (8, 23)], IV[2])])
        arm_wing(a, (28, 29), (23, 32), (12, 30), 3.8)
        tag_thread(a, 37, 31, 1, 3)
    elif f == 3:
        # 온몸을 화살로 접었다
        fold(a, [
            ([(8, 21), (46, 6), (41, 21)], PINK[2]),
            ([(8, 21), (46, 6), (43.6, 14)], PINK[3]),
        ])
        fold(a, [
            ([(9, 24), (41, 21), (35, 35)], PINK[1]),
            ([(9, 24), (41, 21), (39, 26)], PINK[2]),
        ])
        fold(a, [
            ([(10, 22), (41, 17), (46, 27), (12, 25)], APRI[1]),
            ([(10, 22), (41, 17), (44, 22)], APRI[2], GLOW),
        ])
        thread(a, [(43, 25), (46, 30), (43, 34)])
        crane_head(a, 17.4, 21, 0, "dash")
    else:
        # 한쪽 날개가 네모난 종이로 다 펴져 버렸다
        a.push(9, (34, 14))
        m = fold(a, [
            ([(24, 4), (43, 4), (43, 25), (24, 25)], WHITE),
            ([(33, 14.5), (43, 4), (43, 25)], IV[3]),
            ([(24, 25), (33, 14.5), (43, 25)], IV[2]),
        ])
        for p, q in (((24, 4), (43, 25)), ((24, 25), (43, 4)), ((33, 4), (33, 25))):
            crease(a, p, q, WHITE, ROSE[2], m)
        fold(a, [([(43, 4), (43, 10), (37, 4)], APRI[2])])
        a.pop()
        crane_body(a, (45.6, 32), 1)
        neck(a, 29, (17, 16), (13, 23))
        crane_head(a, 16.4, 12, 14, "ouch", 3)
        arm_wing(a, (25, 29), (14, 33), (5, 27))
        tag_thread(a, 36, 32, 3, 2.6)
    plug(a, 3)
    a = finish(a, FOOT)
    if ring:
        # 저마다 외곽선을 두른 뒤에 겹친다. 겹치고 두르면 선이 두 겹이 된다
        base = Rig(FW, FH)
        for x, y, i, back in spots:
            if back:
                over(base, lambda c, x=x, y=y, i=i: tiny(c, x, y, i, True))
        base.cv.paste(a.cv, 0, 0)
        a = base
        for x, y, i, back in spots:
            if not back:
                over(a, lambda c, x=x, y=y, i=i: tiny(c, x, y, i))
    if f == 2 and not ring:
        dash(a, [[(3, 16), (5, 19)], [(9, 12), (10, 15)], [(4, 38), (6, 36)]])
    elif f == 3 and not ring:
        dash(a, [[(31, 38), (44, 38)], [(38, 42), (46, 42)], [(26, 4), (34, 3)]])
    elif f == 4 and not ring:
        star(a, 6, 6)
        star(a, 40, 40)
    return a


# ================================================================ 딱지
SLAP = {
    # (왼 눈, 오른 눈)
    "bet": (["kkk.....", "kkkkkk..", "kwwkkkkk", "kwwkkwwk", "kwwkkwwk", ".kwwwwk.", "..kkkk.."],
            [".....kkk", "..kkkkkk", "kkkkkwwk", "kwwkkwwk", "kwwkkwwk", ".kwwwwk.", "..kkkk.."]),
    "wink": (["kkk.....", "kkkkkk..", "kwwkkkkk", "kwwkkwwk", "kwwkkwwk", ".kwwwwk.", "..kkkk.."],
             ["........", "........", "wwwwwwww", "kkkkkkkk", ".kkkkkk.", "........", "........"]),
    "ouch": (["..kkkk..", ".kwwwwk.", "kwwwwwwk", "kwwkkwwk", "kwwkkwwk", ".kwwwwk.", "..kkkk.."],) * 2,
}
GRIN = {
    "bet": ["k...........k", "kkkkkkkkkkkkk", ".kwwkwwkyykk.", "..kwkwwkyyk..", "...kkkkkkk..."],
    "yell": ["kkkkkkkkkkkkk", "kwwkwwkyykwwk", "krrrrrrrrrrrk", ".krrttttrrrk.", "..kkttttkkk..", "....kkkk....."],
    "grit": ["kkkkkkkkkkkkk", "kwwkwwkyykwwk", "kkkkkkkkkkkkk", "kwwkwwkwwkwwk", ".kkkkkkkkkkk."],
    "ouch": ["...kkkkkkk...", "..krrrrrrrk..", ".krrttttrrrk.", ".krttttttrrk.", "..kkkkkkkkk.."],
}
# 뒷면의 얼굴. 앞의 얼굴과 마음이 다르다
REAR = {
    "sleepy": [".iiii.", "iiiiik", "kkkkkk", ".kwkk.", "......", "......", "......", ".kkkk.", "k....k"],
    "peek": [".kkkk.", "kwwwwk", "kkkwwk", "kkkwwk", ".kkkk.", "......", "......", ".kkkk.", "......"],
    "glee": ["......", ".kkkk.", "k....k", "......", "......", "kkkkkk", "kwwwwk", ".kttk.", "..kk.."],
}


def slab(a: Rig, cx: float, cy: float, sx: float, sy: float, mood: str, mouth: str, rear: str, rot: float = 0, thick: float = 9, lift: bool = False) -> None:
    """겹쳐 접은 네모 딱지. sx, sy는 앞면의 반 너비와 반 높이"""
    a.push(rot, (0, 0), (cx, cy))
    t = thick
    # 뒷면. 옆으로 비친 만큼만 보인다
    fold(a, [
        ([(sx - 4, -sy + 3), (sx + t, -sy + 1), (sx + t, sy - 3), (sx - 4, sy - 1)], TEAL[2]),
        ([(sx - 4, -sy + 3), (sx + t, -sy + 1), (sx + 2, 0)], TEAL[3]),
        ([(sx + t, sy - 3), (sx - 4, sy - 1), (sx + 2, 0)], TEAL[1]),
    ])
    # 켜켜이 접힌 신문지
    news = fold(a, [([(sx - 4, -sy + 1.4), (sx + 2.6, -sy + 0.6), (sx + 2.6, sy - 1.4), (sx - 4, sy - 0.4)], IV[2])])
    for y in np.arange(-sy + 3, sy - 2, 3):
        a.line([(sx + 1, y), (sx + 2, y)], IV[0], news)
    c = [(-sx, -sy), (sx, -sy), (sx, sy), (-sx, sy)]
    o = (0.0, 0.0)
    front = fold(a, [
        ([c[0], c[1], o], RED[2]), ([c[1], c[2], o], BLUE[2]), ([c[2], c[3], o], RED[1]), ([c[3], c[0], o], BLUE[3]),
    ])
    # 네 귀가 서로 물려 있다. 겹친 자리마다 빛과 그늘이 붙는다
    crease(a, c[0], o, RED[3], BLUE[1], front)
    crease(a, o, c[2], RED[3], BLUE[1], front)
    crease(a, c[1], o, RED[3], BLUE[1], front)
    crease(a, o, c[3], BLUE[4], RED[0], front)
    a.line([c[0], c[1]], RED[3], front)
    a.line([c[0], c[3]], BLUE[4], front)
    if lift:
        # 들린 귀퉁이로 신문지로 된 뒷면이 보인다
        fold(a, [
            ([(-sx + 10, sy + 1), (-sx - 1, sy - 10), (-sx + 7, sy - 8)], IV[3]),
            ([(-sx + 10, sy + 1), (-sx + 4, sy - 5), (-sx + 7, sy - 8)], IV[1]),
        ])
        # 귀퉁이가 있던 자리는 비운다
        a.cut(a.poly_mask([(-sx - 3, sy - 8), (-sx + 8, sy + 3), (-sx - 3, sy + 3)]))
    le, re = SLAP[mood]
    stamp_grid(a, -sx * 0.56, -sy * 0.06, le, EYE)
    stamp_grid(a, sx * 0.54, -sy * 0.06, re, EYE)
    stamp_grid(a, 0, sy * 0.68, GRIN[mouth], EYE)
    if t > 5:
        stamp_grid(a, sx + t * 0.5 + 1.8, -1, REAR[rear], EYE)
    a.pop()


def strip_arm(a: Rig, pts: Sequence[Pt], c: Ramp, w: float = 2.8) -> None:
    """종이띠를 꺾어 접은 팔다리. 마디마다 빛깔이 갈린다"""
    for i, (p, q) in enumerate(zip(pts, pts[1:])):
        n = math.hypot(q[0] - p[0], q[1] - p[1]) or 1
        nx, ny = -(q[1] - p[1]) / n * w, (q[0] - p[0]) / n * w
        fold(a, [
            ([(p[0] + nx, p[1] + ny), (q[0] + nx, q[1] + ny), (q[0] - nx, q[1] - ny), (p[0] - nx, p[1] - ny)], c[1]),
            ([p, q, (q[0] - nx, q[1] - ny), (p[0] - nx, p[1] - ny)], c[2 if i % 2 == 0 else 0]),
        ])


def fist(a: Rig, x: float, y: float, r: float, rot: float = 0) -> None:
    """네모로 접은 주먹"""
    a.push(rot, (0, 0), (x, y))
    m = fold(a, [
        ([(-r, -r), (r, -r), (r, r), (-r, r)], IV[2]),
        ([(-r, -r), (r, -r), (-r, r)], IV[3]),
    ])
    crease(a, (r, -r), (-r, r), WHITE, IV[1], m)
    a.pop()


def shoe(a: Rig, x: float, y: float = 44, w: float = 5) -> None:
    fold(a, [
        ([(x - w - 2, y), (x - w + 1, y - 4), (x + w, y - 4), (x + w, y)], BRASS[1]),
        ([(x - w + 1, y - 4), (x + w, y - 4), (x + 1, y - 1)], BRASS[3]),
        ([(x - w - 2, y), (x - w + 1, y - 4), (x + 1, y - 1)], BRASS[2]),
    ])


ARM = [RED[1], RED[2], RED[3]]
LEG = [BLUE[1], BLUE[2], BLUE[3]]


def ddakji(f: int) -> Big:
    a = Rig(FW, FH)
    if f in (0, 1):
        b = f
        for x in (15, 30):
            strip_arm(a, [(x, 34), (x, 42)], LEG, 3.4)
            shoe(a, x)
        slab(a, 21, 22 + b, 13.8, 13.4 - b, "wink" if b else "bet", "bet", "peek" if b else "sleepy")
        strip_arm(a, [(33, 32 + b), (41, 33 + b), (41, 36 + b)], ARM)
        fist(a, 41, 37 + b, 3)
        strip_arm(a, [(12, 31 + b), (7, 35), (5, 32 - b * 2)], ARM)
        fist(a, 5, 30.6 - b * 3, 3.4, -14 * b)
    elif f == 2:
        # 두 팔로 바닥을 짚고 납작 낮춘다
        for x in (15, 33):
            shoe(a, x)
        strip_arm(a, [(37, 29), (44, 33), (42, 40)], LEG)
        fist(a, 42, 41, 3)
        slab(a, 23, 29.4, 15.4, 9.6, "bet", "grit", "peek", 0, 7)
        strip_arm(a, [(11, 31), (5, 32), (6, 39)], ARM)
        fist(a, 6, 41, 3.4)
    elif f == 3:
        # 몸째 내려친다
        strip_arm(a, [(37, 15), (43, 10), (41, 5)], ARM)
        fist(a, 41, 5, 3)
        strip_arm(a, [(33, 32), (42, 34)], LEG, 3.2)
        strip_arm(a, [(28, 36), (38, 41)], LEG, 3.2)
        fold(a, [([(41, 30), (46, 32), (45, 39), (41, 38)], BRASS[2]), ([(41, 30), (46, 32), (43, 34)], BRASS[3])])
        fold(a, [([(36, 38), (42, 40), (41, 44), (35, 44)], BRASS[1]), ([(36, 38), (42, 40), (38, 41)], BRASS[3])])
        slab(a, 22, 25.6, 13.6, 13.6, "bet", "yell", "glee", -24, 7)
        strip_arm(a, [(12, 22), (6, 19), (5, 26)], ARM)
        fist(a, 5.4, 27, 3.4, 10)
    else:
        # 한쪽 귀가 들려 넘어갈락 말락 한다
        strip_arm(a, [(39, 20), (44, 14), (42, 8)], LEG)
        fist(a, 42, 8, 3, 20)
        strip_arm(a, [(18, 34), (14, 41)], LEG, 3.2)
        fold(a, [([(8, 38), (14, 35.4), (17, 40), (10, 43)], BRASS[1]), ([(8, 38), (14, 35.4), (12, 40)], BRASS[3])])
        strip_arm(a, [(33, 34), (34, 42)], LEG, 3.4)
        shoe(a, 34)
        slab(a, 23, 22.4, 13.6, 13.4, "ouch", "ouch", "glee", 15, 8, True)
        strip_arm(a, [(11, 17), (5, 15), (5, 9)], ARM)
        fist(a, 5.4, 7.4, 3, 20)
    plug(a, 3)
    a = finish(a, FOOT)
    if f == 2:
        dash(a, [[(8, 18), (10, 21)], [(20, 13), (20, 16)], [(33, 15), (32, 18)]])
    elif f == 3:
        dash(a, [arc(16, 30, 14, 14, 150, 200), arc(18, 24, 21, 21, 100, 130)])
        dash(a, [[(1, 44), (6, 44)], [(3, 41), (8, 42)], [(16, 44), (24, 44)]], IV[2])
    elif f == 4:
        star(a, 13, 4)
        star(a, 44, 27)
        dash(a, [arc(12, 34, 10, 10, 160, 215)])
    return a


# ================================================================ 종이개구리
FROG = [HEAL[0], HEAL[1], HEAL[2], HEAL[3]]
YEL = [BRASS[1], BRASS[2], BRASS[3], FIRE[4]]
FROG_EYE = {
    "look": [".kkkkk.", "kwwwwwk", "kkkwwwk", "kkkwwwk", "kwwwwwk", ".kkkkk."],
    "blink": [".......", ".......", "k.....k", "kkkkkkk", ".kkkkk.", "......."],
    "strain": ["kk.....", "kkkkk..", "kwwkkkk", "kkkwwwk", "kkkwwwk", ".kkkkk."],
    "wild": [".kkkkk.", "kwwwwwk", "kwkkwwk", "kwkkwwk", "kwwwwwk", ".kkkkk."],
    "dizzy": [".kkkkk.", "kwkwkwk", "kwwkwwk", "kwkwkwk", "kwwwwwk", ".kkkkk."],
}


def frog_eye(a: Rig, x: float, y: float, mood: str, far: bool = False) -> None:
    """머리 위로 세워 접은 네모난 눈두덩"""
    lit, mid, dim = (FROG[2], FROG[1], FROG[0]) if far else (FROG[3], FROG[2], FROG[1])
    fold(a, [
        ([(x - 5, y + 5), (x - 4.6, y - 3), (x - 0.4, y - 5.4), (x + 5, y - 3.4), (x + 5, y + 5)], mid),
        ([(x - 4.6, y - 3), (x - 0.4, y - 5.4), (x + 5, y - 3.4), (x, y - 2)], lit),
        ([(x + 5, y - 3.4), (x + 5, y + 5), (x + 2.6, y + 5), (x + 3.4, y - 1)], dim),
    ])
    stamp_grid(a, x, y + 1, FROG_EYE[mood], EYE)


def frog_front(a: Rig, gape: float = 0) -> None:
    """앞몸. 넓적한 세모 머리에서 등까지. 원점은 허리"""
    if gape:
        fold(a, [
            ([(-22, 1), (-6, -3), (-3, 5), (-20, 5 + gape)], RED[0]),
            ([(-21, 4 + gape), (-3, 4), (-1, 8), (-15, 9 + gape)], YEL[2]),
            ([(-18, 7 + gape), (-1, 8), (-15, 9 + gape)], YEL[1]),
        ])
        fold(a, [([(-18, 4 + gape * 0.6), (-8, 1), (-8, 5)], ROSE[2])], None)
    m = fold(a, [
        ([(-22, 0), (-19, -5), (-11, -9), (2, -6), (4, 6), (-12, 6)] if not gape else [(-22, 0), (-19, -5), (-11, -9), (2, -6), (4, 6), (-8, 2)], FROG[2]),
        ([(-22, 0), (-19, -5), (-11, -9), (-2, -4)], FROG[3]),
        ([(-11, -9), (2, -6), (-2, -4)], FROG[2]),
        ([(2, -6), (4, 6), (-2, 5), (-2, -4)], FROG[1]),
    ])
    crease(a, (-2, -4), (-2, 6), FROG[3], FROG[0], m)
    if not gape:
        # 접힌 턱. 노란 뒷면이 보이고 입꼬리가 올라간다
        fold(a, [([(-22, 1), (-5, 2), (-4, 7), (-15, 7)], YEL[2]), ([(-15, 7), (-4, 7), (-5, 4)], YEL[1])], None)
        a.line([(-22, 1), (-6, 2), (-4, -1)], INK)
        a.line([(-22, 1), (-15, 7)], INK)
    a.px([(-19, -2), (-16, -3)], FROG[0])
    a.px([(-7, 0), (-6, 0), (-7, -1)] if not gape else [], ROSE[2])


def frog_rump(a: Rig, press: float = 0, tuck: float = 0) -> None:
    """겹쳐 접은 네모난 엉덩이. 원점은 허리. press만큼 아래로 눌리고, 주름은 tuck만큼 안으로 접힌다"""
    q, u = press, tuck
    # 용수철 노릇을 하는 주름
    fold(a, [
        ([(0, 4), (16 - u, 7), (15 - u, 10 - q * 0.6), (1, 9 - q * 0.6)], YEL[1]),
        ([(1, 9 - q * 0.6), (15 - u, 10 - q * 0.6), (17 - u, 13 - q), (0, 13 - q)], YEL[2]),
    ])
    m = fold(a, [
        ([(-1, -6 + q), (13, -5 + q), (18, 6 + q * 0.3), (0, 7 + q * 0.3)], FROG[2]),
        ([(-1, -6 + q), (13, -5 + q), (6, 0 + q)], FROG[3]),
        ([(13, -5 + q), (18, 6 + q * 0.3), (6, 0 + q)], FROG[1]),
    ])
    # 하도 눌러서 반질반질하다
    a.line([(5, -3 + q), (9, -3 + q)], WHITE, m)
    a.line([(4, -2 + q), (7, -2 + q)], WHITE, m)
    a.px([(11, -2 + q)], WHITE)


def frog_leg(a: Rig, root: tuple[Pt, Pt], tip: Pt, far: bool = False) -> None:
    (x0, y0), (x1, y1) = root
    fold(a, [
        ([root[0], root[1], tip], FROG[0] if far else FROG[1]),
        ([root[0], ((x0 + x1) / 2, (y0 + y1) / 2), tip], FROG[1] if far else FROG[2], None if far else FROG[3]),
    ][: 1 if far else 2])


def foldfrog(f: int) -> Big:
    a = Rig(FW, FH)
    if f in (0, 1):
        b = f
        y = 32 + b * 1.6
        frog_leg(a, ((14, y), (22, y + 3)), (4, 43.6), True)
        frog_eye(a, 13.6, y - 9, "blink" if b else "look", True)
        a.push(0, (0, 0), (27, y))
        frog_rump(a, b * 1.4)
        frog_front(a)
        a.pop()
        frog_leg(a, ((30, y + 6), (41, y + 6)), (46, 44))
        frog_leg(a, ((15, y + 3), (27, y + 5)), (11, 44.4))
        frog_eye(a, 21.6, y - 9 + b * 0.4, "blink" if b else "look")
    elif f == 2:
        # 엉덩이가 눌려 앞이 번쩍 들린다
        frog_leg(a, ((13, 27), (20, 34)), (4, 42), True)
        a.push(20, (0, 0), (27, 35))
        frog_eye(a, -13, -10, "strain", True)
        a.pop()
        a.push(8, (0, 0), (27, 35))
        frog_rump(a, 5)
        a.pop()
        a.push(20, (0, 0), (27, 35))
        frog_front(a)
        a.pop()
        frog_leg(a, ((30, 40), (41, 41)), (46, 44.4))
        frog_leg(a, ((17, 33), (27, 38)), (14, 44.4))
        a.push(20, (0, 0), (27, 35))
        frog_eye(a, -5, -10, "strain")
        a.pop()
    elif f == 3:
        # 앞으로 크게 덮친다
        a.push(-16, (0, 0), (28, 21))
        frog_leg(a, ((-10, 2), (-3, 5)), (-19, 17), True)
        frog_eye(a, -13, -9, "wild", True)
        frog_leg(a, ((8, 4), (14, 8)), (19, 19), True)
        frog_rump(a, -1, 5)
        frog_front(a, 5)
        frog_leg(a, ((4, 6), (14, 9)), (9, 22))
        frog_leg(a, ((-8, 5), (2, 7)), (-9, 19))
        frog_eye(a, -4, -9, "wild")
        a.pop()
    else:
        # 뒤가 다 펴져 네모난 종이로 돌아갔다
        a.push(4, (32, 32))
        m = fold(a, [
            ([(19, 21), (44, 21), (44, 43), (19, 43)], FROG[2]),
            ([(19, 21), (44, 21), (31, 32)], FROG[3]),
            ([(44, 21), (44, 43), (31, 32)], FROG[1]),
        ])
        for p, q in (((19, 21), (44, 43)), ((19, 43), (44, 21)), ((31, 21), (31, 43))):
            crease(a, p, q, FROG[3], FROG[0], m)
        fold(a, [([(44, 21), (44, 29), (36, 21)], YEL[2]), ([(44, 29), (36, 21), (39, 26)], YEL[1])])
        a.pop()
        frog_eye(a, 11, 26, "dizzy", True)
        a.push(6, (0, 0), (27, 36))
        frog_front(a, 3)
        a.pop()
        frog_leg(a, ((15, 38), (26, 40)), (9, 44.4))
        frog_eye(a, 20, 26, "dizzy")
    plug(a, 3)
    a = finish(a, FOOT)
    if f == 2:
        dash(a, [[(34, 22), (34, 27)], [(39, 20), (39, 28)], [(44, 22), (44, 27)]])
    elif f == 3:
        dash(a, [[(46, 34), (46, 39)], [(42, 39), (42, 44)], [(36, 40), (36, 43)]])
        dash(a, [[(2, 40), (5, 37)], [(3, 33), (6, 32)]], BRASS[3])
    elif f == 4:
        star(a, 5, 16)
        star(a, 28, 14)
    return a


# ================================================================ 실 전화기
CALL = {
    "ask": ([".kkkk.", "kkkwwk", "kkkwwk", "kwwwwk", "kwwwwk", ".kkkk."],) * 2,
    "wait": (["......", "......", "k...k.", "kk.kk.", ".kkk..", "......"],) * 2,
    "brace": (["kk....", "kkkk..", "kwkkkk", "kkkwwk", ".kkkk.", "......"], ["....kk", "..kkkk", "kkkkwk", "kkkwwk", ".kkkk.", "......"]),
    "yell": (["kk....", ".kkk..", "...kk.", ".kkk..", "kk....", "......"], ["...kk.", ".kkk..", "kk....", ".kkk..", "...kk.", "......"]),
    "ouch": ([".kkkk.", "kwwwwk", "kwkkwk", "kwkkwk", "kwwwwk", ".kkkk."],) * 2,
}
CUP = [IV[1], IV[2], IV[3], WHITE]
SCARF = [RED[1], RED[2], RED[3]]
DRESS = [PUR[1], PUR[2], PUR[3]]


def cup(a: Rig, x: float, y: float, rot: float, r0: float, r1: float, ln: float, inside: str = "") -> np.ndarray:
    """눕힌 종이컵. (x, y)는 입구 가운데이고 바닥은 오른쪽이다. inside를 적으면 입이 된다"""
    a.push(rot, (0, 0), (x, y))
    k = r1 / r0
    ys = (-1, -0.42, 0.2, 0.66, 1)
    m = fold(a, [
        ([(0, r0 * u), (ln, r0 * k * u), (ln, r0 * k * v), (0, r0 * v)], c)
        for u, v, c in zip(ys, ys[1:], (WHITE, WHITE, IV[3], IV[2]))
    ])
    # 바닥 쪽은 푸르게 찍고 가는 줄을 둘렀다. 무늬가 없으면 확성기로 보인다
    strip = lambda u, v: a.poly_mask([(ln * u, -r0 * 1.1), (ln * v, -r0 * 1.1), (ln * v, r0 * 1.1), (ln * u, r0 * 1.1)]) & m
    lower = a.poly_mask([(0, r0 * 0.2), (ln, r0 * k * 0.2), (ln, r0), (0, r0)])
    paint(a, strip(0.78, 1), BLUE[4])
    paint(a, strip(0.78, 1) & lower, BLUE[3])
    a.line([(ln * 0.7, -r0), (ln * 0.7, r0)], BLUE[3], m)
    if inside:
        # 입술연지를 바른 입구. 흰 테만 두면 귀로 보인다
        w = r0 * 0.36
        a.ell(0, 0, w + 2, r0 + 1.4, [CUP[1], CUP[2], CUP[3]], sep=INK, full=True)
        a.ell(-0.4, 0, w + 0.6, r0 - 0.2, [RED[2], RED[3]])
        a.ell(0, 0, w - 1, r0 - 2, [RED[0]])
        a.ell(0.2, r0 * (0.42 if inside == "yell" else 0.46), w - 1.8, r0 * 0.32, [ROSE[1], ROSE[2]])
    else:
        # 귀에 댄 컵은 말아 접은 테만 옆으로 보인다
        a.limb([(0, -r0 - 0.4), (0, r0 + 0.4)], [1.3, 1.3], [CUP[1], CUP[3]], sep=INK, full=True)
    a.pop()
    return m


def kerchief(a: Rig, x: float, y: float, rot: float = 0, flap: float = 0) -> None:
    """컵 위에 얹어 묶은 세모 머릿수건. (x, y)는 컵과 닿는 가운데"""
    a.push(rot, (0, 0), (x, y))
    # 뒤로 묶은 매듭 자락
    fold(a, [([(4, 0), (11, -5 - flap), (11, 0.6 - flap)], SCARF[0]), ([(4, 0), (11, -5 - flap), (8.6, -1.6 - flap)], SCARF[2])])
    # 낮고 각지게 접는다. 둥글고 높으면 안전모로, 노라면 머리털로 보인다
    m = fold(a, [
        ([(-7, 1.6), (-4.6, -3.6), (5, -3), (7, 2.4)], SCARF[1]),
        ([(-7, 1.6), (-4.6, -3.6), (5, -3), (0, -0.6)], SCARF[2]),
    ])
    a.line([(-7, 1.4), (7, 2.2)], SCARF[0], m)
    a.px([(-4, -1), (-1, -2), (2, -1), (0, 0), (4, 0), (5, -2)], WHITE)
    a.pop()


def frock(a: Rig, x: float, y: float, w: float, h: float, lean: float = 0) -> None:
    """종이옷과 앞치마. (x, y)는 목"""
    fold(a, [
        ([(x - w * 0.5, y), (x + w * 0.5, y), (x + w + lean, y + h), (x - w + lean, y + h)], DRESS[1]),
        ([(x + w * 0.2, y), (x + w * 0.5, y), (x + w + lean, y + h), (x + w * 0.4 + lean, y + h)], DRESS[0]),
    ])
    m = fold(a, [
        ([(x - w * 0.42, y + 1), (x + w * 0.2, y + 1), (x + w * 0.36 + lean, y + h - 2), (x - w * 0.86 + lean, y + h - 2)], IV[3]),
        ([(x - w * 0.05, y + 1), (x + w * 0.2, y + 1), (x + w * 0.36 + lean, y + h - 2), (x - w * 0.1 + lean, y + h - 2)], IV[2]),
    ])
    a.line([(x - w * 0.5 + lean, y + h * 0.55), (x + w * 0.2 + lean, y + h * 0.55)], RED[2], m)
    a.px([(x - w * 0.4 + lean, y + h * 0.55 + 1), (x + w * 0.1 + lean, y + h * 0.55 + 1)], RED[2])


def pointy(a: Rig, x: float, y: float = 44.4) -> None:
    fold(a, [([(x - 5, y), (x + 1, y - 4), (x + 4, y)], RED[2]), ([(x + 1, y - 4), (x + 4, y), (x, y)], RED[1])])


def cupphone(f: int) -> Big:
    a = Rig(FW, FH)
    HAND = [DRESS[0], DRESS[1], DRESS[2]]

    def eyes(x: float, y: float, mood: str, gap: float = 7.4) -> None:
        for i, rows in enumerate(CALL[mood]):
            stamp_grid(a, x + i * gap, y, rows, EYE)

    if f in (0, 1):
        b = f
        pointy(a, 16)
        pointy(a, 28)
        frock(a, 22, 31 + b, 9, 9 - b)
        cup(a, 8.2, 22.4 + b, 3, 10, 7.4, 21, "talk")
        # 실이 두 컵의 바닥을 잇는 것이 보여야 전화기로 읽힌다
        thread(a, [(29, 24 + b), (34, 30 + b * 2), (41, 31 + b * 3), (45, 23 + b), (44, 12 + b), (38, 9 + b)])
        eyes(16, 21.8 + b, "wait" if b else "ask", 6)
        kerchief(a, 17, 12.4 + b, 4, b * 2)
        cup(a, 31, 16.4 + b, -46, 5.4, 3.8, 8.6)
        strip_arm(a, [(28, 34 + b), (38, 35 + b), (38.6, 22 + b)], HAND, 2)
        a.ell(38, 19 + b, 2.4, 2.2, [IV[2], WHITE], sep=INK, full=True)
        strip_arm(a, [(16, 34 + b), (9, 37 - b)], HAND, 2)
        a.ell(8, 37.6 - b, 2.2, 2, [IV[2], WHITE], sep=INK, full=True)
    elif f == 2:
        # 실을 힘껏 당겨 팽팽하게 한다
        pointy(a, 14)
        pointy(a, 26)
        frock(a, 19, 32, 9, 8, 1)
        cup(a, 7.4, 23.6, 8, 9.4, 6.4, 19, "talk")
        eyes(16.4, 23.4, "brace", 6.4)
        kerchief(a, 17, 14.6, 10)
        thread(a, [(27, 26), (39, 21)])
        cup(a, 45, 18.4, 155, 5.4, 3.6, 8)
        strip_arm(a, [(24, 35), (35, 34), (42, 26)], HAND, 2)
        a.ell(42.6, 24.6, 2.4, 2.2, [IV[2], WHITE], sep=INK, full=True)
        strip_arm(a, [(14, 35), (7, 38)], HAND, 2)
        a.ell(6, 38.4, 2.2, 2, [IV[2], WHITE], sep=INK, full=True)
    elif f == 3:
        pointy(a, 24)
        pointy(a, 38)
        frock(a, 31, 31, 9.6, 9, 1)
        cup(a, 16, 21, -3, 13.4, 7.4, 20, "yell")
        thread(a, [(36, 20), (40, 27), (45, 24), (44.6, 14), (42, 8)])
        eyes(23.6, 19.8, "yell", 6.4)
        kerchief(a, 25.4, 9.4, 8, 1)
        cup(a, 36.6, 12.4, -46, 5, 3.6, 8)
        strip_arm(a, [(37, 33), (44, 30), (43, 19)], HAND, 2)
        a.ell(42.6, 16.4, 2.4, 2.2, [IV[2], WHITE], sep=INK, full=True)
        strip_arm(a, [(27, 35), (19, 39)], HAND, 2)
        a.ell(18, 39.4, 2.2, 2, [IV[2], WHITE], sep=INK, full=True)
    else:
        # 실에 제 몸이 감겼다
        pointy(a, 17)
        pointy(a, 29)
        frock(a, 23, 31, 9.6, 9)
        cup(a, 10, 23, 6, 9.4, 7.2, 20, "talk")
        eyes(19, 23, "ouch", 7)
        # 귀에 댔던 컵이 머리에 얹혔다
        cup(a, 22.6, 15, -98, 7, 4.6, 10)
        for pts in ([(12, 37), (22, 40), (33, 35)], [(13, 32), (23, 35), (33, 30)]):
            thread(a, pts)
        thread(a, [(33, 35), (41, 34), (43, 25), (37, 22), (35, 28), (41, 33), (44.6, 40)])
        thread(a, [(20, 5), (28, 3), (36, 9), (37, 22)])
    plug(a, 3)
    a = finish(a, FOOT)
    if f == 2:
        dash(a, [[(30, 20), (31, 22)], [(33, 18), (34, 20)], [(33, 27), (34, 29)], [(30, 29), (31, 31)]])
    elif f == 3:
        dash(a, [arc(13, 22, 9, 12, 118, 242), arc(12, 22, 11, 17, 130, 230)], BRASS[3])
        dash(a, [[(1, 8), (4, 10)], [(1, 37), (4, 35)]])
    elif f == 4:
        star(a, 6, 9)
        star(a, 43, 9)
    return a


# ================================================================ 종이 호랑이
ORA = [FOX[0], FOX[1], FOX[2], FOX[3]]
SHADE = [LACQ[1], FOX[0], FOX[1], FOX[2]]  # 먼 쪽 다리
CREAM = [IV[1], IV[2], IV[3], WHITE]
WAX = [HAIR[0], HAIR[1], HAIR[2]]
TAPE = [PAPER[1], PAPER[2], PAPER[3]]
FUR = [IV[1], IV[2], IV[3], WHITE]
COLS = [["idle", "breathe", "ready", "strike", "cast", "hurt"], ["idle", "breathe", "cast", "hurt"], ["idle", "breathe", "hurt"]]


@dataclass(frozen=True)
class Limb:
    hip: Pt
    knee: Pt
    foot: Pt
    claw: float | None = None  # 앞발을 편 방향. None이면 바닥을 딛는다


@dataclass(frozen=True)
class Paper:
    """종이 호랑이의 한 자세"""

    head: Pt
    nf: Limb
    ff: Limb
    nh: Limb
    fh: Limb
    tail: tuple[Pt, ...]
    crane: tuple[float, float, float]
    tilt: float = 0
    mouth: str = "shut"
    stiff: float = 1  # 갈기가 곤두선 정도
    reach: float = 1  # 갈기 길이
    seat: float = 0  # 갈기의 흔들림
    v: tuple[tuple[str, Pt], ...] = ()  # 몸통 꼭짓점을 옮긴 것
    limp: bool = False


BODY: dict[str, Pt] = {
    "neck": (58, 56), "with": (90, 47), "rump": (126, 46), "back": (141, 60), "hock": (139, 88), "bel1": (120, 103), "bel0": (72, 107),
    "chest": (54, 94), "m1": (92, 62), "m2": (124, 61), "n1": (90, 97), "n2": (118, 94),
}


def crayon(a: Rig, pts: Sequence[Pt], w: float, seed: int, clip: np.ndarray) -> None:
    """크레파스로 문지른 줄무늬. 결이 비고 끝이 삐져나간다"""
    rng = np.random.default_rng(seed)
    px = np.array(a.cv.im)
    ok = clip & ~(px == rgba(INK)).all(-1)
    m = a.wedge(pts, w, w * 0.45) & ok
    # 문지른 결은 비스듬한 짧은 틈으로만 남긴다. 점으로 흩으면 때처럼 보인다
    lane, step = (a.xx + a.yy).astype(int), (a.xx - a.yy).astype(int) // 5
    grain = (lane % 6 == seed % 6) & (step % 2 == 0)
    paint(a, m & ~grain, WAX[0])
    paint(a, m & (lane % 6 == (seed + 3) % 6) & (step % 2 == 1), WAX[1])
    # 덧칠하다 삐져나간 획
    s = spline(pts, 10)
    n = len(s)
    zig = []
    for i in range(0, n, 3):
        q, r = s[i], s[min(n - 1, i + 2)]
        d = math.hypot(*(r - q)) or 1
        nx, ny = -(r[1] - q[1]) / d, (r[0] - q[0]) / d
        k = (1 if len(zig) % 2 else -1) * (w * (1 - 0.45 * i / n) + rng.uniform(0.2, 1.6))
        zig.append((q[0] + nx * k, q[1] + ny * k))
    a.line(zig, WAX[0], ok)


def tape(a: Rig, p: Pt, q: Pt, w: float = 3) -> None:
    """이음매에 붙인 테이프. 끝이 톱니로 뜯겼다"""
    n = math.hypot(q[0] - p[0], q[1] - p[1])
    ux, uy = (q[0] - p[0]) / n, (q[1] - p[1]) / n
    at = lambda u, v: (p[0] + ux * u - uy * v, p[1] + uy * u + ux * v)
    m = a.poly_mask([at(0, -w), at(n, -w), at(n, w), at(0, w)])
    under = np.array(a.cv.im)
    dark = under[:, :, :3].astype(int).sum(-1) < 260
    a._sep(m, TAPE[0], True)
    paint(a, m, TAPE[2])
    # 밑의 줄무늬가 뿌옇게 비친다
    paint(a, m & dark, TAPE[0])
    a.line([at(0, w), at(n, w)], TAPE[1], m)
    for u in (0, n):
        for k in np.arange(-w, w + 0.5, 2):
            a.px([at(u, k)], TAPE[0])
    a.line([at(n * 0.62, -w + 1), at(n * 0.62 - 2, w - 1)], WHITE, m)


def glue(a: Rig, x: float, y: float, ln: float = 5) -> None:
    """이음매에서 흘러 굳은 풀"""
    a.limb([(x, y), (x + 0.4, y + ln)], [1.5, 1.9], [IV[2], IV[3], WHITE])
    a.px([(x - 3, y), (x - 2, y), (x + 2, y), (x + 3, y - 1)], IV[3])


def split(p: Pt, q: Pt, w0: float, w1: float) -> tuple[list[Pt], list[Pt]]:
    """길게 반으로 접은 띠의 밝은 쪽과 어두운 쪽"""
    n = math.hypot(q[0] - p[0], q[1] - p[1]) or 1
    nx, ny = -(q[1] - p[1]) / n, (q[0] - p[0]) / n
    if nx > 0:
        nx, ny = -nx, -ny
    lit = [p, q, (q[0] + nx * w1, q[1] + ny * w1), (p[0] + nx * w0, p[1] + ny * w0)]
    dim = [p, q, (q[0] - nx * w1, q[1] - ny * w1), (p[0] - nx * w0, p[1] - ny * w0)]
    return lit, dim


def paper_paw(a: Rig, x: float, y: float, r: Ramp, k: float = 1) -> None:
    """상자처럼 접은 발. y는 발바닥"""
    q = lambda *ps: [(x + u * k, y + v * k) for u, v in ps]
    m = fold(a, [
        (q((-14, 0), (-13, -7), (-4, -13), (10, -12), (12, 0)), r[2]),
        (q((-13, -7), (-4, -13), (10, -12), (3, -7)), r[3]),
        (q((3, -7), (10, -12), (12, 0), (4, 0)), r[1]),
    ])
    for u in (-7.6, -1.6):
        a.line(q((u, -6), (u, 0)), r[0], m)
    for u in (-14, -8, -2):
        fold(a, [(q((u, -3), (u + 4, -3), (u + 0.6, 1.6)), CREAM[3]), (q((u + 3, -3), (u + 4, -3), (u + 0.6, 1.6)), CREAM[1])])


def swat(a: Rig, x: float, y: float, deg: float, r: Ramp) -> None:
    """덮치는 앞발. 오려 붙인 발톱을 모두 세운다"""
    for t in (-48, -16, 16, 48):
        b, tip = polar((x, y), deg + t, 13), polar((x, y), deg + t * 0.8, 25)
        l, h = polar(b, deg + t + 90, 3.4), polar(b, deg + t - 90, 3.4)
        fold(a, [([l, h, tip], CREAM[3]), ([b, h if h[1] > l[1] else l, tip], CREAM[1])])
    ring = [polar((x, y), deg + t, d) for t, d in ((-100, 13), (-62, 16), (-32, 14.4), (0, 17), (32, 14.4), (62, 16), (100, 13), (180, 12))]
    m = fold(a, [(ring, r[2]), ([ring[0], ring[1], ring[2], ring[3], (x, y)], r[3] if deg > 180 else r[1]), ([ring[6], ring[7], (x, y)], r[1])])
    # 색종이로 오려 붙인 발바닥
    pad = a.poly_mask([polar((x, y), deg + t, 6.4) for t in (-120, -50, 0, 50, 120, 180)])
    a._sep(pad & m, r[0], True)
    paint(a, pad, ROSE[1])
    for t in (-52, -17, 17, 52):
        c = polar((x, y), deg + t, 11.4)
        a.ell(*c, 2.3, 2.3, [ROSE[1], ROSE[2]], sep=r[0], full=True)


def paper_leg(a: Rig, g: Limb, far: bool, seed: int, limp: bool = False) -> None:
    r = SHADE if far else ORA
    k = 0.88 if far else 1
    for i, (p, q, w0, w1) in enumerate(((g.hip, g.knee, 12 * k, 10 * k), (g.knee, g.foot, 9.4 * k, 8 * k))):
        lit, dim = split(p, q, w0, w1)
        m = fold(a, [(dim, r[1]), (lit, r[2 if i == 0 or limp else 3 if not far else 2])])
        n = math.hypot(q[0] - p[0], q[1] - p[1]) or 1
        nx, ny = -(q[1] - p[1]) / n, (q[0] - p[0]) / n
        for j, t in enumerate((0.35, 0.8)):
            c = (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
            s = 1 if (i + j) % 2 else -1
            crayon(a, [(c[0] + nx * w0 * s, c[1] + ny * w0 * s), (c[0] + nx * w0 * 0.3 * s, c[1] + ny * w0 * 0.3 * s + 1.6), (c[0] - nx * w0 * 0.5 * s, c[1] - ny * w0 * 0.5 * s)], 1.6 if far else 2, seed + i * 2 + j, m)
    if g.claw is None:
        paper_paw(a, g.foot[0] - 1, KFOOT - 1, r, k)
    else:
        swat(a, *g.foot, g.claw, r)


def haunch(a: Rig, x: float, y: float, seed: int, limp: bool = False) -> None:
    """여섯모로 접은 넓적다리"""
    d = 3 if limp else 0
    c = (x, y + d)
    p = [(x - 13, y - 16 + d), (x + 8, y - 21 + d), (x + 19, y - 6 + d), (x + 15, y + 16), (x - 6, y + 20), (x - 17, y + 3 + d)]
    m = fold(a, [([p[i], p[(i + 1) % 6], c], ORA[t]) for i, t in enumerate((3, 2, 1, 1, 1, 2))])
    crease(a, p[1], c, ORA[3], ORA[0], m)
    crease(a, c, p[4], ORA[2], ORA[0], m)
    for i, (t, ln) in enumerate(((68, 13), (38, 15), (8, 15), (-22, 13))):
        o = polar(c, t, 21)
        crayon(a, [o, polar(o, t + 186, ln * 0.55), polar(o, t + 198, ln)], 2.4, seed + i, m)


def trunk(a: Rig, d: Paper) -> np.ndarray:
    v = {**BODY, **dict(d.v)}
    q = lambda *n: [v[i] for i in n]
    m = fold(a, [
        (q("chest", "neck", "m1", "n1", "bel0"), ORA[2]),
        (q("m1", "m2", "n2", "n1"), ORA[2] if d.limp else ORA[1]),
        (q("m2", "back", "hock", "n2"), ORA[1]),
        (q("neck", "with", "rump", "m2", "m1"), ORA[3]),
        (q("rump", "back", "m2"), ORA[2]),
        (q("bel0", "n1", "n2", "bel1"), CREAM[1]),
        (q("n1", "n2", "bel1"), CREAM[2]),
    ])
    crease(a, v["m1"], v["n1"], ORA[3], ORA[0], m)
    crease(a, v["m1"], v["m2"], CREAM[2], ORA[1], m)
    if d.limp:
        # 힘이 빠져 옆구리가 주름졌다
        for p, q in (((96, 78), (106, 104)), ((106, 78), (100, 90)), ((66, 78), (78, 104))):
            crease(a, p, q, ORA[3], ORA[0], m)
    mix =lambda p, q, t: (v[p][0] + (v[q][0] - v[p][0]) * t, v[p][1] + (v[q][1] - v[p][1]) * t)
    for i, (t, ln) in enumerate(((0.12, 0.62), (0.42, 0.9), (0.74, 0.66))):
        o = mix("with", "rump", t)
        e = mix("n1", "n2", t)
        crayon(a, [(o[0], o[1] - 1), (o[0] - 3, o[1] + 14), (o[0] + (e[0] - o[0]) * ln - 2, o[1] + (e[1] - o[1]) * ln)], 3.2, 40 + i, m)
    # 배까지 삐져나간 획
    o = mix("n1", "n2", 0.35)
    crayon(a, [(o[0] + 6, o[1] - 12), (o[0] + 4, o[1] - 2), (o[0] + 6, o[1] + 6)], 1.8, 47, m)
    return m


def paper_tail(a: Rig, pts: Sequence[Pt], limp: bool = False) -> None:
    """병풍처럼 꺾어 접은 꼬리"""
    n = len(pts) - 1
    for i, (p, q) in enumerate(zip(pts, pts[1:])):
        w0, w1 = 5 - 1.4 * i / n, 5 - 1.4 * (i + 1) / n
        lit, dim = split(p, q, w0, w1)
        last = i == n - 1
        fold(a, [(dim, WAX[0] if last else ORA[1 if i % 2 else 0]), (lit, WAX[1] if last else ORA[3 if i % 2 else 2])])
    (x0, y0), (x1, y1) = pts[-2:]
    k = math.degrees(math.atan2(y0 - y1, x1 - x0))
    if not limp:
        # 끝을 화살촉으로 접었다
        fold(a, [([polar((x1, y1), k + 90, 6), polar((x1, y1), k, 12), polar((x1, y1), k - 90, 6)], WAX[0]), ([polar((x1, y1), k + 90, 6), polar((x1, y1), k, 12), (x1, y1)], WAX[2])])
    crayon(a, [((pts[0][0] + pts[1][0]) / 2 - 5, (pts[0][1] + pts[1][1]) / 2 - 3), ((pts[0][0] + pts[1][0]) / 2 + 5, (pts[0][1] + pts[1][1]) / 2 + 3)], 1.6, 61, a._alpha())


def rider(a: Rig, x: float, y: float, rot: float = 0, flap: float = 0) -> None:
    """등에 앉은 종이학"""
    a.push(rot, (0, 0), (x, y))
    fold(a, [([(4, -3), (15, -11), (8, 2)], PINK[1]), ([(4, -3), (15, -11), (7, -2)], PINK[2])])
    fold(a, [([(-2, -3), (6 + flap, -19 + abs(flap)), (9, -1)], APRI[1]), ([(-2, -3), (6 + flap, -19 + abs(flap)), (3, -2)], APRI[3])])
    fold(a, [([(-8, -4), (-3, -5), (-5, -14), (-8.6, -13)], PINK[2])])
    fold(a, [([(-9, -5), (9, -3), (1, 4)], PINK[1]), ([(-9, -5), (1, 4), (0, -4)], PINK[3])])
    fold(a, [([(-8, -14), (-16, -10), (-7, -10)], FOX[3])])
    fold(a, [([(-9.4, -14), (-6, -17), (-2, -14.6), (-3, -9.6), (-8.6, -9.6)], PINK[3]), ([(-2, -14.6), (-3, -9.6), (-5, -9.6), (-4.4, -13)], PINK[2])])
    a.stamp(-6.4, -13, [(0, 0), (0, 1)], INK)
    a.pop()


# ---------------------------------------------------------------- 머리
def spike(a: Rig, deg: float, r0: float, ln: float, w: float, stiff: float, ramp: tuple[str, str]) -> None:
    """반으로 접어 세운 갈기 한 장. 뻣뻣하지 않으면 끝이 아래로 꺾인다"""
    b = polar((1, 0), deg, r0)
    b = (b[0], b[1] * 0.9)
    l, h = polar(b, deg + 90, w), polar(b, deg - 90, w)
    down = -90 if -90 <= deg <= 90 else 270
    if stiff >= 0.9:
        tip = polar(b, deg, ln)
        fold(a, [([l, h, tip], ramp[1]), ([b, l if (l[0] + l[1]) < (h[0] + h[1]) else h, tip], ramp[0])])
    else:
        mid = polar(b, deg + (down - deg) * 0.25, ln * 0.5)
        tip = polar(mid, deg + (down - deg) * (1 - stiff), ln * 0.62)
        ml, mh = polar(mid, deg + 90, w * 0.7), polar(mid, deg - 90, w * 0.7)
        fold(a, [([l, h, mh, ml], ramp[0]), ([ml, mh, tip], ramp[1])])


def big_eye(a: Rig, x: float, y: float, rx: float, ry: float, look: Pt, lid: float, loose: bool = False) -> None:
    """오려 붙인 눈. 흰 종이 위에 노란 동그라미와 검은 눈동자"""
    pts = [(x - rx, y + 1), (x - rx * 0.6, y - ry), (x + rx * 0.5, y - ry), (x + rx, y - 1), (x + rx * 0.7, y + ry * 0.8), (x - rx * 0.4, y + ry)]
    m = fold(a, [(pts, CREAM[3])])
    a.line([pts[3], pts[4], pts[5]], CREAM[1], m)
    lx, ly = look
    a.ell(x + lx, y + ly, rx * 0.62, ry * 0.7, [BRASS[1], BRASS[2], BRASS[3]], clip=m, sep=BRASS[0], full=True)
    a.ell(x + lx, y + ly, rx * 0.34, ry * 0.5, [INK], clip=m)
    a.stamp(x + lx - 2, y + ly - 2, [(0, 0), (1, 0), (0, 1)], WHITE)
    # 크레파스 눈썹
    s = 1 if x > -5 else -1
    if loose:
        brow = [(x - s * rx * 1.1, y - ry - 1), (x, y - ry - 4), (x + s * rx * 1.2, y - ry)]
    else:
        brow = [(x - s * rx * 1.2, y - ry * 0.35 + lid), (x, y - ry - 1.6), (x + s * rx * 1.3, y - ry - 5)]
    paint(a, a.wedge(brow, 2.5, 1.7), INK)
    a.line([(p[0], p[1] - 1) for p in brow], WAX[2])


def teeth(a: Rig, x0: float, x1: float, y: float, sizes: Sequence[float], up: bool = False) -> None:
    """가위로 오린 이. 크기가 제각각이다"""
    s = -1 if up else 1
    w = (x1 - x0) / len(sizes)
    pts: list[Pt] = [(x0, y)]
    for i, h in enumerate(sizes):
        pts += [(x0 + w * (i + 0.45), y + h * s), (x0 + w * (i + 1), y + 1.4 * s)]
    pts += [(x1, y)]
    m = fold(a, [(pts, CREAM[3])])
    for i, h in enumerate(sizes):
        a.line([(x0 + w * (i + 0.5), y + h * s), (x0 + w * (i + 0.95), y + 1.6 * s)], CREAM[1], m)


def snout(a: Rig, x: float, y: float) -> None:
    """벌린 종이 입 속에서 비치는 강아지 주둥이"""
    a.ell(x, y, 10, 8, FUR[1:], sep=INK, full=True, bias=0.4)
    a.ell(x - 3, y - 2.6, 3.4, 2.5, [INK, HAIR[0], HAIR[2]], bias=0.1)
    a.stamp(x - 4, y - 4, [(0, 0), (1, 0)], WHITE)
    a.stamp(x - 3, y + 1, [(0, 0), (0, 1), (-1, 2), (-2, 2), (-3, 1), (1, 2), (2, 2), (3, 1)], INK)
    a.stamp(x - 3, y + 4, [(0, 0), (-1, 0), (0, 1), (-1, 1)], ROSE[2])


def tiger_head(a: Rig, d: Paper, pup: bool = False) -> None:
    loose = d.limp
    a.push(-d.tilt, (0, 0), d.head)
    # 갈기. 뒤는 주황, 앞은 흰 종이다
    ln = 17 * d.reach
    for i, t in enumerate((212, 186, 160, 134, 108, 82, 56, 30, 4, -22, -48)):
        spike(a, t + d.seat, 25, ln * (0.72 if t > 180 else 1.18 if i % 2 else 0.95), 7, d.stiff, (ORA[2], ORA[0]))
    for i, t in enumerate((198, 172, 60, 34, 8, -18, -44, -68)):
        spike(a, t - d.seat, 21, ln * (0.6 if t > 100 else 0.92 if i % 2 else 0.74), 6, d.stiff, (CREAM[2], CREAM[1]))
    # 귀
    for x, y, s, r in ((-17, -20, -1, SHADE), (17, -21, 1, ORA)):
        dy = 5 if loose else 0
        fold(a, [([(x - 8, y + 6), (x - 7 + s * 2, y - 8 + dy), (x + 2 + s * 4, y - 11 + dy), (x + 9, y - 4 + dy), (x + 8, y + 6)], r[1]), ([(x - 8, y + 6), (x - 7 + s * 2, y - 8 + dy), (x + 2 + s * 4, y - 11 + dy)], r[2])])
        fold(a, [([(x - 4, y + 5), (x - 3 + s * 2, y - 4 + dy), (x + 1 + s * 3, y - 6 + dy), (x + 4, y + 4)], ROSE[1])], ROSE[0])
    open_ = {"shut": 0, "roar": 19, "ow": 10}[d.mouth]
    if open_:
        # 벌린 입 속과 아래턱
        fold(a, [([(-25, 11), (12, 11), (10, 19 + open_), (-16, 21 + open_)], RED[0]), ([(-22, 13), (8, 13), (6, 15 + open_ * 0.5), (-18, 15 + open_ * 0.5)], LACQ[0])])
        if pup:
            snout(a, -4, 16 + open_ * 0.42)
        else:
            fold(a, [([(-15, 18 + open_), (-12, 11 + open_ * 0.8), (0, 9 + open_ * 0.8), (6, 17 + open_)], ROSE[1]), ([(-12, 11 + open_ * 0.8), (0, 9 + open_ * 0.8), (-4, 17 + open_)], ROSE[2])], RED[0])
        fold(a, [([(9, 6), (17, 8), (14, 24 + open_), (8, 20 + open_)], CREAM[1])])
        fold(a, [
            ([(-19, 17 + open_), (13, 16 + open_), (9, 26 + open_), (-13, 27 + open_)], CREAM[1]),
            ([(-19, 17 + open_), (13, 16 + open_), (4, 20 + open_), (-14, 21 + open_)], CREAM[2]),
        ])
        # 강아지 코가 비칠 때는 가운데 이를 비운다. 흰 이와 흰 털이 겹치면 코를 못 알아본다
        for x0, x1, hs in ((-17, -11, (7,)), (4, 10, (7,))) if pup else ((-17, 10, (7, 4, 5, 3, 7)),):
            teeth(a, x0, x1, 18 + open_, hs, True)
    else:
        fold(a, [
            ([(-22, 18), (12, 18), (8, 29), (-15, 30)], CREAM[1]),
            ([(-22, 18), (12, 18), (2, 23), (-17, 24)], CREAM[2]),
        ])
    # 얼굴의 면
    m = fold(a, [
        ([(-25, -13), (-14, -24), (9, -26), (24, -15), (28, 3), (19, 18), (-20, 14), (-28, 2)], ORA[2]),
        ([(-14, -24), (9, -26), (3, -7), (-9, -7)], ORA[3]),
        ([(9, -26), (24, -15), (28, 3), (14, 3), (3, -7)], ORA[2]),
        ([(28, 3), (19, 18), (4, 16), (8, 5), (14, 3)], CREAM[1]),
        ([(28, 3), (14, 3), (8, 5), (17, 10)], CREAM[2]),
        ([(-25, -13), (-14, -24), (-9, -7), (-20, 4), (-28, 2)], ORA[2]),
    ])
    crease(a, (9, -26), (3, -7), CREAM[2], ORA[1], m)
    crease(a, (-14, -24), (-9, -7), CREAM[2], ORA[1], m)
    # 이마와 볼의 줄무늬
    for i, (pts, w) in enumerate((
        ([(-9, -25), (-3, -20), (4, -25)], 1.7), ([(-8, -19), (-3, -14.6), (3, -19)], 1.6), ([(-3, -26), (-3, -11)], 1.5),
        ([(27, -10), (20, -8), (15, -10)], 2), ([(29, -2), (22, -1), (17, -3)], 1.9), ([(26, 8), (20, 7), (15, 9)], 1.8), ([(-28, -6), (-24, -5)], 1.6),
    )):
        crayon(a, pts, w, 80 + i, m)
    # 주둥이 상자
    fold(a, [
        ([(-10, -5), (4, -5), (9, 7), (-15, 7)], ORA[3]),
        ([(-27, 6), (-15, 3), (9, 3), (13, 7), (11, 17), (-26, 16)], CREAM[2]),
        ([(-27, 6), (-15, 3), (9, 3), (6, 7), (-24, 8)], CREAM[3]),
        ([(9, 3), (13, 7), (11, 17), (5, 17), (6, 7)], CREAM[1]),
    ])
    a.line([(-10, 9), (-10, 16)], INK)
    a.px([(-20, 11), (-17, 13), (0, 11), (3, 13), (-21, 13), (4, 10)], WAX[2])
    # 세모로 접은 코
    fold(a, [([(-17, 1), (-2, 1), (-9, 9)], ROSE[0]), ([(-17, 1), (-2, 1), (-10, 4)], ROSE[2]), ([(-17, 1), (-10, 4), (-9, 9)], ROSE[1])])
    if d.mouth == "ow":
        for x, y, r in ((9, -5, 7), (-15, -5, 5)):
            fold(a, [([(x - r - 1, y - 6), (x + r + 1, y - 6), (x + r + 1, y + 6), (x - r - 1, y + 6)], CREAM[3])])
            for s in (-1, 1):
                paint(a, a.wedge([(x - r + 1, y - 4 * s), (x + r - 1, y + 4 * s)], 1, 1), INK)
    else:
        big_eye(a, -15.4, -6, 6, 7, (0.6, 1.4) if not loose else (-2, 2.4), 2, loose)
        big_eye(a, 9.4, -6, 8.6, 7.4, (-1.4, 1.2) if not loose else (2.4, 2.6), 2, loose)
    if open_:
        for x0, x1, hs in ((-26, -15, (9, 4)), (4, 11, (9,))) if pup else ((-26, 11, (9, 4, 5, 3.4, 6, 9)),):
            teeth(a, x0, x1, 15, hs)
    else:
        teeth(a, -25, 11, 16, (10, 5, 6, 4, 6, 11))
    # 이를 붙인 테이프
    tape(a, (7, 14), (17, 13), 2)
    a.pop()


def pup_feet(a: Rig, xs: Sequence[float], y: float, step: float = 0) -> None:
    """배 밑으로 비어져 나온 강아지 발 넷"""
    for i, x in enumerate(xs):
        far = i % 2 == 0
        r = FUR[:3] if far else FUR
        up = step if i in (0, 3) else 0
        # 앞다리는 앞으로, 뒷다리는 뒤로 벌린다. 나란히 곧으면 탁자 다리로 보인다
        a.limb([(x + (2.4 if i < 2 else -1.4), y), (x + 0.6, 121 - up)], [4, 3], r, sep=INK, full=True, bias=0.1)
        a.ell(x - 0.8, 121.6 - up, 4.8, 3.3, r, sep=INK, full=True, bias=0.15)
        a.stamp(x - 3, 122 - up, [(0, 0), (0, 1), (2, 0), (2, 1)], IV[0])


def pup_tail(a: Rig, up: bool) -> None:
    """종이 꼬리 곁에서 살랑거리는 진짜 꼬리. 엉덩이 이음매를 비집고 나왔다"""
    m = fold(a, [([(122, 62), (126, 55), (129, 58), (133, 53), (136, 58), (141, 57), (138, 65), (130, 67)], CREAM[3])], ORA[0])
    a.line([(123, 62), (130, 66), (138, 64)], CREAM[1], m)
    # 말린 끝과 삐친 털이 있어야 꼬리다. 매끈하게 가늘어지면 뿔로 보인다
    pts = [(131, 61), (139, 55), (141, 45), (133, 38), (126, 43), (130, 48)] if up else [(131, 61), (142, 58), (150, 49), (146, 39), (137, 41), (139, 47)]
    a.limb(pts, [3.4, 5, 5.6, 5.4, 4.2, 2.4], FUR, sep=INK, full=True, bias=0.12, fur=(0.17, 11))


def rip(a: Rig, x: float, y: float, bare: bool) -> None:
    """찢어진 옆구리. 팽팽할 때는 그늘 속의 그림자와 두 눈만, 허풍일 때는 강아지 얼굴이 보인다"""
    # 옆으로 길게 찢는다. 뾰족한 데가 고르면 별로 보인다
    hole = [(-19, 0), (-13, -7), (-9, -6), (-6, -11), (0, -10), (4, -13), (9, -10), (14, -10), (15, -5), (20, -1), (16, 3), (17, 8), (9, 9), (6, 13), (-1, 11), (-6, 13), (-11, 9), (-15, 8)]
    big = [(x + u * 1.16, y + v * 1.22) for u, v in hole]
    m = fold(a, [(big, CREAM[3])], ORA[0])
    a.line([*big[9:], big[0]], CREAM[1], m)
    h = a.poly_mask([(x + u, y + v) for u, v in hole])
    a._sep(h, IV[1], True)
    paint(a, h, INK)
    a.ell(x, y + 2, 11, 9.4, FUR if bare else [HAIR[2], IV[0], IV[1]], clip=h, bias=0.16 if bare else -0.1)
    # 접힌 귀
    for s in (-1, 1):
        ear = a.poly_mask([(x + s * 4, y - 9), (x + s * 11, y - 8), (x + s * 14, y + 2), (x + s * 9, y - 1)]) & h
        a.puff(ear, [PAPER[0], PAPER[1], PAPER[2]] if bare else [HAIR[1], HAIR[2]], 3, sep=INK, full=True)
    for u in (-7, 3):
        a.cv.grid(*a.ip(x + u, y - 2), [".kk.", "kwkk", "kkkk", "kkkk", ".kk."] if bare else ["wwww", "kkww", "kkww", "wwww"], EYE)
    a.stamp(x - 2, y + 4, [(0, 0), (1, 0), (2, 0), (1, 1), (1, 2)], INK)


def confetti(a: Big, seed: int, n: int, box: tuple[int, int, int, int]) -> None:
    """날리는 종잇조각. 그림과 겹치지 않는 자리에만 뿌린다"""
    rng = np.random.default_rng(seed)
    solid = np.array(a.cv.im)[:, :, 3] > 0
    hues = [(RED[3], RED[2]), (BRASS[3], BRASS[2]), (HEAL[2], HEAL[1]), (BLUE[4], BLUE[3]), (PINK[3], PINK[2]), (WHITE, IV[2])]
    c = Cv(a.w, a.h)
    put = 0
    for _ in range(400):
        x, y = int(rng.integers(box[0], box[2])), int(rng.integers(box[1], box[3]))
        if solid[max(0, y - 2) : y + 6, max(0, x - 2) : x + 6].any():
            continue
        lit, dim = hues[put % 6]
        rows = [["aaab", "aabb", "abbb"], ["a...", "ab..", "abb.", "abbb"], [".aa.", "aabb", ".bb."], ["aaaa", ".abb", "..b."]][int(rng.integers(0, 4))]
        c.grid(x, y, rows, {"a": lit, "b": dim})
        solid[max(0, y - 6) : y + 9, max(0, x - 6) : x + 9] = True
        put += 1
        if put == n:
            break
    a.cv.paste(c.outline(INK), 0, 0)


TAUT = Paper(
    head=(44, 58),
    nf=Limb((76, 80), (80, 98), (74, 116)), ff=Limb((58, 88), (50, 102), (44, 116)),
    nh=Limb((126, 84), (124, 100), (131, 116)), fh=Limb((108, 88), (102, 102), (106, 116)),
    tail=((137, 64), (150, 54), (141, 42), (152, 30), (147, 20)), crane=(106, 45, 0),
)
SLACK = Paper(
    head=(42, 70), limp=True, stiff=0.3, reach=0.95,
    nf=Limb((70, 88), (63, 102), (62, 117)), ff=Limb((52, 92), (43, 106), (36, 117)),
    nh=Limb((126, 90), (136, 104), (136, 117)), fh=Limb((118, 94), (130, 106), (128, 117)),
    tail=((137, 68), (148, 74), (150, 90), (146, 104), (153, 118)), crane=(104, 58, 6),
    v=(("neck", (58, 66)), ("with", (84, 62)), ("rump", (122, 54)), ("back", (140, 64)), ("m1", (92, 74)), ("m2", (122, 68)), ("n1", (90, 101)), ("n2", (118, 98)),
       ("bel0", (72, 110)), ("bel1", (118, 109)), ("chest", (52, 98))),
)


def swell(k: float, dy: float = 0) -> tuple[tuple[str, Pt], ...]:
    """몸통을 배 한가운데에서 k배로 부풀린다"""
    return tuple((n, (98 + (x - 98) * k, 84 + (y - 84) * k + dy)) for n, (x, y) in BODY.items())


POSES: dict[tuple[int, str], Paper] = {
    (0, "idle"): TAUT,
    (0, "breathe"): replace(TAUT, head=(44, 56), seat=5, reach=1.1, v=swell(1.03, -1), tail=((137, 62), (148, 50), (138, 40), (146, 26), (138, 18)), crane=(106, 43, -8)),
    (0, "ready"): replace(TAUT, head=(48, 50), reach=1.4, seat=-3, v=swell(1.18, -3), tail=((142, 56), (154, 46), (144, 34), (154, 24), (150, 14)), crane=(108, 36, 6),
                          nf=Limb((74, 80), (78, 98), (72, 116)), nh=Limb((132, 84), (128, 100), (135, 116))),
    (0, "strike"): replace(
        TAUT, head=(66, 43), tilt=-4, mouth="roar", seat=-10, reach=0.95,
        v=(("neck", (72, 50)), ("with", (98, 50)), ("m1", (98, 66)), ("chest", (66, 86)), ("bel0", (78, 104)), ("n1", (92, 98)), ("rump", (128, 58)), ("back", (142, 70)), ("m2", (126, 72)), ("hock", (140, 94))),
        nf=Limb((82, 90), (54, 99), (28, 101)), ff=Limb((74, 92), (70, 104), (66, 116)), nh=Limb((128, 92), (130, 104), (138, 116)), fh=Limb((112, 92), (108, 104), (114, 116)),
        tail=((139, 74), (151, 66), (144, 54), (154, 44), (152, 34)), crane=(116, 51, 14),
    ),
    (0, "cast"): replace(TAUT, head=(54, 48), tilt=8, mouth="roar", reach=1.15, seat=4, v=(("neck", (64, 50)),), tail=((137, 62), (149, 52), (141, 40), (153, 30), (152, 18)), crane=(110, 44, 10)),
    (0, "hurt"): replace(
        TAUT, head=(58, 55), tilt=16, mouth="ow", stiff=0.6, seat=-8, v=(("neck", (66, 60)), ("with", (92, 52))),
        ff=Limb((62, 92), (42, 101), (26, 99)), tail=((138, 66), (150, 62), (146, 78), (154, 86), (150, 96)), crane=(112, 40, -24),
    ),
    (1, "idle"): SLACK,
    (1, "breathe"): replace(SLACK, head=(42, 73), seat=-6, crane=(104, 60, 14),
                            v=tuple((n, (x, y + 2) if n in ("with", "m1", "neck") else (x, y)) for n, (x, y) in SLACK.v), tail=((137, 68), (148, 76), (146, 92), (152, 104), (147, 118))),
    (1, "cast"): replace(SLACK, head=(50, 58), tilt=8, mouth="roar", stiff=0.45, reach=1.05, crane=(108, 54, -8), v=tuple((n, (62, 60)) if n == "neck" else (n, p) for n, p in SLACK.v)),
    (1, "hurt"): replace(SLACK, head=(56, 66), tilt=18, mouth="ow", seat=8, crane=(110, 48, -26), v=tuple((n, (64, 70)) if n == "neck" else (n, p) for n, p in SLACK.v),
                         ff=Limb((58, 98), (42, 105), (26, 103))),
}
POSES[0, "hurt"] = replace(POSES[0, "hurt"], ff=replace(POSES[0, "hurt"].ff, claw=165))
POSES[0, "strike"] = replace(POSES[0, "strike"], nf=replace(POSES[0, "strike"].nf, claw=200))
POSES[1, "hurt"] = replace(POSES[1, "hurt"], ff=replace(POSES[1, "hurt"].ff, claw=165))


def papertiger(row: int, name: str) -> Big:
    a = Rig(KW, KH)
    d = POSES[row, name]
    paper_leg(a, d.fh, True, 10, d.limp)
    paper_tail(a, d.tail, d.limp)
    paper_leg(a, d.ff, True, 14, d.limp)
    if d.limp:
        pup_feet(a, (80.6, 90, 103, 112.4), 105,4 if name in ("breathe", "hurt") else 0)
    if name != "hurt":
        rider(a, *d.crane, 3 if name == "breathe" else 0)
    trunk(a, d)
    if d.limp:
        pup_tail(a, name in ("idle", "cast"))
    paper_leg(a, d.nh, False, 18, d.limp)
    haunch(a, d.nh.hip[0], d.nh.hip[1] - 6, 24, d.limp)
    v = {**BODY, **dict(d.v)}
    tape(a, (v["m1"][0] + 1, v["m1"][1] + 5), (v["m1"][0] + 13, v["m1"][1] + 2))
    glue(a, v["n1"][0] + 9, v["n1"][1] - 3)
    if name == "hurt":
        rip(a, 102, 80 if row == 0 else 88, row == 1)
        rider(a, *d.crane, -5)
    raised = d.nf.claw is not None
    if not raised:
        paper_leg(a, d.nf, False, 30, d.limp)
        tape(a, (d.nf.knee[0] - 9, d.nf.knee[1] + 1), (d.nf.knee[0] + 4, d.nf.knee[1] - 1), 2.4)
    tiger_head(a, d, d.limp and d.mouth == "roar")
    if raised:
        paper_leg(a, d.nf, False, 30)
        tape(a, (56, 90), (55, 105), 2.4)
    plug(a, 6)
    a = finish(a, KFOOT)
    air(a, row, name)
    return a


def air(a: Big, row: int, name: str) -> None:
    """둘레에 이는 바람과 종잇조각"""
    if name == "ready":
        dash(a, [[(6, 24), (10, 28)], [(24, 5), (26, 10)], [(4, 92), (9, 90)], [(84, 22), (84, 28)]])
    elif name == "strike":
        dash(a, [arc(40, 92, 38, 62, 112, 158), arc(42, 92, 35, 56, 116, 154), arc(46, 92, 33, 50, 122, 150)])
        confetti(a, 5, 5, (4, 100, 52, 120))
    elif name == "cast":
        dash(a, [arc(34, 76, 30, 26, 158, 202), arc(34, 76, 25, 20, 158, 202)], BRASS[3])
        confetti(a, 8 + row, 13 if row == 0 else 8, (3, 3, 60, 118))
    elif name == "hurt" and row < 2:
        confetti(a, 21 + row, 6, (70, 4, 156, 60))
        star(a, 14, 24, n=2)
    elif name in ("idle", "breathe") and row == 1:
        dash(a, [arc(134, 50, 14, 14, 10, 46), arc(134, 50, 18, 18, 16, 38)] if name == "idle" else [arc(136, 52, 22, 22, 84, 112), arc(136, 52, 18, 18, 88, 110)])


# ---------------------------------------------------------------- 구겨진 뒤
PUP = {
    "open": (["..kkk..", ".kkkkk.", "kwwkkkk", "kwwkkkk", "kkkkkkk", "kkkkwkk", ".kkkkk.", "..kkk.."],) * 2,
    "yawn": ([".......", ".......", "k.....k", "kk...kk", ".kkkkk.", "..kkk..", "......."],) * 2,
}


def pup_head(a: Rig, x: float, y: float, rot: float, mood: str) -> None:
    """하룻강아지. 털이 짧고 얼굴이 둥글고 귀가 접혔다"""
    a.push(rot, (0, 0), (x, y))
    a.ell(0, 0, 18, 15.4, FUR, sep=INK, full=True, bias=0.16)
    a.ell(-3, 6, 11, 7.6, FUR[1:], bias=0.3)
    if mood == "yawn":
        a.ell(-5, 9.6, 5.4, 6, [RED[0]], sep=INK, full=True)
        a.ell(-5, 12.6, 3.8, 2.6, [ROSE[1], ROSE[2]])
        a.stamp(-9, 5, [(0, 0), (0, 1), (8, 0), (8, 1)], WHITE)
    a.ell(-6, 1.6, 3.6, 2.6, [INK, HAIR[0], HAIR[2]], bias=0.1)
    a.stamp(-8, 0, [(0, 0), (1, 0)], WHITE)
    if mood != "yawn":
        a.stamp(-6, 4, [(0, 0), (0, 1), (0, 2), (-1, 3), (-2, 3), (-3, 3), (-4, 2), (1, 3), (2, 3), (3, 3), (4, 2)], INK)
    le, re = PUP[mood]
    stamp_grid(a, -12.4, -2, le, EYE)
    stamp_grid(a, 4.6, -2.6, re, EYE)
    if mood != "yawn":
        # 치켜올린 눈썹. 어리둥절하다
        for p, q in (((-14, -9), (-11, -10)), ((3, -10), (7, -9))):
            a.line([p, q], PAPER[0])
    a.ell(9.4, 5, 3, 1.7, [ROSE[2]])
    a.ell(-15, 4.6, 1.8, 1.5, [ROSE[2]])
    # 세모로 접혀 앞으로 떨어진 귀. 고리처럼 굽히면 뿔로 보인다
    for pts in ([(-18, -10), (-14, -15.6), (-8, -14.6), (-13.4, -9.6), (-19, -0.6), (-21.4, -5)], [(4, -15), (11, -16), (18, -11), (20.6, -4), (18, 1.6), (11, -7)]):
        a.puff(a.shape(pts, True), [PAPER[0], PAPER[1], PAPER[2], PAPER[3]], 3.4, sep=INK, full=True, bias=0.05)
    a.pop()


HEAP: list[tuple[list[Pt], int]] = [
    ([(16, 124), (22, 115), (20, 110), (30, 104), (52, 100), (56, 124)], 2), ([(16, 124), (22, 115), (20, 110), (40, 116)], 3),
    ([(30, 104), (34, 97), (31, 93), (44, 86), (62, 92), (52, 106)], 3), ([(52, 106), (62, 92), (82, 98), (78, 124), (56, 124)], 2),
    ([(62, 92), (74, 78), (98, 82), (82, 98)], 3), ([(82, 98), (98, 82), (114, 98), (104, 124), (78, 124)], 1),
    ([(98, 82), (106, 80), (112, 74), (122, 80), (128, 88), (114, 98)], 2), ([(114, 98), (128, 88), (136, 94), (135, 102), (144, 110), (142, 116), (150, 124), (104, 124)], 1),
    ([(114, 98), (128, 88), (124, 112)], 2), ([(56, 124), (66, 108), (78, 124)], 3), ([(104, 124), (112, 110), (124, 124)], 2),
]


def crumpled(name: str) -> Big:
    a = Rig(KW, KH)
    hide = name == "hurt"
    b = 1.4 if name == "breathe" else 0
    # 구겨지고도 삐죽 선 꼬리
    paper_tail(a, [(134, 108), (146, 100), (140, 90), (151, 82), (149, 74)] if not b else [(134, 108), (146, 101), (139, 92), (147, 82), (142, 75)])
    q = lambda p: (p[0] + (2 if hide and p[1] < 100 else 0), p[1] + (b if p[1] < 110 else 0) + (3 if hide and p[1] < 90 else 0))
    # 뒤에 선 갈기 조각
    for i, (x, y, t, ln) in enumerate(((42, 94, 136, 21), (32, 104, 158, 17), (90, 88, 78, 17), (124, 92, 40, 20), (134, 104, 22, 17))):
        p, tip = q((x, y)), polar(q((x, y)), t, ln)
        fold(a, [([polar(p, t + 90, 8), polar(p, t - 90, 8), tip], ORA[0] if i % 2 else CREAM[1]), ([polar(p, t + 90, 8), p, tip], ORA[2] if i % 2 else CREAM[2])])
    if not hide:
        rider(a, 113, 72 + b, 4 - b * 6, b * 2)
        a.limb([(66, 96), (66, 80 + b)], [13, 12], FUR, sep=INK, full=True)
    m = fold(a, [([q(p) for p in pts], ORA[c]) for pts, c in HEAP])
    for i, (u, w) in enumerate((((30, 104), (52, 106)), ((62, 92), (82, 98)), ((82, 98), (78, 123)), ((98, 82), (114, 98)), ((114, 98), (104, 123)))):
        crease(a, q(u), q(w), CREAM[2] if i % 2 else ORA[3], ORA[0], m)
    for i, (pts, w) in enumerate((
        ([(36, 98), (44, 101), (50, 98)], 2.2), ([(58, 100), (62, 108), (60, 116)], 2.6), ([(88, 88), (94, 94), (92, 104)], 2.8),
        ([(118, 80), (120, 88), (126, 92)], 2.6), ([(130, 104), (128, 112), (133, 119)], 2.6), ([(26, 114), (32, 116), (34, 121)], 2),
    )):
        crayon(a, [q(p) for p in pts], w, 130 + i, m)
    # 구겨진 얼굴이 옆으로 누웠다. 눈 하나와 이가 남았다
    a.push(16, (0, 0), (110, 108 + b))
    fold(a, [([(-15, -8), (2, -12), (16, -4), (12, 9), (-10, 10)], CREAM[2]), ([(2, -12), (16, -4), (12, 9), (4, 2)], CREAM[1])])
    big_eye(a, 0, -1, 8.6, 7, (2, 2), 0, True)
    a.pop()
    a.push(-9, (0, 0), (74, 119))
    teeth(a, -14, 18, -1, (6, 8, 5, 8, 6))
    tape(a, (12, -2), (23, -3), 2.2)
    a.pop()
    tape(a, q((40, 95)), q((52, 90)), 2.6)
    if hide:
        # 종이를 뒤집어쓰고 틈으로 내다본다. 엉덩이는 못 숨겼다
        fold(a, [
            ([(44, 100), (50, 80), (68, 70), (86, 78), (92, 100), (68, 106)], ORA[2]),
            ([(50, 80), (68, 70), (72, 84), (56, 88)], ORA[3]),
            ([(68, 70), (86, 78), (92, 100), (76, 92), (72, 84)], ORA[1]),
        ])
        crayon(a, [(62, 73), (64, 80), (60, 85)], 2.4, 150, a._alpha())
        crayon(a, [(82, 77), (80, 85), (84, 92)], 2.4, 151, a._alpha())
        hole = a.poly_mask([(48, 92), (56, 87), (76, 89), (84, 96), (74, 102), (54, 102)])
        a._sep(hole, CREAM[2], True)
        paint(a, hole, INK)
        a.ell(65, 103, 15, 13, FUR, clip=hole, bias=0.15)
        stamp_grid(a, 57, 95, PUP["open"][0], EYE)
        stamp_grid(a, 74, 95, PUP["open"][0], EYE)
        a.ell(64, 99, 2.8, 2, [INK, HAIR[1]])
        a.stamp(62, 98, [(0, 0)], WHITE)
        # 못 숨긴 엉덩이와 꼬리
        a.ell(28, 108, 12, 10, FUR, sep=INK, full=True, bias=0.12)
        a.limb([(24, 101), (15, 96), (12, 87), (18, 80), (26, 83), (23, 88)], [4, 5, 5.4, 5.2, 4, 2.2], FUR, sep=INK, full=True, bias=0.12, fur=(0.17, 11))
        for x in (20, 32):
            a.ell(x, 118, 5.4, 4.4, FUR, sep=INK, full=True, bias=0.15)
            a.ell(x, 118.6, 2.2, 1.8, [ROSE[2]])
        fold(a, [([(36, 124), (30, 112), (34, 98), (46, 92), (56, 110), (56, 124)], ORA[2]), ([(36, 124), (30, 112), (34, 98), (44, 112)], ORA[3])])
        rider(a, 106, 64, -22, -4)
    else:
        pup_head(a, 62, 74 + b * 1.4, -7 + b * 5, "yawn" if b else "open")
        for x in (52, 74):
            a.ell(x, 93 + b, 6, 4.2, FUR, sep=INK, full=True, bias=0.16)
            a.stamp(x - 3, 94 + b, [(0, 0), (0, 1), (3, 0), (3, 1)], IV[0])
    plug(a, 6)
    a = finish(a, KFOOT)
    if hide:
        confetti(a, 33, 5, (30, 40, 90, 66))
        dash(a, [[(44, 74), (39, 70)], [(52, 66), (49, 60)], [(90, 72), (94, 67)]])
    elif not b:
        dash(a, [[(36, 60), (32, 57)], [(42, 50), (40, 45)]])
    return a


# ================================================================ 노리개
def charm() -> Cv:
    """하룻강아지 방울. 붉은 끈에 단 놋쇠 방울과 종이 뼈다귀. 24x24"""
    a = Rig(24, 24)
    # 고리는 둥글게, 두 가닥은 좌우로 고르게. 한쪽으로 치우치면 글자로 읽힌다
    a.limb([(12, 7), (11.4, 10), (8, 11)], [0.8] * 3, [RED[2], RED[3]], sep=INK, full=True)
    a.limb([(12, 7), (13, 9), (17.6, 10)], [0.8] * 3, [RED[1], RED[2]], sep=INK, full=True)
    a.limb([(12, 7), (8.6, 4), (12, 1.4), (15.4, 4), (12, 7)], [0.8] * 5, [RED[2], RED[3]], sep=INK, full=True)
    a.ell(12, 7, 2, 1.6, [RED[1], RED[2], RED[3]], sep=INK, full=True)
    # 종이 뼈다귀
    a.cv.grid(14, 9, [
        ".ww.wv.", "wwwwwvv", "wwwvvvv", ".wwvvd.", "..wvd..", "..wvd..", "..wvd..", "..wvd..", ".wwvvd.", "wwwvvvv", "wwwvvvd", ".wv.vd.",
    ], {"w": WHITE, "v": IV[3], "d": IV[1]})
    ball = a.ell(7.4, 15, 5.8, 5.8, BRASS, sep=INK, full=True, bias=0.05)
    a.line([(1, 15), (14, 15)], BRASS[0], ball)
    a.line([(1, 14), (14, 14)], BRASS[3], ball)
    a.stamp(7, 17, [(0, 0), (1, 0), (0, 1), (1, 1), (0, 2), (1, 2)], INK)
    a.stamp(4, 11, [(0, 0), (1, 0), (0, 1)], WHITE)
    return finish(a, 23).cv


# ================================================================ 저장
MOBS:dict[str, Callable[[int], Big]] = {
    "foldcrane": foldcrane, "foldcrane+1": lambda f: foldcrane(f, True), "ddakji": ddakji, "foldfrog": foldfrog, "cupphone": cupphone,
}


def flat(im: Image.Image, k: int, bg: str) -> Image.Image:
    cell = Image.new("RGBA", im.size, rgba(bg))
    cell.alpha_composite(im)
    return cell.resize((im.width * k, im.height * k), Image.Resampling.NEAREST)


def gallery(to: Path, small: Image.Image, big: Image.Image, icon: Image.Image) -> None:
    """밝은 바탕과 어두운 바탕, 1배, 검은 윤곽을 한 장에 모은다"""
    light, dark = "#606c3c", "#30281f"

    def black(im: Image.Image) -> Image.Image:
        px = np.array(im)
        px[px[:, :, 3] > 0] = rgba(INK)
        return Image.fromarray(px, "RGBA")

    to.mkdir(parents=True, exist_ok=True)
    page = Image.new("RGBA", (big.width * 2, small.height * 4 + big.height * 3 + 20), rgba(dark))
    page.paste(flat(small, 4, light), (0, 0))
    x = small.width * 4 + 10
    page.paste(flat(small, 2, dark), (x, 0))
    page.paste(flat(small, 1, light), (x, small.height * 2 + 10))
    page.paste(flat(black(small), 1, light), (x + small.width + 10, small.height * 2 + 10))
    page.paste(flat(icon, 8, light), (x, small.height * 3 + 20))
    page.paste(flat(icon, 1, dark), (x + 200, small.height * 3 + 20))
    y = small.height * 4 + 10
    page.paste(flat(big, 2, dark), (0, y))
    page.paste(flat(big, 1, light), (0, y + big.height * 2 + 10))
    page.paste(flat(black(big), 1, light), (big.width, y + big.height * 2 + 10))
    page.convert("RGB").save(to / "all.png")
    flat(small, 6, light).convert("RGB").save(to / "mobs.png")
    flat(small, 6, dark).convert("RGB").save(to / "mobs_dark.png")
    for r, cols in enumerate(COLS):
        for s in range(0, len(cols), 2):
            e = min(len(cols), s + 2)
            flat(big.crop((s * KW, r * KH, e * KW, r * KH + KH)), 5, dark if r % 2 == 0 else light).convert("RGB").save(to / f"king_{r}_{s}.png")


def inspect(name: str, cv: Cv, foot: int, hang: int = 0) -> None:
    """반투명, 잘림, 바닥 높이를 본다. hang은 땅에서 떠도 되는 높이"""
    px = np.array(cv.im)
    assert set(np.unique(px[:, :, 3])) <= {0, 255}, f"{name}: 반투명 픽셀"
    edge = np.concatenate([px[0], px[-1], px[:, 0], px[:, -1]])
    cut = (edge[:, 3] > 0) & (edge != rgba(INK)).any(-1)
    assert not cut.any(), f"{name}: 가장자리 잘림 {int(cut.sum())}px"
    y = int(np.nonzero(px[:, :, 3])[0].max())
    assert foot - hang <= y <= foot, f"{name}: 아래 끝 y={y}, 바닥 {foot}"


def main() -> None:
    mobs = {n: [draw(f).cv for f in range(5)] for n, draw in MOBS.items()}
    kings = [[(crumpled(n) if r == 2 else papertiger(r, n)).cv for n in cols] for r, cols in enumerate(COLS)]
    small, big, icon = sheet(list(mobs.values()), FW, FH), sheet(kings, KW, KH), charm().im
    if "--preview" in sys.argv:
        gallery(Path(sys.argv[sys.argv.index("--preview") + 1]), small, big, icon)
    for n, row in mobs.items():
        for f, cv in enumerate(row):
            inspect(f"{n} {f}", cv, FOOT, 14 if n.startswith("foldcrane") else 6 if (n, f) == ("foldfrog", 3) else 0)
    for r, cols in enumerate(COLS):
        for n, cv in zip(cols, kings[r]):
            inspect(f"papertiger {r} {n}", cv, KFOOT)
    for im in (small, big, icon):
        assert not off_palette(im), f"팔레트 밖 색 {off_palette(im)}"
    top = int(np.nonzero(np.array(kings[0][0].im)[:, :, 3])[0].min())
    save(small, "mobs_foldroom.png", {"fw": FW, "fh": FH, "rows": list(mobs)})
    save(big, "boss_papertiger.png", {
        "fw": KW, "fh": KH, "ox": 84, "oy": KFOOT + 1, "tall": KFOOT + 1 - top,
        "rows": [{c: i for i, c in enumerate(cols)} for cols in COLS],
    })


if __name__ == "__main__":
    main()
