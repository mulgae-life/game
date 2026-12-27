"""보스_최종_진짜최종의 대화창 얼굴.

실행: python3 tools/art/face_finalking.py [--preview 폴더]
결과: public/assets/face_finalking.png(72x72, normal·relief), sheets/faces_testroom.json(표정 순서)
색과 장식은 den_testroom.py의 몸 그림과 같다. 왼쪽을 본다. 빛은 왼쪽 위.
"""
from __future__ import annotations

import math
from collections.abc import Callable, Sequence

import numpy as np

from faces_boss import BL, BR, DI, FI, FOX, HA, IV, LA, NI, P, PA, RED, RO, ROSE, SK, ST, TE, WHITE, XX, YY, Bust, Mask, Ramp, area, oval, put, tufts
from pix import INK, PAL

Pt = Sequence[float]
At = Callable[..., tuple[float, ...]]
GLOW = PAL["glow"][0]
PUR = P["purple"]

SCROLL = [IV[1], IV[2], IV[3], WHITE]
CARD = [DI[1], DI[3], DI[4], DI[5]]
PELT = [HA[0], RO[1], RO[2], RO[3]]
SHELL = [RED[0], RED[1], RED[2], RED[3]]
GOLD = [BR[1], BR[2], BR[3], FI[4]]
HORN = [PA[0], PA[2], PA[3], GLOW]
QUILL = [BL[1], BL[2], BL[3], BL[4]]
FUR = [SK[0], SK[1], SK[2], SK[3], GLOW]
INNER = (XX > 0) & (XX < 71) & (YY > 0)  # 칸 가장자리에 외곽선이 설 자리를 남긴다

# 몸 그림의 가면과 같은 윤곽
FACE = [(-21, -15), (-11, -23), (6, -24), (19, -18), (24, -4), (21, 10), (11, 21), (-4, 24), (-17, 18), (-23, 5), (-24.6, -7)]
# 앞면, 옆 두께, 볼연지, 눈썹
MASKS = {
    "white": (SCROLL, [IV[0], IV[1], IV[2]], ROSE[2], HA[0]),
    "red": (SHELL, [LA[0], RED[0], RED[1]], FOX[3], INK),
    "teal": (TE, [NI[1], TE[0], TE[1]], ROSE[2], NI[1]),
}


def turn(rot: float, to: Pt, k: float = 1) -> At:
    """to를 원점으로 k배 하고 rot도 돌린 자리"""
    c, s = math.cos(math.radians(rot)) * k, math.sin(math.radians(rot)) * k
    return lambda x, y, *q: (to[0] + c * x - s * y, to[1] + s * x + c * y, *q)


def put_at(h: At, pts: Sequence[Pt]) -> list[tuple[float, ...]]:
    return [h(*p) for p in pts]


def flat(h: At, pts: Sequence[Pt]) -> Mask:
    """모서리가 모두 꺾인 도형"""
    return area(*(h(*p[:2], 1) for p in pts)) & INNER


# ---------------------------------------------------------------- 종이와 테이프
def tape(b: Bust, p: Pt, q: Pt, w: float = 2.8, clip: Mask | None = None) -> None:
    """손으로 뜯어 붙인 테이프. 양 끝이 톱니고 납작한 면에 빗금 빛줄기만 있다"""
    ln = math.hypot(q[0] - p[0], q[1] - p[1])
    h = turn(math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])), p)
    m = flat(h, [(0, -w), (ln, -w), (ln + w * 0.6, -w / 2), (ln, 0), (ln + w * 0.6, w / 2), (ln, w), (0, w), (-w * 0.6, w / 2), (0, 0), (-w * 0.6, -w / 2)])
    if clip is not None:
        m = m & clip
    b.sep(m, ST[1])
    b.fill(m, ST[4])
    ux, uy = (q[0] - p[0]) / ln, (q[1] - p[1]) / ln
    u, v = (XX - p[0]) * ux + (YY - p[1]) * uy, -(XX - p[0]) * uy + (YY - p[1]) * ux
    k = (u + v * 0.9) % 13
    b.fill(m & (k > 3) & (k < 6.4), WHITE)
    b.fill(m & (k > 9) & (k < 10.4), ST[3])


