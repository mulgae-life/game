"""불타는 호랑이의 대화창 얼굴.

실행: python3 tools/art/face_flametiger.py [--preview 폴더]
결과: public/assets/face_flametiger.png(72x72, normal·ash), sheets/faces_burntpass.json
색과 장식은 몸 그림(tiger_flametiger.py의 첫 줄과 불이 꺼진 셋째 줄)을 따른다. 왼쪽을 본다. 빛은 왼쪽 위.
"""
from __future__ import annotations

import math
from collections.abc import Callable, Sequence

import numpy as np

from faces_boss import BL, BR, DI, FI, FOX, HA, IV, LA, LE, P, PA, RED, RO, ROSE, WHITE, XX, YY, Bust, Mask, Ramp, area, curve, oval, put
from pix import INK
from tiger_flametiger import Tongue, plug, tongue

Turn = Callable[..., tuple[float, ...]]
Pts = Sequence[Sequence[float]]
MOODS = ("normal", "ash")
FLAME = [FI[1], FI[2], FI[3], FI[4]]
FUR = {"normal": [FOX[0], FOX[1], FOX[2], FOX[3]], "ash": [FOX[0], LA[3], LA[4], LA[4]]}
SHADE ={"normal": [FOX[0], FOX[0], FOX[1], FOX[2]], "ash": [LA[0], FOX[0], LA[3], LA[4]]}
PALE = {"normal": [PA[0], PA[2], PA[3], IV[3]], "ash": [RO[4], RO[5], IV[2], IV[3]]}
SOOT = [HA[0], HA[1], HA[2], HA[3]]
SMOKE = [RO[3], RO[4], IV[2], IV[3]]
NOSE = [RED[0], ROSE[0], ROSE[1], ROSE[2]]
CLOVE = [IV[1], IV[2], IV[3], WHITE]
SIZE = 0.92  # 머리 도안을 줄여 불길이 설 자리를 낸다

KING = [
    "..KKKKKKKKK",
    "..KKKKKKKK.",
    ".....KK....",
    "..KKKKKKK..",
    ".....KK....",
    ".....KK....",
    ".KKKKKKKKKK",
    "KKKKKKKKKK.",
]

# K 테두리와 눈동자, y 눈알, Y 밝은 쪽, o 눈꺼풀 그늘, w 반짝임
EYE = {"K": INK, "y": BR[3], "Y": FI[4], "o": BR[2], "w": WHITE}
GLARE = [
    "..............KK",
    "...........KKKKK",
    ".......KKKKKKKKK",
    "...KKKKKKKKKooK.",
    "KKKKKKKKKoooyyK.",
    "KKKKwwKKKyyyyyYK",
    "KyyKwwKKKyyyyyYK",
    "KyyKKKKKKyyyyYYK",
    ".KyyKKKKyyyyYYK.",
    ".KKyyyyyyyYYYKK.",
    "...KKyyyYYKKK...",
    ".....KKKKK......",
]
GLARE_FAR = [
    "KK.......",
    "KKKKK....",
    "KKKKKKKK.",
    ".KoKKKKKK",
    "KooKwwKKK",
    "KyyKwwKyK",
    "KyyKKKKyK",
    "KYyyKKyyK",
    ".KYyyyyK.",
    "..KKKKK..",
]
# 눈꺼풀이 처진 채 눈치를 본다
MEEK = [
    "...KKKKKKKK.....",
    ".KKKKKKKKKKKKK..",
    "KKooKKKKKKoooKKK",
    "KyyKwwKKKKyyyyKK",
    "KyyKwwKKKKyyyYK.",
    ".KyyKKKKKyyYYK..",
    "..KKyyyyyYKKK...",
    "....KKKKKK......",
]
MEEK_FAR = [
    "..KKKKK..",
    ".KKKKKKK.",
    "KKoKKKKKK",
    "KyKwwKKyK",
    "KyKwwKKyK",
    ".KyKKKyK.",
    "..KKKKK..",
]

SWEAT = ["..K..", ".KbK.", ".KbK.", "KbbbK", "KwlbK", "KblbK", ".KKK."]


