"""우물 안 개구리의 대화창 얼굴.

실행: python3 tools/art/face_wellfrog.py [--preview 폴더]
결과: public/assets/face_wellfrog.png(72x72, normal·awe), sheets/faces_oldwell.json(표정 순서)
색과 장식은 den_oldwell.py의 몸 그림과 같다. 왼쪽을 본다. 빛은 왼쪽 위.
"""
from __future__ import annotations

import math
from collections.abc import Sequence

import numpy as np

from faces_boss import BR, DI, FF, HA, IV, LE, PA, RED, ROSE, WHITE, XX, YY, Bust, Mask, area, grow, oval, put
from pix import INK, PAL

Pt = tuple[float, float]
MINT = PAL["heal"]
THROAT = [PA[1], PA[2], PA[3], IV[3]]
MOSS = [LE[0], *(PAL["grass"][i] for i in (1, 3, 4, 5))]
WOOD = DI[2:]
MOODS = ("normal", "awe")


class Frame:
    """기울어진 자리. (cx, cy)를 원점으로 deg만큼 돌린다. +면 왼쪽이 들린다"""

    def __init__(self, cx: float, cy: float, deg: float) -> None:
        self.cx, self.cy, self.deg = cx, cy, deg
        self.c, self.s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        dx, dy = XX - cx, YY - cy
        self.u, self.v = dx * self.c + dy * self.s, -dx * self.s + dy * self.c

    def at(self, x: float, y: float, *k: float) -> tuple[float, ...]:
        return (self.cx + x * self.c - y * self.s, self.cy + x * self.s + y * self.c, *k)

    def all(self, pts: Sequence[Sequence[float]]) -> list[tuple[float, ...]]:
        return [self.at(*p) for p in pts]

    def oval(self, x: float, y: float, rx: float, ry: float) -> Mask:
        return oval(*self.at(x, y)[:2], rx, ry, self.deg)


def rope(b: Bust, pts: Sequence[Sequence[float]], r: float) -> None:
    """짚으로 꼰 두레박 줄"""
    m = b.form(b.strand(pts, [r] * len(pts)), PA, 3, 0.08, INK, soft=1)
    b.fill(m & ((XX + YY) % 5 == 0), DI[2])


def crown(b: Bust, x: float, y: float, rot: float) -> None:
    """왕관 삼아 쓴 작은 두레박. (x, y)는 밑 가운데"""
    f = Frame(x, y, rot)
    for s in (-1, 1):
        ear = b.form(b.strand(f.all([(s * 12.8, -6), (s * 14, -12.4)]), [2, 2.2]), DI[1:5], 3, 0.1, INK, soft=1)
        hx, hy = f.at(s * 14, -12)
        b.fill(ear & (np.hypot(XX - hx, YY - hy) < 0.8), INK)
    top = [(-13, -10), (-12.6, -13.2), (-9, -13.6), (-8.2, -10.8), (-6.8, -10.8), (-6, -14.4), (-1.2, -14.8), (-0.6, -11.4), (1.2, -11.4), (1.8, -14.8), (6.6, -14.4), (7.2, -10.8), (8.6, -10.8), (9.4, -13.6), (12.6, -13.2), (13, -10)]
    m = area(*[f.at(*p, 1) for p in [*top, (10.4, 0), (0, 1.6), (-10.4, 0)]])
    b.form(m, WOOD, 8, 0.08, INK)
    # 널쪽 사이의 틈
    for k in (-0.58, -0.02, 0.56):
        b.line(f.all([(13.4 * k, -13), (10.4 * k, 2)]), DI[1], m)
        b.line(f.all([(13.4 * k + 1, -12), (10.4 * k + 1, 2)]), WOOD[3], m & (f.u < 4))
    # 대나무 테
    hoop = b.strand(f.all([(-13, -7), (0, -5.2), (13, -7)]), [1.6] * 3) & m
    b.fill(grow(hoop) & m & ~hoop, DI[0])
    b.form(hoop, BR[1:], 2, 0.1, soft=1)


