"""먼저 뛰는 쥐의 대화창 얼굴.

실행: python3 tools/art/face_dashrat.py [--preview 폴더]
결과: public/assets/face_dashrat.png(72x72, normal·puff), sheets/faces_dashlane.json(표정 순서)
색과 장식은 몸 그림(den_dashlane.py의 왕)을 따른다. 왼쪽을 본다. 빛은 왼쪽 위.
"""
from __future__ import annotations

import math
from collections.abc import Callable, Sequence

import numpy as np

from faces_boss import BL, IV, N, RED, RO, ROSE, SK, WHITE, XX, YY, Bust, Mask, area, curve, grow, hues, oval, put
from pix import INK, Cv

Pt = Sequence[float]
At = Callable[..., tuple[float, ...]]

FUR = [RO[0], RO[2], RO[3], RO[4], RO[5]]
FUR_FAR = [RO[0], RO[1], RO[2], RO[3]]
MILK = [IV[0], IV[1], IV[2], IV[3], WHITE]
PINK = [ROSE[0], ROSE[1], ROSE[2], SK[3]]
CLOTH = [IV[1], IV[2], IV[3], WHITE]
BAND = [RED[1], RED[2], RED[3]]
TONGUE = [ROSE[0], ROSE[1], ROSE[2], SK[3]]
INNER = (XX > 0) & (XX < N - 1) & (YY > 0)  # 칸 가장자리에 외곽선이 설 자리를 남긴다

EYE = {"K": INK, "w": WHITE, "v": IV[2], "l": SK[3], "m": SK[2], "g": SK[1]}
KEEN = [
    ".........KKKK.",
    "......KKKKKKKK",
    "...KKKKKKwwwKK",
    "KKKKKKKwwwwwwK",
    "KKKKKKKKwwwwwK",
    "KKKwwKKKwwwwwK",
    "KKKwwKKKwwwwvK",
    "KKKKKKKKwwwwvK",
    "KKKKKKwKwwwwvK",
    "KKKKKKKKwwwvvK",
    "KwKKKKKwwwwvK.",
    ".KwwwwwwwvvvK.",
    "..KKwwvvvvKK..",
    "....KKKKKK....",
]
KEEN_FAR = [
    ".........",
    ".KKKKK...",
    "KwwKKKKKK",
    "KwwwKKKKK",
    "KKKKKKwKK",
    "KKKKKKwwK",
    "KwwKKKwwK",
    "KwwKKKwwK",
    "KKKKKKwvK",
    "KKKKwKwvK",
    ".KKKKwvK.",
    ".KKwwvvK.",
    "...KKKK..",
]
TIRED = [
    "....KKKKKK....",
    "..KKllllllKK..",
    ".KllllllllllK.",
    "KlllllllllllmK",
    "KllllllllllmmK",
    "KmmmmmmmmmmmmK",
    "KKKKKKKKKKKKKK",
    "KwKKwwKKwwwwvK",
    "KwKKwwKKwwwwvK",
    "KwKKKKKKwwwvvK",
    ".KwKKKKwwwvvK.",
    "..KKwwwvvvKK..",
    "....KKKKKK....",
]
TIRED_FAR = [
    "...KKKK..",
    ".KKllllK.",
    ".KlllllmK",
    "KllllllmK",
    "KmmmmmmmK",
    "KKKKKKKKK",
    "KKwwKKwwK",
    "KKwwKKwvK",
    "KKKKKKwvK",
    ".KKKKwvK.",
    ".KKwvvK..",
    "...KKK...",
]


def turn(deg: float, cx: float, cy: float, dx: float = 0, dy: float = 0) -> At:
    """머리를 (cx, cy) 둘레로 기울여 옮기는 자리바꿈. 양수면 주둥이를 든다"""
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return lambda x, y, *k: (cx + dx + (x - cx) * c - (y - cy) * s, cy + dy + (x - cx) * s + (y - cy) * c, *k)


