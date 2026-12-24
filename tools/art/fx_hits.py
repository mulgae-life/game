"""기본 공격의 효과 → public/assets/fx4.png, sheets/fx4.json

- 형식과 화판은 fx.py와 같다. 효과 하나가 가로 띠 하나.
- 가장 자주 보는 그림이라 짧다. 첫 장부터 맞고, 셋째 장부터 빠르게 걷힌다.
- 왼쪽에서 오른쪽으로 때린다. 적이 때릴 때는 게임이 뒤집는다.
"""
from __future__ import annotations

import sys
from math import cos, pi, sin
from pathlib import Path
from typing import Callable, Sequence

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fx import BLADE, GOLD, P, WHITE, Fx, Pt, bez, polar, spindle, ws  # noqa: E402
from fx_heroes import T5, T6, billow, check, dots, line, poly, rim, tear, tube  # noqa: E402
from pix import save  # noqa: E402

NICK = [P["teal"][0], P["teal"][1], P["teal"][2], P["teal"][3], WHITE]
STEEL = [P["steel"][0], *BLADE]
SPARK = [P["fire"][2], P["fire"][3], P["fire"][4], WHITE]
CRASH = [P["fire"][1], P["fire"][2], P["fire"][3], P["fire"][4], WHITE]
DIRT = [P["rock"][3], P["rock"][5], P["ivory"][2], P["ivory"][3]]


# ---------- 전사: 큰 칼 ----------

def sweep(f: Fx, path: Sequence[Pt], t0: float, t1: float, w: float, peak: float, lims: Sequence[float],
          tails: Sequence[tuple[float, float, float, float]] = ()) -> None:
    """칼이 지나간 넓은 획. 바깥 날은 매끈하고 안쪽에는 뾰족한 가닥이 층층이 따라붙는다. tails = (날에서 떨어진 거리, 시작, 끝, 굵기)"""
    p = np.array(path)
    d = np.gradient(p, axis=0)
    d /= np.hypot(d[:, 0], d[:, 1])[:, None]
    # 진행 방향의 오른쪽이 안쪽이다
    nx, ny = -d[:, 1], d[:, 0]
    n = len(p) - 1
    for off, a, b, tw in tails:
        q = slice(int(a * n), int(b * n) + 1)
        # 가닥은 머리 쪽으로 갈수록 몸통에 모여든다
        o = off * (1 - 0.42 * np.linspace(0, 1, len(p[q])) ** 2)
        pts = list(zip(p[q, 0] + nx[q] * o, p[q, 1] + ny[q] * o))
        f.put(tube(f, pts, ws(len(pts), spindle(tw, 0.72))), STEEL[:5], [0, 0.2, 0.42, 0.62, 0.8])
    i = np.argmin((f.X[..., None] - p[:, 0]) ** 2 + (f.Y[..., None] - p[:, 1]) ** 2, axis=-1)
    side = (f.X - p[i, 0]) * nx[i] + (f.Y - p[i, 1]) * ny[i]
    t = (i / n - t0) / (t1 - t0)
    body = np.where(t < peak, np.clip(t / peak, 0, 1) ** 1.05, np.clip((1 - t) / (1 - peak), 0, 1) ** 0.55)
    u = np.where(side < 0, -side / np.maximum(w * body * 0.16, 0.01), side / np.maximum(w * body, 0.01))
    for c, lim in zip(STEEL, lims):
        f.fill((t > 0) & (t < 1) & (u <= lim), c)
    f.clean(5)


def embers(f: Fx, x: float, y: float, k: float, throws: Sequence[tuple[float, float, int]], ramp: Sequence[str], drop: float = 1.1) -> None:
    """맞은 자리에서 튀는 불티. 갓 튄 것은 꼬리를 끌고, 식으면 점이 된다. throws = (각도, 빠르기, 크기)"""
    for d, v, s in throws:
        at = lambda q, d=d, v=v: (polar(x, y, v * (1 - 0.62**q) / 0.38, d)[0], polar(x, y, v * (1 - 0.62**q) / 0.38, d)[1] + drop * q * q)  # noqa: E731
        if k < 2.5 and s > 1:
            f.put(line(f, [at(max(0.2, k - 0.9)), at(k)], lambda t, s=s: 0.5 + s * 0.42 * t), ramp, T5[: len(ramp)])
        else:
            f.spark(min(at(k)[0], f.w - 3), min(at(k)[1], f.h - 3), 3 if s > 2 and k < 4 else 2 if s > 2 or k < 4 else 1, ramp)


