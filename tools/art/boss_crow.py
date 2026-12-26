"""다섯째 사냥터의 주인 까마귀 사자.

실행: python3 tools/art/boss_crow.py [--preview 폴더]
결과: public/assets/boss_reaper.png/json(96x112, 6칸), public/assets/face_reaper.png(72x72, 세 표정)
모두 왼쪽을 본다. 파일 이름은 저장본이 쓰는 id라서 그대로 둔다.
- 검은 깃은 배경에 묻히므로 파란 결과 보랏빛 윤기로 덩어리를 가른다
- 손은 날개 끝깃이다. 깃 하나하나가 손가락처럼 붓과 명부를 쥔다
"""
from __future__ import annotations

import math
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

import numpy as np

import faces_boss as fb
from boss_kit import GROUND, Big, beads, brush, build, drape, gat, glyphs, polar, r_sleeve, ring, rope
from faces_boss import HA, Bust, area, oval
from mob_kit import WHITE, Pt, Ramp, fire_ball
from pix import INK, PAL, preview, rgba, sheet

P = PAL
IV, RED, NI, ST, PU, BL, PP = P["ivory"], P["red"], P["night"], P["steel"], P["purple"], P["blue"], P["paper"]
ROBE = [P["void"][0], NI[0], NI[1], NI[2]]
FEA = [P["void"][0], NI[0], BL[0], BL[1], BL[2]]  # 깃. 파란빛은 빛을 받는 자리에만 돈다
GLOSS = [P["void"][0], P["void"][1], PU[0], PU[1], PU[2]]  # 보랏빛 윤기. FEA와 단계가 같다
QUILL = [NI[0], BL[0], BL[1], NI[3], NI[4]]  # 손가락 깃. 도포 앞에서 보이게 한 단계 밝다
BEAK = [ST[0], ST[1], ST[2], ST[3]]
FOOT = [NI[1], ST[0], ST[1], ST[2]]


# ================================================================ 전투 그림
@dataclass(frozen=True)
class Crow:
    ax: float = 50  # 몸 중심
    b: float = 0
    lean: float = 0
    head: Pt = (0, 0)
    nod: float = 0  # 고개 기울기. 양수면 부리가 들린다
    gape: float = 0  # 부리를 벌린 각도
    eye: str = "calm"
    hat: tuple[float, float, float] = (0, 0, 0)
    flare: tuple[float, float] = (0, 0)  # 밑단이 왼쪽·오른쪽으로 벌어지는 폭
    act: str = "write"
    feet: tuple[float, float] = (0, 0)
    tail: float = 0  # 꽁지깃이 들리는 높이
    ruff: float = 0  # 목깃이 곤두선 정도


EYES = {
    "calm": ["..LLLLLL..", ".LllllllL.", "LKKKKKKKKK", "KwKKKwwwwK", "KwwKKwwwK.", ".KKKKKKKu.", "..uuuuuu.."],
    "call": [".LLLLLLL..", "LKKKKKKKL.", "KwwwwwwwwK", "KwKKKwwwwK", "KwKKKwwwwK", ".KwwwwwwK.", "..KKKKKKu."],
    "stern": ["LLL.......", "KKLLLL....", "KKKKLLLLL.", "KwKKKKKLLL", "KwwKKwwKKK", ".KKwwwwwK.", "..uKKKKKu."],
    "glow": ["KK......cc", "KKKKK..cfc", "KfKKKKKffc", "KfwwfKKKKK", "KffwwffffK", ".KcffffcK.", "..KccccK.."],
    "ouch": [".LLLLLLL..", "LKKLLLLLL.", "LLLKKKLLLL", "LLLLLLKKKL", "LLLKKKLLLL", ".KKLLLLLl.", "..uuuuuu.."],
}
EYE_LEG = {"K": INK, "L": ST[3], "l": ST[2], "w": IV[3], "u": PU[3], "c": P["foxfire"][2], "f": P["foxfire"][3]}
# 성이 나면 눈에서 갓 위로 치솟는 푸른 불꽃
FLARE = [".....c..", "....c...", "...cc..c", "..ccf.c.", "..cffcc.", ".cfffc..", "cffwfc..", "cfwfc..."]