def turn(deg: float, cx: float, cy: float, dx: float = 0, dy: float = 0) -> Turn:
    """머리 도안을 (cx, cy) 둘레로 줄이고 기울여 옮기는 자리바꿈. 셋째 값은 그대로 넘긴다"""
    c, s = SIZE * math.cos(math.radians(deg)), SIZE * math.sin(math.radians(deg))
    return lambda x, y, *k: (cx + dx + (x - cx) * c - (y - cy) * s, cy + dy + (x - cx) * s + (y - cy) * c, *k)


# ---------------------------------------------------------------- 불과 연기
def blaze(b: Bust, tongues: Sequence[Tongue], ramp: Ramp = FLAME) -> Mask:
    """불의 혀를 한 덩어리로 묶는다. 안쪽 층일수록 짧고 가늘고 밝다"""
    whole = np.zeros_like(b.on)
    for k, c in enumerate(ramp):
        reach, thick = (1, 0.82, 0.62, 0.4)[k], (1, 0.68, 0.42, 0.22)[k]
        m = np.zeros_like(b.on)
        for t, w in tongues:
            s = curve(t)
            u = np.linspace(0, 1 / reach, len(s))
            s, u = s[u <= 1], u[u <= 1]
            r = np.maximum(0.6, w * thick * (1 - u) ** 0.62 * (0.72 + 0.4 * np.sin(math.pi * np.minimum(1, u * 1.7))))
            m |= (np.hypot(XX[..., None] - s[:, 0], YY[..., None] - s[:, 1]) <= r).any(-1)
        if k == 0:
            m = whole = plug(m, 60)
            b.sep(m, INK)
        b.fill(m, c)
    return whole


def puff(b: Bust, x: float, y: float, r: float) -> None:
    """연기 뭉치"""
    m = oval(x - 0.7 * r, y + 0.3 * r, 0.7 * r, 0.7 * r) | oval(x + 0.8 * r, y + 0.25 * r, 0.75 * r, 0.75 * r) | oval(x, y - 0.4 * r, 0.9 * r, 0.9 * r) | oval(x, y + 0.45 * r, 0.8 * r, 0.6 * r)
    b.form(m, SMOKE, r, 0.05, INK, soft=1)


def wisp(b: Bust, pts: Pts, w: float = 1.7) -> None:
    """가느다랗게 꼬불거리는 연기"""
    b.form(b.strand(pts, [0.6, w * 0.8, w, w * 0.8, 0.5]), SMOKE[1:], 2, 0.05, INK, soft=1)


# ---------------------------------------------------------------- 몸과 마늘
def stripe(b: Bust, pts: Pts, w: float, m: Mask, lit: bool) -> None:
    """숯이 된 줄무늬. 불이 살아 있으면 가운데가 갈라져 속불이 비친다"""
    b.fill(b.strand(pts, [w, w * 0.85, 0.4]), HA[0], m)
    if lit:
        s = curve(pts)
        core = s[int(len(s) * 0.1) : int(len(s) * 0.62)]
        for k, c in ((0.42, FI[1]), (0.2, FI[3])):
            d = np.hypot(XX[..., None] - core[:, 0], YY[..., None] - core[:, 1])
            b.fill((d <= max(0.5, w * k)).any(-1), c, m)


def garlic(b: Bust, x: float, y: float) -> None:
    """마늘 한 통. (x, y)는 꼭지"""
    b.form(b.strand([(x + 0.6, y - 2), (x, y + 2)], [1, 1.2]), LE[2:4], 1, 0.1, INK, soft=1)
    m = area((x, y + 1), (x + 2, y + 3.4), (x + 6, y + 8), (x + 5, y + 13), (x, y + 14.4), (x - 5, y + 13), (x - 6, y + 8), (x - 2, y + 3.4))
    b.form(m, CLOVE, 6, 0.1, INK)
    for dx in (-3, 0.4, 3.6):
        b.line([(x + dx * 0.2, y + 4), (x + dx, y + 9), (x + dx * 0.8, y + 12)], P["purple"][3], m)


