"""여덟째 지역(접어 둔 방, 산군의 뜰)의 효과 애니메이션 → fx12.png

python3 fx_deep.py

- 형식과 화풍은 fx_foes.py와 같다. 한 줄에 효과 하나, 반투명 없음.
- 방향이 있는 효과는 왼쪽에서 오른쪽으로 친다.
- 접어 둔 방의 물건은 접은 종이다. 면마다 한 단계씩 다른 색, 접은 금, 흰 뒷면으로 나타낸다.
- 이름표에는 글자 대신 물결줄만 있다.
"""
from __future__ import annotations

import sys
from math import cos, pi, radians, sin
from pathlib import Path
from typing import Callable, Sequence

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fx import FIRE, M, WHITE, Fx, Pt, bez, dense, noise, polar, spindle, ws  # noqa: E402
from fx_foes import WIND, frames, lay, n2, puff, rope, shade, tube, turn  # noqa: E402
from fx_pass import loop, over, sickle  # noqa: E402
from fx_swamp_falls import grain  # noqa: E402
from fx_vale import fan, shape, spin  # noqa: E402
from pix import INK, PAL as P, off_palette, save  # noqa: E402

# 색종이. 어두운 면에서 밝은 면 차례
PINK = [P["rose"][0], P["rose"][1], P["rose"][2], P["glow"][0]]
CORAL = [P["red"][1], P["red"][2], P["red"][3], P["fox"][3]]
SUNNY = [P["brass"][1], P["brass"][2], P["brass"][3], P["fire"][4]]
LIME = [P["leaf"][2], P["leaf"][3], P["leaf"][4], P["heal"][3]]
MINT = [P["teal"][0], P["teal"][1], P["teal"][2], P["teal"][3]]
SKY = [P["blue"][1], P["blue"][2], P["blue"][3], P["blue"][4]]
GRAPE = [P["purple"][1], P["purple"][2], P["purple"][3], P["purple"][4]]
TIGER = [P["fox"][0], P["fox"][1], P["fox"][2], P["fox"][3]]
BACK = [P["ivory"][0], P["ivory"][1], P["ivory"][2], P["ivory"][3], WHITE]  # 종이의 흰 뒷면
COLORS = [PINK, SUNNY, LIME, SKY, CORAL, MINT, GRAPE, TIGER]
CRAYON = P["rock"][0]
TAPE = [P["paper"][1], P["paper"][2], P["paper"][3]]
GLUE = [P["teal"][2], P["teal"][3], P["heal"][3], WHITE]  # 누런 풀은 맞는 이의 털빛에 묻힌다. gluebrush와 같은 빛깔로 둔다
IRON = [P["night"][0], P["steel"][0], P["steel"][1], P["steel"][2], P["steel"][3]]
STEAM = [P["steel"][2], P["steel"][3], P["steel"][4], WHITE]
WOOD = [P["dirt"][1], P["dirt"][2], P["dirt"][3], P["dirt"][4], P["dirt"][5]]
HEMP = [P["dirt"][1], P["dirt"][3], P["dirt"][4], P["paper"][3]]
SUGAR = [P["rose"][2], P["ivory"][2], P["ivory"][3], WHITE]
MOON = [P["blue"][0], P["blue"][2], P["blue"][3], P["blue"][4], P["steel"][4], WHITE]
PINE = [P["leaf"][1], P["leaf"][3], P["leaf"][4]]
VOICE = [P["foxfire"][0], P["foxfire"][1], P["foxfire"][2], P["foxfire"][3], WHITE]
HOWL = [P["night"][3], P["night"][4], P["steel"][4], WHITE]


# ---------- 종이 도구 ----------

def paper(f: Fx, faces: Sequence[tuple[Sequence[Pt], str]], creases: Sequence[tuple[Pt, Pt, str]] = (), edge: str | None = INK) -> None:
    """접은 면을 차례로 겹쳐 찍고 접은 금을 그은 뒤 외곽선을 한 번에 두른다"""
    k = Fx(f.w, f.h)
    for pts, c in faces:
        k.fill(shape(k, pts), c)
    on = k.a[..., 3] > 0
    for a, b, c in creases:
        k.fill(on & (tube(k, dense([a, b]), [0.62] * 999) > 0), c)
    lay(f, k, edge)


def place(x: float, y: float, s: float, deg: float = 0, flip: int = 1) -> Callable[[float, float], Pt]:
    """물건의 자리를 화판의 자리로 옮기는 함수"""
    c, d = cos(radians(deg)), sin(radians(deg))
    return lambda u, v: (x + (u * flip * c - v * d) * s, y + (u * flip * d + v * c) * s)


def scrap(f: Fx, x: float, y: float, s: float, deg: float, face: float, ramp: Sequence[str], kind: int = 0) -> None:
    """접힌 자국이 난 색종이 조각. face가 음수면 흰 뒷면이 보인다"""
    q = face if abs(face) > 0.35 else 0.35 * (1 if face >= 0 else -1)
    base = [[(-1, -0.6), (1, -0.75), (0.1, 0.9)], [(-0.9, -0.7), (0.8, -0.8), (0.95, 0.7), (-0.75, 0.75)], [(-1, 0.2), (0.1, -0.85), (1, 0.6)]][kind % 3]
    pts = spin([(x + u * s, y + v * s * abs(q)) for u, v in base], (x, y), deg)
    k = Fx(f.w, f.h)
    on = shape(k, pts)
    if not on.any():
        return
    u, _ = turn(k, x, y, deg)
    lo, hi = (ramp[1], ramp[2]) if q > 0 else (P["ivory"][2], WHITE)
    k.fill(on, hi)
    k.fill(on & (u > 0.1 * s), lo)
    if s > 3.6:
        k.fill(on & (np.abs(u - 0.1 * s) < 0.5), ramp[3] if q > 0 else P["ivory"][1])
    lay(f, k)


def star(f: Fx, x: float, y: float, r: float, deg: float, ramp: Sequence[str]) -> None:
    """종이로 접은 별. 갈래마다 금을 사이에 두고 밝은 면과 어두운 면이 갈린다"""
    tips = [polar(x, y, r, deg - 90 + 72 * i) for i in range(5)]
    dent = [polar(x, y, r * 0.5, deg - 54 + 72 * i) for i in range(5)]
    faces = []
    for i in range(5):
        for side, other in ((0, dent[i]), (1, dent[i - 1])):
            mx, my = (tips[i][0] + other[0]) / 2 - x, (tips[i][1] + other[1]) / 2 - y
            tone = 1 + side + (1 if mx + my * 1.3 < 0 else 0)
            faces.append(([(x, y), tips[i], other], ramp[tone]))
    paper(f, [(dent, ramp[2])] + faces)  # 밑을 먼저 메워야 면이 만나는 가운데에 구멍이 남지 않는다


def swish(f: Fx, a: Pt, b: Pt, w: float = 1.7, sag: float = 0, ramp: Sequence[str] = WIND[1:]) -> None:
    """a에서 b로 지나간 바람 결"""
    p = bez(a, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + sag), b, 80)
    f.put(tube(f, p, ws(80, spindle(w, 0.7))), ramp, [0, 0.3, 0.55, 0.8])


def bang(f: Fx, x: float, y: float, r: float, angs: Sequence[float], w: float = 3.4, core: float = 0, gap: float = 0.3, ramp: Sequence[str] = FIRE[3:]) -> None:
    """부딪는 순간의 빛살. 길고 짧은 살이 번갈아 선다"""
    fan(f, x, y, [(a, r * (1 if i % 2 == 0 else 0.7)) for i, a in enumerate(angs)], w, ramp, core, gap)


# ---------- 종이 화살 ----------

def dart(f: Fx, x: float, y: float, s: float, deg: float, dent: float = 0) -> None:
    """세 번 접어 만든 화살. (x, y)는 코끝, dent는 박히며 우그러든 길이"""
    at = place(x, y, s, deg)
    nose = at(-dent, 0)
    faces = [
        ([nose, at(-27, -9), at(-23, -1)], PINK[1]),
        ([at(-14, -4.6), at(-27, -9), at(-23, -1)], BACK[3]),
        ([nose, at(-23, -1), at(-20, 7)], PINK[0]),
        ([nose, at(-23, -1), at(-31, 3.4)], PINK[2]),
        ([nose, at(-23, -1), at(-28, -2.4)], PINK[3]),
    ]
    paper(f, faces, [(nose, at(-23, -1), WHITE)])


def sheetlet(f: Fx, x: float, y: float, s: float, deg: float, face: float, wave: float) -> None:
    """접은 금이 남은 네모 색종이. 펴진 뒤에도 화살이었음을 금이 알려 준다"""
    at0 = place(x, y, s, deg)
    at = lambda u, v: at0(u, v * face + wave * (1 - (u / 10) ** 2) * 2)  # noqa: E731
    back = face < 0
    r = [P["ivory"][2], P["ivory"][3], WHITE] if back else PINK[1:]
    c, a, b, d, e = at(10, 0), at(-10, -10), at(10, -10), at(10, 10), at(-10, 10)
    m, n, o = at(0, -10), at(0, 10), at(-10, 0)
    faces = [([a, b, d, e], r[1]), ([a, m, at(0, 0), o], r[1]), ([m, b, c, at(0, 0)], r[2]), ([o, at(0, 0), n, e], r[0]), ([at(0, 0), c, d, n], r[1])]
    faces += [([m, c, at(0, 0)], r[1]), ([n, c, at(0, 0)], r[0])]
    line = P["ivory"][1] if back else PINK[3]
    paper(f, faces, [(o, c, line), (m, c, line), (n, c, line)] if s > 0.55 else [(o, c, line)])


def creasedart() -> list[Fx]:
    n = 12
    fs = frames(72, 40, n)
    cy = 20
    # 접기 전의 네모, 앞 귀를 접은 집 모양, 한 번 더 접은 세모
    at = place(17, cy, 1.15, -8)
    sheetlet(fs[0], 16, cy, 1.15, -8, 1, 0)
    paper(fs[1], [
        ([at(-10, -10), at(1, -10), at(11, 0), at(-10, 0)], PINK[3]), ([at(-10, 0), at(11, 0), at(1, 10), at(-10, 10)], PINK[2]),
        ([at(1, -10), at(11, 0), at(1, -0.6)], WHITE), ([at(1, 10), at(11, 0), at(1, 0.6)], BACK[2]),
    ], [(at(-10, 0), at(11, 0), PINK[0]), (at(1, -10), at(1, 10), BACK[1])])
    at = place(18, cy, 1.15, -4)
    paper(fs[2], [
        ([at(14, 0), at(-11, -7.6), at(-11, 0)], PINK[2]), ([at(14, 0), at(-11, 7.6), at(-11, 0)], PINK[1]),
        ([at(14, 0), at(-1, -4.6), at(-4, -0.5)], WHITE), ([at(14, 0), at(-1, 4.6), at(-4, 0.5)], BACK[2]),
        ([at(-11, -7.6), at(-4, -5.4), at(-11, -3)], PINK[3]),
    ], [(at(-11, 0), at(14, 0), PINK[0])])
    for f, x, y in ((fs[1], 29, 6), (fs[2], 34, 9)):  # 금이 딱 접히는 순간의 반짝임
        fan(f, x, y, [(a, 5) for a in (0, 90, 180, 270)], 1.5, [P["fire"][3], P["fire"][4], WHITE], 1)
    dart(fs[3], 35, cy, 0.95, -3)
    for y0, ln in ((9, 24), (31, 28), (20, 16)):
        swish(fs[4], (3, y0), (3 + ln, y0), 1.7)
    dart(fs[4], 57, cy, 1.05, 0)
    for f, k in ((fs[5], 0), (fs[6], 1), (fs[7], 2)):
        if k == 0:
            swish(f, (3, 11), (38, 11), 1.8)
            swish(f, (6, 30), (40, 30), 1.8)
        dart(f, 62 - k, cy, 1.1, (0, 4, -3)[k], (2, 6, 6)[k])
        if k == 0:  # 꽂힌 코끝에서 빛이 터진다
            fan(f, 59, cy, [(-90, 16), (90, 16), (-45, 10), (45, 10), (-135, 10), (135, 10), (0, 11)], 3.2, FIRE[3:], 4.5)
        if k == 1:
            fan(f, 57, cy, [(a, 14) for a in (-90, -45, 0, 45, 90)], 1.8, FIRE[3:], 0, 0.6)
    # 튕겨 나오며 도로 네모난 종이로 펴져 팔랑팔랑 진다
    for k, (x, y, s, d, q, w) in enumerate(((49, 17, 0.98, 14, 0.8, 1), (40, 19, 0.88, 34, -0.62, -1), (32, 24, 0.7, 58, 0.7, 1), (25, 30, 0.44, 84, -0.7, 0))):
        sheetlet(fs[8 + k], x, y, s, d, q, w)
    return fs


