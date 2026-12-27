"""달 없는 절 둘레의 효과 가운데 종루와 산신각의 열 가지. fx_haunt.py가 fx9.png로 묶는다

- 형식과 화풍은 fx_foes.py와 같다. 한 줄에 효과 하나, 반투명 없음.
- 방향이 있는 효과는 왼쪽에서 오른쪽으로 친다.
- 물건(홍시, 종, 구슬, 깃, 부적, 종이, 떡)에만 INK 외곽선을 두른다. 소리, 빛, 연기는 외곽선이 없다.
- 부적의 무늬는 좌우가 같은 곡선이다. 글자를 쓰지 않는다.
"""
from __future__ import annotations

import sys
from math import cos, pi, radians, sin
from pathlib import Path
from typing import Callable, Sequence

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fx import FIRE, WHITE, Fx, Pt, bez, dense, polar, spindle, ws  # noqa: E402
from fx_foes import WIND, feather, frames, lay, n2, puff, shade, strip, tube, turn  # noqa: E402
from fx_pass import over  # noqa: E402
from fx_vale import fan, leaflet, shape  # noqa: E402
from pix import INK, PAL as P, rgba  # noqa: E402

GOLDEN = [P["brass"][1], P["brass"][2], P["brass"][3], P["fire"][4], WHITE]
PULP = [P["lacquer"][2], P["fire"][1], P["fire"][2], P["fire"][3], P["fire"][4]]
BRONZE = [P["teal"][0], P["teal"][1], P["teal"][2], P["teal"][3]]
LOG = [P["dirt"][0], P["dirt"][1], P["dirt"][3], P["dirt"][5]]
BEAD = [P["lacquer"][1], P["lacquer"][3], P["lacquer"][4], P["fox"][3]]
GRAIN = [P["dirt"][0], P["dirt"][2], P["dirt"][4], P["paper"][3]]
DOWN = [P["ivory"][1], P["ivory"][2], P["ivory"][3], WHITE]
FUR = [P["mono"][1], P["hair"][0], P["hair"][1], P["steel"][1]]
SHEEN = P["steel"][2]
HEX = [P["purple"][0], P["purple"][1], P["purple"][2], P["purple"][3], P["purple"][4], WHITE]
MIST = [P["purple"][1], P["purple"][2], P["purple"][3], P["purple"][4]]
HOT = [P["fire"][1], P["fire"][2], P["fire"][3], P["fire"][4], WHITE]
WARM = [P["brass"][1], P["brass"][2], P["brass"][3], P["fire"][4], WHITE]
SET = [P["paper"][0], P["paper"][2], P["paper"][3], P["ivory"][3], WHITE]
FLOUR = [P["paper"][1], P["paper"][3], P["ivory"][3], WHITE]


# ---------- 도구 ----------

def ooze(f: Fx, blobs: Sequence[tuple[float, float, float]], necks: Sequence[tuple[Pt, Pt, float, float]], ramp: Sequence[str], gloss: str | None = WHITE,
         edge: str | None = INK) -> None:
    """서로 달라붙는 덩이. ramp는 그늘에서 빛까지 넷이나 다섯"""
    v = np.zeros(f.X.shape)
    for x, y, r in blobs:
        v += np.clip(1 - ((f.X - x) ** 2 + (f.Y - y) ** 2) / (r * 1.65) ** 2, 0, None) ** 2
    for (ax, ay), (bx, by), wa, wb in necks:
        d = np.array([bx - ax, by - ay])
        t = np.clip(((f.X - ax) * d[0] + (f.Y - ay) * d[1]) / max(1e-6, float(d @ d)), 0, 1)
        w = (wa + (wb - wa) * t) * 1.65
        v += np.clip(1 - ((f.X - ax - d[0] * t) ** 2 + (f.Y - ay - d[1] * t) ** 2) / w**2, 0, None) ** 2
    on = v > 0.4
    h = np.sqrt(np.clip(v - 0.4, 0, 1.1))
    gy, gx = np.gradient(h)
    lit = 0.62 * gx + 0.78 * gy
    k = Fx(f.w, f.h)
    shade(k, on, 0.42 + lit * 2.0 + h * 0.12, ramp, [0.18, 0.5, 0.86, 1.02][: len(ramp) - 1])
    if gloss:
        for x, y, r in blobs:
            if r > 3:
                for a in np.linspace(-160, -105, 12):
                    k.px(*polar(x, y, r * 0.55, a, 0.85), gloss)
    lay(f, k, edge)


def shake_ring(f: Fx, cx: float, cy: float, rx: float, ry: float, wid: Callable[[float], float], ramp: Sequence[str], th: Sequence[float]) -> None:
    """각도마다 굵기가 다른 고리. wid는 각도(도)를 받는다"""
    m = max(60, int((rx + ry) * 4))
    ang = np.linspace(0, 360, m)
    pts = [(cx + rx * cos(radians(a)), cy + ry * sin(radians(a))) for a in ang]
    f.put(tube(f, pts, [wid(a) for a in ang]), ramp, th)


# ---------- 홍시 ----------

def calyx(f: Fx, x: float, y: float, s: float, deg: float, flat: float = 1) -> None:
    """감꼭지. 네 갈래 잎과 꼬투리. flat은 눌려 보이는 정도"""
    k = Fx(f.w, f.h)
    u, v = turn(k, x, y, deg)
    v = v / flat
    r, a = np.hypot(u, v), np.degrees(np.arctan2(v, u))
    lobe = np.abs(((a + 45) % 90) - 45) / 45
    on = r < s * (1 - 0.62 * lobe**0.8)
    k.fill(on, P["leaf"][3])
    k.fill(on & (k.X + k.Y < x + y + 0.6), P["leaf"][4])
    k.fill(on & (lobe < 0.22) & (r > 1.2), P["leaf"][2])
    k.fill(r < 1.2, P["dirt"][5])
    lay(f, k)


def persimmon(f: Fx, x: float, y: float, r: float, deg: float, sx: float = 1.0, sy: float = 0.9) -> None:
    """무르익은 홍시. deg는 꼭지가 향하는 쪽"""
    k = Fx(f.w, f.h)
    dx, dy = (k.X - x) / (r * sx), (k.Y - y) / (r * sy)
    d = np.hypot(dx, dy)
    on = d < 1
    lit = -(0.5 * dx + 0.72 * dy) + 0.5 * np.sqrt(np.clip(1 - d * d, 0, 1))
    shade(k, on, lit, [P["fire"][0], P["fire"][1], P["fire"][2], P["fire"][3]], [-0.32, 0.16, 0.8])
    k.fill(on & (np.hypot(dx + 0.42, dy + 0.4) < 0.17), WHITE)
    k.fill(on & (np.hypot(dx, dy) > 0.86) & (dx > 0.35) & (dy > 0.2), P["fire"][2])  # 속이 비치는 아랫볼
    lay(f, k)
    top = polar(x, y, r * 0.78, deg, sy)
    calyx(f, *top, r * 0.62, deg + 45, 0.8)


def peel(f: Fx, x: float, y: float, s: float, deg: float) -> None:
    """찢긴 껍질 한 조각. 겉은 붉고 속은 노랗다"""
    k = Fx(f.w, f.h)
    leaflet(k, *polar(x, y, s / 2, deg + 180), s, s * 0.36, deg, lambda t: np.sin(pi * t**0.75) ** 0.8, [P["fire"][1], P["fire"][1], P["fire"][2], P["fire"][3]], s * 0.35)
    lay(f, k)


