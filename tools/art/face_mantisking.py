"""당랑 검객의 대화창 얼굴.

실행: python3 tools/art/face_mantisking.py [--preview 폴더]
결과: public/assets/face_mantisking.png(72x72, normal·bow), sheets/faces_bamboo.json(표정 순서)
색과 장식은 den_bamboo.py의 몸 그림과 같다. 왼쪽을 본다. 빛은 왼쪽 위.
"""
from __future__ import annotations

import math
from collections.abc import Callable, Sequence

import numpy as np

from faces_boss import BR, DI, IV, LA, LE, NI, PA, RED, ST, WHITE, XX, YY, Bust, Mask, Ramp, area, curve, oval, put
from pix import INK, PAL

HEAL = PAL["heal"]
SKIN = [LE[0], *HEAL]
ROBE = NI[1:]
STRAW = DI[:5]
EDGE = [ST[2], ST[3], ST[4], WHITE]
MOODS = ("normal", "bow")
Pt = tuple[float, float]
At = Callable[..., tuple[float, ...]]


def turn(cx: float, cy: float, deg: float, k: float = 1) -> At:
    """(cx, cy)를 원점으로 deg만큼 돌리고 k배 한 자리"""
    c, s = k * math.cos(math.radians(deg)), k * math.sin(math.radians(deg))
    return lambda x, y, *q: (cx + c * x - s * y, cy + s * x + c * y, *q)


def polar(p: Pt, deg: float, r: float) -> Pt:
    """deg는 오른쪽이 0, 위가 90"""
    return p[0] + r * math.cos(math.radians(deg)), p[1] - r * math.sin(math.radians(deg))


# ---------------------------------------------------------------- 등에 꽂힌 칼
def blade(b: Bust, p: Pt, deg: float, ln: float) -> None:
    """날이 위로 꽂힌 부러진 칼. 끝이 들쭉날쭉하다"""
    n, q = deg + 90, polar(p, deg, ln)
    m = area(*((*v, 1) for v in (polar(p, n, 3.4), polar(polar(q, deg, -1), n, 3.4), polar(polar(q, deg, -5), n, 1),
                                 polar(polar(q, deg, 3), n, -0.8), polar(polar(q, deg, -4), n, -3.4), polar(p, n, -3.4))))
    b.form(m, EDGE, 4, 0.04, INK, soft=1)
    b.line([polar(p, deg, r) for r in np.linspace(0, ln - 7, 6)], ST[2], m)


def hilt(b: Bust, p: Pt, deg: float, ln: float, grip: Ramp) -> None:
    """자루가 위로 꽂힌 칼. ln은 자루 끝까지의 길이"""
    n, g, q = deg + 90, polar(p, deg, ln - 12), polar(p, deg, ln)
    b.form(b.strand([p, g], [3, 3]), EDGE[:3], 3, 0.02, INK, soft=1)
    m = b.form(b.strand([g, q], [2.9, 2.9]), grip, 3, 0.08, INK, soft=1)
    for i in (4, 8):
        c = polar(g, deg, i)
        b.line([polar(c, n, 3.4), polar(polar(c, deg, 2), n, -3.4)], PA[2], m)
    b.form(b.strand([polar(g, n, 5), polar(g, n, -5)], [1.7, 1.7]), BR[1:], 2, 0.06, INK, soft=1)
    b.form(oval(*q, 3, 3), BR[1:], 3, 0.12, INK, soft=1)


def trophies(b: Bust, x: float, y: float) -> None:
    """등에 꽂은, 이긴 사람들의 부러진 칼"""
    p = (x, y)
    blade(b, p, 76, 50)
    hilt(b, p, 56, 31, [LA[1], LA[2], LA[3]])
    hilt(b, p, 32, 20, RED[1:])