class Runner(Bust):
    """수염과 김은 외곽선을 두른 뒤에 얹는다. 먹선이 붙으면 철사로 보인다"""

    def __init__(self) -> None:
        super().__init__()
        self.after: list[tuple[Sequence[Pt], str]] = []

    def form(self, m: Mask, *args, **kw) -> Mask:
        return super().form(m & INNER, *args, **kw)

    def done(self) -> Cv:
        cv = super().done()
        for pts, c in self.after:
            for x, y in curve(pts):
                i, j = math.floor(x + 0.5), math.floor(y + 0.5)
                if 0 < i < N - 1 and 0 < j < N:
                    cv.px(i, j, c)
        return cv


def hairs(b: Bust, spots: Sequence[tuple[float, float, float]], m: Mask) -> None:
    """세 가닥씩 모은 털결. 값은 (x, y, 눕는 쪽)"""
    for x, y, deg in spots:
        t = math.radians(deg)
        ux, uy = math.cos(t), -math.sin(t)
        for i, ln in enumerate((3, 5, 3)):
            p = (x + uy * (i - 1) * 2.4, y - ux * (i - 1) * 2.4)
            b.step(b.strand([p, (p[0] + ux * ln, p[1] + uy * ln)], [0.6, 0.5]), FUR, -1, m)


# ---------------------------------------------------------------- 몸
def body(b: Bust, heave: float = 0) -> None:
    """마른 어깨, 흰 가슴, 등에 멘 헝겊 패"""
    m = b.form(area((20, 82, 1), (23, 68), (31, 58), (44, 50), (58, 50 - heave), (67, 57 - heave), (74, 70), (75, 82, 1)), FUR, 12, 0.04, INK)
    hues(b, area((10, 84), (18, 64), (30, 54), (39, 58), (41, 68), (39, 84)) & m, FUR, MILK)
    for y in (64, 69):
        b.line([(25, y + 1), (32, y + 2), (38, y)], IV[1], m)
    hairs(b, ((46, 66, -70), (50, 60, -60)), m)
    # 등에서 어깨를 넘어온 패의 위 귀퉁이와 가슴으로 내려온 끈
    strap = b.strand([(59, 54 - heave), (49, 58), (42, 65), (38, 74)], [2.4, 2.4, 2.4, 2.4])
    b.form(strap, CLOTH, 2.6, 0.06, INK, soft=1)
    full = area((52, 57 - heave, 1), (71, 48 - heave, 1), (90, 56, 1), (90, 90, 1), (60, 90, 1))
    t = b.form(full, CLOTH, 6, 0.14, INK)
    rim = t & ~grow(grow(~full)) & grow(grow(grow(~full)))
    b.fill(rim & ((np.floor(XX) + np.floor(YY)) % 5 < 3), RED[2])
    b.fill(oval(66, 66.4, 3.8, 3.8) & t, INK)


# ---------------------------------------------------------------- 머리
def ear(b: Bust, x: float, y: float, rx: float, ry: float, deg: float, far: bool = False) -> None:
    """커다란 둥근 귀. 귓속이 오목해 빛 쪽 테두리 밑이 어둡다"""
    b.form(oval(x, y, rx, ry, deg), FUR_FAR if far else FUR, 5, 0.06, INK)
    m = oval(x - 0.2, y + 0.4, rx - 3, ry - 3, deg) & INNER
    b.sep(m, FUR[0] if far else FUR[1])
    b.fill(m, ROSE[0] if far else ROSE[1])
    if far:
        b.fill(m & ~oval(x - 2.4, y - 2.4, rx - 3, ry - 3, deg), ROSE[1])
        return
    b.fill(m & ~oval(x + 2.4, y + 3, rx - 3, ry - 3, deg), ROSE[0])
    b.fill(m & ~oval(x - 2.6, y - 3.4, rx - 3, ry - 3, deg), ROSE[2])
    b.fill(m & ~oval(x - 0.8, y - 1.2, rx - 3, ry - 3, deg), SK[3])