def cut() -> list[Fx]:
    fs = [Fx(80, 72) for _ in range(6)]
    path = bez((5, 7), (49, 9), (65, 60), 260)
    sweep(fs[0], path, 0, 0.74, 14.5, 0.84, (1, 0.9, 0.77, 0.62, 0.48, 0.34), [(16.5, 0.34, 0.66, 2.4), (12, 0.1, 0.7, 3.4)])
    sweep(fs[1], path, 0.01, 1, 19, 0.72, (1, 0.94, 0.87, 0.78, 0.68, 0.57), [(21, 0.5, 0.84, 2.4), (15.5, 0.16, 0.93, 4.4)])
    sweep(fs[2], path, 0.18, 1, 11, 0.74, (1, 0.9, 0.76, 0.6, 0.46, 0.32), [(18.5, 0.6, 0.86, 1.7), (12.5, 0.34, 0.95, 2.8)])
    sweep(fs[3], path, 0.42, 1, 5.5, 0.7, (1, 0.86, 0.7, 0.52, 0.3, 0), [(10, 0.54, 0.92, 1.9)])
    for off, t0, t1, w in ((0, 0.62, 0.78, 1.5), (0, 0.82, 0.98, 1.8), (8, 0.7, 0.88, 1.3)):
        sweep(fs[4], path, 0, 1, 0, 0.5, (), [(off, t0, t1, w)])
    HX, HY = 63.0, 54.0
    fs[1].put(np.maximum.reduce([line(fs[1], [(HX, HY), polar(HX, HY, r, d)], lambda t: 4 * (1 - t) ** 0.8) for d, r in ((-48, 16), (-8, 14), (40, 15), (88, 14), (136, 17), (-88, 10))]), SPARK, [0, 0.2, 0.36, 0.5])
    # (각도, 빠르기, 크기)
    throws = [(-78, 12, 3), (-36, 4.2, 3), (24, 2.6, 2), (138, 10, 3), (166, 15, 3), (194, 11, 2), (-112, 9, 2), (152, 5, 2), (-92, 5, 2)]
    for k in range(2, 6):
        embers(fs[k], HX, HY - 2, k - 0.2, throws, SPARK if k < 4 else GOLD[1:5], 0.3)
    return fs


# ---------- 도적: 비수 ----------

def nick() -> list[Fx]:
    fs = [Fx(56, 48) for _ in range(5)]
    A, B, C = (1.0, 43.0), (30.0, 25.0), (47.0, 9.0)
    path = bez(A, B, C, 200)

    def scratch(f: Fx, t0: float, t1: float, w: float, peak: float) -> None:
        f.put(line(f, path[int(t0 * 199) : int(t1 * 199) + 1], spindle(w, peak)), NICK, [0, 0.2, 0.36, 0.52, 0.66])

    def star(f: Fx, r: float, w: float) -> None:
        v = np.maximum.reduce([line(f, [C, polar(*C, r, d)], lambda t: w * (1 - t) ** 0.8) for d in range(0, 360, 90)])
        f.put(v, NICK[1:], [0, 0.25, 0.45, 0.62])

    scratch(fs[0], 0, 0.84, 2.8, 0.86)
    scratch(fs[1], 0, 1, 3.2, 0.72)
    star(fs[1], 7.4, 2.8)
    scratch(fs[2], 0.3, 1, 2.2, 0.75)
    star(fs[2], 5.4, 2.2)
    for t0, t1 in ((0.36, 0.56), (0.64, 0.9)):
        scratch(fs[3], t0, t1, 1.6, 0.6)
    star(fs[3], 3.4, 1.7)
    fs[4].spark(*C, 3, NICK)
    dots(fs[4], [(41, 17, 2), (29, 26, 1)], NICK[:4])
    return fs


# ---------- 도사: 부적 ----------

def scrap(f: Fx, x: float, y: float, r: float, turn: float, marked: bool) -> None:
    """찢긴 부적 조각"""
    pts = [polar(x, y, r * q, turn + a) for a, q in ((20, 1.0), (105, 0.62), (200, 1.0), (285, 0.7))]
    on = poly(f, pts)
    f.fill(rim(on), P["brass"][0])
    f.fill(on, P["brass"][3])
    f.fill(on & ((f.X - x) + (f.Y - y) < -r * 0.2), P["paper"][3])
    if marked:
        f.fill(on & (line(f, [polar(x, y, r, turn + 60), polar(x, y, r, turn + 240)], 0.9) > 0), P["red"][2])


