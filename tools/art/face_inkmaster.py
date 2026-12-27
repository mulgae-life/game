"""먹물 선생의 대화창 얼굴.

실행: python3 tools/art/face_inkmaster.py [--preview 폴더]
결과: public/assets/face_inkmaster.png(72x72, normal·proud), sheets/faces_mudflat.json(표정 순서)
색과 장식은 den_mudflat.py의 몸 그림과 같다. 왼쪽을 본다. 빛은 왼쪽 위.
"""
from __future__ import annotations

import math
from collections.abc import Callable, Sequence

import numpy as np

from faces_boss import BL, BR, DI, FF, HA, IV, PA, RED, ROSE, ST, TE, WHITE, XX, YY, Bust, Mask, area, curve, hues, oval, put
from pix import INK, PAL

Pt = tuple[float, float]
At = Callable[..., tuple[float, ...]]
PUR, GLOW = PAL["purple"], PAL["glow"][0]
SKIN = [PUR[0], PUR[1], ROSE[0], ROSE[1], ROSE[2]]
LEG = [PUR[0], ROSE[0], ROSE[1], ROSE[2]]
LEG_FAR = [PUR[0], PUR[1], ROSE[0], ROSE[1]]
HEMP = [INK, HA[0], HA[1], ST[1]]
GOWN = [IV[0], IV[1], IV[2], IV[3], WHITE]
BEARD = [IV[1], IV[2], IV[3]]
JADE = [TE[0], TE[1], TE[2], TE[3]]
INNER = (XX > 0) & (XX < 71) & (YY > 0)  # 칸 가장자리에 외곽선이 설 자리를 남긴다


def turn(rot: float, to: Pt) -> At:
    """to를 원점으로 rot도 돌린 자리. 양수면 왼쪽이 들린다"""
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    return lambda x, y, *k: (to[0] + c * x - s * y, to[1] + s * x + c * y, *k)


# ---------------------------------------------------------------- 다리와 소품
def leg(b: Bust, pts: Sequence[Pt], r: Sequence[float], side: int = 0, far: bool = False) -> None:
    """긴 다리. side 쪽으로 빨판이 줄지어 보인다"""
    m = b.strand(pts, r) & INNER
    b.form(m, LEG_FAR if far else LEG, max(r), 0.04, INK, soft=2)
    if not side:
        return
    s = curve(pts)
    rr = np.interp(np.linspace(0, len(r) - 1, len(s)), range(len(r)), r)
    acc = 0.0
    for i in range(1, len(s) - 1):
        acc += float(np.hypot(*(s[i] - s[i - 1])))
        if acc < rr[i] * 1.2 + 1.4:
            continue
        acc = 0
        dx, dy = s[i + 1] - s[i - 1]
        ln = math.hypot(dx, dy) or 1
        x, y = s[i][0] - dy / ln * rr[i] * 0.5 * side, s[i][1] + dx / ln * rr[i] * 0.5 * side
        k = max(1.0, rr[i] * 0.34)
        b.fill(oval(x, y, k + 0.8, k + 0.8), PUR[1] if far else ROSE[0], m)
        b.fill(oval(x, y, k, k), GLOW, m)


def coil(b: Bust, x: float, y: float, w: float, r: float, n: int = 2, far: bool = False) -> None:
    """물건을 감아 쥔 다리 끝"""
    for i in range(n):
        k = y + (i - (n - 1) / 2) * r * 1.8
        b.form(b.strand([(x - w, k + 1.2), (x, k + 0.4), (x + w, k - 1.2)], [r * 0.9, r, r * 0.85]) & INNER, LEG_FAR if far else LEG, r, 0.1, INK, soft=1)


def cane(b: Bust, pts: Sequence[Pt]) -> None:
    """회초리"""
    m = b.strand(pts, [0.9, 1.4, 1.7, 1.8]) & INNER
    b.form(m, PA, 2, 0.1, INK, soft=1)
    s = curve(pts)
    for t in (0.2, 0.42, 0.62):
        x, y = s[int(len(s) * t)]
        b.px(DI[1], (round(x), round(y)))