def splat() -> list[Fx]:
    n = 11
    fs = frames(56, 48, n)
    cx, cy = 31, 22
    for k, (x, y, d) in enumerate(((13, 14, -70), (23, 19, -25))):
        f = fs[k]
        for off, w, ln in ((-5, 1.6, 15), (6, 1.8, 17)):  # 가르는 바람
            a = polar(x, y, off * 1.25, 117)
            p = [q for q in dense([polar(*a, ln, 207), a]) if q[0] > 3 and q[1] > 3]
            f.put(tube(f, p, ws(len(p), spindle(w, 0.7))), WIND[1:], [0, 0.3, 0.55, 0.8])
        persimmon(f, x, y, 8.4, d)
    # 터지는 갈래: (각도, 길이, 뿌리 굵기, 끝 방울). 날아온 쪽의 맞은편으로 더 멀리 튄다
    arms = [(-146, 13, 3.2, 1.6), (-100, 17, 3.4, 2.4), (-62, 20, 4.2, 3.0), (-28, 24, 3.4, 2.0), (-2, 22, 4.8, 3.8), (30, 24, 3.4, 2.2), (66, 20, 4.2, 3.0), (112, 16, 3.2, 2.2), (170, 14, 3.0, 1.7)]
    # 흘러내리는 줄기: (x, 늦음, 빠르기, 굵기)
    runs = [(20, 0.9, 3.4, 2.0), (28, 0.0, 4.0, 2.7), (36, 0.5, 3.5, 2.3), (44, 1.1, 3.9, 2.0)]
    reach = (0, 0, 0.5, 0.92, 1.06, 1.0, 0.72, 0.4, 0, 0, 0)
    for k in range(2, n):
        f = fs[k]
        if k == 2:
            fan(f, cx, cy, [(a, r) for a, r in ((-90, 19), (-45, 21), (0, 22), (45, 21), (90, 21), (135, 19), (180, 17), (-135, 17))], 4.2, FIRE[3:], 0)
        slide = max(0, k - 4) * 2.2
        blobs, necks = [], []
        q = reach[k]
        if q:
            for i, (a, r, w, e) in enumerate(arms):
                if q < 0.8 and k > 4 and i % 2:
                    continue
                tip = polar(cx, cy + slide, r * q, a, 0.82)
                tip = (min(tip[0], 51), max(tip[1], 5))
                necks.append(((cx, cy + slide), tip, w * (1 if k < 6 else 0.8), e * 0.5))
                blobs.append((*tip, e * (0.8 if k == 2 else 1 if k < 6 else 0.8)))
            m = (0, 0, 8, 7.4, 7, 6.4, 5.4, 4)[k]
            blobs += [(cx, cy + slide, m), (cx - 6, cy + 2 + slide, m * 0.6), (cx + 6, cy + 1 + slide, m * 0.66)]
        if k >= 5:
            for i, (x, late, sp, w) in enumerate(runs):
                t = k - 4 - late
                if t <= 0:
                    continue
                y1 = min(43, cy + 7 + sp * t * 1.4)
                if k < 8:
                    necks.append(((x, min(cy + 3 + slide, y1 - 1)), (x, y1), w * 0.7, w * 0.8))
                    blobs.append((x, y1, w * 1.05))
                if k >= 7:
                    s = (4.4, 6.4, 5.6, 4.6)[i] * (0, 0, 0, 0, 0, 0, 0, 0.6, 1, 0.75, 0.34)[k]
                    necks.append(((x + 1 - s, 44), (x + 1 + s, 44), 1.9 if k < 10 else 1.4, 1.9 if k < 10 else 1.4))
            if k >= 8:  # 웅덩이에 남은 속살
                m = (4.6, 3.2, 1.8)[k - 8]
                blobs += [(29, 43 - m * 0.45, m), (36, 43.4 - m * 0.3, m * 0.8)]
        ooze(f, blobs, necks, PULP if k < 5 else PULP[:4])
        if k in (3, 4):  # 떨어져 나간 방울
            for i, (a, r, _, e) in enumerate(arms):
                if i % 2 == (k == 4):
                    x, y = polar(cx, cy, r + 5 + (k - 3) * 2, a + 8, 0.82)
                    if 4 < x < 52 and 4 < y < 44:
                        ooze(f, [(x, y, 1.7)], [], PULP[1:], None)
    # 튀는 껍질: (빠르기 x, 빠르기 y, 크기, 처음 각도, 도는 속도)
    for vx, vy, s, a, sp in ((-5.0, -4.0, 10, 200, -50), (5.2, -4.6, 9, -40, 55), (1.6, 3.0, 8, 60, 40)):
        for k in range(3, 9):
            t = k - 2.4
            x, y = cx + vx * (t + 1.4), cy + vy * (t + 1.4) + 0.95 * t * t
            if s / 2 + 2 < x < 54 - s / 2 and s / 2 + 1 < y < 45 - s / 2:
                peel(fs[k], x, y, s * (1 if k < 7 else 0.85), a + sp * t)
    # 꼭지는 튕겨 올랐다가 웅덩이에 내려앉는다
    for k, (x, y, d, fl) in {3: (27, 10, -20, 0.8), 4: (24, 7, 30, 1), 5: (22, 9, 75, 0.7), 6: (21, 16, 120, 1), 7: (22, 27, 160, 0.7), 8: (24, 39, 200, 0.6), 9: (24, 40, 200, 0.55), 10: (24, 41, 200, 0.55)}.items():
        calyx(fs[k], x, y, 5.6 if k < 10 else 4.8, d, fl)
    return fs


# ---------- 종소리 ----------

def bell(f: Fx, x: float, y: float, deg: float, s: float = 1.0) -> None:
    """청동 범종. (x, y)는 매달린 고리의 자리"""
    u, v = turn(f, x, y, deg)
    u, v = u / s, v / s
    k = Fx(f.w, f.h)
    ringy = np.abs(np.hypot(u, v - 2.5) - 2.7) < 1.15  # 용뉴
    k.fill(ringy, P["brass"][1])
    k.fill(ringy & (u < 0), P["brass"][3])
    t = np.clip((v - 5) / 29, 0, 1)
    half = 13.2 * np.where(t < 0.2, np.sqrt(np.clip(1 - (1 - t / 0.2) ** 2, 0, 1)) * 0.66 + 0.02, 0.66 + 0.34 * np.clip((t - 0.2) / 0.8, 0, 1) ** 0.8)
    on = (v >= 5) & (v < 34) & (np.abs(u) < half)
    q = u / np.maximum(half, 0.1)
    shade(k, on, 0.35 - q * 0.75 - np.abs(q + 0.42) * 0.7, BRONZE, [-0.42, 0.16, 0.5])
    k.fill(on & (np.abs(q + 0.45) < 0.09) & (v > 9), WHITE)
    lit = on & (q < 0.15)
    for a, b in ((10.5, 12.5), (29.5, 32)):  # 띠
        band = on & (v >= a) & (v < b)
        k.fill(band, P["brass"][1])
        k.fill(band & lit, P["brass"][3])
    for sx in (-1, 1):  # 유곽의 젖꼭지 무늬
        for i in range(2):
            for j in range(2):
                k.fill(np.hypot(u - sx * (3.6 + i * 3), v - 15.5 - j * 3) < 0.75, P["brass"][3 if sx < 0 else 2])
    d = np.hypot(u, v - 24.2)  # 당좌
    k.fill(on & (d < 3.4), P["brass"][1])
    k.fill(on & (d < 2.6), P["brass"][3])
    k.fill(on & (d < 1.1), P["lacquer"][2])
    k.fill(on & (v >= 33), BRONZE[0])
    lay(f, k)


def gilt_bell(x: float, y: float, deg: float, hollow: bool = False) -> Fx:
    """금빛 잔상으로만 남은 종. hollow면 몸통이 비고 윤곽과 띠만 남는다"""
    b = Fx(96, 96)
    bell(b, x, y, deg)
    src = b.a.copy()
    for c, to in zip((*BRONZE, INK), (*P["brass"], P["brass"][2 if hollow else 0])):
        same = (src == rgba(c)).all(-1)
        b.a[same] = 0 if hollow and c != INK else rgba(to)
    return b


def ram(f: Fx, x: float, y: float) -> None:
    """종을 치는 통나무. (x, y)는 때리는 끝"""
    k = Fx(f.w, f.h)
    s = x - k.X
    ln = min(26.0, x - 3)
    v = k.Y - y
    for rx in (6, 19):  # 매단 줄
        if rx < ln:
            k.fill((np.abs(s - rx) < 0.8) & (v > -15) & (v < 0), P["paper"][2])
    on = (s >= 0) & (s < ln) & (np.abs(v) < 4.6)
    shade(k, on, -v / 4.6 + (n2(1201, s / 7, v / 1.1) - 0.5) * 0.7, LOG, [-0.5, -0.05, 0.5])
    k.fill(on & (s < 1.6), P["dirt"][4])
    for rx in (6, 19):
        band = on & (np.abs(s - rx) < 1.6)
        k.fill(band, P["paper"][1])
        k.fill(band & (v < 0), P["paper"][3])
    lay(f, k)


def belltoll() -> list[Fx]:
    n = 12
    fs = frames(96, 96, n)
    cx, cy, top = 48, 48, 29
    # 종의 기울기와 옆으로 떨리는 폭
    sway = (0, 13, -11, 9, -8, 6, -5, 4, -3, 0, 0, 0)
    log = (31, 36.5, 29, 20, 11)
    for k, f in enumerate(fs):
        for i in range(4):
            t = k - 0.2 - i * 1.9
            r = 11 + 5.6 * t
            if t <= 0 or r > 45:
                continue
            far = r / 45
            gone = max(0.0, (r - 36) / 9, (k - 8) * 0.3)
            # 때린 방향으로 두껍고 위아래로 얇아 괄호가 겹친 꼴이 된다. 두 번째마다 가는 울림이 낀다
            w0 = (5.0 if i % 2 == 0 else 3.4) * (1 - 0.3 * far)

            def wid(a: float, w0: float = w0, gone: float = gone) -> float:
                side = abs(cos(radians(a)))
                # 사라질 때는 얇은 위아래부터 끊기고 양옆의 괄호가 마지막까지 남는다
                if gone and side < min(0.93, 0.2 + gone * 0.72):
                    return 0.0
                return w0 * (0.3 + 0.7 * side**1.6) * (1 - 0.35 * min(1, gone))

            quiver = 1.5 * (1 - far) * (1 if k % 2 else -1)  # 고리도 종을 따라 좌우로 떤다
            shake_ring(f, cx + quiver, cy, r, r * 0.95, wid, GOLDEN, [0, 0.18, 0.38, 0.56, 0.74])
        if 1 <= k <= 6:  # 반대쪽으로 흔들린 종의 잔상
            over(f, gilt_bell(cx, top, -sway[k]))
        if k < 9:
            bell(f, cx, top, sway[k])
        elif k < 11:  # 울림이 잦아들면 금빛 잔상이 되었다가 윤곽만 남고 사라진다
            over(f, gilt_bell(cx, top, 0, k == 10))
        if k < len(log):
            ram(f, log[k], top + 24)
        if k == 1:
            fan(f, 36, top + 24, [(a, r) for a, r in ((-90, 17), (90, 17), (-128, 13), (128, 13), (-50, 14), (50, 14), (0, 15))], 3.6, FIRE[3:], 5)
    return fs


