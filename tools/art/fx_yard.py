"""열째 지역(재주 난전, 홰치는 마당, 짚공 골목, 복점 마당)의 작은 효과 애니메이션 → fx15.png

python3 fx_yard.py

- 형식과 화풍은 fx_foes.py와 같다. 한 줄에 효과 하나, 반투명 없음.
- 방향이 있는 효과는 왼쪽에서 오른쪽으로 친다.
- 물건은 멀어지거나 부서지며 사라진다. 갑자기 없어지면 칸이 빠진 것처럼 보인다.
"""
from __future__ import annotations

import sys
from math import cos, exp, pi, radians, sin
from pathlib import Path
from typing import Callable, Sequence

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fx import WHITE, Fx, Pt, bez, dense, holes, polar, spindle, ws  # noqa: E402
from fx_deep import bang, place, swish  # noqa: E402
from fx_dawn import quill  # noqa: E402
from fx_foes import coin, frames, lay, n2, puff, shade, strip, tube, turn  # noqa: E402
from fx_pass import over  # noqa: E402
from fx_swamp_shore import drop, glint  # noqa: E402
from fx_vale import shape  # noqa: E402
from fx_zodiac import BREEZE, COTTON, SAEK, SPARK, SUNNY, WOOD, smooth  # noqa: E402
from pix import INK, PAL as P, off_palette, save  # noqa: E402

BRASS = [P["brass"][0], P["brass"][1], P["brass"][2], P["brass"][3], P["fire"][4]]
CLAY = [P["lacquer"][1], P["lacquer"][2], P["red"][2], P["red"][3]]
SMOKY = [P["ivory"][1], P["ivory"][2], WHITE]
GASH = [P["red"][0], P["red"][2], P["fire"][2], P["fire"][3], P["fire"][4], WHITE]


# ---------- 도구 ----------

def tape(k: Fx, pts: Sequence[Pt], w: float, cols: Sequence[str], rim: str, thin: float = 0.5) -> None:
    """납작한 종이 오리. 겹친 가닥끼리 먹선으로 갈리면 새까매지므로 옅은 테만 두른다"""
    p = dense(pts)
    wid = ws(len(p), lambda t: w * (thin + (1 - thin) * min(1, t * 2.4)))
    g = Fx(k.w, k.h)
    g.fill(tube(g, p, [q + 0.8 for q in wid]) > 0, rim)
    on, u, s, _ = strip(g, p, wid)
    g.fill(on, cols[1])
    g.fill(on & (u < -0.2), cols[2])
    if w > 1.2:  # 끝을 제비꼬리로 갈라야 손가락이 아니라 종이로 보인다
        a, b = p[max(0, len(p) - 9)], p[-1]
        d = np.hypot(b[0] - a[0], b[1] - a[1])
        along = ((g.X - b[0]) * (b[0] - a[0]) + (g.Y - b[1]) * (b[1] - a[1])) / max(d, 1e-6)
        side = np.abs((g.X - b[0]) * (b[1] - a[1]) - (g.Y - b[1]) * (b[0] - a[0])) / max(d, 1e-6)
        g.cut((along > side * 1.5 - 1.6) & (along < 6) & (side < w + 1.2))
    over(k, g)


def rod(f: Fx, a: Pt, b: Pt, w: float, ramp: Sequence[str]) -> None:
    """나무 막대"""
    k = Fx(f.w, f.h)
    p = dense([a, b])
    on, _, _, lit = strip(k, p, [w] * len(p))
    shade(k, on, lit, ramp, [-0.05, 0.4, 0.8][: len(ramp) - 1])
    lay(f, k)


# ---------- 재주 난전: 접시 ----------

def dish(f: Fx, x: float, y: float, r: float, q: float, deg: float, rot: float) -> None:
    """비스듬히 누운 놋쇠 접시. 색동 띠의 칸이 돌아 도는 것이 보인다"""
    for a in (rot, rot + 180):  # 가장자리의 짧은 끈
        p = [place(x, y, 1, deg)(*polar(0, 0, r * (1 + 0.42 * t), a - 34 * t, q)) for t in np.linspace(0, 1, 16)]
        k = Fx(f.w, f.h)
        k.fill(tube(k, p, ws(16, lambda t: 1.3 - 0.4 * t)) > 0, P["red"][2])
        lay(f, k)
    k = Fx(f.w, f.h)
    u, v = turn(k, x, y, deg)
    k.fill(np.hypot(u / r, (v - max(1.2, r * 0.16)) / (r * q)) < 1, P["brass"][0])
    e = np.hypot(u / r, v / (r * q))
    k.fill(e < 1, P["brass"][2])
    k.fill((e < 1) & (v < 0) & (u < r * 0.3), P["brass"][3])
    if r > 4:  # 색동 고리. 조각으로 나누면 얼룩으로 뭉개진다
        for (_, mid, hi), z in zip((SAEK[0], SAEK[4], SAEK[3]), (0.8, 0.62, 0.46)):
            k.fill(e < z, mid)
            k.fill((e < z) & (v < 0), hi)
    k.fill(e < 0.3, P["brass"][2])
    k.fill(np.hypot(u / r + 0.05, (v + r * 0.05) / (r * q)) < 0.2, P["fire"][4])
    k.fill((e < 0.96) & (e > 0.5) & (np.abs((np.degrees(np.arctan2(v / q, u)) - rot * 1.7) % 180 - 90) < 9), WHITE)  # 돌며 번득이는 빛
    lay(f, k)


def windring(f: Fx, x: float, y: float, rx: float, q: float, deg: float, rot: float, w: float, span: float) -> None:
    """접시 가장자리가 그은 바람. 꼬리를 문 한 가닥이라야 쇠고리로 보이지 않는다"""
    at = place(x, y, 1, deg)
    p = [at(*polar(0, 0, rx * (0.8 + 0.2 * t), rot + span * t, q)) for t in np.linspace(0, 1, 150)]
    f.put(tube(f, p, ws(150, spindle(w, 0.72))), BREEZE, [0, 0.22, 0.45, 0.7])


def discspin() -> list[Fx]:
    fs = frames(80, 48, 10)
    # (자리, 반지름, 눕힘, 기울기)
    # 뒤의 네 칸은 오른쪽 위로 멀어진다. 가운데로 돌아오면 얼굴에 앉은 벌로 보인다
    keys = [(11, 35, 8, 0.44, -16), (27, 32, 13, 0.42, -14), (45, 27, 17, 0.42, -12), (60, 20, 13, 0.44, -14), (66, 14, 9, 0.46, -18), (69, 10, 6.4, 0.5, -22), (71, 7, 4.4, 0.54, -26), (72, 5, 2.8, 0.6, -30)]
    rings = [(1, 23, 32), (2, 38, 28), (3, 54, 23)]
    for k, f in enumerate(fs):
        for born, x, y in rings:
            t = k - born
            if t < 0 or t > 7:
                continue
            rx = (11, 15, 18, 20, 21.5, 22.5, 23.3, 23.8)[t]
            w = (2, 2.8, 2.8, 2.5, 2.2, 1.8, 1.5, 1.1)[t]
            if t < 4:
                windring(f, x, y - 0.6 * t, rx, 0.5, -13, 60 + 130 * k, w, (300, 400, 390, 350)[t])
            else:  # 맞은편 두 가닥으로 갈라져야 끝까지 고리로 읽힌다
                for a in (0, 180):
                    windring(f, x, y - 0.6 * t, rx, 0.5, -13, 40 + 34 * k + a, w, (150, 125, 100, 70)[t - 4])
        if k == 0:
            swish(f, (1, 44), (9, 40), 1.4, 0, BREEZE)
        if k == 2:
            bang(f, 47, 25, 23, range(-105, 80, 23), 4, 0, 0.4)
        if k < len(keys):
            x, y, r, q, d = keys[k]
            dish(f, x, y, r, q, d, 70 * k)
    return fs


# ---------- 제기 ----------

def jegi(f: Fx, x: float, y: float, ln: float, spread: float, droop: float, z: float, clap: float, wag: float = 0) -> None:
    """한지 술을 단 제기. (x, y)는 엽전의 자리, spread는 술이 벌어진 각의 절반"""
    k = Fx(f.w, f.h)
    m = 10  # 짝수라야 한가운데에 굵은 막대가 서지 않는다
    for i in sorted(range(m), key=lambda i: -abs(i - 4.5)):  # 가운데 술이 앞에 온다
        s, j = i / (m - 1) * 2 - 1, int(abs(i - 4.5))
        far = ln * (1 if j % 2 else 0.88)
        tx, ty = polar(x, y - 3 * z, far, -90 + spread * s + wag)
        ty += droop * abs(s) ** 0.6
        mid = (x + (tx - x) * 0.42, min(y - 3 * z, ty) - far * 0.3 * spread / 100 * abs(s))
        # 좌우의 빛깔이 같아야 한 송이로 묶여 보인다
        cols = SAEK[(0, 0, 3, 0, 1)[j]] if j % 2 == 0 else (P["ivory"][2], P["ivory"][3], WHITE)
        tape(k, bez((x + s * 1.5 * z, y - 2 * z), mid, (tx, ty), 40), 1.7 * z, cols, cols[0] if j % 2 == 0 else P["ivory"][0])
    lay(f, k)
    for side in (-1, 1):
        coin(f, x + side * (2.6 * z + clap), y + 0.6 * side * z, 5.4 * z, 0.62, 16 * side)


