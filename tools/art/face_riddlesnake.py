"""문제 내는 뱀(뱀 할머니)의 대화창 얼굴.

실행: python3 tools/art/face_riddlesnake.py [--preview 폴더]
결과: public/assets/face_riddlesnake.png(72x72, normal·forgot), sheets/faces_longporch.json(표정 순서)
색과 장식은 den_longporch.py의 몸 그림과 같다. 왼쪽을 본다. 빛은 왼쪽 위.
"""
from __future__ import annotations

import math
from collections.abc import Callable, Sequence

import numpy as np

from faces_boss import BL, BR, FOX, IV, PA, RED, ROSE, ST, TE, WHITE, XX, YY, Bust, Mask, area, curve, oval, put, scales
from pix import INK, PAL

Pt = Sequence[float]
At = Callable[..., tuple[float, ...]]

PUR = PAL["purple"]
HIDE = [PUR[0], PUR[1], PUR[2], PUR[3], PUR[4]]
UNDER = [PA[0], PA[2], PA[3], PAL["glow"][0]]  # 흰머리와 같은 빛이면 턱이 머릿수건으로 보인다
GREY = [IV[1], IV[2], IV[3], WHITE]
QUILT = [TE[0], TE[1], TE[2], TE[3]]
FILM = [ST[2], ST[3], ST[4], WHITE]
INNER = (XX > 0) & (XX < 71) & (YY > 0)  # 칸 가장자리에 외곽선이 설 자리를 남긴다

EYE = {"K": INK, "w": WHITE, "v": IV[2], "p": PUR[4], "q": PUR[3], "m": PUR[2], "d": PUR[1]}
# 둥글게 휜 눈. 볼이 밀어 올려 아래가 위로 굽는다. 눈꺼풀이 곧으면 웃지 않고 깔보는 눈이 된다
WARM = [
    ".....KKKKKK.....",
    "...KKKKKKKKKK...",
    ".KKKKKKKKKwwKKK.",
    ".KwKKwwKKKKwwwKK",
    "KwwKKwwKKKKwwwwK",
    "KwwKKKKKKKKwwwwK",
    "KwwKKKKKKKKwwwvK",
    "KwKKKKKKKKKKwwvK",
    "KKKpppppppKKKKvK",
    "KKpppppppppppKKK",
    "..ddppppppqdd...",
    "....ddddddd.....",
]
WARM_FAR = [
    "....KKKK....",
    "..KKKKKKKK..",
    ".KwKKKKKwKK.",
    ".KwKwwKKwwKK",
    "KwwKwwKKwwwK",
    "KwwKKKKKwwwK",
    "KwwKKKKKwwvK",
    "KwKKKKKKKwvK",
    "KKKpppppKKKK",
    "KKppppppppKK",
    "..dddppddd..",
]
# 답을 떠올리려다 눈동자가 위로 굴러갔다
LOST = [
    ".....KKKKKK.....",
    "...KKKKKKKwKK...",
    "..KwKKwwKKKwwK..",
    ".KwwKKwwKKKwwwK.",
    ".KwwKKKKKKKwwwK.",
    "KwwwwKKKKKwwwwwK",
    "KwwwwwKKKwwwwwwK",
    "KwwwwwwwwwwwwwwK",
    "KwwwwwwwwwwwwwvK",
    "KwwwwwwwwwwwwvvK",
    ".KwwwwwwwwwwvvK.",
    ".KvwwwwwwwwvvvK.",
    "..KvvwwwwvvvvK..",
    "...KKvvvvvvKK...",
    ".....KKKKKK.....",
]
LOST_FAR = [
    "....KKKK....",
    "..KKKKKwKK..",
    ".KwKwwKKwwK.",
    ".KwKwwKKwwK.",
    "KwwKKKKKwwwK",
    "KwwwKKKwwwwK",
    "KwwwwwwwwwwK",
    "KwwwwwwwwwwK",
    "KwwwwwwwwwvK",
    ".KwwwwwwwvK.",
    ".KvwwwwwvvK.",
    "..KKvvvvKK..",
    "....KKKK....",
]


