"""마을로 돌아온 옛 이용자 여덟. users.png/json, 48x48 세 프레임(서기, 숨쉬기, 손 흔들기)

실행: python3 tools/art/users.py
모두 동물이고 앞을 본다(도마뱀만 비스듬히).몸의 크기와 비율이 저마다 달라 윤곽만으로 갈린다.
"""
from __future__ import annotations

from collections.abc import Callable, Sequence

import numpy as np

from costumes import N, audit, piece, small
from heroes_battle import drape
from mob_kit import Art, Pt, Ramp
from pix import INK, PAL, Cv, save, sheet

WHITE = "#ffffff"
HAIR, ROCK, DIRT, PAPER, IVORY = PAL["hair"], PAL["rock"], PAL["dirt"], PAL["paper"], PAL["ivory"]
STEEL, NIGHT, BLUE, WATER, TEAL = PAL["steel"], PAL["night"], PAL["blue"], PAL["water"], PAL["teal"]
LEAF, BRASS, FIRE, LACQ, HEAL = PAL["leaf"], PAL["brass"], PAL["fire"], PAL["lacquer"], PAL["heal"]
RED, ROSE, PURPLE = PAL["red"], PAL["rose"], PAL["purple"]

IDLE, INHALE, WAVE = 0, 1, 2
FLOOR = 43  # 발바닥 외곽선 바로 위
BASE = {"K": INK, "W": WHITE, "o": ROSE[2], "m": RED[0], "t": RED[3]}


# ---------------------------------------------------------------- 공용 손질
def breathe(a: Art, f: int) -> None:
    """발을 그린 뒤에 부른다. 숨을 들이쉬면 윗몸만 한 칸 내려앉는다"""
    a.pose(off=(0, 1 if f == INHALE else 0))


def put(a: Art, cv: Cv) -> None:
    """먼저 그린 부위와 만나는 곳에만 선을 넣어 얹는다. 바깥 외곽선은 마지막에 한 번 두른다"""
    cv = cv.shift(0, round(a.off[1]))
    rim = np.array(cv.copy().outline().im)[:, :, 3] > 0
    rim &= (np.array(cv.im)[:, :, 3] == 0) & a._alpha()
    a._put(rim, np.zeros(rim.shape, int), [INK])
    a.cv.paste(cv, 0, 0)


def rows(a: Art, x: int, y: int, art: Sequence[str], lg: dict[str, str]) -> None:
    put(a, piece(art, x, y, {**BASE, **lg}, None))


def marks(a: Art, x: int, y: int, art: Sequence[str], lg: dict[str, str] | None = None) -> None:
    """이미 칠한 살 위에 눈코입을 찍는다"""
    a.grid(x, y, art, {**BASE, **(lg or {})})


def robe(a: Art, edges: Sequence[tuple[float, float, float]], ramp: Ramp, folds: Sequence[tuple[float, float]] = ()) -> None:
    put(a, small(drape(edges, ramp, folds), None))


def stencil(a: Art) -> Art:
    """같은 자세의 빈 캔버스. 모양만 미리 떠 볼 때 쓴다"""
    return Art(N, N).pose(off=a.off)


def smooth(m: np.ndarray) -> np.ndarray:
    """타원 끝에 혼자 튀어나온 점은 도형 반올림의 흔적이라 뺀다"""
    p = np.pad(m, 1).astype(int)
    return m & (p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:] > 1)


def part(a: Art, pts: Sequence[Pt], radii: Sequence[float], ramp: Ramp, bias: float = 0) -> np.ndarray:
    shape = smooth(stencil(a).limb(pts, radii, ramp))
    return a.limb(pts, radii, ramp, sep=INK, full=True, bias=bias, clip=shape)


def ball(a: Art, x: float, y: float, rx: float, ry: float, ramp: Ramp, bias: float = 0) -> np.ndarray:
    shape = smooth(stencil(a).ell(x, y, rx, ry, ramp))
    return a.ell(x, y, rx, ry, ramp, sep=INK, full=True, bias=bias, clip=shape)


def done(a: Art, *loose: Cv) -> Cv:
    """loose는 외곽선이 두꺼워지면 안 되는 가는 물건"""
    a.cv.im.paste((0, 0, 0, 0), (0, FLOOR + 1, N, N))
    out = a.cv.outline()
    for cv in loose:
        out.paste(cv, 0, 0)
    return out


