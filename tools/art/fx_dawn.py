"""열째 지역(재주 난전, 홰치는 마당, 짚공 골목, 복점 마당)의 신 넷과 기운의 효과 애니메이션 → fx14.png. 기운이 부르는 것만 fx16.png

python3 fx_dawn.py

- 형식과 화풍은 fx_zodiac.py와 같다. 한 줄에 효과 하나, 반투명 없음.
- 방향이 있는 효과는 왼쪽에서 오른쪽으로 친다.
- 돋는 해는 금빛으로만 칠하고 살을 하나씩 떼어 놓는다. 붉은 해에 붙은 부챗살은 전범기로 읽힌다.
"""
from __future__ import annotations

import sys
from math import cos, pi, radians, sin
from pathlib import Path
from typing import Callable, Sequence

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fx import FIRE, WHITE, Fx, Pt, bez, dense, polar, spindle, ws  # noqa: E402
from fx_deep import place, star, swish  # noqa: E402
from fx_foes import WIND, coin, frames, lay, puff, shade, strip, tube, turn  # noqa: E402
from fx_pass import loop, over  # noqa: E402
from fx_vale import fan, shape, spin  # noqa: E402
from fx_zodiac import SAEK, SPARK, smooth, spark4, strawbit  # noqa: E402
from pix import INK, PAL as P, off_palette, save  # noqa: E402

# 나무 손 탈. 어두운 결, 그늘, 바탕, 빛, 가장 밝은 빛
MASK = [P["dirt"][1], P["dirt"][3], P["dirt"][5], P["paper"][3], P["glow"][0]]  # 왕이 낀 탈과 같은 빛깔이다(den_trickfair.py)
GOLDEN = [P["brass"][1], P["brass"][2], P["brass"][3], P["fire"][4]]
DUST = [P["dirt"][3], P["dirt"][4], P["dirt"][5], P["paper"][3]]
SILK = [P["purple"][0], P["purple"][1], P["purple"][2], P["purple"][3], P["purple"][4]]  # 붉으면 손끝의 붉은 칠이 묻힌다


# ---------- 도구 ----------

def block(f: Fx, pts: Sequence[Pt], ramp: Sequence[str], edge: str | None = INK) -> np.ndarray:
    """모서리를 깎은 덩어리. 왼쪽 위 모가 밝고 오른쪽 아래가 그늘진다"""
    k = Fx(f.w, f.h)
    on = shape(k, pts)
    if not on.any():
        return on
    x0, x1 = k.X[on].min(), k.X[on].max()
    y0, y1 = k.Y[on].min(), k.Y[on].max()
    lit = 0.5 - 0.42 * (k.X - x0) / max(x1 - x0, 1) - 0.5 * (k.Y - y0) / max(y1 - y0, 1)
    k.fill(on, ramp[1])
    k.fill(on & (lit > -0.18), ramp[2])
    k.fill(on & (lit > 0.22), ramp[3])
    k.fill(on & ~np.roll(on, (1, 1), (0, 1)), ramp[4])
    k.fill(on & ~np.roll(on, (-1, -1), (0, 1)), ramp[0])
    lay(f, k, edge)
    return on


def rounded(at: Callable[[float, float], Pt], x0: float, y0: float, x1: float, y1: float, r: float) -> list[Pt]:
    """귀퉁이가 둥근 네모의 둘레"""
    out = []
    for cx, cy, a0 in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        out += [at(cx + r * cos(radians(a0 + d)), cy + r * sin(radians(a0 + d))) for d in range(0, 91, 15)]
    return out


def limb(f: Fx, pts: Sequence[Pt], w: float | Sequence[float], ramp: Sequence[str] = MASK, grain: bool = True, edge: str | None = INK, tip: float = 0, joint: float = 0) -> None:
    """나무를 깎은 손가락. 길이를 따라 나뭇결이 흐른다. tip은 끝에 칠한 붉은 칠의 길이, joint는 마디의 자리(0~1). 왕의 탈과 같은 손으로 보이게 한다"""
    p = dense(pts, 0.5)
    wid = [w] * len(p) if isinstance(w, (int, float)) else list(np.interp(np.linspace(0, 1, len(p)), np.linspace(0, 1, len(w)), w))
    k = Fx(f.w, f.h)
    on, u, s, lit = strip(k, p, wid)
    shade(k, on, lit, ramp[1:], [0.04, 0.6, 1.0] if ramp is MASK else [-0.06, 0.38, 0.8])
    if grain and max(wid) > 3:
        g = u - 0.3 - 0.14 * np.sin(s / 5)
        k.fill(on & (np.abs(g) < 0.5 / max(wid)) & (s > 3) & (s < s.max() - 3) & (s % 13 > 3), ramp[0])
    if joint:
        k.fill(on & (np.abs(s - s.max() * joint) < 0.6), ramp[0])
    if tip:
        red = on & (s > s.max() - tip)
        shade(k, red, lit, [P["red"][1], P["red"][2], P["red"][3]], [0.1, 0.72])
    lay(f, k, edge)


def cuff(f: Fx, at: Callable[[float, float], Pt], x0: float, x1: float, y: float, h: float = 2.6) -> None:
    """손목을 두른 색동 띠. 가로줄로 두르면 모자의 띠로 보인다. 칸을 옆으로 나눈다"""
    k = Fx(f.w, f.h)
    step = (x1 - x0) / 5
    for i, c in enumerate((0, 1, 2, 3, 4)):
        a, b = x0 + i * step, x0 + (i + 1) * step
        k.fill(shape(k, [at(a, y), at(b, y), at(b, y + 3 * h), at(a, y + 3 * h)]), SAEK[c][1])
        k.fill(shape(k, [at(a, y), at(b, y), at(b, y + 1.4 * h), at(a, y + 1.4 * h)]), SAEK[c][2])
    lay(f, k)


# ---------- 바위: 나무 주먹 ----------

def fist(f: Fx, x: float, y: float, s: float, deg: float, q: float = 1) -> None:
    """손마디를 아래로 한 나무 주먹. (x, y)는 손마디가 닿는 자리, q는 눌린 정도"""
    base = place(x, y, s, deg)
    at = lambda u, v: base(u * (2 - q) ** 0.6, v * q)  # noqa: E731
    block(f, rounded(at, -10, -44, 10, -30, 3), MASK)
    cuff(f, at, -12.5, 12.5, -47.5, 2.5)  # 띠가 손목의 맨 끝에 와야 모자가 아니라 장갑의 아귀로 보인다
    on = block(f, rounded(at, -18, -33, 18, -8, 8), MASK)
    k = Fx(f.w, f.h)  # 손등의 나뭇결
    for v in (-29.5, -26.5):
        p = [at(u, v + 1.5 * sin(u * 0.3) - 0.006 * u * u) for u in np.linspace(-9, 14, 40)]
        k.fill(on & (tube(k, p, [0.7] * 40) > 0), MASK[1])
    over(f, k)
    for i, u in enumerate((13.6, 4.6, -4.6, -13.6)):
        top = (-17, -18, -18, -16)[i]
        limb(f, [at(u, top), at(u * 1.02, -5 - (0.8 if i in (0, 3) else 0))], 4.9 * s)
        k = Fx(f.w, f.h)  # 접힌 마디
        a, b = at(u - 3, -10), at(u + 3, -10)
        k.fill(tube(k, dense([a, b]), [0.7] * 99) > 0, MASK[0])
        over(f, k)
    limb(f, [at(-16, -25), at(-7, -20.4), at(5, -20)], [4.4 * s, 5 * s, 4.6 * s], tip=3.4 * s)


def comicstar(f: Fx, x: float, y: float, r: float, deg: float, hollow: float = 0, q: float = 1, points: int = 7) -> None:
    """부딪친 자리의 뾰족한 별. hollow만큼 속이 빈다"""
    ang = np.degrees(np.arctan2((f.Y - y) / q, f.X - x)) - deg
    rad = np.hypot(f.X - x, (f.Y - y) / q)
    t = (ang / 360 * points) % 1
    tri = 1 - np.abs(2 * t - 1)  # 뿔 끝에서 0, 골에서 1
    lim = r / (1 + 0.95 * tri)
    e = rad / lim
    k = Fx(f.w, f.h)
    for c, a in zip((P["fire"][1], P["fire"][2], P["fire"][3], P["fire"][4], WHITE), (1, 0.93, 0.8, 0.64, 0.46)):
        k.fill(e < hollow + (1 - hollow) * a, c)
    if hollow:
        k.cut(e < hollow)
    over(f, k)


def fistclash() -> list[Fx]:
    n = 10
    fs = frames(88, 80, n)
    cx, gy = 44, 50
    starlets = [(-141, 35, 7.2), (-38, 36, 7), (13, 36, 5.6), (62, 32, 6.4), (118, 32, 5.4), (167, 36, 6)]  # 별의 뿔과 뿔 사이
    # (x, 손마디의 y, 크기, 기울기, 눌림)
    keys = {0: (35, 33, 0.6, -18, 1), 1: (41, 44, 0.8, -9, 1), 2: (cx, gy + 2, 0.94, 0, 0.78), 3: (cx, gy, 0.92, 0, 0.9), 4: (cx + 1, gy - 3, 0.86, 3, 1), 5: (46, 38, 0.68, 8, 1), 6: (46, 27, 0.46, 14, 1), 7: (46, 17, 0.27, 18, 1)}
    for k, f in enumerate(fs):
        if k in (2, 3, 4):
            comicstar(f, cx, gy - 6, (39, 42, 42)[k - 2], (-90, -64, -64)[k - 2], (0, 0.5, 0.74)[k - 2], (0.78, 0.8, 0.8)[k - 2])
        if k in (5, 6, 7):  # 별의 뿔 끝만 남아 밖으로 떨어져 나간다
            for i in range(7):
                a = -64 + 360 / 7 * i
                r1, ln, w = ((40, 15, 3.6), (41, 11, 2.8), (41.5, 7, 2))[k - 5]
                p = [polar(cx, gy - 6, r, a, 0.8) for r in np.linspace(r1 - ln, r1, 40)]
                f.put(tube(f, p, ws(40, spindle(w, 0.25))), FIRE[3:], [0, 0.3, 0.55])
        if k in keys:
            x, y, s, d, q = keys[k]
            if k in (0, 1):
                for dx, h in ((-17, 15), (17, 15), (-23, 9), (23, 9)):
                    x0, y0 = place(x, y, s, d)(dx, -26)
                    x1, y1 = place(x, y, s, d)(dx * 1.05, -26 - h * 1.7)
                    if y1 > 1:
                        swish(f, (x1, y1), (x0, y0 + 8), 1.9, 0, WIND[1:])
            fist(f, x, y, s, d, q)
        if k >= 4:  # 작은 별이 포물선으로 튄다. 주먹 위에 얹으면 무늬로 보여 떨어진 자리에서 나온다
            t = k - 3
            for i, (a, v, r) in enumerate(starlets):
                go = (0.7, 0.86, 0.95, 1, 1, 1)[t - 1]
                x = cx + v * go * cos(radians(a))
                y = gy - 9 + v * go * sin(radians(a)) * 0.95 + 0.85 * max(0, t - 1) ** 2
                z = (0.8, 1, 1.08, 1, 0.9, 0.7)[t - 1]
                if y < 75:
                    star(f, x, y, r * z, 20 * t * (1 if i % 2 else -1), GOLDEN)
    return fs


