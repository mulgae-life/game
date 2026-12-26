"""황새 어른의 대화창 얼굴.

실행: python3 tools/art/face_stork.py [--preview 폴더]
결과: public/assets/face_stork.png(72x72, 두 표정), sheets/faces_ricefield.json(표정 순서)
색과 장식은 den_ricefield.py의 몸 그림과 같다.
"""
from __future__ import annotations

import math
from collections.abc import Callable

from faces_boss import BR, FI, HA, IV, LA, NI, RED, ST, WHITE, XX, YY, Bust, area, oval, put, tufts
from pix import INK

ROBE = [IV[1], IV[2], IV[3], WHITE]
BILL = [ST[0], ST[1], ST[2], ST[3]]
HATC = [INK, HA[0], HA[1], HA[2]]
FEATHER = [NI[1], NI[2], NI[3], NI[4]]
MOODS = ("normal", "laugh")
Pt = tuple[float, float]


def turn(cx: float, cy: float, deg: float) -> Callable[..., tuple[float, ...]]:
    """(cx, cy)를 원점으로 deg만큼 돌린 자리"""
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return lambda x, y, *k: (cx + c * x - s * y, cy + s * x + c * y, *k)


def crown(b: Bust, cx: float, cy: float, rot: float) -> None:
    """정자관. 말총으로 짠 두 층이 山 모양으로 솟고 귀가 옆으로 뻗는다. (cx, cy)는 밑단 가운데"""
    spin = turn(cx, cy, rot)

    def at(x: float, y: float, *k: int) -> tuple[float, ...]:
        return spin(x * 0.9, y * 0.78, *k)

    inner = area(at(-14, -6, 1), at(-15, -14), at(-21, -20, 1), at(-12, -19), at(-5, -19.6), at(0, -23.6, 1), at(5, -19.6), at(12, -19), at(21, -20, 1), at(15, -14), at(14, -6, 1))
    b.form(inner, HATC, 8, 0.02, INK)
    b.line([at(-19, -19), at(-12, -17.8), at(-5, -18.4), at(0, -22, 1), at(5, -18.4), at(12, -17.8), at(19, -19)], HA[3], inner)
    outer = area(at(-17.6, 1, 1), at(-18.4, -5), at(-22, -9), at(-26, -13, 1), at(-19, -12), at(-7, -11), at(0, -16, 1), at(7, -11), at(19, -12), at(26, -13, 1), at(22, -9), at(18.4, -5), at(17.6, 1, 1), at(0, 3.4))
    b.form(outer, HATC, 9, 0.02, INK)
    b.fill(outer & ((XX + YY) % 4 == 0) & (YY % 2 == 0), INK)
    rim = [at(-24.4, -12), at(-19, -10.8), at(-7, -9.8), at(0, -14.6, 1), at(7, -9.8), at(19, -10.8), at(24.4, -12)]
    b.line(rim, HA[3], outer)
    b.line([(x, y + 1) for x, y, *_ in rim], HA[2], outer)
    b.line([at(0, -13), at(0, 0)], INK, outer)
    b.form(b.strand([at(-17.6, 0.6), at(0, 2.8), at(17.6, 0.6)], [1.9] * 3), HA[:3], 2, 0.1, INK, soft=1)


def pipe(b: Bust, bowl: Pt, end: Pt) -> None:
    """곰방대. bowl은 대통, end는 물부리 쪽"""
    stem = b.strand([bowl, end], [1.6, 1.6])
    b.form(stem, [LA[1], LA[3], LA[4]], 2, 0.1, INK, soft=1)
    x, y = bowl
    b.form(b.strand([(x + 4, y + 1.4), (x, y)], [1.9, 2.2]), BR[1:], 2, 0.1, INK, soft=1)
    b.form(area((x - 3, y - 6, 1), (x + 3, y - 6, 1), (x + 2.6, y + 1), (x, y + 2.4), (x - 2.6, y + 1)), BR, 3, 0.1, INK, soft=1)
    b.fill(oval(x, y - 5.6, 1.6, 0.8), FI[2])


def claw(b: Bust, pts: list[Pt], r: float) -> None:
    """손가락처럼 쓰는 검은 깃"""
    b.form(b.strand(pts, [r, r * 1.05, r * 0.5]), FEATHER, 2.4, 0.14, INK, soft=1)


def robe(b: Bust) -> None:
    """두루마기 깃처럼 여민 몸깃과 긴 목"""
    body = area((13, 74, 1), (18, 65), (28, 58), (46, 54), (60, 57), (67.4, 65), (69.4, 74, 1))
    b.form(body, ROBE, 11, 0.02)
    for p in ([(64, 62), (63, 73)], [(59, 64), (58, 73)], [(20, 67), (19, 73)]):
        b.line(p, IV[1], body)
    neck = area((36, 42, 1), (59, 40, 1), (61, 50), (60, 60), (50, 71), (38, 69), (33, 58))
    b.form(neck, ROBE, 10, 0.0, INK)
    # 검은 깃과 흰 동정
    side = area((63, 48, 1), (67, 54, 1), (58, 66), (46, 76, 1), (36, 76, 1), (50, 65), (59, 56))
    b.form(side, [NI[0], NI[1], NI[2]], 4, 0, INK, clip=body | neck)
    b.line([(61, 51), (58, 57), (49, 65), (37, 74)], WHITE, body | neck)
    b.line([(60, 51), (57, 57), (48, 65), (36, 74)], WHITE, body | neck)
    b.line([(59, 51), (56, 57), (47, 65), (35, 74)], IV[1], body | neck)
    # 앞섶에 수염처럼 늘어진 깃
    tufts(b, [(55, 48, 0, 11, 2.8), (50, 48, -2, 17, 3.2), (37, 47, -6, 14, 2.8), (45, 48, -5, 22, 3.4), (40, 48, -5, 20, 3.2)], ROBE, IV[0], 0.08, 0.05)


