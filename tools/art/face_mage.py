"""주술사 너구리의 대화창 얼굴. 그리는 법은 faces_kit.py, 파일로 저장하는 일은 faces_heroes.py가 맡는다"""
from __future__ import annotations

import math
from typing import Sequence

import numpy as np

from faces_kit import (INK, HAIR, BRASS, RED, BLUE, TEAL, IVORY, PURPLE, FOX, FIRE, ROSE, WHITE, YY, XX, area, along, grow, Lay,
                       FACE, Mask, Pts, Rows, NOD, dye, saekdong, scatter)
from pix import PAL

ROCK, LACQ, FOXFIRE = PAL["rock"], PAL["lacquer"], PAL["foxfire"]

# robe는 깊은 그늘·그늘·바탕·밝음, collar는 깃 바탕과 양쪽 테두리
MAGE_WEAR = {
    1: dict(robe=[PURPLE[0], PURPLE[1], PURPLE[2], PURPLE[2]], collar=[PURPLE[0], IVORY[2], IVORY[3]], ribbon=RED),
    2: dict(robe=[BLUE[0], BLUE[0], BLUE[1], BLUE[2]], collar=[BRASS[2], BRASS[1], BRASS[3]], ribbon=RED,
            cape=[BLUE[1], BLUE[2], BLUE[3], BLUE[4]]),
    3: dict(robe=[RED[0], RED[0], RED[1], RED[2]], collar=[BRASS[2], BRASS[1], BRASS[3]], ribbon=BRASS,
            cape=[RED[0], RED[1], RED[2], RED[3]]),
    4: dict(robe=[IVORY[1], IVORY[2], IVORY[3], WHITE], collar=[HAIR[0], BRASS[1], BRASS[2]], ribbon=BRASS),
}
STAR = ([".s.", "sWs", ".s."], {"s": BRASS[2], "W": BRASS[3]})
SPECK = (["s"], {"s": BLUE[4]})
# 도포에 튄 먹물. 크기와 색이 저마다 다르다
SPLASH = (((24, 59), [".rr.", "rrrr", ".rrr", "r..."]), ((26, 66), [".bb.", "bbbb", ".bbb", "b..."]), ((23, 65), ["g.", "gg"]),
          ((22, 70), [".yy", "yyy"]), ((52, 58), [".gg.", "gggg", "ggg.", "..g."]), ((50, 63), ["rr", "rr"]), ((57, 60), ["yy.", ".yy"]),
          ((47, 68), [".bb", "bbb"]), ((31, 71), ["k"]), ((49, 60), ["k"]))
SPLASH_LG = {"r": RED[2], "b": BLUE[2], "g": TEAL[1], "y": BRASS[2], "k": HAIR[0]}
THREAD = (["z.z", ".Z.", "z.z"], {"z": BRASS[2], "Z": BRASS[3]})
MAGE_LG = {**FACE, "i": FOX[0], "I": FOX[1], "j": FOX[2], "J": FOX[3], "L": BLUE[4], "l": BLUE[3], "f": HAIR[2], "F": HAIR[3],
           "P": ROCK[5], "t": RED[3]}