def dye(a: Big, m: np.ndarray, src: Ramp, dst: Ramp) -> None:
    """영역 안의 색을 단계끼리 짝지어 바꾼다"""
    px = np.array(a.cv.im)
    for c, d in zip(src, dst, strict=True):
        a._put(m & (px == rgba(c)).all(-1), np.zeros(m.shape, int), [d])


def quill(a: Big, p: Pt, deg: float, ln: float, w: float, bend: float = 0, ramp: Ramp = QUILL) -> None:
    """깃 하나. 가운데가 가장 넓고 끝이 둥글게 빠진다"""
    mid, tip = polar(p, deg + bend, ln * 0.55), polar(p, deg, ln)
    a.limb([p, mid, tip], [w * 0.8, w, w * 0.35], ramp, sep=INK, full=True)


def wing_hand(a: Big, x: float, y: float, fingers: Sequence[tuple[float, float]], w: float = 1.6) -> None:
    """끝깃을 손가락처럼 편 손. fingers는 (방향, 길이)"""
    for deg, ln in fingers:
        quill(a, (x, y), deg, ln, w, 8)
    a.ell(x, y, 3, 2.7, QUILL, sep=INK, full=True)


def talon(a: Big, x: float) -> None:
    """마른 정강이와 세 발가락"""
    floor = a.yy < GROUND
    a.limb([(x + 2, 95), (x + 1, 106)], [1.7, 1.6], FOOT, sep=INK, full=True, clip=floor)
    for dx, w in ((8, 1.5), (-5, 1.9), (-11, 1.9)):
        a.limb([(x + 1, 105.6), (x + dx * 0.55, 106.2), (x + dx, 108)], [1.8, w, 0.9], FOOT, sep=INK, full=True, clip=floor)
    a.px([(x - 11, 107), (x - 12, 108), (x - 11, 108)], IV[2])


def tail_feathers(a: Big, x: float, lift: float) -> None:
    for i, deg in enumerate((-78, -66, -54)):
        quill(a, (x + 8, 74), deg + lift * (0.6 + i * 0.3), 33 - i * 2, 3.4, 4, FEA)


def crow_head(a: Big, x: float, y: float, d: Crow) -> None:
    """옆얼굴. x, y는 머리 가운데"""
    a.pose(d.nod, (x, y))
    # 목덜미에서 깃으로 내려오는 텁수룩한 목깃
    r = d.ruff
    neck = a.shape([(x - 7, y + 2), (x + 9, y - 4), (x + 13, y + 8), (x + 12, y + 17), (x + 2, y + 18), (x - 6, y + 13)])
    a.puff(neck, FEA, 8, sep=INK, full=True)
    a.tufts([
        ((x + 9, y + 7), (x + 14 + r * 0.5, y + 12), (x + 15 + r, y + 17 - r), 3), ((x + 5, y + 9), (x + 8, y + 15), (x + 9 + r * 0.6, y + 19), 3),
        ((x, y + 9), (x + 1, y + 15), (x + 1, y + 20), 3), ((x - 5, y + 7), (x - 6 - r * 0.4, y + 13), (x - 6 - r, y + 18 - r * 0.4), 2.8),
        ((x + 2, y + 5), (x + 4, y + 10), (x + 4, y + 16), 2.6), ((x - 3, y + 5), (x - 3, y + 10), (x - 3, y + 15), 2.4),
    ], FEA, sep=NI[0])
    head = a.ell(x, y, 11.4, 10.6, FEA, sep=NI[0], full=True, bias=0.05)
    # 부리: 아래턱, 입속, 위턱 차례
    keep = a.ang
    a.pose(d.nod - d.gape, (x, y))
    a.puff(a.shape([(x - 5, y + 3), (x - 13, y + 4.4), (x - 21, y + 5.4), (x - 15, y + 8), (x - 5, y + 8)]), BEAK[:3], 4, sep=INK, full=True, bias=-0.1)
    a.ang = keep
    if d.gape:
        t = math.radians(d.gape)
        low = [(x + dx * math.cos(t) + dy * math.sin(t), y - dx * math.sin(t) + dy * math.cos(t)) for dx, dy in ((-17, 5), (-7, 5))]
        a.poly([(x - 18, y + 4), *low, (x - 5, y + 1)], RED[0], sep=INK, full=True)
        a.line([((x - 14 + low[0][0]) / 2 + 1, (y + 5 + low[0][1]) / 2), (x - 7, y + 5)], RED[2])
    up = a.puff(a.shape([(x - 5, y - 6), (x - 12, y - 6.4), (x - 19, y - 3.4), (x - 24, y + 2), (x - 25.4, y + 7.4), (x - 21, y + 5), (x - 13, y + 4), (x - 4, y + 5)]),
                BEAK, 6, sep=INK, full=True, bias=0.02)
    a.line([(x - 10, y - 5), (x - 17, y - 3), (x - 21, y)], ST[4], up)
    a.line([(x - 13, y - 1), (x - 10, y - 1)], INK)
    # 콧구멍을 덮는 뻣뻣한 깃
    a.tufts([((x - 4, y + dy), (x - 7, y + dy), (x - 11 + k, y + dy + 0.6), 1.6) for dy, k in ((3, 1), (0, 0), (-4, 0))], FEA, sep=None)
    # 뺨에 도는 보랏빛 윤기
    dye(a, (head | neck) & (a.xx > x + 1) & (a.yy > y - 2), FEA, GLOSS)
    a.grid(x - 6, y - 4, EYES[d.eye], EYE_LEG)
    a.pose()


