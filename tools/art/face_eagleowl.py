"""수리부엉이의 대화창 얼굴.

실행: python3 tools/art/face_eagleowl.py [--preview 폴더]
결과: public/assets/face_eagleowl.png(72x72, 두 표정), sheets/faces_owlwood.json(표정 순서)
색과 장식은 den_owlwood.py의 몸 그림과 같다.
"""
from __future__ import annotations

import math
from collections.abc import Callable, Sequence

import numpy as np

from faces_boss import (BR, DI, FF, FI, FOX, HA, IV, LA, LE, NI, P, PA, RED, RO, ROSE, WHITE, XX, YY, Bust, Mask, area,
                        depth, oval, put)
from pix import INK

BARK = [DI[0], DI[1], DI[2], DI[3]]
BARK_FAR = [RO[0], DI[0], DI[1], DI[2]]
TAWNY = [DI[1], DI[2], DI[3], DI[4], DI[5]]
DISC = [DI[4], PA[2], PA[3]]
CLOAK = [NI[1], NI[2], NI[3], NI[4]]
AMBER = [FOX[1], FI[2], FI[3], FI[4]]
HORNY = [HA[0], HA[1], HA[2], HA[3], IV[1]]
SNOW = [IV[1], IV[2], IV[3], WHITE]
SHADE = [IV[0], IV[1], IV[2]]
BAG = [P["purple"][1], P["purple"][2]]
TWIG = [DI[2], DI[4], PA[3]]
MOODS = ("normal", "sleepy")
Pt = tuple[float, float]
At = Callable[..., tuple[float, ...]]


def turn(cx: float, cy: float, deg: float) -> At:
    """(cx, cy)를 원점으로 deg만큼 돌린 자리. 양수면 왼쪽이 들린다"""
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return lambda x, y, *k: (cx + c * x - s * y, cy + s * x + c * y, *k)


def quill(b: Bust, x: float, y: float, dx: float, dy: float, w: float, ramp: Sequence[str], edge: str = INK, vane: str | None = None) -> Mask:
    """깃 한 장. vane은 깃대의 색"""
    m = b.strand([(x, y), (x + dx * 0.5, y + dy * 0.5), (x + dx * 0.84, y + dy * 0.84), (x + dx, y + dy)], [w * 0.8, w, w * 0.8, w * 0.3])
    b.form(m, ramp, w, 0.06, edge, soft=1)
    if vane:
        b.line([(x + dx * 0.3, y + dy * 0.3), (x + dx * 0.88, y + dy * 0.88)], vane, m)
    return m


def cloak(b: Bust, d: float) -> None:
    """깃을 비늘처럼 겹쳐 짠 외투와 줄무늬 가슴"""
    b.form(area((3, 80, 1), (5, 66 + d), (14, 57 + d), (58, 55 + d), (67, 63 + d), (70, 80, 1)), CLOAK[:3], 9, 0, INK)
    chest = area((20, 80, 1), (20, 60 + d), (42, 60 + d), (44, 80, 1))
    b.form(chest, [DI[2], DI[4], PA[2], PA[3]], 9, 0.1, INK)
    for x, y in ((26, 68), (38, 69), (32, 70)):
        b.line([(x, y + d), (x, y + d + 3)], DI[1], chest)
        b.line([(x + 1, y + d), (x + 1, y + d + 2)], DI[1], chest)
    # 드문드문 남의 깃이 섞였다
    for x, y, alien in ((67, 66, 0), (59, 67, 0), (51, 67, 1), (63, 60, 0), (55, 60, 0), (47, 60, 0), (9, 66, 0), (17, 67, 0), (12, 60, 0)):
        side = 1.4 if x > 32 else -1.4
        ramp = TAWNY[:4] if alien else CLOAK[:3]
        m = quill(b, x - side, y - 5 + d, side, 12, 4, ramp, INK, ramp[0])
        tip = m & (YY > y + 6 + d - np.abs(XX - x) * 0.8)
        b.fill(tip, DI[4] if alien else CLOAK[3])


def gong(b: Bust, x: float, y: float) -> None:
    """목에 건 초승달 징. 두 뿔이 위로 간다"""
    r = 10
    m = (np.hypot(XX - x, YY - y) <= r) & ~(np.hypot(XX - x, YY - (y - r * 0.5)) <= r * 0.72)
    for s in (-1, 1):
        cord = b.strand([(x + s * 10, y - 12), (x + s * 8.6, y - 6)], [1.2, 1.2])
        b.form(cord, RED[1:], 2, 0, INK, soft=1)
    b.sep(m, INK)
    # 부풀리면 바나나로 보인다. 납작한 쇠판에 테를 두르고 빛줄기를 긋는다
    b.fill(m, BR[2])
    b.fill(m & ((XX - x) + (YY - y) < -1), BR[3])
    glint = ((XX - x) + (YY - y)) % 12
    b.fill(m & (glint < 2), FI[4])
    rim = m & (depth(m) < 1.5)
    b.fill(rim & (XX - x + YY - y > 2), BR[1])
    b.form(oval(x, y + r * 0.6, 3.2, 3.2), [BR[1], BR[2], BR[3], WHITE], 3, 0.1, BR[0], soft=1)
    for s in (-1, 1):
        b.form(oval(x + s * 8.6, y - 6.4, 2, 2), RED[1:], 2, 0.1, INK, soft=1)


