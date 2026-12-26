"""족제비 대감의 대화창 얼굴.

실행: python3 tools/art/face_weaselking.py [--preview 폴더]
결과: public/assets/face_weaselking.png(72x72, normal·caught), sheets/faces_badgerden.json(표정 순서)
색과 장식은 몸 그림(den_badgerden.py의 족제비 대감)을 따른다. 왼쪽을 본다. 빛은 왼쪽 위.
"""
from __future__ import annotations

import math
from collections.abc import Callable, Sequence

from faces_boss import BL, BR, DI, FI, FOX, HA, IV, LA, P, PA, RED, ROSE, ST, TE, WHITE, XX, YY, Bust, Mask, Ramp, area, oval, put, tufts
from pix import INK

PU = P["purple"]
Pt = Sequence[float]
At = Callable[..., tuple[float, ...]]

FUR = [DI[1], BR[1], BR[2], FOX[3]]
SILK = [PU[0], PU[1], PU[2], PU[3]]
VEIL = [HA[0], HA[1], HA[2]]  # 눈을 덮은 어두운 탈
HORSE = [HA[0], HA[0], HA[1], HA[2]]  # 말총
CURL = [IV[1], IV[2], IV[3], WHITE]
SHINE = [FI[3], BR[3], FI[4], WHITE]
MOODS = ("normal", "caught")

EYE = {"K": INK, "w": WHITE, "v": IV[2], "y": BR[3], "o": BR[2], "h": HA[2], "H": HA[3], "d": HA[1]}
SLY = [
    "....HHHHHh....",
    "..HHHHHHhhhh..",
    ".HHHhhhhhhhhhK",
    "KKKKKKKKKKKKKK",
    "KKKKKKKKKKKKKK",
    "KwyKwKKywwwwK.",
    "KwyKKKKywwwwK.",
    ".KoyKKyowwvK..",
    "..KooowwvvK...",
    "...KKKKKKK....",
]
SLY_FAR = [
    "...HHHh..",
    ".HHHhhhh.",
    "HHhhhhhhK",
    "KKKKKKKKK",
    "KKKKKKKKK",
    "KyKwKKywK",
    "KyKKKKywK",
    ".KyKKyvK.",
    "..KoovK..",
    "...KKK...",
]
WIDE = [
    "....KKKKKK....",
    "..KKwwwwwwKK..",
    ".KwwwwwwwwwwK.",
    "KwwwwwwwwwwwwK",
    "KwyyyywwwwwwwK",
    "KyKwKKywwwwwwK",
    "KyKKKKywwwwwwK",
    "KoKKKKowwwwwvK",
    "KwoooowwwwwwvK",
    ".KwwwwwwwwvvK.",
    "..KKwwwvvvKK..",
    "....KKKKKK....",
]
WIDE_FAR = [
    "...KKKK..",
    ".KKwwwwK.",
    "KwwwwwwwK",
    "KyyywwwwK",
    "KKwKywwwK",
    "KKKKywwwK",
    "KKKKowwwK",
    "KooowwwvK",
    "KwwwwwvvK",
    ".KwwvvvK.",
    "..KKKKK..",
]


def turn(cx: float, cy: float, deg: float, dx: float = 0, dy: float = 0) -> At:
    """(cx, cy) 둘레로 기울이고 옮기는 자리바꿈. 셋째 값은 그대로 넘긴다"""
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return lambda x, y, *k: (cx + dx + (x - cx) * c - (y - cy) * s, cy + dy + (x - cx) * s + (y - cy) * c, *k)


def fur(b: Bust, m: Mask, ramp: Ramp, spots: Sequence[tuple[float, float, float, float, int]]) -> None:
    """(x, y, 결의 dx, dy, 밝기 단계) 털결을 짧게 긋는다"""
    for x, y, dx, dy, d in spots:
        b.step(b.strand([(x, y), (x + dx, y + dy)], [0.55, 0.55]), ramp, d, m)


def crown(b: Bust, at: At) -> None:
    """두 겹으로 솟은 정자관. 원점은 아래 테의 가운데"""
    for rim, foot in (
        ([(-17, -17.6, 1), (-12.6, -13), (-6.6, -13.4), (0, -20, 1), (6.6, -13.4), (12.6, -13), (17, -17.6, 1)], 12),
        ([(-22.6, -11.4, 1), (-17, -6.6), (-8.6, -6.4), (0, -12.6, 1), (8.6, -6.4), (17, -6.6), (22.6, -11.4, 1)], 16.4),
    ):
        m = area(*(at(*q) for q in rim), at(foot + 1.8, -4), at(foot, 1, 1), at(-foot, 1, 1), at(-foot - 1.8, -4))
        b.form(m, HORSE, 8, 0.04, INK)
        # 말총을 성기게 짠 결
        b.fill(m & ((XX + YY) % 4 == 0) & (YY % 2 == 0), HA[0])
        b.line([at(x, y + 2, *k) for x, y, *k in rim], HA[2], m)
        b.line([at(x, y + 1, *k) for x, y, *k in rim], HA[3], m)
    b.form(b.strand([at(-16.4, 0.4), at(0, 2), at(16.4, 0.4)], [2] * 3), HA[:3], 2, 0.16, INK, soft=1)
    x, y = at(-5, -3)
    b.form(oval(x, y, 3.6, 3.6), BR[1:], 4, 0.05, INK, soft=1)
    b.form(oval(x, y, 1.7, 1.7), RED[1:], 2, 0.1, soft=1)


