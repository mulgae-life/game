"""피 부자의 대화창 얼굴.

실행: python3 tools/art/face_bloodrich.py [--preview 폴더]
결과: public/assets/face_bloodrich.png(72x72, normal·broke), sheets/faces_mosquito.json(표정 순서)
색과 장식은 몸 그림(den_mosquito.py의 피 부자)을 따른다. 왼쪽을 본다. 빛은 왼쪽 위.
"""
from __future__ import annotations

import math
from collections.abc import Callable, Sequence

import numpy as np

from faces_boss import BL, BR, DI, FI, HA, IV, LE, NI, PA, RED, ROSE, ST, TE, WHITE, XX, YY, Bust, Mask, Ramp, area, curve, oval, put
from pix import INK, PAL

Pt = Sequence[float]
At = Callable[..., tuple[float, ...]]

GLOW = PAL["glow"][0]
SKIN = [NI[3], NI[4], ST[3], ST[4]]
CAP = PAL["purple"][:4]
FUR = [IV[1], IV[2], IV[3], WHITE]
SILVER = [ST[2], ST[3], ST[4], WHITE]
JACKET = [BR[1], BR[2], BR[3], FI[4]]
JACKET_FAR = [BR[0], BR[1], BR[2]]
COVER = [DI[2], DI[3], PA[1], PA[2]]
INNER = (XX > 0) & (XX < 71) & (YY > 0)  # 칸 가장자리에 외곽선이 설 자리를 남긴다

# K 테두리와 눈동자, w 흰자, v 흰자의 그늘, h·l 분홍 눈두덩, b·B 고인 눈물
EYE = {"K": INK, "w": WHITE, "v": IV[2], "h": ROSE[2], "l": ROSE[1], "b": BL[4], "B": BL[3], "s": ST[4]}
# 아래 눈꺼풀까지 밀려 올라간 초승달 눈. 눈동자는 왼쪽을 곁눈질한다
SMILE = [
    "....hhhhhhh....",
    "..hhlllllllhh..",
    ".hlKKKKKKKKKlhK",
    ".KKKKKKKKKKKKKK",
    "KKwwKKKKwwwKKK.",
    "KwwKwwKKKwwwKKK",
    "KwwKwwKKKwwwwK.",
    "KwKKKKKKKKwwwK.",
    "KKKKsssssKKKwK.",
    "KKss.....ssKKK.",
    "K...........K..",
]
SMILE_FAR = [
    "...hhhhh...",
    "K.hllllllh.",
    "KKKKKKKKllh",
    ".KKKKKKKKKl",
    ".KwKKKKwwKK",
    "KKKwwKKKwwK",
    ".KKwwKKKwwK",
    ".KKKKKKKKwK",
    ".KKssssKKKK",
    ".Ks.....sKK",
]
# 눈두덩의 바깥쪽이 처져 울상이 된다
WET = [
    ".hhhhhll......",
    "hhllKKKKKKl...",
    ".lKKwwwwwwKKl.",
    ".KwwwwwwwwwwKl",
    "KwwKKKKKwwwwwK",
    "KwKKwwKKKwwwwK",
    "KwKKwwKKKwwwwK",
    "KwKKKKKKKwwwvK",
    "KwKKKKwKKwwwvK",
    "KbwKKKKKwwwbbK",
    "KBbbbwwbbbbbBK",
    ".KBBbbbbbbBBK.",
    "..KKKKKKKKKK..",
]
WET_FAR = [
    ".....hhhh.",
    "..lKKKKllh",
    "lKKwwwwKKl",
    "lKwwwwwwK.",
    "KwKKKKwwwK",
    "KKKwwKKwwK",
    "KKKwwKKwwK",
    "KKKKKKKwvK",
    "KKKKKwKwvK",
    "KbKKKKwwbK",
    "KBbbwwbbBK",
    ".KBbbbbBK.",
    "..KKKKKK..",
]


def turn(cx: float, cy: float, deg: float, k: float = 1.0) -> At:
    """(cx, cy)를 원점으로 삼아 k배로 키우고 기울인다. 셋째 값은 그대로 넘긴다"""
    c, s = math.cos(math.radians(deg)) * k, math.sin(math.radians(deg)) * k
    return lambda x, y, *z: (cx + x * c - y * s, cy + x * s + y * c, *z)


