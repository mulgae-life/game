"""이무기 늪의 몹 둘: 참게, 자라.

실행: python3 tools/art/mobs_lake.py
결과: public/assets/mobs_lake.png(48x48, 다섯 칸씩 한 줄에 한 종)
칸: 서기, 숨쉬기, 이동·준비, 공격, 맞음. 모두 왼쪽을 본다.
"""
from __future__ import annotations

import math
from typing import Callable, Sequence

import numpy as np

from boss_kit import Big, finish, plug
from mob_kit import WHITE, Pt, along, bind, paint, spline
from pix import INK, PAL

P = PAL
LEAF, GRASS, DIRT, PAPER = P["leaf"], P["grass"], P["dirt"], P["paper"]
IV, STEEL, LACQ, BRASS, FOX = P["ivory"], P["steel"], P["lacquer"], P["brass"], P["fox"]
RED, ROSE, HAIR = P["red"], P["rose"], P["hair"]
FOOT = 45  # 발바닥 외곽선이 놓이는 줄


def wince(a: Big, x: float, y: float, s: int, c: str = INK) -> None:
    """질끈 감은 눈. s가 1이면 >, -1이면 <"""
    a.stamp(x, y, [(s * (1 - abs(j)) - k * s, j) for j in range(-2, 3) for k in (0, 1)], c)


# ---------------------------------------------------------------- 참게
SHELL = [DIRT[0], DIRT[1], DIRT[2], DIRT[3], DIRT[4]]
MEAT = [LACQ[1], LACQ[2], LACQ[3], LACQ[4], FOX[3]]
STONE = [STEEL[1], STEEL[2], STEEL[3], STEEL[4]]
MOSS = [LEAF[1], LEAF[2], LEAF[3], LEAF[4]]
BACK = [(-16.6, 1), (-16, -6), (-10.6, -14), (0, -17.4), (10.6, -14.4), (16, -7), (16.6, 1), (12.4, 5), (0, 6.4), (-12.4, 5)]


def pebble(a: Big, x: float, y: float, r: float, moss: bool = True) -> None:
    """딱지에 박힌 조약돌. 이끼가 밑동을 감싼다"""
    # 칸 가운데에 맞춰야 위아래 끝에 한 점이 삐져나오지 않는다
    x, y = (math.floor(v) + 0.5 for v in a.at(x, y))
    keep = a.ang, a.piv, a.off
    a.pose()
    a.ell(x, y, r, r * 0.8, STONE, sep=INK, full=True)
    if moss:
        for i, d in enumerate((-0.9, -0.3, 0.4, 1)):
            a.ell(x + d * r, y + r * (0.95 - abs(d) * 0.3), 1.5, 1.2, MOSS[1:] if i < 2 else MOSS[:3], bias=0.1)
    a.ang, a.piv, a.off = keep


def back(a: Big, x: float, y: float, rot: float = 0, squash: float = 1, bare: bool = False) -> None:
    """갑옷 같은 등딱지. (x, y)는 밑변 가운데, bare면 큰 조약돌이 빠진 자리가 드러난다"""
    a.pose(rot, (0, 0), (x, y))
    # 딱지 옆에 난 톱니
    for i, j in ((15.2, -9), (17, -4.4), (17.4, 0.4)):
        for s in (-1, 1) if i > 16 else (1,):
            a.limb([(s * (i - 3), (j + 1) * squash), (s * (i + 1), (j - 0.6) * squash)], [2.2, 0.6], SHELL[2:] if s < 0 else SHELL[:3], sep=INK, full=True)
    m = a.shape([(i, j * squash) for i, j in BACK])
    a.puff(m, SHELL, 12, sep=INK, full=True, bias=-0.02)
    # 겹쳐 댄 갑옷 조각처럼 층이 진다
    for h, w in ((-1.6, 18), (-8.4, 16)):
        arc = [(-w, (h + 1.6) * squash), (-w * 0.5, (h - 1.8) * squash), (0, (h - 3) * squash), (w * 0.5, (h - 1.8) * squash), (w, (h + 1.6) * squash)]
        q = [tuple(v) for v in spline(arc, 10)]
        a.line(q, SHELL[0], m)
        a.line([(i, j + 1) for i, j in q if i < 6], SHELL[4], m)
    for i in (-13, -7, 0, 7, 13):
        a.line([(i, (2.6 - abs(i) * 0.06) * squash), (i * 1.04, 6 * squash)], SHELL[0], m)
    if bare:
        a.ell(4, -13 * squash, 3.6, 2.4, [SHELL[0], SHELL[1]], clip=m, bias=-0.2)
    else:
        pebble(a, 4.6, -14.6 * squash, 4.2)
        pebble(a, 12, -8 * squash, 3.4)
    a.ell(5.4, -5.6 * squash, 2, 1.6, STONE, sep=SHELL[0], full=True)
    # 이끼
    for i, j, r in ((-5, -16, 2.4), (-8, -14, 1.8), (-14, -8, 2), (-1, -9.4, 1.5), (15.4, -2.6, 1.8)):
        a.ell(i, j * squash, r, r * 0.66, MOSS[1:], clip=m, bias=0.05)
    a.pose()


