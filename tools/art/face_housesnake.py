"""업구렁이의 대화창 얼굴.

실행: python3 tools/art/face_housesnake.py [--preview 폴더]
결과: public/assets/face_housesnake.png(72x72, normal·shy), sheets/faces_snakepit.json
색과 장식은 몸 그림(den_snakepit.py의 업구렁이)을 따른다. 왼쪽을 본다. 빛은 왼쪽 위.
"""
from __future__ import annotations

import math
from collections.abc import Callable, Sequence

import numpy as np

from faces_boss import BL, BR, DI, FOX, IV, NI, PA, RED, ROSE, ST, TE, WHITE, XX, YY, Bust, Ramp, area, curve, grow, hues, oval, put
from pix import INK, PAL

Pt = tuple[float, float]
At = Callable[[float, float], Pt]
GLOW = PAL["glow"][0]
GOLD = [*BR, PAL["fire"][4]]
MILK = [PA[0], PA[2], PA[3], GLOW]
TENDER = [ROSE[1], ROSE[2], PAL["skin"][3], GLOW, WHITE]  # 막 허물을 벗은 살
TENDER_HEAD = [*TENDER[:4], GLOW]  # 흰자위가 살빛에 묻히지 않게 머리에는 흰빛을 뺀다
TENDER_UNDER = [ROSE[2], PAL["skin"][3], GLOW, WHITE]
SILK = [NI[1], BL[1], BL[2], BL[3]]
FUR = [IV[1], IV[2], IV[3], WHITE]
# 엽전 무늬. (테, 바탕, 구멍)
OLD_COIN = ([DI[0], FOX[0], FOX[0], FOX[1], FOX[1]], [BR[0], FOX[1], FOX[2], FOX[3], FOX[3]], DI[0])
NEW_COIN = ([ROSE[0], ROSE[1], ROSE[2], ROSE[2], TENDER[2]], [ROSE[1], ROSE[2], TENDER[2], GLOW, WHITE], ROSE[2])


def frame(deg: float = 0, dx: float = 0, dy: float = 0) -> At:
    """머리 가운데에서 잰 자리를 칸의 자리로 옮긴다"""
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return lambda x, y: (34 + dx + x * c - y * s, 30 + dy + x * s + y * c)


def along(pts: Sequence[Pt]) -> tuple[np.ndarray, np.ndarray]:
    """곡선을 따라간 길이와 곡선에서 벗어난 거리(진행 방향의 오른쪽이 +)"""
    s = curve(pts, n=40)
    d = np.gradient(s, axis=0)
    run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(s, axis=0).T))])
    dx, dy = XX[..., None] - s[:, 0], YY[..., None] - s[:, 1]
    i = np.hypot(dx, dy).argmin(-1)
    tx, ty = d[i, 0], d[i, 1]
    ex, ey = XX - s[i, 0], YY - s[i, 1]
    return run[i], (tx * ey - ty * ex) / np.hypot(tx, ty)


def coil(b: Bust, pts: Sequence[Pt], r: float, hide: Ramp, coin: tuple[Ramp, Ramp, str], at: Sequence[Pt]) -> None:
    """엽전 무늬가 있는 똬리 한 굽이. at은 엽전의 (길이, 벗어난 거리)"""
    m = b.form(b.strand(pts, [r, r]), hide, r, -0.1 if hide is TENDER else 0.06, INK)
    u, v = along(pts)
    bulge = np.arcsin(np.clip(v / r, -1, 1)) * r  # 둥근 몸의 가장자리로 갈수록 무늬가 눌린다
    edge, plate, hole = coin
    for cu, cv in at:
        d = np.hypot(u - cu, bulge - cv)
        q = np.maximum(abs(u - cu), abs(bulge - cv))
        ring, inner = m & (d < 7), m & (d < 5.6)
        core = m & (q < 2.6)
        old = b.a.copy()
        hues(b, inner, hide, plate)
        hues(b, ring & ~inner, hide, edge)
        b.a[core] = old[core]
        hues(b, core, hide, edge)
        b.fill(m & (q < 1.5), hole)