# ---------------------------------------------------------------- 돌주먹: 고릴라
GOR = [NIGHT[1], STEEL[0], STEEL[1], STEEL[2]]
GOR_SKIN = ROCK[2:]


def user_stonefist(f: int) -> Cv:
    """풀빛 갑옷의 덩치. 어깨가 머리보다 넓고 주먹이 무릎까지 온다"""
    a = Art(N, N)
    for x in (17, 31):
        part(a, [(x, 34), (x, 40)], [4.6, 4.2], [ROCK[0], ROCK[1], ROCK[2]])
        ball(a, x, 41.4, 5.2, 2.6, HAIR)
    breathe(a, f)
    m = ball(a, 24, 27.5, 13, 10.5, LEAF[:4])
    for y in (27, 31):
        a.line([(11, y - 1), (17, y + 1), (31, y + 1), (37, y - 1)], LEAF[0], m)
    part(a, [(13, 33.5), (24, 35.5), (35, 33.5)], [1.5, 1.7, 1.5], BRASS[:3])
    ball(a, 24, 35.5, 2.4, 2.2, BRASS[1:])
    stone_arm(a, [(10.5, 22), (7.5, 28), (8.5, 34)], (8.5, 36.5), False)
    if f == WAVE:
        stone_arm(a, [(37, 22), (42, 19), (41, 13)], (41, 9), True)
    else:
        stone_arm(a, [(37.5, 22), (40.5, 28), (39.5, 34)], (39.5, 36.5), False)
    ball(a, 24, 8, 5.5, 4.5, GOR)
    ball(a, 24, 14.5, 9.6, 8.5, GOR)
    a.ell(24, 8, 4.6, 4, GOR)
    rows(a, 32, 8, ["ii..", "jjii", ".iji", ".ij.", ".i.."], {"i": RED[1], "j": RED[2]})
    marks(a, 15, 8, [".jjjjjjjjjjjjjji..", "jjtjjjjjjjjjjiiii."], {"j": RED[2], "i": RED[1]})
    a.ell(20.5, 14.5, 4.6, 3.8, GOR_SKIN, bias=0.25)
    a.ell(27.5, 14.5, 4.6, 3.8, GOR_SKIN, bias=0.05)
    a.ell(24, 18.6, 7, 4.4, GOR_SKIN, bias=0.25)
    if f == WAVE:
        marks(a, 17, 11, ["dddd......dddd", "..............", "..KK......KK..", ".K..K....K..K.", "......KK......", "..............", ".KWWWWWWWWWWK.", "..KmmttttmmK..", "...KKKKKKKK..."], {"d": GOR[0]})
    else:
        marks(a, 17, 11, ["KKK........KKK", ".KKKK....KKKK.", "..WKK....KKW..", "..WKK....KKW..", "..............", "......KK......", ".....K..K.....", "..............", "..K.......KK..", "...KKKKKKKWK.."])
    return done(a)


def stone_arm(a: Art, pts: Sequence[Pt], hand: Pt, up: bool) -> None:
    part(a, pts, [5.4, 4.8, 3.8], GOR)
    ball(a, pts[0][0], pts[0][1] - 1, 5.8, 4.4, [ROCK[0], ROCK[1], ROCK[3], ROCK[5]])
    x, y = hand
    if up:
        rows(a, 37, 3, [".cc.cc.b.", "ccbccbbb.", "ccbccbbab", "bbsssabbb", "bsttsssab", "bssssssa.", ".bssssaa.", "..bbbaa.."],
             {"a": GOR[1], "b": GOR[2], "c": GOR[3], "s": GOR_SKIN[2], "t": GOR_SKIN[3]})
    else:
        ball(a, x, y, 4.8, 4.2, GOR, 0.1)
    # 주먹에 감은 흰 천
    wrap = y + 5 if up else y - 4
    part(a, [(x - 3, wrap), (x + 3, wrap)], [1.5, 1.5], IVORY[1:])


# ---------------------------------------------------------------- 콩나물국밥: 병아리
DOWN = [BRASS[1], BRASS[2], BRASS[3], FIRE[4]]
BEAK = [FIRE[1], FIRE[2], FIRE[3]]