def crow(d: Crow) -> Big:
    a = Big(96, 112)
    x = d.ax
    up = (d.lean, (x, 84), (0, d.b))
    fl, fr = d.flare
    a.pose(*up)
    hx, hy = (round(v) for v in a.at(x - 2 + d.head[0], 31 + d.head[1]))
    a.pose()

    tail_feathers(a, x, d.tail)
    talon(a, x + 9 + d.feet[1])
    talon(a, x - 9 + d.feet[0])
    a.pose(*up)
    far_arm(a, d)
    body = drape(
        a,
        [(x - 9, x + 12, 41), (x - 14, x + 16, 48), (x - 13, x + 14, 60), (x - 14 - fl * 0.2, x + 16 + fr * 0.2, 78), (x - 17 - fl * 0.6, x + 19 + fr * 0.6, 92), (x - 19 - fl, x + 21 + fr, 99)],
        ROBE, 5, 0.15, 1.4,
    )
    a.tone(a.wedge([(x - 1, 62), (x - 3 - fl * 0.2, 80), (x - 5 - fl * 0.5, 100)], 1.2, 1.4) & body, ROBE, -3)
    # 갈라진 자락 사이의 흰 속옷
    a.puff(a.shape([(x - 6 - fl * 0.2, 80), (x - 4 - fl * 0.2, 80), (x - 5 - fl * 0.5, 100), (x - 11 - fl * 0.7, 100)], False) & body, IV[:3], 6)
    # 깃과 동정
    a.limb([(x + 9, 44), (x + 2, 52), (x - 8, 61)], [2, 2, 1.8], NI[1:], sep=INK, full=True, clip=body)
    for dy, c in ((0, IV[3]), (-1, IV[2])):
        a.line([(x + 7, 43 + dy), (x, 51 + dy), (x - 9, 59 + dy)], c, body)
    # 붉은 세조대와 술
    a.limb([(x - 14, 61), (x - 2, 63), (x + 15, 60)], [1.5, 1.7, 1.5], RED, sep=INK, full=True, clip=body)
    sw, kx = fr * 0.35, x - 9
    for dx, ln in ((0, 24), (4, 19)):
        a.limb([(kx + dx - 1, 63), (kx + dx + sw * 0.4, 63 + ln * 0.6), (kx + dx + sw, 63 + ln)], [0.9, 0.9, 0.9], RED[1:3], sep=INK, full=True)
        a.limb([(kx + dx + sw, 63 + ln), (kx + dx + sw * 1.3, 69 + ln)], [1.5, 1.9], RED[:3], sep=INK, full=True)
    a.ell(kx + 1, 63, 2.8, 2.3, RED, sep=INK, full=True)

    a.pose()
    crow_head(a, hx, hy, d)
    gx, gy, rot = d.hat
    if rot:
        # 갓이 벗겨지며 드러난 까치집 머리
        a.tufts([((hx + dx * 0.5, hy - 7), (hx + dx * 0.8, hy - 11), (hx + dx, hy - 15 - k), 2) for dx, k in ((-8, 0), (9, 1), (-3, 3), (3, 4))], FEA)
    beads(a, [(hx + 9, hy - 5), (hx + 11, hy + 7), (hx + 7, hy + 18)])
    gat(a, hx + 1 + gx, hy - 11 + gy, rot)
    if d.eye == "glow":
        a.grid(hx + 2, hy - 11, FLARE, EYE_LEG)
    a.pose(*up)
    near_arm(a, d)
    a.pose()
    return a


