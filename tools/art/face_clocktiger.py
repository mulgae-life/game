"""기계 호랑이의 대화창 얼굴.

실행: python3 tools/art/face_clocktiger.py [--preview 폴더]
결과: public/assets/face_clocktiger.png(72x72, normal·wound), sheets/faces_scrapyard.json
색과 장식은 몸 그림(tiger_clocktiger.py)을 따른다. 왼쪽을 본다. 빛은 왼쪽 위.
"""
from __future__ import annotations

import math
from collections.abc import Callable, Sequence

import numpy as np

from faces_boss import BR, FF, FOX, HA, IV, LA, N, PA, RED, ROSE, WHITE, XX, YY, Bust, Mask, Ramp, area, curve, hues, oval, put
from pix import INK, Cv

At = Callable[..., tuple[float, ...]]
Pt = Sequence[float]
JET = [INK, HA[0], HA[1], HA[2]]  # 줄무늬 자리에 박은 검은 옻칠. FOX와 단계가 짝을 이룬다
MUZZLE = [PA[1], PA[2], PA[3], IV[3]]
SIZE = 0.95  # 머리 도안을 줄여 왼쪽 수염이 설 자리를 낸다
INNER = (XX > 0) & (XX < N - 1) & (YY > 0)  # 칸 가장자리에 외곽선이 설 자리를 남긴다


def turn(deg: float, cx: float, cy: float, dx: float = 0, dy: float = 0, size: float = 1) -> At:
    """(cx, cy) 둘레로 돌리고 줄이고 옮기는 자리바꿈. 셋째 값은 그대로 넘긴다"""
    c, s = size * math.cos(math.radians(deg)), size * math.sin(math.radians(deg))
    return lambda x, y, *k: (cx + dx + (x - cx) * c - (y - cy) * s, cy + dy + (x - cx) * s + (y - cy) * c, *k)


class Toy(Bust):
    """철사 수염은 외곽선을 두른 뒤에 얹어야 가늘게 남는다"""

    def __init__(self) -> None:
        super().__init__()
        self.wires: list[list[Pt]] = []

    def done(self) -> Cv:
        self.a[~INNER] = 0
        cv = super().done()
        for w in self.wires:
            q = [(math.floor(x + 0.5), math.floor(y + 0.5)) for x, y in curve(w) if 0.5 <= x < N - 1.5]
            cv.dots([(x, y + 1) for x, y in q], INK)
            cv.dots(q, BR[3])
        return cv

    # ---- 나무와 쇠
    def board(self, h: At, pts: Sequence[Pt], ramp: Ramp, r: float = 3, bias: float = 0, edge: str | None = INK, clip: Mask | None = None) -> Mask:
        """모서리를 깎은 널"""
        return self.form(area(*(h(x, y, 1) for x, y in pts)), ramp, r, bias, edge, clip, soft=1)

    def seam(self, h: At, pts: Sequence[Pt], m: Mask, ramp: Ramp) -> None:
        """널과 널 사이의 틈. 아래 모서리에 빛이 걸린다"""
        g = Bust()
        g.line(curve([h(*p) for p in pts], n=8), INK)  # line은 점 사이를 열여섯 번만 재므로 긴 줄은 미리 쪼갠다
        self.fill(np.roll(g.on, 1, 0), ramp[-1], m)
        self.fill(g.on, ramp[0], m)

    def grain(self, h: At, m: Mask, ramp: Ramp, rows: Sequence[Sequence[Pt]]) -> None:
        """나뭇결"""
        for pts in rows:
            g = Bust()
            g.line([h(*p) for p in pts], INK)
            self.step(g.on, ramp, -1, m)

    def stripe(self, h: At, pts: Sequence[Pt], w: float, m: Mask, src: Ramp = FOX, dst: Ramp = JET) -> None:
        """명암은 두고 칠만 바꾼다"""
        hues(self, self.strand([h(*p) for p in pts], [w, w * 0.8, 0.5]) & m, src, dst)

    def bolt(self, x: float, y: float, r: float, tilt: float = -36) -> None:
        """홈이 파인 굵은 축"""
        self.form(oval(x, y, r, r), BR, r, 0.05, INK, soft=1)
        c, s = math.cos(math.radians(tilt)) * r * 0.62, math.sin(math.radians(tilt)) * r * 0.62
        self.line([(x - c, y - s + 1), (x + c, y + s + 1)], BR[3])
        self.line([(x - c, y - s), (x + c, y + s)], INK)

    def nail(self, x: float, y: float) -> None:
        i, j = round(x), round(y)
        self.px(BR[0], (i + 1, j), (i, j + 1), (i + 1, j + 1))
        self.px(BR[3], (i, j))


