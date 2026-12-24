"""전투의 고비에 쓰는 효과 → public/assets/fx5.png, sheets/fx5.json

- 형식과 화판은 fx.py와 같다. 효과 하나가 가로 띠 하나.
- gather는 게임이 직업 빛깔을 입히므로 흰색과 밝은 색을 넉넉히 둔다.
- burst는 게임에서 가장 큰 효과다. 아래쪽은 땅에 눌려 납작하다.
"""
from __future__ import annotations

import sys
from math import cos, radians, sin
from pathlib import Path
from typing import Callable, Sequence

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fx import GOLD, P, WHITE, Fx, Pt, flames, noise, polar  # noqa: E402
from fx_heroes import NONE, bolt, line, poly, rim, tear, tube, zigzag  # noqa: E402
from pix import off_palette, save  # noqa: E402

LIGHT = [P["brass"][1], P["brass"][2], P["brass"][3], P["fire"][4], WHITE]
SHARD = [P["red"][0], P["red"][1], P["red"][2], P["red"][3], P["fire"][4], WHITE]


# ---------- 기운 모으기 ----------

def gather() -> list[Fx]:
    fs = [Fx(96, 96) for _ in range(7)]
    C = 47.5
    th = [0, 0.16, 0.32, 0.46, 0.6]
    def ray(f: Fx, deg: float, r0: float, r1: float, w: float) -> None:
        """머리(r0)가 안쪽을 보고 꼬리(r1)가 바깥으로 휘어 끌리는 빛줄기"""
        pts = [polar(C, C, r, deg - (46 - r) * 0.8) for r in np.linspace(r1, r0, 50)]
        shape = lambda t: w * min(t**0.9, (1 - t) * 4 + 0.3)  # noqa: E731
        # 고리와 엉겨 가시처럼 보이지 않게 둘레를 한 칸 비운다
        f.cut(line(f, pts, lambda t: shape(t) + 1.7) > 0)
        f.put(line(f, pts, shape), LIGHT, th)

    for k in range(6):
        f = fs[k]
        R, w = ((42, 3.4), (37, 3.8), (31, 4.2), (24.5, 4.6), (18, 4.8), (11.5, 5))[k]
        # 줄어드는 고리. 굵은 데가 셋이라 도는 힘이 보인다
        n = 420
        turn = k * 34
        pts = [polar(C, C, R, a) for a in np.linspace(0, 360, n)]
        f.put(tube(f, pts, [w * (0.62 + 0.38 * cos(radians((a - turn) * 3))) for a in np.linspace(0, 360, n)]), LIGHT, th)
        # 처음 두 장은 긴 빛줄기가 고리를 가르며 앞서 든다. 몸이 가려지기 전에 사라진다
        if k < 2:
            r0, r1, m = ((29, 46.5, 12), (23, 43, 12))[k]
            for i in range(m):
                q = i * 5 % 3
                ray(f, i * 360 / m + k * 7, r0 + q * 2.5, r1 - (i * 7 % 4), 4.6 if i % 2 else 3.6)
        # 그 뒤로는 고리를 쫓아 바깥에서 들어온다
        else:
            near = R + w + 3.5
            for i in range(20):
                r0 = near + (i * 7 % 10) * min(1.5, (39 - near) / 9)
                r1 = min(46.5, r0 + 12 + k)
                if r1 - r0 > 7:
                    ray(f, i * 18 + (i * 7) % 5 + k * 6, r0, r1, 4.2 if i % 2 else 3.3)
    f = fs[6]
    f.put(flames(f, C, C, [(d, 27 if d % 90 == 0 else 15, 5.4) for d in range(0, 360, 45)], 0, 12), LIGHT, [0, 0.1, 0.2, 0.3, 0.42])
    for d in range(22, 360, 90):
        f.spark(*polar(C, C, 22, d), 3, LIGHT)
    return fs


# ---------- 깨뜨리기 ----------