# ---------- 가위: 두 손가락과 비단 ----------

def scissorhand(f: Fx, x: float, y: float, s: float, gap: float, deg: float = 0) -> None:
    """오른쪽으로 내민 가위 손. (x, y)는 손바닥의 가운데, gap은 두 손가락이 벌어진 반각. 0보다 작으면 엇갈린다"""
    at = place(x, y, s, deg)
    block(f, rounded(at, -24, -8, -8, 8, 3), MASK)
    k_at = lambda u, v: at(-17 - v, u)  # noqa: E731
    cuff(f, k_at, -9.4, 9.4, -4, 2.4)
    tips = []
    for side, base in ((1, (7, 4.4)), (-1, (7, -5.4))):
        a = side * gap
        tips.append([at(*base), at(base[0] + 18 * cos(radians(a)), base[1] + 18 * sin(radians(a))), at(base[0] + 35 * cos(radians(a * 1.06)), base[1] + 35 * sin(radians(a * 1.06)))])
    limb(f, tips[0], [5 * s, 4.7 * s, 4.1 * s], tip=7 * s, joint=0.46)
    block(f, rounded(at, -13, -12, 11, 12, 7), MASK)
    limb(f, tips[1], [5 * s, 4.7 * s, 4.1 * s], tip=7 * s, joint=0.46)
    for u, v in ((3, 10.4), (-5, 11.4)):  # 접은 두 손가락
        limb(f, [at(u, v - 4), at(u + 1, v + 3)], 4.2 * s, grain=False)
    limb(f, [at(-8, 0), at(-1, 5), at(6, 7)], [4.2 * s, 4.6 * s, 4 * s])


def silkcloth(f: Fx, rows: Sequence[tuple[float, float, float]], cut_top: bool = False, cut_bot: bool = False) -> None:
    """늘어진 비단. rows는 위에서 아래로 (왼쪽 x, 오른쪽 x, y). 자락의 골을 따라 빛이 흐른다"""
    k = Fx(f.w, f.h)
    left = smooth([(a, y) for a, b, y in rows], 10)
    right = smooth([(b, y) for a, b, y in rows], 10)
    on = shape(k, left + right[::-1])
    ly = [p[1] for p in left]
    lx = np.interp(k.Y, ly, [p[0] for p in left])
    rx = np.interp(k.Y, ly, [p[0] for p in right])
    u = np.clip((k.X - lx) / np.maximum(rx - lx, 1), 0, 1)
    y0, y1 = rows[0][2], rows[-1][2]
    fold = np.sin(u * 9.6 + (k.Y - y0) * 0.07 + 0.6)
    k.fill(on, SILK[2])
    k.fill(on & (fold < -0.45), SILK[1])
    k.fill(on & (fold > 0.72), SILK[3])
    k.fill(on & ((np.abs(u - 0.1) < 0.05) | (np.abs(u - 0.9) < 0.05)), P["brass"][2])
    v = (k.Y - y0) % 16 - 8  # 금실로 놓은 네 잎 꽃
    w = (u - 0.5) * (rx - lx)
    petal = np.minimum(np.hypot(np.abs(w) - 3, v), np.hypot(w, np.abs(v) - 3))
    k.fill(on & (petal < 1.9), P["brass"][3])
    k.fill(on & (np.hypot(w, v) < 1.1), SILK[1])
    if cut_bot:
        k.fill(on & (k.Y > y1 - 2.4), SILK[4])
    if cut_top:
        k.fill(on & (k.Y < y0 + 2), SILK[4])
    lay(f, k)


def scissorclash() -> list[Fx]:
    n = 10
    fs = frames(88, 72, n)
    # 손: (x, y, 크기, 벌림, 기울기)
    keys = {0: (19, 37, 0.72, 16, 0), 1: (24, 37, 0.9, 30, 0), 2: (26, 37, 1, 36, 0), 3: (29, 37, 1, -7, 0), 4: (29, 37, 1, -10, 0), 5: (27, 37, 0.96, -6, 0), 6: (21, 39, 0.8, 8, 6), 7: (14, 41, 0.55, 12, 12)}
    whole = [(47, 71, 4), (49, 73, 20), (47, 71, 38), (48, 72, 54), (46, 70, 68)]
    for k, f in enumerate(fs):
        if k < 3:
            w = 1.6 * sin(k * 1.8)
            silkcloth(f, [(a + w * (-1) ** i, b + w * (-1) ** i, y) for i, (a, b, y) in enumerate(whole)])
        else:
            t = k - 3
            up = [(48 + 1.2 * t, 71 + 1 * t, 4), (49 + 2.4 * t, 72 + 1.8 * t, 14), (47 + 4.2 * t, 71 + 3 * t - 1.4 * t, 24 - 0.6 * t), (48 + 5.2 * t, 72 + 1.6 * t, 34 - 1.4 * t)]
            dn = [(48 - 0.6 * t, 71 + 0.4 * t, 40 + 5 * t), (48 - 1.4 * t, 73 + 1.2 * t, 49 + 3.6 * t), (46 - 2.0 * t, 71 + 2.2 * t, 58 + 2 * t), (45 - 1.4 * t, 70 + 2.6 * t, 68 + 0.2 * t)]
            if t < 4:
                silkcloth(f, up, cut_bot=t < 3)
            else:  # 위 자락은 바람을 타고 말려 올라간다
                q = (0.84, 0.62, 0.42)[t - 4]
                x, y = ((73, 15), (75, 13), (78, 10))[t - 4]
                silkcloth(f, [(x - 11 * q, x + 9 * q, y - 9 * q), (x - 12 * q, x + 9 * q, y), (x - 8 * q, x + 12 * q, y + 9 * q)])
            if t < 4:
                silkcloth(f, dn, cut_top=t < 3)
            else:
                q = (0.8, 0.6, 0.4)[t - 4]
                silkcloth(f, [(57 - 18 * q, 57 + 18 * q, 64 - 7 * q), (57 - 24 * q, 57 + 20 * q, 65), (57 - 20 * q, 57 + 25 * q, 66 + 3 * q)])
        if k in keys:
            x, y, s, g, d = keys[k]
            scissorhand(f, x, y, s, g, d)
            if k in (0, 1):
                for dy in (-19, 19):
                    swish(f, (max(3, x - 24), y + dy), (x + 4, y + dy), 1.8, 0, WIND[1:])
        if k == 3:  # 닫히는 순간의 가로 섬광
            for a, b, w in (((40, 37), (86, 37), 3.4),):
                f.put(tube(f, dense([a, b], 0.6), ws(len(dense([a, b], 0.6)), spindle(w, 0.55))), SPARK, [0, 0.35, 0.65])
            fan(f, 62, 37, [(a, 21) for a in (-62, -118, 62, 118)], 3.4, SPARK, 5)
        if k == 4:
            for y0, y1 in ((31, 28), (43, 46)):
                swish(f, (74, y0), (86, y1), 2, 0, SPARK)
        if k >= 5:  # 잘려 나온 비단 조각
            t = k - 4
            for i, (a, v, s) in enumerate(((-66, 27, 3.6), (18, 23, 3.4), (128, 28, 3.2), (-24, 25, 2.8))):  # 왼쪽 위로 날리면 얼굴에 붙어 부리로 보인다
                x = 58 + v * cos(radians(a)) * (1 - 0.6**t)
                y = 38 + v * sin(radians(a)) * (1 - 0.6**t) + 0.34 * t * t
                z = s * (1 if t < 4 else 0.8 if t < 5 else 0.62)
                at = place(x, y, z, 35 * t + 80 * i)
                h = 0.35 + 0.65 * abs(cos(t * 0.9 + i * 1.3))
                g = Fx(f.w, f.h)
                on = shape(g, [at(-1.2, -h), at(1, -h * 0.8), at(1.3, h), at(-0.9, h * 0.8)])
                g.fill(on, SILK[2 + (t + i) % 2])
                g.fill(on & (turn(g, x, y, 35 * t + 80 * i)[1] > h * z * 0.2), P["brass"][2 + (t + i) % 2])
                lay(f, g)
    return fs


# ---------- 보: 덮어 누르는 손바닥 ----------

def palm(f: Fx, x: float, y: float, s: float, q: float, spread: float = 1, tone: Sequence[str] = MASK) -> None:
    """활짝 편 나무 손바닥. q만큼 땅으로 눕는다. 손바닥에 삼색 소용돌이가 그려져 있다"""
    at = lambda u, v: (x + u * s, y + v * s * q)  # noqa: E731
    w = s * (0.45 + 0.55 * q)
    block(f, rounded(at, -9, 10, 9, 26, 3), tone)
    cuff(f, at, -11, 11, 20)
    for a, ln in ((-27, 27), (-9, 31), (9, 30), (27, 25)):  # 네 손가락
        a *= spread
        b = (a * 0.5, -6)
        e = (b[0] + ln * sin(radians(a)), b[1] - ln * cos(radians(a)))
        limb(f, [at(*b), at(*e)], [5.2 * w, 5.4 * w, 4.6 * w], tone, tip=6.5 * s * (0.5 + 0.5 * q), joint=0.66)
    limb(f, [at(11, 9), at(21 * spread, 2), at(28 * spread, -8)], [6 * w, 5.6 * w, 4.8 * w], tone, tip=5.5 * s * (0.5 + 0.5 * q))
    on = block(f, rounded(at, -17, -13, 16, 18, 9), tone)
    k = Fx(f.w, f.h)
    dx, dy = (k.X - x) / s, (k.Y - y) / (s * q) - 2.4
    r = np.hypot(dx, dy)
    k.fill(on & (r < 10.4), tone[0])
    third = np.floor((np.degrees(np.arctan2(dy, dx)) + 13 * r) / 120) % 3
    for i, c in enumerate((P["red"][2], P["brass"][3], P["blue"][3])):
        k.fill(on & (r < 9.2) & (third == i), c)
    over(f, k)