# ---------------------------------------------------------------- 태엽
def key(b: Toy, h: At, x: float, y: float, foot: float) -> None:
    """나비 모양 태엽 손잡이. (x, y)는 가운데, foot은 축의 길이"""
    b.board(h, [(x - 2.4, y), (x + 2.4, y), (x + 2.4, y + foot), (x - 2.4, y + foot)], BR, 2.4)
    b.board(h, [(x - 4, y + foot - 6), (x + 4, y + foot - 6), (x + 4, y + foot), (x - 4, y + foot)], BR, 2.4)
    for s in (-1, 1):
        wing = area(*(h(x + s * u, y + v) for u, v in ((1, -3), (4, -9), (8, -11), (11, -7), (10.4, 1.6), (7, 5.4), (3, 4.4))))
        hole = area(*(h(x + s * u, y + v) for u, v in ((4.4, -2.6), (6, -6), (7.8, -6), (8, -2), (6.8, 1.2), (4.8, 1))))
        b.form(wing & ~hole, BR, 2.6, 0.06, INK, soft=1)
    b.form(oval(*h(x, y - 0.6), 3.4, 4), BR, 3, 0.1, INK, soft=1)
    b.form(oval(*h(x, y - 0.6), 1.5, 1.8), RED[1:], 1.6, 0.1, soft=1)


# ---------------------------------------------------------------- 몸
def body(b: Toy) -> None:
    """가슴의 널, 놋쇠 목, 어깨의 관절"""
    o = turn(0, 0, 0)
    b.board(o, [(14, 66), (60, 62), (64, 80), (12, 80)], FOX, 5, -0.2)
    b.board(o, [(18, 56), (54, 54), (54, 69), (18, 69)], BR, 5, -0.04)
    for x in (22, 32, 42):
        b.nail(x, 67)
    ball = b.form(oval(61, 72, 13, 13), FOX, 11, 0.06, INK)
    for pts in ([(47, 66), (52, 67), (55, 70)], [(56, 57), (58, 61), (58, 64)], [(70, 60), (68, 63), (66, 65)]):
        b.stripe(o, pts, 1.9, ball)
    b.bolt(61, 70, 4.4)


# ---------------------------------------------------------------- 머리
def ear(b: Toy, x: float, y: float, r: float) -> None:
    b.form(oval(x, y, r, r), [HA[0], HA[1], HA[2], HA[3]], r, -0.04, INK)
    b.form(oval(x - 0.4, y + 1.2, r * 0.6, r * 0.62), ROSE, r * 0.6, 0.06, INK, soft=1)


def ruff(b: Toy, h: At) -> None:
    """톱으로 켠 볼 갈기"""
    m = b.board(h, [(44, 16), (60, 17), (57, 25), (66, 30), (59, 34), (68, 42), (60, 45), (64, 56), (53, 55), (48, 64), (40, 60)], PA, 4, 0.02)
    for y0, x1, y1 in ((21, 62, 28), (32, 63, 41), (44, 62, 54)):
        b.stripe(h, [(x1, y1), (57, y0 + 4), (51, y0 + 1)], 1.8, m, PA)


def eye(b: Toy, x: float, y: float, r: float, look: Pt, shut: float = 0) -> None:
    """놋쇠 테에 끼운 유리 눈. shut은 인형 눈처럼 내려온 눈꺼풀의 비율"""
    b.form(oval(x, y, r, r), BR, 3, 0.08, INK, soft=1)
    b.fill(oval(x, y, r - 1.5, r - 1.5), INK)
    g = oval(x, y, r - 2.3, r - 2.3)
    b.fill(g, WHITE)
    b.fill(g & ~oval(x - 0.8, y + 1.6, r - 2.4, r - 2.4), IV[2])
    b.fill(g & ~oval(x - 1.6, y - 1.6, r - 2, r - 2), IV[3])
    px, py = x + look[0], y + look[1]
    k = r * 0.5
    b.fill(oval(px, py, k + 0.6, k + 0.6), FF[0], g)
    b.fill(oval(px, py, k - 0.3, k - 0.3), FF[1], g)
    b.fill(oval(px + 0.6, py + 1.2, k - 1.2, k - 1.4), FF[2], g)
    b.fill(oval(px, py, k * 0.5, k * 0.56), INK, g)
    i, j = round(px - k * 0.5), round(py - k * 0.55)
    if shut:
        low = y - r + 2 * r * shut + (XX - x) * 0.1
        b.fill(g & (YY < low + 2), INK)
        b.form(g & (YY < low), FOX, 4, 0.05, soft=1)
        j = max(j, round(y - r + 2 * r * shut) + 2)
    b.px(WHITE, (i, j), (i + 1, j), (i, j + 1), (i + 1, j + 1))


