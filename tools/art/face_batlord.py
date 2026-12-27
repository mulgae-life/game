"""박쥐 대감의 대화창 얼굴.

실행: python3 tools/art/face_batlord.py [--preview 폴더]
결과: public/assets/face_batlord.png(72x72, normal·lonely), sheets/faces_belltower.json(표정 순서)
색과 장식은 몸 그림(den_belltower.py의 박쥐 대감)을 따른다. 왼쪽을 본다. 빛은 왼쪽 위.
"""
from __future__ import annotations

import math
from collections.abc import Callable, Sequence

import numpy as np

from faces_boss import BL, BR, DI, FI, FOX, HA, IV, LA, RED, RO, ROSE, ST, TE, WHITE, XX, YY, Bust, Mask, area, oval, put
from pix import INK

Pt = Sequence[float]
At = Callable[..., tuple[float, ...]]

TAUPE = [RO[1], RO[2], RO[3], RO[4], RO[5]]
TAUPE_FAR = [RO[0], RO[1], RO[2], RO[3]]
PAW = [RO[2], RO[3], RO[4], RO[5]]
MUZZLE = [RO[3], RO[4], RO[5], IV[2]]
WING = [LA[0], RED[0], ROSE[0]]
PLUME = [IV[1], IV[2], IV[3], WHITE]
SHAG = [HA[0], ST[0], ST[1], ST[2]]
RIMWOOD = [DI[1], DI[3], DI[4], DI[5]]
SILK = [INK, HA[0], HA[1], ST[1]]
CLAW = [IV[1], IV[2], IV[3]]
MOODS = ("normal", "lonely")

EYE = {"K": INK, "w": WHITE, "y": FI[4], "v": IV[2], "d": RO[1], "m": RO[2], "f": RO[3], "g": RO[4], "h": RO[5]}
SLY = [
    "....ddddddd....",
    "..ddfgggggfdd..",
    ".dfgghhhhggfmd.",
    "dfgggggggggffmd",
    "KKKKffffffffmmd",
    "KKKKKKKKKKKKKKK",
    "KywKKKKKwwwwwKK",
    "KywKwwKKwwwwwvK",
    ".KyKwKKKwwwwvK.",
    ".KyyKKKywwwyK..",
    "..KKyyyyyyKK...",
    "...dKKKKKKd....",
    "....dfggfd.....",
]
SLY_FAR = [
    "..ddddd...",
    ".dfgggfd..",
    "dfghhggfd.",
    "KfgggfffmK",
    "KKKKKKKKKK",
    "KKKKKKwwwK",
    "KKwwKKwwwK",
    "KKwKKKwwwK",
    ".KKKKywwK.",
    "..KKKKKK..",
    "...dffd...",
]
# 바깥쪽 눈꺼풀이 처져 난처해 보인다
SHY = [
    ".....KKKKK.....",
    "...KKwwwwwKfd..",
    "..KwwwwwwwwKKfd",
    ".KwwwwwwwwwwwKK",
    ".KwwwwwwwwwwwwK",
    "KwKKKKKwwwwwwwK",
    "KKKwwKKKwwwwwwK",
    "KKKwwKKKwwwwwvK",
    "KKKKKKKKwwwwwvK",
    "KyKKKKKwwwwwvK.",
    ".KyKKKyyywwvK..",
    "..KKyyyyyvKK...",
    "....KKKKKK.....",
]
SHY_FAR = [
    "...KKKKK.",
    ".dfKwwwwK",
    "dfKKwwwwK",
    "KKwwwwwwK",
    "KwwwwwwwK",
    "KKKKKwwwK",
    "KKKKKKwwK",
    "KKwwKKwwK",
    "KKwwKKwvK",
    ".KKKKywK.",
    "..KKKKK..",
]
BEAST = [
    "BB...........BB",
    "BBBB.......BBBB",
    ".BBBBB...BBBBB.",
    "KKKBBBB.BBBBKKK",
    "KyyyKBBBBKyyyyK",
    "KKKyyK.BKKKyyyK",
    "KKKyyK.KKKKyyK.",
    ".KKKKKnnnKKKKK.",
    "..KwwKnnnKwwK..",
    ".KwwwwKnKwwwwK.",
    ".KwwwvKKKwwwvK.",
    "..KKKKKKKKKKK..",
    "..KwwKwKwKwwK..",
    "..KwRRRRRRRwK..",
    "...KRRrrrRRK...",
    "....KKKKKKK....",
]
BEAST_C = {"K": INK, "B": HA[0], "y": BR[3], "n": HA[1], "w": WHITE, "v": IV[2], "R": RED[0], "r": ROSE[1]}