def user_sprout(f: int) -> Cv:
    """머리에 싹이 난 솜뭉치. 뚝배기가 몸의 절반이다"""
    a = Art(N, N)
    for x in (19, 27):
        marks(a, x - 1, 40, ["..y..", "..y..", "yyyyy", "z.z.z"], {"y": FIRE[2], "z": FIRE[1]})
    breathe(a, f)
    ball(a, 24, 34, 9.5, 7, [DIRT[0], DIRT[1], DIRT[2], DIRT[3]])
    a.ell(24, 35, 4.6, 6, DOWN)
    if f == WAVE:
        part(a, [(33, 32), (38, 29), (40, 25)], [2.8, 2.8, 1.6], DOWN)
    else:
        part(a, [(33, 32), (35.5, 36)], [2.6, 2], DOWN)
    ball(a, 24, 22, 11.5, 9.8, DOWN)
    rows(a, 18, 30, [".cccbbbbba..", "ccbbbbbbbbaa", ".aabbbbbaa.."], dict(zip("abc", LEAF[1:4])))
    rows(a, 20, 4, ["ll.....", "Lll..ll", ".Lllll.", "..dw...", "...w...", "...w...", "...w..."], {"l": LEAF[4], "L": LEAF[3], "d": LEAF[2], "w": IVORY[3]})
    if f == WAVE:
        marks(a, 16, 19, ["..KK........KK..", ".K..K......K..K.", "......yYYz......", "oo...yYYYYz...oo", "oo...zmmmmz...oo", "......zttz......"], {"y": BEAK[1], "Y": BEAK[2], "z": BEAK[0]})
    else:
        marks(a, 16, 18, [".KKK........KKK.", ".WKK........WKK.", ".KKK........KKK.", ".KKK..yYYz..KKK.", "oo...yYYYYz...oo", "oo....zyyz....oo"], {"y": BEAK[1], "Y": BEAK[2], "z": BEAK[0]})
    rows(a, 9, 32, ["ccgcggcc", "abbbbbba", "bbbbbbaa", ".bbbbaa."], {"c": PAPER[2], "g": LEAF[4], "a": ROCK[1], "b": ROCK[2]})
    part(a, [(18, 34), (15, 36)], [2.2, 1.9], DOWN)
    steam = [".w..w.", "w..w..", ".w..w."] if f != INHALE else ["w..w..", ".w..w.", "w..w.."]
    return done(a, Cv(N, N).grid(8, 27+ int(a.off[1]), steam, {"w": IVORY[3]}))


# ---------------------------------------------------------------- 맨발의검객: 원숭이
APE = [DIRT[0], DIRT[1], DIRT[2], DIRT[3]]
MASK = [PAPER[0], PAPER[1], PAPER[2], PAPER[3]]
GOWN = [NIGHT[2], NIGHT[3], STEEL[2], STEEL[3]]