# 가까운 눈(14칸)과 먼 눈(12칸)
MAGE_EYES: dict[str, tuple[Rows, Rows]] = {
    "normal": ([
        "....kkkkkk....",
        "..kkVVVVVVkk..",
        ".kVwwhhhhhhVk.",
        "kVwwhiiiiiihVk",
        "kwwhwwwkkiIhVk",
        "kwwhwwwkkkIIhk",
        "kwwhwwkkkkIIhk",
        "kwwhIIkkkkjjhk",
        "kwwhIjkkkwjjhk",
        "kVwhjjJJwwjhvk",
        ".kwwhjJJJjhvk.",
        "..kkwhhhhvkk..",
        "....kkkkkk....",
    ], [
        "...kkkkkk...",
        ".kkVVVVVVkk.",
        ".kVwhhhhhVk.",
        "kVwhiiiiihVk",
        "kwhwwwkkiIhk",
        "kwhwwwkkkIhk",
        "kwhwwkkkkIhk",
        "kwhIIkkkkjhk",
        "kwhIjkkkwjhk",
        "kVwhjJJwwhvk",
        ".kwhjJJJhvk.",
        "..kkhhhhkk..",
        "...kkkkkk...",
    ]),
    "smile": ([
        "....kkkkkk....",
        "..kkVVVVVVkk..",
        ".kVwwhhhhhhVk.",
        "kVwwhiiiiiihVk",
        "kwwhwwwkkiIhVk",
        "kwwhwwwkkkIIhk",
        "kwwhwwkkkkIIhk",
        "kwwhIIkkkwjjhk",
        "kkwhjjJJwwjhkk",
        ".kkkhjJJJjkkk.",
        ".FFFkkkkkkFFF.",
        "...FFFFFFFF...",
    ], [
        "...kkkkkk...",
        ".kkVVVVVVkk.",
        ".kVwhhhhhVk.",
        "kVwhiiiiihVk",
        "kwhwwwkkiIhk",
        "kwhwwwkkkIhk",
        "kwhwwkkkkIhk",
        "kwhIIkkkwjhk",
        "kkwhjJJwwhkk",
        ".kkkhJJJkkk.",
        ".FFkkkkkkFF.",
        "...FFFFFF...",
    ]),
    "laugh": ([
        "..............",
        "..............",
        "....PPPPPP....",
        "...PkkkkkkP...",
        "..PkkkkkkkkP..",
        ".PkkkkffkkkkP.",
        "PkkkffffffkkkP",
        "kkkffffffffkkk",
        "kk..........kk",
    ], [
        "............",
        "............",
        "....PPPP....",
        "...PkkkkP...",
        "..PkkkkkkP..",
        ".PkkkffkkkP.",
        "PkkkffffkkkP",
        "kkkffffffkkk",
        "kk........kk",
    ]),
    "surprise": ([
        "....kkkkkk....",
        "..kkwwwwwwkk..",
        ".kwwwwwwwwwwk.",
        "kwwwwwwwwwwwvk",
        "kwwwwhhhhwwwvk",
        "kwwwhwwkIhwwvk",
        "kwwwhwkkIhwwvk",
        "kwwwhkkkIhwwvk",
        "kwwwhIjjjhwwvk",
        "kwwwwhhhhwwvvk",
        "kwwwwwwwwwwvvk",
        ".kwwwwwwwwvvk.",
        "..kkvvvvvvkk..",
        "....kkkkkk....",
    ], [
        "...kkkkkk...",
        ".kkwwwwwwkk.",
        ".kwwwwwwwwk.",
        "kwwwwwwwwwvk",
        "kwwwhhhhwwvk",
        "kwwhwwkIhwvk",
        "kwwhwkkIhwvk",
        "kwwhkkkIhwvk",
        "kwwhIjjjhwvk",
        "kwwwhhhhwwvk",
        "kwwwwwwwwvvk",
        ".kwwwwwwvvk.",
        ".kkvvvvvvkk.",
        "...kkkkkk...",
    ]),
    "sad": ([
        "........kkkk..",
        ".....kkkkVVkk.",
        "..kkkkkVwhhhVk",
        ".kkkkhhhiiihVk",
        "kkwhwwwkkkiIhk",
        "kwwhwwwkkkkIhk",
        "kwwhwwkkkkkIhk",
        "kwwhIkkkkwwjhk",
        "kwwhIjkkkwwjhk",
        "kLwhjjJJjjjhLk",
        ".kLLwwJJwwLLk.",
        "..kkLLLLLLkk..",
        "....kkkkkk....",
    ], [
        "..kkkk......",
        ".kkVVkkkk...",
        "kVhhhwVkkkk.",
        "kVhiiihhkkkk",
        "kwhwwwkkiIhk",
        "kwhwwwkkkIhk",
        "kwhwwkkkkIhk",
        "kwhIkkkwwjhk",
        "kwhIjkkwwjhk",
        "kLwhjJJjjhLk",
        ".kLLwJJwLLk.",
        "..kkLLLLkk..",
        "...kkkkkk...",
    ]),
    "angry": ([
        "..............",
        "kkk...........",
        "kkkkkk........",
        "kwkkkkkkk.....",
        "kwwhkkkkkkkk..",
        "kwwhwwkkkkkkkk",
        "kwwhwwkkkkIIhk",
        "kwwhIIkkkkjjhk",
        "kVwhIjkkkkjjhk",
        ".kVwhjjJJjjhk.",
        "..kkkkkkkkkk..",
    ], [
        "............",
        ".........kkk",
        "......kkkkkk",
        "....kkkkkkwk",
        "..kkkkkkhwwk",
        "kkkkkkkkhwwk",
        "khwwkkkIhwwk",
        "khIIkkkjhwwk",
        "khIjkkkjhwVk",
        ".khjjJJjhVk.",
        "..kkkkkkkk..",
    ]),
}
MAGE_MOUTH: dict[str, tuple[int, int, Rows]] = {
    "normal": (36, 45, [
        ".......k......",
        "k......k.....k",
        "kk....kkk...kk",
        ".kkkkkk.kkkkk.",
    ]),
    "smile": (35, 45, [
        "k.......k......k",
        "kk.....kkk....kk",
        "kkkkkkkkkkkkkkkk",
        ".kwwmmmmmmmmwwk.",
        ".kkwmmmTTTTmwk..",
        "..kkmTTTTTTTkk..",
        "....kkkkkkkk....",
    ]),
    "laugh": (34, 44, [
        "k........k.......k",
        "kk......kkk.....kk",
        "kkkkkkkkkkkkkkkkkk",
        ".kwwmmmmmmmmmmwwk.",
        ".kwwmmmmmmmmmmwwk.",
        ".kkwmmmTTTTTmmwkk.",
        "..kmmTTTTTTTTTmk..",
        "..kkmTTtttTTTmkk..",
        "....kkTTTTTkkk....",
        "......kkkkk.......",
    ]),
    "surprise": (39, 45, [
        "....k....",
        "..kkkkk..",
        ".kkmmmkk.",
        ".kmmmmmk.",
        ".kmmmmmk.",
        ".kmTTTmk.",
        ".kkTTTkk.",
        "..kkkkk..",
    ]),
    "sad": (37, 45, [
        "......k.....",
        "....kkkkk...",
        "..kkk...kkk.",
        ".kk.......kk",
    ]),
    "angry": (35, 45, [
        ".......k........",
        "...kkkkkkkkkk...",
        ".kkkwwmwwmwwkkk.",
        "kkwwmwwmwwmmwwkk",
        "kwwmmmmmmmmmmwwk",
        "kwmmmTTTTTTmmmwk",
        "kkkkkkkkkkkkkkkk",
    ]),
}
# 흰 눈썹 털. 가까운 쪽과 먼 쪽
MAGE_BROWS: dict[str, tuple[Pts, Pts]] = {
    "normal": ([(21, 28), (26, 24.4), (32, 23.4), (37.5, 25.4)], [(46, 25.4), (51, 23.4), (56, 24.4), (60, 28)]),
    "smile": ([(21, 27), (26, 23.4), (32, 22.6), (37.5, 25)], [(46, 23), (51, 19.6), (56, 20.4), (60, 24.6)]),
    "laugh": ([(21, 28.5), (26, 24.4), (32, 23.4), (37.5, 26.4)], [(46, 26.4), (51, 23.4), (56, 24.4), (60, 28.5)]),
    "surprise": ([(23, 22.6), (27.5, 18.8), (32, 18.6), (36.5, 21.4)], [(47, 21.4), (51, 18.6), (55, 18.8), (58.6, 22.6)]),
    "sad": ([(20.4, 31), (26, 27.4), (32, 23.4), (37, 19.6)], [(46.5, 19.6), (51, 23.4), (56, 27.4), (60.6, 31)]),
    "angry": ([(20, 22), (26, 23.6), (33, 27), (39.6, 32)], [(44.8, 32), (50, 27), (56, 23.6), (61, 22)]),
}
# 귀의 가운데와 기울기(도), 세로 비율. 가까운 귀, 먼 귀
MAGE_EARS: dict[str, tuple[tuple[float, ...], tuple[float, ...]]] = {
    "normal": ((24, 13, -24, 1), (56, 13, 24, 1)),
    "smile": ((24, 12.5, -20, 1.05), (56, 12.5, 20, 1.05)),
    "laugh": ((22.5, 14, -36, 1), (57.5, 14, 36, 1)),
    "surprise": ((25.5, 11.5, -10, 1.15), (54.5, 11.5, 10, 1.15)),
    "sad": ((18.6, 22, -98, 1), (61.4, 22, 98, 1)),
    "angry": ((19.6, 17.4, -72, 0.8), (60.4, 17.4, 72, 0.8)),
}
# 정수리에 삐친 털 세 가닥. 뿌리에서 끝까지
MAGE_TUFT: dict[str, tuple[Pts, Pts, Pts]] = {
    "normal": ([(36, 15), (33.5, 10), (34.5, 6)], [(44, 15), (46, 10), (50, 8)], [(39, 16), (38.5, 8), (42, 3.5), (47, 3.6)]),
    "smile": ([(36, 15), (33, 9.5), (33.5, 5.5)], [(44, 15), (46.5, 9.5), (50.5, 7)], [(39, 16), (38, 7.5), (42, 3), (47.5, 4)]),
    "laugh": ([(36, 15), (32.5, 10), (31.5, 6.5)], [(44, 15), (47.5, 10), (52, 9)], [(39, 16), (37.5, 8), (41, 3.6), (47, 5)]),
    "surprise": ([(36, 15), (34.5, 8), (34, 3)], [(44, 15), (45.5, 8), (47, 3.5)], [(40, 16), (39.6, 8), (40, 3), (41, 2)]),
    "sad": ([(36, 15), (32.5, 11), (28, 11.5)], [(44, 15), (48, 11), (53, 13.5)], [(39, 15), (41, 8), (46, 6.5), (50, 10)]),
    "angry": ([(36, 15), (33, 9), (30, 5.5)], [(44, 15), (44.5, 8), (43, 4)], [(40, 16), (39.5, 8), (37.5, 4), (35, 2)]),
}