def turn(cx: float, cy: float, deg: float, k: float = 1.0) -> At:
    """(cx, cy)를 원점으로 삼아 k배로 키우고 기울인다. 셋째 값은 그대로 넘긴다"""
    c, s = math.cos(math.radians(deg)) * k, math.sin(math.radians(deg)) * k
    return lambda x, y, *z: (cx + x * c - y * s, cy + x * s + y * c, *z)


def near(p: Pt) -> tuple[int, int]:
    return round(p[0]), round(p[1])


def feather(b: Bust, x: float, y: float, dx: float, dy: float, w: float, clip: Mask | None = None) -> None:
    """끝이 푸른 흰 깃"""
    m = b.strand([(x, y), (x + dx * 0.6, y + dy * 0.6), (x + dx, y + dy)], [w * 0.8, w, w * 0.5])
    if clip is not None:
        m &= clip
    b.form(m, PLUME, w, 0.08, IV[0], soft=1)
    b.fill(m & (np.hypot(XX - x - dx, YY - y - dy) < w * 0.76), BL[3])
    b.line([(x + dx * 0.2, y + dy * 0.2), (x + dx * 0.55, y + dy * 0.55)], IV[1], m)


def shag(b: Bust, x: float, y: float, dx: float, dy: float, w: float, clip: Mask | None = None) -> None:
    """푸른 기가 도는 검은 털 뭉치"""
    m = b.strand([(x, y), (x + dx * 0.55, y + dy * 0.55), (x + dx, y + dy)], [w, w * 0.8, 0.5])
    b.form(m, SHAG, w, -0.1, HA[0], clip=clip, soft=1)


def coat(b: Bust, seam: float, low: float = 0) -> None:
    """왼쪽은 깃, 오른쪽은 털로 지은 두루마기의 어깨"""
    m = area((3, 74, 1), (6, 66 + low), (14, 59 + low), (26, 55), (46, 55), (58, 58 + low), (66, 65 + low), (69, 74, 1))
    b.sep(m, INK)
    b.fill(m, HA[0])
    for j, y in enumerate((70, 64, 58, 52)):
        for i in range(-7, 8):
            x = seam + (i + 0.5 * (j % 2)) * 6.4
            lean = (x - seam) * 0.1
            if x < seam - 1:
                feather(b, x, y, lean, 9, 3.6, m)
            else:
                shag(b, x, y - 1, lean + (1 if (i + j) % 2 else -1), 11, 3.8, m)
    b.sep(m, INK, ~m)
    # 금빛 앞섶과 흰 깃
    b.form(b.strand([(seam, 54), (seam, 74)], [1.5, 1.5]), BR[1:], 2, 0.1, INK, soft=1)
    b.form(b.strand([(seam + 14, 55), (seam + 7, 64), (seam - 1, 72)], [2.4] * 3), CLAW, 3, 0.04, INK, soft=1)
    b.form(b.strand([(seam - 14, 55), (seam - 7, 64), (seam + 1, 72)], [2.4] * 3), PLUME[1:], 3, 0.1, INK, soft=1)


def wing(b: Bust, s: int, top: Pt) -> None:
    """망토처럼 접은 날개. 어깨 위로 손목과 흰 갈고리가 솟는다"""
    x, y = top
    edge = 1.4 if s < 0 else 69.6
    m = area((x - s * 14, y + 14, 1), (x, y, 1), ((x + edge) / 2 + s, y + 9), (edge, 74, 1), (x - s * 16, 74, 1))
    b.form(m, WING, 8, -0.04, INK)
    bone = TAUPE_FAR if s < 0 else TAUPE[:4]
    for e in (x + s * 1.6, x - s * 5):
        b.form(b.strand([(x, y), (e, 74)], [1.4, 1.1]), bone[1:], 2, 0.05, LA[0], clip=m, soft=1)
    b.form(b.strand([(x - s * 15, y + 15), (x - s * 6, y + 6), (x, y)], [3.4, 3, 2.6]), bone, 3.4, 0.08, INK, soft=1)
    b.form(b.strand([(x, y), (x + s * 0.6, y - 4), (x + s * 2.6, y - 7)], [2, 1.6, 0.5]), CLAW, 2, 0.1, INK, soft=1)