def body(b: Bust, mood: str) -> None:
    lit = mood == "normal"
    chest = area((13, 76, 1), (17, 62), (30, 54), (46, 54), (50, 76, 1))
    b.form(chest, SHADE[mood], 12, -0.1, INK)
    back = area((41, 76, 1), (44, 62), (52, 53), (61, 53), (68, 60), (70, 76, 1))
    b.form(back, FUR[mood], 13, 0.02, INK)
    for pts, w in (
        ([(63, 51), (60, 58), (55, 62)], 1.9), ([(71, 60), (65, 64), (58, 67)], 2), ([(72, 69), (66, 71), (60, 74)], 1.8),
        ([(42, 64), (47, 67), (52, 68)], 1.6),
    ):
        stripe(b, pts, w, back, lit)


def necklace(b: Bust) -> None:
    """목에 두른 마늘 한 접"""
    rope = b.form(b.strand([(17, 60), (30, 65), (44, 64), (56, 56)], [2] * 4), PA[:3], 2.4, 0.05, INK, soft=1)
    for x, y in ((24, 63), (33, 66), (37, 66), (48, 62)):
        b.line([(x - 1, y - 2), (x + 1, y + 2)], DI[2], rope)
    garlic(b, 26, 65)
    garlic(b, 56, 56)
    garlic(b, 42, 63)


# ---------------------------------------------------------------- 머리
def ear(b: Bust, x: float, y: float, r: float, rot: float, flat: float = 0.94) -> None:
    """테두리가 타서 검은 둥근 귀. flat이 작을수록 납작하게 눕는다"""
    b.form(oval(x, y, r, r * flat, rot), SOOT[:3], r, 0.06, INK)
    b.form(oval(x - 0.6, y + 1.2, r * 0.62, r * flat * 0.64, rot), [RED[0], *ROSE[:2]], r * 0.7, 0.02, soft=1)


def smudge(b: Bust, x: float, y: float, rx: float, ry: float) -> None:
    """검댕"""
    b.fill(oval(x, y, rx, ry, -24), RO[2], b.on)
    b.fill(oval(x + 0.6, y + 0.6, rx * 0.6, ry * 0.6, -24), RO[1], b.on)


def fang(b: Bust, h: Turn, x: float, y: float, w: float, ln: float) -> None:
    """송곳니. ln이 음수면 위로 솟는다"""
    m = area(h(x - w / 2, y, 1), h(x + w / 2, y, 1), h(x + w / 4, y + ln * 0.6), h(x, y + ln, 1), h(x - w / 2.4, y + ln * 0.6))
    b.sep(m, INK)
    b.fill(m, WHITE)
    b.fill(m & (XX > h(x, y)[0] + w * 0.2), IV[2])


def snarl(b: Bust, h: Turn) -> None:
    """이를 드러낸 입. 목구멍에서 불빛이 샌다"""
    m = area(h(8, 48, 1), h(13, 47.4), h(20, 50), h(28, 47), h(38, 45.6, 1), h(38.4, 50), h(33, 57), h(22, 59.6), h(12, 57), h(8.6, 52))
    b.fill(m, FI[0])
    b.sep(m, INK)
    for rx, ry, c in ((11.6, 4.8, FI[1]), (9.6, 3.6, FI[2]), (7, 2.4, FI[3]), (4, 1.3, FI[4])):
        b.fill(oval(*h(22.4, 54), rx, ry), c, m)
    # 앞니
    for x in (15.8, 19, 22.2, 25.4):
        fang(b, h, x, 49.4 if x < 24 else 48.6, 2.6, 2.8)
    for x in (17, 20.6, 24.2):
        px, py = (round(v) for v in h(x, 58))
        b.grid(px - 2, py - 1, [".KKK.", "KwwvK", "KwwvK", "KKKKK"], {"K": INK, "w": WHITE, "v": IV[2]})
    fang(b, h, 13, 58, 3.2, -4.6)
    fang(b, h, 28.6, 58.6, 3.6, -5)
    fang(b, h, 11.4, 48, 3.8, 7)
    fang(b, h, 32.4, 47, 4.6, 8)
    b.line([h(8, 48), h(13, 47), h(20.4, 49.6), h(28, 46.6), h(38, 45.4), h(41, 43)], INK)


