"""곁 이야기의 지도 소품(말풍선, 반짝이는 물건, 도토리 더미)과 새 이웃 여덟을 그린다. 버드나무 아래의 방석도 여기에 담는다.

실행: python3 tools/art/props_tales.py [미리보기 폴더]
- 출력: public/assets/props_tales.png와 sheets/props_tales.json
- 소품은 그림 맨 아랫줄이 칸의 바닥이라, 이웃은 발바닥 외곽선 아래를 잘라 낸다
- 미리보기 폴더를 주면 바닥색마다 올린 확대 그림을 그곳에 저장
"""
from __future__ import annotations

import sys
from collections.abc import Sequence
from pathlib import Path

import numpy as np
from PIL import Image

from costumes import N
from den_moonmill import cushion
from icons_tales import acorn
from mob_kit import Art, Pt, Ramp
from mobs_eerie import egg
from pix import INK, PAL, Cv, atlas, preview, rgba, save
from users import ball, done, marks, part, robe, rows, stencil
from world import alpha, check, clipped, ink, lay, mesh

HAIR, ROCK, DIRT, PAPER, IV = PAL["hair"], PAL["rock"], PAL["dirt"], PAL["paper"], PAL["ivory"]
STEEL, BLUE, TEAL, LEAF, BRASS = PAL["steel"], PAL["blue"], PAL["teal"], PAL["leaf"], PAL["brass"]
RED, ROSE, FOX, HEAL, PURPLE = PAL["red"], PAL["rose"], PAL["fox"], PAL["heal"], PAL["purple"]
WHITE = "#ffffff"


# ---------------------------------------------------------------- 소품

BUBBLE = [
    ".kkkkkkkkkkkkkk.",
    "k33333333333333k",
    "k33333333333332k",
    "k33333333333332k",
    "k33##33##33##32k",
    "k33##33##33##32k",
    "k33333333333332k",
    "k33333333333322k",
    "k22222222222222k",
    ".kkkkk3322kkkkk.",
    ".....k322k......",
    "......k2k.......",
    ".......k........",
]


def tale(i: int) -> Cv:
    """머리 위에 뜨는 말풍선. 둘째 장은 한 칸 떠오른다"""
    return Cv(18, 16).grid(1, 2 - i, BUBBLE, {"k": INK, "#": INK, "3": PAPER[3], "2": PAPER[1]})


def spark(cv: Cv, x: int, y: int, n: int) -> None:
    """네 갈래 반짝임. n은 팔 길이"""
    for k in range(1, n + 1):
        cv.dots([(x - k, y), (x + k, y), (x, y - k), (x, y + k)], WHITE if k < n else BRASS[3])
    if n > 2:
        cv.dots([(x - 1, y - 1), (x + 1, y - 1), (x - 1, y + 1), (x + 1, y + 1)], BRASS[3])
    cv.px(x, y, WHITE)


def glint(i: int) -> Cv:
    """땅에 반쯤 묻힌 쇠붙이. 무엇인지는 파 보아야 안다"""
    cv = Cv(26, 20)
    x, y = mesh(26, 20)
    # 파헤쳐진 흙과 구덩이
    lumps = ((12.5, 15, 9.5, 3.8), (5, 14.6, 3.9, 3), (20.4, 15, 4, 3.4), (8, 12.4, 3.6, 2.4), (22, 13, 2, 1.8))
    heap = np.any([np.hypot((x - u) / p, (y - v) / q) < 1 for u, v, p, q in lumps], axis=0)
    lay(cv, 2 + (y < 13) * 1.0 + ((x < 9) & (y < 14)) * 1.0 - (y > 16) * 1.0, DIRT[:5], heap)
    pit = np.hypot((x - 12.8) / 7.6, (y - 13) / 2.9) < 1
    lay(cv, (y > 13) * 1.0, [INK, DIRT[0]], pit)
    # 흙에서 비스듬히 솟은 고리와 납작한 귀퉁이
    a = Art(26, 20)
    a.limb([(7, 15), (6, 10), (9, 6), (13, 7), (13.6, 14)], [1.25] * 5, STEEL[1:], sep=INK, full=True, bias=0.15)
    a.poly([(15, 15), (16, 10), (20, 9), (20, 15)], STEEL[2], sep=INK, full=True)
    a.line([(16, 10), (20, 9)], STEEL[4])
    a.line([(16, 11), (15, 15)], STEEL[3])
    lay(cv, x * 0, [INK], alpha(a.cv.copy().outline()) & heap)
    cv.paste(a.cv, 0, 0)
    # 앞쪽 흙이 쇠를 덮어야 묻힌 것으로 보인다
    front = heap & (y > 13.4 + 1.2 * np.cos((x - 12.5) / 2.2))
    lay(cv, 2 + ((y < 15.4)) * 1.0 - (y > 16.6) * 1.0, DIRT[:5], front)
    cv.dots([(5, 15), (6, 15), (18, 16), (19, 16), (11, 17), (12, 17)], DIRT[1])
    ink(cv)
    spark(cv, *((16, 5), (17, 5), (18, 5))[i], (1, 4, 2)[i])
    return cv


