"""기원과 흡혈의 효과 → public/assets/fx6.png, sheets/fx6.json

- 형식과 화판은 fx.py와 같다. 효과 하나가 가로 띠 하나.
- heal은 사람 위에 겹쳐 놓인다. 가운데를 비우고 둘레와 발밑만 밝힌다. 발바닥은 아래에서 14px 위.
- siphon은 게임이 날려 보내는 되풀이 그림이다. 어느 쪽으로 날아도 어색하지 않게 점대칭으로 그린다.
"""
from __future__ import annotations

import sys
from math import cos, pi, radians, sin
from pathlib import Path
from typing import Callable

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fx import BLOOD, GOLD, HEAL, P, WHITE, Fx, polar, ws  # noqa: E402
from fx_heroes import T5, arc_ring, check, dots, rim, tear, tube  # noqa: E402
from pix import save  # noqa: E402

DEEP = P["heal"][0]


# ---------- 도사: 기원 ----------

def leaf(f: Fx, x: float, y: float, ln: float, deg: float) -> None:
    """빛을 머금은 잎사귀. (x, y)는 가운데, deg는 잎끝이 향하는 쪽"""
    c, s = cos(radians(deg)), sin(radians(deg))
    u = ((f.X - x) * c + (f.Y - y) * s) / ln + 0.5
    v = -(f.X - x) * s + (f.Y - y) * c
    on = (u >= 0) & (u <= 1) & (np.abs(v) <= ln * 0.27 * np.sin(pi * np.clip(u, 0, 1) ** 0.8) + 0.2)
    lit = v * (1 if c >= 0 else -1) < 0
    f.fill(rim(on), P["leaf"][0])
    f.fill(on, P["leaf"][3])
    f.fill(on & lit, P["leaf"][4])
    f.fill(on & (np.abs(v) < 0.55) & (u < 0.75), P["heal"][3])


def plus(f: Fx, x: int, y: int, arm: int) -> None:
    """십자 반짝임. 밝은 풀밭에서도 떠 보이게 어두운 테를 두른다"""
    on = ((np.abs(f.X - x) <= arm) & (f.Y == y)) | ((np.abs(f.Y - y) <= arm) & (f.X == x))
    f.fill(rim(on), DEEP)
    f.fill(on, P["heal"][3])
    f.fill(on & (np.abs(f.X - x) + np.abs(f.Y - y) < arm), WHITE)