def tasselburst() -> list[Fx]:
    fs = frames(64, 64, 11)
    # (엽전의 높이, 술의 길이, 벌어짐, 처짐, 크기, 엽전 사이, 흔들림)
    keys = [(23, 16, 9, 0, 0.72, 0, 0), (41, 31, 11, 0, 0.95, 0, 0), (52, 30, 34, 0, 1, 3, 0), (46, 29, 74, 0, 1, 0, 0), (45, 28.4, 96, 0, 1, 4, 0), (45, 28.4, 102, 3, 1, 0, 0),(47, 28.5, 98, 8, 1, 2.5, 0),
            (48, 27, 78, 11, 1, 0, 0),(42, 25, 30, 4, 0.84, 0, 4), (29, 18, 14, 0, 0.62, 0, 6), (17, 10, 12, 0, 0.42, 0, 8)]
    for k, f in enumerate(fs):
        y, ln, sp, dr, z, clap, wag = keys[k]
        if k == 1:
            for dx in (-13, 13):
                swish(f, (32 + dx, 8), (32 + dx * 0.8, 34), 1.7, 0, BREEZE)
        if k in (3, 5):  # 엽전끼리 부딪쳐 짤랑거린다
            bang(f, 32, y + 1, 16 if k == 3 else 14, (90, 55, 125, 20, 160), 3.6, 0, 0.42)
        if k == 2:
            for side in (-1, 1):
                swish(f, (32 + side * 9, 60), (32 + side * 24, 56), 2, 2)
        jegi(f, 32, y, ln, sp, dr, z, clap, wag)
        if k in (8, 9):
            for dx in (-5, 5):
                swish(f, (32 + dx, y + 20), (32 + dx, y + 9), 1.3, 0, BREEZE)
    return fs


# ---------- 꼭두각시 줄 ----------

def crossbar(f: Fx, x: float, y: float, z: float, deg: float) -> list[Pt]:
    """인형을 부리는 열십자 막대. 줄이 매인 네 끝을 돌려준다"""
    at = place(x, y, z, deg)
    ends = [at(-17, -3.6), at(17, -3.6), at(-13, 4.4), at(13, 4.4)]
    rod(f, ends[0], ends[3], 2.4 * z, WOOD[1:5])
    rod(f, ends[1], ends[2], 2.4 * z, WOOD[1:5])
    for q in ends:
        k = Fx(f.w, f.h)
        d = np.hypot(k.X - q[0], k.Y - q[1])
        k.fill(d < 2.7 * z, P["red"][1])
        k.fill(np.hypot(k.X - q[0] + 0.5, k.Y - q[1] + 0.6) < 1.8 * z, P["red"][2])
        lay(f, k)
    return ends


def stringpull() -> list[Fx]:
    fs = frames(64, 96, 11)
    limbs = [(10, 60), (54, 60), (20, 84), (44, 84)]  # 바닥에서 재어 손목과 발목의 높이
    # (막대의 높이, 크기, 기울기, 줄이 내려온 정도, 느슨함, 고리의 반폭, 네 줄이 당겨진 높이)
    keys = [(7, 0.8, 0, 0.16, 2, 3.4, (0, 0, 0, 0)), (9, 1, 5, 0.52, 4, 4.6, (0, 0, 0, 0)), (11, 1, -4, 0.97, 4, 6.6, (0, 0, 0, 0)), (12, 1, 0, 1, 1.6, 4.4, (0, 0, 0, 0)),
            (10.5, 1, 12, 1, 0, 4, (17, 3, 14, 0)), (10.5, 1, -12, 1, 0, 4, (3, 17, 0, 14)), (10, 1, 10, 1, 0, 4, (15, 4, 12, 0)),(10, 1, 0, 0.98, 3.6, 6, (6, 6, 4, 4)),
            (9, 0.9, 0, 0.66, 4, 4.6, (0, 0, 0, 0)), (7, 0.66, 0, 0.36, 2.4, 3, (0, 0, 0, 0)), (6, 0.42, 0, 0.16, 1, 1.8, (0, 0, 0, 0))]
    for k, f in enumerate(fs):
        hy, z, tilt, reach, slack, rl, pull = keys[k]
        g = Fx(64, 96)
        ends = crossbar(g, 32, hy, z, tilt)
        for i, (lx, ly) in enumerate(limbs):
            a = ends[i]
            side = -1 if i % 2 == 0 else 1
            tx, ty = 32 + (lx - 32) * (0.5 + 0.5 * z), ly - pull[i]
            b = (a[0] + (tx - a[0]) * min(1, reach * 1.1), a[1] + (ty - a[1]) * reach)
            p = [(a[0] + (b[0] - a[0]) * t + slack * sin(t * 7 + k * 1.3 + i * 1.7) * min(1, t * 3), a[1] + (b[1] - a[1]) * t) for t in np.linspace(0, 1, 60)]
            b = p[-1]
            tight = pull[i] > 10
            # 고리의 뒤, 줄, 고리의 앞 순서라야 손목을 두른 것으로 보인다
            c = (b[0], b[1] + rl * 0.42 + 1)
            r = Fx(64, 96)
            r.fill(tube(r, [polar(*c, rl, d, 0.44) for d in range(0, 361, 8)], [1.25] * 46) > 0, P["red"][2])
            r.fill(tube(r, [polar(*c, rl, d, 0.44) for d in range(180, 361, 8)], [1.25] * 23) > 0, P["red"][1])
            lay(f, r)
            s = Fx(64, 96)
            s.fill(tube(s, p, [1.0] * 60) > 0, P["ivory"][3])
            if tight:
                s.fill(tube(s, p, [1.0] * 60) > 0, WHITE)
            lay(f, s)
            r = Fx(64, 96)
            r.fill(np.hypot(r.X - b[0], r.Y - b[1] + 0.6) < max(1.4, 2.2 * z), P["brass"][2])
            r.fill(np.hypot(r.X - b[0] + 0.6, r.Y - b[1] + 1.2) < 1.2, P["brass"][3])
            lay(f, r)
            if tight:  # 확 당겨진 손발 아래에 남는 결
                for dx in (-3.4, 3.4):
                    swish(f, (c[0] + dx, min(93, c[1] + 17)), (c[0] + dx, c[1] + 5), 1.8, 0, BREEZE)
                if k in (4, 5):
                    bang(f, *b, 8.5, (180 if side < 0 else 0, 225 if side < 0 else -45, 135 if side < 0 else 45), 2.6, 0, 0.4)
        over(f, g)
    return fs


# ---------- 홰치는 마당: 싸움닭의 발톱 ----------

def cockfoot(f: Fx, x: float, y: float, deg: float, z: float) -> None:
    """앞으로 내지른 닭의 발. (x, y)는 가운데 발톱의 끝. 발가락 셋이 갈라져야 새의 발로 읽힌다"""
    b = polar(x, y, 12.5 * z, deg + 180)
    e = polar(*b, 13 * z, deg + 176)
    k = Fx(f.w, f.h)
    claws = Fx(f.w, f.h)
    for a, ln in ((-58, 10.5), (54, 10.5), (-2, 12.5)):
        t = polar(*b, ln * 0.62 * z, deg + a)
        c = polar(*b, ln * 0.85 * z, deg + a * 0.96)
        q = polar(*b, ln * z, deg + a * 0.62)
        k.fill(tube(k, dense([b, t]), [1.75 * z] * 99) > 0, P["brass"][2])
        k.fill(tube(k, dense([b, polar(*b, ln * 0.5 * z, deg + a)]), [0.8 * z] * 99) > 0, P["brass"][3])
        claws.fill(tube(claws, bez(t, c, q, 20), ws(20, lambda s: 1.7 * z * (1 - s) + 0.3)) > 0, P["ivory"][3])
    g = Fx(f.w, f.h)
    p = dense([e, b])
    on, _, s, lit = strip(g, p, [2.3 * z] * len(p))
    shade(g, on, lit, BRASS[1:4], [0.0, 0.5])
    g.fill(on & (s % 3 < 0.9), P["brass"][1])
    g.fill(on & (s > 2 * z) & (s < 6.4 * z), P["ivory"][3])
    over(g, k)
    over(g, claws)
    lay(f, g)


HACKLE = [P["red"][1], P["red"][2], P["red"][3], P["fire"][4]]


def hackle(f: Fx, x: float, y: float, ln: float, deg: float) -> None:
    """빠진 목깃. 가늘고 길어야 한다. 넓으면 나뭇잎, 흰 밑동에 검은 끝을 칠하면 새우로 보인다"""
    quill(f, *polar(x, y, ln / 2, deg + 180), ln, ln * 0.16, deg, HACKLE, 24)