def acornpile() -> Cv:
    """산처럼 쌓은 도토리 더미. 맨 위의 하나가 반들반들하다"""
    cv = Cv(38, 32)
    # 틈으로 바닥이 비치지 않게 속을 먼저 채운다
    cv.poly([(19, 6), (4, 24), (4, 29), (33, 29), (33, 24)], DIRT[0])
    tiers: Sequence[tuple[int, Sequence[tuple[int, str, bool]]]] = (
        (1, ((16, "up", False),)),
        (7, ((12, "down", False), (19, "up", True))),
        (12, ((8, "up", False), (15, "side", True), (23, "down", True))),
        (17, ((5, "down", False), (11, "up", False), (18, "down", False), (25, "side", False))),
        (22, ((1, "side", True), (9, "down", True), (15, "up", False), (21, "side", True), (29, "up", True))),
    )
    for y, tier in tiers:
        for x, way, flip in tier:
            acorn(cv, x, y + (way == "side"), way, flip)
    cv.dots([(18, 4), (18, 5), (19, 3)], WHITE)
    spark(cv, 25, 4, 2)
    return cv


# ---------------------------------------------------------------- 새 이웃

SNOW = [IV[1], IV[2], IV[3], WHITE]


def stand(cv: Cv, foot: int) -> Cv:
    """발바닥 외곽선이 맨 아랫줄에 오게 자른다"""
    out = Cv(N, foot + 1)
    out.paste(cv.im.crop((0, 0, N, foot + 1)), 0, 0)
    return out


