"""수리 어미의 대화창 얼굴.

실행: python3 tools/art/face_eagle.py [--preview 폴더]
결과: public/assets/face_eagle.png(72x72, 두 표정), sheets/faces_cliffnest.json(표정 순서)
색과 장식은 den_cliffnest.py의 몸 그림과 같다.
"""
from __future__ import annotations

import math
from collections.abc import Callable, Sequence

from faces_boss import BR, DI, FF, FI, IV, P, RED, ROSE, WA, WHITE, XX, YY, Bust, area, oval, put, tufts
from pix import INK

PLUM = [DI[0], DI[1], DI[2], DI[3]]
HEAD = [DI[0], DI[1], DI[2], DI[3], DI[4]]
RUFF = [DI[0], DI[2], DI[3], DI[5]]
SNOW = [IV[1], IV[2], IV[3], WHITE]
HOOK = [BR[1], BR[2], BR[3], FI[4]]
QUILT = [ROSE[0], ROSE[1], ROSE[2]]
SHELL = [WA[3], WA[4], FF[3], WHITE]
GLOW = P["glow"][0]
MOODS = ("normal", "soft")
Pt = tuple[float, float]
At = Callable[..., tuple[float, ...]]

# 눈 색: K 테두리와 눈동자, y 노란 눈, Y 밝은 쪽, o 눈꺼풀 그늘, w 반짝임, d 눈꺼풀, D 눈꺼풀의 밝은 쪽
EYE = {"K": INK, "y": BR[3], "Y": FI[4], "o": BR[2], "w": WHITE, "d": DI[2], "D": DI[3]}
GLARE = [
    ".............KK",
    "..........KKKKK",
    ".......KKKKKooK",
    "....KKKKKKooyyK",
    ".KKKKKKKKooyyyK",
    "KKoKwwKKKyyyyYK",
    "KyyKwKKKKyyyYYK",
    "KyyKKKKKKyyyYK.",
    ".KyyKKKKyyyYYK.",
    "..KyyyyyyyYKK..",
    "...KKKKKKKK....",
]
GLARE_FAR = [
    "KK......",
    "KKKK....",
    "KKKKKK..",
    "KKwKKKKK",
    "KKKKKyyK",
    "KKKKKyyK",
    "KyKKyyYK",
    ".KyyYYK.",
    "..KKKK..",
]
FOND = [
    "....KKKKKKK....",
    "..KKDDDDDddKK..",
    ".KDDDKKKKKKddK.",
    "KDKKKKKKKKKKKKK",
    "KKKoooKKKKKKoKK",
    "KKyyyKKwwKKKKyK",
    "KyyyyKKwwKKKKyK",
    "KyyyyKKKKKKKKyK",
    "KYyyyyKKKKwKyYK",
    ".KYyyyyKKKKyYK.",
    "..KKYYyyyyYKK..",
    "....KKKKKKK....",
]
FOND_FAR = [
    "..KKKK..",
    ".KDDddK.",
    "KDKKKKdK",
    "KKoKKKKK",
    "KyyKwwKK",
    "KyyKwwKK",
    "KYyKKKKK",
    ".KyKKKK.",
    "..KKKK..",
]
PEEK = [
    "..KK...KK...KK.",
    ".KKKKKKKKKKKKKK",
    "KKwwwwKKKwwwwK.",
    "KwKKwwwKwKKwwwK",
    "KwKKwwwKwKKwwwK",
    ".KwwwwKKKwwwwKK",
    "KKKKKKKKKKKKKK.",
    "..KK..KKK...K..",
]


def turn(cx: float, cy: float, deg: float, k: float = 1) -> At:
    """(cx, cy)를 원점으로 deg만큼 돌리고 k배 한 자리"""
    c, s = k * math.cos(math.radians(deg)), k * math.sin(math.radians(deg))
    return lambda x, y, *k: (cx + c * x - s * y, cy + s * x + c * y, *k)


def lock(at: At, x: float, y: float, dx: float, dy: float, w: float) -> tuple[float, float, float, float, float]:
    """머리와 함께 도는 깃 한 가닥"""
    (x0, y0), (x1, y1) = at(x, y), at(x + dx, y + dy)
    return x0, y0, x1 - x0, y1 - y0, w


