"""고철 산의 몹 넷(태엽 병아리, 깡통 강아지, 자석 소, 전구 반딧불). 왕 기계 호랑이는 tiger_clocktiger.py가 그린다.

실행: python3 tools/art/den_scrapyard.py [--preview 폴더]
결과: public/assets/mobs_scrapyard.png/json(48x48, 다섯 칸씩 여섯 줄. 둘째 줄은 태엽이 풀린 병아리, 여섯째 줄은 전구가 꺼진 반딧불)
칸은 서기, 숨쉬기, 이동·준비, 공격, 맞음. 모두 왼쪽을 본다. 발바닥 외곽선은 y=45.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Callable, Sequence

import numpy as np
from PIL import Image

from boss_kit import finish, plug
from mob_kit import WHITE, Pt, Ramp, paint
from pix import INK, PAL, Cv, off_palette, rgba, save, sheet
from tiger_clocktiger import Rig

P = PAL
BRASS, RED, STEEL, FIRE, FOX, LACQ = P["brass"], P["red"], P["steel"], P["fire"], P["fox"], P["lacquer"]
IV, HAIR, BLUE, TEAL, ROSE, DIRT = P["ivory"], P["hair"], P["blue"], P["teal"], P["rose"], P["dirt"]
SKIN = P["skin"]

FOOT = 45  # 발바닥 외곽선이 놓이는 줄
TIN = [STEEL[1], STEEL[2], STEEL[3], STEEL[4]]
TIN_FAR = [STEEL[0], STEEL[1], STEEL[2]]


# ================================================================ 함께 쓰는 붓
def over(a: Rig, draw: Callable[[Rig], object]) -> None:
    """다 그린 그림 위에 따로 외곽선을 두른 조각을 얹는다"""
    c = Rig(a.w, a.h)
    draw(c)
    a.cv.paste(c.outline().cv, 0, 0)


def streak(a: Rig, lines: Sequence[Sequence[Pt]], c: str = WHITE) -> None:
    """외곽선 없는 움직임 선. 칸 가장자리 한 줄은 비운다"""
    inside = (a.xx > 0) & (a.xx < a.w - 1) & (a.yy > 0) & (a.yy < a.h - 1)
    for ln in lines:
        a.line(ln, c, inside)


def spark(a: Rig, x: int, y: int, c: str = BRASS[3]) -> None:
    a.cv.dots([(x, y), (x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)], c)


def marks(a: Rig, x: float, y: float, rows: Sequence[str], legend: dict[str, str]) -> None:
    """글자 지도의 가운데를 (x, y)에 맞춘다. 몸이 기울어도 얼굴은 반듯하다"""
    cx, cy = a.ip(x, y)
    a.cv.grid(cx - len(rows[0]) // 2, cy - len(rows) // 2, rows, legend)


def tag(a: Rig, x: float, y: float, rows: Sequence[str], legend: dict[str, str]) -> None:
    """marks와 같되 몸이 누운 만큼 그림도 돌린다. 90도로 누운 몸에만 쓴다"""
    ox, oy = x - len(rows[0]) // 2, y - len(rows) // 2
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in legend:
                a.px([(ox + i, oy + j)], legend[ch])


def tube(a: Rig, p: Pt, q: Pt, r: float, ramp: Ramp, bow: float = 0, sep: str | None = INK, clip: np.ndarray | None = None) -> np.ndarray:
    """쇠로 만 통. 결을 따라 빛띠가 하나 돌고 아래 모서리에 되비친 빛이 걸린다.
    bow는 양 끝이 둥글게 밀려 나온 정도. ramp는 네 단계"""
    (x0, y0), (x1, y1) = a.at(*p), a.at(*q)
    ln = math.hypot(x1 - x0, y1 - y0) or 1
    ux, uy = (x1 - x0) / ln, (y1 - y0) / ln
    nx, ny = -uy, ux
    if nx * 0.52 + ny * 0.7 < 0:  # n이 언제나 그늘 쪽을 보게 한다
        nx, ny = -nx, -ny
    u = (a.xx - x0) * ux + (a.yy - y0) * uy
    v = ((a.xx - x0) * nx + (a.yy - y0) * ny) / r
    lens = bow * np.sqrt(np.clip(1 - v**2, 0, 1))
    m = (np.abs(v) <= 1) & (u >= -lens) & (u <= ln + lens)
    if clip is not None:
        m &= clip
    idx = np.select([v < -0.72, v < -0.3, v < 0.2, v < 0.78], [2, 3, 2, 1], 0)
    a._sep(m, sep, True)
    a._put(m, idx, ramp)
    return m


def spring(a: Rig, p: Pt, q: Pt, turns: int, w: float, thick: float = 0.8) -> None:
    """용수철. 뒤로 도는 줄을 먼저 깔고 앞줄을 덮는다"""
    ln = math.hypot(q[0] - p[0], q[1] - p[1]) or 1
    ux, uy = (q[0] - p[0]) / ln, (q[1] - p[1]) / ln
    for front in (False, True):
        for i in range(turns):
            s, e = (i, i + 0.55) if front else (i + 0.5, i + 1.0)
            k = 1 if front else -1
            u0, u1 = s / turns * ln, e / turns * ln
            a0 = (p[0] + ux * u0 - uy * w * k, p[1] + uy * u0 + ux * w * k)
            a1 = (p[0] + ux * u1 + uy * w * k, p[1] + uy * u1 - ux * w * k)
            a.limb([a0, a1], [thick, thick], [STEEL[3], STEEL[4]] if front else [STEEL[1]], sep=INK, full=True)


def rivet(a: Rig, x: float, y: float, dark: str, lit: str) -> None:
    a.stamp(x, y, [(1, 0), (0, 1), (1, 1)], dark)
    a.stamp(x, y, [(0, 0)], lit)


# 맞아서 질끈 감은 눈. 밝은 눈꺼풀 위에 그어야 얼굴의 빛띠에 묻히지 않는다
OUCH = ["kklll.lllkk", "llkkl.lkkll", "lllkk.kklll", "llkkl.lkkll", "kklll.lllkk"]


# ================================================================ 태엽 병아리
CHICK = [BRASS[1], BRASS[2], BRASS[3], FIRE[4]]
BEAK = [FOX[1], FIRE[2], FOX[3]]
KEY = [LACQ[2], LACQ[3], LACQ[4], FOX[3]]  # 구리 태엽. 노란 몸과 갈라져 보인다
CH = {"k": INK, "w": WHITE, "l": FIRE[4], "o": BRASS[2], "d": BRASS[1], "r": FIRE[2]}

CHICK_EYE = {
    "open": ["wwww.wwww", "kkww.kkww", "kkww.kkww", "wwww.wwww"],
    "shut": ["llll.llll", "llll.llll", "kkkk.kkkk", "........."],
    "mad": ["kk.....kk", "wkkk.kkkw", "kkww.kkww", "wwww.wwww"],
    "half": ["llll.llll", "kkkk.kkkk", "kkww.kkww", "wwww.wwww"],
    "strain": ["kk.....kk", "..kk.kk..", "..kk.kk..", "kk.....kk"],
    "x": OUCH,
}


def bell(a: Rig, x: float, y: float, rot: float) -> None:
    """자명종의 종. (x, y)는 기둥 뿌리"""
    a.push(rot, (0, 0), (x, y))
    a.limb([(0, -7.6), (0, -8)], [0.9, 0.9], RED[2:4], sep=INK, full=True)
    dome = a.shape([(-4.4, -1), (-4, -4), (-2, -7), (2, -7), (4, -4), (4.4, -1)], False)
    m = tube(a, (0, 0), (0, -8), 4.4, TIN, clip=dome)
    # 종 입술 위의 테
    a.line([(-5, -3), (5, -3)], STEEL[1], m)
    a.pop()


def key(a: Rig, x: float, y: float, rot: float, k: float) -> None:
    """나비 모양 태엽. (x, y)는 등에 꽂힌 자리, k는 돌아가며 좁아 보이는 정도(1이 정면)"""
    a.push(rot, (0, 0), (x, y))
    a.limb([(-1, 0), (3.4, 0)], [1.2, 1.2], KEY[:3], sep=INK, full=True)
    for s in (1, -1):
        # 속이 뚫리고 밖으로 벌어진 고리. 막혀 있으면 과자로, 나란히 서면 숫자로 보인다
        loop = [(u, s * v * k) for u, v in ((3.6, 0.6), (7, 2), (10, 4.4), (10.4, 7.4), (7.4, 8.6), (4.8, 6), (3.6, 0.6))]
        a.limb(loop, [1.2] * 7, KEY, sep=INK, full=True, bias=0.12)
    a.ell(3.6, 0, 1.7, 1.9, KEY[1:], sep=INK, full=True)
    a.pop()


def dial(a: Rig, x: float, y: float, turn: float) -> None:
    """배에 박힌 시계판. 숫자 대신 점 넷"""
    a.ell(x, y, 4.9, 4.9, [STEEL[1], STEEL[2], STEEL[3]], sep=BRASS[0], full=True)
    a.ell(x, y, 3.7, 3.7, [IV[2], IV[3], WHITE], bias=0.3)
    for i, j in ((0, -3), (3, 0), (0, 3), (-3, 0)):
        a.px([(x + i, y + j)], RED[2])
    for ln, t in ((2.4, turn), (1.6, turn * 0.6 + 100)):
        a.line([(x, y), (x + math.cos(math.radians(t)) * ln, y + math.sin(math.radians(t)) * ln)], INK)


def chick_leg(a: Rig, hip: Pt, foot: Pt, toe: float = 0) -> None:
    """철사 다리와 넓적한 발. 발은 toe만큼 기운다"""
    a.limb([hip, foot], [0.9, 0.9], [STEEL[1], STEEL[3]], sep=INK, full=True)
    a.push(toe, (0, 0), foot)
    a.limb([(1, 0), (-2.4, 0.2)], [1.2, 1.1], BEAK, sep=INK, full=True)
    a.pop()


WING = ((6, 1), (8.4, 3.6), (9.6, 5.4))


def chick_body(
    a: Rig, eyes: str, beak: str, bells: tuple[float, float] = (-18, 22), turn: float = -60, hammer: float = 0, wing: Sequence[Pt] = WING, flat: bool = False, pop: bool = False
) -> None:
    """(0, 0)이 몸통 한가운데. 종과 몸과 얼굴. flat은 90도로 누운 몸, pop은 시계판이 용수철째 튀어나온 배"""
    bell(a, 5.6, -7, bells[1])
    bell(a, -5.6, -7, bells[0])
    # 두 종 사이의 방망이
    a.limb([(0, -8), (hammer, -11.4)], [0.8, 0.8], [HAIR[2]], sep=INK, full=True)
    a.limb([(hammer - 0.6, -12), (hammer + 0.6, -12)], [1, 1], RED[1:3], sep=INK, full=True)
    m = a.ell(0, 0, 10, 9.4, CHICK, sep=INK, full=True, bias=-0.02)
    # 앞판과 뒤판을 맞댄 이음매와 못
    a.line([(5, -9), (7, -4), (7, 4), (5, 9)], BRASS[1], m)
    for x, y in ((8, -3), (8, 6)):
        a.px([(x, y)], BRASS[0])
    # 얼굴 자리는 한 단계 밝다. 눈의 먹선이 그늘에 묻히지 않는다
    a.ell(-3.6, -3, 6, 4.4, [BRASS[3], FIRE[4]], bias=-0.3, clip=m)
    if pop:
        a.ell(-1.4, 5, 3.4, 3.2, [HAIR[0]], sep=BRASS[0], full=True)
        spring(a, (-2, 5.4), (-11, 7), 4, 1.7, 0.7)
        dial(a, -14.4, 7, turn)
    else:
        dial(a, -0.6, 4.8, turn)
    a.limb(wing, [2.3, 2.1, 0.9], CHICK[:3], sep=INK, full=True)
    (tag if flat else marks)(a, -1.4, -3.8, CHICK_EYE[eyes], CH)
    if beak == "open":
        a.poly([(-7, -1), (-14, -3), (-11, 3), (-7, 2)], RED[0], sep=INK, full=True)
        a.limb([(-7, -1), (-13.6, -4)], [1.7, 0.7], BEAK, sep=INK, full=True)
        a.limb([(-7, 1.6), (-11.4, 3.4)], [1.4, 0.6], BEAK[:2], sep=INK, full=True)
    else:
        a.limb([(-7.6, -0.4), (-11.6, 0.8)], [2.2, 0.7], BEAK, sep=INK, full=True)
        a.line([(-8, 1), (-11, 1)], FOX[0])


def windchick(f: int) -> Rig:
    a = Rig(48, 48)
    if f in (0, 1):
        b = f
        key(a, 32, 31 + b, 0, 0.5 if b else 1)
        chick_leg(a, (26, 39), (27.6, 43))
        chick_leg(a, (20, 39), (19.4, 43))
        a.push(0, (0, 0), (22, 31 + b))
        chick_body(a, "shut" if b else "open", "shut", (-30, 32) if b else (-12, 14), -60 + b * 40)
        a.pop()
    elif f == 2:
        # 몸을 뒤로 젖혀 웅크린다
        key(a, 33, 34, 6, 1)
        chick_leg(a, (28, 40), (31, 43))
        chick_leg(a, (21, 40), (19.6, 43))
        a.push(14, (0, 0), (25, 33))
        chick_body(a, "mad", "shut", (-36, 8), -90, 3, [(6, 1), (9, -1), (12, -5)])
        a.pop()
    elif f == 3:
        # 부리를 앞세워 날아든다
        key(a, 32, 24, -30, 1)
        chick_leg(a, (27, 33), (36, 37), -50)
        chick_leg(a, (23, 35), (30, 43), -8)
        a.push(-22, (0, 0), (21, 28))
        chick_body(a, "mad", "open", (-34, 34), 0, -3, [(6, 0), (10, -2), (12, -7)])
        a.pop()
    else:
        # 뒤로 넘어졌는데 발은 아직 걷는다
        chick_leg(a, (15, 31), (7, 28), 60)
        chick_leg(a, (15, 38), (7, 39), 110)
        a.push(90, (0, 0), (24, 35))
        chick_body(a, "x", "shut", (-24, 26), 30, 0, [(6, 4), (3, 7), (0, 11)], True)
        a.pop()
    plug(a, 3)
    a = tidy(a)
    if f == 1:
        streak(a, [[(44, 25), (46, 27)], [(44, 39), (46, 37)]])
    elif f == 2:
        streak(a, [[(43, 22), (45, 24)], [(45, 33), (46, 35)], [(8, 16), (10, 14)], [(7, 21), (8, 19)], [(37, 15), (39, 17)], [(40, 20), (41, 21)]])
    elif f == 3:
        streak(a, [[(2, 12), (4, 14)], [(7, 6), (9, 9)], [(17, 3), (17, 6)], [(27, 4), (26, 7)]], BRASS[3])
        streak(a, [[(40, 31), (46, 30)], [(35, 42), (41, 42)]])
    elif f == 4:
        spark(a, 42, 20)
        spark(a, 13, 17)
        streak(a, [[(2, 24), (4, 22), (7, 22)], [(2, 42), (4, 44), (6, 44)]])
    return a


def sweat(a: Rig, x: int, y: int) -> None:
    a.cv.grid(x, y, ["..k..", ".kwk.", "kwbbk", "kbbbk", ".kkk."], {"k": BLUE[1], "w": WHITE, "b": BLUE[4]})


def run_down(f: int) -> Rig:
    """태엽이 다 풀린 병아리"""
    a = Rig(48, 48)
    if f in (0, 1):
        # 고개가 떨어지고 종이 늘어졌다. 짧은 날개는 등 뒤의 태엽에 닿지 않는다
        b = f
        chick_leg(a, (26, 40), (28, 43))
        chick_leg(a, (20, 40), (20, 43))
        key(a, 32, 32 + b, 34, 1)
        a.push(-18 - b * 4, (0, 0), (22, 33 + b * 0.6))
        chick_body(a, "shut" if b else "half", "shut", (-74, 62), 90, -4, [(5, 1), (9, 0 - b * 3), (13, -1 - b * 4)])
        a.pop()
    elif f == 2:
        key(a, 34, 30, -8, 0.5)
        chick_leg(a, (27, 40), (31, 43))
        chick_leg(a, (21, 40), (18, 43))
        a.push(8, (0, 0), (23, 33))
        chick_body(a, "strain", "shut", (-60, 48), 90, -3, [(5, 0), (10, -3), (15.4, -5)])
        a.pop()
    elif f == 3:
        # 앞으로 픽 쓰러져 부리를 박았다
        chick_leg(a, (28, 34), (38, 32), 88)
        chick_leg(a, (27, 40), (37, 40.6), 95)
        key(a, 27, 26, -62, 1)
        a.push(-58, (0, 0), (21, 34.6))
        chick_body(a, "shut", "shut", (-50, 50), 90, 0, [(6, -1), (8, 2), (7.6, 5)])
        a.pop()
    else:
        # 시계판이 튀어나왔다
        key(a, 34, 29, 40, 0.9)
        chick_leg(a, (24, 40), (20, 43))
        chick_leg(a, (30, 40), (32, 43))
        a.push(8, (0, 0), (25, 32))
        chick_body(a, "x", "shut", (-70, 64), 90, 3, [(6, 1), (9, -1), (12, -4)], False, True)
        a.pop()
    plug(a, 3)
    a = tidy(a)
    if f == 0:
        sweat(a, 34, 17)
    elif f == 1:
        sweat(a, 36, 21)
    elif f == 2:
        streak(a, [[(41, 18), (44, 20)], [(45, 37), (42, 40)]])
        sweat(a, 9, 17)
    elif f == 3:
        streak(a, [[(42, 14), (44, 17)], [(44, 22), (45, 26)]])
        streak(a, [[(3, 28), (5, 30)], [(9, 24), (10, 27)]], BRASS[3])
    elif f == 4:
        spark(a, 4, 26)
        spark(a, 7, 19)
    return a


# ================================================================ 깡통 강아지
LABEL = [RED[0], RED[1], RED[2], RED[3]]
DOG = {"k": INK, "w": WHITE, "l": STEEL[4], "s": STEEL[3], "r": RED[0], "t": ROSE[2]}
DOG_EYE = {
    "open": ["wwww.wwww", "kkww.kkww", "kkww.kkww", "wwww.wwww"],
    "shut": ["llll.llll", "llll.llll", "kkkk.kkkk", "........."],
    "mad": ["kk.....kk", "kkkk.kkkw", "kkww.kkww", "kkww.kkww"],
    "x": OUCH,
}


OPENER = [".kkkk.", "kYYyyk", "kYkkyk", "kYYyyk", ".kyyk.", "kssyk.", "kskyk.", ".kkkk."]


def can(a: Rig, x: float, y: float, rot: float = 0, dent: bool = False) -> None:
    """상표를 두른 몸통 깡통. 옆으로 누웠다"""
    a.push(rot, (0, 0), (x, y))
    # 찌그러진 자리는 윤곽째 움푹 들어간다
    dip = ~a.shape([(-6, -12), (7, -12), (2.4, -3), (-0.4, -2)], False) if dent else None
    m = tube(a, (-11, 0), (11, 0), 7.6, TIN, 1.6, clip=dip)
    # 상표. 빛띠는 두고 빛깔만 바꾼다
    wrap = a.shape([(-7, -9), (7, -9), (7, 9), (-7, 9)], False) & m
    a.swap(wrap, TIN, LABEL)
    marks(a, 0, 3 if dent else 0, ["ww......ww", "wwwwwwwwww", "wwwwwwwwww", "ww......ww"], {"w": IV[3]})
    for u in (-9.4, 9.4):
        a.seam([(u, -8), (u, 8)], m, TIN, -1)
    if dent:
        for ln in ([(-1, -1), (-4, 1), (-5, 4)], [(2, -2), (4, 1), (4, 4)]):
            a.line(ln, RED[0], m)
        a.line([(-6, -6), (-2, -2)], IV[3], m)
    a.pop()


def paw(a: Rig, hip: Pt, foot: Pt, far: bool = False) -> None:
    """짧은 통 다리와 병뚜껑 발"""
    tube(a, hip, foot, 1.8, [STEEL[0], STEEL[1], STEEL[2], STEEL[2]] if far else TIN)
    a.limb([(foot[0] + 1, foot[1]), (foot[0] - 1.6, foot[1])], [1.7, 1.7], TIN_FAR if far else TIN[1:], sep=INK, full=True)


def flap(a: Rig, x: float, y: float, rot: float, far: bool = False) -> None:
    """반으로 갈라 젖힌 뚜껑 귀. 곧은 쪽이 갈라진 자리, 둥근 쪽이 뚜껑 테다. (x, y)는 깡통에 붙은 자리"""
    a.push(rot, (0, 0), (x, y))
    dim, mid, lit = TIN_FAR if far else TIN[1:]
    m = a.poly([(-2, 1), (-3, -5), (-1, -8), (2, -7), (4, -3), (3, 1)], mid, sep=INK, full=True)
    # 뚜껑 테를 따라 도는 빛과 그늘. 결이 하나라야 구겨져 보이지 않는다
    edge = m & (~np.roll(m, 1, 1) | ~np.roll(m, 1, 0))
    a.fill(m & (~np.roll(m, -1, 1) | ~np.roll(m, -1, 0)), dim)
    a.fill(edge, lit)
    a.pop()


def dog_head(a: Rig, x: float, y: float, rot: float, eyes: str, mouth: str, ears: tuple[float, float] = (0, 0)) -> None:
    """선 깡통에 짧은 깡통 주둥이를 끼웠다. (x, y)는 머리 가운데. ears는 두 귀가 젖혀진 각도"""
    a.push(rot, (0, 0), (x, y))
    # 주둥이와 귀보다 어두워야 흰자가 도드라진다
    m = tube(a, (0, -6), (0, 6), 7, [STEEL[0], STEEL[1], STEEL[1], STEEL[2]], 1.2)
    # 뚜껑을 따서 속이 보이는 윗면
    a.ell(0, -6.2, 6.6, 2, [INK, RED[0]])
    a.line([(-6, -5), (-3, -4), (3, -4), (6, -5)], STEEL[4], m)
    a.seam([(-7, 5.4), (7, 5.4)], m, [STEEL[0], STEEL[1], STEEL[2], STEEL[3]], -1)
    flap(a, -3, -5.6, -12 + ears[0], True)
    flap(a, 6.4, -5, 112 + ears[1])
    marks(a, -2, -2.4, DOG_EYE[eyes], DOG)
    # 주둥이는 눈동자를 가리지 않게 얼굴 아래쪽에 단다
    a.push(0, (0, 0), (0, 1.6 if mouth == "bite" else 0.8))
    if mouth == "bite":
        a.poly([(-3, 2), (-13, -1), (-12, 10), (-3, 8)], RED[0], sep=INK, full=True)
        # 깡통을 딴 자리처럼 삐죽삐죽한 이
        for x0 in (-12, -9, -6):
            y0 = 2 + (x0 + 6) * 0.3
            a.poly([(x0, y0), (x0 + 2, y0), (x0 + 1, y0 + 3)], WHITE)
            a.px([(x0 + 1, 7 - (x0 + 6) * 0.3), (x0 + 2, 7 - (x0 + 6) * 0.3)], WHITE)
        tube(a, (-3, 1), (-13, -2), 2.6, TIN)
        tube(a, (-3, 8.6), (-12, 11), 1.8, TIN)
    else:
        tube(a, (-3, 3.4), (-10, 3.4), 3.4, TIN, 0.6)
        a.line([(-9, 5), (-4, 5)], INK)
        if mouth == "pant":
            a.limb([(-7, 6), (-7.4, 9)], [1.3, 1.4], ROSE[1:], sep=INK, full=True)
    a.ell(-11 if mouth != "bite" else -13, 1 if mouth != "bite" else -4, 1.9, 1.7, [INK, HAIR[0], HAIR[2]], sep=INK, full=True)
    a.pop()
    a.pop()


def collar(a: Rig, x: float, y: float, sway: float = 0) -> None:
    """푸른 목줄에 달랑거리는 따개"""
    a.limb([(x - 1, y - 6), (x + 0.6, y), (x - 1, y + 6)], [1.6] * 3, BLUE[1:4], sep=INK, full=True)
    # 고리 손잡이에 갈고리 날이 달린 깡통 따개. 흔들려도 꼴이 뭉개지지 않게 찍는다
    a.stamp(x - 5 + sway, y + 3, [(i, j) for j, r in enumerate(OPENER) for i, ch in enumerate(r) if ch == "k"], INK)
    for ch, c in (("y", BRASS[2]), ("Y", BRASS[3]), ("s", STEEL[4])):
        a.stamp(x - 5 + sway, y + 3, [(i, j) for j, r in enumerate(OPENER) for i, q in enumerate(r) if q == ch], c)


def tindog(f: int) -> Rig:
    a = Rig(48, 48)
    if f in (0, 1):
        b = f
        spring(a, (41, 27 + b), (45 - b * 6, 17 + b * 2), 4, 1.8)
        paw(a, (27, 37), (28, 42.8), True)
        paw(a, (39, 37), (40, 42.8), True)
        can(a, 33, 32 + b * 0.6)
        paw(a, (23, 37), (22.6, 42.8))
        paw(a, (36, 37), (35.6, 42.8))
        collar(a, 21, 30 + b, b * 2)
        dog_head(a, 14, 26 + b * 1.4, 0,"shut" if b else "open", "pant", (-18, 22) if b else (0, 0))
    elif f == 2:
        # 목의 용수철이 납작해지도록 머리를 몸에 붙인다
        spring(a, (43, 26), (43, 13), 4, 1.8)
        paw(a, (30, 39), (27, 42.8), True)
        paw(a, (41, 37), (42, 42.8), True)
        can(a, 34, 32.6, -8)
        paw(a, (26, 39), (22, 42.8))
        paw(a, (38, 37), (37.6, 42.8))
        for u in (22.6, 20):
            a.limb([(u, 27), (u + 0.8, 33), (u, 39)], [0.9] * 3, [STEEL[3], STEEL[4]], sep=INK, full=True)
        dog_head(a, 12.4, 33, 0, "mad", "shut", (-24, 6))
    elif f == 3:
        spring(a, (43, 28), (45, 20), 3, 1.6)
        paw(a, (33, 38), (30, 42.8), True)
        paw(a, (42, 38), (43, 42.8), True)
        can(a, 35, 33, 4)
        paw(a, (29, 38), (25, 42.8))
        paw(a, (39, 38), (38.6, 42.8))
        spring(a, (25, 32), (18, 22), 4, 3.4)
        dog_head(a, 17, 16, -8, "mad", "bite", (34, 20))
    else:
        spring(a, (41, 32), (45, 27), 3, 1.6)
        paw(a, (27, 38), (30, 42.8), True)
        paw(a, (39, 38), (43, 42.8), True)
        can(a, 33, 33, 0, True)
        paw(a, (23, 38), (19, 42.8))
        paw(a, (36, 38), (35, 42.8))
        collar(a, 21, 31, -1)
        dog_head(a, 14, 25, 8, "x", "pant", (-24, -34))
    plug(a, 3)
    a = tidy(a)
    if f == 1:
        streak(a, [[(44, 16), (46, 18)], [(44, 12), (46, 13)]])
    elif f == 2:
        streak(a, [[(24, 18), (24, 20)], [(28, 17), (27, 19)], [(20, 16), (21, 18)]])
    elif f == 3:
        streak(a, [[(34, 13), (40, 16)], [(34, 7), (39, 9)], [(31, 20), (35, 22)]])
    elif f == 4:
        spark(a, 28, 13)
        spark(a, 39, 16)
        streak(a, [[(33, 11), (33, 14)], [(37, 19), (36, 21)]])
    return a


# ================================================================ 자석 소
HIDE = [LACQ[1], LACQ[3], LACQ[4], SKIN[2], SKIN[3]]
HIDE_FAR = [LACQ[0], LACQ[1], LACQ[2]]
MUZZLE = [SKIN[1], SKIN[2], SKIN[3], P["glow"][0]]
COW = {"k": INK, "w": WHITE, "l": SKIN[2], "r": RED[3]}
# 바깥쪽이 처진 순한 눈
COW_EYE = {
    "open": ["..kkk.kkk..", ".kwww.wwwk.", ".kkww.kkww.", ".kkww.kkww.", "rr.......rr"],
    "shut": ["..lll.lll..", ".llll.llll.", "k.lll.lll.k", ".kkkk.kkkk.", "rr.......rr"],
    "mad": [".kk.....kk.", ".wkkk.kkkw.", ".kkww.kkww.", ".kkww.kkww.", "rr.......rr"],
    "x": OUCH,
}


def magnet(a: Rig, k: float = 1) -> None:
    """두 뿔을 잇는 말굽자석. 붉은 쪽과 푸른 쪽, 끝은 맨쇠"""
    for pts, ramp in (
        ([(1, -8), (7, -8.6), (11.6, -12), (12.4, -19)], [BLUE[1], BLUE[2], BLUE[3], BLUE[4]]),
        ([(1, -8), (-5, -8.6), (-9.6, -12), (-10.4, -19)], [RED[1], RED[2], RED[3], P["glow"][0]]),
    ):
        clip = a.shape([(-20, -19), (20, -19), (20, 4), (-20, 4)], False)
        m = a.limb(pts, [2.7, 2.9, 2.9, 2.9], ramp, sep=INK, full=True, clip=clip)
        tip = m & a.shape([(-20, -30), (20, -30), (20, -15), (-20, -15)], False)
        a.swap(tip, ramp, TIN)
        s = 1 if pts[1][0] > 0 else -1
        a.line([(s * 8, -15), (s * 16, -15)], INK, m)


def cow_head(a: Rig, x: float, y: float, rot: float, eyes: str, mouth: str, ear: float = 0, butt: bool = False) -> None:
    """butt은 이마 앞으로 뿔을 눕혀 들이받는 머리. 말굽이 통째로 보이게 얼굴보다 나중에 그린다"""
    a.push(rot, (0, 0), (x, y))
    a.limb([(6, -3), (10, -3 + ear), (13, -1 + ear * 2)], [1.6, 2.2, 0.9], HIDE_FAR, sep=INK, full=True)
    if not butt:
        magnet(a)
    a.limb([(-6, -3), (-9, -3 + ear), (-12, -1 + ear * 2)], [1.6, 2.1, 0.9], HIDE[:4], sep=INK, full=True)
    a.puff(a.shape([(-7, -5), (-4, -8), (5, -8), (8, -5), (7, 3), (3, 8), (-5, 8), (-8, 2)]), HIDE, 6, sep=INK, full=True)
    rivet(a, -4, -6, LACQ[1], FOX[3])
    rivet(a, 4, -6, LACQ[1], FOX[3])
    marks(a, 0, -2.4, COW_EYE[eyes], COW)
    if mouth == "open":
        a.ell(-2.6, 10, 4.6, 3, MUZZLE[:3], sep=INK, full=True)
        a.ell(-2.6, 9, 3.6, 2, [RED[0]])
    a.ell(-2, 5.4, 7, 4, MUZZLE, sep=INK, full=True, bias=-0.12)
    a.stamp(-6, 5, [(0, 0), (0, 1)], INK)
    a.stamp(1, 5, [(0, 0), (0, 1)], INK)
    ring = [(-4, 7), (-4.6, 10), (-2.4, 11.4), (0, 10), (-0.4, 7)]
    a.limb(ring, [0.8] * 5, BRASS[2:], sep=INK, full=True)
    if butt:
        a.push(-62, (0, 0), (-3, -3))
        magnet(a)
        a.pop()
    a.pop()


def hoof(a: Rig, hip: Pt, foot: Pt, far: bool = False) -> None:
    tube(a, hip, foot, 3.2, [LACQ[0], LACQ[1], LACQ[2], LACQ[2]] if far else HIDE[:4])
    (hx, hy), (fx, fy) = hip, foot
    ln = math.hypot(fx - hx, fy - hy) or 1
    ux, uy = (fx - hx) / ln, (fy - hy) / ln
    tube(a, (fx - ux * 1.2, fy - uy * 1.2), (fx + ux * 2.2, fy + uy * 2.2), 3.6, [STEEL[0], STEEL[0], STEEL[1], STEEL[2]] if far else [STEEL[0], STEEL[1], STEEL[2], STEEL[3]])


def boiler(a: Rig) -> None:
    """구리판을 못으로 이은 몸통. (0, 0)이 가운데"""
    m = a.puff(a.shape([(-15, -4), (-11, -9), (0, -8.6), (11, -9), (15, -5), (15.4, 4), (11, 8.6), (-11, 8.6), (-15, 5)]), HIDE, 9, sep=INK, full=True, bias=-0.04)
    # 놋쇠 띠. 왕과 같은 공방에서 두른 것이다
    band = m & a.shape([(-5, -10), (-1, -10), (0, 0), (-1, 10), (-5, 10), (-4, 0)], False)
    a.fill(band, INK)
    inner = m & a.shape([(-4, -10), (-2, -10), (-1, 0), (-2, 10), (-4, 10), (-3, 0)], False)
    a.fill(inner, BRASS[1])
    a.fill(inner & np.roll(~inner, 1, 1), BRASS[2])
    for y in (-6, -2, 2, 6):
        a.px([(-2.4 if abs(y) < 4 else -3, y)], BRASS[3])
    a.seam([(-16, 5), (16, 5)], m & ~band, HIDE, -1)
    # 푸른 녹
    for x, y, r in ((-11, 6, 2.4), (-9, 7, 2.6), (3, 7.6, 2.4)):
        g = a._alpha() & m & (np.hypot(a.xx - a.at(x, y)[0], (a.yy - a.at(x, y)[1]) * 1.6) < r)
        a.swap(g, HIDE, [TEAL[0], TEAL[1], TEAL[2], TEAL[2], TEAL[3]])


def spoon(a: Rig, x: float, y: float, rot: float) -> None:
    a.push(rot, (0, 0), (x, y))
    a.limb([(0, 6), (0, -1)], [0.9, 0.9], TIN[1:], sep=INK, full=True)
    a.ell(0, -4, 2.4, 3.4, TIN, sep=INK, full=True)
    a.px([(0, -4), (0, -3)], STEEL[2])
    a.pop()


def nail(a: Rig, x: float, y: float, rot: float) -> None:
    a.push(rot, (0, 0), (x, y))
    a.limb([(0, -3), (0, 4)], [0.9, 0.5], TIN[:3], sep=INK, full=True)
    a.limb([(-1.6, -4), (1.6, -4)], [0.8, 0.8], TIN[1:], sep=INK, full=True)
    a.pop()


def lid(a: Rig, x: float, y: float) -> None:
    """냄비 뚜껑"""
    a.ell(x, y, 5.6, 5.6, TIN, sep=INK, full=True)
    a.ell(x, y, 4, 4, TIN, bias=-0.2)
    a.ell(x, y, 1.4, 1.4, RED[1:3], sep=INK, full=True)


def latch(a: Rig, x: float, y: float, rot: float) -> None:
    """놋쇠 열쇠"""
    a.push(rot, (0, 0), (x, y))
    a.limb([(0, 0), (0, 6)], [0.8, 0.8], BRASS[2:], sep=INK, full=True)
    a.limb([(0, 5), (2, 5)], [0.7, 0.7], BRASS[2:], sep=INK, full=True)
    a.ell(0, -2, 2.3, 2.3, BRASS[1:], sep=INK, full=True)
    a.px([(0, -2)], INK)
    a.pop()


def magnetcow(f: int) -> Rig:
    a = Rig(48, 48)
    if f in (0, 1):
        b = f
        a.limb([(43, 25), (46 - b, 30), (44.6 - b * 2, 36)], [1, 0.9, 1.6], HIDE_FAR, sep=INK, full=True)
        hoof(a, (25, 34), (25, 40.8), True)
        hoof(a, (36, 34), (36, 40.8), True)
        spoon(a, 35, 15 + b, 14 + b * 14)
        a.push(0, (0, 0), (30, 29 + b * 0.6))
        boiler(a)
        a.pop()
        hoof(a, (20, 36), (20, 41.8))
        hoof(a, (41, 36), (41, 41.8))
        lid(a, 38, 28 + b)
        nail(a, 42, 17 + b, 34)
        cow_head(a, 15, 24 + b * 2, 0, "shut" if b else "open", "shut", b * 2)
        latch(a, 30, 9 + b * 2, 20 - b * 20)
    elif f == 2:
        # 뿔이 힘을 내자 등에 붙은 것들이 앞으로 쏠린다
        a.limb([(43, 25), (46, 20), (44, 15)], [1, 0.9, 1.6], HIDE_FAR, sep=INK, full=True)
        hoof(a, (27, 34), (26, 40.8), True)
        hoof(a, (38, 34), (38, 40.8), True)
        a.push(-5, (0, 0), (31, 30))
        boiler(a)
        a.pop()
        hoof(a, (22, 36), (20, 41.8))
        hoof(a, (41, 34), (42, 41.8))
        spoon(a, 34, 19, -46)
        lid(a, 38, 27)
        nail(a, 41, 14, -64)
        cow_head(a, 15, 30, 0, "mad", "shut", -2)
        latch(a, 30, 13, 50)
    elif f == 3:
        a.limb([(43, 23), (46, 19), (46, 14)], [1, 0.9, 1.4], HIDE_FAR, sep=INK, full=True)
        hoof(a, (30, 33), (24, 39), True)
        hoof(a, (39, 32), (44, 39.6), True)
        a.push(-2, (0, 0), (31, 27))
        boiler(a)
        a.pop()
        hoof(a, (27, 35), (19, 40.6))
        hoof(a, (38, 34), (38, 41.8))
        lid(a, 39, 25)
        spoon(a, 35, 14, 44)
        nail(a, 43, 15, 60)
        cow_head(a, 27, 29, -12, "mad", "open", -1, True)
    else:
        a.limb([(43, 25), (46, 30), (43, 35)], [1, 0.9, 1.6], HIDE_FAR, sep=INK, full=True)
        hoof(a, (27, 34), (30, 40.8), True)
        hoof(a, (36, 34), (38, 40.8), True)
        a.push(4, (0, 0), (31, 28))
        boiler(a)
        a.pop()
        hoof(a, (22, 34), (18, 41.8))
        hoof(a, (41, 36), (42, 41.8))
        cow_head(a, 16, 25, 10, "x", "open", 4)
    plug(a, 3)
    a = tidy(a)
    if f == 2:
        # 뿔 끝에서 끝으로 휘어지는 자력선
        for r, top in ((8, 4.4), (12, 8.4)):
            arc = [(16 + math.cos(t) * r, 9 - math.sin(t) * top) for t in np.linspace(0.12, math.pi - 0.12, 14)]
            streak(a, [arc[:4], arc[5:9], arc[10:]])
    elif f == 3:
        streak(a, [[(2, 14), (4, 16)], [(2, 38), (5, 36)], [(6, 10), (7, 13)]], BRASS[3])
        streak(a, [[(28, 6), (34, 6)], [(26, 10), (30, 10)]])
    elif f == 4:
        over(a, lambda c: spoon(c, 19, 7, 66))
        over(a, lambda c: nail(c, 41, 10, 150))
        over(a, lambda c: latch(c, 6, 41, -86))
        over(a, lambda c: lid(c, 33, 38.4))
        streak(a, [[(33, 27), (33, 30)], [(29, 27), (29, 29)], [(37, 27), (37, 29)], [(38, 3), (38, 6)], [(44, 2), (44, 4)]])
    return a


# ================================================================ 전구 반딧불
SUIT = [BLUE[0], BLUE[1], BLUE[2], BLUE[3]]
HAT = [BRASS[1], BRASS[2], BRASS[3], FIRE[4]]
SHELL = [RED[0], RED[1], RED[2], RED[3]]
WIRE = [LACQ[2], LACQ[4], FOX[2], FOX[3]]
FACE = [TEAL[0], TEAL[1], TEAL[2], TEAL[3]]  # 푸른 녹이 앉은 얼굴. 살빛이면 사람으로, 잿빛이면 해골로 보인다
BUG = {"k": INK, "w": WHITE, "l": P["foxfire"][3], "r": RED[0], "t": ROSE[2]}
BUG_EYE = {
    "open": ["wwww.wwww", "kkww.kkww", "kkww.kkww", "wwww.wwww"],
    "shut": ["llll.llll", "llll.llll", "kkkk.kkkk", "........."],
    "mad": ["kkk...kkk", "wwkk.kkww", "kkww.kkww", "wwww.wwww"],
    "wide": ["wwww.wwww", "wwww.wwww", "wkkw.wkkw", "wkkw.wkkw", "wwww.wwww"],
    "x": OUCH,
}


GLASS = [FIRE[3], FIRE[4], FIRE[4], WHITE]
DEAD = [P["night"][2], P["night"][3], P["night"][4], STEEL[3]]  # 불 꺼진 유리. 푸른 기가 없으면 돌멩이로 보인다


def lamp(a: Rig, x: float, y: float, rot: float, lit: bool = True) -> None:
    """꽁무니 전구. (x, y)는 소켓 뿌리"""
    a.push(rot, (0, 0), (x, y))
    m = a.shape([(-2.6, 3), (-2.8, 6.6), (-5.6, 10), (-6, 13.4), (-3, 16.8), (3, 16.8), (6, 13.4), (5.6, 10), (2.8, 6.6), (2.6, 3)])
    a.puff(m, GLASS if lit else DEAD, 6, sep=INK, full=True, bias=0.02)
    if lit:
        # 두 기둥에 걸린 필라멘트
        for s in (-1, 1):
            a.line([(s * 1.4, 6), (s * 3, 11)], FIRE[2], m)
        a.line([(-3, 11), (0, 12.4), (3, 11)], FIRE[1], m)
    else:
        # 끊긴 필라멘트와 끝에 앉은 그을음
        a.ell(0, 17.6, 4, 1.8, [HAIR[1]], clip=m)
        s = 1 if rot < 0 else -1  # 화면에서 위쪽인 모서리
        # 밝은 두 기둥만 남았다. 먹선으로 그으면 감은 눈으로 보인다
        a.line([(s * 1.4, 6), (s * 1.4, 8.6)], BRASS[3], m)
        a.line([(-s * 1.6, 6), (-s * 1.8, 11), (-s * 0.4, 12.4)], BRASS[3], m)
        a.line([(s * 3.8, 9.8), (s * 4.6, 12), (s * 4, 14)], WHITE, m)
    for i in (2, 4.4):
        a.limb([(-2.8, i), (2.8, i)], [1.1, 1.1], BRASS[1:], sep=INK, full=True)
    a.pop()


def shell(a: Rig, x: float, y: float, rot: float) -> None:
    """양철 겉날개. 못 하나로 어깨에 달렸다"""
    a.push(rot, (0, 0), (x, y))
    m = a.puff(a.shape([(-2, 1), (-4.6, -5), (-4.4, -11), (0, -15.4), (3.6, -12), (4.2, -5), (2, 1)]), SHELL, 4, sep=INK, full=True)
    a.line([(1, -13), (2, -8), (1, -2)], RED[0], m)
    rivet(a, -1, -3, BRASS[1], BRASS[3])
    a.pop()


def blade(a: Rig, x: float, y: float, rot: float, ln: float = 15) -> None:
    """양철을 얇게 편 속날개"""
    a.push(rot, (0, 0), (x, y))
    m = a.limb([(0, 0), (0, -ln * 0.6), (0, -ln)], [1, 3, 2.2], [STEEL[2], STEEL[3], STEEL[4]], sep=INK, full=True)
    a.line([(0, 0), (0, -ln)], STEEL[1], m)
    a.pop()


def helmet(a: Rig, x: float, y: float, rot: float) -> None:
    """안전모. (x, y)는 챙 가운데"""
    a.push(rot, (0, 0), (x, y))
    m = a.puff(a.shape([(-6.4, 0), (-6, -3.6), (-3, -6), (3, -6), (6, -3.6), (6.6, 0)], False), HAT, 5, sep=INK, full=True)
    a.line([(-1, -7), (-1, -1)], BRASS[1], m)
    a.line([(2, -7), (2, -1)], BRASS[1], m)
    a.limb([(-9, 0.4), (7, 0)], [1.1, 1.1], HAT[1:], sep=INK, full=True)
    a.pop()


def feeler(a: Rig, pts: Sequence[Pt]) -> None:
    """끝이 동그란 더듬이. 사람으로 보이지 않게 하는 표다"""
    a.limb(pts, [0.7] * len(pts), [TEAL[1], TEAL[2]], sep=INK, full=True)
    a.ell(*pts[-1], 1.6, 1.6, RED[2:], sep=INK, full=True)


def bug_head(a: Rig, x: float, y: float, eyes: str, mouth: str, hat: tuple[float, float, float] | None = (0, -3.4, 0)) -> None:
    """hat은 안전모의 자리와 기울기. 없으면 더듬이가 위로 선다"""
    if hat is None:
        for s in (-1, 1):
            feeler(a, [(x + s * 2, y - 5), (x + s * 3, y - 8), (x + s * 7, y - 8 + s)])
    # 챙 밑으로 보이는 아래쪽 얼굴이 어둠에 묻히지 않게 밝힌다
    a.ell(x, y, 6.6, 6, FACE, sep=INK, full=True, bias=0.42 if hat else 0.1)
    marks(a, x - 1.4, y + (0.6 if eyes != "wide" else 0), BUG_EYE[eyes], BUG)
    k = {"smile": ["k...k", ".kkk."], "grin": ["kkkkk", "kwkwk", ".kkk."], "o": [".kk.", "krrk", "krrk", ".kk."], "frown": [".kkk.", "k...k"]}
    marks(a, x - 2, y + 4.4, k[mouth], BUG)
    if hat:
        hx, hy = x + hat[0], y + hat[1]
        helmet(a, hx, hy, hat[2])
        # 안전모 앞을 뚫고 나온 더듬이 하나. 둘을 내면 챙과 엉킨다
        feeler(a, [(hx - 5, hy - 3), (hx - 7, hy - 5.6), (hx - 10.6, hy - 5)])


def bug_torso(a: Rig, x: float, y: float) -> None:
    """작업복과 연장 띠"""
    a.puff(a.shape([(x - 4.4, y - 5), (x + 4.4, y - 5), (x + 5, y + 3), (x + 3, y + 6), (x - 3, y + 6), (x - 5, y + 3)]), SUIT, 4, sep=INK, full=True)
    a.limb([(x - 5, y + 3), (x + 5, y + 3.6)], [1.1, 1.1], DIRT[1:4], sep=INK, full=True)
    # 띠에 꽂은 나사돌리개
    a.limb([(x - 2, y + 4), (x - 2, y + 7)], [1.1, 0.9], RED[2:], sep=INK, full=True)


def reel(a: Rig, x: float, y: float) -> None:
    """어깨에 멘 전선 타래. 두 가닥으로 보이게 사이에 골을 판다"""
    pts = [(x + math.cos(t) * 4.4, y + math.sin(t) * 4.8) for t in np.linspace(0, 2 * math.pi, 13)]
    m = a.limb(pts, [1.8] * 13, WIRE, sep=INK, full=True)
    cx, cy = a.at(x, y)
    r = np.hypot((a.xx - cx) / 4.4, (a.yy - cy) / 4.8)
    paint(a, m & (np.abs(r - 1) < 0.13), WIRE[0])


def boots(a: Rig, x: float, y: float, kick: float = 0) -> None:
    """대롱거리는 두 다리"""
    for dx, ramp in ((3, SUIT[:3]), (0, SUIT[1:])):
        foot = (x + dx - 1.6 + kick, y + 4.4 - dx * 0.2)
        a.limb([(x + dx, y), foot], [1.4, 1.2], ramp, sep=INK, full=True)
        a.limb([foot, (foot[0] - 2, foot[1] + 0.4)], [1.4, 1.3], HAIR[1:3], sep=INK, full=True)


def bug_arm(a: Rig, pts: Sequence[Pt]) -> None:
    a.limb(pts, [1.5] * len(pts), SUIT[1:], sep=INK, full=True)
    a.ell(*pts[-1], 1.9, 1.9, [IV[2], WHITE], sep=INK, full=True)


def rays(a: Rig, x: float, y: float, r0: float, r1: float, degs: Sequence[float], c: str = FIRE[3]) -> None:
    """전구 둘레의 빛살"""
    for d in degs:
        t = math.radians(d)
        streak(a, [[(x + math.cos(t) * r0, y - math.sin(t) * r0), (x + math.cos(t) * r1, y - math.sin(t) * r1)]], c)


def zap(a: Rig, pts: Sequence[Pt]) -> None:
    """불꽃 한 줄기"""
    over(a, lambda c: (c.line(pts, FIRE[3]), c.line([(x + 1, y) for x, y in pts], FIRE[4])))


def candle(a: Rig, x: float, y: float, lean: float = 0, lit: bool = True) -> None:
    """몽당초. (x, y)는 쥔 자리"""
    a.limb([(x, y), (x, y - 5)], [1.9, 1.8], IV[1:], sep=INK, full=True)
    if lit:
        a.limb([(x, y - 8), (x + lean * 0.4, y - 10), (x + lean, y - 13)], [1.8, 1.4, 0.5], [FIRE[1], FIRE[2], FIRE[3]], sep=INK, full=True)
        a.px([(x, y - 8), (x, y - 9)], FIRE[4])
    else:
        a.px([(x, y - 7), (x, y - 8)], INK)


def bulbfly(f: int) -> Rig:
    a = Rig(48, 48)
    if f in (0, 1):
        b = f
        blade(a, 27, 17 + b, 74 + b * 18)
        shell(a, 26, 16 + b, 36 + b * 10)
        lamp(a, 28, 22 + b, -52)
        boots(a, 20, 24 + b, b)
        bug_torso(a, 22.6, 19 + b)
        reel(a, 24.6, 16.6 + b)
        bug_arm(a, [(20, 18 + b), (15, 22 + b), (11, 19 + b * 2)])
        bug_head(a, 17, 11 + b, "shut" if b else "open", "smile")
    elif f == 2:
        # 두 손으로 전선을 팽팽히 당긴다
        blade(a, 30, 17, 60)
        shell(a, 29, 16, 24)
        lamp(a, 30, 23, -52)
        boots(a, 23, 25, 2)
        bug_torso(a, 25.6, 20)
        reel(a, 27.4, 17)
        a.limb([(6, 11), (9, 27)], [0.8, 0.8], WIRE[2:], sep=INK, full=True)
        bug_arm(a, [(23, 18), (16, 16), (7, 13)])
        bug_arm(a, [(24, 21), (17, 25), (9, 26)])
        bug_head(a, 22, 11, "mad", "grin")
    elif f == 3:
        # 엉덩이를 휘둘러 전구로 들이받는다
        blade(a, 34, 17, 76)
        shell(a, 33, 15, 44)
        boots(a, 34, 23, 5)
        lamp(a, 27, 22, 72)
        bug_torso(a, 30, 19)
        reel(a, 33, 19)
        bug_arm(a, [(33, 19), (39, 23), (43, 20)])
        bug_head(a, 27, 11, "mad", "grin")
    else:
        # 제 전선에 감겼다
        blade(a, 29, 21, 106)
        shell(a, 29, 20, 74)
        lamp(a, 28, 24, -62)
        boots(a, 20, 27, -3)
        bug_torso(a, 23, 22)
        bug_arm(a, [(26, 20), (32, 18), (35, 13)])
        bug_arm(a, [(20, 21), (12, 22), (7, 18)])
        bug_head(a, 19, 15, "x", "o", None)
        for y in (21, 25):
            a.limb([(17, y), (23, y + 1.6), (29, y)], [1] * 3, WIRE[1:], sep=INK, full=True)
    plug(a, 3)
    a = tidy(a)
    if f in (0, 1):
        rays(a, 37, 29.4 + f, 8.4, 9.6 + f, (35, 270, 215, 320) if f else (0, 245, 295))
    elif f == 2:
        zap(a, [(3, 4), (6, 6), (4, 8), (6, 10)])
        zap(a, [(9, 29), (7, 31), (10, 33), (8, 35)])
        rays(a, 39, 30, 8.6, 11.6, (75, 205, 235, 270, 305))
    elif f == 3:
        rays(a, 13, 27, 10, 14, (90, 125, 160, 195, 230, 265))
        streak(a, [[(38, 28), (44, 32)], [(35, 31), (40, 35)]])
    elif f == 4:
        over(a, lambda c: helmet(c, 22, 8, 14))
        spark(a, 6, 9)
        spark(a, 42, 7)
    return a


def smoke(a: Rig, items: Sequence[tuple[float, float, float]]) -> None:
    for x, y, r in items:
        over(a, lambda c, x=x, y=y, r=r: c.ell(x, y, r, r, IV[:3]))


def burnt(f: int) -> Rig:
    """필라멘트가 끊겨 몽당초를 든 반딧불"""
    a = Rig(48, 48)
    if f in (0, 1):
        b = f
        blade(a, 27, 24 + b, 104 + b * 14, 14)
        shell(a, 27, 23 + b, 70 + b * 8)
        lamp(a, 27, 26.6 + b, -48, False)
        boots(a, 19, 31 + b, b)
        bug_torso(a, 22, 26 + b)
        reel(a, 24.4, 23.6 + b)
        candle(a, 5, 30 + b, -2 + b * 4)
        bug_arm(a, [(20, 25 + b), (14, 30 + b), (5, 31 + b)])
        bug_head(a, 20, 18 + b, "wide", "frown")
    elif f == 2:
        # 촛불을 뒤로 감추고 꺼진 엉덩이를 당긴다
        blade(a, 30, 24, 86, 14)
        shell(a, 30, 23, 56)
        candle(a, 40, 18, 3)
        lamp(a, 29.4, 27, -52, False)
        boots(a, 22, 31, 3)
        bug_torso(a, 25, 26)
        reel(a, 27, 24)
        bug_arm(a, [(28, 24), (35, 23), (40, 19)])
        bug_arm(a, [(22, 25), (16, 28), (12, 25)])
        bug_head(a, 20, 18, "mad", "frown")
    elif f == 3:
        blade(a, 35, 22, 88, 12)
        shell(a, 34, 20, 60)
        boots(a, 35, 28, 5)
        candle(a, 43, 13, 3)
        lamp(a, 28, 27, 78, False)
        bug_torso(a, 31, 24)
        reel(a, 34, 24)
        bug_arm(a, [(34, 23), (40, 19), (43, 14)])
        bug_head(a, 28, 16, "wide", "o")
    else:
        # 안전모가 눈까지 내려앉고 촛불마저 꺼졌다
        blade(a, 28, 24, 118, 14)
        shell(a, 28, 23, 92)
        lamp(a, 27, 26.6, -50, False)
        boots(a, 19, 30, -3)
        bug_torso(a, 22, 25)
        reel(a, 24.4, 23)
        candle(a, 5, 26, 0, False)
        bug_arm(a, [(20, 24), (13, 28), (5, 27)])
        bug_head(a, 19, 18, "wide", "o", (0, 1.6, 8))
    plug(a, 3)
    a = tidy(a)
    if f in (0, 1):
        streak(a, [[(43, 31 - f), (45, 29 - f), (44, 27 - f), (45, 25 - f)]], IV[2])
        sweat(a, 30, 11 + f * 3)
    elif f == 2:
        streak(a, [[(45, 34), (46, 36)], [(45, 28), (46, 26)]])
    elif f == 3:
        streak(a, [[(3, 20), (6, 23)], [(1, 28), (3, 28)], [(3, 37), (6, 35)], [(13, 18), (13, 20)]])
    elif f == 4:
        smoke(a, [(4, 14, 1.8), (6, 9, 1.3)])
        spark(a, 40, 13)
        spark(a, 30, 8)
    return a


# ================================================================ 마무리와 검사
def tidy(a: Rig) -> Rig:
    """외곽선까지 두른 그림을 다시 Rig에 담아 뒤이은 덧그림이 같은 붓을 쓰게 한다"""
    b = Rig(a.w, a.h)
    b.cv.paste(finish(a, FOOT).cv, 0, 0)
    return b


MOBS: dict[str, Callable[[int], Rig]] = {
    "windchick": windchick, "windchick+1": run_down, "tindog": tindog,
    "magnetcow": magnetcow, "bulbfly": bulbfly, "bulbfly+1": burnt,
}
# 떠 있는 반딧불의 아래 끝. 전구가 꺼지면 낮게 뜬다
LOW = {"bulbfly": (31, 37), "bulbfly+1": (37, 42)}

LIGHT, DARK = "#606c3c", "#30281f"


def inspect(name: str, cv: Cv, low: tuple[int, int]) -> None:
    """반투명, 잘림, 발바닥 높이를 본다"""
    px = np.array(cv.im)
    assert set(np.unique(px[:, :, 3])) <= {0, 255}, f"{name}: 반투명 픽셀"
    edge = np.concatenate([px[0], px[-1], px[:, 0], px[:, -1]])
    cut = (edge[:, 3] > 0) & (edge != rgba(INK)).any(-1)
    assert not cut.any(), f"{name}: 가장자리 잘림 {int(cut.sum())}px"
    # 빛살과 움직임 선은 외곽선이 없으므로 먹선이 있는 곳만 몸으로 센다
    y = int(np.nonzero((px == rgba(INK)).all(-1))[0].max())
    assert low[0] <= y <= low[1], f"{name}: 아래 끝 y={y}, 기대 {low}"


def on(im: Image.Image, k: int, bg: str) -> Image.Image:
    cell = Image.new("RGBA", im.size, rgba(bg))
    cell.alpha_composite(im)
    return cell.resize((im.width * k, im.height * k), Image.Resampling.NEAREST)


def gallery(to: Path, im: Image.Image) -> None:
    """밝은 바탕과 어두운 바탕, 1배, 검은 윤곽을 한 장에 모은다"""
    px = np.array(im)
    px[px[:, :, 3] > 0] = rgba(INK)
    black = Image.fromarray(px, "RGBA")
    to.mkdir(parents=True, exist_ok=True)
    page = Image.new("RGBA", (im.width * 8 + 260, im.height * 4), rgba(DARK))
    page.paste(on(im, 4, LIGHT), (0, 0))
    page.paste(on(im, 4, DARK), (im.width * 4 + 10, 0))
    for i, (g, bg) in enumerate(((im, LIGHT), (im, DARK), (black, LIGHT))):
        page.paste(on(g, 1, bg), (im.width * 8 + 20, i * (im.height + 10)))
    page.convert("RGB").save(to / "all.png")
    for i in range(3):
        part = im.crop((0, i * 96, im.width, (i + 1) * 96))  # 두 줄씩
        on(part, 6, LIGHT if i % 2 else DARK).convert("RGB").save(to / f"part{i}.png")


def main() -> None:
    rows = {n: [draw(f).cv for f in range(5)] for n, draw in MOBS.items()}
    im = sheet(list(rows.values()), 48, 48)
    if "--preview" in sys.argv:
        gallery(Path(sys.argv[sys.argv.index("--preview") + 1]), im)
    for n, row in rows.items():
        for f, cv in enumerate(row):
            inspect(f"{n} {f}", cv, LOW.get(n, (FOOT, FOOT)))
    assert not off_palette(im), f"팔레트 밖 색 {off_palette(im)}"
    save(im, "mobs_scrapyard.png", {"fw": 48, "fh": 48, "rows": list(MOBS)})


if __name__ == "__main__":
    main()