def stub(a: Big, hip: Pt, knee: Pt, foot: Pt, far: bool = False) -> None:
    """짧고 끝이 뾰족한 걷는 다리"""
    a.limb([hip, knee, foot], [2.6, 2.3, 0.8], MEAT[:2] if far else MEAT[:4], sep=INK, full=True)


def claw(a: Big, x: float, y: float, ang: float, k: float, gap: float = 0, shade: bool = False) -> None:
    """집게. (x, y)는 손바닥, ang이 0이면 끝이 위를 본다. shade면 손가락 사이를 그늘로 막는다"""
    a.pose(ang, (0, 0), (x, y))
    tip = ([IV[1], IV[2], IV[3], IV[3], WHITE], 0.74)
    if shade:
        a.poly([(-3 * k, -3 * k), (-2.6 * k, -9 * k), ((1.8 + gap) * k, -10 * k), (4 * k, -3 * k)], INK)
    a.limb([(3 * k, -1.6 * k), ((5.4 + gap) * k, -5.6 * k), ((2.6 + gap) * k, -10.4 * k)], [3.4 * k, 2.8 * k, 0.8], MEAT[:4] + MEAT[3:4] if shade else MEAT, sep=INK, full=True, tip=tip)
    big = [(-2 * k, -2 * k), (-(4.6 + gap * 0.5) * k, -7 * k), (-(0.6 + gap * 0.4) * k, -12.6 * k)]
    # 큰 손가락은 손바닥과 이어지므로 등딱지와 겹치는 곳에만 외곽선을 먼저 깐다
    a.limb(big, [4.4 * k + 1, 3.4 * k + 1, 1.9], [INK], clip=a._alpha())
    a.ell(0, 0, 6 * k, 5.4 * k, MEAT, sep=INK, full=True)
    m = a.limb(big, [4.4 * k, 3.4 * k, 0.8], MEAT, sep=None, tip=tip)
    # 두 손가락이 맞닿는 골
    a.line([(1.2 * k, -3 * k), (0.4 * k, -8 * k)], INK, m)
    # 참게는 집게에 털 뭉치가 난다
    a.ell(0.4 * k, 0.6 * k, 3.6 * k, 1.9 * k, DIRT[:3])
    for u in (-2.4, 0, 2.4):
        a.limb([((u + 0.4) * k, 1.4 * k), ((u - 0.2) * k, 4 * k)], [1.2 * k, 0.5], DIRT[:2])
    a.pose()


def stalk(a: Big, root: Pt, x: float, y: float, look: str, s: int = 1) -> None:
    """눈자루와 눈알. look은 peek(곁눈질), shut(질끈), dizzy(핑글). s는 감은 눈이 향하는 쪽"""
    a.limb([root, (x, y + 2)], [1.8, 1.5], MEAT[1:4], sep=INK, full=True)
    if look in ("shut", "dizzy"):
        a.ell(x, y, 3.6, 3.6, [LACQ[4], FOX[3]] if look == "shut" else [IV[2], WHITE], sep=INK, full=True, bias=0.5)
        if look == "shut":
            wince(a, x, y, s)
        else:
            a.grid(x - 2, y - 2, ["kkkk.", "k..kk", "k.k.k", "k...k", ".kkk."], {"k": INK})
        return
    a.ell(x, y, 3.6, 3.7, [IV[2], WHITE, WHITE], sep=INK, full=True, bias=0.2)
    a.grid(x - 3, y - 1, ["kkk.", "kwk.", "kkk.", ".k.."], {"k": INK, "w": WHITE})