def fang(b: Toy, h: At, x: float, y: float, w: float, ln: float, bend: float = 0) -> None:
    m = b.strand([h(x, y), h(x, y + ln * 0.5), h(x + bend, y + ln)], [w, w * 0.8, 0.5])
    b.form(m, [IV[1], IV[2], IV[3], WHITE], w, 0.16, INK, soft=1)


def teeth(b: Toy, way: Sequence[Pt], ln: float) -> None:
    """윗잇몸 선을 따라 끼운 네모난 이"""
    for (x0, y0), (x1, y1) in zip(way, way[1:]):
        m = area((x0, y0 - 2, 1), (x1 - 1, y1 - 2, 1), (x1 - 1, y1 + ln, 1), (x0, y0 + ln, 1))
        b.sep(m, INK)
        b.fill(m, IV[3])
        b.fill(m & (XX > x1 - 2.2), IV[2])


def face(b: Toy, h: At) -> Mask:
    f = b.board(h, [(9, 20), (15, 14), (45, 14), (53, 20), (55, 42), (50, 56), (16, 56), (7, 48), (6, 30)], FOX, 5, 0.04)
    b.step(area(h(48, 20, 1), h(56, 18, 1), h(56, 58, 1), h(44, 58, 1), h(47, 44)), FOX, -1, f)
    b.grain(h, f, FOX, ([(26, 24), (26, 34)], [(44, 40), (47, 41), (52, 41)], [(9, 24), (8.6, 34)], [(30, 16), (29.6, 22)]))
    for pts, w in (
        ([(57, 25), (50, 27), (45, 25)], 2.4), ([(57, 34), (51, 36), (45.6, 34.6)], 2.4), ([(56, 44), (50, 44.6), (45, 43)], 1.9),
        ([(42, 12), (44, 17), (42, 21)], 2.1), ([(50, 15), (49, 19), (46, 23)], 1.9), ([(12, 14), (15, 18), (14, 21)], 1.9), ([(4, 38), (8, 39.6), (11, 38.6)], 1.7),
    ):
        b.stripe(h, pts, w, f)
    return f


def crest(b: Toy, h: At) -> None:
    """이마의 놋쇠판에 새긴 한 일 자"""
    m = b.board(h, [(18, 6.4), (41, 6.4), (42, 18), (30, 22), (17, 18)], BR, 3, 0.05)
    for y0, y1, c in ((12, 15, BR[3]), (11, 14, INK)):
        b.fill(area(h(22, y0, 1), h(37.6, y0, 1), h(37.6, y1, 1), h(22, y1, 1)), c, m)
    for x, y in ((20, 8.6), (38, 8.6), (29, 17.8)):
        b.nail(*h(x, y))


def muzzle(b: Toy, h: At, low: Sequence[Pt]) -> Mask:
    """나무를 깎은 주둥이. low는 윗입술의 선"""
    m = area(*(h(*q) for q in ((3, 45), (9, 40.6), (19, 39), (30, 39.4), (39, 44), (42, 50))), *(h(x, y, 1) for x, y in low))
    b.form(m, MUZZLE, 8, 0.0, INK)
    b.grain(h, m, MUZZLE, ([(5, 49), (9, 47.6), (13, 48)], [(25, 44), (31, 45), (37, 48)], [(24, 53), (31, 53), (36, 54)]))
    b.line([h(18, 45), h(18, 56)], PA[0], m)
    for x, y in ((8, 50), (11, 53), (7, 53.4), (26, 49.6), (30, 51.6), (26.6, 53)):
        px, py = h(x, y)
        b.px(HA[1], (round(px), round(py)))
    return m


def nose(b: Toy, h: At) -> None:
    m = b.board(h, [(9, 36), (12, 34.6), (25, 34.6), (28, 36), (26.6, 40), (20.6, 46), (16, 46), (10, 40)], RED, 3, 0.02)
    b.fill(oval(*h(14, 37.6), 1.9, 0.8), WHITE, m)


def brow(b: Toy, h: At, pts: Sequence[Pt]) -> None:
    b.board(h, pts, JET, 3, 0.12)


def whiskers(b: Toy, h: At, droop: float) -> None:
    b.wires += [
        [h(5, 47), h(3, 46 + droop * 0.3), h(0, 43 + droop)],
        [h(4, 51), h(2, 51 + droop * 0.3), h(-1, 50 + droop)],
        [h(35, 43), h(46, 40 + droop * 0.4), h(58, 35 + droop)],
        [h(37, 46), h(47, 44.6 + droop * 0.4), h(60, 41 + droop)],
    ]