def wave(b: Bust, h: At, x0: float, x1: float, y: float, c: str, m: Mask) -> None:
    """글을 적을 자리의 물결줄"""
    n = max(2, round((x1 - x0) / 2))
    b.line([(*h(x0 + (x1 - x0) * i / n, y + i % 2)[:2], 1) for i in range(n + 1)], c, m)


def crown(b: Bust, h: At) -> None:
    """색종이를 오려 이은 왕관"""
    m = flat(h, [(-19, 0), (-21, -12.6), (-13.4, -7), (-10, -15.4), (-4, -8), (1, -17.4), (6.4, -8), (13, -15.4), (15.6, -7), (23, -12), (20, 0), (10, 2.4), (0, 3), (-9, 2.4)])
    b.form(m, GOLD, 4.4, 0.02, INK, soft=1)
    b.line(put_at(h, [(-19, -2.4), (-8, 0), (0, 0.4), (10, 0), (20, -2.4)]), BR[1], m)
    for u, v, c in ((-9, -5, RED), (1, -5.4, BL[1:]), (12, -5, P["heal"])):
        x, y = h(u, v)
        s = oval(x, y, 2.5, 2.5)
        b.sep(s, BR[0], m)
        b.fill(s, c[2])
        b.fill(s & (XX + YY > x + y + 1.6), c[1])
        b.px(WHITE, (round(x - 1), round(y - 1)))
    tape(b, h(-16.4, -6), h(-15.4, 0), 2, m | ~b.on)


# ---------------------------------------------------------------- 가면
def horn(b: Bust, h: At, s: int, k: float) -> None:
    pts = put_at(h, [(s * 13, -17), (s * 24, -19), (s * 29, -29), (s * 25, -38)])
    m = b.strand(pts, [5 * k, 4.6 * k, 3.2 * k, 0.7]) & INNER
    b.form(m, HORN, 4 * k, 0.05, INK, soft=1)
    for p, q in (((20, -24), (23, -15)), ((25, -26), (31, -22))):
        b.line(put_at(h, [(s * p[0], p[1]), (s * q[0], q[1])]), PA[0], m)


def ears(b: Bust, h: At, kind: str, k: float) -> None:
    if kind == "white":
        for u, v, r in ((-19, -18, 7), (18, -20, 8)):
            x, y = h(u, v)
            b.form(oval(x, y, r * k, r * k) & INNER, SCROLL, r * k, 0.04, INK, soft=1)
            b.form(oval(x - 0.3, y + 0.6, (r - 3) * k, (r - 3) * k) & INNER, ROSE[1:], 3, 0, soft=1)
    elif kind == "red":
        horn(b, h, -1, k)
        horn(b, h, 1, k)
    else:
        for s in (-1, 1):
            m = flat(h, [(s * 14 - 7, -15), (s * 19, -35), (s * 14 + 8, -14)])
            b.form(m, TE, 5 * k, 0.04, INK, soft=1)
            b.fill(flat(h, [(s * 14 - 3, -17), (s * 18, -28), (s * 14 + 4, -16)]) & m, ROSE[1])


def smug(b: Bust, x: float, y: float, r: float, ramp: Ramp, clip: Mask, look: float = -0.36) -> None:
    """거만하게 반쯤 내리깐 눈"""
    m = oval(x, y, r, r) & clip
    b.sep(m, INK, clip)
    b.fill(m, WHITE)
    b.fill(m & (np.hypot(XX - x + 1, YY - y + 1.2) > r), IV[2])
    ix, iy = x + r * look, y + r * 0.12
    b.fill(oval(ix, iy, r * 0.52, r * 0.6) & m, INK)
    cut = round(y - r * 0.24)
    b.fill(m & (YY < cut), ramp[-3])
    b.fill(m & (YY < cut - r * 0.26) & (XX < x + r * 0.5), ramp[-2])
    b.fill(m & (YY == cut), INK)
    if r < 4:
        return
    b.fill(m & (YY == cut + 1) & (XX < x), INK)
    i, j = round(ix + r * 0.04), cut + 2
    b.px(WHITE, (i, j), (i - 1, j), (i, j + 1), (i - 1, j + 1))