def open_wing(a: Big, x: float, s: int) -> None:
    """소매 밖으로 펼친 날개. s는 -1이면 왼쪽, 1이면 오른쪽"""
    def row(items: Sequence[tuple[float, float, float, float]], w: float, bias: float, gloss: float) -> None:
        for dx, y, deg, ln in items:
            p, t = (x + s * dx, y), deg if s < 0 else 180 - deg
            a.limb([p, polar(p, t - 5 * s, ln * 0.55), polar(p, t, ln)], [w * 0.8, w, w * 0.4], FEA, sep=INK, full=True, bias=bias, tip=(GLOSS, gloss))

    # 팔을 따라 늘어진 깃, 끝에서 손가락처럼 갈라지는 깃, 뿌리를 덮는 짧은 깃
    row([(12, 44, 268, 42), (16, 41, 262, 41), (20, 37, 255, 40), (23, 32, 247, 38)], 4.2, 0.04, 0.55)
    row([(25, 28, 230, 31), (25, 28, 208, 22), (25, 28, 185, 19.6), (25, 28, 161, 20), (25, 28, 137, 25), (25, 28, 113, 23)], 3.7, 0, 0.74)
    row([(14, 42, 262, 15), (18, 37, 248, 15), (22, 32, 228, 14), (25, 28, 200, 12), (25, 27, 165, 11), (25, 27, 128, 12)], 3.4, 0.08, 1)
    a.limb([(x + s * 10, 44), (x + s * 19, 35), (x + s * 26, 26)], [3, 3.6, 3], FEA, sep=INK, full=True, bias=0.12)


def far_arm(a: Big, d: Crow) -> None:
    x = d.ax
    if d.act == "write":
        r_sleeve(a, [(x - 6, 44), (x - 13, 49), (x - 22, 62), (x - 25, 66), (x - 22, 84), (x - 14, 85), (x - 7, 70)], ((x - 25, 67), (x - 22, 84)), ROBE, [[(x - 15, 83), (x - 14, 66)]])
    elif d.act == "call":
        r_sleeve(a, [(x - 6, 44), (x - 13, 48), (x - 20, 57), (x - 25, 62), (x - 22, 85), (x - 14, 88), (x - 7, 70)], ((x - 25, 63), (x - 22, 85)), ROBE, [[(x - 17, 85), (x - 15, 66)]])
    elif d.act == "rope":
        r_sleeve(a, [(x - 4, 42), (x - 14, 40), (x - 24, 40), (x - 24, 52), (x - 18, 66), (x - 10, 69), (x - 5, 58)], ((x - 25, 41), (x - 24, 52)), ROBE, [[(x - 17, 63), (x - 18, 48)], [(x - 11, 66), (x - 11, 50)]])
    elif d.act == "spread":
        open_wing(a, x, -1)
        open_wing(a, x, 1)
        r_sleeve(a, [(x - 4, 43), (x - 14, 40), (x - 23, 32), (x - 25, 45), (x - 22, 62), (x - 18, 74), (x - 14, 70), (x - 8, 74)], ((x - 23, 32), (x - 25, 45)), ROBE, [[(x - 18, 72), (x - 18, 54)], [(x - 12, 70), (x - 11, 54)]])
    elif d.act == "reel":
        r_sleeve(a, [(x - 5, 43), (x - 13, 44), (x - 25, 40), (x - 29, 60), (x - 22, 68), (x - 14, 65), (x - 7, 64)], ((x - 25, 40), (x - 29, 59)), ROBE, [[(x - 21, 66), (x - 18, 50)]])
        wing_hand(a, x - 30, 44, [(100, 13), (125, 14), (150, 14), (175, 13), (205, 9)])