def spurkick() -> list[Fx]:
    fs = frames(72, 56, 10)
    ways = [bez((3, 31), (32, 31), (53, 4), 200), bez((13, 49), (45, 47), (66, 18), 200)]
    # (자국의 뒤 끝, 앞 끝, 굵기, 발의 크기)
    keys = [(0, 0.34, 1.6, 0.72), (0, 0.62, 3.4, 0.94), (0, 0.97, 4.6, 1), (0, 1, 5.4, 0), (0, 1, 4.6, 0), (0.05, 1, 3.6, 0), (0.16, 1, 2.7, 0), (0.32, 1, 1.9, 0), (0.5, 1, 1.3, 0)]
    # (나오는 때, 처음 자리, 빠르기, 처음 각)
    plumes = [(3, 32, 24, -4, -3.2, 200), (3, 46, 42, 2.6, 0.6, 30), (3, 50, 24, 3.4, -2.2, -50), (4, 26, 40, -3.4, 0.2, 150), (4, 40, 30, -0.4, -3.6, 250)]
    for k, f in enumerate(fs):
        if k < len(keys):
            lo, hi, w, z = keys[k]
            for i, p in enumerate(ways):
                a, b = int(lo * 199), int(max(0.05, hi - (0.05 * i if k < 3 else 0)) * 199)
                seg = p[a : b + 1]
                f.put(tube(f, seg, ws(len(seg), spindle(w, 0.66))), GASH, [0, 0.14, 0.3, 0.46, 0.6, 0.76])
                if k in (5, 6, 7):  # 자국이 식으며 군데군데 끊긴다
                    f.cut((holes(f, 77 + i, 5) < 0.2 + 0.1 * (k - 5)) & (tube(f, seg, [w + 1] * len(seg)) > 0))
                    f.clean(5)
                if z:
                    (x0, y0), (x1, y1) = p[max(0, b - 24)], p[b]
                    d = float(np.degrees(np.arctan2(y1 - y0, x1 - x0)))
                    cockfoot(f, x1, y1, d, z)
        if k == 3:
            for x, y, d in ((37, 23, -42), (46, 39, -36)):  # 자국을 가로지르는 번쩍임. 사방으로 뻗은 별을 두면 자국이 묻힌다
                bang(f, x, y, 12, (d + 90, d - 90), 3, 0, 0.1)
            for x, y in ((62, 4), (69, 19)):  # 발은 멀리 차고 나간다
                cockfoot(f, x - 1, y + 1, -55, 0.56)
        for i, (born, x, y, vx, vy, a) in enumerate(plumes):
            t = k - born
            if t < 0:
                continue
            fx, fy = x + vx * 3.2 * (1 - exp(-0.6 * t)), y + vy * 2.6 * (1 - exp(-0.8 * t)) + 0.34 * t * t + 0.4 * t
            z = 1 if k < 8 else (0.86, 0.66)[k - 8]
            if fy < 47:
                hackle(f, min(max(fx, 11), 60), max(11, fy), 18 * z, a + 34 * t * (1 if i % 2 else -1))
    return fs


# ---------- 바람개비 회오리 ----------

def pinwheel(f: Fx, x: float, y: float, r: float, deg: float) -> None:
    """색종이 네 귀를 접어 꽂은 바람개비"""
    k = Fx(f.w, f.h)
    for i, (lo, mid, hi) in enumerate((SAEK[0], SAEK[1], SAEK[3], SAEK[2])):
        a = deg + 90 * i
        # 앞날은 곧고 뒤는 비스듬해야 꽃잎이 아니라 접은 날개로 보인다
        k.fill(shape(k, [(x, y), polar(x, y, r * 1.14, a), polar(x, y, r * 0.8, a + 46)]), mid)
        k.fill(shape(k, [(x, y), polar(x, y, r * 1.14, a), polar(x, y, r * 0.62, a + 22)]), hi)
        k.fill(shape(k, [(x, y), polar(x, y, r * 0.56, a + 62), polar(x, y, r * 0.8, a + 46)]), lo)
    lay(f, k)
    if r > 4:
        d = np.hypot(f.X - x, f.Y - y)
        f.fill(d < 1.9, INK)
        f.fill(d < 1.2, P["ivory"][3])


def vanespin() -> list[Fx]:
    fs = frames(80, 72, 12)
    cx = 40
    ramps = [[c[0], c[1], c[2], tip] for c, tip in zip((SAEK[0], SAEK[1], SAEK[2], SAEK[3], SAEK[4]), (P["skin"][3], P["fire"][4], P["teal"][3], P["blue"][4], WHITE))]
    # (회오리의 아래, 위, 굵기, 바람개비가 네 귀로 벌어진 정도, 바람개비의 크기)
    keys = [(0, 0.2, 0.7, 0.3, 5), (0, 0.45, 0.85, 0.62, 7), (0, 0.75, 1, 0.9, 9), (0, 1, 1, 1, 10), (0, 1, 1.06, 1, 10.4), (0, 1, 1.06, 1, 10.4), (0, 1, 1.06, 1, 10.4), (0.1, 1, 1, 1, 10), (0.3, 1, 0.8, 1, 8.8), (0.5, 1, 0.62, 1.02, 7), (0.7, 1, 0.45, 1.04, 5), (0.86, 1, 0.34, 1.06, 3.4)]
    axis = lambda q, k: cx + 1.8 * sin(k * 1.15 + q * 3.4) * (0.35 + q)  # noqa: E731
    for k, f in enumerate(fs):
        lo, hi, thick, out, r = keys[k]
        back, front = Fx(80, 72), Fx(80, 72)
        for j in range(5):
            q = j / 4 * 0.96 + 0.02
            if q < lo - 0.12 or q > hi + 0.08:
                continue
            y, rx = 65 - 53 * q, 9 + 12 * q**1.15
            a0 = 74 * k + 100 * j
            p = [(axis(q, k) + rx * (0.9 + 0.1 * t) * cos(radians(a0 + 330 * t)), y + rx * 0.27 * sin(radians(a0 + 330 * t)) + 7 * (0.5 - t) * (0.4 + q)) for t in np.linspace(0, 1, 200)]
            wid = ws(200, spindle((2.7 + 1.5 * q) * thick, 0.7))
            for g, near in ((back, False), (front, True)):
                w_ = [w if (sin(radians(a0 + 330 * t)) > -0.05) == near else 0 for w, t in zip(wid, np.linspace(0, 1, 200))]
                g.put(tube(g, p, w_), ramps[j] if near else ramps[j][:2], [0, 0.2, 0.46, 0.72] if near else [0, 0.3])
        over(f, back)
        over(f, front)
        # 바람개비까지 몸을 돌면 색종이가 어지럽게 날리는 것으로 보인다. 네 귀에 서서 제자리에서 돈다
        for i, (sx, sy) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
            x, y = cx + sx * 27.5 * out, 37 + sy * (22 if sy > 0 else 24) * out + 1.6 * sin(k * 1.4 + i * 1.7)
            pinwheel(f, min(max(x, r * 1.14 + 1), 78 - r * 1.14), min(max(y, r * 1.14 + 1), 70 - r * 1.14), r, 34 * k * -sx + 20 * i)
    return fs


# ---------- 꽹과리 ----------

def gong(f: Fx, x: float, y: float, r: float, dx: float = 0) -> None:
    """붉은 끈을 꿴 놋쇠 꽹과리. dx는 맞아서 떨리는 폭"""
    k = Fx(f.w, f.h)
    p = bez((x - r * 0.42, y - r * 0.84), (x, y - r * 2.05), (x + r * 0.42, y - r * 0.84), 40)
    k.fill(tube(k, p, [max(0.9, r * 0.1)] * 40) > 0, P["red"][2])
    lay(f, k)
    if dx:  # 떨리는 테의 잔상
        for s in (-1, 1):
            p = [polar(x + s * dx, y, r + 1, a) for a in (range(100, 262, 4) if s < 0 else range(-80, 82, 4))]
            f.put(tube(f, p, ws(len(p), spindle(1.7, 0.5))), BRASS[2:], [0, 0.35, 0.7])
    k = Fx(f.w, f.h)
    X, Y = k.X - x, k.Y - y
    d = np.hypot(X, Y)
    k.fill(np.hypot(X - r * 0.1, Y - r * 0.12) < r, P["brass"][0])
    # 넓은 면은 한 빛깔로 두고 골만 그어야 공이 아니라 판으로 보인다
    k.fill(d < r, P["brass"][3])
    k.fill((d < r) & (X + Y > r * 0.2), P["brass"][2])
    k.fill(d < r * 0.84, P["brass"][1])
    k.fill(d < r * 0.76, P["brass"][2])
    shine = np.abs(X - Y * 0.6 + r * 0.24) < r * 0.13
    k.fill((d < r * 0.76) & shine, P["brass"][3])
    if r > 6:
        k.fill((d < r * 0.6) & (d > r * 0.5), P["brass"][1])
    k.fill(np.hypot(X - r * 0.04, Y - r * 0.05) < r * 0.36, P["brass"][1])
    k.fill(d < r * 0.31, P["brass"][3])
    k.fill(np.hypot(X + r * 0.08, Y + r * 0.1) < r * 0.14, WHITE)
    lay(f, k)
    if r > 6:  # 테에 매단 술
        k = Fx(f.w, f.h)
        a, b = polar(x, y, r, 38), polar(x, y + r * 0.6, r, 38)
        k.fill(tube(k, dense([a, b]), ws(len(dense([a, b])), lambda t: 1.1 + 1.6 * t)) > 0, P["red"][2])
        k.fill(np.hypot(k.X - a[0], k.Y - a[1]) < 1.8, P["brass"][3])
        lay(f, k)


def gongstick(f: Fx, x: float, y: float, z: float, deg: float) -> None:
    """(x, y)가 때리는 자리인 나무채"""
    rod(f, polar(x, y, 3 * z, deg + 180), polar(x, y, 23 * z, deg + 180), 1.4 * z, WOOD[1:4])
    k = Fx(f.w, f.h)
    d = np.hypot(k.X - x + 2 * z, k.Y - y)
    k.fill(d < 4.4 * z, P["red"][1])
    k.fill(np.hypot(k.X - x + 3 * z, k.Y - y + 1.2 * z) < 3 * z, P["red"][2])
    lay(f, k)