# ---------- 종이학 여덟 ----------

# 오른쪽으로 나는 학의 날갯짓 셋. a가 가장 어두운 면, d가 가장 밝은 면
WINGS = [
    """
......d............
.....dda...........
.....ddaa..........
....dddaaa....cc...
....ddcaaa...ccdd..
b...ddccaaa.ccc.dd.
bb.dddccaaa.cc.....
.bbddcccbaaccc.....
.bbbdcccbbbcc......
..bbbcccbbccc......
...bbbccbccc.......
....bbbbccc........
.....bbbcc.........
......bbc..........
""",
    """
...d...............
...dda.............
...dddaa......cc...
...dddcaaa...ccdd..
b..dddccaaa.ccc.dd.
bb.ddddccaa.cc.....
.bbdddddccaccc.....
.bbbdddccccbcc.....
..bbbddcccbccc.....
...bbbbccbccc......
....bbbbccc........
.....bbbcc.........
......bbc..........
""",
    """
..............cc...
.............ccdd..
b...........ccc.dd.
bb......aa..cc.....
.bbb.aaaaaaccc.....
dddddddddaaaacc....
.ddddddddcccbcc....
..ddddddcccbccc....
...bdddcccbccc.....
....bbbcccccc......
.....bbbccc........
......bbc..........
""",
]


def crane(f: Fx, x: float, y: float, z: float, pose: int, side: int, ramp: Sequence[str], far: bool = False) -> None:
    """작은 종이학. 이 크기에서는 면을 셈해 찍으면 목이 끊겨 한 칸씩 찍어 둔 꼴을 쓴다"""
    rows = WINGS[pose].strip("\n").split("\n")
    h, w = len(rows), 19
    pal = dict(zip("abcd", (ramp[0], ramp[0], ramp[1], ramp[2]) if far else ramp))
    k = Fx(f.w, f.h)
    for j in range(round(h * z)):
        for i in range(round(w * z)):
            ch = rows[min(int((j + 0.5) / z), h - 1)][min(int((i + 0.5) / z), w - 1)]
            if ch in pal:
                k.px(round(x) + (i - round(w * z / 2)) * side, round(y) + j - round(h * z / 2), pal[ch])
    lay(f, k)


