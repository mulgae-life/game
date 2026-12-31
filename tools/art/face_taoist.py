"""도사(흰 토끼)의 대화창 얼굴. 그리는 법은 faces_kit.py, 파일로 저장하는 일은 faces_heroes.py가 맡는다"""
from __future__ import annotations

import math
from typing import Sequence

from faces_kit import (INK, HAIR, STEEL, BRASS, RED, BLUE, TEAL, IVORY, ROSE, WHITE, along, Lay, Pts, Rows, NOD,
                       brows, saekdong, scatter, shade)
from pix import PAL

LEAF = PAL["leaf"]
FUR = [IVORY[1], IVORY[2], IVORY[3], WHITE]
# 눈은 흰자 없이 검고 둥글다. 아래쪽에 청록빛이 돈다
TAO_LG = {"k": INK, "h": HAIR[1], "j": TEAL[1], "J": TEAL[2], "w": WHITE, "v": IVORY[3], "V": IVORY[2], "g": IVORY[1], "L": BLUE[4],
"p": ROSE[2], "P": ROSE[1], "Q": ROSE[0], "m": RED[0], "M": RED[1], "t": ROSE[2]}
TAO_EYES: dict[str, tuple[Rows, Rows]] = {
    "normal": ([
        "....gggg....",
        "...kkkkkk...",
        "..kkkkkkkkk.",
        ".kkwwwkkkkk.",
        "...wwwkkkhk.",
        "...kwkkkhhk.",
        "...khkkhwhk.",
        "...khjJJhk..",
        "....kkkkk...",
    ], [
        "...ggg....",
        "..kkkkk...",
        ".kkkkkkkk.",
        ".kwwkkkkkk",
        ".kwwkkhk..",
        ".kkkkhhk..",
        ".khkhwhk..",
        "..hjJhk...",
        "..kkkk....",
    ]),
    "smile": ([
        "............",
        "............",
        "....kkkkk...",
        "..kkkkkkkk..",
        ".kkkg..gkkk.",
        "kkk......kkk",
        ".k........k.",
        "............",
        "............",
    ], [
        "..........",
        "..........",
        "...kkkk...",
        ".kkkkkkk..",
        ".kkg.gkkk.",
        "kk.....kkk",
        ".k......k.",
        "..........",
        "..........",
    ]),
    "surprise": ([
        "....kkkkk...",
        "..kkkkkkkk..",
        "..kwwwkkkkk.",
        ".kkwwwkkkhk.",
        ".kkwwwkkkhk.",
        ".kkkkkkkhhk.",
        ".kkhkkkhwhk.",
        "..khjJJjhk..",
        "..kkjJJjkk..",
        "....kkkkk...",
    ], [
        "...kkkk...",
        ".kkkkkkk..",
        ".kwwkkkkk.",
        "kkwwkkkhk.",
        "kkwwkkkhk.",
        "kkkkkkhhk.",
        "kkhkkhwhk.",
        ".khjJJhk..",
        ".kkjJjkk..",
        "...kkkk...",
    ]),
    "sad": ([
        "............",
        ".......kkk..",
        "....kkkkkkk.",
        "..kkkkkkkkkk",
        "kkkkwwkkkkk.",
        "kk.kwwkkkhk.",
        "...kkkkwhhk.",
        "...LhjJJhL..",
        "....LLLLL...",
    ], [
        "..........",
        "..kkk.....",
        ".kkkkkk...",
        "kkkkkkkkk.",
        ".kwwkkkkkk",
        ".kwwkkhkkk",
        ".kkkkwhk..",
        ".LhjJhL...",
        "..LLLL....",
    ]),
    "angry": ([
        "............",
        "kkk.........",
        ".kkkkkk.....",
        "..kkkkkkkk..",
        "...kwkkkkkkk",
        "...kkkkkkkk.",
        "...khjJJhk..",
        "....kkkkk...",
        "............",
    ], [
        "..........",
        "........kk",
        "....kkkkk.",
        "..kkkkkkk.",
        "kkkwkkkk..",
        ".kkkkkkk..",
        "..hjJJhk..",
        "...kkkk...",
        "..........",
    ]),
}
TAO_EYES["laugh"] = TAO_EYES["smile"]
# 콧등 아래의 입. 앞니 둘은 웃을 때와 놀랄 때 드러난다
TAO_MOUTH: dict[str, tuple[int, int, Rows]] = {
    "normal": (35, 46, [
        "......k......",
        "......k......",
        "kk..kk.kk..kk",
        ".kkkk...kkkk.",
        "....ggggg....",
    ]),
    "smile": (34, 46, [
        ".......k.......",
        "k.....kkk.....k",
        "kkkkkkkkkkkkkkk",
        "..kk.wwkww.kk..",
        "....kwwkwwk....",
        ".....kkkkk.....",
    ]),
    "laugh": (34, 45, [
        "k......k......k",
        "kkk...kkk...kkk",
        ".kkkkkkkkkkkkk.",
        ".kmmmwwkwwmmmk.",
        ".kmmmwwkwwmmmk.",
        "..kmmwwkwwmmk..",
        "..kmMtttttMmk..",
        "...kkttttMkk...",
        ".....kkkkk.....",
    ]),
    "surprise": (37, 46, [
        "....k....",
        "..kkkkk..",
        ".kwwkwwk.",
        ".kwwkwwk.",
        ".kmmmmmk.",
        ".kmtttmk.",
        "..kkkkk..",
    ]),
    "sad": (36, 46, [
        ".....k.....",
        ".....k.....",
        "...kkkkk...",
        ".kkk...kkk.",
        "kk.......kk",
        "....ggg....",
    ]),
    "angry": (35, 46, [
        "......k......",
        "....kkkkk....",
        "..kkwwkwwkk..",
        ".kkkkkkkkkkk.",
        "kk.........kk",
        "....ggggg....",
    ]),
}
NOSE: Rows = [".ppppp.", "pwpppPP", ".pPPPQ.", "..QQQ.."]
# 끝이 길게 처진 잿빛 눈썹. 나이가 보인다
TAO_BROWS = {
    "normal": ([(22, 36), (24, 32.4), (29, 30.4), (34.4, 31)], [(44, 31), (48, 30.4), (52, 32), (54.4, 35.6)]),
    "smile": ([(22, 36), (24, 32), (29, 30), (34.4, 31)], [(44, 31), (48, 30), (52, 31.6), (54.6, 35.6)]),
    "laugh": ([(22, 35), (24, 31), (29, 29.4), (34.4, 30.6)], [(44, 30.6), (48, 29.4), (52, 30.8), (54.6, 34.6)]),
    "surprise": ([(22, 33.6), (24.4, 30.4), (29, 29), (33.6, 29.4)], [(45, 29.4), (48.5, 29), (52, 30.4), (54.6, 33.4)]),
    "sad": ([(22, 37), (24.4, 34), (30, 32), (35.6, 28.6)], [(43.4, 28.6), (48, 32), (52, 34), (54.6, 37)]),
    "angry": ([(22.4, 29.8), (26, 30.4), (31, 32.6), (36.6, 36)], [(42.6, 36), (47, 32.6), (51, 30.4), (54, 29.8)]),
}