def soundwave(f: Fx, x: float, y: float, rx: float, w: float, rot: float, gone: float) -> None:
    """굵은 물결 고리. 굽이는 여덟, 높이는 낮게 두어야 톱날로 보이지 않는다"""
    ramp = [P["lacquer"][3], P["brass"][1], P["brass"][2], P["brass"][3], P["fire"][4]]
    n = 8

    def at(a: float) -> Pt:
        q = rx + min(2.6, 0.07 * rx) * cos(radians(n * (a - rot)))
        return x + q * cos(radians(a)), y + q * 0.74 * sin(radians(a))

    v = np.full(f.X.shape, -9.0)
    if gone:
        for i in range(4):  # 굽이마다 끊으면 흩어진 조각으로 보인다. 넷으로만 길게 갈라진다
            half = 45 * (1 - gone)
            v = np.maximum(v, tube(f, [at(rot + 20 + i * 90 + half * t) for t in np.linspace(-1, 1, 140)], ws(140, lambda t: w * min(1, 0.15 + 4 * min(t, 1 - t)))))
    else:
        v = tube(f, [at(a) for a in np.linspace(0, 360, 420)], [w] * 420)
    f.put(v, ramp, [0, 0.2, 0.4, 0.62, 0.84])


def gongring() -> list[Fx]:
    fs = frames(104, 80, 12)
    cx, cy = 52, 42
    size = [9, 12.6, 13.4, 13.4, 13.4, 13.4, 13, 12.6, 11.6, 9.4, 7, 4.4]
    for k, f in enumerate(fs):
        for born in (1, 3, 5):
            t = k - born
            if t < 1 or t > 6:
                continue
            # 세 고리의 굽이를 맞추어야 서로 엇갈리지 않는다
            soundwave(f, cx, cy - 1, (0, 21, 28.5, 35, 40, 44, 46.6)[t], (0, 3, 3.4, 3.5, 3.1, 2.4, 1.6)[t], 9 * k, (0, 0, 0, 0, 0.12, 0.34, 0.6)[t])
        gong(f, cx, cy + (0 if k < 9 else -(k - 8) * 3), size[k], (0, 0, 3.4, 2.4, 3.4, 2.4, 3, 2, 0, 0, 0, 0)[k])
        if k in (1, 3, 5):
            bang(f, cx - 6, cy, 15, range(110, 260, 25), 4, 0, 0.35)
        if k < 7:
            back = (13, 0, 8, 0, 8, 0, 15)[k]
            gongstick(f, cx - 6 - back, cy + back * 0.5, (0.9, 1, 1, 1, 1, 1, 0.62)[k], -14 - back)
    return fs


# ---------- 짚공 골목: 터진 베개 ----------

def pillow(f: Fx, x: float, y: float, w: float, h: float, deg: float, torn: float = 0) -> None:
    """양 끝에 색동 베갯모를 댄 메밀 베개. torn은 윗솔기가 벌어진 폭"""
    k = Fx(f.w, f.h)
    u, v = turn(k, x, y, deg)
    e = np.abs(u / w) ** 3.4 + np.abs(v / h) ** 2.6
    on = e < 1
    lit = -(u * 0.3 / w + v * 0.8 / h) + 0.25
    # 골목의 베개와 같은 흰 몸에 붉은 깃, 색동 베갯모
    shade(k, on, lit, [P["ivory"][1], P["ivory"][2], P["ivory"][3], WHITE], [-0.35, 0.1, 0.85])
    trim = on & (np.abs(u) > w * 0.48)
    k.fill(trim, P["red"][2])
    k.fill(trim & (lit < -0.2), P["red"][1])
    k.fill(trim & (lit > 0.5), P["red"][3])
    cap = on & (np.abs(u) > w * 0.7)
    for i, (lo, mid, hi) in enumerate((SAEK[1], SAEK[4], SAEK[2], SAEK[3], SAEK[1])):
        z = cap & (np.floor((v / h + 1) * 2.5) == i)
        k.fill(z, mid)
        k.fill(z & (u < 0), hi)
    k.fill(on & (np.abs(np.abs(u) - w * 0.7) < 0.55), P["brass"][3])
    lay(f, k)
    if torn:
        m = [(x - torn, y - h * 0.86), (x - torn * 0.5, y - h * 0.5), (x, y - h * 0.62), (x + torn * 0.45, y - h * 0.42), (x + torn, y - h * 0.86), (x, y - h * 1.1)]
        k = Fx(f.w, f.h)
        k.fill(shape(k, spin_(m, (x, y), deg)), P["lacquer"][1])  # 벌어진 솔기 속은 어두워야 흰 몸에서 보인다
        lay(f, k)


def spin_(pts: Sequence[Pt], c: Pt, deg: float) -> list[Pt]:
    at = place(c[0], c[1], 1, deg)
    return [at(x - c[0], y - c[1]) for x, y in pts]


def husk(f: Fx, x: float, y: float, r: float, deg: float) -> None:
    """세모난 메밀 껍질"""
    k = Fx(f.w, f.h)
    pts = [polar(x, y, r * (1.25 if i == 0 else 1), deg + 120 * i) for i in range(3)]
    k.fill(shape(k, pts), P["lacquer"][2])
    k.fill(shape(k, [pts[0], pts[1], (x, y)]), P["lacquer"][4])
    lay(f, k)


def tuft(f: Fx, x: float, y: float, r: float, seed: int) -> None:
    """뭉실한 솜 한 줌"""
    k = Fx(f.w, f.h)
    puff(k, [(x - r * 0.62, y + r * 0.2, r * 0.7), (x + r * 0.66, y + r * 0.24, r * 0.66), (x, y - r * 0.2, r * 0.92)], COTTON[1:], seed, 1.4)
    lay(f, k, P["ivory"][0])


def huskpuff() -> list[Fx]:
    fs = frames(72, 64, 12)
    gy = 60
    bags = [(14, 15, 11, 7, -28, 0), (30, 27, 14, 9, -12, 0), (36, 36, 19, 8, 0, 0), (36, 37, 17, 12, 0, 6), (36, 43, 17, 9.5, 0, 10), (36, 49, 17, 7, 0, 9), (36, 53, 16.5, 5, 0, 7), (36, 56, 16, 3.4, 0, 0), (36, 57, 15, 2.6, 0, 0), (36, 57.5, 12, 2.1, 0, 0), (36, 58, 8, 1.7, 0, 0)]
    # (옆으로 가는 폭, 솟는 높이, 크기, 흔들림의 때)
    tufts = [(-26, 17, 5.2, 0), (25, 15, 5.4, 2), (-12, 25, 6.2, 4), (13, 24, 5.8, 1), (1, 17, 5, 3), (-20, 4, 4.4, 5)]
    g = np.random.default_rng(1508)
    husks = [((1.5 + i * 0.72) * (1 if i % 2 else -1), float(-g.uniform(5.2, 10.6)), float(g.uniform(0, 360)), i % 3) for i in range(16)]
    for k, f in enumerate(fs):
        if k == 1:
            for d in (-7, 3):
                swish(f, (6, 14 + d), (17, 20 + d), 1.7, 0, BREEZE)
        if k == 2:  # 배로 덮친 순간 눌린 바람이 양옆으로 샌다
            for side in (-1, 1):
                for dy, ln in ((-5, 9), (2, 12), (8, 8)):
                    swish(f, (36 + side * 21, 38 + dy), (36 + side * (21 + ln), 38 + dy * 1.6), 2.2)
        if k < len(bags):
            pillow(f, *bags[k])
        if k >= 3:
            t = k - 2
            for vx, vy, a, late in husks:
                q = t - late * 0.35
                x, y = 36 + vx * 2.6 * (1 - exp(-0.42 * q)), 31 + vy * q + 1.55 * q * q
                z = 2.5 if k < 9 else (2.2, 1.8, 1.4)[k - 9]
                rest = gy - 1.5 - (abs(int(a)) % 3) * (1 if abs(x - 36) < 16 else 0)
                if y >= rest:
                    y = rest
                    a = round(a / 120) * 120 + 90
                    if k >= 10 and int(a + vx * 10) % 2:
                        continue
                else:
                    a += 55 * q
                husk(f, min(max(x, 4), 68), max(4, y), z, a)
            for i, (dx, up, r, ph) in enumerate(tufts):
                e = 1 - exp(-0.95 * t)
                fall = 5 * max(0, t - 1.6) + 0.5 * (i % 3) * max(0, t - 2)
                x = 36 + dx * e + 2.6 * sin(k * 0.85 + ph)
                y = min(29 - up * e + fall, gy - r * 0.7 - 1)
                z = 1 if k < 9 else (0.9, 0.74, 0.55)[k - 9]
                tuft(f, min(max(x, 9), 63), max(9, y), r * z, 40 + i)
    return fs


# ---------- 지우개 ----------

def rubberbit(f: Fx, x: float, y: float, s: float, deg: float) -> None:
    """귀퉁이가 닳은 흰 지우개. (x, y)는 문지르는 모서리의 가운데. 흰 몸이 띠보다 길고 옆면이 보여야 페인트 통으로 보이지 않는다"""
    k = Fx(f.w, f.h)
    u, v = turn(k, x, y, deg)
    v = v + 9 * s
    e = np.abs(u / (6.6 * s)) ** 7 + np.abs(v / (9.6 * s)) ** 9
    on = e < 1
    side = u > 2.8 * s  # 그늘진 옆면
    k.fill(on, P["ivory"][3])
    k.fill(on & (u < -4.4 * s), WHITE)
    k.fill(on & side, P["ivory"][1])
    k.fill(on & (v > 7 * s), P["ivory"][2])  # 문질러 때 묻은 끝
    k.fill(on & (v > 7 * s) & side, P["ivory"][0])
    band = on & (v < -1.4 * s)
    k.fill(band, P["blue"][2])
    k.fill(band & (u < -4.4 * s), P["blue"][3])
    k.fill(band & side, P["blue"][1])
    k.fill(band & (v > -3.4 * s), P["brass"][3])
    k.fill(band & (v > -3.4 * s) & side, P["brass"][1])
    lay(f, k)