def user_barefoot(f: int) -> Cv:
    """해진 도포에 맨발. 꼬리가 물음표로 섰다"""
    a = Art(N, N)
    part(a, [(20, 36), (12, 40), (6, 37), (5, 31), (8, 27), (11, 29)], [1.6, 1.8, 1.7, 1.6, 1.5, 1.2], APE)
    for x, s in ((20, -1), (28, 1)):
        part(a, [(x, 34), (x, 40)], [2.4, 2.1], APE)
        ball(a, x + s * 2, 41.6, 4.7, 2.4, MASK)
        a.px([(x + s * 2 + i, 43) for i in (-2, 0, 2)], DIRT[1])
    breathe(a, f)
    rows(a, 5, 17,["ab.....", "bcC....", "..CcC..", "...cCcb", "....bba", "....baa"], {"a": STEEL[1], "b": STEEL[3], "c": BLUE[1], "C": BLUE[2]})
    robe(a, [(23, 18, 30), (30, 17, 31), (37, 14, 34)], GOWN, [(0.3, 0.4), (0.62, 0.3), (0.85, 0.5)])
    y = 36 + int(a.off[1])  # 해진 자락
    a.cv.dots([(x, y + 3) for x in range(13, 36) if x % 5 != 1] + [(x, y + 2) for x in range(13, 36) if x % 5 in (3, 4)] + [(19, y + 1), (29, y + 1)], None)
    part(a, [(17, 31), (24, 32), (31, 31)], [1.2, 1.2, 1.2], DIRT[1:4])
    part(a, [(17, 25), (13.5, 30)], [3.2, 3.2], GOWN)
    ball(a, 13, 33.5, 2.3, 2.1, APE)
    if f == WAVE:
        part(a, [(31, 25), (36, 22), (38, 18)], [3.2, 3.2, 3], GOWN)
        rows(a, 36, 10, ["p.p.p", "ppppp", "pqqqp", ".pqp."], {"p": APE[2], "q": MASK[2]})
    else:
        part(a, [(31, 25), (34.5, 30)], [3.2, 3.2], GOWN)
        ball(a, 35, 33.5, 2.3, 2.1, APE)
    for x in (13.5, 34.5):
        ball(a, x, 16.5, 3.6, 3.8, APE)
        a.ell(x, 16.8, 2, 2.3, MASK[:3])
    ball(a, 24, 15, 10, 9.2, APE)
    marks(a, 18, 2, ["....g...g...", "..g.gg.gg.g.", "..ggGg.gfgf.", ".gGGGggggff.", "gGGGgggggfff"], {"f": APE[1], "g": APE[2], "G": APE[3]})
    a.ell(20.2, 14.8, 4.3, 4.4, MASK, bias=0.3)
    a.ell(27.8, 14.8, 4.3, 4.4, MASK, bias=0.1)
    a.ell(24, 19.4, 6.2, 4.4, MASK, bias=0.25)
    if f == WAVE:
        marks(a, 17, 13, ["..KK......KK..", ".K..K....K..K.", "..............", "......nn......", "oo..........oo", "..KKKKKKKKKK..", "...KWWWWWWK...", "....KmttmK...."], {"n": DIRT[0]})
    else:
        marks(a, 17, 11, [".eeee.........", "..........eeee", "..WK......WK..", "..KK......KK..", "..KK......KK..", "......nn......", "oo..........oo", "..............", "....K...KK....", ".....KKK......"], {"n": DIRT[0], "e": APE[0]})
    return done(a)


# ---------------------------------------------------------------- 할머니옆자리: 양과 새끼 양
WOOL = [IVORY[1], IVORY[2], IVORY[3], WHITE]
EWE = [ROCK[3], ROCK[4], ROCK[5], IVORY[2]]
HORN = [DIRT[2], DIRT[4], DIRT[5]]


def wool(a: Art, x: float, y: float, puffs: Sequence[tuple[float, float, float]]) -> None:
    """곱슬 털. 먼저 한 덩어리로 윤곽을 잡고 그 안에 말린 자국을 넣는다"""
    for dx, dy, r in puffs:
        ball(a, x + dx, y + dy, r, r, WOOL[:1])
    for dx, dy, r in puffs:
        a.ell(x + dx, y + dy, r, r, WOOL[:3], bias=0.15)