def near(p: Pt) -> tuple[int, int]:
    return round(p[0]), round(p[1])


def span(pts: Sequence[Pt]) -> np.ndarray:
    """가닥을 따라 잰 자리(0..1)"""
    s = curve(pts)
    return np.hypot(XX[..., None] - s[:, 0], YY[..., None] - s[:, 1]).argmin(-1) / (len(s) - 1)


def fluff(b: Bust, pts: Sequence[Pt], r: float, n: int, ramp: Ramp = FUR, bias: float = 0.1) -> Mask:
    """털을 두른 테. n은 가장자리의 오톨도톨한 뭉치 수"""
    s = curve(pts, n=24)
    t = np.linspace(0, 1, len(s))
    rr = r + 0.5 * np.abs(np.sin(t * math.pi * n)) - 0.2
    m = (np.hypot(XX[..., None] - s[:, 0], YY[..., None] - s[:, 1]) <= rr).any(-1) & INNER
    b.form(m, ramp, r * 1.1, bias, INK, soft=2)
    # 뭉치 사이의 골
    for i in range(1, n):
        p, q = s[int(i / n * (len(s) - 1))], s[min(len(s) - 1, int(i / n * (len(s) - 1)) + 3)]
        ux, uy = (q - p) / (np.hypot(*(q - p)) or 1)
        if uy * uy < 0.98:
            k = r * (0.35 if i % 2 else 0.6)
            b.step(b.strand([(p[0] - uy * r, p[1] + ux * r), (p[0] - uy * (r - k) - ux, p[1] + ux * (r - k))], [0.5, 0.5]), ramp, -1, m)
    return m


def star(b: Bust, p: Pt) -> None:
    """조바위의 금박 무늬"""
    x, y = near(p)
    b.px(BR[2], (x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1))
    b.px(BR[3], (x, y))


def bead(b: Bust, p: Pt, r: float, ramp: Ramp) -> None:
    b.form(oval(*p[:2], r, r) & INNER, ramp, r, 0.1, INK, soft=1)
    x, y = near(p)
    b.px(WHITE, (x - 1, y - 1))


# ---------------------------------------------------------------- 몸
def wings(b: Bust, x: float, y: float) -> None:
    """날 수 없을 만큼 작은 날개"""
    for dx, dy, w in ((9, -17, 4), (13.4, -7, 4)):
        q = [(x, y), (x + dx * 0.55, y + dy * 0.55), (x + dx, y + dy)]
        m = b.strand(q, [1, w, w * 0.8]) & INNER
        b.form(m, SILVER, 5, 0.04, INK, soft=1)
        b.line([(x, y), (x + dx * 1.1, y + dy * 1.1)], ST[2], m)


def clothes(b: Bust, low: float = 0) -> None:
    """석류빛 치마 위의 누런 저고리와 털 달린 초록 배자"""
    far = area((3, 78, 1), (6, 66 + low), (16, 59 + low), (30, 57), (34, 78, 1))
    b.form(far, JACKET_FAR, 9, 0.02, INK)
    side = area((46, 78, 1), (48, 58), (58, 56 + low), (66, 61 + low), (69.6, 70 + low), (69.8, 78, 1)) & INNER
    b.form(side, JACKET, 10, 0.02, INK)
    vest = area((20, 78, 1), (22, 60), (34, 57), (50, 57), (57, 61), (58, 78, 1))
    b.form(vest, LE[:4], 10, 0.02, INK)
    for x, y in ((27, 68), (50, 67)):
        b.px(BR[2], (x - 2, y), (x + 2, y), (x, y - 2), (x, y + 2), (x - 1, y - 1), (x + 1, y + 1), (x + 1, y - 1), (x - 1, y + 1))


def sleeve(b: Bust, pts: Sequence[Pt], w: Sequence[float], ramp: Ramp) -> None:
    m = b.strand(pts, w) & INNER
    b.form(m, ramp, 6, 0.04, INK)


def cuff(b: Bust, p: Pt, q: Pt) -> None:
    fluff(b, [p, q], 2.7, 3)


