"""곁 사냥터 배추밭: 배추벌레, 배추흰나비, 달팽이, 무당벌레와 왕달팽이.

실행: python3 tools/art/den_cabbage.py
결과: public/assets/mobs_cabbage.png/json(48x48, 한 줄에 한 종, 다섯 칸), public/assets/boss_snailking.png/json(128x112, 두 줄)
몹의 칸: 서기, 숨쉬기, 이동·준비, 공격, 맞음. 모두 왼쪽을 본다.
노리개 아이콘은 charm()이 돌려준다. 파일로 남기지 않는다.
"""
from __future__ import annotations

import math
from typing import Callable, Sequence

import numpy as np

from boss_kit import Big
from mob_kit import WHITE, Pt, Ramp, along, face, paint
from pix import INK, PAL, Cv, off_palette, rgba, save, sheet

P = PAL
LEAF, HEAL, DIRT, PAPER, BRASS = P["leaf"], P["heal"], P["dirt"], P["paper"], P["brass"]
RED, ROSE, STEEL, NIGHT, IV = P["red"], P["rose"], P["steel"], P["night"], P["ivory"]
HAIR, ROCK, PURPLE, TEAL, BLUE = P["hair"], P["rock"], P["purple"], P["teal"], P["blue"]
SKIN, LACQ = P["skin"], P["lacquer"]
GLOW = P["glow"][0]

FW = FH = 48
FOOT = 45


# ================================================================ 배추벌레
GRUB = [LEAF[3], LEAF[4], HEAL[3], HEAL[3]]
GRUB_FAR = [LEAF[2], LEAF[3], LEAF[4]]
COLE = [LEAF[0], LEAF[1], LEAF[2], LEAF[3]]  # 배춧잎
RIB = HEAL[3]

MUNCH = {
    "k": INK, "w": WHITE, "r": ROSE[1], "p": ROSE[2], "m": RED[0], "t": ROSE[1], "g": LEAF[2], "G": LEAF[1], "l": LEAF[4], "d": LEAF[3],
}
# 볼이 미어지게 문 얼굴. 왼쪽이 먼 눈
MUNCH_FACE = [
    ".kk......kk..",
    "kwwk....kwwk.",
    "kwkk....kwkkk",
    "kkkk....kkkkk",
    ".kk......kkk.",
    ".............",
    "pp.kkkkk..ppp",
    "...gGgg...rp.",
    "....gG.......",
]
MUNCH_CHEW = [
    ".............",
    ".kkk....kkkk.",
    "k...k..k....k",
    ".............",
    ".............",
    "....kkkk.....",
    "pp.k.gG.k.ppp",
    "....ggG...rp.",
    ".............",
]
MUNCH_PUFF = [
    "kk........kk.",
    ".kkk....kkk..",
    ".kwkk..kkwkk.",
    ".kkkk..kkkkk.",
    "..kk....kkk..",
    ".............",
    "pp..kkkk.pppp",
    "pp...kk..prrp",
    ".............",
]
MUNCH_SPIT = [
    "kk.........kk",
    ".kkk.....kkk.",
    "...kk...kk...",
    ".kkk.....kkk.",
    ".............",
    ".kkkk....ppp.",
    "kmmmmk...prp.",
    "kmmmmk.......",
    ".kkkk........",
]
MUNCH_HURT = [
    "k.k......k..k",
    ".k........kk.",
    "k.k......k..k",
    ".............",
    "...kkkkkk....",
    "pp.kmmmmk.ppp",
    "pp.kmttmk.prp",
    "....kttk.....",
    ".....kk......",
]


def bead(a: Big, x: float, y: float, r: float, far: bool = False) -> None:
    """몸마디 하나와 옆구리의 노란 숨구멍"""
    a.ell(x, y, r, r * 0.96, GRUB_FAR if far else GRUB, sep=LEAF[1], full=True, bias=-0.1)


def nubfoot(a: Big, x: float, y: float = 43) -> None:
    a.limb([(x + 0.6, y - 2), (x - 0.4, y)], [2, 1.7], [BRASS[1], BRASS[2], BRASS[3]], sep=INK, full=True)


def quilt(a: Big, pts: Sequence[Pt], rib: Sequence[Pt], veins: Sequence[Sequence[Pt]], holes: Sequence[Pt] = ()) -> np.ndarray:
    """이불처럼 덮은 배춧잎. 가장자리는 곱슬곱슬하고 잎맥은 희다"""
    m = a.puff(a.shape(pts, n=6), COLE, 6, sep=INK, full=True, bias=-0.02)
    edge = m & ~(np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1))
    paint(a, edge, LEAF[4])
    for v in veins:
        a.line(v, LEAF[4], m)
    paint(a, a.wedge(rib, 2.0, 0.5) & m, RIB)
    for x, y in holes:
        # 갉아 먹은 구멍
        a.ell(x, y, 1.7, 1.5, [INK], clip=m)
    return m


def grub_head(a: Big, x: float, y: float, rows: Sequence[str], puff: float = 0, turn: float = 0) -> None:
    """볼이 터질 듯한 머리. puff는 볼이 더 부푼 정도"""
    for dx, ex, ey in ((-3, -6 + turn, -12.6), (3.4, 4.4 + turn, -13.6)):
        a.limb([(x + dx, y - 6), (x + (dx + ex) / 2, y - 10), (x + ex, y + ey)], [0.8, 0.7, 0.7], [LEAF[1]])
        a.ell(x + ex, y + ey, 1.6, 1.6, [BRASS[2], BRASS[3]], sep=INK)
    a.ell(x + 0.4, y - 1, 8.4, 7.8, GRUB, sep=INK, full=True, bias=0.05)
    a.ell(x - 5.4 - puff * 0.6, y + 3.4, 4.6 + puff, 4.4 + puff * 0.7, GRUB, bias=0.2)
    a.ell(x + 5.2 + puff * 0.4, y + 3.8, 5.4 + puff, 4.8 + puff * 0.7, GRUB, bias=0.1)
    a.ell(x - 0.4, y + 3.6, 5.4, 4.4, GRUB, bias=0.24)
    face(a, x - 0.6, y + 1.2, rows, MUNCH)


def juice(a: Big) -> None:
    """뱉어 낸 초록 물. 앞이 뭉툭하고 뒤로 가늘어지며 방울이 갈라진다"""
    G = [HEAL[0], HEAL[1], HEAL[2], HEAL[3]]
    gobs = [([(16, 23.4), (11, 24.4), (6.4, 27)], [1.0, 2.4, 4.4]), ([(12, 20), (8, 19.6), (5, 20.6)], [0.6, 0.9, 1.5]), ([(15, 28), (12.6, 30.6), (11, 34)], [0.6, 1.0, 1.7]), ([(4.6, 35), (4, 38)], [0.7, 1.6])]
    for pts, rr in gobs:
        a.limb(pts, [r + 1 for r in rr], [INK])
    for pts, rr in gobs:
        a.limb(pts, rr, G, bias=0.15)
    a.px([(4, 25), (5, 25), (4, 26)], WHITE)


def caterpillar(f: int) -> Big:
    a = Big(FW, FH)
    if f in (0, 1):
        b = f
        bead(a, 42, 40.4, 3.4, True)
        bead(a, 37, 38.6, 5)
        bead(a, 30, 37 + b * 0.5, 6.2)
        bead(a, 23, 36.6 + b * 0.5, 6.8)
        for x in (38, 31, 24):
            nubfoot(a, x)
        quilt(a, [(17, 25 + b), (24, 24 + b), (31, 25 + b), (38, 28 + b), (44, 33 + b), (45, 36 + b), (42, 38 + b), (40, 36.4 + b), (37, 40), (34, 38), (31, 41), (28, 38.6), (25, 41.4), (21, 38), (17, 38)],
              [(18, 27 + b), (28, 28.4 + b), (37, 31 + b), (44, 35.4 + b)],
              [[(23, 28 + b), (23, 38)], [(29, 29 + b), (31, 39)], [(35, 30 + b), (38, 38)], [(28, 28 + b), (31, 25 + b)], [(34, 30 + b), (37, 28 + b)]], [(27, 34 + b)])
        grub_head(a, 13, 32.6 + b, MUNCH_CHEW if b else MUNCH_FACE)
    elif f == 2:
        # 자벌레처럼 등을 접고 볼을 채운다
        bead(a, 39, 40, 4)
        bead(a, 37, 34, 5)
        bead(a, 32, 28.4, 6)
        bead(a, 25, 30, 6.6)
        nubfoot(a, 40)
        nubfoot(a, 35)
        nubfoot(a, 22)
        quilt(a, [(17, 24), (22, 19), (29, 17), (36, 19), (42, 25), (45, 33), (45, 39), (42, 37), (40, 40), (37, 36), (34, 37), (31, 33.4), (28, 36), (24, 34), (18, 37)],
              [(18, 27), (26, 22), (35, 24), (42, 35)],
              [[(24, 24), (25, 33)], [(30, 23), (32, 32)], [(35, 24), (38, 35)], [(27, 22), (27, 18)], [(35, 24), (37, 20)]], [(29, 28)])
        grub_head(a, 13.6, 33, MUNCH_PUFF, 1.4, 2)
    elif f == 3:
        # 윗몸을 세워 앞으로 쏟아 낸다
        bead(a, 44, 41, 2.8, True)
        bead(a, 40, 39.4, 4.4)
        bead(a, 34, 37.4, 6)
        bead(a, 28, 32, 6.4)
        nubfoot(a, 41)
        nubfoot(a, 35)
        nubfoot(a, 29.6)
        quilt(a, [(26, 17), (32, 19), (37, 24), (42, 31), (46, 36), (45, 39), (42, 38), (40, 41), (37, 38), (34, 40), (32, 36), (28, 37), (27, 33), (23, 31)],
              [(26, 20), (33, 26), (39, 33), (45, 37)],
              [[(29, 23), (26, 31)], [(34, 27), (30, 35)], [(38, 32), (36, 38)], [(33, 26), (36, 24)]], [(33, 33)])
        grub_head(a, 23.6, 20.6, MUNCH_SPIT, 0, 4)
    else:
        a.pose(0)
        bead(a, 43, 39, 3.2, True)
        bead(a, 38, 40, 4.6)
        bead(a, 31.6, 38, 6)
        bead(a, 25, 37, 6.6)
        for x in (38, 31, 24):
            nubfoot(a, x)
        quilt(a, [(24, 21), (29, 15), (36, 13), (43, 15), (46, 20), (45, 25), (42, 24), (41, 28), (37, 26), (35, 30), (31, 28), (28, 32), (24, 28)],
              [(25, 26), (32, 21), (44, 18)],
              [[(30, 22), (30, 28)], [(35, 20), (37, 26)], [(40, 19), (42, 24)], [(32, 21), (33, 15)], [(37, 20), (40, 15)]], [(34, 24)])
        grub_head(a, 16.4, 31, MUNCH_HURT, 0.6, 5)
    a.outline()
    if f == 3:
        juice(a)
    elif f == 4:
        for x, y in ((1, 19), (9, 10), (19, 8)):
            a.cv.grid(x, y, [".kkk.", "kwllk", "kllgk", ".kkk."], {"k": INK, "g": LEAF[3], "l": LEAF[4], "w": HEAL[3]})
    return a


