"""떡 찾는 호랑이의 대화창 얼굴.

실행: python3 tools/art/face_tolltiger.py [--preview 폴더]
결과: public/assets/face_tolltiger.png(72x72, normal·beg), sheets/faces_ricepass.json(표정 순서)
색과 장식은 몸 그림(den_ricepass.py의 왕)을 따른다. 왼쪽을 본다. 빛은 왼쪽 위.
"""
from __future__ import annotations

from collections.abc import Sequence

import numpy as np

from face_cursetiger import Turn, Whisked, spot, tooth, turn
from faces_boss import BL, BR, DI, FOX, HA, IV, N, PA, RED, ROSE, ST, WHITE, XX, YY, Bust, Mask, Ramp, area, curve, grow, oval, put
from pix import INK

Pts = Sequence[Sequence[float]]

FUR = [FOX[0], FOX[1], FOX[2], FOX[3]]
CREAM = [PA[1], PA[3], IV[3], WHITE]
HOAR = [ST[2], ST[3], ST[4], WHITE]  # 허옇게 센 눈썹과 수염
CLOTH = [IV[1], IV[2], IV[3], WHITE]
STRAW = [DI[2], PA[0], PA[1], PA[2]]
MARK = HA[0]
INNER = (XX > 0) & (XX < N - 1) & (YY > 0)  # 칸 가장자리에 외곽선이 설 자리를 남긴다

# K 먹선, y Y 노란 눈동자, w v 흰자, h 반짝임, o O 눈꺼풀, d 처진 눈 밑
EYE = {"K": INK, "y": BR[3], "Y": BR[2], "w": WHITE, "v": IV[2], "h": WHITE, "o": FOX[3], "O": FOX[2], "d": FOX[1]}
# 눈꺼풀은 부릅뜬 척 곧은데 눈 밑이 축 처졌다
STERN = [
    "...KKKKKKKKK...",
    ".KKoooooooOOKK.",
    "KKKKKKKKKKKKKKK",
    "KyyKKKKywwwwwKK",
    "KyyKhKKyywwwwK.",
    "KyyKKKKyywwwvK.",
    ".KYyKKyywwwvK..",
    ".KKYYYywwvvKK..",
    "...KKKKKKKK....",
    "d...........dd.",
    ".ddd......ddd..",
    "....dddddd.....",
]
STERN_FAR = [
    "..KKKKKK..",
    ".KoooooOK.",
    "KKKKKKKKKK",
    "KyKKKywwKK",
    "KyKhKywwK.",
    "KyKKKywvK.",
    ".KYYywvK..",
    "..KKKKK...",
    "d......d..",
    ".dddddd...",
]
# 눈동자가 눈을 가득 채워야 놀란 것이 아니라 조르는 눈이 된다
SPARK = [
    "....KKKKKKK....",
    "..KKKKKKKKKKK..",
    ".KKyKKKKKKywwK.",
    ".KyKKKKKKKKywK.",
    "KyKKhhhhKKKywwK",
    "KyKhhhhhKKKywwK",
    "KyKhhhhhKKKywwK",
    "KyKKhhhKKKKywwK",
    "KyKKKKKKhhKywvK",
    "KyYKKKKKhhKywvK",
    "KyYYKKKKKKYywvK",
    ".KyYYYYYYYywvK.",
    ".KKyyyyyyywvKK.",
    "..KKKwwwvvKKK..",
    "....KKKKKKK....",
]
SPARK_FAR = [
    "...KKKKK...",
    ".KKKKKKKKK.",
    ".KyKKKKywK.",
    "KyKKKKKKywK",
    "KyKhhhKKywK",
    "KyKhhhKKywK",
    "KyKhhhKKywK",
    "KyKKKKhKywK",
    "KyYKKKKYyvK",
    "KyYYYYYYyvK",
    ".KyyyyyyvK.",
    ".KKKwwvKKK.",
    "...KKKKK...",
]


def way(h: Turn, pts: Pts) -> list[tuple[float, ...]]:
    return [h(*p) for p in pts]


