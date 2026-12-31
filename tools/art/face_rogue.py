"""도적(고등어무늬 고양이)의 대화창 얼굴. 그리는 법은 faces_kit.py, 파일로 저장하는 일은 faces_heroes.py가 맡는다

- 복면이 주둥이를 가린 표정에서는 눈꺼풀, 눈썹, 귀, 꼬리가 말한다. smile과 laugh만 복면을 내린다
"""
from __future__ import annotations

from faces_kit import (INK, HAIR, STEEL, BRASS, BLUE, PURPLE, NIGHT, VOID, DIRT, IVORY, ROSE, RED, WHITE, YY, XX, Lay, Pts, Rows,
                       NOD, along, dye, shade, brows)
from pix import PAL

FUR = PAL["rock"]

# y·Y·o 노란 눈의 밝음·바탕·그늘, l·L 눈꺼풀, e 눈가의 옅은 털, T·t 눈물
EYE_LG = {"k": INK, "y": BRASS[3], "Y": BRASS[2], "o": BRASS[1], "w": WHITE, "l": FUR[2], "L": FUR[3], "e": FUR[5],
          "T": BLUE[4], "t": BLUE[3]}
# 왼쪽 위 좌표와 글자 지도. 앞이 가까운 눈, 뒤가 먼 눈
Eye = tuple[int, int, Rows]
ROG_EYES: dict[str, tuple[Eye, Eye]] = {
    "normal": ((23, 30, [
        "..llllllll...",
        ".lLLLLLLLLll.",
        "kkkkkkkkkkkkk",
        ".kkkkkkkkkkkk",
        ".kyywkkyyYkk.",
        "..kyykkyYYk..",
        "..ekYkkYoke..",
        "...eekkkee...",
    ]), (46, 30, [
        "...lllllll..",
        ".llLLLLLLLl.",
        "kkkkkkkkkkkk",
        "kkkkkkkkkkk.",
        ".kkywkkyyYk.",
        "..kyykkyYk..",
        "..ekYkkok...",
        "...eekkee...",
    ])),
    "smile": ((23, 30, [
        "...llllll....",
        ".llLLLLLLLl..",
        "lLLLLLLLLLLl.",
        "kkkkkkkkkkkkk",
        ".kyyywkkyYkk.",
        "..kyyykkYok..",
        "..ekkkkkkke..",
        "....eeeee....",
    ]), (46, 30, [
        "...kkkkkkk..",
        ".kkkkkkkkkk.",
        "kkyyyywkkyYk",
        "kyyyyykkkyYk",
        ".kyyyyykkYk.",
        ".ekYyyykkok.",
        "..ekkkkkkk..",
        "....eeeee...",
    ])),
    "laugh": ((23, 30, [
        ".............",
        "....kkkkk....",
        "..kkkkkkkkk..",
        ".kkkLLLLLkkk.",
        "kkkL.....Lkkk",
        "kk.........kk",
        ".............",
    ]), (46, 30, [
        "............",
        "...kkkkkk...",
        ".kkkkkkkkkk.",
        "kkkLLLLLLkkk",
        "kkL......Lkk",
        "kk........kk",
        "............",
    ])),
    "surprise": ((23, 27, [
        "....kkkkk....",
        "..kkyyyyykk..",
        ".kyyyyyyyyyk.",
        ".kyykkkkkyYk.",
        "kyykwwkkkkyYk",
        "kyykwwkkkkyYk",
        "kyykkkkkkkyYk",
        "kyykkkkkwkYok",
        ".kyykkkkkYok.",
        ".ekYYYYYYoke.",
        "..ekkoookke..",
        "....ekkke....",
    ]), (46, 27, [
        "...kkkkkk...",
        ".kkyyyyyykk.",
        ".kyyyyyyyYk.",
        "kyykkkkkyyYk",
        "kykwwkkkkyYk",
        "kykwwkkkkyYk",
        "kykkkkkkkyYk",
        "kykkkkkwkYok",
        "kyykkkkkYYok",
        ".kYYYYYYYok.",
        ".ekkooookke.",
        "...ekkkke...",
    ])),
    "sad": ((23, 28, [
        ".........kkk.",
        "......kkkkkkk",
        "....kkkkkkyyk",
        "..kkkkkkkkyYk",
        "kkkykwwkkkyYk",
        "kkyykwwkkkyYk",
        ".kyykkkkkkYok",
        ".kTyykkwkYok.",
        "..kTTYYYYTk..",
        "..ekkkkkkke..",
    ]), (46, 28, [
        ".kkk........",
        "kkkkkkk.....",
        "kyykkkkkk...",
        "kyykkkkkkkk.",
        "kykwwkkkyykk",
        "kykwwkkkyYkk",
        "kyykkkkkyYk.",
        ".kyykkwkYTk.",
        "..kTYYYTTk..",
        "..ekkkkkke..",
    ])),
    "angry": ((23, 29, [
        "kkk..........",
        ".kkkkkk......",
        ".lkkkkkkkk...",
        "..kyyykkkkkkk",
        "..kyywkkyYkkk",
        "...kyykkyYkk.",
        "....kYkkok...",
        ".....kkkk....",
    ]), (46, 29, [
        ".........kkk",
        ".....kkkkkk.",
        "...kkkkkkkl.",
        "kkkkkkkyyk..",
        "kkywkkyyYk..",
        ".kyykkyYk...",
        "..kYkkok....",
        "...kkkk.....",
    ])),
}
ROG_BROWS: dict[str, tuple[Pts, Pts]] = {
    "normal": ([(23.5, 27.6), (29, 26.8), (36, 27.8)], [(47, 27.8), (53, 26.8), (58, 27.6)]),
    "smile": ([(23.5, 28.4), (29, 27.8), (36, 29.2)], [(46.5, 28.2), (52, 26), (59, 27.6)]),
    "laugh": ([(23.5, 29), (29, 26.8), (36, 28)], [(47, 28), (53, 26.8), (58, 29)]),
    "surprise": ([(24, 25.6), (30, 24.2), (36, 25.2)], [(47, 25.2), (52, 24.2), (57, 25.6)]),
    "sad": ([(22.5, 30), (29, 27.6), (36, 24.6)], [(47, 24.6), (53, 27.6), (59, 30)]),
    "angry": ([(22, 25), (30, 28), (37.5, 32)], [(46.5, 32), (53, 28), (60, 25)]),
}