def windring(f: Fx, x: float, y: float, rx: float, ry: float, w: float, rot: float, front: bool, arms: int = 4, span: float = 100, curl: float = 1) -> None:
    """둥글게 밀려나는 바람. 머리가 말린 결 여럿이 고리를 이룬다"""
    for i in range(arms):
        a1 = rot + 360 / arms * i
        mid = (a1 - span * 0.35) % 360
        if (mid < 180) != front:
            continue
        p = [polar(x, y, rx * (0.9 + 0.1 * t), a1 - span * (1 - t), ry / rx) for t in np.linspace(0, 1, 60)]
        # 나아가던 쪽 그대로 위로 감아 제 등에 얹는다. 거꾸로 꺾으면 숫자처럼 보인다
        h = float(np.arctan2(p[-1][1] - p[-3][1], p[-1][0] - p[-3][0]))
        r0, side, head = w * 1.9 * curl, 1 if (a1 + 35) % 360 < 235 else -1, [p[-1]]  # 어느 자리에서나 고리 안쪽으로 감는다
        for t in np.linspace(0, 1, 70):
            r_ = r0 * (1 - 0.66 * t)
            h += side * 5.9 / 70
            head.append((head[-1][0] + r_ * 5.9 / 70 * cos(h), head[-1][1] + r_ * 5.9 / 70 * sin(h)))
        q = dense(p + head, 0.6)
        f.put(tube(f, q, ws(len(q), lambda t: w * (min(1, 0.1 + t * 1.7) if t < 0.7 else 1 - 0.65 * (t - 0.7) / 0.3))), WINDY, [0, 0.2, 0.42, 0.7])


WINDY = [P["teal"][1], P["teal"][2], P["teal"][3], WHITE]


def palmclash() -> list[Fx]:
    n = 11
    fs = frames(96, 80, n)
    cx, gy = 48, 66
    # 손: (y, 크기, 눕힘, 벌림)
    keys = {0: (30, 0.62, 0.95, 0.8), 1: (33, 0.86, 0.8, 0.95), 2: (40, 1.1, 0.5, 1.1), 3: (43, 1.2, 0.34, 1.2), 4: (43, 1.2, 0.36, 1.2), 5: (39, 1.08, 0.46, 1.1), 6: (30, 0.8, 0.62, 1), 7: (21, 0.5, 0.75, 0.9)}
    # 고리: (가로, 세로, 굵기, 도는 각)
    rings = {3: (24, 8, 3.8, 10, 100), 4: (31, 10, 4.4, 22, 100), 5: (34.5, 11, 4.3, 34, 100), 6: (36, 11, 3.9, 46, 96), 7: (37.5, 10.6, 3.4, 58, 84), 8: (39, 10, 2.9, 70, 66), 9: (40.5, 9.4, 2.4, 82, 46), 10: (42, 9, 1.8, 94, 30)}
    for k, f in enumerate(fs):
        if k in rings:
            rx, ry, w, rot, span = rings[k]
            windring(f, cx, gy, rx, ry, w, rot, False, 4, span)
        if k in keys:
            y, s, q, sp = keys[k]
            if k in (0, 1, 2):
                for dx in (-26, 26, -34, 34):
                    x = cx + dx * s
                    swish(f, (x, max(2, y - 26 * s)), (x, y + 2), 2, 0, WINDY)
            palm(f, cx, y, s, q, sp)
        if k in rings:
            windring(f, cx, gy, rx, ry, w, rot, True, 4, span)
    return fs


# ---------- 상모의 긴 끈 ----------

def ribbon(f: Fx, pts: Sequence[Pt], w: float, twist: Callable[[float], float], tail: float = 0.12) -> None:
    """납작한 흰 끈. twist는 자리마다 뒤집힌 각이고 옆으로 서면 가늘어진다"""
    p = dense(pts, 0.5)
    n = len(p)
    side = [cos(twist(i / n)) for i in range(n)]
    wid = [w * (0.4 + 0.6 * abs(side[i])) * min(1, 0.25 + i / n / tail) for i in range(n)]
    k = Fx(f.w, f.h)
    on, u, s, lit = strip(k, p, wid)
    front = np.interp(s, np.linspace(0, s.max(), n), side) > 0
    shade(k, on & front, lit, (P["ivory"][2], P["ivory"][3], WHITE), [0.0, 0.42])
    shade(k, on & ~front, lit, (P["steel"][2], P["steel"][3], P["steel"][4]), [0.0, 0.42])
    lay(f, k)


def sangmo(f: Fx, x: float, y: float, s: float, deg: float) -> None:
    """끈이 달린 꼭지. 놋구슬을 단 붉은 종이꽃"""
    for i in range(6):
        px, py = polar(x, y, 4.4 * s, deg + 60 * i)
        k = Fx(f.w, f.h)
        e = np.hypot(k.X - px, k.Y - py)
        k.fill(e < 3.1 * s, P["red"][1])
        k.fill(e < 2.6 * s, P["red"][2])
        k.fill(np.hypot(k.X - px + s, k.Y - py + s) < 1.3 * s, P["red"][3])
        lay(f, k)
    k = Fx(f.w, f.h)
    e = np.hypot(k.X - x, k.Y - y)
    k.fill(e < 3 * s, P["brass"][1])
    k.fill(e < 2.4 * s, P["brass"][2])
    k.fill(np.hypot(k.X - x + 0.8 * s, k.Y - y + 0.8 * s) < 1.2 * s, P["brass"][3])
    lay(f, k)


def streamer() -> list[Fx]:
    n = 12
    fs = frames(128, 88, n)
    cx, cy = 64, 45
    # (꼭지의 각, 끈이 감긴 각, 바깥 반지름, 끈 끝의 반지름 비율, 굵기)
    keys = [(200, 230, 22, 0.2, 2.4), (272, 330, 34, 0.18, 2.7), (344, 430, 45, 0.2, 3), (416, 520, 52, 0.24, 3.2), (488, 580, 54, 0.3, 3.3), (560, 600, 55, 0.36, 3.3), (632, 580, 55, 0.44, 3.2), (700, 500, 55, 0.56, 3.1), (752, 380, 54, 0.7, 3)]
    for k, f in enumerate(fs):
        if k < 9:
            a1, span, r, r0, w = keys[k]
            wob = min(1, r / 50)

            def at(t: float) -> Pt:
                rad = r * (r0 + (1 - r0) * t) + 1.9 * wob * sin(t * span / 17 - k * 1.3) * (1 - t) ** 0.5
                return polar(cx, cy, rad, a1 - span * (1 - t), 0.66)

            p = [at(t) for t in np.linspace(0, 1, 400)]
            if 1 <= k < 8:  # 꼭지가 지나간 바깥의 바람 결
                q = [polar(cx, cy, min(r + 6, 61), a1 - 78 + 62 * t, 0.68) for t in np.linspace(0, 1, 60)]
                f.put(tube(f, q, ws(60, spindle(2.2, 0.75))), WIND[1:], [0, 0.3, 0.55, 0.8])
            ribbon(f, p, w, lambda t: 0.4 - (1 - t) * span / 80, 0.06)
            sangmo(f, *p[-1], 0.72 + 0.28 * wob, a1)
        else:  # 돌던 힘으로 오른쪽 위로 풀려 날아간다
            t = k - 9
            x, y, ln, z = ((103, 27, 88, 0.94), (112, 17, 60, 0.7), (118, 11, 32, 0.46))[t]
            p = [(x - ln * (1 - q), y + ln * 0.5 * (1 - q) ** 1.3 + 7 * z * (1 - q) ** 0.5 * sin(q * 11 + t)) for q in np.linspace(0, 1, 160)]
            ribbon(f, p, 3.2 * z, lambda q: 0.4 - (1 - q) * 5)
            sangmo(f, x, y, z, 40 * t)
    return fs


# ---------- 쉰 소리 ----------

VOICE = [P["brass"][1], P["brass"][2], P["brass"][3], P["fire"][4], WHITE]  # 붉은 테를 두르면 토막이 불꽃으로 보인다
HUSKY = [P["dirt"][2], P["dirt"][4], P["paper"][2], P["paper"][3]]
CHAFF = [P["ivory"][1], P["ivory"][2], P["ivory"][3], WHITE]
GILT = [P["brass"][0], P["brass"][1], P["brass"][2], P["brass"][3], P["fire"][4]]
HORN = [P["brass"][1], P["fox"][2], P["fire"][3], P["brass"][3], P["fire"][4]]
CREST = [P["red"][0], P["red"][1], P["red"][2], P["red"][3], P["rose"][2]]


def crowhead(f: Fx, x: float, y: float, s: float, gape: float, deg: float, shut: bool) -> None:
    """오른쪽으로 우는 수탉의 머리. 목에 흰 수건을 둘렀다. gape는 부리가 벌어진 각"""
    at = place(x, y, s, deg)
    g = Fx(f.w, f.h)  # 왕의 볏처럼 손가락 같은 갈래로 솟는다
    for u, v, du, dv in ((-6.6, -5, -3, -7.4), (-3.4, -7, -1.4, -9.4), (0.6, -7, 1.6, -8.6), (3.8, -5.4, 3.6, -5.4)):
        p = [at(u + du * t, v + dv * t) for t in np.linspace(0, 1, 20)]
        on, _, _, lit = strip(g, p, ws(20, lambda t: (2.5 - 1.0 * t) * s))
        shade(g, on, lit, CREST[1:4], [0.0, 0.62])
    lay(f, g)
    for side, v0 in ((1, 3.4), (-1, 0.4)):  # 아래 부리를 먼저 그린다
        up = lambda u, v: at(*spin([(u, v)], (4, 2), side * gape * (0.42 if side > 0 else 0.58))[0])  # noqa: B023, E731
        if side > 0:
            if gape > 8:
                g = Fx(f.w, f.h)
                g.fill(shape(g, [at(3, -3), up(11, 1.6), up(10, 3), at(3, 6)]), CREST[1])
                lay(f, g)
            block(f, [up(3, 2.4), up(12.5, 2.4), up(10, 5.4), up(3, 7)], HORN)
        else:
            block(f, smooth([up(3, -4.6), up(9, -3.4), up(16, 2.4), up(14.6, 4.4), up(11, 1.8), up(3, 1.8), up(3, -4.6)], 5), HORN)
    block(f, smooth([at(-8, 14), at(-9.6, 4), at(-8, -5), at(-1, -8.6), at(5.4, -5), at(6.6, 2), at(4.6, 8), at(5, 14), at(-8, 14)], 6), GILT)
    g = Fx(f.w, f.h)  # 목깃의 결과 붉은 얼굴
    for u, v in ((-7, 1), (-5.4, 6), (-7, 9)):
        g.fill(tube(g, [at(u + 2 * t, v + 3.4 * t) for t in np.linspace(0, 1, 20)], ws(20, spindle(1.1, 0.4))) > 0, GILT[1])
    c = at(1.2, -0.6)
    e = np.hypot((g.X - c[0]) / 1.05, g.Y - c[1])
    g.fill(e < 5.2 * s, CREST[1])
    g.fill(np.hypot((g.X - c[0] + 0.6 * s) / 1.05, g.Y - c[1] + 0.8 * s) < 4.6 * s, CREST[2])
    over(f, g)
    block(f, rounded(at, -10.6, 11, 6.6, 17.4, 3), [P["ivory"][1], P["ivory"][2], P["ivory"][3], WHITE, WHITE])
    for u in (6.6, 3):  # 두 갈래로 늘어진 턱볏
        limb(f, [at(u - 0.6, 5.4), at(u, 11.6)], [1.8 * s, 2.5 * s], CREST, False)
    c = at(0.8, -1.4)
    if shut:
        p = [at(-2.4 + 5 * t, -1.6 + 1.8 * sin(pi * t)) for t in np.linspace(0, 1, 16)]
        f.put(tube(f, p, [0.8] * 16), [INK], [0])
    else:
        e = np.hypot(f.X - c[0], f.Y - c[1])
        f.fill(e < 2.6 * s, WHITE)
        f.fill(np.hypot(f.X - c[0] - 0.6 * s, f.Y - c[1]) < 1.6 * s, INK)