# ---------------------------------------------------------------- 옷과 수염
def thatch(b: Bust, c: Sequence[float], r0: float, r1: float, t0: float, t1: float, seed: int, step: float) -> None:
    """목에서 퍼져 내리는 짚 한 켜. 각도는 오른쪽이 0, 아래가 90이다"""
    rng = np.random.default_rng(seed)
    dx, dy = XX - c[0], YY - c[1]
    th, r = np.degrees(np.arctan2(dy, dx)), np.hypot(dx, dy)
    n = np.clip(np.floor((th - t0) / step), 0, 63).astype(int)
    fr = (th - t0) / step - n
    jag, hue = rng.uniform(-2.6, 2, 64), rng.uniform(-0.7, 0.7, 64)
    m = (th >= t0) & (th <= t1) & (r >= r0) & (r <= r1 + jag[n] - 5 * np.abs(fr - 0.5)) & INNER
    b.sep(m, INK)
    t = (r - r0) / (r1 - r0)
    i = np.rint(1.9 + hue[n] - np.where(t < 0.34, 1, 0) - np.where(fr < 0.24, 1, 0) + np.where((t > 0.6) & (th > 50), 0.7, 0))
    for k, col in enumerate(STRAW):
        b.fill(m & (np.clip(i, 0, 3) == k), col)


def torso(b: Bust) -> None:
    """흰 가슴털, 주황 어깨, 등을 덮은 도롱이"""
    m = b.form(area((3, 84, 1), (6, 70), (16, 62), (40, 58), (62, 58), (70, 68), (70, 84, 1)) & INNER, FUR, 12, 0, INK)
    b.form(area((13, 84), (15, 66), (24, 58), (44, 58), (48, 70), (48, 84)), CREAM, 12, 0.1, clip=m)
    for q in ([(3, 70), (8, 70), (12, 73)], [(8, 64), (11, 66), (14, 69)]):
        b.fill(b.strand(q, [1.4, 1.3, 0.4]), MARK, m)
    thatch(b, (40, 30), 26, 46, 34, 80, 6, 7)
    thatch(b, (40, 30), 18, 35, 30, 86, 9, 8)


def beard(b: Bust, h: Turn, drop: float = 0) -> None:
    """턱을 빙 두른 덥수룩한 수염. 한 덩이로 부풀리고 끝만 갈라 놓는다"""
    edge = [(2, 43), (-0.6, 51, 1), (3, 51.6), (0, 59, 1), (5.6, 58), (4.6, 66.4, 1), (12, 63), (14.6, 71, 1), (20, 65), (25.6, 72, 1), (30.4, 64.6), (38, 69.6, 1), (39.4, 61.6), (48.6, 63.6, 1), (47, 55.6), (54.6, 54.6, 1), (49, 42)]
    m = area(*(h(x, y + (drop if y > 50 else 0), *k) for x, y, *k in edge)) & INNER
    b.form(m, HOAR, 9, 0.3, INK)
    for q in ([(6, 52), (5, 58)], [(11, 57), (10, 63)], [(17, 60), (16, 67)], [(23, 61), (25.4, 68)], [(31, 58), (35, 65)], [(38, 54), (43, 60)], [(43, 49), (48, 53)]):
        b.step(b.strand(way(h, [(x, y + drop) for x, y in q]), [1, 0.5]), HOAR, -1, m)
    for q in ([(8, 55), (7.4, 60)], [(14, 60), (14, 66)], [(20.4, 60), (21, 63)], [(27, 60), (29, 64)], [(35, 57), (39, 62)]):
        b.step(b.strand(way(h, [(x, y + drop) for x, y in q]), [0.7, 0.5]), HOAR, 1, m)


# ---------------------------------------------------------------- 머릿수건
def knot(b: Bust, h: Turn, sway: float) -> None:
    """목덜미의 매듭과 늘어진 두 자락"""
    for q, w in (([(58, 42), (65, 45), (68, 54)], (2.6, 4.2, 3)), ([(56, 43), (60, 51), (60 + sway, 62)], (2.8, 4.4, 3.4))):
        m = b.form(b.strand(way(h, q), w) & INNER, CLOTH, 4, 0.06, INK, soft=2)
        b.line(way(h, [(x + 0.4, y) for x, y in q[:2]]), CLOTH[0], m)