def mage_tail(ribbon: Sequence[str]) -> Lay:
    """어깨 뒤로 솟은 줄무늬 꼬리. 밑동에 댕기를 맸다"""
    t = Lay()
    m, pos, lit = along([(18, 74), (13, 62), (9, 50), (7.8, 38), (10.5, 26)], [3.5, 4, 6.4, 7, 4.2])
    for x, y, dx in ((1, 45, -1), (1, 36, -1), (3, 28, -1), (15, 27, 1), (16, 35, 1)):  # 가장자리에 삐친 털
        m |= area([(x - dx * 4, y - 2, 1), (x + dx * 0.4, y - 3.6, 1), (x - dx * 3, y + 3, 1)])
    # 줄의 경계를 털처럼 들쭉날쭉하게 한다
    k = pos + np.abs(lit) * 0.035 + (XX % 3 == 0) * 0.012
    dark = ((k > 0.46) & (k < 0.56)) | ((k > 0.67) & (k < 0.77)) | (k > 0.88)
    for on, ramp in ((~dark, ROCK[2:6]), (dark, [HAIR[0], HAIR[0], HAIR[1], HAIR[2]])):
        t.fill(m & on, ramp[1])
        t.fill(m & on & (lit < -0.35), ramp[0])
        t.fill(m & on & (lit > 0.2), ramp[2])
        t.fill(m & on & (lit > 0.6), ramp[3])
    t.rim()
    # 늘어진 자락
    t.blob([(12, 58), (7, 62), (3, 67), (4, 70), (7, 69), (9, 72), (14, 65), (17, 59)], ribbon[1])
    t.inn([(12, 58), (7, 62), (3, 67), (6, 67), (12, 62)], ribbon[2])
    bow = Lay()
    bow.blob([(14, 57), (9, 50.5), (4, 49.5), (2.5, 55), (5, 61), (10, 60.5)], ribbon[1])
    bow.blob([(15, 57), (18, 51), (24, 50), (25, 55), (23, 61), (18, 61)], ribbon[1])
    bow.inn([(12, 56), (9, 50), (4, 49), (2.5, 54), (7, 53.5)], ribbon[2])
    bow.inn([(17, 55), (19, 51), (24, 50), (24, 53), (20, 53)], ribbon[2])
    bow.dots([(5, 51), (6, 50), (7, 50), (20, 51), (21, 51)], ribbon[3])
    bow.line([(7, 57), (12, 57)], ribbon[0])
    bow.line([(18, 57), (22, 56)], ribbon[0])
    bow.blob([(12, 54), (16.5, 54), (17.5, 60), (12, 61)], ribbon[2])
    bow.dots([(13, 55), (14, 55), (13, 56)], ribbon[3])
    bow.line([(16, 55), (16, 60)], ribbon[0])
    t.rim()
    return t.put(bow.rim())