def coin(b: Bust, x: float, y: float, r: float = 4.4) -> None:
    b.form(oval(x, y, r, r), BR, r, 0.14, INK)
    cx, cy = round(x), round(y)
    b.px(INK, (cx, cy), (cx + 1, cy), (cx, cy + 1), (cx + 1, cy + 1))


def silk(b: Bust, hide: bool) -> None:
    """자줏빛 비단옷의 어깨와 긴 목, 겹친 깃, 엽전 목걸이"""
    lift = -3 if hide else 0
    body = area((13, 74, 1), (15, 67), (22, 60), (34, 56), (48, 54), (58, 56 - lift), (66, 62 - lift), (69.4, 74, 1))
    b.form(body, SILK, 11, 0.02, INK)
    # 어깨의 솔기와 주름
    b.line([(57, 58 - lift), (60, 65), (59, 74)], PU[0], body)
    b.line([(63, 63 - lift), (65, 70)], PU[1], body)
    b.line([(20, 64), (22, 72)], PU[1], body)
    neck = area((33, 42, 1), (34, 52), (31, 62), (38, 73), (46, 66), (55, 54), (58, 44), (56, 34, 1))
    b.form(neck, FUR, 12, -0.02, INK)
    fur(b, neck, FUR, [(41, 53, 0, 3, 1), (47, 51, -0.6, 3, -1), (52, 47, -0.6, 3, 1), (44, 60, -0.6, 3, 1), (38, 58, 0.4, 3, 1), (50, 56, -1, 2.6, -1)])
    for pts, r in (([(57, 50), (51, 61), (40, 73)], CURL[:3]), ([(28, 56), (32, 64), (40, 73)], CURL[1:])):
        b.form(b.strand(pts, [2.4] * 3), r, 3, 0.06, INK, soft=1)
    for x, y in ((56, 60 - lift * 0.5), (24, 61), (50, 67), (30, 68), (40, 70)):
        coin(b, x, y)


def tucked(b: Bust) -> None:
    """등 뒤에 꽂아 둔 저울"""
    rod = b.strand([(54, 66), (66, 40)], [1.6, 1.2])
    b.form(rod, [LA[0], DI[1], DI[2], DI[4]], 2, 0.1, INK, soft=1)
    for x, y in ((59, 55), (61, 51), (63, 47)):
        b.px(BR[3], (x, y))
    b.line([(66, 41), (66.4, 47)], PA[2])
    b.form(oval(66, 39.6, 2.2, 2.2), BR[1:], 2, 0.1, INK, soft=1)
    b.form(oval(66, 48, 2, 1.8), ST[1:4], 2, 0.1, INK, soft=1)
    m = area((64.4, 50, 1), (67.6, 50, 1), (69.6, 55), (68.6, 59), (63.4, 59), (62.4, 55))
    b.form(m, ST[:4], 5, 0.05, INK)


def hidden(b: Bust) -> None:
    """등 뒤로 감춘 빛나는 두루마리. 어깨 너머로 끝이 삐져나온다"""
    b.form(b.strand([(66, 44), (67.4, 38)], [1.9, 1.9]), LA[1:4], 2, 0.1, INK, soft=1)
    b.form(oval(67.6, 36, 2.4, 2.4), BR[1:], 2, 0.1, INK, soft=1)
    m = b.form(b.strand([(61, 68), (64.6, 47)], [5, 5]), SHINE, 5, 0.14, INK, soft=1)
    b.form(b.strand([(57, 52), (70, 54.4)], [1.4, 1.4]), RED[1:3], 2, 0.1, clip=m, soft=1)
    b.grid(64, 25, ["..f..", "..f..", "ffwff", "..f..", "..f.."], {"f": FI[4], "w": WHITE})