# ---------------------------------------------------------------- 삿갓
def satgat(b: Bust, cx: float, cy: float, rot: float, w: float, h: float) -> Mask:
    """낡은 삿갓. (cx, cy)는 챙 가운데. 오른쪽 챙은 칼에 베여 갈라졌다"""
    at = turn(cx, cy, rot)
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    u = (XX - cx) * c + (YY - cy) * s
    v = -(XX - cx) * s + (YY - cy) * c
    m = area(at(-w, 3, 1), at(-w * 0.5, -h * 0.5), at(-4, -h, 1), at(4, -h, 1), at(w * 0.5, -h * 0.5), at(w, 3, 1), at(w * 0.5, 7), at(0, 8.4), at(-w * 0.5, 7))
    m &= ~area(at(w * 0.58, 11, 1), at(w * 0.62, -2, 1), at(w * 0.76, 11, 1))
    m &= ~area(at(-w * 0.36, 12, 1), at(-w * 0.31, 3.4, 1), at(-w * 0.24, 12, 1))
    b.sep(m, INK)
    # 꼭지에서 챙으로 퍼지는 짚 가닥. -1은 왼쪽 챙 끝, 1은 오른쪽 챙 끝
    slope = w / (h + 5)
    ray = u / np.maximum(1.2, (v + h + 2) * slope)
    lane = np.clip(np.floor((ray + 1.2) * 9.5).astype(int), 0, 63)
    shade = np.where(np.arange(64) % 2, 0.15, -0.15)[lane]
    lit = 0.36 - ray * 0.6 + shade
    idx = np.select([lit > 0.74, lit > 0.36, lit > 0.0, lit > -0.4], [4, 3, 2, 1], 0)
    ring = np.zeros_like(m)
    for k in (0.36, 0.7):
        q = -h + (h + 3) * k
        ring |= np.abs(v - (q + 4.6 * k * np.sqrt(np.clip(1 - (u / (w * k + 1)) ** 2, 0, 1)))) < 0.55
    idx = np.clip(idx - ring.astype(int), 0, 4)
    for i, col in enumerate(STRAW):
        b.fill(m & (idx == i), col)
    # 챙 끝의 밝은 올
    lip = m & ~np.roll(m, -1, 0) & (v > 0)
    b.fill(np.roll(lip, -1, 0) & m, DI[1])
    b.fill(lip, DI[5])
    b.form(oval(*at(0, -h + 0.4), 5, 3.2, rot), DI[1:4], 3, 0.1, INK, soft=1)
    return m


def feeler(b: Bust, pts: Sequence[Pt], far: bool = False) -> None:
    b.form(b.strand(pts, [1.8, 1.7, 1.5, 0.9]), HEAL[:3], 2, 0 if far else 0.14, INK, soft=1)


# ---------------------------------------------------------------- 몸
def robe(b: Bust, dy: float) -> None:
    """남빛 도포와 여민 깃"""
    m = area((12, 78, 1), (15, 66 + dy), (24, 59 + dy), (44, 58 + dy), (57, 62 + dy), (63, 70 + dy), (65, 78, 1))
    b.form(m, ROBE, 11, 0.04, INK)
    b.form(b.strand([(49, 58 + dy), (44, 68 + dy), (33, 78)], [2.4] * 3), IV[1:], 2.6, 0, INK, clip=m, soft=1)
    b.line([(56, 65 + dy), (53, 70 + dy), (52, 76)], ROBE[0], m)
    b.line([(55, 65 + dy), (52, 70 + dy), (51, 76)], ROBE[3], m)


def scarf(b: Bust, x: float, y: float) -> None:
    """목에 두른 붉은 천. (x, y)는 앞자락 가운데"""
    b.form(b.strand([(x + 16, y - 2), (x + 25, y + 1), (x + 29, y + 9)], [3.4, 4.2, 3.6]), RED, 4, -0.04, INK, soft=1)
    m = b.form(b.strand([(x - 13, y - 2), (x - 3, y + 2), (x + 10, y + 1), (x + 20, y - 4)], [3.6, 5, 5.2, 4]), RED, 6, 0.04, INK)
    for p in ([(x - 10, y - 2), (x - 3, y + 3), (x + 4, y + 4)], [(x + 18, y - 3), (x + 11, y + 2), (x + 6, y + 3)]):
        b.line(p, RED[0], m)


