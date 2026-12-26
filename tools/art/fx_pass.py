"""반달 고개 둘레 사냥터의 효과 애니메이션 → public/assets/fx8.png, fx8.json

- 형식과 화풍은 fx_foes.py와 같다. 한 줄에 효과 하나, 반투명 없음.
- 방향이 있는 효과는 왼쪽에서 오른쪽으로 친다.
- 물건(발톱, 국자, 팔, 칼, 솔방울, 정, 폭죽)에만 INK 외곽선을 두른다. 빛, 소리, 불은 외곽선이 없다.
"""
from __future__ import annotations

import sys
from math import cos, pi, radians, sin
from pathlib import Path
from typing import Callable, Sequence

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fx import FIRE, WHITE, Fx, Pt, bez, dense, holes, noise, polar, spindle, ws  # noqa: E402
from fx_foes import GRIT, WATER, WIND, breaker, feather, frames, gale, lay, n2, puff, rock, scatter, shade, strip, tube, turn  # noqa: E402
from fx_vale import BLADE as LEAFY, fan, leaflet, petal, shape, spin  # noqa: E402
from pix import INK, PAL as P, off_palette, rgba, save  # noqa: E402

SILVER = [P["night"][3], P["night"][4], P["blue"][4], P["steel"][4], WHITE]
CLAW = [P["night"][0], P["night"][1], P["night"][2], P["night"][4]]
OWL = [P["hair"][1], P["rock"][3], P["rock"][5], P["ivory"][3]]
SPIRIT = [P["blue"][1], P["blue"][2], P["blue"][3], P["blue"][4], WHITE]
WOOD = [P["dirt"][0], P["dirt"][1], P["dirt"][3], P["dirt"][4], P["dirt"][5]]
PELT = [P["brass"][0], P["brass"][1], P["brass"][2], P["brass"][3]]
REED = [P["leaf"][2], P["leaf"][3], P["leaf"][4], P["heal"][3], WHITE, WHITE]
SAND = [P["dirt"][1], P["dirt"][2], P["dirt"][3], P["dirt"][4], P["dirt"][5], P["paper"][3]]
CONE = [P["lacquer"][0], P["dirt"][1], P["dirt"][3], P["dirt"][5]]
CINDER = [P["rock"][1], P["ivory"][0], P["ivory"][1], P["ivory"][2]]
STEAM = [P["steel"][2], P["steel"][3], P["steel"][4], WHITE]
RAINBOW = [
    [P["red"][1], P["red"][2], P["red"][3], P["skin"][3]], [P["fire"][1], P["fire"][2], P["fox"][2], P["fox"][3]], [P["brass"][1], P["brass"][2], P["brass"][3], P["fire"][4]],
    [P["heal"][0], P["heal"][1], P["heal"][2], P["heal"][3]], [P["blue"][1], P["blue"][2], P["blue"][3], P["blue"][4]], [P["purple"][1], P["purple"][2], P["purple"][3], P["purple"][4]],
]


def over(f: Fx, g: Fx) -> None:
    """외곽선까지 다 그린 그림을 그대로 얹는다"""
    on = g.a[..., 3] > 0
    f.a[on] = g.a[on]


def loop(f: Fx, cx: float, cy: float, rx: float, ry: float, w: float, ramp: Sequence[str], th: Sequence[float], a0: float = 0, a1: float = 360,
         wave: Callable[[float], float] = lambda a: 0.0) -> None:
    """고리. wave는 각도마다 반지름을 흔드는 정도"""
    m = max(40, int((rx + ry) * 4 * (a1 - a0) / 360))
    pts = [(cx + (rx + wave(a)) * cos(radians(a)), cy + (ry + wave(a) * ry / max(rx, 1)) * sin(radians(a))) for a in np.linspace(a0, a1, m)]
    f.put(tube(f, pts, [w] * m), ramp, th)


# ---------- 달빛 ----------

def moonbeam() -> list[Fx]:
    n = 11
    fs = frames(64, 96, n)
    cx, my, gy = 32, 12, 84
    # (달 반지름, 빛의 위 끝, 아래 끝, 기둥 폭, 고리 반지름)
    keys = [(6, 0, 0.3, 13, 0), (8, 0, 0.72, 13, 0), (9, 0, 1, 14, 15), (9.5, 0, 1, 19, 21), (9.5, 0, 1, 23, 26), (9.5, 0, 1, 24, 28), (9.5, 0, 1, 24, 28.5),
            (9.5, 0, 1, 24, 28.5), (8, 0.2, 1, 23, 29), (0, 0.5, 1, 21, 29.5), (0, 0, 0, 0, 30)]
    th = [0, 0.24, 0.44, 0.6, 0.78]
    for k, (R, lo, hi, wide, r) in enumerate(keys):
        f = fs[k]
        rw = 2.9 if k < 8 else 2.2 if k == 8 else 1.6
        if r:
            loop(f, cx, gy, r, r * 0.24, rw, SILVER, th, 180, 360)
        if hi:
            # 달에서 시작해 발치로 벌어지는 빛. 위아래 폭이 같으면 창살로 보인다
            s = (f.Y - my) / (gy - my)
            down = np.clip(s, 0, 1)
            half = 4.5 + (wide - 4.5) * down
            q = (f.X - cx) / half
            strand = n2(905, q * 5 + 20, q * 0 + 3)  # 결도 달에서 부챗살로 퍼진다
            gone = np.clip((lo + 0.34 * np.abs(strand - 0.4) * (lo > 0) - s) / 0.12, 0, 9) * 0.5
            tip = np.clip((s - hi + 0.06 * np.abs(q) ** 1.5 + 0.34 * strand * hi) / 0.05, 0, 9) * (hi < 1)
            away = (np.abs(q) > 1.05) | (f.Y < my) | (f.Y > gy + 6.4 * np.sqrt(np.clip(1 - q * q, 0, 1)))
            if k < 3:  # 처음 내리꽂힐 때는 속이 찬 빛
                v = 1.05 - np.abs(q) ** 1.6 + (strand - 0.5) * 0.6 - tip
            else:  # 속이 빈 빛. 양 가장자리와 토막 난 빛줄기 몇 가닥만 두어 몸이 비친다
                inner = half - np.abs(f.X - cx)  # 가장자리에서 안쪽으로 들어온 거리
                v = 1.0 - inner / ((1.5 + 6.5 * down) * (0.6 + 0.8 * strand)) - gone
                for j, at in enumerate((-0.4, -0.05, 0.34)):
                    run = (s - k * 0.19 - j * 0.37) % 1.0  # 흘러내리는 토막
                    thin = 1 - np.abs(q - at) * half / (0.6 + 1.0 * down) - gone * 2 - np.clip((run - 0.42) / 0.05, 0, 9) - np.clip((0.04 - run) / 0.05, 0, 9)
                    thin[away] = -9
                    f.put(thin, SILVER[2:], [0, 0.35, 0.7])
            v[away] = -9
            f.put(v, SILVER, [0, 0.2, 0.42, 0.62, 0.82])
            f.clean(5)
        if r > 16:  # 안쪽 물결
            s = (k * 0.31) % 1
            loop(f, cx, gy, r * (0.35 + 0.45 * s), r * 0.24 * (0.35 + 0.45 * s), 1.4, SILVER[1:], [0, 0.3, 0.55, 0.8])
        if r:
            loop(f, cx, gy, r, r * 0.24, rw, SILVER, th, 0, 180)
        if k == 2:
            fan(f, cx, gy, [(a, q) for a, q in ((-90, 26), (-52, 19), (-128, 19), (-18, 20), (-162, 20))], 3.6, SILVER[1:], 6)
        if R:
            d = np.hypot(f.X - cx, f.Y - my)
            bite = np.hypot(f.X - cx - R * 0.5, f.Y - my + R * 0.36)  # 둥근 달이면 공처럼 보인다. 베어 물린 조각달
            f.cut((d < R + 1) | ((f.Y < my) & (k < 3)))
            f.fill((d < R + 1) & (bite > R * 0.8 - 1), P["night"][3])
            on = (d < R) & (bite > R * 0.8)
            f.fill(on, P["blue"][4])
            f.fill(on & (np.hypot(f.X - cx + 0.9, f.Y - my + 0.9) < R), P["steel"][4])
            f.fill(on & (d > R * 0.62) & (np.hypot(f.X - cx + 1.8, f.Y - my + 1.6) < R), WHITE)
        if k >= 8:
            f.cut((holes(f, 902, 6) < (0.2, 0.36, 0.5)[k - 8]) & (f.Y > my + 10))
            f.clean(5)
    # 빛 속을 천천히 내려오는 반짝임
    for i, (px, py) in enumerate(scatter(903, 12)):
        for k in range(3 + i % 3, n):
            y = 20 + 54 * py + (k - 3) * 3.2
            if y < 90:
                fs[k].spark(cx + (px - 0.5) * (18 + 0.42 * y), y, (2, 3, 4, 3)[(k + i) % 4] if k < 10 else 2, SILVER[1:])
    return fs


# ---------- 소리 없는 발톱 ----------

def talons(f: Fx, tips: Sequence[Pt], wrist: Pt) -> None:
    """위에서 덮치는 올빼미 발. tips는 발톱 끝 셋"""
    k = Fx(f.w, f.h)
    for i in range(7):  # 발목을 덮은 솜깃
        a = -168 + i * 26
        p = dense([polar(*wrist, 2, a + 90), polar(*wrist, 9 if i % 2 else 7.4, a)])
        on, _, _, lit = strip(k, p, ws(len(p), lambda t: 3.0 * (1 - t) ** 0.6 + 0.4))
        shade(k, on, lit, OWL, [0.1, 0.45, 0.92])
    lay(f, k)
    for i, (x, y) in enumerate(tips):
        side = i - 1
        knee = (wrist[0] + (x - wrist[0]) * 0.72 + side * 3.6 - 1, wrist[1] + (y - wrist[1]) * 0.3)
        toe = bez((wrist[0] + side * 1.5, wrist[1] + 1), (knee[0], knee[1] - 3), knee, 40)
        k = Fx(f.w, f.h)
        on, _, s, lit = strip(k, toe, ws(40, lambda t: 2.7 - 0.3 * t))
        shade(k, on, lit - 0.4 * (s % 3 < 1), [P["rock"][1], P["rock"][3], P["rock"][4], P["rock"][5]], [0.0, 0.4, 0.8])
        lay(f, k)
        k = Fx(f.w, f.h)
        # 세 발톱이 모두 앞으로 불룩하게 휘었다가 끝이 뒤로 꺾인다
        hook = bez((knee[0], knee[1] - 1), (knee[0] + side * 1.4 + 7, knee[1] + (y - knee[1]) * 0.42), (x - 2, y), 60)
        on, u, s, lit = strip(k, hook, ws(60, lambda t: 3.2 * (1 - t) ** 0.95 + 0.35))
        shade(k, on, lit, CLAW, [0.0, 0.42, 0.74])
        k.fill(on & (np.abs(u - 0.35) < 0.2) & (s > 3) & (s < 9), P["steel"][4])
        lay(f, k)