def mage_body(tier: int) -> Lay:
    st = MAGE_WEAR[tier]
    deep, dark, base, lit = st["robe"]
    body = Lay()
    if tier == 3:  # 목 뒤로 선 깃
        body.blob([(46, 66), (50, 57), (57, 51), (64.5, 45.5, 1), (67, 53), (64, 66)], RED[1])
        for x, y in ((59, 51), (63, 53)):
            body.band([(54, 64), (x, y)], [1, 0.8], RED[0], body.on)
        body.band([(50, 56), (57, 50.6), (65, 45)], [1.3, 1.3, 1.3], BRASS[2], body.on)
        body.band([(50, 55.4), (57, 50), (64, 45)], [0.6, 0.6, 0.6], BRASS[3], body.on)
        body.band([(65, 45), (67, 53), (64, 66)], [1.2, 1.2, 1.2], BRASS[1], body.on)
        body.rim()
    robe = Lay()
    robe.blob([(12, 78), (13, 67), (17, 61), (26, 57), (36, 55), (47, 57), (57, 60), (64, 65), (67, 78)], base)
    robe.inn([(52, 58), (66, 64), (70, 78), (52, 78), (56, 68)], dark)
    robe.band([(24, 74), (25, 68), (27, 64)], [1, 0.8, 0.4], dark if tier == 1 else lit)
    robe.band([(60, 73), (58, 68), (54, 63)], [1, 0.8, 0.4], deep)
    if tier == 2:
        scatter(robe, robe.on, *SPECK, (2, 1), (6, 5))
        scatter(robe, robe.on, *STAR, (1, 3), (13, 8))
    elif tier == 3:
        scatter(robe, robe.on, *THREAD, (2, 2), (7, 5))
    elif tier == 4:
        for at, rows in SPLASH:
            robe.map(*at, rows, SPLASH_LG, robe.on)
    body.put(robe)
    if tier == 4:
        body.put(festal_sleeve())
    elif tier > 1:
        body.put(mage_cape(tier))
    body.blob([(30, 52), (50, 52), (48, 60), (41, 70), (35, 66), (29, 59)], IVORY[2])
    band, near, far = st["collar"]
    if tier > 1:  # 밝은 깃은 옷과 목 사이에 선을 둔다
        body.band([(28, 57), (33, 65), (42, 74)], [3.2, 3.6, 3.8], INK)
        body.band([(50, 57), (45, 65), (34, 76)], [3.2, 3.8, 4.2], INK)
    body.band([(28, 57), (33, 65), (42, 74)], [2.4, 2.8, 3], band)
    body.band([(50, 57), (45, 65), (34, 76)], [2.4, 3, 3.4], band)
    body.band([(47.5, 58), (43, 65), (32.5, 75)], [0.6, 0.6, 0.6], far)
    body.band([(30, 57), (34, 63), (39, 68)], [0.6, 0.6, 0.6], near)
    # 깃 밖으로 넘친 가슴 털
    fur = Lay()
    tips = [(25, 50), (27.4, 54.6), (25, 57.6), (29, 57.6), (30, 60.6), (32, 59), (33, 63), (36.6, 61), (40, 68), (43, 61.6),
            (46.6, 63.4), (48, 59), (50, 60.4), (51.4, 57.4), (55, 57.4), (53, 54.4), (55, 50)]
    fur.blob([(x, y, 1) for x, y in tips], IVORY[3])
    fur.inn([(26, 50), (54, 50), (54, 59), (47, 58.6), (40, 60), (30, 57)], IVORY[1])
    fur.inn([(44, 56), (54, 56), (50, 64), (43, 66), (41.4, 69), (42, 62)], IVORY[2])
    for a, b in (((36, 58), (36.6, 60.4)), ((42, 58.6), (42.4, 61))):
        fur.line([a, b], IVORY[1])
    body.put(fur.rim())
    return body.rim()