def heal() -> list[Fx]:
    fs = [Fx(64, 80) for _ in range(9)]
    CX, G = 31.5, 66.0
    # 장마다 고리의 (반지름, 굵기)
    rings = [(14, 3.6), (22, 4.4), (27, 5), (28.5, 3.6), (29, 2.6), (29, 1.9), (29, 1.5)]
    # 빛줄기: (고리 위의 자리, 키, 굵기, 흔들림). 사람이 서는 가운데에는 세우지 않는다
    rays = [(-0.64, 34, 3.2, 3.6), (0.66, 30, 3.2, 1.2), (-0.82, 60, 5, 2.1), (0.84, 63, 5, 5.0), (-0.96, 40, 4, 0.4), (0.95, 46, 4, 3.0)]
    # 장마다 빛줄기의 (아래 끝, 위 끝, 굵기, 밝기). 뒤로 갈수록 발밑을 떠나 위로 빠진다
    spans = [(0, 0.34, 0.8, 0.9), (0, 0.76, 1.0, 1.05), (0, 1.0, 1.2, 1.3), (0.03, 1.04, 0.8, 1.35), (0.34, 1.06, 0.52, 1.7), (0.62, 1.08, 0.42, 1.8), (0.86, 1.1, 0.36, 1.8)]
    for k, (r, w) in enumerate(rings):
        f = fs[k]
        # 고리 뒤쪽은 다리에 가린 것처럼 가운데를 비운다
        gap = np.degrees(np.arcsin(min(0.93, 12 / r)))
        for a0, a1 in ((180, 270 - gap), (270 + gap, 360)):
            arc_ring(f, CX, G, r, r * 0.21, w * 0.6, HEAL[:4], T5[:4], a0, a1)
        lo, hi, thick, glow = spans[k]
        # 한 덩이로 합쳐 찍어야 줄기 사이에 어두운 금이 가지 않는다
        glow_at = np.full(f.X.shape, -1.0)
        for q, tall, rw, ph in rays:
            y0 = G + r * 0.21 * (1 - q * q) ** 0.5
            t = np.linspace(lo, hi, 90)
            shape = np.linspace(1, 0, 90) ** 0.6 if lo == 0 else np.abs(np.sin(np.linspace(0, pi, 90))) ** 0.7
            # 위로 갈수록 몸 쪽으로 감긴다
            pts = [(CX + q * r * (1 - 0.2 * a * a) + 2 * sin(a * 4.6 + ph - k * 0.6) * a, y0 - tall * a) for a in t]
            v = tube(f, pts, rw * thick * shape)
            # 위로 갈수록 어두워져 끝이 배경에 녹는다
            fade = glow * (1 - 0.62 * np.clip((y0 - f.Y) / tall, 0, 1))
            glow_at = np.maximum(glow_at, np.where(v > 0, np.maximum(v * fade, 0.01), -1))
        f.put(glow_at, HEAL, [0, 0.14, 0.32, 0.54, 0.8])
        arc_ring(f, CX, G, r, r * 0.21, w, HEAL, T5 if k != 2 else [0, 0.18, 0.34, 0.52, 0.7], 0, 180)
    tear(fs[5], 611, 6, 0.3, 4)
    tear(fs[6], 613, 5, 0.46, 3)
    # 잎: (나타나는 장, x, y, 길이, 각도, 한 장에 도는 각도, 한 장에 오르는 높이)
    leaves = ((2, 17, 24, 9, -40, 19, 3.2), (2, 47, 18, 9, -140, -21, 2.4), (3, 7, 47, 9, -60, 16, 6), (3, 56, 42, 9, -120, -18, 5.4), (4, 13, 53, 9, -75, 15, 7.6), (4, 50, 56, 9, -105, -14, 8.2))
    for born, x, y, ln, deg, turn, up in leaves:
        for k in range(born, 9):
            n = k - born
            size = ln * (0.8 if n == 0 else 1 if k < 6 else 0.84 if k == 6 else 0.7 if k == 7 else 0.55)
            yy = y - up * n * (1 - 0.03 * n)
            if yy > 7 and not (k == 8 and born == 2):
                leaf(fs[k], x + 1.6 * sin(n * 1.1 + x), yy, size, deg + turn * n)
    # 십자: (장, x, y, 팔 길이)
    for k, x, y, arm in ((1, 47, 38, 1), (1, 13, 40, 1), (2, 20, 16, 2), (2, 57, 34, 2), (2, 6, 44, 2), (3, 20, 11, 3), (3, 57, 28, 2), (3, 6, 37, 3), (4, 20, 7, 2), (4, 34, 5, 2), (4, 6, 30, 2),
                         (5, 45, 7, 2), (5, 12, 16, 2), (5, 56, 20, 2), (6, 26, 9, 2), (6, 56, 14, 1), (7, 40, 11, 1), (7, 22, 18, 1)):
        plus(fs[k], x, y, arm)
    # 금빛은 몇 점만 섞는다
    for k, ps in {1: ((24, 60, 2), (41, 58, 2)), 2: ((17, 52, 3), (46, 47, 3), (38, 8, 2)), 3: ((16, 45, 2), (47, 40, 3)), 4: ((15, 38, 2), (48, 33, 2)), 5: ((49, 27, 1), (30, 12, 2)), 6: ((14, 24, 1), (44, 17, 1)), 7: ((32, 7, 1), (52, 12, 1)), 8: ((44, 8, 1),)}.items():
        dots(fs[k], ps, GOLD[2:])
    dots(fs[7], [(10, 30, 1), (55, 33, 2), (27, 14, 2)], HEAL[1:4])
    dots(fs[8], [(20, 9, 1), (13, 21, 2), (36, 6, 1), (53, 24, 1)], HEAL[1:4])
    return fs


# ---------- 흡혈: 빨아들인 기운 ----------

def siphon() -> list[Fx]:
    fs = [Fx(16, 16) for _ in range(4)]
    CX, CY = 7.5, 7.5
    for k, f in enumerate(fs):
        # 짧은 꼬리 둘이 서로 등지고 감긴다. 넉 장에 반 바퀴를 돌아 처음과 이어진다
        turn = k * 45.0
        on = np.hypot(f.X - CX, f.Y - CY) < 4.9
        for side in (0, 180):
            pts = [polar(CX, CY, 3.4 + 3.2 * t, turn + side + 62 * t) for t in np.linspace(0, 1, 24)]
            on |= tube(f, pts, ws(24, lambda t: 2.4 * (1 - t) ** 0.6)) > 0
        # 빛은 늘 왼쪽 위에 맺히고 크기만 일렁인다
        d = np.hypot(f.X - CX + 1.3, f.Y - CY + 1.4) + 0.5 * np.cos(np.arctan2(f.Y - CY, f.X - CX) * 2 - radians(turn * 2))
        f.fill(rim(on), BLOOD[0])
        for c, r in zip(BLOOD[1:], (99, 5.8, 4.4, 2.3 + 0.4 * (k % 2), 1.1)):
            f.fill(on & (d < r), c)
    return fs


# ---------- 내보내기 ----------

EFFECTS: list[tuple[str, Callable[[], list[Fx]], int]] = [("heal", heal, 12), ("siphon", siphon, 12)]


def build() -> tuple[Image.Image, dict[str, dict[str, int]], dict[str, list[int]]]:
    rows, meta, lost, y = [], {}, {}, 0
    for name, fn, fps in EFFECTS:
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


def main() -> None:
    im, meta, lost = build()
    check(im, meta, lost)
    save(im, "fx6.png", meta)
    print(f"fx6.png {im.width}x{im.height}, 효과 {len(meta)}개")


if __name__ == "__main__":
    main()