# 귀마다 바깥 밑동, 끝, 안쪽 밑동. 뒤로 누울수록 분홍 속이 좁아진다
Ear = tuple[tuple[float, float], tuple[float, float], tuple[float, float]]
ROG_EARS: dict[str, tuple[Ear, Ear, float]] = {
    "normal": (((15, 21), (17, 2.5), (33, 12)), ((47, 11), (60, 2.5), (62, 21)), 0.62),
    "smile": (((15, 22), (11, 5), (31, 12)), ((47, 11), (60, 2.5), (62, 21)), 0.62),
    "laugh": (((15, 22), (12, 4.5), (32, 12)), ((47, 11), (65, 4.5), (62, 22)), 0.62),
    "surprise": (((16, 20), (21, 4), (34, 12)), ((45, 11), (56, 4), (61, 20)), 0.68),
    "sad": (((16, 25), (4, 16), (28, 11)), ((50, 10), (68, 16), (61, 25)), 0.5),
    "angry": (((15, 22), (4, 9), (27, 11)), ((51, 10), (68, 9), (62, 22)), 0.46),
}


WRAP = PURPLE[1:5]  # 4벌의 목도리를 물들이기 전의 색
# hood와 mask는 그늘·바탕·밝음·윤기, coat는 그늘·바탕·밝음, strap은 어깨끈
ROG_WEAR = {
    1: dict(hood=BLUE[0:4], mask=BLUE[0:4], coat=HAIR[0:3], strap=[DIRT[1], DIRT[3]]),
    2: dict(hood=NIGHT[1:5], mask=BLUE[1:5], coat=NIGHT[1:4], strap=[STEEL[1], STEEL[3]]),
    3: dict(hood=[VOID[1], PURPLE[0], PURPLE[1], PURPLE[2]], mask=PURPLE[1:5], coat=[VOID[1], PURPLE[0], PURPLE[1]], strap=[PURPLE[2], PURPLE[3]]),
    4: dict(hood=[INK, HAIR[0], HAIR[1], HAIR[2]], mask=NIGHT[1:5], coat=NIGHT[1:4], strap=[NIGHT[1], NIGHT[1]]),
}


