"""달 방앗간. 떡메, 돌절구, 초승달, 토기와 왕 떡 찧는 토끼. 마을에 놓일 방석도 함께 그린다. 방석은 props_tales.py가 담는다.

실행: python3 tools/art/den_moonmill.py [--preview 폴더]
결과: public/assets/mobs_moonmill.png(48x48, 5칸 x 7줄), boss_moonhare.png(128x160, 6칸 x 2줄).
몹의 줄: 떡메, 번쩍 들린 떡메, 돌절구, 엎어진 돌절구, 초승달, 입맛을 다시는 초승달, 토기. 왼쪽을 본다.
왕의 줄: 떡메를 들고 섰다, 주저앉아 떡을 먹는다. charm()은 기운의 아이콘 24x24를 돌려준다.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Callable, Sequence

import numpy as np
from PIL import Image

from boss_kit import Big, finish, plug
from den_fortuneyard import black, grown, local
from den_yarnyard import blob, drop, flat, inspect, look, over, part, slab, star, streak
from mob_kit import WHITE, Pt, Ramp
from pix import INK, PAL, Cv, off_palette, rgba, save, sheet
from tiger_clocktiger import Rig

P = PAL
IV, BRASS, RED, BLUE, ROSE, SKIN = P["ivory"], P["brass"], P["red"], P["blue"], P["rose"], P["skin"]
PUR, TEAL, LEAF = P["purple"], P["teal"], P["leaf"]
PAPER, DIRT, STEEL, FF, FIRE = P["paper"], P["dirt"], P["steel"], P["foxfire"], P["fire"]
GLOW = P["glow"][0]

FW = FH = 48
FOOT = 45

WOOD = [DIRT[0], DIRT[1], DIRT[2], DIRT[3], DIRT[4]]
ENDGRAIN = [PAPER[1], PAPER[2], PAPER[3], IV[3]]
RICE = [IV[1], IV[2], IV[3], WHITE]
CLOTH = [IV[1], IV[2], IV[3], WHITE]

LG = {
    "k": INK, "w": WHITE, "i": IV[2], "I": IV[3], "y": BRASS[3], "Y": BRASS[2], "o": BRASS[1], "O": BRASS[0], "p": ROSE[2], "P": ROSE[1],
    "r": RED[2], "R": RED[3], "d": RED[0], "D": RED[1], "t": ROSE[1], "b": BLUE[4], "B": BLUE[3], "g": GLOW, "s": SKIN[3], "S": SKIN[2],
    "e": STEEL[4], "E": STEEL[3], "n": STEEL[0], "l": FIRE[4],
}


# ================================================================ 떡메
MAUL = {
    # 이를 악물고 다문 입. 눈은 앞을 노려본다
    "grit": ["kkk....kkk", ".kkkk.kkk.", ".wkkw.wkk.", ".wkkw.wkk.", "..........", ".kkkkkkkk.", "kk......k."],
    "shut": ["..........", "kkk....kkk", ".kkkk.kkkk", "..........", "..........", ".kkkkkkkk.", "kk......k."],
    "squeeze": ["kk......kk", ".kkk..kkk.", "..kkkkkk..", ".kkk..kkk.", "kk......kk", "..kkkkkk..", ".kwkwkwkk."],
    "mad": ["kk......kk", "kkkk..kkkk", "wkkk..kkkw", ".wkk..kkw.", "..kkkkkk..", ".kwkwkwkk.", ".kkkkkkkk."],
    "dizzy": ["kk.k..k.kk", "..k....k..", "kk.k..k.kk", "..........", "...kkkk...", "..kdttdk..", "...kkkk..."],
    # 번쩍 들렸다. 눈을 부릅떴다
    "glare": ["kk......kk", "wkkk..kkkw", "wwkk..kkww", "wwkk..kkww", "wwww..wwww", "..........", "..kkkkkk.."],
    "blink": ["kk......kk", ".kkk..kkk.", "..........", "kkkk..kkkk", "..........", "..........", "..kkkkkk.."],
    "smash": [".kk....kk.", "..kkkkkk..", ".kk....kk.", "..........", ".kkkkkkkk.", ".kwkwkwkk.", ".kkkkkkkk."],
}


def hull(pts: Sequence[Pt]) -> list[Pt]:
    """점들을 감싸는 볼록한 테두리"""
    q = sorted(set(pts))

    def half(ps: Sequence[Pt]) -> list[Pt]:
        out: list[Pt] = []
        for p in ps:
            while len(out) > 1 and (out[-1][0] - out[-2][0]) * (p[1] - out[-2][1]) <= (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0]):
                out.pop()
            out.append(p)
        return out[:-1]

    return half(q) + half(q[::-1])


def rice_bit(a: Rig) -> None:
    """통나무 밑에 납작하게 눌어붙은 찰떡. 턱 밑에 두면 수염으로, 뭉치면 솜방울로 보인다"""
    a.board([(4, 8.6), (9, 5.8), (15, 5), (18.6, 6), (17.4, 8.6), (15.4, 8), (15, 11.4), (13, 11.4), (12.6, 8.8), (9.6, 9.4), (8.6, 11.4), (6.6, 11)], RICE, 3, 0.2)


def cloud(a: Rig, puffs: Sequence[tuple[float, float, float]], floor: float) -> None:
    """바닥에서 피어오른 떡가루 구름. 뾰족하면 얼음으로, 길쭉하면 뼈로 보이므로 둥근 뭉치를 합친다"""
    m = np.zeros((a.h, a.w), bool)
    for x, y, r in puffs:
        m |= a.ell_mask(x, y, r, r * 0.92)
    m &= a.yy <= floor
    a.puff(m, RICE, 5, sep=INK, full=True, bias=0.2)
    # 뭉치마다 아래쪽에 그늘을 넣어 겹친 것이 보이게 한다
    for x, y, r in puffs:
        if r > 3:
            e = a.ell_mask(x, y, r - 0.4, r * 0.92 - 0.4) & ~a.ell_mask(x - 0.9, y - 1.1, r - 0.4, r * 0.92 - 0.4)
            a.fill(e & m, RICE[1])


def maul(a: Rig, eye: str, tails: float = 0, bit: bool = True, haft: Sequence[Pt] | None = None, root: Pt = (10, -9)) -> None:
    """떡메 머리. (0, 0)은 얼굴이 있는 나이테 면의 가운데이고 통나무가 오른쪽으로 물러난다.
    haft는 자루의 나머지 점. 자루는 통나무 옆구리에 박힌다"""
    bx, by = 14, -3
    ring = [(math.cos(math.radians(t)), math.sin(math.radians(t))) for t in range(0, 360, 12)]
    disc = [(9.4 * c, 11.4 * s) for c, s in ring]
    back = [(bx + 7.8 * c, by + 10.4 * s) for c, s in ring]
    if haft and root[1] > 0:
        part(a, [root, *haft], [2.2] * (len(haft) + 1), WOOD[1:], 0.12)
    m = a.puff(a.shape(hull(back + disc), False), WOOD, 9, sep=INK, full=True, bias=0.1)
    for d in (-7, -1.4, 3, 7):
        a.line([(8.6 - abs(d) * 0.1, d), (bx + 7, by + d * 0.9)], WOOD[1], m)
    a.line([(9, -4.6), (bx + 5, by - 4.4)], WOOD[4], m)
    if haft and root[1] <= 0:
        a.ell(*root, 3.4, 2.4, [DIRT[0]], clip=m)
        part(a, [root, *haft], [2.2] * (len(haft) + 1), WOOD[1:], 0.12)
    f = grown(a, 0, 0, 9.4, 11.4, ENDGRAIN, bias=0.16)
    # 나이테는 가장자리에만 둔다. 가운데는 얼굴 자리다
    a.fill(f & ~a.ell_mask(0, 0, 8.2, 10.2), DIRT[4])
    a.fill(a.ell_mask(0, 0, 7.3, 9.3) & ~a.ell_mask(0, 0, 6.4, 8.4) & f, DIRT[4])
    # 마르면서 테두리에서 안으로 튼 금. 민얼굴이면 달걀로 보인다
    for q in ([(6.4, 8), (3.4, 6.6)], [(-3.4, 10.6), (-2.6, 8)], [(9, 1.6), (6.4, 1.6)]):
        a.line(q, DIRT[2], f)
    # 이마에 질끈 맨 무명 끈. 통나무를 돌아 뒤에서 묶는다
    part(a, [(-8.4, -5.4), (-3, -7), (4, -7.2), (8.6, -6)], [1.5] * 4, CLOTH[1:], 0.2)
    part(a, [(8.4, -6), (13, -7.4), (18, -8.4)], [1.5, 1.5, 1.4], CLOTH[:3], 0.2)
    look(a, -0.6, 2, MAUL[eye], LG)
    if bit:
        rice_bit(a)
    # 뒤로 날리는 끈의 두 끝
    for dx, dy in ((8, -3 + tails), (7, 2 + tails)):
        part(a, [(19, -7), (19 + dx * 0.5, -7 + dy * 0.8), (19 + dx, -7 + dy)], [1.1, 1.3, 1.1], CLOTH[1:], 0.1)


def ell_mask(self: Rig, x: float, y: float, rx: float, ry: float) -> np.ndarray:
    cx, cy = self.at(x, y)
    c, s = math.cos(self.ang), math.sin(self.ang)
    dx, dy = self.xx - cx, self.yy - cy
    return np.hypot((dx * c + dy * s) / rx, (-dx * s + dy * c) / ry) <= 1


Rig.ell_mask = ell_mask  # type: ignore[attr-defined]


def mallet(f: int) -> Big:
    a = Rig(FW, FH)
    if f in (0, 1):
        # 숨을 쉴 때 통 튀어 오르고 자루가 꼬리처럼 까딱인다
        a.push(0, (0, 0), (13, 32.6 - f * 2))
        maul(a, "shut" if f else "grit", f * 2, haft=[(19, -17), (26, -26)] if f else [(19, -15), (28, -20)])
    elif f == 2:
        a.push(12, (0, 0), (17, 33))
        # 자루를 활처럼 뒤로 당겼다. 통나무에 붙여 눕히면 한 덩어리로 뭉친다
        maul(a, "squeeze", 4, haft=[(13, -19), (20, -23), (26, -18)])
    elif f == 3:
        a.push(-14, (0, 0), (12, 25))
        maul(a, "mad", -1, haft=[(20, -13), (31, -9)])
    else:
        a.push(9, (0, 0), (14, 32))
        maul(a, "dizzy", 4, haft=[(12, -18), (20, -24), (25, -19), (22, -12)])
    plug(a, 2)
    a = finish(a, FOOT)
    if f == 1:
        streak(a, [[(8, 44), (13, 44)], [(17, 44), (22, 44)]])
    elif f == 2:
        streak(a, [[(28, 6), (34, 3), (41, 5)], [(3, 18), (6, 21)], [(1, 26), (4, 27)]])
    elif f == 3:
        streak(a, [[(33, 34), (43, 34)], [(30, 38), (38, 38)], [(27, 42), (33, 42)]])
        streak(a, [[(1, 13), (4, 16)], [(1, 36), (4, 34)], [(8, 9), (9, 12)]], BRASS[3])
    elif f == 4:
        star(a, 4, 15)
        star(a, 13, 9)
    return a


def mallet_up(f: int) -> Big:
    """번쩍 들렸다. 자루 끝으로 서서 머리가 칸 위 끝에 닿는다"""
    a = Rig(FW, FH)
    if f in (0, 1, 2):
        rot, x, y = [(-14, 13, 15.4), (-8, 15, 14.6), (9, 20, 16)][f]
        foot = (27, 43.6)
        # 자루 끝은 땅에 붙어 있고 머리만 흔들린다
        a.push(rot, (0, 0), (x, y))
        t = math.radians(-rot)
        dx, dy = foot[0] - x, foot[1] - y
        end = (dx * math.cos(t) - dy * math.sin(t), dx * math.sin(t) + dy * math.cos(t))
        maul(a, ["glare", "blink", "mad"][f], [0, 2, 3][f], False, [end], (10, 7))
        a.pop()
        # 땅에 닿은 자루 끝을 감은 새끼
        part(a, [(25, 38.4), (29, 38.8)], [1.3, 1.3], PAPER[1:], 0.1)
        part(a, [(25, 41.4), (29, 41.8)], [1.3, 1.3], PAPER[1:], 0.1)
    elif f == 3:
        # 바닥을 찍었다. 떡 반죽이 사방으로 튄다
        cloud(a, [(4.6, 38, 3.6), (8, 41, 4), (34, 40, 4.6), (40, 40, 4), (38, 35.6, 3)], 44)
        a.push(-24, (0, 0), (17, 30))
        maul(a, "smash", -2, False, [(17, -20), (22, -26)], (10, -9))
        a.pop()
        cloud(a, [(5, 43, 3.4), (10.6, 43.4, 3.8), (17, 44, 3.4), (23, 43.8, 3.8), (29.4, 43.2, 4), (36, 43.4, 3.8), (42, 43.6, 3)], 44)
    else:
        a.push(16, (0, 0), (17, 16))
        maul(a, "dizzy", 5, False, [(17, 14), (6, 21), (19, 26)], (10, 7))
        a.pop()
    plug(a, 2)
    a = finish(a, FOOT)
    if f == 0:
        streak(a, [[(3, 28), (3, 32)], [(8, 30), (8, 35)], [(13, 31), (13, 35)]])
    elif f == 1:
        streak(a, [[(4, 29), (4, 32)], [(9, 31), (9, 34)]])
    elif f == 2:
        streak(a, [[(2, 7), (5, 9)], [(1, 14), (5, 14)], [(4, 30), (7, 28)]])
    elif f == 3:
        streak(a, [[(4, 18), (7, 9), (13, 3)], [(1, 16), (4, 7), (8, 3)]])
        for x, y in ((3, 27), (41, 28), (45, 33)):
            over(a, lambda c, x=x, y=y: c.ell(x, y, 1.7, 1.5, RICE[1:], bias=0.2))
    elif f == 4:
        star(a, 5, 7)
        star(a, 42, 33)
    return a


# ================================================================ 돌절구
STONE = [STEEL[0], STEEL[1], STEEL[2], STEEL[3], STEEL[4]]
MOSS = [LEAF[2], LEAF[3], LEAF[4]]
MORTAR = {
    # 두꺼운 눈썹 아래로 치켜뜬 눈과 한 일자 입
    "stern": ["kkkkk....kkkkk", ".kkkkk..kkkkk.", "..wkkw..wkkw..", "..wkkw..wkkw..", "..............", "....kkkkkk....", "..............", "....eeeeee...."],
    "doze": ["kkkkk....kkkkk", ".kkkkk..kkkkk.", "..............", "..kkkk..kkkk..", "..............", "....kkkkkk....", "..............", "....eeeeee...."],
    "strain": ["kkk........kkk", ".kkkkk..kkkkk.", "...kkkkkkkk...", "..wwkk..kkww..", "..............", "...kkkkkkkk...", "...kwkwkwkk...", "...kkkkkkkk..."],
    "ouch": ["..kk......kk..", "...kkk..kkk...", ".....k..k.....", "...kkk..kkk...", "..kk......kk..", "....kkkkkk....", "...kddttddk...", "....kkkkkk...."],
    # 엎어져서 눈만 끔벅인다
    "upset": ["..kkk....kkk..", ".kwwwk..kwwwk.", ".kkkwk..kkkwk.", ".kkkwk..kkkwk.", "..kkk....kkk..", "..............", ".....kkkk.....", "....k....k...."],
    "upset2": ["..............", ".kkkkk..kkkkk.", ".k...k..k...k.", "..............", "..............", ".....kkkk.....", ".....kddk.....", ".....kkkk....."],
}
CHISEL = [(-15, -17, 1), (-12, -20, 0), (12, -19, 1), (15.4, -14, 0), (10.4, -4.6, 0), (13, -9, 1), (-15, -11, 0), (-10.4, -4, 1), (4, -3.4, 0), (-4, -2.6, 0), (6, -20.4, 0), (-3, -20.8, 1)]


def stonebowl(a: Rig, eye: str, dough: float = 1, wob: float = 0, k: float = 1, gape: float = 4.6, moss: bool = True) -> np.ndarray:
    """돌절구. (0, 0)은 밑바닥 가운데. k는 폭, gape는 아가리가 보이는 만큼. dough가 0이면 떡이 없다"""
    H = 23
    w = 19 * k
    body = [(-w, -H), (w, -H), (w, -H + 4.6), (w - 1.6, -H + 6), (w - 1, -H + 9), (w - 3, -7), (w - 7, -2), (w - 9, 0.6), (-w + 9, 0.6), (-w + 7, -2), (-w + 3, -7), (-w + 1, -H + 9), (-w + 1.6, -H + 6), (-w, -H + 4.6)]
    m = a.puff(a.shape(body, False), STONE, 10, sep=INK, full=True, bias=0.04)
    lx, ly = local(a)
    # 아가리 테 아래의 턱
    lip = -H + 5.4 + gape * np.sqrt(np.clip(1 - (lx / w) ** 2, 0, 1)) * 0.7
    a.fill(m & (np.abs(ly - lip) < 0.6), STONE[0])
    a.tone(m & (ly - lip > 0.6) & (ly - lip < 2), STONE, -1)
    for x, y, d in CHISEL:
        x *= k
        a.stamp(x, y, [(0, 0), (1, 1 if d else -1)], STONE[1])
        a.stamp(x, y, [(0, 1 if d else 0), (1, 2 if d else 0)], STONE[4])
    # 위에서 본 두툼한 테와 속
    r = grown(a, 0, -H, w, gape, STONE[2:], bias=0.3)
    hole = a.ell_mask(0, -H + 0.2, w - (4.4 if gape < 6 else 3.4), gape - 1.5)
    a.fill(hole & r, STONE[0])
    if dough:
        c = Rig(a.w, a.h)
        c.stack, c.ang = list(a.stack), a.ang
        t = H + 5.6 * dough
        slab(c, [(-w + 5, -H + 2), (-w + 5.4, -H - 2), (-7 * k + wob, -t), (1 + wob * 1.4, -t - 1.6), (7 * k + wob, -t + 0.6), (w - 5, -H - 1.6), (w - 5, -H + 2)], RICE, 6, True, 0.16)
        px = np.array(c.cv.im)
        px[(ly > -H) & ~hole] = 0
        a.cv.paste(Image.fromarray(px, "RGBA"), 0, 0)
    if moss:
        for x, y, r0 in ((13 * k, -H + 2.4, 3.6), (16 * k, -H + 4, 2.4), (10 * k, -H + 3.6, 2)):
            a.ell(x, y, r0, r0 * 0.6, MOSS, bias=0.1, clip=m | r)
        a.stamp(14 * k, -H + 6, [(0, 0), (0, 1), (2, 0)], MOSS[1])
        a.ell(-11 * k, -3.6, 3.4, 1.8, MOSS, bias=0.1, clip=m)
    look(a, *((-2.6, -9.6) if gape < 6 else (0, -6.6)), MORTAR[eye], LG)
    return m


def stone_foot(a: Rig, x: float, y: float, deg: float = 0) -> None:
    a.push(deg, (0, 0), (x, y))
    a.board([(-4.6, -3), (3.4, -3), (4.4, 0), (4.4, 2), (-6, 2), (-6, -0.6)], STONE[:4], 3, 0.12)
    a.pop()


def stonemortar(f: int) -> Big:
    a = Rig(FW, FH)
    if f in (0, 1):
        stone_foot(a, 17, 42.6)
        stone_foot(a, 32, 42.6)
        a.push(0, (0, 0), (24, 40.4 + f))
        # 무거워서 몸은 꿈쩍 않고 떡 반죽만 부풀어 오른다
        stonebowl(a, "doze" if f else "stern", 1.7 if f else 1, -1 if f else 0)
    elif f == 2:
        stone_foot(a, 20, 41, 16)
        stone_foot(a, 34, 42.6)
        a.push(13, (0, 0), (26.6, 39.4))
        stonebowl(a, "strain", 1.2, 3)
    elif f == 3:
        a.push(-19, (0, 0), (25, 39.4))
        stone_foot(a, -7, 2.6)
        stone_foot(a, 8, 2.6)
        stonebowl(a, "strain", 1.2, -4)
    else:
        stone_foot(a, 16, 42.6, -10)
        stone_foot(a, 33, 42.6, 8)
        a.push(6, (0, 0), (24, 40.6))
        m = stonebowl(a, "ouch", 0.5, 2, moss=False)
        for pts in ([(9, -24), (7, -19), (11, -16), (8, -11)], [(11, -16), (15, -14)]):
            a.line(pts, INK, m)
            a.line([(x + 1, y) for x, y in pts], STONE[4], m)
    plug(a, 2)
    a = finish(a, FOOT)
    if f == 2:
        streak(a, [[(2, 18), (4, 21)], [(1, 26), (4, 27)], [(1, 34), (4, 33)]])
    elif f == 3:
        streak(a, [[(38, 40), (46, 40)], [(37, 43), (44, 43)]])
        streak(a, [[(1, 40), (4, 41)], [(1, 34), (3, 36)]], BRASS[3])
    elif f == 4:
        for x, y, d in ((42, 9, 20), (31, 5, 50), (6, 9, -30)):
            over(a, lambda c, x=x, y=y, d=d: c.push(d, (0, 0), (x, y)) and c.board([(-2.4, -1), (0.4, -2.4), (2.4, 0), (0, 2)], STONE[1:], 2, 0.2))
        star(a, 13, 6)
    return a


def tipped(f: int) -> Big:
    """옆으로 엎어졌다. 아가리가 앞을 보고 떡 반죽이 쏟아졌다"""
    a = Rig(FW, FH)
    rot, x, y, eye = [(-82, 36.6, 27.6, "upset"), (-82, 36.6, 27.6, "upset2"), (-70, 37.6, 28.4, "strain"), (-96, 34, 26.6, "strain"), (-84, 37, 27.4, "ouch")][f]
    kick = [0, 1, 0.4, -0.6, 1.4][f]
    # 허공에서 버둥대는 짧은 다리
    for i, (dx, dy) in enumerate(((3.4, -9.6), (3.4, 5.4))):
        d = (kick if i == 0 else -kick) * 3.4
        part(a, [(x - 1, y + dy), (x + dx, y + dy + d * 0.5)], [2.2, 2.2], STONE[:4])
        stone_foot(a, x + dx + 2.6, y + dy + d + 0.4, -90 + d * 5)
    a.push(rot, (0, 0), (x, y))
    stonebowl(a, eye, 0, 0, 0.88, 9, moss=False)
    for u, v, r0 in ((13.6, -13.6, 2.2), (12.4, -10.8, 1.6)):
        a.ell(u, v, r0 * 0.7, r0, MOSS, bias=0.1)
    # 속을 꽉 채운 반죽. 위쪽에만 빈 속이 조금 보인다
    inside = a.ell_mask(-6.4, -23, 19 * 0.88 - 8.6, 7)
    a.pop()
    # 반죽이 기둥처럼 서면 딴 것으로 보인다. 아가리 전체에서 한 덩어리로 넓게 흘러내려 바닥에 퍼진다
    far = [0, 1.4, -1, 0, 0.6][f]
    if f == 3:
        # 온몸을 퍼덕여 반죽을 앞으로 튀긴다
        spill = inside | a.shape([(15, 18), (9, 16), (2, 8), (5, 19), (1, 24), (5, 27), (1.4, 34), (6, 35), (3, 43), (10, 38), (15, 39)], True)
    else:
        spill = inside | a.shape([(20, 26), (13, 26), (10, 30), (9, 34), (4.6, 36.4), (1.8 - far * 0.3, 40.6), (1.8, 44), (4, 44.8), (30 + far, 44.8), (32 + far, 42.8), (28, 41), (24, 41.8), (21, 38)], True)
    a.puff(spill, RICE, 8, sep=INK, full=True, bias=0.12)
    if f != 3:
        # 겹겹이 접히며 늘어진 자락
        for pts in ([(11, 32), (14, 35), (19, 35)], [(6, 38), (12, 40), (20, 39)]):
            a.line(pts, RICE[1], spill)
            a.line([(u, v + 1) for u, v in pts[:2]], WHITE, spill)
    plug(a, 2)
    a = finish(a, FOOT)
    if f in (0, 1):
        streak(a, [[(46, 10), (44, 8)], [(46, 41), (44, 43)]] if f else [[(45, 9), (43, 7)]])
    elif f == 2:
        streak(a, [[(40, 6), (43, 9), (45, 13)], [(37, 4), (39, 5)]])
    elif f == 3:
        for q, w in ((3, 29), (3, 4)):
            over(a, lambda c, q=q, w=w: c.ell(q, w, 1.8, 1.5, RICE[1:], bias=0.2))
        streak(a, [[(1, 14), (4, 16)], [(8, 9), (9, 12)]], BRASS[3])
    elif f == 4:
        for q, w, d in ((24, 4, 20), (33, 6, 50)):
            over(a, lambda c, q=q, w=w, d=d: c.push(d, (0, 0), (q, w)) and c.board([(-2.4, -1), (0.4, -2.4), (2.4, 0), (0, 2)], STONE[1:], 2, 0.2))
        star(a, 6, 12)
    return a


# ================================================================ 초승달
MOON = [BRASS[1], BRASS[2], BRASS[3], FIRE[4]]
SHINE = [FIRE[2], FIRE[3], FIRE[4], WHITE]
LUNE = {
    # 자다 깬 눈. 위 눈꺼풀이 무겁다
    "sleepy": ["kkk.kkkk", "ooo.oooo", "kkk.kkkk", "wkk.wkkw", ".w...ww."],
    "shut": ["........", "........", "kkk.kkkk", "k.....k.", "........"],
    "aim": ["kk....kk", ".kk.kkk.", "wkk.wkkw", "wkk.wkkw", "........"],
    "bite": ["k.....kk", "kkk.kkk.", ".wk.wkkw", ".ww.wwww", "........"],
    "whirl": ["kk..kkkk", "..k.k..k", "k.k.k.kk", "kkk.k...", ".....kkk"],
    # 별이 박힌 큰 눈. 입맛을 다신다
    "greedy": [".kkk...kkk.", "kwwkk.kwwkk", "kwkkk.kwkkk", "kkkkk.kkkkk", "kkkwk.kkkwk", ".kkk...kkk."],
    "greedy2": [".kkk...kkk.", "kkwkk.kkwkk", "kwwwk.kwwwk", "kkwkk.kkwkk", "kkkkk.kkkkk", ".kkk...kkk."],
    "chomp": ["kk......kk", ".kkk.kkkk.", "..wk.kww..", "..ww.www.."],
}


def lune(a: Rig, ramp: Ramp, r: float = 16.7,cut: Pt = (-8.6, -0.4), cr: float = 13.4, sq: float = 0.94) -> np.ndarray:
    """초승달. (0, 0)은 바깥 원의 가운데. cut과 cr은 파낸 원"""
    out = a.ell_mask(0, 0, r * sq, r)
    m = out & ~a.ell_mask(*cut, cr * sq, cr)
    a.puff(m, ramp, 6, sep=INK, full=True, bias=0.1)
    return m


def pockmarks(a: Rig, m: np.ndarray, ramp: Ramp, spots: Sequence[tuple[float, float, float]]) -> None:
    """달의 곰보 자국"""
    for x, y, r in spots:
        a.ell(x, y, r, r * 0.8, [ramp[0]], clip=m)
        a.ell(x + 0.5, y + 0.6, r - 0.5, r * 0.8 - 0.4, [ramp[1]], clip=m)


def earring(a: Rig, x: float, y: float, ln: float, sway: float = 0) -> None:
    """끝에 매단 별 귀걸이"""
    tx, ty = x + sway, y + ln
    a.line([(x, y), (tx, ty)], INK)
    a.line([(x + 1, y), (tx + 1, ty)], IV[3])
    pts = []
    for i in range(10):
        q = math.radians(-90 + i * 36)
        d = 4.4 if i % 2 == 0 else 1.9
        pts.append((tx + 0.4 + math.cos(q) * d, ty + 4 + math.sin(q) * d))
    a.board(pts, [BLUE[3], BLUE[4], WHITE], 3, 0.3)


def crescent(f: int) -> Big:
    a = Rig(FW, FH)
    rot, x, y, eye = [(0, 25, 19, "sleepy"), (7, 25, 20.4, "shut"), (16, 30, 19, "aim"), (-12, 19, 20, "bite"), (38, 26, 20, "whirl")][f]
    a.push(rot, (0, 0), (x, y))
    if f == 2:
        # 활처럼 뒤로 당긴 몸
        m = lune(a, MOON, 17.4, (-10, -0.4), 15.4, 0.86)
    elif f == 3:
        # 두 끝이 맞물리게 오므렸다
        m = lune(a, MOON, 16.6, (-6.6, -0.2), 11, 1)
    else:
        m = lune(a, MOON)
    # 뾰족한 코와 입술, 턱
    nx = 4.6 if f != 3 else 4
    slab(a, [(nx + 3, -5), (nx, -2.4), (nx - 6.4, 2.6), (nx - 5, 4), (nx + 1.4, 4)], MOON, 4, False, 0.14)
    a.fill(a.shape([(nx + 0.4, -3.4), (nx + 5, -4), (nx + 5, 4), (nx + 0.8, 3.2)], False), MOON[2])
    a.line([(nx - 3, 3), (nx + 1, 2.6)], MOON[1])
    pockmarks(a, m, MOON, [(8.6, 9.6, 2), (4.6, 13, 1.4), (12, -6, 1.3)] if f != 4 else [(8.6, 9.6, 2), (4.6, 13, 1.4)])
    look(a, 8.4, -3, LUNE[eye], LG)
    a.ell(9.4, 3.2, 2, 1.3, [FIRE[2]], clip=m)
    if f in (0, 1, 2):
        a.line([(3, 7), (6, 7), (7, 6)], INK)
    elif f == 3:
        a.line([(3, 7), (7, 5)], INK)
    else:
        a.ell(4.4, 7.4, 2.2, 1.8, [RED[0]], clip=m)
    tip = {0: (-9.4, -12.4), 1: (-9.4, -12.4), 2: (-7, -14.6), 3: (-7.4, -10), 4: (-9.4, -12.4)}[f]
    a.pop()
    p = (tip[0] * math.cos(math.radians(rot)) - tip[1] * math.sin(math.radians(rot)) + x, tip[0] * math.sin(math.radians(rot)) + tip[1] * math.cos(math.radians(rot)) + y)
    earring(a, p[0], p[1] + 1, 4, [0, 2, 3, 4, -3][f])
    plug(a, 2)
    a = finish(a, FOOT)
    if f == 2:
        streak(a, [[(44, 31), (46, 27)], [(41, 36), (44, 34)]])
    elif f == 3:
        streak(a, [[(38, 12), (46, 12)], [(40, 19), (46, 19)], [(39, 26), (46, 26)]])
        streak(a, [[(1, 12), (4, 14)], [(1, 28), (4, 26)]], BRASS[3])
    elif f == 4:
        streak(a, [[(5, 26), (7, 32), (12, 36)], [(43, 12), (41, 6), (36, 3)]])
        star(a, 42, 34)
    return a


def moon_jaw(f: int) -> Big:
    """가장 멀쩡한 사람을 보고 입맛을 다신다. 두 끝이 벌어져 큰 입이 되었다"""
    a = Rig(FW, FH)
    rot, x, y, eye, gap = [(4, 25, 19, "greedy", 0), (-2, 25, 20, "greedy2", 1.4), (18, 28, 19.4, "greedy", 3), (-6, 19, 20, "chomp", -4), (30, 26, 19.4, "whirl", 0)][f]
    a.push(rot, (0, 0), (x, y))
    # 초승달의 몸은 그대로 두고 오목한 안쪽이 붉은 입이 된다. 둥근 공에 입을 파면 달로 보이지 않는다
    cr = 12.4 + gap * 0.5
    cut = (-11.6, 1.4)
    if f == 3:
        # 두 끝의 이빨이 딱 맞물렸다
        cut, cr = (-6.4, 1), 10
    m = a.ell_mask(0, 0, 16.7, 16.7) & ~a.ell_mask(*cut, cr, cr)
    if f == 3:
        q = a.ell_mask(*cut, cr + 0.6, cr + 0.6) & a.ell_mask(0, 0, 16, 16)
        a.fill(q, RED[0])
        a.ell(-4, 7, 7, 4, [RED[2], RED[3], ROSE[2]], clip=q, bias=0.3)
    else:
        q = a.ell_mask(*cut, cr + 0.6, cr + 0.6) & ~a.ell_mask(cut[0] - 3.4, cut[1], cr, cr - 1) & a.ell_mask(0, 0, 16, 16)
        a._sep(q, INK, True)
        a.fill(q, RED[0])
    a.puff(m, SHINE[:3] if f == 3 else SHINE, 8, sep=INK, full=True, bias=0.0)
    lx, ly = local(a)
    if f != 3:
        # 입술의 안쪽 선을 따라 난 이빨 넷과 길게 내민 혀
        for tx, ty in ((-8.4, -10), (-3.6, -7.2)):
            a.board([(tx - 1.6, ty - 1), (tx + 2, ty + 0.4), (tx - 0.6, ty + 4)], [IV[3], WHITE], 2, 0.3)
        t = a.limb([(0, 6), (-5, 5.4), (-11, 7 + gap * 0.6), (-14.4, 11 + gap)], [3, 3.2, 3.2, 2.2], [RED[2], RED[3], ROSE[2]], sep=INK, full=True, bias=0.1)
        a.line([(-1, 6), (-6, 5.6), (-11, 7.6 + gap * 0.6)], RED[2], t)
    else:
        for tx, ty, d in ((-14.4, -3.4, 1), (-10, -7.4, 1), (-5, -8.4, 1), (-14.4, 5.6, -1), (-10, 9.6, -1)):
            a.board([(tx - 2, ty), (tx + 2, ty), (tx, ty + d * 5)], [IV[3], WHITE], 2, 0.3)
    # 벌어진 두 끝은 희게 빛난다. 다물 때는 이빨과 한 덩어리가 되므로 달빛 그대로 둔다
    if f != 3:
        a.fill(m & (lx < -8.4) & (np.abs(ly) > 9), WHITE)
    pockmarks(a, m, SHINE, [(10, 9.4, 1.9), (4.6, 13, 1.4)])
    a.ell(10, 2.4, 2.6, 1.5, [FIRE[2]], clip=m)
    look(a, 7.4, -5.2, LUNE[eye], LG)
    if eye.startswith("greedy"):
        a.line([(-1, -11), (2, -12)], INK)
        a.line([(8, -12), (12, -10)], INK)
    a.pop()
    # 별 귀걸이는 뒤통수로 넘어갔다
    earring(a, x + 14, y + 7, 2.6, [0, 2, 1, 5, -2][f])
    plug(a, 2)
    a = finish(a, FOOT)
    if f in (0, 1, 2):
        # 침이 한 방울 맺혔다 떨어진다
        drop(a, [6, 5, 11][f], [32, 35, 32][f])
        streak(a, [[(27, 0), (27, 1)], [(41, 5), (44, 2)], [(44, 14), (46, 13)]] if f != 1 else [[(33, 1), (34, 2)], [(43, 8), (46, 6)], [(45, 18), (46, 18)], [(18, 1), (19, 3)]], FIRE[4])
    elif f == 3:
        streak(a, [[(38, 10), (46, 10)], [(41, 17), (46, 17)], [(41, 24), (46, 24)]])
        streak(a, [[(1, 8), (4, 10)], [(1, 36), (4, 34)]], BRASS[3])
    else:
        streak(a, [[(4, 26), (6, 32), (11, 36)], [(43, 10), (41, 5), (36, 2)]])
        star(a, 5, 8)
    return a


# ================================================================ 토기
CLAY = [DIRT[1], SKIN[0], SKIN[1], SKIN[2], SKIN[3]]
JUG = {
    # 수줍어서 눈을 옆으로 피한다
    "shy": ["..k.....k..", ".k.......k.", "kkk.....kkk", "wkk.....wkk", "wkk.....wkk", "..........."],
    "shut": ["..k.....k..", ".k.......k.", "...........", "kkk.....kkk", "...........", "..........."],
    "tremble": ["..k.....k..", ".k.......k.", "kk.......kk", "..kk...kk..", "kk.......kk", "..........."],
    "bonk": ["kk.......kk", ".kkk...kkk.", "...........", "kkkk...kkkk", "...........", "..........."],
    "ouch": ["kk.......kk", "..kk...kk..", "kk.......kk", "...........", "...........", "..........."],
}


def jug_ear(a: Rig, s: int, lean: float, flop: float = 0) -> None:
    """토끼 귀처럼 솟은 고리 손잡이. 속이 뚫렸다"""
    x = s * 6
    top = -34.4 + abs(flop) * 0.6
    a.limb([(x - 3, -22), (x - 3.4 + lean * 0.5, -29), (x + lean, top), (x + 3.4 + lean * 0.5 + flop, -29 + abs(flop) * 0.3), (x + 3, -22)], [1.6] * 5, CLAY[1:] if s > 0 else CLAY[1:4], sep=INK, full=True, bias=0.1)


def jug_leg(a: Rig, x: float, y: float, tx: float, ty: float) -> None:
    part(a, [(x, y), (tx, ty - 1)], [1.6, 1.6], CLAY[:3])
    part(a, [(tx + 0.8, ty), (tx - 1.6, ty)], [1.8, 1.7], CLAY[1:4], 0.1)


def jug(a: Rig, eye: str, mouth: str = "small", ears: tuple[float, float] = (0, 0), flop: float = 0) -> np.ndarray:
    """빗살무늬 토기. (0, 0)은 뾰족한 바닥 끝"""
    jug_ear(a, -1, ears[0], 0)
    jug_ear(a, 1, ears[1], flop)
    m = slab(a, [(-11, -23), (11, -23), (12.4, -17), (11.6, -11), (8, -5), (1.6, 0.6), (-1.6, 0.6), (-8, -5), (-11.6, -11), (-12.4, -17)], CLAY, 9, False, 0.2)
    # 빗으로 그은 무늬. 얼굴 아래부터 뾰족한 바닥까지 생선뼈처럼 엇갈린다
    lx, ly = local(a)
    gx, gy = np.floor(lx + 0.5), np.floor(ly + 0.5)
    low = m & (gy > -10) & (gy < 0)
    if abs(a.ang) > 0.5:
        # 크게 기울면 한 점씩 맞춘 자리가 어긋나 무늬가 부서진다
        gx, gy = lx, ly
    zig = np.abs((gx + 32) % 8 - 4)
    # 세 줄마다 그으면 바둑판 그늘로 뭉개진다. 넉 줄마다 긋고 바로 아래를 밝혀 새긴 골로 보이게 한다
    row = np.floor((gy + zig + 32) % 4)
    a.fill(low & (row == 1), CLAY[4])
    a.fill(low & (row == 0), CLAY[0])
    # 볼록한 아가리와 그 둘레의 짧은 빗금
    r = grown(a, 0, -23, 11.6, 2.9, CLAY[2:], bias=0.3)
    a.ell(0, -23.2, 8.6, 1.5, [DIRT[0]], clip=r)
    for i in range(-3, 4):
        a.line([(i * 3 - 0.6, -18.6), (i * 3 + 0.6, -19.8)], CLAY[0], m)
    look(a, -1.4, -14, JUG[eye], LG)
    # 붉은 볼
    a.stamp(-10, -12, [(0, 0), (1, 0), (2, 0), (1, 1)], RED[3])
    a.stamp(6, -12, [(0, 0), (1, 0), (2, 0), (3, 0), (1, 1), (2, 1)], RED[3])
    if mouth == "small":
        a.stamp(-2, -12, [(0, 0), (1, 1), (2, 0)], INK)
    elif mouth == "wave":
        a.stamp(-3, -11.4, [(0, 0), (1, -1), (2, 0), (3, -1), (4, 0)], INK)
    else:
        a.ell(-1, -11, 2, 1.7, [RED[0]], sep=INK, full=True)
    return m


def jug_arm(a: Rig, pts: Sequence[Pt]) -> None:
    part(a, pts, [1.3] * len(pts), CLAY[1:4], 0.05)
    blob(a, *pts[-1], 1.9, 1.8, CLAY[2:], bias=0.2)


def claypot(f: int) -> Big:
    a = Rig(FW, FH)
    if f in (0, 1):
        jug_leg(a, 18, 36, 16.6, 43)
        jug_leg(a, 30, 36, 31, 43)
        a.push(-2 if f else 0, (0, 0), (24, 41.4 + f * 0.8))
        # 숨쉴 때 한쪽 귀가 까딱 접힌다
        jug(a, "shut" if f else "shy", ears=(-1.6 if f else 0, 2 if f else 0), flop=5 if f else 0)
        a.pop()
        # 한 손은 부끄러워 볼에 대고, 한 손은 옆구리에서 꼼지락거린다
        jug_arm(a, [(12.6, 30 + f), (9, 33 + f), (11.4, 29 - f)])
        jug_arm(a, [(35.4, 30 + f), (39.4, 33.6 + f), (36 + f, 36.6 + f)])
    elif f == 2:
        jug_leg(a, 18, 37, 15, 43)
        jug_leg(a, 30, 37, 33, 43)
        a.push(6, (0, 0), (23.6, 42))
        jug(a, "tremble", "wave", (2, -2))
        a.pop()
        jug_arm(a, [(12, 29), (7.6, 28), (8, 23)])
        jug_arm(a, [(37, 32), (41.6, 32), (42, 27)])
    elif f == 3:
        # 발끝으로 서서 아가리로 콩 박는다
        a.push(-46, (0, 0), (33, 37))
        jug(a, "bonk", "wave", (5, 5))
        a.pop()
        jug_leg(a, 31, 36, 29, 43)
        jug_leg(a, 34, 34, 41, 40)
        jug_arm(a, [(17.6, 34), (18, 39), (14, 41)])
        jug_arm(a, [(34, 21), (39, 18), (42, 21)])
    else:
        jug_leg(a, 22, 38, 18, 43)
        jug_leg(a, 29, 38, 33, 43)
        a.push(12, (0, 0), (24, 41))
        m = jug(a, "ouch", "o", (-4, 0), 0)
        for pts in ([(4, -22), (2, -18), (6, -15), (3, -11), (6, -7)], [(6, -15), (11, -14)]):
            a.line(pts, INK, m)
            a.line([(x + 1, y) for x, y in pts], CLAY[4], m)
        a.pop()
        jug_arm(a, [(16, 30), (11, 27), (10, 22)])
        jug_arm(a, [(37, 34), (42, 32), (43, 27)])
    plug(a, 1)
    a = finish(a, FOOT)
    if f == 2:
        streak(a, [[(6, 32), (4, 34), (6, 36), (4, 38)], [(42, 35), (44, 37), (42, 39), (44, 41)], [(9, 11), (7, 13), (9, 15), (7, 17)], [(43, 12), (41, 14), (43, 16), (41, 18)]])
    elif f == 3:
        streak(a, [[(1, 9), (4, 11)], [(3, 3), (5, 6)], [(1, 17), (3, 17)]], BRASS[3])
        streak(a, [[(38, 30), (44, 32)], [(41, 27), (46, 29)]])
    elif f == 4:
        over(a, lambda c: c.board([(9, 6), (13, 7), (11, 11), (8, 9)], CLAY[1:], 2, 0.2))
        star(a, 4, 15)
        star(a, 45, 13)
    return a


# ================================================================ 왕: 떡 찧는 토끼
KW, KH = 128, 160
KFOOT = 157
OX = 76  # 두 발의 가운데
COLS = [["idle", "breathe", "ready", "strike", "cast", "hurt"], ["idle", "breathe", "hurt"]]

FUR = [STEEL[2], STEEL[3], STEEL[4], WHITE]
FUR_FAR = [STEEL[1], STEEL[2], STEEL[3], STEEL[4]]
JOGORI = [BRASS[1], BRASS[2], BRASS[3], FIRE[4], WHITE]
JADE = [TEAL[0], TEAL[1], TEAL[2], TEAL[3], FF[3]]
APRON = [IV[1], IV[2], IV[3], WHITE]
INNER = [ROSE[1], ROSE[2]]

GAZE = {
    # (먼 눈, 가까운 눈). 붉고 큰 눈
    "sorry": (
        ["...kkkkk.", ".kkrrrrkk", "kkwwrrrrk", "kwwwwrrrk", "kwwwrkkrk", "kwwrkkkkk", "krrrkkkkk", "kDrrkkkRk", "kDDrrkRRk", ".kDDrRRk.", "..kkkkk.."],
        ["....kkkkkk..", "..kkkrrrrkk.", ".kkwwrrrrrkk", ".kwwwwrrrrrk", "kkwwwrkkkrrk", "kwwwrkkkkkrk", "kwwrrkkkkkRk", "krrrrkkkkkRk", "kDrrrrkkkRRk", ".kDDrrrrRRk.", "..kDDrRRRk..", "...kkkkkk..."],
    ),
    "shut": (["kk.....k", ".kkkkkkk", "..kkkkk."], ["k.......kk", "kkkkkkkkk.", ".kkkkkkk.."]),
    "glad": (["..kkkk..", ".kkkkkk.", "kk....kk", "k......k"], ["...kkkk...", ".kkkkkkkk.", "kkk....kkk", "kk......kk"]),
    "brace": (["kk......", "kkkkk...", ".wkkkkkk", "kwwrkkkk", "kwrkkkkk", "kDrkkkRk", ".kDrrRk.", "..kkkk.."], ["........kk", "....kkkkkk", ".kkkkkkkk.", "kwwwrkkrrk", "kwwrkkkkrk", "kDrrkkkkRk", ".kDDrrRRk.", "..kkkkkk.."]),
    "ouch": (["kk......", ".kkkk...", "...kkkk.", ".....kkk", "...kkkk.", ".kkkk...", "kk......"], ["........kk", "....kkkkk.", "..kkkk....", "kkk.......", "..kkkk....", "....kkkkk.", "........kk"]),
}


def lop(a: Rig, s: int, x: float, y: float, lift: float = 0, bend: float = 0) -> None:
    """축 늘어진 큰 귀. (x, y)는 뿌리. lift는 바깥으로 들린 각도, bend는 끝이 말린 만큼"""
    a.push(-s * lift, (0, 0), (x, y))
    pts = [(0, 0), (s * 6, 8), (s * 9.6 + bend * 0.4, 22), (s * 8 + bend, 40)]
    m = part(a, pts, [5, 7.6, 9.6, 6.4], FUR, 0.22 if s > 0 else 0.1)
    # 앞으로 비치는 분홍 속살. 귀가 접혀 반쪽만 보인다
    a.limb([(s * 3 - 2, 6), (s * 8 - 2.4 + bend * 0.4, 22), (s * 7 - 2 + bend, 38)], [1.6, 4.4, 2.4], INNER, clip=m, bias=0.3)
    a.pop()


def pulled_ears(a: Rig) -> None:
    """두 귀를 끌어다 얼굴을 가렸다. 먼 눈 하나만 그 사이로 내다본다"""
    far = part(a, [(-21, -17), (-29, -5), (-26, 9), (-17, 20)], [5, 7.4, 8.4, 6], FUR, 0.12)
    a.limb([(-24, -10), (-28, 0), (-26, 10), (-19, 18)], [1.4, 3.6, 4, 2.4], INNER, clip=far, bias=0.3)
    near = part(a, [(23, -17), (15, -7), (8, 5), (2, 21)], [5, 8.6, 10, 6.4], FUR, 0.26)
    a.limb([(20, -12), (14, -3), (9, 7), (4, 18)], [1.6, 4, 5, 2.6], INNER, clip=near, bias=0.3)


def knot(a: Rig, tails: float) -> None:
    """두건을 묶은 매듭과 두 끝. 귀 위로 나와야 묶은 것이 보인다"""
    for tx, ty, r in ((42, -30 + tails, 3.2), (40, -19 + tails, 3)):
        t = part(a, [(25, -24), (33, (-24 + ty) / 2 - 2), (tx, ty)], [2, 3.4, r], APRON, 0.1)
        a.line([(27, -24), (36, (-24 + ty) / 2 - 1)], APRON[1], t)
    blob(a, 25, -24, 4.4, 4.2, APRON, bias=0.15)
    a.line([(24, -26), (26, -22)], APRON[0])


def hood(a: Rig, slip: float = 0) -> None:
    """이마에 질끈 두른 흰 두건"""
    m = slab(a, [(-27, -11 + slip), (-27, -19 + slip), (-19, -28), (-4, -33), (12, -31.6), (23, -25), (28, -15), (27, -11), (14, -15), (-2, -16.6), (-17, -15 + slip * 0.6)], APRON, 9, True, 0.16)
    # 이마를 조인 자리에서 정수리로 퍼지는 주름
    for q in ([(24, -17), (14, -22), (2, -24)], [(25, -19), (17, -26), (8, -29)], [(22, -14.6), (8, -18.6), (-8, -19.6)]):
        a.fold(q, m, APRON, 1.1)
    for q in ([(-24, -15 + slip), (-16, -20), (-6, -22)],):
        a.fold(q, m, APRON, 0.9)
    # 옥빛 단
    lx, ly = local(a)
    low = m & ~np.roll(m, -2, 0)
    a.fill(low, TEAL[2])
    a.fill(low & np.roll(low, -1, 0), TEAL[3])


def muzzle(a: Rig, mouth: str, puffed: float = 0) -> None:
    """주둥이. 볼록한 두 뺨과 분홍 코, 앞니 둘"""
    if mouth in ("shout", "wail", "gasp"):
        big = mouth != "gasp"
        q = slab(a, [(-19, 13), (-9, 15), (2, 12.4), (4, 17), (0, 24 if big else 20), (-8, 27 if big else 21.6), (-16, 24 if big else 20)], [RED[0], RED[0], RED[1]], 6)
        a.ell(-7, 25 if big else 21, 8, 5, [RED[3], ROSE[2]], clip=q, bias=0.3)
    grown(a, 0, 9.6, 9.6, 7, FUR, bias=0.36, sep=STEEL[2])
    grown(a, -14, 9.6, 8.6, 6.6, FUR, bias=0.4, sep=STEEL[2])
    a.fill(a.shape([(-9, 8), (-4, 8), (-4, 12), (-9, 12)], False), WHITE)
    # 앞니
    if mouth in ("small", "shout", "wail", "gasp", "chew"):
        a.board([(-10.6, 13), (-3.4, 13), (-3.6, 19), (-10, 19)], [IV[2], IV[3], WHITE], 3, 0.3)
        a.line([(-7, 14), (-7, 19)], IV[0])
    if mouth in ("small", "flat", "chew"):
        a.line([(-7, 8), (-7, 13)], INK)
        a.line([(-17, 14), (-12, 15), (-7, 13), (-2, 15), (4, 13)], INK)
    elif mouth == "grit":
        # 큰 앞니로 아랫입술을 꾹 문다. 이를 두 줄로 드러내면 벽돌담으로 보인다
        a.line([(-7, 8), (-7, 13)], INK)
        q = a.board([(-11.4, 13), (-2.6, 13), (-3, 18), (-11, 18)], [IV[2], IV[3], WHITE], 3, 0.3)
        a.line([(-7, 14), (-7, 18)], IV[0], q)
        a.line([(-19, 19), (-17, 16), (-12, 14.4)], INK)
        a.line([(-2, 14.4), (3, 16), (5, 19)], INK)
        a.line([(-11, 21.4), (-7, 20.6), (-3, 21.4)], STEEL[2])
    else:
        a.line([(-7, 8), (-7, 13)], INK)
    # 세모난 분홍 코
    a.board([(-11.6, 2), (-3, 2), (-3.6, 5), (-7.2, 8.4), (-11, 5)], [ROSE[1], ROSE[2], GLOW], 3, 0.1)
    a.stamp(-10, 3, [(0, 0), (1, 0)], WHITE)
    # 수염
    for x0, y0, x1, y1 in ((8, 9, 17, 7), (8, 12, 18, 12.6)):
        a.line([(x0, y0), (x1, y1)], STEEL[2])


def hare_head(a: Rig, x: float, y: float, rot: float, gaze: str, mouth: str, ears: tuple[float, float] | None = (0, 0), slip: float = 0, tails: float = 0, stuffed: float = 0, bend: float = 0) -> None:
    """왕의 머리. (x, y)는 두 눈의 가운데. ears는 (먼 귀, 가까운 귀)가 들린 각도. 비우면 얼굴을 가린다.
    stuffed는 떡을 문 볼이 부푼 만큼"""
    a.push(rot, (0, 0), (x, y))
    if ears:
        lop(a, -1, -21, -17, ears[0], -bend)
    m = slab(a, [(-22, -20), (-6, -27), (12, -26), (24, -16), (28, -2), (28, 10), (21, 20), (6, 24), (-10, 24), (-22, 18), (-27, 7), (-27, -8)], FUR, 15, True, 0.36)
    if stuffed:
        c = grown(a, 14 + stuffed, 12, 14.4 + stuffed, 11.4 + stuffed, FUR, bias=0.3, sep=STEEL[2])
        a.ell(17, 12, 6.4, 4.4, [ROSE[2]], clip=c)
        a.line([(13, 14), (15, 10)], ROSE[1])
        a.line([(17, 15), (19, 11)], ROSE[1])
    else:
        a.ell(18, 9.6, 5.8, 3.8, [ROSE[2]], clip=m)
        a.ell(-24, 9, 3, 3, [ROSE[2]], clip=m)
        a.line([(15, 11), (17, 8)], ROSE[1])
        a.line([(19, 12), (21, 9)], ROSE[1])
    muzzle(a, mouth)
    far, near = GAZE[gaze]
    look(a, -16, -1.4, far, LG)
    look(a, 7.8, -1.8, near, LG)
    # 여덟팔자 눈썹. 안쪽이 들렸다
    up = 0 if gaze in ("ouch", "glad", "shut") else 1.2
    if gaze != "brace":
        a.limb([(-22.6, -7.4 - up), (-18, -10.8 - up), (-13, -12.4 - up)], [0.9, 1.2, 0.8], [STEEL[1]])
        a.limb([(2, -13 - up), (8, -11.6 - up), (15, -7.4 - up)], [0.8, 1.2, 0.9], [STEEL[1]])
    hood(a, slip)
    if ears:
        lop(a, 1, 23, -17, ears[1], bend)
    else:
        pulled_ears(a)
    knot(a, tails)
    a.pop()


# ---------------------------------------------------------------- 떡메
def great_maul(a: Rig, x: float, y: float, deg: float, up: float, down: float, rice: float = 1) -> None:
    """제 키만 한 떡메. (x, y)는 손으로 쥔 곳, up은 머리까지의 길이, down은 손 아래로 남은 자루.
    때리는 면은 왼쪽이다"""
    a.push(deg, (0, 0), (x, y))
    h = part(a, [(0, down), (0.6, 0), (0, -up + 6)], [3.4, 3, 3], WOOD, 0.12)
    a.line([(-0.6, down - 4), (0, 0), (-0.6, -up + 14)], WOOD[2], h)
    # 자루 끝에 감은 새끼
    for i in range(3):
        part(a, [(-3, down - 3 - i * 3), (3, down - 2 - i * 3)], [1.5, 1.5], PAPER[1:], 0.1)
    # 머리 위로 비어져 나온 자루 끝과 쐐기
    a.board([(-3.4, -up - 10), (-3, -up - 18), (3.4, -up - 18), (3.6, -up - 10)], WOOD, 3, 0.1)
    a.board([(-1, -up - 12), (-0.6, -up - 20), (1.6, -up - 20), (1.4, -up - 12)], ENDGRAIN, 2)
    m = a.puff(a.shape([(-19, -up - 13), (18, -up - 12), (21, -up - 9), (22.4, -up), (21, -up + 9), (18, -up + 12), (-19, -up + 13)], False), WOOD, 12, sep=INK, full=True, bias=0.08)
    for d in (-8.6, -4, 1.4, 5.4, 9.4):
        a.line([(-15, -up + d), (-4, -up + d + 0.8), (8, -up + d * 0.96), (20, -up + d * 0.9)], WOOD[1], m)
    a.line([(-13, -up - 6.4), (2, -up - 6)], WOOD[4], m)
    a.line([(5, -up - 1.6), (16, -up - 1.4)], WOOD[4], m)
    # 옹이
    a.ell(9.4, -up + 3.6, 3.4, 2, [WOOD[1]], clip=m)
    a.ell(9.4, -up + 3.6, 2, 1, [WOOD[3]], clip=m)
    # 터지지 않게 두른 새끼줄
    for q in (-11.6, 16):
        r = part(a, [(q, -up - 12.6), (q + 1.6, -up), (q, -up + 12.6)], [1.8, 1.9, 1.8], PAPER, 0.1)
        lx, ly = local(a)
        a.fill(r & (np.floor(ly + 0.5) % 4 < 1), PAPER[0])
    d = grown(a, -19, -up, 5.6, 13.4, ENDGRAIN, bias=0.14)
    for k in (0.78, 0.5):
        a.fill(d & a.ell_mask(-19, -up, 5.6 * k, 13.4 * k) & ~a.ell_mask(-19, -up, 5.6 * k - 1, 13.4 * k - 1), DIRT[4])
    a.stamp(-19, -up, [(0, 0), (0, 1)], DIRT[3])
    if rice:
        # 때리는 면에 눌어붙은 찰떡
        slab(a, [(-25, -up + 3), (-22, -up + 1), (-17, -up + 5), (-14, -up + 11), (-15, -up + 15), (-20, -up + 15), (-24, -up + 11)], RICE, 5, True, 0.2)
        cx, cy = a.at(-20, -up + 13)
        a.pop()
        part(a, [(cx, cy), (cx + 0.4, cy + 5 * rice), (cx - 0.4, cy + 9 * rice)], [2.6, 1.5, 2], RICE[1:], 0.2)
        return
    a.pop()


# ---------------------------------------------------------------- 몸
def paw(a: Rig, x: float, y: float, deg: float = 180, k: float = 1) -> None:
    """털손. deg는 손끝이 향하는 쪽"""
    m = blob(a, x, y, 6 * k, 5.6 * k, FUR, bias=0.3)
    t = math.radians(deg)
    ux, uy = math.cos(t), -math.sin(t)
    for s in (-1.7, 1.7):
        px, py = x + ux * 2.4 - uy * s, y + uy * 2.4 + ux * s
        a.line([(px, py), (px + ux * 3, py + uy * 3)], STEEL[2], m)


def arm(a: Rig, pts: Sequence[Pt], hand: tuple[float, float, float], r: float = 7.6, bias: float = 0.04) -> None:
    """저고리 소매. 끝동은 옥빛이다. hand는 (x, y, 손끝 방향)"""
    n = len(pts)
    m = part(a, pts, [r * (0.92 + 0.12 * i / (n - 1)) for i in range(n)], JOGORI, bias)
    (x0, y0), (x1, y1) = pts[-2], pts[-1]
    ln = math.hypot(x1 - x0, y1 - y0) or 1
    ux, uy = (x1 - x0) / ln, (y1 - y0) / ln
    # 끝동에서 팔꿈치로 모이는 주름 둘
    for k in (-0.35, 0.3):
        a.fold([(x1 - ux * 3 - uy * r * k, y1 - uy * 3 + ux * r * k), (x1 - ux * 9 - uy * r * k * 1.5, y1 - uy * 9 + ux * r * k * 1.5), (x1 - ux * 14 - uy * r * k * 2.4, y1 - uy * 14 + ux * r * k * 2.4)], m, JOGORI, 0.8)
    paw(a, *hand)
    nx, ny = -uy * (r + 0.2), ux * (r + 0.2)
    part(a, [(x1 + nx, y1 + ny), (x1 + ux * 1.6, y1 + uy * 1.6), (x1 - nx, y1 - ny)], [2.4, 2.8, 2.4], JADE[1:], 0.1)


def big_foot(a: Rig, x: float, y: float, deg: float = 0, far: bool = False) -> None:
    """길고 납작한 맨발. (x, y)는 뒤꿈치 바닥"""
    a.push(deg, (0, 0), (x, y))
    c = FUR_FAR if far else FUR
    m = slab(a, [(3, -3), (1, -9), (-8, -10), (-19, -9.4), (-26, -5.4), (-26.6, -1.6), (-22, 0.4), (0, 0.4)], c, 6, True, 0.12)
    for q in (-22, -17.4):
        a.line([(q, -7.4), (q - 1.6, -3)], c[0], m)
    a.pop()


def culotte(a: Rig, pts: Sequence[Pt], pleats: Sequence[Sequence[Pt]], far: bool = False) -> None:
    """치마처럼 넓은 옥빛 바지 한 가랑이"""
    m = slab(a, pts, JADE[:4] if far else JADE, 10, True, -0.12 if far else 0.02)
    for q in pleats:
        a.fold(q, m, JADE, 1.4)


def torso(a: Rig, puffed: float = 0) -> None:
    """옅은 노란 저고리와 옥빛 고름, 앞치마 끈"""
    m = slab(a, [(60, 92), (76, 88), (93, 91), (101, 100), (102, 114), (98, 123), (60, 123), (54, 112), (54, 100)], JOGORI, 13, True, 0.04)
    for q in ([(94, 102), (91, 112), (93, 121)], [(60, 106), (63, 114), (60, 121)]):
        a.fold(q, m, JOGORI, 1.2)
    # 흰 동정과 깃
    part(a, [(86, 90), (77, 101), (68, 107)], [3, 2.8, 2.4], JADE[1:], 0.1)
    part(a, [(86, 89), (77, 99), (70, 104)], [1.4, 1.4, 1.2], [IV[2], IV[3], WHITE], 0.2)
    part(a, [(62, 91), (66, 98), (70, 103)], [1.8, 1.8, 1.6], [IV[2], IV[3], WHITE], 0.2)


def goreum(a: Rig, x: float, y: float, sway: float = 0, long: float = 0) -> None:
    """저고리 고름. 팔이 앞을 지나는 칸에서는 long만큼 늘여야 소매 밑으로 끝이 드러난다"""
    for dx, ln in ((2, 22 + long), (7, 17 + long * 0.8)):
        part(a, [(x, y), (x + dx * 0.7 + sway * 0.3, y + ln * 0.5), (x + dx + sway, y + ln)], [1.8, 2, 2.4], [RED[1], RED[2], RED[3]], 0.05)
    part(a, [(x, y), (x + 7, y - 3), (x + 8, y + 2), (x, y)], [1.4, 1.7, 1.7, 1.2], [RED[1], RED[2], RED[3]], 0.1)
    blob(a, x, y, 2.6, 2.4, [RED[1], RED[2], RED[3]], bias=0.2)


FLOUR = [(-9, 10), (-6, 13), (3, 8), (8, 15), (-2, 18), (12, 10), (-12, 17), (5, 21), (0, 12), (-7, 22), (10, 22)]


def apron(a: Rig, x: float, y: float, w: float = 18, h: float = 27, sway: float = 0) -> None:
    """떡가루가 묻은 앞치마. (x, y)는 허리끈의 가운데"""
    m = slab(a, [(x - w + 3, y), (x + w - 3, y), (x + w + sway * 0.4, y + h * 0.5), (x + w + 1 + sway, y + h - 2), (x + sway, y + h + 1), (x - w - 1 + sway, y + h - 2), (x - w + sway * 0.4, y + h * 0.5)], APRON, 9, False, 0.12)
    for q in ([(x + 9, y + 3), (x + 12 + sway * 0.5, y + 14), (x + 11 + sway, y + h)], [(x - 8, y + 3), (x - 11 + sway * 0.5, y + 14), (x - 10 + sway, y + h)], [(x + 1, y + 4), (x + 1 + sway * 0.6, y + 12), (x + 1 + sway, y + 20)]):
        a.fold(q, m, APRON, 1.1)
    # 떡가루 손자국과 분홍 헝겊 조각
    for i, j in FLOUR:
        a.stamp(x + i + sway * 0.5, y + j, [(0, 0), (1, 0)], WHITE)
    q = a.board([(x + 3 + sway * 0.7, y + 13), (x + 11 + sway * 0.7, y + 13), (x + 11 + sway * 0.8, y + 20), (x + 3 + sway * 0.8, y + 20)], [ROSE[1], ROSE[2], GLOW], 4, 0.1, sep=ROSE[0])
    a.stamp(x + 7 + sway * 0.7, y + 16.4, [(0, -1), (0, 1), (-1, 0), (1, 0)], WHITE)
    a.stamp(x + 7 + sway * 0.7, y + 16.4, [(0, 0)], ROSE[1])
    part(a, [(x - w - 2, y + 1), (x, y + 2.4), (x + w + 4, y)], [2.2, 2.4, 2.2], APRON[1:], 0.1)


def scut(a: Rig, x: float, y: float) -> None:
    """동그란 꼬리"""
    m = blob(a, x, y, 8.4, 8, FUR, bias=0.1)
    for i, j in ((3, -4), (6, 0), (4, 4), (0, 2)):
        a.line([(x + i, y + j), (x + i + 1.6, y + j - 1.4)], FUR[0], m)


def legs(a: Rig, far: Pt, near: Pt, far_deg: float = 0, near_deg: float = 0, hip: Pt = (77, 118)) -> None:
    """두 발의 뒤꿈치 자리로 가랑이와 발을 함께 놓는다"""
    hx, hy = hip
    fx, fy = far
    big_foot(a, fx, fy, far_deg, True)
    culotte(a, [(hx - 18, hy), (hx + 4, hy), (fx + 8, fy - 18), (fx + 8, fy - 9), (fx - 6, fy - 6.4), (fx - 21, fy - 9), (fx - 20, fy - 20)], [[(hx - 10, hy + 6), (fx - 10, fy - 18), (fx - 12, fy - 8)], [(hx - 2, hy + 6), (fx + 1, fy - 18), (fx, fy - 7)]], True)
    nx, ny = near
    big_foot(a, nx, ny, near_deg)
    culotte(a, [(hx - 6, hy - 2), (hx + 22, hy - 2), (nx + 12, ny - 24), (nx + 14, ny - 10), (nx - 2, ny - 6), (nx - 20, ny - 9), (nx - 18, ny - 22)], [[(hx + 4, hy + 6), (nx - 9, ny - 20), (nx - 11, ny - 8)], [(hx + 12, hy + 6), (nx + 2, ny - 20), (nx + 1, ny - 7)], [(hx + 18, hy + 8), (nx + 9, ny - 20), (nx + 9, ny - 9)]])


def ricecake(a: Rig, x: float, y: float, r: float = 8, bite: bool = False, rot: float = 0) -> None:
    """둥글넓적한 흰 떡. 떡마다 사과의 꽃점이 찍혔다"""
    a.push(rot, (0, 0), (x, y))
    m = a.ell_mask(0, 0, r, r * 0.72)
    if bite:
        # 입 쪽에 난 잇자국 셋
        for i, j in ((r * 0.16, -r * 0.82), (r * 0.58, -r * 0.62), (r * 0.96, -r * 0.3)):
            m &= ~a.ell_mask(i, j, r * 0.3, r * 0.3)
    # 흰 털과 갈리도록 털보다 누르스름하다
    a.puff(m, RICE, 6, sep=INK, full=True, bias=0.06 if bite else 0.14)
    q = -0.2 if bite else 0.24
    a.stamp(r * q, -r * 0.1, [(0, -1), (0, 1), (-1, 0), (1, 0)], PUR[3])
    a.stamp(r * q, -r * 0.1, [(0, 0)], BRASS[2])
    a.pop()


def moonhare(name: str) -> Big:
    a = Rig(KW, KH)
    b = 1 if name == "breathe" else 0
    if name in ("idle", "breathe"):
        dy = b * 1.6
        scut(a, 106, 124)
        legs(a, (66, 156.4), (96, 156.4))
        a.push(0, (0, 0), (0, dy))
        torso(a)
        apron(a, 77, 119, sway=b * 1.6)
        goreum(a, 70, 106, -2 + b * 2.4, 15)
        # 먼 팔이 자루 위쪽을, 가까운 팔이 아래쪽을 쥔다
        great_maul(a, 33, 112, -3 + b * 2, 86, 38, 1 + b * 0.5)
        arm(a, [(60, 100), (52, 108), (43, 105)], (35, 103, 180), 6.8, -0.06)
        hare_head(a, 77, 71, 0, "shut" if b else "sorry", "small", (4 + b * 14, 2 + b * 10), tails=b * 4)
        arm(a, [(96, 102), (88, 117), (68, 121), (47, 120)], (36, 119, 180), 7.4)
        a.pop()
    elif name == "ready":
        # 떡메를 어깨 뒤로 넘기고 숨을 들이켠다
        scut(a, 98, 128)
        legs(a, (50, 156.4), (92, 156.4), hip=(70, 120))
        a.push(4, (70, 120), (-8, 1))
        torso(a)
        apron(a, 77, 119, sway=2)
        goreum(a, 70, 106, 3, 13)
        a.pop()
        # 자루가 가슴 앞에서 어깨 너머로 넘어간다. 등 뒤에 두면 손이 무엇을 쥐었는지 보이지 않는다
        great_maul(a, 62, 112, 27, 82, 22, 1)
        arm(a, [(48, 105), (42, 112), (48, 117)], (57, 122, 0), 6.4, -0.06)
        hare_head(a, 60, 74, 5, "brace", "grit", (24, 4), tails=2, bend=2)
        arm(a, [(86, 106), (92, 119), (80, 117)], (68, 107, 150), 7)
    elif name == "strike":
        # 온몸으로 내려찍는다. 떡가루가 왕관처럼 솟는다
        scut(a, 110, 112)
        legs(a, (74, 156.4), (112, 153), 0, 16, hip=(84, 118))
        a.push(-16, (84, 120), (0, 2))
        torso(a)
        apron(a, 77, 119, sway=6)
        goreum(a, 70, 106, 8)
        a.pop()
        cloud(a, [(17, 148, 7), (26, 149, 7), (35, 148, 7), (7, 146, 6), (6, 136, 4.4), (14, 142, 4.6), (45, 146, 7), (52, 138, 5), (44, 136, 4), (56, 147, 5)], 156)
        great_maul(a, 66, 110, -103, 42, 24, 0)
        cloud(a, [(7, 153, 6), (16, 155, 5.4), (25, 156, 5), (34, 155, 5.6), (43, 153, 6.4), (53, 153.6, 5.6), (61, 155.6, 3.6)], 156)
        arm(a, [(66, 104), (60, 107), (58, 109)], (54, 113, 200), 6.6, -0.06)
        hare_head(a, 64, 72, -12, "ouch", "shout", (48, 44), tails=-6, bend=0)
        arm(a, [(90, 108), (88, 116), (80, 112)], (71, 109, 190), 7.4)
    elif name == "cast":
        # 떡메를 하늘로 번쩍 들고 박자를 외친다
        scut(a, 106, 126)
        legs(a, (60, 156.4), (102, 156.4), hip=(77, 121))
        a.push(0, (0, 0), (0, 3))
        torso(a)
        apron(a, 77, 119)
        goreum(a, 70, 106, -2)
        a.pop()
        great_maul(a, 70, 43, 5, 23, 26, 0)
        arm(a, [(56, 106), (42, 92), (42, 68), (55, 50)], (64, 45, 60), 6.2, -0.04)
        arm(a, [(96, 106), (107, 92), (106, 68), (89, 48)], (78, 40, 120), 6.6)
        hare_head(a, 75, 81, 3, "glad", "shout", (24, 20), tails=8, bend=4)
    else:
        # 귀를 끌어다 얼굴을 가린다. 떡메는 내팽개쳤다
        scut(a, 108, 126)
        great_maul(a, 86, 148, -86, 58, 36, 0)
        legs(a, (68, 156.4), (98, 156.4), hip=(79, 120))
        a.push(4, (80, 120), (1, 1))
        torso(a)
        apron(a, 77, 119, sway=-2)
        goreum(a, 70, 106, -3)
        a.pop()
        hare_head(a, 76, 76, 7, "sorry", "flat", None, tails=-5)
        arm(a, [(60, 108), (47, 114), (47, 107)], (55, 98, 60), 6.6, -0.06)
        arm(a, [(98, 107), (100, 117), (88, 110)], (77, 101, 150), 7)
    plug(a, 6)
    a = finish(a, KFOOT)
    if name == "ready":
        streak(a, [[(76, 12), (71, 8)], [(122, 12), (125, 8)], [(66, 22), (60, 20)], [(28, 112), (22, 112)], [(30, 122), (25, 125)]])
    elif name == "strike":
        streak(a, [[(92, 30), (74, 24), (52, 26), (34, 36)], [(88, 22), (70, 16), (48, 19)]])
        streak(a, [[(4, 118), (8, 123)], [(14, 108), (16, 114)], [(54, 124), (57, 119)]], BRASS[3])
        flourburst_at(a, ((5, 124, 2.4), (47, 124, 2.6), (3, 112, 1.6)))
    elif name == "cast":
        streak(a, [[(44, 18), (37, 15)], [(43, 28), (36, 29)], [(46, 9), (41, 4)], [(100, 9), (105, 4)], [(103, 18), (110, 15)], [(102, 28), (110, 30)]], BRASS[3])
    elif name == "hurt":
        drop(a, 35, 58)
        drop(a, 32, 70)
        star(a, 26, 96, n=2)
        star(a, 112, 40, n=2)
        streak(a, [[(8, 112), (5, 108)], [(20, 110), (20, 105)], [(34, 112), (37, 108)]])
    return a


def flourburst_at(a: Rig, items: Sequence[tuple[float, float, float]]) -> None:
    """허공에 튄 떡 부스러기"""
    for x, y, r in items:
        over(a, lambda c, x=x, y=y, r=r: c.ell(x, y, r, r * 0.86, RICE[1:], bias=0.24))


def sole(a: Rig, x: float, y: float, rot: float, k: float = 1) -> None:
    """이쪽을 보는 발바닥. 분홍 살이 하나는 크고 셋은 작다"""
    a.push(rot, (0, 0), (x, y))
    m = slab(a, [(-8 * k, 4 * k), (-9 * k, -6 * k), (-6 * k, -13 * k), (0, -15 * k), (6 * k, -13 * k), (9 * k, -6 * k), (8 * k, 4 * k), (4 * k, 10 * k), (-4 * k, 10 * k)], FUR, 7, True, 0.3)
    a.ell(0, 2 * k, 4.6 * k, 5 * k, INNER, clip=m, bias=0.4)
    for i, j in ((-5, -7), (0, -9.6), (5, -7)):
        a.ell(i * k, j * k, 1.9 * k, 2.2 * k, INNER, clip=m, bias=0.5)
    a.pop()


def seated(name: str) -> Big:
    """둘째 모습. 주저앉아 제가 친 떡을 먹는다"""
    a = Rig(KW, KH)
    b, hurt = name == "breathe", name == "hurt"
    scut(a, 111, 145)
    # 눕혀 둔 떡메. 머리가 상 노릇을 해 떡 두 개가 놓였다
    great_maul(a, 62, 139, -90, 39, 62, 0)
    if not hurt:
        ricecake(a, 16, 114, 8.4)
        ricecake(a, 30, 113.4, 8.4, rot=4)
        ricecake(a, 23, 105 - b, 8.4, rot=-5)
    a.push(4 if hurt else 0, (80, 150), (3, 30))
    torso(a)
    a.pop()
    # 뻗은 두 다리와 이쪽을 보는 발바닥
    k = 5 if hurt else 0
    far = part(a, [(74, 146), (62, 149 - k * 0.6), (53, 148 - k)], [10, 9.4, 8], JADE[:4], 0.02)
    a.fold([(66, 140), (61, 149), (63, 156)], far, JADE, 1.2)
    sole(a, 49, 145 - k, -12 - k * 2 + b * 5, 0.86)
    near = part(a, [(100, 145), (90, 150), (74, 149 - k * 0.6)], [12, 10, 8.4], JADE, 0.06)
    for q in ([(96, 138), (90, 148), (91, 158)], [(104, 142), (99, 150), (100, 158)], [(84, 142), (80, 149), (82, 157)]):
        a.fold(q, near, JADE, 1.3)
    sole(a, 70, 144.6 - k, 9 + k * 2 - b * 5)
    if hurt:
        arm(a, [(62, 130), (48, 126), (44, 116)], (42, 108, 100), 6.6, -0.06)
        hare_head(a, 75, 98, 7, "ouch", "gasp", (40, 22), tails=-3, stuffed=1.4)
        arm(a, [(98, 131), (110, 134), (115, 126)], (116, 118, 90), 6.8)
    else:
        # 씹을 때마다 볼이 불룩거리고 귀가 까딱인다
        arm(a, [(62, 131), (50, 134), (48, 128)], (49, 121, 60), 6.6, -0.06)
        hare_head(a, 80, 97 + b * 1.6, 0, "shut" if b else "sorry", "chew", (6 + b * 12, 3 + b * 10), tails=b * 3, stuffed=3 if b else 1)
        ricecake(a, 58, 119 + b * 2, 12, True, -8)
        arm(a, [(101, 131), (96, 141), (80, 132)], (69, 124 + b * 2, 150), 7)
        paw(a, 49, 121 + b * 2, 30)
    plug(a, 6)
    a = finish(a, KFOOT)
    if hurt:
        # 먹던 떡과 쌓아 둔 떡이 함께 튀었다
        over(a, lambda c: ricecake(c, 17, 68, 10, True, -24))
        over(a, lambda c: ricecake(c, 11, 89, 8.4, rot=14))
        over(a, lambda c: ricecake(c, 23, 112, 8.4, rot=-8))
        flourburst_at(a, ((31, 62, 1.8), (6, 80, 1.8)))
        star(a, 44, 58, n=2)
        star(a, 112, 56, n=2)
        streak(a, [[(8, 56), (6, 51)], [(20, 54), (21, 48)]])
    elif b:
        streak(a, [[(121, 116), (124, 118)], [(122, 108), (126, 108)]])
    return a


# ================================================================ 기운의 아이콘
def charm() -> Cv:
    """떡메 머리와 그 아래에서 반으로 튀는 흰 떡. 24x24"""
    a = Rig(24, 24)
    # 내려찍는 떡메. 이 크기에서는 돌려 그리면 통나무 결이 뭉개져 한 점씩 찍는다
    a.cv.grid(0, 0, [
        "......kkkkkkkk..........",
        ".....k55544332k.........",
        ".....k54443322kkkkkkkkk.",
        ".....k54442322k45555554k",
        ".....k54442322k33333333k",
        ".....k54443322k22222222k",
        ".....k54424322kkkkkkkkk.",
        "....kcbacbacbaak........",
        "....kbacbacbaaak........",
        ".....kkkkkkkkkk.........",
        "....kccccbbbbbak........",
        "....kcbaaaaaabak........",
        "....kcbabbbbabak........",
        ".....kbaaaaaaak.........",
        "......kkkkkkkk..........",
    ], {"k": INK, "a": PAPER[0], "b": PAPER[1], "c": PAPER[2], **{str(i + 1): c for i, c in enumerate(WOOD)}})
    # 반으로 갈라진 떡. 한 쪽은 갈라진 면에 팥소가 보이고, 한 쪽은 옆으로 튀어 오른다.
    # 두 쪽을 똑같이 놓으면 떡메가 흰 신을 신은 것으로, 팥소를 둥글게 찍으면 눈알로 보인다
    cake = {**LG, "r": RED[1], "v": PUR[3]}
    a.cv.grid(0, 15, [
        "...kkkkkkk..",
        ".kkwwwwwiwk.",
        "kwwwwwwiwwwk",
        "kwwwwwwiwrwk",
        "kwwwwwwiwrwk",
        "kIwwwwIiwrwk",
        "kIIwwIIiwrwk",
        ".kkIIIIiwwk.",
        "...kkkkkkk..",
    ], cake)
    a.cv.grid(13, 11, [
        "......kkk..",
        "....kkwwwk.",
        "..kkwwwwwwk",
        ".kwwwwvwwIk",
        "kwwwwvyvwIk",
        "kkiwwwvwIIk",
        "..kkiwwwIIk",
        "....kkiIIk.",
        "......kkk..",
    ], cake)
    streak(a, [[(1, 10), (2, 11)], [(17, 9), (18, 8)], [(14, 21), (16, 22)]], BRASS[3])
    return a.cv


# ================================================================ 마을의 방석
def cushion() -> Cv:
    """버드나무 아래의 열셋째 방석. 위에서 비스듬히 본 붉은 비단. 26x14"""
    c = Cv(26, 14)
    silk = {"D": RED[0], "d": RED[1], "r": RED[2], "R": RED[3], "y": BRASS[3], "Y": BRASS[2], "o": BRASS[1], "w": IV[3], "O": BRASS[0]}
    # 발자국은 테와 다른 흰 실로 놓고 테에서 한 줄 뗀다. 붙으면 왕관으로 보인다
    rows = [
        "..........................",
        "..Yy..................yY..",
        "..oY.yyyyyyyyyyyyyyyy.Yo..",
        "....yRRRRRrrrrrrrrrrrY....",
        "....yRRRRRwwrrwwrrrrrY....",
        "...yRRwwRrwwrrwwrrwwrrY...",
        "...yRRwwrrrrrrrrrrwwrdY...",
        "..yRRrrrrrrwwwwrrrrrrddY..",
        "..yRrrrrrrwwwwwwrrrrdddY..",
        "..YyyyyyyyyyyyyyyyyyyYYo..",
        ".yY.ddddddddddddddddDD.oY.",
        ".Yo..DDDDDDDDDDDDDDDD..Oo.",
        ".o......................o.",
        "..........................",
    ]
    assert {len(r) for r in rows} == {26}
    return c.grid(0, 0, rows, silk).outline()


# ================================================================ 저장
MOBS: dict[str, Callable[[int], Big]] = {
    "mallet": mallet,
    "mallet+1": mallet_up,
    "stonemortar": stonemortar,
    "stonemortar+1": tipped,
    "crescent": crescent,
    "crescent+1": moon_jaw,
    "claypot": claypot,
}
AIR = {"crescent": 14, "crescent+1": 14}


def mob_pages(to: Path, small: Image.Image) -> None:
    light, dark = "#606c3c", "#30281f"
    for name, r0, r1 in (("maul", 0, 2), ("stone", 2, 4), ("moon", 4, 6), ("jug", 6, 7)):
        flat(small.crop((0, r0 * FH, small.width, r1 * FH)), 6, IV[1] if name == "stone" else light).convert("RGB").save(to / f"{name}.png")
    page = Image.new("RGBA", (small.width * 5 + 20, small.height * 2), rgba(dark))
    page.paste(flat(small, 2, dark), (0, 0))
    page.paste(flat(small, 1, light), (small.width * 2 + 10, 0))
    page.paste(flat(small, 1, IV[1]), (small.width * 2 + 10, small.height))
    page.paste(flat(black(small), 2, light), (small.width * 3 + 20, 0))
    page.convert("RGB").save(to / "small.png")


def king_pages(to: Path, big: Image.Image) -> None:
    light, dark = "#606c3c", "#30281f"
    for r, cols in enumerate(COLS):
        for s in range(0, len(cols), 3):
            flat(big.crop((s * KW, r * KH, min(len(cols), s + 3) * KW, r * KH + KH)), 4, dark if r else light).convert("RGB").save(to / f"king_{r}_{s}.png")


def gallery(to: Path, small: Image.Image, big: Image.Image, icon: Image.Image, seat: Image.Image) -> None:
    """밝은 바탕과 어두운 바탕, 1배, 검은 윤곽을 한 장에 모은다"""
    light, dark = "#606c3c", "#30281f"
    page = Image.new("RGBA", (big.width * 2 + big.width + 10, small.height * 4 + big.height * 2 + 10), rgba(dark))
    page.paste(flat(small, 4, light), (0, 0))
    x = small.width * 4 + 10
    page.paste(flat(small, 3, dark), (x, 0))
    y = small.height * 3 + 10
    page.paste(flat(small, 1, light), (x, y))
    page.paste(flat(black(small), 1, light), (x + small.width + 10, y))
    x += small.width * 3 + 10
    for i, (im, k) in enumerate(((icon, 8), (seat, 8))):
        page.paste(flat(im, k, light), (x, i * 420))
        page.paste(flat(im, k, dark), (x, i * 420 + 202))
        page.paste(flat(im, 1, light), (x + 220, i * 420))
    y = small.height * 4 + 10
    page.paste(flat(big, 2, light), (0, y))
    page.paste(flat(big, 1, dark), (big.width * 2 + 10, y))
    page.paste(flat(black(big), 1, light), (big.width * 2 + 10, y + big.height))
    page.convert("RGB").save(to / "all.png")


def main() -> None:
    mobs = {n: [draw(f).cv for f in range(5)] for n, draw in MOBS.items()}
    kings = [[(seated(n) if r else moonhare(n)).cv for n in cols] for r, cols in enumerate(COLS)]
    small, big, icon, seat = sheet(list(mobs.values()), FW, FH), sheet(kings, KW, KH), charm().im, cushion().im
    if "--preview" in sys.argv:
        to = Path(sys.argv[sys.argv.index("--preview") + 1])
        to.mkdir(parents=True, exist_ok=True)
        mob_pages(to, small)
        king_pages(to, big)
        gallery(to, small, big, icon, seat)
        if "--only" in sys.argv:
            return
    for n, row in mobs.items():
        for f, cv in enumerate(row):
            inspect(f"{n} {f}", cv, FOOT, AIR.get(n, 6 if f in (1, 3) else 0))
    for r, cols in enumerate(COLS):
        for n, cv in zip(cols, kings[r]):
            inspect(f"moonhare {r} {n}", cv, KFOOT)
    for im in (small, big, icon, seat):
        assert not off_palette(im), f"팔레트 밖 색 {off_palette(im)}"
    top = int(np.nonzero(np.array(kings[0][0].im)[:, :, 3])[0].min())
    save(small, "mobs_moonmill.png", {"fw": FW, "fh": FH, "rows": list(mobs)})
    save(big, "boss_moonhare.png", {
        "fw": KW, "fh": KH, "ox": OX, "oy": KFOOT + 1, "tall": KFOOT + 1 - top,
        "rows": [{c: i for i, c in enumerate(cols)} for cols in COLS],
    })


if __name__ == "__main__":
    main()