# ================================================================ 배추흰나비
SILK = [STEEL[2], STEEL[3], STEEL[4], WHITE]
SILK_FAR = [STEEL[1], STEEL[2], STEEL[3]]
LINING = [PURPLE[0], PURPLE[1], PURPLE[2]]
MINT = [LEAF[3], LEAF[4], HEAL[3], HEAL[3]]  # 배추벌레가 자란 나비라 얼굴빛이 같다

# 새침한 얼굴. 눈꺼풀을 반쯤 내리깔고, 입은 도르르 만 대롱이다
PRIM = {"k": INK, "w": WHITE, "E": PURPLE[2], "p": ROSE[2], "b": DIRT[1], "B": DIRT[2], "l": LEAF[3]}
PRIM_FACE = [
    "...........",
    ".ll...llll.",
    "kkkk.kkkkkk",
    ".wkw..wkkww",
    ".wEw..wEEww",
    "..k....kkk.",
    "p......ppp.",
]
PRIM_BLINK = [
    "...........",
    "...........",
    "lll..lllll.",
    "kkk.kkkkkkk",
    ".kk..k.kk.k",
    "...........",
    "p......ppp.",
]
PRIM_KEEN = [
    "k........kk",
    "kkk....kkk.",
    ".kkk.kkkkww",
    ".wkw..wkkww",
    ".wEw..wEEww",
    "..k....kkk.",
    "p......ppp.",
]
PRIM_HURT = [
    "k.....k....",
    ".kk....kkk.",
    "...k.....kk",
    ".kk....kkk.",
    "k.....k....",
    "...........",
    "pp.....ppp.",
]
STRAW = ["..kkk.", ".kBBBk", "kBkkBk", "kBkBk.", "kBBk..", ".kk..."]
STRAW_OUT = ["....kk", "..kkBk", "kkBBk.", "kBkk..", ".k...."]


def curl(a: Big, pts: Sequence[Pt]) -> None:
    """끝이 도르르 말린 더듬이"""
    a.limb(pts, [0.7] * len(pts), [HAIR[1]])
    a.ell(*pts[-1], 1.6, 1.6, [BRASS[2], BRASS[3]], sep=INK)


def wing(a: Big, pts: Sequence[Pt], ramp: Ramp, tip: Pt, tr: float, spots: Sequence[Pt] = (), veins: Sequence[Sequence[Pt]] = (), smooth: bool = True) -> np.ndarray:
    """흰 날개. 끝은 먹물이 든 듯 검고 검은 점이 찍혔다"""
    m = a.puff(a.shape(pts, smooth, 6), ramp, 6, sep=INK, full=True, bias=0.12)
    for v in veins:
        a.line(v, ramp[-3 if len(ramp) > 3 else 0], m)
    tx, ty = a.at(*tip)
    d = np.hypot(a.xx - tx, a.yy - ty) + np.sin(a.xx * 1.7 + a.yy * 1.3) * 0.7
    paint(a, m & (d < tr), HAIR[1])
    paint(a, m & (d < tr - 1.6), HAIR[0])
    for x, y in spots:
        a.ell(x, y, 1.6, 1.6, [HAIR[0], HAIR[1]], clip=m)
    return m


def moth_head(a: Big, x: float, y: float, rows: Sequence[str], mouth: Sequence[str] = STRAW) -> None:
    # 목에 두른 솜털
    for dx, dy in ((-5, 7.6), (6, 8), (-2, 9.6), (2.4, 9.8)):
        a.limb([(x + dx * 0.7, y + 4), (x + dx, y + dy)], [2.2, 0.7], [IV[2], IV[3], WHITE], sep=IV[0], full=True)
    a.ell(x, y, 7, 6.4, MINT, sep=INK, full=True, bias=0.1)
    a.grid(x - 10, y + 1.6, mouth, PRIM)
    face(a, x - 0.4, y, rows, PRIM)


def moth_body(a: Big, neck: Pt, waist: Pt, end: Pt) -> None:
    """솜털 깃과 가는 허리, 마디 진 배"""
    pts = [neck, waist, end]
    rr = [3.2, 3.0, 1.2]
    m = a.limb(pts, rr, [HAIR[1], HAIR[2], HAIR[3]], sep=INK, full=True)
    _, t = along(a, pts, rr)
    paint(a, m & ((t * 8) % 1.0 < 0.3) & (t > 0.35), PAPER[2])


def ribbon(a: Big, x: float, y: float, sway: float = 0) -> None:
    """장옷의 붉은 고름"""
    a.limb([(x, y), (x - 1 + sway * 0.4, y + 3), (x - 1.4 + sway * 0.7, y + 6)], [0.8, 0.8, 0.9], [ROSE[1], ROSE[2]], sep=INK, full=True)
    a.limb([(x + 1, y), (x + 2.4 + sway * 0.4, y + 2), (x + 2.6 + sway * 0.7, y + 4)], [0.7, 0.7, 0.8], [ROSE[0], ROSE[1]], sep=INK, full=True)
    a.ell(x + 0.4, y, 1.7, 1.5, [ROSE[1], ROSE[2]], sep=INK, full=True)


def slim(a: Big, pts: Sequence[Pt]) -> None:
    """가는 팔다리"""
    a.limb(pts, [1.0] * len(pts), [HAIR[2], HAIR[3]], sep=INK, full=True)