def rogue_pad(cx: float, far: bool) -> Lay:
    """2벌: 끝이 솟은 은빛 견갑"""
    p = Lay()
    ramp = STEEL[0:4] if far else STEEL[1:5]
    m = ((XX + 0.5 - cx) / 10) ** 2 + ((YY + 0.5 - 73) / 10) ** 2 <= 1
    shade(p, m, (cx, 73), (10, 10), ramp, (-0.05, 0.35, 0.7))
    for y in (66.5, 71):
        p.band([(cx - 11, y + 2.4), (cx, y), (cx + 11, y + 2.4)], [0.9, 0.9, 0.9], BLUE[0] if far else BLUE[1], p.on)
    return p.rim()


def rogue_cloak() -> Lay:
    """3벌: 어깨에 걸친 해진 망토"""
    c = Lay()
    for pts, base, lit in (([(27, 60), (14, 61), (5, 68), (3, 78), (12, 74, 1), (14, 79, 1), (19, 70, 1), (23, 73, 1), (26, 66, 1)], PURPLE[1], PURPLE[2]),
                           ([(47, 60), (58, 61), (66, 66), (69, 78), (62, 74, 1), (60, 79, 1), (56, 70, 1), (52, 73, 1), (49, 66, 1)], PURPLE[0], PURPLE[1])):
        c.blob(pts, base)
        c.band([(x, y + 1.6) for x, y, *_ in pts[:4]], [0.9, 0.9, 0.9, 0.9], lit, c.on)
    c.band([(24, 62.8), (14, 64), (8, 70)], [0.4, 0.6, 0.4], PURPLE[3], c.on)
    return c.rim()


def festal_hem() -> Lay:
    """4벌: 짧은 두루마기의 어깨선을 따라 두른 금단"""
    c = Lay()
    for pts, dark in (([(20, 60), (13, 65), (9, 71), (8, 78)], False), ([(52, 60), (60, 64), (64, 70), (65, 78)], True)):
        c.band(pts, [1.6] * 4, BRASS[1 if dark else 2])
        c.band([(x - 0.8, y - 0.4) for x, y in pts], [0.6] * 4, BRASS[2 if dark else 3], c.on)
    return c.rim()


def brow_plate() -> Lay:
    """2벌: 이마에 댄 쇠판과 묶은 끈"""
    p = Lay()
    p.band([(17, 17.6), (28, 20.2), (40, 20.6), (50, 19.8), (58, 17.2)], [1.2, 1.2, 1.2, 1.2, 1.2], BLUE[2])
    p.rim()
    m = Lay()
    m.blob([(28, 16.8, 1), (41, 15.6, 1), (53, 16, 1), (52, 21.6, 1), (41, 24.2, 1), (29, 22.8, 1)], STEEL[3])
    m.inn([(43, 14, 1), (56, 14, 1), (56, 26, 1), (41, 26, 1)], STEEL[2])
    m.band([(28, 17.4), (41, 16.4)], [0.6, 0.6], WHITE, m.on)
    m.band([(29, 18.4), (39, 17.8), (36, 20.5)], [0.6, 1, 0.4], STEEL[4], m.on)
    m.band([(29, 22), (41, 23.6), (53, 21)], [0.6, 0.6, 0.6], STEEL[1], m.on)
    m.line([(41, 16), (41, 23)], STEEL[1])
    for x in (30, 50):
        m.dots([(x, 20)], BRASS[3])
        m.dots([(x + 1, 20), (x, 21)], BRASS[1])
    return p.put(m.rim())


