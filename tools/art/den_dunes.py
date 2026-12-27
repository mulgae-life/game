"""곁 사냥터 "모래 언덕": 사막여우, 낙타, 미어캣, 쇠똥구리와 왕 모래 고래, 마른 물통 노리개.

실행: python3 tools/art/den_dunes.py [--preview 폴더]
결과: public/assets/mobs_dunes.png/json(48x48, 다섯 칸씩 여섯 줄. 둘째 줄은 사막여우의 신기루, 여섯째 줄은 공을 크게 굴린 쇠똥구리다)
      public/assets/boss_sandwhale.png/json(176x128. 첫 줄은 모래에 잠긴 모습, 둘째 줄은 모래 위로 떠올라 지친 모습)
몹의 칸은 서기, 숨쉬기, 이동·준비, 공격, 맞음. 모두 왼쪽을 본다.
"""
from __future__ import annotations

import math
import sys
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Sequence

import numpy as np
from PIL import Image

from boss_kit import Big, finish, plug, polar
from den_crocriver import blob, drip, over, part, slab, star, streak
from den_graveyard import Quick
from mob_kit import WHITE, Pt, Ramp, check, face, paint
from pix import INK, PAL, Cv, off_palette, preview, rgba, save, sheet

P = PAL
IV, HAIR, DIRT, PAPER, ROCK, LACQ = P["ivory"], P["hair"], P["dirt"], P["paper"], P["rock"], P["lacquer"]
RED, ROSE, FOX, BRASS, SKIN, GLOW = P["red"], P["rose"], P["fox"], P["brass"], P["skin"], P["glow"]
STEEL, BLUE, NIGHT, FF, TEAL, PUR = P["steel"], P["blue"], P["night"], P["foxfire"], P["teal"], P["purple"]
FOOT = 45  # 몹의 발바닥 외곽선이 놓이는 줄

SAND = [PAPER[0], PAPER[1], PAPER[2], PAPER[3], GLOW[0]]
WATER = [BLUE[2], BLUE[3], BLUE[4], WHITE]

LG = {
    "k": INK, "w": WHITE, "i": IV[2], "y": BRASS[3], "b": BLUE[4], "p": ROSE[2], "r": RED[2], "o": RED[3],
    "f": PAPER[3], "d": DIRT[4], "D": DIRT[5], "h": HAIR[2], "H": HAIR[1], "n": BLUE[2], "N": BLUE[1], "s": BLUE[3], "u": PUR[2],
}


# ---------------------------------------------------------------- 사막여우
FEN = [FOX[1], FOX[2], FOX[3], PAPER[3]]
FEN_FAR = [FOX[0], FOX[1], FOX[2]]
PALE = [FOX[3], PAPER[3], GLOW[0]]
VEST = [PUR[0], PUR[1], PUR[2], PUR[3]]
PANTS = [IV[1], IV[2], IV[3], WHITE]
# 희거나 옅으면 흰 수염으로 보인다
VEIL = [ROSE[0], RED[2], ROSE[1], ROSE[2]]

F_EYE = [
    "kkkkk.kkkkkk",
    ".ukww..ukwwk",
    ".ukww..ukww.",
    "..kk....kk..",
]
F_SHUT = [
    "............",
    "k...k.k....k",
    ".kkk...kkkk.",
    "............",
]
F_KEEN = [
    "kk....k...kk",
    ".kkkk.kkkkk.",
    ".ukww..ukww.",
    "..kk....kk..",
]
F_OUCH = [
    "kk..k..k..kk",
    "..kk....kk..",
    "..kk....kk..",
    "kk..k..k..kk",
]


def fen_ear(a: Big, base: Pt, deg: float, ln: float, w: float, far: bool = False, bend: float = 0) -> None:
    """몸보다 큰 귀. bend는 끝이 꺾이는 각도"""
    mid = polar(base, deg, ln * 0.5)
    tip = polar(mid, deg + bend, ln * 0.52)
    part(a, [base, mid, tip], [w * 0.62, w, 0.7], FEN_FAR if far else FEN, 0.05)
    a.limb([polar(base, deg, 1.5), polar(mid, deg, 0.6), polar(mid, deg + bend, ln * 0.36)], [w * 0.3, w * 0.58, 0.6], ROSE if far else [ROSE[1], ROSE[2], SKIN[3]], bias=-0.05)


def fen_head(a: Big, x: float, y: float, eyes: Sequence[str], rot: float = 0, veil: bool = True, gasp: bool = False) -> None:
    keep = a.ang, a.piv, a.off
    a.pose(rot, (x, y))
    m = blob(a, x, y, 7.6, 6, FEN, bias=0.1)
    # 볼은 희고 콧등은 털빛이다
    a.ell(x + 0.4, y + 3.4, 7, 5, PALE, clip=m, bias=0.3)
    if gasp:
        blob(a, x - 4, y + 5.4, 3, 2.4, [RED[0], RED[1]], bias=0)
        a.stamp(x - 5, y + 6, [(0, 0), (1, 0), (2, 0)], ROSE[2])
    sn = a.limb([(x - 3, y + 1.6), (x - 10, y + 2.6)], [3.4, 1.5], PALE, sep=INK, full=True, bias=0.2)
    a.limb([(x - 1, y + 0.4), (x - 5, y + 1)], [3, 2], FEN[1:], clip=m | sn, bias=0.2)
    if veil:
        # 코끝만 남기고 콧등부터 턱까지 덮은 얇은 천. 턱 밑에만 두르거나 세로 주름을 넣으면 수염으로 보인다
        v = a.shape([(x - 8, y + 2), (x - 4, y + 2.4), (x + 2, y + 2.6), (x + 8, y + 0.6), (x + 6, y + 6.6), (x - 2, y + 10.4), (x - 9, y + 6)], False)
        a.puff(v, VEIL, 4, sep=INK, full=True, bias=0.05)
        a.line([(x - 8, y + 2), (x - 4, y + 2.4), (x + 2, y + 2.6), (x + 8, y + 0.6)], BRASS[3], v)
        # 금실로 점점이 놓은 수
        a.px([(x - 6, y + 5), (x - 2, y + 6), (x + 2, y + 5), (x - 2, y + 9)], BRASS[3])
    a.stamp(x - 12, y + 0.6, [(0, 0), (1, 0), (0, 1), (1, 1)], INK)
    face(a, x - 0.6, y - 1.2, eyes, LG)
    a.ang, a.piv, a.off = keep


def mirror(a: Big, x: float, y: float, r: float = 5, deg: float = 270, ln: float = 5, crack: bool = False, shine: int = 0) -> None:
    """놋쇠 테 손거울. deg는 손잡이가 뻗은 쪽"""
    part(a, [polar((x, y), deg, r), polar((x, y), deg, r + ln)], [0.9, 1.2], BRASS[1:], 0.15)
    blob(a, x, y, r * 0.88, r, BRASS[1:], bias=0.15)
    # 유리는 둥글게 부풀리면 방울로 보인다. 납작하게 칠하고 빛줄기만 비껴 긋는다
    g = a.ell(x, y, r * 0.88 - 1.2, r - 1.2, [FF[2]])
    d = a.xx - a.at(x, y)[0] + a.yy - a.at(x, y)[1]
    paint(a, g & (d > r * 0.45), FF[1])
    if crack:
        a.line([(x - 2, y - 4), (x, y - 1), (x - 1, y + 1), (x + 1, y + 4)], INK, g)
        a.line([(x, y - 1), (x + 4, y - 2)], INK, g)
    else:
        paint(a, g & (np.abs(d + 1.4 - shine * 2) < max(1, r * 0.2)), WHITE)


def fen_leg(a: Big, hip: Pt, foot: Pt, lift: float = 0) -> None:
    x, y = foot
    part(a, [hip, (x + 0.6, y - 1.6)], [2.9, 2.5], PANTS, 0.1)
    part(a, [(x + 1, y), (x - 2, y - lift)], [1.4, 1.3], FEN, 0.1)


def fen_body(a: Big, x: float, y: float, rot: float = 0) -> None:
    a.pose(rot, (x, y))
    m = blob(a, x, y, 5.8, 6, PALE, bias=0.1)
    v = a.shape([(x - 1, y - 7), (x - 2, y + 3.6), (x + 8, y + 3.6), (x + 8, y - 7)], False) & m
    a.puff(v, VEST, 4, bias=0.15)
    a.line([(x - 1, y - 6), (x - 2, y + 3), (x + 7, y + 3)], BRASS[3], m)
    a.pose()


def fen_arm(a: Big, pts: Sequence[Pt], far: bool = False) -> None:
    part(a, pts, [1.7, 1.5, 1.4][: len(pts)], FEN_FAR if far else FEN, 0.1)
    blob(a, *pts[-1], 1.9, 1.8, FEN if far else PALE, bias=0.2)


def fen_tail(a: Big, pts: Sequence[Pt]) -> None:
    part(a, pts, np.interp(np.linspace(0, 1, len(pts)), [0, 0.6, 1], [1.8, 3.4, 1]).tolist(), FEN, 0, tip=([DIRT[0], DIRT[1], DIRT[2]], 0.74))