# ---------- 나무 구슬 ----------

def bead(f: Fx, x: float, y: float, r: float, rot: float) -> None:
    """결이 보이는 나무 구슬. rot만큼 구르면 구멍이 돈다"""
    k = Fx(f.w, f.h)
    dx, dy = (k.X - x) / r, (k.Y - y) / r
    d = np.hypot(dx, dy)
    on = d < 1
    u, v = turn(k, x, y, rot)
    grain = np.sin((v / r * 5.5) + np.cos(u / r * 1.6) * 2.2)
    shade(k, on, -(0.52 * dx + 0.72 * dy) + 0.42 * np.sqrt(np.clip(1 - d * d, 0, 1)) - 0.16 * (grain > 0.35), BEAD, [-0.3, 0.2, 0.72])
    hx, hy = polar(x, y, r * 0.5, rot)
    hole = np.hypot(k.X - hx, k.Y - hy)
    if r > 4:
        k.fill(on & (hole < r * 0.3), P["lacquer"][0])
        k.fill(on & (hole < r * 0.44) & (hole >= r * 0.3) & (k.Y > hy), BEAD[2])
    k.fill(on & (np.hypot(dx + 0.42, dy + 0.46) < 0.2), P["ivory"][3])
    lay(f, k)


def chip(f: Fx, x: float, y: float, s: float, deg: float) -> None:
    """튀는 나무 조각. 모가 나야 씨앗이 아니라 부서진 나무로 보인다"""
    c, d = cos(radians(deg)), sin(radians(deg))
    at = lambda ps: [(x + (a * c - b * d) * s, y + (a * d + b * c) * s) for a, b in ps]  # noqa: E731
    k = Fx(f.w, f.h)
    k.fill(shape(k, at([(-0.7, -0.26), (0.62, -0.2), (0.3, 0.02), (0.75, 0.26), (-0.42, 0.3)])), BEAD[1])
    k.fill(shape(k, at([(-0.7, -0.26), (0.62, -0.2), (0.3, 0.05), (-0.5, 0.05)])), BEAD[3])
    lay(f, k)


def knock(f: Fx, x: float, y: float, r: float, w: float, seed: int, gone: float) -> None:
    """나무 울림 고리. 바깥 가장자리가 또렷하고 안으로 옅어진다. 양쪽이 다 어두우면 밧줄로 보인다"""
    dx, dy = f.X - x, (f.Y - y) / 0.88
    th = np.arctan2(dy, dx)
    d = np.hypot(dx, dy) - r * (1 + 0.05 * np.sin(th * 3 + 0.7 + seed) + 0.035 * np.sin(th * 5 + seed))
    # 끊어질 때는 넓은 틈 셋이 벌어진다. 잘게 끊으면 종잇조각처럼 흩어져 보인다
    on = np.abs(((np.degrees(th) + 40 + seed * 50) % 120) - 60) < 60 * (1 - gone) + (0.1 if not gone else 0)
    for c, lo, hi in ((GRAIN[1], -w, 0.5), (GRAIN[2], -w * 0.72, 0.5), (GRAIN[3], -w * 0.42, 0.5), (GRAIN[0], 0.5, 1.5)):
        f.fill(on & (d > lo) & (d <= hi), c)


def woodknock() -> list[Fx]:
    n = 9
    fs = frames(56, 56, n)
    # 두드린 자리와 때: (x, y, 프레임, 고리의 끝 크기)
    hits = [(29, 25, 1, 21), (34, 40, 4, 14)]
    path = [(15, 16, 8.5), (24, 22, 8.5), (18, 12, 8.5), (24, 19, 8.5), (31, 34, 8.5), (38, 22, 8), (44, 16, 6.6), (48, 13, 5), (50, 11, 3.4)]
    for k, f in enumerate(fs):
        for hx, hy, at, big in hits:
            for j in range(2):  # 나이테처럼 일그러진 고리 두 겹
                t = k - at - j
                if 0 <= t <= 4:
                    r = big * (0.45, 0.78, 0.95, 1.0, 1.04)[t] * (1 - 0.4 * j)
                    knock(f, hx, hy, r, (4.6, 5.0, 4.0, 2.8, 2.0)[t] * (1 - 0.2 * j), j, (0, 0, 0.12, 0.4, 0.68)[t])
        for hx, hy, at, big in hits:
            if k == at:
                fan(f, hx, hy, [(a, r) for a, r in ((-120, 10), (-68, 14), (-20, 15), (24, 15), (70, 13), (118, 10))], 3.2, [P["fox"][1], P["fire"][3], P["fire"][4], WHITE], 3)
        if k < len(path):
            bead(f, *path[k], 30 + k * 65)
    for hx, hy, at, a, sp, s in ((31, 25, 1, -38, 6.5, 6.4), (29, 25, 1, 152, 6, 5.6), (34, 40, 4, -158, 7, 6), (34, 40, 4, -28, 5.5, 5.4)):
        for k in range(at + 1, min(n, at + 6)):
            t = k - at
            x, y = polar(hx, hy, 8 + sp * t, a)
            y += 1.0 * t * t
            if 5 < x < 50 and 5 < y < 51:
                chip(fs[k], x, y, s * (1 if t < 4 else 0.75), a + t * 55)
    return fs


# ---------- 두 얼굴 ----------

def tuft(f: Fx, x: float, y: float, s: float, deg: float) -> None:
    """검은 털 한 줌. 뿌리가 모이고 끝이 갈라진다"""
    k = Fx(f.w, f.h)
    root = polar(x, y, s * 0.5, deg + 180)
    for a, q in ((-14, 0.72), (15, 0.84), (0, 1.0)):  # 굵으면 손가락처럼 보인다. 가늘게 한쪽으로 휜다
        p = bez(root, polar(*root, s * 0.55 * q, deg + a - 14), polar(*root, s * q, deg + a + 14), 40)
        on, _, _, lit = strip(k, p, ws(40, lambda t: 0.35 + s * 0.1 * sin(pi * min(1, 0.3 + t * 0.7)) ** 0.8))
        shade(k, on, lit, [*FUR, SHEEN], [-0.3, 0.1, 0.5, 0.86])
    lay(f, k)


def swirl_at(cx: float, cy: float, r: float, a: float) -> Pt:
    return polar(cx, cy, r, a, 0.8)


def wing(f: Fx, cx: float, cy: float, r: float, head: float, span: float, s: float) -> None:
    """몸을 감아 도는 흰 날개. 깃이 비늘처럼 겹치고 끝으로 갈수록 길다"""
    cnt = max(3, int(span / 17))
    for i in range(cnt, -1, -1):
        q = i / cnt
        a = head - span * q
        x, y = swirl_at(cx, cy, r + 1.5 * q, a)
        ln = s * (0.62 + 0.55 * sin(pi * min(1, q * 0.75 + 0.12)))
        d = a - 90 + 34 - 14 * q  # 도는 쪽의 뒤로 눕는다
        c = polar(x, y, ln * 0.32, d)
        feather(f, *c, ln, ln * 0.2, d, DOWN, 1.6)
    for i in range(cnt + 1, -1, -1):  # 큰 깃의 뿌리를 덮는 짧은 덮깃
        q = i / (cnt + 1)
        a = head + 2 - span * 0.9 * q
        x, y = swirl_at(cx, cy, r - 1.5, a)
        ln = s * (0.62 - 0.2 * q)
        d = a - 90 + 22 - 10 * q
        feather(f, *polar(x, y, ln * 0.2, d), ln, ln * 0.28, d, [P["ivory"][2], P["ivory"][3], WHITE, P["ivory"][3]], 1.0)
    k = Fx(f.w, f.h)
    arc = [swirl_at(cx, cy, r - 2.6, a) for a in np.linspace(head + 6, head - span * 0.8, 90)]
    on, u, _, lit = strip(k, arc, ws(90, lambda t: s * 0.12 * min(1, 0.6 + t * 4) * (1 - t) ** 0.5 + 0.4))
    shade(k, on, lit, DOWN, [-0.2, 0.2, 0.6])
    lay(f, k)