def mage_cape(tier: int) -> Lay:
    """어깨를 덮는 짧은 덧옷. 단 아래로 금술이 달린다"""
    ramp = MAGE_WEAR[tier]["cape"]
    c = Lay()
    for x in range(53, 70, 3):
        c.band([(x, 68), (x, 72)], [0.6, 0.6], BRASS[1])
    m = area([(50, 57), (57, 59.5), (65, 64), (69, 71, 1), (61, 69.5), (52, 70, 1), (52, 63)])
    c.fill(m, ramp[2])
    c.inn([(62, 60), (72, 66), (72, 74), (60, 72), (63, 67)], ramp[1])
    c.band([(54, 60), (59, 62.5), (63, 66)], [0.5, 0.9, 0.4], ramp[3], m)
    c.band([(51, 69.3), (61, 68.8), (69, 70.4)], [1.1, 1.1, 1.1], BRASS[2], c.on)
    c.band([(51, 68.6), (59, 68.2)], [0.5, 0.5], BRASS[3], c.on)
    return c.rim()


def festal_sleeve() -> Lay:
    """4벌: 붓을 쥐려고 들어 올린 소매의 색동 끝동"""
    c = Lay()
    cuff = area([(46, 74, 1), (52, 66, 1), (61.6, 55.6, 1), (70.4, 64.4, 1), (70.4, 80, 1), (46, 80, 1)])
    c.fill(cuff, BRASS[2])
    c.band([(53, 65), (62, 55.6)], [0.8, 0.8], BRASS[3], c.on)
    saekdong(c, [(44, 80), (64.8, 61)], [9, 9], 6, 0, area([(46, 76, 1), (53, 67.4, 1), (60.6, 58, 1), (69, 66.6, 1), (69, 80, 1), (46, 80, 1)]))
    return c.rim()