# 표정마다 가까운 귀와 먼 귀의 (길, 굵기, 꺾이는 자리). 꺾인 뒤로는 귀의 등이 보인다. 1이면 꺾이지 않는다
Ear = tuple[Pts, Sequence[float], float]
TAO_EARS: dict[str, tuple[Ear, Ear]] = {
    "normal": (([(29, 28), (25, 15), (20, 3.4)], [3, 5, 4.6, 1], 1), ([(47, 27), (51, 15), (56, 7.4), (62.5, 10), (64, 20)], [3, 4.6, 4.4, 3.6, 0.8], 0.56)),
    "smile": (([(29, 28), (22, 16), (13, 5)], [3, 5, 4.6, 1], 1), ([(47, 27), (54, 15), (62, 4.6)], [3, 5, 4.4, 1], 1)),
    "laugh": (([(29, 28), (23, 13), (9, 6)], [3, 5, 4.6, 1], 1), ([(47, 27), (53, 12), (66, 6)], [3, 5, 4.4, 1], 1)),
    "surprise": (([(29, 28), (27, 14), (26, 2.6)], [3, 4.6, 4.4, 1], 1), ([(47, 27), (49, 14), (50.5, 2.6)], [3, 4.4, 4.2, 1], 1)),
    "sad": (([(29, 25.6), (18.6, 24), (13, 36), (11.6, 52)], [2.6, 4.2, 5, 4.6, 1.2], 1), ([(47, 25), (57, 24), (62, 35), (63, 49)], [2.6, 4, 4.8, 4.4, 1.2], 1)),
    "angry": (([(29, 28), (20, 18), (5, 13)], [3, 4.8, 4.2, 1], 1), ([(48, 27), (46, 13), (31, 4)], [3, 4.8, 4.2, 1], 1)),
}