def finger(b: Bust, pts: Sequence[Pt], gem: str, ramp: Ramp = SKIN[:3], w: float = 2.2, at: float = 0.46) -> None:
    """보석 반지를 낀 손가락"""
    m = b.strand(pts, [w, w, w * 0.8]) & INNER
    b.form(m, ramp, 2.6, 0.08, INK, soft=1)
    t = span(pts)
    b.fill(m & (np.abs(t - at) < 0.1), BR[2])
    b.fill(m & (np.abs(t - at) < 0.1) & ((XX + YY) < (XX + YY)[m].mean()), BR[3])
    s = curve(pts)
    x, y = near(s[int(at * (len(s) - 1))])
    b.px(gem, (x, y), (x, y - 1))


def ledger(b: Bust) -> None:
    """품에 안은 두꺼운 장부. 누런 표지에 붉은 실로 꿰맸다"""
    at = turn(57, 65, 5)
    leaves = area(at(-11, -11, 1), at(9, -13.4, 1), at(9, 14, 1), at(-11, 14, 1)) & INNER
    b.sep(leaves, INK)
    b.fill(leaves, IV[3])
    # 붓은 점 사이를 열여섯 번만 짚으므로 긴 선에는 가운데 점을 더 준다
    b.line([at(-10, -11), at(-10, 2), at(-10, 14)], IV[2], leaves)
    b.line([at(-8, -11), at(-8, 2), at(-8, 14)], IV[1], leaves)
    c = area(at(-6, -12, 1), at(11.6, -13, 1), at(11.6, 16, 1), at(-6, 16, 1)) & INNER
    b.form(c, COVER, 5, 0.06, INK)
    label = area(at(-3.4, -9.4, 1), at(2.6, -9.8, 1), at(2.6, 2, 1), at(-3.4, 2, 1))
    b.sep(label, DI[2], c)
    b.fill(label, IV[3])
    for v in (-7.4, -5, -2.6):
        x, y = near(at(-1, v))
        b.px(RED[2], (x - 1, y), (x, y), (x + 1, y))
    b.line([at(7, -13), at(7, 0), at(7, 14)], RED[2], c)
    for v in (-10.4, -7, -3.6):
        b.line([at(7, v), at(11.4, v)], RED[2], c)


def on_ledger(b: Bust) -> None:
    """장부를 품어 안은 가까운 손"""
    b.form(oval(68, 70, 5, 7) & INNER, SKIN[:3], 5, 0.04, INK, soft=1)
    for pts, gem in (([(67, 71.6), (59, 70), (51.4, 70.6)], RED[3]), ([(67, 67), (60, 64.6), (53, 65)], TE[3])):
        finger(b, pts, gem, w=2.1, at=0.5)


def on_cup(b: Bust, x: float, y: float) -> None:
    """잔의 줄기를 감아쥔 먼 손"""
    b.form(oval(x + 5.4, y + 18.6, 5, 4.6), SKIN[:3], 5, 0, INK, soft=1)
    finger(b, [(x + 6, y + 16), (x, y + 15.4), (x - 4.6, y + 16.2)], RED[3], w=2)


def to_cheek(b: Bust) -> None:
    """볼을 감싼 가까운 손"""
    sleeve(b, [(66, 78), (63, 70)], [6, 6], JACKET)
    b.form(oval(61, 59, 5.4, 5.6), SKIN[:3], 6, 0.06, INK, soft=1)
    for pts, gem in (([(65, 58), (67, 52), (66, 46.6)], WHITE), ([(61, 57), (61.6, 50), (60, 43.6)], TE[3]), ([(57.6, 58), (56, 51.4), (53.6, 46)], RED[3])):
        finger(b, pts, gem, w=2.1, at=0.4)
    cuff(b, (57, 66.4), (67, 65.4))


def tears(b: Bust, pts: Sequence[Pt], w: Sequence[float]) -> None:
    m = b.strand(pts, w)
    b.sep(m, BL[2])
    b.fill(m, BL[4])
    b.line([(x - 0.6, y) for x, y in pts], WHITE, m)


def sheet(b: Bust, x: float, y: float, rot: float, k: float = 1) -> None:
    """흩날리는 장부 종이. 글자 대신 줄만 있다"""
    at = turn(x, y, rot, k)
    m = area(at(-5.4, -7, 1), at(4.6, -6, 1), at(5.4, 7, 1), at(-4.4, 6, 1)) & INNER
    b.sep(m, INK)
    b.fill(m, IV[3])
    b.fill(m & ~area(at(-6.4, -8, 1), at(3.6, -7, 1), at(4.4, 6, 1), at(-5.4, 5, 1)), IV[2])
    for i, v in enumerate((-3.4, 0, 3.4)):
        b.line([at(-3, v), at(3, v + 0.4)], RED[2] if i == 1 else HA[3], m)