def fennec(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        # 팔을 허리 위로 들어야 조끼와 바지가 보인다. 내리면 앉은뱅이로 뭉친다
        fen_tail(a, [(27, 40), (34, 43), (41, 42 - b), (43 - b, 36 - b * 2)])
        fen_ear(a, (19, 23 + b), 114 + b * 18, 14.4 - b, 5.2, True)
        fen_ear(a, (27, 23 + b), 62 - b * 18, 15.4 - b, 5.8)
        mirror(a, 7 + b, 27 - b * 4, 5.2, shine=b)
        fen_arm(a, [(20, 34 + b), (13, 37), (7 + b, 34.6 - b * 4)], True)
        fen_leg(a, (21, 39), (19, 44))
        fen_leg(a, (27, 39), (28, 44))
        fen_body(a, 24, 35 + b * 0.6)
        fen_head(a, 23, 25 + b, F_SHUT if b else F_EYE)
        mirror(a, 41 - b, 24 + b * 3, 5.2, shine=1 - b)
        fen_arm(a, [(28, 34 + b), (35, 36), (41 - b, 32 + b * 3)])
    elif f == 2:
        # 거울 둘을 맞대어 번쩍인다. 귀는 쫑긋 모은다
        fen_tail(a, [(35, 41), (40, 43), (45, 40), (45, 33)])
        fen_ear(a, (28, 26), 102, 16, 4.8, True)
        fen_ear(a, (36, 26), 72, 17, 5.4)
        fen_leg(a, (29, 40), (26, 44))
        fen_leg(a, (35, 40), (37, 44))
        fen_body(a, 32, 37)
        mirror(a, 16.4, 28, 5.2, 262, 4)
        mirror(a, 6.6, 28, 5.2, 278, 4)
        fen_arm(a, [(29, 36), (23, 40), (16, 36)], True)
        fen_head(a, 32.6, 28.4, F_KEEN)
        fen_arm(a, [(34, 37), (22, 41.6), (8, 37)])
    elif f == 3:
        # 거울에서 튀어나와 할퀸다. 엉덩이는 아직 거울 속이다
        mirror(a, 36, 26, 12, 270, 6.4)
        part(a, [(36, 30), (30, 31), (24, 30)], [5, 5, 4.6], VEST, 0.1)
        for x in (26, 31):
            a.line([(x, 24), (x - 1, 30), (x, 37)], BRASS[3], a._alpha() & (a.yy > 25))
        # 거울 면에 이는 물결
        a.limb([polar((37, 30), t, 6.4) for t in (250, 290, 340, 20, 60, 100)], [0.6] * 6, [WHITE], clip=((a.xx - 36) / 9.4) ** 2 + ((a.yy - 26) / 10.8) ** 2 < 1)
        fen_arm(a, [(25, 32), (19, 38), (11, 40)], True)
        fen_ear(a, (19, 17), 92, 14, 4.8, True, -26)
        fen_ear(a, (26, 18), 58, 16, 5.4, False, -24)
        fen_head(a, 21, 21.4, F_KEEN)
        fen_arm(a, [(27, 31), (18, 34), (8, 30)])
        for d in (135, 170, 205):
            part(a, [polar((8, 30), d, 1.8), polar((8, 30), d, 4.6)], [0.9, 0.6], [WHITE], 0)
    else:
        # 엉덩방아를 찧고 귀가 접혔다
        fen_tail(a, [(30, 43), (36, 43), (41, 41), (43, 36)])
        fen_ear(a, (21, 23), 116, 14, 4.8, True, 84)
        fen_ear(a, (30, 23), 52, 15, 5.4, False, -96)
        fen_body(a, 27, 38)
        fen_leg(a, (25, 42), (16, 42), 3)
        fen_leg(a, (30, 42), (21, 44), 3)
        fen_head(a, 25, 27, F_OUCH, 6, False, True)
        fen_arm(a, [(23, 37), (15, 37), (10, 31)], True)
        fen_arm(a, [(32, 37), (38, 36), (41, 30)])
        # 벗겨진 천이 귀에 걸려 나부낀다
        v = slab(a, [(33, 21), (38, 19), (43, 21), (46, 18), (45, 24), (40, 26), (35, 25)], VEIL, 3, bias=0.05)
        a.line([(33, 21), (38, 20), (43, 22), (46, 19)], BRASS[3], v)
    plug(a, 2)
    a = finish(a, FOOT)
    if f == 2:
        # 맞닿은 자리에서만 번쩍인다. 별이 크면 거울을 다 가린다
        flash = [polar((11.6, 24), t * 45, 8.6 if t % 2 == 0 else 2.4) for t in range(8)]
        over(a, lambda c: (c.poly(flash, BRASS[3]), c.poly([polar((11.6, 24), t * 45, 5 if t % 2 == 0 else 1.6) for t in range(8)], WHITE)))
        streak(a, [[(5, 16), (3, 13)], [(18, 16), (20, 13)]], BRASS[3])
    elif f == 3:
        streak(a, [[(4, 15), (2, 21), (2, 25)], [(8, 13), (6, 18), (6, 22)]])
    elif f == 4:
        over(a, lambda c: mirror(c, 7, 13, 5, 230, 4, True))
        over(a, lambda c: mirror(c, 38, 9, 5, 310, 4, True))
        star(a, (21, 5))
    return a


def mirage(f: int) -> Big:
    """신기루. 한 줄 걸러 비우고, 남은 줄을 물결처럼 민다"""
    src = np.array(fennec(f).cv.im)
    # 가로로 누운 먹선은 줄무늬로 남아 속을 어지럽힌다. 갈색으로 눅이고, 줄의 양 끝에 선 먹선만 남겨 윤곽을 잡는다
    ink = (src == rgba(INK)).all(-1)
    flat = ink & np.roll(ink, 1, 1) & np.roll(ink, -1, 1)
    flat |= ink & (np.roll(flat, 1, 1) | np.roll(flat, -1, 1))
    gone = np.pad(src[:, :, 3] == 0, 1, constant_values=True)
    side = gone[1:-1, :-2] | gone[1:-1, 2:]
    src[flat & ~side] = rgba(FOX[0])
    out = np.zeros_like(src)
    for y in range(1, 48, 2):
        out[y] = np.roll(src[y], round(1.7 * math.sin(y * 0.36 + f * 1.3)), axis=0)
    out[:, [0, 1, -2, -1]] = 0
    a = Big(48, 48)
    a.cv.paste(Image.fromarray(out, "RGBA"), 0, 0)
    return a


# ---------------------------------------------------------------- 낙타
CAM = [DIRT[2], DIRT[3], DIRT[4], DIRT[5]]
CAM_FAR = [DIRT[1], DIRT[2], DIRT[3]]
MUZ = [DIRT[4], DIRT[5], PAPER[3], GLOW[0]]
CASK = [LACQ[0], LACQ[2], LACQ[3], LACQ[4]]
HOOP = [STEEL[1], STEEL[2], STEEL[3], STEEL[4]]
WET = [BLUE[3], BLUE[4], STEEL[4], WHITE]

# 두꺼운 속눈썹이 눈꼬리에서 위로 말린다
M_EYE = [
    ".DDD..DDDD..",
    "kkkkk.kkkkkk",
    ".kkw..kkwwk.",
    ".kkw..kkww..",
    "............",
]
# 눈꺼풀에 테를 두르면 안경으로 보인다. 아래 속눈썹만 긋는다
M_SHUT = [
    ".DDD..DDDD..",
    ".DDD..DDDD..",
    "kDDDk.DDDDkk",
    ".kkk..kkkkk.",
    "k.k..k..k.k.",
]
M_SQUINT = [
    "kk........k.",
    ".kkk..kkkkkk",
    ".kkw..kkww..",
    "..k....kk...",
    "............",
]
M_SHOCK = [
    "kkDD..DDDkk.",
    "Dkkk..Dkkk..",
    "DDkkD.kkDDD.",
    "Dkkk..Dkkk..",
    "kkDD..DDDkk.",
]


def cask(a: Big, x: float, y: float, rot: float = 0, cork: bool = True) -> None:
    """혹 자리에 얹은 물통. (x, y)는 가운데"""
    keep = a.ang, a.piv, a.off
    a.pose(rot, (x, y))
    if cork:
        part(a, [(x, y - 8.4), (x, y - 6)], [1.6, 1.8], [DIRT[3], DIRT[4], PAPER[3]], 0.2)
    m = slab(a, [(x - 4.4, y - 6.6), (x + 4.4, y - 6.6), (x + 6, y), (x + 4.8, y + 7), (x - 4.8, y + 7), (x - 6, y)], CASK, 5, bias=0.12)
    for i in (-2, 2):
        a.line([(x + i, y - 6), (x + i * 1.4, y), (x + i, y + 7)], LACQ[1], m)
    for j in (-3.6, 3.6):
        a.limb([(x - 7, y + j), (x, y + j + 0.8), (x + 7, y + j)], [1] * 3, HOOP, clip=m, bias=0.1)
    a.ang, a.piv, a.off = keep


def cam_leg(a: Big, hip: Pt, foot: Pt, far: bool = False, knee: float = 0, lift: float = 0) -> None:
    c = CAM_FAR if far else CAM
    x, y = foot
    k = ((hip[0] + x) / 2 + knee, (hip[1] + y) / 2 + 0.6)
    part(a, [hip, k, (x, y - 1.6)], [3, 1.7, 1.5], c, 0.05)
    a.limb([(k[0] - 0.4, k[1]), (k[0] + 0.4, k[1])], [2, 2], c, bias=0.1)
    part(a, [(x + 1.2, y), (x - 1.8, y - lift)], [1.7, 1.7], c, 0.15)


def rug(a: Big, m: np.ndarray, x: float, y: float, w: float) -> None:
    """물통 밑에 깐 안장 천"""
    r = a.shape([(x - w, y - 9), (x + w, y - 9), (x + w + 1, y + 2), (x - w - 1, y + 2)], False) & m
    a.puff(r, [TEAL[0], TEAL[1], TEAL[2], TEAL[3]], 6, sep=INK, full=True, bias=0.1)
    low = r & ~np.roll(r, -2, 0)
    paint(a, low, BRASS[3])
    paint(a, low & (a.xx.astype(int) % 3 == 0), BRASS[1])


def cam_head(a: Big, x: float, y: float, eyes: Sequence[str], rot: float = 0, chew: float = 0, puffed: float = 0, open_: float = 0, purse: bool = False) -> None:
    """(x, y)는 두개골 가운데. chew는 아래턱이 옆으로 밀린 만큼"""
    keep = a.ang, a.piv, a.off
    a.pose(rot, (x, y))
    part(a, [(x + 4, y - 1), (x + 9, y - 3)], [2, 0.9], CAM_FAR, 0.1)
    if purse:
        part(a, [(x - 3, y + 3), (x - 9.6, y + 2.6)], [4.4, 1.8], MUZ, 0.15)
        blob(a, x - 10, y + 2.6, 1.6, 2, [SKIN[0], SKIN[1]], bias=0.1)
        s = blob(a, x, y, 6, 5.4, CAM, bias=0.1)
        a.limb([(x - 1, y + 2), (x - 5, y + 2.8)], [3.6, 2.6], [DIRT[4], DIRT[5]], clip=s, bias=0.3)
    else:
        part(a, [(x - 1, y + 5 + open_), (x - 6 + chew, y + 7 + open_)], [2.6, 2.4], CAM[1:], 0)
        if open_:
            a.ell(x - 5, y + 5 + open_ * 0.4, 3.4, 1.6 + open_ * 0.4, [RED[0]])
            part(a, [(x - 5, y + 6 + open_), (x - 7, y + 9 + open_)], [1.5, 1.7], [ROSE[1], ROSE[2]], 0.2)
        s = blob(a, x, y, 6, 5.4, CAM, bias=0.1)
        z = part(a, [(x - 3, y + 2.4), (x - 8, y + 3.6)], [4.2, 3.8], MUZ, 0.12)
        a.limb([(x - 1, y + 1.6), (x - 4, y + 1.6)], [3.6, 2.6], CAM, clip=s | z, bias=0.25)
        a.stamp(x - 10.4, y + 2, [(0, 0), (2, 0)], INK)
        a.line([(x - 9, y + 5), (x - 9, y + 7)], DIRT[3], z)
    if puffed:
        blob(a, x - 2.6, y + 6.4, 5 * puffed, 4 * puffed, MUZ, bias=0.02)
        a.stamp(x - 2, y + 7, [(0, 0), (1, 0), (2, 0), (0, 1), (1, 1)], ROSE[2])
    # 이마에 얹은 젖은 수건
    t = slab(a, [(x - 5.6, y - 5.6), (x + 1, y - 7.4), (x + 6, y - 5.4), (x + 7, y - 0.6), (x + 4, y - 0.4), (x + 2.6, y - 3), (x - 5.4, y - 2.8)], WET, 3, bias=0.2)
    a.line([(x - 3, y - 7), (x - 2, y - 2)], BLUE[3], t)
    a.line([(x + 3, y - 1.8), (x + 7, y - 2)], BLUE[3], t)
    face(a, x - 1.6, y + 0.4, eyes, LG)
    a.ang, a.piv, a.off = keep


def cam_body(a: Big, x: float, y: float, rot: float = 0) -> None:
    a.pose(rot, (x, y))
    m = blob(a, x, y, 13.4, 6.8, CAM, bias=0.02)
    rug(a, m, x + 1.4, y + 1, 10)
    a.pose()


def cam_neck(a: Big, pts: Sequence[Pt]) -> None:
    part(a, pts, np.linspace(5, 3.3, len(pts)).tolist(), CAM, 0.04)
    # 목 밑의 덥수룩한 털
    for x, y in pts[1:-1]:
        a.stamp(x - 1, y + 2, [(0, 0), (1, 1), (3, 0)], DIRT[2])


def cam_tail(a: Big, pts: Sequence[Pt]) -> None:
    part(a, pts, [1.4, 1.1, 1.1], CAM, 0.1)
    part(a, [pts[-1], (pts[-1][0] + 0.4, pts[-1][1] + 3)], [1.7, 0.8], [DIRT[0], DIRT[1], DIRT[2]], 0.1)


def camel(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        cam_tail(a, [(42, 27 + b), (45 + b * 0.6, 29), (45 - b * 2, 35 - b * 2)])
        cam_leg(a, (23, 33), (21, 44), True)
        cam_leg(a, (37, 33), (36, 44), True)
        cask(a, 25, 16.4 + b, -2)
        cask(a, 37.4, 16.8 + b, 3)
        cam_body(a, 30, 29 + b)
        cam_leg(a, (25, 34 + b), (26, 44))
        cam_leg(a, (40, 33 + b), (41, 44), knee=1)
        cam_neck(a, [(20, 30 + b), (14, 30 + b), (12, 23 + b), (13, 14 + b * 2)])
        cam_head(a, 13, 9.4 + b * 2, M_SHUT if b else M_EYE, chew=-1.4 if b else 1.6)
    elif f == 2:
        # 뒤로 물러나 볼 가득 우물거린다
        cam_tail(a, [(42, 28), (45, 26), (45, 20)])
        cam_leg(a, (25, 34), (20, 42), True, -2, 1)
        cam_leg(a, (39, 34), (38, 44), True)
        cask(a, 27.4, 17.4, 3)
        cask(a, 39, 19, 6)
        cam_body(a, 31.6, 30.6, 4)
        cam_leg(a, (26, 35), (27, 44))
        cam_leg(a, (40, 35), (42, 44), knee=1)
        cam_neck(a, [(22, 31), (16, 32), (14.6, 26), (17, 17)])
        cam_head(a, 16, 12, M_SQUINT, 6, puffed=1)
    elif f == 3:
        # 목을 쑥 빼고 물을 뱉는다
        cam_tail(a, [(42, 25), (45, 21), (44, 15)])
        cam_leg(a, (26, 33), (17, 44), True, -1)
        cam_leg(a, (40, 32), (43, 44), True)
        cask(a, 30, 15, -9)
        cask(a, 41, 15, 0)
        cam_body(a, 33, 28, -4)
        cam_leg(a, (28, 34), (23, 44), knee=-1)
        cam_leg(a, (41, 32), (38, 44), knee=2)
        # 한 줄기로 늘어뜨리면 코끼리 코로, 덩이마다 테를 두르면 꽃으로 보인다. 입에서 벌어지는 물보라 한 덩이로 합친다
        m = np.zeros((48, 48), bool)
        for x, y, r in ((9.6, 24, 1.5), (7.4, 24, 2.5), (4.8, 20.6, 2.4), (4.2, 25.4, 2.8), (6, 28.6, 2.2), (3, 16.8, 1.5), (3.4, 31.6, 1.5)):
            m |= np.hypot(a.xx - x, a.yy - y) <= r
        a.puff(m & (a.xx > 1), WATER, 3, sep=INK, full=True, bias=0.12)
        cam_neck(a, [(25, 30), (22, 31), (20, 27)])
        cam_head(a, 20.6, 21, M_SQUINT, -4, purse=True)
    else:
        # 마개가 빠져 물이 솟는다. 네 다리가 벌어져 배를 깔았다
        cam_tail(a, [(42, 36), (45, 33), (45, 27)])
        cam_leg(a, (23, 38), (13, 44), True, 0, 2)
        cam_leg(a, (40, 39), (45, 44), True)
        # 굵은 물기둥. 꼭대기를 가지로 가르면 야자나무나 수도꼭지로 보여 물거품으로 뭉친다
        m = part(a, [(26, 22), (26, 12), (26, 7)], [1.8, 2.4, 3], WATER, 0.05)
        for x, y, r in ((21, 9.6, 2.4), (31.4, 9.4, 2.4), (22.6, 6, 2.8), (30, 5.6, 2.8), (26.4, 5, 3.4)):
            m |= blob(a, x, y, r, r, WATER, bias=0.12)
        a.line([(25, 9), (25, 20)], WHITE, m)
        part(a, [(39, 24), (39.4, 17)], [1.2, 1.4], WATER, 0.1)
        for x, y in ((37.6, 15.6), (41.4, 15.4)):
            blob(a, x, y, 2, 1.8, WATER, bias=0.12)
        cask(a, 27, 26, -8, False)
        cask(a, 39, 27, 9, False)
        cam_body(a, 31, 37)
        cam_leg(a, (26, 40), (21, 44), knee=-2, lift=2)
        cam_leg(a, (40, 40), (39, 44), knee=2)
        cam_neck(a, [(20, 38), (15, 38), (13, 31)])
        cam_head(a, 13, 24, M_SHOCK, 8, open_=2)
    plug(a, 2)
    a = finish(a, FOOT)
    if f == 0:
        drip(a, (17, 14))
    elif f == 1:
        drip(a, (17, 21))
    elif f == 2:
        streak(a, [[(3, 13), (1, 11)], [(3, 18), (1, 18)], [(4, 23), (2, 25)]])
    elif f == 3:
        drip(a, (7, 13), (10, 31), (2, 36))
    elif f == 4:
        over(a, lambda c: part(c, [(9, 4), (11, 6)], [2, 1.8], [DIRT[3], DIRT[4], PAPER[3]], 0.2))
        drip(a, (4, 10), (1, 17), (14, 9), (37, 5), (42, 7))
    return a


# ---------------------------------------------------------------- 미어캣
MEER = [ROCK[3], ROCK[4], ROCK[5], PAPER[2]]
MEER_FAR = [ROCK[2], ROCK[3], ROCK[4]]
CHIN = [PAPER[1], PAPER[2], PAPER[3], GLOW[0]]
SUIT = [IV[1], IV[2], IV[3], WHITE]
SHEET = [IV[1], IV[2], IV[3], WHITE]

# 검은 무늬 속의 흰자는 밝게 갈라 놓아야 색안경으로 보이지 않는다
R_EYE = [
    "...HHHHH",
    "..HHwwHH",
    "..HwwwwH",
    "..HkkwwH",
    "..HkkwwH",
    "...HwwHH",
]
R_SHUT = [
    "...HHHHH",
    "..HHHHHH",
    "..HffffH",
    "..HffffH",
    "..HkkkkH",
    "...HHHHH",
]
R_WIDE = [
    ".HHH.HHHHH",
    "HwwwHHwwwH",
    "HwwwHwwwww",
    "HkwwHkkwww",
    "HwwwHkkwww",
    ".HHHHHwwwH",
]
R_MEAN = [
    "kkk..kk...",
    "HHkkHHkkkH",
    "HkwwHkkkkk",
    "HkwwHkkwwH",
    ".HHH.HHHH.",
]
R_OUCH = [
    # 검은 무늬 안에 밝은 칸을 두면 안경으로 보인다. 무늬 위에 밝은 선으로 질끈 감는다
    ".HHHHHHHHH.",
    "HwHHHHHHHwH",
    "HHwwHHHwwHH",
    "HwHHHHHHHwH",
    ".HHHHHHHHH.",
]


def scope(a: Big, p: Pt, deg: float, ln: float = 15, bent: float = 0) -> None:
    """종이를 말아 만든 망원경. p는 눈에 대는 쪽, deg 쪽으로 넓어진다"""
    m, q = polar(p, deg, ln * 0.5), polar(polar(p, deg, ln * 0.5), deg + bent, ln * 0.5)
    c = part(a, [p, m, q], [1.7, 2.3, 3.1], SHEET, 0.1)
    # 말린 종이의 이음선과, 비쳐 보이는 푸른 밑그림
    ux, uy = math.cos(math.radians(deg)), -math.sin(math.radians(deg))
    t = (a.xx - a.at(*p)[0]) * ux + (a.yy - a.at(*p)[1]) * uy
    v = -(a.xx - a.at(*p)[0]) * uy + (a.yy - a.at(*p)[1]) * ux
    paint(a, c & (np.abs((t - v * 1.4) % 6) < 0.9), BLUE[4])
    blob(a, *q, 1.7, 3.2, [FF[0], FF[1], FF[2]], -deg, 0.1)


def meer_head(a: Big, x: float, y: float, eyes: Sequence[str], rot: float = 0, mouth: str = "") -> None:
    keep = a.ang, a.piv, a.off
    a.pose(rot, (x, y))
    m = blob(a, x, y, 6.4, 5.8, MEER, bias=0.18)
    sn = part(a, [(x - 3, y + 2), (x - 8, y + 3)], [3.4, 1.9], CHIN, 0.12)
    a.limb([(x, y), (x - 4, y + 0.6)], [4, 2.4], MEER, clip=m | sn, bias=0.35)
    blob(a, x + 5.6, y + 1, 1.8, 2.2, [HAIR[0], HAIR[1], HAIR[2]], bias=0.1)
    a.stamp(x - 10, y + 1.6, [(0, 0), (1, 0), (0, 1), (1, 1)], INK)
    if mouth == "grin":
        a.line([(x - 8, y + 5), (x - 4, y + 6), (x - 1, y + 4)], INK)
        a.stamp(x - 6, y + 5, [(0, 0), (2, 0)], WHITE)
    elif mouth == "gasp":
        blob(a, x - 4, y + 5.4, 2, 2.2, [RED[0], ROSE[1]], bias=0)
    else:
        a.line([(x - 8, y + 5), (x - 5, y + 5), (x - 4, y + 4)], INK)
    face(a, x - 1.6, y - 1, eyes, LG)
    a.ang, a.piv, a.off = keep


def meer_body(a: Big, pts: Sequence[Pt], rr: Sequence[float]) -> None:
    """바다가 오면 바로 뛰어들려고 줄무늬 헤엄옷을 입었다"""
    m = part(a, pts, rr, SUIT, 0.05)
    y0 = pts[0][1]
    paint(a, m & (((a.yy + (a.xx - pts[1][0]) * 0.12 - y0) % 4) < 1.7), BLUE[2])
    d = a.xx > np.interp(a.yy, [p[1] for p in pts], [p[0] for p in pts]) + rr[1] * 0.45
    paint(a, m & d & (((a.yy + (a.xx - pts[1][0]) * 0.12 - y0) % 4) < 1.7), BLUE[1])


def meer_arm(a: Big, pts: Sequence[Pt], far: bool = False, badge: bool = False) -> None:
    c = MEER_FAR if far else MEER
    part(a, pts, [2, 1.8, 1.6][: len(pts)], c, 0.12)
    if badge:
        (x0, y0), (x1, y1) = pts[0], pts[1]
        n = math.hypot(x1 - x0, y1 - y0)
        ux, uy = (x1 - x0) / n, (y1 - y0) / n
        mx, my = x0 + (x1 - x0) * 0.56, y0 + (y1 - y0) * 0.56
        t = (a.xx - a.at(mx, my)[0]) * ux + (a.yy - a.at(mx, my)[1]) * uy
        b = part(a, [(mx - ux * 2, my - uy * 2), (mx + ux * 2, my + uy * 2)], [2.8, 2.8], [RED[1], RED[2], RED[3]], 0.1, clip=np.abs(t) < 2.2)
        paint(a, b & (np.abs(t) < 0.6), WHITE)
    blob(a, *pts[-1], 1.9, 1.8, c, bias=0.2)


def meer_leg(a: Big, hip: Pt, foot: Pt, far: bool = False, toe: float = 0) -> None:
    c = MEER_FAR if far else MEER
    x, y = foot
    part(a, [hip, (x + 0.6, y - 1)], [3, 1.8], c, 0.1)
    part(a, [(x + 1.4, y - toe), (x - 3, y)], [1.4, 1.3], c, 0.15)


def meer_tail(a: Big, pts: Sequence[Pt]) -> None:
    part(a, pts, np.linspace(2.2, 1.1, len(pts)).tolist(), MEER, 0.1, tip=([HAIR[0], HAIR[1]], 0.72))


def grains(a: Big, spots: Sequence[tuple[float, float, float]]) -> None:
    for x, y, r in spots:
        blob(a, x, y, r, r * 0.86, SAND[1:], bias=0.1)


def meerkat(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        meer_tail(a, [(31, 40), (37, 44), (43, 43 - b * 3)])
        meer_leg(a, (26, 40), (25, 44), True)
        meer_body(a, [(28, 23 + b), (29, 31), (29, 38)], [4.8, 5.4, 6])
        meer_leg(a, (31, 40), (32, 44))
        meer_head(a, 26, 16 + b, R_SHUT if b else R_EYE)
        scope(a, (20.6, 13.6 + b), 176 - b * 14, 14.6)
        meer_arm(a, [(25, 25 + b), (15, 27 + b), (11, 18.4 + b * 4)], True)
        meer_arm(a, [(31, 25 + b), (38, 30), (33, 35)], badge=True)
    elif f == 2:
        # 까치발로 서서 앞발을 이마에 댄다
        meer_tail(a, [(31, 38), (37, 43), (43, 44)])
        meer_leg(a, (27, 36), (26, 44), True, 3)
        meer_body(a, [(28, 18), (29, 27), (29, 35)], [4.4, 4.8, 5.4])
        meer_leg(a, (31, 36), (32, 44), False, 3)
        meer_head(a, 29, 11.4, R_WIDE)
        # 이마에 붙인 앞발. 가까운 팔을 머리 위로 돌리면 납작모자로 보인다
        meer_arm(a, [(26, 21), (14, 19.6), (17, 9)], True)
        part(a, [(16.6, 8), (24.6, 6.4)], [1.7, 1.4], MEER[1:], 0.2)
        scope(a, (38, 33), 188, 20)
        meer_arm(a, [(32, 21), (38, 27), (31, 33)], badge=True)
    elif f == 3:
        # 돌아서서 뒷발로 모래를 끼얹는다. 얼굴은 어깨 너머로 본다
        meer_tail(a, [(31, 35), (38, 36), (43, 31)])
        scope(a, (39, 19), 70, 12)
        meer_arm(a, [(33, 25), (39, 26), (40, 19)], True)
        meer_leg(a, (30, 36), (33, 44), True)
        meer_body(a, [(34, 22), (31, 29), (28, 34)], [4.8, 5.2, 5.6])
        part(a, [(27, 35), (23, 31), (19, 33.6)], [3.6, 2.4, 1.5], MEER, 0.1)
        part(a, [(19, 36.6), (16.6, 29)], [1.9, 1.7], MEER_FAR, 0.2)
        meer_head(a, 31, 15, R_MEAN, 0, "grin")
        meer_arm(a, [(36, 24), (38, 32), (31, 34)], badge=True)
        # 낱알로 흩으면 튀밥으로, 둥근 덩이를 쌓으면 기둥으로 보인다. 발끝에서 뾰족뾰족 퍼지는 부채꼴로 묶는다
        m = a.shape([(16, 37), (11, 39), (4, 43), (6, 38), (2, 36), (6, 33), (1, 28), (7, 28.6), (4, 20), (10, 25), (12, 19), (13.4, 26), (16, 30)], False)
        a.puff(m & (a.xx > 1), SAND, 4, sep=INK, full=True, bias=0.12)
        a.px([(8, 31), (11, 28), (9, 35), (12, 33), (7, 25), (6, 40)], PAPER[0])
        grains(a, [(8, 17, 2.1), (3.6, 14.6, 1.6), (13, 13.6, 1.6)])
    else:
        # 굴에 숨다가 배가 걸렸다
        slab(a, [(4, 46), (8, 39), (16, 35), (33, 35), (41, 39), (45, 46)], SAND, 6, bias=0.05)
        blob(a, 24.6, 38, 11, 3.6, [DIRT[0], DIRT[1]], bias=-0.2)
        meer_body(a, [(25, 25), (25, 31), (25, 35)], [4.8, 7, 9.4])
        m = a.shape([(3, 46), (8, 40), (13, 39.6), (18, 42.4), (25, 43.2), (32, 42.4), (37, 39.6), (41, 40), (46, 46)])
        a.puff(m, SAND, 5, sep=INK, full=True, bias=0.12)
        meer_arm(a, [(21, 26), (13, 24), (9, 16)], True)
        meer_head(a, 24, 18.6, R_OUCH, 0, "gasp")
        meer_arm(a, [(29, 26), (37, 25), (41, 17)], badge=True)
    plug(a, 2)
    a = finish(a, FOOT)
    if f == 2:
        streak(a, [[(9, 6), (6, 4)], [(8, 11), (4, 11)], [(9, 16), (6, 18)]])
    elif f == 4:
        over(a, lambda c: scope(c, (9, 9), 20, 14, -50))
        star(a, (33, 4))
    return a


# ---------------------------------------------------------------- 쇠똥구리
# 등딱지까지 머리와 같은 파랑이면 파란 옷을 입은 곡예사로 보인다
SCAR = [PUR[0], PUR[1], PUR[2], PUR[3], PUR[4]]
VISAGE = [BLUE[1], BLUE[2], BLUE[3], BLUE[4]]
SHIN = [BLUE[0], BLUE[1], BLUE[2]]
SCAR_FAR = [BLUE[0], BLUE[0], BLUE[1]]
GUT = [FF[0], FF[1], FF[2]]
SOCK = [RED[2], RED[3], FOX[3]]

# 물구나무라 얼굴도 거꾸로다. 눈꺼풀이 아래에 있다
B_EYE = [
    ".kkk..kkkk.",
    "kwwwkkwwwwk",
    "kwwwkkwwwwk",
    "kkkwkkkwwwk",
    "kkkwkkkwwwk",
    ".kkk..kkkk.",
]
B_SHUT = [
    "...........",
    ".kkk..kkkk.",
    "kbbbkkbbbbk",
    "bbbbbbbbbbb",
    ".bbb..bbbb.",
]
B_PUSH = [
    ".kkk..kkkk.",
    "kwwwkkwwwwk",
    "kkwwkkkwwwk",
    "kkkkkkkkkkk",
    "..kk...kk..",
]
B_DIZZY = [
    ".bbb...bbb.",
    "kkbbb.bbbkk",
    "bbkkb.bkkbb",
    "kkbbb.bbbkk",
    ".bbb...bbb.",
]


def shell(a: Big, x: float, y: float, kind: int) -> None:
    rows = [
        [".kkkkk.", "kwpwpwk", "kwpwpwk", ".kwpwk.", "..kkk.."],
        ["..kk..", ".kwwk.", "kwbbwk", "kwwwbk", ".kkkk."],
        [".kkkk.", "kwowok", "kwowok", ".kwwk.", "..kk.."],
    ][kind]
    a.cv.grid(*a.ip(x - len(rows[0]) / 2 + 0.5, y - len(rows) / 2 + 0.5), rows, LG)


def starfish(a: Big, x: float, y: float, r: float, turn: float) -> None:
    for i in range(5):
        part(a, [(x, y), polar((x, y), turn + i * 72, r)], [1.4, 0.7], [RED[3]], 0)
    for i in range(5):
        a.limb([(x, y), polar((x, y), turn + i * 72, r)], [1.4, 0.7], [RED[3], FOX[3]], bias=-0.3)
    a.px([(x, y)], RED[2])


def ball(a: Big, x: float, y: float, r: float, turn: float, things: Sequence[tuple[float, float, int]], squash: float = 0) -> None:
    """모래를 뭉친 공. things는 (각도, 가운데에서의 거리 비율, 무엇). 3이 불가사리다"""
    m = blob(a, x, y, r + squash, r - squash, SAND, bias=0.0)
    # 젖은 모래의 알갱이와 뭉친 자국
    for i in range(int(r * 1.6)):
        t, d = i * 137.5 + turn, (i * 0.618) % 1
        px, py = polar((x, y), t, math.sqrt(d) * r * 0.9)
        q = a.ip(px, py)
        if m[min(47, max(0, q[1])), min(47, max(0, q[0]))]:
            a.cv.px(*q, PAPER[0] if i % 3 else DIRT[2])
    for t, d, kind in things:
        px, py = polar((x, y), t + turn, r * d)
        if kind == 3:
            starfish(a, px, py, 3.4 if r < 14 else 4.2, t + turn)
        else:
            shell(a, px, py, kind)


SMALL = ((150, 0.52, 3), (35, 0.42, 0), (262, 0.6, 1))
LARGE = ((150, 0.6, 3), (92, 0.62, 0), (215, 0.66, 1), (285, 0.6, 2), (350, 0.56, 3), (30, 0.68, 1), (180, 0.08, 0))


def sweatband(a: Big, m: np.ndarray, x: float, y: float, w: float, rot: float = 0) -> None:
    keep = a.ang, a.piv, a.off
    a.pose(rot, (x, y))
    b = a.shape([(x - w, y - 1.6), (x + w, y - 1.6), (x + w, y + 1.8), (x - w, y + 1.8)], False) & m
    a._sep(b, INK, True)
    paint(a, b, WHITE)
    s = a.shape([(x - w, y - 0.4), (x + w, y - 0.4), (x + w, y + 0.6), (x - w, y + 0.6)], False) & b
    paint(a, s, RED[2])
    a.ang, a.piv, a.off = keep


def beetle_leg(a: Big, pts: Sequence[Pt], far: bool = False, sock: bool = True) -> None:
    part(a, pts, [1.9, 1.5, 1.2][: len(pts)], SCAR_FAR if far else SHIN, 0.15)
    x, y = pts[-1]
    blob(a, x, y, 2.3, 2, SOCK if sock else (SHIN if far else VISAGE), bias=0.1)


def beetle_trunk(a: Big, tail: Pt, neck: Pt, w: float = 7) -> None:
    """등딱지와 배. 등은 오른쪽에 있다"""
    (x0, y0), (x1, y1) = tail, neck
    n = math.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / n, (y1 - y0) / n
    nx, ny = uy, -ux
    if nx < 0:
        nx, ny = -nx, -ny
    turn = math.degrees(math.atan2(uy, ux))
    # 앞가슴, 마디 진 배, 둥근 등딱지를 따로 부풀려야 벌레로 보인다
    blob(a, x1, y1, w * 0.6, w * 0.86, SHIN, turn, 0.1)
    mx, my = (x0 * 0.62 + x1 * 0.38), (y0 * 0.62 + y1 * 0.38)
    ln = n * 0.5 + w * 0.5
    g = blob(a, mx - nx * 2, my - ny * 2, ln * 0.92, w * 0.8, GUT, turn, 0.2)
    for t in (-0.55, -0.1, 0.35):
        x, y = mx + ux * ln * t, my + uy * ln * t
        a.line([(x - nx * w * 1.6, y - ny * w * 1.6), (x, y)], FF[0], g)
    s = blob(a, mx + nx * 1.8, my + ny * 1.8, ln, w * 0.92, SCAR, turn, 0.04)
    # 가운데에 금을 그으면 바지로 보인다. 등 쪽에 치우친 골 두 줄로 대신한다
    for d in (0.5, 0.95):
        q = [(mx + ux * ln * t + nx * (1.8 + w * d * math.sqrt(max(0, 1 - t * t))), my + uy * ln * t + ny * (1.8 + w * d * math.sqrt(max(0, 1 - t * t)))) for t in np.linspace(-0.86, 0.86, 9)]
        a.line(q, PUR[1], s)
    # 반질반질한 윤기
    hx, hy = mx - nx * w * 0.2 - ux * ln * 0.35, my - ny * w * 0.2 - uy * ln * 0.35
    a.line([(hx, hy), (hx + ux * 4, hy + uy * 4)], WHITE, s)


def beetle_head(a: Big, x: float, y: float, eyes: Sequence[str], down: bool = True, rot: float = 0, mouth: str = "") -> None:
    """down이면 거꾸로 매달린 얼굴. 갈퀴 같은 이마가 땅 쪽에 있다"""
    s = 1 if down else -1
    keep = a.ang, a.piv, a.off
    a.pose(rot, (x, y))
    # 끝이 부채처럼 갈라진 더듬이
    # 바로 선 머리에서는 갈퀴가 짐승의 귀로 보인다. 갈퀴를 빼고 더듬이를 위로 세운다
    for d in (-1, 1):
        if down:
            p = (x + d * 9, y + s * (1.6 if d < 0 else 3))
            part(a, [(x + d * 5, y + s * 1), p], [0.8, 0.8], SHIN, 0.2)
            for t in (-34, 0, 34):
                part(a, [p, polar(p, (180 if d < 0 else 0) + t, 2.6)], [0.9, 0.9], [FOX[2], FOX[3]], 0.1)
        else:
            p = (x + d * 6, y - 6.4)
            part(a, [(x + d * 3, y - 3), p], [0.9, 0.9], SHIN[1:], 0.2)
            face(a, p[0], p[1] - 1.4, ["f.f.f", "f.f.o", "fkfko", ".foo."], {"k": INK, "f": FOX[3], "o": FOX[2]}, rim=5)
    if down:
        for i in (-3.4, 0, 3.4):
            part(a, [(x + i * 0.8, y + s * 3), (x + i, y + s * 6)], [1.8, 1.3], SHIN, 0.1)
    m = blob(a, x, y, 7.4, 5.8, VISAGE, bias=0.2)
    sweatband(a, m, x, y + s * 3.8, 9)
    face(a, x - 0.8, y - s * 0.4, eyes, LG)
    if mouth == "grit":
        a.stamp(x - 3, y - s * 4.4, [(0, 0), (2, 0), (4, 0)], WHITE)
    elif mouth == "tongue":
        part(a, [(x - 1, y - s * 4), (x - 2, y - s * 7)], [1.6, 1.6], [ROSE[1], ROSE[2]], 0.2)
    a.ang, a.piv, a.off = keep


def pancake(a: Big, pts: Sequence[Pt]) -> None:
    """깔려서 납작해진 등딱지"""
    m = slab(a, pts, SCAR, 4, bias=0.04)
    a.line([(23, 46), (25, 40), (24, 34)], INK, m)
    for j in (40, 43):
        a.line([(27, j), (34, j - 0.4), (43, j + 1.6)], PUR[1], m)
    a.line([(35, 38), (38, 39)], WHITE, m)


def dungbeetle(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        ball(a, 14 - b, 32.6, 11.4, b * 16, SMALL)
        # 뒷다리 둘이 갈려 보이고 가운뎃다리가 있어야 벌레로 읽힌다
        beetle_leg(a, [(34, 15 + b), (23, 9 + b * 3), (15 - b * 2, 19.6)], True)
        beetle_leg(a, [(38, 32), (30, 36), (29, 43)], True, False)
        beetle_leg(a, [(33, 26 + b), (28, 25 - b * 2), (27, 29 - b * 3)], True, False)
        beetle_trunk(a, (37, 17 + b), (37, 29 + b))
        beetle_leg(a, [(36, 14 + b), (30, 13 + b * 3), (24 - b, 22 + b)])
        beetle_head(a, 36, 36 + b * 0.6, B_SHUT if b else B_EYE)
        beetle_leg(a, [(41, 30), (45, 36), (44, 43)], False, False)
    elif f == 2:
        # 공에 두 발을 얹고 팔을 굽혀 힘을 모은다
        ball(a, 14, 33, 11.6, -14, SMALL, 0.6)
        beetle_leg(a, [(34, 22), (23, 13), (15, 20)], True)
        beetle_leg(a, [(38, 34), (29, 36), (28, 43)], True, False)
        beetle_trunk(a, (37, 23), (38, 32), 7.4)
        beetle_leg(a, [(36, 20), (30, 16), (24, 23)])
        beetle_head(a, 36, 37, B_PUSH, mouth="grit")
        beetle_leg(a, [(42, 32), (46, 38), (44, 43)], False, False)
    elif f == 3:
        # 두 다리를 쭉 뻗어 공을 굴려 보낸다
        ball(a, 13, 33, 11.4, 128, SMALL)
        beetle_leg(a, [(29, 19), (22, 15), (16, 20)], True)
        beetle_leg(a, [(33, 26), (29, 30), (27, 28)], True, False)
        beetle_leg(a, [(38, 32), (32, 38), (32, 43)], True, False)
        beetle_trunk(a, (31, 19), (38, 28))
        beetle_leg(a, [(29, 18), (25, 20), (22, 26)])
        beetle_head(a, 39, 35, B_PUSH, rot=-14, mouth="grit")
        beetle_leg(a, [(43, 28), (46, 35), (45, 43)], False, False)
    else:
        # 제 공에 깔려 납작하다
        for p in ([(14, 41), (6, 43), (4, 39)], [(18, 43), (11, 44)]):
            beetle_leg(a, p, True, False)
        beetle_leg(a, [(36, 41), (43, 43), (44, 37)], False)
        beetle_leg(a, [(33, 43), (40, 44)], False)
        pancake(a, [(15, 45), (16, 37), (24, 35), (36, 36), (42, 40), (41, 45)])
        ball(a, 30, 23.6, 11.4, 60, SMALL)
        beetle_head(a, 14, 38.4, B_DIZZY, False, mouth="tongue")
    plug(a, 2)
    a = finish(a, FOOT)
    if f == 2:
        streak(a, [[(28, 8), (27, 5)], [(34, 7), (34, 3)], [(40, 9), (42, 6)]])
    elif f == 3:
        streak(a, [[(2, 16), (8, 16)], [(12, 13), (19, 13)], [(14, 17), (17, 17)]])
        over(a, lambda c: grains(c, [(27, 43, 1.8), (24, 40.4, 1.2)]))
    elif f == 4:
        star(a, (8, 22), (43, 24))
    return a


def bigball(f: int) -> Big:
    """공이 몸의 두 배로 커졌다"""
    a = Big(48, 48)
    if f in (0, 1, 2):
        up = (0, 2, 3)[f]
        beetle_leg(a, [(38, 34), (42, 39), (41, 43)], True)
        beetle_trunk(a, (40, 30 + up * 0.5), (38, 21 + up), 6.6)
        beetle_leg(a, [(42, 34), (45, 39), (44, 43)])
        ball(a, 19 + (f == 2) * 0.6, 28 + (f == 2) * 0.5, 16.4, (0, 9, -10)[f], LARGE, 0.5 if f == 2 else 0)
        beetle_head(a, 33, 11 + up, (B_EYE, B_SHUT, B_PUSH)[f][::-1], False)
        beetle_leg(a, [(40, 17 + up), (43, 22 + up), (36, 25 + up)], False, False)
        beetle_leg(a, [(27, 14 + up), (22, 14 + up)], True, False)
    elif f == 3:
        # 구르는 공에 딸려 올라가 납작 붙었다
        ball(a, 18, 28, 16.4, 150, LARGE)
        beetle_trunk(a, (31, 25), (23, 18), 6.4)
        for p in ([(30, 28), (36, 32)], [(34, 23), (41, 22)], [(26, 14), (29, 7)], [(19, 24), (17, 31)]):
            beetle_leg(a, p, False, p[0][0] > 29)
        beetle_head(a, 17, 15, B_DIZZY, False, -36, "tongue")
    else:
        beetle_leg(a, [(33, 41), (42, 44), (45, 39)], True)
        ball(a, 27, 20, 16.4, 60, LARGE)
        beetle_leg(a, [(14, 43), (6, 44), (3, 39)], False, False)
        pancake(a, [(10, 45), (12, 39), (24, 37), (38, 39), (42, 45)])
        beetle_head(a, 15, 39, B_DIZZY, False, mouth="tongue")
    plug(a, 2)
    a = finish(a, FOOT)
    if f == 0:
        drip(a, (42, 6))
    elif f == 1:
        drip(a, (42, 12))
    elif f == 2:
        streak(a, [[(20, 9), (18, 6)], [(33, 5), (33, 2)], [(45, 10), (46, 7)]])
    elif f == 3:
        streak(a, [[(38, 38), (45, 38)], [(35, 42), (45, 42)], [(41, 34), (45, 34)]])
    elif f == 4:
        star(a, (4, 24), (42, 32))
    return a


MOBS = {
    "fennec": fennec,
    "fennec+1": mirage,
    "camel": camel,
    "meerkat": meerkat,
    "dungbeetle": dungbeetle,
    "dungbeetle+1": bigball,
}


# ================================================================ 왕: 모래 고래
FW, FH, OX = 176, 128, 88
KFOOT = FH - 3  # 바닥 외곽선이 놓이는 줄
HIDE = [NIGHT[1], NIGHT[2], NIGHT[3], NIGHT[4]]
BELLY = [IV[0], IV[1], IV[2], IV[3], WHITE]
TONGUE = [ROSE[0], ROSE[1], ROSE[2], SKIN[3]]
DUNE = [DIRT[3], PAPER[1], PAPER[2], PAPER[3], GLOW[0]]
KLG = {**LG, "l": NIGHT[4], "L": NIGHT[3], "S": STEEL[3]}

W_EYE = {
    "calm": [
        "....kkkkk....",
        "..kkSSSSSkk..",
        ".kkkkkkkkkkk.",
        "kwwkkkkwwwwwk",
        "kwkkwwkkwwwwk",
        "kwkkwwkkwwwwk",
        "kwkkkkkkwwwwk",
        ".kwkkkkwwwwk.",
        "..kwwwwwwwk..",
        "...kkkkkkk...",
    ],
    # 눈꺼풀에 테를 두르면 물안경으로 보인다. 아래로 굽은 선만 굵게 긋는다
    "shut": [
        "...SSSSSSS...",
        "..SSSSSSSSS..",
        ".SSSSSSSSSSS.",
        ".SSSSSSSSSSS.",
        "kkSSSSSSSSSkk",
        ".kkkSSSSSkkk.",
        "...kkkkkkk...",
        "..k..k..k.k..",
        ".............",
    ],
    "wide": [
        "...kkkkkkk...",
        "..kwwwwwwwk..",
        ".kwwwwwwwwwk.",
        "kwwkkkwwwwwwk",
        "kwkkwkkwwwwwk",
        "kwkkkkkwwwwwk",
        ".kwkkkwwwwwk.",
        "..kwwwwwwwk..",
        "...kkkkkkk...",
    ],
    "tired": [
        "...kkkkkkk...",
        "..kSSSSSSSk..",
        ".kSSSSSSSSSk.",
        "kSSSSSSSSSSSk",
        "kkkkkkkkkkkkk",
        "kwkkkkwwwwwk.",
        ".kkwkkwwwwk..",
        "..kkkkkkkk...",
        "...LLLLLL....",
    ],
    "ouch": [
        ".kk..........",
        "kkkkk........",
        "..kkkkk......",
        ".....kkkkk...",
        "........kkkk.",
        ".....kkkkk...",
        "..kkkkk......",
        "kkkkk........",
        ".kk..........",
    ],
}


def crest_of(m: np.ndarray) -> np.ndarray:
    """가로줄마다가 아니라 세로줄마다 맨 위 자리. 빈 줄은 칸 아래 끝이다"""
    return np.where(m.any(0), m.argmax(0), m.shape[0])


def drift(a: Big, top: Sequence[Pt], curls: Sequence[tuple[float, float, float]] = (), ripples: Sequence[tuple[float, float]] = ((5, 0), (10.5, 2.4))) -> np.ndarray:
    """앞에 이는 모래 물결. 물마루는 바다처럼 왼쪽으로 말린다"""
    m = a.shape([*top, (top[-1][0], KFOOT + 6), (top[0][0], KFOOT + 6)], n=8)
    for x, y, s in curls:
        q = [(x + 17 * s, y + 11 * s), (x + 9 * s, y + 1 * s), (x, y - 5 * s), (x - 7 * s, y - 3 * s), (x - 7 * s, y + 2 * s)]
        m |= part(Quick(a.w, a.h), q, [6 * s, 5.4 * s, 3.6 * s, 2 * s, 0.9 * s], DUNE)
    a.puff(m, DUNE, 7, sep=INK, full=True, bias=0.1)
    # 바람이 지나간 결. 이어 그으면 나뭇결로 보여 토막을 낸다
    c = crest_of(m)
    for d, ph in ripples:
        for x in range(4, a.w - 4):
            y = int(c[x] + d + 1.4 * math.sin(x * 0.16 + ph))
            if y < KFOOT - 1 and (x * 0.052 + ph) % 1 < 0.66 and m[min(a.h - 1, y), x]:
                a.cv.px(x, y, DUNE[0] if d < 8 else DUNE[1])
    return m


def sandcap(a: Big, m: np.ndarray, x0: int, x1: int, thick: float, ph: float = 0) -> np.ndarray:
    """등에 얹혀 옆으로 흘러내린 모래"""
    c = crest_of(m)
    cap = np.zeros_like(m)
    for x in range(max(0, x0), min(a.w, x1)):
        e = math.sin(math.pi * (x - x0) / (x1 - x0)) ** 0.5
        t = thick + 2 * math.sin(x * 0.31 + ph) + 1.6 * math.sin(x * 0.12 + ph * 2) + 11 * max(0, math.sin(x * 0.17 + ph)) ** 7
        cap[max(0, int(c[x] - 2.6 * e)) : int(c[x] + t * e), x] = True
    a.puff(cap, DUNE, 5, sep=INK, full=True, bias=0.12)
    rng = np.random.default_rng(7)
    ys, xs = np.nonzero(cap)
    for i in rng.choice(len(ys), len(ys) // 26, replace=False):
        a.cv.px(int(xs[i]), int(ys[i]), DUNE[1])
    return cap


def heap(a: Big, x: float, y: float, w: float) -> None:
    """꽂힌 자리에 쌓인 모래"""
    m = a.ell(x, y, w, w * 0.5, DUNE, sep=None, bias=0.1, clip=a.yy < y + w * 0.34)
    a.line([(x - w + 1, y + 1), (x - 2, y + 2)], DUNE[1], m)


def parasol(a: Big, x: float, y: float, deg: float, ln: float = 44, r: float = 25, flip: bool = False) -> None:
    """잊힌 파라솔. deg는 오른쪽으로 기운 각도, flip은 바람에 뒤집힌 모습"""
    keep = a.ang, a.piv, a.off
    a.pose(deg, (x, y))
    part(a, [(x, y + 3), (x, y - ln)], [1.3, 1.3], [IV[1], IV[2], WHITE], 0.1)
    h = r * 0.66
    ca, sa = math.cos(a.ang), math.sin(a.ang)
    dx, dy = a.xx - x, a.yy - y
    u, v = ca * dx + sa * dy, -sa * dx + ca * dy + ln
    v = -v + h * 0.35 if flip else v
    t = np.clip(v / h, 0, 1)
    wide = r * np.sqrt(np.clip(1 - (1 - t) ** 2, 0, 1)) + 0.01
    s = np.arcsin(np.clip(u / wide, -1, 1)) / math.pi * 6 + 3
    k = np.clip(np.floor(s), 0, 5).astype(int)
    hem = h + 2.6 * np.sin(np.pi * np.clip(s - k, 0, 1))
    m = (v >= 0) & (np.abs(u) <= wide) & (v <= hem)
    a._sep(m, INK, True)
    ribs = m & ((s - k) * wide * 0.5 < 0.9) & (k > 0)
    lum = 0.9 - (s / 6) * 0.95 - np.clip(v / h, 0, 1) * 0.3 + 0.35 * np.sin(np.pi * (s - k))
    for i, ramp in enumerate(([RED[1], RED[2], RED[3]], [IV[1], IV[3], WHITE]) * 3):
        q = m & (k == i)
        a._put(q, np.where(lum > 0.62, 2, np.where(lum > 0.1, 1, 0)), ramp)
    paint(a, ribs, RED[0])
    low = m & (v > hem - 1.4)
    a.tone(low & (k % 2 == 0), [RED[1], RED[2], RED[3]], -1)
    # 기운 헝겊 하나
    p = m & (np.abs(u + r * 0.3) < 3.4) & (np.abs(v - h * 0.62) < 3)
    a._sep(p, INK, True)
    paint(a, p, BRASS[3])
    paint(a, p & ((a.xx + a.yy) % 3 == 0), BRASS[2])
    if flip:
        part(a, [(x, y - ln), (x, y - ln - h * 0.5)], [1, 1], [IV[1], IV[2]], 0)
    else:
        blob(a, x, y - ln - 1.6, 1.8, 2, [BRASS[1], BRASS[2], BRASS[3]], bias=0.2)
    a.ang, a.piv, a.off = keep


def flatball(a: Big, x: float, y: float, rot: float = 0) -> None:
    """바람 빠진 물놀이 공. (x, y)는 바닥 가운데"""
    keep = a.ang, a.piv, a.off
    a.pose(rot, (x, y))
    m = a.shape([(x - 13, y - 4), (x - 10, y - 11), (x - 4, y - 14), (x + 1, y - 9), (x + 7, y - 13), (x + 12, y - 9), (x + 13, y - 3), (x + 8, y + 1), (x - 8, y + 1)])
    a._sep(m, INK, True)
    px, py = a.at(x + 1, y - 7)
    t = (np.degrees(np.arctan2(a.yy - py, a.xx - px)) + 360 + 12 - rot) % 360
    k = (t // 60).astype(int)
    for i, ramp in enumerate((
        [BRASS[1], BRASS[2], BRASS[3]], [IV[1], IV[2], WHITE], [BLUE[1], BLUE[2], BLUE[3]],
        [IV[1], IV[3], WHITE], [RED[1], RED[2], RED[3]], [TEAL[1], TEAL[2], TEAL[3]],
    )):
        q = m & (k == i)
        a._put(q, np.where(a.yy < py - 1, 2, np.where(a.yy < py + 4, 1, 0)), ramp)
    # 접힌 주름과 바람 구멍 마개
    a.line([(x + 1, y - 9), (x + 1, y - 5), (x - 2, y - 3)], INK, m)
    a.line([(x + 1, y - 6), (x + 5, y - 4)], INK, m)
    blob(a, x - 5, y - 9, 1.6, 1.3, [IV[2], WHITE], bias=0.2)
    a.ang, a.piv, a.off = keep


def note(a: Big, x: float, y: float, rot: float) -> None:
    """바다를 그리기로 한 자리에 붙여 둔 쪽지. 글자 대신 물결줄이 있다"""
    keep = a.ang, a.piv, a.off
    a.pose(rot, (x, y))
    m = a.shape([(x - 6, y - 6), (x + 6, y - 6), (x + 6, y + 3), (x + 3, y + 6), (x - 6, y + 6)], False)
    a._sep(m, INK, True)
    paint(a, m, BRASS[3])
    paint(a, a.shape([(x + 6, y + 3), (x + 3, y + 3), (x + 3, y + 6)], False) & m, BRASS[2])
    for j in (-2, 1):
        a.line([(x - 4, y + j), (x - 3, y + j - 1), (x - 2, y + j - 1), (x - 1, y + j), (x, y + j), (x + 1, y + j - 1), (x + 2, y + j - 1), (x + 3, y + j)], BLUE[2], m)
    t = a.shape([(x - 3, y - 8), (x + 3, y - 8), (x + 3, y - 5), (x - 3, y - 5)], False)
    paint(a, t, IV[3])
    a.ang, a.piv, a.off = keep


def whale_eye(a: Big, x: float, y: float, kind: str, brow: float = 0) -> None:
    if kind in ("ouch", "shut"):
        a.ell(x, y, 9, 7.4, [NIGHT[4]], clip=a._alpha())
    else:
        blob(a, x, y, 9, 7.6, HIDE[1:], bias=0.1)
    face(a, x, y, W_EYE[kind], KLG)
    # 볼의 홍조와 모래 눈썹
    a.ell(x + 2, y + 9.4, 4.6, 2.2, [ROSE[1]], clip=a._alpha())
    a.limb([(x - 6, y - 8 + brow), (x + 1, y - 11), (x + 8, y - 8 - brow * 0.4)], [1.8, 2.8, 1.6], DUNE[1:], sep=INK, full=True, bias=0.1)


def blowhole(a: Big, x: float, y: float) -> None:
    for i in (4, -4):
        blob(a, x + i, y + 0.6, 5, 3.4, HIDE, bias=0.16)
    a.line([(x - 3, y - 1), (x, y), (x + 3, y - 1)], INK)


def spout(a: Big, x: float, y: float, k: float) -> None:
    """숨구멍에서 솔솔 뿜는 모래"""
    part(a, [(x, y + 2), (x, y - 9 * k)], [1.8, 2.6], DUNE[1:], 0.1)
    for i, j, r in ((-6, -9, 2.8), (6, -9.6, 2.8), (-2.6, -13, 3.4), (3, -13, 3)):
        blob(a, x + i * k, y + j * k, r, r * 0.9, DUNE[1:], bias=0.1)


def fin(a: Big, pts: Sequence[Pt], rr: Sequence[float]) -> None:
    """가슴지느러미. 앞날에 따개비 대신 작은 조개가 붙었다"""
    m = part(a, pts, rr, HIDE, 0.02)
    a.limb([(x + 1.6, y + r * 0.55) for (x, y), r in zip(pts, rr)], [r * 0.4 for r in rr], [NIGHT[1], NIGHT[2]], clip=m)


def flukes(a: Big, x: float, y: float, rot: float, k: float = 1, flop: float = 0) -> None:
    """두 갈래 꼬리. (x, y)는 자루가 붙는 가운데, 위로 벌어진다. flop은 한쪽 끝이 처진 만큼"""
    keep = a.ang, a.piv, a.off
    a.pose(rot, (x, y))
    # 두 갈래를 따로 두르고 가운데에 마디를 얹으면 바람개비로 보인다. 한 덩이로 합쳐 자루에 잇는다
    m = np.zeros((a.h, a.w), bool)
    for s in (1, -1):
        d = flop if s > 0 else 0
        m |= a.shape([(x - s * 4 * k, y + 9 * k), (x - s * 1, y - 2 * k), (x + s * 9 * k, y - 11 * k + d * 0.2), (x + s * 20 * k, y - 16 * k + d * 0.6), (x + s * 30 * k, y - 18 * k + d), (x + s * 27 * k, y - 6 * k + d * 0.8), (x + s * 17 * k, y + 3 * k + d * 0.4), (x + s * 5 * k, y + 10 * k)], n=8)
    a.puff(m, HIDE, 8, sep=INK, full=True, bias=0.02)
    for s in (1, -1):
        d = flop if s > 0 else 0
        for i in (0, 5):
            a.line([(x + s * (4 + i * 0.4) * k, y + (3 - i * 0.6) * k), (x + s * 14 * k, y - (3 + i) * k + d * 0.4), (x + s * 24 * k, y - (10 + i * 0.6) * k + d)], NIGHT[2], m)
    a.line([(x, y - 2 * k), (x, y + 5 * k)], NIGHT[1], m)
    a.ang, a.piv, a.off = keep


def speckle(a: Big, m: np.ndarray, seed: int) -> None:
    """등의 옅은 얼룩"""
    rng = np.random.default_rng(seed)
    ys, xs = np.nonzero(m)
    for i in rng.choice(len(ys), 26, replace=False):
        x, y = int(xs[i]), int(ys[i])
        q = np.zeros_like(m)
        q[y, x : x + 2 + int(rng.integers(0, 2))] = True
        a.tone(q & m, HIDE, 1)


@dataclass(frozen=True)
class Whale:
    body: tuple[Pt, ...]
    eye: Pt
    look: str
    mouth: tuple[Pt, ...]
    hole: float
    shade: tuple[float, float, float]  # 파라솔의 x, 기울기, 자루 길이
    toy: tuple[float, float]  # 공의 x와 기울기
    note: tuple[float, float, float]
    cap: tuple[int, int, float]
    puff: float = 0
    brow: float = 0
    flip: bool = False
    toss: Pt | None = None  # 튀어 오른 공의 자리


def whale_body(a: Big, d: Whale, low: bool) -> np.ndarray:
    """몸통과 등에 얹힌 것들. low면 배까지 드러났다"""
    m = a.shape(d.body, n=10) & (a.yy < KFOOT)
    a.puff(m, HIDE, 20, sep=INK, full=True, bias=0.02)
    top = crest_of(m)
    # 이마의 윤기
    a.line([(x, top[x] + 5) for x in range(int(d.hole) - 22, int(d.hole) - 10)], STEEL[3], m)
    a.line([(x, top[x] + 5) for x in range(int(d.hole) - 7, int(d.hole) - 4)], STEEL[3], m)
    # 입 아래는 흰 멱. 주름이 배로 이어진다
    s = np.array(d.mouth)
    end = d.mouth[-1]
    lip = np.interp(np.arange(a.w), s[:, 0], s[:, 1], right=end[1])
    if low:
        lip = np.where(np.arange(a.w) > end[0], np.interp(np.arange(a.w), [end[0], end[0] + 14, end[0] + 40, 160], [end[1] + 6, end[1] + 14, end[1] + 17, KFOOT - 4]), lip)
        j = m & (a.yy > lip[None, :])
    else:
        j = m & (a.yy > lip[None, :]) & (a.xx <= end[0])
    a._sep(j, INK if not low else NIGHT[1], True)
    a.puff(j, BELLY, 12, bias=-0.06)
    for i in range(1, 6):
        q = [(x, y + i * 5.4 + (x - 10) * 0.012 * i) for x, y in ((float(k), lip[k]) for k in range(8, 156, 4)) if low or x < end[0]]
        if len(q) > 1:
            a.line(q, IV[1], j & (a.xx > 12 + i * 2))
    speckle(a, m & ~j & (a.yy > top[None, :] + 8), 5)
    a.limb([(x, y) for x, y in d.mouth], [0.9] * len(d.mouth), [INK], clip=m)
    x, y = end
    a.limb([(x - 1.4, y - 3), (x + 1.6, y - 0.6), (x + 1, y + 2.4)], [0.9] * 3, [INK], clip=m)
    # 등의 모래와 그 위에 꽂힌 것
    sx, deg, ln = d.shade
    parasol(a, sx, float(top[int(sx)]), deg, ln, flip=d.flip)
    cap = sandcap(a, m, *d.cap)
    heap(a, sx, float(top[int(sx)]) - 1, 7)
    if d.toss is None:
        flatball(a, d.toy[0], float(top[int(d.toy[0])]) + 1, d.toy[1])
    blowhole(a, d.hole, float(top[int(d.hole)]))
    if d.puff:
        spout(a, d.hole, float(top[int(d.hole)]) - 2, d.puff)
    whale_eye(a, *d.eye, d.look, d.brow)
    note(a, *d.note)
    return cap


# 잠긴 모습
DEEP = Whale(
    body=((8, 118), (9, 100), (18, 86), (36, 76), (60, 70), (88, 66), (116, 67), (140, 77), (156, 93), (164, 112), (164, 130), (8, 130)),
    eye=(66, 92),
    look="calm",
    mouth=((6, 101), (22, 104), (38, 104), (50, 100)),
    hole=46,
    shade=(98, 7, 42),
    toy=(138, 14),
    note=(114, 92, -8),
    cap=(74, 160, 9),
)
FRONT = ((2, 118), (14, 112), (30, 109), (48, 112), (66, 109), (86, 112), (108, 108), (130, 111), (150, 107), (166, 111), (174, 118))


def lifted(d: Whale, dy: float, **kw) -> Whale:
    """몸 전체를 dy만큼 올리거나 내린다"""
    up = lambda p: (p[0], p[1] + dy if p[1] < 128 else p[1])  # noqa: E731
    return replace(d, body=tuple(up(p) for p in d.body), mouth=tuple(up(p) for p in d.mouth), eye=up(d.eye), note=(d.note[0], d.note[1] + dy, d.note[2]), **kw)


# 맞은 등이 움푹 꺼지고 앞뒤가 들썩 솟는다
JOLT = replace(
    DEEP,
    body=((10, 118), (8, 100), (13, 82), (28, 68), (50, 62), (72, 66), (92, 78), (112, 76), (134, 66), (152, 76), (163, 98), (166, 116), (166, 130), (10, 130)),
    eye=(64, 86), look="ouch", brow=-2,
    mouth=((6, 101), (14, 99), (24, 101), (36, 99), (51, 98)),
    hole=42, shade=(100, 22, 40), flip=True, toss=(150, 40), note=(122, 96, 12), cap=(78, 164, 8),
)


def loll(a: Big, gap: Sequence[Pt], pts: Sequence[Pt], rr: Sequence[float]) -> None:
    """벌어진 입에서 늘어진 혀. 입속을 함께 그리지 않으면 소시지를 문 것으로 보인다"""
    a.limb(gap, [2, 4, 2], [RED[0]], sep=INK, full=True)
    (x, y), r = gap[1], rr[0]
    m = part(a, pts, rr, TONGUE, 0.1, clip=a.yy > y - 2)
    a.line([(px + 0.4, py + (2 if i == 0 else 0)) for i, (px, py) in enumerate(pts)], ROSE[1], m)
    # 혀뿌리에 지는 윗입술 그늘
    a.line([(x - r - 1, y - 2), (x + r + 1, y - 2)], ROSE[0], m)


def hurl(a: Big) -> None:
    """꼬리가 끼얹은 모래. 매끈한 띠로 그리면 상아로 보여 크고 작은 덩이를 뭉친다"""
    rng = np.random.default_rng(12)
    path = [(122, 27), (100, 14), (74, 10), (48, 15), (28, 29), (16, 48)]
    m = np.zeros((a.h, a.w), bool)
    for i in range(46):
        t = i / 45
        s = t * (len(path) - 1)
        k = min(len(path) - 2, int(s))
        x = path[k][0] + (path[k + 1][0] - path[k][0]) * (s - k)
        y = path[k][1] + (path[k + 1][1] - path[k][1]) * (s - k)
        w = 3 + 8 * math.sin(math.pi * min(1, t * 1.05)) ** 0.8
        r = 2.4 + rng.random() * 3 * math.sin(math.pi * t) + 1.2
        x, y = x + (rng.random() - 0.5) * w, y + (rng.random() - 0.3) * w * 1.5
        m |= np.hypot(a.xx - x, a.yy - max(r + 2, y)) <= r
    a.puff(m, DUNE, 5, sep=INK, full=True, bias=0.05)
    ys, xs = np.nonzero(m)
    for i in rng.choice(len(ys), len(ys) // 16, replace=False):
        a.cv.px(int(xs[i]), int(ys[i]), DUNE[1])
    bits(a, [(30, 46, 3.4), (12, 60, 3.6), (40, 36, 2.6), (22, 58, 2.4), (60, 32, 2), (8, 74, 2.8), (18, 70, 2), (86, 28, 1.8), (5, 88, 2), (28, 64, 1.8), (6, 50, 2)])


def bits(a: Big, spots: Sequence[tuple[float, float, float]]) -> None:
    """튀는 모래 덩이"""
    for x, y, r in spots:
        blob(a, x, y, r, r * 0.88, DUNE[1:], bias=0.08)


def gulp(a: Big) -> None:
    """모래를 뚫고 솟구쳐 입을 벌린다"""
    piv = (112, 86)
    # 뒤로 이어지는 등
    m = a.shape([(100, 50), (122, 50), (142, 62), (156, 84), (163, 112), (163, 130), (70, 130), (84, 80)], n=10) & (a.yy < KFOOT)
    a.puff(m, HIDE, 24, sep=INK, full=True, bias=-0.06)
    top = crest_of(m)
    parasol(a, 136, float(top[136]), 24, 40, 22)
    sandcap(a, m, 118, 162, 8, 1)
    heap(a, 136, float(top[136]) - 1, 7)
    # 아래턱. 모래를 한 움큼 퍼 올린다
    a.pose(12, piv)
    jaw = slab(a, [(116, 88), (100, 90), (76, 92), (48, 92), (24, 86), (14, 88), (13, 97), (22, 108), (44, 118), (74, 124), (104, 124), (122, 112)], BELLY, 14, bias=-0.02)
    for i in range(5):
        a.line([(18 + i * 5, 95 + i * 4.8), (46, 101 + i * 4.6), (80, 104 + i * 4.4), (116, 100 + i * 4)], IV[1], jaw)
    a.pose()
    # 입속
    a.pose(47, piv)
    u0, u1 = a.at(44, 86), a.at(90, 88)
    a.pose(12, piv)
    l0, l1 = a.at(26, 90), a.at(70, 90)
    a.pose()
    # 볼은 두 턱 사이에서 안으로 휜다. 좁게 막으면 턱 사이로 바탕이 비쳐 속 빈 탈로 보인다
    mouth = a.shape([(118, 80), u1, u0, (62, 46), (53, 58), (44, 68), l0, l1, (112, 96)], False) & ~jaw
    a._sep(mouth, INK, True)
    paint(a, mouth, RED[0])
    a.ell(98, 74, 18, 11, [INK], 30, clip=mouth)
    a.pose(12, piv)
    t = a.limb([(106, 90), (84, 86), (60, 86), (40, 88)], [8, 9, 8, 4], TONGUE, sep=INK, full=True, clip=a.yy < 200, bias=0.02)
    a.line([(100, 84), (76, 81), (50, 83)], ROSE[1], t)
    # 혀 앞에 담긴 모래
    lip = part(a, [(114, 91), (76, 94), (44, 94), (18, 89)], [3, 2.6, 2.8, 3.4], BELLY[1:], 0.15)
    a._sep(lip, INK, True)
    # 위턱과 머리
    a.pose(47, piv)
    comb = a.shape([(108, 80), (90, 82), (60, 82), (34, 78), (34, 84), (60, 93), (92, 94), (108, 90)], False)
    a._sep(comb, INK, True)
    paint(a, comb, IV[2])
    for i in range(36, 108, 4):
        a.line([(i, 78), (i + 0.6, 95)], IV[0], comb)
        a.line([(i + 1, 78), (i + 1.6, 95)], WHITE, comb)
    head = slab(a, [(126, 96), (118, 84), (100, 82), (70, 84), (42, 83), (26, 78), (24, 70), (34, 61), (56, 54), (84, 49), (110, 48), (132, 58), (140, 78)], HIDE, 20, bias=-0.02)
    a.line([(30, 78), (44, 81), (70, 82), (100, 80)], NIGHT[4], head)
    speckle(a, head, 9)
    ex, ey = a.at(104, 68)
    hx, hy = a.at(74, 50)
    a.pose()
    whale_eye(a, ex, ey, "wide", 1)
    a.pose(47, (hx, hy))
    blowhole(a, hx, hy)
    a.pose()


def submerged(name: str) -> Big:
    a = Quick(FW, FH)
    curls: tuple = ((20, 108, 0.9), (150, 106, 0.7))
    front: Sequence[Pt] = FRONT
    if name == "idle":
        whale_body(a, DEEP, False)
    elif name == "breathe":
        whale_body(a, lifted(DEEP, -3, look="shut", puff=1.1, shade=(98, 3, 42), toy=(138, 20)), False)
        curls = ((17, 109, 0.9), (147, 107, 0.7))
    elif name == "ready":
        whale_body(a, replace(lifted(DEEP, 8, look="shut", brow=-1, shade=(98, 11, 42), toy=(138, 10)), note=(128, 101, -8)), False)
        # 지느러미를 귀 뒤에 대고 듣는다
        fin(a, [(106, 122), (106, 107), (97, 94), (84, 89)], [7.4, 7.4, 5.4, 3])
        curls = ((150, 107, 0.6),)
        front = ((2, 119), (14, 115), (30, 113), (48, 114), (66, 113), (86, 114), (108, 112), (130, 113), (150, 109), (166, 112), (174, 118))
    elif name == "strike":
        gulp(a)
        curls = ((22, 112, 0.7), (152, 108, 0.8))
        front = ((2, 120), (14, 116), (34, 118), (56, 114), (78, 118), (100, 113), (122, 117), (142, 111), (160, 113), (174, 119))
    elif name == "cast":
        # 꼬리로 모래를 퍼 올려 끼얹는다
        part(a, [(140, 122), (152, 96), (150, 72), (144, 56)], [16, 11, 7, 5], HIDE, -0.04)
        flukes(a, 143, 48, -14, 1)
        whale_body(a, lifted(DEEP, 9, look="wide", brow=2, shade=(86, -16, 34), toy=(112, -8)), False)
        hurl(a)
        curls = ((22, 111, 0.9),)
    else:
        whale_body(a, JOLT, False)
        loll(a, ((13, 102), (24, 104.6), (38, 102)), ((24, 105), (22, 112)), (6, 6))
        curls = ((150, 108, 0.7),)
    drift(a, front, curls)
    plug(a, 6)
    a = finish(a, KFOOT)
    white = lambda *ln: streak(a, ln)  # noqa: E731
    if name == "breathe":
        over(a, lambda c: bits(c, [(33, 52, 2.3), (60, 50, 2.3), (47, 44, 2.2)]))
    elif name == "ready":
        # 모래 위로 번지는 둥근 물결
        for r in (5, 14, 24, 35):
            a.line([(36 +math.cos(math.radians(t)) * r, 119 + math.sin(math.radians(t)) * r * 0.24) for t in range(0, 361, 12)], DIRT[2], a._alpha() & (a.yy < KFOOT - 1) & (a.yy > 115))
        white(*[[(24 - r + abs(i) ** 2 * 0.5, 74 + i * r * 0.22 + (r - 8) * 0.2) for i in range(-3, 4)] for r in (8, 14, 20)])
    elif name == "strike":
        over(a, lambda c: bits(c, [(10, 78, 3), (26, 64, 2.2), (6, 60, 2.2), (164, 74, 3), (170, 58, 2.2), (20, 46, 2.2)]))
        white([(38, 20), (30, 30)], [(30, 14), (23, 23)], [(48, 10), (44, 14)])
    elif name == "cast":
        white([(168, 44), (172, 54), (171, 64)], [(160, 52), (163, 60)])
    elif name == "hurt":
        over(a, lambda c: flatball(c, 156, 42, 24))
        over(a, lambda c: bits(c, [(134, 54, 2.6), (84, 60, 2.6), (74, 50, 2), (164, 68, 2.2), (92, 46, 1.8)]))
        star(a, (20, 54), (56, 44), (4, 72))
    return a


# 모래 위로 다 떠오른 모습
LAID = Whale(
    body=((8, 104), (10, 88), (20, 74), (38, 64), (62, 59), (88, 60), (112, 68), (132, 82), (148, 96), (156, 104), (150, 114), (130, 120), (100, 126), (40, 126), (18, 122), (9, 114)),
    eye=(64, 85),
    look="tired",
    mouth=((6, 97), (20, 101), (36, 101), (50, 95)),
    hole=44,
    shade=(90, 9, 38),
    toy=(121, 26),
    note=(108, 88, -4),
    cap=(70, 138, 7),
)


def surfaced(name: str) -> Big:
    a = Quick(FW, FH)
    d, tail = LAID, (0.0, -3.0, 78.0)
    gap: Sequence[Pt] = ((14, 100), (25, 104), (38, 103))
    tongue: Sequence[Pt] = ((27, 105), (25, 112), (23, 117))
    wing: Sequence[Pt] = ((84, 104), (92, 114), (108, 120), (122, 121))
    if name == "breathe":
        # 한숨을 내쉬며 납작해진다
        squash = lambda p: (p[0], p[1] + max(0, (122 - p[1]) * 0.09))  # noqa: E731
        d = replace(LAID, body=tuple(squash(p) for p in LAID.body), mouth=tuple(squash(p) for p in LAID.mouth), eye=(64, 89), look="shut", brow=1, shade=(90, 14, 38), toy=(121, 32), note=(108, 92, -4))
        tail = (1, 1, 94)
        gap = ((14, 102), (25, 106), (38, 105))
        tongue = ((27, 107), (24, 114), (19, 119))
        wing = ((84, 107), (94, 116), (110, 121), (126, 122))
    elif name == "hurt":
        d = replace(
            LAID, look="ouch", brow=-2, eye=(66, 82), hole=46, shade=(94, 22, 36), flip=True, toss=(150, 40), note=(110, 90, 10),
            body=((8, 98), (9, 80), (20, 66), (40, 57), (64, 56), (88, 64), (110, 76), (130, 84), (146, 88), (154, 94), (150, 106), (130, 118), (100, 126), (46, 126), (24, 120), (11, 110)),
            mouth=((6, 92), (14, 91), (26, 94), (38, 92), (52, 90)),
        )
        tail = (-4, -18, 6)
        gap = ((14, 94), (25, 98), (39, 95.6))
        tongue = ((26, 99), (20, 107), (10, 108))
        wing = ((86, 100), (100, 108), (114, 106), (124, 98))
    tx, ty, rot = tail
    # 꼬리 끝이 칸의 오른쪽 가장자리에서 잘리지 않는 자리와 각도다
    part(a, [(138, 100 + ty * 0.2), (147, 103 + ty * 0.5), (153 + tx, 104 + ty)], [12, 7, 5], HIDE, -0.05)
    flukes(a, 153 + tx, 103 + ty, rot, 0.72)
    whale_body(a, d, True)
    fin(a, wing, [8, 8, 6, 2.6])
    loll(a, gap, tongue, (6.4, 7, 6))
    drift(a, ((22, 126), (34, 121), (52, 119), (70, 121), (86, 123), (100, 124), (118, 124), (140, 121), (158, 120), (170, 126)), (), ())
    plug(a, 6)
    a = finish(a, KFOOT)
    if name == "idle":
        for x, y in ((80, 76), (30, 80)):
            sweat(a, x, y)
    elif name == "breathe":
        sweat(a, 80, 83)
        sweat(a, 26, 88)
        over(a, lambda c: [blob(c, x, y, r, r * 0.86, [IV[2], IV[3], WHITE], bias=0.2) for x, y, r in ((8, 90, 3.4), (5, 81, 2.8), (11, 74, 2.3))])
    else:
        over(a, lambda c: flatball(c, 146, 44, 24))
        over(a, lambda c: bits(c, [(126, 58, 2.6), (82, 52, 2.4), (72, 44, 2), (134, 66, 2)]))
        star(a, (20, 46), (54, 38), (3, 62))
    return a


def sweat(a: Big, x: int, y: int) -> None:
    a.cv.grid(x, y, ["...k...", "..kbk..", ".kbbbk.", "kwbbbsk", "kbbbssk", ".kssnk.", "..kkk.."], LG)


COLS = (
    ("idle", "breathe", "ready", "strike", "cast", "hurt"),
    ("idle", "breathe", "hurt"),
)


def sandwhale(row: int, name: str) -> Big:
    return surfaced(name) if row else submerged(name)


# ================================================================ 노리개
def charm() -> Cv:
    """마른 물통. 뚜껑이 열린 가죽 물통이고 입구에 거미줄이 쳐졌다. 거미 한 마리가 늘어져 산다. 24x24"""
    a = Big(24, 24)
    hide = [DIRT[0], LACQ[2], LACQ[3], LACQ[4]]
    # 어깨끈
    a.limb([(5, 13), (2.6, 7), (6, 2.6), (10, 4)], [0.9] * 4, [BRASS[1], BRASS[2]], sep=INK, full=True, bias=0.2)
    m = slab(a, [(6, 9), (15, 9), (20, 14), (19, 20), (14, 22), (7, 22), (3, 19), (3, 13)], hide, 6, bias=0.08)
    # 실로 꿰맨 가장자리
    for t in range(0, 360, 24):
        x, y = polar((11.4, 15.6), t, 1)
        a.cv.px(*a.ip(11.4 + (x - 11.4) * 6.4, 15.6 + (y - 15.6) * 4.6), PAPER[3])
    a.line([(8, 14), (9, 13), (10, 13)], FOX[3], m)
    # 목과 텅 빈 입구
    a.limb([(11, 12), (11, 7)], [4.6, 4], hide[1:], bias=0.05)
    blob(a, 11, 5.4, 6, 3.4, [STEEL[2], STEEL[3], STEEL[4]], bias=0.2)
    # 텅 빈 검은 입구를 가로질러 늘어진 거미줄. 바퀴꼴로 가득 채우면 눈송이로 보인다
    a.ell(11, 5.4, 5, 2.6, [INK])
    a.cv.grid(7, 3, ["w..w..w.w", ".wwwwwww.", "..w.w.w..", "...www...", "....w...."], {"w": IV[3]})
    # 끈에 매달려 젖혀진 뚜껑
    a.limb([(16, 7), (19, 6), (20.4, 9)], [0.6] * 3, [BRASS[2]], sep=INK, full=True)
    part(a, [(20.4, 10), (20.4, 12)], [1.6, 1.8], [DIRT[3], DIRT[4], PAPER[3]], 0.1)
    b = a.outline()
    b.cv.line([(11, 8), (11, 13)], IV[3])
    b.cv.grid(9, 13, ["k.k.k", ".kkk.", "kwkwk", ".kkk.", "k.k.k"], LG)
    return b.cv


# ================================================================ 검사와 저장
def check_king(name: str, a: Big) -> None:
    """boss_kit의 검사는 바닥선이 109로 정해져 있어 이 칸의 바닥으로 다시 본다"""
    px = np.array(a.cv.im)
    assert set(np.unique(px[:, :, 3])) <= {0, 255}, f"{name}: 반투명 픽셀"
    edge = np.concatenate([px[0], px[-1], px[:, 0], px[:, -1]])
    cut = (edge[:, 3] > 0) & (edge != rgba(INK)).any(-1)
    assert not cut.any(), f"{name}: 가장자리 잘림 {int(cut.sum())}px"
    low = int(np.nonzero(px[:, :, 3])[0].max())
    assert low == KFOOT, f"{name}: 발바닥 y={low}, 기대 {KFOOT}"


def show(out: Path, mobs: Image.Image, king: Image.Image) -> None:
    """풀밭과 굴, 모래 바탕에 모아 본다"""
    one = Image.new("RGBA", (FW * 3, 288 + FH * 3), (0, 0, 0, 0))
    one.alpha_composite(mobs, (0, 0))
    one.alpha_composite(charm().im, (300, 20))
    for i in range(2):
        one.alpha_composite(king.crop((FW * 3 * i, 0, FW * 3 * (i + 1), FH)), (0, 288 + FH * i))
    one.alpha_composite(king.crop((0, FH, FW * 3, FH * 2)), (0, 288 + FH * 2))
    for name, bg in (("field", "#606c3c"), ("cave", "#30281f"), ("sand", PAPER[2])):
        preview(one, out / f"dunes_{name}.png", 3, bg)
        preview(one, out / f"dunes_{name}_1x.png", 1, bg)
        preview(mobs, out / f"mobs_{name}.png", 5, bg)
    preview(charm().im, out / "charm.png", 12, "#30281f")
    dark = np.array(one)
    dark[dark[:, :, 3] > 0] = rgba(INK)
    preview(Image.fromarray(dark, "RGBA"), out / "silhouette.png", 2, "#ccc4b4")


def main() -> None:
    rows = []
    for name, draw in MOBS.items():
        row = [draw(f).cv for f in range(5)]
        check(name, sheet([row], 48, 48))
        rows.append(row)
    mobs = sheet(rows, 48, 48)
    kings = [[sandwhale(i, n) for n in cols] for i, cols in enumerate(COLS)]
    for i, row in enumerate(kings):
        for n, a in zip(COLS[i], row):
            check_king(f"sandwhale {i}줄 {n}", a)
    big = sheet([[a.cv for a in row] for row in kings], FW, FH)
    for im in (big, charm().im):
        assert not off_palette(im), off_palette(im)
    top = int(np.nonzero(np.array(kings[0][0].cv.im)[:, :, 3])[0].min())
    save(mobs, "mobs_dunes.png", {"fw": 48, "fh": 48, "rows": list(MOBS)})
    save(big, "boss_sandwhale.png", {
        "fw": FW, "fh": FH, "ox": OX, "oy": KFOOT + 1, "tall": KFOOT + 1 - top,
        "rows": [{c: i for i, c in enumerate(cols)} for cols in COLS],
    })
    if "--preview" in sys.argv:
        show(Path(sys.argv[sys.argv.index("--preview") + 1]), mobs, big)


if __name__ == "__main__":
    main()