def cap(b: Bust, h: At) -> None:
    """남바위. 이마와 귀, 뒷목을 덮고 털로 가를 둘렀다"""
    m = area(*(h(x, y) for x, y in [(-18, -12), (-13, -21), (-1, -26), (14, -25), (26, -17), (31, -2), (33, 15), (30, 24), (20, 23), (20, 9), (17, -7), (5, -13), (-8, -14)]))
    b.form(m, SILK, 13, 0.06, INK)
    # 누빈 골
    for q in ([(0, -25), (3, -19), (4, -14)], [(14, -24), (13, -17), (12, -11)], [(26, -16), (22, -11), (17, -6)], [(31, -3), (26, -1), (20, 1)], [(33, 11), (27, 11), (20, 11)]):
        c = [h(x, y) for x, y in q]
        ditch = b.strand(c, [0.5, 0.5])
        b.step(ditch, SILK, -1, m)
    # 금실로 놓은 꽃
    for x, y in ((9, -19), (26, 5)):
        fx, fy = (round(v) for v in h(x, y))
        b.grid(fx - 3, fy - 3, [".yy.yy.", "yyo.oyy", "yoo.ooy", "...r...", "ooo.ooo", "oob.boo", ".ob.bo."], {"y": BR[3], "o": BR[2], "b": BR[1], "r": RED[2]})
    trim = curve([h(x, y) for x, y in [(-18.6, -12), (-9, -15.4), (4, -15), (15.4, -8), (19.4, 4), (20, 15), (23, 22.6), (30, 24.4)]])
    run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(trim, axis=0).T))])
    puffs = [(np.interp(d, run, trim[:, 0]), np.interp(d, run, trim[:, 1]), 3.9 if i % 2 else 3.3) for i, d in enumerate(np.linspace(0, run[-1], 18))]
    whole = np.any([oval(x, y, r, r) for x, y, r in puffs], axis=0)
    b.fill(grow(whole), INK)
    for x, y, r in puffs:
        b.form(oval(x, y, r, r), FUR, 3.4, 0.2, soft=1)
        b.fill(oval(x, y, r, r) & ~oval(x - 0.7, y - 0.9, r, r), IV[2])
    # 이마 위로 늘어진 붉은 술과 구슬
    t = b.form(b.strand([h(-5, -25), h(-11, -24.4), h(-16.4, -18.6)], [1.2, 2.8, 4]), RED, 4, 0.12, INK, soft=1)
    for q in ([(-8, -24.6), (-13, -21.4), (-16.6, -16)], [(-7, -23.6), (-11, -20.4), (-13.6, -16)]):
        b.line([h(x, y) for x, y in q], RED[1], t)
    b.form(oval(*h(-4.4, -25.6), 2.9, 2.7), TE, 3, 0.16, INK, soft=1)


def keys(b: Bust, x: float, y: float) -> None:
    """곳간 열쇠 꾸러미. (x, y)는 고리 가운데"""
    for deg, side in ((-58, 1), (54, -1)):
        c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))

        def on(u: float, v: float) -> Pt:
            return x + u * c - v * s, y + u * s + v * c

        bits = [b.strand([on(0, 4), on(0, 19.6)], [1.5, 1.5]), *(b.strand([on(0, v), on(side * 4.8, v)], [1.2, 1.2]) for v in (12.4, 17.6))]
        b.form(np.any(bits, axis=0), ST[1:], 2, 0.12, INK, soft=1)
    d = np.hypot(XX - x, YY - y)
    b.fill(d < 7.9, INK)
    ring = b.form((d < 6.9) & (d > 3.7), BR, 3, 0.12, soft=1)
    lit = XX - x + YY - y
    b.fill(ring & (lit < -5), BR[3])
    b.fill(ring & (lit > 7), BR[1])
    b.fill(d < 2.5, GOLD[2])


def eye(b: Bust, c: Pt, rx: float, ry: float, mood: str, ramp: Ramp) -> None:
    """눈 하나. 눈동자는 왼쪽을 본다"""
    x, y = c
    ball = oval(x, y, rx, ry)
    if mood == "normal":  # 눈꺼풀이 반쯤 내려온 느긋한 눈
        b.form(oval(x, y - 1, rx + 1.4, ry + 0.8) & (YY < y), ramp, 5, 0.12, ramp[1], soft=1)
        low = ball & (YY >= y - 1)
        b.fill(low, WHITE)
        b.fill(low & (YY > y + ry - 2.2), IV[2])
        pupil = low & oval(x - 2.2, y + 0.6, 3.1, 4)
        b.fill(pupil, INK)
        b.fill(oval(x, y - 1.4, rx + 1.2, 1), INK)
        b.px(WHITE, (round(x) - 4, round(y) + 1), (round(x) - 3, round(y) + 1), (round(x) - 4, round(y) + 2))
        b.line([(x - rx + 1, y + ry + 1.4), (x, y + ry + 2.4), (x + rx - 1, y + ry + 1)], ramp[1])
    else:  # 휘둥그레 뜨고 내리깐 눈
        # 바깥으로 처진 눈꺼풀이 멋쩍은 눈매를 만든다
        cut = y - ry + 1.6 + 0.3 * abs(XX - 25) - 0.3 * (abs(x - 25) - 3)
        lid = grow(ball) & (YY < cut)
        ball = ball & (YY >= cut)
        b.fill(lid, ramp[2])
        b.fill(grow(ball) & ~lid, INK)
        b.fill(lid & grow(ball), INK)
        b.fill(ball, WHITE)
        b.fill(ball & ~oval(x, y - 1.4, rx, ry), IV[2])
        b.fill(oval(x - 1.8, y + 2, 2.7, 2.9) & ball, INK)
        b.px(WHITE, (round(x) - 3, round(y) + 1))