def wobble(b: Bust, h: Turn) -> None:
    """삐뚤빼뚤 다문 입에서 송곳니 하나만 비어져 나왔다"""
    way = [h(x, y) for x, y in ((6, 53), (9.4, 50), (13.6, 52), (18, 49.6), (22.6, 52.6), (27.4, 50), (32, 53), (36.4, 50.8), (41, 55))]
    b.line(way, INK)
    b.line([(x, y + 1) for x, y in way[3:-1]], INK)
    x, y = (round(v) for v in h(15.4, 52))
    b.grid(x - 2, y, ["KwwwK", "KwwvK", "KwwvK", ".KwK.", "..K.."], {"K": INK, "w": WHITE, "v": IV[2]})


def head(b: Bust, mood: str, h: Turn) -> None:
    lit = mood == "normal"
    fur, pale = FUR[mood], PALE[mood]
    if lit:
        ear(b, *h(13, 18), 7.4, 0)
        ear(b, *h(47, 17), 8.8, 0)
    else:  # 기가 죽어 귀가 옆으로 눕는다
        ear(b, *h(8, 22.4), 7.6, -34, 0.72)
        ear(b, *h(53, 20), 9.4, 28, 0.7)
    # 볼털
    for pts, w in (
        ([(47, 37), (57, 36), (66, 30)], 6), ([(46, 44), (57, 46.4), (67, 45)], 6), ([(42, 50), (51, 55), (60, 57.4)], 5.6),
        ([(12, 41), (6, 43), (2, 41)], 4), ([(13, 47), (7, 51), (3, 52)], 4),
    ):
        b.form(b.strand([h(x, y + (0 if lit or i == 0 else i * 2)) for i, (x, y) in enumerate(pts)], [w, w * 0.78, 0.4]), pale, 5, 0.02 if lit else 0.12, INK, soft=2)
    skull = area(*(h(*q) for q in ((5.4, 38), (8, 27), (16, 19.6), (29, 16.8), (43, 19), (53, 27), (55.4, 38), (50, 50), (34, 56), (14, 52))))
    b.form(skull, fur, 15, 0.1, INK)
    b.form(oval(*h(45, 47), 11, 9), pale, 9, 0.08, clip=skull)
    for pts, w in (
        ([(57, 31), (51, 32), (46, 30)], 1.8), ([(58, 39), (52, 41), (46, 39.6)], 1.8), ([(56, 48), (51, 48), (46, 46)], 1.6),
        ([(50, 20), (45, 23.4), (39, 23.6)], 1.7), ([(4, 33), (7.6, 34.4), (10, 33.6)], 1.3),
    ):
        stripe(b, [h(*q) for q in pts], w, skull, lit and w > 1.5)
    # 눈 둘레의 흰 털
    b.form(oval(*h(38.4, 34), 11, 9), pale[1:], 8, 0.08, clip=skull)
    b.form(oval(*h(12.6, 35), 6.6, 7.6), pale[1:], 6, 0.08, clip=skull)
    # 턱과 주둥이
    drop = 0 if lit else -4
    chin = area(*(h(*q) for q in ((9, 50), (22, 48), (38, 48), (37, 58 + drop), (28, 63.4 + drop), (17, 63 + drop), (10, 58 + drop))))
    b.form(chin, pale, 7, 0.02 if lit else -0.04, INK)
    b.form(oval(*h(14, 45), 10, 7.4), pale, 7, 0.12 if lit else 0.24)
    b.form(oval(*h(29.6, 45), 13, 8), pale, 8, 0.12 if lit else 0.24)
    (snarl if lit else wobble)(b, h)
    # 콧등과 코
    b.form(b.strand([h(23, 26), h(20.6, 38)], [4.4, 5.4]), fur, 5, 0.14, soft=2)
    if lit:
        for y in (33, 36):
            b.line([h(16, y), h(20.4, y + 1.4), h(25, y - 0.4)], fur[0])
    nose = area(*(h(*q) for q in ((12.4, 40), (15, 37.4), (20, 36.6), (25, 37.4), (27.4, 40), (24, 43.6), (19.6, 45.4), (15.4, 43.6))))
    b.form(nose, NOSE, 6, 0.08, INK)
    for x in (16, 22.6):
        b.fill(oval(*h(x, 41.8), 1.8, 0.9), INK, nose)
    b.line([h(19.6, 46), h(19.8, 49)], INK)
    x, y = h(18, 18.6)
    b.grid(round(x), round(y), KING, {"K": HA[0]})
    for x, y in ((7.6, 44), (10, 46), (32, 43), (35, 45)):
        px, py = h(x, y)
        b.px(HA[1], (round(px), round(py)))
    near, far = (GLARE, GLARE_FAR) if lit else (MEEK, MEEK_FAR)
    x, y = h(30, 26 if lit else 29)
    b.grid(round(x), round(y), near, EYE)
    x, y = h(8, 28 if lit else 30)
    b.grid(round(x), round(y), far, EYE)