def user_granny(f: int) -> Cv:
    """지팡이 짚은 할머니 양과 색동저고리 손자"""
    a = Art(N, N)
    for x in (12, 18):
        ball(a, x, 42, 2.6, 1.8, HAIR[:3])
    for x in (33, 39):
        ball(a, x, 42, 2.4, 1.8, HAIR[:3])
    breathe(a, f)
    robe(a, [(31, 10, 21), (39, 7, 23)], [IVORY[0], IVORY[1], IVORY[2], IVORY[3]], [(0.3, 0.2), (0.6, 0.1), (0.82, 0.3)])
    robe(a, [(25, 10, 20), (30, 6, 24), (33, 7, 23)], PURPLE[1:], [(0.5, 0)])
    marks(a, 7, 34, ["u.u.u.u.u.u.u.u.u"], {"u": PURPLE[3]})
    wool(a, 15, 16, [(-6.5, 6, 3.4), (6.5, 6, 3.4), (-8.3, 0.5, 3.4), (8.3, 0.5, 3.4), (-6, -5, 3.8), (6, -5, 3.8), (0, -8, 4.4)])
    a.ell(15, 17, 6.5, 8, WOOL[:3], bias=0.15)
    ball(a, 15, 18.5, 5.8, 6.4, EWE, 0.15)
    wool(a, 15, 11, [(-3.6, 1.2, 2.3), (3.6, 1.2, 2.3), (0, 0.6, 2.7)])
    curl = ["..HHh.", ".Hhddh", "Hhd.dh", "Hh.Hhd", "hh.dd.", ".hd..."]
    lg = dict(zip("dhH", HORN))
    rows(a, 3, 11, curl, lg)
    rows(a, 21, 11, [r[::-1] for r in curl], lg)
    marks(a, 9, 17, ["..KK.....KK..", ".K..K...K..K.", ".............", ".oo.pKKKp.oo.", ".....pKp.....", "....K.K.K....", ".....K.K....."], {"p": EWE[1]})
    # 손자
    boy = [(-4, 3, 2.6), (4, 3, 2.6), (-4, -1, 2.8), (4, -1, 2.8), (0, -3.5, 3.4)]
    part(a, [(33.5, 38), (33.5, 40)], [2, 1.8], BLUE[1:4])
    part(a, [(38.5, 38), (38.5, 40)], [2, 1.8], BLUE[1:4])
    ball(a, 36, 35.5, 5.2, 4.2, BRASS)
    marks(a, 33, 32, ["r...r", ".r.r.", "..r..", "..rr."], {"r": RED[2]})
    stripes = {"r": RED[2], "w": IVORY[3], "g": LEAF[3], "h": EWE[2]}
    rows(a, 29, 33, [".rr", "www", "ggg", "hh."], stripes)
    if f != WAVE:
        rows(a, 40, 33, ["rr.", "www", "ggg", ".hh"], stripes)
    wool(a, 36, 25, boy)
    ball(a, 36, 26.5, 4.6, 4.4, EWE, 0.3)
    if f == WAVE:
        rows(a, 40, 27, ["...h.h", "...hhh", "...ggg", "..www.", ".rrr..", "rrr..."], stripes)
        marks(a, 32, 25, [".K.....K.", "K.K...K.K", "oo..K..oo", "..K...K..", "...KtK..."])
    else:
        marks(a, 32, 25,[".WK...KW.", ".KK...KK.", ".........", "oo..K..oo", "...K.K..."])
    cane = Cv(N, N).rect(3, 30, 2, 14, DIRT[3]).rect(4, 30, 1, 14, DIRT[1]).rect(2, 28, 5, 2, DIRT[4])
    put(a, cane)
    ball(a, 5, 32.5, 2, 1.8, EWE)
    return done(a)


# ---------------------------------------------------------------- 수능끝났다: 펭귄
COAT = [NIGHT[0], NIGHT[1], NIGHT[2], NIGHT[3]]
SNOW = [IVORY[1], IVORY[2], IVORY[3], WHITE]


def user_student(f: int) -> Cv:
    """등은 교복, 배는 셔츠. 동그란 안경에 책가방을 멨다"""
    a = Art(N, N)
    for x in (18.5, 29.5):
        ball(a, x, 42, 4.6, 1.9, BEAK)
    breathe(a, f)
    ball(a, 24, 27.5, 16, 8.5, LACQ[1:])
    ball(a, 24, 31, 11.5, 11.5, COAT, 0.1)
    a.ell(24, 33, 8, 9.5, SNOW, bias=0.1)
    for x, c in ((17, LACQ[4]), (18, LACQ[2]), (29, LACQ[4]), (30, LACQ[2])):
        a.line([(x, 24), (x, 33)], c)
    ball(a, 24, 16, 10.8, 9.8, COAT, 0.1)
    a.ell(19.8, 17.5, 5, 5.5, SNOW, bias=0.2)
    a.ell(28.2, 17.5, 5, 5.5, SNOW, bias=0.1)
    a.ell(24, 21, 6, 3.8, SNOW, bias=0.1)
    marks(a, 15, 14, ["..sss.....sss...", ".s...s...s...s..", ".s...sssss...s..", ".s...s...s...s..", "..sss.....sss..."], {"s": STEEL[2]})
    if f == WAVE:
        marks(a, 17, 15, [".K.......K..", "K.K.....K.K."])
    else:
        marks(a, 17, 15, [".WK.....WK..", ".KK.....KK.."])
    marks(a, 21, 18, [".yYYz.", "yYYYYz", ".zmmz." if f == WAVE else ".zyyz."], {"y": BEAK[1], "Y": BEAK[2], "z": BEAK[0]})
    rows(a, 20, 25, ["ab...ab", "bbacabb", ".b.c.b.", "..ab...", "..ab..."], {"a": ROSE[2], "b": ROSE[1], "c": ROSE[0]})
    part(a, [(14, 26), (11.5, 32), (12, 36)], [2.6, 2.4, 1.6], COAT)
    rows(a, 9, 30, ["BBBBBBB", "BmmmmmB", "BwwwwmB", "BmwwmmB", "BmmmmmB", "BBBBBBB"], {"B": TEAL[1], "m": TEAL[2], "w": IVORY[3]})
    part(a, [(10, 35), (13, 35)], [1.4, 1.2], COAT[1:])
    if f == WAVE:
        part(a, [(34, 27), (39, 22), (41, 15)], [3, 2.8, 1.6], COAT)
    else:
        part(a, [(34, 26), (36.5, 32), (37.5, 36)], [2.8, 2.6, 1.4], COAT)
    return done(a)