def shy_face(a: Big, x: float, y: float, mood: str) -> None:
    """딱지 밑으로 내민 얼굴. 볼만 붉다"""
    m = a.ell(x, y, 11.4, 7.4, MEAT, sep=INK, full=True, bias=0.04)
    a.ell(x - 1, y + 5, 8, 4, [PAPER[1], PAPER[3]], clip=m)
    lg = {"r": RED[2], "P": ROSE[2], "k": INK, "w": WHITE, "m": RED[0], "t": ROSE[1]}
    cheek = [".PPP.", "PPPPt", ".ttt."]
    a.grid(x + {"yell": 7, "calm": 6}.get(mood, 4), y - (2 if mood == "yell" else 1), cheek, lg)
    a.grid(x - 9, y - 1, cheek, lg)
    if mood == "calm":
        a.grid(x + 2, y - 2, [".kk.", "k..k"], lg)
    elif mood == "yell":
        a.grid(x - 2, y - 3, [".kkkkkk.", "kwwwwwwk", "kmmmmmmk", "kmttttk.", ".kkkkk.."], lg)
    else:
        a.grid(x - 3, y - 2, [".kkkk.", "kmmmmk", "kmttmk", "kttttk", ".kkkk."], lg)


def crab(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        stub(a, (36, 35 + b), (42, 37 + b), (43.4, 43.6), True)
        stub(a, (12, 37), (9, 40), (8, 43.6), True)
        back(a, 27.4, 31 + b)
        shy_face(a, 21.4, 33.6 + b, "calm")
        stub(a, (32, 37 + b), (37, 38 + b), (38, 43.6))
        stub(a, (27, 38 + b), (30, 40), (30, 43.6))
        stalk(a, (16, 28 + b), 15.6, 18.4 + b * 2, "peek")
        stalk(a, (25, 28 + b), 25, 18.4 + b * 2, "peek")
        claw(a, 10.4, 38 + b * 0.4, 6, 1.02, 1.6, True)
    elif f == 2:
        back(a, 25, 38)
        # 딱지 밑 틈에서 눈만 깜박이고, 닫은 집게 끝이 삐져나온다
        a.ell(22, 40.6, 14, 3.6, [INK])
        a.grid(18, 38, ["wwww..wwww", "wkkw..wkkw", "wkkw..wkkw", ".ww....ww."], {"k": INK, "w": WHITE})
        a.limb([(6, 41.4), (9.6, 41), (16.4, 42.4)], [2.4, 3.2, 0.9], MEAT, sep=INK, full=True, tip=([IV[1], IV[2], IV[3], IV[3], WHITE], 0.72))
        for x, y, u in ((6, 25, -2), (9, 20, -2), (43, 24, 2), (39, 19, 2)):
            a.limb([(x, y), (x + u, y - 2.4)], [0.6, 0.6], [WHITE])
    elif f == 3:
        stub(a, (40, 35), (43, 38), (44, 43.6), True)
        stub(a, (26, 37), (24, 40), (22, 43.6), True)
        back(a, 28.4, 30, 6)
        shy_face(a, 27, 33.6, "yell")
        stub(a, (36, 37), (39, 39), (39, 43.6))
        stub(a, (31, 38), (32, 41), (31, 43.6))
        stalk(a, (22, 28), 21, 18.4, "shut")
        stalk(a, (30, 28), 29.4, 17.6, "shut", -1)
        a.limb([(23, 35), (20, 32), (17, 31)], [2.6, 2.8, 3], MEAT, sep=INK, full=True)
        claw(a, 14.4, 31.6, -84, 1.2, 1.8)
    else:
        # 딱지가 벗겨질 듯 들려 숨을 데가 없어졌다
        stub(a, (34, 36), (40, 37), (44, 33), True)
        back(a, 28.4, 25.4, 13, bare=True)
        stub(a, (15, 38), (11, 40), (9, 43.6), True)
        shy_face(a, 24, 35, "hurt")
        stub(a, (32, 39), (36, 40), (37, 43.6))
        stub(a, (29, 40), (29.6, 41.6), (29, 43.6))
        stalk(a, (20, 30), 19, 20, "dizzy")
        stalk(a, (29, 30), 29.6, 22.4, "dizzy")
        a.limb([(14, 37), (9, 36.6), (7.6, 32)], [2.4, 2.6, 2.8], MEAT, sep=INK, full=True)
        claw(a, 8, 28.4, -10, 0.86, 1.4)
        pebble(a, 11, 7, 3.4, False)
    return a


# ---------------------------------------------------------------- 자라
SKIN = [LEAF[0], GRASS[1], GRASS[3], GRASS[4], GRASS[5]]
SKIN_FAR = SKIN[:3]
TURTLE = [DIRT[0], DIRT[1], DIRT[2], DIRT[3], DIRT[4]]
SKIRT = [GRASS[0], GRASS[2], GRASS[4]]
STRAW = [DIRT[1], BRASS[1], DIRT[5], BRASS[3]]
PLATE = [PAPER[0], PAPER[2], PAPER[3]]


def thatch(a: Big, x: float, y: float, rx: float, ry: float, t0: float, t1: float, n: int, jag: float = 0.2, inner: float = 0, edge: str = INK) -> np.ndarray:
    """짚을 엮은 한 겹. (x, y)에서 부챗살로 늘어지고 끝이 들쭉날쭉하다. 각도는 오른쪽이 0, 아래가 90"""
    x0, y0 = a.at(x, y)
    c, s = math.cos(a.ang), math.sin(a.ang)
    dx, dy = a.xx - x0, a.yy - y0
    u, v = (dx * c + dy * s) / rx, (-dx * s + dy * c) / ry
    th = np.degrees(np.arctan2(v, u))
    th = np.where(th < -90, th + 360, th)
    r = np.hypot(u, v)
    q = (th - t0) / (t1 - t0) * n
    i = np.floor(q).astype(int)
    fr = q - i
    m = (th >= t0) & (th <= t1) & (r >= inner) & (r <= 1 - jag * np.abs(2 * fr - 1) - ((i * 5) % 3) * 0.03)
    idx = np.where(th > 95, 3, 2) - (fr < 0.36).astype(int) - ((i * 3) % 4 == 0).astype(int) - (r < 0.34).astype(int)
    a._sep(m, edge, True)
    a._put(m, np.clip(idx, 0, 3), STRAW)
    return m


def cape(a: Big, x: float, y: float, rx: float, ry: float) -> None:
    """두 겹 도롱이. 어깨에서 벌어져 팔을 덮는다"""
    thatch(a, x, y, rx, ry, 12, 170, 11, 0.13, 0.1)
    thatch(a, x, y - 0.6, rx * 0.9, ry * 0.56, 4, 178, 9, 0.2, 0.1, DIRT[0])


def shell(a: Big, x: float, y: float, rx: float, ry: float, rot: float = 0) -> None:
    """등에 진 딱지. 무른 치마가 단단한 가운데를 두른다"""
    a.ell(x, y, rx, ry, SKIRT, rot=rot, sep=INK, full=True)
    m = a.ell(x - 0.6, y - 0.6, rx - 2.4, ry - 2.4, TURTLE, rot=rot, sep=TURTLE[0], bias=0.12)
    for dx, dy in ((0.3, -0.6), (0.62, -0.1), (0.44, 0.46)):
        a.ell(x + rx * dx, y + ry * dy, 1.4, 1.1, TURTLE[2:], sep=TURTLE[0], clip=m, bias=0.1)


def foot(a: Big, hip: Pt, knee: Pt, x: float, y: float = 42.6, far: bool = False, up: float = 0) -> None:
    """물갈퀴 달린 넓적한 발"""
    c = SKIN_FAR if far else SKIN
    a.limb([hip, knee, (x + 1, y - 0.8)], [4, 3.6, 2.6], c, sep=INK, full=True)
    a.limb([(x + 2, y), (x - 3.4, y + 0.4 - up)], [2, 1.7], c if far else c[1:], sep=None)
    for i in range(3):
        a.px([(x - 5 + i * 2.4, y + 1.4 - up * (1 - i * 0.4))], IV[1] if far else IV[3])


def arm(a: Big, pts: Sequence[Pt], far: bool = False, nails: Sequence[Pt] = ()) -> None:
    a.limb(pts, [2.6, 2.4, 2.1][: len(pts)], SKIN_FAR if far else SKIN, sep=INK, full=True)
    x, y = pts[-1]
    for u, v in nails:
        a.px([(x + u, y + v)], IV[3])


def collar(a: Big, pts: Sequence[Pt], rr: Sequence[float]) -> None:
    """주름진 목. 앞쪽은 살빛이 옅다"""
    m = a.limb(pts, rr, SKIN, sep=INK, full=True)
    inner, t = along(a, pts, [r * 0.98 for r in rr])
    paint(a, m & inner & ((t * len(pts) * 2.2) % 1 < 0.26), SKIN[1])


BEARD = {"k": INK, "W": IV[3], "w": IV[2], "i": IV[1]}
BROW = {"B": HAIR[0], "b": HAIR[2], "k": INK, "w": BRASS[3]}


def old_head(a: Big, x: float, y: float, mood: str) -> None:
    """고집쟁이 영감. 대롱처럼 뾰족한 코, 처마 같은 눈썹, 앙다문 입"""
    a.limb([(x + 2.4, y - 1), (x - 1.4, y + 1)], [7.6, 6.8], SKIN, sep=INK, full=True, bias=0.04)
    # 턱 밑의 염소수염
    a.grid(x - 7, y + 6, [".kkkkkkk.", "kWWiWWwik", "kWWiWwiwk", ".kWWiWwik", ".kWWiwik.", "..kWWik..", "..kWik...", "...kk...."], BEARD)
    # 뺨에서 뒤통수로 흐르는 노란 줄
    a.line([(x + 5, y + 2), (x + 9, y + 1)], BRASS[2])
    if mood == "hurt":
        for u in (-3.6, 3.6):
            a.ell(x + u, y - 1, 3, 2.8, [SKIN[4]])
        wince(a, x - 3.6, y - 1, 1)
        wince(a, x + 3.6, y - 1, -1)
    else:
        a.grid(x - 6, y - 2, ["www..wwww", "kkw..kkww", "kkw..kkww", ".w....ww."], BROW)
    a.limb([(x - 3, y + 2), (x - 7, y + 2), (x - 11, y + 0.4)], [2.2, 2, 1.1], SKIN[2:], sep=SKIN[0], bias=0.1)
    a.px([(x - 12, y)], INK)
    if mood == "hurt":
        a.grid(x - 5, y + 3, [".kkkkk.", "kmmmmmk", "kmtttmk", ".kkkkk."], {"k": INK, "m": RED[0], "t": ROSE[1]})
        a.grid(x - 8, y - 7, ["..BBBB....BBBB..", ".BBBBB....BBBBB.", "BBb..........bBB"], BROW)
    else:
        a.grid(x - 7, y + 4, ["..kkkkkkkk..", ".kPPPPPPPpkk", "k..........k"], {"k": INK, "P": PAPER[3], "p": PAPER[1]})
        a.grid(x - 8, y - 6, ["B...........BBBbb", "BBBB......BBBBBBb", ".BBBBB.BBBBBBBb..", "...BBB.BBBB......"], BROW)


def bite_head(a: Big, x: float, y: float) -> None:
    """입을 쩍 벌리고 무는 머리"""
    a.limb([(x + 3, y + 5), (x - 2, y + 10.4), (x - 8.4, y + 11)], [3.6, 2.8, 1.3], SKIN, sep=INK, full=True)
    a.grid(x - 8, y + 12, ["..kWWiWwik", ".kWWiWwik.", "kWWiWik...", "kWWik.....", ".kkk......"], BEARD)
    m = a.poly_mask([(x + 4, y + 1), (x - 9, y + 1.4), (x - 5.4, y + 5.4), (x - 8.6, y + 9.4), (x - 3, y + 8.6), (x + 3, y + 5)])
    paint(a, m, RED[0])
    a.limb([(x + 2, y + 5), (x - 2, y + 6.4), (x - 6.4, y + 7)], [1.4, 1.5, 1.2], [RED[2], RED[3]], clip=m)
    a.limb([(x + 3, y - 2), (x - 2, y - 1.6), (x - 7, y - 0.4)], [6.4, 5.4, 2.6], SKIN, sep=INK, full=True, bias=0.04)
    a.limb([(x - 7, y - 1.6), (x - 11, y - 3.4)], [1.8, 1.1], SKIN[2:], bias=0.1)
    a.px([(x - 12, y - 4)], INK)
    a.line([(x - 8, y + 2), (x + 1, y + 3)], PAPER[3])
    a.line([(x - 9, y + 9), (x - 5, y + 9), (x - 3, y + 8)], PAPER[3])
    a.px([(x - 8, y + 3), (x - 5, y + 3), (x - 8, y + 4), (x - 7, y + 8)], WHITE)
    a.grid(x - 3, y - 4, ["wwww", "kkww", "kkww"], BROW)
    a.grid(x - 7, y - 7, ["..........BBBbb", "B.......BBBBBBb", "BBB..BBBBBBBb..", ".BBBBBBBB......"], BROW)


def folded(a: Big, x: float, y: float) -> None:
    """팔짱. (x, y)는 두 팔이 엇갈리는 가운데"""
    arm(a, [(x - 7.4, y - 1), (x - 6, y + 3), (x + 4, y - 1.4)], True, [(2, -1), (2, 1)])
    arm(a, [(x + 8, y - 1.6), (x + 7, y + 3.4), (x - 5.6, y + 0.4)], False, [(-1, -1), (-2, 1), (0, 2)])


def turtle(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        shell(a, 33.4, 26.6 + b, 12.4, 15.4, 8)
        foot(a, (19, 36), (17, 39), 15.6, far=True)
        foot(a, (30, 36), (32, 39), 31.6)
        a.ell(23.6, 33 + b, 9, 8, PLATE, sep=INK, full=True)
        cape(a, 23.4, 17 + b, 17.6, 24.6)
        folded(a, 23, 31 + b)
        old_head(a, 20, 12 + b, "stern")
    elif f == 2:
        shell(a, 31, 30.6, 13.6, 13, 0)
        foot(a, (17, 38), (13, 40), 11, far=True)
        foot(a, (33, 38), (37, 40), 36)
        a.ell(23, 36, 9, 6.6, PLATE, sep=INK, full=True)
        cape(a, 23, 22, 18, 20)
        # 목이 들어간 구멍에서 눈과 코끝만 내민다
        a.ell(21.4, 22.4, 12, 7.6, TURTLE[1:], sep=INK, full=True, bias=0.06)
        a.ell(20.6, 23.4, 9.6, 5.4, [INK])
        a.ell(17, 24, 8, 4.2, [SKIN[0], SKIN[1]], bias=0.1)
        a.grid(13, 21, ["wwww..wwwww", "kkww..kkwww", "kkww..kkww."], BROW)
        a.limb([(16, 25.8), (12, 25.6), (8, 24)], [1.5, 1.6, 1.1], SKIN[2:], sep=INK, full=True)
        a.grid(12, 17, ["B...........BBBbb", "BBBB......BBBBBBb", ".BBBBB.BBBBBBBb..", "...BBB.BBBB......"], BROW)
        folded(a, 22, 34)
    elif f == 3:
        shell(a, 36, 30, 9.6, 13, 10)
        foot(a, (28, 37), (23, 39), 20, far=True)
        foot(a, (36, 37), (39, 40), 39)
        a.ell(29, 34, 8.4, 7.4, PLATE, sep=INK, full=True)
        cape(a, 31, 21, 14.6, 20.6)
        collar(a, [(32, 24), (28, 18), (22, 14), (15, 13)], [4.8, 3.8, 3.4, 3.6])
        folded(a, 30, 33)
        bite_head(a, 13, 11)
    else:
        thatch(a, 29, 34, 18.6, 15, -50, 230, 22)
        shell(a, 28.4, 35.4, 15, 8.8)
        arm(a, [(21, 30), (21, 24), (17, 19)], True, [(-2, -1), (-1, -2), (1, -2)])
        arm(a, [(36, 30), (39, 24), (36, 18)], True, [(-2, -1), (-1, -2), (1, -2)])
        # 드러난 배
        m = a.ell(28.4, 31, 12.6, 5, PLATE, sep=INK, full=True)
        a.line([(18, 31), (39, 31)], PAPER[0], m)
        for i in (24, 33):
            a.line([(i, 26), (i, 36)], PAPER[0], m)
        arm(a, [(24, 33), (27, 27), (25, 22)], False, [(-2, -1), (-1, -2), (1, -2)])
        arm(a, [(37, 33), (42, 29), (43, 23)], False, [(-2, -1), (-1, -2), (1, -2)])
        old_head(a, 12.6, 31.6, "hurt")
        for x, y, u, v in ((8, 15, 3, -2), (15, 11, 1, -3), (43, 12, 2, 2)):
            a.limb([(x, y), (x + u, y + v)], [0.8, 0.7], STRAW[2:], sep=None)
    return a


# ---------------------------------------------------------------- 묶기
MOBS: dict[str, Callable[[int], Big]] = {"crab": crab, "turtle": turtle}


def whole(draw: Callable[[int], Big], f: int) -> Big:
    a = draw(f)
    plug(a, 3)
    return finish(a, FOOT)


if __name__ == "__main__":
    bind("mobs_lake", {name: lambda f, fn=fn: whole(fn, f) for name, fn in MOBS.items()})