def oil(b: Toy, x: float, y: float) -> None:
    """눈에서 눈물처럼 흐른 기름 한 방울"""
    i, j = round(x) - 3, round(y)
    b.grid(i, j, ["..KK..", "..KK..", "..oK..", ".KoKK.", ".KooK.", "KsoooK", "KwsooK", "KwoooK", "KsoooK", ".KooK.", "..KK.."], {"K": INK, "o": HA[0], "s": HA[2], "w": WHITE})


# ---------------------------------------------------------------- 표정
def normal() -> Toy:
    b = Toy()
    h = turn(0, 62, 64, 0, -1.6, SIZE)
    key(b, turn(0, 0, 0), 59.4, 13, 24)
    body(b)
    ruff(b, h)
    ear(b, *h(14, 11), 7)
    ear(b, *h(46.6, 10.6), 8.6)
    # 경첩에 매달린 아래턱
    j = b.board(h, [(8, 55), (40, 55), (51, 49), (56, 57), (46, 65), (13, 65.6), (6, 62)], PA, 4, -0.02)
    b.seam(h, [(7, 61.6), (50, 61.6)], j, PA)
    b.stripe(h, [(44, 68), (41, 64), (42, 61)], 1.4, j, PA)
    face(b, h)
    muzzle(b, h, [(40, 56), (6, 56), (2, 52)])
    nose(b, h)
    b.fill(area(h(9, 56, 1), h(39, 56, 1), h(39, 59, 1), h(9, 59, 1)), INK)
    teeth(b, [(x, 56) for x in (15, 19, 23, 27, 31, 35)], 2)
    fang(b, h, 9, 55, 2.8, 9, 1.6)
    fang(b, h, 37, 55, 3, 9.6, -1)
    b.bolt(*h(49.6, 54), 5.6)
    eye(b, *h(15, 30), 7.4, (-1.6, 0.8))
    eye(b, *h(36.4, 30), 9, (-2.2, 0.8))
    crest(b, h)
    brow(b, h, [(21.6, 28), (16, 23), (7, 19), (4.6, 23), (11, 26), (16, 28), (20.6, 32)])
    brow(b, h, [(25.6, 28), (34, 22), (47, 18), (50, 23.4), (42, 26), (34, 28), (27, 32)])
    whiskers(b, h, 0)
    return b


def wound() -> Toy:
    """태엽이 다 풀려 고개와 눈꺼풀이 내려왔다. 그래도 턱은 웃는다"""
    b = Toy()
    h = turn(-6, 36, 60, 1, 1.4, SIZE)
    key(b, turn(24, 51.4, 38), 51.4, 16.4, 22)
    body(b)
    ruff(b, h)
    ear(b, *h(14, 11), 7)
    ear(b, *h(46.6, 10.6), 8.6)
    j = b.board(h, [(8, 60), (24, 63), (38, 59), (50, 47), (56, 54), (46, 66), (31, 70), (13, 69), (6, 65)], PA, 4, -0.02)
    b.seam(h, [(8, 65), (24, 67), (38, 64), (46, 60)], j, PA)
    face(b, h)
    # 입꼬리가 경첩 쪽으로 말려 올라간다
    mouth = area(*(h(*q) for q in ((6, 54, 1), (18, 57), (32, 55), (47, 42, 1), (44, 54), (34, 62), (20, 64.4), (9, 62))))
    b.sep(mouth, INK)
    b.fill(mouth, LA[0])
    b.form(oval(*h(24, 63.4), 10, 3.6), RED, 3, 0.05, clip=mouth)
    muzzle(b, h, [(44, 49), (40, 53), (30, 57), (18, 58), (6, 55), (2, 51)])
    teeth(b, [h(*q) for q in ((12, 57), (16, 57.8), (20, 58), (24, 57.8), (28, 57), (32, 56))], 2)
    fang(b, h, 9, 54.4, 2.6, 7.4, 1.4)
    fang(b, h, 36, 53.6, 2.7, 7.4, -1)
    nose(b, h)
    b.bolt(*h(51, 53), 5.4)
    eye(b, *h(15, 31), 7.4, (-1.2, 2.2), 0.44)
    eye(b, *h(36.4, 31), 9, (-1.8, 2.4), 0.44)
    crest(b, h)
    brow(b, h, [(20.4, 18.6), (13, 19.4), (5, 24.6), (6.4, 28), (13.6, 23), (21, 22.4)])
    brow(b, h, [(27, 18.6), (37, 17.4), (50, 22), (49, 26.4), (37, 21.2), (27.4, 22.4)])
    oil(b, *h(32, 40))
    whiskers(b, h, 6)
    return b


def main() -> None:
    put("clocktiger", [("normal", normal), ("wound", wound)], book="faces_scrapyard")


if __name__ == "__main__":
    main()