def bundle(b: Bust, at: At, peek: bool) -> None:
    """포대기에 업힌 알. 원점은 알의 가운데"""
    shell = area(*(at(x, y) for x, y in [(0, -14.6), (7.4, -10), (10.6, 0), (8.6, 10), (0, 14), (-8.6, 10), (-10.6, 0), (-7.4, -10)]))
    b.form(shell, SHELL, 9, 0.12, INK)
    for x, y in ((-6, -1), (1, -4), (6, 0), (3, 4), (-3, 5)):
        px, py = (round(v) for v in at(x, y))
        b.grid(px, py, ["dd", "d."], {"d": DI[2]})
    if peek:
        x, y = (round(v) for v in at(-0.4, 0.6))
        b.grid(x - 7, y - 3, PEEK, {"K": INK, "w": WHITE})
    # 배냇모자
    cap = area(at(-9.6, -5, 1), at(-8, -12), at(0, -17), at(8, -12), at(9.8, -5, 1), at(5, -7), at(0, -7.6), at(-5, -7))
    b.form(cap, HOOK, 6, 0.06, INK)
    for k in (-5, 0, 5):
        b.line([at(k, -7), at(k * 0.8, -12), at(k * 0.3, -16)], BR[1], cap)
    b.form(oval(*at(0, -17.6), 3.1, 2.9), RED[1:], 3, 0.1, INK, soft=1)
    # 누빈 포대기
    quilt = area(*(at(x, y) for x, y in [(-15, 7), (-6, 12), (4, 12), (9, 9), (11, 20), (13, 44), (-16, 44), (-17, 22)]))
    b.form(quilt & (XX <= 70), QUILT, 9, 0.02, INK)
    for x, y in ((-9, 20), (0, 18), (8, 18), (-4, 27), (5, 26), (9, 33), (0, 35)):
        px, py = (round(v) for v in at(x, y))
        if px > 68:
            continue
        b.px(GLOW, (px, py - 1), (px - 1, py), (px + 1, py), (px, py + 1))
        b.px(BR[2], (px, py))
    b.form(b.strand([at(-14.6, 7), at(-6, 11), at(3, 11), at(8, 8.4)], [2.4] * 4), IV[1:], 2.6, 0.08, INK, soft=1)


def chest(b: Bust) -> None:
    """가슴과 앞치마 말기, 포대기 띠의 매듭"""
    body = area((13, 78, 1), (14, 66), (20, 54), (32, 48), (43, 50), (52, 62), (58, 78, 1))
    b.form(body, PLUM, 14, 0.04, INK)
    band = b.strand([(12, 66), (24, 68), (40, 67.4), (58, 62)], [3.4] * 4)
    b.form(band, QUILT, 4, 0.02, INK, soft=1)
    b.line([(30, 66), (42, 65.4), (56, 61)], GLOW, band)


def knot(b: Bust, x: float, y: float) -> None:
    """포대기 띠의 나비매듭"""
    for pts in ([(x, y), (x - 4, y + 5), (x - 5, y + 12)], [(x + 1, y), (x + 5, y + 5), (x + 7, y + 12)]):
        b.form(b.strand(pts, [2, 2.8, 3]), QUILT, 3, 0.04, INK, soft=1)
    for s in (-1, 1):
        loop = area((x, y - 1), (x + s * 5, y - 5), (x + s * 10, y - 5), (x + s * 11, y), (x + s * 9, y + 4), (x + s * 4, y + 3))
        b.form(loop, QUILT, 4, 0.06, INK, soft=1)
        b.line([(x + s * 4, y - 0.6), (x + s * 7.6, y - 0.6)], INK, loop)
    b.form(oval(x, y, 3, 3.2), QUILT, 3, 0.16, INK, soft=1)


def shoulder(b: Bust, d: float) -> None:
    """참수리처럼 흰 어깨. d는 내려간 정도"""
    m = area((49, 78, 1), (47, 68 + d), (50, 60 + d), (57, 57 + d), (64, 60 + d), (68, 68 + d), (70, 78, 1))
    b.form(m, SNOW, 9, 0.06, INK)
    for x, y in ((54, 66), (60, 65), (57, 70), (63, 70)):
        b.line([(x - 2, y + d), (x, y + d + 2), (x + 2, y + d)], IV[1], m)


def pat(b: Bust) -> None:
    """포대기를 다독이는 날개 끝깃"""
    for pts in ([(62, 68), (66.4, 61), (67.6, 54)], [(58, 68), (54.4, 60), (52, 53)], [(60, 68), (60.4, 58), (59.4, 50)]):
        b.form(b.strand(pts, [3, 3.4, 2]), PLUM, 3.4, 0.12, INK, soft=1)