def mane(b: Bust) -> None:
    """머리를 두른 불갈기"""
    blaze(b, [
        tongue(57, 58, 20, 11, 6, 30), tongue(8, 53, 160, 6, 4.4, -30), tongue(8, 44, 112, 14, 5.4, -26), tongue(9, 32, 100, 21, 6.4, 24),
        tongue(55, 50, 34, 16, 7, 34), tongue(53, 42, 46, 22, 8, 34), tongue(51, 34, 56, 27, 9, 30),
        tongue(20, 25, 98, 18, 7, -30), tongue(47, 28, 72, 29, 9.8, -26), tongue(30, 24, 82, 23, 8.6, 32),
    ])


def normal() -> Bust:
    b = Bust()
    h = turn(0, 5, 64)
    body(b, "normal")
    mane(b)
    necklace(b)
    head(b, "normal", h)
    for q in ([(38, 44), (46, 42.4), (54, 39)], [(38, 47), (47, 48), (56, 46.6)]):
        b.line([h(*p) for p in q], HA[1])
    return b


# ---------------------------------------------------------------- 불이 꺼진 뒤
def lock(b: Bust, pts: Pts, w: float) -> None:
    """젖은 듯 처진 털 한 가닥"""
    b.form(b.strand(pts, [w * 0.8, w, w * 0.9, 0.5]), SOOT, w, 0.06, INK, soft=1)


def ash() -> Bust:
    b = Bust()
    h = turn(-5, 5, 64, 6.6, 1)
    wisp(b, [h(28, 14), (33, 15), (28, 11), (32, 7), (29, 2)], 1.9)
    body(b, "ash")
    for pts, w in (
        ([(48, 24), (58, 25), (64, 36), (64, 54)], 5), ([(50, 34), (58, 40), (61, 50), (59, 66)], 5),
        ([(10, 28), (5, 33), (3.6, 40), (5, 48)], 3),
    ):
        lock(b, [h(*q) for q in pts], w)
    necklace(b)
    head(b, "ash", h)
    for x, y, rx, ry in ((47, 44.6, 4, 2.6), (9, 44.4, 2.6, 1.9)):
        smudge(b, *h(x, y), rx, ry)
    # 안쪽 끝이 들린 눈썹
    b.fill(b.strand([h(31, 26), h(37, 25.6), h(47, 31)], [1.2, 1.4, 0.6]), INK)
    b.fill(b.strand([h(16.4, 27), h(12, 27.4), h(7, 31)], [1, 1.2, 0.6]), INK)
    # 정수리에서 흘러내린 앞머리
    for pts, w in (([(31, 15), (37, 13.4), (43, 16), (45, 23)], 3), ([(28, 15), (20, 14), (14.6, 17), (13, 24)], 2.8), ([(29, 13), (33, 15), (35, 19), (33.6, 26)], 2.6)):
        lock(b, [h(*q) for q in pts], w)
    x, y = (round(v) for v in h(51, 27))
    b.grid(x, y, SWEAT, {"K": INK, "b": BL[3], "l": BL[4], "w": WHITE})
    # 타 버린 볼수염 끝에서 연기만 난다
    x, y = h(64, 46)
    wisp(b, [(x, y), (x + 3, y - 6), (x - 1, y - 11), (x + 3, y - 17), (x + 1, y - 24)])
    x, y = h(1, 45)
    wisp(b, [(x, y), (x - 2.4, y - 5), (x - 0.6, y - 10), (x - 3, y - 15), (x - 1.6, y - 21)], 1.4)
    puff(b, 62, 10, 3.6)
    puff(b, 7, 13, 3)
    return b


def main() -> None:
    put("flametiger", list(zip(MOODS, (normal, ash))), book="faces_burntpass")


if __name__ == "__main__":
    main()