def oneear(i: int) -> Cv:
    """귀가 한쪽뿐인 아이. 덜 칠한 쪽에 연필 선이 남아 있다"""
    a = Art(N, N)
    grown = i == 1
    raw = [STEEL[3], IV[3], WHITE]
    pants, top = BLUE[1:5], [BRASS[1], BRASS[2], BRASS[3], PAPER[3]]
    # 둘째 장에서 새로 돋은 귀는 짧고 빛깔이 다르다
    if grown:
        part(a, [(29.6, 13), (32, 8.4), (34.6, 6)], [2.8, 3, 2], FOX)
        a.limb([(30.6, 11.4), (32.4, 8.4), (33.8, 7)], [1, 1.3, 0.8], ROSE[1:])
    part(a, [(18.6, 13), (17, 7), (17.6, 3.4)], [2.8, 3.1, 2], SNOW)
    a.limb([(18, 11), (17.2, 7), (17.6, 4.6)], [1, 1.4, 0.8], ROSE[1:])
    for x, c in ((20, pants), (28, pants if grown else raw)):
        part(a, [(x, 35), (x, 39)], [3.4, 3], c)
        ball(a, x, 42, 3.8, 1.9, SNOW)
    robe(a, [(26, 19, 29), (31, 16, 32), (35, 15, 33)], top, [(0.75, 0.4)])
    part(a, [(17, 28), (13.6, 33)], [2.8, 2.6], top)
    ball(a, 13, 35.6, 2.2, 2, SNOW)
    part(a, [(31, 28), (34.4, 33)] if not grown else [(31, 28), (36, 27), (38.4, 23.4)], [2.8, 2.6] if not grown else [2.8, 2.6, 2.4], top if grown else raw)
    ball(a, *((38.8, 21) if grown else (35, 35.6)), 2.2, 2, SNOW)
    # 깃과 고름
    marks(a, 20, 26, ["ww....ww", ".ww..ww.", "..wwww..", "...rr...", "...rrr..", "...r.r..", "...r.r.."], {"w": IV[3], "r": RED[2]})
    ball(a, 24, 19, 10.6, 8.8, SNOW, 0.05)
    if grown:
        marks(a, 16, 16, ["..KK......KK..", ".K..K....K..K.", "..............", "ooo...nn...ooo", ".oo..K..K..oo.", ".....KttK.....", "......KK......"], {"n": ROSE[1]})
    else:
        marks(a, 16, 15, ["..WK......WK..", "..KK......KK..", "..KK......KK..", "..............", "oo....nn....oo", "......KK......"], {"n": ROSE[1]})
    out = done(a)
    if not grown:
        # 먹선을 아직 입히지 않은 쪽은 연필 선 그대로다
        px = np.array(out.im)
        px[(px == rgba(INK)).all(-1) & (a.xx >= 31) & (a.yy < 41)] = rgba(STEEL[1])
        out.paste(Image.fromarray(px, "RGBA"), 0, 0)
        # 그리다 만 귀와 옷에 그은 빗금
        out.dots([(29, 9), (29, 8), (30, 6), (30, 5), (31, 3), (32, 2), (33, 2), (34, 4), (34, 5), (34, 7), (33, 9), (33, 10)], STEEL[2])
        out.dots([(29, 37), (28, 38), (27, 39), (30, 38), (29, 39), (33, 29), (32, 30), (35, 31), (34, 32), (33, 33)], STEEL[2])
    return stand(out, 44)


Shape = tuple[np.ndarray, str]


def nocolor(i: int) -> Cv:
    """먹선뿐인 새끼 범. 둘째 장은 색이 선에서 어긋나게 들었다"""
    a = Art(N, N)
    s = stencil(a)
    ell = lambda x, y, rx, ry: s.ell(x, y, rx, ry, [WHITE])
    limb = lambda pts, rr: s.limb(pts, rr, [WHITE])
    fur, coat, sash, pants = FOX[2], TEAL[2], RED[2], PURPLE[2]
    shapes: list[Shape] = [
        (limb([(30, 38), (38, 39), (41, 33), (39, 27)], [2.4, 2.4, 2.2, 1.8]), fur),
        (limb([(20, 36), (20, 40)], [3.2, 3]), pants),
        (limb([(28, 36), (28, 40)], [3.2, 3]), pants),
        (ell(20, 42, 3.8, 1.9), HAIR[1]),
        (ell(28, 42, 3.8, 1.9), HAIR[1]),
        (s.poly_mask([(19, 25), (29, 25), (32, 35), (16, 35)]), coat),
        (limb([(17, 28), (13.4, 33)], [2.7, 2.5]), coat),
        (ell(12.8, 35.6, 2.2, 2), fur),
        (limb([(31, 28), (34.6, 33)], [2.7, 2.5]), coat),
        (ell(35.2, 35.6, 2.2, 2), fur),
        # 배에 두른 띠
        (s.poly_mask([(18, 31), (30, 31), (30, 33), (18, 33)]), sash),
        (ell(15.6, 10.4, 3.8, 3.8), fur),
        (ell(32.4, 10.4, 3.8, 3.8), fur),
        (ell(24, 18.6, 11, 9), fur),
    ]
    tint = np.full((N, N), "", dtype=object)
    for m, c in shapes:
        a._sep(m, INK, True)
        a._put(m, np.zeros(m.shape, int), [WHITE])
        tint[m] = c
    tint[ell(24, 22.6, 5.2, 3.8)] = IV[3]
    for x in (15, 33):
        tint[ell(x, 22, 1.8, 1.2)] = ROSE[2]
    # 꼬리의 줄무늬
    for p, q in (((36, 36), (37, 42)), ((38, 34), (44, 36)), ((38, 30), (43, 29))):
        a.line([p, q], INK, shapes[0][0])
    marks(a, 19, 26, ["..........", "..K....K..", "...K..K...", "....KK...."])
    # 이마와 볼의 범 무늬
    marks(a, 13, 10, [
        "......................",
        "........KKKKKKK.......",
        "..........KKK.........",
        ".........KKKKK........",
        "...........K..........",
        "......................",
        "KKK................KKK",
        "KK..................KK",
        "......................",
        "KKK................KKK",
        "KK..................KK",
    ])
    if i == 0:
        marks(a, 15, 16, ["....KK.....KK....", "....KK.....KK....", "....KK.....KK....", ".................", ".......KKK.......", "........K........", "......KK.KK......"])
    else:
        marks(a, 15, 16, ["....KK.....KK....", "...K..K...K..K...", ".................", ".......KKK.......", ".....K..K..K.....", "......KKKKK......", ".......KKK......."])
    out = done(a)
    if i == 0:
        return stand(out, 44)
    px = np.array(out.im)
    moved = np.full((N, N), "", dtype=object)
    moved[1:, 2:] = tint[:-1, :-2]
    moved[44:] = ""
    line = (px == rgba(INK)).all(-1)
    for y, x in zip(*np.nonzero((moved != "") & ~line)):
        out.px(int(x), int(y), moved[y, x])
    return stand(out, 44)