def hoarsecrow() -> list[Fx]:
    n = 12
    fs = frames(112, 72, n)
    cx, cy = 14, 34
    # (나오는 때, 마지막 반지름, 반각, 두께, 토막의 경계)
    waves = [(1, 84, 25, 5, (-25, -13, -4, 7, 15, 25)), (2.6, 62, 29, 4.6, (-29, -16, -3, 9, 29)), (4.2, 41, 35, 4, (-35, -14, 9, 35))]
    # 머리: (크기, 벌린 부리, 기울기, 감은 눈, 옆으로 밀린 정도)
    head = [(0.94, 0, 6, False, 0), (1.14, 64, -14, False, 2), (1.1, 50, -10, False, 1), (1.14, 66, -14, False, 2), (1.1, 46, -8, False, 1), (1.14, 62, -13, True, 2), (1.1, 38, -6, True, 1), (1.1, 26, 6, True, 2), (1.04, 16, 12, True, 2), (0.9, 6, 14, True, 1), (0.7, 0, 14, True, 0), (0.48, 0, 14, True, 0)]
    for k, f in enumerate(fs):
        for i, (born, far, half, w, cuts) in enumerate(waves):
            t = k - born
            if t < 0 or t > 7.4:
                continue
            r = 17 + (far - 17) * (1 - 0.55 ** (t + 0.3)) + max(0, t - 3)
            slip = min(1, max(0, (t - 0.5) / 1.8))
            wear = max(0, (t - 2.6) / 1.8)  # 끊긴 토막이 가늘고 짧아지는 정도. 오래 남기면 깃털이 흩날리는 것으로 보인다
            m = len(cuts) - 1
            rad = np.hypot(f.X - cx, f.Y - cy)
            ang = np.degrees(np.arctan2(f.Y - cy, f.X - cx))
            for j in range(m):
                a0, a1 = cuts[j], cuts[j + 1]
                side = 1 if (i + j) % 2 else -1
                rr = r + side * 4 * slip + (1.6 * wear * side)
                mid = (a0 + a1) / 2
                if wear < 1:  # 이어졌던 물결이 어긋나며 끊어진다. 끊긴 자리는 비스듬히 이가 나간다
                    u = (rad - rr) / (w * min(1, 0.6 + 0.3 * t) * (1 - 0.62 * wear))
                    jag = (1.7 * np.abs(((rad - rr) % 4) - 2) - 1.7 + 0.8 * (rad - rr)) * 57 / r * min(1, slip * 2)
                    pad = (1.1 * slip + 0.34 * wear * (a1 - a0) * r / 57) * 57 / r
                    lo = a0 + (pad if j else 0) + jag * (j > 0)
                    hi = a1 - (pad if j < m - 1 else 0) + jag * (j < m - 1)
                    thin = np.clip(np.minimum((ang + half) if j == 0 else 99, (half - ang) if j == m - 1 else 99) / 7, 0.05, 1)  # 고리의 두 끝은 뾰족하다
                    v = np.where((ang > lo) & (ang < hi), 1 - np.abs(u) / thin, -9)
                    f.put(v, VOICE if t < 2.6 else [HUSKY[0], HUSKY[1], HUSKY[2], HUSKY[3], WHITE], [0, 0.18, 0.38, 0.6, 0.8])
                if t >= 2.4 and j and (j % 2 or m < 4):  # 끊긴 틈에서 먼지가 새어 나와 가라앉는다
                    q = t - 2.4
                    x, y = polar(cx, cy, r + 2, a0)
                    size = (2.6, 3.8, 4.2, 3.6, 2.8, 2)[min(5, int(q))]
                    x, y = x + 1.6 * q, y + 0.9 * q * q
                    if y < 65 and x < 104:
                        puff(f, [(x, y, size), (x + size * 1.1, y + size * 0.5, size * 0.66), (x - size * 1.0, y + size * 0.6, size * 0.54)], CHAFF, 2160 + 7 * i + j, 1.8)
        s, gape, deg, shut, dx = head[k]
        crowhead(f, 14.6 + dx, 38 + (0 if k < 7 else 2), s, gape, deg, shut)
        if k in (8, 9, 10):  # 마지막에 새어 나온 기침 한 점
            q = k - 8
            puff(f, [(34 + 4 * q, 43 - 2 * q, (3, 3.6, 2.6)[q]), (38 + 4.4 * q, 41 - 2 * q, (2, 2.4, 1.8)[q])], CHAFF, 2190, 1.6)
    return fs


# ---------- 깃털 왕관 ----------

PLUMES = [[P["brass"][0], P["brass"][1], P["brass"][2], P["brass"][3]], [P["water"][0], P["teal"][0], P["teal"][1], P["teal"][3]], [P["red"][0], P["red"][1], P["red"][2], P["red"][3]]]


def quill(f: Fx, x: float, y: float, ln: float, wd: float, deg: float, ramp: Sequence[str], bend: float = 0, face: float = 1) -> None:
    """긴 깃. (x, y)는 깃대 끝이고 deg 쪽으로 뻗으며 끝이 둥글게 휜다. face는 보이는 너비"""
    p = [(polar(x, y, ln * t, deg + bend * t)) for t in np.linspace(0, 1, 50)]
    k = Fx(f.w, f.h)
    prof = lambda t: 0.55 if t < 0.24 else wd * max(0.3, abs(face)) * min(1, (t - 0.18) * 2.6) ** 0.8 * (1 - max(0, (t - 0.6) / 0.42) ** 1.6) ** 0.7  # noqa: E731
    on, u, s, lit = strip(k, p, ws(50, prof))
    vane = on & (s > ln * 0.2)
    k.fill(on, ramp[3])
    k.fill(vane, ramp[1])
    k.fill(vane & (u < 0), ramp[2])
    barb = (s - np.abs(u) * wd * 1.1) % 5.2 < 1
    k.fill(vane & barb, ramp[0])
    k.fill(vane & barb & (u < 0), ramp[1])
    k.fill(vane & (np.abs(u) < 0.62 / max(wd * abs(face), 1)), ramp[3])
    lay(f, k)


def tumblecock(f: Fx, x: float, y: float, s: float, deg: float, q: float = 1) -> None:
    """거꾸로 넘어진 큰 닭. 둥근 몸, 폭포 같은 꼬리, 하늘을 찌른 외다리"""
    base = place(x, y, s, deg)
    at = lambda u, v: base(u * (2 - q) ** 0.8, v * q)  # noqa: E731
    for i, (b, h) in enumerate(((-30, 6), (-31, -3), (-27, -12))):
        p = bez(at(-10, 2 - 2 * i), at(-24, -12 - 4 * i), at(b, h), 40)
        limb(f, p, [4 * s, 4.4 * s, 2.4 * s], [P["water"][0], P["teal"][0], P["teal"][1], P["teal"][2], P["teal"][3]], False)
    leg = [at(-2, -10), at(-5, -20), at(1, -29)]
    limb(f, leg, 1.7 * s, [P["brass"][0], P["brass"][1], P["brass"][2], P["brass"][3], P["fire"][4]], False)
    for a in (-160, -95, -30):
        e = at(1, -29)
        limb(f, [e, polar(*e, 7 * s, a + deg)], [1.6 * s, 1.1 * s], [P["brass"][0], P["brass"][1], P["brass"][2], P["brass"][3], P["fire"][4]], False)
    k = Fx(f.w, f.h)  # 볏
    for u, v, r in ((25, 6, 3.4), (27, 1, 3.4), (26, -4, 3)):
        c = at(u, v)
        k.fill(np.hypot(k.X - c[0], k.Y - c[1]) < r * s, P["red"][2])
        k.fill(np.hypot(k.X - c[0] + s, k.Y - c[1] + s) < r * s * 0.5, P["red"][3])
    lay(f, k)
    k = Fx(f.w, f.h)  # 머리
    c = at(19, 3)
    e = np.hypot(k.X - c[0], k.Y - c[1])
    k.fill(e < 7 * s, P["brass"][1])
    k.fill(np.hypot(k.X - c[0] + s, k.Y - c[1] + s) < 5.8 * s, P["brass"][2])
    k.fill(np.hypot(k.X - c[0] + 2 * s, k.Y - c[1] + 2.4 * s) < 3 * s, P["brass"][3])
    lay(f, k)
    k = Fx(f.w, f.h)
    k.fill(shape(k, [at(21, 8), at(27, 13), at(17, 10)]), P["fire"][2])
    lay(f, k)
    a, b = at(20.6, 1), at(23.6, 5)
    f.put(tube(f, dense([a, b]), [0.8] * 99), [INK], [0])
    a, b = at(23.8, 1.6), at(20.4, 4.6)
    f.put(tube(f, dense([a, b]), [0.8] * 99), [INK], [0])
    k = Fx(f.w, f.h)  # 몸통
    u, v = turn(k, x, y, deg)
    e = np.hypot(u / (16.5 * s * (2 - q) ** 0.8), v / (13.5 * s * q))
    lit = -(0.42 * (k.X - x) + 0.66 * (k.Y - y)) / (15 * s) + 0.5 * np.sqrt(np.clip(1 - e * e, 0, 1))
    shade(k, e < 1, lit, [P["lacquer"][0], P["lacquer"][1], P["lacquer"][2], P["lacquer"][3], P["lacquer"][4]], [-0.22, 0.12, 0.55, 0.95])
    row = np.floor(v / (4.6 * s))
    du = (u + 3 * s * (row % 2)) % (6 * s) - 3 * s
    seam = np.abs(v - row * 4.6 * s - (4 * s - 0.3 * du * du / s)) < 0.6
    k.fill((e < 0.92) & seam, P["lacquer"][1])
    k.fill((e < 0.92) & seam & (lit > 0.55), P["lacquer"][2])
    # 하늘을 보고 드러난 흰 배. 없으면 붉은 항아리로, 몸 밖으로 부풀리면 밥그릇으로 보인다
    hem = (0.2 * s + 1.7 * s * np.abs(np.sin(u * 0.62 / s)) - 0.05 * (u + 2 * s) ** 2 / s) * q
    belly = (e < 1) & (v < hem)
    k.fill(belly, P["ivory"][3])
    k.fill(belly & (v > hem - 1.8 * s), P["ivory"][2])
    k.fill(belly & (lit > 0.95), WHITE)
    lay(f, k)