def pane(f: Fx, pts: Sequence[Pt], edge: str, glint: bool = True) -> None:
    """각진 조각 한 장. 한 점에서 면을 나눠 왼쪽 위를 보는 면만 밝힌다"""
    x, y = (float(v) for v in np.mean(pts, axis=0))
    m = len(pts)
    for i in range(m):
        a, b = pts[i], pts[(i + 1) % m]
        nx, ny = (a[0] + b[0]) / 2 - x, (a[1] + b[1]) / 2 - y
        lit = -(nx * 0.6 + ny * 0.8) / max(1e-6, float(np.hypot(nx, ny)))
        f.fill(poly(f, [a, b, (x, y)]), SHARD[1 + int(np.clip((lit + 1) * 1.5, 0, 2))])
    on = poly(f, pts)
    skin = on & rim(~on)
    s = (f.X - x) * 0.6 + (f.Y - y) * 0.8
    f.fill(skin, SHARD[0])
    f.fill(skin & (s < 0), edge)
    if glint:
        # 유리처럼 비스듬히 스치는 빛
        size = float(np.ptp([p[0] for p in pts]) + np.ptp([p[1] for p in pts])) / 2
        u = (f.X - x) + (f.Y - y) * 0.6 + size * 0.16
        f.fill(on & ~skin & (np.abs(u) < max(0.6, size * 0.03)), SHARD[4])


def shatter() -> list[Fx]:
    fs = [Fx(112, 112) for _ in range(8)]
    C, R0, R1 = 55.5, 27.5, 47.0
    cuts = [-34, 14, 52, 103, 146, 193, 232, 284]
    side = [1, -1, 1, 1, -1, 1, -1, 1]
    # 금마다 안쪽에서 바깥으로 한 번 꺾이는 길
    seams = [[polar(C, C, R0, a), polar(C, C, 35, a + 7 * s), polar(C, C, 39, a - 5 * s), polar(C, C, R1, a + 3 * s)] for a, s in zip(cuts, side)]
    ends = [*cuts[1:], cuts[0] + 360]
    whole = [[*seams[i], polar(C, C, R1 + 1.5, a0 + (a1 - a0) * 0.36), polar(C, C, R1 + 1.5, a0 + (a1 - a0) * 0.7), *seams[(i + 1) % 8][::-1]]
             for i, (a0, a1) in enumerate(zip(cuts, ends))]

    def moved(pts: Sequence[Pt], push: float, size: float, turn: float, limit: float = 54) -> list[Pt]:
        x, y = np.mean(pts, axis=0)
        c, s = cos(radians(turn)), sin(radians(turn))
        rel = [((px - x) * size, (py - y) * size) for px, py in pts]
        rel = [(p * c - q * s, p * s + q * c) for p, q in rel]
        d = float(np.hypot(x - C, y - C))
        ux, uy = (x - C) / d, (y - C) / d
        go = min(d + push, limit - max(p * ux + q * uy for p, q in rel))
        X, Y = C + ux * go, C + uy * go
        return [(min(max(X + p, 1), 110), min(max(Y + q, 1), 110)) for p, q in rel]

    f = fs[0]
    for i, pts in enumerate(whole):
        pane(f, pts, SHARD[4])
    pale = [P["fire"][2], P["fire"][3], P["fire"][4], WHITE]
    for i, p in enumerate(seams):
        bolt(f, [polar(C, C, R0 - 6, cuts[i] - 5 * side[i]), *p, polar(C, C, R1 + 7, cuts[i] - 5 * side[i])], lambda t: 3.6 - 3.2 * abs(t - 0.5), pale, (1, 0.84, 0.7, 0.54))
        # 옆으로 번지는 실금
        mid = polar(C, C, 38, cuts[i] + (ends[i] - cuts[i]) * 0.5)
        f.put(line(f, zigzag(p[1 + i % 2], mid, 3, 2.5, 830 + i), lambda t: 1.5 * (1 - t) + 0.5), pale[2:], [0, 0.4])
    # 갈라지는 틈으로 새어 나오는 빛
    for i, a in enumerate(cuts):
        fs[1].put(line(fs[1], [polar(C, C, 24, a), polar(C, C, 54, a)], lambda t: 3 * (1 - abs(t - 0.45) / 0.55) ** 0.8), pale, [0, 0.2, 0.4, 0.6])
    for i, pts in enumerate(whole):
        pane(fs[1], moved(pts, 5, 0.9, 7 * side[i]), WHITE)
    # 큰 조각이 다시 뾰족한 조각 둘로 갈라진다
    halves = [h for p in whole for h in ([p[0], p[3], p[5]], [p[0], p[5], p[6], p[9]])]
    for k, (size, turn, push) in enumerate(((0.8, 22, 9), (0.66, 52, 14), (0.51, 86, 18), (0.36, 118, 22), (0.22, 148, 25)), 2):
        for j, h in enumerate(halves):
            pane(fs[k], moved(h, push - (j * 5 % 4) * (k - 1), size * (1 if j % 3 else 0.84), turn * (1 if j % 4 in (0, 3) else -1)), WHITE if k == 2 else SHARD[4], k < 5)
    # 금 간 자리에서 튀는 부스러기. 바깥으로 갈수록 느려진다
    for k in range(2, 8):
        for i in range(16):
            r = (0, 0, 33, 38, 43, 47, 50, 52)[k] - (i * 7) % 11
            fs[k].spark(*polar(C, C, r, i * 22.5 + 8 + k * 2), (0, 2, 3, 3, 2, 2, 2, 2)[k] if i % 2 else (0, 3, 2, 2, 2, 1, 2, 1)[k], SHARD[1:] if i % 3 else pale)
    return fs