def mallet(b: Bust, x: float, y: float, dx: float, dy: float) -> None:
    """붉은 천을 감은 징채. (x, y)는 채 머리"""
    b.form(b.strand([(x, y), (x + dx, y + dy)], [1.8, 1.8]), [LA[1], LA[3], LA[4]], 2.4, 0.1, INK, soft=1)
    ball = oval(x, y, 5.6, 5.2)
    b.form(ball, RED, 5.6, 0.06, INK)
    b.line([(x - 5, y + 2), (x + 5, y - 1)], BR[2], ball)
    b.line([(x - 5, y + 3), (x + 5, y)], BR[1], ball)


def grip(b: Bust, x: float, y: float) -> None:
    """징채를 쥔 날개 손"""
    b.form(oval(x + 7, y + 9, 8, 8.6), CLOAK, 6, -0.04, INK)
    for i in (2, 1, 0):
        # 깃 손가락은 끝으로 갈수록 가늘고 아래로 갈수록 짧다
        m = b.strand([(x + 5 - i * 0.4, y + i * 3.6), (x, y + i * 3.6 - 1.4), (x - 4.6 + i * 1.2, y + i * 3.6 + 0.4)], [2.4, 2.2, 1])
        b.form(m, [DI[1], DI[2], DI[3], DI[4]], 2.6, 0.1, INK, soft=1)


def ruffle(b: Bust, at: At) -> None:
    """외투의 털깃. 뾰족한 깃을 두 겹으로 어긋나게 겹친다. 한 줄이면 이빨로 보인다"""
    for n, ln, w, ramp, edge in ((9, 11, 4.8, SHADE, INK), (8, 7, 5, SNOW, IV[0])):
        for i in sorted(range(n), key=lambda k: -abs(k - (n - 1) / 2)):
            u = i / (n - 1) * 2 - 1
            x, y = u * 26, (1 - u * u) * 5
            p, q = at(x, y), at(x + u * 6 - 1, y + ln + (1 - abs(u)) * 2)
            m = b.strand([p, ((p[0] * 0.55 + q[0] * 0.45), (p[1] * 0.55 + q[1] * 0.45)), q], [w, w * 0.82, 0.4])
            b.form(m, ramp, w, 0.08, edge, soft=1)


def ears(b: Bust, at: At, droop: bool) -> None:
    """눈썹에서 이어져 밖으로 치솟는 귀깃. 졸리면 옆으로 처진다"""
    up = (((25, -9), (31, -17), 4.2), ((20, -13), (30, -25), 5), ((13, -15), (24, -30), 5.6))
    low = (((25, -5), (33.4, -1), 3.8), ((21, -10), (34.4, -9), 4.4), ((12, -15), (32, -18), 4.8))
    for s in (-1, 1):
        for (x, y), (tx, ty), w in low if droop else up:
            p, q = at(s * x, y), at(s * tx, ty)
            m = b.strand([p, ((p[0] * 0.4 + q[0] * 0.6), (p[1] * 0.4 + q[1] * 0.6)), q], [w, w * 0.9, 0.7])
            b.form(m, BARK if s < 0 else BARK_FAR, w, 0.1, INK, soft=1)
            b.line([p, (p[0] * 0.2 + q[0] * 0.8, p[1] * 0.2 + q[1] * 0.8)], DI[0], m)


def skull(b: Bust, at: At) -> None:
    m = area(*(at(x, y) for x, y in ((-31, -1), (-27, -14), (-13, -20.4), (2, -21.4), (17, -19.4), (28, -11.4), (32, 2), (27, 14.6), (13, 21), (-4, 22), (-20, 17.6))))
    b.form(m, TAWNY, 14, 0.05, INK)
    # 이마에서 뒤통수로 흐르는 얼룩 깃
    for x, y in ((-9, -18), (-3, -18.4), (3, -18), (9, -17.6), (15, -16), (-6, -14), (0, -14), (6, -14), (-2, -10), (2.6, -10), (28, -3), (29, 3), (27, 9), (23, 14.4), (18, 18)):
        px, py = (round(v) for v in at(x, y))
        b.grid(px, py, ["dd", "dd", "d."], {"d": DI[1]})
    # 두 얼굴판과 방사형 결
    for cx, cy, rx, ry in ((-15, 2, 14.4, 15.2), (10.6, 2, 17, 16.2)):
        c = at(cx, cy)
        b.fill(oval(*c, rx, ry) & m, DI[0])
        d = oval(*c, rx - 1.2, ry - 1.2) & m
        b.form(d, DISC, 9, 0.1, soft=2)
        for t in range(0, 360, 18):
            u = (math.cos(math.radians(t)), math.sin(math.radians(t)))
            b.line([(c[0] + u[0] * rx * 0.76, c[1] + u[1] * ry * 0.76), (c[0] + u[0] * (rx - 2.4), c[1] + u[1] * (ry - 2.4))], DI[4], d)