def ear(b: Bust, at: At, flat: bool) -> None:
    x, y = at(58, 30)
    if flat:
        b.form(oval(x, y + 1, 6.4, 4.6, 24), FUR, 6, 0.05, INK)
        b.form(oval(x + 0.4, y + 1.6, 3.4, 2, 24), ROSE[:2], 3, 0, HA[1], soft=1)
    else:
        b.form(oval(x, y, 6.2, 6.4), FUR, 6, 0.05, INK)
        b.form(oval(x, y + 0.6, 3.2, 3.6), ROSE[:2], 3, 0, DI[1], soft=1)
    # 옥 귀고리
    x, y = at(59, 40)
    b.form(oval(x, y, 3.4, 3.4), TE, 3, 0.12, INK, soft=1)
    b.px(INK, (round(x), round(y)))


def whisk(b: Bust, pts: Sequence[Pt], r: Sequence[float]) -> None:
    """기름 먹인 수염 한 가닥"""
    m = b.strand(pts, r)
    b.form(m, CURL, 2.4, 0.06, INK, soft=1)


def twirl(b: Bust) -> None:
    """먼 쪽 수염의 끝을 꼬는 손. 소매가 흘러내려 팔뚝이 보인다"""
    sleeve = area((1.6, 74, 1), (2.6, 68), (10, 66), (18.6, 68), (21, 74, 1))
    b.form(sleeve, SILK, 7, 0.06, INK)
    b.form(b.strand([(10.6, 68), (10.8, 60)], [4.2, 4.4]), FUR, 5, 0.02, INK, soft=1)
    b.form(b.strand([(3.8, 67.4), (10.6, 69), (17.6, 67.4)], [2.2] * 3), CURL[1:], 3, 0.1, INK, soft=1)


def pinch(b: Bust) -> None:
    """수염을 집은 엄지와 검지. 수염보다 앞에 온다"""
    b.form(b.strand([(14.6, 61), (15.6, 55.4), (12, 50.6)], [2.5, 2.4, 1.7]), FUR, 3, 0.1, INK, soft=1)
    b.form(oval(10.8, 62, 6.2, 5), FUR, 6, 0.12, INK, soft=1)
    # 말아 쥔 나머지 손가락
    for y in (60.4, 63.6):
        b.line([(10, y), (13, y + 0.4), (15.6, y - 0.4)], DI[0])
    b.form(b.strand([(6.6, 61), (5.4, 56.6), (8.4, 52)], [2.5, 2.2, 1.6]), FUR, 3, 0.12, INK, soft=1)
    # 남의 가락지
    b.grid(14, 56, ["JjjT", "jjTT"], {"J": TE[3], "j": TE[2], "T": TE[1]})
    b.grid(4, 58, ["RrRR", "RRRR"], {"r": RED[3], "R": RED[2]})


def drop(b: Bust, x: int, y: int, big: bool = True) -> None:
    """식은땀"""
    leg = {"K": INK, "b": BL[3], "B": BL[4], "w": WHITE}
    b.grid(x, y, ["..K..", ".KBK.", ".KBK.", "KBBbK", "KwBbK", "KBbbK", ".KKK."] if big else [".K.", "KBK", "KwK", "KbK", ".K."], leg)