def turn(deg: float, cx: float, cy: float, dx: float = 0, dy: float = 0) -> At:
    """머리를 (cx, cy) 둘레로 기울여 옮기는 자리바꿈. 양수면 주둥이를 든다. 셋째 값은 그대로 넘긴다"""
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return lambda x, y, *k: (cx + dx + (x - cx) * c - (y - cy) * s, cy + dy + (x - cx) * s + (y - cy) * c, *k)


def near(p: Pt) -> tuple[int, int]:
    return round(p[0]), round(p[1])


def polar(p: Pt, deg: float, r: float) -> tuple[float, float]:
    a = math.radians(deg)
    return p[0] + math.cos(a) * r, p[1] - math.sin(a) * r


# ---------------------------------------------------------------- 옷과 목
def fur(b: Bust, pts: Sequence[Pt], r: float) -> None:
    """몽글몽글한 흰 털 가"""
    s = curve(pts)
    run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(s, axis=0).T))])
    balls = [(np.interp(d, run, s[:, 0]), np.interp(d, run, s[:, 1]), r if i % 2 else r * 0.84) for i, d in enumerate(np.arange(0, run[-1] + 0.1, r * 1.3))]
    tot = np.zeros(XX.shape, bool)
    for x, y, k in balls:
        tot |= oval(x, y, k, k)
    tot &= INNER
    b.sep(tot, INK)
    for x, y, k in balls:
        b.form(oval(x, y, k, k) & INNER, GREY, k, 0.16, soft=1)


def vest(b: Bust, dy: int = -3) -> None:
    """누비 배자의 어깨와 목"""
    neck = b.strand([(46, 44), (49, 56), (49, 72)], [12, 12, 13]) & INNER
    b.form(neck, HIDE[:4], 12, 0.0, INK)
    scales(b, neck, HIDE[:4], 7, 5)
    # 턱과 털 가 사이의 좁은 틈은 그늘로 메운다. 살빛이 비치면 흩어진 점이 된다
    b.fill(neck & (XX < 42), INK)
    m = area((22, 78, 1), (26, 66 + dy), (34, 66 + dy), (48, 64 + dy), (62, 56 + dy), (67, 63 + dy), (69.6, 78, 1)) & INNER
    b.form(m, QUILT, 13, 0.06, INK)
    for x0, x1 in ((30, 28), (44, 45), (50, 52), (56, 59), (61, 65)):
        b.line([(x0, 60 + dy), (x1, 76)], QUILT[0], m)
        for y in range(63, 72, 3):
            x = x0 + (x1 - x0) * (y - 60) / 16
            b.px(QUILT[3], (round(x) + 1, y))
    fur(b, [(37, 67 + dy), (37, 78)], 2.6)
    fur(b, [(26, 65 + dy), (36, 67.4 + dy), (48, 64.6 + dy), (57, 60 + dy), (65, 53 + dy)], 3.5)
    # 호박 단추와 붉은 고리
    y = 73 + dy
    loop = b.strand([(31, y), (43, y)], [0.9, 0.9])
    b.sep(loop, INK)
    b.fill(loop, RED[2])
    b.form(oval(37, y, 3.2, 3), FOX, 3, 0.14, INK, soft=1)
    b.px(WHITE, (36, y - 1))


# ---------------------------------------------------------------- 머리
def pin(b: Bust, root: Pt, c: Pt) -> None:
    """은비녀. 머리는 매화 한 송이"""
    b.form(b.strand([root, c], [1.6, 1.8]) & INNER, ST[1:], 2, 0.14, INK, soft=1)
    petals = [polar(c, t, 4.5) for t in range(90, 450, 72)]
    tot = np.zeros(XX.shape, bool)
    for p in petals:
        tot |= oval(*p, 3.3, 3.3)
    tot &= INNER
    b.sep(tot, INK)
    for p in petals:
        b.form(oval(*p, 3.3, 3.3) & INNER, FILM, 3, 0.14, FILM[0], clip=tot, soft=1)
    b.form(oval(*c, 2.5, 2.5), RED[1:], 2.4, 0.16, FILM[0], soft=1)