def bag(b: Bust, x: float, y: float, r: float) -> None:
    """밤샘 그늘"""
    b.fill(oval(x, y + 3.6, r + 1.6, r + 0.6), BAG[0])
    b.fill(oval(x, y + 2, r + 1.2, r + 0.4), BAG[1])


def open_eye(b: Bust, x: float, y: float, r: float, look: Pt, pupil: float) -> None:
    """부릅뜬 호박색 눈"""
    m = oval(x, y, r, r)
    b.sep(m, INK)
    b.form(m, AMBER, r, 0.08)
    d = np.hypot(XX - x, YY - y)
    b.fill(m & (d > r - 1.3), FOX[1])
    px, py = x + look[0], y + look[1]
    # 눈동자 둘레의 짙은 고리. 부릅뜬 눈은 고리가 좁다
    b.fill(oval(px, py, pupil + 1.1, pupil + 1.1) & m, FOX[1])
    b.fill(oval(px, py, pupil, pupil) & m, INK)
    b.fill(oval(px - pupil * 0.45, py - pupil * 0.5, 1.6, 1.6), WHITE)
    b.px(FI[3], (round(px + pupil * 0.4), round(py + pupil * 0.5)))


def shut_eye(b: Bust, x: float, y: float, r: float, slit: float) -> None:
    """눈꺼풀이 내려온 눈. slit은 아래로 남은 틈의 높이"""
    m = oval(x, y, r, r)
    b.sep(m, INK)
    b.form(m, AMBER[:3], r, 0)
    b.fill(oval(x - 1.4, y + r * 0.5, 3.4, 3.4) & m, INK)
    # 감긴 금은 아래로 볼록하다
    edge = y + r * 0.66 - slit - ((XX - x) / r) ** 2 * r * 0.42
    cover = m & (YY < edge)
    if not slit:
        b.fill(m, DI[4])
    b.form(cover, [DI[1], DI[2], DI[3], DI[4]], r * 0.9, 0.14, soft=3)
    b.fill(m & (np.abs(YY - edge) < 1.05), INK)
    # 눈두덩의 주름 하나. 둘 이상이면 나뭇결로 보인다
    b.line([(x + u * r * 0.8, y - r * 0.36 + u * u * r * 0.3) for u in (-0.9, 0, 0.9)], DI[1], cover)
    if not slit:
        for u in (-0.7, 0, 0.7):
            y0 = y + r * 0.66 - u * u * r * 0.42
            b.line([(x + u * r, y0), (x + u * r * 1.2, y0 + 2.4)], INK, m)


def twig(b: Bust, pts: Sequence[Pt], leaf: tuple[Pt, Pt] | None) -> None:
    """눈꺼풀을 괸 나뭇가지"""
    if leaf:
        (x0, y0), (x1, y1) = leaf
        m = b.strand([(x0, y0), ((x0 + x1) / 2, (y0 + y1) / 2 - 0.6), (x1, y1)], [1, 2.8, 0.6])
        b.form(m, [LE[2], LE[3], LE[4]], 3, 0.1, INK, soft=1)
        b.line([(x0, y0), (x1 * 0.8 + x0 * 0.2, y1 * 0.8 + y0 * 0.2)], LE[1], m)
    b.form(b.strand(pts, [1.4, 1.2, 1.5, 1.6]), TWIG, 2.2, 0.06, INK, soft=1)


def beard(b: Bust, at: At, d: float) -> None:
    """부리 밑의 흰 수염깃"""
    for x, y in ((-14, 15), (8, 15), (-10, 19), (4, 19), (-6, 22), (0, 22)):
        p, q = at(-3 + (x + 3) * 0.45, 9 + d), at(x, y + d)
        m = b.strand([p, ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2 + 0.8), q], [3.6, 2.6, 0.5])
        b.form(m, SNOW[:3], 3.4, 0.1, IV[0], soft=1)


