"""여왕벌의 대화창 얼굴.

실행: python3 tools/art/face_beequeen.py [--preview 폴더]
결과: public/assets/face_beequeen.png(72x72, normal·askew), sheets/faces_beehill.json
색과 장식은 몸 그림(den_beehill.py의 여왕벌)을 따른다. 왼쪽을 본다. 빛은 왼쪽 위.
"""
from __future__ import annotations

import math
from collections.abc import Callable, Sequence

import numpy as np

from faces_boss import BR, FF, FI, FOX, HA, IV, RED, ROSE, ST, WHITE, XX, YY, Bust, area, oval, put, tufts
from pix import INK, PAL

Pt = tuple[float, float]
PU = PAL["purple"]
GOLD = [FOX[1], FOX[2], FI[3], BR[3]]
WIG = [INK, HA[0], HA[1], HA[2]]
SILK = PU[:4]
PEARL = [IV[1], IV[2], IV[3], WHITE]
WING = [ST[2], ST[3], ST[4], WHITE]

EYES = {
    "normal": (
        ["....uuuuuuuu....", "..uuUUUuuuuuuu.K", "KKKKKKKKKKKKKKKK", ".KKKKKKKKKKKKKK.", "..KKwKKpKwwwKK..", "..KKKKppKwwvK...", "...KKppPKwvK....", "....KKKKKKK.....", "......ooo......."],
        ["..uuuuu.", "uUUuuuuu", "KKKKKKKK", ".KKKKKKK", ".KwKpKwv", ".KKKpKwv", "..KpPKv.", "...KKK.."],
    ),
    "askew": (
        ["...uuUUuuu....", "..uKKKKKKKKKKK", ".KKwwwwwwwwKK.", "KKwwKKwwwwwwKK", "KwwKKKKwwwwwvK", "KKwKKppKwwwvvK", ".KKKpPPKwwvvK.", "..KKKPKwwvvK..", "...KKKKKKKK..."],
        ["..uUuu..", ".KKKKKK.", "KKwwwwKK", "KwKKwwwK", "KKKKKwvK", "KKpPKwvK", ".KKPKvK.", "..KKKK.."],
    ),
}
EYE_C = {"K": INK, "w": WHITE, "v": ST[4], "u": PU[2], "U": PU[3], "p": PU[2], "P": PU[3], "o": FOX[1]}


def polar(p: Pt, deg: float, r: float) -> Pt:
    a = math.radians(deg)
    return p[0] + r * math.cos(a), p[1] - r * math.sin(a)


def wing(b: Bust, outer: Sequence[Sequence[float]], veins: Sequence[Sequence[Pt]], ramp: Sequence[str]) -> None:
    m = b.form(area(*outer), ramp, 8, 0.14, INK)
    for v in veins:
        b.line(v, ramp[0], m)


def feather_fan(b: Bust, root: Pt, plumes: Sequence[tuple[float, float]]) -> None:
    """깃털 부채. 깃마다 (방향, 길이)이고 뒤에 놓일 깃부터 적는다"""
    for g, ln in plumes:
        m = b.strand([root, polar(root, g, ln * 0.55), polar(root, g, ln)], [1, 3.4, 2.8])
        b.form(m, PEARL, 4, 0.22, INK, soft=1)
        far = np.hypot(XX - root[0], YY - root[1])
        b.fill(m & (far > ln - 3.6), PU[3])
        b.fill(m & (far > ln - 0.6), PU[2])
        b.line([root, polar(root, g, ln * 0.72)], IV[1], m)
    b.form(oval(*root, 4.4, 4.4), BR, 4, 0.1, INK)
    b.form(oval(*root, 2, 2), RED[1:], 2, 0.1, BR[0], soft=1)


def tremble_pin(b: Bust, at: Callable[[float, float], Pt], x: float, y: float, r: float, springs: Sequence[tuple[float, float]]) -> None:
    """떨잠. 꽃 모양 놋쇠판 위에서 구슬 달린 용수철이 떤다. springs는 (방향, 길이)"""
    c = at(x, y)
    for i, (g, k) in enumerate(springs):
        p = polar(c, g, r + k)
        b.fill(b.strand([c, p], [0.9, 0.9]), INK)
        b.line([c, p], BR[2])
        b.form(oval(*p, 1.7, 1.7), RED[1:] if i == 1 else PEARL[1:], 2, 0.15, INK, soft=1)
    for g in range(0, 360, 60):
        b.fill(oval(*polar(c, g + 30, r * 0.62), r * 0.5 + 1, r * 0.5 + 1), INK)
    for g in range(0, 360, 60):
        b.form(oval(*polar(c, g + 30, r * 0.62), r * 0.5, r * 0.5), BR[1:], 3, 0.08, BR[0], soft=1)
    b.form(oval(*c, r * 0.5, r * 0.5), RED[1:], 3, 0.1, BR[0], soft=1)