def talon() -> list[Fx]:
    n = 10
    fs = frames(72, 72, n)
    # 위에서 곧게 떨어지다 끝이 앞으로 감긴다. fx3의 darkclaw처럼 비스듬한 직선이 되지 않게 한다
    marks = [((15, 12), (9, 44), (30, 60)), ((32, 6), (25, 45), (48, 66)), ((49, 11), (42, 42), (63, 57))]
    keys = [(0, 0.34, 3), (0, 0.8, 5.0), (0, 1, 7.0), (0, 1, 7.4), (0, 1, 6.2), (0.05, 1, 4.6), (0.14, 1, 3.2), (0.3, 0.98, 2.2)]
    for k, (t0, t1, w) in enumerate(keys):
        f = fs[k]
        for i, mk in enumerate(marks):
            m = w * (1 if i == 1 else 0.86)
            pts = bez(*mk, 160)[int(t0 * 160) : int(t1 * 160)]
            on, u, _, _ = strip(f, pts, ws(len(pts), spindle(m, 0.8 if k < 2 else 0.5)))
            e = 1.25 / max(m, 1)
            f.fill(on, P["night"][0])
            f.fill(on & (u < 1 - 2 * e) & (u > 0.2), P["night"][1])
            f.fill(on & (u > 1 - e), P["night"][3])
            f.fill(on & (u < -1 + 2 * e), P["night"][4])  # 달빛을 받은 한쪽 날만 희다
            f.fill(on & (u < -1 + 1.15 * e), P["steel"][4])
        if k == 3:
            for i, mk in enumerate(marks):
                f.spark(*bez(*mk, 100)[90], 4, [P["night"][4], P["steel"][3], P["steel"][4], WHITE, WHITE])
        if k >= 6:
            f.cut(holes(f, 912, 6) < (0.3, 0.46)[k - 6])
            f.clean(6)
        if k < 3:
            at = [bez(*mk, 100)[(40, 72, 97)[k]] for mk in marks]
            mid = at[1]
            talons(f, at, (mid[0] - 3, mid[1] - 26) if k else (mid[0] - 3, mid[1] - 23))
    # 지는 깃: (x, 처음 y, 흔들림, 길이, 나오는 프레임)
    for x, y, amp, ln, born in ((58, 12, 5, 18, 3), (12, 14, -5, 17, 3), (37, 10, 5, 16, 5)):
        for k in range(born, n):
            t = k - born
            deg = -16 + 56 * cos(t * 0.95) * (1 if amp > 0 else -1) + (0 if amp > 0 else 180)
            size = ln * (1 if k < 9 else 0.8)
            m = size / 2 + 2
            feather(fs[k], min(max(x + amp * sin(t * 0.95), m), 70 - m), min(max(y + t * 6.4, m), 70 - m), size, 2.7, deg, OWL, 2.4)
    return fs


# ---------- 국자 ----------

def spoon(f: Fx, x: float, y: float, deg: float, full: float, k_: int = 0, z: float = 1) -> None:
    """큰 나무 국자. (x, y)는 담는 입의 가운데, full은 담긴 높이(0이면 빈 국자), z는 멀어질 때 줄어드는 비율"""
    put = lambda pts: spin([(x + a * z, y + b * z) for a, b in pts], (x, y), deg)  # noqa: E731
    r = 11.5
    haft = put([(-r - 1, 1.5), (-r + 2.6, 0), (-r - 0.4, -11), (-r - 1.6, -22), (-r + 1.6, -25.5), (-r - 1, -28.5), (-r - 5.4, -25), (-r - 4.6, -11)])
    k = Fx(f.w, f.h)
    on = shape(k, haft)
    u, v = (q / z for q in turn(k, x, y, deg))
    k.fill(on, WOOD[2])
    k.fill(on & ~np.roll(on, (1, 1), (0, 1)), WOOD[4])
    k.fill(on & ~np.roll(on, (0, -1), (0, 1)), WOOD[1])
    k.fill(on & (v < -19), P["lacquer"][3])  # 붉게 칠한 손잡이 끝
    k.fill(on & (v < -19) & ~np.roll(on, (1, 1), (0, 1)), P["lacquer"][4])
    lay(f, k)
    if full > 0:  # 입 위로 봉긋하게 솟은 기운
        g = Fx(f.w, f.h)
        at = lambda a, h: spin([(x + a * z, y - h * z)], (x, y), deg)[0]  # noqa: E731
        v2 = tube(g, [at(a, 0) for a in np.linspace(-6, 6, 30)], [4.4 * z * min(1, full + 0.3)] * 30)
        for i, (a, h, w) in enumerate(((-6, 9, 3.4), (0, 15, 4.6), (6, 10, 3.6))):  # 너울거리는 끝. 뾰족한 산이 되지 않게 휜다
            sway = 5 * sin(k_ * 1.9 + i * 1.5)
            p = bez(at(a, 1), at(a + sway, h * full * 0.62), at(a - sway * 0.7, h * full), 50)
            v2 = np.maximum(v2, tube(g, p, ws(50, lambda t: w * z * (1 - t) ** 0.7)))
        g.put(v2, SPIRIT, [0, 0.2, 0.42, 0.62, 0.8])
        over(f, g)
    k = Fx(f.w, f.h)
    d = np.hypot(u, v * 1.05)
    bowl = (v >= 0) & (d < r)
    k.fill(bowl, WOOD[2])
    lit = shape(k, put([(-r, 0), (r * 0.2, 0), (-r * 0.3, r)]))
    k.fill(bowl & (np.hypot(u + 3, v + 1) < r - 1.6) & (lit | (u < 2)), WOOD[3])
    k.fill(bowl & (np.hypot(u + 5.6, v - 3.6) < 2.4), WOOD[4])
    k.fill(bowl & (np.hypot(u + 2.6, v + 2.2) > r - 0.2), WOOD[1])
    mouth = np.hypot(u / r, v / 2.9) < 1
    k.fill(mouth, WOOD[4])
    k.fill(np.hypot(u / (r - 1.5), v / 1.7) < 1, SPIRIT[3] if full > 0 else WOOD[0])
    lay(f, k)


def ladle() -> list[Fx]:
    n = 11
    fs = frames(64, 64, n)
    # 몸에 서린 푸른 기운: (남은 크기)
    aura = (0.8, 1.0, 1.0, 0.62, 0.3, 0, 0, 0, 0, 0, 0)
    # (국자의 자리, 기울기, 담긴 양, 크기). 다 뜬 국자는 왼쪽 위로 멀어진다
    poses = [(24, 31, 34, 0), (24, 37, 62, 0), (28, 46, 70, 0.2), (38, 49, 34, 0.6), (42, 42, 6, 1.0), (38, 34, 0, 1.12), (33, 31, -5, 1.0), (27, 30, -8, 1.0), (21, 25, -12, 1.0, 0.74), (14, 18, -16, 1.0, 0.5)]
    wisps = [(0, 26, 9), (-9, 18, 7), (9, 20, 7), (-15, 10, 5), (15, 11, 5)]
    for k, f in enumerate(fs):
        q = aura[k]
        if q:
            v = np.full(f.X.shape, -9.0)
            for i, (dx, h, w) in enumerate(wisps):
                h2 = h * q * (0.92 + 0.12 * sin(k * 2.2 + i * 1.7)) * 1.2
                x, y = 38 + dx * (0.5 + 0.5 * q), 52
                sway = 5 * sin(k * 1.7 + i * 2)
                v = np.maximum(v, tube(f, bez((x, y), (x + sway, y - h2 * 0.6), (x - sway * 0.5, y - h2), 60), ws(60, lambda t: w * q * min(1, 0.55 + t * 2.2) * (1 - t) ** 0.7)))
            f.put(v, SPIRIT, [0, 0.2, 0.42, 0.62, 0.8])
        if k in (2, 3):  # 푹 뜨는 순간 튀는 기운
            a0 = -40 if k == 2 else -20
            for a, r, w in ((a0, 21, 3.6), (a0 - 48, 23, 3.8)):
                p = bez(polar(38, 48, 9, a), polar(38, 46, r * 0.8, a - 8), polar(38, 48, r, a + 8), 40)
                f.put(tube(f, p, ws(40, lambda t: w * (0.4 + 0.6 * t) * (1 - t) ** 0.35)), SPIRIT, [0, 0.2, 0.42, 0.62, 0.8])
        if k < len(poses):
            x, y, deg, full, *z = poses[k]
            spoon(f, x, y, deg, full, k, *z)
        if 5 <= k <= 9:  # 국자에서 떨어지는 방울
            for i, (dx, born) in enumerate(((8, 5), (-3, 5), (3, 6), (10, 6), (-6, 7), (5, 7), (0, 8))):
                t = k - born
                y = 47 + 1.0 * t + 2.2 * t * t
                if t >= 0 and y < 58:
                    p = dense([(33 + dx, y), (33 + dx, y - 3.4)])
                    f.put(tube(f, p, ws(len(p), lambda q: 1.9 * (1 - q) ** 0.7)), SPIRIT[1:], [0, 0.25, 0.5, 0.75])
    # 국자가 지나간 길에 남는 반짝임
    for k, ps in {8: ((37, 32, 3), (43, 40, 2)), 9: ((25, 26, 3), (34, 34, 2)), 10: ((10, 13, 4), (18, 22, 3), (28, 31, 2))}.items():
        for x, y, s in ps:
            fs[k].spark(x, y, s, SPIRIT[1:])
    return fs


# ---------- 낚아채는 팔 ----------