def brow_star() -> Lay:
    """3벌: 이마의 별"""
    p = Lay()
    p.band([(17, 17.6), (28, 20.4), (40, 21), (50, 20), (58, 17.4)], [0.9, 1.1, 1.2, 1.1, 0.9], PURPLE[3])
    p.band([(17, 18.6), (28, 21.4), (40, 22), (50, 21), (58, 18.4)], [0.5, 0.5, 0.5, 0.5, 0.5], PURPLE[2], p.on)
    p.rim()
    star = Lay().map(36, 14, [
        ".....e.....",
        ".....e.....",
        "....eWp....",
        "....eWp....",
        "..eeWWWpp..",
        "eeWWWWWWWpp",
        "..ppWWWpp..",
        "....pWp....",
        "....pWp....",
        ".....p.....",
    ], {"e": PURPLE[4], "p": PURPLE[3], "W": WHITE})
    return p.put(star.rim())


def brow_coin() -> Lay:
    """4벌: 두건을 두른 금줄과 이마의 엽전"""
    p = Lay()
    p.band([(17, 17.6), (28, 20.4), (40, 21), (50, 20), (58, 17.4)], [1.2] * 5, BRASS[2])
    p.band([(17, 17), (28, 19.8), (38, 20.2)], [0.5, 0.6, 0.4], BRASS[3], p.on)
    p.band([(44, 21.4), (50, 20.8), (58, 18.2)], [0.5, 0.6, 0.6], BRASS[1], p.on)
    p.rim()
    coin = Lay().map(35, 13, [
        "...ZZZZz...",
        ".ZZZzxzzyy.",
        ".ZzzzxzzzY.",
        "ZZzyyyyyzzy",
        "ZzzykkkZzzy",
        "ZxxykkkZxxy",
        "ZzzykkkZzzy",
        "zzzyZZZZzyx",
        ".zzzzxzzyy.",
        ".yyzzxzyyx.",
        "...yyyxx...",
    ], {"Z": BRASS[3], "z": BRASS[2], "Y": BRASS[1], "y": BRASS[1], "x": BRASS[0], "k": INK})
    return p.put(coin.rim())


def festal_tail() -> Lay:
    """4벌: 뒤로 길게 날리는 색동 목도리 자락"""
    pts, w = [(26, 62), (15, 62.4), (7, 57), (8.6, 46.6), (5, 37), (10.4, 24.6)], [3, 4.6, 5, 4.6, 4.2, 0.5]
    t = Lay().lock(pts, w, WRAP)
    for k in (-1.4, 1.4):
        t.band([(x + k, y + 0.6) for x, y in pts], [0.2, 0.6, 0.6, 0.6, 0.2], WRAP[0], t.on)
    return dye(t, WRAP, along(pts, w)[1] * 8.6 + 1).rim()