def crumb(f: Fx, x: float, y: float, s: float, deg: float, curl: float) -> None:
    """돌돌 말려 떨어지는 지우개 가루"""
    k = Fx(f.w, f.h)
    p = [polar(*polar(x, y, s * 0.5, deg), s, deg + 180 + curl * t) for t in np.linspace(-0.5, 0.5, 24)]
    on, u, _, _ = strip(k, dense(p), ws(len(dense(p)), lambda t: s * 0.42 * min(1, 0.4 + 1.9 * min(t, 1 - t))))
    k.fill(on, P["ivory"][1])
    k.fill(on & (u < 0.35), P["ivory"][2])
    k.fill(on & (u < -0.2), WHITE)
    lay(f, k, P["ivory"][0])  # 먹선을 두르면 뼛조각으로 보인다


def rubout() -> list[Fx]:
    fs = frames(72, 56, 11)
    gy = 52
    knots = [(9, 21), (57, 8), (13, 35), (58, 21), (17, 47), (58, 35)]
    way = dense([q for a, b in zip(knots, knots[1:]) for q in bez(a, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 - 2), b, 50)], 0.8)
    n = len(way)
    grow = [0.03, 0.2, 0.4, 0.6, 0.8, 1, 1, 1, 1, 1, 1]
    gone = [0, 0, 0, 0, 0, 0, 0.06, 0.3, 0.56, 0.78, 0.92]
    # (나오는 때, 처음 자리, 빠르기, 처음 각, 말린 정도)
    bits = [(1, 50, 17, 1.6, -2, 20, 110), (2, 22, 36, -2.2, -1.6, 90, 150), (2, 36, 26, 0.6, -2.6, 0, 120), (3, 52, 28, 1.8, -2.2, 160, 100), (3, 40, 26, 0.4, -1.2, 60, 160), (4, 22, 46, -2, -3, 210, 120),
            (4, 32, 42, -0.4, -3.4, 330, 150), (5, 57, 38, 1.4, -2.8, 10, 110), (5, 46, 40, 0.2, -2.4, 120, 150), (6, 52, 36, 0.8, -1.6, 240, 130)]
    for k, f in enumerate(fs):
        seg = way[: max(6, int(n * grow[k]))]
        on, u, s, _ = strip(f, seg, [3.9] * len(seg))
        streak = n2(150, u * 2.3, s / 17)  # 문지른 결은 길이를 따라 흐른다
        rough = on & (np.abs(u) < 0.5 + 0.7 * streak) & (streak > 0.24 + gone[k] * 0.55)
        if gone[k]:
            rough &= holes(f, 151, 7) > gone[k] * 0.72
        f.fill(rough, P["ivory"][2])
        f.fill(rough & (streak > 0.36), P["ivory"][3])
        f.fill(rough & (streak > 0.5), WHITE)
        f.clean(6)
        for born, x, y, vx, vy, a, curl in bits:
            t = k - born
            if t < 0:
                continue
            px, py = x + vx * t, y + vy * t + 0.95 * t * t
            z = 1 if k < 9 else (0.84, 0.64)[k - 9]
            if py > gy - 2:
                py, px = gy - 2, x + vx * min(t, 5)
            else:
                a += 50 * t
            crumb(f, min(max(px, 5), 67), max(5, py), 3.1 * z, a, curl)
        if k < 8:
            i = len(seg) - 1
            x, y = seg[i]
            z = 1
            if k == 0:
                x, y = 10, 23
            if k == 6:
                x, y, z = 60, 26, 0.72
            if k == 7:
                x, y, z = 61, 16, 0.42
            lean = (20, 24, -20, 24, -20, 24, 20, 20)[k]
            if 0 < k < 6:  # 쓱쓱 미는 쪽의 뒤로 남는 결
                back = -1 if lean > 0 else 1
                for dy in (-9, -15):
                    if 5 < x + back * 20 < 67:
                        swish(f, (x + back * 20, max(2, y + dy)), (x + back * 10, max(2, y + dy)), 1.5, 0, BREEZE)
            r = Fx(72, 56)
            rubberbit(r, x, max(y + 2, 20 * z + 1), z, lean)
            over(f, r)
    return fs


# ---------- 부침개 ----------

def pancake(f: Fx, x: float, y: float, rx: float, ry: float, deg: float, brown: float, phase: float = 0, droop: float = 0) -> None:
    """파를 얹은 부침개. brown은 익은 정도, droop은 몸에 덮여 양 끝이 처진 길이"""
    k = Fx(f.w, f.h)
    u, v = turn(k, x, y, deg)
    v = v - droop * np.clip(u / rx, -1.1, 1.1) ** 2
    a = np.arctan2(v / ry, u / rx)
    edge = 1 + 0.05 * np.sin(5 * a + phase) + 0.035 * np.sin(8 * a - phase * 2)
    deep = max(1.4, rx * 0.09)
    raw = [P["ivory"][1], P["paper"][3], P["ivory"][3], WHITE]
    done = [P["fox"][0], P["fox"][1], P["fox"][2], P["fox"][3]]
    side = np.hypot(u / rx, (v - deep) / ry) / edge < 1
    e = np.hypot(u / rx, v / ry) / edge
    k.fill(side, done[0] if brown > 0.6 else P["paper"][1])
    n = n2(161, u / 4.5 + 3, v / max(1.6, 4.5 * ry / rx))
    ramp = done if brown > 0.6 else raw
    k.fill(e < 1, ramp[2] if brown <= 0.6 else done[2])
    k.fill((e < 1) & (n > 0.62), ramp[1] if brown <= 0.6 else done[3])
    k.fill((e < 1) & (n < 0.28), WHITE if brown <= 0.6 else done[1])
    k.fill((e < 1) & (e > 0.86 - 0.2 * brown), P["fox"][3] if 0 < brown <= 0.6 else P["paper"][3] if brown <= 0.6 else done[1])
    if 0 < brown <= 0.6:
        k.fill((e < 1) & (e > 0.93), P["fox"][2])
    if rx > 7:
        flat_ = place(x, y, 1, deg)
        at = lambda p, q: flat_(p, q + droop * (p / rx) ** 2)  # noqa: E731
        for px, py, d in ((-0.5, -0.15, 20), (0.1, -0.5, -12), (0.52, 0.0, 34), (-0.1, 0.32, -26), (0.3, 0.52, 8), (-0.42, 0.48, 50)):
            p0, p1 = at((px - 0.17 * cos(radians(d))) * rx, (py - 0.2 * sin(radians(d))) * ry), at((px + 0.17 * cos(radians(d))) * rx, (py + 0.2 * sin(radians(d))) * ry)
            k.fill((tube(k, dense([p0, p1]), [1.25] * 99) > 0) & (e < 0.95), P["leaf"][3])
            k.fill((tube(k, dense([p0, p1]), [0.7] * 99) > 0) & (e < 0.95), P["leaf"][4])
        for px, py in ((-0.16, -0.12), (0.62, -0.34), (-0.68, 0.24)):
            q = at(px * rx, py * ry)
            k.fill((np.hypot(k.X - q[0], (k.Y - q[1]) * 1.3) < 1.6) & (e < 0.95), P["red"][2])
    lay(f, k)


def sizzle() -> list[Fx]:
    fs = frames(80, 64, 12)
    keys = [(14, 14, 11, 7, 30, 0, 0), (27, 17, 18, 9, -18, 0, -2), (39, 25, 23, 6, 8, 0, -5), (40, 35, 27, 7.6, 0, 0, 12), (40, 35, 26, 9, 0, 0, 9), (40, 36, 26, 8.6, 0, 0.3, 8), (40, 36, 25.6, 9, 0, 0.5, 7),
            (40, 29, 23, 4.6, -10, 0.5, -4), (41, 19, 19, 10.4, 10, 1, 0), (48, 13, 13.6, 8.4, 26, 1, 0), (55, 10, 8.4, 5.4, 40, 1, 0), (60, 7, 4.6, 3, 50, 1, 0)]
    # 기름방울 (나오는 때, 처음 x, 빠르기, 크기). 좌우가 같으면 꽃잎으로 보인다
    oil = [(3, 15, -3.4, -5.2, 2.5), (3, 27, -1.8, -8.8, 2.1), (3, 53, 1.5, -9.8, 2.7), (3, 65, 3, -6.2, 2.2), (5, 13, -2.2, -6.8, 1.9), (5, 67, 1.8, -4.8, 2.5)]
    # 김 (나오는 때, x, 말리는 쪽)
    wisps = [(4, 22, 1), (5, 54, 1), (6, 38, 1)]  # 좌우로 마주 말리면 뿔로 보인다
    for k, f in enumerate(fs):
        x, y, rx, ry, d, b, droop = keys[k]
        if k in (1, 2):
            for dx in (-0.8, 0, 0.8):
                swish(f, (x + dx * rx - 7, max(2, y - 17)), (x + dx * rx - 2, y - 8), 1.7, 0, BREEZE)
        if k == 3:
            bang(f, 40, 38, 37, (180, 197, 218, 242, 270, 298, 322, 343, 0), 5, 0, 0.5, SPARK)
        for born, wx, side in wisps:  # 김은 구불거리며 올라 끝이 말린다. 곧은 초승달이면 뿔로 보인다
            t = k - born
            if t < 0 or t > 6:
                continue
            h = (8, 13, 17, 19, 18, 15, 11)[t]
            y0 = 33 - 2 * max(0, t - 1)
            r = (2, 3, 3.6, 3.8, 3.6, 3, 2.2)[t]
            q = [(wx + side * 2.2 * sin(2 * pi * s + 0.4 * k), y0 - h * s) for s in np.linspace(0, 1, 50)]
            ex, ey = q[-1]
            q += [polar(ex + side * r, ey, r * (1 - 0.6 * s), (180 if side > 0 else 0) + side * 330 * s) for s in np.linspace(0, 1, 40)[1:]]
            q = [(px, max(2.4, py)) for px, py in q]
            f.put(tube(f, q, ws(len(q), lambda s: (1.6, 2.1, 2.2, 2, 1.7, 1.4, 1)[t] * min(1, 0.25 + 2 * s) * (1 if s < 0.7 else 1 - (s - 0.7) * 1.6))), SMOKY, [0, 0.35, 0.65])  # noqa: B023
        pancake(f, x, y, rx, ry, d, b, k * 0.9, droop)
        if k in (5, 6):  # 가장자리에서 지글거리는 거품
            for i in range(9):
                a = 20 + 40 * i + 17 * k
                q = polar(x, y + 1, rx + 1.4, a, ry / rx * 1.08)
                f.spark(q[0], q[1] + droop * ((q[0] - x) / rx) ** 2, 3 if i % 3 == 0 else 2, SUNNY)
        for born, ox, vx, vy, r in oil:
            t = (k - born) * 1.0
            if t < 0:
                continue
            px, py = ox + vx * (t + 0.6), 37 + vy * (t + 0.6) + 1.55 * (t + 0.6) ** 2
            if py < 58:
                drop(f, min(max(px, 5), 75), max(5, py), r, float(np.degrees(np.arctan2(vy + 3.1 * (t + 0.6), vx))), SUNNY, P["brass"][0], 1.9)
        if k >= 7:  # 떨어진 기름이 바닥에서 졸아든다
            z = (1, 0.9, 0.7, 0.5, 0.3)[k - 7]
            for px in (12, 29, 55, 68)[: 2 + 2 * (k > 7)]:
                g = Fx(80, 64)
                g.fill(np.hypot((g.X - px) / (5.4 * z), (g.Y - 59) / (2.3 * z)) < 1, P["brass"][2])
                g.fill(np.hypot((g.X - px + 1) / (2.6 * z), (g.Y - 58.4) / (1.1 * z)) < 1, P["fire"][4])
                lay(f, g, P["brass"][0])
    return fs