def brushtail(f: Fx, cx: float, cy: float, r: float, head: float, span: float, s: float) -> None:
    """몸을 감아 도는 검은 털. 바깥으로 털끝이 삐죽삐죽 선다"""
    cnt = max(4, int(span / 12))
    k = Fx(f.w, f.h)
    for i in range(cnt, -1, -1):
        q = i / cnt
        a = head - span * q
        ln = s * (0.55 + 0.5 * sin(pi * min(1, q * 0.8 + 0.1)))
        for side in (1, -1):
            x, y = swirl_at(cx, cy, r + side, a)
            d = a - 90 + side * (30 + 8 * (i % 2))
            e = polar(x, y, ln * (1 if side > 0 else 0.6), d)
            p = bez((x, y), polar(x, y, ln * 0.5, d - side * 14), e, 30)
            on, _, _, lit = strip(k, p, ws(30, lambda t: s * 0.24 * (1 - t) ** 0.75 + 0.3))
            shade(k, on, lit, [*FUR, SHEEN], [-0.2, 0.2, 0.62, 0.93])
    arc =[swirl_at(cx, cy, r, a) for a in np.linspace(head + 6, head - span * 0.9, 90)]
    on, _, _, lit = strip(k, arc, ws(90, lambda t: s * 0.3 * min(1, 0.55 + t * 4) * (1 - t) ** 0.5 + 0.4))
    comb = n2(1231, np.degrees(np.arctan2(k.Y - cy, k.X - cx)) / 9, np.hypot(k.X - cx, (k.Y - cy) / 0.8) / 1.7)
    shade(k, on, lit + (comb - 0.5) * 0.9, [*FUR, SHEEN], [-0.2, 0.2, 0.66, 1.0])
    lay(f, k, INK)