def featherfall() -> list[Fx]:
    n = 12
    fs = frames(120, 88, n)
    cx, gy = 60, 78
    # 왕관의 깃: (땅에서의 각, 솟는 빠르기, 길이, 빛깔)
    ring = [(205, 0.94, 22, 0), (237, 1.04, 23, 1), (270, 1.04, 24, 0), (303, 1.04, 23, 2), (335, 0.94, 22, 1), (172, 0.78, 21, 2), (142, 0.86, 24, 1), (111, 0.9, 25, 2), (69, 0.9, 25, 0), (38, 0.86, 24, 2), (8, 0.78, 21, 0)]
    # 몸: (x, y, 크기, 기울기, 눌림)
    keys = {0: (42, 27, 0.62, -50, 1), 1: (52, 45, 0.86, -26, 1), 2: (cx, 68, 1.06, 0, 0.66), 3: (cx, 65, 1, 0, 0.86), 4: (76, 46, 0.78, 28, 1), 5: (92, 27, 0.52, 70, 1), 6: (103, 14, 0.3, 110, 1)}

    def crown(f: Fx, k: int, front: bool) -> None:
        t = k - 2
        for i, (a, v, ln, c) in enumerate(ring):
            if (a % 360 < 180) != front:
                continue
            ca, sa = cos(radians(a)), sin(radians(a))
            if t <= 4:
                out = (14, 21, 27, 32, 36)[t]
                up = (4, 14, 25, 33, 34)[t] * v
                x, y = cx + out * ca, gy - 5 + out * 0.3 * sa - up
                size = (0.7, 0.95, 1, 1, 0.98)[t]
                quill(f, x, y, ln * size, 3.5 * size, -90 + (30 + 5 * t) * ca, PLUMES[c], (24 + 8 * t) * ca)
            else:  # 하나씩 뒤집히며 내려와 바닥에 눕는다
                q = t - 4
                if i % 5 == 4 and q > 1 or i % 3 == 1 and q > 3:
                    continue
                size = (0.94, 0.88, 0.8, 0.7, 0.56)[min(q - 1, 4)]
                L = ln * size
                x = min(max(cx + (37 + 1.6 * q) * ca + 5 * sin(q * 1.7 + i), 14), 106)  # 깃의 가운데
                y = gy - 14 + 33 * 0.3 * sa - 34 * v + 6 * q + 1.5 * q * q + (i % 3) * 1.6 * q
                floor_ = gy + 1 - (i % 3) * 2.4
                deg = -90 + 50 * ca + (34 * q) * (1 if ca > 0 else -1) + 20 * sin(q * 1.9 + i)
                if y > floor_ - L * 0.32:
                    y, deg = min(y, floor_), (8 if ca > 0 else 172) + 7 * (i % 3 - 1)
                a0, b0 = x - L * 0.5 * cos(radians(deg)), y - L * 0.5 * sin(radians(deg))
                quill(f, a0, b0, L, 3.4 * size, deg, PLUMES[c], 16 * (1 if ca > 0 else -1), 0.55 + 0.45 * abs(cos(q * 1.2 + i)))

    for k, f in enumerate(fs):
        if k >= 2:
            crown(f, k, False)
            if k < 4:  # 막 솟을 때 앞 깃까지 몸에 덮이면 화분으로 보인다. 몸 뒤에서 피어오르게 한다
                crown(f, k, True)
        if k in (0, 1):
            x, y, s, *_ = keys[k]
            for dx, dy in ((-18, -9), (-6, -17), (8, -18)):
                a = (x + dx * s, y + dy * s)
                b = (a[0] - 9 * s, max(2, a[1] - 15 * s))
                swish(f, b, a, 2, 0, WIND[1:])
        if k in (2, 3, 4):  # 쿵 울린 땅
            loop(f, cx, gy, (44, 51, 55)[k - 2], (6.4, 7, 7)[k - 2], (2.6, 2, 1.3)[k - 2], WIND[1:], [0, 0.3, 0.55, 0.8])
        if k in keys:
            tumblecock(f, *keys[k])
        if 2 <= k <= 8:  # 쿵 하고 밀려난 먼지
            r = (6, 7.4, 7, 6, 4.8, 3.6, 2.4)[k - 2]
            for side in (-1, 1):
                x = cx + side * (37 + 2.9 * (k - 2))
                puff(f, [(x, gy - 1, r), (x + side * r * 0.95, gy + 2, r * 0.7), (x - side * r * 0.9, gy + 2.6, r * 0.66)], DUST, 2180 + side, 2)
        if k >= 4:
            crown(f, k, True)
    return fs


# ---------- 짚공을 무는 개 ----------

FUR = [P["night"][0], P["hair"][0], P["steel"][0], P["steel"][1], P["steel"][2]]
SNOUT = [P["ivory"][0], P["ivory"][1], P["ivory"][2], P["ivory"][3], WHITE]
GUM = [P["red"][0], P["red"][1], P["rose"][1], P["rose"][2]]


def strawball(f: Fx, x: float, y: float, r: float, deg: float, flat: float = 1) -> None:
    """새끼를 둘둘 감아 만든 짚공"""
    u, v = turn(f, x, y, deg)
    e = np.hypot((f.X - x) / r, (f.Y - y) / (r * flat))
    k = Fx(f.w, f.h)
    on = e < 1
    lit = -(0.45 * (k.X - x) + 0.66 * (k.Y - y)) / r + 0.55 * np.sqrt(np.clip(1 - e * e, 0, 1))
    shade(k, on, lit, [P["dirt"][2], P["dirt"][3], P["dirt"][4], P["dirt"][5], P["paper"][3]], [-0.2, 0.12, 0.6, 1.0])
    k.fill(on & ((u * 0.9 + v * 0.4) % (r * 0.36) < 1), P["dirt"][3])
    # 왕이 문 공과 같은 누런 새끼줄 세 바퀴. 고르게 감으면 털실 뭉치로 보인다
    for a in (np.abs(v - r * 0.12 + u * u / (r * 2.6)), np.abs(u + r * 0.2 - v * v / (r * 2.2)), np.abs((u + v) * 0.72 - r * 0.42)):
        band = on & (a < max(1.5, r * 0.17))
        k.fill(band, P["fox"][1])
        k.fill(band & (a < max(0.9, r * 0.1)) & ((u - v) % 3 < 1.9), P["fox"][2])
        k.fill(on & (a >= max(1.5, r * 0.17)) & (a < max(1.5, r * 0.17) + 0.8), P["dirt"][1])
    lay(f, k)
    for i in range(3):  # 삐져나온 짚. 곧고 고르게 두르면 가시 돋은 공이 된다
        b = deg + (20, 60, 200)[i]
        p = bez(polar(x, y, r * 0.8, b, flat), polar(x, y, r * 1.25, b + 6, flat), polar(x, y, r * 1.3, b + 24, flat), 20)
        f.put(tube(f, p, [0.8] * 20), [P["dirt"][5]], [0])


def fang(f: Fx, at: Callable[[float, float], Pt], u: float, v: float, w: float, h: float, lean: float = 0) -> None:
    """이빨 하나. (u, v)는 잇몸 쪽 가운데, h가 0보다 작으면 위로 솟는다"""
    k = Fx(f.w, f.h)
    pts = [at(u - w, v), at(u - w * 0.95, v + h * 0.4), at(u - w * 0.3 + lean, v + h * 0.94), at(u + w * 0.2 + lean, v + h), at(u + w * 0.6 + lean * 0.6, v + h * 0.72), at(u + w, v + h * 0.35), at(u + w, v)]
    on = shape(k, pts)
    if not on.any():
        return
    x0, x1 = k.X[on].min(), k.X[on].max()
    t = (k.X - x0) / max(1, x1 - x0)
    k.fill(on, P["ivory"][3])
    k.fill(on & (t < 0.45), WHITE)
    k.fill(on & (t > 0.72), P["ivory"][2])
    lay(f, k)