def grin(b: Bust, h: At, m: Mask) -> None:
    """한쪽 입꼬리가 볼까지 치켜 올라간 웃음. 금니가 하나 있다"""
    t = area(*put_at(h, [(-17, 11.4), (-8, 12.8), (2, 12.4), (11, 10), (17, 5.4), (15, 11), (8, 16.4), (0, 19), (-9, 18.8), (-15.4, 15.4)])) & m
    b.sep(t, INK)
    b.fill(t, WHITE)
    b.fill(t & (XX > h(9, 10)[0]), IV[3])
    for u in (-11.4, -5.6, 0.4, 6.4, 11.6):
        b.line(put_at(h, [(u, 9), (u, 14), (u + 0.2, 20)]), IV[1], t)
    b.fill(flat(h, [(1.4, 9), (5.6, 9), (5.6, 15), (1.4, 15)]) & t, BR[3])
    b.fill(flat(h, [(4.4, 9), (5.6, 9), (5.6, 15), (4.4, 15)]) & t, BR[2])
    b.line(put_at(h, [(-16, 15), (-4, 16), (8, 13.6), (15.4, 8.4)]), INK, t)
    # 치켜 올라간 입꼬리의 주름
    b.line(put_at(h, [(15.4, 3), (18.4, 4.6), (18.6, 7.4)]), INK, m)


def nose(b: Bust, h: At, k: float) -> None:
    n = area(*put_at(h, [(-13.4, 2.4), (-10, 0.4), (-3, 0.4), (-0.2, 2.4), (-2, 6.2), (-6, 8.8), (-10.4, 7)]))
    b.form(n, [HA[0], HA[1], HA[2]], 4 * k, 0.04, INK, soft=1)
    x, y = (round(v) for v in h(-10, 2.4))
    b.px(HA[3], (x, y), (x + 1, y), (x + 2, y))
    b.px(ST[4], (x, y))


def brows(b: Bust, h: At, c: str, m: Mask, peek: float, k: float) -> None:
    for pts, r in (([(-22, -8), (-16, -13), (-8, -11.6)], [2, 2.4, 0.9]), ([(-1 + peek * 0.4, -11.6), (7 + peek * 0.5, -16.4), (15.6 + peek * 0.4, -13.4)], [1, 2.4, 1.6])):
        b.fill(b.strand(put_at(h, pts), [v * k for v in r]) & m, c)


def mask(b: Bust, kind: str, rot: float, to: Pt, k: float, peek: float = 0) -> None:
    """peek는 앞의 가면에 가린 눈이 옆으로 내다보도록 민 정도"""
    h = turn(rot, to, k)
    ramp, back, dot, brow = MASKS[kind]
    ears(b, h, kind, k)
    # 뒤로 물러난 두께가 있어야 얼굴이 아니라 가면으로 보인다
    b.form(area(*put_at(h, [(u + 3, v + 1.8) for u, v in FACE])) & INNER, back, 5, 0, INK, soft=1)
    m = area(*put_at(h, FACE)) & INNER
    b.sep(m, INK)
    # 앞의 가면에 가려 오른쪽만 나온 얼굴이 통째로 그늘지지 않게 한다
    b.form(m, ramp, (7 if peek else 12) * k, 0.24 if peek else 0.12)
    if kind == "white":
        x, y = h(-7, 11)
        muz = oval(x, y, 16 * k, 10 * k, rot)
        b.form(muz, [IV[2], IV[3], WHITE], 7 * k, 0.12, clip=m)
        b.line(put_at(h, [(8, 14.6), (5, 18.4), (-2, 21), (-10, 21), (-16, 19)]), IV[1], m)
        for v in (-21, -17):
            b.line(put_at(h, [(-7, v), (-4, v + 2), (1, v)]), ST[3], m)
    elif kind == "red":
        for v in (-14, -10):
            b.line(put_at(h, [(-6, v), (-2, v + 2), (3, v)]), RED[0], m)
    else:
        b.fill(flat(h, [(-5, -22), (-2, -12), (2, -22)]) & m, BR[3])
        for u, v in ((19, -9), (20.4, -3), (17, 15), (13, -17)):
            x, y = (round(q) for q in h(u, v))
            b.fill((XX >= x) & (XX < x + 2) & (YY >= y) & (YY < y + 2) & m, TE[0])
    for u, v, r in ((-18, 7, 3.6), (20 if peek else 17, 6 if kind == "white" else 7, 4.4)):
        x, y = h(u, v)
        b.fill(oval(x, y, r * k, r * k * 0.86) & m, dot)
        b.fill((XX == round(x - r * k * 0.4)) & (YY == round(y - r * k * 0.4)) & m, WHITE if kind != "red" else FI[4])
    grin(b, turn(rot, h(peek * 0.4, 0), k), m)
    nose(b, h, k)
    # 눈이 살짝 커야 큰 얼굴에서 눈길이 산다
    smug(b, *h(-13.4, -3.6), 6 * k, ramp, m)
    smug(b, *h(6 + peek, -4.6), (6.4 if peek else 7.8) * k, ramp, m, -0.05 if peek else -0.36)
    brows(b, h, brow, m, peek, k)