def rogue_ear(e: Ear, inner: float, hood: list[str], far: bool) -> Lay:
    """두건의 귀 자리. 겉은 천, 속은 분홍 살과 옅은 털"""
    a, tip, b = e
    foot = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)

    def shrink(k: float, down: float) -> list[tuple[float, float]]:
        return [((x - foot[0]) * k + foot[0], (y - foot[1]) * k + foot[1] + down) for x, y in e]

    p = Lay()
    p.blob([(*a, 1), ((a[0] + tip[0]) / 2, (a[1] + tip[1]) / 2, 1), (*tip, 1), ((b[0] + tip[0]) / 2 + (-1 if far else 1), (b[1] + tip[1]) / 2 - 0.8),
            (*b, 1), (foot[0] + 1, foot[1] + 4, 1)], hood[1])
    p.band([a, tip], [1.7, 1], hood[1] if far else hood[3], p.on)
    p.band([tip, b], [0.8, 1.8], hood[0] if far else hood[2], p.on)
    c = shrink(inner, 0.4)
    core = Lay().blob([(*c[0], 1), (*c[1], 1), (*c[2], 1), (foot[0], foot[1] + 3)], ROSE[1])
    core.band([c[1], c[2] if far else c[0]], [0.6, 1.2], ROSE[0], core.on)
    d = shrink(inner * 0.5, 0)
    core.band([d[1], foot], [0.6, 1.4], ROSE[2], core.on)
    for k in (0.3, 0.55) if inner > 0.5 else ():  # 귀 가장자리에서 안으로 난 털. 누운 귀에는 자리가 없다
        x, y = c[0][0] * (1 - k) + c[1][0] * k, c[0][1] * (1 - k) + c[1][1] * k
        core.line([(x - 1, y + 0.4), (x + 1.5, y + 0.8), (x + 4, y + 2.6)], IVORY[2], core.on)
    p.put(core)
    return p.rim()


def rogue_tail(mood: str) -> Lay:
    """어깨 뒤로 보이는 줄무늬 꼬리. 놀라거나 성나면 털이 선다"""
    puff = mood in ("surprise", "angry")
    path = {"sad": [(57, 74), (65, 69), (67, 63), (64, 59), (61, 62)], "surprise": [(57, 76), (64.5, 66), (65, 54), (65.5, 45)],
            "angry": [(57, 76), (64.5, 67), (65, 58), (66, 51)]}.get(mood, [(57, 75), (65, 69), (66.5, 62), (66, 55)])
    w = [3, 3.8, 4.2, 1.8] if puff else [2.6, 2.8, 2.7, 2.4]
    p = Lay()
    p.lock(path, w, FUR[2:6])
    if puff:  # 곤두선 털끝
        for y in (54, 58, 62):
            p.blob([(66, y - 1, 1), (70.6, y - 3, 1), (68.6, y + 2, 1), (66, y + 2, 1)], FUR[2])
    _, t, _ = along(path, w)
    for k in (0.3, 0.52, 0.74, 0.97):
        p.fill(p.on & (abs(t - k) < 0.06), FUR[1])
    return p.rim()


def rogue_head() -> Lay:
    """줄무늬 털 얼굴. 볼 양옆으로 털끝이 삐친다"""
    f = Lay()
    f.blob([(20, 16), (17.5, 26), (17, 34), (13, 38.5, 1), (16, 40), (11.5, 44.5, 1), (16.5, 45.5), (14.5, 50, 1), (22, 51.5), (30, 55.5),
            (41, 57), (50, 55), (57, 51), (63, 49, 1), (61.5, 45), (66, 43.5, 1), (62, 40), (64.5, 37.5, 1), (61, 34), (60, 26), (57, 16)], FUR[3])
    shade(f, f.on, (39, 38), (26, 21), FUR[2:6], (0.12, 0.52, 0.93))
    # 고등어무늬: 이마의 세로줄, 눈꼬리에서 볼로 흐르는 줄
    for pts, w in (([(41.5, 20), (41.5, 28)], [1.4, 0.6]), ([(36, 20), (38, 27.5)], [1.3, 0.4]), ([(47, 20), (45.4, 27.5)], [1.3, 0.4]),
                   ([(15, 30), (19, 31), (22.6, 33)], [1.2, 1.1, 0.4]), ([(11, 37.5), (18, 37.6), (24, 39.5)], [1.4, 1.3, 0.4]),
                   ([(9, 44), (18, 44), (26, 43)], [1.4, 1.4, 0.4]), ([(12, 50), (21, 49.4), (28, 46.6)], [1.3, 1.4, 0.4]),
                   ([(64, 31), (61, 32), (58.5, 33)], [1.2, 1.1, 0.4]), ([(67, 37), (62, 37.4), (57.5, 39.5)], [1.4, 1.2, 0.4]),
                   ([(68, 43.5), (62, 43.4), (57.5, 43)], [1.4, 1.3, 0.4]), ([(65, 49), (60, 48.6), (56, 46.5)], [1.2, 1.3, 0.4])):
        f.band(pts, w, FUR[1], f.on)
    # 짧은 털결
    f.dots([(20, 28), (21, 29), (27, 41), (28, 42), (17, 35), (18, 36), (24, 47), (25, 46), (30, 26), (31, 25), (20, 41), (21, 42), (22, 42), (25, 34), (26, 35)], FUR[5])
    f.dots([(57, 28), (58, 29), (57, 41), (58, 35), (59, 36), (22, 52), (23, 53), (32, 40), (33, 39), (28, 50), (29, 49)], FUR[2])
    return f