# ---------- 복점 마당: 엽전 먹기 ----------

def claypig(f: Fx, x: float, y: float, z: float, open_: float, cheek: float) -> None:
    """붉은 옹기 돼지의 얼굴. open_은 입이 벌어진 정도, cheek는 볼이 부푼 정도"""
    for s in (-1, 1):
        k = Fx(f.w, f.h)
        k.fill(shape(k, [(x + s * 3 * z, y - 8 * z), (x + s * 9.4 * z, y - 11.4 * z), (x + s * 9 * z, y - 3 * z)]), CLAY[1])
        k.fill(shape(k, [(x + s * 5 * z, y - 7.6 * z), (x + s * 8.4 * z, y - 9.6 * z), (x + s * 8 * z, y - 4.6 * z)]), P["rose"][1])
        lay(f, k)
    k = Fx(f.w, f.h)
    e = np.hypot((k.X - x) / (9.6 * z + cheek), (k.Y - y) / (8.8 * z + 0.3 * cheek))
    shade(k, e < 1, -((k.X - x) * 0.5 + (k.Y - y) * 0.75) / (9 * z) + 0.5 * np.sqrt(np.clip(1 - e * e, 0, 1)), CLAY, [0.0, 0.42, 0.98])
    lay(f, k)
    if z > 0.6:
        for s in (-1, 1):  # 흐뭇하게 감은 눈
            for i, j in ((-1, 1), (0, 0), (1, 0), (2, 1)):
                f.px(x + s * 5.8 * z + (i if s > 0 else -i), y - 4 * z + j, INK)
    if open_:
        k = Fx(f.w, f.h)
        e = np.hypot((k.X - x) / (5.4 * z), (k.Y - y - 4 * z) / (max(0.6, 4.4 * open_) * z))
        k.fill(e < 1, P["lacquer"][0])
        k.fill((e < 1) & (k.Y > y + 5.4 * z), P["rose"][1])
        lay(f, k)
    else:
        for i in range(-2, 3):
            f.px(x + i, y + 4.4 * z - (abs(i) == 2), INK)
    k = Fx(f.w, f.h)
    q = np.hypot((k.X - x) / (3.8 * z), (k.Y - y + 1.2 * z) / (2.7 * z))
    k.fill(q < 1, P["red"][3])
    k.fill((q < 1) & (k.Y < y - 2 * z), P["skin"][3])
    lay(f, k, CLAY[0])
    if z > 0.6:
        for s in (-1, 1):
            f.px(x + s * 1.5 * z, y - 1.2 * z, INK)
            f.px(x + s * 1.5 * z, y - 0.2 * z, INK)