def bun(b: Bust, c: Pt) -> None:
    """틀어 올린 쪽. 결이 가운데로 감긴다"""
    m = oval(*c, 10.4, 10.6) & INNER
    b.form(m, GREY, 10, 0.05, INK)
    b.line([polar((c[0] + 0.6, c[1] + 0.4), t, 8 * (1 - (t + 30) / 640)) for t in range(-30, 500, 40)], GREY[0], m)


def head(b: Bust, h: At, lip: Sequence[Pt], back: Sequence[Pt], jaw: Sequence[Pt]) -> Mask:
    """머리통과 크림빛 턱. lip은 코끝에서 입꼬리까지, back은 입꼬리에서 귀밑까지"""
    j = area(*(h(*q) for q in jaw)) & INNER
    b.form(j, UNDER, 8, 0.04, INK)
    s = [h(*q) for q in lip]
    top = area(*(h(*q) for q in ((2.4, 39), (3.2, 32), (10, 27.4), (17, 21), (24, 12), (37, 9), (49, 15), (56, 28), (55, 42), (48, 50), (30, 54), (12, 52), (3.4, 46)))) & INNER
    c = curve([*s, *(h(*q) for q in back)])
    order = np.argsort(c[:, 0])
    under = YY > np.interp(XX, c[order, 0], c[order, 1])
    m = top & ~under
    # 턱까지 이어진 덩어리로 명암을 낸 뒤 턱을 되돌린다. 입술선에서 끊으면 안경 밑이 시커멓게 죽는다
    chin = b.a.copy()
    b.form(top | j, [HIDE[1], *HIDE[1:]], 17, 0.1)
    b.a[(top | j) & ~m] = chin[(top | j) & ~m]
    # 입꼬리 뒤로는 볼과 턱의 경계만 옅게 잇는다
    b.line([s[-1], *(h(*q) for q in back)], HIDE[1], top)
    b.line(s, INK, top)
    return m


def hair(b: Bust, h: At) -> None:
    """이마 위 가르마에서 양쪽으로 갈라 빗은 흰머리. 이마가 세모로 드러나야 머리카락으로 읽힌다"""
    back = area(*(h(*q) for q in ((20, 12, 1), (26, 5.6), (38, 3.4), (49, 8), (55.6, 18), (58, 31), (56, 41, 1), (52, 36), (49, 26), (41, 18), (31, 14)))) & INNER
    b.form(back, GREY, 9, 0.06, INK)
    for ln in ([(23, 12), (36, 12.4), (47, 20), (54, 38)], [(23, 10.4), (38, 8), (50, 15), (56.6, 33)], [(27, 7.4), (40, 5.6), (51, 11.6)], [(33, 14.4), (43, 19), (50, 29)]):
        b.line([h(*q) for q in ln], GREY[0], back)
    side = area(*(h(*q) for q in ((22, 11, 1), (24.4, 6.4), (16.6, 9), (11, 16), (9.6, 25, 1), (14, 21), (18, 16)))) & INNER
    b.form(side, GREY, 5, 0.12, INK)
    b.line([h(*q) for q in ((21, 11), (15, 15), (11, 23))], GREY[0], side)


def lens(b: Bust, p: Pt, r: float) -> None:
    """금테 안경알. 살갗이 비치고 비스듬한 빛이 든다"""
    d = np.hypot(XX - p[0], YY - p[1])
    ring = (d <= r) & INNER
    b.sep(ring, INK)
    b.fill(ring, BR[2])
    u = XX + YY - p[0] - p[1]
    b.fill(ring & (u < -r * 0.5), BR[3])
    b.fill(ring & (u > r * 0.9), BR[1])
    g = d <= r - 1.5
    b.fill(g, INK)
    g = d <= r - 2.3
    b.fill(g, PUR[2])
    b.fill(g & (YY > p[1] + r * 0.25), PUR[1])
    v = XX + YY - p[0] - p[1]
    b.fill(g & (v > -4.4) & (v < -1.6) & (XX < p[0] + 2), WHITE)
    b.fill(g & (v >= 0.6) & (v < 2) & (YY < p[1] + 2.4), PUR[4])