def near_arm(a: Big, d: Crow) -> None:
    x = d.ax
    if d.act == "write":
        # 펼친 명부를 받쳐 들고 이름을 적는다
        ox, oy = x - 41, 59
        wing_hand(a, ox + 14, oy + 17, [(200, 9), (222, 9), (245, 8)])
        a.poly([(ox - 1, oy + 2), (ox + 11, oy - 1), (ox + 23, oy + 2), (ox + 23, oy + 15), (ox + 11, oy + 13), (ox - 1, oy + 15)], P["lacquer"][2], sep=INK, full=True)
        a.poly([(ox, oy + 1), (ox + 10, oy - 2), (ox + 10, oy + 10), (ox, oy + 13)], PP[3])
        a.poly([(ox + 12, oy - 2), (ox + 22, oy + 1), (ox + 22, oy + 13), (ox + 12, oy + 10)], PP[2])
        a.line([(ox + 11, oy - 1), (ox + 11, oy + 11)], PP[0])
        for c in range(3):
            glyphs(a, ox + 2 + c * 3, oy + 2 - c, 3, c)
        glyphs(a, ox + 19, oy + 2, 3, 5)
        quill(a, (ox + 13, oy + 17), 118, 10, 1.7)
        r_sleeve(a, [(x + 8, 44), (x + 15, 47), (x + 20, 58), (x + 19, 74), (x + 12, 84), (x + 1, 83), (x - 4, 75), (x - 5, 60), (x + 1, 58), (x + 6, 54)],
                 ((x - 5, 59), (x - 1, 82)), ROBE, [[(x + 10, 83), (x + 11, 68), (x + 12, 56)], [(x + 4, 82), (x + 5, 70)]])
        brush(a, x - 14, 57, 214, 20, 1.2)
        wing_hand(a, x - 9, 60, [(150, 9), (170, 10), (192, 8)])
    elif d.act == "call":
        # 병풍처럼 접힌 명부가 땅까지 펼쳐진다
        ox = x - 45
        for i in range(5):
            y = 62 + i * 8.4
            s0, s1 = (0, -4) if i % 2 == 0 else (-4, 0)
            a.poly([(ox + s0, y), (ox + s0 + 16, y), (ox + s1 + 16, y + 8.4), (ox + s1, y + 8.4)], PP[3] if i % 2 == 0 else PP[2], sep=INK if i == 0 else PP[0], full=i == 0)
            for c in range(4):
                glyphs(a, ox + (s0 + s1) / 2 + 2 + c * 3.4, y + 1.5, 2, c + i * 3)
        # 붉은 도장
        a.stamp(ox + 9, 98, [(i, j) for i in range(4) for j in range(4)], RED[2])
        a.stamp(ox + 9, 98, [(1, 1), (2, 2)], PP[3])
        a.limb([(ox - 1, 61), (ox + 17, 61)], [1.6, 1.6], P["lacquer"][1:4], sep=INK, full=True)
        wing_hand(a, ox + 19, 63, [(158, 9), (182, 10), (206, 9)])
        brush(a, x - 23, 53, 150, 20)
        r_sleeve(a, [(x + 8, 44), (x + 14, 48), (x + 18, 58), (x + 11, 73), (x - 3, 82), (x - 11, 80), (x - 14, 57), (x - 5, 57), (x + 2, 52)],
                 ((x - 14, 57), (x - 11, 79)), ROBE, [[(x - 3, 80), (x - 1, 66), (x + 4, 56)], [(x + 8, 75), (x + 9, 63)]])
        wing_hand(a, x - 18, 57, [(130, 9), (150, 10), (172, 9)])
    elif d.act == "rope":
        hx, hy = a.at(x - 29, 46)
        nx, ny = a.at(x - 1, 72)
        keep = a.ang, a.piv, a.off
        a.pose()
        rope(a, [(hx, hy), (hx + 6, hy + 12), (hx + 16, hy + 18), (nx, ny)])
        rope(a, ring(11, 52, 9, 6.6, -30, 330))
        rope(a, [(hx, hy), (hx - 4, hy), (19, 55)])
        a.ell(19, 55, 2.8, 2.6, RED[1:], sep=INK, full=True)
        for k in (0, 4):
            rope(a, ring(nx - 3 + k, ny + 9, 5, 9))
        a.ang, a.piv, a.off = keep
        wing_hand(a, x - 28, 46, [(128, 11), (150, 12), (172, 12), (196, 10)])
        r_sleeve(a, [(x + 8, 44), (x + 15, 48), (x + 23, 60), (x + 23, 78), (x + 15, 88), (x + 7, 85), (x + 2, 68), (x + 8, 61)],
                 ((x + 2, 68), (x + 7, 85)), ROBE, [[(x + 15, 86), (x + 15, 70), (x + 14, 58)]])
        wing_hand(a, x - 1, 73, [(205, 8), (230, 9), (255, 9)])
    elif d.act == "spread":
        r_sleeve(a, [(x + 5, 43), (x + 16, 40), (x + 24, 32), (x + 26, 45), (x + 23, 62), (x + 20, 75), (x + 15, 71), (x + 9, 76), (x + 7, 58)], ((x + 24, 32), (x + 26, 45)), ROBE, [[(x + 19, 73), (x + 19, 54)], [(x + 13, 71), (x + 12, 54)]])
    elif d.act == "reel":
        r_sleeve(a, [(x + 8, 44), (x + 14, 47), (x + 19, 58), (x + 18, 74), (x + 12, 84), (x + 1, 83), (x - 4, 74), (x - 5, 58), (x + 2, 57), (x + 6, 54)],
                 ((x - 5, 58), (x - 1, 81)), ROBE, [[(x + 10, 83), (x + 11, 68), (x + 12, 56)], [(x + 4, 82), (x + 5, 70)]])
        wing_hand(a, x - 9, 62, [(120, 9), (145, 10), (170, 10), (195, 9)])