def bird(b: Bust, x: float, y: float, rot: float, k: float) -> None:
    """막대에 달린 새 탈. 동그란 눈, 큰 부리, 붉은 볏"""
    at = turn(x, y, rot, k)
    for u, v, w in ((9, -16.6, 2.6), (-5, -17, 2.8), (2.4, -20, 3.2)):
        m = b.strand([at(u * 0.3, -8), at(u * 0.8, -13), at(u, v)], [2 * k, w * k, 0.8 * k])
        b.form(m, RED[1:], 3, 0.08, INK, soft=1)
    b.form(oval(x, y, 11.4 * k, 12 * k), RIMWOOD, 3, 0.1, INK, soft=1)
    m = b.form(oval(*at(-0.4, -0.2), 9.6 * k, 10.2 * k), BL[1:], 8, 0.04, DI[0])
    for s in (-1, 1):
        b.form(b.strand([at(0, -7), at(s * 5, -7), at(s * 8.6, -2)], [1.8 * k, 2 * k, 0.8 * k]), CLAW[1:], 3, 0.1, clip=m, soft=1)
    b.fill(oval(*at(6, 5.4), 2.2 * k, 2 * k) & m, RED[3])
    for u, r in ((-5.4, 3.5), (3.8, 4)):
        e = oval(*at(u, -2.4), r * k, r * k)
        b.sep(e, INK)
        b.fill(e, WHITE)
        cx, cy = near(at(u - 0.8, -2.2))
        b.px(INK, (cx, cy), (cx - 1, cy), (cx, cy + 1), (cx - 1, cy + 1))
    low = area(*(at(*p) for p in ((-7, 4.6), (0, 5), (-1, 8), (-6, 9.4), (-12, 9.6, 1))))
    b.form(low, BR[:3], 3, 0, INK, soft=1)
    up = area(*(at(*p) for p in ((-5, -0.6), (0.4, 1), (1.6, 4.4), (-3, 6), (-9, 7), (-14.6, 9.4, 1), (-12.6, 4), (-8.4, 0.6))))
    b.form(up, [BR[1], BR[2], BR[3], FI[4]], 4, 0.1, INK, soft=1)
    b.px(INK, near(at(-6.4, 3)))


def beast(b: Bust, x: float, y: float, rot: float, k: float) -> None:
    """막대에 달린 짐승 탈. 갈기, 짙은 눈썹, 이를 드러낸 입"""
    at = turn(x, y, rot, k)
    for d in range(0, 360, 30):
        r = math.radians(d)
        c, s = math.cos(r), math.sin(r)
        m = b.strand([at(c * 9, s * 9), at(c * 12.4 - s * 1, s * 12.4 + c * 1), at(c * 14.6 - s * 3.4, s * 14.6 + c * 3.4)], [3.2 * k, 2.8 * k, 0.5])
        b.form(m, LA[1:4], 3, 0.06, INK, soft=1)
    for s in (-1, 1):
        b.form(oval(*at(s * 8.4, -9.6), 3.8 * k, 3.8 * k), [LA[2], FOX[1], FOX[2]], 3, 0.1, INK, soft=1)
        b.fill(oval(*at(s * 8.4, -9.4), 1.7 * k, 1.7 * k), ROSE[1])
    b.form(oval(x, y, 11.4 * k, 12 * k), RIMWOOD, 3, 0.1, INK, soft=1)
    b.form(oval(*at(-0.4, -0.2), 9.6 * k, 10.2 * k), FOX, 8, 0.05, DI[0])
    # 이 크기에서는 도형으로 그린 이목구비가 뭉개지므로 도트로 찍는다
    b.grid(round(x) - 8, round(y) - 7, BEAST, BEAST_C)


def hat(b: Bust, at: At) -> None:
    """검은 비단 관. 양옆의 뿔은 없다. 큰 두 귀가 그 자리를 대신한다"""
    b.form(area(at(-7, -5), at(-6, -11.6), at(-1, -15.4), at(7, -15.6), at(12, -11), at(12.6, -3)), SILK, 8, 0.02, INK)
    b.form(area(at(-15.6, 3.6), at(-14.6, -3.6), at(-7, -7.6), at(5, -7.8), at(14.6, -4.6), at(16.4, 3.6), at(0, 6)), SILK, 8, 0.02, INK)
    b.form(b.strand([at(-15.6, 3), at(0, 5.4), at(16.4, 3)], [1.8] * 3), BR[1:], 2.4, 0.12, INK, soft=1)
    x, y = at(-4, -1.6)
    b.fill(oval(x, y, 4.5, 4.5), INK)
    b.form(oval(x, y, 3.9, 3.9), BR[1:], 2, 0.1, soft=1)
    b.form(oval(x, y, 2.6, 2.6), TE[1:], 3, 0.1, soft=1)
    b.px(WHITE, near((x - 1, y - 1)))