def rogue(mood: str, tier: int = 1) -> Lay:
    st = ROG_WEAR[tier]
    hood, mask, coat = st["hood"], st["mask"], st["coat"]
    bare = mood in ("smile", "laugh")
    dy = NOD[mood]
    art = Lay()
    art.put(rogue_tail(mood))
    # 뒤로 날리는 목수건
    tail = festal_tail() if tier == 4 else Lay()
    if tier < 4:
        tail.lock([(22, 60), (12, 55), (6, 58), (2.5, 52)], [3, 4, 3.4, 0.5], [mask[0], mask[1], mask[2], mask[3]], [0.3, 0.1])
        tail.lock([(22, 62), (13, 61), (7, 66), (2, 64)], [3, 3.6, 3, 0.5], [mask[0], mask[0], mask[1], mask[2]], [0.3, 0.1], mask[0])
    art.put(tail.rim())
    # 웃옷과 가죽끈
    b = Lay()
    b.blob([(7, 78), (9, 69), (16, 63), (28, 59), (48, 59), (58, 62), (64, 67), (66, 78)], coat[1])
    b.inn([(7, 78), (9, 69), (16, 63), (28, 60), (18, 66), (13, 72), (12, 78)], coat[2])
    b.inn([(55, 61), (68, 68), (68, 78), (54, 78), (58, 70)], coat[0])
    b.band([(23, 76), (24, 70)], [0.9, 0.5], coat[0])
    b.band([(18, 62), (34, 69), (46, 80)], [2, 2, 2], st["strap"][0])
    b.band([(18, 61), (34, 68), (46, 79)], [0.6, 0.6, 0.6], st["strap"][1])
    art.put(b.rim())
    if tier == 3:
        art.put(rogue_cloak())
    if tier == 4:  # 두루마기 어깨의 금단
        art.put(festal_hem())
    if tier == 2:
        art.put(rogue_pad(60, True)).put(rogue_pad(13, False))
    art.put(Lay().blob([(20, 46), (55, 46), (54, 62), (22, 62)], mask[0]).rim())

    f = Lay()
    face = rogue_head()
    # 콧등에서 주둥이로 이어지는 흰 털
    face.inn([(41.6, 28, 1), (43.6, 31), (45, 38), (54, 41), (56.5, 46), (53, 53), (43, 58), (34, 54), (30, 47.5), (32, 41.5), (38.6, 38), (40, 31)], IVORY[3])
    face.inn([(53, 42), (57, 46), (53, 54), (43, 59), (34, 55), (43, 54.5), (50, 51)], IVORY[2])
    face.band([(43.4, 31), (45, 38)], [0.5, 0.7], IVORY[2], face.on)
    for x, y, rows in ROG_EYES[mood]:
        face.map(x, y, rows, EYE_LG)
    if mood == "angry":  # 콧등의 주름
        face.dots([(40, 33), (41, 34), (42, 34), (43, 34), (44, 33), (40, 36), (41, 37), (42, 37), (43, 37), (44, 36)], IVORY[1])
    if bare:
        rogue_muzzle(face, mood)
    f.put(face.rim())
    whiskers(f, mood)
    if not bare:
        f.put(rogue_mask(mask))
        if tier == 4:  # 복면 윗단의 금줄
            f.band([(20, 42), (26, 43.3), (33, 42.5), (39, 39), (43, 37.8), (47, 39), (52, 42.5), (58.6, 41.5)], [0.6] * 8, BRASS[2])
    near, far = ROG_BROWS[mood]
    brows(f, [(near, [0.7, 1.3, 1.1]), (far, [1.1, 1.2, 0.6])], FUR[0])
    # 놀라면 두건이 들썩인다
    hop = -1 if mood == "surprise" else 0
    f.put(rogue_hood(hood, mood), 0, hop)
    if tier > 1:
        f.put({2: brow_plate, 3: brow_star, 4: brow_coin}[tier](), 0, hop + 1)
    art.put(f, 0, dy)

    # 목에 두른 수건. 복면을 내리면 턱 밑에 뭉친다
    c = Lay()
    if bare:
        c.lock([(20, 54), (28, 58), (40, 60), (52, 57), (56, 53)], [2, 2.6, 3, 2.6, 2], [mask[0], mask[1], mask[2], mask[2]])
        c.band([(24, 55.5), (30, 57.2), (36, 58)], [0.3, 0.8, 0.3], mask[3], c.on)
    c.lock([(16, 58), (28, 63), (42, 64), (57, 59)], [3, 4.4, 4.4, 3], [mask[0], mask[1], mask[2], mask[2]], [], mask[0])
    c.band([(21, 59), (28, 60.7), (37, 61.6)], [0.3, 0.9, 0.3], mask[3], c.on)
    c.band([(26, 64.4), (36, 66), (48, 64)], [0.3, 0.8, 0.3], mask[0], c.on)
    if tier == 4:
        path, w = [(15, 57.6), (28, 62.6), (42, 63.6), (58, 58.4)], [3.4, 5, 5, 3.4]
        wrap = Lay().lock(path, w, WRAP, [], WRAP[0])
        wrap.band([(20, 58.4), (29, 60.4), (38, 61)], [0.3, 0.8, 0.3], WRAP[3], wrap.on)
        wrap.band([(24, 63.6), (35, 66), (48, 63.6)], [0.3, 0.8, 0.3], WRAP[0], wrap.on)
        wrap.band([(40, 61.6), (49, 61), (56, 58)], [0.3, 0.7, 0.3], WRAP[0], wrap.on)
        c.put(dye(wrap, WRAP, along(path, w)[1] * 8.6 + 1.3).rim())
    if tier == 3:  # 수건을 여민 별 단추
        c.put(Lay().map(39, 61, ["..e..", ".eWp.", "eWWWp", ".pWp.", "..p.."], {"e": PURPLE[4], "p": PURPLE[3], "W": WHITE}).rim())
    art.put(c.rim())
    return art