def amulet() -> list[Fx]:
    fs = [Fx(48, 64) for _ in range(7)]
    CX, CY = 23.5, 31.5
    w, h = 8.5, 19.0
    # 글자가 아닌 붓놀림: 머리 점, 가로 한 획, 길게 꺾여 내려가는 꼬리
    strokes = [[(-1, -15), (1.5, -13)], [(-5, -8), (5, -9.5)], [(1, -9), (-4.5, -1), (4.5, 1.5), (-4.5, 8.5), (4, 13)]]

    def slip(f: Fx, lean: float, glow: bool) -> None:
        def q(x: float, y: float) -> Pt:
            return CX + x - lean * y / h, CY + y + lean * 0.5 * x / w

        on = poly(f, [q(-w, -h), q(w, -h), q(w, h), q(-w, h)])
        f.fill(rim(on), P["fire"][3] if glow else P["brass"][0])
        f.fill(on, P["fire"][4] if glow else P["brass"][3])
        if not glow:
            f.fill(on & (f.X - CX + lean * (f.Y - CY) / h > w - 3), P["brass"][2])
            f.fill(on & (f.X - CX + lean * (f.Y - CY) / h < -w + 2.2), P["paper"][3])
        for st in strokes:
            pts = [q(*p) for p in st]
            if glow:
                f.put(line(f, pts, 2.5), [P["red"][1], P["red"][2], P["red"][3], P["fire"][4]], [0, 0.24, 0.5, 0.68])
            else:
                f.put(line(f, pts, 1.45), [P["red"][1]], [0])

    # 찰싹 붙는 순간의 충격이 종이 둘레로 비어져 나온다
    rays = [(-38, 22), (0, 19), (38, 22), (142, 22), (180, 19), (218, 22), (-90, 29), (90, 29), (-66, 27), (246, 27), (66, 27), (114, 27)]
    f = fs[0]
    f.put(np.maximum.reduce([line(f, [polar(CX, CY, r * 0.45, d), polar(CX, CY, r, d)], spindle(2.8, 0.4)) for d, r in rays]), GOLD[1:], T5)
    slip(f, 2.2, False)
    f = fs[1]
    f.put(np.maximum.reduce([line(f, [(CX, CY), polar(CX, CY, r + 1.5, d + 9)], lambda t: 7 * (1 - t) ** 0.7) for d, r in rays]), GOLD[1:], [0, 0.12, 0.24, 0.4, 0.6])
    slip(f, 0, True)
    def halo(f: Fx, r: float, wd: float, ramp: Sequence[str]) -> None:
        """터져 나가는 고리. 굵기가 고르지 않아 테두리가 아니라 터진 빛으로 보인다"""
        arc = np.linspace(0, 2 * pi, 260)
        pts = [(CX + r * cos(a), CY + r * 1.25 * sin(a)) for a in arc]
        f.put(tube(f, pts, [wd * (0.66 + 0.34 * cos(a * 3 + 0.8)) for a in arc]), ramp, T6[: len(ramp)])

    halo(fs[2], 15, 5.6, GOLD)
    fs[2].put(np.maximum.reduce([line(fs[2], [(CX, CY), polar(CX, CY, r, d)], lambda t: 8.5 * (1 - t) ** 0.8) for d, r in ((0, 22), (180, 22), (90, 29), (270, 29), (45, 12), (135, 12), (225, 12), (315, 12))]), GOLD[1:], [0, 0.1, 0.22, 0.34, 0.48])
    halo(fs[3], 19.5, 5.2, GOLD)
    halo(fs[4], 21, 3.4, GOLD)
    halo(fs[5], 21.5, 2, GOLD[1:4])
    tear(fs[4], 21, 8, 0.38, 6)
    tear(fs[5], 23, 6, 0.58, 4)
    # 조각: (각도, 다다르는 거리, 크기, 도는 빠르기, 장마다 휘는 각도). 뒤의 둘은 한 장 늦게 보인다
    bits = [(-52, 21, 6.2, 40, -7), (52, 17, 5.8, -50, -9), (128, 20, 6.2, 45, -6), (232, 16, 5.8, -40, -9), (4, 15, 4.6, 50, -8), (184, 12, 4.2, -55, -10)]
    for k, (reach, size) in {2: (0.66, 1.0), 3: (0.74, 0.95), 4: (0.92, 0.85), 5: (1.02, 0.7), 6: (1.08, 0.5)}.items():
        for i, (d, r, s, v, bend) in enumerate(bits):
            if (k == 2 and i > 3) or (k == 6 and i % 2):
                continue
            x, y = polar(CX, CY, r * reach, d + bend * (k - 2), 1.12)
            scrap(fs[k], x, min(y + (k - 2) ** 2 * 0.6, 58), s * size, d + v * k, i % 2 == 0 and k < 5)
    dots(fs[6], [(9, 22, 1), (14, 50, 2), (37, 17, 1), (39, 44, 2), (25, 58, 1), (22, 10, 1)], GOLD[1:4])
    return fs


# ---------- 둔기 ----------