def great_brush() -> Lay:
    """4벌: 치켜든 큰 붓. 먹에 젖은 붓끝이 빛난다"""
    b = Lay()
    b.band([(64, 74), (66, 50)], [2, 2], LACQ[2])
    b.band([(63.4, 74), (65.4, 50)], [0.7, 0.7], LACQ[4], b.on)
    b.rim()
    tip = Lay().blob([(62.6, 51), (62, 45), (63.4, 39), (67, 30.4, 1), (69.6, 38), (70.6, 45), (69.6, 51)], IVORY[2])
    tip.inn([(61, 52), (61, 44), (64, 36), (66.4, 32), (66, 42), (65.4, 52)], IVORY[3])
    tip.inn([(61, 43.6, 1), (63.6, 42, 1), (65, 44.6, 1), (66.8, 42.4, 1), (68.6, 45, 1), (72, 42, 1), (71, 28, 1), (61, 28, 1)], FOXFIRE[0])
    tip.inn([(61, 43, 1), (67, 41.6, 1), (69.4, 37, 1), (68, 29, 1), (62, 30, 1)], FOXFIRE[1])
    tip.inn([(61, 41, 1), (65.6, 39.6, 1), (67.6, 36, 1), (68, 28, 1), (62, 30, 1)], FOXFIRE[2])
    tip.dots([(67, 31), (66, 32), (66, 33), (66, 34), (65, 35), (65, 36), (65, 38)], FOXFIRE[3])
    tip.band([(62.6, 51), (68.8, 51.8)], [1.6, 1.6], BRASS[2])
    tip.band([(62, 50.4), (66, 50.8)], [0.5, 0.5], BRASS[3], tip.on)
    return b.put(tip.rim())


def scholar_hat() -> Lay:
    """4벌: 검은 유건. 가운데가 솟고 양옆에 천의 귀가 뾰족하게 선다"""
    c = Lay()
    c.blob([(33.4, 4, 1), (40.6, 2.8), (47.8, 4, 1), (48.8, 9, 1), (55, 11.4, 1), (51.4, 16.4, 1), (46, 17.4), (40.6, 17.8), (35, 17.4), (29.8, 16.4, 1),
            (26.2, 11.4, 1), (32.4, 9, 1)], HAIR[1])
    c.inn([(33.4, 3, 1), (39.4, 2, 1), (36.6, 10, 1), (37.6, 20, 1), (28, 19, 1), (25, 11, 1), (32.4, 8, 1)], HAIR[2])
    c.inn([(45.6, 3, 1), (49, 3, 1), (57, 11, 1), (52, 20, 1), (45, 20, 1), (46.6, 11, 1)], HAIR[0])
    c.band([(32.4, 9), (34.4, 13), (35, 18)], [0.5, 0.6, 0.4], INK, c.on)
    c.band([(48.8, 9), (46.8, 13), (46.4, 18)], [0.5, 0.6, 0.4], INK, c.on)
    c.band([(40.8, 3), (40.8, 18)], [0.5, 0.5], INK, c.on)
    c.band([(34.4, 4.6), (35.6, 9), (36.6, 13)], [0.5, 0.6, 0.3], HAIR[3], c.on)
    c.band([(29, 15.4), (35, 16.6), (40.6, 17.2), (46, 16.6), (52, 15.4)], [1] * 5, BRASS[2], c.on)
    c.band([(29, 14.8), (35, 16), (40, 16.4)], [0.4] * 3, BRASS[3], c.on)
    return c.rim()


def star_pin() -> Lay:
    """2벌: 귀 옆에 꽂은 별 핀"""
    p = Lay().map(25, 8, [
        "....Z....",
        "....Z....",
        "...ZWy...",
        "..ZWWWy..",
        "ZZWWWWWyy",
        "..zWWWy..",
        "...zWy...",
        "....y....",
        "....y....",
    ], {"Z": BRASS[3], "z": BRASS[2], "y": BRASS[2], "W": WHITE})
    return p.rim()