# ---------- 주인이 쓰러지는 순간 ----------

def burst() -> list[Fx]:
    fs = [Fx(192, 176) for _ in range(12)]
    CX, CY, GROUND = 95.5, 92.0, 171.0
    glow = [P["lacquer"][0], P["fire"][0], P["fire"][1], P["fire"][2], P["fire"][3], P["fire"][4], WHITE]
    base = Fx(192, 176)
    dx, dy = base.X - CX, base.Y - CY
    # 위쪽은 둥글고 아래쪽은 땅에 눌린다
    sq = np.where(dy > 0, dy * 1.17, dy * 1.05)
    rr = np.hypot(dx, sq)
    ang = np.degrees(np.arctan2(sq, dx)) % 360

    def spiky(seed: int, n: int, amp: float, sharp: float = 1.4) -> np.ndarray:
        """각도마다 바깥 선이 드나드는 정도(-amp~0). 불꽃 혀처럼 끝이 뾰족하다"""
        g = np.random.default_rng(seed)
        res = np.full(rr.shape, -amp)
        for i in range(n):
            c = (i + g.uniform(-0.25, 0.25)) * 360 / n
            hw = 360 / n * g.uniform(0.6, 0.95)
            tall = g.uniform(0.3, 0.75) if i % 2 else g.uniform(0.8, 1)
            # 끝으로 갈수록 한쪽으로 휜다
            d = np.abs((ang + rr * 0.09 - c + 180) % 360 - 180) / hw
            res = np.maximum(res, -amp + amp * tall * np.clip(1 - d, 0, 1) ** sharp)
        # 땅에 닿는 아래쪽은 드나듦이 작다
        return res * (1 - 0.6 * np.clip(sq / np.maximum(rr, 1), 0, 1) ** 2)

    def ball(f: Fx, R: float, lims: Sequence[float], amps: Sequence[float], seed: int) -> None:
        for i, (c, q, amp) in enumerate(zip(glow, lims, amps)):
            f.fill((rr < R * q + spiky(seed + i // 2, 22 if i < 4 else 16, amp)) & (f.Y <= GROUND), c)

    def torus(f: Fx, out: float, inn: float, amp: float, seed: int, ramp: Sequence[str]) -> None:
        """안쪽부터 비는 두꺼운 고리. 심지는 바깥쪽에 치우친다"""
        wob = (noise(f, seed, 11) - 0.5) * 7
        ro = out + spiky(seed, 22, amp) + wob * 0.3
        ri = inn - spiky(seed + 5, 18, amp * 0.9) + wob
        t = (rr - ri) / np.maximum(ro - ri, 1)
        v = np.where((t < 0) | (t > 1), NONE, np.where(t < 0.62, t / 0.62, (1 - t) / 0.38))
        v = np.where(v > 0, v + (noise(f, seed + 2, 8) - 0.5) * 0.3, v)
        v[f.Y > GROUND] = NONE
        f.fill(v > NONE, ramp[0])
        f.put(v, ramp[1:], np.linspace(0.14, 0.72, len(ramp) - 1))
        f.clean(8)

    # 첫 장: 별살
    f = fs[0]
    beams = [(-90, 86, 11), (-38, 98, 11), (8, 92, 10), (47, 88, 10), (128, 90, 10), (176, 93, 10), (-140, 97, 11)]
    f.put(flames(f, CX, CY, [(a, ln * 0.95, w + 3) for a, ln, w in beams] + [(a + 24, 42, 8) for a, _, _ in beams], 0, 34), [*glow[2:5], glow[5], WHITE], [0, 0.1, 0.2, 0.3, 0.42])
    ball(fs[1], 88, (1, 0.96, 0.91, 0.84, 0.75, 0.64, 0.54), (18, 19, 21, 23, 25, 26, 27), 851)
    # 첫 장의 별살이 아직 덩어리를 뚫고 나온다
    v = flames(fs[1], CX, CY, [(a, ln * 0.86, w) for a, ln, w in beams], 0, 20)
    core = fs[1].a[..., :3].min(axis=2) == 255
    fs[1].put(np.where(core, NONE, v), glow[4:], [0, 0.14, 0.3])
    ball(fs[2], 95, (1, 0.965, 0.92, 0.86, 0.78, 0.68, 0.56), (14, 15, 17, 20, 23, 24, 26), 861)
    torus(fs[3], 95, 26, 12, 871, glow)
    torus(fs[4], 95, 46, 12, 871, glow)
    torus(fs[5], 95, 58, 13, 871, glow[:6])
    torus(fs[6], 95, 66, 14, 871, glow[:5])
    torus(fs[7], 95, 69, 14, 871, glow[:4])
    for k, gone in ((5, 0.22), (6, 0.38), (7, 0.54)):
        tear(fs[k], 881, 11, gone, 28)
    # 천천히 내려앉는 금빛 조각
    g = np.random.default_rng(891)
    bits = [(i * 360 / 38 + float(g.uniform(-9, 9)), float(g.uniform(24, 90)), float(g.uniform(2.8, 6)), int(g.integers(0, 4)), float(g.uniform(2.4, 5))) for i in range(38)]
    for k in range(4, 12):
        for i, (a, r, size, ph, sp) in enumerate(bits):
            if (i % 9) < (k - 8) * 1.6:
                continue
            x, y = polar(CX, CY - 12, r * (1 - 0.5 ** (k - 2)), a, 0.86)
            y = min(y + (k - 4) * sp, GROUND - 3)
            q = size * (1, 1, 1, 1, 1, 0.92, 0.8, 0.62)[k - 4]
            turn = abs(cos((k + ph) * 0.9)) * 0.75 + 0.25
            lean = q * 0.5 * (1 if ph % 2 else -1)
            leaf = [(x + lean, y - q * 1.2), (x + q * turn, y - q * 0.2), (x - lean, y + q * 1.2), (x - q * turn, y + q * 0.2)]
            # 고리가 아직 두꺼울 때는 그 뒤에 둔다
            on = poly(fs[k], leaf) & ((fs[k].a[..., 3] == 0) | (k > 5))
            fs[k].fill(on, GOLD[2])
            fs[k].fill(on & (fs[k].X <= x), GOLD[4] if turn > 0.6 else GOLD[3])
            fs[k].fill(on & rim(~on) & (fs[k].Y > y), GOLD[1])
            if k > 5 and (k + ph) % 4 == 0:
                fs[k].spark(x, y, 4 if k < 10 else 3, GOLD[2:])
    return fs


EFFECTS: list[tuple[str, Callable[[], list[Fx]], int]] = [("gather", gather, 15), ("shatter", shatter, 15), ("burst", burst, 13)]


def build(only: Sequence[str] = ()) -> tuple[Image.Image, dict[str, dict[str, int]], dict[str, list[int]]]:
    rows, meta, lost, y = [], {}, {}, 0
    for name, fn, fps in EFFECTS:
        if only and name not in only:
            continue
        frames = [f.out() for f in fn()]
        w, h = frames[0][0].size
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


def check(im: Image.Image, meta: dict[str, dict[str, int]], lost: dict[str, list[int]]) -> None:
    assert not off_palette(im), f"공용 색이 아님: {off_palette(im)}"
    assert {a for _, a in im.getchannel("A").getcolors()} <= {0, 255}, "반투명 픽셀이 있음"
    clipped = {k: v for k, v in lost.items() if any(v)}
    assert not clipped, f"프레임 밖으로 잘림: {clipped}"
    # burst 열두 장이 2304px이라 다른 시트의 2048 제한을 넘는다. 휴대폰 WebGL의 흔한 한도는 4096
    assert im.width <= 4096 and im.height <= 4096, f"그림이 너무 큼: {im.size}"
    for name, m in meta.items():
        assert m["x"] + m["w"] * m["frames"] <= im.width and m["y"] + m["h"] <= im.height, f"좌표 어긋남: {name}"


def main() -> None:
    im, meta, lost = build()
    check(im, meta, lost)
    save(im, "fx5.png", meta)
    print(f"fx5.png {im.width}x{im.height}, 효과 {len(meta)}개")


if __name__ == "__main__":
    main()