def wag(b: Bust) -> None:
    """나무라듯 세운 끝깃"""
    b.form(b.strand([(7, 68), (7, 60), (5, 51)], [2.6, 2.6, 1.4]), PLUM, 3, 0.12, INK, soft=1)
    b.form(oval(7.4, 69, 5, 4.4), PLUM, 5, 0.1, INK, soft=1)
    b.line([(4, 68), (6, 67)], INK)
    b.line([(4, 71), (6, 70)], INK)


def bill(b: Bust, at: At, soft: bool) -> None:
    """갈고리 부리. 원점은 머리 가운데"""
    low = area(at(-2, 8), at(-12, 10), at(-21, 10.6, 1), at(-20, 14), at(-10, 16.6), at(0, 14))
    b.form(low, HOOK[:3], 5, 0.02, INK, soft=2)
    up = area(at(-3, -6), at(-12, -9), at(-23, -7), at(-31, 1), at(-34, 11), at(-32, 20, 1), at(-28.4, 13), at(-23, 9.4), at(-13, 9.6), at(-5, 11), at(1, 9 if not soft else 7), at(1, 0))
    b.form(up, HOOK, 9, 0.06, INK, soft=2)
    b.line([at(-10, -6.4), at(-21, -5), at(-28.6, 2)], WHITE, up)
    b.line([at(-19, 0), at(-21, 1.4), at(-21, 2.6)], INK, up)
    if soft:
        # 입꼬리가 올라가 웃는다
        b.line([at(-4, 11), at(0, 9.4), at(2.6, 6)], INK)


def head(b: Bust, at: At, soft: bool) -> None:
    # 뒤통수의 뻗친 깃
    puff = 0 if soft else 1.6
    tufts(b, [lock(at, 12, -7, 12, -6 - puff, 3.8), lock(at, 7, -12, 12, -9 - puff, 4)], RUFF, INK, 0.04, -0.12)
    # 목깃
    tufts(b, [lock(at, x, y, dx, dy, w) for x, y, dx, dy, w in (
        (13, 9, 6, 18, 4.4), (-9, 11, -8, 17, 4.4), (9, 12, 4, 21, 4.8), (-5, 13, -4, 22, 4.8), (3, 14, 0, 24, 5.2))], RUFF, INK, 0.02, 0.06)
    skull = oval(*at(1, 0), 17, 15.8)
    b.form(skull, HEAD, 17, 0.04, INK)
    # 이마의 흰 깃
    front = [(-7, -14), (-9, -14, 1), (-8, -16)] if soft else [(-9, -12), (-14, -11, 1), (-10, -16)]
    b.form(area(*(at(*p) for p in [*front, (-3, -19), (8, -18.6, 1), (3, -15.6), (-3, -14)])), SNOW, 4, 0.12, DI[1], soft=1)
    bill(b, at, soft)


def brow(b: Bust, pts: Sequence[Sequence[float]]) -> None:
    b.form(area(*pts), SNOW[1:], 3, 0.16, DI[0], soft=1)


def face(mood: str) -> Bust:
    b = Bust()
    soft = mood == "soft"
    at = turn(34, 26, 9, 0.92) if soft else turn(33, 25, 0, 0.92)
    bundle(b, turn(60, 34, 2) if soft else turn(59.6, 32, 8), soft)
    chest(b)
    if soft:
        pat(b)
    shoulder(b, 4 if soft else 0)
    head(b, at, soft)
    knot(b, 21, 65)
    if soft:
        b.grid(31, 19, FOND, EYE)
        b.grid(19, 17, FOND_FAR, EYE)
        brow(b, [(32, 14, 1), (38, 13.4), (44, 15), (49, 20, 1), (43, 17.6), (37, 16.6)])
        brow(b, [(17, 17, 1), (20, 13.4), (26, 12, 1), (26, 14.6), (21, 15.8)])
        cheek = oval(43, 34, 4.4, 2.2)
        b.fill(cheek, ROSE[1])
        b.fill(cheek & (YY < 34) & (XX < 44), ROSE[2])
    else:
        b.grid(30, 17, GLARE, EYE)
        b.grid(19, 19, GLARE_FAR, EYE)
        brow(b, [(24, 22, 1), (31, 18.6), (40, 14.6), (48, 9, 1), (47.6, 14), (40, 17.8), (32, 21.4), (26, 24)])
        brow(b, [(14.6, 13, 1), (20, 14), (26, 19, 1), (25, 21.4), (19, 17.4)])
        wag(b)
    return b


def main() -> None:
    put("eagle", [(m, lambda m=m: face(m)) for m in MOODS], book="faces_cliffnest")


if __name__ == "__main__":
    main()
