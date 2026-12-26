"""뱀 또아리 굴(곳간의 마루 밑)의 타일, 소품, 전투 배경을 그린다.

실행: python3 tools/art/place_snakepit.py [미리보기 폴더]
- 출력: public/assets/의 tiles_snakepit·props_snakepit(png)과 bg_snakepit.png, tools/art/sheets/의 json
- 미리보기 폴더를 주면 확대 그림, 예시 지도, 예시 전투를 그곳에 저장
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from pix import INK, OUT, PAL, Cv, atlas, preview, rgba, save
from region_goblin import cell, shade_oval
from region_lake import smooth
from world import (BH, BW, HORIZON, T, alpha, check, chest, clean, clipped, fbm, flat_top, gate, ground_uv, ink, lay, mesh, paste_in, rng, spots, stone)

ID = "snakepit"
HAIR, ROCK, DIRT, PAPER, IVORY = PAL["hair"], PAL["rock"], PAL["dirt"], PAL["paper"], PAL["ivory"]
STEEL, BRASS, RED, NIGHT, FIRE = PAL["steel"], PAL["brass"], PAL["red"], PAL["night"], PAL["fire"]
WHITE = PAL["mono"][2]

# 어두운 색에서 밝은 색 순서
WOOD = [HAIR[0], HAIR[1], ROCK[2], IVORY[0], ROCK[4], ROCK[5]]
DOOR = [HAIR[0], DIRT[0], DIRT[1], DIRT[2], DIRT[3], DIRT[4]]
STRAW = [DIRT[0], BRASS[0], DIRT[2], PAPER[0], PAPER[1], PAPER[2], PAPER[3]]
GRANITE = [STEEL[0], ROCK[2], IVORY[0], ROCK[4], IVORY[1], IVORY[2]]
SKIN = [IVORY[0], IVORY[1], IVORY[2], IVORY[3], WHITE]
GLAZE = [HAIR[0], ROCK[0], DIRT[0], DIRT[1], DIRT[2], DIRT[4]]


def over(cv: Cv, one: Cv, line: str = INK) -> Cv:
    """앞에 놓인 것. 뒤 그림과 겹치는 자리에만 선을 넣어 가른다"""
    lay(cv, np.zeros((cv.h, cv.w)), [line], alpha(one.copy().outline()) & alpha(cv))
    return cv.paste(one, 0, 0)


def seam(cv: Cv, one: Cv, x: int, y: int, line: str) -> None:
    """작은 캔버스에 그린 것을 큰 그림의 (x, y)에 얹고 둘레에 선을 넣는다. 캔버스 밖은 잘린다"""
    big = one.copy().outline(line)
    paste_in(cv, big, x, y)


def ball(cv: Cv, cx: float, cy: float, rx: float, ry: float, ramp: list[str], bias: float = 0.0, flat: float = 2.0) -> Cv:
    """왼쪽 위에서 빛을 받는 둥근 덩어리. flat은 아래를 자르는 자리"""
    x, y = mesh(cv.w, cv.h)
    nx, ny = (x - cx) / rx, (y - cy) / ry
    lev = (0.56 - nx * 0.34 - ny * 0.42 + bias) * len(ramp)
    return lay(cv, np.clip(np.floor(lev), 0, len(ramp) - 1), ramp, (np.hypot(nx, ny) < 1) & (ny < flat))


def timber(cv: Cv, a: tuple[float, float], b: tuple[float, float], half: float, ramp: list[str], seed: int, bias: float = 0.0,
           jag: tuple[float, float] = (0, 0), round_: float = 1.6, grain: float = 1.0) -> np.ndarray:
    """a에서 b로 놓인 통나무나 각재. 결이 길이를 따라 흐른다. jag는 양 끝이 부러져 들쭉날쭉한 길이"""
    x, y = mesh(cv.w, cv.h)
    ln = math.hypot(b[0] - a[0], b[1] - a[1])
    ux, uy = (b[0] - a[0]) / ln, (b[1] - a[1]) / ln
    t = (x - a[0]) * ux + (y - a[1]) * uy
    s = (x - a[0]) * -uy + (y - a[1]) * ux
    # 빛은 왼쪽 위에서 온다
    side = s / half * (1 if -uy * 0.8 + ux * 0.6 > 0 else -1)
    k = rng(seed).random(64)
    tooth = k[np.clip(np.round(s + half).astype(int), 0, 63)]
    m = (np.abs(s) <= half) & (t >= tooth * jag[0]) & (t <= ln - tooth * jag[1])
    n = fbm(s + 40, t + 90, 1.5, 11, seed, 2) - 0.5
    lev = 2.9 + bias - side * round_ + n * 3.2 * grain
    crack = np.abs(fbm(s + 20, t + 50, 2.6, 26, seed + 5, 1) - 0.5) < 0.022 * grain
    lay(cv, clean(np.clip(np.floor(np.where(crack, lev - 1.6, lev)), 0, len(ramp) - 1)), ramp, m)
    return m


def straws(cv: Cv, x: float, y: float, w: float, n: int, seed: int, ramp: list[str] = STRAW, tall: float = 3, ln: tuple[int, int] = (4, 9)) -> None:
    """바닥이나 틈에 흩어진 지푸라기 다발"""
    r = rng(seed)
    for k in range(n):
        px, py = x + r.uniform(-w, w), y - r.uniform(0, tall)
        a = r.uniform(-0.6, 0.6) + (math.pi if r.random() < 0.5 else 0)
        q = r.uniform(*ln)
        c = ramp[int(r.integers(2, len(ramp)))]
        cv.line([(round(px), round(py)), (round(px + math.cos(a) * q), round(py + math.sin(a) * q * 0.7))], c)


# ---------------------------------------------------------------- 타일

# 변종마다 흩어진 지푸라기의 수, 짚이 뭉친 자리의 가닥 수와 기울기. 고르게 뿌리면 빗금무늬로 보이므로 성긴 칸과 뭉친 칸을 섞는다
LITTER = [(5, 0, 0.0), (6, 0, 0.0), (3, 5, -0.35), (5, 0, 0.0), (3, 6, 0.3), (6, 0, 0.0)]
# 흙의 잔결. 한 칸에 큰 얼룩을 두면 같은 모양이 되풀이되어 보인다
FLECKS = [["mm."], [".mmm", "mm.."], ["mmmm", ".mmm"], ["mm", ".m"], ["..mm", "mmmm", ".mm."], ["m"]]


def floor(var: int, plain: bool = False) -> Cv:
    """마른 흙에 볏짚이 깔렸다. 흙과 짚은 빛깔만 다르고 밝기가 비슷해 그 위의 몹이 돋보인다"""
    cv = Cv(T, T)
    loose, heap, slope = (3, 0, 0.0) if plain else LITTER[var]
    cv.rect(0, 0, T, T, DIRT[2])
    r = rng(5020, var)
    for i, (x, y) in enumerate(spots(5011 + var, 11, 0, T, 5)):
        rows = FLECKS[int(r.integers(len(FLECKS)))]
        cv.grid(min(x, T - len(rows[0])), min(y, T - len(rows)), rows, {"m": ROCK[3]})

    def stalk(x: int, y: int, dx: int, dy: int, c: str, under: str | None) -> None:
        # 칸을 넘지 않게 안으로 민다. 끝에서 잘린 지푸라기가 없으면 어떤 칸과 이어도 이음매가 없다
        x = min(max(x, 0), T - 1 - dx)
        y = min(max(y, max(0, -dy)), T - 2 - max(0, dy))
        if under:
            cv.line([(x, y + 1), (x + dx, y + dy + 1)], under)
        cv.line([(x, y), (x + dx, y + dy)], c)

    for i, (x, y) in enumerate(spots(5030 + var, loose, 0, T - 1, 7)):
        stalk(x - 2, y, int(r.integers(3, 7)), int(r.integers(-2, 3)), PAPER[0], ROCK[2] if i % 3 == 0 else None)
    if heap:
        # 한쪽으로 쓸려 나란히 누운 짚
        cx, cy = r.integers(5, 12), r.integers(8, 15)
        for i in range(heap):
            ln = int(r.integers(5, 9))
            # 왼쪽과 오른쪽으로 번갈아 민다. 앞 가닥의 끝에 이어지면 한 줄로 구불거려 보인다
            stalk(int(cx + (i % 2) * 5 - 2 + r.integers(-1, 2)), int(cy + (i - heap / 2) * 2.3), ln, round(ln * slope + r.uniform(-0.6, 0.6)), PAPER[i % 3 == 1], ROCK[2] if i % 3 == 1 else None)
    return cv


def coin(cv: Cv, x: int, y: int, dim: bool = False) -> None:
    """엽전 한 닢. 네모 구멍이 보이게 7x6"""
    a, b, c = (BRASS[0], BRASS[1], PAPER[1]) if dim else (BRASS[1], BRASS[2], BRASS[3])
    cv.grid(x, y, [".llm.", "lmmmd", "lmkmd", "mmmmd", ".ddd."], {"l": c, "m": b, "d": a, "k": HAIR[0]})


def extra(var: int) -> Cv:
    cv = floor(var + 6, plain=True)
    if var == 0:
        # 떨어진 엽전. 집을 수 있는 물건으로 보이지 않게 작고 흐리게 둔다
        for x, y in ((6, 8), (13, 12)):
            cv.rect(x + 1, y + 5, 5, 1, ROCK[1])
            coin(cv, x, y, dim=True)
        cv.line([(15, 7), (18, 8)], BRASS[0]).line([(15, 6), (18, 7)], BRASS[1]).line([(9, 17), (11, 18)], BRASS[1])
        return cv
    # 가운데를 매듭지어 버린 짚 한 단. 가닥이 떨어져 있으면 다리 달린 벌레로 보이므로 끝까지 붙여 그린다
    cv.grid(2, 7, [
        "..............b..b..",
        "...........bbc.bb...",
        ".bbb..r..bbccbbb.bb.",
        "bcccbrrsbccbbaabbcb.",
        "bbbbbcrsbbaaccbbb.b.",
        "bcccbbrsbccbbbaabcbb",
        "abbbarrsabbbccbbba..",
        ".aaa..rskaaabbbccabb",
        "kkkkk.kk.kkkkaaabb..",
        "............kkk.aabb",
        "...............kk.k.",
    ], {"a": DIRT[1], "b": PAPER[0], "c": PAPER[1], "r": PAPER[3], "s": DIRT[1], "k": ROCK[2]})
    return cv


def wall_top(var: int) -> Cv:
    """마루판 윗면. 넓게 깔리므로 결과 이음매만 어둡게 둔다"""
    cv = Cv(T, T)
    cv.rect(0, 0, T, T, HAIR[0])
    r = rng(5100, var)
    for k in range(2):
        # 길게 흐르는 나뭇결. 칸의 끝에 걸린 것은 반대쪽에서 이어진다
        for j, n in ((1, 2), (3, 1), (5, 2), (7, 1), (9, 2)):
            for _ in range(n):
                a, w = int(r.integers(0, T)), int(r.integers(4, 10))
                for i in range(w):
                    cv.px((a + i) % T, k * 12 + j, ROCK[0])
        cv.rect(0, k * 12 + 11, T, 1, INK)
    # 널의 이음매와 못은 한 변종에만 둔다. 자주 나오면 벽돌로 보인다
    if var:
        cv.rect(16, 12, 1, 11, INK).rect(17, 12, 1, 11, ROCK[0])
        for a in (13, 20):
            cv.px(a, 15, HAIR[1]).px(a, 20, HAIR[1])
    x, y = ((17, 17), (6, 5))[var]
    cv.rect(x - 1, y - 1, 4, 3, ROCK[0]).rect(x, y, 2, 1, INK)
    return cv


POST = (5, 18)


def wall_column(var: int) -> tuple[Cv, Cv]:
    """벽 두 칸을 한 번에 그려 나눈다. 기둥은 모든 변종에서 같은 자리에 서서 어느 칸과도 이어진다"""
    h = T * 2
    cv = Cv(T, h)
    x, y = mesh(T, h)
    r = rng(5200, var)
    # 기둥 뒤로 물러난 널벽. 아래로 갈수록 어둠에 잠긴다
    slot = ((x + 1) % 6 == 0)
    grain = fbm(x, y, 1.4, 9, 5210 + var, 2)
    lev = 1.9 + (grain - 0.5) * 2.2 - (y - 14) / 26
    lay(cv, clean(np.clip(np.floor(np.where(slot, 0, lev)), 0, 3)), [INK, HAIR[0], ROCK[0], HAIR[1]])
    if var == 2:
        # 널 틈으로 새는 달빛
        for q, a, b in ((1, 15, 34), (4, 14, 36), (20, 14, 36), (22, 14, 33)):
            cv.rect(q, a, 1, b - a, STEEL[2]).rect(q, a, 1, (b - a) // 2, STEEL[4]).rect(q, a + (b - a) // 2, 1, 4, STEEL[3]).rect(q - 1, a, 1, b - a - 3, STEEL[0])
    # 널벽을 가로지른 띠장. 두 칸의 경계를 덮어 달빛 틈이 다른 번호의 칸과 만나도 끊겨 보이지 않는다
    for j, c in enumerate((INK, HAIR[1], ROCK[0], INK)):
        cv.rect(0, 22 + j, T, 1, c)
    # 주춧돌 사이에 괸 막돌
    for k, (sx, sy, rx, ry) in enumerate([[(0.5, 41, 4, 4.4), (23.5, 41, 4, 4.4)], [(0.5, 42, 4, 3.4), (23.5, 42, 4, 3.4)], [(0.5, 41, 4, 4.4), (23.5, 41, 4, 4.4)]][var]):
        one = Cv(T, h)
        stone(one, sx, sy, rx, ry, 5220 + k, [HAIR[0], ROCK[0], ROCK[1], ROCK[2], IVORY[0]], facet=5, bias=-0.5, flat=2)
        over(cv, one)
    # 마루를 받친 멍에
    for j, c in enumerate((INK, WOOD[3], WOOD[2], WOOD[2], WOOD[1], WOOD[1], INK)):
        cv.rect(0, 7 + j, T, 1, c)
    for _ in range(4):
        a, j = int(r.integers(0, T - 6)), int(r.integers(1, 5))
        cv.rect(a, 8 + j, int(r.integers(3, 7)), 1, WOOD[max(1, 2 - j // 3)] if j > 1 else WOOD[4])
    # 굵은 기둥
    one = Cv(T, h)
    px = (POST[0] + POST[1]) / 2
    timber(one, (px, 8), (px, 38), 6.6, WOOD, 5230 + var, bias=0.35)
    over(cv, one)
    if var == 0:
        cv.oval(9, 16, 6, 7, WOOD[1]).oval(9, 16, 5, 6, WOOD[2]).oval(10, 17, 3, 4, HAIR[0]).px(9, 17, WOOD[5])
    if var == 1:
        # 기둥에 감은 새끼줄. 위 칸 안에서 끝나야 다른 번호의 아래 칸과 이어도 끊기지 않는다
        for k in range(2):
            j = 15 + k * 3
            for i in range(POST[0], POST[1] + 1):
                b = j + round(math.sin((i - 5) / 13 * math.pi) * 1.4)
                cv.px(i, b, PAPER[2] if (i + k) % 3 else PAPER[0]).px(i, b + 1, PAPER[0] if (i + k) % 3 else DIRT[1]).px(i, b + 2, INK)
        cv.rect(14, 14, 4, 6, INK).rect(14, 15, 3, 4, PAPER[1]).rect(14, 15, 2, 2, PAPER[3]).line([(14, 19), (13, 22)], PAPER[2]).line([(16, 19), (17, 22)], PAPER[1])
    # 마루판의 앞 끝. 널마다 길이와 밝기가 다르고 썩은 자리가 파였다
    ends = [(0, 6), (6, 5), (11, 7), (18, 6)]
    for k, (a, w) in enumerate(ends):
        rot = (var * 2 + k) % 4 == 1
        c = WOOD[3 + (k + var) % 2]
        cv.rect(a, 0, w, 2, ROCK[0]).rect(a, 2, w, 1, ROCK[5] if not rot else ROCK[4]).rect(a, 3, w, 3, c).rect(a, 5, w, 1, WOOD[2]).rect(a, 6, w, 1, INK)
        cv.rect(a + w - 1, 2, 1, 4, WOOD[1])
        if rot:
            cv.rect(a + 1, 4, w - 3, 2, INK).px(a + 2, 6, WOOD[1]).px(a + 1, 3, WOOD[1])
        else:
            cv.px(a + 2, 4, WOOD[2]).px(a + 3, 3, ROCK[5])
    # 주춧돌
    one = Cv(T, h)
    top = [(4 + (var == 1), 35), (19, 35), (22, 38), (22 - (var == 2), 45), (2 + (var == 0), 45), (2, 38)]
    one.poly(top, GRANITE[2])
    one.poly([(4 + (var == 1), 35), (19, 35), (22, 38), (2, 38)], GRANITE[4]).line([(5, 35), (18, 35)], GRANITE[5])
    one.rect(16, 39, 6, 7, GRANITE[1]).rect(3, 39, 6, 3, GRANITE[3]).rect(3, 38, 17, 1, GRANITE[3])
    for q in range(5):
        a, b = int(r.integers(4, 19)), int(r.integers(39, 44))
        one.rect(a, b, 2, 1, GRANITE[1 if q % 2 else 3])
    if var == 1:
        one.line([(13, 38), (11, 41), (13, 43), (12, 45)], INK).line([(14, 39), (12, 41)], GRANITE[4])
    over(cv, one)
    cv.rect(4, 34, 16, 1, INK)
    # 발치에 쓸려 온 짚과 흙
    for i in range(T):
        d = (0, 1, 1, 0, 0, 1, 1, 1, 0, 0, 1, 0)[(i + var * 5) % 12] if 1 < i < 22 else 0
        cv.rect(i, 45 + d, 1, 3 - d, ROCK[1]).px(i, 47, ROCK[2])
    for k in range(9):
        a, b = int(r.integers(0, T - 7)), int(r.integers(43, 47))
        cv.line([(a, b), (a + int(r.integers(4, 8)), min(47, b + int(r.integers(-1, 3))))], (PAPER[0], DIRT[2], PAPER[1])[k % 3])
    up, dn = Cv(T, T), Cv(T, T)
    up.paste(cv.im.crop((0, 0, T, T)), 0, 0)
    dn.paste(cv.im.crop((0, T, T, h)), 0, 0)
    return up, dn


def tiles() -> dict[str, Cv]:
    out = {f"{ID}_top{i}": wall_top(i) for i in range(2)}
    for i in range(3):
        out[f"{ID}_face{i}"], out[f"{ID}_base{i}"] = wall_column(i)
    return out | {f"{ID}_floor{i}": floor(i) for i in range(6)} | {f"{ID}_extra{i}": extra(i) for i in range(2)}


# ---------------------------------------------------------------- 소품

def bale(cv: Cv, x0: float, y0: float, w: float, h: float, seed: int, bias: float = 0.0, ropes: tuple[float, ...] = (0.2, 0.5, 0.8), ramp: list[str] = STRAW,
         line: str = INK) -> None:
    """옆으로 누인 쌀가마니. 새끼줄에 졸린 자리가 잘록하다"""
    x, y = mesh(cv.w, cv.h)
    u, v = (x - x0) / (w - 1), (y - y0) / (h - 1)
    pinch = sum(np.exp(-(((u - f) * w / 1.6) ** 2)) for f in ropes) * 0.7 / h
    q = np.abs(2 * u - 1)
    half = 0.5 * np.clip(1 - np.clip(q, 0, 1) ** 7, 0, 1) ** 0.42 - pinch
    m = (np.abs(v - 0.5) <= half) & (q <= 1)
    row = np.floor(y - y0 + np.abs(2 * u - 1) ** 3 * 1.5).astype(int)
    # 씨줄 사이의 골과 엇갈린 매듭
    knot = (np.floor(x - x0).astype(int) + (row // 3) % 2 * 3) % 6 == 0
    r = rng(seed)
    lev = 5.0 + bias - u * 1.3 - np.clip(v, 0, 1) ** 1.3 * 3.0 - (row % 3 == 2) * 1.15 - knot * (row % 3 != 2) * 0.8 - (q > 0.9) * 0.7
    lev = lev + (r.random((cv.h, cv.w)) > 0.93) * 0.8
    one = lay(Cv(cv.w, cv.h), np.clip(np.floor(lev), 0, len(ramp) - 1), ramp, m)
    for f in ropes:
        rx = round(x0 + (w - 1) * f)
        for j in range(cv.h):
            if m[j, min(max(rx, 0), cv.w - 1)]:
                t = (j - y0) / h
                one.px(rx, j, (ramp[-1], ramp[-2])[j % 2] if t < 0.6 else ramp[-3 - j % 2]).px(rx + 1, j, ramp[1] if t < 0.7 else ramp[0])
                if j % 3 == 0:
                    one.px(rx + 1, j, ramp[-3])
    # 양 끝에서 비어져 나온 짚
    for s, ex in ((-1, x0), (1, x0 + w - 1)):
        for _ in range(3):
            b = y0 + h * r.uniform(0.25, 0.8)
            one.line([(round(ex - s * 2), round(b)), (round(ex + s * r.uniform(0.6, 1.6)), round(b + r.uniform(-1, 2)))], ramp[-2 if s < 0 else -4])
    over(cv, one, line)


def bale_end(cv: Cv, cx: float, cy: float, rad: float, seed: int, bias: float = 0.0, ramp: list[str] = STRAW, line: str = INK) -> None:
    """가마니의 마구리. 짚을 돌려 막은 소용돌이가 보인다"""
    x, y = mesh(cv.w, cv.h)
    d = np.hypot(x - cx, (y - cy) * 1.05)
    a = np.arctan2(y - cy, x - cx)
    ring = np.floor(d + a / (2 * np.pi) * 3).astype(int)
    lev = 4.3 + bias - (x - cx) / rad * 0.9 - (y - cy) / rad * 1.5 - (ring % 3 == 0) * 1.5 + (np.sin(a * 9 + ring) > 0.8) * 0.8
    one = lay(Cv(cv.w, cv.h), np.clip(np.floor(lev), 0, len(ramp) - 1), ramp, d <= rad)
    r = round(rad)
    one.line([(round(cx) - r + 1, round(cy)), (round(cx) + r - 1, round(cy))], ramp[-1]).line([(round(cx) - r + 1, round(cy) + 1), (round(cx) + r - 1, round(cy) + 1)], ramp[1])
    one.line([(round(cx), round(cy) - r + 1), (round(cx), round(cy) + r - 1)], ramp[-1]).line([(round(cx) + 1, round(cy) - r + 1), (round(cx) + 1, round(cy) + r - 1)], ramp[1])
    lay(one, x * 0, [ramp[0]], (d > rad) & alpha(one))
    over(cv, one, line)


def nest() -> Cv:
    cv = Cv(34, 25)
    x, y = mesh(34, 25)
    # 우묵한 안쪽
    cv.oval(5, 7, 24, 10, INK).oval(6, 8, 22, 9, DIRT[0])
    for ex, ey, rx, ry, k in ((11.5, 9.5, 4.6, 6, 0), (22, 10, 4.8, 6, 1), (16.8, 11.5, 5, 6.6, 2)):
        one = ball(Cv(34, 25), ex, ey, rx, ry, [PAPER[0], PAPER[1], PAPER[2], PAPER[3], IVORY[3]], 0.12)
        for dx, dy in ((-2, 1), (1, -2), (2, 2), (-1, -3), (0, 1))[k:k + 3]:
            one.px(round(ex) + dx, round(ey) + dy, PAPER[0])
        over(cv, one)
    # 짚을 틀어 올린 앞 테두리
    one = Cv(34, 25)
    nx = (x - 16.5) / 15.5
    lip = 14.5 - np.abs(nx) ** 2 * 5
    m = (y >= lip) & (np.abs(nx) < 1) & (y <= 22.5 - np.abs(nx) ** 3 * 5)
    lev = 4.6 - nx * 1.0 - (y - lip) / 9 * 2.6
    wave = np.sin(x * 0.9 + y * 1.6) * 0.8 + np.sin(x * 0.5 - y * 2.1) * 0.7
    lay(one, np.clip(np.floor(lev + wave), 0, 6), STRAW, m)
    r = rng(5301)
    for k in range(20):
        a = r.uniform(-0.95, 0.95)
        px, py = 16.5 + a * 14, 15 - a * a * 5 + r.uniform(0, 6 - abs(a) * 3)
        q, sl = r.uniform(4, 8), r.uniform(-0.5, 0.5) - a * 0.5
        one.line([(round(px - q / 2), round(py - sl * q / 2)), (round(px + q / 2), round(py + sl * q / 2))], STRAW[(6, 4, 5, 1, 3)[k % 5]])
    over(cv, one)
    # 삐져나온 짚 가닥
    for a in ([(3, 12), (1, 9)], [(5, 10), (5, 6)], [(29, 10), (31, 6)], [(31, 13), (32, 11)], [(8, 21), (4, 23)], [(24, 21), (29, 23)], [(15, 21), (12, 23)]):
        cv.line(a, STRAW[5])
    return ink(cv)


def shed(cv: Cv, pts: list[tuple[float, float, float]], back: str = ROCK[2], line: str = INK) -> None:
    """늘어진 허물. pts는 꼬리에서 목까지의 (x, y, 반지름). 등은 비늘 그물만 남아 속이 비치고 배에는 가로 비늘이 있다"""
    x, y = mesh(cv.w, cv.h)
    best, side, run = np.full(x.shape, 9.0), np.zeros(x.shape), np.zeros(x.shape)
    way, path = 0.0, smooth(pts, 6)
    for (x0, y0, r0), (x1, y1, r1) in zip(path, path[1:]):
        vx, vy = x1 - x0, y1 - y0
        ln = max(math.hypot(vx, vy), 1e-6)
        t = np.clip(((x - x0) * vx + (y - y0) * vy) / ln**2, 0, 1)
        ex, ey, rad = x - x0 - vx * t, y - y0 - vy * t, r0 + (r1 - r0) * t
        d = np.hypot(ex, ey) / rad
        near = d < best
        best, run = np.where(near, d, best), np.where(near, way + t * ln, run)
        side = np.where(near, (ex * vy - ey * vx) / ln / rad, side)
        way += ln
    one = Cv(cv.w, cv.h)
    m = best < 1
    belly = side < -0.35
    lev = 3.3 - (x - np.interp(y, *zip(*sorted((q[1], q[0]) for q in path)))) * 0.16 - np.abs(side) ** 3 * 0.9
    lev = np.where(belly, lev + 0.7 - (run.astype(int) % 3 == 0) * 2.0, lev - ((x + y) % 4 == 0) * 1.1 - ((x - y) % 4 == 0) * 1.1)
    lay(one, np.clip(np.floor(lev), 0, 4), SKIN, m)
    lay(one, x * 0, [back], m & ~belly & ((x + y) % 4 == 2) & ((x - y) % 4 == 2) & (side < 0.7))
    over(cv, one, line)


def shed_head(cv: Cv, x: int, y: int, back: str = ROCK[2]) -> None:
    """벗겨진 머리의 옆모습. 왼쪽 아래로 숙였고 눈꺼풀 자리가 뚫렸다"""
    one = Cv(cv.w, cv.h)
    one.grid(x, y, ["....wwww..", "..wwllllm.", ".wllkkllmm", "wlllkkllmm", "wllllllmmd", "dddddllmd.", ".wllllmdd.", "..lmmmd..."],
             {"w": WHITE, "l": IVORY[3], "m": IVORY[2], "d": IVORY[1], "k": back})
    over(cv, one)


def slough(k: int, stake: bool = True) -> Cv:
    """말뚝의 못에 걸린 허물. stake를 끄면 허물과 못만 그린다"""
    cv = Cv(28, 48)
    if stake:
        timber(cv, (15, 1), (15, 46), 3.6, [WOOD[0], *WOOD[:4]], 5311, bias=0.5, jag=(3, 0))
        cv.rect(10, 45, 11, 2, ROCK[1]).rect(9, 46, 13, 1, ROCK[2]).line([(7, 45), (12, 46)], PAPER[1]).line([(18, 46), (24, 45)], PAPER[0])
    s = (-1.3, 1.3)[k]
    # 못 너머로 넘어간 꼬리 끝
    shed(cv, [(14, 7, 1.8), (19, 8, 1.8), (21 + s * 0.3, 13, 1.4), (20 + s * 0.8, 18, 0.7)])
    shed(cv, [(18, 7, 1.8), (13, 7, 2.2), (9.5, 13, 2.8), (14 + s * 0.4, 20, 3.4), (19 + s * 0.8, 26, 3.6), (16 + s, 32, 3.5), (12 + s * 1.3, 35, 3.2)])
    shed_head(cv, round(4 + s * 1.5), 32, HAIR[0])
    cv.rect(15, 5, 4, 4, INK).rect(15, 4, 3, 3, STEEL[2]).rect(15, 4, 2, 1, STEEL[4])
    return ink(cv)


def jar() -> Cv:
    """금 간 장독. 깨진 자리를 새끼줄로 동여맸다"""
    cv = Cv(34, 38)
    x, y = mesh(34, 38)
    half = np.interp(y, [7, 9, 12, 18, 24, 30, 35, 36], [9.5, 9.5, 12, 14.4, 14.2, 12, 9, 8.6])
    s = (x - 16.5) / half
    m = (np.abs(s) <= 1) & (y >= 8) & (y <= 36)
    lev = 3.75 - s * 1.35 - np.abs(s) ** 4 * 0.9 - np.clip((y - 24) / 12, 0, 1) * 0.9
    lev = np.where((np.abs(s + 0.50) < 0.08) & (y > 13) & (y < 21), 5, lev)
    lay(cv, clean(np.clip(np.floor(lev), 0, 5)), GLAZE, m)
    # 손으로 그린 물결무늬
    for i in range(3, 31):
        b = 16 + round(math.sin(i * 0.75) * 1.3)
        if m[b, i]:
            cv.px(i, b, GLAZE[4] if i < 22 else GLAZE[3]).px(i, b + 1, GLAZE[2] if i < 22 else GLAZE[1])
    # 아가리에서 내려온 금과 이가 빠진 구멍
    for a in ([(20, 9), (18, 13), (21, 17), (19, 21)], [(21, 17), (25, 20)], [(20, 25), (23, 29), (21, 33)]):
        cv.line([(p + 1, q) for p, q in a], GLAZE[5]).line(a, INK)
    cv.poly([(17, 25), (22, 24), (24, 27), (20, 30), (17, 28)], INK).line([(24, 27), (20, 30)], GLAZE[5]).line([(17, 29), (19, 31)], GLAZE[4])
    # 새끼줄
    for i in range(34):
        q = (i - 16.5) / half[21, 0]
        if abs(q) <= 1:
            b = 20 + round((1 - q * q) * 2)
            cv.px(i, b - 1, INK).px(i, b, PAPER[2] if i % 3 else PAPER[0]).px(i, b + 1, PAPER[1] if i % 3 != 1 else DIRT[1]).px(i, b + 2, INK)
    cv.rect(9, 20, 5, 5, INK).rect(9, 20, 4, 4, PAPER[1]).rect(9, 20, 3, 2, PAPER[3]).line([(9, 25), (7, 29)], PAPER[2]).line([(12, 25), (13, 30)], PAPER[1])
    # 뚜껑
    one = Cv(34, 38)
    ball(one, 16.5, 8, 12.5, 5.6, GLAZE[1:], 0.06, 0.35)
    one.rect(4, 8, 25, 2, GLAZE[2]).rect(4, 8, 16, 1, GLAZE[4]).rect(13, 1, 7, 2, GLAZE[3]).rect(13, 1, 4, 1, GLAZE[5])
    over(cv, one)
    straws(cv, 8, 36, 4, 5, 5321, tall=1, ln=(3, 6))
    return ink(cv)


def sacks() -> Cv:
    cv = Cv(48, 38)
    bale_end(cv, 34.5, 28, 8.6, 5331, -0.2)
    bale(cv, 2, 20, 28, 17, 5332, -0.1)
    bale(cv, 10, 3, 31, 18, 5333, 0.35)
    # 터진 자리로 흘러나온 낟알
    for px, py in ((24, 33), (26, 34), (22, 35), (25, 36), (28, 35), (20, 36), (29, 36), (23, 36), (31, 36), (27, 33)):
        cv.rect(px, py, 2, 1, IVORY[3] if (px + py) % 3 else PAPER[3])
    straws(cv, 38, 36, 6, 6, 5334, tall=1, ln=(3, 6))
    return ink(cv)


def beam() -> Cv:
    """부러져 기댄 서까래"""
    cv = Cv(42, 50)
    one = Cv(42, 50)
    stone(one, 30, 43, 10, 7, 5341, GRANITE, facet=7, bias=0.1, flat=0.8)
    over(cv, one)
    # 부러져 나간 도막
    one = Cv(42, 50)
    timber(one, (3, 45), (27, 38), 3.8, WOOD, 5342, bias=-0.3, jag=(0, 5))
    one.oval(1, 42, 6, 7, WOOD[4]).oval(2, 43, 4, 5, WOOD[2]).px(3, 45, WOOD[0])
    over(cv, one)
    one = Cv(42, 50)
    timber(one, (10, 48), (32, 2), 5.2, WOOD, 5343, bias=0.3, jag=(0, 13))
    over(cv, one)
    # 부러진 속살은 밝다
    x, y = mesh(42, 50)
    along = ((x - 10) * 22 - (y - 48) * 46) / math.hypot(22, 46)
    torn = alpha(one) & (along > 34 + rng(5345).random(42)[None, :] * 6)
    lay(cv, 2 + (x.astype(int) % 3 == 0) * 2.0 - (x.astype(int) % 4 == 1) * 2.0, [DIRT[1], DIRT[2], DIRT[3], DIRT[4], DIRT[5]], torn)
    # 감아 둔 새끼줄과 거미줄
    for k in range(3):
        cv.line([(12 + k, 34 - k * 3), (22 + k, 39 - k * 3)], PAPER[2]).line([(12 + k, 35 - k * 3), (22 + k, 40 - k * 3)], DIRT[1])
    web = IVORY[1]
    cv.line([(27, 23), (38, 37)], web).line([(24, 29), (35, 38)], web).line([(29, 26), (27, 31)], web).line([(32, 30), (30, 34)], web).line([(35, 34), (33, 36)], web)
    straws(cv, 20, 48, 14, 9, 5344, tall=2, ln=(4, 8))
    return ink(cv)


def coin_roll(cv: Cv, x: float, y: float, ln: int, tilt: float = 0.0) -> None:
    """꿰미 하나. 겹친 엽전의 옆면이 골진 원통으로 보인다"""
    one = Cv(cv.w, cv.h)
    for i in range(ln):
        a = round(y + i * tilt)
        c = (BRASS[3], BRASS[2], BRASS[1])[i % 3]
        one.rect(round(x) + i, a, 1, 6, (BRASS[2], BRASS[1], BRASS[0])[i % 3]).rect(round(x) + i, a, 1, 2, c).px(round(x) + i, a + 5, BRASS[0])
    over(cv, one)
    # 양 끝으로 나온 붉은 끈
    a, b = (round(x) - 1, round(y) + 2), (round(x) + ln, round(y + ln * tilt) + 2)
    cv.line([a, (a[0] - 1, a[1] + 2)], RED[2]).line([b, (b[0] + 1, b[1] + 2)], RED[2])


def coins() -> Cv:
    cv = Cv(28, 20)
    coin_roll(cv, 4, 12, 12)
    coin_roll(cv, 14, 12, 10)
    coin_roll(cv, 7, 6, 13, 0.1)
    # 앞에 기대 선 한 닢
    one = Cv(28, 20)
    one.oval(16, 9, 9, 10, BRASS[1]).oval(16, 9, 8, 9, BRASS[2]).rect(17, 10, 4, 1, BRASS[3]).rect(16, 11, 1, 4, BRASS[3]).rect(19, 12, 3, 4, INK).rect(18, 12, 1, 4, BRASS[3])
    over(cv, one)
    cv.line([(12, 6), (15, 3), (18, 5), (21, 4)], RED[2]).line([(12, 7), (15, 4)], RED[1])
    return ink(cv)


def paper_rope(cv: Cv, x0: int, x1: int, y: int, sag: int, papers: tuple[float, ...]) -> None:
    """문 위에 친 금줄. 새끼에 흰 종이를 끼웠다"""
    one = Cv(cv.w, cv.h)
    at = lambda i: y + round(math.sin((i - x0) / (x1 - x0) * math.pi) * sag)
    for i in range(x0, x1 + 1):
        b = at(i)
        one.px(i, b, PAPER[3] if i % 3 else PAPER[1]).px(i, b + 1, PAPER[2] if i % 3 == 1 else PAPER[0]).px(i, b + 2, DIRT[1] if i % 3 else PAPER[0])
        if i % 7 == 2:
            one.line([(i, b + 2), (i + 1, b + 5)], PAPER[1])
    over(cv, one)
    for f in papers:
        i = round(x0 + (x1 - x0) * f)
        b = at(i) + 2
        one = Cv(cv.w, cv.h)
        one.poly([(i - 2, b), (i + 1, b), (i + 1, b + 4), (i + 3, b + 4), (i + 2, b + 10), (i - 1, b + 10), (i - 1, b + 6), (i - 3, b + 6)], IVORY[3])
        one.line([(i + 1, b + 1), (i + 1, b + 4)], IVORY[1]).line([(i + 2, b + 6), (i + 2, b + 9)], IVORY[1])
        over(cv, one)


def lock(cv: Cv, cx: int, y: int) -> None:
    """곳간 자물통. 가로로 긴 몸통에 고리가 걸렸다"""
    one = Cv(cv.w, cv.h)
    # 문짝에 박힌 배목과 고리
    for px in (cx - 9, cx + 9):
        one.oval(px - 3, y - 5, 7, 7, STEEL[0]).oval(px - 3, y - 5, 6, 6, STEEL[1]).rect(px - 2, y - 4, 2, 1, STEEL[3])
    over(cv, one)
    one = Cv(cv.w, cv.h)
    one.rect(cx - 11, y, 23, 2, STEEL[2]).rect(cx - 11, y, 23, 1, STEEL[4])
    one.rect(cx - 11, y, 2, 8, STEEL[2]).rect(cx + 10, y, 2, 8, STEEL[1])
    over(cv, one)
    one = Cv(cv.w, cv.h)
    one.rect(cx - 9, y + 4, 19, 8, BRASS[1]).rect(cx - 9, y + 4, 19, 1, BRASS[3]).rect(cx - 9, y + 5, 13, 2, BRASS[2]).rect(cx - 9, y + 11, 19, 1, BRASS[0]).rect(cx + 8, y + 5, 2, 7, BRASS[0])
    one.rect(cx - 7, y + 4, 2, 8, BRASS[0]).rect(cx + 5, y + 4, 2, 8, BRASS[0]).rect(cx - 8, y + 4, 1, 8, BRASS[3])
    one.rect(cx - 1, y + 7, 3, 2, INK).rect(cx, y + 9, 1, 2, INK)
    over(cv, one)


def door_leaf(cv: Cv, x0: int, y0: int, w: int, h: int, seed: int, bias: float) -> None:
    """널문 한 짝. 세로 널 셋에 띠장을 대고 쇠못을 박았다"""
    for k in range(3):
        a = x0 + k * w / 3
        timber(cv, (a + w / 6 - 0.5, y0), (a + w / 6 - 0.5, y0 + h), w / 6, DOOR, seed + k, bias=bias - k * 0.12, round_=0.5, grain=0.9)
        cv.rect(round(a + w / 3) - 1, y0, 1, h + 1, INK).rect(round(a), y0, 1, h + 1, DOOR[4])
    for b in (0.16, 0.78):
        y = y0 + round(h * b)
        cv.rect(x0, y - 1, w, 8, INK).rect(x0, y, w, 6, DOOR[2]).rect(x0, y, w, 1, DOOR[5]).rect(x0, y + 1, w, 2, DOOR[3]).rect(x0, y + 5, w, 1, DOOR[1])
        for i in range(x0 + 3, x0 + w - 2, 6):
            cv.rect(i, y + 2, 3, 3, INK).rect(i, y + 2, 2, 2, STEEL[2]).px(i, y + 2, STEEL[4])


def cushion(cv: Cv, x0: int, y0: int, w: int, h: int) -> None:
    """비단 방석. 붉은 바탕에 금실 테와 엽전 무늬"""
    x, y = mesh(cv.w, cv.h)
    u, v = (x - x0) / (w - 1), (y - y0) / (h - 1)
    q = np.abs(2 * u - 1)
    m = (np.abs(2 * v - 1) <= 0.98 * (1 - np.clip(q, 0, 1) ** 9) ** 0.6 - 0.12 * np.sin(np.clip(q, 0, 1) * math.pi) ** 2) & (q <= 1)
    lev = 3.1 - v * 2.3 - u * 0.7 + np.sin(x * 0.7) * 0.25
    one = lay(Cv(cv.w, cv.h), np.clip(np.floor(lev), 0, 3), RED, m)
    lay(one, x * 0, [BRASS[2]], m & (np.abs(v - 0.62) < 0.5 / h + 0.02))
    for i in range(x0 + 7, x0 + w - 5, 9):
        one.rect(i - 1, y0 + 2, 3, 3, BRASS[2]).px(i, y0 + 3, RED[0])
    for ex, s in ((x0, -1), (x0 + w - 1, 1)):
        one.rect(ex - (s < 0), y0 + h // 2 - 1, 2, 3, BRASS[3]).rect(ex - (s < 0), y0 + h // 2 + 2, 2, 4, BRASS[1])
    over(cv, one)


def seat() -> Cv:
    """곳간 문 앞에 가마니를 층층이 쌓은 업구렁이의 자리. 왕의 몸에 가리지 않게 문설주와 가마니를 양옆으로 넓힌다"""
    w, h = 128, 110
    cv = Cv(w, h)
    cx = 63
    # 문짝
    door_leaf(cv, cx - 34, 17, 34, 84, 5401, 0.35)
    door_leaf(cv, cx + 1, 17, 34, 84, 5411, 0.0)
    cv.rect(cx - 1, 17, 2, 85, INK)
    lay(cv, np.zeros((h, w)), [INK], (mesh(w, h)[1] == 17) & alpha(cv))
    # 문설주와 문지방, 상인방
    for px, k in ((cx - 40, 0), (cx + 40, 1)):
        one = Cv(w, h)
        timber(one, (px, 8), (px, 106), 5.4, WOOD, 5420 + k, bias=0.5 - k * 0.2)
        over(cv, one)
    one = Cv(w, h)
    timber(one, (6, 11), (120, 11), 5.6, WOOD, 5430, bias=0.6, round_=1.4)
    for ex in (5, 116):
        one.rect(ex, 6, 5, 11, WOOD[4]).rect(ex + 1, 8, 3, 7, WOOD[2]).px(ex + 2, 11, WOOD[0]).rect(ex, 6, 5, 1, WOOD[5])
    over(cv, one)
    lock(cv, cx, 42)
    paper_rope(cv, 14, 112, 14, 8, (0.12, 0.31, 0.69, 0.88))
    # 양옆에 층층이 쌓은 가마니
    bale_end(cv, 11, 97, 9.4, 5440, -0.3)
    bale_end(cv, 115, 97, 9.4, 5441, -0.7)
    bale(cv, 2, 72, 33, 17, 5442, 0.0)
    bale(cv, 92, 72, 33, 17, 5443, -0.4)
    bale(cv, 6, 57, 26, 16, 5444, 0.3)
    bale(cv, 96, 57, 26, 16, 5445, -0.1)
    # 가운데 자리
    bale(cv, 20, 91, 44, 18, 5446, -0.2)
    bale(cv, 63, 91, 44, 18, 5447, -0.5)
    bale(cv, 28, 76, 71, 17, 5448, 0.3, ropes=(0.12, 0.31, 0.5, 0.69, 0.88))
    cushion(cv, 33, 66, 61, 12)
    # 옆 가마니 위의 엽전 꿰미
    one = Cv(w, h)
    coin_roll(one, 101, 51, 12)
    coin_roll(one, 105, 46, 11, 0.1)
    over(cv, one)
    straws(cv, 10, 107, 6, 7, 5450, tall=2)
    straws(cv, 112, 107, 8, 7, 5451, tall=2)
    return ink(cv)


def props() -> dict[str, Cv]:
    out = {"nest": nest(), "slough0": slough(0), "slough1": slough(1), "jar": jar(), "sacks": sacks(), "beam": beam(), "coins": coins(), "seat": seat()}
    return {f"{ID}_{n}": c for n, c in out.items()}


# ---------------------------------------------------------------- 전투 배경

# 소실점. 마루판의 틈, 기둥의 머리와 발, 바닥에 떨어진 빛줄기가 모두 이곳으로 모인다
VX, VY = 240, 62
CEIL, DOWN = 72, 103
# 깊이에 따른 기둥과 멍에. 멀수록 어둠에 잠긴다
DEPTHS = [
    (6.5, [NIGHT[0], NIGHT[1], NIGHT[1], NIGHT[2]]),
    (4.8, [NIGHT[0], HAIR[0], NIGHT[1], NIGHT[2]]),
    (3.4, [INK, HAIR[0], ROCK[0], HAIR[1], STEEL[0]]),
    (2.4, [INK, HAIR[0], ROCK[0], HAIR[1], ROCK[2]]),
    (1.7, [HAIR[0], ROCK[0], HAIR[1], ROCK[2], IVORY[0]]),
    (1.25, WOOD),
]
BG_STRAW = [ROCK[0], ROCK[1], ROCK[2], DIRT[2], DIRT[3]]
DIM_STRAW = [INK, HAIR[0], DIRT[0], ROCK[2], DIRT[2], PAPER[0], PAPER[1]]
DARK_STRAW = [INK, HAIR[0], ROCK[0], HAIR[1], DIRT[0], ROCK[2], DIRT[2]]
HAZE = [INK, NIGHT[0], NIGHT[1], NIGHT[2], NIGHT[3], STEEL[2], STEEL[3]]


def moonlit() -> dict[str, str]:
    """빛줄기가 지나는 자리의 색. 달빛을 조금 섞은 뒤 공용 색 가운데 가장 가까운 것을 고른다"""
    fam = [c for n in ("night", "steel", "ivory", "rock", "hair", "paper", "dirt") for c in PAL[n]]
    moon = np.array(rgba(STEEL[3])[:3], float)
    out = {}
    for c in {q for ramp in PAL.values() for q in ramp}:
        a = np.array(rgba(c)[:3], float)
        want = a * 0.74 + moon * 0.26
        out[c] = min(fam, key=lambda q: float(np.abs(np.array(rgba(q)[:3]) - want).sum()))
    return out


def beams(cv: Cv, rays: list[tuple[float, float, float, float, float]]) -> None:
    """마루 틈에서 비스듬히 떨어지는 빛줄기. (위 x, 위 y, 아래 x, 아래 y, 폭). 아래로 갈수록 성기게 흩어진다"""
    x, y = mesh(BW, BH)
    m = np.zeros(x.shape, bool)
    odd = (x + y) % 2 == 0
    for x0, y0, x1, y1, w in rays:
        t = (y - y0) / (y1 - y0)
        c = x0 + (x1 - x0) * t
        keep = (t < 0.66) | (odd & (t < 0.86))
        m |= (t >= 0) & (t <= 1) & (np.abs(x - c) <= w * (0.5 + 0.5 * t)) & keep
    lit = np.array(cv.recolor(moonlit()).im)
    cv.paste(Image.fromarray(np.where(m[:, :, None], lit, 0).astype(np.uint8), "RGBA"), 0, 0)


def moonfall(cv: Cv) -> None:
    """구멍 난 마루로 쏟아지는 달빛 기둥. 이 빛을 등지고 똬리 튼 그림자가 선다"""
    x, y = mesh(BW, BH)
    t = np.clip((y - 24) / 56, 0, 1)
    c, half = 249 - t * 7, 38 + t * 34
    n = fbm(x - t * 10, y, 5, 40, 5616, 2) - 0.5
    q = np.abs(x - c) / half + n * 0.34
    m = (q < 1) & (y >= 20) & (y < 92)
    lev = 4.6 - q * 4.4 - np.clip((y - 66) / 16, 0, 1) * 1.6
    lay(cv, clean(np.clip(np.floor(lev), 0, 4), 2), [NIGHT[2], NIGHT[3], STEEL[1], STEEL[2], STEEL[3]], m)
    # 빛 속에 비치는 먼 기둥
    for wx in (-240, 240):
        for z in (6.5, 4.8):
            px, r = VX + wx / z, 15 / z
            lay(cv, np.clip(np.floor(3.4 - q * 3.6), 0, 2), [NIGHT[2], NIGHT[3], STEEL[1]], m & (np.abs(x - px) < r))
    # 떠다니는 먼지
    g = rng(5617)
    for _ in range(26):
        a, b = int(g.normal(246, 34)), int(g.integers(30, 72))
        if m[b, min(max(a, 0), BW - 1)]:
            cv.px(a, b, STEEL[4])


def ceiling(cv: Cv) -> None:
    """올려다본 마루판. 판은 안쪽으로 길게 놓여 소실점으로 모이고, 몇 군데 벌어진 틈으로 하늘이 샌다"""
    x, y = mesh(BW, BH)
    d = np.maximum(VY - y, 0.6)
    z = CEIL / d
    u = (x - VX) / d * CEIL
    k = np.floor(u / 30).astype(int)
    tone = rng(5601).random(400)[(k + 200) % 400] - 0.5
    grain = fbm(u + 900, z * 14, 5, 9, 5602, 2) - 0.5
    lev = 3.5 + tone * 1.5 + grain * 2.0 - np.abs(z - 1.9) * 0.55 - np.clip((9 - y) / 4, 0, 3)
    ramp = [INK, HAIR[0], ROCK[0], HAIR[1], DIRT[0], ROCK[2]]
    gap = np.abs(u - np.round(u / 30) * 30) < 0.55 * z
    lay(cv, clean(np.clip(np.floor(np.where(gap, 0, lev)), 0, 5)), ramp, (y < VY - 8))
    # 벌어진 틈
    for q, a, b in ((-9, 4, 26), (-6, 7, 40), (-3, 14, 44), (4, 12, 44), (7, 5, 38), (10, 4, 24)):
        w = np.abs(u - q * 30)
        lay(cv, x * 0, [NIGHT[3]], (w < 0.95 * z + 1.6) & (y >= a) & (y < b))
        lay(cv, (y > a + 2) & (y < b - 5), [STEEL[2], STEEL[4]], (w < 0.5 * z + 0.4) & (y >= a) & (y < b))


def joist(cv: Cv, z: float, ramp: list[str], seed: int) -> None:
    """마루를 받친 멍에. 가운데쯤의 것은 부러져 달빛이 드는 구멍이 났다"""
    y0 = VY - CEIL / z
    h = 11 / z
    dy = int(y0) - 3
    one = Cv(BW, round(h) + 8)
    mid = y0 + h / 2 - dy
    kw = dict(bias=-0.6 + (len(ramp) - 5) * 0.3, round_=1.2, grain=0.7)
    if 2 < z < 6:
        timber(one, (-20, mid), (206 - 20 / z, mid), h / 2, ramp, seed, jag=(0, 30 / z), **kw)
        timber(one, (290 + 20 / z, mid), (BW + 20, mid), h / 2, ramp, seed + 50, jag=(30 / z, 0), **kw)
    else:
        timber(one, (-20, mid), (BW + 20, mid), h / 2, ramp, seed, **kw)
    seam(cv, one, 0, dy, ramp[0])


def pillar(cv: Cv, at: float, z: float, ramp: list[str], seed: int) -> None:
    """주춧돌에 선 기둥. 달빛이 드는 가운데 쪽 옆구리가 밝다"""
    r = 17 / z
    w, h = r * 1.55, 15 / z
    dx, dy = int(at - w) - 3, int(VY - CEIL / z)
    cx, top, foot = at - dx, 8 / z, VY + DOWN / z - dy
    size = (round(w * 2) + 8, round(foot) + 3)
    one = Cv(*size)
    timber(one, (cx, top), (cx, foot - 6 / z), r, ramp, seed, bias=-0.2 + (len(ramp) - 5) * 0.3, grain=1.0 if z < 3 else 0.5)
    if at < VX and z < 3:
        # 오른쪽 옆구리로 드는 달빛
        a = alpha(one)
        edge = a & ~np.roll(a, -max(1, round(1.6 / z)), 1)
        lay(one, np.zeros(a.shape), [STEEL[2] if z < 2 else STEEL[1]], edge)
    seam(cv, one, dx, dy, ramp[0])
    one = Cv(*size)
    stones = [HAIR[1], ROCK[2], IVORY[0], ROCK[4], IVORY[1]] if z < 2 else [ramp[0], ramp[1], ramp[2], STEEL[0], STEEL[1]]
    t = foot - h
    one.poly([(round(cx - w * 0.86), round(t)), (round(cx + w * 0.86), round(t)), (round(cx + w), round(t + h * 0.3)), (round(cx + w * 0.96), round(foot)), (round(cx - w * 0.96), round(foot)), (round(cx - w), round(t + h * 0.3))], stones[2])
    one.poly([(round(cx - w * 0.86), round(t)), (round(cx + w * 0.86), round(t)), (round(cx + w), round(t + h * 0.3)), (round(cx - w), round(t + h * 0.3))], stones[4])
    # 쪼아 낸 돌의 앞면. 오른쪽과 아래로 갈수록 어둡고 경계는 돌결을 따라 들쭉날쭉하다
    x, y = mesh(*size)
    rough = fbm(x, y, 5, 3, seed + 7, 2) - 0.5
    lev = 2.5 - (x - cx) / w * 1.3 - (y - t - h * 0.65) / h * 1.6 + rough * 2.6
    lay(one, clean(np.clip(np.floor(lev), 0, 3), 2), stones[:4], alpha(one) & (y > round(t + h * 0.3)))
    if z < 2:
        one.line([(round(cx - w), round(t + h * 0.3)), (round(cx + w), round(t + h * 0.3))], stones[3])
    seam(cv, one, dx, dy, ramp[0])


def coil(cv: Cv) -> None:
    """가마니 산 위에 똬리를 튼 그림자. 뒤의 달빛에 윤곽만 드러나고 등의 엽전 비늘과 눈만 반짝인다"""
    w, h = 130, 66
    x, y = mesh(w, h)
    dx, dy = 175, 27
    body, rimc = [NIGHT[0], HAIR[0], ROCK[0]], STEEL[4]
    # 치켜든 꼬리 끝
    one = Cv(w, h)
    for a, b, r in smooth([(100, 54, 6.0), (112, 50, 4.6), (117, 41, 3.0), (114, 34, 1.2)], 10):
        one.oval(round(a - r), round(b - r), round(r * 2), round(r * 2), HAIR[0])
    m = alpha(one)
    lay(one, x * 0, [STEEL[3]], m & ~np.roll(m, 1, 1) | m & ~np.roll(m, 1, 0))
    seam(cv, one, dx, dy, NIGHT[0])
    for k, (cx, cy, rx, ry) in enumerate(((63, 51, 50, 9.6), (64, 40, 36, 8.8))):
        one = Cv(w, h)
        nx, ny = (x - cx) / rx, (y - cy) / ry
        m = np.abs(nx) ** 2.4 + np.abs(ny) ** 2.2 < 1
        lay(one, np.clip(np.floor(1.6 - ny * 1.3), 0, 2), body, m)
        lay(one, x * 0, [STEEL[1]], m & ~np.roll(m, 1, 0))
        lay(one, x * 0, [rimc], m & ~np.roll(m, 1, 0) & (np.abs(nx + 0.1) < 0.72))
        # 엽전 무늬. 띄엄띄엄 어긋나게 두고 빛이 드는 쪽만 밝다
        for f in ((-0.72, -0.34, 0.06, 0.46, 0.8), (-0.66, -0.26, 0.24, 0.66))[k]:
            px, py = round(cx + f * rx), round(cy + ry * 0.4 * math.sqrt(1 - f * f))
            a, b = (BRASS[1], BRASS[0]) if abs(f) < 0.6 else (BRASS[0], DIRT[0])
            one.grid(px - 3, py - 2, [".aaaa.", "aa..ab", "aa..ab", ".abbb."], {"a": a, "b": b})
        seam(cv, one, dx, dy, NIGHT[0])
    king_shadow(cv, dx, dy)


def king_shadow(cv: Cv, dx: int, dy: int) -> None:
    """업구렁이의 머리 그림자. 싸움에 나오는 왕과 같은 이로 보이게 둥근 볼, 남바위, 반쯤 감은 눈, 열쇠를 갖춘다"""
    w, h = 130, 66
    x, y = mesh(w, h)
    one = Cv(w, h)
    # 볼이 처진 얼굴과 두툼한 턱
    one.poly([(39, 17), (41, 11), (47, 6), (56, 4), (68, 5), (75, 14), (74, 26), (68, 32), (57, 34), (48, 31), (42, 26), (39, 21)], HAIR[0])
    m = alpha(one)
    lay(one, x * 0, [ROCK[0]], m & (y > 24) & (np.hypot((x - 57) / 17, (y - 20) / 13) < 1))
    lay(one, x * 0, [STEEL[4]], m & ~np.roll(m, 1, 0) & (x < 60))
    lay(one, x * 0, [STEEL[3]], m & ~np.roll(m, 1, 1) & (y < 26))
    one.line([(41, 20), (45, 24), (53, 26), (61, 25), (66, 21), (68, 18)], NIGHT[0]).line([(45, 25), (53, 27), (61, 26)], HAIR[2])
    # 내리깐 눈. 눈꺼풀이 반을 덮는다
    for ex in (43, 57):
        one.grid(ex, 14, ["kkkkkkkk", "kaaIIaak", ".baIIab.", "..bbbb.."], {"k": HAIR[2], "a": BRASS[3], "b": BRASS[2], "I": INK})
    seam(cv, one, dx, dy, NIGHT[0])
    # 남바위. 빛을 등져 어둡고 가장자리의 털만 희끗하다
    one = Cv(w, h)
    one.poly([(48, 7), (52, 3), (59, 1), (70, 1), (79, 5), (84, 13), (85, 32), (82, 35), (75, 35), (73, 28), (72, 18), (67, 11), (58, 8), (49, 9)], HAIR[1])
    m = alpha(one)
    lay(one, x * 0, [HAIR[0]], m & (x > 79))
    lay(one, x * 0, [STEEL[4]], m & ~np.roll(m, 1, 0) & (y < 14))
    lay(one, x * 0, [STEEL[3]], m & ~np.roll(m, -1, 1) & (x > 78))
    one.line([(49, 8), (58, 7), (67, 10), (72, 17), (74, 28), (76, 34), (82, 34)], IVORY[1], 3).line([(50, 9), (58, 9), (66, 12), (71, 19), (73, 29)], IVORY[0])
    one.rect(76, 10, 3, 3, BRASS[1]).px(77, 11, RED[1]).rect(79, 21, 3, 3, BRASS[1]).px(80, 22, RED[1])
    # 앞의 술과 옥구슬
    one.poly([(47, 7), (51, 2), (56, 0), (57, 3), (52, 7)], RED[1]).line([(48, 5), (51, 2), (55, 1)], RED[2]).rect(57, 0, 3, 3, PAL["teal"][2])
    seam(cv, one, dx, dy, NIGHT[0])
    # 목에 건 열쇠 꾸러미
    one = Cv(w, h)
    one.oval(57, 34, 7, 7, BRASS[2]).rect(59, 36, 3, 3, INK).px(58, 35, BRASS[3])
    for a, s in ((58, -1), (62, 1)):
        one.rect(a, 41, 2, 7, STEEL[3]).rect(a + (2 if s > 0 else -2), 44, 2, 1, STEEL[3]).rect(a + (2 if s > 0 else -2), 47, 2, 1, STEEL[3])
    seam(cv, one, dx, dy, NIGHT[0])


def far(cv: Cv) -> None:
    """마루 밑의 깊은 안쪽"""
    x, y = mesh(BW, BH)
    # 뚫린 마루 구멍으로 쏟아진 달빛이 먼지에 번진다
    n = fbm(x, y, 26, 12, 5610, 3) - 0.5
    d = np.hypot((x - 240) / 118, (y - 44) / 62)
    lev = 6.6 - d * 6.4 + n * 1.5
    lay(cv, clean(np.clip(np.floor(lev), 0, 5), 2), HAZE, y < HORIZON + 6)
    # 멀리까지 이어진 흙바닥
    u = (x - VX) / np.maximum(y - VY, 1) * 60
    lev = np.clip((y - 78) / 9, 0, 3.2) + (fbm(u, 4000 / np.maximum(y - VY, 1), 14, 9, 5611, 2) - 0.5) * 2.4
    lay(cv, clean(np.clip(np.floor(lev), 0, 4), 2), [NIGHT[0], HAIR[0], ROCK[0], HAIR[1], ROCK[1]], (y >= 78) & (y < HORIZON + 6))


def rick(cv: Cv, x0: float, foot: float, tiers: tuple[tuple[float, int], ...], w: float, h: float, ramp: list[str], seed: int, bias: float) -> None:
    """층층이 쌓은 가마니. tiers는 층마다 (왼쪽으로 민 거리, 개수)"""
    top = int(foot - len(tiers) * (h - 1.4)) - 3
    one = Cv(round(max(dx + n * (w - 1) for dx, n in tiers)) + 8, round(foot) - top + 3)
    for k, (dx, n) in enumerate(tiers):
        for i in range(n):
            j = (i * 2 + k) % 5
            bale(one, 3 + dx + i * (w - 1), foot - top - (k + 1) * (h - 1.4) + (j % 2) * 0.6, w, h, seed + k * 20 + i, bias + k * 0.35 - (j == 3) * 0.5, ramp=ramp, line=ramp[0], ropes=(0.25, 0.75))
    seam(cv, one, round(x0) - 3, top, ramp[0])


def ground(cv: Cv) -> None:
    """볏짚이 깔린 마당. 가운데는 밟혀 잔잔하고, 마루 틈으로 떨어진 빛이 소실점 쪽으로 길게 눕는다"""
    x, _ = mesh(BW, BH)
    u, v, y = ground_uv()
    calm = np.clip(1.35 - ((x - 240) / 205) ** 2 - ((y - 176) / 70) ** 2, 0, 1)
    n = fbm(u, v, 20, 3.6, 5701, 3) - 0.5
    fine = fbm(u, v, 5, 1.1, 5702, 2) - 0.5
    slat = (x - VX) / np.maximum(y - VY, 1) * 100
    ray = np.zeros(x.shape)
    for c, w in ((-162, 5), (-104, 4), (-40, 4), (44, 4), (100, 5), (156, 4)):
        ray = np.maximum(ray, np.clip(1.5 - np.abs(slat - c + n * 5) / w, 0, 1))
    away = np.clip(np.hypot((x - 240) / 250, (y - 168) / 82) - 0.62, 0, 1)
    lev = 3.55 + n * (2.4 - calm * 1.7) + fine * (1.6 - calm * 1.2) - away * 4.4
    lev = np.where(y < 107 + n * 14, lev - 1, lev)
    lay(cv, clean(np.clip(np.floor(lev), 0, 4), 2), BG_STRAW, y >= HORIZON)
    # 흙이 드러난 자리와 달빛이 누운 자리는 밝기를 거의 올리지 않고 빛깔만 식힌다
    bare = fbm(u, v, 13, 2.6, 5703, 3) - 0.5
    lay(cv, x * 0, [ROCK[3]], clean((((bare > 0.085) | (ray * 0.8 + bare * 2.2 > 0.62)) & (lev >= 3)).astype(float), 2).astype(bool) & (y >= 110))
    # 흩어진 볏짚. 가까울수록 길고 굵다. 가운데에는 밝기가 가까운 것만 둔다
    r = rng(5710)
    yy = 107.0
    while yy < BH + 4:
        s = (yy - 60) / 45
        xx = r.uniform(-10, 0)
        while xx < BW:
            px, py = int(xx), min(BH - 1, int(yy + r.uniform(-1.5, 1.5) * s))
            c = calm[py, min(max(px, 0), BW - 1)]
            if r.random() < 0.62 - c * 0.30:
                ln, a = s * r.uniform(2.6, 5.6), r.uniform(-0.34, 0.34)
                q = [(px, py), (round(px + ln * math.cos(a)), round(py + ln * math.sin(a)))]
                dark = lev[py, min(max(px, 0), BW - 1)] < 2
                col = (ROCK[3], DIRT[2], ROCK[2]) if dark else (PAPER[0], DIRT[3], PAPER[0]) if c > 0.45 else (PAPER[1], PAPER[0], PAPER[2])
                cv.line([(i, j + 1) for i, j in q], ROCK[1] if dark else ROCK[2])
                cv.line(q, col[int(r.integers(3))])
            xx += (4 + s * 5) * r.uniform(0.5, 1.5)
        yy += 1.6 + s * 1.7


def drift(cv: Cv, cx: float, foot: float, half: float, tall: float, seed: int) -> None:
    """귀퉁이에 쓸려 쌓인 짚 더미"""
    x, y = mesh(cv.w, cv.h)
    q = np.clip(np.abs(x - cx) / half, 0, 1)
    top = foot - tall * (1 - q**1.8) + (fbm(x, x * 0, 5, 9, seed, 2) - 0.5) * 5
    lev = 4.6 - (x - cx) / half * 0.8 - (y - top) / tall * 3.0 + (fbm(x + y * 0.8, y * 3 - x, 8, 4, seed + 1, 2) - 0.5) * 3.4
    one = lay(Cv(cv.w, cv.h), clean(np.clip(np.floor(lev), 0, 6)), STRAW, (y >= top) & (y <= foot) & (q < 1))
    r = rng(seed)
    for k in range(round(half * tall / 14)):
        a = r.uniform(-0.94, 0.94)
        px, t = cx + a * half, foot - tall * (1 - abs(a) ** 1.8)
        py = r.uniform(t - 1, t + (foot - t) * 0.75)
        ln, sl = r.uniform(7, 15), r.uniform(-0.45, 0.45) + a * 0.35
        c = STRAW[(6, 5, 4, 1, 5, 2)[k % 6] - (py > t + tall * 0.4 and k % 2)]
        one.line([(round(px - ln / 2), round(py - sl * ln / 2)), (round(px + ln / 2), round(py + sl * ln / 2))], c)
    over(cv, one)


def bg() -> Cv:
    cv = Cv(BW, BH)
    cv.rect(0, 0, BW, BH, INK)
    far(cv)
    ceiling(cv)
    ground(cv)
    x, y = mesh(BW, BH)
    # 먼 기둥 줄. 멀리서부터 멍에, 기둥 순서로 겹친다
    for i, (z, ramp) in enumerate(DEPTHS):
        if z < 2:
            break
        if i == 3:
            # 양옆 어둠에 잠긴 가마니, 마루 틈의 빛줄기, 구멍에서 쏟아지는 달빛
            rick(cv, 8, 101, ((0, 4), (9, 3), (18, 2)), 25, 11, DARK_STRAW, 5660, -0.2)
            rick(cv, 374, 101, ((0, 4), (13, 3), (26, 2)), 25, 11, DARK_STRAW, 5670, -0.5)
            beams(cv, [(126, 30, 92, 104, 6), (164, 34, 150, 84, 4), (342, 34, 328, 84, 4), (412, 28, 384, 104, 7), (452, 24, 430, 100, 5)])
            moonfall(cv)
        joist(cv, z, ramp, 5620 + i)
        for k, wx in enumerate((-560, -240, 240, 560)):
            cx = VX + wx / z
            if -20 < cx < BW + 20:
                pillar(cv, cx, z, ramp, 5630 + i * 4 + k)
    # 가마니 산과 그 위의 그림자
    cv.oval(118, 98, 250, 14, ROCK[0])
    rick(cv, 128, 107, ((0, 8), (15, 7), (34, 6)), 28, 12.5, DIM_STRAW, 5680, 0.75)
    coil(cv)
    # 가마니에서 흘러 발치에 쌓인 짚
    drift(cv, 126, 112, 34, 12, 5722)
    drift(cv, 356, 112, 34, 12, 5723)
    # 앞쪽 기둥
    for i, (z, ramp) in enumerate(DEPTHS):
        if z > 2:
            continue
        joist(cv, z, ramp, 5620 + i)
        for k, wx in enumerate((-240, 240)):
            cx = VX + wx / z
            foot = VY + DOWN / z
            cv.oval(round(cx - 28 / z), round(foot - 5 / z), round(66 / z), round(10 / z), ROCK[0])
            pillar(cv, cx, z, ramp, 5640 + i * 4 + k)
    # 맨 위는 한 빛깔로 잠근다
    dark = np.round(4 + fbm(x, x * 0, 8, 9, 5695, 2)[0] * 4)[None, :]
    lay(cv, x * 0, [INK], y < dark)

    def near(one: Cv, px: int, py: int) -> None:
        cv.oval(px + 1, py + one.h - 4, one.w - 2, 6, ROCK[0])
        paste_in(cv, one, px, py)
    ps = props()
    # 앞 기둥의 못에 걸린 허물
    paste_in(cv, slough(0, stake=False), 82, 34)
    near(ps[f"{ID}_beam"], 435, 134)
    near(ps[f"{ID}_coins"], 14, 150)
    drift(cv, 2, BH + 8, 66, 44, 5720)
    drift(cv, 478, BH + 8, 66, 44, 5721)
    near(ps[f"{ID}_nest"], 38, 204)
    near(ps[f"{ID}_jar"], 408, 200)
    return cv


# ---------------------------------------------------------------- 예시 화면과 검사

PLAN = ["####################", "####################", "####............####", "###..............###", "###..............###", "#.................##",
        "#......####.......##", "#......####.......##", "#.................##", "##...............###", "###......##.....####", "####################", "####################"]
# 몹 그림이 아직 없을 때 대신 세우는 것
MOBS = f"mobs_{ID}.png" if (OUT / f"mobs_{ID}.png").exists() else "mobs_ratden.png"
KING = ("boss_housesnake.png", 128) if (OUT / "boss_housesnake.png").exists() else ("boss_moleking.png", 112)


def mob(k: int) -> Image.Image:
    rows = Image.open(OUT / MOBS).height // 48
    return cell(MOBS, 0, k % rows, 48, 48)


def demo(ts: dict[str, Cv], ps: dict[str, Cv]) -> Cv:
    ch, cw = len(PLAN), len(PLAN[0])
    cv = Cv(cw * T, ch * T)
    r = rng(5900)
    solid = lambda i, j: not (0 <= i < cw and 0 <= j < ch) or PLAN[j][i] == "#"
    dark = Image.new("RGBA", cv.im.size, (0, 0, 0, 0))
    for j in range(ch):
        for i in range(cw):
            if solid(i, j):
                name = f"base{r.integers(3)}" if not solid(i, j + 1) else f"face{r.integers(3)}" if not solid(i, j + 2) else f"top{r.integers(2)}"
            else:
                name = f"extra{r.integers(2)}" if r.random() < 0.07 else f"floor{r.integers(6)}"
                for hit, box in ((solid(i, j - 1), (T, 5)), (solid(i - 1, j), (2, T))):
                    if hit:
                        dark.paste((24, 16, 16, 82), (i * T, j * T, i * T + box[0], j * T + box[1]))
            cv.paste(ts[f"{ID}_{name}"], i * T, j * T)
    cv.im.alpha_composite(dark)
    put = [(ps[f"{ID}_{n}"].im, i, j) for n, i, j in (
        ("seat", 13.5, 3), ("beam", 4, 3), ("slough0", 8, 3), ("slough1", 1, 6), ("nest", 5, 5), ("jar", 2, 8), ("sacks", 16, 8), ("coins", 11, 9),
        ("nest", 14, 9), ("sacks", 6, 10), ("jar", 12, 10), ("coins", 4, 6))]
    put += [(gate().im, 6, 2), (chest(False).im, 9, 8)]
    put += [(cell("heroes_field.png", 0, k * 3, 48, 48), i, j) for k, (i, j) in enumerate(((9, 4), (9, 5), (3, 7), (8, 9)))]
    put += [(mob(k), i, j) for k, (i, j) in enumerate(((5, 7), (6, 4), (14, 7), (10, 10), (12, 6)))]
    king = cell(KING[0], 0, 0, KING[1], 112)
    put.append((king, 13.5, 4))
    for im, i, j in sorted(put, key=lambda q: q[2]):
        px, py = round(i * T) + 12, j * T + 21
        if im.size == (48, 48):
            shade_oval(cv, px, py, 18, 6)
            py += 3
        elif im is king:
            shade_oval(cv, px, py, 56, 12)
            py += 2
        paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - im.width // 2, py - im.height + 1)
    return cv


def battle(back: Cv, king: int) -> Cv:
    """king이 0보다 작으면 몹 다섯, 아니면 그 모습의 왕"""
    cv = back.copy()
    who = [(cell("heroes_battle.png", 0, k, 64, 64), px, py, 32, 61) for k, (px, py) in enumerate(((190, 150), (198, 212), (128, 134), (136, 194)))]
    if king < 0:
        who += [(mob(k), px, py, 24, 45) for k, (px, py) in enumerate(((280, 150), (272, 212), (336, 136), (332, 178), (376, 220)))]
    else:
        who.append((cell(KING[0], king, 0, KING[1], 112), 318, 196, 68, 110))
    for im, px, py, ox, oy in sorted(who, key=lambda q: q[2]):
        shade_oval(cv, px, py, 60 if oy == 110 else 26, 14 if oy == 110 else 8)
        paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - ox, py - oy)
    return cv


def gather(out: Path, names: list[str]) -> None:
    """미리보기를 두 줄로 모아 한 장(all.png)에 담는다"""
    ims = [Image.open(out / f"{n}.png") for n in names]
    cols = [ims[0::2], ims[1::2]]
    big = Image.new("RGB", (sum(max(i.width for i in c) + 12 for c in cols), max(sum(i.height + 12 for i in c) for c in cols)), rgba(NIGHT[1])[:3])
    x = 0
    for c in cols:
        y = 0
        for im in c:
            big.paste(im, (x, y))
            y += im.height + 12
        x += max(i.width for i in c) + 12
    big.save(out / "all.png")


SIZES = {"nest": (34, 25), "slough0": (28, 48), "slough1": (28, 48), "jar": (34, 38), "sacks": (48, 38), "beam": (42, 50), "coins": (28, 20), "seat": (128, 110)}


def main() -> None:
    ts, ps, back = tiles(), props(), bg()
    tim, tpos = atlas(ts, width=264, pad=1)
    pim, ppos = atlas(ps, width=160, pad=1)
    if len(sys.argv) > 1:
        out = Path(sys.argv[1])
        preview(tim, out / "tiles.png", 4, bg="#ffffff")
        preview(pim, out / "props.png", 6, bg=ROCK[2])
        preview(back.im, out / "bg.png", 3)
        preview(battle(back, -1).im, out / "battle.png", 3)
        preview(battle(back, 0).im, out / "battle_king.png", 3)
        preview(demo(ts, ps).im, out / "map.png", 3)
        gather(out, ["map", "battle", "bg", "battle_king", "props", "tiles"])
    want = {f"{ID}_{k}{i}" for k, n in (("top", 2), ("face", 3), ("base", 3), ("floor", 6), ("extra", 2)) for i in range(n)}
    if want != set(ts):
        raise ValueError(f"타일 이름이 규격과 다름 {want ^ set(ts)}")
    for n, c in ts.items():
        if not alpha(c).all() or (c.w, c.h) != (T, T):
            raise ValueError(f"타일 {n}: 빈 픽셀 또는 크기 오류")
    if {n: (c.w, c.h) for n, c in ps.items()} != {f"{ID}_{n}": s for n, s in SIZES.items()}:
        raise ValueError("소품 이름 또는 크기가 규격과 다름")
    for n, c in ps.items():
        ys = np.nonzero(alpha(c).any(1))[0]
        if len(ys) == 0 or c.h - 1 - ys[-1] > 2:
            raise ValueError(f"소품 {n}: 비었거나 아래 여백이 2px 초과")
        if clipped(c):
            raise ValueError(f"소품 {n}: 캔버스 끝에서 잘림")
    if not alpha(back).all() or (back.w, back.h) != (BW, BH):
        raise ValueError(f"bg_{ID}: 빈 픽셀 또는 크기 오류")
    flat_top(back, f"bg_{ID}")
    for im, n in ((tim, "tiles"), (pim, "props"), (back.im, "bg")):
        check(im, f"{n}_{ID}")
    save(tim, f"tiles_{ID}.png", tpos)
    save(pim, f"props_{ID}.png", ppos)
    save(back.im, f"bg_{ID}.png")


if __name__ == "__main__":
    main()