def tao_ear(e: Ear) -> Lay:
    pts, w, bend = e
    r = Lay()
    m, t, s = along(pts, w)
    for lim, c in ((9, FUR[2]), (-0.3, FUR[1]), (-0.72, FUR[0])):
        r.fill(m & (s < lim), c)
    r.fill(m & (s > 0.72) & (t > 0.2), WHITE)
    pink, _, q = along(pts, [v * 0.56 for v in w])
    pink &= (t > 0.12) & (t < min(bend, 0.86))
    r.fill(pink, ROSE[2]).fill(pink & (q > 0.35), ROSE[1]).fill(pink & (t < 0.36), ROSE[1])
    # 뿌리에서 귓속으로 삐친 털
    r.fill(pink & (t < 0.16 + 0.2 * abs(q)), FUR[2])
    if bend < 1:
        r.fill(m & (abs(t - bend) < 0.011), INK).fill(m & (t > bend + 0.011) & (t < bend + 0.08), FUR[1])
    return r.rim()


# robe는 깊은 그늘·그늘·바탕·밝음, collar는 깃 바탕과 테두리, inner는 속깃 먼 쪽과 가까운 쪽
TAO_WEAR = {
    1: dict(robe=[IVORY[0], IVORY[1], IVORY[2], IVORY[3]], collar=[HAIR[0], HAIR[2]], inner=[TEAL[1], TEAL[2]]),
    2: dict(robe=[TEAL[0], TEAL[1], TEAL[2], TEAL[3]], collar=[IVORY[3], IVORY[1]], inner=[TEAL[0], TEAL[1]]),
    3: dict(robe=[STEEL[3], STEEL[4], WHITE, WHITE], collar=[BRASS[2], BRASS[3]], inner=[BLUE[2], BLUE[3]]),
    4: dict(robe=[STEEL[3], STEEL[4], WHITE, WHITE], collar=[LEAF[1], BRASS[2]], inner=[RED[1], RED[2]]),
}
# 솔잎 다발
NEEDLE = (["l.l.l", ".lml.", "..m.."], {"l": LEAF[3], "m": LEAF[2]})
CLOUD = ([".bbb..", "bccbb.", "bcbccb", ".bbbbb"], {"b": BLUE[4], "c": STEEL[4]})