def bash() -> list[Fx]:
    fs = [Fx(72, 64) for _ in range(6)]
    CX, CY = 35.5, 31.0
    # (각도, 길이). 길고 짧은 뿔이 고르지 않게 번갈아 난다
    horns = [(-6, 1.0), (31, 0.74), (62, 0.94), (106, 0.72), (143, 0.96), (183, 0.8), (219, 1.0), (259, 0.76), (297, 1.0), (329, 0.7)]

    def burst(f: Fx, R: float, r: float, ramp: Sequence[str], ks: Sequence[float]) -> np.ndarray:
        """곧은 변으로 이어진 뿔 별. 가장 안쪽 덩이를 돌려준다"""
        on = np.zeros(f.X.shape, bool)
        for c, q in zip(ramp, ks):
            pts = []
            for (a, ln), (b, _) in zip(horns, horns[1:] + [(horns[0][0] + 360, 0)]):
                pts += [polar(CX, CY, R * ln * q, a, 0.88), polar(CX, CY, r * q**0.7, (a + b) / 2, 0.88)]
            on = poly(f, pts)
            f.fill(on, c)
        return on

    def ticks(f: Fx, r0: float, r1: float, w: float, ramp: Sequence[str]) -> None:
        """뿔 사이로 뻗는 짧은 선. 바깥 끝이 굵어 튕겨 나가는 힘이 보인다"""
        for (a, _), (b, _) in zip(horns, horns[1:] + [(horns[0][0] + 360, 0)]):
            m = (a + b) / 2
            f.put(line(f, [polar(CX, CY, r0, m, 0.86), polar(CX, CY, r1, m, 0.86)], spindle(w, 0.6)), ramp, T5[: len(ramp)])

    burst(fs[0], 30, 14, CRASH, (1, 0.86, 0.7, 0.55, 0.42))
    ticks(fs[1], 21, 34.5, 2.6, CRASH[1:])
    burst(fs[1], 34, 16, CRASH, (1, 0.9, 0.77, 0.64, 0.5))
    # 가운데가 걷히고 뿔만 모난 조각으로 튕겨 나간다
    for k, r0, r1, wide in ((2, 13, 35, 7.5), (3, 25, 36, 4)):
        for a, ln in horns:
            for c, q in zip(CRASH[: 5 if k == 2 else 4], (1, 0.74, 0.5, 0.28, 0.12)):
                tip, back = r0 + (r1 * ln - r0) * (0.4 + 0.6 * q), r0 + (r1 - r0) * 0.3 * (1 - q)
                if tip > back:
                    m = back + (tip - back) * 0.34
                    b = np.degrees(wide * q / m) / 2
                    fs[k].fill(poly(fs[k], [polar(CX, CY, r, a + e, 0.88) for r, e in ((tip, 0), (m, b), (back, 0), (m, -b))]), c)
    fs[3].clean(4)
    # 먼지 덩이: (x, y, 반지름)이 양옆 아래로 밀려나며 삭는다
    for k, ps in {2: ((21, 50, 7), (50, 50, 7.5), (30, 54, 5), (41, 54, 5)), 3: ((13, 48, 7), (20, 52, 6), (58, 47, 7.5), (50, 52, 6)), 4: ((10, 46, 5), (18, 51, 4.5), (61, 45, 5.4), (53, 51, 4.4)), 5: ((8, 43, 2.6), (16, 49, 2.2), (63, 42, 3), (55, 49, 2.2))}.items():
        billow(fs[k], ps, DIRT, 31, 1.2, 3)
    return fs


# ---------- 내보내기 ----------

EFFECTS: list[tuple[str, Callable[[], list[Fx]], int]] = [("cut", cut, 16), ("nick", nick, 18), ("amulet", amulet, 14), ("bash", bash, 15)]


def build() -> tuple[Image.Image, dict[str, dict[str, int]], dict[str, list[int]]]:
    rows, meta, lost, y = [], {}, {}, 0
    for name, fn, fps in EFFECTS:
        frames = [f.out() for f in fn()]
        w, h = frames[0][0].size
        assert 5 <= len(frames) <= 7, f"프레임 수: {name} {len(frames)}"
        strip = Image.new("RGBA", (w * len(frames), h), (0, 0, 0, 0))
        for i, (im, _) in enumerate(frames):
            assert im.size == (w, h) and im.getbbox(), f"빈 프레임이거나 크기가 다름: {name} {i}"
            strip.paste(im, (i * w, 0))
        rows.append(strip)
        meta[name] = {"x": 0, "y": y, "w": w, "h": h, "frames": len(frames), "fps": fps}
        lost[name] = [n for _, n in frames]
        y += h
    im = Image.new("RGBA", (max(r.width for r in rows), y), (0, 0, 0, 0))
    for r, m in zip(rows, meta.values()):
        im.paste(r, (0, m["y"]))
    return im, meta, lost


def main() -> None:
    im, meta, lost = build()
    check(im, meta, lost)
    save(im, "fx4.png", meta)
    print(f"fx4.png {im.width}x{im.height}, 효과 {len(meta)}개")


if __name__ == "__main__":
    main()