def tails(b: Bust, runs: Sequence[Sequence[Pt]]) -> None:
    """바람에 날리는 머리띠의 두 가닥"""
    for pts in runs:
        m = b.strand(pts, [2.2, 3.2, 3.6, 3.4]) & INNER
        # 끝을 비스듬히 자른다. 둥글게 두면 소시지로 보인다
        (px, py), (qx, qy) = pts[-2], pts[-1]
        ln = math.hypot(qx - px, qy - py)
        ux, uy = (qx - px) / ln, (qy - py) / ln
        m &= (XX - qx) * ux + (YY - qy) * uy + ((XX - qx) * -uy + (YY - qy) * ux) * 0.5 < 0
        b.sep(m, INK)
        b.fill(m, RED[2])
        b.line([(x - 0.4, y - 1.8) for x, y in pts], RED[3], m)
        b.line([(x + 0.4, y + 2.2) for x, y in pts], RED[1], m)


def band(b: Bust, h: At, m: Mask, slip: float = 0) -> None:
    """이마를 동인 붉은 머리띠"""
    pts = [h(19, 30 + slip), h(26, 24 + slip * 0.8), h(35, 20 + slip * 0.5), h(46, 19 + slip * 0.2), h(57, 24)]
    g = b.form(b.strand(pts, [3, 3.4, 3.6, 3.6, 3.2]) & grow(m), BAND, 3.4, 0.06, INK, soft=1)
    b.line([(x, y - 1.4) for x, y in pts[:4]], RED[3], g)
    b.line([(x + 0.4, y + 2) for x, y in pts], RED[1], g)
    # 천이 접힌 자국
    for p, q in ((h(29, 20 + slip), h(30.6, 25 + slip)), (h(41, 17.6 + slip * 0.4), h(41.6, 21.6 + slip * 0.4))):
        b.line([p, q], RED[1], g)


def skull(b: Bust, h: At) -> Mask:
    """뾰족한 주둥이가 긴 머리"""
    m = b.form(area(*(h(*q) for q in ((4, 41), (9, 37), (17, 33.6), (23, 27), (31, 19), (43, 16), (54, 20), (60, 31), (59, 43), (52, 52), (40, 56), (27, 54), (14, 50), (6, 47)))), FUR, 15, 0.06, INK)
    pale = area(*(h(*q) for q in ((0, 43), (12, 42), (22, 43), (31, 46), (41, 45), (49, 47), (55, 52), (50, 64), (20, 64), (0, 54))))
    hues(b, pale & m, FUR, MILK)
    return m


def nose(b: Bust, h: At) -> None:
    x, y = h(6.6, 41)
    n = b.form(oval(x, y, 5.6, 5), PINK, 5, 0.1, INK, soft=2)
    b.fill(oval(x - 2, y - 2, 1.4, 1), WHITE, n)
    # 벌름거리는 콧구멍
    b.fill(oval(x - 1, y + 1.8, 1.7, 1.2, -16), ROSE[0], n)
    b.fill(oval(x - 1.2, y + 2, 1, 0.8), INK, n)


def teeth(b: Bust, h: At, x: float, y: float) -> None:
    """앞니 둘"""
    i, j = h(x, y)
    b.grid(round(i), round(j), ["KKKKKKKKKKK", "KwwwwKwwwwK", "KwwwwKwwwwK", "KwwwwKwwwwK", "KwwwvKwwwvK", "KwwvvKwwvvK", ".KKKKKKKKK."], EYE)


def stare(b: Bust, p: Pt, rows: Sequence[str]) -> None:
    b.grid(round(p[0] - len(rows[0]) / 2), round(p[1] - len(rows) / 2), rows, EYE)


def whiskers(b: Runner, runs: Sequence[Sequence[Pt]]) -> None:
    for r in runs:
        b.after.append((r, IV[3]))


def drop(b: Bust, x: int, y: int, big: bool = True) -> None:
    rows = ["...K...", "..KbK..", "..KbK..", ".KwbbK.", ".KwbbK.", "KwbbbnK", "KwbbbnK", "KbbbnnK", ".KKKKK."] if big else ["..K..", ".KbK.", ".KbK.", "KwbbK", "KwbnK", ".KKK."]
    b.grid(x, y, rows, {"K": INK, "b": BL[4], "n": BL[3], "w": WHITE})