def queen(mood: str) -> Bust:
    b = Bust()
    askew = mood == "askew"
    turn, slip = (15, (3, 2)) if askew else (0, (0, 0))
    cs, sn = math.cos(math.radians(turn)), math.sin(math.radians(turn))

    def at(x: float, y: float) -> Pt:
        """가체와 함께 기우는 자리"""
        dx, dy = x - 32, y - 28
        return 32 + slip[0] + cs * dx - sn * dy, 28 + slip[1] + sn * dx + cs * dy

    # 날개
    wing(b, [(48, 60, 1), (56, 48), (66, 42), (70, 46), (68, 55), (58, 62, 1)], [[(54, 57), (60, 51), (67, 47)], [(58, 58), (66, 53)]], [ST[1], ST[2], ST[3]])
    wing(b, [(46, 54, 1), (48, 36), (54, 17), (63, 6), (69, 8), (70, 22), (65, 40), (54, 55, 1)],
         [[(52, 48), (60, 28), (65, 11)], [(56, 48), (64, 34), (67, 22)], [(60, 28), (67, 22)]], WING)

    # 저고리
    body = area((10, 74, 1), (13, 67), (22, 61), (36, 59), (50, 60), (60, 65), (65, 74, 1))
    b.form(body, SILK, 9, 0.05, INK)
    for p in ([(58, 66), (56, 73)], [(51, 64), (52, 69)]):
        b.line(p, PU[0], body)
    # 목둘레의 흰 털
    tufts(b, [(48, 56, 7, 5, 4), (18, 57, -5, 6, 3.6), (45, 57, 5, 7, 4.4), (22, 59, -3, 7, 4.2), (40, 58, 3, 8, 4.4), (28, 59, -1, 8, 4.4), (34, 59, 1, 8, 4.4)], PEARL, INK, 0.12)

    # 더듬이
    if askew:
        feelers = ([(22, 18), (16, 8), (9, 6), (5, 13), (8, 21)], [(36, 12), (39, 3.4), (47, 2.8), (54, 7)])
    else:
        feelers = ([(20, 18), (13, 11), (7, 12), (4, 20)], [(31, 11), (25, 3), (17, 2.6), (11, 7)])
    for p in feelers:
        b.form(b.strand(p, [1.5] * 4), [HA[1], HA[2], HA[3]], 2, 0.1, INK, soft=1)
        b.form(oval(*p[-1], 2.7, 2.7), BR, 3, 0.1, INK, soft=1)

    # 뒤로 늘어진 쪽
    bun = b.form(oval(*at(48, 42), 6.4, 11, turn), WIG, 7, 0.06, INK)
    b.line([at(50, 33), at(52, 41), at(50, 50)], HA[1], bun)
    # 얼굴
    head = area((11.4, 35), (15, 27), (28, 23), (41, 26), (48, 35), (47.8, 45), (42, 53), (32, 57), (22, 56), (14.6, 51), (11, 44))
    b.form(head, GOLD, 13, 0.18, INK)
    # 뺨의 솜털
    for x, y in ((44, 42), (40, 50), (45, 47), (36, 53)):
        b.line([(x, y), (x + 1, y + 2)], GOLD[0], head)

    near, far = EYES[mood]
    b.grid(26, 34, near, EYE_C)
    b.grid(12, 35, far, EYE_C)
    b.fill(oval(22, 31, 1.5, 1.5), RED[2], head)
    b.px(RED[3], (21, 30))
    b.fill(oval(40, 46.6, *((4, 2.4) if askew else (3, 1.8))), RED[3], head)
    b.fill(oval(13, 46, 1.4, 1.6), RED[3], head)
    if askew:
        b.line([(27, 32), (31, 30.6), (38, 33)], FOX[0], head)
        b.line([(28, 31), (31, 30), (37, 32)], FOX[0], head)
        b.line([(13, 34), (16, 32), (19, 31)], FOX[0], head)
        b.grid(16, 46, ["...........KK", ".........KKK.", "KK...KKKKKwK.", ".KKKKKwwwwwK.", "..KwwwwmmmK..", "..KKmmtttKK..", "....KKKKKK..."], {"K": INK, "w": WHITE, "m": RED[0], "t": ROSE[1]})
    else:
        b.grid(16, 47, ["K........K", ".KrrKrrKK.", "..RRRRR...", "...RRR....", "....o....."], {"K": RED[0], "r": RED[2], "R": RED[3], "o": FOX[1]})

    # 놋쇠 비녀와 붉은 술
    q, r = at(47, 43), at(57, 41)
    b.form(b.strand([q, r], [1.5, 1.5]), BR, 2, 0.1, INK, soft=1)
    b.form(b.strand([(r[0], r[1] + 3), (r[0] + (0 if not askew else -1), r[1] + 10)], [1.2, 1.8]), RED[1:], 2, 0.1, INK, soft=1)
    b.form(oval(*r, 3, 3), PEARL, 3, 0.1, INK, soft=1)

    # 가체
    lumps = ((49, 28, 7, 7, 30), (15, 26, 6.6, 5.6, -40), (50, 20, 7.6, 7, 30), (16, 19, 7, 6, -30), (43, 13, 8, 6.4, 15), (24, 13, 8, 6, -15), (33, 11, 8.4, 6, 0),
             (42, 24, 7.4, 5.2, 15), (22, 23.6, 7, 5, -15), (32, 22, 7.6, 5.2, 0))
    if askew:
        # 삐져나온 머리카락
        for p in ([at(16, 24), (10, 29), (5, 27)], [at(28, 10), (27, 5), (21, 2)], [at(50, 14), (61, 14), (66, 10)], [at(52, 24), (62, 27), (67, 24)], [at(50, 30), (59, 34), (63, 32)]):
            b.form(b.strand(p, [2.6, 1.8, 0.4]), WIG[1:], 2, 0.2, INK, soft=1)
    for x, y, rx, ry, rot in lumps:
        cx, cy = at(x, y)
        m = b.form(oval(cx, cy, rx, ry, rot + turn), WIG, 6, 0.04, INK)
        b.line([(cx - rx * 0.55, cy - ry * 0.1), (cx - rx * 0.1, cy - ry * 0.55), (cx + rx * 0.4, cy - ry * 0.5)], HA[3], m)
    if askew:
        # 이마로 흘러내린 가닥
        for p in ([at(24, 26), (27, 29), (26, 33)], [at(17, 26), (13, 31), (10, 38)]):
            b.fill(b.strand(p, [1.3, 0.9, 0.4]), HA[0])
        tremble_pin(b, at, 29, 17, 6, ((40, 5), (80, 7), (150, 6)))
        tremble_pin(b, at, 48, 26, 5, ((-20, 5), (-55, 6), (30, 5)))
    else:
        tremble_pin(b, at, 28, 17, 6, ((55, 4), (92, 5), (130, 4)))
        tremble_pin(b, at, 46, 20, 5, ((30, 4), (65, 5), (100, 4)))

    # 고름
    for p in ([(37, 67), (35, 71), (34, 75)], [(39, 67), (42, 71), (43, 75)]):
        b.form(b.strand(p, [1.6, 2.2, 2.2]), RED[1:], 3, 0.05, INK, soft=1)
    b.form(oval(38, 67, 2.8, 2.2), RED[1:], 3, 0.1, INK, soft=1)
    # 부채
    if askew:
        feather_fan(b, (18, 72), ((48, 15), (168, 14), (72, 13), (146, 17), (98, 16), (122, 13)))
        b.grid(40, 34, ["..K..", ".KtK.", ".KtK.", "KtTtK", "KtttK", ".KKK."], {"K": INK, "t": FF[2], "T": FF[3]})
    else:
        feather_fan(b, (18, 72), ((62, 15), (172, 15), (84, 16), (150, 16), (106, 16.4), (128, 16.4)))
    return b


if __name__ == "__main__":
    put("beequeen", [(m, lambda m=m: queen(m)) for m in ("normal", "askew")], book="faces_beehill")