def grabber(f: Fx, pts: Sequence[Pt], shut: bool) -> None:
    """길게 뻗는 족제비의 팔. 길의 끝이 손목이다"""
    m = len(pts)
    k = Fx(f.w, f.h)
    on, _, s, lit = strip(k, pts, ws(m, lambda t: 1.0 + 3.0 * min(1, t * 1.6) ** 0.8))
    shade(k, on, lit, PELT, [0.05, 0.42, 0.72])
    lay(f, k)
    (x0, y0), (x, y) = pts[-6], pts[-1]
    deg = float(np.degrees(np.arctan2(y - y0, x - x0)))
    cuff = Fx(f.w, f.h)
    p = dense([polar(x, y, 4, deg + 180), polar(x, y, 0.5, deg)])
    on, u, _, lit = strip(cuff, p, ws(len(p), lambda t: 4.4 + 0.8 * t))
    shade(cuff, on, lit, [P["purple"][0], P["purple"][1], P["purple"][2], P["purple"][3]], [0.0, 0.4, 0.8])
    lay(f, cuff)
    palm = polar(x, y, 5, deg)
    h = Fx(f.w, f.h)
    d = np.hypot(h.X - palm[0], h.Y - palm[1])
    shade(h, d < 4.6, -(h.X - palm[0] + h.Y - palm[1]) / 6, PELT, [-0.4, 0.2, 0.75])
    lay(f, h)
    bend = ((-62, 34), (-28, 20), (6, 6), (52, -34)) if not shut else ((-70, 88), (-40, 74), (-8, 60), (62, -80))
    for a, c in bend:
        root = polar(*palm, 3.4, deg + a)
        mid = polar(*root, 6.4 if not shut else 5.4, deg + a)
        tip = polar(*mid, 6 if not shut else 6.6, deg + a + c)
        g = Fx(f.w, f.h)
        p = bez(root, mid, tip, 40)
        on, _, s, lit = strip(g, p, ws(40, lambda t: 2.1 - 1.2 * t))
        shade(g, on, lit, PELT, [0.0, 0.4, 0.8])
        g.fill(on & (s > s.max() * 0.76), P["ivory"][2])  # 손톱
        lay(f, g)


def gem(f: Fx, x: float, y: float, r: float, k: int, ray: float) -> None:
    """빛나는 것"""
    if ray:
        fan(f, x, y, [(a + k * 15, ray if a % 90 == 0 else ray * 0.66) for a in range(0, 360, 45)], 2.4, [P["brass"][1], P["fire"][3], P["fire"][4], WHITE], 0)
    d = np.hypot(f.X - x, f.Y - y)
    for c, q in ((P["brass"][1], 1.0), (P["brass"][2], 0.86), (P["brass"][3], 0.7)):
        f.fill(d < r * q, c)
    f.fill(np.hypot(f.X - x + r * 0.22, f.Y - y + r * 0.26) < r * 0.44, WHITE)


def snatch() -> list[Fx]:
    n = 10
    fs = frames(88, 56, n)
    gx, gy = 62, 26
    # (손목 x, 손목 y, 물결 크기, 위상)
    keys = [(16, 34, 5, 0.0), (31, 26, 9, 0.8), (44, 28, 6, 1.4), (49, 27, 2, 1.8), (40, 24, 8, 2.8), (27, 27, 11, 4.0), (16, 31, 9, 5.2)]
    for k, f in enumerate(fs):
        if k < 4:
            gem(f, gx, gy, 5.4, k, (11, 13, 11, 0)[k])
        if k < len(keys):
            wx, wy, amp, ph = keys[k]
            path = [(3 + (wx - 3) * t, 40 + (wy - 40) * t + amp * sin(t * (4.4 if k < 4 else 7.2) + ph) * sin(pi * min(1, t * 1.05))) for t in np.linspace(0, 1, 160)]
            if k in (1, 2, 4, 5):  # 휘리릭 가르는 바람
                back = 1 if k < 4 else -1
                for dy, w, a, b in ((-13, 1.8, 0.1, 0.9), (13, 2.0, -0.1, 0.7), (-19, 1.3, 0.35, 0.8)):
                    x0, x1 = max(5, wx * a), min(80, wx * b + (30 if back < 0 else 0))
                    p = bez((x0, 33 + dy), ((x0 + x1) / 2, 31 + dy * 1.1), (x1, 29 + dy), 90)
                    f.put(tube(f, p, ws(90, spindle(w, 0.75 if back > 0 else 0.25))), WIND[1:], [0, 0.3, 0.55, 0.8])
            if k >= 3:
                tip = polar(wx, wy, 12, np.degrees(np.arctan2(path[-1][1] - path[-6][1], path[-1][0] - path[-6][0])))
                gem(f, *tip, 5.4, k, 12 if k > 3 else 0)  # 쥔 손 밖으로 빛이 새야 무엇을 채 갔는지 보인다
            grabber(f, path, k >= 3)
        if k == 3:  # 움켜쥐는 순간
            fan(f, gx + 1, gy, [(a, 16) for a in (-64, -30, 4, 38, 72)], 3.0, FIRE[3:], 0, 0.5)
        if 4 <= k <= 8:  # 빼앗긴 자리에 남은 빛의 테
            r = 7 + (k - 4) * 1.6
            for i in range(6):
                loop(f, gx, gy, r, r, 1.5 if k < 7 else 1.1, [P["brass"][1], P["brass"][3], P["fire"][4]], [0, 0.35, 0.65], i * 60 + k * 9, i * 60 + k * 9 + (40, 32, 24, 16, 8)[k - 4])
    # 끌려간 길에 떨어진 빛가루
    for i, (x, y, born) in enumerate(((62, 22, 4), (55, 30, 4), (48, 18, 5), (40, 27, 5), (33, 20, 6), (26, 30, 6), (18, 22, 7), (10, 30, 7))):
        for t, s in enumerate((4, 3, 2, 1)):
            if born + t < n:
                fs[born + t].spark(x, y + t * 2.2, s, [P["brass"][2], P["brass"][3], P["fire"][4], WHITE])
    return fs


# ---------- 낫 ----------

