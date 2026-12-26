"""곁 사냥터 옛 우물 밑의 몹 넷(도롱뇽, 가재, 장구애비, 동굴물고기)과 왕 우물 안 개구리, 노리개.

실행: python3 tools/art/den_oldwell.py [--preview 폴더]
결과: public/assets/mobs_oldwell.png/json(48x48, 다섯 칸씩 네 줄)
      public/assets/boss_wellfrog.png/json(제 모습 여섯 칸, 뚜껑이 덮여 캄캄한 모습 네 칸)
몹 칸: 서기, 숨쉬기, 이동·준비, 공격, 맞음. 모두 왼쪽을 본다.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Callable, Sequence

import numpy as np
from PIL import Image

from boss_kit import GROUND, Big, polar
from boss_kit import check as check_king
from mob_kit import WHITE, Pt, Ramp, along, check as check_mobs, done as finish, face, paint, spline
from pix import INK, PAL, Cv, off_palette, preview, rgba, save, sheet

P = PAL
DIRT, PAPER, IV, ROSE, RED, BRASS = P["dirt"], P["paper"], P["ivory"], P["rose"], P["red"], P["brass"]
BLUE, STEEL, HEAL, FOX, ROCK, LACQ = P["blue"], P["steel"], P["heal"], P["fox"], P["rock"], P["lacquer"]
LEAF, GRASS, WATER, NIGHT, PURPLE = P["leaf"], P["grass"], P["water"], P["night"], P["purple"]
GLOW = P["glow"][0]
FOOT = 45  # 발바닥 외곽선이 놓이는 줄


def settle(a: Big) -> Big:
    """외곽선을 두르고 가장 낮은 점을 발바닥 줄에 맞춘다. 가장자리 한 줄을 비워야 외곽선이 끊기지 않는다"""
    px = np.array(a.cv.im)
    px[0] = px[:, 0] = px[:, -1] = 0
    a.cv = Cv(a.w, a.h).paste(Image.fromarray(px, "RGBA"), 0, 0)
    finish(a)
    low = int(np.nonzero(a._alpha().any(1))[0].max())
    a.cv = a.cv.shift(0, FOOT - low)
    return a


def over(a: Big, draw: Callable[[Big], None]) -> None:
    """이미 외곽선을 두른 그림 위에 따로 외곽선을 두른 효과를 얹는다"""
    b = Big(a.w, a.h)
    draw(b)
    b.outline()
    a.cv.paste(b.cv, 0, 0)


def drops(a: Big, pts: Sequence[tuple[int, int, int]]) -> None:
    """튀는 물방울. (x, y, 크기)"""
    for x, y, r in pts:
        if r == 1:
            a.cv.grid(x - 1, y - 2, [".k.", "kck", "kbk", ".k."], {"k": INK, "c": WATER[4], "b": WATER[3]})
        else:
            a.cv.grid(x - 2, y - 3, ["..k..", ".kck.", "kwcbk", "kcbbk", ".kkk."], {"k": INK, "w": WHITE, "c": WATER[4], "b": WATER[3]})


# ---------------------------------------------------------------- 도롱뇽
NEWT = [PURPLE[1], PURPLE[2], PURPLE[3], PURPLE[4]]
NEWT_FAR = [PURPLE[1], PURPLE[2], PURPLE[3]]
BELLY = [PAPER[1], PAPER[3], GLOW]
STONE = [ROCK[2], STEEL[2], STEEL[3], STEEL[4]]
NEWT_C = {"k": INK, "w": WHITE, "l": PURPLE[2], "r": ROSE[1], "m": RED[0], "t": ROSE[2], "b": WATER[4]}
DOZE = [
    "lllll....lllll.",
    "kkkkk....kkkkkk",
    "wkkw.....wkkww.",
    ".ww.......www..",
    "...............",
    "rk.........krr.",
    "rrk.......k.rr.",
    "...kkkkkkk.....",
]
HEAVE = [
    "kk..........kk.",
    "wkkk......kkkw.",
    "wkkww....wwkkw.",
    ".www......www..",
    "rrr........rrr.",
    "rr.kwkwkwk.rr..",
    "...kkkkkkk.....",
]
ROLL = [
    ".kk.........kk.",
    "wwkkk....kkkww.",
    "wkkww....wkkww.",
    ".www......www..",
    "...kkkkkkk.....",
    "..kmmmmmmmk....",
    "..kmtttttmk....",
    "...kkkkkkk.....",
]
OUCH = [
    "kk.........kk..",
    "..kkk...kkk....",
    "kk.........kk..",
    "rr.........rr..",
    "...kkkkkkk.....",
    "..kmtttttmk....",
    "...kkkkkkk.....",
]


def gill(a: Big, root: Pt, tip: Pt, bend: float, far: bool = False) -> None:
    """깃털처럼 갈라진 붉은 아가미 한 가닥"""
    mid = ((root[0] + tip[0]) / 2, (root[1] + tip[1]) / 2 - bend)
    a.limb([root, mid, tip], [1.9, 2.1, 1.1], RED[:3] if far else RED[1:], sep=INK, full=True, bias=0.1)
    if not far:
        s = spline([root, mid, tip], 12)
        for i in (7, 12, 17, 22):
            a.px([tuple(s[i])], ROSE[2])


def gills(a: Big, x: float, y: float, lift: float = 0) -> None:
    """양 볼 옆 세 가닥씩. lift는 치켜선 정도"""
    for dy, tx, ty in ((-3, -5.4, -6.4), (0, -7.6, -1.6), (3, -6.4, 3)):
        gill(a, (x - 8, y + dy), (x - 8 + tx, y + dy + ty - lift), 1, True)
    for dy, tx, ty in ((3, 8, 3.4), (0, 10.6, -2), (-3, 7.4, -8)):
        gill(a, (x + 9, y + dy), (x + 9 + tx, y + dy + ty - lift), 1.4)


def newt_head(a: Big, x: float, y: float, rows: Sequence[str], lift: float = 0) -> None:
    gills(a, x, y, lift)
    m = a.ell(x, y, 12, 7.8, NEWT, sep=INK, full=True, bias=0.1)
    # 정수리의 점무늬
    for dx, dy, r in ((7.4, -4, 1.7), (3.4, -6, 1.2), (9.6, 0, 1.1)):
        a.tone(m & (np.hypot(a.xx - a.at(x + dx, y + dy)[0], a.yy - a.at(x + dx, y + dy)[1]) <= r), NEWT, -1)
    face(a, x - 1, y + 1, rows, NEWT_C)


def pebble(a: Big, x: float, y: float, rx: float = 9, ry: float = 7.8, rot: float = 0) -> None:
    """이끼 낀 조약돌. rot은 구른 각도"""
    m = a.ell(x, y, rx, ry, STONE, sep=INK, full=True, rot=rot, bias=0.04)
    t = math.radians(rot)
    u, v = (a.xx - x) * math.cos(t) + (a.yy - y) * math.sin(t), -(a.xx - x) * math.sin(t) + (a.yy - y) * math.cos(t)
    top = m & (v < -ry * 0.34 + np.sin(u * 1.25 + 0.6) * 1.5)
    paint(a, top, LEAF[3])
    paint(a, top & ~np.roll(top, -1, 0), LEAF[2])
    paint(a, top & (np.floor(u * 1.1 + v * 2.3) % 4 == 0), LEAF[4])
    for du, dv in ((3, 2.6), (-3.4, 3.4)):
        x1, y1 = x + du * math.cos(t) - dv * math.sin(t), y + du * math.sin(t) + dv * math.cos(t)
        a.tone(m & (np.hypot(a.xx - x1, a.yy - y1) <= 1.2), STONE, -1)


def newt_arm(a: Big, pts: Sequence[Pt], grip: Pt, far: bool = False) -> None:
    """짧은 팔과 동글동글한 손가락 셋. grip은 손가락이 뻗는 쪽"""
    c = NEWT_FAR if far else NEWT
    x, y = pts[-1]
    for k in (-0.75, 0, 0.75):
        a.limb([(x, y), (x + grip[0] - grip[1] * k, y + grip[1] + grip[0] * k)], [1.2, 1.1], c[1:], sep=INK, full=True)
    a.limb(pts, [2.6, 2.3, 2.1][: len(pts)], c, sep=INK, full=True)


def newt_foot(a: Big, x: float, y: float, far: bool = False) -> None:
    c = NEWT_FAR if far else NEWT
    a.ell(x + 1.6, y - 0.6, 3.6, 2.4, c, sep=INK, full=True)
    for d in (-3.2, -1, 1):
        a.ell(x + d, y + 0.8, 1.2, 1.1, c[1:], bias=0.2)


def newt_body(a: Big, x: float, y: float, rx: float, ry: float) -> None:
    m = a.ell(x, y, rx, ry, NEWT, sep=INK, full=True)
    a.ell(x - rx * 0.26, y + 0.6, rx * 0.76, ry * 0.92, BELLY, clip=m, bias=0.06)
    for dx, dy, r in ((0.72, -0.36, 1.5), (0.84, 0.14, 1.2)):
        a.tone(m & (np.hypot(a.xx - x - rx * dx, a.yy - y - ry * dy) <= r), NEWT, -1)


def newt(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        a.limb([(31, 39), (40, 41), (44.4, 36 - b), (41, 29.6 - b)], [5, 3.6, 2.4, 0.9], NEWT, sep=INK, full=True)
        newt_body(a, 28, 34.6 + b * 0.4, 9.6 + b * 0.6, 9.2)
        newt_foot(a, 13, 43, True)
        newt_foot(a, 27, 43)
        newt_arm(a, [(17, 29 + b), (8, 31 + b)], (-1.6, 2), True)
        pebble(a, 14.6, 35.4 + b * 0.5)
        newt_head(a, 20, 21.6 + b, DOZE)
        newt_arm(a, [(28.4, 29.4 + b), (26, 34 + b), (20, 35.4 + b)], (-3, -0.4))
    elif f == 2:
        # 조약돌을 머리 위로 번쩍 든다
        a.limb([(33, 39), (41, 42), (45, 39), (44, 34)], [5, 3.4, 2.2, 0.9], NEWT, sep=INK, full=True)
        newt_body(a, 26, 36.6, 11.4, 7.6)
        newt_foot(a, 16, 43, True)
        newt_foot(a, 31, 43)
        newt_arm(a, [(14, 32), (6.6, 25), (12, 14)], (1.6, -1.8), True)
        pebble(a, 23, 9.6, 9.6, 7.4, -8)
        newt_head(a, 23, 27, HEAVE, 1)
        newt_arm(a, [(33, 34), (40.4, 27), (33, 14)], (-2, -1.8))
    elif f == 3:
        # 온몸을 쭉 뻗어 돌을 굴린다
        a.limb([(35, 34), (42, 32), (45, 26), (42, 20)], [4.6, 3.2, 2, 0.8], NEWT, sep=INK, full=True)
        a.limb([(37, 36), (42, 41)], [3.2, 2.4], NEWT_FAR, sep=INK, full=True)
        newt_foot(a, 41, 43, True)
        m = a.limb([(27, 32), (33, 33), (37, 34)], [7, 7.6, 5.6], NEWT, sep=INK, full=True)
        a.limb([(25, 36), (32, 38), (36, 38)], [4, 4.4, 2.6], BELLY, clip=m)
        a.limb([(33, 38), (30, 42)], [3.4, 2.4], NEWT, sep=INK, full=True)
        newt_foot(a, 28, 43)
        newt_arm(a, [(20, 32), (15, 31)], (-3, 0), True)
        newt_head(a, 27, 23, ROLL, 1)
        pebble(a, 9.6, 36, 8, 8, -120)
        newt_arm(a, [(28, 33), (23, 36), (18, 35.4)], (-3, 0))
    else:
        # 떨어뜨린 돌이 제 머리에 얹혔다
        a.limb([(33, 39), (40, 38), (43, 31), (39, 25)], [5, 3.6, 2.4, 0.9], NEWT, sep=INK, full=True)
        newt_body(a, 27, 36.4, 11, 7.8)
        newt_foot(a, 15, 42, True)
        newt_foot(a, 32, 43)
        newt_arm(a, [(17, 33), (9, 35), (5, 32)], (-2, -1.8), True)
        a.pose(8, (25, 28))
        newt_head(a, 24, 27, OUCH, -5)
        a.pose()
        pebble(a, 27, 14, 9, 7, 24)
        newt_arm(a, [(35, 34), (41, 37), (44, 34)], (1, -2.4))
    settle(a)
    if f == 3:
        for x0, x1, y in ((1, 4, 26), (17, 20, 45)):
            a.cv.line([(x0, y - 1), (x1, y - 1)], STEEL[4])
    if f == 4:
        drops(a, [(12, 13, 1), (41, 14, 1)])
    return a


# ---------------------------------------------------------------- 가재
SHELL = [RED[0], RED[1], RED[2], RED[3]]
SHELL_FAR = [RED[0], RED[1], RED[2]]
EDGE = [STEEL[2], STEEL[3], STEEL[4], WHITE]
SASH = [BLUE[1], BLUE[2], BLUE[3]]
CRAY_C = {"k": INK, "w": WHITE, "o": FOX[2], "O": FOX[3], "m": RED[0], "t": ROSE[2]}
WARY = [
    "kkk.....kkk.",
    "wkkkk.kkkkww",
    "wkkww.wkkwww",
    ".www...www..",
    "...OOoO.....",
    ".OOo..oOO...",
    ".o......o...",
]
THRUST = [
    "kk.......kk.",
    "wkkk...kkkww",
    "wkkww.wkkwww",
    ".www...www..",
    ".OOkkkkkOO..",
    "OokwwwwwkoO.",
    "..kmmmmmk...",
    "...kkkkk....",
]
FLIP = [
    "ww.......ww.",
    "..ww...ww...",
    "ww.......ww.",
    "...OOoO.....",
    ".OOkkkkOO...",
    "..kmttmk....",
    "...kkkk.....",
]


def tail_fan(a: Big, pts: Sequence[Pt], rr: Sequence[float], ang: float, spread: float = 1) -> None:
    """마디 진 배와 부채꼴 꼬리. ang은 꼬리가 벌어지는 쪽(0이 오른쪽, 위가 +)"""
    end = pts[-1]
    for k in (-1, 1, 0):
        t = ang + k * 62 * spread
        m = a.limb([end, polar(end, t, 4.6), polar(end, t, 7.8)], [1.4, 2.5, 2.5], SHELL[1:], sep=INK, full=True, bias=0.24)
        a.line([polar(end, t, 3), polar(end, t, 7)], RED[1], m)
        # 끝에 옅은 술을 달아야 몸통과 같은 붉은색 사이에서 부채로 읽힌다
        far = np.hypot(a.xx - a.at(*end)[0], a.yy - a.at(*end)[1])
        paint(a, m & (far > 8.9), FOX[3])
    m = a.limb(pts, rr, SHELL, sep=INK, full=True)
    _, t = along(a, pts, rr)
    a.tone(m & (((t * 4.6) % 1.0) < 0.26), SHELL, -1)
    paint(a, m & (((t * 4.6) % 1.0) < 0.1), INK)


def shield_claw(a: Big, x: float, y: float, ang: float, k: float = 1) -> None:
    """방패로 쓰는 넓적한 집게. 놋쇠 징을 박았다"""
    keep = a.ang, a.piv, a.off
    a.pose(ang, (0, 0), (x, y))
    m = a.shape([(p * k, q * k) for p, q in ((-5, 8), (-7.4, 1), (-7, -6), (-3.4, -11), (-1, -11), (0.6, -5), (2, -10), (5, -9), (7.4, -3), (7.2, 3), (4, 8), (0, 9.6))])
    a.puff(m, SHELL, 6, sep=INK, full=True)
    a.line([(0.6 * k, -5 * k), (0.4 * k, -1 * k)], INK, m)
    a.ell(0, 2.6 * k, 3.2 * k, 3.2 * k, BRASS[1:], sep=INK, full=True)
    for p, q in ((-4.4, -4), (4.6, -4)):
        a.px([(p * k, q * k)], BRASS[3])
    a.ang, a.piv, a.off = keep


def sword_claw(a: Big, x: float, y: float, ang: float, ln: float = 20) -> None:
    """칼로 쓰는 긴 집게. 한쪽 가락이 칼날처럼 희다. ang은 날이 향하는 쪽(0이 오른쪽)"""
    tip, mid = polar((x, y), ang, ln), polar((x, y), ang + 6, ln * 0.55)
    side = polar((x, y), ang - 50, 4)
    a.limb([side, polar(side, ang + 2, ln * 0.3), polar(side, ang + 24, ln * 0.5)], [1.9, 1.5, 0.5], SHELL, sep=INK, full=True)
    a.limb([(x, y), mid, tip], [2.4, 2.1, 0.5], EDGE, sep=INK, full=True, bias=0.05)
    a.ell(x, y, 3.8, 3.6, SHELL, sep=INK, full=True)
    a.line([polar((x, y), ang + 74, 3), polar((x, y), ang - 74, 3)], BRASS[2])


def cray_arm(a: Big, pts: Sequence[Pt], far: bool = False) -> None:
    a.limb(pts, [2.2, 2, 2][: len(pts)], SHELL_FAR if far else SHELL[1:], sep=INK, full=True, bias=0 if far else 0.12)


def cray_leg(a: Big, pts: Sequence[Pt], far: bool = False) -> None:
    a.limb(pts, [1.7, 1.4, 0.9], SHELL_FAR if far else SHELL[1:], sep=INK, full=True)


def whip(a: Big, pts: Sequence[Pt]) -> None:
    """긴 더듬이"""
    a.limb(pts, [1.0] * (len(pts) - 1) + [0.6], [RED[2], FOX[2]], sep=INK, full=True)


def cray_body(a: Big, hip: Pt, neck: Pt) -> None:
    """등딱지와 허리에 두른 전대"""
    m = a.limb([hip, ((hip[0] + neck[0]) / 2 + 0.6, (hip[1] + neck[1]) / 2), neck], [6, 7, 6], SHELL, sep=INK, full=True, bias=-0.16)
    ax, ay = neck[0] - hip[0], neck[1] - hip[1]
    n = math.hypot(ax, ay)
    v = ((a.xx - hip[0]) * ax + (a.yy - hip[1]) * ay) / n
    belt = m & (v > -1.4) & (v < 2.4)
    paint(a, belt, SASH[1])
    paint(a, belt & (v > 1.2), SASH[2])
    paint(a, m & ((np.abs(v + 2) < 0.5) | (np.abs(v - 3) < 0.5)), INK)


def knot(a: Big, x: float, y: float, sway: float = 0) -> None:
    a.limb([(x, y), (x + 2 + sway, y + 4), (x + 1.6 + sway * 1.8, y + 7.4)], [1.2, 1.5, 1.3], SASH, sep=INK, full=True)
    a.ell(x, y, 1.9, 1.9, SASH, sep=INK, full=True)


def cray_head(a: Big, x: float, y: float, rows: Sequence[str]) -> None:
    """이마의 뾰족한 뿔이 투구 노릇을 한다. 밑동에 놋쇠 띠를 둘렀다"""
    a.limb([(x + 1, y - 5), (x - 1.6, y - 8), (x - 5.6, y - 10.2)], [4, 2.4, 0.6], SHELL, sep=INK, full=True)
    a.ell(x, y, 8.2, 7.4, SHELL, sep=INK, full=True, bias=0.06)
    a.limb([(x - 7, y - 3.6), (x, y - 5), (x + 7.4, y - 3.6)], [1.1, 1.2, 1.1], BRASS[1:], sep=INK, full=True)
    face(a, x - 0.8, y + 1.6, rows, CRAY_C)


def crayfish(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        # 발은 앞에 버티고 몸은 뒤로 빠졌다
        b = f
        tail_fan(a, [(28, 36 + b * 0.5), (33, 40), (37, 39)], [4.6, 3.8, 2.8], 20 + b * 4)
        sword_claw(a, 41, 23 + b, 86 + b * 3, 16)
        cray_arm(a, [(34, 25 + b), (39, 27 + b), (41, 24 + b)], True)
        cray_leg(a, [(26, 36 + b), (19, 39 + b), (19, 43.6)], True)
        whip(a, [(27, 13 + b), (20, 8.6 + b), (10, 8 + b), (4, 12.6 + b * 2)])
        cray_body(a, (24, 35 + b * 0.5), (31, 23 + b))
        for hx, fx in ((24, 14), (27, 24)):
            cray_leg(a, [(hx, 36 + b * 0.5), (fx + 1, 37 + b * 0.5), (fx, 43.6)])
        cray_head(a, 30, 17 + b, WARY)
        cray_arm(a, [(25, 27 + b), (19, 31 + b), (13, 30 + b)])
        shield_claw(a, 9.4, 27 + b, -6)
        knot(a, 30, 32 + b)
    elif f == 2:
        # 방패 뒤로 얼굴을 숨기고 눈만 내놓는다
        tail_fan(a, [(32, 38), (35, 41), (38, 40)], [4.6, 3.6, 2.6], 24)
        sword_claw(a, 42, 25, 86, 21)
        cray_arm(a, [(36, 29), (41, 30), (42, 26)], True)
        cray_leg(a, [(28, 38), (22, 40), (22, 43.6)], True)
        whip(a, [(29, 17), (24, 10), (15, 8), (8, 12)])
        cray_body(a, (30, 37), (32, 29))
        for hx, fx in ((25, 15), (28, 27)):
            cray_leg(a, [(hx, 39), (fx + 1, 40), (fx, 43.6)])
        cray_head(a, 30, 23, WARY)
        cray_arm(a, [(29, 34), (25, 38), (21, 35)])
        shield_claw(a, 19.6, 30.4, 4, 1.12)
        knot(a, 35, 37, 1)
    elif f == 3:
        # 물러났다가 한달음에 되찌른다
        tail_fan(a, [(33, 32), (36, 34), (38.6, 32.6)], [4.6, 3.8, 2.6], 8)
        cray_leg(a, [(31, 35), (35, 39), (41, 43.6)], True)
        shield_claw(a, 40, 14.6, 34, 0.74)
        cray_arm(a, [(30, 26), (36, 25), (38.6, 20)], True)
        whip(a, [(24, 11), (26, 5), (32, 2), (39, 3)])
        cray_body(a, (32, 32), (27, 24))
        for p in ([(27, 35), (22, 38), (16, 43.6)], [(30, 36), (29, 40), (26, 43.6)]):
            cray_leg(a, p)
        cray_head(a, 25, 17.6, THRUST)
        sword_claw(a, 20.4, 31.4, 183, 19)
        cray_arm(a, [(30, 27), (26, 32), (21.4, 31.6)])
        knot(a, 34, 31, 3)
    else:
        # 엉덩방아를 찧고 제 집게에 더듬이를 물렸다
        tail_fan(a, [(31, 38), (35, 41), (38, 39.6)], [4.6, 3.6, 2.6], 22)
        sword_claw(a, 41, 23, 96, 15)
        cray_arm(a, [(35, 27), (40, 28), (41, 24)], True)
        cray_body(a, (30, 37), (32, 27))
        for p in ([(25, 37), (18, 35), (13, 38)], [(26, 40), (19, 41), (13, 43.4)]):
            cray_leg(a, p)
        a.pose(12, (30, 22))
        cray_head(a, 29, 20, FLIP)
        a.pose()
        whip(a, [(26, 12), (21, 6), (14, 7), (10, 13), (9, 19)])
        cray_arm(a, [(28, 31), (20, 33), (13, 30)])
        shield_claw(a, 9, 24, -8, 0.9)
        knot(a, 34, 37, 3)
    settle(a)
    if f == 3:
        for x0, x1, y in ((3, 9, 25), (5, 10, 39)):
            a.cv.line([(x0, y), (x1, y)], STEEL[4])
    if f == 4:
        a.cv.grid(18, 11, [".k.k.", "kykyk", ".kyk.", "kykyk", ".k.k."], {"k": INK, "y": BRASS[3]})
    return a


# ---------------------------------------------------------------- 장구애비
BUG = [DIRT[0], DIRT[1], DIRT[2], DIRT[3]]
BUG_LIT = [DIRT[1], DIRT[2], DIRT[3], DIRT[4]]
# 낫은 차가운 쇳빛, 북면은 따뜻한 가죽빛이라야 겹쳐도 갈린다
BLADE = [STEEL[2], STEEL[3], STEEL[4]]
SKIN = [PAPER[2], PAPER[3], IV[3]]
LID = [PAPER[1], PAPER[2], PAPER[3]]
BUG_C = {"k": INK, "w": WHITE, "r": ROSE[1], "m": RED[0], "t": ROSE[2]}
# 눈은 머리 밖으로 불거져 있어 따로 찍고, 여기에는 입만 적는다
BUG_MOUTH = {
    "merry": ["k....k", ".kkkk."],
    "beat": ["kkkkkk", "kmmmmk", ".kttk.", "..kk.."],
    "snatch": ["kkkkkk", "kwkwkk", "kmmmmk", ".kkkk."],
    "bonk": [".kkkk.", "kmttmk", ".kkkk."],
}
BUG_EYE = {
    "merry": ["....", ".kk.", ".kwk", ".kkk", ".kk."],
    "snatch": ["....", "k...", "kkk.", ".kk.", ".kk."],
}


def siphon(a: Big, pts: Sequence[Pt]) -> None:
    """꼬리처럼 곧게 선 긴 숨대. 마디가 있는 빨대 같다"""
    rr = [1.6] + [1.3] * (len(pts) - 2) + [0.9]
    m = a.limb(pts, rr, [PAPER[0], PAPER[1], PAPER[3]], sep=INK, full=True)
    _, t = along(a, pts, rr)
    paint(a, m & ((t * 5.4) % 1 < 0.14), DIRT[1])


def bug_leg(a: Big, hip: Pt, knee: Pt, x: float, y: float = 43) -> None:
    """가는 다리에 흰 행전을 치고 짚신을 신었다"""
    a.limb([hip, knee, (x, y - 1.6)], [1.7, 1.6, 1.4], BUG_LIT, sep=INK, full=True)
    a.limb([((knee[0] + x) / 2, (knee[1] + y - 1.6) / 2), (x, y - 1.6)], [1.7, 1.6], [IV[2], IV[3]])
    a.limb([(x + 0.8, y), (x - 2.6, y + 0.2)], [1.5, 1.2], [PAPER[0], PAPER[1], PAPER[2]], sep=INK, full=True)


def bug_back(a: Big, x: float, y: float, rot: float) -> None:
    """납작한 등딱지와 어깨에 엇걸어 맨 삼색 띠"""
    a.pose(rot, (0, 0), (x, y))
    m = a.shape([(-5, -11), (3, -12), (8, -6), (8.4, 3), (4, 12), (0, 14), (-5, 9), (-8, 0)])
    a.puff(m, BUG, 7, sep=INK, full=True)
    a.line([(2, -11), (4, 0), (1, 13)], BUG[0], m)
    for i, c in enumerate((RED[2], BRASS[2], BLUE[3])):
        a.line([(-9, 2 + i), (8, -9 + i)], c, m)
    a.pose()


def janggu(a: Big, x: float, y: float, rot: float = 0, k: float = 1) -> None:
    """허리가 잘록한 장구. 흰 가죽 두 짝을 조임줄로 엮었다"""
    a.pose(rot, (0, 0), (x, y))
    m = a.shape([(p * k, q * k) for p, q in ((-11, -6.4), (-7, -5.4), (-2.4, -2.4), (2.4, -2.4), (7, -5.4), (11, -6.4), (11, 6.4), (7, 5.4), (2.4, 2.4), (-2.4, 2.4), (-7, 5.4), (-11, 6.4))], False)
    a.puff(m, [LACQ[1], RED[1], RED[2], RED[3]], 5, sep=INK, full=True)
    for q0, q1 in ((-5, -1), (-1.4, 1.4), (2.4, 0)):
        a.line([(-10 * k, q0 * k), (0, q1 * k), (10 * k, q0 * k)], PAPER[3], m)
    a.limb([(0, -2 * k), (0, 2 * k)], [1.5 * k] * 2, BRASS[1:], clip=m)
    for s in (1, -1):
        a.ell(s * 11.4 * k, 0, 2.6 * k, 7.2 * k, SKIN, sep=INK, full=True, bias=0.1)
    a.ell(-11.8 * k, 0, 1.2 * k, 3 * k, [PAPER[2]])
    a.pose()


def sickle(a: Big, pts: Sequence[Pt], hook: Sequence[Pt], far: bool = False) -> None:
    """낫 같은 앞다리. 가는 마디 끝에 크게 휜 날이 달렸다"""
    a.limb(hook, [1.6, 2.1, 0.5], BLADE[:2] if far else BLADE, sep=INK, full=True)
    a.limb(pts, [1.7, 1.9, 1.5][: len(pts)], BUG[:3] if far else BUG_LIT, sep=INK, full=True)
    a.ell(*pts[-1], 1.8, 1.8, BUG[1:] if far else BUG_LIT[1:], sep=INK, full=True)


def cone_hat(a: Big, x: float, y: float, rot: float = 0) -> None:
    """종이꽃 세 송이를 단 고깔"""
    a.pose(rot, (0, 0), (x, y))
    m = a.shape([(-8, 2), (-5, -3), (1.4, -7.6), (5.4, -4), (8, 1.4), (0, 3)], False)
    a.puff(m, [IV[1], IV[2], IV[3], WHITE], 5, sep=INK, full=True)
    a.line([(1.4, -10), (2, 2)], IV[1], m)
    for p, q, c in ((1.4, -7, RED), (-5.4, -1.4, [BRASS[1], BRASS[2], BRASS[3]]), (6, -1.6, BLUE[1:4])):
        a.ell(p, q, 2.35, 2.35, c[-3:], sep=INK, full=True, bias=0.1)
    a.pose()


def bug_head(a: Big, x: float, y: float, mood: str, hat: float = -6, off: Pt = (0, 0)) -> None:
    """턱이 뾰족하고 겹눈이 옆으로 불거진 머리"""
    m = a.shape([(x - 7, y - 4), (x, y - 6.4), (x + 7, y - 4), (x + 6.4, y + 2), (x + 1.6, y + 7), (x - 3, y + 7.4), (x - 6.6, y + 2)])
    a.puff(m, BUG_LIT, 6, sep=INK, full=True, bias=0.1)
    # 주둥이 둘레가 밝아야 입이 수염으로 보이지 않는다
    a.ell(x - 1, y + 4.4, 5.4, 3.8, [DIRT[3], DIRT[4], DIRT[5]], clip=m, bias=0.1)
    for dx, r in ((-5.6, 3.5), (5, 4)):
        shut = mood in ("beat", "bonk")
        a.ell(x + dx, y - 0.6, r, r, LID if shut else [IV[3], WHITE], sep=INK, full=True, bias=0.3)
        if mood == "beat":
            a.stamp(x + dx, y - 0.6, [(-2, 1), (-1, 0), (0, -1), (1, 0), (2, 1)], INK)
        elif mood == "bonk":
            s = 1 if dx < 0 else -1
            a.stamp(x + dx, y - 0.6, [(s * (1 - abs(j)), j) for j in range(-2, 3)], INK)
        else:
            rows = BUG_EYE[mood]
            a.grid(x + dx - 2, y - 3, [r[::-1] for r in rows] if mood == "snatch" and dx > 0 else rows, BUG_C)
    a.px([(x - 8, y + 4), (x - 7, y + 4), (x + 5, y + 4), (x + 6, y + 4)], ROSE[1])
    a.grid(x - 4, y + 3, BUG_MOUTH[mood], BUG_C)
    cone_hat(a, x + 0.6 + off[0], y - 6 + off[1], hat)


def waterbug(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        siphon(a, [(33, 36 + b), (43.4, 6 + b)])
        bug_leg(a, (31, 36), (33, 39), 33)
        bug_leg(a, (24, 36), (22, 39), 21)
        bug_back(a, 28, 26 + b, 6)
        sickle(a, [(17, 25 + b), (10, 28 + b), (6, 23 + b * 2)], [(6, 23 + b * 2), (2, 17 + b * 2), (9, 13 + b * 2)], True)
        bug_head(a, 20, 20 + b, "merry")
        janggu(a, 18, 32.4 + b, -4)
        sickle(a, [(28, 26 + b), (36, 28 + b), (37, 23 + b * 2)], [(37, 23 + b * 2), (41, 28 + b * 2), (34, 33 + b)])
    elif f == 2:
        # 신나게 장구를 두드린다
        siphon(a, [(34, 36), (44, 11)])
        bug_leg(a, (31, 37), (35, 38), 35)
        bug_leg(a, (24, 37), (18, 37), 17, 41)
        bug_back(a, 28, 28, 0)
        sickle(a, [(17, 25), (9, 23), (7, 17)], [(7, 17), (2, 11), (9, 7)], True)
        bug_head(a, 21, 20.6, "beat", 6)
        janggu(a, 19, 33.6, 8)
        sickle(a, [(29, 28), (37, 26), (38, 30)], [(38, 30), (40, 36), (33, 38)])
    elif f == 3:
        # 앞다리를 길게 뻗어 낚아챈다
        siphon(a, [(37, 33), (45, 8)])
        bug_leg(a, (35, 36), (40, 39), 42)
        bug_leg(a, (29, 36), (24, 39), 22)
        bug_back(a, 32, 26, -12)
        janggu(a, 34, 34, -28, 0.86)
        sickle(a, [(23, 28), (17, 34), (12, 33)], [(12, 33), (5, 33), (4, 40)], True)
        bug_head(a, 26, 18.6, "snatch", -14)
        sickle(a, [(31, 27), (22, 30), (12, 23)], [(12, 23), (3, 18), (3, 30)])
    else:
        siphon(a, [(34, 36), (39, 27), (37, 21), (44, 12)])
        bug_leg(a, (31, 36), (36, 37), 38)
        bug_leg(a, (25, 36), (18, 37), 13, 40)
        bug_back(a, 29, 27, 10)
        sickle(a, [(18, 26), (11, 27), (7, 22)], [(7, 22), (2, 16), (8, 11)], True)
        # 장구가 턱밑까지 튀어 올라 얼굴을 받친다
        janggu(a, 22, 32.6, 24)
        bug_head(a, 22, 20, "bonk", 26, (3, -2))
        sickle(a, [(31, 28), (37, 32), (41, 30)], [(41, 30), (46, 34), (41, 40)])
    settle(a)
    if f == 2:
        for q in ([(3, 27), (1, 25)], [(2, 32), (1, 32)], [(4, 38), (2, 40)]):
            a.cv.line(q, BRASS[3])
    if f == 3:
        for q in ([(16, 14), (9, 13)], [(15, 17), (8, 15)]):
            a.cv.line(q, PAPER[3])
    return a


# ---------------------------------------------------------------- 동굴물고기
PALE = [IV[1], IV[2], IV[3], WHITE]
FIN = [ROSE[1], ROSE[2], GLOW]
CONCH = [FOX[1], FOX[2], FOX[3], GLOW]
POOL = [WATER[1], WATER[2], WATER[3]]
CAVE_C = {"k": INK, "p": ROSE[2], "s": IV[0], "m": RED[0], "t": ROSE[1], "w": WHITE}
# 눈이 있을 자리에는 옅게 팬 자국만 있다
HARK = [
    "s....s....s....s",
    ".ssss......ssss.",
    "................",
    "ppp..........ppp",
    "ppp..........ppp",
]
SINK = [
    "..ss......ss....",
    ".s..s....s..s...",
    "................",
    "ppp........ppp..",
]
SPLAT = [
    "ss..........ss..",
    "..sss....sss....",
    "ss..........ss..",
    "ppp........ppp..",
    "ppp........ppp..",
]


def pool(a: Big, cx: float = 24, rx: float = 21.4) -> tuple[np.ndarray, np.ndarray]:
    """물웅덩이. (웅덩이 영역, 몸이 보이는 영역)을 돌려준다"""
    m = a.ell(cx, 39.6, rx, 4.9, POOL, bias=-0.05)
    d = np.hypot((a.xx - cx) / rx, (a.yy - 39.6) / 4.9)
    paint(a, m & (d > 0.86), WATER[1])
    paint(a, m & (d > 0.86) & (a.yy < 38), WATER[3])
    return m, a.yy < 39.6 + 1.4 * np.sqrt(np.clip(1 - ((a.xx - cx) / rx) ** 2, 0, 1))


def ripple(a: Big, m: np.ndarray, r: Sequence[tuple[float, float, float]]) -> None:
    """몸을 따라 번지는 물결. (가운데 x, 반폭, 처짐)"""
    for cx, w, h in r:
        q = [(cx + w * math.cos(t), 40 + h * math.sin(t)) for t in np.linspace(0.12, math.pi - 0.12, 14)]
        a.line(q, WATER[4], m)


def whisker(a: Big, pts: Sequence[Pt], far: bool = False) -> None:
    """더듬는 긴 수염"""
    a.limb(pts, [1.0] + [0.7] * (len(pts) - 1), [ROSE[1] if far else ROSE[2]], sep=INK, full=True)


def lips(a: Big, x: float, y: float, w: float, curl: float = 1.4, gape: float = 0) -> None:
    """두툼한 분홍 입술. curl은 입꼬리가 올라간 정도, gape는 벌린 높이"""
    q = [(x - w, y - curl), (x - w * 0.4, y), (x + w * 0.4, y), (x + w, y - curl)]
    if gape:
        a.ell(x, y, w, gape + 1.8, FIN, sep=INK, full=True, bias=0.1)
        a.ell(x, y, w - 2, gape, [RED[0]], sep=INK, full=True)
        a.ell(x, y + gape * 0.6, w - 4, gape * 0.5, [ROSE[1]])
        return
    a.limb(q, [1.9, 2.5, 2.5, 1.9], FIN, sep=INK, full=True, bias=0.12)
    a.line([(x - w - 1, y - curl), *q[1:3], (x + w + 1, y - curl)], INK)


def scales(a: Big, m: np.ndarray, pts: Sequence[Pt]) -> None:
    """등 쪽에만 성글게 난 비늘"""
    for x, y in pts:
        a.line([(x, y), (x + 1, y + 1), (x + 2, y + 1), (x + 3, y)], IV[1], m)


def fin(a: Big, pts: Sequence[Pt], ribs: Sequence[tuple[Pt, Pt]]) -> None:
    m = a.shape(pts)
    a.puff(m, FIN, 4, sep=INK, full=True, bias=0.1)
    for p, q in ribs:
        a.line([p, q], ROSE[1], m)


def conch(a: Big, x: float, y: float, rot: float, k: float = 1) -> None:
    """귀나팔로 쓰는 소라. 넓은 입이 왼쪽"""
    a.pose(rot, (0, 0), (x, y))
    pts, rr = [(-3 * k, 0), (2 * k, 0), (6 * k, -0.6 * k), (10 * k, -1 * k)], [4.6 * k, 4 * k, 2.6 * k, 0.6]
    m = a.limb(pts, rr, CONCH, sep=INK, full=True)
    _, t = along(a, pts, rr)
    paint(a, m & ((t * 4) % 1 < 0.2) & (t > 0.1), FOX[0])
    a.ell(-4.4 * k, 0, 2 * k, 3.6 * k, [ROSE[0], ROSE[1]], sep=INK, full=True)
    a.pose()


def cavefish(f: int) -> Big:
    a = Big(48, 48)
    m, dry = pool(a)
    if f in (0, 1):
        b = f + 4  # 물에 잠긴 깊이
        # 물 밖으로 살짝 나온 꼬리
        fin(a, [(38, 41), (39, 36), (43, 30 + b), (46, 28 + b), (45, 34), (46, 40)], [((41, 39), (45, 30 + b)), ((42, 40), (45, 37))])
        # 등지느러미
        fin(a, [(17, 14 + b), (20, 7 + b), (24, 10 + b), (29, 8 + b), (31, 13 + b), (36, 15 + b), (33, 21 + b), (22, 19 + b)], [((22, 15 + b), (20.6, 9 + b)), ((27, 16 + b), (28.6, 10 + b))])
        whisker(a, [(10, 25 + b), (5, 20 + b), (2, 24 + b), (3, 30 + b)], True)
        body = a.limb([(26, 44), (25, 34 + b * 0.5), (21, 25 + b)], [13.4, 13, 12.4], PALE, sep=INK, full=True, bias=0.16, clip=dry)
        scales(a, body, [(27, 36), (31, 34), (33, 37), (25, 39)])
        face(a, 18, 22.4 + b, HARK, CAVE_C)
        whisker(a, [(9.6, 29 + b), (5, 32 + b), (5, 37), (2, 39)])
        lips(a, 17, 30 + b, 6.4)
        whisker(a, [(24.4, 30 + b), (28, 33 + b), (29, 37), (34, 41)])
        # 소라를 귀나팔처럼 대고 듣는다
        conch(a, 35, 19 + b, -30)
        a.limb([(34, 35 + b), (39, 31 + b), (37.4, 24 + b)], [3, 3.2, 2.2], FIN, sep=INK, full=True, bias=0.1)
        a.line([(36, 33 + b), (38, 27 + b)], ROSE[1])
        ripple(a, m, [(25, 15, 2.6)])
    elif f == 2:
        # 숨을 머금고 가라앉는다. 소라만 잠망경처럼 내민다
        fin(a, [(38, 40), (39, 35), (43, 31), (45, 30), (44, 35), (45, 40)], [((41, 39), (44, 32))])
        fin(a, [(17, 29), (19, 21), (23, 24), (27, 22), (29, 27), (31, 32), (22, 33)], [((21, 29), (19.6, 23)), ((25, 29), (26.6, 24))])
        whisker(a, [(12, 34), (7, 28), (3, 31), (3, 37)], True)
        a.limb([(34, 39), (36, 32), (35, 24)], [3, 2.8, 2.2], FIN, sep=INK, full=True)
        conch(a, 34, 21, -8)
        a.ell(22, 38, 15, 10.4, PALE, sep=INK, full=True, bias=0.16, clip=dry)
        face(a, 19, 34.6, SINK, CAVE_C)
        whisker(a, [(10, 37), (7, 36), (5, 39), (3, 41)])
        whisker(a, [(27, 38), (31, 36), (33, 39), (37, 41)])
        a.limb([(13, 40), (24, 40)], [1.8, 1.8], FIN, sep=INK, full=True, clip=dry)
        ripple(a, m, [(22, 17, 2.8), (22, 12, 1.6)])
    elif f == 3:
        # 입을 있는 대로 벌리고 덮친다
        fin(a, [(36, 20), (41, 12), (45, 18), (43, 27), (38, 30)], [((38, 21), (43, 16)), ((39, 26), (43, 22))])
        whisker(a, [(22, 10), (28, 4), (36, 3), (41, 6)], True)
        a.limb([(33, 44), (35, 32), (29, 22), (21, 20)], [10, 11, 12, 12], PALE, sep=INK, full=True, bias=0.14, clip=dry)
        maw = a.ell(13.4, 22, 10.4, 13, [RED[0]], sep=INK, full=True)
        lip = np.hypot((a.xx - 13.4) / 10.4, (a.yy - 22) / 13)
        paint(a, maw & (lip > 0.84), ROSE[2])
        paint(a, maw & (lip > 0.84) & (a.xx + a.yy < 28), GLOW)
        paint(a, maw & (lip > 0.76) & (lip <= 0.84), INK)
        a.ell(14, 31, 6, 5, [RED[2], ROSE[1], ROSE[2]], clip=maw & (lip < 0.76))
        a.px([(25, 15), (26, 14), (27, 14), (28, 14), (29, 14), (30, 15)], IV[0])
        for i in (0, 1):
            a.px([(27 + i, 20), (27 + i, 21)], ROSE[2])
        whisker(a, [(22, 32), (27, 36), (34, 36), (39, 33)])
        fin(a, [(30, 26), (37, 25), (42, 30), (38, 33), (31, 31)], [((32, 28), (39, 30))])
        ripple(a, m, [(34, 11, 2.6)])
    else:
        # 소라가 머리에 푹 꽂혔다. 수염은 놀라 꼬불꼬불 말린다
        fin(a, [(38, 40), (40, 35), (45, 32), (44, 36), (46, 40)], [((40, 39), (44, 34))])
        whisker(a, [(15, 25), (9, 20), (5, 23), (8, 26), (10, 22)], True)
        body = a.limb([(27, 44), (27, 35), (26, 26)], [13.4, 13, 12.4], PALE, sep=INK, full=True, bias=0.16, clip=dry)
        scales(a, body, [(34, 35), (35, 38), (31, 39)])
        a.pose(10, (26, 26))
        face(a, 25, 24, SPLAT, CAVE_C)
        whisker(a, [(16, 33), (11, 33), (9, 37), (13, 38)])
        whisker(a, [(32, 32), (37, 33), (39, 28), (35, 27)])
        lips(a, 24, 31, 5.6, 0, 2.6)
        a.pose()
        conch(a, 31, 13, -76)
        fin(a, [(14, 39), (8, 33), (3, 33), (3, 37), (8, 41)], [((12, 38), (5, 35))])
        ripple(a, m, [(27, 15, 2.6)])
    settle(a)
    if f == 3:
        drops(a, [(3, 38, 2), (3, 8, 1)])
    if f == 4:
        drops(a, [(6, 9, 1), (43, 20, 2), (40, 9, 1)])
    return a


# ================================================================ 우물 안 개구리
FW, FH, OX = 128, 112, 66
MINT = [HEAL[0], HEAL[1], HEAL[2], HEAL[3]]
MINT_FAR = [HEAL[0], HEAL[1], HEAL[2]]
THROAT = [PAPER[1], PAPER[2], PAPER[3], IV[3]]
MOSS = [LEAF[0], GRASS[1], GRASS[3], GRASS[4], GRASS[5]]
WOOD = [DIRT[0], DIRT[1], DIRT[2], DIRT[3], DIRT[4]]
STRAW = [PAPER[0], PAPER[1], PAPER[2], PAPER[3]]
SHINE = P["fire"][4]


def local(a: Big, x: float, y: float) -> tuple[np.ndarray, np.ndarray]:
    """지금 자세에서 (x, y)를 원점으로 본 좌표"""
    x0, y0 = a.at(x, y)
    c, s = math.cos(a.ang), math.sin(a.ang)
    dx, dy = a.xx - x0, a.yy - y0
    return dx * c + dy * s, -dx * s + dy * c


def swap(a: Big, m: np.ndarray, old: Ramp, new: Ramp) -> None:
    """명암은 그대로 두고 색 계열만 바꾼다"""
    src = np.array(a.cv.im)
    for p, q in zip(old, new):
        paint(a, m & (src == rgba(p)).all(-1), q)


def cord(a: Big, pts: Sequence[Pt], w: float = 1.7) -> None:
    """짚으로 꼰 두레박 줄"""
    m = a.limb(pts, [w] * len(pts), STRAW, sep=INK, full=True)
    paint(a, m & ((a.xx + a.yy) % 4 == 0), DIRT[2])


def staves(a: Big, m: np.ndarray, top: float, low: float, y0: float, y1: float, n: int, cx: float = 0) -> None:
    """널쪽 사이의 틈. 위아래 반폭이 다르면 비스듬히 선다"""
    for i in range(-n, n + 1):
        k = i / (n + 0.5)
        k = math.sin(k * math.pi / 2)
        a.line([(cx + top * k, y0), (cx + low * k, y1)], DIRT[0], m)


def bucket(a: Big, x: float, y: float, rot: float = 0, water: bool = True) -> None:
    """커다란 나무 두레박. (x, y)는 밑바닥 가운데"""
    keep = a.ang, a.piv, a.off
    a.pose(rot, (0, 0), (x, y))
    arc = [(math.cos(t) * 21, -4 + math.sin(t) * 4) for t in np.linspace(0, math.pi, 13)]
    m = a.shape([(-26, -23), *[(math.cos(t) * 26, -23 - math.sin(t) * 5) for t in np.linspace(math.pi, 0, 13)], (26, -23), *arc], False)
    a.puff(m, WOOD, 14, sep=INK, full=True, bias=0.02)
    staves(a, m, 26, 21, -23, 1, 5)
    # 대나무 테 두 줄
    for t, w in ((-16.4, 25), (-7, 22.6)):
        q = [(math.cos(k) * w, t + math.sin(k) * 4.6) for k in np.linspace(0, math.pi, 13)]
        h = a.limb(q, [1.5] * 13, [BRASS[0], BRASS[1], BRASS[2]], sep=DIRT[0], full=True, clip=m)
        paint(a, h & ((np.floor(a.xx * 0.5) % 6) == 0), BRASS[0])
    # 이끼가 타고 오른 자리
    u, v = local(a, 0, 0)
    moss = m & (v > -7 + np.sin(u * 0.55) * 3 + np.sin(u * 1.7) * 1.4) & (np.abs(u + 6) < 15)
    paint(a, moss, LEAF[2])
    paint(a, moss & ~np.roll(moss, 1, 0), LEAF[4])
    paint(a, moss & ((np.floor(u) * 3 + np.floor(v) * 5) % 7 == 0), LEAF[3])
    # 아가리
    a.ell(0, -23, 26, 5.4, [DIRT[2], DIRT[3], DIRT[4]], sep=INK, full=True, bias=0.2)
    a.ell(0, -22.8, 23, 3.8, [DIRT[0]])
    if water:
        a.ell(0, -22, 21.6, 2.6, [WATER[1], WATER[2]])
    # 줄을 매는 귀
    for s in (-1, 1):
        a.limb([(s * 25, -18), (s * 25.6, -29)], [2.6, 2.4], WOOD[1:], sep=INK, full=True)
        a.ell(s * 25.6, -27, 1, 1, [INK])
    a.ang, a.piv, a.off = keep


def plank(a: Big, x: float, y: float, rot: float = 0, w: float = 24) -> None:
    """아가리에 걸친 디딤널"""
    keep = a.ang, a.piv, a.off
    a.pose(rot, (0, 0), (x, y))
    m = a.shape([(-w, -2), (w, -2), (w, 2), (-w, 2)], False)
    a._sep(m, INK, True)
    paint(a, m, DIRT[3])
    u, v = local(a, 0, 0)
    paint(a, m & (v < -0.6), DIRT[5])
    paint(a, m & (v > 1), DIRT[1])
    a.line([(-w * 0.6, 0), (-w * 0.1, 0)], DIRT[2], m)
    a.line([(w * 0.3, 0), (w * 0.8, 0)], DIRT[2], m)
    a.ang, a.piv, a.off = keep


def crown(a: Big, x: float, y: float, rot: float = 0) -> None:
    """왕관 삼아 쓴 작은 두레박. 널쪽 끝이 들쭉날쭉해 관처럼 보인다. (x, y)는 밑 가운데.
    밑에 깐 큰 두레박과 나뭇결, 테, 귀가 같아야 두레박으로 읽힌다"""
    keep = a.ang, a.piv, a.off
    a.pose(rot, (0, 0), (x, y))
    # 짚 줄이 매달린 두 귀
    for s in (-1, 1):
        a.limb([(s * 10.4, -7), (s * 11.4, -13)], [1.6, 1.7], WOOD[1:], sep=INK, full=True)
    m = a.shape([(-8, 0), (-10.4, -10), (-10, -13), (-7, -13), (-6.4, -10.6), (-5, -10.6), (-4.6, -14), (-1, -14), (-0.6, -11), (1, -11), (1.4, -14), (5, -14), (5.6, -10.6), (6.8, -10.6), (7.4, -13), (10.2, -13), (10.4, -10), (8, 0), (0, 1.4)], False)
    a.puff(m, [DIRT[2], DIRT[3], DIRT[4], DIRT[5]], 7, sep=INK, full=True, bias=0.1)
    for k in (-0.6, -0.04, 0.56):
        a.line([(10 * k, -12), (8 * k, 1)], DIRT[1], m)
    a.limb([(-9.4, -5.8), (0, -4.6), (9.4, -5.8)], [1.3] * 3, BRASS[1:], sep=DIRT[0], full=True, clip=m)
    a.ang, a.piv, a.off = keep


def lid(a: Big, x: float, y: float, rot: float = 0, w: float = 40) -> None:
    """나무 우물 뚜껑. 널을 이어 붙이고 쇠테를 둘렀다"""
    keep = a.ang, a.piv, a.off
    a.pose(rot, (0, 0), (x, y))
    a.ell(0, 3, w, 7, [STEEL[0], STEEL[1]], sep=INK, full=True)
    m = a.ell(0, 0, w, 7, [DIRT[1], DIRT[2], DIRT[3], DIRT[4]], sep=INK, full=True, bias=0.24)
    u, v = local(a, 0, 0)
    d = np.hypot(u / w, v / 7)
    for i in range(-4, 5):
        k = i / 4.5
        a.line([(w * k - 3, -7), (w * k + 3, 7)], DIRT[0], m & (d < 0.92))
    paint(a, m & (d > 0.9), STEEL[1])
    paint(a, m & (d > 0.9) & (v < 0) & (u < w * 0.4), STEEL[3])
    for i in np.linspace(-0.8, 0.8, 7):
        a.px([(w * i, 7.4 * math.sqrt(1 - i * i) + 1.4)], STEEL[3])
    a.limb([(-6, -4), (-5, -8.6), (5, -8.6), (6, -4)], [1.4] * 4, [STEEL[1], STEEL[2], STEEL[3]], sep=INK, full=True)
    # 틈에 낀 이끼
    for p, q, r in ((w * 0.52, -1.4, 4.6), (-w * 0.66, 1, 3.6)):
        g = a.ell(p, q, r, 2, [LEAF[2], LEAF[3], LEAF[4]], clip=m, bias=0.1)
        paint(a, g & ((np.floor(u) + np.floor(v) * 2) % 5 == 0), LEAF[2])
    a.ang, a.piv, a.off = keep


def hand(a: Big, x: float, y: float, ang: float, far: bool = False, spread: float = 34, ln: float = 7) -> None:
    """길고 끝이 동그란 손가락 셋. ang은 뻗는 쪽"""
    c = MINT_FAR if far else MINT
    for k in (-1, 1, 0):
        t = polar((x, y), ang + k * spread, ln)
        a.limb([(x, y), t], [1.4, 1.2], c[1:], sep=INK, full=True)
        a.ell(*t, 1.9, 1.9, c[1:], sep=INK, full=True, bias=0.2)
    a.ell(x, y, 2.7, 2.6, c, bias=0.1)


def grip(a: Big, x: float, y: float, far: bool = False) -> None:
    """줄을 움켜쥔 손"""
    c = MINT_FAR if far else MINT
    a.ell(x, y, 4, 3.8, c[1:], sep=INK, full=True, bias=0.1)
    # 줄을 감은 손가락 셋
    for i in (-1, 1):
        a.stamp(x, y, [(-3, i), (-2, i), (-1, i), (0, i)], c[0])


def shank(a: Big, pts: Sequence[Pt], toe: float = 180, far: bool = False) -> None:
    """앙상한 다리와 물갈퀴 발. toe는 발끝이 향하는 각도"""
    c = MINT_FAR if far else MINT
    x, y = pts[-1]
    for k in (-1, 1, 0):
        t = polar((x, y), toe + k * 20, 9 - abs(k))
        a.limb([(x, y), t], [1.7, 1.2], c[1:], sep=INK, full=True)
        a.ell(*t, 1.7, 1.5, c[1:], sep=INK, full=True, bias=0.2)
    a.limb(pts, [2.8, 2.5, 1.9][: len(pts)], c, sep=INK, full=True)
    a.ell(*pts[1], 2.7, 2.7, c, bias=0.12)


def moss_speck(a: Big, m: np.ndarray, seed: int) -> None:
    """보풀처럼 일어난 이끼 결"""
    rng = np.random.default_rng(seed)
    ys, xs = np.nonzero(m)
    lit, dim = np.zeros_like(m), np.zeros_like(m)
    for i in rng.choice(len(ys), len(ys) // 11, replace=False):
        (lit if i % 2 else dim)[ys[i], xs[i]] = True
    a.tone(lit, MOSS, 1)
    a.tone(dim & ~lit, MOSS, -1)


def robe(a: Big, x: float, y: float, tilt: float = 0, flare: float = 0, ln: float = 19) -> None:
    """이끼 곤룡포. (x, y)는 목 아래. 깡마른 몸이라 허리가 잘록하고 옷이 껑충하다"""
    keep = a.ang, a.piv, a.off
    a.pose(tilt, (0, 0), (x, y))
    # 너덜너덜한 이끼 밑단
    for i in range(6):
        k = (i - 2.5) / 2.5
        p = k * (9.6 + flare)
        a.limb([(p, ln - 3), (p + k * 1.4, ln + 0.6), (p + k * 2, ln + 2.4 + i * 5 % 3)], [2.4, 1.9, 0.6], MOSS[1:4], sep=INK, full=True)
    m = a.shape([(-4.6, -2), (4.6, -2), (8.6, 1.6), (9.2, 8), (7.4, 13), (10.6 + flare, ln), (0, ln + 1.4), (-10.6 - flare, ln), (-7.4, 13), (-9, 8), (-8.4, 1.6)], False)
    a.puff(m, MOSS, 8, sep=INK, full=True, bias=-0.02)
    for q in ([(-2.4, 15), (-3.6, 17), (-5 - flare * 0.5, ln)], [(3, 15), (4, 17), (5.4 + flare * 0.5, ln)]):
        a.fold(q, m, MOSS, 1.1)
    moss_speck(a, m, 7)
    # 붉은 안깃과 금실로 수놓은 둥근 보
    a.limb([(-6, -1), (-1.6, 4), (3, 0), (5.6, -2)], [1.3] * 4, RED[1:], sep=INK, full=True)
    a.ell(-1.6, 7.6, 4.4, 4.2, BRASS[1:], sep=INK, full=True, bias=0.06)
    a.grid(-3.6, 5.6, [".k.k.", "kkkkk", ".kkk.", "k...k"], {"k": RED[1]})
    # 각대
    b = a.limb([(-8, 12.8), (0, 14.4), (8, 12.8)], [1.7] * 3, RED[1:], sep=INK, full=True)
    u, _ = local(a, 0, 0)
    paint(a, b & (np.floor(u) % 5 < 2), BRASS[3])
    a.ang, a.piv, a.off = keep


def arm(a: Big, pts: Sequence[Pt], far: bool = False, r: Sequence[float] = (3.6, 4.6, 5.4)) -> None:
    """너른 이끼 소매. 끝에 붉은 끝동"""
    c = MOSS[:4] if far else MOSS
    skin = MINT_FAR if far else MINT
    (px, py), (qx, qy) = pts[-2], pts[-1]
    n = math.hypot(qx - px, qy - py) or 1
    ux, uy = (qx - px) / n, (qy - py) / n
    cut = (a.xx - a.at(qx, qy)[0]) * ux + (a.yy - a.at(qx, qy)[1]) * uy
    a.limb([(qx, qy), (qx + ux * 5, qy + uy * 5)], [2.3, 2.1], skin, sep=INK, full=True)
    edge = a.limb(pts, r, [RED[1], RED[2], RED[3]], sep=INK, full=True, clip=cut <= 1.4)
    m = a.limb(pts, r, c, clip=cut <= -1.4, bias=-0.04)
    paint(a, edge & ~m & (cut > -2.4) & (cut <= -1.4), INK)
    moss_speck(a, m, 11)


EYE_X = {"ouch": ["kk......", ".kkkk...", "...kkkk.", ".....kkk", "...kkkk.", ".kkkk...", "kk......"]}


def eye(a: Big, x: float, y: float, r: float, look: Pt, lid_: float, slope: float, mood: str) -> None:
    """부리부리한 눈. lid_는 눈꺼풀이 덮은 비율, slope는 눈꺼풀이 기운 정도(+면 왼쪽이 낮다)"""
    if mood == "ouch":
        a.ell(x, y, r, r * 0.94, MINT[1:], sep=INK, full=True, bias=-0.1)
        rows = EYE_X["ouch"]
        a.grid(x - 4, y - 3, rows if slope > 0 else [q[::-1] for q in rows], {"k": INK})
        return
    m = a.ell(x, y, r, r * 0.96, [IV[2], IV[3], WHITE], sep=INK, full=True, bias=0.2)
    ix, iy = x + look[0], y + look[1]
    a.ell(ix, iy, r * 0.66, r * 0.66, BRASS[1:], sep=INK, full=True, clip=m, bias=0.1)
    a.ell(ix, iy, r * 0.46, r * 0.32, [INK], clip=m)
    a.px([(ix - 2, iy - 2), (ix - 3, iy - 2), (ix - 2, iy - 3), (ix - 3, iy - 3)], WHITE)
    if lid_ > 0:
        u, v = local(a, x, y)
        cover = m & (v < -r + lid_ * 2 * r - u * slope)
        paint(a, cover, HEAL[1])
        paint(a, cover & (v < -r * 0.55), HEAL[2])
        paint(a, np.roll(cover, 1, 0) & m & ~cover, INK)


def head(
    a: Big, x: float, y: float, tilt: float = 9, eyes: str = "smug", mouth: str = "smirk", hat: tuple[float, float, float] | None = (0, 0, 0)
) -> list[tuple[float, float, float]]:
    """(x, y)는 얼굴 가운데. 돌려주는 값은 두 눈의 자리와 반지름. hat은 관이 밀린 거리와 기운 각도"""
    a.pose(tilt, (x, y + 12))
    spec = ((x - 12, y - 11.4, 10), (x + 11.6, y - 12.4, 11))
    for ex, ey, r in spec:
        a.ell(ex, ey, r + 2.5, r + 2.3, MINT, sep=INK, full=True)
    m = a.shape([(x - 21, y + 3), (x - 19, y - 4), (x - 10, y - 8), (x, y - 8), (x + 10, y - 9), (x + 19, y - 5), (x + 21.4, y + 2), (x + 17, y + 10), (x + 5, y + 14.4), (x - 8, y + 14), (x - 18, y + 9.6)])
    a.puff(m, MINT, 9, sep=INK, full=True)
    for ex, ey, r in spec:
        a.ell(ex, ey + 1, r + 2, r + 1.2, MINT, bias=0.02)
    u, v = local(a, x, y)
    lip = 4.4 - (u / 21) ** 2 * 3.6
    swap(a, m & (v > lip), MINT, THROAT)
    for dx, dy, r in ((16, -1.6, 2), (12.4, 1, 1.3), (17.6, 1.6, 1.1)):
        a.tone(m & (np.hypot(u - dx, v - dy) <= r), MINT, -1)
    q = [(x + k, y + 4.4 - (k / 21) ** 2 * 3.6) for k in np.linspace(-19, 18, 12)]
    if mouth in ("smirk", "grit"):
        a.line(q, INK, m)
        # 한쪽만 올라간 입꼬리
        a.line([(x + 17, y + 2), (x + 19, y - 1)], INK, m)
        if mouth == "grit":
            g = m & (np.abs(v - lip - 2) < 2.2) & (np.abs(u + 2) < 13)
            paint(a, g, WHITE)
            paint(a, g & (np.floor(u + 40) % 4 == 0), IV[1])
            paint(a, m & ((np.abs(v - lip - 4.6) < 0.7) & (np.abs(u + 2) < 13)), INK)
    elif mouth != "none":
        w, h, dy = {"laugh": (13, 5.6, 7.6), "roar": (15, 8, 8.4), "yelp": (8, 5.4, 9)}[mouth]
        a.line(q, INK, m)
        g = a.ell(x - 3, y + dy, w, h, [RED[0]], sep=INK, full=True)
        a.ell(x - 3, y + dy + h * 0.75, w * 0.7, h * 0.55, [ROSE[1], ROSE[2]], clip=g, bias=0.1)
    a.stamp(x - 6, y - 2, [(0, 0), (1, 0)], INK)
    a.stamp(x - 1, y - 2, [(0, 0), (1, 0)], INK)
    # 끝을 말아 올린 콧수염
    if mouth != "none":
        for s in (-1, 1):
            t = [(x - 2.4 + s * 1.6, y + 0.4), (x - 2.4 + s * 6, y + 1.6), (x - 2.4 + s * 10.4, y - 0.2), (x - 2.4 + s * 11, y - 3.4)]
            paint(a, a.wedge(t, 1.5, 0.6), INK)
    look = {"smug": ((-3.4, 2.6), 0.42, 0.06), "keen": ((-3.6, 1.6), 0.3, 0), "up": ((-1.4, -3), 0, 0), "ouch": ((0, 0), 0, 0), "none": ((0, 0), 0, 0)}[eyes]
    out = []
    for s, (ex, ey, r) in zip((-1, 1), spec):
        if eyes == "ouch":
            eye(a, ex, ey, r, (0, 0), 0, -s, "ouch")
        elif eyes != "none":
            slope = s * 0.42 if eyes == "keen" else look[2]
            eye(a, ex, ey, r, look[0], look[1], slope, eyes)
        out.append((*a.at(ex, ey), r))
    if hat is not None:
        # 두 눈두덩 위에 얹는다. 눈 뒤에 두면 밑동이 가려 무엇인지 모른다
        crown(a, *a.at(x + hat[0], y - 18 + hat[1]), tilt + hat[2])
    a.pose()
    return out


def scepter(a: Big, x: float, y: float, rot: float = 0) -> None:
    """홀처럼 곧추 쥔 두레박 줄. 끝을 올가미처럼 둥글게 묶었다. (x, y)는 쥔 곳"""
    a.pose(rot, (0, 0), (x, y))
    pts = [a.at(0, 8), a.at(0, -4), a.at(0, -14)]
    loop = [a.at(5.4 * math.sin(t), -21.4 + 6.4 * math.cos(t)) for t in np.linspace(0, math.tau, 11)]
    a.pose()
    cord(a, loop, 1.6)
    cord(a, pts, 2.2)
    a.pose(rot, (0, 0), (x, y))
    a.limb([(-2.8, -13), (2.8, -13)], [2.2, 2.2], RED[1:], sep=INK, full=True)
    a.pose()


def splash(a: Big, pts: Sequence[tuple[float, float, float, float, float]]) -> None:
    """부챗살로 튀는 물줄기. (뿌리 x, y, 끝 x, y, 굵기)"""
    for x0, y0, x1, y1, w in pts:
        a.limb([(x0, y0), ((x0 + x1) / 2, min(y0, y1) + abs(y0 - y1) * 0.3), (x1, y1)], [w, w * 0.9, 0.6], [WATER[2], WATER[3], WATER[4], WHITE], sep=INK, full=True, clip=a.yy < GROUND)


def seal(a: Big) -> Big:
    """바닥선 아래와 칸 가장자리를 비우고 외곽선을 두른다"""
    px = np.array(a.cv.im)
    px[GROUND:] = px[0] = px[:, 0] = px[:, -1] = 0
    a.cv = Cv(a.w, a.h).paste(Image.fromarray(px, "RGBA"), 0, 0)
    finish(a)
    return a


def lit_king(f: str) -> Big:
    """첫 줄. 두레박 위에 올라선 임금"""
    a = Big(FW, FH)
    x = OX
    if f in ("idle", "breathe"):
        b = 1 if f == "breathe" else 0
        bucket(a, x, GROUND - 1)
        cord(a, [(x - 25, 81), (x - 32, 87), (x - 36, 78), (x - 29, 67 + b)])
        plank(a, x, 86)
        shank(a, [(x - 4, 70 + b), (x - 14, 74 + b), (x - 9, 82.4)], 184, True)
        shank(a, [(x + 5, 70 + b), (x + 15, 74 + b), (x + 10, 82.4)], 184)
        a.limb([(x, 47 + b), (x + 1, 56 + b)], [4, 4.4], THROAT[:3], sep=INK, full=True)
        scepter(a, x - 28, 60 + b, -4)
        arm(a, [(x - 7, 56 + b), (x - 14, 63 + b), (x - 21, 62 + b)], True)
        robe(a, x, 54 + b)
        # 허리에 짚은 손
        arm(a, [(x + 7, 57 + b), (x + 20, 61 + b), (x + 14, 66.6 + b)])
        grip(a, x + 10, 68.6 + b)
        grip(a, x - 28, 60 + b, True)
        head(a, x - 1, 37 + b, 12)
    elif f == "ready":
        # 두레박 귀에 맨 줄을 몸을 젖혀 잡아당긴다
        bucket(a, x - 4, GROUND - 1, 0)
        plank(a, x - 4, 86)
        shank(a, [(x + 2, 73), (x - 8, 71), (x - 14, 81)], 176, True)
        shank(a, [(x + 8, 74), (x + 19, 75), (x + 13, 82.4)], 184)
        a.limb([(x + 10, 50), (x + 8, 58)], [4, 4.4], THROAT[:3], sep=INK, full=True)
        arm(a, [(x + 1, 59), (x - 6, 65), (x - 11, 64)], True)
        robe(a, x + 8, 57, 13)
        # 줄은 몸 앞을 가로질러 팽팽하고, 당긴 끝은 손 뒤로 늘어진다
        cord(a, [(x + 38, 69), (x + 43, 75), (x + 40, 84), (x + 45, 90)], 1.6)
        cord(a, [(x - 29, 81), (x - 13, 65)], 2)
        cord(a, [(x - 13, 65), (x + 38, 69)], 2)
        grip(a, x - 13, 65, True)
        arm(a, [(x + 16, 60), (x + 27, 60), (x + 33, 66)])
        grip(a, x + 38, 69)
        head(a, x + 12, 41, 14, "keen", "grit")
    elif f == "strike":
        # 줄을 휘둘러 두레박을 메다꽂는다
        bucket(a, 40, 82, -152, False)
        cord(a, [(17, 92), (20, 62), (42, 46), (60, 50)], 2)
        shank(a, [(90, 69), (101, 72), (108, 81)], -20, True)
        shank(a, [(84, 70), (85, 84), (95, 91)], -30)
        a.limb([(82, 48), (84, 56)], [4, 4.4], THROAT[:3], sep=INK, full=True)
        arm(a, [(76, 57), (69, 58), (64, 54)], True)
        robe(a, 85, 54, -10, 3)
        head(a, 80, 36, -7, "keen", "roar", (1, -1, 8))
        arm(a, [(91, 58), (84, 64), (72, 57)])
        grip(a, 66, 53)
        grip(a, 60, 50, True)
    elif f == "cast":
        # 우물 뚜껑을 끌어다 머리 위에 덮는다
        bucket(a, x, GROUND - 1)
        plank(a, x, 86)
        shank(a, [(x - 4, 76), (x - 17, 74), (x - 11, 82.4)], 184, True)
        shank(a, [(x + 5, 76), (x + 18, 74), (x + 12, 82.4)], 184)
        a.limb([(x, 54), (x + 1, 60)], [4, 4.4], THROAT[:3], sep=INK, full=True)
        robe(a, x, 59, 0, 1, 18)
        head(a, x - 1, 45, 0, "up", "laugh", None)
        lid(a, x, 11, -5, 42)
        arm(a, [(x - 9, 61), (x - 24, 53), (x - 28, 31)], True, (4.4, 6, 5.6))
        hand(a, x - 29, 20, 90, True, 26, 6)
        arm(a, [(x + 9, 61), (x + 25, 52), (x + 29, 28)], False, (4.4, 6.4, 6))
        hand(a, x + 30, 17, 90, False, 26, 6)
    else:
        # 디딤널이 기울어 발라당 넘어간다
        bucket(a, x - 2, GROUND - 1)
        cord(a, [(x - 27, 81), (x - 36, 90), (x - 42, 80), (x - 50, 86)])
        plank(a, x - 2, 84.6, 7)
        shank(a, [(x + 4, 70), (x - 9, 72), (x - 18, 65)], 130, True)
        shank(a, [(x + 11, 71), (x + 20, 77), (x + 13, 84.6)], 186)
        a.limb([(x + 8, 50), (x + 9, 57)], [4, 4.4], THROAT[:3], sep=INK, full=True)
        arm(a, [(x + 1, 57), (x - 10, 55), (x - 18, 48)], True)
        hand(a, x - 23, 42, 128, True)
        robe(a, x + 9, 54, 10)
        arm(a, [(x + 17, 57), (x + 28, 57), (x + 35, 49)])
        hand(a, x + 39, 43, 55)
        head(a, x + 8, 39, 15, "ouch", "yelp", (9, -8, 24))
    seal(a)
    if f == "strike":
        over(a, lambda b: splash(b, [(24, 106, 7, 92, 2.6), (30, 107, 10, 104, 2.4), (58, 106, 72, 94, 2.6), (54, 107, 72, 104, 2.2)]))
        drops(a, [(6, 84, 2), (77, 90, 1), (14, 80, 1), (76, 100, 2)])
    elif f == "hurt":
        drops(a, [(30, 24, 2), (24, 60, 1), (118, 60, 1), (112, 24, 2)])
    return a


# ---------------------------------------------------------------- 뚜껑이 덮인 우물 속
def gloom(a: Big) -> None:
    """온몸을 밤빛으로 누른다. 원래 명암은 세 단계로만 남긴다"""
    px = np.array(a.cv.im)
    lum = px[:, :, 0] * 0.3 + px[:, :, 1] * 0.59 + px[:, :, 2] * 0.11
    solid = (px[:, :, 3] > 0) & ~(px == rgba(INK)).all(-1)
    a._put(solid, (lum > 84).astype(int) + (lum > 150), [NIGHT[0], NIGHT[1], NIGHT[2]])
    # 굴 바닥에 묻히지 않게 왼쪽 위 가장자리에만 빛을 남긴다. 이미 외곽선이 있으니 두 칸 밖을 본다
    out = ~np.pad(a._alpha(), 2)
    paint(a, solid & (out[:-4, 2:-2] | out[2:-2, :-4]), NIGHT[3])


def lamp(a: Big, x: float, y: float, r: float, mood: str, look: Pt = (-2, 0)) -> None:
    """어둠 속에서 등불처럼 빛나는 눈"""
    a.ell(x, y, r + 1, r + 1, [BRASS[1]], sep=INK, full=True)
    m = a.ell(x, y, r, r, [BRASS[2], BRASS[3], SHINE], bias=0.3)
    if mood == "ouch" or mood == "ouch2":
        paint(a, m, NIGHT[1])
        rows = EYE_X["ouch"]
        a.grid(x - 4, y - 3, rows if mood == "ouch" else [q[::-1] for q in rows], {"k": SHINE})
        return
    a.ell(x + look[0], y + look[1], r * 0.62, r * (0.2 if mood == "slit" else 0.34), [INK], clip=m)
    a.px([(x + look[0] - 3, y + look[1] - 4), (x + look[0] - 4, y + look[1] - 4), (x + look[0] - 4, y + look[1] - 3)], WHITE)


def dark_king(f: str) -> Big:
    """둘째 줄. 뚜껑을 쓰고 두레박 속에 웅크려 눈만 번득인다"""
    a = Big(FW, FH)
    x = OX
    pads: list[Pt] = []
    if f in ("idle", "breathe"):
        b = 1 if f == "breathe" else 0
        bucket(a, x, GROUND - 1, water=False)
        front = np.array(a.cv.im)
        robe(a, x, 66 + b, 0, 2)
        spots = head(a, x - 1, 54 + b, 0, "none", "smirk", None)
        lid(a, x, 28 + b, -4, 38)
        # 두레박 앞면이 몸을 가린다
        u, v = local(a, x, GROUND - 24)
        cover = (v > 3.6 * np.sqrt(np.clip(1 - (u / 23) ** 2, 0, 1))) & (front[:, :, 3] > 0)
        px = np.array(a.cv.im)
        px[cover] = front[cover]
        a.cv = Cv(FW, FH).paste(Image.fromarray(px, "RGBA"), 0, 0)
        # 아가리 너머로 걸친 손가락
        for s in (-1, 1):
            for i in (-1, 0, 1):
                p, q = x + s * 14 + i * 5.6, 92.6 - abs(s * 14 + i * 5.6) * 0.09
                a.limb([(p, q - 5.6), (p, q)], [1.2, 1.2], MINT[2:], sep=INK, full=True)
                a.ell(p, q, 2.2, 2.1, MINT[2:], sep=INK, full=True)
                pads.append((p, q))
        mood, look = "wide", (-2.4 + b, 0.6)
    elif f == "strike":
        # 어둠 속에서 와락 덮친다
        bucket(a, x + 24, GROUND - 1, 0, False)
        shank(a, [(x + 12, 70), (x + 26, 66), (x + 24, 80)], 200)
        robe(a, x + 8, 58, 52, 3)
        arm(a, [(x - 2, 60), (x - 18, 74), (x - 34, 80)], True)
        hand(a, x - 41, 83, 200, True, 34, 9)
        spots = head(a, x - 14, 46, -4, "none", "roar", None)
        arm(a, [(x + 10, 54), (x - 2, 74), (x - 18, 90)])
        hand(a, x - 23, 95, 214, False, 34, 9)
        lid(a, x + 1, 16, 14, 38)
        mood, look = "slit", (-3, 1)
    else:
        bucket(a, x + 2, GROUND - 1, 0, False)
        shank(a, [(x - 2, 78), (x - 12, 72), (x - 20, 64)], 130, True)
        robe(a, x + 6, 63, 14, 1, 20)
        arm(a, [(x - 2, 66), (x - 14, 62), (x - 22, 54)], True)
        hand(a, x - 27, 48, 124, True)
        arm(a, [(x + 14, 66), (x + 26, 64), (x + 33, 56)])
        hand(a, x + 37, 50, 56)
        spots = head(a, x + 3, 50, 13, "none", "yelp", None)
        lid(a, x + 18, 14, 24, 34)
        mood, look = "ouch", (0, 0)
    seal(a)
    gloom(a)
    # 손가락 끝은 두레박과 같은 어둠이라 따로 빛을 얹는다
    for p, q in pads:
        a.ell(p, q, 2.2, 2.1, [NIGHT[2], NIGHT[3]], bias=-0.1)
    for i, (ex, ey, r) in enumerate(spots):
        lamp(a, ex, ey, r, mood if mood != "ouch" or i == 0 else "ouch2", look)
    if f == "strike":
        # 가로로 스치는 눈빛
        for (ex, ey, r), n in zip(spots, (20, 0)):
            if n:
                a.line([(ex - r - 4, ey - 2), (ex - r - n, ey - 4)], BRASS[2])
                a.line([(ex - r - 4, ey + 2), (ex - r - n * 0.8, ey + 3)], BRASS[3])
    return a


KING_ROWS = (("idle", "breathe", "ready", "strike", "cast", "hurt"), ("idle", "breathe", "strike", "hurt"))


# ---------------------------------------------------------------- 노리개
def charm() -> Cv:
    """두레박. 새끼줄 고리에 붉은 매듭을 지어 매달았다"""
    a = Big(24, 24)
    a.limb([(4, 12), (5, 7.4), (11.5, 4.4), (18, 7.4), (19, 12)], [0.6] * 5, [STRAW[2]])
    a.cv.grid(9, 1, [".RRr.", "RrrRd", ".Rrd."], {"r": RED[2], "R": RED[3], "d": RED[1]})
    m = a.shape([(4, 12.6), (19, 12.6), (17, 19.6), (11.5, 20.6), (6, 19.6)], False)
    a.puff(m, WOOD[1:], 6, sep=INK, full=True, bias=0.06)
    for p, q in ((7.6, 8.4), (11.4, 11.4), (15.4, 14.6)):
        a.line([(p, 12), (q, 21)], DIRT[0], m)
    a.limb([(3, 16.6), (11.5, 17.6), (20, 16.6)], [0.9] * 3, BRASS[1:], clip=m)
    a.ell(11.5, 12.6, 8, 2.3, [DIRT[3], DIRT[4], DIRT[5]], sep=INK, full=True, bias=0.2)
    a.ell(11.5, 12.8, 6.4, 1.4, [WATER[2], WATER[3], WATER[4]], bias=0.2)
    a.px([(8, 13), (9, 13)], WHITE)
    a.cv.grid(10, 21, ["rRd", "r.d"], {"r": RED[2], "R": RED[3], "d": RED[1]})
    a.outline()
    return a.cv


# ---------------------------------------------------------------- 묶기
MOBS: dict[str, Callable[[int], Big]] = {"newt": newt, "crayfish": crayfish, "waterbug": waterbug, "cavefish": cavefish}


def main() -> None:
    rows = {name: [fn(f).cv for f in range(5)] for name, fn in MOBS.items()}
    kings = [[fn(f) for f in cols] for fn, cols in zip((lit_king, dark_king), KING_ROWS)]
    im = sheet(list(rows.values()), 48, 48)
    big = sheet([[a.cv for a in row] for row in kings], FW, FH)
    icon = charm()
    if "--preview" in sys.argv:
        out = Path(sys.argv[sys.argv.index("--preview") + 1])
        out.mkdir(parents=True, exist_ok=True)
        for name, bg in (("dark", "#30281f"), ("light", "#606c3c")):
            preview(im, out / f"mobs_{name}.png", 6, bg)
            preview(big, out / f"king_{name}.png", 3, bg)
            # 한 장에 모은 것. 왼쪽 위에 1배 크기도 함께 둔다
            page = Image.new("RGBA", (big.width, im.height * 2 + big.height + 8), (0, 0, 0, 0))
            page.alpha_composite(im.resize((im.width * 2, im.height * 2), Image.Resampling.NEAREST), (0, 0))
            page.alpha_composite(im, (im.width * 2 + 16, 0))
            page.alpha_composite(icon.im.resize((72, 72), Image.Resampling.NEAREST), (im.width * 2 + 16, 210))
            page.alpha_composite(icon.im, (im.width * 2 + 104, 234))
            page.alpha_composite(big, (0, im.height * 2 + 8))
            preview(page, out / f"all_{name}.png", 2, bg)
    for name, row in rows.items():
        check_mobs(name, sheet([row], 48, 48), air=(0, 0))
    for name, row in zip(KING_ROWS, kings):
        check_king(f"wellfrog {len(name)}", row)
    for name, pic in (("몹", im), ("왕", big), ("노리개", icon.im)):
        assert not off_palette(pic), f"{name}: 팔레트 밖 색 {off_palette(pic)}"
    top = int(np.nonzero(np.array(kings[0][0].cv.im)[:, :, 3])[0].min())
    save(im, "mobs_oldwell.png", {"fw": 48, "fh": 48, "rows": list(MOBS)})
    save(big, "boss_wellfrog.png", {
        "fw": FW, "fh": FH, "ox": OX, "oy": GROUND + 1, "tall": GROUND + 1 - top,
        "rows": [{c: i for i, c in enumerate(cols)} for cols in KING_ROWS],
    })


if __name__ == "__main__":
    main()