def wishcranes() -> list[Fx]:
    n = 12
    fs = frames(112, 96, n)
    cx = 56
    # (고리의 가운데 높이, 가로 반지름, 세로 반지름, 학의 크기)
    keys = [(76, 15, 8, 0.55), (67, 29, 14, 0.75), (58, 40, 21, 1), (50, 44, 26, 1), (44, 44, 27, 1), (40, 44, 26, 1), (37, 44, 25, 1), (35, 44, 24, 1), (34, 44, 23, 1)]
    at = lambda i, k: 45 * i + 24 * k + 10  # noqa: E731
    pop = [8 + (i * 3 % 8) // 4 for i in range(8)]  # 넷씩 두 번에 나누어 빛으로 풀린다
    for k, f in enumerate(fs):
        cy, rx, ry, size = keys[min(k, 8)]
        rows = sorted((sin(radians(at(i, k))), at(i, k), i) for i in range(8) if k < pop[i])
        for z, a, i in rows:
            if k:  # 돌아 오른 자취. 학마다 제 빛깔의 가는 결을 끈다
                p = [(cx + rx * cos(radians(a - t)), cy + ry * sin(radians(a - t)) + 9 * (t / 50) ** 1.4 * min(1, k / 2)) for t in np.linspace(33, 9, 50)]
                f.put(tube(f, p, ws(50, lambda t: 1.6 * t**0.7)), [COLORS[i][1], COLORS[i][3]], [0, 0.42])
        for z, a, i in rows:
            crane(f, cx + rx * cos(radians(a)), max(cy + ry * z, 9), size, (0, 1, 2, 1)[(k + i) % 4], -1 if z > 0 else 1, COLORS[i], z < -0.5)
        for i in range(8):  # 학마다 제자리에서 빛으로 풀리고 빛가루가 내린다
            t = k - pop[i]
            if t < 0 or t > 3:
                continue
            a = at(i, min(pop[i], 8.2))  # 한 칸을 다 더 돌면 먼저 풀린 이웃의 빛과 겹친다
            q = (11, 8.5, 6.5, 4.5)[t] * (1 if i % 2 else 0.85)
            x, y = min(max(cx + rx * cos(radians(a)), q + 1), 110 - q), max(34 + (23 + 2 * t) * sin(radians(a)), q + 1)
            fan(f, x, y, [(b, q) for b in (0, 90, 180, 270)], max(1.5, q * 0.34), [COLORS[i][1], COLORS[i][2], COLORS[i][3], WHITE], q * 0.34)
            for j, (dx, dy) in enumerate(((-5, 5), (4, 8), (0, 12))):
                if t and j < 4 - t:
                    f.spark(x + dx, y + dy + 4 * t, 2 if j < 2 and t < 3 else 1, COLORS[i][1:])
    return fs


# ---------- 딱지 ----------

def ddakji(f: Fx, x: float, y: float, s: float, yaw: float, pitch: float, roll: float = 0) -> None:
    """두툼하게 접은 딱지를 돌려 그린다. pitch가 90이면 윗면이 정면을 보고, 넘기면 뒷면이 나온다"""
    a, b, c = radians(yaw), radians(pitch), radians(roll)

    def at(u: float, v: float, w: float) -> tuple[float, float, float]:
        u, w = u * cos(a) - w * sin(a), u * sin(a) + w * cos(a)  # 바닥에 놓인 채 돈다
        v, w = v * cos(b) - w * sin(b) * -1, -v * sin(b) + w * cos(b)
        u, v = u * cos(c) - v * sin(c), u * sin(c) + v * cos(c)
        return u, v, w

    h = 0.2
    quad = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    out = []
    for side, tones in ((-1, ((CORAL, 2), (SKY, 1), (CORAL, 1), (SKY, 2))), (1, ((SUNNY, 2), (MINT, 1), (SUNNY, 1), (MINT, 2)))):
        ring3 = [at(u, side * h, w) for u, w in quad]
        mid = at(0, side * h * 1.1, 0)
        # 보이는 쪽인지는 화면에 비친 넓이의 부호로 가린다
        area = sum(ring3[i][0] * ring3[(i + 1) % 4][1] - ring3[(i + 1) % 4][0] * ring3[i][1] for i in range(4)) * side
        if area > 0:
            continue
        for i, (r, t) in enumerate(tones):
            # 귀마다 옆 귀 밑으로 물려 접힌 바람개비 꼴
            p, q = ring3[i], ring3[(i + 1) % 4]
            out.append((mid[2] + 9, [(p[0], p[1]), (q[0], q[1]), (mid[0], mid[1])], r[t], ((p[0], p[1]), (mid[0], mid[1]), r[3])))
    for i in range(4):
        (u0, w0), (u1, w1) = quad[i], quad[(i + 1) % 4]
        n_ = at((u0 + u1) / 2, 0, (w0 + w1) / 2)
        if n_[2] <= 0.02:
            continue
        for lo, hi, col in ((-h, -h * 0.3, CORAL[0]), (-h * 0.3, h * 0.3, P["ivory"][3] if n_[0] < 0.3 else P["ivory"][2]), (h * 0.3, h, SUNNY[0])):
            pts = [at(u0, lo, w0), at(u1, lo, w1), at(u1, hi, w1), at(u0, hi, w0)]
            out.append((n_[2], [(p[0], p[1]) for p in pts], col, None))
    out.sort(key=lambda o: o[0])
    move = lambda p: (x + p[0] * s, y + p[1] * s)  # noqa: E731
    paper(f, [([move(p) for p in pts], c_) for _, pts, c_, _ in out], [(move(e[0]), move(e[1]), e[2]) for *_, e in out if e])


def ddakjislam() -> list[Fx]:
    n = 11
    fs = frames(72, 56, n)
    cx, gy = 36, 44
    # (x, y, 크기, 바닥에서 돈 각, 눕힌 각, 기울기)
    keys = [(29, 15, 11.5, 20, 62, -24), (33, 22, 13.5, 32, 48, -14), (cx, gy - 5, 15, 42, 28, 0), (cx, gy - 7, 15, 42, 30, -6), (cx, gy - 17, 14.5, 48, 74, 10),
            (cx + 1, gy - 24, 14, 54, 128, 6), (cx + 2, gy - 17, 14, 60, 172, 4), (cx + 2, gy - 4, 14, 62, 206, 0), (cx + 2, gy - 4, 13, 62, 206, 0), (cx + 2, gy - 3, 9, 62, 206, 0), (cx + 2, gy - 2, 5, 62, 206, 0)]
    rings = {2: ((20, 3.4),), 3: ((29, 3.2), (17, 2.2)), 4: ((32, 2.2), (25, 2.0)), 5: ((32.5, 1.5),), 7: ((20, 2.4),), 8: ((27, 1.8),)}
    dust = {2: (17, 5, 0), 3: (23, 6.6, 1), 4: (26, 6, 2), 5: (27, 4.6, 4), 6: (27.5, 3.4, 5), 7: (17, 4.4, 0), 8: (22, 4.6, 1), 9: (25, 3.6, 3), 10: (27, 2.4, 4)}
    for k, f in enumerate(fs):
        for r, w in rings.get(k, ()):
            a0, a1 = (185, 355)
            loop(f, cx, gy, r, r * 0.27, w, WIND[1:], [0, 0.28, 0.5, 0.72], a0, a1)
        x, y, s, a, b, c = keys[k]
        if k < 2:
            if k:  # 딱지 위에 두면 짐승의 귀로 보인다. 양옆으로 흘린다
                for dx, y0, y1 in ((-20, 6, 25), (-25, 13, 25), (19, 4, 20), (24, 9, 20)):
                    swish(f, (x + dx - 2, y0), (x + dx, y1), 1.7)
        if k == 2:
            bang(f, cx, gy - 3, 31, (-176, -160, -143, -122, -90, -58, -37, -20, -4), 4.2, 0, 0.45)
        ddakji(f, x, y, s, a, b, c)
        if k in dust:
            d, r, up = dust[k]
            for side in (-1, 1):
                puff(f, [(cx + side * d, gy + 1 - up, r), (cx + side * (d - r * 1.1), gy + 3 - up * 0.4, r * 0.7), (cx + side * min(d + r * 0.7, 31), gy + 3 - up * 0.5, r * 0.62)],
                     [P["rock"][4], P["rock"][5], P["ivory"][2], P["ivory"][3]], 1601 + side, 1.6)
        for r, w in rings.get(k, ()):
            loop(f, cx, gy, r, r * 0.27, w, WIND[1:], [0, 0.28, 0.5, 0.72], 8, 172)
    return fs


# ---------- 종이개구리의 발자국 ----------

def webfoot(f: Fx, x: float, y: float, s: float, deg: float, ramp: Sequence[str]) -> None:
    """개구리 발자국. 가는 발가락 셋 끝에 둥근 빨판이 있어야 잎이 아니라 발로 읽힌다. deg는 발가락이 향하는 쪽"""
    k = Fx(f.w, f.h)
    heel = polar(x, y, s * 0.5, deg + 180)
    v = tube(k, [heel], [s * 0.3])
    for a in (-50, 0, 50):
        tip = polar(*heel, s * (1.28 if a else 1.4), deg + a)
        v = np.maximum(v, tube(k, dense([heel, tip]), [0.8] * 99))
        v = np.maximum(v, tube(k, [tip], [max(1.2, s * 0.25)]))
    k.fill(v > 0, ramp[2])
    k.fill((v > 0) & (k.X + k.Y < x + y - 1), ramp[3])
    lay(f, k)


def paperfrog(f: Fx, x: float, y: float, s: float, deg: float, squat: float = 1) -> None:
    """네모난 엉덩이와 세모난 앞다리로 접은 종이개구리. 오른쪽을 본다"""
    at0 = place(x, y, s, deg)
    at = lambda u, v: at0(u * (2 - squat), v * squat)  # noqa: E731
    paper(f, [
        ([at(0.15, 0.2), at(0.95, 0.85), at(0.25, 0.85)], LIME[1]),
        ([at(-0.95, -0.2), at(0.0, -0.7), at(0.1, 0.45), at(-0.95, 0.5)], LIME[2]),
        ([at(-0.95, 0.5), at(-0.95, -0.2), at(0.1, 0.45)], LIME[1]),
        ([at(0.0, -0.7), at(1.15, 0.0), at(0.08, 0.1)], LIME[3]),
        ([at(0.08, 0.1), at(1.15, 0.0), at(0.1, 0.45)], SUNNY[2]),
        ([at(-0.75, 0.25), at(0.0, 0.4), at(-1.1, 0.9)], LIME[0]),
        ([at(0.12, -0.45), at(0.42, -0.95), at(0.62, -0.3)], LIME[3]),
    ])
    ex, ey = at(0.42, -0.42)
    for i, j, c in ((0, 0, INK), (0, -1, INK), (-1, 0, WHITE), (-1, -1, WHITE)):
        f.px(ex + i, ey + j, c)


def foldhop() -> list[Fx]:
    n = 12
    fs = frames(72, 64, n)
    # 포물선 위의 자리. 왼쪽 바닥에서 뛰어 오른쪽 바닥에 내려앉는다
    top, gy = 12, 55
    arc = lambda t: (9 + 43 * t, gy - 6 - (gy - top - 6) * 4 * t * (1 - t))  # noqa: E731
    lx = 52
    steps = [0.03, 0.22, 0.44, 0.75]
    pops = [(-172, 22, PINK, 6.8), (-136, 29, SUNNY, 7.6), (-103, 35, CORAL, 7.4), (-73, 32, SKY, 7.0), (-42, 21, GRAPE, 6.6)]
    for k, f in enumerate(fs):
        head = min(0.06 + k * 0.235, 1)
        for i, t in enumerate(steps):  # 지나간 자리마다 발자국이 하나씩 찍히고, 먼저 찍힌 것부터 작아지며 진다
            late = k - 4.8 - (i * 0.7 if i < 3 else -0.4)  # 마지막 발자국은 별이 튀는 자리라 먼저 진다
            if head - t < 0.2 or late > 1.2 or (i == 3 and k > 4):
                continue
            (x, y), a, b = arc(t), arc(t + 0.01), arc(t - 0.01)
            deg = np.degrees(np.arctan2(a[1] - b[1], a[0] - b[0]))
            x, y = polar(x, y, 2.4 if i % 2 else -2.4, deg + 90)
            webfoot(f, x, y, 6.8 if late < 0 else 4.6, deg, SUNNY if i % 2 else LIME)
        if k >= 4:  # 쿵 내려앉은 자리에서 별이 튄다
            t = k - 4
            if t == 0:
                bang(f, lx, gy - 4, 18, (-90, -118, -62, -146, -34, 180, 0), 3.6, 0, 0.4)
            if t < 4:
                q = (11, 14, 16, 17)[t]
                loop(f, lx, gy + 1, q, q * 0.28, (2.4, 2, 1.6, 1.2)[t], [LIME[1], LIME[2], LIME[3]], [0, 0.3, 0.6])
            for i, (a, d, r, s) in enumerate(pops):
                if t == 0:
                    continue
                go = 1 - 0.42**t
                x, y = polar(lx, gy - 6, d * go * 1.06, a)
                y += 0.8 * max(0, t - 2) ** 2
                z = s * (0, 0.75, 1, 1, 1, 0.9, 0.75, 0.55)[t]
                star(f, min(max(x, z + 2), 69 - z), min(max(y, z + 2), 61 - z), z, 34 * t * (1 if i % 2 else -1), r)
        if k < 7:
            x, y = arc(head)
            d = (-50, -48, 0, 40, 0, 0, 0)[k]
            paperfrog(f, x, y + (2 if k >= 4 else 0), 9, d, (0.8, 1, 1, 1, 0.76, 0.86, 1)[k])  # 더 누르면 악어로 보인다
        elif k < 11:  # 접은 데가 도로 풀려 네모난 종이로 가라앉는다
            scrap(f, lx, gy - 3 + (k - 7), (8, 7, 5.4, 3.6)[k - 7], 12 + 20 * (k - 7), (0.8, 0.5, 0.65, 0.5)[k - 7], LIME, 1)
    return fs


# ---------- 실 전화 ----------

def cup(f: Fx, x: float, y: float, s: float, side: int, deg: float = 0) -> None:
    """옆으로 누운 종이컵. side는 입구가 보는 쪽(1이면 오른쪽)"""
    k = Fx(f.w, f.h)
    u, v = turn(k, x, y, deg)
    u, v = u * side / s, v / s
    half = 5.0 + 0.24 * (u + 7)  # 바닥이 좁고 입구가 넓다
    wall = (u > -7) & (u < 6) & (np.abs(v) < half)
    k.fill(wall, P["ivory"][3])
    k.fill(wall & (v < -half * 0.35), WHITE)
    k.fill(wall & (v > half * 0.45), P["ivory"][2])
    zig = np.abs(((v + 20) % 5) - 2.5)
    band = wall & (u > -3.6 + zig * 0.5) & (u < 2.2 + zig * 0.5)
    k.fill(band, CORAL[1])
    k.fill(band & (v < -half * 0.35), CORAL[2])
    k.fill(band & (v > half * 0.45), CORAL[0])
    lip = np.hypot((u - 6) / 2.6, v / (half + 0.4))
    k.fill(lip < 1, WHITE)
    k.fill(lip < 0.72, P["rock"][2])
    k.fill((lip < 0.72) & (v > 1.5), P["rock"][3])
    lay(f, k)


def soundring(f: Fx, x: float, y: float, ry: float, w: float, front: bool) -> None:
    """실에 꿴 소리 고리. 뒤쪽 반을 먼저 그려야 실이 고리 속을 지난다"""
    a0, a1 = (-90, 90) if front else (90, 270)
    loop(f, x, y, ry * 0.36, ry, w, VOICE, [0, 0.16, 0.36, 0.56, 0.78], a0, a1)


def cupcall() -> list[Fx]:
    n = 12
    fs = frames(88, 40, n)
    cy = 20
    amp = (0, -3.4, 4.2, -4.4, 4.4, -4.2, 3.8, -3, 2, 0, 0, 0)
    for k, f in enumerate(fs):
        z = (0.8, 1, 1, 1, 1, 1, 1, 1, 1, 0.9, 0.66, 0.42)[k]
        jolt = 1 if k in (1, 3, 5) else 0
        drop = (0, 0, 0, 0, 0, 0, 0, 0, 0, 2, 5, 8)[k]
        near = (0, 0, 0, 0, 0, 0, 0, 0, 0, 4, 13, 22)[k]  # 끝에는 실이 짧아지며 두 컵이 가운데로 모인다
        lx, rx = 11 - jolt + near, 77 + (1 if k in (6, 8) else 0) - near
        a, b = (lx + 3, cy + drop), (rx - 3, cy + drop)
        sag = (9, 0, 0, 0, 0, 0, 0, 0, 0, 7, 8, 6)[k]
        p = [(a[0] + (b[0] - a[0]) * t, cy + drop + sag * sin(pi * t) + amp[k] * sin(3 * pi * t) * sin(pi * t) ** 0.4) for t in np.linspace(0, 1, 160)]
        rings = [(24 + 13 * (k - 1 - 2 * i), i) for i in range(3) if k > 2 * i]
        rings = [(x, i) for x, i in rings if x < 66]
        live = [(x, 8 + 6.5 * sin(pi * min(1, max(0, (x - 14) / 56))) ** 0.8, 2.3) for x, i in rings]
        for x, r, w in live:
            soundring(f, x, cy, r, w, False)
        h = Fx(88, 40)
        on = tube(h, p, [1.15] * 160)
        h.fill(on > 0, CORAL[1])
        h.fill(on > 0.45, CORAL[2])
        lay(f, h)
        for x, r, w in live:
            soundring(f, x, cy, r, w, True)
        cup(f, lx, cy + drop, z, 1, 0)
        cup(f, rx, cy + drop, z, -1, 0)
        if k in (5, 7, 9):  # 고리가 닿을 때마다 저쪽 컵이 톡 울린다
            fan(f, rx - 2, cy + drop, [(a, 16) for a in (-128, -104, -80, 128, 104, 80)], 2.0, FIRE[4:], 0, 0.6)
    return fs


# ---------- 종이 호랑이의 외침 ----------

def papermouth(f: Fx, cx: float, cy: float, w: float, h: float, z: float = 1) -> None:
    """접은 종이로 만든 커다란 입을 정면에서 본다. w와 h는 벌어진 속의 반폭과 반높이. 속은 비워 맞는 몸이 보인다"""
    up = [(-1, 0), (-0.82, -0.62), (-0.36, -0.98), (0, -0.86), (0.36, -0.98), (0.82, -0.62), (1, 0)]
    lo = [(-1, 0), (-0.7, 0.72), (-0.26, 1.0), (0.26, 1.0), (0.7, 0.72), (1, 0)]
    # 바깥 테두리. 위턱은 주둥이가 솟고 볼이 넓다
    upo = [(-9, 1), (-9, -8), (-4, -10.5), (0, -9), (4, -10.5), (9, -8), (9, 1)]
    loo = [(-9, 1), (-6, 6.5), (-3, 8.5), (3, 8.5), (6, 6.5), (9, 1)]
    at = lambda p, d=(0, 0), q=1.0: (cx + p[0] * w * q + d[0] * z, cy + p[1] * h * q + d[1] * z)  # noqa: E731
    faces: list[tuple[Sequence[Pt], str]] = []
    creases: list[tuple[Pt, Pt, str]] = []
    # 입안. 안쪽으로 접혀 들어간 붉은 종이가 주름마다 밝기가 엇갈린다
    for ring_, tones in ((up, (0, 1, 0, 0, 1, 0)), (lo, (1, 2, 1, 2, 1))):
        for i in range(len(ring_) - 1):
            a, b = ring_[i], ring_[i + 1]
            faces.append(([at(a), at(b), at(b, (0, 0), 0.76), at(a, (0, 0), 0.76)], P["red"][tones[i]]))
    # 턱
    for ring_, out, tones in ((lo, loo, (1, 1, 2, 1, 0)), (up, upo, (2, 3, 2, 2, 1, 1))):
        for i in range(len(ring_) - 1):
            a, b = ring_[i], ring_[i + 1]
            faces.append(([at(a, out[i]), at(b, out[i + 1]), at(b), at(a)], TIGER[tones[i]]))
            if i:
                creases.append((at(a), at(a, out[i]), TIGER[3] if i < len(ring_) / 2 else TIGER[0]))
    # 흰 주둥이와 코
    faces += [([at(up[2]), at(up[2], (0, -6)), at(up[3], (0, -7)), at(up[3])], WHITE), ([at(up[3]), at(up[3], (0, -7)), at(up[4], (0, -6)), at(up[4])], P["ivory"][3])]
    faces += [([at(up[3], (-4.5, -9.5)), at(up[3], (4.5, -9.5)), at(up[3], (0, -4))], P["rose"][1]), ([at(up[3], (-4.5, -9.5)), at(up[3], (0.6, -9.5)), at(up[3], (0, -4))], P["rose"][2])]
    paper(f, faces, creases)
    # 크레파스로 그은 줄무늬. 테두리 밖으로 삐져나갔다
    for p, d0, d1 in ((up[1], (-9, -7), (-3, -2)), (up[1], (-10, -1), (-4, 2)), (up[5], (9, -7), (3, -2)), (up[5], (10, -1), (4, 2)), (lo[1], (-7, 6), (-2, 1)), (lo[4], (7, 6), (2, 1))):
        a, b = at(p, d0), at(p, d1)
        f.fill(tube(f, dense([a, b]), [1.5 * z] * 99) > 0, CRAYON)
    # 가위로 오린 이빨. 길이가 저마다 다르다
    k = Fx(f.w, f.h)
    bite = min(1, h / 16) * z
    for x, ln, hw in ((-0.66, 9, 3.4), (-0.4, 5, 2.6), (-0.14, 4, 2.4), (0.14, 5, 2.4), (0.4, 4, 2.6), (0.66, 10, 3.4)):
        y = -float(np.interp(abs(x), [0, 0.36, 0.82, 1], [0.86, 0.98, 0.62, 0]))
        a, b, c = at((x, y), (-hw, -1)), at((x, y), (hw, -1)), at((x, y), (0.6, ln * bite))
        k.fill(shape(k, [a, b, c]), WHITE)
        k.fill(shape(k, [((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), b, c]), P["ivory"][2])
    for x, ln, hw in ((-0.5, 8, 3.2), (-0.2, 4, 2.4), (0.06, 5, 2.4), (0.3, 4, 2.4), (0.56, 7, 3.2)):
        y = float(np.interp(abs(x), [0, 0.26, 0.7, 1], [1, 1, 0.72, 0]))
        a, b, c = at((x, y), (-hw, 1)), at((x, y), (hw, 1)), at((x, y), (-0.5, -ln * bite))
        k.fill(shape(k, [a, b, c]), WHITE)
        k.fill(shape(k, [((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), b, c]), P["ivory"][2])
    lay(f, k)


def paperroar() -> list[Fx]:
    n = 12
    fs = frames(96, 80, n)
    cx, cy = 48, 42
    # (속의 반폭, 반높이, 크기)
    keys = [(20, 3, 0.8), (25, 11, 0.95), (30, 20, 1), (32, 25, 1), (31, 24, 1), (32, 25, 1), (31, 24, 1), (30, 20, 1), (27, 12, 0.95), (20, 5, 0.8), (13, 2.4, 0.55)]
    rings = {2: (11,), 3: (19,), 4: (27, 12), 5: (33, 20), 6: (28, 12), 7: (33, 20), 8: (28,), 9: (33,)}
    g = np.random.default_rng(1661)
    bits = []
    # 입에서 터져 나오는 색종이: (나오는 때, 각도, 빠르기, 크기). 코와 윗니를 가리는 위쪽은 비운다
    for i, a in enumerate((-42, 138, 66, 168, -14, 108, 14, 200, 40)):
        bits.append((2 + i % 3, a + g.uniform(-4, 4), g.uniform(0.9, 1.06), g.uniform(4.4, 5.4)))
    for k, f in enumerate(fs):
        if k < len(keys):
            w, h, z = keys[k]
            shake = (0, 0, 0, 1, -1, 1, -1, 0, 0, 0, 0)[k]
            papermouth(f, cx + shake, cy + (0, 0, 0, 0, 0, 0, 0, 0, 0, 2, 4)[k], w, h, z)
        for r in rings.get(k, ()):
            thin = 2.6 - r * 0.036
            ramp = [P["fire"][2], P["fire"][3], P["fire"][4], WHITE]
            if r > 30:
                for a in range(20, 380, 60):
                    loop(f, cx, cy, r * 1.3, r * 1.04, 1.4, ramp, [0, 0.24, 0.46, 0.7], a, a + 34)
            else:
                loop(f, cx, cy, r * 1.3, r * 1.08, thin, ramp, [0, 0.24, 0.46, 0.7])
        for i, (born, a, v, s) in enumerate(bits):
            t = k - born
            if t < 0.5:
                continue
            go = 1 - 0.55**t
            x, y = cx + 42 * v * go * cos(radians(a)), cy + 31 * v * go * sin(radians(a)) + 0.75 * max(0, t - 2) ** 2
            late = max(0, k - 8)
            m = s * (1, 0.9, 0.76, 0.6)[late]
            floor = 77 - m - (i * 5 % 9)  # 한 줄로 깔리지 않게 바닥에 앞뒤를 둔다
            # 흰 뒷면은 빠진 이빨로 보여 앞면만 쓴다
            scrap(f, min(max(x, m + 2), 93 - m), max(min(y, floor), m + 2), m, 50 * i + 42 * k, abs(cos(k * 0.9 + i)), COLORS[(i * 3 + 1) % 7], i)
    return fs


# ---------- 종이 앞발 ----------

def tigerpaw(f: Fx, x: float, y: float, s: float, deg: float, spread: float = 1) -> None:
    """종이를 접어 만든 커다란 앞발. (x, y)는 발등의 가운데, 발가락이 아래를 본다"""
    at = place(x, y, s, deg)
    k = Fx(f.w, f.h)
    # 가위로 오린 발톱은 발가락 밑에 끼운다
    toes = [(-13.5, 6, -16), (-4.7, 10, -5), (4.7, 10, 5), (13.5, 6, 16)]
    claws = []
    for tx, ty, lean in toes:
        q = spin([(tx * spread - 2.6, ty + 5), (tx * spread + 2.6, ty + 5), (tx * spread + 0.4, ty + 14)], (tx * spread, ty), -lean)
        mid = ((q[0][0] + q[1][0]) / 2, (q[0][1] + q[1][1]) / 2)
        claws += [([at(*q[0]), at(*q[1]), at(*q[2])], WHITE), ([at(*mid), at(*q[1]), at(*q[2])], P["ivory"][2])]
    paper(k, claws)
    arm = [
        ([at(-9, -31), at(-9.5, -8), at(0, -8), at(0, -31)], TIGER[2]), ([at(0, -31), at(0, -8), at(9.5, -8), at(9, -31)], TIGER[1]),
        ([at(-9, -31), at(0, -34), at(9, -31), at(0, -28.5)], P["ivory"][0]), ([at(-9, -31), at(0, -34), at(0, -31.6)], P["ivory"][2]),
    ]
    paper(k, arm, [(at(0, -28), at(0, -8), TIGER[3])])
    back = [
        ([at(-9.5, -13), at(-18, 0), at(-15, 9), at(0, 9), at(0, -13)], TIGER[2]), ([at(9.5, -13), at(18, 0), at(15, 9), at(0, 9), at(0, -13)], TIGER[1]),
        ([at(-9.5, -13), at(-18, 0), at(-8, 1)], TIGER[3]), ([at(9.5, -13), at(18, 0), at(8, 1)], TIGER[0]),
    ]
    paper(k, back, [(at(0, -13), at(0, 5), TIGER[3])])
    for i, (tx, ty, lean) in enumerate(toes):  # 발가락마다 가운데 금을 두고 접은 여섯모
        q = [at(*p) for p in spin([(tx * spread + a, ty + b) for a, b in ((-4.8, -3), (0, -6), (4.8, -3), (3.8, 5), (0, 7.5), (-3.8, 5))], (tx * spread, ty), -lean)]
        paper(k, [([q[0], q[1], q[4], q[5]], TIGER[3] if i < 3 else TIGER[2]), ([q[1], q[2], q[3], q[4]], TIGER[2] if i < 3 else TIGER[1])], [(q[1], q[4], TIGER[1] if i < 3 else TIGER[0])])
    # 크레파스 줄무늬는 테두리 밖으로 삐져나갔다
    for a, b, w in (((-11.5, -24), (-2, -21), 1.9), ((11.5, -20), (2, -17), 1.9), ((-13, -9), (-3, -6), 2.0), ((13, -6), (3.5, -3.5), 1.9)):
        p = dense([at(*a), at(*b)])
        k.fill(tube(k, p, ws(len(p), lambda t, w=w: w * s * (1.1 - 0.6 * t))) > 0, CRAYON)
    tp = Fx(f.w, f.h)  # 손목의 테이프
    tp.fill(shape(tp, [at(-10.5, -16), at(4, -13), at(4.5, -9), at(-10, -12)]), TAPE[2])
    tp.fill(shape(tp, [at(-10.2, -14), at(4.2, -11), at(4.5, -9), at(-10, -12)]), TAPE[1])
    lay(k, tp, TAPE[0])
    over(f, k)


def gluepaw(f: Fx, x: float, y: float, s: float, deg: float, seed: int, gone: float = 0) -> None:
    """앞발이 떨어진 자리에 남은 끈적한 풀 자국. 발바닥 하나와 발가락 넷"""
    g = Fx.__new__(Fx)  # 앞발과 같은 각도로 돌린 좌표
    u, v = turn(f, x, y, deg)
    g.X, g.Y = u + x, v + y
    X = g.X + (noise(f, seed, 4) - 0.5) * 1.6
    Y = g.Y + (noise(f, seed + 1, 4) - 0.5) * 1.6
    v = np.full(f.X.shape, -9.0)
    for px, py, rx, ry in ((0, -3, 10, 7.5), (-13, 5, 4.3, 5), (-4.6, 10, 4.3, 5.2), (4.6, 10, 4.3, 5.2), (13, 5, 4.3, 5)):
        v = np.maximum(v, 1 - np.hypot((X - x - px * s) / (rx * s * (1 - gone)), (Y - y - py * s) / (ry * s * (1 - gone))))
    q = 1 - gone
    if gone < 0.2:  # 발바닥과 발가락 사이에 늘어붙은 풀 실
        for a, b in (((-6, -1), (-13, 4)), ((-3, 2), (-4.6, 8)), ((3, 2), (4.6, 8)), ((6, -1), (13, 4))):
            p = dense([(x + a[0] * s, y + a[1] * s), (x + b[0] * s, y + b[1] * s)])
            p = spin(p, (x, y), deg)
            v = np.maximum(v, tube(f, p, [1.2] * len(p)) * 0.3)
    k = Fx(f.w, f.h)
    # 부드럽게 번지면 빛으로 보인다. 도톰한 가장자리와 또렷한 반사광이 있어야 끈적한 풀이다
    on = v > 0
    k.fill(on, GLUE[2])
    k.fill(on & ~np.roll(on, (-1, -1), (0, 1)), GLUE[1])
    k.fill(on & ~np.roll(on, (-2, -2), (0, 1)) & (v > 0.12), GLUE[1])
    for px, py, rx, ry in ((0, -3, 10, 7.5), (-13, 5, 4.3, 5), (-4.6, 10, 4.3, 5.2), (4.6, 10, 4.3, 5.2), (13, 5, 4.3, 5)):
        gx, gy = x + px * s - rx * s * q * 0.32, y + py * s - ry * s * q * 0.4
        e = np.hypot((X - gx) / (rx * s * q * 0.42), (Y - gy) / (ry * s * q * 0.26))
        k.fill(on & (e < 1), WHITE)
    lay(f, k, GLUE[0])


def paperpaw() -> list[Fx]:
    n = 12
    fs = frames(88, 72, n)
    cx, cy = 50, 44
    # (x, y, 크기, 기울기, 벌린 정도). 왼쪽 위에서 비스듬히 덮쳐야 맞는 이의 얼굴이 가려지지 않는다
    keys = [(26, 22, 0.6, -52, 0.85), (37, 31, 0.8, -42, 1.1), (cx, cy, 0.98, -32, 1.14), (cx, cy + 1, 0.96, -32, 1.08), (cx - 3, cy - 4, 0.94, -36, 0.95), (39, 34, 0.8, -44, 0.85), (28, 27, 0.56, -52, 0.8), (18, 22, 0.34, -60, 0.8)]
    g = np.random.default_rng(1671)
    bits = [(i * 360 / 8 + g.uniform(-10, 10), g.uniform(27, 36), g.uniform(3.4, 4.8), i) for i in range(8)]
    for k, f in enumerate(fs):
        for a, d, s, i in bits:  # 부딪는 자리에서 튄 종잇조각. 풀 자국 위에 얹히면 자국이 얼룩져 보여 밑에 깐다
            t = k - 2
            if t < 1 or i == 6:  # 위로 튄 조각은 도로 떨어지며 얼굴을 가린다
                continue
            go = 1 - 0.5**t
            x = cx + d * 1.12 * go * cos(radians(a))
            y = cy + 4 + d * 0.72 * go * sin(radians(a)) - 7 * go + 0.55 * max(0, t - 2) ** 2
            m = s * (1, 1, 1, 1, 1, 0.92, 0.84, 0.72, 0.58)[t - 1]
            scrap(f, min(max(x, m + 2), 85 - m), min(max(y, m + 2), 69 - m), m, 60 * i + 38 * k, cos(k * 0.8 + i), TIGER if i % 3 else CORAL, i)
        if k >= 4:
            gluepaw(f, cx, cy + max(0, k - 8), 0.94, -32, 1672, (0, 0, 0, 0, 0, 0.12, 0.3, 0.52)[k - 4])
        if k in (4, 5):  # 발을 떼는 동안 늘어지는 풀
            x, y, s, d, _ = keys[k]
            for i, tx in enumerate((-13, -4.6, 4.6, 13)):
                a = place(x, y, s, d)(tx, 6)
                b = place(cx, cy, 0.94, -32)(tx, 8)
                p = bez(a, ((a[0] + b[0]) / 2, max(a[1], b[1]) + 2), b, 60)
                h = Fx(88, 72)
                h.put(tube(h, p, ws(60, lambda t: 1.9 - 3.4 * t * (1 - t))), [GLUE[2], GLUE[3]], [0, 0.45])
                lay(f, h, GLUE[0])
        if k == 2:
            bang(f, cx + 1, cy + 3, 32, (30, 58, 4, 88, -22, 118, -50, 146), 4.2, 0, 0.5)
        if k == 1:  # 위에서 휘둘러 덮치는 바람
            for a, b, w in (((6, 17), (19, 35), 2.4), ((5, 29), (14, 43), 1.9), ((31, 4), (48, 17), 2.4), ((43, 4), (57, 17), 1.9)):
                swish(f, a, b, w, 0)
        if k == 3:
            for a in (-30, 4, 30, 58, 92, 124):
                p = dense([polar(cx, cy + 2, 26, a, 0.92), polar(cx, cy + 2, 33, a, 0.72)])
                f.put(tube(f, p, ws(len(p), spindle(2, 0.4))), FIRE[3:], [0, 0.25, 0.5, 0.75])
        if k < len(keys):  # 조각은 발밑에서 튀어나온다
            tigerpaw(f, *keys[k])
    return fs


# ---------- 와락 구겨진 종이 ----------

def wad(f: Fx, x: float, y: float, r: float, seed: int, rot: float = 0, spiky: float = 0.16, wide: float = 1.0) -> None:
    """구겨진 종이 뭉치. 잔 면마다 기운 쪽이 달라 밝기가 엇갈리고, 군데군데 흰 뒷면이 뒤집혀 나온다"""
    g = np.random.default_rng(seed)
    m = 13
    rim = [polar(0, 0, 1 - spiky * (i % 2) * g.uniform(0.6, 1.5) - 0.05 * g.random(), i * 360 / m + g.uniform(-7, 7)) for i in range(m)]
    k = Fx(f.w, f.h)
    on = shape(k, [(x + a * r * wide, y + b * r) for a, b in spin(rim, (0, 0), rot)])
    u, v = turn(k, x, y, rot)
    u, v = u / r / wide, v / r
    # 줄기 둘레로 네댓 개의 큰 세모가 부챗살로 모이고, 그 위에 뒤집힌 귀가 덮인다. 같은 크기의 칸으로 나누면 공으로 보인다
    hubs = [(-0.34, -0.3), (0.38, 0.02), (-0.12, 0.44)]
    near = np.array([np.hypot(u - a, v - b) for a, b in hubs]).argmin(0)
    for h, (a, b) in enumerate(hubs):
        ang = np.degrees(np.arctan2(v - b, u - a)) % 360
        cuts = np.sort((np.arange(6) * 60 + g.uniform(-17, 17, 6) + 25 * h) % 360)
        which = np.searchsorted(cuts, ang) % 6
        for i in range(6):
            here = on & (near == h) & (which == i)
            face = radians((cuts[i] - 30 + rot) % 360)
            lit = -0.5 * cos(face) - 0.72 * sin(face)  # 면이 보는 쪽
            t = 2 + (lit > 0.35) - (lit < -0.3) - (lit < -0.3 and h > 0 and i % 2 == 0)
            back = (i + 2 * h) % 5 == 1
            k.fill(here, (BACK[1:] if back else TIGER)[t])
        if r > 7:
            gap = np.abs((ang[..., None] - cuts + 180) % 360 - 180).min(-1) * np.hypot(u - a, v - b)
            k.fill(on & (near == h) & (gap < 38 / r), TIGER[3] if h == 0 else TIGER[1])
    if r > 9:  # 구겨져도 줄무늬는 남는다
        for a, b in (((-0.75, 0.1), (-0.35, 0.3)), ((0.1, -0.8), (0.3, -0.42)), ((0.55, 0.5), (0.3, 0.75))):
            p, q = (spin([(x + c[0] * r * wide, y + c[1] * r)], (x, y), rot)[0] for c in (a, b))
            k.fill(on & (tube(k, dense([p, q]), [1.3] * 99) > 0), CRAYON)
    lay(f, k)


def flapin(f: Fx, x: float, y: float, deg: float, s: float, kind: int) -> None:
    """사방에서 가운데로 몰려드는 종이의 귀. (x, y)는 뾰족한 앞 끝"""
    at = place(x, y, s, deg)
    side = 1 if kind % 2 else -1
    faces = [
        ([at(0, 0), at(-20, -15), at(-17, 0)], TIGER[3 if deg in (0, 90) else 2]),
        ([at(0, 0), at(-17, 0), at(-20, 15)], TIGER[2 if deg in (0, 90) else 1]),
        ([at(-20, side * 15), at(-9, side * 6.8), at(-15, side * 3)], WHITE if side < 0 else P["ivory"][3]),
        ([at(0, 0), at(-7, -5), at(-9, 1.5)], P["ivory"][3]),
    ]
    paper(f, faces, [(at(0, 0), at(-17, 0), TIGER[0])])
    k = tube(f, dense([at(-19, -side * 9), at(-11, -side * 4)]), [1.5 * s] * 99) > 0
    f.fill(k & (f.a[..., 3] > 0), CRAYON)


def crumple() -> list[Fx]:
    n = 11
    fs = frames(72, 64, n)
    cx, cy = 36, 32
    for k, s, far in ((0, 0.72, (19, 15)), (1, 1.0, (12, 8.5))):
        for i, a in enumerate((180, 0, 270, 90)):
            x, y = polar(cx, cy, far[i // 2], a)
            flapin(fs[k], x, y, (a + 180) % 360, s, i)
    # 네 귀가 가운데서 만나 접히고, 만난 자리부터 구겨지기 시작한다
    for i, a in enumerate((180, 0, 270, 90)):
        flapin(fs[2], *polar(cx, cy, (3, 1)[i // 2], a), (a + 180) % 360, 1.32 if i < 2 else 1.2, i)
    # (x, y, 반지름, 모양, 돈 각, 삐죽한 정도, 납작한 정도)
    keys = {2: (cx, cy, 14, 1690, 0, 0.26, 1.12), 3: (cx, cy, 23, 1691, 10, 0.3, 1.06), 4: (cx, cy, 18, 1692, 0, 0.2, 1), 5: (cx, cy, 14.5, 1693, 24, 0.14, 1.08), 6: (cx, cy, 16, 1693, 24, 0.16, 1),
            7: (cx + 4, 45, 14.5, 1693, 80, 0.16, 1.08), 8: (cx + 12, 41, 11.5, 1693, 160, 0.16, 1), 9: (cx + 21, 51, 8, 1693, 235, 0.16, 1), 10: (cx + 28, 55, 4.6, 1693, 310, 0.16, 1)}
    for k, (x, y, r, sd, rot, sp, wd) in keys.items():
        f = fs[k]
        if k in (3, 4, 5):  # 와락 조이는 순간 둘레의 짧은 금
            far = {3: 25.5, 4: 23, 5: 20}[k]
            for a in range(15, 375, 45):
                p = dense([polar(cx, cy, far, a), polar(cx, cy, far + (4 if k != 4 else 6), a)])
                f.put(tube(f, p, ws(len(p), lambda t: 0.5 + 1.5 * t)), [P["fire"][2], P["fire"][3], P["fire"][4]], [0, 0.3, 0.6])
        wad(f, x, y, r, sd, rot, sp, wd)
        if k == 7:  # 바닥에 툭 떨어진다
            for s in (-1, 1):
                puff(f, [(x + s * 19, 57, 3.2), (x + s * 14, 58.5, 2.4)], [P["rock"][4], P["rock"][5], P["ivory"][2], P["ivory"][3]], 1698 + s, 1.2)
    return fs


# ---------- 무쇠솥 ----------

def cauldron(f: Fx, x: float, y: float, s: float, deg: float, full: float = 1) -> None:
    """무쇠 가마솥. (x, y)는 몸통의 가운데, deg만큼 기운다. full은 담긴 밥의 양"""
    k = Fx(f.w, f.h)
    u, v = turn(k, x, y, deg)
    u, v = u / s, v / s
    foot = np.zeros(k.X.shape, bool)
    for a in (-7, 7):
        foot |= (np.abs(u - a) < 1.7) & (v > 6) & (v < 13.5)
    k.fill(foot, IRON[1])
    belly = (np.hypot(u / 13.5, (v + 1) / 11.5) < 1) & (v > -8)
    light = -(0.55 * (k.X - x) + 0.75 * (k.Y - y)) / s / 14
    shade(k, belly, light, IRON[:4], [-0.42, 0.1, 0.52])
    wing = (np.hypot(u / 17, (v + 1) / 3.4) < 1) & (v > -1.6)  # 솥전
    k.fill(wing, IRON[2])
    k.fill(wing & (v < 0.2), IRON[4])
    k.fill(wing & (v > 1.4), IRON[1])
    lip = np.hypot(u / 11.5, (v + 8.2) / 3.6)
    k.fill(lip < 1, IRON[4])
    k.fill((lip < 1) & (u > 3), IRON[3])
    k.fill(lip < 0.78, IRON[0])
    if full > 0:  # 소복한 밥
        rice = (np.hypot(u / 8.6, (v + 8.8) / (2.4 + 3.2 * full)) < 1) & (v < -6)
        k.fill(rice, P["ivory"][3])
        k.fill(rice & (n2(1701, u / 1.4, v / 1.2) > 0.5), WHITE)
        k.fill(rice & (n2(1702, u / 1.4, v / 1.2) > 0.72), P["ivory"][2])
    glow = np.hypot((k.X - x + 5.5 * s) / (2.6 * s), (k.Y - y - 0) / (1.6 * s)) < 1
    k.fill(belly & glow & ~wing, IRON[4])
    lay(f, k)


def steamcurl(f: Fx, x: float, y: float, h: float, ph: float, w: float = 2.4) -> None:
    """솥에서 오르는 김 한 가닥. 아래가 굵고 끝이 말린다"""
    p = [(x + 3.4 * sin(t * 5 + ph) * (0.25 + t), y - h * t) for t in np.linspace(0, 1, 70)]
    f.put(tube(f, p, ws(70, spindle(w, 0.35))), STEAM, [0, 0.24, 0.48, 0.72])


def potswing() -> list[Fx]:
    n = 11
    fs = frames(72, 64, n)
    # 손잡이를 쥔 자리를 축으로 크게 돈다: (각도, 크기, 솥의 기울기)
    ox, oy, far = 31, 34, 18.5
    swing = [(-196, 0.72, -26), (-138, 0.84, 6), (-84, 0.95, 40), (-24, 1.04, 74)]
    hit = (50, 32)
    for k, (a, s, d) in enumerate(swing):
        f = fs[k]
        if k:  # 지나온 길을 따라 굵어지는 바람
            for r, w in ((far + 7, 3.2), (far - 1, 2.4), (far - 8, 1.7)):
                lo = max(-200, a - 105)
                p = [polar(ox, oy, r, b, 0.92) for b in np.linspace(lo, a - 24, 90)]
                p = [q for q in p if q[0] > 3 and q[1] > 4]
                f.put(tube(f, p, ws(len(p), spindle(w, 0.75))), WIND[1:], [0, 0.28, 0.5, 0.75])
        x, y = polar(ox, oy, far, a, 0.92)
        if k == 3:
            x, y = hit
            bang(f, 57, 34, 24, (-90, -55, -118, -30, 90, 55, 118, 30), 4.0, 0, 0.3)
        cauldron(f, x, y, s, d, 1)
    # 튀어 오른 밥알: (각도, 빠르기)
    grains = [(-168, 7.4), (-150, 9.6), (-132, 8.2), (-114, 11), (-97, 9.2), (-80, 11.4), (-62, 9.4), (-45, 7.6), (-140, 5.6), (-88, 6.4)]
    back = {4: (45, 33, 1.04, 58, 0.8), 5: (41, 36, 1.0, 34, 0.55), 6: (37, 42, 0.98, -8, 0.4), 7: (36, 44, 0.98, 5, 0.4), 8: (36, 45, 0.86, 0, 0.4), 9: (36, 49, 0.6, 0, 0.4), 10: (36, 53, 0.36, 0, 0)}
    for k, (x, y, s, d, full) in back.items():
        f = fs[k]
        t = k - 3
        if k == 4:
            fan(f, 57, 34, [(a, 14) for a in (-76, -38, 0, 38, 76)], 1.9, FIRE[3:], 0, 0.6)
        cauldron(f, x, y, s, d, full)
        if k >= 5:
            for i, dx in enumerate((-7, 1, 8)):
                if k == 10 and i != 1:  # 작아진 솥에서 세 가닥이 겹치면 글자처럼 엉긴다
                    continue
                h = (12, 17, 20, 18, 14, 9)[k - 5] * (1 if i == 1 else 0.78)
                steamcurl(f, x + dx * s, max(y - 11 * s, h + 5) - max(0, k - 8) * 2, h, k * 0.9 + i * 2.1, 2.6 if k < 9 else 2.0)
        for i, (a, v) in enumerate(grains):
            q = t + 0.9  # 첫 칸부터 벌어져야 한 뭉치로 보이지 않는다
            px, py = 51 + v * 1.4 * q**0.75 * cos(radians(a)), 26 + v * 0.8 * q * sin(radians(a)) + 0.86 * q * q
            if 4 < px < 68 and 4 < py < 59:
                grain(f, px, py, 50 * i + 60 * k)
    return fs


# ---------- 덫 ----------

def trapjaw(f: Fx, cx: float, gy: float, r: float, open_: float, front: bool, s: float = 1) -> None:
    """톱니가 달린 쇠 턱 한 짝. open_은 벌어진 각(90이면 바닥에 눕는다)"""
    a = radians(open_)

    def rib(t: float, side: int) -> Pt:
        return cx + r * cos(t), gy - r * 0.98 * sin(t) * cos(a) + side * r * 0.5 * sin(t) * sin(a)

    side = 1 if front else -1
    ts = np.linspace(0, pi, 90)
    if open_ >= 40:
        trapteeth(f, rib, side, a, s)
    elif front:  # 다물린 두 턱 사이를 어둡게 메워야 엇갈려 맞물린 흰 톱니가 드러난다
        k = Fx(f.w, f.h)
        k.fill(shape(k, [rib(t, 1) for t in ts] + [rib(t, -1) for t in ts[::-1]]), IRON[0])
        for lo, m in ((-1, 6), (1, 5)):  # 위턱의 이 여섯 사이로 아래턱의 이 다섯이 들어간다
            for i in range(m):
                t = pi * (i + (0.5 if m == 6 else 1)) / 6
                p, q, c, d = rib(t - 0.2, lo), rib(t + 0.2, lo), rib(t, lo), rib(t, -lo)
                tip = (c[0] + (d[0] - c[0]) * 0.82, c[1] + (d[1] - c[1]) * 0.82)
                k.fill(shape(k, [p, q, tip]), WHITE)
                k.fill(shape(k, [p, c, tip]), P["steel"][3])
        over(f, k)
    g = Fx(f.w, f.h)
    v = tube(g, [rib(t, side) for t in ts], [2.4 * s] * 90)
    g.put(v, [IRON[1], IRON[2], IRON[3]] if front else [IRON[1], IRON[2], IRON[2]], [0, 0.22, 0.6])
    lay(f, g)


def trapteeth(f: Fx, rib: Callable[[float, int], Pt], side: int, a: float, s: float) -> None:
    """턱에 난 톱니. 벌어졌을 때는 위로 서고 다물리면 맞은편 턱을 문다"""
    k = Fx(f.w, f.h)
    for i in range(1, 8):
        t = pi * (i / 8 if side > 0 else (i - 0.5) / 7.5)
        x, y = rib(t, side)
        ln = (8.4 if 0.2 < t / pi < 0.8 else 6) * s
        up = -(sin(a) + 0.62 * cos(a)) if side > 0 else -(sin(a) - 1.5 * cos(a))
        w = 2.8 * s
        tip = (x - cos(t) * ln * 0.2, y + up * ln)
        k.fill(shape(k, [(x - w, y), (x + w, y), tip]), P["steel"][3])
        k.fill(shape(k, [(x - w, y), (x + w * 0.2, y), tip]), WHITE)
    lay(f, k)


def trapbase(f: Fx, cx: float, gy: float, r: float, plate: bool, s: float = 1) -> None:
    """덫의 바닥쇠와 양옆의 굽은 용수철, 가운데 발판"""
    k = Fx(f.w, f.h)
    bar = (np.abs(k.X - cx) < r + 1) & (np.abs(k.Y - gy - 1) < 1.7 * s)
    k.fill(bar, IRON[2])
    k.fill(bar & (k.Y < gy + 1), IRON[3])
    for side in (-1, 1):
        x = cx + side * (r + 3.4 * s)
        e = np.hypot((k.X - x) / (4.6 * s), (k.Y - gy) / (3.6 * s))
        k.fill(e < 1, P["brass"][1])
        k.fill((e < 1) & (k.Y < gy - 0.6), P["brass"][2])
        k.fill(e < 0.45, IRON[0])
    if plate:
        e = np.hypot((k.X - cx) / (6.4 * s), (k.Y - gy) / (2.7 * s))
        k.fill(e < 1, P["brass"][1])
        k.fill((e < 1) & (k.Y < gy), P["brass"][2])
        k.fill((e < 0.7) & (k.Y < gy - 0.5), P["brass"][3])
    lay(f, k)


def trapsnap() -> list[Fx]:
    n = 11
    fs = frames(64, 56, n)
    cx, gy = 32, 43
    # (벌어진 각, 크기, 바닥에서 튄 높이, 떨림)
    keys = [(56, 0.8, 0, 0), (80, 1, 0, 0), (84, 1, 0, 0), (50, 1, 0, 0), (35, 1, 3, 0), (32, 1, 5, 1), (35, 1, 2, -1), (32, 1, 0, 1), (33, 0.84, 0, 0), (33, 0.58, 2, 0), (33, 0.34, 4, 0)]
    # 끈의 길: 놓여 있다가 철컥할 때 끊어져 양쪽으로 튕겨 오르고 도로 떨어진다
    cords = {
        0: ((9, 46), (4, 53), (25, 52)), 1: ((6, 46), (3, 54), (28, 52)), 2: ((6, 46), (3, 54), (28, 52)), 3: ((6, 45), (4, 38), (22, 52)),
        4: ((6, 40), (3, 22), (13, 8)), 5: ((6, 38), (12, 20), (4, 7)), 6: ((6, 41), (3, 26), (12, 14)), 7: ((6, 43), (9, 32), (4, 24)), 8: ((9, 43), (4, 42), (7, 52)), 9: ((17, 43), (10, 44), (13, 52)),
    }
    for k, f in enumerate(fs):
        op, s, hop, dx = keys[k]
        r = 20 * s
        y = gy - hop + (1 - s) * 6
        x = cx + dx
        if k in cords:
            a, m, b = cords[k]
            p = bez(a, m, b, 60)
            if 3 < k < 8:  # 튕긴 끈은 구불거리다가 끝이 돌돌 말린다. 곧으면 막대로 보인다
                p = [(max(px, 5) + 2.4 * sin(i / 60 * 2 * pi + k * 1.6) * i / 60, py) for i, (px, py) in enumerate(p)]
                ex, ey = p[-1]
                p += [(ex + 3.4 - 3.4 * cos(t) * (1 - t / 9), ey - 3.4 * sin(t) * (1 - t / 9)) for t in np.linspace(0.1, 5.2, 60)]
            for q in (p, [(64 - px, py + (3 if 3 < k < 8 else 0)) for px, py in p]):
                rope(f, q, 1.3, HEMP)
        if k == 4:  # 철컥
            bang(f, x, y - 18, 18, (-90, -56, -124, -22, -158), 3.8, 0, 0.36)
        trapjaw(f, x, y, r, op, False, s)
        trapbase(f, x, y, r, op > 40, s)
        trapjaw(f, x, y, r, op, True, s)
        if k == 2:  # 날 끝이 번득인다
            for px, py, q in ((20, 36, 6), (44, 35, 5)):
                fan(f, px, py, [(a, q) for a in (0, 90, 180, 270)], 1.7, [P["steel"][3], P["steel"][4], WHITE], 1)
        if k == 3:
            for side in (-1, 1):
                p = [polar(cx, gy, 25, a, 0.8) for a in (np.linspace(-14, -58, 50) if side > 0 else np.linspace(-166, -122, 50))]
                f.put(tube(f, p, ws(50, spindle(2.2, 0.6))), WIND[1:], [0, 0.3, 0.55, 0.8])
        if k in (5, 6):  # 쇠가 우는 울림
            for r_, w in ((27, 1.9), (31.5, 1.5)):
                p = [polar(x, y, r_ + 1.5 * (k - 5), a) for a in np.linspace(-108, -72, 40)]
                p = [q for q in p if q[1] > 3]
                if len(p) > 10:
                    f.put(tube(f, p, ws(len(p), spindle(w, 0.5))), WIND[2:], [0, 0.36, 0.66])
    return fs


# ---------- 이름표 ----------

def nametag(f: Fx, x: float, y: float, s: float, deg: float, kind: int, lit: bool = False, face: float = 1) -> None:
    """끈에 꿴 나무 이름표. 글자 자리에는 물결줄이 있다. lit이면 금빛으로 빛난다"""
    c, d = cos(radians(deg)), sin(radians(deg))
    at = lambda u, v: (x + (u * face * c - v * d) * s, y + (u * face * d + v * c) * s)  # noqa: E731
    k = Fx(f.w, f.h)
    for a, m in (((-0.8, -5.5), (-4.4, -10.5)), ((0.8, -5.5), (4.4, -10.5))):
        p = bez(at(*a), at(*m), at(0, -13), 40)
        k.fill(tube(k, p, [0.95 * max(1, s * 0.8)] * 40) > 0, P["red"][2])
    lay(f, k)
    tone = [P["brass"][1], P["brass"][2], P["brass"][3], P["fire"][4]] if lit else WOOD[1:]
    k = Fx(f.w, f.h)
    k.fill(shape(k, [at(-5, -5), at(-2.6, -8.4), at(2.6, -8.4), at(5, -5), at(5, 8.6), at(-5, 8.6)]), tone[0])  # 두께
    front = shape(k, [at(-5, -5), at(-2.6, -8.4), at(2.6, -8.4), at(4.2, -6), at(4.2, 7.4), at(-5, 7.4)])
    k.fill(front, tone[2])
    k.fill(front & shape(k, [at(-5, -5), at(-2.6, -8.4), at(2.6, -8.4), at(1.8, -7), at(-3.6, -5), at(-3.6, 7.4), at(-5, 7.4)]), tone[3])
    band = COLORS[(kind * 2) % 7]
    k.fill(front & shape(k, [at(-5, -3.6), at(4.2, -3.6), at(4.2, -1.6), at(-5, -1.6)]), band[1] if not lit else P["red"][2])
    hx, hy = at(0, -5.7)
    k.fill(np.hypot(k.X - hx, k.Y - hy) < max(0.8, 0.95 * s), INK)
    # 물결줄은 띄엄띄엄 두 줄만 둔다. 촘촘하면 글자로 보인다
    mark = P["lacquer"][1] if not lit else P["red"][0]
    if s < 1.2:
        for j, w in enumerate(((3, 2), (2, 3), (3, 3), (2, 2), (3, 2))[kind % 5]):
            ox, oy = at(-0.4, 1.4 + 3.7 * j)
            for i in range(-w, w + 1):
                x_, y_ = round(ox) + i, round(oy) + (1 if (i + w) % 4 in (1, 2) else 0)
                if front[y_ + M, x_ + M]:
                    k.px(x_, y_, mark)
    else:
        for j, w in enumerate((3.2, 2.2)):  # 물결이 잦으면 W로 읽힌다. 한 줄에 한 번만 굽이친다
            p = [at(u, 1.2 + 3.6 * j + 0.8 * sin(u * 1.1 + 0.4)) for u in np.linspace(-w - 0.4, w - 0.4, 60)]
            k.fill(front & (tube(k, p, [0.5 * s] * 60) > 0), mark)
    lay(f, k, INK if not lit else P["red"][0])


def nametags() -> list[Fx]:
    n = 12
    fs = frames(72, 72, n)
    cx, cy = 36, 38
    spread = (0.42, 0.78, 1, 1, 1, 1, 1.04, 1.06, 0, 0, 0, 0)
    size = (0.55, 0.8, 0.95, 0.95, 0.95, 0.95, 0.72, 0.42, 0, 0, 0, 0)
    pick = 2
    at = lambda i, k: 72 * i + 27 * k - 96  # noqa: E731
    for k, f in enumerate(fs):
        if size[k]:
            for i in range(5):  # 도는 자취
                if k in (1, 2, 3, 4, 5) and not (i == pick and k == 5):
                    a = at(i, k)
                    p = [(cx + 25 * spread[k] * cos(radians(b)), cy + 23 * spread[k] * sin(radians(b))) for b in np.linspace(a - 52, a - 22, 50)]
                    f.put(tube(f, p, ws(50, lambda t: 1.7 * t**0.7)), [P["dirt"][3], P["dirt"][5], P["ivory"][3]], [0, 0.35, 0.65])
            for i in sorted(range(5), key=lambda i: sin(radians(at(i, k)))):
                if i == pick and k >= 5:
                    continue
                a = at(i, k)
                nametag(f, cx + 25 * spread[k] * cos(radians(a)), cy + 23 * spread[k] * sin(radians(a)) + 1, size[k], 9 * sin(k * 1.3 + i * 2) - 6, i)
        if k >= 5:  # 하나가 빛나며 앞으로 나온다
            z = (1.1, 1.35, 1.6, 1.7, 1.6, 1.2, 0.7)[k - 5]
            go = (0, 0.55, 1, 1, 1, 1, 1)[k - 5]
            a = at(pick, 5)
            x = cx + 25 * cos(radians(a)) * (1 - go)
            y = cy + 23 * sin(radians(a)) * (1 - go) + 4 * go - (0, 0, 0, 0, 0, 5, 11)[k - 5]
            if k < 11:
                r = (11, 22, 28, 29, 28, 19)[k - 5]
                rays = [(30 * j + 15 * (k % 2), r * (1 if j % 2 else 0.78)) for j in range(12)]
                fan(f, x, y, rays, 2.6 if k > 5 else 1.8, FIRE[3:], 0, 0.62 if k > 5 else 0.5)
                nametag(f, x, y, z, (-6, -4, 0, 2, 0, 0)[k - 5], pick, True, (1, 1, 1, 1, 1, 0.55)[k - 5])
            else:
                fan(f, x, y, [(b, 13 if b % 180 else 9) for b in (0, 90, 180, 270)], 3.0, FIRE[3:], 3)
    return fs


# ---------- 분가루 ----------

def puffpad(f: Fx, x: float, y: float, s: float, flat: float = 1) -> None:
    """리본 손잡이가 달린 분첩. 오른쪽으로 두드린다"""
    # 앞쪽은 보풀보풀한 솜, 뒤쪽은 비단 덮개다. 매끈하게 반씩 칠하면 알약으로 보인다
    k = Fx(f.w, f.h)
    fluff = [(x + (4.6 - 0.05 * a * a) * flat * s, y + a * 1.75 * s, 3.6 * s) for a in (-6, -4, -2, 0, 2, 4, 6)]
    puff(k, [(x + 0.5 * s, y + a * s, 5.2 * s * max(flat, 0.8)) for a in (-5, 0, 5)] + fluff, [P["ivory"][1], P["ivory"][2], P["ivory"][3], WHITE], 1739, 1)
    lay(f, k)
    k = Fx(f.w, f.h)
    u, v = (k.X - x) / s, (k.Y - y) / s
    cap = (np.hypot((u - 1) / (8 * flat), v / 9.6) < 1) & (u < 0)
    k.fill(cap, P["rose"][1])
    k.fill(cap & (u + v * 0.6 < 0.5), P["rose"][2])
    k.fill(cap & (np.hypot((u + 3.6 * flat) / 2.2, (v + 4) / 2.6) < 1), P["glow"][0])
    k.fill(cap & (u > -1.4), P["rose"][0])
    lay(f, k)
    k = Fx(f.w, f.h)
    knot = (x - 7.4 * flat * s, y)
    for side in (-1, 1):
        wing = shape(k, [knot, (knot[0] - 6.5 * s, y + side * 7.6 * s), (knot[0] - 7.5 * s, y + side * 1.6 * s)])
        k.fill(wing, P["red"][2] if side > 0 else P["red"][3])
    k.fill(np.hypot(k.X - knot[0], k.Y - y) < 2.1 * s, P["red"][1])
    lay(f, k)


def persimmonbit(f: Fx, x: float, y: float, s: float, deg: float) -> None:
    """쪼글쪼글한 곶감 부스러기"""
    k = Fx(f.w, f.h)
    pts = spin([(x + a * s, y + b * s) for a, b in ((-1.25, -0.1), (-0.3, -0.7), (0.5, -0.4), (1.2, -0.5), (0.8, 0.5), (0.1, 0.35), (-0.6, 0.75))], (x, y), deg)
    on = shape(k, pts)
    k.fill(on, P["fire"][1])
    k.fill(on & (k.X + k.Y < x + y + s * 0.5), P["fire"][2])
    k.fill(on & (k.X + k.Y < x + y - s * 0.7), P["fire"][3])
    lay(f, k, P["lacquer"][0])


def sugarpuff() -> list[Fx]:
    n = 12
    fs = frames(64, 56, n)
    cx, cy = 34, 27
    # (고리의 반지름, 덩이의 크기, 가운데가 가라앉은 정도)
    keys = {2: (7, 7.4, 0), 3: (13.5, 7.2, 0), 4: (17.5, 6.6, 0.5), 5: (19.5, 6.0, 1), 6: (20.5, 5.4, 2), 7: (21, 4.8, 4), 8: (21.5, 4.2, 7), 9: (22, 3.6, 10), 10: (22.4, 3.0, 14), 11: (22.6, 2.3, 17)}
    for k, f in enumerate(fs):
        # 섞여 튀는 주홍 부스러기. 줄을 맞추면 고리에 꿴 구슬로 보여 거리와 크기를 흩고 절반은 가루 뒤에 묻는다
        bits = []
        for i, (a, v, s) in enumerate(((-52, 0.95, 3.4), (-18, 1.12, 2.6), (22, 0.62, 3.6), (75, 1.0, 2.7), (118, 0.6, 3.0), (164, 1.08, 3.3), (200, 0.8, 2.5), (232, 1.12, 3.0))):
            t = k - 1
            if t < 1 or (k >= 9 and i % 2 == 0):
                continue
            go = 1 - 0.45**t
            x, y = cx + 26 * v * go * cos(radians(a)), cy + 20 * v * go * sin(radians(a)) + 0.36 * max(0, t - 2) ** 2
            s *= 1 if k < 8 else 0.86 if k < 10 else 0.7
            bits.append((i, min(max(x, 5), 59), min(max(y, 5), 51), s, 40 * i + 45 * k))
        for i, *b in bits:
            if i % 2:
                persimmonbit(f, *b)
        if k in keys:
            r, z, down = keys[k]
            m = 11
            ps = []
            g = np.random.default_rng(1741)
            for i in range(m):
                a = i * 360 / m + g.uniform(-8, 8)
                q, big = g.uniform(0.92, 1.08), g.uniform(0.78, 1.16)
                if k >= 7 and i % 3 == (k - 7) % 3 and k < 10 or k >= 8 and i % 2:  # 하나씩 걷혀 성기게 남는다
                    continue
                x = cx + r * 1.12 * q * cos(radians(a))
                y = cy + r * 0.92 * q * sin(radians(a)) + down * (0.6 + 0.4 * q)
                b = z * big
                x, y = min(max(x, b * 1.3 + 2), 62 - b * 1.3), min(max(y, b * 1.3 + 2), 53 - b * 1.2)
                if k >= 8 and abs(x - cx) < 13 and y < 36:  # 끝까지 얼굴에 붙어 있으면 수염으로 보인다
                    continue
                ps.append((x, y, b))
                if k >= 7:  # 가라앉는 가루는 옆으로 납작하게 퍼진다
                    ps += [(min(max(x + b * 1.2, 4), 60), min(y + b * 0.5, 53), b * 0.62), (min(max(x - b * 1.2, 4), 60), min(y + b * 0.4, 53), b * 0.55)]
            if k == 2:
                ps.append((cx, cy, 8))
            puff(f, ps, SUGAR, 1742, 2)
        if k in (2, 3, 4):  # 퍽 하고 뻗는 가루 줄기
            r = (25, 29, 30)[k - 2]
            fan(f, cx, cy, [(a + 8, r * (1 if i % 2 else 0.88)) for i, a in enumerate(range(0, 360, 30)) if abs(sin(radians(a + 8))) < 0.8 or r * abs(sin(radians(a + 8))) < 25], 2.4, SUGAR[1:], 0, 0.72)
        for i, *b in bits:
            if i % 2 == 0:
                persimmonbit(f, *b)
        if k == 0:
            for y0 in (13, 26, 39):
                swish(f, (3, y0), (13 if y0 == 26 else 17, y0), 1.6)
            puffpad(f, 25, 26, 0.95)
        elif k == 1:  # 두드리는 순간 납작해진다
            fan(f, cx + 5, cy, [(a, 20) for a in (-75, -45, -15, 15, 45, 75)], 3.4, SUGAR[1:], 0, 0.3)
            puffpad(f, cx - 1, cy, 1.02, 0.7)
        elif k in (2, 3, 4):
            puffpad(f, (24, 17, 12)[k - 2], (26, 23, 19)[k - 2], (0.9, 0.66, 0.4)[k - 2])
    return fs


# ---------- 달빛 발톱 ----------

def pineneedle(f: Fx, x: float, y: float, ln: float, deg: float, many: int = 2) -> None:
    """솔잎. 둘씩 묶인 바늘잎이거나, many가 크면 가지 끝의 한 다발이다"""
    root = polar(x, y, ln * 0.45, deg + 180)
    k = Fx(f.w, f.h)
    spread_ = 24 if many == 2 else 100  # 좁으면 대파로 보인다
    for i in range(many):
        a = deg - spread_ / 2 + spread_ * i / (many - 1)
        far = polar(*root, ln * (1.1 if many == 2 else 0.8 + 0.15 * (i % 2)), a)
        p = bez(root, polar(*root, ln * 0.55, a + (4 if i % 2 else -4)), far, 50)
        k.fill(tube(k, p, [0.72] * len(p)) > 0, PINE[1 + i % 2])
    k.fill(np.hypot(k.X - root[0], k.Y - root[1]) < 1.3, P["dirt"][2])
    lay(f, k, PINE[0])


def mooncleave() -> list[Fx]:
    n = 12
    fs = frames(104, 88, n)
    # 앞발 하나가 크게 휘두른 자국 셋: (시작, 휘는 점, 끝, 굵기)
    cuts = [((10, 27), (50, 34), (33, 83), 10), ((25, 11), (80, 24), (58, 84), 13), ((47, 5), (109, 20), (84, 80), 11)]
    # (그어진 앞 끝, 지워진 뒤 끝, 굵기). 셋이 조금씩 엇갈려 지난다
    grow = [(0.2, 0, 0.45), (0.62, 0, 0.8), (1, 0, 1), (1, 0, 1), (1, 0.0, 0.86), (1, 0.06, 0.68), (1, 0.18, 0.52), (1, 0.34, 0.4), (1, 0.52, 0.3), (1, 0.7, 0.22)]
    # 흩날리는 솔잎: (나오는 때, 자리, 빠르기, 길이, 각도, 도는 속도, 바늘 수)
    pines = [(2, 22, 20, -1.0, -1.2, 13, 20, 24, 2), (2, 72, 30, 2.2, -2.4, 14, -30, -20, 5), (2.6, 20, 46, -0.8, -2.0, 14, 70, 26, 5), (2, 88, 52, 0.6, -2.0, 13, 10, 30, 2),
             (3, 56, 62, 2.4, -2.2, 13, 120, -22, 2), (2.6, 66, 14, 3.0, -0.8, 13, 150, 22, 2)]
    for k, f in enumerate(fs):
        for i, (born, x, y, vx, vy, ln, a, sp, many) in enumerate(pines):  # 자국보다 먼저 찍어 달빛을 가리지 않는다
            t = k - born
            if t < 0 or (k > 9 and i in (0, 4)) or (k > 10 and i == 1):
                continue
            px, py = x + vx * t + 2 * sin(t * 1.1 + x), y + vy * t + 0.52 * t * t
            ln *= 1 if k < 10 else 0.8
            pineneedle(f, min(max(px, 10), 94), min(max(py, 10), 78), ln, a + sp * t, many)
        if k < len(grow):
            hi0, lo0, z = grow[k]
            for i, (a, m, b, w) in enumerate(cuts):
                lag = 0.12 * (i - 1) if k < 2 else 0
                lo, hi = max(0, lo0 + 0.04 * ((i * 2) % 3 - 1) * (lo0 > 0)), min(1, hi0 - lag)
                sickle(f, a, m, b, w * z, lo, hi, MOON, (0, 0.16, 0.34, 0.52, 0.68, 0.82) if k < 6 else (0, 0.2, 0.42, 0.62, 0.8, 0.95))
                if k < 2:  # 긋고 가는 발톱 끝의 빛
                    tip = bez(a, m, b, 101)[int(hi * 100)]
                    fan(f, *tip, [(d, 9 if k else 7) for d in (0, 90, 180, 270)], 2.2, MOON[3:], 2)
                if k == 2:  # 다 그은 순간 끝이 번쩍인다
                    q = (4, 7, 7)[i]
                    fan(f, b[0], min(b[1] - 3, 78), [(d, q) for d in (0, 90, 180, 270)], 2.2, MOON[3:], 2)
        if k in (3, 4, 5):  # 자국을 따라 스미는 가는 달빛 결
            for i, (a, m, b, _) in enumerate(cuts):
                off = 4 + 1.6 * (k - 3)
                p = bez((a[0] + off, a[1] - 1), (m[0] + off * 0.9, m[1] - off * 0.6), (b[0] + off, b[1]), 101)[25 + 8 * (k - 3) : 82]
                p = [q for q in p if q[0] < 100]
                if len(p) > 10:
                    f.put(tube(f, p, ws(len(p), spindle(1.5 - 0.2 * (k - 3), 0.5))), MOON[2:5], [0, 0.35, 0.65])
    return fs


# ---------- 산울림 ----------

INKED = [P["steel"][1], P["steel"][0], P["night"][1], P["night"][0]]


def ridge(x: np.ndarray, peaks: Sequence[tuple[float, float, float]], seed: int, rough: float) -> np.ndarray:
    """산등성이의 높이. (자리, 높이, 퍼진 폭)"""
    h = np.zeros(x.shape)
    for px, ph, w in peaks:
        q = np.clip(1 - np.abs(x - px) / w, 0, 1)
        h = np.maximum(h, ph * (0.55 * q + 0.45 * np.sin(pi / 2 * q) ** 1.6))  # 뾰족하면 송곳으로 보인다. 마루가 둥글어야 우리 산이다
    return h + (rough * (n2(seed, x / 5, x * 0) - 0.5) + rough * 0.6 * (n2(seed + 1, x / 2.2, x * 0) - 0.5)) * np.clip(h / 12, 0, 1)


def inkmountain(f: Fx, gy: float, peaks: Sequence[tuple[float, float, float]], seed: int, rise: float, deep: float, k: int, gone: float = 0, rough: float = 5, snow: float = 0) -> None:
    """먹으로 그린 산. 등성이가 가장 짙고 아래로 갈수록 안개에 묻혀 비므로 맞는 몸이 비친다"""
    x = f.X[0]
    # 양 끝에서 산자락이 땅으로 내려앉아야 칸의 가장자리에서 벼랑처럼 잘려 보이지 않는다
    skirt = np.sin(pi / 2 * np.clip(np.minimum(x - 1, f.w - 2 - x) / 21, 0, 1)) ** 0.9
    h = ridge(x, peaks, seed, rough) * rise * skirt
    d = f.Y - (gy - h)[None, :]
    slope = np.gradient(ridge(x, peaks, seed, 0) * skirt)[None, :]
    mist = n2(seed + 3, f.X / 15 + k * 0.12, f.Y / 2.3)  # 가로로 길게 흐르는 안개
    # 가운데 몸이 서는 자리에는 안개가 짙다
    veil = np.exp(-(((f.X - f.w / 2) / 17) ** 2 + ((f.Y - gy + 24) / 25) ** 2) * 1.2)
    wash = 1 - d / deep + 0.55 * (mist - 0.5) - 1.15 * veil * (d > 3)
    grain = n2(seed + 4, (f.X - np.sign(slope) * d * 0.7) / 3.2, d / 9)  # 비탈을 따라 내려긋는 붓결
    on = (d >= 0) & (h[None, :] > 1.5) & (wash > 0.12 + gone * 0.9) & (f.X > 1) & (f.X < f.w - 2) & (f.Y <= gy)
    tone = wash + 0.3 * (grain - 0.5) - 0.2 * (slope > 0.05)
    k_ = Fx(f.w, f.h)
    for c, t in zip(INKED, (-9, 0.4, 0.6, 0.8)):
        k_.fill(on & (tone > t), c)
    k_.clean(round(7 + 20 * gone**4))  # 다 걷힐 때는 긴 등성이만 남긴다. 토막이 많으면 점을 흩뿌린 것으로 보인다
    keep = k_.a[..., 3] > 0
    line = keep & (d < np.maximum(1.2, 1.05 * np.abs(np.gradient(h)))[None, :])  # 가파른 비탈에서 선이 점으로 끊기지 않게
    k_.fill(line, P["steel"][2])
    if snow:  # 봉우리의 눈
        cap = keep & (d < snow * (0.5 + n2(seed + 6, f.X / 3.4, f.X * 0)) * np.clip((h[None, :] - 0.66 * h.max()) / (0.34 * h.max()), 0, 1))
        k_.fill(cap, P["steel"][3])
        k_.fill(cap & (slope > 0), P["steel"][4])
        k_.fill(cap & (d < 2.4), WHITE)
    over(f, k_)


def ridgepine(f: Fx, x: float, y: float, s: float) -> None:
    """등성이에 선 소나무 그림자"""
    k = Fx(f.w, f.h)
    p = dense([(x, y), (x + s * 0.1, y - s)])
    k.fill(tube(k, p, [0.8] * len(p)) > 0, INKED[3])
    for q, w in ((0.42, 0.52), (0.72, 0.42), (1.02, 0.26)):
        k.fill(np.hypot((k.X - x - s * 0.06) / (s * w), (k.Y - y + s * q) / (s * 0.17)) < 1, INKED[3])
    f.a[k.a[..., 3] > 0] = k.a[k.a[..., 3] > 0]


def mountainroar() -> list[Fx]:
    n = 12
    fs = frames(120, 96, n)
    gy = 93
    cx, cy = 60, 58
    far = [(60, 84, 50), (39, 66, 40), (82, 69, 42)]
    mid = [(25, 53, 34), (96, 57, 34)]
    low = [(17, 29, 32), (103, 27, 34), (38, 15, 24), (83, 14, 26)]
    up = lambda k, at: float(np.interp(k, [at, at + 1, at + 2, at + 3], [0, 0.6, 1.04, 1]))  # noqa: E731
    rings = {4: ((14, 3.4),), 5: ((26, 3.4),), 6: ((38, 3.0), (15, 3.0)), 7: ((48, 2.4), (27, 2.8)), 8: ((39, 2.4), (15, 2.4)), 9: ((49, 1.9), (28, 2.2)), 10: ((41, 1.8),), 11: ((49, 1.5),)}
    for k, f in enumerate(fs):
        gone = max(0, k - 7) / 4
        sink = 1 - 0.12 * gone
        for peaks, seed, at, deep, rough, snow, late in ((far, 1761, 1, 33, 6, 9, 0.0), (mid, 1771, 0, 25, 5, 5, 0.12), (low, 1781, -1, 18, 4, 0, 0.2)):
            r = up(k, at)
            if r > 0.05:
                inkmountain(f, gy, peaks, seed, r * sink, deep * (0.7 + 0.3 * r) * (1 - 0.45 * gone), k, min(0.85, gone * 0.8 + late * (gone > 0)), rough, snow)
                if peaks is low and k < 9:
                    line = ridge(np.array([18.0, 28.0, 102.0, 92.0]), low, seed, 4) * r * sink * 0.96
                    for x, h, s in zip((18, 28, 102, 92), line, (13, 10, 14, 9)):
                        ridgepine(f, x, gy - h + 1, s * r)
        for r, w in rings.get(k, ()):
            if r > 44:  # 멀리 나간 고리는 붓끝처럼 가늘어지는 토막으로 흩어진다
                cut = 44 if k < 11 else 30
                for a in range(10, 370, 60):
                    p = [(cx + r * 1.14 * cos(radians(b)), cy + r * 0.7 * sin(radians(b))) for b in np.linspace(a, a + cut, 90)]
                    f.put(tube(f, p, ws(90, spindle(w * 1.25, 0.5))), HOWL, [0, 0.2, 0.42, 0.64])
            else:
                loop(f, cx, cy, r * 1.14, r * 0.8, w, HOWL, [0, 0.2, 0.42, 0.64])
        if k == 3:  # 울음이 터지는 순간
            fan(f, cx, cy, [(a, 25 if i % 2 else 17) for i, a in enumerate(range(0, 360, 30))], 3.2, HOWL, 6)
    return fs


EFFECTS: list[tuple[str, Callable[[], list[Fx]], int, tuple[int, int]]] = [
    ("creasedart", creasedart, 13, (72, 40)), ("wishcranes", wishcranes, 12, (112, 96)), ("ddakjislam", ddakjislam, 14, (72, 56)), ("foldhop", foldhop, 13, (72, 64)),
    ("cupcall", cupcall, 13, (88, 40)), ("paperroar", paperroar, 13, (96, 80)), ("paperpaw", paperpaw, 14, (88, 72)), ("crumple", crumple, 13, (72, 64)),
    ("potswing", potswing, 14, (72, 64)), ("trapsnap", trapsnap, 14, (64, 56)), ("nametags", nametags, 13, (72, 72)), ("sugarpuff", sugarpuff, 14, (64, 56)),
    ("mooncleave", mooncleave, 14, (104, 88)), ("mountainroar", mountainroar, 12, (120, 96)),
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
    save(im, "fx12.png", meta)
    print(f"fx12.png {im.width}x{im.height}, 효과 {len(meta)}개")


if __name__ == "__main__":
    main()