def glasses(b: Bust, h: At, far: Pt, close: Pt, ear: Sequence[Pt], r: float = 7) -> None:
    """코끝에 걸친 동그란 안경"""
    arm = b.strand([h(*q) for q in ear], [1, 1, 1])
    b.sep(arm, INK)
    b.fill(arm, BR[2])
    b.line([(h(*q)[0], h(*q)[1] - 0.8) for q in ear], BR[3], arm)
    f, c = h(*far), h(*close)
    bridge = b.strand([(f[0] + r - 1, f[1] - 1.4), ((f[0] + c[0]) / 2, (f[1] + c[1]) / 2 - 3), (c[0] - r + 1, c[1] - 1.4)], [0.8, 0.8, 0.8])
    b.sep(bridge, INK)
    b.fill(bridge, BR[3])
    lens(b, f, r - 0.8)
    lens(b, c, r)


def marks(b: Bust, h: At, m: Mask) -> None:
    """콧구멍, 볼의 홍조, 이마와 볼의 비늘 몇 장"""
    for x, y in ((4.4, 33.6), (9, 32)):
        i, j = near(h(x, y))
        b.px(HIDE[0], (i, j), (i + 1, j), (i + 1, j + 1))
    blush = oval(*h(41, 41.4), 4.6, 2.8) & m
    b.fill(blush, ROSE[2])
    i, j = near(h(41, 41.4))
    b.px(ROSE[1], (i - 2, j + 1), (i - 1, j), (i + 1, j + 1), (i + 2, j))
    for x, y, c in ((26, 17, 3), (31, 19, 3), (24, 21, 3), (36, 21, 2), (42, 23, 2), (17, 34, 3), (20, 37, 2), (39, 45, 1), (35, 47, 1), (49, 33, 1), (50, 37, 1)):
        i, j = near(h(x, y))
        for p in ((i, j), (i + 1, j + 1), (i + 2, j + 1), (i + 3, j)):
            if m[p[1], p[0]]:
                b.px(HIDE[c], p)


# ---------------------------------------------------------------- 소품
def scroll(b: Bust, x: float, y: float) -> None:
    """답을 적어 둔 허물 두루마리. 말린 단면이 보이게 눕힌다"""
    m = b.strand([(x, y), (x + 13, y + 3)], [7, 7]) & INNER
    b.form(m, FILM, 6, 0.04, INK, soft=1)
    b.step(m & (((XX + YY) % 6 < 1) | ((XX - YY) % 6 < 1)), FILM, -1)
    b.line([(x + 11, y - 8), (x + 12.4, y + 2), (x + 11, y + 12)], RED[2], m)
    b.line([(x + 12, y - 8), (x + 13.4, y + 2), (x + 12, y + 12)], RED[1], m)
    e = oval(x, y, 7.3, 7.3) & INNER
    b.form(e, FILM[1:], 5, 0.1, INK, soft=1)
    b.line([polar((x, y), t, 5.4 * (1 - (t + 60) / 760)) for t in range(-60, 640, 30)], ST[1], e)


def tongue(b: Bust, x: float, y: float) -> None:
    """입술 사이로 날름 내민 갈라진 혀"""
    b.grid(x - 4, y, ["..KrrrK..", "..KrsrK..", "..KrsrK..", "..KrsrK..", "..KrrrK..", ".KrrKrrK.", "KrrK.KrrK", "KrK...KrK", ".K.....K."], {"K": INK, "r": RED[2], "s": RED[3]})


def drop(b: Bust, x: int, y: int) -> None:
    b.grid(x, y, ["..K..", "..K..", ".KbK.", ".KbK.", "KbbbK", "KwbbK", "KwbnK", ".KKK."], {"K": INK, "b": BL[4], "n": BL[3], "w": WHITE})