def tao_body(tier: int) -> Lay:
    st = TAO_WEAR[tier]
    deep, dark, base, lit = st["robe"]
    b = Lay()
    b.blob([(4, 78), (6, 68), (14, 62), (26, 58), (38, 56), (48, 58), (58, 61), (65, 66), (68, 78)], base)
    b.inn([(4, 78), (6, 68), (14, 62), (28, 58), (26, 64), (17, 69), (15, 78)], lit)
    b.inn([(54, 59), (66, 65), (70, 78), (56, 78), (59, 69)], dark)
    b.band([(12, 75), (14, 70), (19, 66)], [1, 0.8, 0.4], dark)
    b.band([(23, 75), (25, 69), (28, 65)], [1, 0.8, 0.4], dark)
    b.band([(61, 74), (59, 69), (55, 65)], [1, 0.8, 0.4], deep)
    if tier == 3:
        scatter(b, b.on, *CLOUD, (3, 1), (13, 6))
    elif tier == 4:
        scatter(b, b.on, *NEEDLE, (4, 1), (12, 7))
    if tier > 1:
        b.rim().put(tao_cape(tier))
    nk = Lay()
    nk.blob([(29, 46), (50, 46), (49, 57), (50, 60), (42, 69), (35, 66), (28, 60), (30, 56)], FUR[1])
    nk.inn([(29, 46), (51, 46), (49, 58), (41, 60.5), (31, 57)], FUR[0])
    for x, y in ((34, 60), (39, 62), (44, 60)):  # 가슴 털
        nk.map(x, y, ["v.v", "vv.", ".v."], TAO_LG, nk.on)
    b.put(nk)
    b.band([(47.5, 58), (43.5, 65), (32, 78)], [1.6, 1.6, 1.6], st["inner"][1])
    b.band([(30, 58), (34, 64), (39, 69)], [1.4, 1.4, 1.4], st["inner"][0])
    if tier > 1:  # 밝은 깃은 옷과 목 사이에 선을 둔다
        b.band([(27.5, 58), (32.5, 66), (42, 76)], [3.4, 3.8, 3.8], INK)
        b.band([(51, 58), (46.5, 66), (36, 79)], [3.4, 4, 4.4], INK)
    b.band([(27.5, 58), (32.5, 66), (42, 76)], [2.6, 3, 3], st["collar"][0])
    b.band([(51, 58), (46.5, 66), (36, 79)], [2.6, 3.2, 3.6], st["collar"][0])
    b.band([(50.5, 58), (46, 66), (35, 79)], [0.5, 0.6, 0.6], st["collar"][1])
    b.band([(26, 59), (31, 67), (40, 77)], [0.5, 0.6, 0.6], st["collar"][1])
    return b.rim()


def tao_cape(tier: int) -> Lay:
    """어깨 덧옷. 2벌은 짙은 청록에 흰 단, 3벌은 흰 바탕에 금단"""
    c = Lay()
    dark, base, lit = (TEAL[0], TEAL[0], TEAL[1]) if tier == 2 else (STEEL[4], WHITE, WHITE)
    trim = {2: IVORY[1:], 3: BRASS[1:], 4: LEAF[1:4]}[tier]
    c.blob([(2, 70, 1), (6, 65), (14, 61), (28, 57), (31, 64), (24, 67), (12, 69)], base)
    c.blob([(48, 57), (58, 60), (66, 65), (70, 71, 1), (60, 68), (48, 66)], base)
    c.inn([(4, 68), (14, 61), (28, 57), (22, 62), (10, 67)], lit)
    c.inn([(60, 58), (72, 66), (72, 74), (60, 70), (62, 66)], dark)
    hems = ([(1, 70), (12, 68.4), (24, 66.4), (32, 62.5)], [(46, 65.4), (60, 67.4), (71, 71)])
    for pts in hems:
        c.band(pts, [1.3, 1.3, 1.3], trim[1], c.on)
        c.band([(x, y - 0.8) for x, y in pts], [0.5, 0.5, 0.5], trim[2], c.on)
    if tier == 3:
        for x, y in ((15, 62), (55, 62)):
            c.map(x, y, *CLOUD, c.on)
        c.rim()
        for pts in ([(24, 57), (15, 64), (9, 76)], [(52, 57), (60, 64), (65, 76)]):  # 어깨에 걸친 비단 띠
            c.put(Lay().lock(pts, [1.6, 2, 2.2], [BLUE[2], BLUE[3], BLUE[4], STEEL[4]]).rim())
        return c
    if tier == 4:  # 어깨에서 소매로 이어지는 색동
        c.rim()
        for pts, w in (([(26, 57.6), (14, 64.6), (7, 80)], [2, 5, 7]), ([(50.6, 57.6), (61, 65), (65, 80)], [2, 4.4, 5.6])):
            c.put(saekdong(Lay(), pts, w, 7).rim())
        return c
    return c.rim()