def rogue_muzzle(face: Lay, mood: str) -> None:
    """복면을 내린 주둥이: 분홍 코, 송곳니, 수염 뿌리"""
    lg = {"k": INK, "r": ROSE[2], "R": ROSE[1], "Q": ROSE[0], "v": IVORY[2], "w": WHITE, "m": RED[0], "T": ROSE[2]}
    face.map(40, 38, [".rrrrr.", "rrRRRRQ", ".RRRRQ.", "..RQQ..", "...k..."], lg)
    if mood == "smile":
        face.map(33, 43, [
            "..........k..........",
            "..........k.......kk.",
            ".k.......kkk.....kk..",
            "..kk...kk.vkkkkkkk...",
            "...kkkk.....vkwwk....",
            ".............kwk.....",
            "..............k......"], lg)
    else:
        face.map(33, 43, [
            "k.........k.........k",
            "kk......kkkkk......kk",
            ".kkkkkkkkmmmkkkkkkkk.",
            "..kwwkmmmmmmmmmkwwk..",
            "..kkwkmmmmmmmmmkwkk..",
            "...kkmmmTTTTTmmmkk...",
            "....kmmTTTTTTTmmk....",
            ".....kkTTTTTTTkk.....",
            ".......kkkkkkk......."], lg)
    face.dots([(33, 41), (36, 42), (34, 44), (51, 41), (54, 42), (52, 44)], FUR[4])