# ---------------------------------------------------------------- 몸
def bird_wing(b: Bust, x: float, y: float, degs: Sequence[float], ln: float) -> None:
    for d in degs:
        c, s = math.cos(math.radians(d)), math.sin(math.radians(d))
        m = b.strand([(x, y), (x + c * ln * 0.5, y + s * ln * 0.5), (x + c * ln, y + s * ln)], [2, 3.6, 2]) & INNER
        b.form(m, QUILL, 3.4, 0.08, INK, soft=1)
        b.line([(x, y), (x + c * ln * 0.8, y + s * ln * 0.8)], QUILL[0], m)
        b.fill(m & (np.hypot(XX - x, YY - y) > ln * 0.84), WHITE)


def bat_wing(b: Bust, root: Pt, tips: Sequence[Pt]) -> None:
    """손가락뼈 사이로 막이 파인 조그만 박쥐 날개"""
    x, y = root
    web: list[tuple[float, ...]] = [(x, y, 1)]
    for i, t in enumerate(tips):
        web.append((*t, 1))
        if i < len(tips) - 1:
            n = tips[i + 1]
            web.append((((t[0] + n[0]) / 2) * 0.86 + x * 0.14, ((t[1] + n[1]) / 2) * 0.86 + y * 0.14))
    m = area(*web) & INNER
    b.sep(m, INK)
    b.fill(m, PUR[1])
    for t in tips:
        b.line([(x, y + 1), (t[0], t[1] + 1)], PUR[0], m)
        b.line([root, t], PUR[2], m)
        b.px(PUR[3], (round(t[0]) + 1, round(t[1])))


def box(b: Bust) -> None:
    """테이프로 이은 종이 상자 가슴과 붙임쪽지"""
    side = area((53, 60, 1), (61, 63, 1), (61, 80, 1), (53, 80, 1))
    b.form(side, [DI[0], DI[1], DI[2], DI[3]], 4, 0, INK)
    m = area((12, 60, 1), (54, 60, 1), (54, 80, 1), (13, 80, 1))
    b.form(m, CARD, 5, 0.1, INK)
    tape(b, (31, 60), (32, 80), 3.4)
    h = turn(-6, (45, 71))
    n = flat(h, [(-6.6, -6), (6, -6), (6, 14), (-6.6, 14)])
    b.sep(n, INK)
    b.fill(n, BR[3])
    b.fill(flat(h, [(-8, -7), (8, -7), (8, -4), (-8, -4)]) & n, BR[2])
    wave(b, h, -4.6, 4, -1.4, BL[2], n)
    wave(b, h, -4.6, 4, 1.6, BL[2], n)


def collar(b: Bust, y: float, x0: float = 10, x1: float = 59) -> None:
    """목에 두른 두루마리. 양 끝에 붉은 축과 금 꼭지가 있다"""
    m = b.strand([(x0, y), ((x0 + x1) / 2, y + 2.4), (x1, y - 1)], [3.8, 4, 3.8])
    b.sep(m, INK)
    # 가로로 길고 얇아 form으로 부풀리면 아래 그늘이 톱니처럼 갈라진다
    t = np.clip((XX - x0) / (x1 - x0), 0, 1)
    v = YY - (y - t + 4.8 * t * (1 - t) * 1.1)
    for lo, c in ((-9, WHITE), (-2.2, IV[3]), (0.8, IV[2]), (2.6, IV[1])):
        b.fill(m & (v >= lo), c)
    for x, s in ((x0 - 2, -1), (x1 + 2, 1)):
        v = y - (s > 0)
        b.form(oval(x, v, 3, 4.2) & INNER, RED[1:], 3, 0.08, INK, soft=1)
        b.form(oval(x + s * 3, v, 2, 2.4) & INNER, GOLD[:3], 2, 0.1, INK, soft=1)