def face(mood: str) -> Bust:
    b = Bust()
    shy = mood == "shy"
    hide, under, coin = (TENDER, TENDER_UNDER, NEW_COIN) if shy else (GOLD, MILK, OLD_COIN)
    skin = TENDER_HEAD if shy else GOLD
    h = frame(3, 0, 0) if shy else frame()
    # 뒤로 돌아간 굽이와 앞으로 나온 굽이
    coil(b, [(36, 55), (46, 53), (57, 58), (60.4, 70), (60.4, 84)], 9, hide, coin, [(18, -4), (34, 0)])
    neck = b.form(b.strand([(37, 44), (39, 62)], [15, 15]), under, 12, 0, INK)
    for y in (53, 57):
        b.line([(22, y - 1), (36, y + 1), (54, y - 1)], under[0 if shy else 1], neck)
    coil(b, [(12.4, 88), (12.6, 74), (20, 66), (34, 65), (48, 69), (54, 84)], 10.6, hide, coin, [(20, 0), (38, 2), (56, 0)])

    # 아래턱
    jaw = area(*(h(x, y) for x, y in [(-27, 4), (-25, 14), (-15, 20.6), (0, 22.6), (14, 20), (22, 11), (20, 0), (-13, 0)]))
    b.form(jaw, under, 10, 0.02, INK)
    b.line([h(-13, 17.6), h(-3, 19.4), h(9, 17.6)], under[0], jaw)
    # 머리
    lip = [(-29, 7), (-24, 5), (-18, 9), (-12, 6.6), (-6, 10), (1, 7.4), (8, 9.6), (13, 7)] if shy else [(-30, 3), (-25, 9), (-13, 13), (1, 12), (11, 6.4), (16, -1)]
    top = [(24, 4), (23, -6), (16, -15), (2, -20), (-11, -18), (-22, -13), (-29.6, -6), (-31, 0)]
    head = area(*(h(x, y) for x, y in [*lip, *top]))
    b.form(head, skin, 15, 0.14 if shy else 0.04)
    b.sep(head, INK, ~jaw)
    s = [h(x, y) for x, y in lip]
    b.line([(x, y - 1) for x, y in s[1:-1]], skin[3], head)
    b.line([(x, y + 1) for x, y in s[1:-1]], INK)
    b.line(s, INK)
    for x, y in ((-26.6, -2), (-20, -3)):
        nx, ny = (round(v) for v in h(x, y))
        b.px(skin[0], (nx, ny), (nx + 1, ny))
    if not shy:
        # 입가로 날름 내민 혀
        m = b.strand([(10, 39), (6.4, 42), (5.6, 46)], [1.2, 1, 1]) | b.strand([(5.6, 46), (3, 49)], [0.8, 0.5]) | b.strand([(5.6, 46), (8.4, 49)], [0.8, 0.5])
        b.sep(m, INK)
        b.fill(m, ROSE[1])
        b.fill(m & (YY < 42), ROSE[2])
    # 뺨과 정수리의 비늘
    for x, y in ((14, -8), (19, -6), (16.5, -3), (21, -1), (18, 2), (-9, -1), (-6, 2), (-11, 4), (-2, 4.6)):
        cx, cy = (round(v) for v in h(x, y))
        b.step(b.strand([(cx - 1, cy), (cx, cy + 1), (cx + 1, cy)], [0.6, 0.6]), skin, -1, head)
    # 볼
    for x, y, rx, ry in ((9.6, 3, 5.6, 3.6), (-26, 3, 3, 2.6)):
        m = b.fill(oval(*h(x, y), rx, ry), ROSE[2] if shy else FOX[2], head)
        if shy:
            b.fill(m & ((XX + YY) % 4 < 1), RED[2])
    # 눈
    eye(b, h(-18, -4), 5, 5, mood, skin)
    eye(b, h(2, -4), 6.6, 5.6, mood, skin)
    cap(b, frame(7, 1, 1) if shy else h)

    if shy:
        # 앞으로 끌어다 가슴을 가린 꼬리
        tail = [(63, 84), (61, 68), (50, 58.6), (37, 58.4), (24, 58.6), (13, 55.6), (8, 47)]
        m = b.form(b.strand(tail, [6.8, 6.8, 6.6, 6.2, 5.4, 4.2, 1.7]), hide, 8, 0.06, INK)
        u, _ = along(tail)
        hues(b, m & (u % 8 < 2), hide, coin[0])
    else:
        cord = [(16, 48), (22, 53), (33, 56), (46, 55), (55, 50)]
        m = b.form(b.strand(cord, [2.3] * 5) & ~jaw, RED[1:], 3, 0.06, INK, soft=1)
        u, _ = along(cord)
        b.fill(m & ((u + YY * 0.4) % 5 < 1.3), RED[0])
        keys(b, 35, 56)
    return b


if __name__ == "__main__":
    put("housesnake", [(m, lambda m=m: face(m)) for m in ("normal", "shy")], book="faces_snakepit")