CROW_FRAMES = [
    Crow(),
    Crow(b=1, ruff=1),
    Crow(ax=52, eye="call", act="call", head=(1, 0), nod=6, gape=16, ruff=1),
    Crow(ax=64, lean=-10, head=(2, 0), nod=-4, gape=12, eye="stern", act="rope", flare=(6, 4), feet=(-14, 8), tail=5, ruff=3),
    Crow(ax=48, eye="glow", act="spread", gape=30, nod=6, flare=(7, 7), tail=-8, ruff=5),
    Crow(ax=54, lean=8, eye="ouch", act="reel", head=(0, 2), nod=14, gape=20, hat=(6, -2, 17), flare=(5, 0), feet=(-3, 2), tail=10, ruff=4),
]


def crow_frame(d: Crow) -> Big:
    a = crow(d)
    if d.act == "reel":
        # 놓친 명부와 붓, 빠진 깃
        a.poly([(9, 84), (22, 80), (26, 92), (13, 97)], P["lacquer"][1], sep=INK, full=True)
        a.poly([(9, 82), (21, 78), (25, 90), (13, 94)], PP[3], sep=INK, full=True)
        for i in range(4):
            a.line([(12 + i * 3, 84 - i), (14.5 + i * 3, 91 - i)], INK)
        brush(a, 14, 68, 215)
        quill(a, (84, 52), 40, 9, 1.8)
        quill(a, (12, 22), 200, 9, 1.8)
    a.outline()
    if d.act == "spread":
        for x, y, h in ((14, 100, 12), (83, 102, 13)):
            fire_ball(a, x, y, h)
    return a


# ================================================================ 대화창 얼굴
NOD = {"normal": 0, "tired": 2, "gentle": 0}
# 가까운 눈과 먼 눈. 눈꺼풀이 얼마나 내려왔는지로 표정이 갈린다
FACE_EYES = {
    "normal": (
        ["....LLLLLL....", "..LLlllllllL..", ".LllllllllllL.", "KKKKKKKKKKKKKL", "KwwwKKKKwwwwKK", "KwwKKWKKKwwwvK", ".KwKKKKKKwwvK.", "..KwKKKKwwvK..", "...KKKKKKKK...", "..gguuuuugg..."],
        ["..LLLL..", ".LllllL.", "KKKKKKKK", "KwKKKwwK", "KwKWKKvK", ".KKKKwK.", "..KKKK..", "...uug.."],
    ),
    "tired": (
        ["..LLLLLLLLL...", ".LlllllllllL..", "LllllllllllllL", "LlllllllllllLL", "KKllllllllllKK", ".KKKKKKKKKKKK.", ".KwwKKKKwwwvK.", "..KKKKKKKKKK..", ".uuUUUUUUUUuu.", "..uuuUUUuuuu..", "...gguuuugg..."],
        ["..LLLL..", ".LllllL.", "LllllllL", "LllllllL", "KKKKKKKK", ".KwKKwK.", ".uKKKKu.", "..uUUu..", "...uu..."],
    ),
    "gentle": (
        ["....LLLLLL....", "..LLllllllLL..", ".LllllllllllL.", "LllllKKKKllllL", "lllKKKKKKKKlll", "lKKKKggggKKKKl", "KKKggggggggKKK", "Kg..........gK"],
        ["..LLLL..", ".LllllL.", "LllKKllL", "lKKKKKKl", "KKKggKKK", "Kg....gK"],
    ),
}
FACE_LEG = {"K": INK, "L": ST[3], "l": ST[2], "g": ST[1], "w": IV[3], "v": IV[2], "W": WHITE, "u": PU[2], "U": PU[1]}