# ---------------------------------------------------------------- 표정
def normal() -> Bust:
    """코를 벌름거리며 앞만 본다"""
    b = Runner()
    h = turn(0, 40, 40, 1, 0)
    body(b)
    ear(b, 38, 12, 9.4, 9, 0, True)
    m = skull(b, h)
    hairs(b, ((49, 43, -40), (18, 37, 20)), m)
    teeth(b, h, 13, 49)
    b.line([h(8, 48), h(16, 50), h(27, 50), h(36, 48), h(41, 43)], INK)
    b.line([h(39.6, 41.4), h(42, 42), h(43.6, 44)], FUR[1], m)
    nose(b, h)
    stare(b, h(24, 34), KEEN_FAR)
    stare(b, h(38.6, 35), KEEN)
    band(b, h, m)
    tails(b, ([(52, 30), (55, 40), (61, 46), (67, 55)], [(53, 29), (59, 37), (65, 36), (72, 41)]))
    ear(b, 55, 17.4, 14, 12.6, -28)
    whiskers(b, ([(18, 44), (14, 35), (13, 25)], [(20, 45), (11, 52), (3, 56)], [(23, 47), (17, 59), (9, 66)]))
    # 코를 벌름거린다
    x, y = h(6.6, 41)
    for r, t0, t1 in ((8.4, 84, 128), (11.6, 88, 116)):
        b.after.append(([(x + r * math.cos(math.radians(t)), y - r * math.sin(math.radians(t))) for t in np.linspace(t0, t1, 4)], WHITE))
    return b


def puff() -> Bust:
    """땀범벅에 혀를 빼물고 헐떡인다"""
    b = Runner()
    h = turn(9, 42, 40, 2, 2)
    body(b, 1.4)
    ear(b, 40, 15, 9, 7, -20, True)
    m = skull(b, h)
    hairs(b, ((54, 41, -40),), m)
    # 벌어진 아래턱과 입속
    b.form(b.strand([h(42, 50), h(34, 59), h(26, 62), h(19, 61.6)], [6, 5, 4.2, 3]), MILK[:4], 5, 0.06, INK)
    gap = area(*(h(*q) for q in ((9, 49), (22, 50), (36, 48), (43, 46), (41, 53), (33, 58), (22, 60), (13, 58)))) & INNER
    b.sep(gap, INK)
    b.fill(gap, RED[0])
    t = b.form(b.strand([h(32, 54), h(24, 57), h(20, 64), h(20, 74)], [4, 5, 5.6, 5.4]), TONGUE, 5, 0.08, INK, soft=2)
    b.line([h(28, 56), h(22, 59), h(20, 66), h(20, 74)], ROSE[0], t)
    teeth(b, h, 11, 47)
    nose(b, h)
    # 달아오른 볼
    x, y = h(47.4, 41.6)
    c = oval(x, y, 4.8, 3.2, -10) & m
    b.fill(c, ROSE[2])
    for k in (-3, 0):
        b.line([(x + k, y + 1.4), (x + k + 2, y - 1.4)], ROSE[1], c)
    stare(b, h(24, 34), TIRED_FAR)
    stare(b, h(38.6, 35), TIRED)
    band(b, h, m, 1)
    # 바람이 멎어 두 가닥이 축 늘어졌다
    tails(b, ([(59, 33), (65, 41), (66, 49), (65, 57)], [(57, 33), (59, 43), (57, 51), (54, 60)]))
    ear(b, 58, 24, 13, 10.6, 24)
    drop(b, 2, 62, False)
    drop(b, 16, 8)
    drop(b, 5, 20, False)
    drop(b, 47, 1)
    whiskers(b, ([(19, 42), (12, 35), (7, 29)], [(18, 45), (9, 49), (2, 50)]))
    return b


def main() -> None:
    put("dashrat", [("normal", normal), ("puff", puff)], book="faces_dashlane")


if __name__ == "__main__":
    main()