def brows(b: Bust, at: At, tired: bool) -> None:
    """부리에서 귀깃까지 뻗은 흰 눈썹"""
    if tired:
        pair = (((2, -5, 1), (7, -12), (17, -16), (30, -11, 1), (18, -12), (8, -7)), ((-8, -5, 1), (-12, -11), (-20, -15), (-31, -10, 1), (-21, -11), (-13, -6.4)))
    else:
        pair = (((-2, 0, 1), (2, -7), (7, -11), (16, -15.4), (30, -22, 1), (20, -10), (9, -4.6)), ((-4, 1, 1), (-10, -8), (-17, -13), (-28, -21, 1), (-21, -9.4), (-12, -4)))
    for pts in pair:
        b.form(area(*(at(*p) for p in pts)), SNOW, 4, 0.1, INK, soft=1)


def bill(b: Bust, at: At, yawn: bool) -> None:
    """갈고리 부리"""
    if yawn:
        # 아랫부리가 턱까지 떨어진 세로로 긴 입. 넓으면 웃는 입으로 보인다
        low = area(at(-11.4, 11, 1), at(4.4, 11, 1), at(4, 21), at(0.6, 27), at(-3.6, 29.6), at(-7.6, 27), at(-10.6, 21))
        b.form(low, HORNY[1:], 4, 0.16, INK, soft=1)
        maw = area(*(at(x, y) for x, y in ((-10.6, 5), (-3, 2), (3.8, 5), (4, 13), (2.4, 20), (-3.4, 25.4), (-9, 20), (-10.8, 13))))
        b.sep(maw, INK)
        b.fill(maw, RED[0])
        b.fill(maw & (YY < at(0, 13)[1]), LA[0])
        b.form(oval(*at(-3.4, 19.6), 4.4, 5.4), ROSE, 4.4, 0.1, clip=maw, soft=1)
        b.line([at(-3.4, 17), at(-3.4, 22)], ROSE[0], maw)
        up = area(*(at(x, y) for x, y in ((-10.8, 3), (-6.4, -4.6), (-2, -5.4), (3, -2.6), (4.6, 4), (1, 7), (-2.6, 11), (-5.6, 11.4), (-7.6, 7.6))))
    else:
        up = area(*(at(x, y) for x, y in ((-9.6, 3), (-5, -2.6), (1, 1), (2.8, 8), (-0.6, 15), (-4.4, 19.4), (-6.4, 18.6), (-8.8, 11))))
    b.form(up, HORNY, 6, 0.05, INK, soft=2)
    b.line([at(-7.4, 4), at(-5, 0.8)], IV[2], up)
    for x, y in ((-6, 5), (-1.4, 5)):
        px, py = (round(v) for v in at(x, y))
        b.px(INK, (px, py), (px, py + 1))


def drop(b: Bust, x: int, y: int) -> None:
    b.grid(x, y, ["..K..", ".KcK.", "KcCcK", "KwCcK", "KcccK", ".KKK."], {"K": INK, "c": FF[2], "C": FF[3], "w": WHITE})


def face(mood: str) -> Bust:
    b = Bust()
    tired = mood == "sleepy"
    at = turn(34, 31, 7) if tired else turn(35, 31, 0)
    low = 2 if tired else 0
    cloak(b, low)
    ruffle(b, turn(36, 49 + low, 4 if tired else 0))
    gong(b, 32, 62 + low)
    ears(b, at, tired)
    skull(b, at)
    (fx, fy), (nx, ny) = at(-15.4, 1.6), at(11.4, 1.4)
    if tired:
        bag(b, fx, fy, 9.6)
        bag(b, nx, ny, 11.6)
        shut_eye(b, fx, fy, 9.6, 0)
        shut_eye(b, nx, ny, 11.6, 3.4)
        beard(b, at, 8)
        bill(b, at, True)
        brows(b, at, True)
        drop(b, 58, 38)
        # 눈꺼풀을 괴던 가지가 부러져 튄다
        twig(b, [(46.4, 3), (49, 3.4), (51.4, 4.6), (54, 5)], None)
        twig(b, [(59.6, 9.6), (60.6, 7.6), (61, 5.6), (62.4, 3)], ((62.4, 7.4), (69, 4.4)))
    else:
        bag(b, fx, fy, 9.8)
        bag(b, nx, ny, 12)
        open_eye(b, fx, fy, 9.8, (-3, 0.6), 3.4)
        open_eye(b, nx, ny, 12, (-2.6, 0.6), 4.2)
        twig(b, [(nx + 8, ny - 10.4), (nx + 6.8, ny - 2), (nx + 9, ny + 5), (nx + 8, ny + 12.6)], ((nx + 10.6, ny + 3.6), (nx + 18.4, ny - 0.6)))
        beard(b, at, 0)
        brows(b, at, False)
        bill(b, at, False)
        mallet(b, 7.4, 48.4, 2.4, 24)
        grip(b, 8.6, 60.6)
    return b


def main() -> None:
    put("eagleowl", [(m, lambda m=m: face(m)) for m in MOODS], book="faces_owlwood")


if __name__ == "__main__":
    main()