def tao_ribbons() -> Lay:
    """2벌: 머리띠 뒤에서 흘러내리는 두 가닥 끈. 끝은 청록"""
    r = Lay()
    for pts in ([(23, 29), (14, 27), (6.5, 32), (3.5, 43)], [(23, 31), (15, 31), (10.5, 40), (9, 53)]):
        part = Lay().lock(pts, [1.6, 2, 2.2, 2.4], [IVORY[1], IVORY[2], IVORY[3], IVORY[3]])
        m, t, s = along(pts, [1.6, 2, 2.2, 2.4])
        part.fill(m & (t > 0.62), TEAL[2])
        part.fill(m & (t > 0.62) & (s < -0.3), TEAL[1])
        part.fill(m & (t > 0.62) & (s > 0.5), TEAL[3])
        r.put(part.rim())
    return r


def tao_feathers() -> Lay:
    """3벌: 금띠 옆에 꽂은 끝이 검은 학 깃 둘"""
    r = Lay()
    for pts in ([(24, 29), (16, 26), (9.5, 26.5), (2.5, 31)], [(25, 26), (17, 19), (10.5, 14.6), (3, 13)]):
        w = [1.4, 2.8, 3.2, 0.8]
        m, t, s = along(pts, w)
        part = Lay().fill(m, WHITE)
        part.fill(m & (s < -0.4), STEEL[3])
        part.fill(m & (abs(s) < 0.16) & (t < 0.7), STEEL[4])
        part.fill(m & (t > 0.7), HAIR[0])
        part.fill(m & (t > 0.7) & (s > 0.2), HAIR[2])
        r.put(part.rim())
    return r


def pine(root: tuple[float, float], turn: float, ln: float, dim: bool) -> Lay:
    """4벌: 금관에 꽂은 솔가지. 가지에 바늘잎이 부채처럼 퍼진 다발이 셋 달린다"""
    r = Lay()
    deep, base, lit = LEAF[0:3] if dim else LEAF[1:4]
    r.band([root, (root[0] + math.cos(turn) * ln, root[1] + math.sin(turn) * ln)], [1, 0.8], PAL["dirt"][2])
    r.rim()
    for k, off, size in ((0.5, 1.0, 0.8), (0.6, -1.0, 0.9), (0.9, 0, 1)):
        cx, cy = root[0] + math.cos(turn) * ln * k, root[1] + math.sin(turn) * ln * k
        a0, size = turn + off, size * ln * 0.52
        fan = [a0 + i * 0.4 for i in range(-3, 4)]
        tips: list[tuple[float, float, int]] = [(cx, cy, 1)]
        for a in fan:
            tips += [(cx + math.cos(a - 0.2) * size * 0.62, cy + math.sin(a - 0.2) * size * 0.62, 1), (cx + math.cos(a) * size, cy + math.sin(a) * size, 1)]
        one = Lay().blob(tips, deep)
        for i, a in enumerate(fan):
            one.line([(cx, cy), (cx + math.cos(a) * size * 0.95, cy + math.sin(a) * size * 0.95)], lit if i % 2 else base, one.on)
        r.put(one.rim())
    return r


def tao_streamer() -> Lay:
    """3벌: 어깨 뒤로 부푼 푸른 비단 띠. 끝이 제비꼬리로 갈라진다"""
    r = Lay()
    # 비틀려 뒷면이 보이는 위쪽
    r.band([(9.5, 41), (10, 34)], [2.4, 0.5], BLUE[2])
    r.band([(8.5, 41), (3, 36)], [2.4, 0.5], BLUE[2])
    r.lock([(4, 53), (9.5, 47.5), (9, 40)], [1, 3, 3], BLUE[1:5])
    r.rim()
    r.lock([(18, 67), (9, 63.5), (4.5, 57), (5, 50.5)], [3, 3.6, 2.8, 0.6], [BLUE[2], BLUE[3], BLUE[4], STEEL[4]], [0.42, 0.08])
    return r.rim()