def butterfly(f: int) -> Big:
    a = Big(FW, FH)
    if f in (0, 1):
        b = f
        # 먼 날개, 안감, 몸, 가까운 날개 순서. 정수리에서 두 날개가 만나 쓰개가 된다
        wing(a, [(22, 3 + b), (15, 6 + b), (10.4, 13 + b), (8, 21 + b), (6.6, 29 + b), (11, 31 + b), (15, 27 + b), (20, 14 + b)], SILK_FAR, (6, 31 + b), 5)
        a.puff(a.shape([(23, 5 + b), (15, 9 + b), (12, 16 + b), (13, 26 + b), (17, 32 + b), (26, 31 + b), (29, 16 + b), (28, 8 + b)]), LINING, 5, sep=INK, full=True, bias=-0.2)
        slim(a, [(20, 30 + b), (19, 33 + b), (16.6, 35 + b)])
        moth_body(a, (20, 21 + b), (20.4, 26 + b), (24, 33 + b))
        moth_head(a, 18.4, 14.4 + b, PRIM_BLINK if b else PRIM_FACE)
        curl(a, [(13, 9.4 + b), (9.4, 7 + b), (5, 8 + b), (4, 11 + b)])
        curl(a, [(17, 8 + b), (15, 3.6 + b), (10.6, 1.8 + b)])
        wing(a, [(21, 3 + b), (27, 2.4 + b), (33, 6 + b), (37, 13 + b), (40, 21 + b), (43, 29 + b), (41, 34 + b), (36, 33 + b), (33, 36 + b), (28, 34 + b), (25, 30 + b), (24.4, 24 + b), (26, 18 + b), (25.6, 11 + b), (23, 7 + b)],
             SILK, (43.4, 34.6 + b), 6.4, [(33, 24 + b), (31, 31 + b)],
             [[(28, 12 + b), (30, 20 + b), (29, 33 + b)], [(30, 8 + b), (35, 19 + b), (37, 32 + b)]])
        ribbon(a, 20.4, 22 + b)
        slim(a, [(25, 23 + b), (22.4, 25 + b), (19, 23 + b)])
    elif f == 2:
        # 날개를 등 뒤로 바짝 접어 올려 바람을 모은다
        wing(a, [(26, 22), (22, 13), (22, 5), (26, 2), (31, 6), (33, 14), (31, 22)], SILK_FAR, (25, 2), 5)
        slim(a, [(22, 30), (24, 34), (28, 35)])
        moth_body(a, (21, 24), (25, 29), (32, 32))
        wing(a, [(26, 24), (27, 14), (32, 6), (40, 2.6), (44, 5), (43, 12), (39, 18), (42, 21), (42, 27), (37, 29), (31, 27)],
             SILK, (44, 3), 6.4, [(36, 14), (37, 23)], [[(28, 23), (40, 8)], [(29, 24), (40, 19)], [(29, 25), (40, 25)]])
        moth_head(a, 16.6, 19.4, PRIM_KEEN)
        curl(a, [(13, 14), (8.4, 11), (4.6, 13), (5.6, 16)])
        curl(a, [(17.6, 13), (15.4, 8), (11, 7)])
        slim(a, [(22, 26), (17, 29), (13, 27)])
        ribbon(a, 20, 26.4, 4)
    elif f == 3:
        # 네 날개를 활짝 펴서 친다
        wing(a, [(27, 18), (21, 10), (13, 4), (6, 2.6), (3, 6), (5, 13), (11, 19), (19, 23)], SILK, (3, 3), 6.4, [(13, 13)], [[(26, 19), (7, 6)], [(25, 20), (10, 14)]])
        wing(a, [(25, 22), (17, 21), (10, 24), (8, 30), (13, 35), (20, 33), (25, 28)], SILK, (7, 30), 3.6, [(16, 28)], [[(24, 23), (12, 30)]])
        wing(a, [(30, 18), (33, 9), (38, 3), (44, 2.4), (46, 7), (44, 14), (40, 20), (33, 23)], SILK_FAR, (46, 3), 6, [(39, 13)])
        wing(a, [(32, 22), (39, 22), (44, 26), (43, 32), (37, 34), (32, 29)], SILK_FAR, (44, 30), 3.6)
        slim(a, [(30, 32), (33, 35), (37, 35)])
        moth_body(a, (28, 21), (29, 27), (32, 35))
        moth_head(a, 26, 15, PRIM_KEEN, STRAW_OUT)
        curl(a, [(23, 9), (19, 5), (20, 1.8)])
        curl(a, [(28, 8.6), (29, 4), (33, 2.6)])
        ribbon(a, 27, 22.6, 4)
    else:
        # 쓰개가 벗겨지고 날개가 구겨진다
        wing(a, [(25, 19), (20, 13), (12, 12), (7, 16), (10, 19), (7, 22), (12, 26), (20, 26)], SILK_FAR, (6, 18), 4.4)
        slim(a, [(28, 32), (27, 36), (24, 36.6)])
        moth_body(a, (28, 21), (28, 26), (31, 34))
        wing(a, [(30, 19), (35, 13), (42, 12), (46, 16), (43, 19), (46, 23), (42, 26), (44, 31), (39, 34), (35, 30), (31, 27)], SILK, (46, 14), 4.6, [(38, 22), (38, 29)], [[(31, 21), (42, 16)], [(32, 23), (42, 23)], [(32, 25), (41, 31)]])
        moth_head(a, 27, 13.6, PRIM_HURT)
        curl(a, [(24, 8), (19, 7), (16, 10)])
        curl(a, [(29, 7.6), (32, 3), (36, 5), (35, 8)])
        ribbon(a, 28, 22, -4)
    a.outline()
    if f == 3:
        dust(a, [(3, 22, 1), (6, 38, 1), (2, 33, 0), (13, 40, 0), (19, 37, 1), (2, 16, 0), (22, 41, 0), (9, 43, 0)])
    elif f == 4:
        dust(a, [(12, 6, 0), (17, 32, 0), (41, 6, 0)])
    return a