def coinmunch() -> list[Fx]:
    fs = frames(64, 56, 12)
    cx, cy = 32, 27
    near = 0.82  # 이 앞까지는 얼굴 뒤로 돌고, 그 뒤로는 입으로 들어간다

    def at(i: int, t: float) -> Pt:
        a = 40 + 180 * (i % 2) + 26 * (i // 2) + 330 * t**0.9
        return polar(cx, cy + 1.5, 25.5 - 14 * (t / near) ** 1.3, a, 0.86)

    size = [0.62, 0.86, 1, 1, 1, 1, 1, 1, 1.04, 1.06, 0.76, 0.5]
    for k, f in enumerate(fs):
        many = [(i, (k + 1.6 - 0.62 * i) / 5.2) for i in range(11)]
        live = [(i, t) for i, t in many if 0 <= t < 1]
        for i, t in live:  # 빨려 드는 길. 곧으면 밖으로 쏘는 빛으로 읽힌다
            hi = min(t, near)
            p = [at(i, max(0, hi - 0.24 + 0.24 * s)) for s in np.linspace(0, 1, 40)]
            f.put(tube(f, p, ws(40, lambda s: 1.9 * s)), SUNNY, [0, 0.25, 0.5, 0.75])
        for i, t in sorted(live, key=lambda q: q[1]):
            if t < near:
                coin(f, *at(i, t), 5.2 - 1.6 * t, abs(cos(k * 0.9 + i)) * 0.6 + 0.4, 30 * i + 40 * k)
        gulp = [i for i, t in live if t >= near]
        pig = Fx(64, 56)
        claypig(pig, cx, cy, size[k], 1 if gulp or k < 2 else 0.4 if k < 9 else 0, 2 if k in (8, 9) else 0.22 * min(k, 7))
        if gulp:
            coin(pig, cx + (gulp[0] % 2) * 2 - 1, cy + 4.4, 3.1, 0.75, 40 * k)
        over(f, pig)
        if k == 9:  # 배가 불러 반짝인다
            for x, y, r in ((17, 15, 6), (48, 17, 5), (45, 42, 4)):
                glint(f, x, y, r, [P["brass"][2], P["fire"][4], WHITE])
        if k == 10:
            for x, y, r in ((18, 12, 4), (48, 13, 3)):
                glint(f, x, y, r, [P["brass"][2], P["fire"][4], WHITE])
    return fs


# ---------- 복주머니 ----------

def pouch(f: Fx, x: float, gy: float, z: float, fat: float, open_: float, untied: float) -> float:
    """붉은 비단 복주머니. gy는 바닥, open_은 입구가 벌어진 폭, untied는 끈이 풀린 정도. 입구의 높이를 돌려준다"""
    h = 20 * z * (0.72 + 0.28 * fat)
    ny, w = gy - h, 13.4 * z * (0.84 + 0.16 * fat)
    k = Fx(f.w, f.h)
    m = 3.6 * z + open_
    # 목 위의 주름 잡힌 입
    ruff = [(x - m * 0.8, ny + 1.5 * z), (x - m - 2.6 * z, ny - 5 * z), (x - m * 0.5, ny - 3.6 * z), (x, ny - 5.6 * z), (x + m * 0.5, ny - 3.6 * z), (x + m + 2.6 * z, ny - 5 * z), (x + m * 0.8, ny + 1.5 * z)]
    k.fill(shape(k, ruff), P["red"][2])
    k.fill(shape(k, [(x - m * 0.4, ny + z), (x - m - 1.6 * z, ny - 4.4 * z), (x - m * 0.5, ny - 3.4 * z)]), P["red"][3])
    lay(f, k)
    if open_ > 2:
        k = Fx(f.w, f.h)
        k.fill(np.hypot((k.X - x) / (m + z), (k.Y - ny + 3.6 * z) / (2 * z)) < 1, P["red"][0])
        lay(f, k)
    body = smooth([(x - m * 0.85, ny), (x - w * 0.86, ny + h * 0.36), (x - w, ny + h * 0.7), (x - w * 0.7, gy - 0.6), (x, gy), (x + w * 0.7, gy - 0.6), (x + w, ny + h * 0.7), (x + w * 0.86, ny + h * 0.36), (x + m * 0.85, ny)], 8)
    k = Fx(f.w, f.h)
    on = shape(k, body)
    lit = -((k.X - x) / w * 0.55 + (k.Y - gy + h * 0.5) / h * 0.9)
    shade(k, on, lit, [P["red"][0], P["red"][1], P["red"][2], P["red"][3]], [-0.62, -0.18, 0.42])
    for a in (-0.42, 0.0, 0.42):  # 목에서 퍼지는 주름
        k.fill(on & (tube(k, bez((x + a * m, ny), (x + a * w * 0.9, ny + h * 0.16), (x + a * w * 1.4, ny + h * 0.34), 24), ws(24, lambda t: 0.9 * (1 - t) + 0.3)) > 0), P["red"][0])
    lay(f, k)
    if z > 0.5:
        coin(f, x, gy - h * 0.4, 5.6 * z * min(1, 0.5 + 0.5 * fat), 1)
    # 끈. 매였을 때는 고리 둘, 풀리면 위로 튕겼다가 어깨를 타고 늘어진다. 양옆이 같으면 거미 다리로 보인다
    k = Fx(f.w, f.h)
    cy = ny + 0.6 * z
    for s in (-1, 1):
        if untied < 1:
            path = [(x + s * m * 0.4, cy), (x + s * 5 * z, cy + 2 * z), (x + s * 7 * z, cy + (8 + 2 * untied) * z)]
        else:
            fall = min(1, untied - 1)
            fly = [(m, 0), (9 * z, -4 * z), (14 * z, (0 if s > 0 else -4) * z), (18 * z, (-7 if s > 0 else -1) * z)]
            low = [(m, 0), (m + 2.6 * z, 1.6 * z), (w * 0.62, h * 0.3), (w * (0.98 if s > 0 else 0.7), h * (0.56 if s > 0 else 0.46))]
            path = [(x + s * (a[0] + (b[0] - a[0]) * fall), cy + a[1] + (b[1] - a[1]) * fall) for a, b in zip(fly, low)]
        p = smooth(path, 12)
        tip = p[-1]
        k.fill(tube(k, p, [1.1 * max(0.8, z)] * len(p)) > 0, P["brass"][2])
        down = min(gy - 1.5, tip[1] + 4.4 * z) if untied < 1 or untied > 1.5 else tip[1] - 3 * z
        q = dense([tip, (tip[0] + (0 if untied < 1 or untied > 1.5 else s * 3 * z), down)])
        k.fill(tube(k, q, ws(len(q), lambda t: (1.2 + 1.2 * t) * z)) > 0, P["teal"][2])
        if untied < 0.3:
            q = [polar(x + s * 4.6 * z, cy - 1.4 * z, 3.2 * z, a, 0.7) for a in range(0, 361, 15)]
            k.fill(tube(k, q, [1.1] * len(q)) > 0, P["brass"][3])
    if untied < 0.8:
        k.fill((np.abs(k.X - x) < m * 0.9) & (np.abs(k.Y - cy) < 1.5 * z), P["brass"][3])
    lay(f, k)
    return ny - 3 * z


GRAINS = [(P["ivory"][1], P["ivory"][3], WHITE), (P["red"][0], P["red"][2], P["red"][3]), (P["brass"][1], P["brass"][2], P["brass"][3])]


def grain(f: Fx, x: float, y: float, s: float, deg: float, c: int, edge: str = INK) -> None:
    """낟알 한 톨. 수북이 겹칠 때는 edge를 옅게 해야 새까매지지 않는다"""
    k = Fx(f.w, f.h)
    u, v = turn(k, x, y, deg)
    on = np.hypot(u / s, v / (s * 0.62)) < 1
    lo, mid, hi = GRAINS[c]
    k.fill(on, mid)
    k.fill(on & (v > s * 0.24), lo)
    k.fill(on & (v < -s * 0.05) & (np.abs(u) < s * 0.6), hi)
    lay(f, k, edge)


def bagburst() -> list[Fx]:
    fs = frames(64, 72, 12)
    x, gy = 32, 69
    # (크기, 부푼 정도, 입구, 풀린 정도)
    keys = [(0.8, 0.8, 0, 0), (1, 1.2, 0, 0.1), (1.04, 1.5, 1.4, 0.5), (1, 1.1, 5, 1), (1, 1, 5.4, 1.4), (1, 0.9, 5.4, 2), (1, 0.7, 5, 2), (1, 0.45, 4.6, 2), (1, 0.2, 4, 2), (0.86, 0, 3, 2), (0.66, 0, 2, 2), (0.46, 0, 1, 2)]
    arms = [(-2.9, -11.6), (-1.5, -13.6), (0, -14.4), (1.5, -13.6), (2.9, -11.6)]
    g_ = 2.8
    dice = np.random.default_rng(1511)
    # 낟알 하나하나의 (옆 빠르기, 떠나는 때, 솟는 빠르기, 빛깔, 처음 각). 갈래를 따라가되 조금씩 어긋나야 분수로 읽히고 등뼈로 보이지 않는다
    seeds = [(arms[a][0] + float(dice.uniform(-0.3, 0.3)), 0.95 * (i // 5) + 0.17 * (i % 5), arms[a][1] + float(dice.uniform(-0.4, 0.8)), (0, 1, 2)[i % 3], float(dice.uniform(0, 180))) for i, a in enumerate([2, 0, 4, 1, 3] * 6)]
    husk_ = (P["ivory"][0], P["lacquer"][0], P["brass"][0])
    for k, f in enumerate(fs):
        z, fat, op, un = keys[k]
        front = Fx(64, 72)
        my = pouch(front, x, gy, z, fat, op, un)
        t = (k - 2) * 1.7
        if 2 < k < 9:  # 낟알 뒤의 고운 가루 줄기가 분수의 갈래를 이어 준다
            v = np.full(f.X.shape, -9.0)
            for vx, vy in arms:
                ages = np.linspace(max(0, t - 6.4), t, 90)
                p = [(x + vx * a, my + 2 + vy * a + g_ * a * a / 2) for a in ages]
                p = [q for q in p if q[1] < 66]
                if len(p) > 5:
                    v = np.maximum(v, tube(f, p, ws(len(p), spindle((3.8, 4.2, 4.4, 4, 3.2, 2)[k - 3], 0.5))))
            f.put(v, [P["brass"][1], P["brass"][2], P["brass"][3], P["fire"][4]], [0, 0.22, 0.45, 0.7])
        for i, (vx, born, slow, c, a) in enumerate(seeds):
            q = t - born
            if k < 3 or q < 0:
                continue
            px, py = x + vx * q, my + 2 + slow * q + g_ * q * q / 2
            if py > 67.5:
                if k == 11 and i % 2:
                    continue
                px, py, a = x + vx * 8.6, 68 - 2.4 * (i % 3 == 0), 0
            else:
                a += 60 * q
            grain(f, min(max(4, px), 60), max(4, py), 3.1 if k < 10 else (2.6, 1.9)[k - 10], a, c, husk_[c])
        if k == 3:
            bang(f, x, my, 20, (180, 206, 232, 308, 334, 0), 4, 0, 0.4)
        if k == 1:
            for s in (-1, 1):
                p = [(x + s * (19 + 2 * sin(pi * q)), 46 + 18 * q) for q in np.linspace(0, 1, 30)]
                f.put(tube(f, p, ws(30, spindle(1.9, 0.5))), SPARK, [0, 0.35, 0.7])
        over(f, front)
    return fs


# ---------- 점괘 막대 ----------

def lotstick(f: Fx, x: float, y: float, ln: float, deg: float, bend: float, z: float = 1) -> None:
    """점괘통이 던지는 것과 같은 납작한 대쪽. 박히는 쪽이 붉고 뒤는 맨 대나무에 물결줄을 새겼다. (x, y)는 박히는 끝, bend는 꼬리가 휘는 폭"""
    t = polar(x, y, ln, deg + 180)
    t = polar(*t, bend, deg + 90)
    p = dense(bez((x, y), polar(x, y, ln * 0.55, deg + 180), t, 50))
    w = 2.9 * z
    d = np.gradient(np.array(p, float), axis=0)
    d /= np.maximum(np.hypot(d[:, 0], d[:, 1]), 1e-6)[:, None]
    rim = [[(a + e * w * d[i, 1], b - e * w * d[i, 0]) for i, (a, b) in enumerate(p)] for e in (-1, 1)]
    k = Fx(f.w, f.h)
    on = shape(k, rim[0] + rim[1][::-1])  # 양 끝이 네모나야 피리나 방망이로 보이지 않는다
    _, u, s, _ = strip(k, p, [w + 2] * len(p))
    u = u * (w + 2) / w
    top = float(s.max())
    red = s < top * 0.46
    k.fill(on, P["paper"][2])
    k.fill(on & (u > 0.3), P["paper"][3])
    k.fill(on & (u < -0.55), P["paper"][0])
    k.fill(on & (np.abs(u * w - 1.0 * z * np.sin(s * 0.9)) < 0.6) & (s > top * 0.6) & (s < top - 3 * z), P["lacquer"][1])
    k.fill(on & red, P["red"][2])
    k.fill(on & red & (u > 0.3), P["red"][3])
    k.fill(on & red & (u < -0.55), P["red"][1])
    k.fill(on & (np.abs(s - top * 0.5) < 1.3 * z), P["ivory"][3])
    lay(f, k)


def sticktoss() -> list[Fx]:
    fs = frames(72, 40, 11)
    tip, long_ = (48, 26), 37
    fly = [(23, 15, 11), (39, 21, 13)]
    shake = [0, 8.6, -7.6, 6.4, -5, 3.2]
    for k, f in enumerate(fs):
        if k < 2:
            x, y, d = fly[k]
            lotstick(f, x, y, (20, 35)[k], d, 0)
            for dy, a, b in ((-9, 4, 20), (9, 1, 16)):
                if k:
                    swish(f, (a, y - 8 + dy), (a + b, y - 4 + dy), 1.8, 0, BREEZE)
        elif k < 8:
            j = k - 2
            if j < 4:  # 박힌 자리가 쩍 갈라진다
                g = Fx(72, 40)
                for a, r in ((-62, 11), (-20, 9), (28, 11), (74, 9)):
                    r *= (0.6, 1, 1, 0.8)[j]
                    p = dense([tip, polar(*tip, r * 0.5, a + 16), polar(*tip, r, a)])
                    g.fill(tube(g, p, ws(len(p), lambda q: 1.9 * (1 - q) + 0.35)) > 0, INK)
                over(f, g)
            if j == 0:
                bang(f, *tip, 15, (-64, -96, -32, 32, 0, 96, 64), 4.4, 4, 0.1)
            else:
                for g_ in (1, 2):  # 방금 지나온 쪽에 겹겹이 남는 떨림의 자취
                    b_ = shake[j] * (1 - 0.95 * g_)
                    end = polar(*polar(*tip, long_ + 1, 194), b_, 104)
                    q = bez(tip, polar(*tip, long_ * 0.55, 194), end, 60)[22 + 8 * g_ :]
                    q = [(max(2, a), min(max(2, b), 37)) for a, b in q]
                    f.put(tube(f, q, ws(len(q), spindle(1.9 - 0.4 * g_ - 0.1 * j, 0.6))), BREEZE, [0, 0.25, 0.5, 0.75])
            lotstick(f, *tip, long_, 14, shake[j])
        else:  # 힘이 빠져 떨어지며 멀어진다
            x, y, ln, d, z = ((50, 32, 30, 38, 0.86), (46, 35, 19, 66, 0.66), (43, 35, 10, 96, 0.46))[k - 8]
            lotstick(f, x, y, ln, d, 0, z)
        # 튀는 부스러기
        t = k - 2
        if 0 < t < 6:
            for i, (vx, vy) in enumerate(((2.4, -4.6), (3, -1.8), (1, -5.6), (2.7, 0.4))):
                px, py = tip[0] + 2 + vx * t, tip[1] + vy * t + 0.9 * t * t
                if py < 36 and px < 68:
                    grain(f, px, max(3, py), 2 if t < 4 else 1.6, 70 * i + 60 * t, 1)
    return fs


# ---------- 복조리 ----------

def jori(f: Fx, x: float, y: float, s: float, deg: float) -> None:
    """대로 엮은 복조리. (x, y)는 담는 자리의 가운데, 자루는 왼쪽 위로 뻗는다"""
    at = place(x, y, s, deg)
    rod(f, at(-0.72, -0.12), at(-2.0, -0.74), max(1, 0.13 * s), [P["paper"][0], P["paper"][1], P["paper"][3]])
    k = Fx(f.w, f.h)
    a, b = at(-1.86, -0.66), at(-1.9, 0.0)  # 자루의 색실
    k.fill(tube(k, dense([a, b]), ws(len(dense([a, b])), lambda t: (0.07 + 0.11 * t) * s)) > 0, P["red"][2])
    lay(f, k)
    k = Fx(f.w, f.h)
    rim = smooth([at(-1.06, -0.1), at(-0.2, -0.46), at(0.86, -0.52), at(1.06, -0.36), at(0.9, 0.02), at(-0.1, 0.12), at(-1.06, -0.1)], 10)
    bowl = smooth([at(-1.06, -0.1), at(-0.5, 0.42), at(0.24, 0.66), at(0.86, 0.36), at(1.06, -0.36)], 10) + [at(0, -0.4)]
    u, v = turn(k, x, y, deg)
    cell = max(4, 0.42 * s)
    seam = ((u + v) % cell < 1.1) | ((u - v) % cell < 1.1)  # 엮은 결이 보여야 바가지가 아니라 조리다
    on = shape(k, bowl)
    k.fill(on, P["paper"][2])
    k.fill(on & (v > 0.26 * s), P["paper"][1])
    k.fill(on & seam, P["dirt"][2])
    inner = shape(k, rim)
    k.fill(inner, P["dirt"][1])
    k.fill(inner & seam, P["paper"][0])
    # 복조리 몹처럼 풋대로 테를 두른다. 굵으면 참외 껍질로 보인다
    hoop = dense(rim)
    k.fill(tube(k, hoop, [max(1, 0.13 * s)] * len(hoop)) > 0, P["paper"][3])
    k.fill(tube(k, hoop, [max(0.8, 0.06 * s)] * len(hoop)) > 0, P["leaf"][4])
    lay(f, k)


def shinegrain(f: Fx, x: float, y: float, s: float, ray: float) -> None:
    """체를 지나며 빛을 머금은 쌀알"""
    if ray:
        glint(f, x, y, ray, [P["brass"][2], P["brass"][3], P["fire"][4]])
    # 둥근 빛을 두르면 엽전으로 보인다. 길쭉한 낟알에 금빛 테만 두른다
    k = Fx(f.w, f.h)
    u, v = turn(k, x, y, 62 + 28 * ((int(x) + int(y)) % 3))
    k.fill(np.hypot(u / (s + 1.1), v / (s * 0.5 + 1.1)) < 1, P["fire"][4])
    k.fill(np.hypot(u / s, v / (s * 0.5)) < 1, WHITE)
    lay(f, k, P["brass"][1])


def ricesift() -> list[Fx]:
    fs = frames(72, 72, 12)
    # (조리의 자리, 크기, 기울기)
    # 머리 위에 떠 있어야 얼굴을 덮은 바가지로 보이지 않는다
    keys = [(48, 10, 8, -26), (44, 15, 11, -18), (40, 18, 13, -10), (40, 19, 14, 0), (42, 18, 14, 8), (38, 18.6, 14, -7), (42, 18, 14, 8), (38, 18.6, 14, -7), (41, 17, 13, 6), (43, 14, 10, -6), (45, 11, 7, -14), (47, 8, 4.4, -24)]
    up = [(8, 0), (20, 1.1), (33, 0.4), (46, 1.4), (59, 0.2), (14, 2.2), (27, 2.8), (40, 2.4), (53, 3), (64, 2)]
    # (나오는 때, x, 끝나는 높이)
    down = [(4, 30, 62), (4, 46, 58), (5, 22, 66), (5, 38, 64), (5, 54, 66), (6, 30, 60), (6, 47, 64), (7, 24, 58), (7, 39, 66), (7, 53, 60), (8, 32, 66), (8, 46, 62)]
    for k, f in enumerate(fs):
        x, y, s, d = keys[k]
        for x0, late in up:  # 바닥에서 떠올라 조리 위로 모인다
            t = (k + 1 - late) / 4
            if t < 0 or t > 1.24:
                continue
            q = min(t, 1)
            px = x0 + (x + (x0 - 36) * 0.36 - x0) * q**1.6 + 4 * sin(q * 6 + x0)
            py = 67 - 62 * sin(q * pi / 2) + (9 * (t - 1) / 0.24 if t > 1 else 0)
            tail = [(px - 1.4 * sin(q * 6 + x0) * a / 5, min(70, py + 2 + a)) for a in np.linspace(0, 9 * (1 - q) + 1, 20)]
            f.put(tube(f, tail, ws(20, lambda a: 1.4 * (1 - a))), BREEZE[1:], [0, 0.4, 0.7])
            grain(f, min(max(4, px), 68), max(4, py), 3, 90 + 30 * sin(k + x0), 0)
        for born, x1, end in down:
            t = k - born
            if t < 0 or t > 4:
                continue
            py = 32 + 5 * t + 2.2 * t * t
            if py < end:
                if t > 0:  # 꼬리를 이으면 촛불로 보인다. 띄엄띄엄 남는 반짝임으로 둔다
                    f.spark(x1 + (1 if x1 % 2 else -1), py - 7, 3, SUNNY)
                shinegrain(f, x1, py, 2.6, 0)
            else:  # 몸에 닿아 환하게 스민다
                r = (7, 6, 4.6, 3.4, 2.4)[min(4, max(0, t - 2))]
                shinegrain(f, x1, end, 2.4 if t < 4 else 1.8, r)
        jori(f, x, y, s, d)
    return fs


EFFECTS: list[tuple[str, Callable[[], list[Fx]], int, tuple[int, int]]] = [
    ("discspin", discspin, 14, (80, 48)), ("tasselburst", tasselburst, 13, (64, 64)), ("stringpull", stringpull, 12, (64, 96)), ("spurkick", spurkick, 15, (72, 56)),
    ("vanespin", vanespin, 14, (80, 72)), ("gongring", gongring, 13, (104, 80)), ("huskpuff", huskpuff, 12, (72, 64)), ("rubout", rubout, 13, (72, 56)),
    ("sizzle", sizzle, 13, (80, 64)), ("coinmunch", coinmunch, 13, (64, 56)), ("bagburst", bagburst, 13, (64, 72)), ("sticktoss", sticktoss, 14, (72, 40)),
    ("ricesift", ricesift, 12, (72, 72)),
]


# ---------- 묶기 ----------

def build() -> tuple[Image.Image, dict[str, dict[str, int]]]:
    strips, meta, y = [], {}, 0
    for name, fn, fps, (w, h) in EFFECTS:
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


def main() -> None:
    im, meta = build()
    bad = off_palette(im)
    assert not bad, f"공용 색이 아님: {bad}"
    alpha = {a for a, n in enumerate(im.getchannel("A").histogram()) if n}
    assert alpha <= {0, 255}, f"반투명 픽셀: {alpha}"
    assert im.width <= 2048 and im.height <= 2048, f"휴대폰 텍스처 한도를 넘음: {im.size}"
    save(im, "fx15.png", meta)
    print(f"fx15.png {im.width}x{im.height}, 효과 {len(meta)}개")


if __name__ == "__main__":
    main()