def goblet(b: Bust, x: float, y: float) -> None:
    """석류즙이 찰랑이는 잔. (x, y)는 물낯의 가운데"""
    b.form(b.strand([(x, y + 8), (x, y + 20)], [1.5, 1.5]), BR[1:], 2, 0.1, INK, soft=1)
    b.form(oval(x, y + 10.4, 2.9, 1.5), BR[1:], 2, 0.1, INK, soft=1)
    lip = oval(x, y, 7.2, 2.4)
    m = area((x - 7.2, y, 1), (x + 7.2, y, 1), (x + 5.8, y + 5), (x + 1.4, y + 8.4, 1), (x - 1.4, y + 8.4, 1), (x - 5.8, y + 5)) & ~lip
    b.form(m | lip, RED, 6, 0, INK)
    # 앞쪽 테두리의 밝은 선이 있어야 유리잔으로 읽힌다. 검은 선으로 가르면 딸기로 보인다
    b.fill(lip, GLOW)
    b.fill(oval(x, y - 0.6, 6.2, 1.8), RED[1])
    b.fill(oval(x, y, 5, 1.1), RED[2])
    b.fill(b.strand([(x - 4.2, y + 4), (x - 3.2, y + 6)], [0.8, 0.6]), GLOW, m)


# ---------------------------------------------------------------- 머리
def horn(b: Bust, pts: Sequence[Pt], ramp: Ramp) -> None:
    """은가락지를 낀 더듬이. 끝에 금구슬이 달렸다"""
    m = b.strand(pts, [1.5] * len(pts)) & INNER
    b.form(m, ramp, 2, 0.1, INK, soft=1)
    t = span(pts)
    for k in (0.42, 0.7):
        b.fill(m & (np.abs(t - k) < 0.05), IV[3])
    bead(b, pts[-1], 2.6, BR[1:])


def head(b: Bust, at: At) -> Mask:
    """조바위를 쓴 얼굴"""
    m = area(*(at(x, y) for x, y in ((-17.4, -1), (-14, -10), (0, -14.6), (13, -10), (17, 1), (14, 10), (5, 14.8), (-6, 14.4), (-14.6, 9))))
    b.form(m, SKIN, 14, 0.2, INK)
    for u, v, rx, ry in ((-14.4, 7.4, 2.6, 2.4), (9.8, 7.6, 4, 2.6)):
        c = at(u, v)
        s = oval(*c, rx, ry) & m
        b.fill(s, ROSE[2])
        x, y = near(c)
        for i in (-1, 2):
            b.line([(x + i, y - 1), (x + i - 1, y + 1)], ROSE[1], s)
    cap = area(*(at(x, y) for x, y in ((-17.4, -5), (-16, -13), (-8, -20), (3, -21.6), (13, -18), (18.6, -9), (20, 2), (17, 10), (13, 8), (13, 0), (8, -7), (-2, -9.4), (-11, -8))))
    b.form(cap, CAP, 11, 0.02, INK)
    for u, v in ((-10, -14), (1, -16.4), (10.6, -13), (16.6, -4)):
        star(b, at(u, v))
    fluff(b, [at(-17, -4), at(-11, -7), at(-2, -8.8), (at(8, -6.4)), at(13.4, 0.4), at(15, 9)], 3, 14)
    # 이마의 옥
    j = at(-3, -8.6)
    b.fill(oval(*j, 4.6, 4.6), INK)
    b.form(oval(*j, 3.8, 3.8), TE[1:], 4, 0.1, soft=1)
    x, y = near(j)
    b.px(WHITE, (x - 1, y - 2), (x - 2, y - 1))
    return m


def tassel(b: Bust, at: At) -> None:
    """정수리의 산호 구슬"""
    b.form(b.strand([at(3, -20.4), at(3, -22.6)], [2, 2]), BR[1:], 2, 0.1, INK, soft=1)
    bead(b, at(3, -25), 3.2, RED[1:])


def snout(b: Bust, pts: Sequence[Pt]) -> None:
    """은 빨대를 문 살빛 주둥이"""
    m = b.strand(pts, [5.4, 4.2, 2.8])
    b.form(m, SKIN, 5, 0.1, INK, soft=2)