def scythe(b: Bust) -> None:
    """곧추세운 낫칼. 왼쪽이 날, 오른쪽이 칼등이다"""
    back = curve([(14, 60), (16.4, 46), (13.6, 29), (3, 9)])
    edge = curve([(3, 9), (5.6, 28), (6, 44), (4.6, 60)])
    whole = area(*((*p, 1) for p in [*back[::4], *edge[::4]]))
    b.form(whole, SKIN[1:], 6, 0.04, INK, soft=1)
    mid = curve([(3, 9), (9.4, 28), (11.4, 45), (9.6, 60)])
    steel = area(*((*p, 1) for p in [*mid[::4], *edge[::-4]])) & whole
    b.form(steel, EDGE, 5, 0.06, soft=1)
    b.line(mid[4:], HEAL[0], whole)
    for x, y in ((17, 70), (16.6, 65)):
        b.form(b.strand([(x, y), (x + 5, y - 3)], [1.8, 0.4]), HEAL[2:], 2, 0, INK, soft=1)
    b.form(b.strand([(13, 78), (11.6, 68), (10, 61)], [6, 5.6, 5]), SKIN, 5, 0.06, INK)
    w = b.form(b.strand([(4.6, 61.4), (10, 62), (15, 60.6)], [2.5, 2.7, 2.5]), IV, 3, 0.08, INK, soft=1)
    b.line([(4, 62), (10, 62.6), (16, 61)], IV[1], w)


# ---------------------------------------------------------------- 머리
GLINT = [
    ".KKKKK..........",
    "KKoooKKKKK......",
    "KyooKKKKooKKKK..",
    "KyyKwwKKyyooKKKK",
    "KyyKwwKKyyyyyoK.",
    "KyyKKKKKyyyyoK..",
    ".KyyKKKyyyyoK...",
    "..KKyyyyyoKK....",
    "....KKKKKK......",
]
# 고개를 따라 오른쪽이 들린 감은 눈. d는 눈 밑의 그늘
SHUT = [
    "............KK",
    "K..........KKd",
    "KKK......KKKd.",
    ".KKKKKKKKKKd..",
    "..dKKKKKKdd...",
    "...KKddd......",
    "..KK..........",
]
SHUT_FAR = [
    ".........KK",
    "K.......KKd",
    "KKKKKKKKKd.",
    ".KKKKKKKd..",
    "..dKKddd...",
    "..KK.......",
]


def skull(b: Bust, at: At) -> Mask:
    """세모난 얼굴과 양옆에 불거진 겹눈"""
    m = area(*(at(*p) for p in [(-15, -8), (-6, -12.4), (6, -12.4), (15, -8), (12, 3), (5, 12), (-2, 16.4), (-7.6, 14.6), (-11.6, 4)]))
    b.form(m, SKIN[1:], 13, 0.1, INK)
    return m


def bulge(b: Bust, at: At, k: float, rot: float) -> Mask:
    tot = np.zeros((72, 72), bool)
    for s, ramp in ((1, SKIN[:4]), (-1, SKIN[1:])):
        tot |= b.form(oval(*at(s * 12.6, -4.2), 6.6 * k, 8 * k, rot - s * 14), ramp, 8, 0.12, HEAL[0])
    return tot


def whiskers(b: Bust, *lines: Sequence[Pt]) -> None:
    for q in lines:
        m = b.form(b.strand(q, [2, 1.8, 0.6]), IV[1:], 2.2, 0.06, INK, soft=1)
        b.line([(x - 0.6, y) for x, y in q[:-1]], WHITE, m)