def doghead(f: Fx, x: float, y: float, s: float, gape: float, ball: float = 0, smile: bool = False, deg: float = 0) -> None:
    """왼쪽을 보는 개의 머리. 삼색 털. (x, y)는 입아귀, gape는 벌린 각, ball은 문 공의 반지름"""
    root = place(x, y, s, deg)
    up = lambda u, v: root(u * cos(radians(gape * 0.62)) - v * sin(radians(gape * 0.62)), u * sin(radians(gape * 0.62)) + v * cos(radians(gape * 0.62)))  # noqa: E731
    dn = lambda u, v: root(u * cos(radians(-gape * 0.38)) - v * sin(radians(-gape * 0.38)), u * sin(radians(-gape * 0.38)) + v * cos(radians(-gape * 0.38)))  # noqa: E731
    block(f, smooth([up(4, -22), up(4, -32), up(8, -39), up(13, -31), up(17, -22), up(4, -20)], 6), FUR)  # 뒤쪽 귀
    # 아래턱
    block(f, smooth([dn(6, -4), dn(-22, 0), dn(-28, 3), dn(-26, 9), dn(-10, 13), dn(8, 13), dn(16, 4), dn(6, -4)], 6), SNOUT)
    k = Fx(f.w, f.h)
    k.fill(shape(k, [dn(2, -4), dn(-25, 0), dn(-26, 3), dn(2, 3)]), GUM[1])
    lay(f, k)
    if gape > 8:
        k = Fx(f.w, f.h)  # 혀
        t = [dn(2, -2), dn(-10, -5), dn(-21, -2)]
        on, u, s_, lit = strip(k, smooth(t, 14), [3.4 * s] * 29)
        shade(k, on, lit, GUM[1:], [0.0, 0.5])
        lay(f, k)
    for u, w, h in ((-24, 2.6, -8.5), (-17, 1.9, -4.6), (-11.5, 2, -4.6), (-5.4, 2.2, -5)):
        fang(f, dn, u, 1.6, w, h)
    if ball:
        c = root(-20, -3)
        strawball(f, *c, ball * s, 30, 0.9)
    # 위턱과 머리
    for u, w, h in ((-23, 2.8, 9.5), (-16.4, 2, 5), (-10.6, 2.1, 5), (-4.6, 2.3, 5.6)):
        fang(f, up, u, -2.6, w, h)
    k = Fx(f.w, f.h)
    k.fill(shape(k, [up(4, -6), up(-28, -6), up(-28, -1.8), up(4, -1.8)]), GUM[2])
    lay(f, k)
    block(f, smooth([up(24, 10), up(28, -4), up(26, -18), up(14, -27), up(0, -24), up(-8, -16), up(-24, -14), up(-31, -10), up(-30, -4), up(-12, -3.6), up(2, -2), up(8, 8), up(16, 13), up(24, 10)], 6), FUR)
    block(f, smooth([up(-30, -9), up(-20, -11), up(-6, -10), up(4, -4), up(9, 6), up(2, 0), up(-12, -3), up(-30, -3.4), up(-30, -9)], 6), SNOUT)
    g = Fx(f.w, f.h)  # 이마의 흰 줄과 볼의 누런 털
    g.fill(shape(g, smooth([up(-9, -13), up(-5, -19.6), up(0, -24), up(3.6, -24.4), up(-0.6, -18), up(-3, -9), up(-9, -13)], 5)), P["ivory"][3])
    cheek = shape(g, smooth([up(5, -5), up(10, -6), up(14, -1), up(16.6, 7), up(15, 13), up(8.6, 5), up(5, -5)], 6))  # 크게 두르면 늘어진 귀로 보인다
    g.fill(cheek, P["fox"][1])
    g.fill(cheek & (np.hypot(g.X - up(8, -3)[0], g.Y - up(8, -3)[1]) < 5 * s), P["fox"][2])
    keep = f.a[..., 3] > 0
    g.cut(~keep)
    over(f, g)
    k = Fx(f.w, f.h)  # 코
    c = up(-29, -12)
    k.fill(np.hypot((k.X - c[0]) / 1.2, k.Y - c[1]) < 3.7 * s, INK)
    k.fill(np.hypot(k.X - c[0] + s, k.Y - c[1] + 1.3 * s) < 1.2 * s, P["night"][4])
    lay(f, k, None)
    c = up(9.4, -20)  # 눈 위의 누런 점
    k = Fx(f.w, f.h)
    k.fill(np.hypot((k.X - c[0]) / 1.3, k.Y - c[1]) < 2.7 * s, P["fox"][2])
    over(f, k)
    c = up(6.4, -13.4)
    if smile:
        p = [(c[0] + 3.6 * s * cos(radians(a)), c[1] + s + 3.4 * s * sin(radians(a))) for a in np.linspace(190, 350, 24)]
        f.put(tube(f, p, [1.0] * 24), [WHITE], [0])
    else:
        e = np.hypot(f.X - c[0], f.Y - c[1])
        f.fill(e < 3.4 * s + 0.9, INK)
        f.fill(e < 3.4 * s, WHITE)
        f.fill(np.hypot(f.X - c[0] + 0.9 * s, f.Y - c[1]) < 2 * s, INK)
    block(f, smooth([up(14, -20), up(12, -31), up(17, -40), up(23, -31), up(26, -18), up(14, -20)], 6), FUR)  # 앞쪽 귀
    k = Fx(f.w, f.h)
    k.fill(shape(k, [up(17, -22), up(16, -30), up(18, -35), up(21, -29), up(22, -21)]), P["rose"][0])
    over(f, k)


def ballcatch() -> list[Fx]:
    n = 10
    fs = frames(72, 64, n)
    # 개: (입아귀 x, y, 크기, 벌린 각, 문 공, 눈웃음, 기울기)
    keys = {0: (53, 42, 0.5, 26, 0, False, 0), 1: (47, 42, 0.62, 52, 0, False, 0), 2: (41.6, 42, 0.73, 64, 0, False, 0), 3: (41, 42, 0.86, 40, 12, True, 0), 4: (42, 43, 0.86, 33, 12, True, -6), 5: (40, 41, 0.86, 38, 12, True, 4), 6: (42, 43, 0.86, 33, 12, True, -5), 7: (45, 43, 0.74, 35, 12, True, 2), 8: (51, 43, 0.58, 35, 12, True, 0), 9: (56, 44, 0.38, 35, 12, True, 0)}
    for k, f in enumerate(fs):
        if k < 3:
            x, y = ((10, 21), (18, 26), (27, 36))[k]
            for d in (-6, 0, 6):
                a = (max(2, x - 15 + abs(d)), y - 9 + d)
                if k:
                    swish(f, a, (x - 4, y + d * 0.8), 1.8, 0, WIND[1:])
            if k < 2:
                strawball(f, x, y, 7.4 + k, 60 * k)
        if k == 3:
            fan(f, 25, 40, [(a, 23) for a in (-150, -174, 162, 138, 114)], 3.4, SPARK, 0, 0.5)
        doghead(f, *keys[k])
        if k == 2:
            strawball(f, 25, 36, 9.6, 120)
        if k in (4, 5, 6, 7):  # 씹혀 튀는 지푸라기
            t = k - 3
            for i, (a, v) in enumerate(((-146, 24), (-108, 27), (178, 24), (140, 24))):
                x, y = 26 + v * cos(radians(a)) * (0.6 + 0.18 * t), 40 + v * sin(radians(a)) * (0.6 + 0.18 * t) + 0.7 * t * t
                strawbit(f, max(x, 5), min(max(y, 5), 59), (8, 7, 6, 5)[t - 1], a + 50 * t)
    return fs


# ---------- 모두를 덮치는 이빨 ----------