def straw(b: Bust, pts: Sequence[Pt], pleat: float, r: float = 1.7) -> None:
    """은 빨대. pleat는 구부러지는 주름의 자리"""
    m = b.strand(pts, [r] * (len(pts) - 1) + [r * 0.8]) & INNER
    b.form(m, SILVER, 2.4, 0.1, INK, soft=1)
    t = span(pts)
    for i in (-1, 0, 1):
        b.fill(m & (np.abs(t - pleat - i * 0.1) < 0.022), ST[1])


def ring(b: Bust, p: Pt, q: Pt) -> None:
    """주둥이와 빨대 사이의 놋쇠 고리"""
    b.form(b.strand([p, q], [1.1, 1.1]), BR[1:], 2, 0.16, INK, soft=1)


# ---------------------------------------------------------------- 표정
def normal() -> Bust:
    b = Bust()
    at = turn(41, 36, 0, 1.2)
    wings(b, 60, 58)
    clothes(b)
    horn(b, [at(-7, -17), at(-12, -25), at(-20, -27), at(-28, -22)], NI[2:])
    horn(b, [at(8, -18), at(12, -25), at(18, -27.6), at(23, -24)], NI[2:])
    fluff(b, [(23, 54.4), (31, 59), (45, 60.4), (58, 55)], 5, 11)
    bead(b, (36, 69), 3.2, FI[1:4])
    face = head(b, at)
    tassel(b, at)
    ex, ey = near(at(4, 0))
    b.grid(ex - 7, ey - 6, SMILE, EYE)
    ex, ey = near(at(-10.4, 0))
    b.grid(ex - 5, ey - 6, SMILE_FAR, EYE)
    b.line([at(-3, 11.6), at(2, 11.4), at(6.4, 9), at(9, 5)], INK, face)
    goblet(b, 9.4, 53)
    snout(b, [at(-8, 8.2), at(-13, 8.8), at(-17.4, 9.4)])
    straw(b, [(18.4, 47.2), (13, 44.4), (9, 46), (8.4, 53)], 0.45)
    ring(b, (18.4, 45.4), (18.2, 49))
    on_cup(b, 9.4, 53)
    ledger(b)
    on_ledger(b)
    return b


def broke() -> Bust:
    b = Bust()
    at = turn(40, 39, -5, 1.16)
    clothes(b, 2)
    horn(b, [at(-7, -16), at(-15, -20), at(-24, -14), at(-26, -3)], NI[2:])
    horn(b, [at(10, -17), at(17, -19), at(23, -14), at(24, -4)], NI[2:])
    fluff(b, [(22, 58), (31, 62), (45, 62.4), (58, 57)], 4.6, 11)
    bead(b, (36, 70), 3.2, FI[1:4])
    face = head(b, at)
    tassel(b, at)
    ex, ey = near(at(4, -0.6))
    b.grid(ex - 7, ey - 7, WET, EYE)
    ex, ey = near(at(-10.4, -0.6))
    b.grid(ex - 5, ey - 7, WET_FAR, EYE)
    mouth = area(*(at(x, y) for x, y in ((0, 9), (4, 7.6), (8, 9.4), (8.6, 13), (5, 12), (1, 13))))
    b.sep(mouth, INK)
    b.fill(mouth, RED[0])
    b.fill(oval(*at(4.4, 12), 3, 1.4), ROSE[1], mouth)
    tears(b, [at(9.4, 3.6), at(11, 8), at(11, 15)], [1.3, 1.7, 2.2])
    tears(b, [at(-14.6, 4.4), at(-15.6, 8), at(-15, 14)], [1, 1.4, 1.8])
    snout(b, [at(-7.4, 8.6), at(-12.6, 10.4), at(-17, 13)])
    straw(b, [at(-18, 13.4), (15, 59), (12, 64), (13, 71)], 0.45)
    ring(b, at(-17.2, 11), at(-16.4, 15))
    to_cheek(b)
    sheet(b, 9, 12, -14)
    sheet(b, 62, 9, 16, 0.94)
    return b


def main() -> None:
    put("bloodrich", [("normal", normal), ("broke", broke)], book="faces_mosquito")


if __name__ == "__main__":
    main()