def scarf(b: Bust, h: Turn) -> None:
    """정수리를 덮고 볼 옆으로 내려와 뒤에서 묶은 할머니의 흰 머릿수건"""
    m = area(*way(h, (
        (3.6, 32, 1), (3.4, 25), (8, 15), (17, 7.4), (30, 4), (43, 6.6), (54, 16), (60, 28), (61.6, 40), (58.6, 45, 1), (54.6, 41), (54, 31), (47.6, 20), (37, 13.4), (25, 12), (14, 15.4), (8, 23), (6.4, 31, 1),
    ))) & INNER
    b.form(m, CLOTH, 8, 0.06, INK)
    for q in ([(57, 39), (52, 24), (42, 13)], [(58.6, 35), (53, 19), (45, 10)], [(6, 26), (10, 17), (16, 12)], [(24, 5), (22, 9), (23, 12)], [(34, 6), (35, 10), (38, 14)]):
        b.step(b.strand(way(h, q), [0.5, 0.9, 0.5]), CLOTH, -1, m)
    # 파란 격자 천으로 기운 자리
    p = area(*way(h, ((40.6, 6.4, 1), (48.4, 11, 1), (45, 17, 1), (37.6, 12.6, 1)))) & m
    ring = grow(p) & ~p & m
    b.fill(ring & ((XX + YY) % 2 == 0), BL[2])
    b.fill(p, BL[4])
    b.fill(p & ((XX + YY) % 4 == 0), WHITE)
    b.fill(p & ((XX - YY) % 4 == 0), BL[3])
    b.form(oval(*h(58, 43), 4.6, 4.2), CLOTH, 4, 0.1, INK, soft=1)


# ---------------------------------------------------------------- 머리
def ear(b: Bust, x: float, y: float, r: float) -> None:
    """검은 테 안에 주황 털이 비치는 둥근 귀"""
    b.form(oval(x, y, r, r) & INNER, [HA[0], HA[1], HA[2]], r, 0.06, INK)
    b.form(oval(x - 0.2, y + 1.6, r * 0.72, r * 0.72), FUR, r * 0.7, 0.05, soft=1)
    b.form(oval(x - 0.4, y + 2.6, r * 0.5, r * 0.54), ROSE, r * 0.5, 0.05, soft=1)


def skull(b: Bust, h: Turn) -> Mask:
    # 볼의 긴 털
    for q, w in (([(48, 38), (56, 44), (59, 52)], 5), ([(44, 46), (51, 54), (52, 62)], 5), ([(10, 40), (4, 42), (1.6, 47)], 3.4), ([(10, 45), (4, 49), (2.4, 55)], 3.6)):
        b.form(b.strand(way(h, q), [w, w * 0.76, 0.5]) & INNER, CREAM, 4.4, 0.08, INK, soft=2)
    m = b.form(area(*way(h, ((5, 36), (7, 24), (16, 15), (30, 12), (44, 16), (54, 27), (56, 39), (50, 50), (34, 56), (14, 52)))) & INNER, FUR, 15, 0.1, INK)
    b.form(oval(*h(42, 48), 14, 8.4), CREAM, 8, 0.1, clip=m)
    for q, w in (
        ([(58, 33), (52, 35), (48, 34.6)], 1.7), ([(57, 41), (51, 42), (47, 40.6)], 1.7), ([(54, 48.6), (49, 48), (46, 46)], 1.3),
        ([(3, 37), (6.6, 38.4), (9, 38)], 1.2), ([(3, 41.6), (6.6, 42.6), (8.6, 42)], 1),
        ([(20, 13), (20.6, 18), (21, 23)], 1.5), ([(27, 12), (26, 18), (24.8, 24)], 1.4), ([(14, 15), (15.4, 19), (17.2, 22.4)], 1.2),
    ):
        b.fill(b.strand(way(h, q), [w, w * 0.9, 0.4]), MARK, m)
    return m