# ---------------------------------------------------------------- 낚시되나요: 수달
OTTER = [DIRT[0], DIRT[1], DIRT[2], DIRT[3]]
CREAM = [PAPER[0], PAPER[1], PAPER[2], PAPER[3]]


def user_fisher(f: int) -> Cv:
    """몸통이 길고 다리가 짧다. 밀짚모자에 짧은 도롱이"""
    a = Art(N, N)
    part(a, [(27, 38), (35, 41), (42, 39.5)], [3.6, 2.8, 1.4], OTTER)
    for x in (20, 28):
        part(a, [(x, 38), (x, 40)], [3.4, 3], WATER[1:4])
        ball(a, x, 42, 3.8, 1.8, OTTER)
    breathe(a, f)
    part(a, [(24, 24), (24, 34)], [6.2, 7], OTTER)
    a.limb([(24, 26), (24, 35)], [3.6, 4.2], CREAM)
    robe(a, [(36, 17, 31), (39, 16, 32)],[WATER[1], WATER[2], WATER[2], WATER[3]], [(0.5, 0.3)])
    pg = dict(zip("abcd", PAPER)) | {"x": DIRT[2], "y": DIRT[3]}
    part(a, [(30.5, 25), (36, 22), (39, 16)] if f == WAVE else [(30.5, 25), (32.5, 32)], [2.6, 2.3, 2.2] if f == WAVE else [2.6, 2.2], OTTER)
    if f == WAVE:
        a.grid(38, 15, ["pp.", "ppp", ".p."], {"p": CREAM[1]})
    part(a, [(17, 25), (12, 29)], [2.6, 2.2], OTTER)
    rows(a, 15, 21, ["....cdcdccbcbb....", "..cdcdcdccbcbbab..", ".cdcdccdccbcbcbab.", "cdcdccdcdccbcbbaba", "cd.cdc.dcc.bcb.aba", "c...d...c...b...a."], pg)
    for x in (15.8, 32.2):
        ball(a, x, 13.5, 2.3, 2.3, OTTER)
    ball(a, 24, 14.8, 8.4, 7.6, OTTER)
    a.ell(24, 18.6, 6.2, 4, CREAM, bias=0.2)
    if f == WAVE:
        marks(a, 16, 13, ["..KK.......KK...", ".K..K.....K..K..", ".......KKK......", ".......KKK......", "ww......K.....ww", "....K...K...K...", ".....KKmmmKK....", ".......mtm......"], {"w": IVORY[3]})
    else:
        marks(a, 16, 13, ["...WK.....KW....", "...KK.....KK....", "...KK..K..KK....", ".......KKK......", "ww.....KKK....ww", "........K.......", "....K...K...K...", ".....KKK.KKK...."], {"w": IVORY[3]})
    rows(a, 13, 2, [
        ".......dddccb.........",
        "......ddcdccbb........",
        "......dcdcccbba.......",
        "......dcdccbcba.......",
        "......vvvvvvvuu.......",
        "...dddvvvvvvvuubbb....",
        ".dddcdcdcccccbcbbbaa..",
        "dcdcdcdccccbcbcbbbabaa",
        "xyxyxyxyxyxyxyxyxyxyxy",
    ], pg | {"v": WATER[3], "u": WATER[2]})
    d, sag = int(a.off[1]), int(f == WAVE)
    rod = Cv(N, N).line([(13, 43), (6, 4 + d)], DIRT[4]).line([(13, 43), (10, 28)], DIRT[2])
    under = Cv(N, N).line([(6, 5 + d), (3, 16 + d + sag)], IVORY[2])
    fish = piece(["..c.", ".cbb", ".wbb", "wwbb", "wwbb", ".wb.", ".bb.", "b..b"], 1, 17 + d + sag, {"c": STEEL[1], "b": STEEL[2], "w": STEEL[4]})
    put(a, rod)
    ball(a, 11, 29.5, 2.2, 2, OTTER)
    return done(a, under, fish)