# 관의 구슬. 2벌은 청록 구슬, 3벌은 붉은 구슬을 문 금불꽃
TAO_GEM: dict[int, tuple[tuple[int, int], Rows]] = {
    1: ((36, 21), [".zzy.", "zeJjy", "zJjjy", "yjiix", ".yyx."]),
    2: ((34, 18), ["....e....", "...eJe...", "..eJJJj..", ".ewwJJjj.", "eJwJJJjji", ".jJJJjji.", "..jJjji..", "...jji...", "....i...."]),
    3: ((33, 15), [
        ".....Z.....",
        ".....Z.....",
        "....ZZY....",
        "Z...ZrY...Y",
        "ZY.ZZrqY.Yy",
        "ZYZZorRqYYy",
        ".ZYZrrRqYy.",
        ".ZYYZRqyYy.",
        "..ZYYYYyy..",
        "...yyyyx...",
    ]),
    4: ((31, 9), [
        ".......e.......",
        "......eJj......",
        ".....Z.Y.y.....",
        ".....Z.Y.y.....",
        "e....ZZYyy....J",
        "Z..Z...Y...y..Y",
        "Z..Z...Y...y..Y",
        "Z..Z.ooYr..y..y",
        "ZYYY.ooYr..yyyy",
        "Z..ZZZYYYYyy..y",
        "Z......Y......y",
        "ZZZZZZYYYYYYyyy",
        "ZYYrYYeJjYYrYyx",
        ".YYYYYYYyyyyyx.",
    ]),
}


def tao_cap(tier: int) -> Lay:
    """두 귀 사이의 검은 상투관. 세로 골이 정수리로 모인다"""
    dark = [INK, HAIR[0], HAIR[1], HAIR[2]]
    hat = Lay()
    hat.blob([(32.4, 25, 1), (31, 17.4), (33.6, 13), (38, 11.4), (42.6, 13), (45, 17.4), (44, 25, 1)], dark[2])
    hat.inn([(31, 26), (30, 17), (33, 12), (38, 11), (35.6, 16), (35, 26)], dark[3])
    hat.inn([(41, 11), (47, 17), (47, 26), (42, 26), (42.4, 17)], dark[1])
    for x, top in ((34.6, 36), (38.2, 38), (41.8, 40)):
        hat.band([(x, 24), (x, 17), (top, 12)], [0.5, 0.5, 0.4], INK, hat.on)
    hat.band([(33.4, 20), (33.4, 16), (35, 13.4)], [0.4, 0.6, 0.4], HAIR[3], hat.on)
    hat.band([(37, 19), (37, 16), (37.6, 13.6)], [0.3, 0.6, 0.3], HAIR[3], hat.on)
    hat.rim()
    if tier == 1:
        belt = Lay().band([(31.6, 23.6), (38, 24.6), (45, 23.4)], [1.2, 1.2, 1.2], dark[1])
        belt.band([(32, 23), (38, 24), (43, 23.6)], [0.4, 0.5, 0.4], HAIR[3], belt.on)
        hat.put(belt.rim())
    return hat


def tao_band(tier: int, head: Lay) -> Lay:
    """이마를 두른 띠. 2벌은 청록, 3벌과 4벌은 금"""
    deep, base, lit = TEAL[:3] if tier == 2 else BRASS[1:]
    r = Lay().band([(19, 29), (28, 25), (38, 24), (48, 25), (58, 29)], [1.6] * 5, base, head.on)
    r.band([(43, 25.2), (50, 26.6), (58, 30.4)], [0.6, 0.9, 1.2], deep, r.on)
    r.band([(19, 28), (28, 24.2), (37, 23.2)], [0.5, 0.6, 0.4], lit, r.on)
    return r.rim()