def book(b: Bust, at: At) -> None:
    """푸른 표지의 책을 덮어 옆구리에 꼈다"""
    back = area(at(-8, -15, 1), at(10, -15, 1), at(10, 14, 1), at(-8, 14, 1)) & INNER
    b.form(back, BL[1:4], 4, 0, INK, soft=1)
    pages = area(at(-7, -13, 1), at(9, -13, 1), at(9, 14, 1), at(-7, 14, 1)) & back
    b.fill(pages, IV[3])
    b.line([at(-7, -11), at(9, -11)], IV[1], pages)
    cover = area(at(-9, -9, 1), at(9, -9, 1), at(9, 15, 1), at(-9, 15, 1)) & INNER
    b.form(cover, BL[1:4], 5, 0.06, INK, soft=1)
    b.fill(area(at(-4, -6, 1), at(1, -6, 1), at(1, 6, 1), at(-4, 6, 1)) & cover, IV[3])


def seal(b: Bust, x: float, y: float) -> None:
    """옥 도장. (x, y)는 손잡이의 가운데"""
    m = area((x - 7, y + 4, 1), (x + 7, y + 4, 1), (x + 7.6, y + 15, 1), (x - 7.6, y + 15, 1)) & INNER
    b.form(m, JADE, 5, 0.06, INK, soft=1)
    b.line([(x - 4, y + 7), (x - 4, y + 12)], WHITE, m)
    b.form(b.strand([(x - 7, y + 16), (x + 7, y + 16)], [1.5, 1.5]) & INNER, RED[1:], 2, 0.1, INK, soft=1)
    b.form(oval(x, y, 5, 4.6) & INNER, JADE, 5, 0.1, INK, soft=1)
    b.px(WHITE, (round(x) - 2, round(y) - 2))


def gown(b: Bust, d: float = 0) -> None:
    """검은 깃을 댄 흰 유복"""
    m = area((3, 80, 1), (6, 64 + d), (14, 55 + d), (30, 52 + d), (50, 52 + d), (62, 54 + d), (69, 62 + d), (71, 80, 1)) & INNER
    b.form(m, GOWN, 10, 0.04, INK)
    b.line([(12, 64 + d), (10, 72)], IV[1], m)
    b.line([(65, 62 + d), (63, 72)], IV[1], m)
    b.line([(64, 62 + d), (62, 72)], WHITE, m)
    for pts in ([(62, 52 + d), (58, 62 + d), (48, 78)], [(14, 53 + d), (16, 64 + d), (26, 78)]):
        b.form(b.strand(pts, [3.6, 3.6, 3.6]) & m, HEMP[:3], 3, 0, INK, soft=1)


# ---------------------------------------------------------------- 머리
def beard(b: Bust, at: At, sway: float = 0) -> None:
    """수염처럼 늘어진 짧은 다리들. 뿌리는 살빛이고 끝으로 갈수록 희다"""
    jag = np.array([0, 2, 1, 3, 1, 0, 2])[XX.astype(int) % 7]
    for dx, ln, c in ((-16.4, 11, -4), (15.6, 11, 4), (-10.4, 15.4, -3.6), (10.4, 15.4, 3.6), (-3.8, 18, -2.6), (3.6, 18, 2.8)):
        x, y = at(dx, 19)
        m = b.strand([(x, y), (x + dx * 0.06 + sway * 0.3, y + ln * 0.5), (x + dx * 0.04 + sway, y + ln * 0.86), (x + c + sway, y + ln * 0.98), (x + c * 1.5 + sway, y + ln * 0.8)], [4, 3.6, 2.8, 1.8, 0.8]) & INNER
        b.form(m, LEG[1:], 4, 0.04, INK, soft=1)
        hues(b, m & (YY > y + ln * 0.34 + jag), LEG[1:], BEARD)


HEAD = ((-26, 6), (-28, -6), (-23, -17), (-10, -21), (9, -21), (23, -18), (29.6, -6), (26.4, 10), (15.6, 21.4), (-3, 24), (-17.6, 19.4))


def skull(b: Bust, at: At) -> Mask:
    m = area(*(at(*p) for p in HEAD)) & INNER
    b.form(m, SKIN, 18, 0.25, INK)
    # 입이 그늘에 묻히지 않게 입가를 불룩하고 밝게 한다
    b.form(oval(*at(-5, 15.4), 13.4, 7), SKIN[2:], 7, 0.12, clip=m, soft=2)
    # 벼루처럼 반질반질한 윤기
    b.fill(b.strand([at(-24, 4), at(-25.4, -1), at(-25.4, -6)], [0.7, 1.4, 1]), WHITE, m)
    b.fill(oval(*at(-22.6, 8.4), 1, 1), WHITE, m)
    for x, y, r in ((24.6, -9, 2), (21.4, -3.4, 1.3), (26, -2, 1.1)):
        b.fill(oval(*at(x, y), r, r), ROSE[1], m)
    return m


