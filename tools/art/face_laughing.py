"""웃는 하이에나의 대화창 얼굴.

실행: python3 tools/art/face_laughing.py [--preview 폴더]
결과: public/assets/face_laughing.png(72x72, normal·quiet), sheets/faces_graveyard.json(표정 순서)
색과 장식은 몸 그림(den_graveyard.py의 웃는 하이에나)을 따른다. 왼쪽을 본다. 빛은 왼쪽 위.
"""
from __future__ import annotations

import math
from collections.abc import Callable, Sequence

import numpy as np

from faces_boss import BR, DI, FOX, HA, IV, LA, P, PA, RED, RO, ROSE, ST, WHITE, XX, YY, Bust, Mask, Ramp, area, curve, oval, put, tufts
from pix import INK

Pt = Sequence[float]
At = Callable[..., tuple[float, ...]]

FUR = [DI[0], DI[1], DI[2], DI[3], DI[4]]
FUR_FAR = [DI[0], DI[0], DI[1], DI[2]]
MUZZLE = [HA[0], HA[1], HA[2], HA[3]]
MANE = [LA[0], LA[1], LA[2], LA[3]]
MANE_BACK = [LA[0], LA[0], LA[1], LA[2]]
HEMP = [PA[0], PA[1], PA[2], PA[3], IV[3]]
PUFFED = [IV[1], IV[2], IV[3], WHITE]
PINK = [ROSE[1], ROSE[2], P["glow"][0], IV[3]]
DRIED = [LA[1], LA[3], FOX[1], FOX[2]]
MOODS = ("normal", "quiet")
SIZE = 0.97  # 머리 도안을 줄여 갈기가 설 자리를 낸다

# K 테두리와 눈동자, w 흰자, v 흰자의 그늘, d·e 눈꺼풀, b 눈 밑의 그늘
EYE = {"K": INK, "w": WHITE, "v": IV[2], "d": DI[1], "e": DI[2], "b": DI[1]}
COLD = [
    "KKKKKKKKKKKKKK",
    ".KKKKKKKKKKKKK",
    ".KeeeddddddddK",
    ".KeddddddddddK",
    ".KKKKKKKKKKKKK",
    ".KwKKKwwwwwvK.",
    ".KwKKKwwwwvK..",
    "..KwwwwwvvK...",
    "...KKKKKKK....",
    "....bbbbb.....",
]
COLD_FAR = [
    "KKKKKKKKK",
    "KKKKKKKK.",
    "KeedddddK",
    "KeddddddK",
    "KKKKKKKKK",
    "KwKKKwwK.",
    "KwKKKwvK.",
    ".KwwwvK..",
    "..KKKK...",
    "...bb....",
]
# 웃느라 가늘게 떴던 눈꺼풀이 풀려 눈동자가 다 드러난다
HOLLOW = [
    "...KKKKKKK...",
    ".KKeeeeddKKK.",
    "KKKKKKKKKKKKK",
    "KwKKKKKwwwwvK",
    "KwKwwKKwwwwvK",
    "KwKwKKKwwwwvK",
    "KwKKKKKwwwvvK",
    ".KwKKKwwwvvK.",
    "..KKwwwvvKK..",
    "...bKKKKKb...",
    ".....bbb.....",
]
HOLLOW_FAR = [
    "..KKKK..",
    "KKeeddKK",
    "KKKKKKKK",
    "KKKKKwwK",
    "KwwKKwwK",
    "KwKKKwwK",
    "KKKKKwvK",
    ".KKKwvK.",
    "..KwvK..",
    "..bKKb..",
    "...bb...",
]


def turn(cx: float, cy: float, deg: float) -> At:
    """머리의 가운데 (cx, cy)에서 잰 자리를 기울여 옮긴다. 셋째 값은 그대로 넘긴다"""
    c, s = SIZE * math.cos(math.radians(deg)), SIZE * math.sin(math.radians(deg))
    return lambda x, y, *k: (cx + x * c - y * s, cy + x * s + y * c, *k)