def leaf(b: Bust, p: Pt, q: Pt, w: float) -> None:
    """댓잎 하나. p가 잎자루, q가 잎끝"""
    dx, dy = q[0] - p[0], q[1] - p[1]
    n = math.hypot(dx, dy)
    nx, ny = -dy / n * w, dx / n * w
    c = (p[0] + dx * 0.4, p[1] + dy * 0.4)
    m = area((*p, 1), (c[0] + nx, c[1] + ny), (*q, 1), (c[0] - nx, c[1] - ny))
    b.form(m, LE[1:], 3, 0.1, INK, soft=1)
    b.line([p, (p[0] + dx * 0.8, p[1] + dy * 0.8)], LE[1], m)


def normal() -> Bust:
    """삿갓 그늘 아래 한쪽 눈만 번득인다"""
    b = Bust()
    k = 1.26
    at = turn(38, 36, 0, k)
    trophies(b, 50, 62)
    feeler(b, [(36, 8), (28, 2.6), (18, 3), (11, 9)], True)
    feeler(b, [(41, 8), (49, 2.4), (59, 3), (65, 10)])
    robe(b, 0)
    scarf(b, 35, 59)
    m = skull(b, at)
    m |= bulge(b, at, k, 0)
    b.line([at(7, 4), at(5, 7.6), at(2, 11)], HEAL[0], m)
    # 삿갓이 드리운 그늘. 빛을 받던 앞쪽 겹눈은 한 단계 더 눌러야 고르게 어둡다
    dim = m & (YY < 41 - 0.008 * (XX - 36) ** 2)
    b.step(dim, SKIN, -2)
    b.step(dim & oval(*at(-12.6, -4.2), 8.4, 10.2, 14), SKIN, -1)
    b.grid(19, 30, GLINT, {"K": INK, "y": BR[3], "o": BR[2], "w": WHITE})
    b.line([(28, 48), (33, 50), (39, 48), (42, 45.6)], INK)
    satgat(b, 38, 23, 4, 28, 17)
    scythe(b)
    leaf(b, (29, 48.6), (11, 46.4), 3.4)
    whiskers(b, [(31, 54), (27, 60), (26, 68)], [(40, 54), (41, 60), (39, 67)])
    return b


def bow() -> Bust:
    """삿갓을 벗어 가슴에 대고 고개를 숙인다"""
    b = Bust()
    k = 1.32
    rot = -14
    at = turn(34, 30, rot, k)
    trophies(b, 50, 65)
    robe(b, -3)
    scarf(b, 35, 55)
    feeler(b, [at(4, -11), at(11, -17), at(19, -16), at(25, -9)])
    m = skull(b, at)
    m |= bulge(b, at, k, rot)
    b.line([at(8, 5), at(6, 8), at(3, 12)], HEAL[0], m)
    feeler(b, [at(-4, -11), at(-9, -17), at(-17, -17), at(-22, -9)])
    # 감은 눈
    for (x, y), rows in ((at(-12.6, -2.6), SHUT_FAR), (at(12, -2.6), SHUT)):
        b.grid(round(x) - len(rows[0]) // 2, round(y) - 2, rows, {"K": INK, "d": HEAL[0]})
    b.line([at(-6, 9), at(-2.4, 10), at(1.6, 8)], INK)
    whiskers(b, [at(-4.6, 14), at(-4, 18), at(-1, 23)], [at(1, 14), at(4, 18), at(7.4, 23)])
    satgat(b, 24, 65, -7, 22, 14)
    # 챙을 잡은 손과 소매
    b.form(b.strand([(60, 78), (56, 71), (49, 67)], [6.4, 6.4, 5.6]), ROBE, 7, 0.08, INK)
    b.form(oval(43, 66.4, 4.8, 4.2), SKIN[1:], 4, 0.1, INK, soft=1)
    for y in (64, 67, 70):
        b.form(b.strand([(43, y), (38, y + 0.6)], [1.5, 1.2]), SKIN[2:], 2, 0, INK, soft=1)
    return b


def main() -> None:
    put("mantisking", list(zip(MOODS, (normal, bow))), book="faces_bamboo")


if __name__ == "__main__":
    main()