def cap(b: Bust, at: At, sway: float = 0) -> None:
    """검은 유건. 원점은 이마 띠의 가운데. 뒤로 끈 두 가닥이 늘어진다"""
    for dx, dy in ((32, 16), (26.6, 21)):
        b.form(b.strand([at(18, 1), at(25, 5 + dy * 0.2), at(dx + sway, dy)], [1.8, 1.9, 1.5]) & INNER, HEMP[1:], 2, 0, INK, soft=1)
    for pts in ([(12, 4, 1), (31, 2, 1), (14, -13, 1)], [(-13, 4, 1), (-30, 3, 1), (-14, -12.4, 1)]):
        m = area(*(at(*p) for p in pts)) & INNER
        b.form(m, HEMP, 5, 0.04, INK, soft=1)
        b.line([at(*pts[1][:2]), at((pts[0][0] + pts[2][0]) / 2, -5)], HA[0], m)
    m = area(*(at(x, y, 1) for x, y in ((-17, 5), (-16, -6), (-9, -14.6), (10, -14.6), (17, -6), (18, 5), (0, 3)))) & INNER
    b.form(m, HEMP, 7, 0.04, INK, soft=2)
    b.line([at(-8, -14), at(0.4, -7), at(9, -14)], INK, m)
    b.line([at(-7, -12.4), at(0, -6), at(0, 1)], HA[2], m)
    b.line([at(1, -6), at(1, 2)], INK, m)
    b.form(b.strand([at(-17, 4), at(-6, 2.4), at(8, 2.4), at(18, 4)], [1.5] * 4), [HA[0], HA[1], HA[2]], 2, 0.1, INK, soft=1)


def brow(b: Bust, pts: Sequence[Sequence[float]], r: Sequence[float]) -> None:
    """하얗게 센 눈썹"""
    b.form(b.strand(pts, r), [*BEARD, WHITE], 3, 0.1, INK, soft=1)


def peer_eye(b: Bust, x: float, y: float, rx: float, ry: float, slope: float) -> None:
    """돋보기 너머로 내려다보는 눈. 문어라서 눈동자가 옆으로 길다. slope가 양수면 오른쪽이 처진다"""
    m = oval(x, y, rx, ry)
    b.sep(m, INK)
    b.fill(m, WHITE)
    b.fill(m & (XX > x + rx * 0.5), IV[3])
    ix, iy = x - rx * 0.28, y + ry * 0.06
    b.fill(oval(ix, iy, rx * 0.5, ry * 0.36), INK, m)
    v = YY - (y - ry * 0.46) - (XX - x) * slope
    b.fill(m & (v < 0), ROSE[1])
    b.fill(m & (v < -1.4), ROSE[2])
    b.fill(m & (v >= 0) & (v < 1.4), INK)
    b.px(WHITE, (round(ix - rx * 0.26), round(iy)), (round(ix - rx * 0.26) + 1, round(iy)))


def moon_eye(b: Bust, x: float, y: float, r: float) -> None:
    """흐뭇해서 초승달이 된 눈"""
    m = oval(x, y, r, r * 0.86)
    b.form(m, [ROSE[2], GLOW], r, 0.16, ROSE[0], soft=1)
    q = [(x + u * r, y + v * r) for u, v in ((-0.86, 0.34), (-0.5, -0.24), (0, -0.46), (0.5, -0.24), (0.86, 0.34))]
    b.fill(b.strand(q, [0.8, 1.2, 1.3, 1.2, 0.8]), INK)


def lens(b: Bust, x: float, y: float, r: float) -> None:
    """돋보기 알. 살갗이 비쳐 보이므로 테만 두르고 빛줄기를 긋는다"""
    d = np.hypot(XX - x, YY - y)
    # 눈의 흰자가 그대로 비치면 빛줄기와 뭉친다. 알 속은 살갗만 남긴다
    b.form(d <= r, [ROSE[0], ROSE[1], ROSE[2]], r, -0.06, soft=2)
    b.fill((d <= r + 1.1) & (d > r - 2.4), INK)
    b.fill((d <= r) & (d > r - 1.5), BR[2])
    b.fill((d <= r) & (d > r - 1.5) & (XX + YY < x + y - 3), BR[3])
    b.fill((d <= r) & (d > r - 1.5) & (XX + YY > x + y + 8), BR[1])
    x, y = round(x), round(y)
    b.line([(x - 4, y + 2), (x + 1, y - 3)], FF[3])
    b.line([(x - 3, y + 3), (x + 2, y - 2)], FF[3])
    b.line([(x - 1, y + 4), (x + 3, y)], FF[3])