def muzzle(b: Bust, h: Turn) -> None:
    b.form(oval(*h(11.4, 46), 9.4, 6.4), CREAM, 6, 0.18, INK)
    b.form(oval(*h(29.4, 46.4), 12, 7), CREAM, 7, 0.18, INK)
    b.fill(oval(*h(19.6, 46.6), 4.4, 3.6), IV[3])
    for x, y in ((7, 45), (10, 47.4), (13, 45), (28, 47), (32, 45), (35, 48)):
        b.px(DI[2], spot(h(x, y)))


def nose(b: Bust, h: Turn, snarl: bool) -> None:
    b.form(b.strand(way(h, ((22, 26), (20, 38))), [4, 5]), FUR, 5, 0.2, soft=2)
    if snarl:
        for y in (32.4, 35.2):
            b.line(way(h, ((16, y), (20, y + 1.2), (24.6, y - 0.4))), FUR[1])
    m = area(*way(h, ((11.4, 40, 1), (14, 38), (20, 37.4), (26, 38), (28.6, 40, 1), (25, 44.4), (20, 47), (15, 44.4))))
    b.form(m, [ROSE[0], ROSE[1], ROSE[2]], 5, 0.1, INK)
    for x in (16, 23.6):
        b.fill(oval(*h(x, 42.6), 1.9, 0.9), INK, m)
    b.px(WHITE, spot(h(15.6, 39.6)), spot(h(16.6, 39.4)))
    b.line(way(h, ((20, 47), (19.8, 50))), INK)


def brows(b: Bust, h: Turn, up: float) -> None:
    """바깥으로 축 처진 허연 눈썹. up만큼 안쪽 끝이 들린다"""
    for near, items in (
        (True, (([(28, 24.6 - up), (36, 21.4 - up), (46, 25), (53, 33)], 2.4), ([(27, 25.6 - up), (34, 23.6 - up), (43, 26.4 - up * 0.4)], 1.9))),
        (False, (([(17, 24 - up), (11.6, 22 - up), (6.4, 25.4 - up * 0.5), (3.4, 32)], 2.1),)),
    ):
        for q, w in items:
            b.form(b.strand(way(h, q), [w * 0.8, w, w * 0.9, 0.5]) & INNER, HOAR, 2.6, 0.12, ST[0] if near else INK, soft=1)


def whiskers(b: Whisked, h: Turn) -> None:
    b.hairs = [way(h, q) for q in (
        [(37, 43.6), (45, 42), (54, 42.4)], [(37, 47), (45, 47.6), (53, 50.6)], [(5, 44), (2, 43), (-1, 43.4)], [(5, 48), (2, 48.4), (-1, 50)],
    )]


# ---------------------------------------------------------------- 표정
def normal() -> Bust:
    """엄한 척 이를 드러냈지만 눈썹이 처졌다"""
    b = Whisked()
    s = turn(0, 28, 40, 3, 0)
    # 이목구비만 위로 모은다. 그래야 정수리의 수건과 턱수염이 한 칸에 들어온다
    h = turn(0, 28, 40, 3, -4)
    torso(b)
    knot(b, s, 0)
    ear(b, *s(9, 10), 7.4)
    ear(b, *s(47, 8.8), 7.8)
    beard(b, h, 3)
    skull(b, s)
    # 입술을 걷어 올려 드러낸 이. 아랫니 하나가 빠졌다
    # 턱은 가운데만 조금 보인다. 넓게 두르면 수염이 목깃으로 보인다
    b.form(oval(*h(19, 58.6), 8.4, 6), CREAM, 5, 0.04, INK)
    gap = area(*way(h, ((4.6, 47, 1), (12, 50), (20, 49), (29, 50.4), (38, 46.6, 1), (37.6, 54), (30, 60), (20, 61.4), (11, 60), (5.2, 54)))) & INNER
    b.sep(gap, INK)
    b.fill(gap, RED[0])
    bite = curve(way(h, ((3, 54.4), (12, 56), (20, 56), (30, 55.6), (40, 52.4))))
    line = np.interp(XX, bite[:, 0], bite[:, 1])
    b.fill(gap & (YY <= line), WHITE)
    b.fill(gap & (YY > line + 1), IV[3])
    for x in (9, 13, 17, 21, 25, 29, 33):
        b.line(way(h, ((x + (x - 20) * 0.06, 47), (x, 62))), IV[1], gap)
    b.line(bite, INK, gap)
    b.fill(area(*way(h, ((21.6, 57, 1), (24.4, 57, 1), (24.4, 63, 1), (21.6, 63, 1)))) & gap, RED[0])
    muzzle(b, h)
    tooth(b, h, 10.4, 50.4, 4.6, 9)
    tooth(b, h, 29.6, 50.8, 5.2, 9.6)
    b.line(way(h, ((38, 46.6), (40.6, 44), (41, 42))), INK)
    nose(b, h, True)
    b.grid(*spot(h(28, 28)), STERN, EYE)
    b.grid(*spot(h(6, 28.4)), STERN_FAR, EYE)
    brows(b, h, -1)
    scarf(b, s)
    whiskers(b, h)
    return b