def tail(b: Bust, pts: Sequence[Pt], deg: float) -> None:
    """골무를 낀 꼬리 끝. pts는 끝에서 몸 쪽으로"""
    m = b.strand(pts, [3.4, 4.4, 5.6, 6.6]) & INNER
    b.form(m, HIDE, 6, 0.06, INK, soft=2)
    s = curve(pts)
    run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(s, axis=0).T))])
    for d in (9, 18):
        x, y = np.interp(d, run, s[:, 0]), np.interp(d, run, s[:, 1])
        b.fill((np.abs(XX - x) + np.abs(YY - y) <= 4) & m, ST[3])
        b.fill((np.abs(XX - x) + np.abs(YY - y) <= 2.2) & m, ROSE[1])
    a = turn(deg, 0, 0, *pts[0])
    cap = area(a(-5, 4, 1), a(-5.2, -2), a(-3, -6.4), a(3, -6.4), a(5.2, -2), a(5, 4, 1)) & INNER
    b.form(cap, BR, 4.4, 0.16, INK, soft=1)
    b.line([a(-6, 2.4), a(6, 2.4)], RED[2], cap)
    b.line([a(-6, 1.2), a(6, 1.2)], IV[3], cap)


# ---------------------------------------------------------------- 표정
def normal() -> Bust:
    b = Bust()
    h = turn(-2, 34, 34, 0.4, 0)
    vest(b)
    pin(b, (58, 30), (62, 9.4))
    bun(b, (60, 36))
    m = head(b, h, ((1.6, 41), (8, 47.4), (20, 51.6), (33, 50.6), (42, 46), (45.6, 41)), ((49, 40), (54, 34)),
             ((5, 42), (5, 50), (14, 56), (27, 59), (41, 57.4), (52, 49), (56, 37), (40, 34), (10, 36)))
    marks(b, h, m)
    hair(b, h)
    i, j = near(h(30, 21))
    b.grid(i, j, WARM, EYE)
    i, j = near(h(12, 21.4))
    b.grid(i, j, WARM_FAR, EYE)
    glasses(b, h, (10.4, 40), (27, 40.6), [(34, 38), (42, 35.4), (52, 32)])
    scroll(b, 10, 68)
    tongue(b, 11, 49)
    return b


def forgot() -> Bust:
    b = Bust()
    h = turn(7, 38, 38, 0.6, 1)
    vest(b)
    pin(b, (58, 32), (60.4, 12))
    bun(b, (60, 39))
    m = head(b, h, ((1.6, 44), (7, 48), (13, 46), (18, 50), (25, 47.4), (33, 50), (38, 48.6), (42, 50.6)), ((48, 47), (54, 40)),
             ((6, 43), (5, 50), (14, 57), (27, 60), (41, 58), (52, 49), (56, 37), (40, 34), (10, 36)))
    marks(b, h, m)
    # 우물쭈물 벌어진 입과 금니
    gap = area(*(h(*q) for q in ((18.6, 54, 1), (20.6, 49.4), (26, 47.6), (31.6, 50), (33.4, 55, 1), (26, 53.6))))
    b.fill(gap, RED[0])
    b.sep(gap, INK)
    i, j = near(h(22, 49))
    b.px(BR[3], (i, j), (i + 1, j), (i, j + 1))
    b.px(BR[2], (i + 1, j + 1))
    b.line([h(*q) for q in ((22, 57.4), (26, 56.4), (30, 58))], UNDER[0])
    hair(b, h)
    for p in ([(25, 7), (19, 4), (12, 6), (9, 12)], [(41, 5.6), (37, 2.2), (30, 2)]):
        s = b.strand([h(*q) for q in p], [1.6, 1.4, 1.1, 0.6]) & INNER
        b.form(s, GREY, 2, 0.2, INK, soft=1)
    i, j = near(h(28, 16))
    b.grid(i, j, LOST, EYE)
    i, j = near(h(11, 18.6))
    b.grid(i, j, LOST_FAR, EYE)
    glasses(b, h, (9, 41), (25.4, 41.4), [(32, 40), (42, 37.4), (52, 34)], 6.6)
    drop(b, 3, 14)
    tail(b, [(12.6, 60), (10, 67), (13, 76), (22, 82)], 14)
    return b


def main() -> None:
    put("riddlesnake", [("normal", normal), ("forgot", forgot)], book="faces_longporch")


if __name__ == "__main__":
    main()