def glasses(b: Bust, at: At, m: Mask, y: float) -> None:
    for d, c in ((-1, INK), (0, BR[2]), (1, INK)):
        b.line([at(15, y - 2 + d), at(29, y - 10 + d)], c, m)
    for d, c in ((-2, INK), (-1, BR[3]), (0, BR[2]), (1, INK)):
        b.line([at(-9, y - 1 + d), at(-4.6, y - 2.4 + d), at(0, y - 1 + d)], c)
    lens(b, *at(-15, y), 7)
    lens(b, *at(7, y), 8)


def cheek(b: Bust, x: float, y: float, rx: float, ry: float, m: Mask) -> None:
    b.fill(oval(x, y, rx, ry), ROSE[2], m)


# ---------------------------------------------------------------- 표정
def normal() -> Bust:
    b = Bust()
    at = turn(-3, (37, 34))
    gown(b)
    book(b, turn(10, (62.4, 69)))
    leg(b, [(72, 66), (66, 70), (58, 73), (52, 77)], [2.6, 3, 3, 3], -1)
    beard(b, at)
    m = skull(b, at)
    cheek(b, *at(-24, 13), 2, 1.4, m)
    cheek(b, *at(20, 12), 3.6, 2, m)
    b.fill(b.strand([at(-10, 18.4), at(-5, 19), at(1, 18)], [0.6, 0.8, 0.6]), INK)
    b.line([at(-7, 21), at(-3, 21)], ROSE[1])
    peer_eye(b, *at(-15, -1.4), 7, 7, 0.06)
    peer_eye(b, *at(7.4, -1.4), 8.2, 7.8, -0.1)
    glasses(b, at, m, 9.4)
    brow(b, [at(-23, -8.6), at(-15, -11.6), at(-8, -8.6)], [1.5, 2.7, 1.6])
    brow(b, [at(0, -9), at(8, -12.2), at(18, -8.4)], [1.8, 3, 1])
    cap(b, turn(-3, at(1.6, -18.6)[:2]))
    cane(b, [(5, 24), (4, 38), (6, 54), (8, 74)])
    leg(b, [(22, 78), (15, 74), (10, 68), (8, 62)], [4, 4, 3.4, 3], 0, True)
    coil(b, 6.4, 60, 3.6, 2.4)
    return b


def proud() -> Bust:
    b = Bust()
    at = turn(5, (37, 35))
    gown(b, 1)
    beard(b, at, -1)
    m = skull(b, at)
    cheek(b, *at(-23.4, 13), 2.4, 2, m)
    cheek(b, *at(18.4, 10), 4.2, 2.6, m)
    # 기울여 그으면 입꼬리의 계단이 울퉁불퉁해져 반듯하게 긋는다
    for d in (0, 1):
        b.line([(22, 49 + d), (26, 52 + d), (31, 53 + d), (36, 53 + d), (41, 52 + d), (45, 49 + d)], INK)
    b.line([(29, 56), (36, 56)], ROSE[1])
    moon_eye(b, *at(-15, -3.4), 6.8)
    moon_eye(b, *at(7.4, -3.4), 8)
    glasses(b, at, m, 6.6)
    brow(b, [at(-23, -8.4), at(-15, -13), at(-8, -11)], [1.3, 2.7, 1.7])
    brow(b, [at(0, -11.4), at(8, -13.6), at(18, -8.6)], [1.8, 3, 1])
    cap(b, turn(5, at(1.6, -19)[:2]), 1)
    leg(b, [(46, 78), (58, 75), (67, 70), (67.6, 60)], [4, 4, 3.6, 3], 0)
    seal(b, 61, 51)
    leg(b, [(68, 69), (68.4, 61), (64.6, 60), (61.4, 61.6)], [3, 2.8, 2.3, 1.6])
    leg(b, [(1, 76), (6, 68), (14, 65), (22, 66), (27, 62)], [5, 4.6, 3.8, 3, 1.8], 1)
    return b


if __name__ == "__main__":
    put("inkmaster", [("normal", normal), ("proud", proud)], book="faces_mudflat")