def dust(a: Big, pts: Sequence[tuple[int, int, int]]) -> None:
    """날개에서 떨어진 반짝이는 가루"""
    for x, y, big in pts:
        g = [".k.", "kyk", ".k."] if not big else ["..k..", ".kyk.", "kywyk", ".kyk.", "..k.."]
        a.cv.grid(x - len(g) // 2, y - len(g) // 2, g, {"k": INK, "y": BRASS[3], "w": WHITE})


# ================================================================ 달팽이
SLUG = [ROCK[4], ROCK[5], IV[2], IV[3]]
SLUG_FAR = [ROCK[3], ROCK[4], ROCK[5]]
THATCH = [DIRT[1], DIRT[3], DIRT[4], DIRT[5]]
MUD = [DIRT[1], DIRT[2], DIRT[3]]

HOMEY = {"k": INK, "w": WHITE, "p": ROSE[2], "r": ROSE[1], "m": RED[0], "t": ROSE[1], "s": PAPER[1]}
HOMEY_FACE = ["...........", "pp......pp.", "...k..k....", "....kk....."]
HOMEY_EFFORT = ["...........", "rp......pr.", "..kkkkkk...", "..kwkwkk...", "...kkkk...."]
HOMEY_SHOUT = ["..kkkkk....", "p.kmmmk..pp", "..kmttk....", "...kkk....."]


def hut(a: Big, x: float, y: float, ang: float = 0, squash: float = 0, door: str = "shut") -> None:
    """껍데기 초가집. (x, y)는 바닥 가운데. 지붕의 새끼줄이 달팽이 무늬로 감긴다"""
    a.pose(ang, (0, 0), (x, y))
    s = squash
    # 굴뚝
    a.limb([(9.4, -17 + s), (9.6, -26 + s)], [2.4, 2.2], [ROCK[1], ROCK[3], ROCK[4]], sep=INK, full=True)
    a.line([(7, -26 + s), (12, -26 + s)], ROCK[5])
    a.line([(8, -21.6 + s), (11, -21.6 + s)], ROCK[1])
    # 흙벽
    m = a.puff(a.shape([(-12, -13 + s), (12.4, -13 + s), (12, -2), (10, 0.4), (-10, 0.4), (-12, -2)], False), MUD, 6, sep=INK, full=True, bias=0.1)
    for p in ((-10, -10), (10, -9), (9, -3), (-10, -3)):
        a.line([p, (p[0] + 1, p[1])], DIRT[1], m)
    # 널문
    if door == "shut":
        a.poly([(-7, -10 + s), (-1, -10 + s), (-1, 0), (-7, 0)], DIRT[1], sep=INK, full=True)
        a.line([(-7, -10 + s), (-7, 0)], DIRT[3])
        a.line([(-4, -10 + s), (-4, 0)], DIRT[0])
        a.px([(-2, -5)], BRASS[3])
    else:
        a.poly([(-9, -11 + s), (1, -11 + s), (1, 0), (-9, 0)], INK, sep=DIRT[4], full=True)
    # 창호지 창
    if abs(ang) < 20:
        # 조금 기운 집은 창을 곧게 찍는다. 돌리면 창살이 뭉개진다
        a.grid(3, -10 + s, ["kkkkkkk", "kwwdwwk", "kwwdwwk", "kdddddk", "kwwdwwk", "kkkkkkk"], {"k": INK, "w": PAPER[3], "d": DIRT[2]})
    else:
        a.poly([(3, -9 + s), (8, -9 + s), (8, -5), (3, -5)], PAPER[3], sep=INK, full=True)
        a.line([(5.4, -9 + s), (5.4, -5)], DIRT[2])
        a.line([(3, -7), (8, -7)], DIRT[2])
    # 볏짚 지붕
    r = a.puff(
        a.shape([(-16.4, -10.6 + s), (-15, -16 + s), (-9, -22.4 + s), (0, -25 + s), (9, -22 + s), (15, -16 + s), (17, -10 + s), (13, -11.4 + s), (9, -9.6 + s), (4, -11.4 + s), (-1, -9.6 + s), (-6, -11.4 + s), (-11, -9.4 + s)]),
        THATCH, 9, sep=INK, full=True, bias=0.06)
    for i in range(-14, 16, 3):
        a.line([(i, -11 + s), (i * 0.93, -13.4 + s)], THATCH[0] if i % 2 else THATCH[1], r)
    # 소용돌이로 감은 새끼줄
    turns = [(math.cos(t) * q, -16.6 + s - math.sin(t) * q * 0.72) for t, q in ((k * 0.42, 1.0 + k * 0.43) for k in range(27))]
    a.tone(a.wedge([(px, py + 1) for px, py in turns], 0.6, 0.6) & r, THATCH, -1)
    paint(a, a.wedge(turns, 0.6, 0.6) & r, DIRT[0])
    a.pose()


def smoke(a: Big, pts: Sequence[tuple[float, float, float]]) -> None:
    for x, y, r in pts:
        a.ell(x, y, r, r, [STEEL[2], STEEL[3], STEEL[4]], sep=INK, full=True)


def snail_foot(a: Big, pts: Sequence[Pt], rr: Sequence[float]) -> None:
    """땅을 기는 배"""
    m = a.limb(pts, rr, SLUG, sep=INK, full=True, clip=a.yy < 45)
    paint(a, m & (a.yy == 44), SLUG[0])
    paint(a, m & (a.yy == 43) & (a.xx % 4 == 1), SLUG[1])


def snail_head(a: Big, x: float, y: float, rows: Sequence[str], eyes: Sequence[Pt], look: str = "open") -> None:
    """뭉툭한 머리와 눈자루"""
    for (ex, ey), dx, c in zip(eyes, (-2.6, 3), (SLUG_FAR, SLUG)):
        a.limb([(x + dx, y - 3), (x + (dx + ex) / 2 + 0.4, y + ey * 0.55), (x + ex, y + ey)], [1.7, 1.3, 1.3], c, sep=INK, full=True)
    a.ell(x, y, 6.6, 5.8, SLUG, sep=INK, full=True, bias=0.12)
    face(a, x - 0.6, y + 1.4, rows, HOMEY)
    for ex, ey in eyes:
        a.ell(x + ex, y + ey, 3.1, 3.1, [IV[2], WHITE, WHITE], sep=INK, full=True)
        cx, cy = a.ip(x + ex, y + ey)
        if look == "keen":
            # 안쪽으로 내려온 짚빛 눈썹
            a.cv.grid(cx - 2, cy, ["kk", "kk", "kk"], HOMEY)
            d = 1.5 if ex < eyes[1][0] else -1.5
            a.limb([(x + ex - 3, y + ey - 2.4 - d), (x + ex + 3, y + ey - 2.4 + d)], [1.1, 1.1], [DIRT[1], DIRT[2]], sep=INK, full=True)
        else:
            a.cv.grid(cx - 2, cy - 1, ["kk", "kk", "kk"], HOMEY)


def snail(f: int) -> Big:
    a = Big(FW, FH)
    if f in (0, 1):
        b = f
        snail_foot(a, [(8, 42), (24, 41.4), (38, 42), (45, 43.6)], [2.8, 4, 3, 0.8])
        a.limb([(20, 40), (13, 38), (10.4, 32 + b)], [5, 5, 4.6], SLUG, sep=INK, full=True, clip=a.yy < 45)
        smoke(a, [(40.5 + b, 9.5 - b, 1.6), (43.5, 4.5 + b, 2.6)])
        hut(a, 29, 39 + b * 0.0, 0, b)
        snail_head(a, 9.6, 29.4 + b, HOMEY_FACE, [(-4, -14 + b), (4.6, -15 + b)])
    elif f == 2:
        # 몸을 말아 넣고 집을 뒤로 젖힌다
        snail_foot(a, [(14, 42), (26, 41.4), (38, 42), (44, 43.6)], [2.8, 4, 3, 0.8])
        smoke(a, [(40.6, 9, 1.8), (44, 4.6, 2.2)])
        hut(a, 27.6, 39.4, 8)
        a.limb([(20, 40), (15, 38), (12, 35)], [4.6, 4.8, 4.6], SLUG, sep=INK, full=True, clip=a.yy < 45)
        snail_head(a, 10.4, 34.6, HOMEY_EFFORT, [(-4.4, -10), (4.6, -11.4)], "keen")
    elif f == 3:
        # 집째로 고꾸라지듯 들이받는다
        snail_foot(a, [(16, 42.4), (28, 41.6), (38, 42), (45, 43.6)], [2.4, 4.2, 3.4, 0.8])
        a.limb([(36, 40), (32, 34), (28, 30)], [5, 5, 5], SLUG, sep=INK, full=True, clip=a.yy < 45)
        snail_head(a, 35, 24, HOMEY_SHOUT, [(-0.6, -14), (7.4, -12)], "keen")
        hut(a, 24, 36, -52)
    else:
        # 문 안으로 쏙 숨고 눈만 남는다
        snail_foot(a, [(14, 43), (26, 42), (38, 43)], [1.6, 3, 1.6])
        hut(a, 27, 41, -5, 0, "open")
        for ex, ey in ((20.6, 33.4), (24.8, 36)):
            a.ell(ex, ey, 2.4, 2.4, [IV[2], WHITE])
            a.px([(ex - 1, ey), (ex, ey)], INK)
    a.outline()
    return a


# ================================================================ 무당벌레
SHELLAC = [RED[0], RED[1], RED[2], RED[3]]
JET = [INK, HAIR[0], HAIR[1], HAIR[2]]
SOCK = [IV[1], IV[2], IV[3]]

SEER = {"k": INK, "w": WHITE, "v": IV[2], "r": RED[2], "R": RED[1], "b": HAIR[1], "p": ROSE[2], "t": ROSE[1]}
# 분칠한 얼굴에 연지 곤지. 검은 머리의 흰 무늬가 분칠이 된다
SEER_FACE = [
    ".vwwwwwwwv..",
    "vwwwwrwwwwv.",
    "wkkwwwwkkkwv",
    "wwkkwwkkwwwv",
    "wkkwwwwkkwwv",
    "wkkwwwwkkwwv",
    "rrwwwwwwrrwv",
    ".rwRRRwwrrv.",
    "..vwRwwwvv..",
]
SEER_CHANT = [
    ".vwwwwwwwv..",
    "vwwwwrwwwwv.",
    "wwwwwwwwwwwv",
    "wkkkwwkkkkwv",
    "kwwwkkwwwwkv",
    "wwwwwwwwwwwv",
    "rrwRRRwwrrwv",
    ".rwRkRwwrrv.",
    "..vwRwwwvv..",
]
SEER_ROAR = [
    ".vwwwwwwwv..",
    "vkwwwrwwwkv.",
    "wkkkwwkkkwwv",
    "wwkkkkkkwwwv",
    "wwkkwwkkwwwv",
    "wwwwwwwwwwwv",
    "rrRRRRRwrrwv",
    ".rRkttRwrrv.",
    "..vRRRwwvv..",
]
SEER_HURT = [
    ".vwwwwwwwv..",
    "vwwwwrwwwwv.",
    "wkwkwwwkwkwv",
    "wwkwwwwwkwwv",
    "wkwkwwwkwkwv",
    "wwwwwwwwwwwv",
    "rrwkkkkwrrwv",
    ".rkwkwkkrrv.",
    "..vwwwwwvv..",
]


def red_gat(a: Big, x: float, y: float, rot: float = 0) -> None:
    """붉은 갓과 꼭대기의 깃털. (x, y)는 양태 가운데"""
    a.pose(rot, (x, y))
    a.limb([(x + 1, y - 9), (x + 5, y - 10.6), (x + 9, y - 8)], [0.8, 1.2, 1.4], [TEAL[1], TEAL[2], TEAL[3]], sep=INK, full=True)
    a.px([(x + 9, y - 8)], BLUE[1])
    a.ell(x, y, 13.4, 2.3, [RED[0], RED[1], RED[2]], sep=INK, full=True, bias=0.1)
    a.line([(x - 11, y - 1), (x - 6, y - 1.6)], RED[3])
    m = a.puff(a.shape([(x - 5, y - 0.4), (x - 4, y - 9), (x + 4, y - 9), (x + 5, y - 0.4)], False), SHELLAC, 4, sep=INK, full=True)
    a.line([(x - 5, y - 2.6), (x + 5, y - 2.6)], BRASS[2], m)
    a.grid(x - 1, y - 11, [".kk.", "kyYk", "kYYk"], {"k": INK, "y": BRASS[3], "Y": BRASS[2]})
    a.pose()


def fan(a: Big, x: float, y: float, deg: float, r: float = 13, spread: float = 124) -> None:
    """무당부채. (x, y)는 사북, deg는 펼친 쪽(위가 90, 왼쪽이 180)"""
    px, py = a.at(x, y)
    dx, dy = a.xx - px, py - a.yy
    ang = (np.degrees(np.arctan2(dy, dx)) - deg + 180) % 360 - 180
    d = np.hypot(dx, dy)
    k = (ang + spread / 2) / spread * 7
    m = (d <= r - 0.7 * (np.abs(k % 1 - 0.5) < 0.18)) & (np.abs(ang) <= spread / 2) & (d > 1)
    a._sep(m, INK, True)
    leaf = m & (d > r * 0.42)
    paint(a, m, DIRT[2])
    paint(a, m & ~leaf & (k % 1 > 0.5), DIRT[4])
    paint(a, leaf, PAPER[3])
    paint(a, leaf & (k % 1 > 0.62), PAPER[2])
    # 해와 푸른 물결, 색동 테
    paint(a, leaf & (d > r * 0.84), BLUE[3])
    paint(a, leaf & (d > r * 0.84) & (k % 2 > 1), BRASS[2])
    sx, sy = px + math.cos(math.radians(deg)) * r * 0.62, py - math.sin(math.radians(deg)) * r * 0.62
    paint(a, leaf & (np.hypot(a.xx - sx, a.yy - sy) < r * 0.19), RED[2])


def bells(a: Big, x: float, y: float, deg: float, shake: float = 0) -> None:
    """칠성 방울. (x, y)는 쥔 곳, deg는 자루가 뻗는 쪽"""
    t = math.radians(deg)
    ux, uy = math.cos(t), -math.sin(t)
    # 오색 끈
    for i, c in enumerate((BLUE[3], BRASS[2], RED[2])):
        a.limb([(x - ux * 2, y - uy * 2), (x - ux * 4 + i * 2 - 2 + shake, y - uy * 3 + 4), (x - 3 + i * 2.4 + shake * 1.8, y + 9 - abs(i - 1))], [0.7] * 3, [c], sep=INK, full=True)
    ex, ey = x + ux * 7, y + uy * 7
    a.limb([(x - ux * 2, y - uy * 2), (ex, ey)], [1.1, 1.1], [LACQ[2], LACQ[4]], sep=INK, full=True)
    for i, (r, s) in enumerate(((0, 0), (3.4, -3.4), (3.4, 3.4), (1.8, 0))):
        bx, by = ex + ux * r - uy * s, ey + uy * r + ux * s
        a.ell(bx, by, 2.2, 2.2, [BRASS[1], BRASS[2], BRASS[3]], sep=INK, full=True)
        a.px([(bx, by + 1)], INK)


def stick(a: Big, pts: Sequence[Pt]) -> None:
    """검고 가는 팔. 색동 끝동을 달았다"""
    a.limb(pts, [1.7] * len(pts), JET[1:], sep=INK, full=True)
    (x0, y0), (x1, y1) = pts[-2], pts[-1]
    n = math.hypot(x1 - x0, y1 - y0) or 1
    ux, uy = (x1 - x0) / n, (y1 - y0) / n
    for k, c in ((0.2, BLUE[3]), (1.6, BRASS[3]), (3.0, WHITE)):
        cx, cy = x1 - ux * k, y1 - uy * k
        a.line([(cx - uy * 1.6, cy + ux * 1.6), (cx + uy * 1.6, cy - ux * 1.6)], c)
    a.ell(x1 + ux * 1.4, y1 + uy * 1.4, 1.7, 1.7, JET[1:], sep=INK, full=True)


def sock(a: Big, hip: Pt, x: float, y: float = 42.8) -> None:
    """검은 다리와 흰 버선"""
    a.limb([hip, (x + 1, y - 2)], [1.6, 1.4], JET[1:], sep=INK, full=True)
    a.limb([(x + 1.2, y - 0.4), (x - 1.4, y), (x - 3.4, y - 0.8)], [1.9, 1.7, 0.7], SOCK, sep=INK, full=True)


BACK = ((2, -4.4, 2.2), (8.4, -1.6, 2.2), (3, 3.6, 2.4), (9, 6, 1.9))
SIDE = ((0.4, -3.6, 1.7), (2.6, 4.8, 2.3), (8.8, 5.6, 1.9))  # 팔이 등을 가리는 칸에서 보이는 자리의 점


def dome(a: Big, x: float, y: float, ang: float = 0, flare: float = 0, spots: Sequence[tuple[float, float, float]] = BACK) -> None:
    """붉은 겉날개를 쾌자처럼 걸친 둥근 몸. flare는 겉날개가 벌어진 정도"""
    a.pose(ang, (x, y))
    if flare:
        a.limb([(x + 4, y), (x + 13, y + 5), (x + 17, y + 11)], [3, 3.6, 1.4], [STEEL[2], STEEL[3], STEEL[4]], sep=INK, full=True)
    a.ell(x - 2.4, y + 1.4, 8.4, 9.4, JET, sep=INK, full=True)
    for i in (2, 5, 8):
        a.line([(x - 10, y + i), (x - 5, y + i + 1)], HAIR[2])
    m = a.puff(a.shape([(x - 4, y - 9), (x + 4, y - 10), (x + 11 + flare, y - 4), (x + 12.4 + flare, y + 4), (x + 8 + flare, y + 11), (x + 2, y + 10.6), (x - 2.4, y + 5), (x - 3.6, y - 2)]), SHELLAC, 8, sep=INK, full=True, bias=0.05)
    for dx, dy, r in spots:
        a.ell(x + dx, y + dy, r, r, JET[:3], clip=m)
    a.pose()


def seer_head(a: Big, x: float, y: float, rows: Sequence[str], hat: float = 0, off: Pt = (0, 0), feeler: Pt = (-10, -11.4)) -> None:
    # 갓 위로 솟은 더듬이
    tip = (x + feeler[0], y + feeler[1])
    a.limb([(x - 5, y - 6), (x - 7, y - 10.4), tip], [0.8] * 3, [HAIR[2]], sep=INK, full=True)
    a.ell(*tip, 1.5, 1.5, [HAIR[1], HAIR[3]], sep=INK, full=True)
    a.ell(x + 0.6, y, 7.6, 6.8, JET, sep=INK, full=True)
    face(a, x - 0.6, y + 1.4, rows, SEER)
    # 갓끈에 꿴 구슬
    for i, c in enumerate((BRASS[3], RED[2], BLUE[4], BRASS[3], RED[2], BLUE[4])):
        a.px([(x + 7 - i * 0.2, y - 2 + i * 1.6)], c)
    red_gat(a, x + 0.4 + off[0], y - 5.4 + off[1], hat)


def ladybug(f: int) -> Big:
    a = Big(FW, FH)
    if f in (0, 1):
        b = f
        stick(a, [(16, 27 + b), (11, 30 + b), (8, 27 + b)])
        bells(a, 7.4, 26 + b, 100)
        sock(a, (26, 37), 28)
        sock(a, (20, 37), 19)
        dome(a, 23, 30 + b, spots=SIDE)
        seer_head(a, 18.4, 18.4 + b, SEER_FACE)
        fan(a, 35, 31 + b, 72, 11.6)
        stick(a, [(27, 27 + b), (31, 32 + b), (35, 31 + b)])
    elif f == 2:
        # 방울을 높이 들어 흔들며 한 발을 든다
        stick(a, [(17, 26), (11, 23), (9, 17)])
        bells(a, 9.6, 15.6, 108, 3)
        sock(a, (27, 37), 29)
        sock(a, (21, 36), 16, 39.6)
        dome(a, 25, 29.4, spots=SIDE)
        seer_head(a, 23, 18.4, SEER_CHANT, 3, feeler=(-7.4, -13.4))
        fan(a, 36.4, 32, 52, 9.8, 100)
        stick(a, [(29, 27), (33, 32), (35.4, 32)])
        a.outline()
        for x, y in ((2, 20), (15, 23), (4, 26)):
            a.cv.grid(x - 1, y - 1, [".k.", "kyk", ".k."], {"y": BRASS[3], "k": INK})
        return a
    elif f == 3:
        stick(a, [(33, 27), (37, 24), (39, 20)])
        bells(a, 39.4, 19, 84, 1)
        sock(a, (33, 37), 38)
        sock(a, (27, 37), 20)
        dome(a, 30.6, 30, -10)
        seer_head(a, 25.6, 18.6, SEER_ROAR, -6)
        fan(a, 15, 31.4, 172, 13, 130)
        stick(a, [(32, 28), (24, 32), (17, 31.6)])
    else:
        stick(a, [(22, 27), (16, 28), (12, 25)])
        bells(a, 10.4, 24, 118, -1)
        sock(a, (30, 37), 32)
        sock(a, (24, 36), 18, 41)
        dome(a, 27, 30, 8)
        fan(a, 37, 22, 40, 9.6, 100)
        stick(a, [(31, 27), (36, 28), (36.6, 23)])
        seer_head(a, 24, 20, SEER_HURT, 24, (4, -2.4))
    a.outline()
    return a


# ================================================================ 왕달팽이
BW, BH = 128, 112
FLOOR = 109  # 바닥 외곽선. boss_kit의 GROUND와 같다
FLESH = [SKIN[0], SKIN[1], SKIN[2], SKIN[3], GLOW]
FLESH_FAR = [SKIN[0], SKIN[1], SKIN[1], SKIN[2]]
TILE = [NIGHT[1], NIGHT[2], NIGHT[3], NIGHT[4]]
BEARD = [IV[1], IV[2], IV[3], WHITE]
SLIME = [TEAL[1], TEAL[2], TEAL[3], WHITE]


def roof(a: Big, eave: float, top: float, w: float, t: float, seed: int, broken: int = 0) -> None:
    """팔작지붕 한 층. eave와 top은 처마와 꼭대기의 높이, w와 t는 그 반폭. broken이면 군데군데 기와가 빠졌다"""
    def side(u: float) -> Pt:
        return (t + (w - t) * u, top + (eave - 4 - top) * (1 - (1 - u) ** 1.7))

    def lip(k: float) -> Pt:
        # 처마선. 양끝이 들린다
        return (w * k, eave + 1.6 - 5.6 * abs(k) ** 2.6)

    us = np.linspace(0, 1, 9)
    ks = np.linspace(1, -1, 25)
    m = a.shape([(-side(u)[0], side(u)[1]) for u in us[::-1]] + [side(u) for u in us] + [lip(k) for k in ks], False)
    a.puff(m, TILE, 8, sep=INK, full=True, bias=-0.02)
    # 기왓골. 꼭대기에서 모여 처마로 퍼진다
    n = max(3, round(w / 4.4))
    for i in range(-n, n + 1):
        k = i / (n + 0.4)
        x1, y1 = lip(k)
        xm = (t * k * 1.02 + x1) / 2 - (x1 - t * k) * 0.1
        row = a.wedge([(t * k, top), (xm, (top + y1) / 2 + 0.6), (x1, y1)], 0.55, 0.55) & m
        a.tone(row, TILE, -1)
        a.tone(np.roll(row, 1, 1) & m & ~row, TILE, 1)
    # 처마 끝의 막새와 그 밑의 단청
    for i in range(-2 * n, 2 * n + 1):
        x, y = lip(i / (2 * n + 0.6))
        a.px([(x, y)], STEEL[3] if i % 2 == 0 else STEEL[0])
        if i % 2 == 0:
            a.px([(x, y - 1)], STEEL[4] if i < 0 else STEEL[3])
    rng = np.random.default_rng(seed)
    for _ in range(broken):
        k, v = rng.uniform(-0.7, 0.7), rng.uniform(0.3, 0.8)
        x, y = (t + (w - t) * v) * k, top + (eave - top) * v
        a.poly([(x - 3, y - 1), (x + 1, y - 2), (x + 3, y + 1), (x - 1, y + 2)], DIRT[0])
        a.line([(x - 2, y), (x + 2, y)], DIRT[2])
    # 추녀마루와 용마루
    for sx in (1, -1):
        hip = a.wedge([(sx * side(u)[0], side(u)[1]) for u in us[1::2]] + [(sx * (w + 0.6), eave - 5.4)], 1.5, 1.2)
        a._sep(hip, INK, True)
        paint(a, hip, STEEL[2] if sx > 0 else STEEL[3])
        a.ell(sx * (w - 0.4), eave - 5.2, 1.7, 1.7, [STEEL[1], STEEL[3], STEEL[4]], sep=INK, full=True)
    a.limb([(-t - 1.4, top - 0.6), (0, top), (t + 1.4, top - 0.6)], [1.7, 1.5, 1.7], [STEEL[1], STEEL[2], STEEL[3], STEEL[4]], sep=INK, full=True)


def storey(a: Big, low: float, high: float, w: float, posts: Sequence[float], rail: bool = True) -> np.ndarray:
    """한 층의 벽. 붉은 기둥 사이에 세살창을 끼우고 위에는 단청 띠, 아래에는 난간을 두른다"""
    m = a.shape([(-w, high), (w, high), (w, low), (-w, low)], False)
    a._sep(m, INK, True)
    paint(a, m, TEAL[1])
    for x in np.arange(-w + 1, w, 3):
        a.line([(x, high), (x, low)], TEAL[0], m)
    for y in np.arange(high + 5, low, 4):
        a.line([(-w, y), (w, y)], TEAL[2], m)
    # 처마 밑 그늘과 단청
    a.poly([(-w, high), (w, high), (w, high + 2), (-w, high + 2)], TEAL[0])
    for i, x in enumerate(np.arange(-w + 1, w, 2)):
        a.px([(x, high + 2)], (BRASS[2], RED[2], TEAL[3])[i % 3])
    for x in posts:
        a.limb([(x, high + 1), (x, low)], [1.7, 1.7], [LACQ[1], LACQ[2], LACQ[3], LACQ[4]], sep=INK, full=True, clip=m)
    if rail:
        a.line([(-w - 1, low - 3), (w + 1, low - 3)], LACQ[4])
        a.line([(-w - 1, low), (w + 1, low)], LACQ[3])
        for x in np.arange(-w, w + 1, 3):
            a.px([(x, low - 1), (x, low - 2)], LACQ[2])
    return m


def tower(a: Big, x: float, y: float, ang: float = 0, broken: int = 0) -> None:
    """껍데기 노릇을 하는 삼층 누각. (x, y)는 바닥 가운데"""
    a.pose(ang, (0, 0), (x, y))
    # 돌 기단
    m = a.puff(a.shape([(-29, -6), (29, -6), (27, 1), (-27, 1)], False), ROCK[1:], 4, sep=INK, full=True, bias=0.1)
    for i in range(-24, 28, 8):
        a.line([(i, -5), (i - 1, 0)], ROCK[1], m)
    storey(a, -6, -29, 25, (-23, -11.6, 11.6, 23), False)
    # 달팽이 무늬를 새긴 둥근 문
    a.ell(0, -15.4, 9.8, 9.6, [LACQ[2], LACQ[3], LACQ[4]], sep=INK, full=True)
    a.ell(0, -15.4, 8, 7.8, [INK])
    turns = [(math.cos(t) * q, -15.4 - math.sin(t) * q) for t, q in ((k * 0.45, 0.6 + k * 0.29) for k in range(24))]
    paint(a, a.wedge(turns, 0.8, 0.8), BRASS[2])
    paint(a, a.wedge(turns[14:20], 0.7, 0.7), BRASS[3])
    roof(a, -29, -41, 38, 21, 1, broken)
    storey(a, -41, -53, 17, (-15.4, -5.4, 5.4, 15.4))
    roof(a, -52, -62, 28, 14, 2, broken)
    storey(a, -62, -71, 10.6, (-9.4, 0, 9.4))
    roof(a, -70, -82, 20, 4, 3, broken // 2)
    # 꼭대기의 놋쇠 달팽이집
    a.ell(0, -87, 4.4, 4, [BRASS[0], BRASS[1], BRASS[2], BRASS[3]], sep=INK, full=True, bias=0.1)
    a.grid(-2, -89, [".kk.", "k..k", "k.kk", "k..."], {"k": BRASS[0]})
    a.pose()


def foot(a: Big, pts: Sequence[Pt], rr: Sequence[float], spots: Sequence[Pt] = ()) -> np.ndarray:
    """바닥을 기는 넓은 배. 밑단은 물결친다"""
    m = a.limb(pts, rr, FLESH, sep=INK, full=True, clip=a.yy < FLOOR, bias=-0.08)
    low = m & (a.yy >= FLOOR - 3)
    paint(a, low, SKIN[2])
    paint(a, low & ((a.xx + (a.yy - FLOOR)) % 7 < 2), SKIN[0])
    paint(a, m & (a.yy == FLOOR - 4), SKIN[0])
    for x, y in spots:
        a.tone(a.wedge([(x, y), (x + 3, y - 0.6)], 1.2, 0.9) & m, FLESH, -1)
    return m


def neck(a: Big, pts: Sequence[Pt], rr: Sequence[float]) -> None:
    m = a.limb(pts, rr, FLESH, sep=SKIN[0], full=True, clip=a.yy < FLOOR - 4)
    # 목주름
    _, t = along(a, pts, rr)
    a.tone(m & (((t * 6) % 1.0) < 0.2) & (t > 0.2) & (t < 0.86), FLESH, -1)


def wisps(a: Big, items: Sequence[tuple[Pt, Pt, Pt, float]]) -> None:
    """흰 수염 가닥"""
    for r, c, t, w in items:
        a.limb([r, c, t], [w, w * 0.9, 0.5], BEARD, sep=IV[0], full=True, bias=0.05, clip=a.yy < FLOOR)


def eyeball(a: Big, x: float, y: float, look: Pt, lid: float, brow: float, mood: str) -> None:
    """눈자루 끝의 큰 눈. lid는 눈꺼풀이 덮은 높이, brow는 흰 눈썹이 기운 정도(+면 성난 눈)"""
    m = a.ell(x, y, 6.8, 6.6, [IV[1], IV[3], WHITE, WHITE], sep=INK, full=True, bias=0.2)
    cx, cy = a.ip(x + look[0], y + look[1])
    if mood == "dizzy":
        a.cv.grid(cx - 3, cy - 3, ["kk...kk", ".kk.kk.", "..kkk..", "..kkk..", ".kk.kk.", "kk...kk"], {"k": INK})
    else:
        a.cv.grid(cx - 2, cy - 2, [".kkk", "kwkk", "kkkk", "kkkk", ".kkk"], {"k": INK, "w": WHITE})
        cover = m & (a.yy < y - 6.6 + lid + (a.xx - x) * brow * 0.5)
        paint(a, cover, SKIN[2])
        edge = np.roll(cover, 1, 0) & m & ~cover
        paint(a, edge, INK)
        paint(a, cover & (a.xx < x - 1) & (a.yy < y - 3), SKIN[3])
    a.limb([(x - 5.4, y - 7 - brow * 2.4), (x, y - 8.6), (x + 6, y - 7 + brow * 2.4)], [1.4, 2.2, 1.0], BEARD[1:], sep=INK, full=True, bias=0.1)


def crown(a: Big, x: float, y: float, rot: float = 0) -> None:
    """두 눈자루 사이에 얹은 작은 금관"""
    a.pose(rot, (x, y))
    B = [BRASS[1], BRASS[2], BRASS[3]]
    for dx, h in ((-3.4, 5), (3.4, 5), (0, 7.4)):
        a.limb([(x + dx, y), (x + dx * 1.3, y - h)], [1.5, 0.9], B, sep=INK, full=True)
        a.px([(x + dx * 1.3, y - h)], RED[2])
    a.limb([(x - 4.6, y + 0.6), (x, y + 1.4), (x + 4.6, y + 0.6)], [1.6, 1.7, 1.6], B, sep=INK, full=True)
    a.px([(x, y + 1)], RED[2])
    a.pose()


MOUTHS = {
    "shut": ["kk......kk", ".kkkkkkkk."],
    "roar": [".kkkkkkkk.", "kmmmmmmmmk", "kmmmmmmmmk", "kmmttttmmk", "kmttttttmk", ".kttttttk.", "..kkkkkk.."],
    "blow": ["..kkkk..", ".kmmmmk.", "kmmmmmmk", "kmmmmmmk", ".kmmmmk.", "..kkkk.."],
    "wail": ["..kkkkkk..", ".kmmmmmmk.", "kmmmmmmmmk", "kmttttttmk", "kkkkkkkkkk"],
    "wavy": [".kk..kk..k", "k..kk..kk."],
}


def king_head(
    a: Big, x: float, y: float, eyes: Sequence[Pt], look: Pt = (-1.6, 0.6), lid: float = 4, brow: float = 0, mood: str = "", mouth: str = "shut",
    sway: float = 0, blush: bool = False, hat: float | None = 0,
) -> None:
    """(x, y)는 얼굴 가운데, eyes는 거기서 잰 두 눈의 자리(왼쪽이 먼 눈), sway는 수염이 쏠린 정도"""
    for (ex, ey), dx, c in zip(eyes, (-5, 6), (FLESH_FAR, FLESH)):
        a.limb([(x + dx, y - 6), (x + dx + (ex - dx) * 0.3, y - 8 + (ey + 8) * 0.5), (x + ex, y + ey)], [3.6, 2.6, 2.6], c, sep=INK, full=True)
    a.ell(x + 1, y - 1, 13, 11, FLESH, sep=INK, full=True, bias=0.05)
    a.ell(x - 4.4, y + 3, 9.6, 7.6, FLESH, bias=0.16)
    if hat is not None:
        crown(a, x + 0.6, y - 11, hat)
    rows = MOUTHS[mouth]
    # 턱수염은 입 아래에서 길게 늘어진다
    d = len(rows)
    wisps(a, [
        ((x + 5, y + 8 + d * 0.4), (x + 8 + sway * 0.4, y + 14 + d), (x + 6 + sway, y + 21 + d), 3),
        ((x - 10, y + 8 + d * 0.4), (x - 12 + sway * 0.4, y + 14 + d), (x - 10 + sway, y + 20 + d), 2.6),
        ((x + 1, y + 9 + d * 0.4), (x + 3 + sway * 0.5, y + 18 + d), (x + 1 + sway * 1.3, y + 28 + d), 3.8),
        ((x - 6, y + 9 + d * 0.4), (x - 8 + sway * 0.5, y + 18 + d), (x - 6 + sway * 1.3, y + 27 + d), 3.6),
        ((x - 2.6, y + 9 + d * 0.4), (x - 3 + sway * 0.6, y + 20 + d), (x - 2.6 + sway * 1.5, y + 32 + d), 4),
    ])
    lg = {"k": INK, "m": RED[0], "t": ROSE[1]}
    a.grid(x - 3 - len(rows[0]) / 2, y + (7.4 if d > 2 else 6.4), rows, lg)
    # 콧수염. 양끝이 말려 올라간다
    for q in ([(x - 1.6, y + 3.6), (x + 4, y + 6), (x + 9.6, y + 5), (x + 12, y + 1.4)], [(x - 4.4, y + 3.6), (x - 9, y + 6), (x - 13.4, y + 4.4), (x - 14.6, y + 1)]):
        a.limb(q, [1.7, 2.3, 1.7, 0.6], BEARD, sep=INK, full=True, bias=0.1)
    a.px([(x - 6, y - 0.4), (x - 2, y - 0.4)], SKIN[0])
    if blush:
        for dx, w in ((-11.6, 3), (5, 5)):
            for i in range(w):
                a.line([(x + dx + i * 1.7 + 1, y - 2.6), (x + dx + i * 1.7, y - 0.2)], RED[3] if i % 2 else ROSE[1])
    for (ex, ey), sg in zip(eyes, (1, -1)):
        eyeball(a, x + ex, y + ey, look, lid, brow * sg, mood)


def coil(a: Big, x: float, y: float, lean: float = 0, squash: float = 0) -> None:
    """껍데기를 잃은 맨살. 집 속에 말려 있던 분홍 몸이고, 등에는 지붕 조각만 얹혀 있다"""
    PINK = [ROSE[1], ROSE[2], SKIN[3], GLOW]
    rx, ry = 25 * (1 + squash), 22 * (1 - squash)
    a.pose(lean, (x, y + ry))
    m = a.ell(x, y, rx, ry, PINK, sep=SKIN[0], full=True, bias=0.06)
    turns = [(x + 1 + math.cos(t) * q * rx, y + 1 - math.sin(t) * q * ry) for t, q in ((k * 0.36 - 0.5, 0.06 + k * 0.034) for k in range(26))]
    groove = a.wedge(turns, 0.8, 0.9) & m
    paint(a, groove, ROSE[1])
    a.tone(np.roll(groove, 1, 0) & m & ~groove, PINK, 1)
    # 살갗의 윤기
    a.limb([(x - rx * 0.5, y - ry * 0.7), (x - rx * 0.25, y - ry * 0.82)], [1.2, 1], [WHITE], clip=m)
    # 등에 남은 지붕 귀퉁이
    top = y - ry
    r = a.shape([(x - 14, top + 8), (x - 9, top), (x - 3, top - 5), (x + 9, top - 5), (x + 13, top + 1), (x + 18, top + 5), (x + 25, top + 6), (x + 21, top + 11), (x + 15, top + 10), (x + 11, top + 13), (x + 8, top + 8), (x + 3, top + 11), (x - 1, top + 6), (x - 6, top + 10), (x - 9, top + 7)], False)
    a.puff(r, TILE, 8, sep=INK, full=True)
    for k in range(-3, 5):
        row = a.wedge([(x + 3 + k * 2.2, top - 5), (x + 3 + k * 3.6, top + 2), (x + 3 + k * 5.6, top + 13)], 0.55, 0.55) & r
        a.tone(row, TILE, -1)
        a.tone(np.roll(row, 1, 1) & r & ~row, TILE, 1)
    a.limb([(x + 9, top - 5), (x + 14, top + 1.6), (x + 24, top + 5.4)], [1.5, 1.4, 1.5], [STEEL[1], STEEL[2], STEEL[3]], sep=INK, full=True)
    a.limb([(x - 4.4, top - 6), (x + 10, top - 6)], [1.6, 1.6], [STEEL[1], STEEL[2], STEEL[3], STEEL[4]], sep=INK, full=True)
    a.pose()


def shard(a: Big, x: float, y: float, ang: float, k: float = 1) -> None:
    """떨어져 나온 수키와 한 장"""
    a.pose(ang, (x, y))
    a.limb([(x - 4 * k, y), (x + 4 * k, y)], [2.4 * k, 2.4 * k], TILE[1:] + [STEEL[3]], sep=INK, full=True, clip=a.yy < FLOOR)
    a.ell(x - 4 * k, y, 1.4 * k, 2.2 * k, [STEEL[1], STEEL[3]], sep=INK, full=True, clip=a.yy < FLOOR)
    a.pose()


def panel(a: Big, x: float, y: float, ang: float) -> None:
    """부서진 세살문 한 짝. 부끄러운 데를 가린다"""
    a.pose(ang, (x, y))
    m = a.shape([(x - 9, y - 12), (x + 3, y - 12), (x + 6, y - 9), (x + 9, y - 10), (x + 9, y + 12), (x + 4, y + 10), (x - 1, y + 13), (x - 9, y + 12)], False) & (a.yy < FLOOR)
    a._sep(m, INK, True)
    paint(a, m, PAPER[3])
    for i in (-5, -1, 3, 7):
        a.line([(x + i, y - 12), (x + i, y + 13)], TEAL[1], m)
    for i in (-7, -1, 5):
        a.line([(x - 9, y + i), (x + 9, y + i)], TEAL[1], m)
    edge = m & ~(np.roll(m, 1, 1) & np.roll(m, 2, 1) & np.roll(m, -1, 1) & np.roll(m, -2, 1) & np.roll(m, 1, 0) & np.roll(m, -1, 0))
    paint(a, edge, LACQ[3])
    paint(a, edge & (a.xx < a.at(x - 5, y)[0]), LACQ[4])
    a.pose()


def feeler_hand(a: Big, pts: Sequence[Pt]) -> None:
    """손처럼 쓰는 작은 더듬이"""
    a.limb(pts, [2.6, 2.2, 2.2], FLESH, sep=INK, full=True)
    a.ell(*pts[-1], 3, 3, FLESH, sep=INK, full=True, bias=0.1)


def gob(a: Big, pts: Sequence[Pt], rr: Sequence[float]) -> None:
    a.limb(pts, rr, SLIME, sep=INK, full=True, bias=-0.05)


def over(a: Big, draw: Callable[[Big], None]) -> None:
    """이미 외곽선을 두른 그림 위에 따로 외곽선을 두른 효과를 얹는다"""
    b = Big(a.w, a.h)
    draw(b)
    b.outline()
    a.cv.paste(b.cv, 0, 0)


def puffs(a: Big, items: Sequence[tuple[float, float, float]]) -> None:
    """바닥에서 이는 흙먼지"""
    for x, y, r in items:
        a.ell(x, y, r, r, [PAPER[0], PAPER[2], PAPER[3]], sep=PAPER[0], full=True, clip=a.yy < FLOOR)


def sweat(a: Big, x: int, y: int) -> None:
    a.cv.grid(x, y, ["..k..", ".kbk.", ".kbk.", "kwbbk", "kbbbk", ".kkk."], {"k": INK, "b": BLUE[4], "w": WHITE})


def rubble(a: Big, x: float) -> None:
    """발치에 쌓인 부서진 집"""
    a.limb([(x - 12, 106), (x + 10, 102)], [2, 2], [LACQ[1], LACQ[2], LACQ[4]], sep=INK, full=True, clip=a.yy < FLOOR)
    shard(a, x - 2, 105.6, 14, 0.9)
    shard(a, x + 7, 106, -20, 0.8)


def king(f: int) -> Big:
    """집이 멀쩡한 여섯 칸"""
    a = Big(BW, BH)
    spots = [(56, 100), (70, 103), (92, 101), (104, 104)]
    if f in (0, 1):
        b = f
        foot(a, [(12, 105), (38, 101), (86, 101), (122, 107)], [3, 8, 8, 1.4], spots)
        neck(a, [(48, 100), (36, 92), (28, 76 + b)], [10, 11.5, 11])
        tower(a, 81, 95 + b)
        king_head(a, 27, 65 + b, [(-9, -29 + b), (10, -32 + b)], lid=5 + b * 2, sway=b)
    elif f == 2:
        # 목을 집어넣고 누각을 뒤로 젖힌다
        foot(a, [(24, 105), (46, 100), (88, 101), (120, 107)], [3, 9, 8, 1.4], spots)
        tower(a, 80, 95, 7)
        neck(a, [(54, 100), (44, 95), (37, 88)], [9, 11, 11])
        king_head(a, 32, 82, [(-13, -19), (7, -22)], (-1.6, 1), 5, 1.2, mouth="shut", sway=2)
    elif f == 3:
        # 온몸을 말아 누각째로 내려친다
        foot(a, [(84, 106), (104, 102), (124, 107)], [3, 8, 1.4])
        neck(a, [(108, 102), (114, 84), (110, 60), (104, 42)], [11, 11, 11, 11])
        tower(a, 104, 75, -78)
        # 수염이 기단 앞으로 흘러내리게 머리를 나중에 그린다
        king_head(a, 100, 34, [(-7, -17), (14, -16)], (-1.6, 1.6), 4, 1.2, mouth="roar", sway=5, hat=6)
    elif f == 4:
        foot(a, [(12, 105), (38, 101), (86, 101), (122, 107)], [3, 8, 8, 1.4], spots)
        neck(a, [(48, 100), (38, 90), (34, 74)], [10, 11.5, 11])
        tower(a, 83, 95, 3)
        king_head(a, 33, 62, [(-7, -31), (12, -34)], (-1.6, 1.4), 2, 0.8, mouth="blow", sway=5)
    else:
        foot(a, [(18, 105), (42, 101), (88, 101), (122, 107)], [3, 8, 8, 1.4], spots)
        neck(a, [(52, 100), (44, 90), (40, 76)], [10, 11.5, 11])
        tower(a, 81, 95, 8, 4)
        king_head(a, 38, 66, [(-14, -25), (3, -33)], (0, 0), 0, -1, "dizzy", "wail", 6, hat=16)
    a.outline()

    def splash(b: Big) -> None:
        if f == 3:
            puffs(b, [(47, 105, 4), (53, 102, 4.6), (59, 106, 3.6), (76, 106, 3.6), (70, 104, 4), (40, 107, 2.4)])
            shard(b, 36, 96, 30, 0.7)
            shard(b, 25, 104, -20, 0.8)
        elif f == 4:
            # 끈끈이가 부챗살로 튄다
            b.limb([(5, 107), (16, 106.4), (34, 107)], [2.6, 3.4, 2], SLIME, full=True, clip=b.yy < FLOOR)
            for pts, rr in (
                ([(28, 77), (17, 74), (7, 66)], [1.2, 2.2, 3.6]),
                ([(29, 79), (22, 90), (20, 99)], [1.2, 2, 4]),
                ([(29, 78), (18, 80), (8.4, 88)], [1.6, 3, 5]),
                ([(13, 57), (9, 54)], [0.8, 2.4]),
                ([(4, 77), (3.4, 78)], [1.4, 1.8]),
                ([(9, 98), (8.4, 100)], [1, 2]),
            ):
                gob(b, pts, rr)
        elif f == 5:
            shard(b, 60, 8, 40, 0.8)
            shard(b, 120, 50, -30, 0.7)
            shard(b, 12, 24, 20, 0.7)

    over(a, splash)
    return a


def bare(f: int) -> Big:
    """집이 부서져 맨살이 드러난 네 칸. 눈을 피하고 문짝으로 앞을 가린다"""
    a = Big(BW, BH)
    if f in (0, 1):
        b = f
        foot(a, [(14, 105), (40, 101), (86, 101), (122, 107)], [3, 8, 8, 1.4])
        coil(a, 82, 78 + b * 0.6, 0, b * 0.03)
        neck(a, [(52, 100), (40, 94), (32, 82 + b)], [10, 11.5, 11])
        rubble(a, 108)
        king_head(a, 31, 71 + b, [(-11, -24 + b), (8, -28 + b)], (2, 2) if b else (-2, 2), 4, -1.1, mouth="wavy", sway=1, blush=True, hat=-14)
        panel(a, 47, 93 + b, 8)
        feeler_hand(a, [(43, 76 + b), (54, 78 + b), (53, 84 + b)])
        feeler_hand(a, [(24, 84 + b), (28, 92 + b), (37, 92 + b)])
    elif f == 2:
        # 맨몸으로 와락 밀친다
        foot(a, [(26, 104), (50, 101), (90, 102), (123, 107)], [4, 8, 7, 1.2])
        neck(a, [(78, 94), (50, 93), (27, 86)], [11, 12, 11])
        coil(a, 76, 80, -12, 0.08)
        king_head(a, 20, 82, [(-3, -26), (19, -28)], (-2, 1), 3, 1.2, mouth="roar", sway=9, blush=True, hat=-10)
    else:
        foot(a, [(26, 105), (48, 101), (90, 101), (122, 107)], [3, 8, 8, 1.4])
        coil(a, 84, 78, 9, 0.02)
        neck(a, [(58, 100), (50, 92), (46, 82)], [10, 11.5, 11])
        king_head(a, 44, 70, [(-15, -23), (2, -31)], (0, 0), 0, -1, "dizzy", "wail", 6, True, 18)
        panel(a, 16, 92, -26)
        feeler_hand(a, [(35, 80), (26, 78), (20, 72)])
        feeler_hand(a, [(58, 76), (66, 74), (70, 67)])
    a.outline()
    if f in (0, 1):
        sweat(a, 50, 44 + f * 2)
    elif f == 2:
        over(a, lambda b: puffs(b, [(4.5, 105, 3), (9, 107, 2.4), (33, 105, 3.4), (39, 107, 2.4)]))
    return a


KING_ROWS = [["idle", "breathe", "ready", "strike", "cast", "hurt"], ["idle", "breathe", "strike", "hurt"]]


def boss() -> list[list[Big]]:
    return [[king(f) for f in range(6)], [bare(f) for f in range(4)]]


# ================================================================ 저장
MOBS: dict[str, Callable[[int], Big]] = {
    "caterpillar": caterpillar,
    "butterfly": butterfly,
    "snail": snail,
    "ladybug": ladybug,
}


def charm() -> Cv:
    """노리개 달팽이집. 붉은 매듭에 매단 소라 모양 옥 장식과 술"""
    a = Big(24, 24)
    SHELL = [BRASS[0], P["fox"][1], P["fox"][2], P["fox"][3], GLOW]
    # 고리와 매듭
    a.limb([(12, 5.6), (9.6, 3.4), (12, 1.4), (14.4, 3.4), (12, 5.6)], [0.7] * 5, [RED[2]])
    # 술
    for dx, c in ((-1.6, RED[1]), (1.6, RED[1]), (0, RED[2])):
        a.limb([(11.4 + dx * 0.4, 18), (11.4 + dx, 22)], [0.8, 1], [c])
    # 껍데기. 바깥 바퀴가 오른쪽 아래 입으로 풀린다
    a.limb([(14, 17), (18.6, 18)], [3, 2.6], SHELL[:4], bias=0.1)
    a.ell(20, 17.6, 1.2, 2.4, [DIRT[0]], sep=BRASS[0])
    m = a.ell(11.4, 12.6, 8.2, 7.4, SHELL, sep=BRASS[0], bias=0.1)
    turns = [(11.4 + math.cos(t) * q * 1.1, 12.8 + math.sin(t) * q) for t, q in ((k * 0.4 + 2.2, 0.4 + k * 0.245) for k in range(27))]
    groove = a.wedge(turns, 0.55, 0.7) & m
    paint(a, groove, DIRT[0])
    a.px([(6, 9), (7, 8), (6, 10)], WHITE)
    a.ell(12, 5.6, 1.9, 1.5, [RED[1], RED[2], RED[3]], sep=INK, full=True)
    return a.outline().cv


def verify(name: str, frame: Big, foot_at: tuple[int, int]) -> None:
    """반투명, 가장자리 잘림, 바닥선을 본다. foot_at은 맨 아래 줄이 놓일 범위"""
    px = np.array(frame.cv.im)
    assert set(np.unique(px[:, :, 3])) <= {0, 255}, f"{name}: 반투명 픽셀"
    rim = np.concatenate([px[0], px[-1], px[:, 0], px[:, -1]])
    cut = int(((rim[:, 3] > 0) & (rim != rgba(INK)).any(-1)).sum())
    assert not cut, f"{name}: 가장자리 잘림 {cut}px"
    low = int(np.nonzero(px[:, :, 3])[0].max())
    assert foot_at[0] <= low <= foot_at[1], f"{name}: 바닥선 y={low}, 기대 {foot_at}"


def main() -> None:
    frames = {name: [draw(f) for f in range(5)] for name, draw in MOBS.items()}
    for name, row in frames.items():
        for i, a in enumerate(row):
            # 나비는 떠 있다. 공격 칸은 떨어지는 가루까지 센다
            verify(f"{name} {i}", a, ((31, 45) if i == 3 else (31, 38)) if name == "butterfly" else (FOOT, FOOT))
    kings = boss()
    for j, row in enumerate(kings):
        for i, a in enumerate(row):
            verify(f"snailking {j}-{i}", a, (FLOOR, FLOOR))
    im = sheet([[a.cv for a in row] for row in frames.values()], FW, FH)
    big = sheet([[a.cv for a in row] for row in kings], BW, BH)
    for name, pic in (("mobs_cabbage", im), ("boss_snailking", big), ("charm", charm().im)):
        assert not off_palette(pic), f"{name}: 팔레트 밖 색 {off_palette(pic)}"
    top = int(np.nonzero(np.array(kings[0][0].cv.im)[:, :, 3])[0].min())
    save(im, "mobs_cabbage.png", {"fw": FW, "fh": FH, "rows": list(MOBS)})
    save(big, "boss_snailking.png", {
        "fw": BW, "fh": BH, "ox": BW // 2, "oy": FLOOR + 1, "tall": FLOOR + 1 - top,
        "rows": [{c: i for i, c in enumerate(cols)} for cols in KING_ROWS],
    })


if __name__ == "__main__":
    main()