# ---------------------------------------------------------------- 버들골이장: 하마
HIPPO = [IVORY[0], ROCK[4], IVORY[1], ROCK[5]]
SKY = [BLUE[2], BLUE[3], BLUE[4], STEEL[4]]


def user_headman(f: int) -> Cv:
    """갓이 작아 보이는 큰 머리와 넉넉한 하늘빛 도포"""
    a = Art(N, N)
    for x in (18, 30):
        ball(a, x, 41.8, 5, 2.2, HAIR[:3])
    breathe(a, f)
    ball(a, 24, 31, 15, 10, SKY)
    part(a, [(10, 31), (24, 34), (38, 31)], [1.3, 1.5, 1.3], BLUE[0:3])
    rows(a, 22, 33, ["aab.", "aab.", ".aab", ".aab", "..ab"], {"a": BLUE[2], "b": BLUE[1]})
    if f == WAVE:
        part(a, [(36, 27), (41, 23), (42, 18)], [4.4, 4, 3.6], SKY)
        ball(a, 42, 13, 3.2, 3, HIPPO)
    else:
        part(a, [(37, 27), (41, 33)], [4.4, 4.2], SKY)
        ball(a, 41.5, 37, 2.8, 2.2, HIPPO)
    part(a, [(11, 28), (8, 32)], [4.2, 4], SKY[:3])
    for x in (12, 36):
        ball(a, x, 12, 2.6, 2.6, HIPPO)
        a.ell(x, 12.4, 1.3, 1.4, ROSE[1:])
    ball(a, 24, 15, 10.6, 8.4, HIPPO, 0.15)
    ball(a, 24, 22.8, 13, 6.6, HIPPO, 0.1)
    if f == WAVE:
        marks(a, 12, 12, [
            ".....KK.........KK.....",
            "....K..K.......K..K....",
            ".......................",
            ".......................",
            ".......................",
            ".......................",
            "......KK.......KK......",
            "...........e...........",
            ".......eeee.eeee.......",
            "..oo.ee.........ee.oo..",
            "...KKKKKKKKKKKKKKKKK...",
            "...KmmWWmmmmmmmWWmmK...",
            "....KmWWttttttWWtmK....",
            ".....KKKKKKKKKKKKK.....",
        ], {"e": HAIR[0]})
    else:
        marks(a, 12, 11, [
            ".....WK.........WK.....",
            ".....KK.........KK.....",
            ".....KK.........KK.....",
            ".......................",
            ".......................",
            ".......................",
            ".......................",
            ".......................",
            "......KK.......KK......",
            "...........e...........",
            ".......eeee.eeee.......",
            "..oo.ee.........ee.oo..",
            "..K....WW.....WW....K..",
            "...K...WW.....WW...K...",
            "....KKKKKKKKKKKKKKK....",
        ], {"e": HAIR[0]})
    rows(a, 11, 1, [
        ".........cccbbbb..........",
        ".........bcbbbba..........",
        "........bcbbbbbba.........",
        "........bcbbbbbba.........",
        "........jjjjjjjii.........",
        ".....bbbbbbbbbbbbbbbaa....",
        ".bcccccbbbbbbbbbbbbbbaaaa.",
        "bbaaaaaaaaaaaaaaaaaaaaaaaa",
    ],{"a": HAIR[0], "b": HAIR[1], "c": HAIR[3], "j": RED[2], "i": RED[1]})
    rows(a, 2, 23, ["..RRrr...", ".Rrrrrbb.", "Rrrrrbbbb", "yyrrbbbbn", "yyyyybbnn", ".yyyyybn.", "..yyyyy..", "....c....", "....c...."], {"R": RED[3], "r": RED[2], "b": BLUE[3], "n": BLUE[2], "y": BRASS[3], "c": DIRT[2]})
    ball(a, 7, 34, 2.8, 2.3, HIPPO)
    return done(a)


# ---------------------------------------------------------------- 추위많이탐: 도마뱀
GECKO = [HEAL[0], HEAL[1], HEAL[2]]
# 조각이불의 천 네 가지
PATCH: list[Ramp] = [RED[:3], [ROSE[0], ROSE[1], ROSE[2]], [BRASS[0], BRASS[1], BRASS[2]], [TEAL[0], TEAL[1], TEAL[2]]]