def crow_face(mood: str) -> Bust:
    b = Bust()
    tired = mood == "tired"
    n = NOD[mood]
    # 검은 도포
    body = area((3, 72, 1), (7, 65), (18, 61), (30, 59), (46, 58), (58, 60), (67, 66), (70, 72, 1))
    b.form(body, ROBE, 9, 0.04)
    for p in ([(13, 65), (16, 72)], [(58, 63), (56, 72)], [(64, 66), (63, 72)]):
        b.line(p, INK, body)
        b.line([(x + 1, y) for x, y in p], NI[2], body)
    for off, c in ((-4, INK), (-3, NI[2]), (-2, NI[3]), (-1, NI[3]), (0, INK), (1, IV[2]), (2, IV[3]), (3, IV[3]), (4, IV[1])):
        b.line([(54 - off, 57), (46 - off, 65), (38 - off, 73)], c)
    # 머리와 목
    head = area((58, 30), (52, 21), (38, 18), (24, 20), (15, 27), (13, 33), (16, 42), (24, 50), (28, 60), (40, 65), (54, 61), (61, 50), (61, 39))
    head = np.roll(head, n, 0)
    b.form(head, FEA, 15, -0.12, INK)
    if tired:
        # 갓 밑으로 삐져나온 까치집
        fb.tufts(b, [(56, 33, 8, -3, 2.4), (57, 36, 10, 1, 2.2), (56, 40, 9, 4, 2)], FEA, NI[0], 0.1)
    # 갓 그늘
    b.step(area((8, 20, 1), (66, 20, 1), (66, 29 + n), (38, 26 + n), (10, 28 + n)), FEA, -1, head)
    # 잔깃
    for x, y in ((46, 40), (51, 36), (55, 41), (42, 45), (56, 33), (27, 27), (30, 25), (48, 29), (52, 31)):
        b.line([(x, y + n), (x - 1, y + 2 + n), (x - 3, y + 3 + n)], FEA[3], head)
    # 목덜미를 덮는 텁수룩한 깃. 뒤쪽 가닥에는 보랏빛 윤기가 돈다
    fb.tufts(b, [(57, 44 + n, 5, 13, 4), (53, 48 + n, 3, 14, 4)], GLOSS, NI[0], 0.02)
    fb.tufts(b, [(46, 50 + n, 1, 14, 4), (39, 51 + n, -2, 14, 4), (32, 50 + n, -4, 12, 3.6)], FEA, NI[0], -0.02)
    fb.tufts(b, [(55, 39 + n, 4, 12, 3.4), (50, 43 + n, 2, 12, 3.4)], GLOSS, NI[0], 0.02)
    fb.tufts(b, [(43, 45 + n, 0, 12, 3.4), (37, 46 + n, -2, 11, 3)], FEA, NI[0], 0.02)
    beak(b, mood, n)
    for (x, y), rows in zip(((31, 27), (15, 29)), FACE_EYES[mood]):
        b.grid(x, y + n, rows, FACE_LEG)
    fb.gat(b, 37 + tired * 2, 19 + tired, {"normal": 0, "tired": 9, "gentle": -2}[mood], [INK, HA[0], HA[1], HA[2]], 32, PU[1])
    if tired:
        overtime(b)
    for i, (x, y) in enumerate(((60, 30), (61, 35), (61, 40), (60, 45), (58, 50), (55, 55), (51, 59), (46, 62))):
        c = P["teal"] if i % 3 == 0 else P["brass"]
        b.fill(oval(x + 0.5, y + n + 0.5, 1.7, 1.7), INK)
        b.fill(oval(x + 0.5, y + n + 0.5, 1.1, 1.1), c[2])
        b.px(c[3], (x, y + n))
        b.px(c[1], (x + 1, y + n + 1))
    return b