# ---------------------------------------------------------------- 몸과 목걸이
def hemp(b: Bust, m: Mask, r: float, bias: float = 0) -> None:
    """성글게 짠 삼베"""
    b.form(m, HEMP, r, bias, INK)
    b.step(m & (XX % 4 == 0) & ((YY + (XX // 4) * 2) % 4 < 2), HEMP, -1)


def yugwa(b: Bust, x: float, y: float, rot: float, pink: bool = False) -> None:
    """튀밥을 입힌 길쭉한 유과"""
    m = b.form(oval(x, y, 6.2, 4.4, rot), PINK if pink else PUFFED, 5, 0.1, INK, soft=1)
    rng = np.random.default_rng(int(x * 3 + y))
    b.fill(m & (rng.random(m.shape) < 0.1), ROSE[1] if pink else PA[1])


def gotgam(b: Bust, x: float, y: float) -> None:
    """흰 분이 앉은 납작한 곶감"""
    b.form(oval(x, y, 5.4, 5), DRIED, 5, 0.06, INK, soft=1)
    cx, cy = round(x), round(y)
    b.px(LA[0], (cx, cy), (cx + 1, cy), (cx - 1, cy), (cx, cy - 1), (cx, cy + 1))
    b.px(IV[3], (cx - 3, cy - 1), (cx - 2, cy - 2), (cx + 2, cy + 2), (cx + 3, cy - 1), (cx - 1, cy + 3))


def body(b: Bust, low: float) -> None:
    """맨가슴과 등에 걸친 삼베 두루마기. low만큼 어깨가 처진다"""
    if low:  # 그릇을 내려놓은 먼 팔
        b.form(b.strand([(24, 60), (15, 66), (11, 78)], [6, 6.4, 6.4]), FUR_FAR, 7, 0.02, INK)
    chest = area((17, 76, 1), (20, 62), (30, 52), (46, 50), (56, 58), (56, 76, 1))
    b.form(chest, FUR, 13, -0.08, INK)
    back = area((47, 76, 1), (49, 63 + low), (55, 53 + low), (63, 49 + low), (69, 56 + low), (70.4, 76, 1))
    hemp(b, back, 10, 0.04)
    # 팔을 꿰지 않아 빈 채로 늘어진 소매
    sleeve = area((46, 76, 1), (49, 65 + low), (58, 58 + low), (63.4, 59 + low), (66.4, 66 + low), (67, 76, 1))
    hemp(b, sleeve, 7, 0.06)
    b.line([(59, 62 + low), (61, 68 + low), (60.6, 76)], PA[0], sleeve)


def necklace(b: Bust) -> None:
    b.form(b.strand([(21, 58), (29, 67), (42, 69), (53, 59)], [1.1] * 4), RED[1:3], 2, 0.1, INK, soft=1)
    gotgam(b, 51, 61)
    yugwa(b, 26, 61.6, 60)
    yugwa(b, 43, 66, 66, True)
    gotgam(b, 33.4, 67)


def bowl(b: Bust) -> None:
    """앞으로 내민 놋그릇"""
    b.form(b.strand([(26, 58), (25, 74)], [5, 5]), FUR_FAR, 6, 0, INK)
    x, y = 11.6, 59.6
    b.form(oval(x, y, 10.4, 3), [BR[0], BR[0], BR[1]], 4, 0, INK, soft=1)
    m = area((x - 10.4, y, 1), (x - 6, y + 2.8), (x + 6, y + 2.8), (x + 10.4, y, 1), (x + 9.6, y + 5), (x + 5.4, y + 10.6), (x + 5, y + 16, 1), (x - 5, y + 16, 1), (x - 5.4, y + 10.6), (x - 9.6, y + 5))
    b.form(m, BR, 7, 0.08, INK)
    b.line([(x - 9, y + 5), (x - 4, y + 7), (x + 4, y + 7), (x + 9, y + 5)], BR[1], m)
    b.fill(b.strand([(x - 7, y + 4), (x - 5, y + 7.6)], [0.9, 0.7]), WHITE, m)
    # 그릇 밑을 받친 검은 손
    b.form(oval(23, 69.4, 5, 5), MUZZLE, 5, 0, INK)
    for px, py in ((15, 71.4), (17.4, 67)):
        nail = b.strand([(px, py), (px - 3.2, py - 0.6)], [1.4, 0.9])
        b.sep(nail, INK)
        b.fill(nail, IV[3])
        b.form(b.strand([(23, py + 1.6), (px + 1, py)], [2.6, 2.1]), MUZZLE, 3, 0.2, INK, soft=1)


# ---------------------------------------------------------------- 머리
def mane(b: Bust, h: At, quiet: bool) -> None:
    """이마에서 뒷목으로 넘어가는 갈기. 웃음이 멎으면 끝이 처진다"""
    b.form(b.strand([h(8, -14), h(17, -4), h(15, 14)], [9, 11, 9]), MANE_BACK, 10, 0, INK)
    if quiet:
        back = [(16, -12, 14, 6, 4.4), (18, -4, 12, 14, 4.8), (18, 4, 11, 17, 4.8)]
        front = [(18, -8, 9, 15, 4.4), (18, 2, 8, 16, 4.6), (15, 10, 7, 15, 4.6), (9, 14, 4, 13, 4.4), (3, 16, 0, 12, 4)]
    else:
        back = [(15, -18, 17, -9, 5), (18, -8, 15, -3, 5.4), (18, 3, 15, 6, 5.4), (14, 11, 13, 12, 5.4), (6, 15, 7, 15, 4.8)]
        front = [(17, -13, 11, -5, 5), (18, -3, 12, 2, 5.4), (17, 7, 11, 8, 5.2), (11, 13, 8, 13, 5), (2, 16, 2, 13, 4.4)]
    for spec, ramp, edge in ((back, MANE_BACK, INK), (front, MANE, LA[0])):
        items = []
        for x, y, dx, dy, w in spec:
            p, q = h(x, y), h(x + dx, y + dy)
            # 끝이 칸의 오른쪽 가장자리에서 잘리지 않게 한다
            items.append((p[0], p[1], min(q[0], 69.6) - p[0], q[1] - p[1], w))
        tufts(b, items, ramp, edge, 0.28 if quiet else 0.14, -0.14 if quiet else 0.14)


def forelock(b: Bust, h: At, quiet: bool) -> None:
    """두 귀 사이의 앞머리"""
    if quiet:
        locks = (((6, -15), (11, -23), (19, -25)), ((2, -16), (2, -25), (-8, -25)), ((-3, -15), (-10, -19), (-14, -13)))
    else:
        locks = (((6, -14), (10, -26), (20, -33)), ((1, -14), (0, -26), (6, -34)), ((-4, -13), (-8, -22), (-6, -29)))
    for pts, w in zip(locks, (4.2, 4.4, 3.4)):
        b.form(b.strand([h(*q) for q in pts], [w, w * 0.8, 0.4]), MANE, w, 0.08, INK, soft=1)


def ear(b: Bust, x: float, y: float, rx: float, ry: float, rot: float) -> None:
    m = b.form(oval(x, y, rx, ry, rot), FUR, 8, 0.12, INK)
    b.form(oval(x - 0.4, y + 1.2, rx * 0.64, ry * 0.68, rot), [ROSE[0], ROSE[0], ROSE[1]], 5, 0, clip=m)
    b.fill(oval(x + 0.4, y + 3.4, rx * 0.36, ry * 0.46, rot), HA[1], m)


def speckle(b: Bust, m: Mask, at: Sequence[tuple[float, float, float, float]]) -> None:
    """볼과 목의 얼룩. 위쪽에 붉은 기가 돈다"""
    for x, y, rx, ry in at:
        s = oval(x, y, rx, ry, -20) & m
        b.fill(s, HA[0])
        b.fill(s & ~s[[0, *range(len(s) - 1)]], LA[0])


def grin(b: Bust, h: At, clip: Mask) -> None:
    """귀 밑까지 찢어진 입. 맞물린 톱니 이빨"""
    top = [(-30, 7), (-19, 8), (-7, 7), (6, 2), (17, -9)]
    low = [(17.6, -2), (12, 8), (1, 15), (-13, 17.4), (-26, 14)]
    m = area(*(h(*q) for q in top[:-1]), h(*top[-1], 1), *(h(*q) for q in low)) & clip
    b.sep(m, INK)
    b.fill(m, IV[3])
    # 이빨 끝을 하나씩 짚는다. 짝수는 윗니 사이의 골, 홀수는 윗니의 끝
    zig = [h(*q, 1) for q in (
        (-32, 9), (-28.6, 12.6), (-25.4, 9.6), (-22, 14.4), (-18.4, 10.4), (-14.8, 15), (-11, 10.4), (-7, 14.4), (-3.6, 9.2), (0.8, 12.6),
        (4, 6.6), (8, 8.4), (10.4, 2), (16, 0), (18, -4),
    )]
    under = area(*zig, *((x, y, 1) for x, y in (h(24, 0), h(16, 24), h(-34, 24)))) & m
    b.fill(under, IV[2])
    b.fill(under & ~m[[*range(2, len(m)), -1, -1]], IV[1])
    b.fill(m & ~m[[0, *range(len(m) - 1)]], WHITE)
    b.line(zig, INK, m)
    # 볼을 밀어 올린 입꼬리
    b.line([h(14, -11.6), h(17.6, -11.4), h(20.4, -8.4)], INK, clip)


def shut(b: Bust, h: At, clip: Mask) -> None:
    """처음으로 다문 입. 늘 웃던 자리에는 주름만 남았다"""
    lip = [h(*q) for q in ((-29, 9.6), (-20, 11.4), (-11, 10.6), (-4, 11.6), (0.6, 15))]
    b.line([(x, y + 2) for x, y in lip[1:]], HA[2], clip)
    b.line(lip, INK, clip)
    b.line([(x, y + 1) for x, y in lip[1:4]], INK, clip)
    x, y = h(-22, 11.4)
    b.grid(round(x) - 2, round(y), ["KwwwK", "KwwvK", ".KvK.", "..K.."], {"K": INK, "w": WHITE, "v": IV[2]})
    # 입꼬리가 늘 접히던 자국
    b.line([h(*q) for q in ((6, 11), (11, 5.4), (14, -1))], DI[0], clip)
    b.line([h(*q) for q in ((9.4, 11.4), (13, 7), (14.6, 3))], DI[0], clip)


def face(mood: str) -> Bust:
    b = Bust()
    quiet = mood == "quiet"
    h = turn(38.6, 39.6, -7) if quiet else turn(37, 36, 0)

    def on(*pts: Pt) -> list[tuple[float, ...]]:
        return [h(*q) for q in pts]

    body(b, 3 if quiet else 0)
    mane(b, h, quiet)
    if not quiet:
        bowl(b)
    necklace(b)
    forelock(b, h, quiet)

    # 먼 귀
    x, y = h(-15, -14) if quiet else h(-14, -16)
    far = b.form(oval(x, y, 7, 7.8 if not quiet else 6, -40 if quiet else -14), FUR_FAR, 7, 0.06, INK)
    b.fill(oval(x + 0.4, y + 1.6, 3.6, 4.4 if not quiet else 3, -40 if quiet else -14), HA[1], far)

    skull = area(*on((-17, -2), (-14, -13), (-3, -17.6), (10, -16), (19, -6), (20.6, 7), (13, 17), (-2, 20), (-13, 15)))
    b.form(skull, FUR, 13, 0.12, INK)
    if quiet:
        speckle(b, skull, [(*h(x, y), 1.7, 1.3) for x, y in ((18, 4), (15.4, 10.4), (17, -3), (9.6, 15), (3, 17.6))])
    else:
        speckle(b, skull, [(*h(x, y), 1.7, 1.3) for x, y in ((17.6, 5), (12, 13), (6, 17.6))])

    # 주둥이
    muz = area(*on((-4, -5), (-17, -5), (-27, -5), (-32.4, 0), (-31.4, 9), (-26, 16), (-12, 19), (1, 17), (5, 5)))
    b.form(muz, MUZZLE, 10, 0.14 if quiet else 0.06, HA[0])
    b.sep(muz & ~skull, INK, ~skull)
    head = skull | muz
    # 콧등까지 내려온 누런 털
    b.form(b.strand(on((5, -7), (-9, -4.6), (-21, -5)), [8, 6, 2.2]), FUR, 8, 0.2, clip=head)
    for x, y in ((-25, 4), (-21, 6), (-18, 3), (-14, 5.6)):
        x, y = h(x, y)
        b.px(RO[4], (round(x), round(y)))

    (shut if quiet else grin)(b, h, head)

    # 코
    nx, ny = h(-30, -4.4)
    b.form(oval(nx, ny, 5.8, 4.8), [INK, HA[0], HA[1], HA[2]], 6, 0, INK)
    cx, cy = round(nx), round(ny)
    b.px(ST[3], (cx - 3, cy - 2), (cx - 2, cy - 3), (cx - 1, cy - 3), (cx - 2, cy - 2))

    # 가까운 귀
    if quiet:
        ear(b, *h(15, -14), 9.6, 7, 34)
    else:
        ear(b, *h(13, -18), 9, 9.6, 12)

    near, farther = (HOLLOW, HOLLOW_FAR) if quiet else (COLD, COLD_FAR)
    x, y = h(-0.8, -5) if quiet else h(-1.4, -6)
    b.grid(round(x) - 7, round(y) - 5, near, EYE)
    x, y = h(-13.6, -5) if quiet else h(-13.4, -6)
    b.grid(round(x) - 4, round(y) - 5, farther, EYE)
    if quiet:  # 안쪽 끝이 들린 눈썹
        b.fill(b.strand(on((-6.4, -13.6), (-1, -13.4), (6, -10)), [0.9, 1.3, 0.6]), INK)
        b.fill(b.strand(on((-11.4, -13), (-15, -12), (-18, -8.6)), [0.8, 1, 0.5]), INK)
    return b


def main() -> None:
    put("laughing", [(m, lambda m=m: face(m)) for m in MOODS], book="faces_graveyard")


if __name__ == "__main__":
    main()