COON = [ROCK[1], ROCK[2], ROCK[3], ROCK[4]]
VEST = [LEAF[1], LEAF[2], LEAF[3], LEAF[4]]
SLACK = [PURPLE[0], PURPLE[1], PURPLE[2]]


def ringtail(a: Art, pts: Sequence[Pt], rr: Sequence[float]) -> None:
    """검은 고리가 진 꼬리. 등을 보이고 섰다는 것을 먼저 알린다"""
    m = part(a, pts, rr, COON)
    a.limb(pts, rr, [HAIR[0], HAIR[1], HAIR[1]], clip=m & (((np.hypot(a.xx - pts[0][0], a.yy - pts[0][1])) % 5) > 2.6))


def backview(i: int) -> Cv:
    """뒷모습만 있던 너구리 아이. 둘째 장에서 쑥스럽게 돌아선다"""
    a = Art(N, N)
    front = i == 1
    if front:
        ringtail(a, [(30, 37), (38, 38), (42, 32), (40, 25)], [3, 4, 4, 2])
    for x in (20, 28):
        part(a, [(x, 35), (x, 39)], [3.5, 3.2], SLACK)
        ball(a, x, 42, 3.8, 1.9, HAIR[:3])
    robe(a, [(25, 18, 30), (31, 15.5, 32.5), (36, 14, 34)], VEST, [(0.5, 0.1)] if not front else [(0.8, 0.3)])
    for s in (-1, 1):
        if not front:
            part(a, [(24 + s * 7, 28), (24 + s * 10.4, 34)], [2.9, 2.6], VEST)
            ball(a, 24 + s * 11, 36.6, 2.2, 1.9, HAIR[:3])
    if front:
        # 두 손을 앞으로 모은다
        marks(a, 20, 25, ["ww....ww", ".ww..ww.", "..wwww..", "...ww..."], {"w": IV[3]})
        for s in (-1, 1):
            part(a, [(24 + s * 7.4, 28), (24 + s * 8.6, 32), (24 + s * 3.8, 33.6)], [2.8, 2.6, 2.3], VEST)
        for s in (-1, 1):
            ball(a, 24 + s * 1.8, 33.4, 2, 1.9, HAIR[:3])
    else:
        part(a, [(15.5, 31.6), (24, 32.6), (32.5, 31.6)], [1.1, 1.1, 1.1], RED[1:3])
        ringtail(a, [(24, 34), (26, 38), (33, 40), (39, 37)], [2.8, 3.8, 3.8, 2.2])
    for s in (-1, 1):
        ball(a, 24 + s * 8, 10.6, 3.6, 3.6, HAIR[:3])
        if front:
            a.ell(24 + s * 8, 11.2, 1.9, 1.9, ROSE[1:])
    ball(a, 24, 17.6, 11, 9.2, COON, 0.05)
    if front:
        for s in (-1, 1):
            a.ell(24 + s * 5.4, 18, 4, 3.2, HAIR[:2], rot=s * 24)
        a.ell(24, 22, 5, 3.8, PAPER[1:], bias=0.1)
        a.ell(24, 13, 2.4, 3.6, COON[1:], bias=0.2)
        # 눈은 옆으로 비킨다
        marks(a, 15, 16, ["..WWW.....WWW...", "..WKK.....WKK...", "..WKK.....WKK...", "................", ".oo....nnn....oo.", ".oo.....n.....oo.", ".......K..K......", "........KK......."], {"n": INK})
    else:
        # 흰 동정이 보이는 목덜미와 뒤통수의 가마
        marks(a, 19, 26, ["wwwwwwwwwww"], {"w": IV[3]})
        a.stamp(24, 14, [(0, 0), (1, 0), (2, 1), (2, 2), (1, 3), (0, 3), (-1, 3), (-2, 2), (-2, 1), (-2, 0), (-1, -1)], ROCK[1])
        marks(a, 18, 21, ["d...d...d...d", ".d.d.d.d.d.d."], {"d": ROCK[1]})
    return stand(done(a), 44)