def twofaces() -> list[Fx]:
    n = 12
    fs = frames(88, 72, n)
    cx, cy = 44, 36
    # (도는 각도, 펼친 폭, 반지름, 크기)
    keys = [(200, 60, 31, 13), (238, 105, 28, 16), (282, 140, 25, 18), (330, 150, 24, 18.5), (382, 150, 23, 18.5), (436, 150, 22, 18), (490, 140, 21, 17)]
    for k, (head, span, r, s) in enumerate(keys):
        f = fs[k]
        for off, w in ((0, 2.2), (180, 2.2)):  # 회오리의 결
            for dr, a1, a2 in ((-9, 20, 150), (7, 40, 120)):
                arc = [swirl_at(cx, cy, r + dr, head + off + 40 - a) for a in np.linspace(a1, a2, 80)]
                f.put(tube(f, arc, ws(80, spindle(w * (0.8 if dr > 0 else 1), 0.3))), WIND[1:] if off == 0 else [P["night"][1], P["night"][2], P["night"][3], P["night"][4]], [0, 0.3, 0.55, 0.8])
        parts = [(sin(radians(head - span / 2)), 0), (sin(radians(head + 180 - span / 2)), 1)]
        for _, which in sorted(parts):
            if which == 0:
                wing(f, cx, cy, r, head, span, s)
            else:
                brushtail(f, cx, cy, r, head + 180, span, s)
    f = fs[7]
    fan(f, cx, cy, [(a, r) for a, r in ((-90, 24), (0, 30), (90, 24), (180, 30), (-45, 16), (45, 16), (135, 16), (-135, 16))], 4.4, [P["night"][2], P["night"][4], P["steel"][4], WHITE], 6)
    # 부딪쳐 흩어지는 깃과 털: 왼쪽은 희고 오른쪽은 검다
    g = np.random.default_rng(1235)
    for i in range(14):
        white = i % 2 == 0
        a = (180 if white else 0) + (i // 2 - 3) * 25 + g.uniform(-6, 6)
        far, ph, ln = g.uniform(20, 30), g.uniform(0, 6), g.uniform(12, 16)
        for k in range(7, n):
            t = k - 6
            x, y = polar(cx, cy, far * (1 - 0.3**t), a, 0.86)
            x += 2.2 * sin(t * 1.2 + ph) * (t > 1)
            y += 0.9 * (t - 1) ** 1.7
            s = ln * (0.8, 1, 0.95, 0.85, 0.7)[t - 1]
            if k == 11 and i % 3 == 1 or k == 10 and i % 7 == 6:
                continue
            m = s / 2 + 3
            x, y = min(max(x, m), 86 - m), min(max(y, m), 70 - m)
            d = a + (0 if t == 1 else 40 * sin(t * 1.1 + ph) + t * 14)
            if white:
                feather(fs[k], x, y, s, s * 0.2, d, DOWN, 2.0)
            else:
                tuft(fs[k], x, y, s * 0.86, d)
    return fs


# ---------- 부적 ----------

# 왼쪽 절반만 적고 뒤집어 붙인다. 동그란 무늬가 나란히 있으면 얼굴로 보여 겹친 마름모와 물결만 쓴다
CHARM_HALF = [
    "......#",
    ".....##",
    "......#",
    ".......",
    ".....##",
    "...##..",
    ".##....",
    "#....##",
    "...##..",
    ".##....",
    "#......",
    ".....##",
    "....##.",
    "...##..",
    "..##..#",
    ".##..##",
    "##..##.",
    "#..##.#",
    "##..##.",
    ".##..##",
    "..##..#",
    "...##..",
    "....##.",
    ".....##",
    "#......",
    ".##....",
    "...##..",
    "#....##",
    ".##....",
    "...##..",
    ".....##",
    ".......",
    ".#....#",
    ".#...##",
    ".#....#",
    "......#",
]
CHARM = np.array([[c == "#" for c in r + r[::-1]] for r in CHARM_HALF])
# 작은 부적은 아무 각도로나 돌아 획이 있으면 글자로 읽힌다. 속이 찬 마름모와 점 둘로 줄인다
SLIP_HALF = ["..#", "...", "..#", ".##", ".##", "..#", "...", "..#"]
SLIP = np.array([[c == "#" for c in r + r[::-1]] for r in SLIP_HALF])


def sheet_(f: Fx, x: float, y: float, w: float, h: float, deg: float, face: float, mark: np.ndarray, body: Sequence[str], ink: str, drawn: float = 1,
           curl: float = 0, burnt: float = 0, seed: int = 0, halo: str | None = None, dim: str | None = None) -> np.ndarray:
    """부적 한 장. face는 보이는 폭, curl은 아래쪽이 휘는 정도, drawn은 위에서부터 빛이 든 무늬, dim은 아직 빛이 들지 않은 무늬의 빛깔, burnt는 아래에서부터 탄 높이, halo는 무늬 둘레의 빛"""
    k = Fx(f.w, f.h)
    u, v = turn(k, x, y, deg)
    v = v + h / 2
    t = v / h
    u = u - curl * np.sin(np.clip(t, 0, 1) * 3.9) * np.clip(t * 1.6, 0, 1)  # 가운데와 끝이 서로 반대로 휘어 종이가 나부낀다
    u = u / max(face, 0.2)
    ragged = (n2(seed + 1240, k.X / 3.2, k.Y / 3.2) - 0.5) * 5
    end = h * (1 - burnt) + (ragged if burnt else 0)
    on = (np.abs(u) < w / 2) & (v >= 0) & (v < np.minimum(h, end))
    k.fill(on, body[1])
    k.fill(on & (u > w / 2 - 2.0 / max(face, 0.4)), body[0])
    k.fill(on & (u < -w / 2 + 1.4 / max(face, 0.4)), body[2])
    k.fill(on & (v < 1.2), body[2])
    mh, mw = mark.shape
    pad = (h - mh) / 2
    i, j = np.floor(u + mw / 2).astype(int), np.floor(v - pad + 0.01).astype(int)
    ok = on & (i >= 0) & (i < mw) & (j >= 0) & (j < mh)
    hit = np.zeros_like(on)
    hit[ok] = mark[j[ok], i[ok]]
    if dim:
        k.fill(hit, dim)
    hit &= j < mh * drawn
    if halo:
        k.fill(on & (np.roll(hit, 1, 0) | np.roll(hit, -1, 0) | np.roll(hit, 1, 1) | np.roll(hit, -1, 1)), halo)
    k.fill(hit, ink)
    if burnt:
        k.fill(on & (v > end - 3.4), P["fire"][3])
        k.fill(on & (v > end - 2.0), P["fire"][1])
    lay(f, k)
    return on


YELLOW = [P["brass"][2], P["brass"][3], P["fire"][4]]
SCARLET = [P["red"][1], P["red"][2], P["red"][3]]


def talisman() -> list[Fx]:
    n = 12
    fs = frames(48, 64, n)
    cx, cy, w, h = 24, 33, 16, 40
    # 날아드는 부적: (x, y, 각도, 폭, 크기, 휨)
    fly = [(16, 13, 104, 0.8, 0.62, 3.6), (21, 25, 52, 0.95, 0.84, -3.6)]
    for k, (x, y, d, face, z, c) in enumerate(fly):
        f = fs[k]
        for off, ww in ((-9, 1.5), (10, 1.7)):
            a = polar(x, y, off, 120)
            p = [q for q in dense([polar(*a, 22, 210), a]) if q[0] > 3 and q[1] > 3]
            if len(p) > 8:
                f.put(tube(f, p, ws(len(p), spindle(ww, 0.75))), WIND[1:], [0, 0.3, 0.55, 0.8])
        sheet_(f, x, y, w * z, h * z, d, face, CHARM[11:24], YELLOW, P["red"][1], 1, c)
    drawn = (0, 0, 0, 0.36, 0.72, 1, 1, 1, 1, 1, 1, 1)
    burnt = (0, 0, 0, 0, 0, 0, 0, 0, 0.16, 0.42, 0.66, 0.84)
    for k in range(2, n):
        f = fs[k]
        glow = {3: 0.35, 4: 0.7, 5: 1.0, 6: 1.25, 7: 0.75}.get(k, 0)
        if k == 2:  # 철썩 붙는 순간
            fan(f, cx, cy, [(a, r) for a, r in ((-90, 29), (90, 29), (-52, 26), (52, 26), (128, 26), (-128, 26), (-10, 20), (10, 20), (170, 20), (190, 20))], 3.6, GOLDEN[1:], 0, 0.3)
        dx, dy = np.abs(f.X - cx) - w / 2, np.abs(f.Y - cy) - h / 2
        d = np.hypot(np.maximum(dx, 0), np.maximum(dy, 0)) + np.minimum(np.maximum(dx, dy), 0)
        if glow:  # 무늬에 빛이 드는 만큼 종이 둘레의 붉은 기운이 커진다
            # 바깥으로 갈수록 아래의 결을 읽으면 혀가 위로 눕는다
            slope = f.Y + np.maximum(dx, 0) * 1.5
            side = 1.6 + 2.2 * glow + 13 * glow * np.maximum(0, n2(1250, np.sign(f.X - cx) * 9 + 20, slope / 4.6 + k * 1.3) - 0.3)
            # 위아래 끝에서 혀를 줄이고 머리 위로 따로 솟게 해야 네모나게 잘려 보이지 않는다
            side = np.minimum(side, 13) * np.clip((f.Y - (cy - h / 2 - 4)) / 12, 0.02, 1) * np.clip((cy + h / 2 + 3 - f.Y) / 7, 0.02, 1)
            head = (3 + 8 * glow * n2(1251, f.X / 2.7 + 9, k * 0.8 + 0 * f.Y)) * np.clip(1.6 - np.abs(f.X - cx) / 7.5, 0.02, 1)
            v = np.where(f.Y < cy, np.maximum(1 - np.maximum(dx, 0) / side, 0) * (dy < 3) * (dx > 0), -1)
            v = np.where((f.Y >= cy) & (dx > 0), 1 - dx / side, v)
            v = np.maximum(v, np.where((f.Y < cy) & (dy > 0), 1 - dy / head, -1))
            v = np.maximum(v, 1 - d / 2.2)
            f.put(v, [P["red"][0], P["red"][1], P["red"][2], P["red"][3], P["fire"][3]], [0, 0.16, 0.38, 0.62, 0.82])
            f.clean(10)
        ink = WHITE if 3 <= k <= 6 else P["red"][2] if k < 9 and k > 2 else P["red"][1]
        halo = {3: P["red"][2], 4: P["red"][2], 5: P["red"][2], 6: P["fire"][2], 7: P["fire"][3]}.get(k)
        body = YELLOW if k != 6 else [P["brass"][3], P["fire"][4], P["fire"][4]]
        sheet_(f, cx, cy, w, h, 0, 1, CHARM, body, ink, drawn[k], (0, 0, 1.6, -1.2, 0.8, 0, 0, 0.6, -1, 1.4, -1.6, 1.8)[k], burnt[k], 3, halo, P["red"][1])
        if burnt[k]:  # 탄 자리를 따라 위로 핥아 오르는 불꽃
            edge = cy + h / 2 - h * burnt[k]
            v = np.full(f.X.shape, -9.0)
            # (뿌리 x, 높이, 굵기). 고르게 세우면 울타리처럼 보인다
            for i, (x, q, r) in enumerate(((-6, 11, 4.2), (0, 6, 3.6), (4.5, 15, 4.8), (8, 6, 2.8))):
                x, q = -x if k % 2 else x, q * (0.8, 1.0, 0.95, 0.62)[k - 8]
                lean = 2.2 * sin(k * 1.9 + i)
                p = bez((cx + x, edge + 0.5), (cx + x - lean, edge - q * 0.45), (cx + x * 0.8 + lean, max(edge - q, 3)), 40)
                v = np.maximum(v, tube(f, p, ws(40, lambda t: r * (1 - t) ** 0.8)))
            f.put(v, FIRE[1:6], [0, 0.2, 0.42, 0.64, 0.84])
    # 종이 양옆으로 떠오르는 불티
    for i, (x0, born) in enumerate(((-12, 8), (13, 9), (-13, 10), (11, 10))):
        for t in range(n - born):
            f = fs[born + t]
            x, y, s = cx + x0 + 1.8 * sin(t * 1.5 + i), cy + h / 2 - h * burnt[born] - 3 - t * 6, (2.6, 2.4, 2.0, 1.6)[t]
            p = bez((x, y), (x + s * 0.8, y - s), (x - s * 0.3, y - s * 2.2), 24)
            f.put(tube(f, p, ws(24, lambda q: s * 0.8 * (1 - q) ** 0.7)), FIRE[1:5], [0, 0.25, 0.5, 0.75])
    return fs


# ---------- 촛농 ----------

def waxdrop() -> list[Fx]:
    n = 12
    fs = frames(56, 48, n)
    lash = bez((8, 22), (25, 22), (48, 12), 60)  # 몸을 비스듬히 가로질러 끼얹힌 촛농의 길
    # 흘러내리는 줄기: (길 위의 자리, 길이, 늦음, 굵기)
    runs = [(0.06, 9, 1.0, 1.7), (0.22, 19, 0.3, 2.3), (0.38, 11, 0.8, 1.9), (0.53, 21, 0.0, 2.6), (0.69, 12, 0.7, 2.0), (0.83, 20, 0.4, 2.3), (0.96, 8, 1.1, 1.6)]
    for k, (hx, hy, stretch) in enumerate(((15, 14, 1.0), (24, 19, 1.3))):  # 꼬리를 끌며 날아드는 뜨거운 덩이
        for dx, dy, r in ((-3, 11, 2.4), (6, -9, 2.0), (0, 0, 5.2)):
            x, y = hx + dx, hy + dy
            drops = [(*polar(x, y, r * q * stretch, 206), r * (1 - q * 0.42)) for q in (0, 0.5, 1.0, 1.5, 2.0)]
            ooze(fs[k], [d for d in drops if d[0] > d[2] + 2 and d[1] > d[2] + 2], [], HOT, WHITE, P["fire"][0])
    for k in range(2, n):
        f = fs[k]
        if k == 2:
            fan(f, 28, 20, [(a, r) for a, r in ((-90, 15), (-40, 19), (-8, 22), (40, 17), (90, 18), (140, 17), (188, 20), (-140, 17))], 4.4, FIRE[3:], 0)
        ramp = HOT if k < 4 else WARM if k < 6 else SET
        reach = (0, 0, 0.56, 0.9, 1, 1, 1, 1, 1, 1, 1, 1)[k]
        blobs, necks = [], []
        for i, q in enumerate(np.linspace(0.5 - reach / 2, 0.5 + reach / 2, 9)):
            x, y = lash[min(59, int(q * 59))]
            blobs.append((x, y, (3.4, 4.6, 3.6, 5.0, 4.4, 5.2, 3.8, 4.4, 3.0)[i]))
        for a, ln in ((-150, 11), (-108, 13), (-62, 12), (-24, 14), (30, 11), (76, 14), (124, 13), (170, 10)) if k == 2 else ():  # 철썩 튀는 갈래
            tip = polar(27, 20, ln * 1.15, a, 0.95)
            necks.append(((27, 20), tip, 3.6, 1.2))
            blobs.append((*tip, 1.9))
        for q, ln, late, w in runs:
            go = float(np.clip((k - 2 - late) / 3.6, 0, 1)) ** 0.75
            if go and abs(q - 0.5) < reach / 2 + 0.02:
                x, y = lash[int(q * 59)]
                y1 = min(y + 3 + ln * go, 44 - w)
                necks.append(((x, y), (x, y1), w, w * 0.62))
                blobs.append((x, y1, w * 1.08))
        if k in (2, 3):  # 튀는 작은 방울
            for i, a in enumerate((-160, -118, -76, -34, 16, 58, 104, 152)):
                x, y = polar(28, 20, (17, 21)[k - 2] * (1 if i % 2 else 0.86), a, 0.82)
                if 5 < x < 51 and 5 < y < 43:
                    ooze(f, [(x, y, 1.9 if k == 2 else 1.5)], [], HOT, None, P["fire"][0])
        if k < 8:
            ooze(f, blobs, necks, ramp, WHITE, P["fire"][0] if k < 4 else INK)
        else:  # 다 굳은 것이 세로로 금 가며 덩이째 떨어진다
            g = Fx(56, 48)
            ooze(g, blobs, necks, SET, WHITE, None)
            t = k - 8
            for i, (a, b) in enumerate(((0, 14), (14, 25), (25, 35), (35, 44), (44, 56))):
                zig = 1.6 * np.sin(g.Y * 1.15)
                m = (g.X + zig >= a) & (g.X + zig < b) & (g.a[..., 3] > 0)
                late = (1, 0, 1, 0, 1)[i]
                s = max(0, t - late * 0.6)
                dx, dy = int(round((i - 2) * (0.5 + 0.5 * s))), int(round(1.0 * s + 3.6 * s * s))
                piece = Fx(56, 48)
                piece.a[m] = g.a[m]
                piece.a[:] = np.roll(piece.a, (dy, dx), (0, 1))
                piece.cut((piece.Y > 45) | (piece.Y < 0) | (piece.X < 1) | (piece.X > 54))  # 땅에 닿은 만큼 부서진다
                piece.clean(8)
                if (piece.a[..., 3] > 0).any():
                    lay(f, piece)
        if k == 7:  # 굳은 겉에 도는 윤기
            for x, y, s in ((15, 17, 4), (36, 18, 4), (27, 34, 3)):
                f.spark(x, y, s, [P["paper"][3], P["ivory"][3], WHITE, WHITE])
        if 3 <= k <= 6:  # 식으며 오르는 김
            for i, (x, y) in enumerate(((16, 13), (30, 15), (42, 11))):
                s = [(x + 2.2 * sin(q * 5 + k * 1.1 + i * 2), y - (k - 3) * 0.8 - q * (8, 9, 6)[i]) for q in np.linspace(0, 1, 40)]
                s = [(a, max(b, 3)) for a, b in s]
                f.put(tube(f, s, ws(40, spindle((2.0, 2.0, 1.7, 1.4)[k - 3], 0.35))), [P["ivory"][1], P["ivory"][2], P["ivory"][3], WHITE], [0, 0.28, 0.5, 0.75])
    # 바닥에 부서져 흩어진 부스러기
    for i, (x, s) in enumerate(((10, 2.0), (18, 2.8), (27, 2.2), (35, 3.0), (45, 2.2))):
        for k in (10, 11):
            if k == 10 and i % 2 == 0:
                continue
            z = s * (1 if k == 10 else 0.9)
            ooze(fs[k], [(x - z * 0.7, 44 - z * 0.4, z * 0.7), (x + z * 0.5, 44 - z * 0.7, z)], [], SET, None)
    return fs


# ---------- 종이 날 ----------

def paperbit(f: Fx, x: float, y: float, s: float, deg: float, face: float, kind: int) -> None:
    """접힌 자국이 있는 종잇조각. 앞은 희고 뒤는 잿빛이다"""
    k = Fx(f.w, f.h)
    base = [[(-1, -0.5), (0.9, -0.62), (0.4, 0.62)], [(-0.9, -0.5), (0.7, -0.56), (1.0, 0.3), (-0.5, 0.6)], [(-1.1, 0.0), (0.2, -0.6), (1.0, 0.44)]][kind % 3]
    c, d = cos(radians(deg)), sin(radians(deg))
    fc = max(abs(face), 0.34)
    pts = [(x + (a * c - b * fc * d) * s, y + (a * d + b * fc * c) * s) for a, b in base]
    on = shape(k, pts)
    u, v = turn(k, x, y, deg)
    k.fill(on, WHITE if face > 0 else P["ivory"][3])
    k.fill(on & (u > 0.15 * s), P["ivory"][3] if face > 0 else P["ivory"][2])
    k.fill(on & (np.abs(u - 0.15 * s) < 0.5), P["ivory"][1])
    lay(f, k)


def paperblade(f: Fx, x: float, y: float, ln: float, up: float, down: float, deg: float) -> None:
    """길게 접은 종이 날. (x, y)는 끝, up과 down은 접은 금 위아래의 폭. 접힌 면마다 밝기가 엇갈리고 뒤가 갈라져야 깃이나 쇠가 아니라 접은 종이로 읽힌다"""
    c, d = cos(radians(deg)), sin(radians(deg))
    at = lambda ps: [(x - a * ln * c - b * d, y - a * ln * d + b * c) for a, b in ps]  # noqa: E731
    k = Fx(f.w, f.h)
    for pts, col in (
        ([(0, 0), (0.62, down), (0.74, 0)], P["ivory"][1]),
        ([(0.36, 0), (0.62, down), (0.96, down * 0.9), (0.74, 0)], P["ivory"][3]),
        ([(0.4, 0), (0.56, -up), (1.0, -up), (0.74, 0)], P["ivory"][2]),
        ([(0, 0), (0.56, -up), (0.5, 0)], WHITE),
        ([(0.5, 0), (0.56, -up), (0.72, -up), (0.62, 0)], P["ivory"][1]),
    ):
        k.fill(shape(k, at(pts)), col)
    on = k.a[..., 3] > 0
    u, v = turn(k, x, y, deg)
    k.fill(on & (np.abs(v) < 0.5) & (u < -7), P["ivory"][0])
    lay(f, k)


def papercut() -> list[Fx]:
    n = 10
    fs = frames(80, 48, n)
    line = lambda x: 29 - 0.11 * x  # noqa: E731  # 살짝 치켜 긋는다
    # 날이 지나간 자리에 남는 벤 금: (꼬리 x, 머리 x, 굵기)
    for k, (x0, x1, w) in {1: (6, 40, 2.0), 2: (4, 62, 3.4), 3: (4, 76, 4.6), 4: (14, 76, 2.6)}.items():
        p = [(x, line(x)) for x in np.linspace(x0, x1, 200)]
        fs[k].put(tube(fs[k], p, ws(200, spindle(w, 0.62))), [P["steel"][0], P["steel"][2], P["steel"][4], WHITE], [0, 0.2, 0.42, 0.6])
    for k, (tip, ln, up, down) in enumerate(((35, 32, 7.5, 4.5), (62, 48, 10, 6), (77, 44, 8.5, 5))):
        paperblade(fs[k], tip, line(tip), ln, up, down, -6.3)
        for dy, a, b, ww in ((-13, 0.25, 0.8, 1.5), (11, 0.35, 0.95, 1.4)):  # 가르는 바람
            p = [(x, line(x) + dy) for x in np.linspace(tip - ln * b, tip - ln * a, 90) if x > 4]
            fs[k].put(tube(fs[k], p, ws(len(p), spindle(ww, 0.8))), WIND[1:], [0, 0.3, 0.55, 0.8])
    fan(fs[3], 46, line(46), [(-96, 15), (84, 15), (-40, 9), (140, 9), (-150, 8), (30, 8)], 3.0, [P["steel"][2], P["steel"][4], WHITE, WHITE], 1)  # 베인 순간의 번득임
    # 벤 금을 따라 위아래로 번갈아 튀는 조각: (x, 뜨는 높이, 옆 빠르기, 크기, 각도, 도는 속도). 자리를 벌려야 뭉치지 않는다
    bits = [(9, -9, -0.5, 6.4, 10, 34), (21, 7, -1.0, 6.4, 190, -38), (32, -13, -0.6, 7.4, -20, 40), (44, 8, 0.2, 7.0, 160, 32), (55, -12, 0.7, 7.4, 0, -40), (66, 7, 0.9, 6.6, 40, 36), (72, -8, 0.4, 6.0, 200, -34)]
    for i, (x, hop, vx, s, a, sp) in enumerate(bits):
        for k in range(4, n):
            t = k - 3
            px, py = x + vx * t + 1.6 * sin(t * 1.2 + i), line(x) + hop * (1 - 0.45**t) + 0.42 * t * t
            if k == 9 and i % 3 == 1:
                continue
            z = s * (0.8, 1, 1, 1, 0.9, 0.72)[k - 4]
            m = z + 2
            paperbit(fs[k], min(max(px, m), 78 - m), min(max(py, m * 0.8), 46 - m * 0.8), z, a + sp * t, cos(t * 0.8 + i * 0.8), i)
    return fs


# ---------- 떡 ----------

CAKES = [
    [P["ivory"][1], P["ivory"][2], P["ivory"][3], WHITE],
    [P["leaf"][1], P["leaf"][2], P["leaf"][3], P["leaf"][4]],
    [P["rose"][0], P["rose"][1], P["rose"][2], P["skin"][3]],
]


def cake(f: Fx, x: float, y: float, s: float, deg: float, color: int, kind: int, soft: float = 0) -> None:
    """떡 하나. kind 0은 송편, 1은 꽃무늬 절편, 2는 경단. soft는 말랑하게 눌린 정도"""
    c = CAKES[color]
    k = Fx(f.w, f.h)
    ys = (k.Y - y) / (1 - 0.34 * soft)
    xs = (k.X - x) / (1 + 0.24 * soft)
    a, b = cos(radians(deg)), sin(radians(deg))
    u, v = xs * a + ys * b, ys * a - xs * b
    glow = -(0.5 * xs + 0.75 * ys) / s
    if kind == 0:  # 반달 꼴. 둥근 배와 오목한 솔기
        q = np.clip(1 - (u / (s * 1.24)) ** 2, 0, 1)
        on = (np.abs(u) < s * 1.24) & (v < s * 0.72 * np.sqrt(q)) & (v > -s * 0.5 * q**0.8)
        shade(k, on, glow + 0.2, c, [-0.3, 0.05, 0.5])
        seam = on & (np.abs(v + s * 0.2 * q) < 0.55) & (np.abs(u) < s * 0.95)
        k.fill(seam, c[0] if color else P["ivory"][0])
    elif kind == 1:
        d = np.hypot(u, v / 0.84)
        on = d < s
        shade(k, on, glow + 0.25, c, [-0.35, 0.0, 0.62])
        ang = np.degrees(np.arctan2(v / 0.84, u))
        pet = d < s * (0.62 - 0.26 * np.abs(((ang + 36) % 72) - 36) / 36)
        k.fill(pet, c[1] if color != 1 else c[0])
        k.fill(pet & (d < s * 0.2), c[3])
    else:
        d = np.hypot(xs, ys) / (s * 0.86)
        on = d < 1
        shade(k, on, glow + 0.42 * np.sqrt(np.clip(1 - d * d, 0, 1)), c, [-0.22, 0.24, 0.74])
        k.fill(on & (np.hypot(xs + s * 0.3, ys + s * 0.36) < s * 0.17), WHITE)
    lay(f, k)


def ricecakes() -> list[Fx]:
    n = 12
    fs = frames(72, 56, n)
    # (멎는 자리, 닿는 시각, 크기, 멎은 각도, 빛깔, 꼴). 아래에 깔린 것부터 닿는다
    falls = [(26, 46, 1.2, 6.8, 8, 0, 0), (46, 46, 1.9, 6.6, -10, 1, 0), (36, 47, 2.6, 6.4, 0, 2, 1), (13, 48, 3.2, 5.8, 0, 2, 2), (58, 47, 3.6, 6.4, 6, 0, 1),
             (30, 37, 4.2, 6.6, -12, 1, 1), (43, 37, 4.8, 6.8, 14, 2, 0), (19, 39, 5.4, 6.0, 0, 1, 2), (36, 28, 6.0, 6.6, -6, 0, 0)]
    for k, f in enumerate(fs):
        for i, (x, y, at, s, a, c, kind) in enumerate(falls):
            t = k - at
            if t < 0:
                px, py = x + 6.5 * t, y + 9 * t - 1.0 * t * t
                if py < s + 2 or px < s + 3:
                    if k > 0 or i > 3:
                        continue
                    px, py = (12, 30, 48, 62)[i], (24, 16, 11, 20)[i]
                for off in (-3.4, 3.4):
                    ox, oy = polar(0, 0, off, 145)
                    p = [(max(q + ox, 3), max(r + oy, 3)) for q, r in dense([(px - 5, py - 14), (px - 2, py - 5)])]
                    f.put(tube(f, p, ws(len(p), spindle(1.4, 0.7))), WIND[1:], [0, 0.3, 0.55, 0.8])
                cake(f, px, py, s, a + t * 55, c, kind)
                continue
            soft, hop = 0.0, 0.0
            if t < 1:
                soft = 1.0
            elif t < 2:
                hop, soft = 4.0, -0.35
            elif t < 3:
                soft = 0.45
            z = s
            if k >= 9:  # 콩고물 구름 속으로 작아지며 사라진다
                q = k - 9
                if q == 1 and i % 3 == 1 or q == 2:
                    continue
                z = s * (0.94, 0.8, 0.62)[q]
                x, y = x + (x - 36) * 0.12 * q, min(y + 1.5 * q, 48)
            if soft >= 1 and i < 5:
                fan(f, x, y + s * 0.5, [(b, s * 1.9) for b in (-172, -140, -40, -8)], 2.6, [P["paper"][2], P["paper"][3], P["ivory"][3], WHITE], 0, 0.3)
            cake(f, x, min(y + soft * s * 0.2, 53 - z * 0.6) - hop, z, a + (8 if 1 <= t < 2 else 0), c, kind, soft)
        # 떨어질 때 이는 하얀 고물
        m = (0, 0, 0.6, 0.76, 0.8, 0.74, 0.7, 0, 0.66, 1.0, 1.06, 0.78)[k]
        if m:
            sp = 0 if k < 9 else (k - 8) * 1.6
            ps = [(36 + dx, 51 - r * m * 0.6, r * m) for dx, r in ((-28, 3.8), (28, 3.8))] if k < 9 else []
            if k >= 8:  # 세 뭉치로 피어올라 흩어진다
                ps += [(36 + dx * (1 + 0.07 * sp), 48 - sp * lift, r * m) for dx, r, lift in
                       ((-21, 5.2, 0.6), (-15, 5.8, 1.4), (-9, 4.6, 0.8), (-3, 5.6, 3.0), (3, 6.2, 2.2), (0, 4.6, 4.2), (10, 5.0, 0.8), (16, 5.8, 1.6), (22, 4.8, 0.7))]
            puff(f, [(min(max(x, r * 1.4 + 2), 69 - r * 1.4), min(y, 53 - r), r) for x, y, r in ps], FLOUR, 1281, 1.5)
    return fs


# ---------- 저주가 퍼짐 ----------

def hexslip(f: Fx, x: float, y: float, z: float, deg: float, face: float, lit: bool = False) -> None:
    """붉은 부적 한 장"""
    w, h = 9 * z, 14 * z
    k = Fx(f.w, f.h)
    u, v = turn(k, x, y, deg)
    u = u / max(face, 0.3)
    on = (np.abs(u) < w / 2) & (np.abs(v) < h / 2)
    k.fill(on, SCARLET[1])
    k.fill(on & (u > w / 2 - 1.6), SCARLET[0])
    k.fill(on & ((u < -w / 2 + 1.3) | (v < -h / 2 + 1.2)), SCARLET[2])
    i, j = np.floor(u / z + 3).astype(int), np.floor(v / z + 4).astype(int)
    ok = on & (i >= 0) & (i < 6) & (j >= 0) & (j < 8)
    hit = np.zeros_like(on)
    hit[ok] = SLIP[j[ok], i[ok]]
    k.fill(hit, P["fire"][4] if lit else INK)
    lay(f, k)


def hexring(f: Fx, cx: float, cy: float, r: float, w: float, k: int, ramp: Sequence[str], gone: float = 0, seed: int = 1290) -> None:
    """바깥으로 불꽃 혀가 이는 고리"""
    X, Y = f.X - cx, (f.Y - cy) / 0.84
    d = np.hypot(X, Y)
    th = np.arctan2(Y, X)
    # 혀가 한쪽으로 누우면 도는 톱날로 보인다. 자리마다 다른 쪽으로 눕히고 폭과 높이를 흩뜨린다
    lean = (d - r) * 1.1 * np.sin(th * 2 + k * 0.7 + 0.6)
    ang = np.degrees(th) + 13 * np.sin(th * 3 + k * 0.5) + 7 * np.sin(th * 5 + 1) + lean + k * 5
    sec = (ang % 360) / 360 * 11
    q = np.abs(sec % 1 - 0.5) * 2
    tall = 0.9 + 0.5 * np.sin(th * 2 + k * 0.9 + seed) + 0.45 * np.sin(th * 5 - k * 0.6)
    out = w * (0.55 + tall * np.clip(1 - q, 0, 1) ** 1.7)
    out = np.minimum(out, 46.5 - r)
    v = np.where(d < r, 1 - (r - d) / (w * 0.55), 1 - (d - r) / out)
    v = np.minimum(v, 1 - np.abs(d - r) / (w * 1.9) + 0.35)
    if gone:
        v = v - np.clip((n2(seed + 1, ang / 26, d * 0 + k * 0.2) - (1 - gone)) * 7, 0, 3)
    f.put(v, ramp, [0, 0.2, 0.42, 0.62, 0.78, 0.9])
    f.clean(9)


def hexburst() -> list[Fx]:
    n = 11
    fs = frames(96, 80, n)
    cx, cy = 48, 40
    rr = (0, 0, 16, 25, 31.5, 35.5, 38, 39.5, 40.5, 41, 0)
    ww = (0, 0, 8, 8, 7, 5.6, 4.6, 3.8, 3.0, 2.4, 0)
    for k, f in enumerate(fs):
        if k < 2:  # 자줏빛 덩이에 부적이 다닥다닥 붙어 부푼다
            R = (9, 13)[k]
            d = np.hypot(f.X - cx, f.Y - cy)
            a = np.degrees(np.arctan2(f.Y - cy, f.X - cx))
            edge_ = R + 2.2 * np.sin(np.radians(a * 7 + k * 60))
            f.put(1 - d / (edge_ + 2), [HEX[2], HEX[3], HEX[1], HEX[0]], [0, 0.12, 0.24, 0.46])
            for i in range(5):
                x, y = polar(cx, cy, R * 0.55, i * 72 - 90 + k * 30)
                hexslip(f, x, y, 0.8 + 0.12 * k, i * 72 + k * 30, 1, k == 1)
            if k == 1:
                fan(f, cx, cy, [(b, 22 if b % 90 == 0 else 17) for b in range(0, 360, 45)], 3.2, HEX[2:], 0, 0.55)
            continue
        if k in (2, 3):
            fan(f, cx, cy, [(b + 22, (17, 11)[k - 2]) for b in range(0, 360, 45)], 4.4, HEX[2:], (6, 3)[k - 2])
        if rr[k]:
            hexring(f, cx, cy, rr[k], ww[k], k, HEX, (0, 0, 0, 0, 0, 0, 0.12, 0.28, 0.46, 0.62)[k])
        if 5 <= k <= 8:  # 뒤따르는 가는 고리
            r2 = (0, 0, 0, 0, 0, 12, 18, 23, 27)[k]
            hexring(f, cx, cy, r2, 2.6 - 0.2 * (k - 5), k + 3, HEX, (0, 0.05, 0.25, 0.5)[k - 5], 1296)
    # 고리를 뒤쫓아 날아가는 부적: 돌며 멀어지고 끝에서 타 없어진다
    for i in range(7):
        a = i * 360 / 7 - 90 + (7 if i % 2 else -5)
        for k in range(2, n):
            t = k - 1
            f = fs[k]
            r = (8, 14.5, 20, 25, 29, 32, 34.5, 36.5, 38)[t - 1] * (1 if i % 2 else 0.88)
            x, y = polar(cx, cy, r, a + t * 3, 0.82)
            z = (0.8, 1.0, 1.0, 1.0, 1.0, 0.94, 0.86, 0.74, 0.6)[t - 1]
            if k < 5:  # 꼬리 끄는 기운
                p = dense([polar(cx, cy, r * 0.42, a + t * 3, 0.82), (x, y)])
                f.put(tube(f, p, ws(len(p), lambda q: 0.6 + 2.0 * q)), HEX[1:5], [0, 0.25, 0.5, 0.75])
            if k >= 9 and (i + k) % 2:  # 다 탄 자리에 남은 불꽃
                p = bez((x, y + 2), (x + 2.5, y - 1), (x - 1, y - 5), 24)
                f.put(tube(f, p, ws(24, lambda q: 2.4 * (1 - q) ** 0.7)), HEX[1:5], [0, 0.25, 0.5, 0.75])
                continue
            hexslip(f, x, y, z, a + 90 + (t - 1) * (17 if i % 2 else -15), abs(cos(t * 0.6 + i)) * 0.5 + 0.5 if k > 3 else 1, k < 5)
    return fs


# ---------- 저주가 돌아옴 ----------

def hexback() -> list[Fx]:
    n = 12
    fs = frames(72, 72, n)
    cx, cy = 36, 36
    fit = lambda ps: [(min(max(x, r * 1.35 + 2), 70 - r * 1.35), min(max(y, r * 1.35 + 2), 70 - r * 1.35), r) for x, y, r in ps]  # noqa: E731
    # (머리의 반지름, 꼬리의 반지름, 굵기, 가운데 뭉친 연기의 크기)
    keys = [(26, 30, 5.2, 0), (20, 30, 6.2, 0), (14, 29, 6.2, 3.6), (9, 26, 5.6, 5.6), (7, 21, 4.6, 7.0), (6, 14, 3.0, 5.6)]
    for k, (r0, r1, w, core) in enumerate(keys):
        f = fs[k]
        ps = []
        for i in range(3):  # 꼬리가 끊기지 않게 촘촘히 이어야 안으로 감겨 드는 것이 읽힌다
            for j in range(12):
                q = j / 11
                x, y = polar(cx, cy, r0 + (r1 - r0) * q**0.8 + (0.7 if j % 2 else -0.7), i * 120 - 60 + k * 30 - 105 * q * (22 / (r0 + r1) * 2) ** 0.4)
                ps.append((x, y, w * (1 - q) ** 0.7 * (1 if j % 2 else 0.84) + 0.9))
        puff(f, fit(ps[::-1]), MIST, 1301, 2.4)
        if core:  # 빨려 든 연기는 짙게 뭉쳐 부르르 떤다
            c = Fx(72, 72)
            shiver = 1 if k % 2 else -1
            puff(c, [(cx + shiver + core * 0.62 * cos(a), cy + core * 0.62 * sin(a), core * 0.66) for a in np.linspace(0, 2 * pi, 6)[:5] + k * 0.7] + [(cx + shiver, cy, core)],
                 [HEX[0], HEX[1], HEX[2], HEX[3]], 1305, 2)
            lay(f, c, HEX[4])
        if 2 <= k <= 5:  # 연기 사이로 함께 감겨 드는 빛줄기. 곧게 뻗으면 밖으로 쏘는 빛으로 읽힌다
            r2 = (32, 30, 26, 21)[k - 2]
            for i in range(3):
                a = i * 120 + k * 30 + 10
                p = [polar(cx, cy, r2 * (1 - 0.62 * q), a + 85 * q) for q in np.linspace(0, 1, 80)]
                f.put(tube(f, p, ws(80, spindle(1.9, 0.8))), HEX[2:], [0, 0.25, 0.5, 0.75])
    fan(fs[6], cx, cy, [(a, 19 if a % 90 == 0 else 8) for a in range(0, 360, 45)], 3.2, HEX[2:], 5)  # 한 점으로 오므라든 순간
    f = fs[7]
    g = np.random.default_rng(1311)
    rays = [(i * 45 - 90 + g.uniform(-6, 6), 31 if i % 2 == 0 else 23) for i in range(8)]
    puff(f, fit([(*polar(cx, cy, 14 if i % 2 else 11, i * 40 + 12), 6.4 if i % 2 else 5.0) for i in range(9)]), MIST, 1312, 3)
    fan(f, cx, cy, rays, 6.4, HEX[2:], 10)
    # 터져 나간 연기가 고리로 벌어졌다가 갈래로 흩어진다
    for k in range(8, n):
        f = fs[k]
        t = k - 8
        R, w = (18, 23, 26, 27.5)[t], (6.0, 4.8, 3.6, 2.4)[t]
        ps = []
        for i in range(10):
            if t == 2 and i % 4 == 3 or t == 3 and i % 2:
                continue
            a = i * 36 + t * 9 + (6 if i % 2 else -4)
            m = w * (1, 0.8, 1.1, 0.72, 0.95)[i % 5]
            x, y = polar(cx, cy, R * (1 if i % 2 else 0.92), a)
            y -= t * 1.4
            ps.append((x, y, m))
            if t:
                ps.append((*polar(x, y, m * 1.3, a - 100), m * 0.6))
        puff(f, [(min(max(x, r * 1.35 + 2), 70 - r * 1.35), min(max(y, r * 1.35 + 2), 70 - r * 1.35), r) for x, y, r in ps], MIST, 1320, 2)
        if t == 0:
            fan(f, cx, cy, [(a + 15, r * 0.62) for a, r in rays], 3.4, HEX[2:], 5)
        if t == 1:
            fan(f, cx, cy, [(a, 9) for a in range(0, 360, 90)], 2.2, HEX[2:], 2)
    return fs


# ---------- 내보내기 ----------

EFFECTS: list[tuple[str, Callable[[], list[Fx]], int, tuple[int, int]]] = [
    ("splat", splat, 14, (56, 48)), ("belltoll", belltoll, 12, (96, 96)), ("woodknock", woodknock, 14, (56, 56)), ("twofaces", twofaces, 14, (88, 72)),
    ("talisman", talisman, 12, (48, 64)), ("waxdrop", waxdrop, 12, (56, 48)), ("papercut", papercut, 15, (80, 48)), ("ricecakes", ricecakes, 13, (72, 56)),
    ("hexburst", hexburst, 13, (96, 80)), ("hexback", hexback, 13, (72, 72)),
]