def tao_head() -> Lay:
    h = Lay()
    # 볼 아래 털끝이 뾰족하게 삐친다
    h.blob([(20.6, 35), (24, 28), (30, 23.6), (38.5, 22), (47, 23.6), (53, 28), (56.6, 35), (58.6, 41), (58.8, 45), (60, 49.4, 1), (56.4, 49.6, 1),
            (55.6, 53.6, 1), (51.6, 53), (46, 56), (39.6, 57.2), (33, 56.4), (27.6, 54), (24.6, 52.6), (20, 53.8, 1), (20.4, 50, 1), (15.8, 50, 1),
            (17.4, 45), (17.6, 41)], FUR[2])
    shade(h, h.on, (37.5, 39), (22.5, 20), FUR, (-0.45, -0.1, 0.95))
    # 볼록한 주둥이 아래와 관 밑의 그늘
    for pts, w in (([(31, 49), (32.4, 53), (37, 55)], [0.4, 0.9, 0.7]), ([(45, 55), (50, 53), (51, 49)], [0.6, 0.9, 0.4]),
                   ([(27, 27.8), (38, 27.8), (50, 28)], [0.4, 0.8, 0.5])):
        h.band(pts, w, FUR[1], h.on)
    # 볼의 털결과 짧은 콧수염
    for x, y, rows in ((20, 47, ["V..V", ".VV."]), (24, 51, ["V..V.", ".VV.."]), (54, 48, ["g.g", ".g."]), (26, 36, ["V", "V"]),
                       (28, 47, ["ggg....", "...ggg.", "ggggg..", ])):
        h.map(x, y, rows, TAO_LG)
    h.map(48, 47, ["...ggg", "ggg...", "..gggg"], TAO_LG)
    # 턱 끝에 모인 짧은 수염
    beard = Lay().blob([(37.4, 54.6), (41, 55), (44.6, 54.6), (44.2, 58.4), (41.6, 63, 1), (38.4, 58.8)], WHITE)
    beard.band([(44.4, 54), (43.6, 58.6), (41.6, 63)], [0.9, 0.9, 0.7], FUR[1], beard.on)
    beard.line([(40, 55), (41, 59)], FUR[1])
    h.put(beard)
    h.map(38, 42, NOSE, TAO_LG)
    return h


def taoist(mood: str, tier: int = 1) -> Lay:
    near_ear, far_ear = (tao_ear(e) for e in TAO_EARS[mood])
    head = tao_head()
    near, far = TAO_EYES[mood]
    face = Lay().put(head)
    face.map(24, 33, near, TAO_LG)
    face.map(43, 33, far, TAO_LG)
    face.map(*TAO_MOUTH[mood], TAO_LG)
    blush = ["..ppp.", ".ppppp", "ppppp.", ".ppp.."]
    face.map(21, 44, blush, TAO_LG, head.on)
    face.map(51, 44, blush, TAO_LG, head.on)
    # 나이를 보이는 잔주름. 웃을 때는 눈꼬리에, 나머지는 눈 밑에 진다
    if mood in ("smile", "laugh"):
        face.map(21, 38, ["gg", ".."], TAO_LG)
        face.map(20, 40, ["ggg", "..."], TAO_LG)
        face.map(54, 38, ["gg", "..", "gg"], TAO_LG)
    else:
        face.map(26, 43, ["g.....g", ".ggggg."], TAO_LG)
        face.map(45, 43, ["g....g", ".gggg."], TAO_LG)
    a, b = TAO_BROWS[mood]
    brows(face, [(a, [0.5, 1.1, 1.3, 0.8]), (b, [0.8, 1.2, 1, 0.5])], IVORY[0])
    face.rim()
    f = Lay()
    if mood != "sad":
        f.put(far_ear).put(near_ear)
    f.put(face)
    if tier > 1:
        f.put(tao_band(tier, head))
    if tier == 4:
        f.put(pine((48, 25), math.radians(-24), 11, True)).put(pine((30, 26), math.radians(202), 17, False))
    if mood == "sad":
        f.put(far_ear).put(near_ear)
    cap = tao_cap(tier) if tier < 3 else Lay()
    lg = {"Z": BRASS[3], "z": BRASS[3], "Y": BRASS[2], "y": BRASS[1], "x": BRASS[0], "w": WHITE, "e": TEAL[3], "J": TEAL[2], "j": TEAL[1],
          "i": TEAL[0], "k": BRASS[0], "R": RED[1], "r": RED[2], "o": RED[3], "q": RED[0]}
    at, rows = TAO_GEM[tier]
    f.put(cap.put(Lay().map(*at, rows, lg).rim()))
    dy = NOD[mood]
    art = Lay()
    if tier == 2:
        art.put(tao_ribbons(), 0, dy)
    elif tier == 3:
        art.put(tao_streamer()).put(tao_feathers(), 0, dy)
    return art.put(tao_body(tier)).put(f, 0, dy)