def jaws(f: Fx, side: int, y: float, z: float, cx: float = 64) -> None:
    """앞에서 본 큰 이빨 한 줄. side 1은 윗니, -1은 아랫니. y는 가운데 잇몸 줄. 양 끝이 위로 말려 웃는 모양이다"""
    bow = lambda u: -15 * (abs(u) / 56) ** 2.2  # noqa: E731
    at = lambda u, v: (cx + u * z, y + (bow(u) + v * side) * z)  # noqa: E731
    us = np.linspace(-58, 58, 140)
    # 입술. 바깥은 검은 털 결, 안은 붉은 잇몸
    k = Fx(f.w, f.h)
    tuft = np.random.default_rng(2203 + side).uniform(0.4, 3.2, 30)  # 고르게 물결치면 지퍼나 톱날로 보인다
    outer = [at(u, -8.4 + 3 * (abs(u) / 58) ** 2 - tuft[i // 5] * (1 - (i % 5) / 5) * (1 - 0.6 * (abs(u) / 58))) for i, u in enumerate(us)]
    k.fill(shape(k, outer + [at(u, 0) for u in us[::-1]]), FUR[1])
    hi = [at(u, -7.4 + 3.4 * (abs(u) / 58) ** 2) for u in us]
    shine = (tube(k, hi, [0.9] * len(hi)) > 0) & (k.a[..., 3] > 0)
    k.fill(shine & (k.X < cx + 22 * z), FUR[3])
    k.fill(shine & (k.X < cx - 12 * z) & (k.X > cx - 46 * z), FUR[4])
    lay(f, k)
    k = Fx(f.w, f.h)
    k.fill(shape(k, [at(u, -4 + 2 * (abs(u) / 58) ** 2) for u in us] + [at(u, 2.4 * (1 - 0.6 * (abs(u) / 58) ** 2)) for u in us[::-1]]), GUM[1])
    mid = [at(u, -1.6) for u in us]
    k.fill(tube(k, mid, [1.0] * len(mid)) > 0, GUM[2])
    lay(f, k)
    if side > 0:
        teeth = [(0, 4.2, 8.5), (-9.4, 4.2, 9), (9.4, 4.2, 9), (-20.6, 5.8, 21), (20.6, 5.8, 21), (-32, 4.4, 10), (32, 4.4, 10), (-41.4, 4, 9), (41.4, 4, 9), (-49.4, 3.2, 7), (49.4, 3.2, 7)]
    else:
        teeth = [(-4.6, 3.8, 8), (4.6, 3.8, 8), (-12.6, 3.4, 8), (12.6, 3.4, 8), (-29.4, 5.4, 18.5), (29.4, 5.4, 18.5), (-39, 3.8, 9), (39, 3.8, 9), (-47, 3.4, 8), (47, 3.4, 8), (-54, 2.4, 5.4), (54, 2.4, 5.4)]
    for u, w, h in sorted(teeth, key=lambda q: q[2]):
        fang(f, at, u, 0.6, w, h, -0.08 * u * (h > 15) * 0.6)


def packbite() -> list[Fx]:
    n = 11
    fs = frames(128, 96, n)
    # (윗니 줄, 아랫니 줄, 크기)
    keys = [(38, 70, 0.62), (31, 80, 0.86), (28, 83.5, 1), (32, 82, 1), (43, 65, 1.02), (45, 64, 1.02), (44, 65, 1.02), (36, 74, 0.96), (28, 62, 0.76), (20, 45, 0.54), (13, 29, 0.34)]
    for k, f in enumerate(fs):
        a, b, z = keys[k]
        if k == 4:
            for x, s in ((13, -1), (115, 1)):
                fan(f, x, 44, [(90 - s * 90 + d, r) for d, r in ((-48, 12), (0, 12), (48, 12))], 3.6, SPARK, 0, 0.1)
        jaws(f, -1, b, z)
        jaws(f, 1, a, z)
        if k in (2, 3):  # 덮쳐 오는 바람
            for x in (16, 40, 88, 112):
                yb = -15 * (abs(x - 64) / 56) ** 2.2
                swish(f, (x, max(2, a + yb - 21)), (x, a + yb - 11), 1.9, 0, WIND[1:])
        if k in (4, 5):
            for x, r in ((44, 8), (64, 6), (84, 8)):
                spark4(f, x, 53 + (x == 64), r - 2 * (k - 4))
        if k in (5, 6):
            for s in (-1, 1):
                for i, d in enumerate((0, 7)):
                    swish(f, (64 + s * (50 - i * 5), 74 + d), (64 + s * (58 - i * 8), 81 + d), 1.7, 0, WIND[1:])
    return fs


# ---------- 점괘 막대 ----------

BAMBOO = [P["dirt"][2], P["paper"][1], P["paper"][2], P["paper"][3], WHITE]


def lot(f: Fx, x: float, y: float, ln: float, deg: float, w: float = 3.2, pick: bool = False) -> None:
    """대나무 점괘 막대. (x, y)는 아래 끝. 몹이 든 것처럼 붉은 머리에 물결줄을 새겼다. pick은 뽑힌 막대"""
    at = place(x, y, 1, deg + 90)  # 위로 선 것이 -90도
    k = Fx(f.w, f.h)
    h = w * (1.24 if ln > 20 else 1)
    on = shape(k, [at(-w * 0.86, 0), at(-h, -ln), at(h, -ln), at(w * 0.86, 0)])  # 머리를 둥글리면 색연필로 보인다. 네모난 대쪽이다
    u, v = turn(k, x, y, deg + 90)
    k.fill(on, BAMBOO[2])
    k.fill(on & (u < -w * 0.1), BAMBOO[3])
    k.fill(on & (u > w * 0.62), BAMBOO[1])
    tip = on & (v < -ln + ln * 0.2)
    k.fill(tip, P["red"][2])
    k.fill(tip & (u < -w * 0.1), P["red"][3])
    k.fill(tip & (u > w * 0.62), P["red"][1])
    k.fill(on & (np.abs(v + ln * 0.8 - 2.4) < 0.6), P["dirt"][2])
    k.fill(on & (np.abs(u - 1.1 * np.sin(v * 0.9)) < 0.6) & (v > -ln * 0.68) & (v < -ln * 0.22), P["lacquer"][1])
    lay(f, k)
    if pick:  # 막대째 금빛으로 칠하면 촛불로 보인다. 둘레에만 금테를 두른다
        g = Fx(f.w, f.h)
        grown = shape(g, [at(-w * 0.86 - 2, 0), at(-h - 2, -ln - 2), at(h + 2, -ln - 2), at(w * 0.86 + 2, 0)])
        g.fill(grown, P["fire"][3])
        ink = shape(g, [at(-w * 0.86 - 1, 1), at(-h - 1, -ln - 1), at(h + 1, -ln - 1), at(w * 0.86 + 1, 1)])
        g.cut(ink)
        over(f, g)


def lotbox(f: Fx, x: float, y: float, s: float, deg: float, front: bool) -> None:
    """옻칠한 육각 점괘통. (x, y)는 바닥의 가운데. 앞뒤를 나누어 그려 막대를 사이에 꽂는다"""
    at = place(x, y, s, deg)
    if not front:
        k = Fx(f.w, f.h)
        k.fill(shape(k, [at(-12, -24), at(-6, -27.4), at(6, -27.4), at(12, -24), at(6, -20.6), at(-6, -20.6)]), P["lacquer"][0])
        lay(f, k)
        return
    k = Fx(f.w, f.h)
    for a, b, c in ((-12, -6, 3), (-6, 6, 2), (6, 12, 1)):
        ya, yb = (0 if abs(a) == 12 else 3.4), (0 if abs(b) == 12 else 3.4)
        k.fill(shape(k, [at(a, -24 + ya), at(b, -24 + yb), at(b, -3.4 + yb), at(a, -3.4 + ya)]), P["lacquer"][c])
        k.fill(shape(k, [at(a, -24 + ya), at(b, -24 + yb), at(b, -21 + yb), at(a, -21 + ya)]), P["brass"][c if c < 3 else 3])
        k.fill(shape(k, [at(a, -7 + ya), at(b, -7 + yb), at(b, -5 + yb), at(a, -5 + ya)]), P["brass"][c if c < 3 else 3])
    c = at(0, -10.6)
    e = np.abs(k.X - c[0]) + np.abs(k.Y - c[1])
    k.fill(e < 4.4 * s, P["brass"][2])
    k.fill(e < 2.4 * s, P["red"][2])
    lay(f, k)


def lotshake() -> list[Fx]:
    n = 12
    fs = frames(80, 88, n)
    cx, gy = 40, 84
    # 통: (기울기, 크기, 높이)
    box = [(-10, 0.8, 0), (11, 0.9, 2), (-9, 0.9, 1), (0, 0.94, 0), (0, 0.86, 0), (0, 0.84, 0), (0, 0.84, 0), (0, 0.84, 0), (0, 0.84, 0), (0, 0.8, 0), (0, 0.66, 0), (0, 0.45, 0)]
    # (부채가 펼쳐진 정도, 솟은 높이, 막대의 길이)
    fan_ = [(0.1, 2, 20), (0.12, 4, 24), (0.1, 6, 26), (0.2, 24, 34), (0.6, 27, 38), (0.93, 26, 38.6), (0.97, 26, 38), (0.95, 26, 38.4), (0.8, 23, 38), (0.42, 14, 32), (0.2, 6, 22), (0.14, 1, 13)]
    for k, f in enumerate(fs):
        d, s, up = box[k]
        op, high, ln = fan_[k]
        y = gy - up
        lotbox(f, cx, y, s, d, False)
        order = (0, 6, 1, 5, 2, 4, 3)
        mouth = place(cx, y, s, d)(0, -23)
        for i in order:
            a = (i - 3) * 17.4 * op + d
            jig = (1.5 * ((i * 2 + k) % 3 - 1)) if k < 3 else 0
            root = 10 * op * 0.55
            bx, by = mouth[0] + (i - 3) * (2.7 * s) * (1 - 0.5 * op), mouth[1] + 9 * s - high * 0.42 * (1 - op * 0.75) + jig
            pick = i == 3 and k in (5, 6, 7)
            if pick:  # 뽑힌 막대의 머리 둘레로 퍼지는 빛
                fan(f, cx, by - root - ln - 5, [(q, (15, 17, 15)[k - 5]) for q in (-180, -142, -38, 0)], 2.8, SPARK, 0, 0.45)
            lot(f, bx + root * sin(radians(a)), by - root * cos(radians(a)), ln + ((9, 12, 10)[k - 5] if pick else 0), a - 90, 2.7 * min(1, s / 0.84), pick)
        if k in (3, 4):  # 확 솟는 결
            for x, b in ((-19, -5), (19, 5)):
                swish(f, (cx + x, 58), (cx + x + b * 1.6, 30 - 6 * (k - 3)), 2, 0, WIND[1:])
        lotbox(f, cx, y, s, d, True)
        if k in (0, 1, 2):  # 달그락거리는 결
            for x in (-1, 1):
                for j in (0, 1):
                    p = [(cx + x * (18 + 5 * j + 2.6 * sin(pi * t)), 58 + 16 * t) for t in np.linspace(0, 1, 40)]
                    if (x > 0) == (k % 2 == 0) or j == 0:
                        f.put(tube(f, p, ws(40, spindle(1.8, 0.5))), WIND[1:], [0, 0.3, 0.55, 0.8])
    return fs


# ---------- 길한 점괘 ----------

def goldflower(f: Fx, x: float, y: float, r: float, deg: float, face: float) -> None:
    """다섯 잎의 금빛 꽃. face는 옆으로 돌아 좁아 보이는 정도"""
    k = Fx(f.w, f.h)
    a = max(0.4, abs(face))
    for i in range(5):
        px, py = polar(0, 0, r * 0.6, deg + 72 * i)
        dx, dy = (k.X - x) / a - px, k.Y - y - py
        e = np.hypot(dx, dy) / (r * 0.46)
        k.fill(e < 1, P["fox"][2])
        k.fill(e < 0.84, P["fire"][3])
        k.fill(np.hypot(dx + r * 0.1, dy + r * 0.13) / (r * 0.46) < 0.52, P["fire"][4])
    e = np.hypot((k.X - x) / a, k.Y - y)
    k.fill(e < r * 0.32, P["fire"][1])
    k.fill(e < r * 0.18, WHITE)
    lay(f, k, P["fox"][0])


def goodluck() -> list[Fx]:
    n = 12
    fs = frames(64, 80, n)
    cx = 32
    # 엽전 셋과 꽃 셋이 한 고리로 돌며 발밑에서 머리 위로 솟는다. 따로따로 솟으면 흩뿌린 점으로 보인다. (고리의 높이, 가로 반지름, 알의 크기)
    keys = [(68, 10, 0.55), (64, 17, 0.75), (58, 22, 0.92), (50, 23, 0.98), (41, 23, 0.98), (32, 23, 0.98), (25, 23, 0.98), (20, 20.6, 0.94), (17, 13, 0.8), (16, 6, 0.6)]
    for k, f in enumerate(fs):
        if k < len(keys):
            cy, rx, z = keys[k]
            rot = 34 * k + 20
            things = []
            for i in range(6):
                a = rot + 60 * i
                run = [(cx + rx * cos(radians(a - q)), cy + 0.27 * rx * sin(radians(a - q)) + 0.15 * q * min(1, k / 3)) for q in np.linspace(66, 0, 60)]
                things.append((sin(radians(a)), i, run))
                f.put(tube(f, run, ws(60, lambda t: 2.3 * z * t)), GOLDEN, [0, 0.24, 0.46, 0.74])  # noqa: B023
            for depth, i, run in sorted(things):  # 꼬리를 다 그은 뒤에 얹어야 제 꼬리에 가리지 않는다
                x, y = run[-1]
                r = z * (0.92 + 0.12 * depth)
                if i % 2:
                    coin(f, x, y, 6.8 * r, 0.7 + 0.3 * abs(cos(k * 0.9 + i)), 0)
                else:
                    goldflower(f, x, y, 7.2 * r, 24 * k, 0.8 + 0.2 * abs(cos(k * 0.7 + i)))
        if k in (8, 9, 10):  # 머리 위에서 한데 모여 터진다
            fan(f, cx, 17, [(a, (11, 15, 15.6)[k - 8]) for a in range(0, 360, 45)], (3, 3.8, 2.4)[k - 8], SPARK, 0, (0, 0.2, 0.66)[k - 8])
            if k < 10:
                spark4(f, cx, 17, (9, 13)[k - 8])
        if k in (10, 11):  # 꽃잎 몇 장이 되어 내려앉는다
            t = k - 8
            for i, vx in enumerate((-10, -4, 5, 10)):
                x, y = cx + vx * t * 0.85, 14 + (4, 0, 1, 5)[i] * t * 0.7 + 1.4 * t * t
                e = np.hypot(*(np.array(turn(f, x, y, 40 * i + 50 * t)) / np.array([3.4, 2.1]).reshape(2, 1, 1)))
                g = Fx(f.w, f.h)
                g.fill(e < 1, P["fire"][3])
                g.fill((e < 1) & (f.Y < y), P["fire"][4])
                lay(f, g, P["fox"][0])
    return fs


# ---------- 흉한 점괘 ----------

GLUM = [P["night"][1], P["purple"][1], P["ivory"][0], P["ivory"][1], P["ivory"][2]]


def gloomring(f: Fx, cx: float, y: float, rx: float, w: float, flat: float, phase: float, front: bool) -> None:
    """잿빛 물결 고리. 매끈하면 후광으로 보인다. flat은 눌려 납작해진 정도. 아래로 무엇을 늘어뜨리면 상다리로 보인다"""
    ry = rx * flat
    p = [(cx + rx * cos(radians(a)), y + ry * sin(radians(a)) + min(1.7, w * 0.5) * sin(radians(6 * a) + phase)) for a in (np.linspace(-4, 184, 220) if front else np.linspace(176, 364, 220))]
    v = tube(f, p, [w if front else w * 0.62] * 220)
    f.put(v, GLUM if front else GLUM[:3], [0, 0.18, 0.4, 0.66, 0.9] if front else [0, 0.24, 0.55])


def badluck() -> list[Fx]:
    n = 11
    fs = frames(64, 72, n)
    cx = 32
    # 고리마다 칸별 (높이, 가로, 굵기, 납작함). 둘이 차례로 내려와 어깨에서 포개지고, 눌릴 때마다 납작해졌다가 되오른다. 셋이면 몸이 창살에 갇힌다
    first = [(8, 12, 2.4, 0.28), (14, 17, 3.4, 0.28), (26, 21, 4.2, 0.28), (42, 27, 5, 0.17), (39, 24.6, 5, 0.27), (45, 26.4, 5.2, 0.17), (43, 25.4, 4.8, 0.24), (45, 25.8, 4, 0.25), (49, 26.4, 3, 0.25), (54, 27, 2.2, 0.25), (59, 28, 1.5, 0.25)]
    second = {3: (9, 15, 3, 0.28), 4: (23, 20, 4, 0.28), 5: (36, 24.4, 4.6, 0.17), 6: (32.6, 21.6, 4.2, 0.24), 7: (34, 22.6, 3.4, 0.25), 8: (39, 23.6, 2.5, 0.25), 9: (46, 25, 1.7, 0.25)}
    gloom = {4: 0.5, 5: 1, 6: 0.9, 7: 0.7, 8: 0.4}  # 머리 위에 드리우는 울적한 줄의 길이
    for k, f in enumerate(fs):
        for i, x in enumerate((11, 20.4, 29, 37.4, 45, 53)):
            if k in gloom:
                ln = (14, 9, 12, 7, 13, 10)[i] * gloom[k]
                f.put(tube(f, [(x, 3 + ln * t) for t in np.linspace(0, 1, 40)], ws(40, lambda t: 1.7 - 1.2 * t)), GLUM[1:4], [0, 0.3, 0.6])
        live = [(r, ph) for r, ph in ((second.get(k), 1.2), (first[k], 0)) if r]
        for front in (False, True):
            for (y, rx, w, flat), ph in live:
                gloomring(f, cx, y, rx, w, flat, ph + 0.7 * k, front)
        if k in (1, 2, 3, 5):  # 위에서 내리누르는 결
            y = first[k][0] - 7 if k < 5 else 29
            for side in (-1, 1):
                swish(f, (cx + side * (first[k][1] - 1), max(3, y - 14)), (cx + side * (first[k][1] - 1), y), 1.8, 0, GLUM[1:])
        if k in (3, 5):  # 어깨에 턱 얹힌 충격
            for side in (-1, 1):
                p = [(cx + side * (20 + 9 * t), 52 + 5 * t - 3 * t * t) for t in np.linspace(0, 1, 30)]
                f.put(tube(f, p, ws(30, spindle(1.9, 0.6))), GLUM[1:], [0, 0.25, 0.5, 0.8])
    return fs


# ---------- 돋는 해 ----------

def cloudcurl(f: Fx, x: float, y: float, s: float, side: int, ramp: Sequence[str]) -> None:
    """옛 그림의 구름. 말린 머리에 납작한 꼬리"""
    k = Fx(f.w, f.h)
    parts = [(0, 0, 5.4), (6.4, 1.6, 4), (-5.6, 2, 3.6), (12, 3.2, 2.6)]
    lit = np.full(k.X.shape, -9.0)
    for u, v, r in parts:
        lit = np.maximum(lit, 1 - np.hypot(k.X - x - u * s * side, k.Y - y - v * s) / (r * s))
    on = (lit > 0) & (k.Y < y + 4.6 * s)
    k.fill(on, ramp[2])
    k.fill(on & (k.Y > y + 2 * s), ramp[1])
    k.fill(on & ~np.roll(on, (1, 1), (0, 1)), ramp[3])
    p = [(x + side * 3.4 * s * (1 - 0.7 * t) * cos(0.6 + 6 * t), y + 0.4 * s - 3.4 * s * (1 - 0.7 * t) * sin(0.6 + 6 * t)) for t in np.linspace(0, 1, 40)]
    if s > 0.6:
        k.fill(on & (tube(k, p, [0.8] * 40) > 0), ramp[0])
    lay(f, k, ramp[0])


def dawnray() -> list[Fx]:
    n = 12
    fs = frames(96, 80, n)
    cx, gy = 48, 68
    warm = [P["rose"][0], P["rose"][1], P["rose"][2], P["glow"][0]]
    cream = [P["fox"][1], P["fox"][3], P["paper"][3], WHITE]
    # (해가 솟은 높이, 반지름, 살의 안쪽, 살의 바깥, 살의 굵기, 줄의 반 길이)
    keys = [(-20, 0, 0, 0, 0, 14), (-13, 16, 0, 0, 0, 32), (-5, 17, 20, 27, 2.6, 42), (3, 18, 22, 38, 3.6, 45), (8, 18, 23, 48, 4.4, 45), (11, 18, 23, 54, 4.8, 45), (12, 18, 24, 55, 4.6, 45), (12, 18, 28, 55, 4, 44), (10, 17.4, 35, 55, 3.4, 40), (6, 16.4, 43, 55, 2.6, 32), (-2, 15, 0, 0, 0, 22), (-10, 13, 0, 0, 0, 12)]
    for k, f in enumerate(fs):
        up, r, r0, r1, w, half = keys[k]
        y = gy - up
        g = Fx(f.w, f.h)
        if w:  # 살. 붙이지 않고 하나씩 떼어 끝이 둥근 잎처럼 편다
            for i, a in enumerate(range(-168, 0, 26)):
                long = i % 2 == 0
                e = r1 if long or i == 3 else r0 + (r1 - r0) * 0.68
                a += 3 * sin(k * 0.8)
                # 한가운데 살은 얼굴을 가리지 않게 머리 위에서 시작한다
                p = [polar(cx, gy - 8, q, a) for q in np.linspace(r0 + (e - r0) * (0.56 if i == 3 else 0), e, 50)]
                p = [q for q in p if 4 < q[0] < 92 and q[1] > 4]
                if len(p) > 6:
                    ramp = [P["fox"][1], P["fire"][3], P["brass"][3], P["fire"][4], WHITE] if long else [P["fox"][2], P["fox"][3], P["fire"][4], WHITE]
                    g.put(tube(g, p, ws(len(p), spindle(w if long else w * 0.8, 0.72))), ramp, [0, 0.2, 0.4, 0.6, 0.8])
        if r:
            e = np.hypot(g.X - cx, g.Y - y) / r
            for c, t in ((P["fox"][1], 1), (P["fire"][3], 0.93), (P["brass"][3], 0.78), (P["fire"][4], 0.6), (WHITE, 0.34)):
                g.fill(np.hypot(g.X - cx + r * 0.14 * (1 - t), g.Y - y + r * 0.2 * (1 - t)) / r < t if t < 1 else e < 1, c)
        g.cut(g.Y > gy)
        over(f, g)
        p = [(cx + half * q, gy) for q in np.linspace(-1, 1, 160)]
        f.put(tube(f, p, ws(160, spindle(2.6 if 1 <= k < 10 else 1.9, 0.5))), GOLDEN + [WHITE], [0, 0.16, 0.34, 0.54, 0.74])
        if k >= 2:  # 줄에 걸린 새벽 구름
            z = (0.5, 0.8, 1, 1, 1, 1, 1, 0.9, 0.72, 0.5)[k - 2]
            d = (0, 3, 5, 6, 7, 8, 9, 10, 11, 12)[k - 2]
            cloudcurl(f, cx - 24 - d * 0.8, gy - 1, 1.1 * z, -1, warm)
            cloudcurl(f, cx + 23 + d * 0.8, gy + 2, 1.1 * z, 1, cream)
    return fs


EFFECTS: list[tuple[str, Callable[[], list[Fx]], int, tuple[int, int]]] = [
    ("fistclash", fistclash, 14, (88, 80)), ("scissorclash", scissorclash, 13, (88, 72)), ("palmclash", palmclash, 13, (96, 80)),
    ("streamer", streamer, 15, (128, 88)), ("hoarsecrow", hoarsecrow, 13, (112, 72)), ("featherfall", featherfall, 13, (120, 88)),
    ("ballcatch", ballcatch, 12, (72, 64)), ("packbite", packbite, 13, (128, 96)), ("lotshake", lotshake, 12, (80, 88)),
    ("goodluck", goodluck, 13, (64, 80)), ("badluck", badluck, 12, (64, 72)),
]
# 기운은 어디서 싸우든 벌어지므로 처음부터 받아 두는 작은 그림으로 따로 뺀다
ANYWHERE: list[tuple[str, Callable[[], list[Fx]], int, tuple[int, int]]] = [("dawnray", dawnray, 12, (96, 80))]


# ---------- 묶기 ----------

def build(effects: list[tuple[str, Callable[[], list[Fx]], int, tuple[int, int]]]) -> tuple[Image.Image, dict[str, dict[str, int]]]:
    strips, meta, y = [], {}, 0
    for name, fn, fps, (w, h) in effects:
        fs = fn()
        assert name not in meta, f"이름이 겹침: {name}"
        assert 8 <= len(fs) <= 12, f"프레임 수가 다름: {name} {len(fs)}"
        row = Image.new("RGBA", (w * len(fs), h), (0, 0, 0, 0))
        for i, f in enumerate(fs):
            im, lost = f.out()
            assert im.size == (w, h), f"크기가 다름: {name} {im.size}"
            assert lost == 0, f"프레임 밖으로 잘림: {name} {i}번 {lost}px"
            assert im.getbbox(), f"빈 프레임: {name} {i}"
            row.paste(im, (i * w, 0))
        strips.append(row)
        meta[name] = {"x": 0, "y": y, "w": w, "h": h, "frames": len(fs), "fps": fps}
        y += h
    im = Image.new("RGBA", (max(r.width for r in strips), y), (0, 0, 0, 0))
    for r, m in zip(strips, meta.values()):
        im.paste(r, (0, m["y"]))
    return im, meta


def write(name: str, effects: list[tuple[str, Callable[[], list[Fx]], int, tuple[int, int]]]) -> None:
    im, meta = build(effects)
    bad = off_palette(im)
    assert not bad, f"공용 색이 아님: {bad}"
    alpha = {a for a, n in enumerate(im.getchannel("A").histogram()) if n}
    assert alpha <= {0, 255}, f"반투명 픽셀: {alpha}"
    assert im.width <= 2048 and im.height <= 2048, f"휴대폰 텍스처 한도를 넘음: {im.size}"
    save(im, name, meta)
    print(f"{name} {im.width}x{im.height}, 효과 {len(meta)}개")


def main() -> None:
    write("fx14.png", EFFECTS)
    write("fx16.png", ANYWHERE)


if __name__ == "__main__":
    main()