def overtime(b: Bust) -> None:
    """갓에 붙인 야근 쪽지와 식은땀"""
    slip = area((33, 3, 1), (43, 4.4, 1), (41.4, 19.4, 1), (31.4, 18, 1))
    b.sep(slip, INK)
    b.fill(slip, PP[3])
    b.line([(33, 3), (43, 4.4)], WHITE, slip)
    b.grid(34, 6, [".K..K.", "K.K.KK", "K.K.K.", ".K..KK", "......", "KKKKK.", "....K.", "KKKKKK", "K.....", "KKKKK."], {"K": RED[1]})
    b.grid(48, 36, ["...K...", "..KBK..", "..KbK..", ".KbwBK.", "KbwbbBK", "KbbbbBK", ".KBBBK.", "..KKK.."], {"K": INK, "b": BL[4], "B": BL[3], "w": WHITE})


def beak(b: Bust, mood: str, n: int) -> None:
    """길고 굵은 부리. 입꼬리가 표정을 거든다"""
    drop = 4 if mood == "tired" else 0
    if drop:
        b.fill(area((36, 48 + n), (24, 51 + n), (10, 56 + n), (22, 60 + n), (34, 57 + n)), RED[0])
    low = area((34, 50 + n + drop * 0.4), (21, 53 + n + drop), (11, 56 + n + drop, 1), (18, 58.4 + n + drop), (28, 58 + n + drop), (36, 53 + n + drop * 0.5))
    b.form(low, BEAK[:3], 5, -0.12, INK)
    if drop:
        b.form(area((31, 53 + n), (22, 55 + n), (17, 57 + n), (24, 58 + n), (32, 56 + n)), RED[1:3], 3, 0, INK, clip=~low)
    up = area((33, 38 + n), (28, 33 + n), (22, 35 + n), (14, 41 + n), (7, 49 + n), (4, 58 + n, 1), (12, 54 + n), (22, 52 + n), (33, 50 + n), (37, 45 + n))
    b.form(up, ST, 10, -0.16, INK)
    b.line([(25, 35 + n), (16, 41 + n), (9, 49 + n)], ST[4], up)
    # 콧구멍과 그 위를 덮는 뻣뻣한 깃
    b.line([(19, 45 + n), (23, 43 + n)], INK)
    b.line([(19, 46 + n), (23, 44 + n)], ST[0])
    fb.tufts(b, [(36, 45 + n, -6, 1, 2), (35, 41 + n, -8, 2, 2.2), (32, 37 + n, -8, 3.4, 2.2), (28, 34 + n, -5, 3, 1.8)], FEA, NI[0], 0)
    if mood == "gentle":
        b.line([(33, 51 + n), (38, 49 + n), (41, 45 + n)], INK)
        b.line([(34, 53 + n), (40, 51 + n), (43, 46 + n)], NI[4])
        for x in (42, 45, 48):
            b.line([(x + 1, 38 + n), (x, 41 + n)], P["rose"][1])
    else:
        b.line([(34, 51 + n), (38, 51 + n), (41, 54 + n + drop * 0.3)], INK)


def main() -> None:
    folder = Path(sys.argv[sys.argv.index("--preview") + 1]) if "--preview" in sys.argv else None
    frames = [crow_frame(d) for d in CROW_FRAMES]
    if folder:
        im = sheet([[a.cv for a in frames]], 96, 112)
        preview(im, folder / "boss_reaper_4.png", 4, "#606c3c")
    build("boss_reaper", frames, ("idle", "breathe", "ready", "strike", "cast", "hurt"), 96, 112, 50)
    fb.put("reaper", [(m, lambda m=m: crow_face(m)) for m in FACE_EYES])


if __name__ == "__main__":
    main()