def face(mood: str) -> Bust:
    b = Bust()
    hide = mood == "caught"
    h = turn(44, 36, 6, 0, 3) if hide else turn(44, 36, 0, 0, 2)

    def on(*pts: Pt) -> list[tuple[float, ...]]:
        return [h(*q) for q in pts]

    def dot(x: float, y: float) -> tuple[int, int]:
        p = h(x, y)
        return round(p[0]), round(p[1])

    (hidden if hide else tucked)(b)
    silk(b, hide)
    if not hide:
        twirl(b)

    # 볼에서 목으로 흐르는 털
    tufts(b, [(*h(x, y), dx, dy, w) for x, y, dx, dy, w in ((54, 37, 5, 9, 4), (49, 41, 3, 11, 4.4), (43, 43, 0, 11, 4.4))], FUR, DI[1], 0.02, 0.1)
    skull = area(*on((22, 31), (25, 22), (36, 18), (49, 19), (57, 26), (58.4, 36), (52, 45), (41, 49), (28, 46)))
    b.form(skull, FUR, 12, 0.1, INK)
    fur(b, skull, FUR, [(*h(x, y), 2, 2.4, d) for x, y, d in ((51, 37, 1), (47, 42, -1), (54, 32, -1), (43, 45, 1), (52, 42, 1))])
    ear(b, h, hide)

    # 주둥이
    muz = area(*on((40, 32), (30, 28.6), (20, 29.4), (10, 30), (7, 36), (11, 41), (20, 45.6), (32, 49), (43, 46), (47, 38)))
    b.form(muz, FUR, 9, 0.14, DI[1])
    b.sep(muz & ~skull, INK, ~skull)
    lip = on((11, 40), (20, 42), (30, 43), (38, 42), (43, 39)) if hide else on((11, 39.4), (20, 42), (30, 42), (40, 38), (46, 32.6))
    head = skull | muz
    # 옅은 턱
    jaw = area(*((x, y, 1) for x, y, *_ in lip[:4]), h(43, 44, 1), h(40, 52, 1), h(8, 50, 1)) & muz
    b.form(jaw, CURL[:3], 6, 0.06, soft=2)

    # 두 눈을 덮은 어두운 탈
    veil = area(*on((15, 31, 1), (20, 26.4), (28, 24), (40, 23.6), (47, 25.4), (52, 31, 1), (48, 34.4), (41, 36.4), (31, 35.6), (22, 34)))
    b.form(veil, VEIL, 9, 0, clip=head)
    # 콧잔등의 빛
    b.line(on((14, 32.4), (19, 33), (24, 35)), FOX[3], muz & ~veil)
    # 코
    nx, ny = h(9, 33)
    b.form(oval(nx, ny, 5, 4.4), [INK, HA[0], HA[1], HA[2]], 5, 0, INK)
    cx, cy = round(nx), round(ny)
    b.px(ST[4], (cx - 2, cy - 2), (cx - 1, cy - 2), (cx - 2, cy - 1))

    # 입
    if hide:
        bite = area(*on((17, 41, 1), (30, 42.4), (42, 39, 1), (41, 44), (30, 47.4), (18, 45.4)))
        b.sep(bite, INK)
        b.fill(bite, WHITE)
        b.fill(bite & (YY > h(30, 45)[1]), IV[2])
        b.line(on((17, 43.4), (22, 45), (27, 43.6), (32, 45.4), (37, 42.6), (42, 41.6)), INK, bite)
        for x in (22, 27, 32, 37):
            b.line(on((x, 40), (x, 48)), INK, bite)
        b.fill(area(*on((27.8, 41, 1), (31.4, 41, 1), (31.4, 44, 1), (27.8, 43, 1))) & bite, BR[3])
    else:
        grin = area(*on((19, 42, 1), (30, 42.4), (38, 39.6), (42.4, 37, 1), (41, 41.6), (36, 45), (27, 47)))
        b.sep(grin, INK)
        b.fill(grin, WHITE)
        b.fill(grin & ~grin[[*range(2, len(grin)), -1, -1]], IV[2])
        b.fill(grin & (XX >= 29) & (XX < 32), BR[3])
        b.fill(grin & (XX >= 29) & (XX < 32) & ~grin[[*range(2, len(grin)), -1, -1]], BR[2])
        for x in (24, 28, 32, 36, 40):
            b.fill(grin & (XX == x), INK)
        b.fill(grin & (XX > 40), IV[2])
        # 볼로 말려 올라간 입꼬리
        b.line(on((38, 39.6), (43, 36), (46, 32)), INK)
        b.line(on((44, 31.6), (46.6, 31), (49, 32.6)), INK)

    # 눈
    ex, ey = dot(40, 28)
    fx, fy = dot(25, 29)
    if hide:
        b.grid(ex - 7, ey - 6, WIDE, EYE)
        b.grid(fx - 5, fy - 6, WIDE_FAR, EYE)
    else:
        b.grid(ex - 7, ey - 5, SLY, EYE)
        b.grid(fx - 5, fy - 6, SLY_FAR, EYE)

    crown(b, turn(0, 0, 13, 43, 21) if hide else turn(0, 0, -3, 40, 20.4))

    # 수염
    if hide:
        # 꼬임이 풀려 축 처졌다
        whisk(b, on((14, 39.6), (9, 43), (6, 49), (7, 56), (4, 60)), [2.6, 2.6, 1.9, 1.4, 0.6])
        whisk(b, on((17, 40), (23, 47), (33, 50.6), (41, 53), (43, 58), (48, 60)), [2.2, 2.6, 2.4, 2, 1.5, 0.6])
        drop(b, 16, 12)
        drop(b, 49, 38)
        drop(b, 4, 21, False)
    else:
        whisk(b, [(14, 42), (11, 47.6), (5.4, 50), (2.2, 46.4), (4, 43), (6.6, 44.4)], [3, 2.5, 1.7, 1.2, 0.9, 0.6])
        pinch(b)
        whisk(b, [(17, 42), (22, 49), (32, 53.6), (43, 53.6), (51.4, 49), (51, 43.4), (46.4, 44), (47.4, 47.4)], [2.2, 2.7, 2.6, 2.2, 1.7, 1.3, 1, 0.7])
    return b


def main() -> None:
    put("weaselking", [(m, lambda m=m: face(m)) for m in MOODS], book="faces_badgerden")


if __name__ == "__main__":
    main()