def bear_shoulder(b: Bust) -> None:
    """털이 덥수룩한 곰 팔의 어깨. 테이프로 이었다"""
    m = area((2, 80, 1), (2.6, 71), (8, 65), (16, 66), (20, 73), (20, 80, 1)) & INNER
    b.form(m, PELT, 7, 0.06, INK)
    # 어깨선 밖으로 비어져 나온 털 뭉치
    tufts(b, [(4, 72, -3, 3, 1.8), (6, 68, -3.4, 2.6, 1.8), (9, 66, -4, 1.6, 1.8)], PELT, None, 0.16)
    for x, y in ((6, 70), (10, 68), (8, 74), (4, 75), (12, 73)):
        b.line([(x, y), (x - 1.6, y + 3.4)], PELT[0], m)
        b.line([(x - 1, y), (x - 2.6, y + 3.4)], PELT[3], m)
    tape(b, (13, 65), (19, 74), 2.6)


def claw(b: Bust, x: float, y: float, rot: float, k: float) -> None:
    """위로 벌린 가재 집게"""
    h = turn(rot, (x, y), k)
    thumb = area(*put_at(h, [(3, 1, 1), (9, -5), (12, -13), (12.6, -19, 1), (16, -11), (14, 0), (6, 7, 1)])) & INNER
    b.form(thumb, SHELL, 4, 0, INK, soft=1)
    m = area(*put_at(h, [(-6, 8), (-9, -2), (-7, -13), (0, -22, 1), (4, -14), (3.6, -7), (6, 0), (4, 8)])) & INNER
    b.form(m, SHELL, 6, 0.06, INK, soft=1)
    for u, v in ((2.6, -12), (2.6, -8), (4, -4)):
        i, j = (round(q) for q in h(u, v))
        b.px(GLOW, (i, j), (i + 1, j))
    b.line(put_at(h, [(-5.6, -3), (-4.4, -11), (-1.4, -16)]), FOX[3], m)
    for u, v in ((-3, 2), (0, 5), (-1, -3)):
        i, j = (round(q) for q in h(u, v))
        b.px(RED[1], (i, j), (i + 1, j))


# ---------------------------------------------------------------- 맨얼굴
CUB_EYE = [
    "...KKKKKKK...",
    ".KKKKKKKKKKK.",
    "KKwwwKKKKKKwK",
    "KwwwwwKKKKwwK",
    "KwwwwwKKKKwwK",
    "KKwwwKKKKKwwK",
    "KKKKKKKKKKwwK",
    "KKKKKKKwwKwwK",
    "KKooKKKwwKwvK",
    ".KKoooooKwvK.",
    "..KKKKKKKKK..",
    "..f.......f..",
]
CUB_EYE_FAR = [
    "..KKKKK..",
    ".KKKKKKK.",
    "KwwwKKKKK",
    "KwwwKKKwK",
    "KwwwKKKwK",
    "KKKKKKKwK",
    "KKKKKwKwK",
    "KKooKKKwK",
    ".KKooKwK.",
    "..KKKKK..",
]
CUB = {"K": INK, "w": WHITE, "v": IV[2], "o": FOX[1], "f": SK[1]}