def coronet() -> Lay:
    """3벌: 두 귀 사이에 얹은, 불꽃 구슬을 박은 작은 금관"""
    c = Lay()
    tips = [(31, 5), (35.5, 4.2), (40.5, 1.6), (45.5, 4.2), (50, 5)]
    dips = [(33.4, 9.4), (37.6, 9), (43.4, 9), (47.6, 9.4)]
    top = [p for pair in zip(tips, [*dips, (51, 12)]) for p in pair]
    c.blob([(x, y, 1) for x, y in [(30, 12), *top, (50.4, 15), (45, 16.6), (40.5, 17), (36, 16.6), (30.6, 15)]], BRASS[2])
    for x, y in tips:  # 뿔마다 왼쪽은 밝고 오른쪽은 어둡다
        c.inn([(x - 2.6, 12, 1), (x - 0.2, y - 1, 1), (x - 0.2, 12, 1)], BRASS[3])
        c.inn([(x + 1, 12, 1), (x + 0.8, y + 1.4, 1), (x + 2.6, 12, 1)], BRASS[1])
    c.band([(30, 12), (36, 13.4), (40.5, 13.8), (45, 13.4), (51, 12)], [0.9] * 5, BRASS[2], c.on)
    c.band([(30, 11.8), (36, 13), (42, 13.4)], [0.4, 0.6, 0.4], BRASS[3], c.on)
    c.band([(30, 14.6), (36, 16.2), (40.5, 16.6), (45, 16.2), (51, 14.4)], [0.6] * 5, BRASS[0], c.on)
    c.map(38, 6, [".kkk.", "kROSk", "kROOk", "kRRQk", ".kQk.", "..k.."], {"k": BRASS[0], "R": FIRE[1], "O": FIRE[2], "S": FIRE[4], "Q": FIRE[0]})
    for x in (33, 47):
        c.dots([(x, 13), (x + 1, 13)], FIRE[2])
        c.dots([(x, 14), (x + 1, 14)], FIRE[0])
    return c.rim()


def ear(cx: float, cy: float, turn: float, tall: float) -> Lay:
    """둥근 귀. 기울기만큼 돌려 표정에 맞춘다"""
    a = math.radians(turn)

    def at(pts: Pts) -> list[tuple[float, ...]]:
        return [(cx + x * math.cos(a) - y * tall * math.sin(a), cy + x * math.sin(a) + y * tall * math.cos(a)) for x, y in pts]

    e = Lay()
    e.blob(at([(-7.6, 7), (-8, -1), (-4.6, -7), (0.5, -8.6), (5.4, -6.4), (8, -0.5), (7.6, 7), (0, 11)]), HAIR[1])
    e.fill(e.on & ~np.roll(e.on, (2, 2), (0, 1)), HAIR[2])
    e.fill(e.on & ~np.roll(e.on, (1, 1), (0, 1)), HAIR[3])
    e.fill(e.on & ~np.roll(e.on, (-1, -2), (0, 1)), HAIR[0])
    e.inn(at([(-4.8, 7), (-4.6, 0), (-2, -4.2), (1.2, -4.8), (4.4, -2), (5, 7)]), ROSE[0])
    e.inn(at([(-2, 7), (-1, 1), (1.4, -2.6), (3.8, 0), (4, 7)]), ROSE[1])
    for x, tip in ((-3.4, -1), (-0.6, 1.4), (2.4, 0.4)):  # 귀 속의 흰 솜털
        e.inn([(*p, 1) for p in at([(x - 1.7, 9), (x, tip), (x + 1.7, 9)])], IVORY[2])
    return e.rim()


def pelt(lay: Lay, m: Mask, ramp: Sequence[str], cuts: Sequence[float]) -> None:
    """머리털 명암. 칸마다 길이를 달리해 단의 경계가 털끝처럼 들쭉날쭉하다"""
    x, y = (XX + 0.5 - 39) / 30, (YY + 0.5 - np.array([0, 2, 4, 1, 0, 3, 1, 5, 2, 0, 3])[XX.astype(int) % 11] - 30) / 27
    lum = x * -0.36 + y * -0.6 + np.sqrt(np.clip(1 - x * x - y * y, 0, 1)) * 0.6
    k = sum((lum > q).astype(int) for q in cuts)
    for i, c in enumerate(ramp):
        lay.fill(m & (k == i), c)