def bill(b: Bust, laugh: bool) -> None:
    """길고 굵은 부리"""
    if laugh:
        low = area((38, 44, 1), (24, 50.6), (10, 58, 1), (23, 56.6), (36, 51.6, 1), (40, 48))
        gap = area((38, 40, 1), (20, 40.6, 1), (15, 54, 1), (24, 51), (39, 46, 1))
        b.sep(low, INK)
        b.fill(gap, RED[0])
        b.sep(gap, INK)
        b.form(area((37, 43), (30, 44), (22, 48.4), (26, 50), (36, 47)), [RED[1], RED[2], RED[3]], 2, 0, clip=gap, soft=1)
        b.form(low, BILL[:3], 4, 0.1, INK, soft=2)
        at = turn(38, 38, 9)
    else:
        b.form(area((38, 44, 1), (20, 46.6), (3, 50, 1), (20, 50.4), (36, 50, 1), (40, 47)), BILL[:3], 4, 0.04, INK, soft=2)
        at = turn(38, 38, 0)
    up = area(at(-1, -7.6), at(-14, -4), at(-27, 3), at(-36, 9.6, 1), at(-22, 9), at(-8, 8), at(1, 6), at(2.6, -1))
    b.form(up, BILL, 6, 0.06, INK, soft=2)
    b.line([at(-4, -4.4), at(-14, -1.6), at(-26, 4.8)], ST[4], up)
    b.line([at(-9, 2), at(-15, 3.4)], INK, up)


def face(mood: str) -> Bust:
    b = Bust()
    laugh = mood == "laugh"
    robe(b)
    # 뒤통수로 뻗친 깃과 머리
    tufts(b, [(60, 33, 8, 6, 3), (59, 39, 8, 8, 3.2)], ROBE, INK, 0)
    head = area((31, 35), (32, 26), (39, 20), (50, 19), (60, 24), (63.6, 34), (60.8, 45), (51, 51), (41, 51), (33, 46))
    b.form(head, ROBE, 13, 0.08, INK)
    leg = {"K": INK, "w": WHITE, "v": IV[2], "r": RED[2], "R": RED[1], "o": RED[3], "d": IV[1]}
    # 먼 눈
    if laugh:
        b.grid(30, 25, ["..rrrr.", ".rKKKKr", "rKKwwKKr", "rwwwwwwr", "wwwwwwww"], leg)
    else:
        b.grid(30, 25, ["..rrrr.", ".rKKKKr", "rKwwwwr", "rwwKKwr", "rwKKKwr", "rwwKKwr", ".rwwwr.", "..rrr.."], leg)
    bill(b, laugh)
    # 가까운 눈
    if laugh:
        b.grid(43, 29, ["....rrrrrrr....", "..rrrKKKKKrrr..", ".rrKKKKKKKKKrr.", "rrKKKRRRRRKKKrr", "rKKRwwwwwwwRKKr", "rKRwwwwwwwwwRKr", ".r...........r.", "...ddddddddd..."], leg)
        b.line([(59, 33), (62, 31)], IV[0], head)
        b.line([(59, 36), (62, 36)], IV[0], head)
    else:
        b.grid(43, 29, ["....rrrrrrr....", "..rrRRRRRRRrr..", ".rRRRRRRRRRRRr.", "rKKKKKKKKKKKKKr", "rKwwKKKKwwwwKKr", ".rKwKKKwwwvKrr.", "..rrKKKKKKrrr..", "....RRRRRR....."], leg)
        b.line([(47, 39), (52, 40), (57, 38)], IV[1], head)
    # 흰 눈썹
    lift = -1.4 if laugh else 1
    tufts(b, [(53, 26.4 + lift * 0.4, 13, 3 - lift * 2, 2), (45, 27 + lift, 13, -2, 2.2)], [IV[2], IV[3], WHITE], INK, 0.12, -0.12)
    crown(b, 45.6 + laugh * 0.6, 19.6 + laugh * 0.8, 9 if laugh else 0)
    # 곰방대와 쥔 손. 조용히 하라며 깃 하나를 세워 부리에 댄다
    if laugh:
        pipe(b, (6, 66), (36, 76))
        hand = (27, 71)
    else:
        pipe(b, (6, 61), (36, 74))
        hand = (26, 67)
        claw(b, [(25, 66), (20, 56), (18, 43.6)], 2.4)
    x, y = hand
    b.form(b.strand([(x + 14, y + 8), (x + 6, y + 3), (x, y)], [6, 5, 4]), ROBE, 5, 0.05, INK)
    b.form(oval(x, y, 4.6, 4), FEATHER, 4, 0.05, INK)
    for i in range(3):
        claw(b, [(x + 2, y - 2 + i * 2.6), (x - 3, y - 2.6 + i * 2.6), (x - 6 + i, y + i * 2.6)], 1.7)
    return b


def main() -> None:
    put("stork", [(m, lambda m=m: face(m)) for m in MOODS], book="faces_ricefield")


if __name__ == "__main__":
    main()