def palm(b: Bust, x: float, y: float) -> None:
    """떡을 달라고 위로 편 앞발. (x, y)는 손바닥 가운데"""
    b.form(b.strand([(x + 14, y + 16), (x + 6, y + 6)], [7, 7]) & INNER, FUR, 7, 0, INK)
    for dx, dy in ((-3, -5.4), (4.6, -5.6)):
        b.form(oval(x + dx, y + dy, 3.8, 4) & INNER, FUR, 4, 0.1, INK, soft=1)
        b.form(oval(x + dx, y + dy, 2, 2.2), ROSE[1:], 2, 0.1, soft=1)
    m = b.form(area((x - 11, y - 2), (x - 3, y - 4.4), (x + 7, y - 4), (x + 12.4, y), (x + 11, y + 6), (x + 2, y + 9), (x - 8, y + 6.4)) & INNER, FUR, 6, 0.08, INK)
    b.form(oval(x + 1.6, y - 0.8, 7.4, 2.6), ROSE, 3, 0.2, ROSE[0], clip=m, soft=1)
    for dx, dy in ((-10, -1.4), (-5, 3), (2.6, 4.6)):
        b.form(oval(x + dx, y + dy, 4, 4) & INNER, FUR, 4, 0.12, INK, soft=1)
        b.form(oval(x + dx + 0.2, y + dy - 1, 2, 1.8), ROSE[1:], 2, 0.2, soft=1)


def beg() -> Bust:
    """군침이 한 줄 흐르고 눈이 초롱초롱하다"""
    b = Whisked()
    s = turn(-4, 28, 40, 5, 1)
    h = turn(-4, 28, 40, 5, -3)
    torso(b)
    knot(b, s, 2)
    ear(b, *s(9, 10), 7.4)
    ear(b, *s(47, 9), 7.8)
    beard(b, h, 1)
    skull(b, s)
    # 헤벌어진 입
    b.form(oval(*h(20, 55.4), 8, 5.8), CREAM, 6, 0.04, INK)
    gap = area(*way(h, ((8, 49, 1), (14, 51), (20, 50), (26, 51), (33, 48.6, 1), (30, 55), (20, 58.6), (11.6, 55.4)))) & INNER
    b.sep(gap, INK)
    b.fill(gap, RED[0])
    b.form(oval(*h(20.6, 57.6), 6.4, 3), ROSE, 3, 0.15, clip=gap, soft=1)
    muzzle(b, h)
    tooth(b, h, 11, 51, 3.4, 4.6)
    tooth(b, h, 29, 51, 3.8, 5)
    b.line(way(h, ((37, 48.6), (40, 45.6), (40.4, 43.6))), INK)
    nose(b, h, False)
    # 입꼬리에서 한 줄로 늘어진 군침
    d = b.strand(way(h, ((25.4, 56), (26, 61), (26.4, 66.6))), [0.9, 1.1, 2.9]) & INNER
    b.form(d, [BL[2], BL[3], BL[4], WHITE], 3, 0.04, INK, soft=1)
    b.grid(*spot(h(28, 25)), SPARK, EYE)
    b.grid(*spot(h(5.4, 27)), SPARK_FAR, EYE)
    brows(b, h, 1.4)
    scarf(b, s)
    palm(b, 13, 64)
    whiskers(b, h)
    return b


def main() -> None:
    put("tolltiger", [("normal", normal), ("beg", beg)], book="faces_ricepass")


if __name__ == "__main__":
    main()