def cub(b: Bust, h: At) -> None:
    """가면 밑의 앳된 새끼 곰. 한쪽 귀는 아직 밑그림이다"""
    # 색을 못 칠한 귀. 발의 밑그림처럼 흰 종이에 연필선이다
    x, y = h(-17, -13.6)
    b.form(oval(x, y, 7.6, 7.6), [WHITE], 5, 0, INK)
    b.fill(oval(x, y, 6.4, 6.4), ST[1])
    b.fill(oval(x, y, 5.2, 5.2), WHITE)
    for d in (-4, 0, 4):
        b.line([(x - 4 + d, y + 4), (x + 4 + d, y - 4)], ST[3], oval(x, y, 4.4, 4.4))
    x, y = h(18, -12)
    b.form(oval(x, y, 8, 8), FUR, 7, 0, INK)
    b.form(oval(x - 0.4, y + 0.6, 4.8, 4.8), ROSE, 4, 0.1, soft=1)
    m = area(*put_at(h, [(-20, 3), (-18, -10), (-8, -18.6), (5, -19), (17, -12), (21, 1), (18.6, 12), (8, 19), (-6, 19.6), (-17, 14)])) & INNER
    b.form(m, FUR, 13, 0.02, INK)
    x, y = h(-6, 9.4)
    b.form(oval(x, y, 13, 9.6), [SK[2], SK[3], GLOW], 6, 0.16, clip=m)
    # 크게 벌려 웃는 입. 앞니 하나가 덜 났다
    t = area(*put_at(h, [(-15, 6.6, 1), (-6, 8.8), (8, 5, 1), (6.4, 12), (0, 17), (-7, 17.4), (-13, 13)]))
    b.sep(t, INK)
    b.fill(t, RED[0])
    b.form(oval(*h(-4.6, 17), 7, 4.4), ROSE, 4, 0.12, clip=t, soft=1)
    row = area(*put_at(h, [(-15, 5, 1), (-6, 7.4), (8, 3, 1), (7, 8.4, 1), (-6, 11.6), (-14, 9.6, 1)])) & t
    b.fill(row, WHITE)
    b.fill(flat(h, [(-5.6, 5), (-1.6, 5), (-1.6, 14), (-5.6, 14)]) & row, RED[0])
    for u in (-9.6, 2):
        b.line(put_at(h, [(u, 4), (u, 8), (u, 13)]), IV[1], row)
    b.line(put_at(h, [(8, 3), (10, 4.4), (9.6, 7)]), INK, m)
    n = oval(*h(-9, 2.8), 4, 2.9)
    b.form(n, [HA[0], HA[1], HA[2]], 3, 0.04, INK, soft=1)
    x, y = (round(v) for v in h(-10, 1.8))
    b.px(ST[4], (x, y), (x + 1, y))
    for u, v, r in ((-17, 6, 2.6), (13.4, 7.4, 4)):
        b.fill(oval(*h(u, v), r, r * 0.8) & m, ROSE[2])
    x, y = (round(v) for v in h(-1, -10.6))
    b.grid(x, y, CUB_EYE, CUB)
    x, y = (round(v) for v in h(-17.6, -9))
    b.grid(x, y, CUB_EYE_FAR, CUB)
    # 후련하게 풀린 눈썹
    for pts in ([(-17, -11.6), (-13, -14), (-9.6, -13.4)], [(1, -14), (6.6, -16), (12, -13)]):
        b.fill(b.strand(put_at(h, pts), [0.8, 1.4, 0.8]) & m, SK[0])


def star(b: Bust, x: int, y: int, r: int = 3) -> None:
    for i in range(-r, r + 1):
        b.px(WHITE if abs(i) < r - 1 else BR[3], (x + i, y), (x, y + i))
    b.px(BR[3], (x - 1, y - 1), (x + 1, y - 1), (x - 1, y + 1), (x + 1, y + 1))


# ---------------------------------------------------------------- 표정
def normal() -> Bust:
    b = Bust()
    bat_wing(b, (22, 54), [(4, 38), (1, 45), (1, 54), (4, 62)])
    box(b)
    collar(b, 57.4, 15, 55)
    bear_shoulder(b)
    mask(b, "teal", 10, (48, 32), 0.82, 13)
    mask(b, "red", 3, (36.6, 33.4), 0.84, 12.4)
    mask(b, "white", -7, (24.8, 36), 0.86)
    crown(b, turn(-3, (33, 15.8), 0.86))
    claw(b, 60, 65, 6, 0.72)
    return b


def relief() -> Bust:
    b = Bust()
    bird_wing(b, 53, 46, (-26, -41, -57), 23)
    box(b)
    mask(b, "teal", 14, (55.6, 49), 0.52, 5)
    b.a[(XX < 51) & (YY < 60)] = 0  # 맨얼굴의 턱 밑으로 가면 조각이 비어져 나오지 않게 한다
    collar(b, 58)
    cub(b, turn(-6, (33, 34)))
    crown(b, turn(-7, (35, 15), 0.8))
    mask(b, "red", -12, (57, 67), 0.54)
    mask(b, "white", 10, (15, 66), 0.6)
    star(b, 5, 27)
    star(b, 65, 9)
    return b


if __name__ == "__main__":
    put("finalking", [("normal", normal), ("relief", relief)], book="faces_testroom")