def rogue_mask(mask: list[str]) -> Lay:
    k = Lay()
    k.blob([(19.5, 41), (26, 42.3), (33, 41.5), (39, 38), (43, 36.8), (47, 38), (52, 41.5), (59, 40.5), (59, 47), (54.5, 54), (46, 59), (36, 59), (25.5, 54.5), (19.5, 48)], mask[1])
    k.inn([(16, 41), (25, 42), (33, 41.5), (39, 38), (43, 36.8), (42, 42), (36, 48), (28, 51), (17, 48)], mask[2])
    k.inn([(54, 38), (64, 38), (64, 48), (48, 61), (40, 60), (50, 52)], mask[0])
    k.band([(37, 40.5), (42, 38.5), (45, 39.5)], [0.5, 1, 0.5], mask[3], k.on)
    k.band([(20, 45), (29, 46), (38, 45)], [0.4, 0.7, 0.3], mask[1], k.on)
    k.band([(23, 50), (33, 50), (42, 46)], [0.4, 0.8, 0.3], mask[1], k.on)
    k.band([(32, 56), (41, 53), (50, 47)], [0.4, 0.8, 0.3], mask[0], k.on)
    return k.rim()


def rogue_hood(hood: list[str], mood: str) -> Lay:
    """머리통, 귀, 이마 띠 순서로 얹는다"""
    top = Lay()
    top.blob([(15.5, 21, 1), (18, 15.5), (25, 10.5), (38, 8), (50, 10), (57.5, 15.5), (61, 21, 1)], hood[1])
    top.inn([(13, 30), (14, 20), (20, 12), (33, 7), (39, 8.5), (28, 13), (21, 19), (18, 30)], hood[2])
    top.inn([(26, 14), (32, 10), (38, 8.5), (34, 13), (30, 18), (26, 18)], hood[3])
    top.inn([(51, 8), (64, 20), (64, 32), (58, 28), (57, 18)], hood[0])
    for pts in ([(45, 8.5), (39, 12), (35, 18)], [(50, 10), (45, 14), (42, 19)]):
        top.band(pts, [0.4, 0.9, 0.4], hood[0], top.on)
    top.rim()
    near, far, inner = ROG_EARS[mood]
    top.put(rogue_ear(near, inner, hood, False)).put(rogue_ear(far, inner, hood, True))
    h = Lay()
    h.blob([(14, 18.4, 1), (28, 20.4), (38, 20.8), (48, 20.4), (62.5, 18, 1), (63, 24), (62.5, 30.5, 1), (58, 25.4), (50, 24), (41, 24.2), (30, 24), (20, 25.4),
            (14, 30.5, 1), (13.4, 24)], hood[1])
    h.inn([(12, 17), (24, 18), (21, 26), (12, 32)], hood[2])
    h.band([(14, 19.4), (28, 21.2), (42, 21.4)], [0.5, 0.8, 0.3], hood[3], h.on)
    h.band([(48, 23.6), (64, 21)], [1, 1.6], hood[0], h.on)
    return top.put(h.rim())


def whiskers(f: Lay, mood: str) -> None:
    """콧수염. 기분에 따라 끝이 들리거나 처진다. 복면을 쓰면 끝만 비어져 나온다"""
    lift = {"smile": -1, "laugh": -2, "surprise": -2, "sad": 2, "angry": -1}.get(mood, 0)
    for y, d in ((43, -1), (47, 2)):
        for a, b in ((27, 7), (59, 70)):
            row = y
            for x in range(a, b, 1 if b > a else -1):
                now = round(y + (d + lift) * ((x - a) / (b - a)) ** 1.5)
                # 꺾이는 곳을 이어 둬야 tidy가 토막 내지 않는다
                f.dots([(x, k) for k in range(min(row, now), max(row, now) + 1)], WHITE)
                row = now