def ears(b: Bust, at: At, droop: bool) -> None:
    if droop:
        out = ((9, -13), (18, -20), (27, -17), (35.4, -5, 1), (28, 3), (18, 3))
        inn = ((14, -10), (19, -15.6), (26, -13), (32, -5.4, 1), (26, -0.6), (19, -1))
        veins = (((18, -4), (29, -5.4)), ((18, -8), (26, -9.4)))
    else:
        out = ((7, -12), (12, -25), (24, -35.6, 1), (31, -23), (30, -10), (19, 2))
        inn = ((11, -10), (16, -22), (23.6, -30.6, 1), (27.4, -21), (26, -10), (19, -3))
        veins = (((18, -8), (23, -25)), ((20, -7), (25.4, -17)))
    for s in (-1, 1):
        b.form(area(*(at(s * x, y, *k) for x, y, *k in out)), TAUPE_FAR if s < 0 else TAUPE[:4], 6, 0.06, INK)
        m = b.form(area(*(at(s * x, y, *k) for x, y, *k in inn)), ROSE, 7, -0.06, RO[0])
        for p, q in veins:
            b.line([at(s * p[0], p[1]), at(s * q[0], q[1])], ROSE[0], m)


def head(b: Bust, at: At) -> None:
    for s in (-1, 1):
        for dy, ln in ((3, 7), (9, 6)):
            m = b.strand([at(s * 17, dy), at(s * (19 + ln * 0.6), dy + 3), at(s * (19 + ln), dy + 3)], [4.2, 2.8, 0.5])
            b.form(m, TAUPE_FAR if s < 0 else TAUPE[:4], 4, 0.06, INK, soft=1)
    skull = area(*(at(x, y) for x, y in ((-22, -2), (-18, -14), (-6, -19), (8, -19), (19, -13), (23, 0), (20, 11), (11, 18), (-3, 20), (-15, 16), (-21, 8))))
    b.form(skull, TAUPE, 14, 0.06, INK)
    # 볼과 턱의 짧은 털결
    for x, y, d in ((17, 4, 1), (14, 9, -1), (19, -2, -1), (10, 14, 1), (16, 11, 1), (20, 3, -1)):
        b.step(b.strand([at(x, y), at(x - 1.4, y + 2.6)], [0.55, 0.55]), TAUPE, d, skull)
    b.form(area(*(at(x, y) for x, y in ((-20, 6), (-15, 1), (-6, 0), (3, 4), (7, 10), (2, 15), (-7, 17), (-16, 14)))), MUZZLE, 8, 0.24, clip=skull)


def nose(b: Bust, at: At) -> None:
    """들린 분홍 코"""
    m = area(*(at(x, y) for x, y in ((-15.4, 3.4), (-13.4, 0.8), (-10, 1.6), (-6.8, 0.8), (-4.4, 3.4), (-6, 6.8), (-10, 8.4), (-13.8, 6.8))))
    b.form(m, ROSE, 5, 0.08, INK, soft=2)
    for u in (-12.4, -7.6):
        x, y = near(at(u, 4.8))
        b.px(INK, (x, y), (x, y + 1))
    b.px(WHITE, near(at(-12.2, 2.4)))


def finger(b: Bust, pts: Sequence[Pt], claw: Pt, w: float = 2.5) -> None:
    x, y = pts[-1]
    b.form(b.strand([(x, y), (x + claw[0], y + claw[1])], [1.7, 0.5]), CLAW, 2, 0.1, INK, soft=1)
    b.form(b.strand(pts, [w] * len(pts)), PAW, 2.8, 0.06, INK, soft=1)


def cuff(b: Bust, p: Pt, q: Pt) -> None:
    b.form(b.strand([p, q], [2.2, 2.2]), BR[1:], 2.4, 0.12, INK, soft=1)


def rubbing(b: Bust) -> None:
    """턱 밑에서 맞대고 비비는 두 손"""
    # 손끝을 지붕처럼 엇갈려 세운다. 나란히 눕히면 갈비뼈로 보인다
    b.form(oval(27, 70, 6, 5.4), PAW[:3], 6, 0.02, INK, soft=1)
    # 뒤쪽 손의 발톱은 흰 깃 위에서 점으로 흩어지므로 앞 손에 가린 것으로 둔다
    for p, q in (((27, 67), (33.6, 60)), ((31, 70), (38, 62.4))):
        finger(b, [p, q], (0, 0), 2.3)
    b.form(oval(46, 70, 6, 5.4), PAW, 6, 0.06, INK, soft=1)
    for p, q in (((46, 67), (39.6, 61)), ((42.6, 70), (34.6, 64.6)), ((40, 74), (31, 69))):
        finger(b, [p, q], (-5.8, -1.6), 2.2)