def sickle(f: Fx, a: Pt, m: Pt, b: Pt, w: float, lo: float, hi: float, ramp: Sequence[str], th: Sequence[float] = (0, 0.18, 0.36, 0.54, 0.68, 0.8)) -> None:
    """초승달 칼자국. a→b로 휘는 바깥 날이 희고 배 쪽으로 어두워진다"""
    pts = np.array(bez(a, m, b, 90))
    t = np.linspace(0, 1, 90)
    c = np.array([(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]) - np.array(m)
    c = c / np.hypot(*c)
    seg = np.clip((t - lo) / max(hi - lo, 1e-3), 0, 1)
    wid = w * np.sin(pi * seg**(1.0 if hi >= 1 else 2.0)) ** 0.85
    keep = (t >= lo) & (t <= hi)
    for col, q in zip(ramp, th):
        inner = pts + c[None, :] * (wid * (1 - q))[:, None]
        f.fill(shape(f, [tuple(p) for p in pts[keep]] + [tuple(p) for p in inner[keep][::-1]]), col)


def bambooleaf(f: Fx, x: float, y: float, ln: float, deg: float) -> None:
    k = Fx(f.w, f.h)
    leaflet(k, *polar(x, y, ln / 2, deg + 180), ln, ln * 0.14, deg, LEAFY, [P["leaf"][2], P["leaf"][3], P["leaf"][4], P["heal"][3]], ln * 0.2)
    lay(f, k, P["leaf"][0])


def scythe() -> list[Fx]:
    n = 10
    fs = frames(80, 64, n)
    one, two = ((4, 13), (55, 0), (73, 60)), ((74, 4), (56, 64), (4, 51))
    # (첫째의 시작, 끝, 굵기), (둘째의 시작, 끝, 굵기)
    keys = [((0, 0.62, 8), None), ((0, 1, 13), None), ((0, 1, 9), (0, 0.6, 8)), ((0, 1, 6.5), (0, 1, 13)), ((0.02, 1, 5), (0, 1, 10)), ((0.08, 1, 4), (0.02, 1, 7)), ((0.2, 1, 3.2), (0.1, 1, 4.6)),
            ((0.4, 1, 2.4), (0.25, 1, 3.4))]
    for k, pair in enumerate(keys):
        f = fs[k]
        for cut, arc in zip(pair, (one, two)):
            if cut:
                lo, hi, w = cut
                sickle(f, *arc, w, lo, hi, REED if k < 7 else REED[:5])
        if k == 1:
            f.spark(70, 53, 4, REED[2:])
        if k == 3:  # 두 날이 엇갈린 자리
            fan(f, 59, 32,[(a, r) for a, r in ((-90, 18), (0, 15), (90, 18), (180, 20), (-45, 10), (45, 10), (135, 12), (-135, 12))], 3, [P["leaf"][3], P["leaf"][4], P["heal"][3], WHITE], 3)
        if k >= 6:
            f.cut(holes(f, 932, 6) < (0.24, 0.36)[k - 6])
            f.cut(f.X < 22)  # 시위 끝에 남는 점줄
            f.clean(6)
    # 베여 날리는 댓잎: (x, y, 빠르기, 처음 각도, 도는 속도, 길이, 나오는 프레임)
    for x, y, vx, vy, a, sp, ln, born in ((50, 20, 2.6, -2.0, -20, 34, 15, 2), (30, 18, -2.4, -1.0, 60, -40, 14, 2), (44, 42, 2.6, 0.2, 120, 38, 15, 4), (26, 42, -2.6, -1.8, 10, -44, 14, 4)):
        for k in range(born, n):
            t = k - born
            s = ln * (1 if k < 9 else 0.8)
            m = s / 2 + 2
            bambooleaf(fs[k], min(max(x + vx * t, m), 78 - m), min(max(y + vy * t + 0.55 * t * t, m), 62 - m), s, a + sp * t)
    return fs


# ---------- 받아넘기기 ----------

def edge(f: Fx, tip: Pt, deg: float, ln: float, green: bool) -> None:
    """부딪치는 칼 한 자루. deg는 칼끝이 향하는 쪽, 손잡이 쪽은 자루까지만 보인다"""
    u, v = turn(f, *tip, deg)
    s = -u
    k = Fx(f.w, f.h)
    if green:  # 풀빛 낫칼은 안으로 휜다
        v = v + 7 * np.clip(s / ln, 0, 1) * (1 - np.clip(s / ln, 0, 1)) * 1.6
    half = 2.7 * np.clip(s / 7, 0, 1) ** 0.7
    on = (s >= 0) & (s < ln) & (np.abs(v) < half + 0.3)
    c = [P["leaf"][2], P["leaf"][3], P["leaf"][4], P["heal"][3]] if green else [P["steel"][1], P["steel"][2], P["steel"][3], WHITE]
    k.fill(on, c[1])
    k.fill(on & (v < 0.6), c[2])
    k.fill(on & (v < -1.1), c[3])
    k.fill(on & (v > 1.9), c[0])
    k.fill((s >= ln - 0.5) & (s < ln + 2.5) & (np.abs(v) < 4.4), P["brass"][2] if not green else P["leaf"][1])
    k.fill((s >= ln - 0.5) & (s < ln + 0.6) & (np.abs(v) < 4.4), P["brass"][3] if not green else P["leaf"][2])
    haft = (s >= ln + 2.5) & (s < ln + 9) & (np.abs(v) < 1.9)
    k.fill(haft, P["lacquer"][2])
    k.fill(haft & (v < 0), P["lacquer"][4])
    lay(f, k)


def parry() -> list[Fx]:
    n = 9
    fs = frames(56, 56, n)
    cx, cy = 24, 29
    # (칼끝 자리, 각도, 길이): 찔러 온 칼과 받아 낸 낫칼
    # 찔러 온 칼은 튕겨 위로 돌며 날아가고, 받아 낸 낫칼은 끝까지 버틴다
    thrust = [((26, 34), -14), ((37, 19), -40), ((37, 17), -46), ((34, 11), -62), ((32, 5), -96), ((20, 7), -162)]
    guard = [((36, 34), 50), ((35, 41), 42), ((35, 42), 44), ((36, 42), 46), ((37, 42), 47), ((37, 42), 48), ((37, 42), 48)]
    g = np.random.default_rng(941)
    # 불꽃 줄기: (각도, 빠르기, 굵기). 바깥 줄과 안쪽 줄이 번갈아 부채꼴로 뻗는다
    rays = [(-68 + i * 15 + g.uniform(-1.5, 1.5), (27, 19)[i % 2], (2.7, 2.2)[i % 2]) for i in range(9)]
    for k, f in enumerate(fs):
        if k == 0:
            for dy, w in ((-8, 1.6), (9, 1.8)):
                p = dense([(4, 38 + dy), (22, 33 + dy)])
                f.put(tube(f, p, ws(len(p), spindle(w, 0.75))), WIND[1:], [0, 0.3, 0.55, 0.8])
        if k < 7:
            edge(f, *guard[k], 22, True)
            if k < len(thrust):
                edge(f, *thrust[k], (13, 21, 21, 21, 18, 14)[k], False)
            if k > 4:  # 버텨 낸 날의 번쩍임이 날을 타고 흐른다
                f.spark(*((28, 31) if k == 5 else (33, 36)), 4, REED[1:])
        if k == 1:
            fan(f, cx + 2, cy, [(a, r) for a, r in ((-90, 19), (90, 19), (0, 24), (180, 15), (-45, 12), (45, 12), (135, 9), (-135, 9))], 3.2, FIRE[2:], 5)
        if k == 2:
            fan(f, cx + 2, cy, [(a, 11) for a in range(0, 360, 60)], 2.8, FIRE[2:], 4)
        if 2 <= k <= 7:
            t = k - 0.7
            for i, (a, sp, w) in enumerate(rays):
                if k == 7 and i % 2 == 0 or k in (4, 5) and i < 2:  # 튕겨 오르는 칼을 가리는 줄기는 뺀다
                    continue
                # 자취는 지금 자리와 조금 앞선 자리를 이은 것이라 떨어질 때는 아래로 눕는다
                at = lambda t: (polar(cx, cy, sp * (1 - 0.6**t) * 1.06, a)[0], polar(cx, cy, sp * (1 - 0.6**t) * 1.06, a)[1] + 0.24 * t * t)  # noqa: E731
                p = [at(q) for q in np.linspace(max(0.75, t - (0, 0, 1, 1.4, 1.8, 2.0, 1.9, 1.5)[k]), t, 30)]
                if p[-1][1] > 52:
                    continue
                p = [(min(max(x, 3), 52), max(y, 3)) for x, y in p]
                size = w * (1, 1, 1, 0.95, 0.85, 0.75, 0.66, 0.58)[k]
                f.put(tube(f, p, ws(30, lambda q: size * (0.3 + 0.7 * q))), FIRE[2:] if k < 5 else FIRE[2:6], [0, 0.2, 0.42, 0.6, 0.76])
    for x, y, s in ((49, 32, 3), (44, 41, 2), (50, 46, 2), (37, 48, 2)):  # 식어 가는 불똥
        fs[8].spark(x, y, s, FIRE[2:6])
    return fs


# ---------- 모래 물결 ----------

def sandwave() -> list[Fx]:
    n = 11
    fs = frames(96, 56, n)
    base = 51
    # (등이 시작하는 x, 물마루, 물머리, 밑동 앞 x)
    waves = [(3, (15, 36), (24, 43), 27), (3, (25, 23), (40, 36), 41), (6, (38, 13), (57, 30), 54), (15, (51, 10), (72, 30), 67), (28, (64, 15), (84, 36), 78), (42, (75, 27), (88, 43), 86)]
    dye = {rgba(a)[:3]: rgba(b) for a, b in zip(WATER, SAND)}
    g = np.random.default_rng(951)
    spray = [(g.uniform(-16, 6), g.uniform(-8, 6), 2 + i % 2) for i in range(12)]
    for k, f in enumerate(fs):
        # 지나간 자리에 남는 잔물결
        for i in range(5):
            x0 = 13 + i * 17
            if k < 6 and x0 + 8 > waves[k][0] + 6:
                continue
            fade = max(0, k - 7)
            if k == 10 and i % 2:
                continue
            w, h = 11 * (1 - 0.16 * fade), 4.6 * (1 - 0.2 * fade) * (1 if i % 2 else 0.8)
            dx, dy = (f.X - x0) / w, (base - f.Y) / h
            on = (np.abs(dx) < 1) & (dy >= 0) & (dy < np.cos(pi / 2 * np.clip(dx, -1, 1)) ** 1.4)
            lit = dy * 0.9 - dx * 0.75 + (noise(f, 972 + i, 7, 1.6) - 0.5) * 0.7
            shade(f, on, lit, [SAND[1], SAND[3], SAND[4], SAND[5]], [-0.1, 0.42, 0.95])
        if k < len(waves):
            bx, crest, tip, toe = waves[k]
            w = Fx(96, 56)
            breaker(w, bx, crest, tip, toe, base, k)
            out = w.a.copy()
            for a, b in dye.items():
                out[(w.a[..., :3] == a).all(-1) & (w.a[..., 3] > 0)] = b
            w.a[:] = out
            over(f, w)
            s = (0.6, 0.85, 1.05, 1.1, 1.0, 0.8)[k]
            ps = []  # 마루에서 부서지는 모래
            for j, t in enumerate(np.linspace(0.1, 1, 7)):
                a = bez(crest, (tip[0] - (tip[0] - crest[0]) * 0.12, crest[1]), tip, 101)[int(t * 100)]
                r = s * (1.5 + 2.0 * t) * (1 if j % 2 else 0.72)
                ps.append((min(a[0], 91 - r), max(a[1] + (0 if j % 2 else 1.2), r + 3), r))
            puff(f, ps, [SAND[1], SAND[3], SAND[4], SAND[5]], 952 + k, 2)
            # 물머리 밑에서 밀려 나가는 먼지
            puff(f, [(min(toe + dx * s, 90 - r * s), base - r * s * 0.7, r * s) for dx, r in ((-5, 3.4), (1, 4.4), (7, 3.2), (12, 2.2))], [SAND[1], SAND[3], SAND[4], SAND[5]], 960, 2)
            for i, (dx, dy, z) in enumerate(spray):
                x, y = tip[0] + dx * s + 3 * ((i + k) % 3), crest[1] + dy * s
                if 4 < y and x < 91 and (i + k) % 2:
                    f.spark(x, y, z if z < 3 else 1, SAND[2:])
        elif k < 10:  # 부서져 내려앉는 모래
            t = k - 6
            ps = [(min(x + t * 1.2, 90 - r), base - r * 0.7 - h * (1 + 0.35 * t), r * (1, 0.82, 0.6, 0.42)[t]) for x, h, r in
                  ((50, 0, 3.6), (58, 3, 4.6), (66, 1, 5.2), (73, 7, 5.6), (80, 2, 6.0), (86, 6, 4.4), (84, 14, 3.4), (69, 12, 2.8))]
            puff(f, [p for i, p in enumerate(ps) if t < 2 or i % 3 != t - 2], [SAND[1], SAND[3], SAND[4], SAND[5]], 970, 2)
        if k >= 6:
            for i, (px, py) in enumerate(scatter(971, 6)):
                y = 12 + 26 * py + (k - 6) * (3 + i % 3)
                if y < base - 2:
                    f.spark(46 + 44 * px, y, 2 if i % 3 else 1, SAND[2:])
        f.cut(f.Y > base + 2)
    return fs


# ---------- 솔방울 ----------

# 끝이 위로 선 솔방울. 벌어진 비늘이 줄마다 엇갈려 옆선이 톱니처럼 들쭉날쭉하다
CONE_MAP = [
    "......klk......",
    ".....kllmk.....",
    ".....klmdk.....",
    "...kkkmdkkkk...",
    "..kllmkkkllmk..",
    "..klmdkkklmdk..",
    ".kkkddkkkkdkkk.",
    ".kllkkllmkkllk.",
    "klmmkllmmdklmdk",
    "kkmdklmmmdkmdkk",
    "kkkkkkmmdkkkkkk",
    "kllmkkkkkkkllmk",
    "klmmdkllmklmmdk",
    ".kmddklmmdkmdk.",
    "..kkkkkmdkkkk..",
    "....kkkttkk....",
    "......kttk.....",
    ".......kk......",
]


def cone(f: Fx, x: float, y: float, deg: float) -> None:
    """솔방울. deg는 끝이 향하는 쪽. 작은 그림이라 아무 각도로나 돌리면 비늘이 뭉개져 90도마다 끊어 돌린다"""
    turns = round((deg + 90) / 90) % 4  # 시계 방향으로 돈 횟수
    g = np.rot90(np.array([list(r) for r in CONE_MAP]), -turns)
    x0, y0 = int(round(x - g.shape[1] / 2)), int(round(y - g.shape[0] / 2))
    ink = {"l": P["dirt"][5], "m": P["dirt"][3], "d": P["dirt"][1], "t": P["dirt"][2]}
    dim = {"l": P["dirt"][3], "m": P["dirt"][2], "d": P["dirt"][1], "t": P["dirt"][1]}  # 오른쪽 아래 그늘
    h, w = g.shape
    for j in range(h):
        for i in range(w):
            c = g[j, i]
            if c == ".":
                continue
            rim = any(not (0 <= j + b < h and 0 <= i + a < w) or g[j + b, i + a] == "." for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            shady = (i - w / 2) * 0.55 + (j - h / 2) * 0.83 > 3
            f.px(x0 + i, y0 + j, (INK if rim else CONE[0]) if c == "k" else (dim if shady else ink)[c])


def scale_(f: Fx, x: float, y: float, s: float, deg: float) -> None:
    """떨어져 나온 비늘"""
    k = Fx(f.w, f.h)
    leaflet(k, *polar(x, y, s / 2, deg + 180), s, s * 0.34, deg, LEAFY, [CONE[1], CONE[2], CONE[2], CONE[3]])
    lay(f, k)


def needles(f: Fx, x: float, y: float, deg: float) -> None:
    """두 갈래 솔잎. 갈색 덩이가 소나무의 것임을 알린다"""
    root = polar(x, y, 4, deg + 180)
    legs = [dense([root, polar(*root, 9, deg + a)]) for a in (-16, 16)]
    for down, c in ((1, P["leaf"][0]), (0, P["leaf"][4])):  # 외곽선을 두르면 콩깍지처럼 굵어져 아래에만 그늘을 둔다
        for leg in legs:
            for p, q in leg:
                f.px(p, q + down, c)


def pinecones() -> list[Fx]:
    n = 11
    fs = frames(72, 56, n)
    dx, dy = 13.0, 15.0  # 한 프레임에 떨어지는 거리
    m = 10  # 칸 가장자리에서 떨어뜨리는 거리
    # (부딪는 자리, 부딪는 시각, 튀는 빠르기, 도는 속도). 솔방울끼리 겹치지 않게 시각과 튀는 쪽을 엇갈려 둔다
    falls = [(22, 43, 1.0, -5.0, -6.0, 70), (50, 32, 2.0, 6.0, -5.0, -80), (36, 44, 3.6, -10.4, -9.0, 75), (57, 43, 4.6, 1.0, -9.5, 85), (38, 44, 7.0, -1.0, -8.0, 80)]
    # 튀는 비늘과 솔잎은 솔방울 뒤로 지나간다
    g = np.random.default_rng(981)
    for hx, hy, at, *_ in falls:
        for j in range(2 if at < 5 else 3):
            vx, vy, a = g.uniform(3.5, 6) * (1 if j % 2 else -1), -g.uniform(5, 9), g.uniform(0, 360)
            for k in range(int(at) + 1, n):
                t = k - at
                x, y = hx + vx * t, hy - 3 + vy * t + 1.5 * t * t
                if 8 < x < 63 and 8 < y < 48:
                    if j == 0:
                        needles(fs[k], x, y, a + t * 50)
                    else:
                        scale_(fs[k], x, y, 5.6, a + t * 70)
    for i, (hx, hy, at, vx, vy, sp) in enumerate(falls):
        for k in range(n):
            f = fs[k]
            t = k - at
            if t < 0:
                x, y = hx + dx * t, hy + dy * t
                if x < m or y < m:
                    if k > 0 or i > 1:
                        continue
                    x, y = max(x, m), max(y, m)
                trail = dense([(x - dx * 1.1, y - dy * 1.1), (x, y)])
                trail = [p for p in trail if p[0] > 5 and p[1] > 5]
                for off, w in ((-4.4, 1.5), (4.4, 1.6)):  # 내리꽂는 바람
                    ox, oy = polar(0, 0, off, 139)
                    p = [(max(a + ox, 3), max(b + oy, 3)) for a, b in trail]
                    if len(p) > 6:
                        f.put(tube(f, p, ws(len(p), spindle(w, 0.6))), WIND[1:], [0, 0.3, 0.55, 0.8])
                cone(f, x, y, 90 + i * 90 + sp * t)
                continue
            if t < 1:
                fan(f, hx, hy + 2, [(a, r) for a, r in ((-172, 12), (-140, 15), (-105, 11), (-68, 15), (-34, 15), (-6, 12))], 3, FIRE[3:], 4)
            q = t + 0.15
            x, y = hx + vx * q, hy + vy * q + 1.75 * q * q
            if y > 43:  # 한 번 더 낮게 튄다
                y = 43 - abs(sin(q * 2.1)) * 3
            if t > 5.2 or k == 10 or not m < x < 71 - m:
                continue
            cone(f, x, max(y, m), 90 + i * 90 + sp * t)
    return fs


# ---------- 정 ----------

def chiselrod(f: Fx, x: float, y: float, deg: float, ln: float) -> None:
    """(x, y)가 날끝인 쇠 정"""
    u, v = turn(f, x, y, deg)
    s = -u
    k = Fx(f.w, f.h)
    half = np.where(s < 6, 0.7 + s * 0.42, 3.1)
    on = (s >= 0) & (s < ln) & (np.abs(v) < half)
    k.fill(on, P["steel"][2])
    k.fill(on & (v < 0.7), P["steel"][3])
    k.fill(on & (v < -1.2), P["steel"][4])
    k.fill(on & (v > 2), P["steel"][1])
    k.fill(on & (s < 2.4), WHITE)
    head = (s >= ln) & (s < ln + 3) & (np.abs(v) < 4.4)  # 두들겨 맞아 뭉개진 머리
    k.fill(head, P["steel"][1])
    k.fill(head & (v < 1), P["steel"][2])
    k.fill(head & (v < -1.6), P["steel"][3])
    band = (s > ln - 5) & (s < ln - 2) & (np.abs(v) < 3.7)
    k.fill(band, P["lacquer"][2])
    k.fill(band & (v < 0), P["lacquer"][4])
    lay(f, k)


def mallet(f: Fx, x: float, y: float, deg: float) -> None:
    """(x, y)가 때리는 면의 가운데인 망치 머리. 자루는 왼쪽 아래로 빠진다"""
    u, v = turn(f, x, y, deg)
    s = -u
    k = Fx(f.w, f.h)
    haft = (np.abs(s - 4) < 1.7) & (v > 4) & (v < 14.5)
    k.fill(haft, P["dirt"][2])
    k.fill(haft & (s > 4), P["dirt"][4])
    lay(f, k)
    k = Fx(f.w, f.h)
    on = (s >= 0) & (s < 8.5) & (np.abs(v) < 5.6)
    k.fill(on, P["rock"][3])
    k.fill(on & (v < 2.4), P["rock"][4])
    k.fill(on & (v < -2.6), P["rock"][5])
    k.fill(on & ((s < 1.4) | (s > 7.2)), P["rock"][2])
    lay(f, k)


def chisel() -> list[Fx]:
    n = 11
    fs = frames(56, 48, n)
    hx, hy, deg = 38, 30, 32
    # (정이 박힌 깊이, 망치가 떨어진 거리(0이면 맞닿음), 때린 뒤 지난 때)
    keys = [(-2, 3.4, None), (0, 0, 0), (1, 4.5, 1), (3, 0, 0), (4, 5, 1), (7, 0, 0), (7, 4, 1)]
    crack = (0, 5, 5.5, 8, 8.5, 13, 13.5, 13, 10.5, 7, 0)
    g = np.random.default_rng(991)
    spots = [(a + g.uniform(-6, 6), r) for a, r in ((-78, 1.0), (-32, 0.86), (12, 1.0), (58, 0.8), (104, 0.95), (150, 0.62), (-125, 0.6))]
    for k, f in enumerate(fs):
        if crack[k]:  # 갈라지는 금
            v = np.full(f.X.shape, -9.0)
            for i, (a, q) in enumerate(spots):
                r = crack[k] * q * 1.2
                p = dense([(hx, hy), polar(hx, hy, r * 0.45, a + 14), polar(hx, hy, r * 0.7, a - 12), polar(hx, hy, r, a + 4)])
                v = np.maximum(v, tube(f, p, ws(len(p), lambda t: (0.4 + crack[k] * 0.045) * (1 - t) + 0.62)))
            v = np.maximum(v, tube(f, [(hx, hy)], [crack[k] * 0.1 + 1.0]))
            f.fill(np.roll(v > 0, (-1, -1), (0, 1)), P["rock"][2])
            f.fill(np.roll(v > 0, (1, 1), (0, 1)), P["rock"][5])
            f.fill(v > 0, INK)
        if k in (1, 3, 5):
            r = (0, 13, 0, 15, 0, 18)[k]
            fan(f, hx, hy, [(a, min(r * q, 17 if -60 < a < 60 else r)) for a, q in ((-100, 1), (-62, 0.8), (-24, 1), (18, 0.86), (60, 1), (100, 0.8), (140, 0.7), (-140, 0.6))], 3.4, FIRE[3:], 5)
        if k < len(keys):
            deep, off, _ = keys[k]
            tip = polar(hx, hy, deep - 1, deg)
            butt = polar(*tip, 21, deg + 180)
            chiselrod(f, *tip, deg, 18)
            m = polar(*butt, off, deg + 180)
            mallet(f, m[0], m[1], deg)
            if off == 0:  # 망치가 닿는 자리의 번쩍임
                for a in (-118, -82, 118):
                    p = dense([polar(*butt, 6, deg + a), polar(*butt, 10.5, deg + a)])
                    p = [(max(q, 2), max(w, 2)) for q, w in p]
                    f.put(tube(f, p, ws(len(p), spindle(1.6, 0.4))), FIRE[4:], [0, 0.35, 0.7])
    # 튀는 돌조각: (나오는 프레임, 각도, 빠르기, 크기)
    for i, (born, a, sp, s) in enumerate(((1, -70, 7.5, 3.0), (1, 20, 6, 2.6), (3, -48, 8, 3.4), (3, -100, 7.5, 2.6), (3, 60, 6, 2.8), (5, -62, 9, 4.0), (5, -28, 7.6, 3.2), (5, -108, 9, 3.4), (5, 34, 6, 3.0), (5, 100, 5, 2.8), (6, -84, 8, 2.6))):
        for k in range(born, n):
            t = k - born + 0.9
            x, y = polar(hx, hy, 4 + sp * t * (1 - 0.06 * t), a)
            y += 1.35 * t * t
            z = s * (1 if k < 9 else 0.8 if k == 9 else 0.66)
            if 5 < x < 51 and z + 2 < y < 44 - z:
                rock(fs[k], x, y, z, i * 50 + k * 40, 992 + i)
    for k, m in ((6, 1.05), (7, 1.1), (8, 0.9), (9, 0.66), (10, 0.42)):  # 돌가루 먼지. 번쩍임을 가리지 않게 한 칸 늦게 인다
        t = k - 5
        ps = [(hx + d * (0.7 + 0.1 * t), 41 - r * m * 0.6 - t * 0.4 * (r > 3), r * m) for d, r in ((-13, 2.8), (-6, 3.6), (3, 3.0), (10, 3.2))]
        puff(fs[k], ps, GRIT, 998, 1.5)
    return fs


# ---------- 소리 고리 ----------

def songring() -> list[Fx]:
    n = 11
    fs = frames(88, 72, n)
    cx, cy = 44, 36
    g = np.random.default_rng(1001)
    leaves = [(i * 45 + g.uniform(-10, 10), 14 + 13 * (i % 2) + g.uniform(-2, 2), g.uniform(8.5, 10.5), g.uniform(0, 360), i % 2) for i in range(8)]
    for k, f in enumerate(fs):
        for i in range(5):  # 안에서 새 고리가 날 때마다 빛깔이 바뀐다. 셋 넘게 겹치면 몸이 가려진다
            t = k + 0.7 - i * 1.6
            r = 6.8 * t + 1
            if t <= 0 or r > 40:
                continue
            thin = 1 if r < 30 else 0.86
            fade = max(0.0, (r - 32) / 8, (0, 0.4, 0.8)[max(0, k - 8)])
            wave = lambda a, i=i, r=r: (0.3 + r * 0.03) * sin(radians(a * 8 + k * 60))  # noqa: E731
            for j in range(12 if fade else 1):  # 멀어지면 마디마다 끊긴다
                a0 = j * 30 + k * 7
                loop(f, cx, cy, r * 1.04, r * 0.85, 2.3 * thin, RAINBOW[(0, 2, 3, 4, 5)[i]], [0, 0.26, 0.5, 0.72], a0, a0 + (30 * (1 - fade * 0.8) if fade else 360), wave)
        if k < 2:
            fan(f, cx, cy, [(a, (13, 9)[k]) for a in range(0, 360, 45)], 3, FIRE[3:], (4, 3)[k])
        for i, (a, r0, s, d, red) in enumerate(leaves):
            born = 1 + i % 4
            t = k - born
            if t < 0:
                continue
            r = min(r0 + 2.1 * t, 33)
            x, y = polar(cx, cy, r, a + 5 * t, 0.84)
            shake = 24 * (1 if k % 2 else -1)  # 소리에 떨린다
            s2 = s * (0.75 if t == 0 else 1 if k < 9 else 0.85 if k == 9 else 0.7)
            m = s2 / 2 + 2
            if k == 10 and i % 3 == 0:
                continue
            petal(f, min(max(x + (0.8 if k % 2 else -0.8), m), 86 - m), min(max(y + max(0, k - 7) * 1.5, m), 70 - m), s2, d + t * 16 + shake, 1.0,
                  [P["purple"][1], P["purple"][2], P["purple"][3], P["purple"][4]] if red else [P["rose"][0], P["rose"][1], P["rose"][2], P["ivory"][3]])
    return fs


# ---------- 북소리 ----------

def drumbeat() -> list[Fx]:
    n = 11
    fs = frames(80, 40, n)
    cx, cy, q = 40, 25, 0.31
    HOOP = [P["lacquer"][0], P["red"][1], P["red"][2], P["red"][3]]
    SKIN = [P["paper"][0], P["paper"][2], P["paper"][3], WHITE]
    beats = (0, 4)
    for k, f in enumerate(fs):
        rings = []
        for b in beats:
            for j in range(3):
                t = k - b - j * 1.25
                r = 15 + 5.6 * t
                if t > 0 and r < 37:
                    rings.append((r, j))
        for front in (False, True):
            for r, j in sorted(rings, reverse=True):
                w = 2.6 * (1 - 0.28 * (r - 15) / 22)
                ramp = HOOP if j == 0 else SKIN
                gap = max(0, r - 34) / 3 * 0.55 + max(0, k - 8) * 0.2
                if not gap:
                    loop(f, cx, cy, r, r * q, w, ramp, [0, 0.26, 0.5, 0.74], 180 * (not front), 180 * (not front) + 180)
                for i in range(8 if gap else 0):
                    a0 = (0 if front else 180) + i * 22.5
                    loop(f, cx, cy, r, r * q, w, ramp, [0, 0.26, 0.5, 0.74], a0, a0 + 22.5 * max(0.2, 1 - gap))
                if j == 0 and r < 34:  # 북 테에 박힌 징
                    for i in range(20):
                        a = i * 18 + 9
                        if (a < 180) == front:
                            f.spark(cx + r * cos(radians(a)), cy + r * q * sin(radians(a)), 2, [P["brass"][1], P["brass"][3], P["fire"][4]])
            if front:
                break
            t = min((k - b for b in beats if k >= b), default=9)
            if k < 8:  # 울리는 북 가죽
                R = (14, 14.5, 14, 13.5)[t] if t < 4 else 0
                if R:
                    d = np.hypot(f.X - cx, (f.Y - cy) / q)
                    f.fill(np.hypot(f.X - cx, (f.Y - cy - 2.5) / q) < R + 2, P["lacquer"][0])
                    f.fill(np.hypot(f.X - cx, (f.Y - cy - 1.4) / q) < R + 1.5, P["red"][1])
                    f.fill(d < R + 1.5, P["red"][2])
                    f.fill(d < R, P["paper"][1])
                    f.fill(d < R - 1.2, P["paper"][3])
                    # 맞은 가죽이 물결친다
                    f.fill((d < R - 1.2) & (np.abs((d - t * 3.1) % 6.2 - 3.1) < 1.0), P["paper"][1] if t else P["fire"][3])
        if k in beats:  # 둥 하고 울리는 순간
            for a, r in ((-150, 26), (-122, 21), (-90, 19), (-58, 21), (-30, 26)):
                p = [(cx + (r * s + 5) * cos(radians(a)), cy + r * s * sin(radians(a)) * 0.95) for s in np.linspace(0.52, 1, 40)]
                f.put(tube(f, p, ws(40, spindle(2.7, 0.4))), FIRE[3:], [0, 0.25, 0.5, 0.72])
    # 북 위에서 통통 튀는 알갱이
    for i, (dx, h, late) in enumerate(((-24, 12, 1), (-13, 15, 0), (12, 14, 0), (25, 12, 1), (-31, 8, 2), (32, 8, 2), (-4, 10, 1))):
        for b in beats:
            for t in range(1, 5):
                k = b + t + late
                y = cy - h * sin(pi * t / 5) - 1
                if k < n and y > 4:
                    fs[k].spark(cx + dx * (0.8 + 0.09 * t), y, 2 if i % 2 else 3, [P["dirt"][2], P["paper"][2], P["paper"][3], WHITE])
    return fs


# ---------- 폭죽 ----------

PAPERS = [[P["red"][1], P["red"][2], P["red"][3]], [P["brass"][1], P["brass"][2], P["brass"][3]], [P["blue"][2], P["blue"][3], P["blue"][4]],
          [P["heal"][1], P["heal"][2], P["heal"][3]], [P["purple"][2], P["purple"][3], P["purple"][4]], [P["ivory"][1], P["ivory"][3], WHITE]]


def cracker(f: Fx, x: float, y: float, ln: float, deg: float, c: int, lit: bool) -> None:
    """종이로 만 폭죽 한 개. 위 끝의 심지가 탄다"""
    u, v = turn(f, x, y, deg)
    top = polar(x, y, ln / 2, deg)
    fuse = bez(top, polar(*top, 3, deg), polar(*top, 5, deg + 38), 16)
    for p in fuse:
        f.px(*p, P["paper"][3])
    k = Fx(f.w, f.h)
    on = (np.abs(u) < ln / 2) & (np.abs(v) < 3.2)
    side = v * cos(radians(deg)) * 1.0
    k.fill(on, PAPERS[c][1])
    k.fill(on & (v > 1.2), PAPERS[c][2] if side.sum() > 0 else PAPERS[c][0])
    k.fill(on & (v < -1.2), PAPERS[c][0] if side.sum() > 0 else PAPERS[c][2])
    k.fill(on & (np.abs(np.abs(u) - ln * 0.33) < 0.9), P["brass"][3] if c != 1 else P["red"][2])
    lay(f, k)
    if lit:
        f.spark(*fuse[-1], 4, FIRE[3:])


def confetti(f: Fx, x: float, y: float, c: int, k: int, i: int, s: float = 1) -> None:
    """팔랑이는 색종이. 뒤집힐 때마다 폭이 바뀐다"""
    u, v = turn(f, x, y, i * 47 + k * 33)
    face = abs(cos(k * 1.1 + i * 1.3))
    g = Fx(f.w, f.h)
    on = (np.abs(u) < 2.5 * s) & (np.abs(v) < (0.7 + 1.3 * face) * s)
    g.fill(on, PAPERS[c][1 if face > 0.4 else 0])
    g.fill(on & (u + v < 0), PAPERS[c][2 if face > 0.4 else 1])
    lay(f, g)


def firecracker() -> list[Fx]:
    n = 12
    fs = frames(72, 64, n)
    # (자리, 터지는 프레임, 기울기, 종이 빛깔)
    pops = [(15, 40, 1, -66, 0), (30, 20, 2, -112, 1), (47, 42, 3, -74, 4), (57, 19, 4, -58, 2), (32, 46, 5, -100, 0)]
    g = np.random.default_rng(1021)
    for f_i, f in enumerate(fs):
        left = sorted((x, y) for x, y, at, _, _ in pops if at > f_i)
        if len(left) > 1:  # 폭죽을 엮은 노끈
            p = [q for a, b in zip(left, left[1:]) for q in bez(a, ((a[0] + b[0]) / 2, max(a[1], b[1]) + 5), b, 40)]
            h = Fx(72, 64)
            h.fill(tube(h, p, [0.8] * len(p)) > 0, P["paper"][1])
            lay(f, h, P["dirt"][0])
        for x, y, at, a, c in pops:  # 터진 자리의 연기는 뒤에 깔린다
            t = f_i - at
            if 1 <= t <= 4:
                r = (0, 5.4, 4.8, 3.6, 2.2)[t]
                ps = [(*polar(x, y - t * 2.2, (3, 5.5, 7.5, 9)[t - 1], b + a), r * (1 if b % 240 else 0.8)) for b in (0, 120, 240)]
                puff(f, [(min(max(p, r + 3), 69 - r), min(max(q, r + 3), 60 - r), r) for p, q, r in ps], [P["ivory"][1], P["ivory"][2], P["ivory"][3], WHITE], 1022 + at, 1.5)
        for i, (x, y, at, a, c) in enumerate(pops):
            t = f_i - at
            if t == 0:
                fan(f, x, y, [(b + i * 17, 15.5 if b % 60 == 0 else 10.5) for b in range(0, 360, 30)], 3.6, FIRE[2:], 7)
            elif t == 1:  # 찢긴 종이가 둥글게 벌어진다
                for b in range(0, 360, 45):
                    p0, p1 = polar(x, y, 8, b + i * 17), polar(x, y, 13.5, b + i * 17)
                    p = [(min(max(u, 3), 68), min(max(v, 3), 60)) for u, v in dense([p0, p1])]
                    f.put(tube(f, p, ws(len(p), lambda q: 0.7 + 1.1 * q)), PAPERS[c] if b % 90 else FIRE[4:], [0, 0.3, 0.6])
            elif t < 0:
                hop = (0, 1, 0)[(f_i + i) % 3]
                cracker(f, x, y - hop, 13, a + (6 if f_i % 2 else -6), c, t >= -2)
    for j, (x, y, at, _, c) in enumerate(pops):  # 색종이
        for i in range(4):  # 둥글게 튀어 나간 뒤 느릿하게 내린다
            a, far, cc = i * 90 + j * 52 + g.uniform(-14, 14), g.uniform(13, 19), (i + j * 2) % 6
            for k in range(at + 1, n):
                t = k - at
                px, py = polar(x, y, far * (1 - 0.42**t), a)
                px, py = px + 1.8 * sin(t * 1.4 + i), py + 0.9 * (t - 1) + 0.22 * t * t
                if 5 < px < 66 and 5 < py < 58 and not (k == 11 and (i + j) % 2):
                    confetti(fs[k], px, py, cc, k, i + j * 3, 1 if k < 11 else 0.8)
    for i, (x, y, born, c) in enumerate(((16, 10, 4, 0), (62, 8, 6, 3))):  # 꼬불꼬불한 종이 끈
        for k in range(born, n):
            t = k - born
            yy = y + t * 4.2
            if yy + 16 > 60:
                continue
            wave = lambda s: s * 9.4 + k * 0.8  # noqa: E731
            p = [(x + 3.4 * sin(wave(s)) + 1.5 * sin(k * 0.7 + i), yy + 15 * s) for s in np.linspace(0, 1, 90)]
            h = Fx(72, 64)
            h.fill(tube(h, p, [1.2] * 90) > 0, PAPERS[c][1])
            h.fill(tube(h, [q for q, s in zip(p, np.linspace(0, 1, 90)) if cos(wave(s)) > 0], [1.2] * 90) > 0, PAPERS[c][2])  # 앞면으로 돈 마디
            lay(fs[k], h)
    return fs


# ---------- 재구름 ----------

def ashcloud() -> list[Fx]:
    n = 11
    fs = frames(72, 56, n)
    # (자리, 반지름)
    lumps = [(36, 12, 5.6), (26, 13, 5.0), (47, 13, 5.2), (18, 18, 4.6), (56, 18, 4.8), (31, 19, 5.6), (42, 19, 5.8), (22, 25, 4.8), (51, 25, 5.0), (32, 28, 5.2), (42, 28, 5.0)]
    # (왼쪽에서 밀려온 정도, 크기, 흩어진 때)
    keys = [(0.2, 0.55, 0), (0.62, 0.82, 0), (1, 1.0, 0), (1, 1.1, 0), (1, 1.06, 0), (1, 1.1, 0), (1, 0.92, 1), (1, 0.78, 2), (1, 0.62, 3), (1, 0.45, 4), (1, 0.3, 5)]
    # 흩어질 때는 덩이마다 낱알로 떨어지지 않고 세 뭉치로 갈려 바람 쪽으로 밀린다: (가운데, 밀리는 빠르기)
    rags = [((22, 19), (-0.6, 0.3)), ((36, 15), (0.8, -1.0)), ((49, 22), (1.5, 0.6))]
    for k, f in enumerate(fs):
        if k < 5:  # 비가 쓸어 올린 재의 결
            for i, (y0, y1, w, late) in enumerate(((50, 24, 3.4, 0.0), (44, 12, 2.8, 0.08), (53, 34, 2.6, 0.12), (36, 6, 2.0, 0.2))):
                t = (k + 1.4) / 4.2 - late
                p = bez((4, y0), (32, y0 - 2), (66, y1), 140)
                gale(f, p, (t - 0.42) * 1.2, t * 1.2, w, [P["rock"][1], P["ivory"][0], P["ivory"][1], P["ivory"][2]], (0, 0.26, 0.5, 0.75))
        go, m, out = keys[k]
        ps = []
        for i, (x, y, r) in enumerate(lumps):
            r2 = r * m * (1 + 0.07 * sin(k * 2.1 + i * 1.9))
            if go < 1:
                x, y = 8 + (x - 8) * go, 42 + (y - 42) * (go * 0.9)
            if out:
                (gx, gy), (vx, vy) = rags[0 if x < 28 else 2 if x > 44 or (x > 40 and y > 22) else 1]
                x, y = gx + (x - gx) * m + vx * out * 1.6, gy + (y - gy) * m + vy * out * 1.6
            e = r2 * 1.35 + 2.5
            ps.append((min(max(x, e), 70 - e), min(max(y, e), 54 - e), r2))
        puff(f, ps, CINDER, 1031, 3 if m > 0.6 else 1.6)
    # 흩날리는 재. 얇은 조각이 뒤집히며 내린다
    g = np.random.default_rng(1033)
    for i, (px, py) in enumerate(scatter(1034, 9)):
        born = max(2, 1 + i % 5)  # 구름이 다 덮인 뒤에야 떨어진다
        sp, ph = g.uniform(2.2, 3.6), g.uniform(0, 6)
        for k in range(born, n):
            t = k - born
            x, y = 6 + 58 * px + 1.8 * t + 2 * sin(t * 1.1 + ph), 30 + 10 * py + sp * 0.8 * t
            if y > 51 or x > 66 or (k == 10 and i % 2):
                continue
            if i % 4 == 0 and t < 5:  # 덜 꺼진 불씨
                fs[k].spark(x, y, 3 if t < 2 else 2, [P["fire"][0], P["fire"][2], P["fire"][3]])
                continue
            c = Fx(72, 56)
            u, v = turn(c, x, y, 40 * sin(t * 0.9 + ph) + i * 40)
            on = (np.abs(u) < 2.4) & (np.abs(v - 0.2 * u) < 0.55 + 0.8 * abs(cos(t * 0.8 + ph)))
            c.fill(on, P["ivory"][0])
            c.fill(on & (u + v < 0.4), P["ivory"][2])
            lay(fs[k], c, P["rock"][1])
    return fs


# ---------- 불물결 ----------

def firetide() -> list[Fx]:
    n = 11
    fs = frames(96, 72, n)
    base = 67
    # (물결 앞머리 x, 높이, 꼬리 길이)
    keys = [(17, 26, 14), (31, 43, 24), (46, 56, 34), (60, 60, 40), (73, 58, 44), (82, 50, 48), (88, 36, 60), (90, 23, 70), (90, 15, 76)]
    th = [0, 0.1, 0.22, 0.38, 0.57, 0.76, 0.93]
    ramp = [P["lacquer"][0], P["fire"][0], P["fire"][1], P["fire"][2], P["fire"][3], P["fire"][4], WHITE]
    for k, (head, tall, tail) in enumerate(keys):
        f = fs[k]
        v = np.full(f.X.shape, -9.0)
        X, Y = f.X + (n2(1041, f.X / 7, f.Y / 8 + k * 1.7) - 0.5) * 4, f.Y + (n2(1042, f.X / 7, f.Y / 8 + k * 1.7) - 0.5) * 3
        for i in range(22):
            x = 5 + i * 4.1
            d = head - x
            if d < 0 or d > tail + 6:
                continue
            # 앞머리 바로 뒤가 가장 높고 꼬리로 갈수록 잦아든다
            env = np.sin(pi * min(0.5, 0.2 + d / 30)) if d < 9 else max(0.16, 1 - (d - 9) / tail) ** 1.15
            h = tall * env * (0.86 + 0.16 * sin(i * 2.4 + k * 2.0))
            if h < 5:
                continue
            fwd = h * (0.43 if d < 22 else 0.26) * (1 if k < 6 else 0.3)
            wob = 2.4 * sin(i * 1.7 + k * 1.9)
            tip = (min(x + fwd + wob, 91), max(base - h * 0.94, 5))
            # 마루가 앞으로 말리도록 위로 솟았다가 넘어간다
            p = bez((x, base), (x - fwd * 0.75 - wob, base - h * 1.02), tip, 70)
            w = 4.6 + 2.4 * env
            v = np.maximum(v, tube(f, p, ws(70, lambda t: w * min(1, 0.7 + t) * (1 - t) ** 0.62), X, Y) * (0.62 + 0.4 * env))
        # 불길 가닥이 밀짚처럼 갈라져 보이지 않게 속을 고르고, 위로 흐르는 너른 결로 다시 가른다
        raw, on = v, v > 0
        body, cnt = np.zeros(v.shape), np.zeros(v.shape)
        for dy in range(-2, 3):
            for dx in range(-3, 4):
                body += np.roll(np.where(on, v, 0), (dy, dx), (0, 1))
                cnt += np.roll(on, (dy, dx), (0, 1))
        lean = (base - f.Y) * 0.34
        flow = n2(1045, (f.X - lean) / 6.5 - k * 0.8, f.Y / 15 + k * 0.75) * 0.7 + n2(1046, (f.X - lean) / 3.2 - k * 1.2, f.Y / 8 + k * 1.3) * 0.3
        low = np.clip((base - f.Y) / max(tall, 1), 0, 1)  # 밑동은 밝고 위로 갈수록 붉다
        v = np.where(on, np.minimum(v * 3.2, body / np.maximum(cnt, 1) * 0.9 + (flow - 0.5) * 1.2 - low * 0.28 - 0.04), v)
        v = np.where(on, np.maximum(v, np.minimum(raw * 0.9, 0.3)), v)  # 가는 불꽃 끝이 검은 발톱처럼 남지 않게 심지를 살린다
        edge_ = np.minimum(np.minimum(f.X - 1, 94 - f.X), f.Y - 1) / 5
        v = np.minimum(v, edge_)
        v[f.Y > base + 1.6 * np.sin(f.X / 3.1 + k)] = -9
        f.put(v, ramp, th)
        f.clean(8)
    for i, (x, ln) in enumerate(((10, 7), (22, 11), (33, 8), (45, 12), (57, 9), (68, 13), (80, 10), (88, 7))):  # 바닥에 남아 타는 불
        for k in (9, 10):
            if k == 10 and i % 2 == 0:
                continue
            h = ln * (1 if k == 9 else 0.62)
            p = bez((x, base - 1), (x + 2.5 * sin(k + i), base - h * 0.6), (x - 1.5 * sin(k + i), base - h), 40)
            fs[k].put(tube(fs[k], p, ws(40, lambda t: 3.4 * (h / 12 + 0.3) * (1 - t) ** 0.7)), ramp[1:6], [0, 0.2, 0.4, 0.6, 0.78])
    # 물결에서 떨어져 나온 불꽃 조각
    g = np.random.default_rng(1044)
    for i in range(16):
        born = 1 + i % 8
        head, tall, _ = keys[min(born, 8)]
        x0, y0 = head - g.uniform(0, 34), base - tall * g.uniform(0.45, 0.95)
        for k in range(born, min(n, born + 4)):
            t = k - born
            x, y, s = x0 + 3.2 * t, y0 - 4.6 * t, (3.0, 2.5, 1.9, 1.2)[t]
            if 6 < x < 88 and y > 9:
                p = bez((x, y), (x + s, y - s), (x + s * 0.4, y - s * 2.2), 24)
                fs[k].put(tube(fs[k], p, ws(24, lambda q: s * (1 - q) ** 0.7)), ramp[1:6], [0, 0.2, 0.42, 0.62, 0.8])
    return fs


# ---------- 불 끄기 ----------

def heap(f: Fx, cx: float, gy: float, w: float, h: float, seed: int) -> None:
    """불을 덮은 흙더미"""
    g = Fx(f.w, f.h)
    dx, dy = (g.X - cx) / w, (gy - g.Y) / max(h, 0.1)
    lump = (noise(g, seed, 4.5, 4) - 0.5) * 0.5
    on = (1 - np.abs(dx) ** 1.8 - np.abs(dy) ** 1.4 + lump * (dy > 0.25) > 0) & (g.Y <= gy)
    lit = 0.45 - dx * 0.3 + dy * 0.4 + (noise(g, seed + 1, 4, 3) - 0.5) * 0.9
    for c, th in zip((P["dirt"][0], P["dirt"][1], P["dirt"][2], P["dirt"][3], P["dirt"][4]), (-9, 0.12, 0.38, 0.66, 0.96)):
        g.fill(on & (lit > th), c)
    lay(f, g)


def cooldown() -> list[Fx]:
    n = 12
    fs = frames(64, 56, n)
    cx, gy = 32, 51
    fire = (1.0, 1.05, 0.8, 0.52, 0.28, 0, 0, 0, 0, 0, 0, 0)
    dirt = (0, 3, 7, 10, 12, 13, 12.5, 12.5, 11.5, 10, 7.5, 4.5)
    tongues = [(0, 38, 8.4), (-8, 27, 7), (8, 29, 7), (-15, 16, 5.4), (15, 17, 5.4)]
    ramp = [P["fire"][0], P["fire"][1], P["fire"][2], P["fire"][3], P["fire"][4]]
    # 김: (x, 나오는 프레임, 크기, 옆으로 새는 빠르기, 오르는 빠르기)
    jets = [(23, 1, 4.0, -2.4, 4.0), (42, 2, 4.4, 2.2, 4.2), (30, 3, 5.6, -1.2, 5.0), (37, 4, 6.2, 1.2, 5.2), (17, 3, 4.0, -1.8, 3.4), (48, 4, 4.0, 1.6, 3.6), (31, 5, 6.2, -0.4, 5.0), (26, 6, 4.6, -1.0, 4.6), (39, 7, 4.4, 0.9, 4.4)]
    for k, f in enumerate(fs):
        q = fire[k]
        if q:
            v = np.full(f.X.shape, -9.0)
            for i, (dx, h, w) in enumerate(tongues):
                h2 = h * q * (0.94 + 0.1 * sin(k * 2.3 + i * 1.9)) + dirt[k] * 0.5
                sway = 4 * sin(k * 1.8 + i * 2.1)
                p = bez((cx + dx, gy - 1), (cx + dx + sway, gy - h2 * 0.6), (cx + dx * 0.8 - sway * 0.5, gy - h2), 70)
                v = np.maximum(v, tube(f, p, ws(70, lambda t: w * (0.55 + 0.45 * q) * min(1, 0.6 + t * 1.8) * (1 - t) ** 0.66)))
            v[f.Y > gy] = -9
            f.put(v, ramp, [0, 0.16, 0.36, 0.56, 0.76])
        ps = []
        for x, born, r, vx, vy in jets:
            t = k - born
            if t < 0 or t > 5:
                continue
            r2 = r * (0.62, 1, 1.06, 0.88, 0.62, 0.4)[t]
            e = r2 * 1.35 + 2.5
            px, py = x + vx * t + 1.5 * sin(t + x), gy - 9 - dirt[k] * 0.3 - vy * t * (1.25 - 0.06 * t)
            if py < e and t > 3:
                continue
            px, py = min(max(px, e), 62 - e), min(max(py, e), gy - r2 * 0.5)
            # 한 덩이를 셋으로 나눠야 눈덩이처럼 동그랗게 보이지 않는다
            ps.append([(px, py - r2 * 0.2, r2 * 0.8), (px - r2 * 0.75, py + r2 * 0.35, r2 * 0.55), (px + r2 * 0.75, py + r2 * 0.25, r2 * 0.6)])
        puff(f, [q for i, p in enumerate(ps) if i % 2 == 0 for q in p], STEAM, 1051, 2)
        if dirt[k]:
            g = Fx(64, 56)
            heap(g, cx, gy, 13 + dirt[k] * 0.75, dirt[k], 1053)
            if k >= 10:  # 흙더미도 부스러져 사라진다
                g.cut(holes(g, 1057, 5) < (0.32, 0.54)[k - 10])
                g.clean(8)
            over(f, g)
        puff(f, [q for i, p in enumerate(ps) if i % 2 for q in p], STEAM, 1055, 2)
        if 4 <= k <= 6:  # 흙 틈으로 새는 마지막 불빛
            for x, y in ((-6, 4), (-5, 4), (-4, 5), (3, 7), (4, 6), (5, 6), (9, 3), (10, 3)):
                f.px(cx + x, gy - y, P["fire"][3 if k == 4 else 2 if k == 5 else 1])
        if k >= 8:  # 피식 오르는 가는 연기 한 줄
            t = k - 8
            p = [(cx + 3.4 * sin(s * 7 + k * 0.9) * (0.3 + s), gy - dirt[k] - 2 - t * 4 - 20 * s) for s in np.linspace(0, 1, 70)]
            f.put(tube(f, p, ws(70, spindle((2.4, 2.2, 1.9, 1.5)[t], 0.35))), STEAM, [0, 0.28, 0.52, 0.76])
    # 끼얹는 흙덩이: (불에 닿는 자리, 닿는 시각, 크기)
    for i, (x, y, at, s) in enumerate(((25, 36, 1.0, 4.2), (36, 30, 1.7, 4.8), (30, 40, 2.4, 3.8), (41, 38, 2.9, 4.4), (33, 34, 3.6, 4.0), (19, 42, 1.6, 3.2), (45, 43, 3.4, 3.2))):
        for k in range(n):
            t = k - at
            px, py = x + 13 * t, y + 9 * t + 3.2 * t * t
            if -2.4 < t < 0.6 and px > s + 3 and py > s + 3 and py < gy - 3:
                rock(fs[k], px, py, s, i * 40 + k * 50, 1060 + i, P["dirt"])
    for k, ps in {0: ((22, 16), (50, 20)), 1: ((17, 14), (52, 12)), 2: ((50, 26), (22, 20))}.items():  # 놀라 튀는 불티
        for x, y in ps:
            fs[k].spark(x, y, 3, ramp[1:])
    return fs


# ---------- 내보내기 ----------

EFFECTS: list[tuple[str, Callable[[], list[Fx]], int, tuple[int, int]]] = [
    ("moonbeam", moonbeam, 12, (64, 96)), ("talon", talon, 14, (72, 72)), ("ladle", ladle, 12, (64, 64)), ("snatch", snatch, 13, (88, 56)),
    ("scythe", scythe, 15, (80, 64)), ("parry", parry, 15, (56, 56)), ("sandwave", sandwave, 13, (96, 56)), ("pinecones", pinecones, 14, (72, 56)),
    ("chisel", chisel, 13, (56, 48)), ("songring", songring, 12, (88, 72)), ("drumbeat", drumbeat, 12, (80, 40)), ("firecracker", firecracker, 13, (72, 64)),
    ("ashcloud", ashcloud, 12, (72, 56)), ("firetide", firetide, 13, (96, 72)), ("cooldown", cooldown, 12, (64, 56)),
]


def build(only: Sequence[str] = ()) -> tuple[Image.Image, dict[str, dict[str, int]]]:
    strips, meta, y = [], {}, 0
    for name, fn, fps, (w, h) in EFFECTS:
        if only and name not in only:
            continue
        fs = fn()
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
    save(im, "fx8.png", meta)
    print(f"fx8.png {im.width}x{im.height}, 효과 {len(meta)}개")


if __name__ == "__main__":
    main()