def speck(b: Bust, m: Mask, seed: int) -> None:
    """보풀처럼 일어난 이끼 결. 두 점씩 이어 찍어 먼지처럼 보이지 않게 한다"""
    rng = np.random.default_rng(seed)
    ys, xs = np.nonzero(m)
    for i, j in enumerate(rng.choice(len(ys), len(ys) // 18, replace=False)):
        y, x = ys[j], xs[j]
        b.step((YY == y) & (np.abs(XX - x - 0.5) < 1), MOSS, 1 if i % 2 else -1, m)


def sleeve(b: Bust, pts: Sequence[Pt], r: Sequence[float], cuff: tuple[Pt, Pt]) -> None:
    """너른 이끼 소매와 붉은 끝동"""
    m = b.form(b.strand(pts, r), MOSS, 7, 0, INK)
    speck(b, m, 11)
    b.form(b.strand(cuff, [1.9, 1.9]), RED[1:], 2, 0.08, INK, soft=1)


def robe(b: Bust) -> None:
    """깡마른 어깨의 이끼 곤룡포"""
    b.form(b.strand([(42, 50), (42, 62)], [7.4, 8]), THROAT[:3], 7, -0.2, INK)
    m = area((17, 75, 1), (18, 67), (24, 61), (34, 57.4, 1), (42, 61), (50, 57.4, 1), (60, 61), (66, 67), (67.4, 75, 1))
    b.form(m, MOSS, 10, 0.02, INK)
    # 어깨에 소복한 이끼 뭉치
    for x, y, q in ((22, 63.4, 3), (27, 60.6, 2.6), (57, 60.6, 2.8), (62, 63.6, 3.2)):
        b.form(oval(x, y, q, q * 0.8), MOSS[1:], 3, 0.1, MOSS[1], soft=1)
    b.line([(57, 65), (55, 69), (56, 73)], MOSS[0], m)
    b.line([(27, 65), (28, 69), (27, 73)], MOSS[0], m)
    speck(b, m, 7)
    # 붉은 안깃
    for p in ([(51, 57), (46, 62), (39, 68)], [(33, 57), (36, 62), (40, 68)]):
        b.form(b.strand(p, [2, 2, 2]), RED[1:], 3, 0.06, INK, soft=1)
    # 금실로 수놓은 둥근 보
    b.form(oval(40, 70, 6.4, 6), BR[1:], 6, 0.08, INK)
    b.grid(37, 67, [".rr.rr.", "rrrrrrr", ".rrrrr.", "rr...rr"], {"r": RED[1]})


def fist(b: Bust, x: float, y: float) -> None:
    """줄을 움켜쥔 손"""
    b.form(oval(x + 1, y, 5.6, 5.4), MINT[:3], 5, 0.1, INK)
    for i, c in ((3.4, MINT[1]), (0, MINT[2]), (-3.4, MINT[2])):
        m = b.strand([(x + 0.6, y + i), (x - 3.8, y + i + 0.4)], [1.5, 1.8])
        b.sep(m, MINT[0])
        b.fill(m, c)
        b.px(MINT[3] if i < 3 else MINT[2], (round(x) - 4, round(y + i) - 1), (round(x) - 3, round(y + i) - 1))


def palm(b: Bust, x: float, y: float) -> None:
    """놀라서 펼친 손. 손가락 끝이 동그랗다"""
    for dx, dy in ((-5.6, -5.4), (-2, -11), (4.6, -9.4)):
        t = (x + dx, y + dy)
        b.form(b.strand([(x, y), t], [2, 1.5]), MINT[1:], 2, 0.05, INK, soft=1)
        b.form(oval(*t, 2.5, 2.4), MINT[1:], 3, 0.12, INK, soft=1)
        b.form(b.strand([(x, y), (x + dx * 0.7, y + dy * 0.7)], [1.8, 1.3]), MINT[1:], 2, 0, soft=1)
    b.form(oval(x, y, 4.4, 4.2), MINT, 5, 0.1)


def eye(b: Bust, f: Frame, x: float, y: float, r: float, mood: str) -> None:
    """부리부리한 눈"""
    ball = f.oval(x, y, r, r * 0.96)
    b.form(ball, IV[1:] + [WHITE], r, 0.3 if mood == "awe" else 0.2, INK)
    if mood == "awe":
        # 활짝 뜬 눈동자에 하늘이 비친다
        ix, iy = x - 2.6, y - 2.6
        b.sep(f.oval(ix, iy, r * 0.68, r * 0.68), BR[0], ball)
        b.form(f.oval(ix, iy, r * 0.68, r * 0.68), BR[1:], 8, 0.1, clip=ball)
        pupil = b.fill(f.oval(ix, iy, r * 0.5, r * 0.5), INK, ball)
        sky = b.fill(f.oval(ix, iy - 0.4, r * 0.4, r * 0.4) & (f.v < iy + 0.4), FF[1], pupil)
        b.fill(sky & (f.v < iy - 1.4), FF[2])
        cx, cy = (round(q) for q in f.at(ix, iy)[:2])
        b.grid(cx - 4, cy - 4, [".ww...", "wwww..", "wwwww."], {"w": WHITE})
        b.px(WHITE, (cx + 2, cy + 2), (cx + 3, cy + 2), (cx + 2, cy + 3))
        return
    ix, iy = x - r * 0.36, y + r * 0.2
    iris = f.oval(ix, iy, r * 0.66, r * 0.66)
    b.sep(iris, BR[0], ball)
    b.form(iris, BR[1:], 7, 0.08, clip=ball)
    b.fill(f.oval(ix - 0.6, iy - 0.4, r * 0.45, r * 0.36), INK, ball)
    cx, cy = (round(q) for q in f.at(ix - 3, iy - 2)[:2])
    # 내리깐 눈꺼풀
    cut = f.v < y - r * 0.1 - (f.u - x) * 0.05
    b.form(ball & cut, MINT[:3], 7, 0.14)
    b.fill(grow(ball & cut) & ball & ~cut, INK)
    b.px(WHITE, (cx, cy), (cx + 1, cy), (cx, cy + 1), (cx + 1, cy + 1), (cx - 1, cy))


def tache(b: Bust, f: Frame, mood: str) -> None:
    """끝을 말아 올린 콧수염"""
    for s in (-1, 1):
        if mood == "awe":
            p = [(s * 1.6, 4.6), (s * 6, 4.2), (s * 10.6, 5.6), (s * 13, 9)]
        else:
            p = [(s * 1.2, 4), (s * 6, 6.2), (s * 11.4, 5.6), (s * 14.4, 2.4), (s * 12.4, 0.4)]
        q = f.all([(x - 3, y) for x, y in p])
        b.fill(b.strand(q, [1, 1.9, 1.3, 0.9] if mood == "awe" else [1, 1.9, 1.3, 0.8, 0.7]), INK)
        b.line(f.all([(x - 3, y - 0.4) for x, y in p[1:3]]), HA[2])


def face(mood: str) -> Bust:
    b = Bust()
    awe = mood == "awe"
    robe(b)
    f = Frame(35.4, 41, 16) if awe else Frame(39.6, 38.6, 11)
    eyes = ((-13, -12, 11.4), (13, -12.6, 12.8))
    if not awe:
        # 홀처럼 곧추 쥔 두레박 줄
        rope(b, [(8.6 + 5.2 * math.sin(t), 49 + 5.8 * math.cos(t)) for t in np.linspace(0, math.tau, 13)], 1.9)
        rope(b, [(9, 58), (10, 75)], 2.5)
        b.form(b.strand([(6, 56.6), (12.4, 56.6)], [2.2, 2.2]), RED[1:], 3, 0.06, INK, soft=1)
        sleeve(b, [(29, 67), (24, 71), (20, 72)], [5, 6, 6], ((17.4, 64), (18.4, 74)))
        fist(b, 9, 69)
    # 눈두덩
    for x, y, r in eyes:
        b.form(f.oval(x, y, r + 2.8, r + 2.6), MINT, 9, 0.08, INK)
    # 얼굴
    if awe:
        jaw = [(22, 13), (14, 21), (0, 24), (-14.6, 21.8), (-23.4, 12.6)]
    else:
        jaw = [(21.6, 12.4), (13, 17.6), (0, 19.6), (-14, 18), (-23, 11.6)]
    head = area(*f.all([(-26.6, 5), (-24, -4), (-12, -9), (0, -9), (12, -9), (24, -5), (26, 4), *jaw]))
    b.form(head, MINT, 12, 0.04, INK)
    for x, y, r in eyes:
        b.form(f.oval(x, y, r + 2.8, r + 2.6), MINT, 9, 0.08, clip=f.v < y + 4)
    # 크림빛 아래턱
    lip = 10.4 - (f.u / 26) ** 2 * 5
    low = head & (f.v > lip)
    b.form(low, THROAT, 11, 0)
    # 아랫입술 밑이 하얗게 뜨지 않게 앞쪽만 밝힌다
    b.step(low & (f.u > -10), THROAT[2:], -1)
    b.step(low & (f.u > 12), THROAT[1:3], -1)
    edge = [(u, 10.4 - (u / 26) ** 2 * 5) for u in np.linspace(-26, 25, 12)]
    b.line(f.all(edge), INK, head)
    if awe:
        m = f.oval(-3, 15.2, 11, 6.8)
        b.sep(m, INK)
        b.fill(m, RED[0])
        b.form(f.oval(-2, 20.4, 8, 4.4), ROSE[1:], 4, 0.1, clip=m)
    else:
        b.line(f.all([(17, 8.6), (20.6, 6.4), (21.4, 3)]), INK, head)
    for x, y, r in ((20, 1.6, 1.9), (16, 5.4, 1.4), (22.6, 5, 1.2), (-21, 0.6, 1.4)):
        b.step(f.oval(x, y, r, r * 0.8), MINT, -1, head & ~low)
    tache(b, f, mood)
    for x in (-5.4, -0.4):
        b.fill(f.oval(x, 0.4, 1.1, 0.8), INK)
    for x, y, r in eyes:
        eye(b, f, x, y, r, mood)
    if awe:
        crown(b, 49.6, 20, 26)
        sleeve(b, [(27, 68), (20, 72), (14, 74)], [5, 6, 6], ((6, 72.6), (14, 71)))
        palm(b, 9, 66)
    else:
        crown(b, *f.at(0, -20.4)[:2], f.deg)
    return b


def main() -> None:
    put("wellfrog", [(m, lambda m=m: face(m)) for m in MOODS], book="faces_oldwell")


if __name__ == "__main__":
    main()