def scratch(b: Bust) -> None:
    """볼을 긁적이는 손"""
    b.form(b.strand([(64, 76), (62, 64)], [7, 6]), SHAG, 6, -0.1, INK, soft=1)
    for x, y in ((66.4, 62), (62, 61), (58, 63)):
        shag(b, x, y, 0.6, 11, 3)
    cuff(b, (55, 60), (67, 61.6))
    b.form(oval(61, 54, 5.8, 5.4), PAW, 6, 0.06, INK, soft=1)
    for pts, c in (([(65, 54), (66, 50.6)], (0.6, -3)), ([(61.6, 52), (62, 47)], (-0.4, -3.2)), ([(58, 54), (56, 48), (53.4, 45.6)], (-3.4, -1.4))):
        finger(b, pts, c, 2)


def drop(b: Bust, x: int, y: int) -> None:
    b.grid(x, y, ["..K..", ".KBK.", ".KBK.", "KBBbK", "KwBbK", "KBbbK", ".KKK."], {"K": INK, "b": BL[3], "B": BL[4], "w": WHITE})


def grin(b: Bust, at: At) -> None:
    """볼까지 찢어져 올라간 웃음과 송곳니"""
    m = area(*(at(*p) for p in ((-16, 9, 1), (-6, 11), (6, 9), (17, 2, 1), (14, 9), (7, 14), (-4, 16.4), (-12, 14.4))))
    b.sep(m, INK)
    b.fill(m, RED[0])
    teeth = area(*(at(*p) for p in ((-16, 9, 1), (-6, 11), (6, 9), (17, 2, 1), (13, 7.6), (6, 12), (-4, 13.8), (-12, 12.4)))) & m
    b.fill(teeth, WHITE)
    for u in (-6, -1.6, 3, 7.4):
        b.line([at(u, 8), at(u + 0.4, 14)], IV[1], teeth)
    for u, v in ((-11, 10), (10.4, 7)):
        f = area(at(u - 2, v, 1), at(u + 2, v - 0.4, 1), at(u + 0.4, v + 6, 1)) & m
        b.sep(f, RED[0], m)
        b.fill(f, WHITE)
    b.line([at(16, 0), at(19, 1.4), at(19.4, 4)], RO[1])


def wry(b: Bust, at: At) -> None:
    """삐뚤빼뚤 다문 입과 붉어진 볼"""
    lip = [at(-15.4, 12.4), at(-11, 10.8), at(-7, 13.4), at(-2, 11.2), at(3, 14), at(8, 11), at(12.4, 9.4)]
    x, y = near(at(1.6, 13.4))
    b.grid(x - 1, y, ["KwwwK", "KwwwK", ".KwK.", "..K.."], {"w": WHITE, "K": INK})
    b.line(lip, INK)
    b.line([at(12, 7.6), at(13.6, 9.6), at(13, 11.4)], INK)
    b.line([at(-10, 16.4), at(-5, 17)], RO[1])
    for u, v, r in ((15, 6.4, 4), (-18.6, 5.6, 2)):
        x, y = at(u, v)
        m = oval(x, y, r, 2.2)
        b.fill(m, ROSE[1])
        b.fill(m & ((np.round(XX) + np.round(YY)) % 3 == 0), ROSE[2])


def face(mood: str) -> Bust:
    b = Bust()
    shy = mood == "lonely"
    at = turn(34, 37, -5, 0.94) if shy else turn(36, 36, 0, 0.94)
    ex, ey = near(at(8, -3.4))
    fx, fy = near(at(-12.4, -4 if shy else -3.8))
    if shy:
        wing(b, -1, (7, 50))
        wing(b, 1, (65, 46))
        coat(b, 33, 2)
        ears(b, at, True)
        head(b, at)
        b.grid(ex - 7, ey - 6, SHY, EYE)
        b.grid(fx - 5, fy - 6, SHY_FAR, EYE)
        wry(b, at)
        nose(b, at)
        hat(b, turn(34, 18, -9))
        scratch(b)
        drop(b, 8, 8)
    else:
        coat(b, 36)
        ears(b, at, False)
        head(b, at)
        bird(b, 12, 58, -8, 0.78)
        beast(b, 58.4, 56, 4, 0.82)
        b.grid(ex - 7, ey - 6, SLY, EYE)
        b.grid(fx - 5, fy - 5, SLY_FAR, EYE)
        grin(b, at)
        nose(b, at)
        hat(b, turn(37, 17.6, 3))
        rubbing(b)
    return b


def main() -> None:
    put("batlord", [(m, lambda m=m: face(m)) for m in MOODS], book="faces_belltower")


if __name__ == "__main__":
    main()