def user_shiver(f: int) -> Cv:
    """조각이불을 머리끝까지 뒤집어쓰고 얼굴과 꼬리만 나왔다"""
    a = Art(N, N)
    tail = [(30, 39), (38, 41), (43.5, 37), (43, 31), (39, 30)]
    shape = part(a, tail, [3.4, 2.8, 2.2, 1.7, 1], GECKO)
    a.limb(tail, [3.4, 2.8, 2.2, 1.7, 1], GECKO, clip=shape, bands=([HEAL[0], LEAF[1], HEAL[0]], 9, 0.4))
    for x in (18, 28):
        rows(a, x - 3, 41, [".ggggg.", "ggggggg", "g.gg.gg"], {"g": GECKO[2]})
    breathe(a, f)
    pts, radii = [(25, 14), (24.5, 25), (24, 33)], [10, 10.8, 13]
    shape = smooth(stencil(a).limb(pts, radii, PATCH[0])) & (a.yy < 41 + a.off[1])
    m = a.limb(pts, radii, PATCH[0], sep=INK, full=True, clip=shape)
    y0 = a.yy - a.off[1]
    kind = (np.floor((a.xx + y0) / 7) + 2 * np.floor((a.xx - y0) / 7)).astype(int) % len(PATCH)
    for k, ramp in enumerate(PATCH):
        a.limb(pts, radii, ramp, clip=m & (kind == k))
    if f == WAVE:
        part(a, [(33, 30), (39, 26), (40, 19)], [2.6, 2.3, 1.9], GECKO)
        rows(a, 36, 11, ["g..g..g", "gg.g.gg", ".ggggg.", "..ghg..", "..ggg.."], {"g": HEAL[2], "h": HEAL[3]})
    ball(a, 23, 15.5, 9, 8.6, IVORY[1:])
    # 주둥이가 왼쪽 아래로 나온다. 정면으로 그리면 개구리로 보인다
    part(a, [(26, 18.5), (16, 21)], [5.4, 2.6], [HEAL[2], HEAL[3]])
    ball(a, 25, 14.5, 7, 6.2, GECKO, 0.1)
    part(a, [(18, 13), (18, 14)], [2.4, 2.4], GECKO, 0.2)
    a.limb([(22, 15.5), (15, 18.5)], [5, 2.8], GECKO[1:], bias=0.1)
    a.stamp(23, 10, [(0, 0), (1, 1), (3, 0), (5, 3), (7, 6), (6, 8)], HEAL[0])
    if f == WAVE:
        marks(a, 11, 11, ["..............KK...", "......KK.....K..K..", ".....K..K..........", "...................", "...................", "..K................", ".................oo", "................Koo", ".KKKKKKKKKKKKKKKK..", "...KmmttttmmK......", "....KKKKKKKK......."])
    else:
        marks(a, 11, 10, [".............KKKK..", "............KYYKYK.", "......KKK...KYYKYK.", ".....KYKYK..KYYKYK.", ".....KYKYK...KKKK..", "...................", "..K................", ".c...............oo", ".c.............K.oo", ".K..KK..KK..KKK....", "..KKhhKKhhKKhhh...."], {"Y": BRASS[3], "c": WATER[4], "h": HEAL[3]})
    rows(a, 15, 24, [".ccccbcbbbbba..", "ccbccccbbcbbbaa", "bcccbccccbbbbaa", ".abbbbbbbbbaa.."], dict(zip("abc", RED[:3])))
    puff = Cv(N, N).grid(4, 19,[".ww..", "wwww.", ".www.", "...w."], {"w": IVORY[3]})
    return done(a, *([puff] if f == INHALE else []))


USERS: list[tuple[str, Callable[[int], Cv]]] = [
    ("stonefist", user_stonefist), ("sprout", user_sprout), ("barefoot", user_barefoot), ("granny", user_granny),
    ("student", user_student), ("fisher", user_fisher), ("headman", user_headman), ("shiver", user_shiver),
]


def main() -> None:
    im = sheet([[draw(f) for f in (IDLE, INHALE, WAVE)] for _, draw in USERS], N, N)
    audit(im, "users", N, N, 3, len(USERS), 45)
    save(im, "users.png", {name: i for i, (name, _) in enumerate(USERS)})


if __name__ == "__main__":
    main()