BRUSH = {
    "smile": ["...............", "..KKK.....KKK..", ".KK.KK...KK.KK.", ".K...K...K...K.", "...............", "rr...........rr", "rr.K.......K.rr", "...KK.....KK...", "....KKKKKKK....", "......KKK......"],
    "cry": ["....K.....K....", "..KKK.....KKK..", "KKK.........KKK", "...............", "KKKKK.....KKKKK", ".KKK.......KKK.", ".bb.........bb.", ".bb...KKK...bb.", ".bb.KKKKKKK.bb.", "bbb.K.....K.bbb"],
}


def eggface(mood: str) -> Cv:
    """몹 달걀귀신의 서 있는 칸에 붓으로 얼굴만 얹는다"""
    glow = PAL["glow"][0]
    # 껍데기의 흰 빛 자리는 눈의 흰자로 보이므로 지운다
    cv = egg(0).cv.recolor({WHITE: glow})
    px = np.array(cv.im)
    shell = np.any([(px == rgba(c)).all(-1) for c in (*PAPER[1:], glow)], axis=0)
    face = Cv(N, N).grid(15, 10, BRUSH[mood], {"K": HAIR[0], "r": RED[3], "b": BLUE[2]})
    kept = np.array(face.im)
    kept[~shell] = 0
    cv.paste(Image.fromarray(kept, "RGBA"), 0, 0)
    return stand(cv, 45)


def props() -> dict[str, Cv]:
    return {
        **{f"tale{i}": tale(i) for i in range(2)}, **{f"glint{i}": glint(i) for i in range(3)}, "acornpile0": acornpile(),
        **{f"oneear{i}": oneear(i) for i in range(2)}, **{f"nocolor{i}": nocolor(i) for i in range(2)}, **{f"backview{i}": backview(i) for i in range(2)},
        "eggsmile0": eggface("smile"), "eggcry0": eggface("cry"), "cushion": cushion(),
    }


FLOORS = ("#2c2420", "#4c5c2c", "#d8c090")


def main() -> None:
    ps = props()
    for n, c in ps.items():
        ys = np.nonzero(alpha(c).any(1))[0]
        if len(ys) == 0 or c.h - 1 - ys[-1] > 2:
            raise ValueError(f"소품 {n}: 비었거나 아래 여백이 2px 초과")
        if clipped(c):
            raise ValueError(f"소품 {n}: 캔버스 끝에서 잘림")
    im, pos = atlas(ps, width=196, pad=1)
    check(im, "props_tales")
    if len(sys.argv) > 1:
        for bg in FLOORS:
            preview(im, Path(sys.argv[1]) / f"props_tales_{bg[1:]}.png", 8, bg=bg)
    save(im, "props_tales.png", pos)


if __name__ == "__main__":
    main()