def mage_head(mood: str, tier: int) -> Lay:
    near_ear, far_ear = MAGE_EARS[mood]
    f = Lay().put(ear(*near_ear)).put(ear(*far_ear))
    # 볼 양쪽으로 털이 삐친 둥근 머리
    h = Lay()
    skull = area([(40, 11), (50.5, 12.8), (58, 19), (62, 28), (63, 36), (66.6, 40.5, 1), (62, 42), (63.6, 47, 1), (58, 47.6),
                  (57, 51.6, 1), (50, 53.6), (42, 55.4), (33, 54), (25, 51.8), (22, 52.6, 1), (21, 48.6), (15.6, 48, 1), (17.4, 43.4),
                  (13, 41, 1), (16.4, 36), (17.4, 28), (22, 19), (29.4, 12.8)])
    pelt(h, skull, ROCK[1:6], [0.08, 0.4, 0.68, 0.86])
    for pts in MAGE_TUFT[mood] if tier < 3 else ():  # 금관이나 유건이 앉을 자리에는 삐친 털이 없다
        h.lock(pts, [0.8, 2.9, 2.2, 0.4], ROCK[2:6], (0.62, 0.12), ROCK[1])
    # 이마 가운데의 짙은 줄
    h.inn([(39, 19, 1), (41.4, 21.5), (43, 18, 1), (44.6, 26), (44.6, 36), (40.6, 36), (39, 27)], ROCK[2])
    # 흰 얼굴 바탕
    white = area([(23, 37), (24, 31), (29, 27.6), (38.6, 28), (42, 33), (45.6, 28), (54, 27.6), (57.6, 31), (61, 38), (62, 42, 1), (59, 43.4),
                  (59.6, 46.6, 1), (55, 48), (50, 52), (42.5, 54), (34, 52.4), (27, 48.6), (23, 50, 1), (23, 46), (18.6, 45.4, 1),
                  (21.6, 43)]) & skull
    h.fill(white, IVORY[3])
    h.inn([(63, 34), (62, 48), (50, 55), (42, 56), (30, 53), (24, 48), (33, 50), (43, 51.8), (52, 48.4), (59, 42)], IVORY[2])
    h.inn([(58, 47), (50, 53), (42, 56), (34, 54), (43, 53.4), (51, 50.8)], IVORY[1])
    # 눈 둘레의 짙은 무늬
    for pts, lit in (([(21.6, 32), (27, 25.6), (35, 25.4), (40, 31), (39.4, 39), (34, 43.6), (27, 46), (20.4, 46.6), (18.8, 41)],
                      [(21.6, 32), (27, 25.6), (35, 25.4), (27, 28.6), (22.6, 35), (20, 41)]),
                     ([(45.6, 31), (49, 25.6), (55, 25.4), (60, 31), (61.4, 39), (60.4, 45), (55, 44.4), (49, 42.6), (45.6, 38)],
                      [(45.6, 32), (49, 25.6), (55, 25.4), (50, 28), (47, 33)])):
        h.blob(pts, HAIR[1], skull)
        h.fill(area(lit) & area(pts), HAIR[2])
    # 콧등과 주둥이
    h.blob([(40.4, 35), (45, 35), (47.4, 40.6), (51.6, 44), (51, 49), (43.6, 51), (36, 49), (34.8, 44.6), (38, 41)], IVORY[3], skull)
    h.line([(45, 35), (46.6, 40)], IVORY[2])
    h.dots([(36, 44), (34, 46), (51, 44), (53, 46)], IVORY[1])
    # 볼에 누운 수염
    for pts in ([(33, 46.6), (28, 47), (24, 49)], [(33.6, 48.6), (30, 49.6), (27, 51.4)],
                [(53, 46.4), (57, 46.2), (61, 47.4)], [(52.6, 48.4), (56, 49), (58, 50.4)]):
        h.line(pts, IVORY[1], skull)
    for pts in MAGE_BROWS[mood]:
        m = along(pts, [0.7, 1.9, 2.1, 1.1])[0]
        h.fill(grow(m) & skull & ~white, ROCK[1])
        h.fill(m, IVORY[3])
        h.fill(m & ~np.roll(m, -1, 0), IVORY[2])
    near, far = MAGE_EYES[mood]
    h.map(25, 28, near, MAGE_LG).map(47, 28, far, MAGE_LG)
    h.map(*MAGE_MOUTH[mood], MAGE_LG)
    h.map(39, 39, [
        ".kkkkkkk.",
        "kkFFfkkkk",
        "kkFfkkkkk",
        ".kkkkkkk.",
        "..kkkkk..",
        "....k....",
    ], MAGE_LG)
    if mood in ("smile", "laugh"):
        h.map(23, 46, [".rrrr.", "rrrrr.", ".rr..."], FACE)
        h.map(53, 45, [".rrrr", "rrrr.", ".rr.."], FACE)
    f.put(h.rim())
    if tier > 1:
        f.put({2: star_pin, 3: coronet, 4: scholar_hat}[tier]())
    return f


def mage(mood: str, tier: int = 1) -> Lay:
    dy = NOD[mood]
    tail = mage_tail(MAGE_WEAR[tier]["ribbon"])
    if tier < 4:
        return Lay().put(mage_body(tier)).put(tail).put(mage_head(mood, tier), 0, dy)
    dye(tail, BRASS, (XX + YY * 0.4 + 1) / 5)
    return Lay().put(great_brush()).put(mage_body(tier)).put(tail).put(mage_head(mood, tier), 0, dy)
