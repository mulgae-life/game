"""늑대 골(wolfden)의 타일, 소품, 전투 배경을 그린다.

실행: python3 tools/art/place_wolfden.py [미리보기 폴더]
- 출력: public/assets/의 tiles_wolfden·props_wolfden(png, json)와 bg_wolfden.png
- 미리보기 폴더를 주면 확대 그림, 예시 지도, 예시 싸움을 그곳에 저장
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from pix import INK, OUT, PAL, Cv, atlas, preview, save
from region_goblin import ear, leaf, moss_noise, shade_oval
from world import (BH, BW, HORIZON, T, alpha, check, clean, clipped, fbm, flat_top, foliage, ground_uv, ink, lay, mesh, paste_in,
                   pebble, rim, rng, spots, stone, tile_noise, tube, vnoise)

DIRT, ROCK, HAIR, STEEL, IVORY = PAL["dirt"], PAL["rock"], PAL["hair"], PAL["steel"], PAL["ivory"]
PAPER, NIGHT, LEAF, TEAL, LACQ = PAL["paper"], PAL["night"], PAL["leaf"], PAL["teal"], PAL["lacquer"]
BRASS, RED, FIRE, FOX = PAL["brass"], PAL["red"], PAL["fire"], PAL["fox"]

# 어두운 색에서 밝은 색 순서
GREY = [NIGHT[0], STEEL[0], STEEL[1], IVORY[0], STEEL[2], STEEL[3]]
SLAB = [NIGHT[0], STEEL[0], STEEL[1], STEEL[2], IVORY[1], STEEL[3], IVORY[2]]
STRAW = [HAIR[2], ROCK[3], ROCK[4], ROCK[5], PAPER[2]]
WOOD = [HAIR[0], HAIR[1], DIRT[0], HAIR[2], ROCK[4], ROCK[5]]
PELT = [HAIR[0], DIRT[0], DIRT[0], DIRT[1], DIRT[2], DIRT[3]]
BONE = [HAIR[2], IVORY[1], IVORY[2], IVORY[3]]

IDS = ("top", 2), ("face", 3), ("base", 3), ("floor", 6), ("extra", 2), ("path", 4)
SIZES = {"reed0": (28, 40), "reed1": (28, 40), "bones": (34, 24), "den": (50, 42), "pole": (30, 54), "sign": (28, 36),
         "fire0": (26, 30), "fire1": (26, 30), "fire2": (26, 30), "seat": (150, 118)}

Pt = tuple[float, float]


def over(cv: Cv, one: Cv, line: str = INK) -> Cv:
    """이미 있는 그림 위에 얹는다. 겹치는 자리에는 line 색 테두리를 두른다"""
    lay(cv, np.zeros((cv.h, cv.w)), [line], alpha(one.copy().outline(line)) & alpha(cv) & ~alpha(one))
    return cv.paste(one, 0, 0)


# ---------------------------------------------------------------- 타일

TUFTS = [["..l.", "l.ml", "mlm.", ".md."], [".l..", ".ml.l", "l.mm.", ".mdm."], ["...l", "l.lm", "mlm.", ".dd."], ["..l", "lml", "md."], [".l", "lm", "d."]]


def tuft(cv: Cv, x: int, y: int, k: int, cols: tuple[str, str, str]) -> None:
    cv.grid(x, y, TUFTS[k % len(TUFTS)], {"l": cols[0], "m": cols[1], "d": cols[2]})


def turf(var: int) -> Cv:
    """달빛에 은빛이 도는 마른 풀밭. 바람에 쓸린 풀결이 모두 오른쪽으로 눕는다"""
    cv = Cv(T, T).rect(0, 0, T, T, IVORY[1])
    # 누운 풀 사이로 비치는 흙. 잡음 얼룩은 타일 끝에서 끊겨 바둑판이 되므로 짧은 결을 흩뿌린다
    own = rng(6011, var)
    for i, (x, y) in enumerate(spots(6020 + var, 8, 0, T - 1, 5)):
        ln = int(own.integers(4, 8))
        for j, (off, cut) in enumerate(((0, 2), (1, 0), (3, 3))[: 2 + i % 2]):
            x0 = min(x, T - ln - 2) + off
            cv.rect(max(0, x0), min(y + j, T - 1), min(ln - cut + off // 2, T - x0), 1, ROCK[4])
    for i, (x, y) in enumerate(spots(6040 + var, 7, 1, T - 4, 6)):
        # 짧게 누운 풀잎 하나. 등은 밝고 배는 그늘진다
        cv.dots([(x, y + 2), (x + 1, y + 1), (x + 2, y + 1)], ROCK[3]).dots([(x + 1, y), (x + 2, y), (x + 3, y - 1)][: 2 + i % 2], ROCK[5])
    for i, (x, y) in enumerate(spots(6060 + var, 2 + var % 2, 1, T - 5, 9)):
        tuft(cv, x, y, i + var, (PAPER[2], PAPER[1], ROCK[3]) if (i + var) % 2 == 0 else (IVORY[2], ROCK[5], ROCK[3]))
    if var in (0, 2):
        x, y = spots(6080 + var, 1, 2, T - 6, 9)[0]
        pebble(cv, x, y, [ROCK[3], STEEL[1], STEEL[2], STEEL[3]], big=var == 2)
    return cv


PAW = ["..d.d..", "..d.d..", "d.....d", "d.ddd.d", ".ddddd.", ".dd.dd."]


def extra(var: int) -> Cv:
    cv = turf(6 + var)
    if var == 0:
        # 물어뜯다 둔 뼈다귀
        cv.grid(3, 8, ["...............kk.", "..............kwwk", ".............kwwwi", ".kk.........kwwwik", "kwwk......kkwwikk.", "kwwwkkkkkwwwwik...",
                       ".kwwwwwwwwwiik....", "kwwwiiiiiikkk.....", "kwikkkkkkk........", ".kk..............."], {"w": IVORY[3], "i": IVORY[1], "k": HAIR[1]})
        return cv
    # 오른쪽 위로 이어지는 늑대 발자국
    for x, y in ((2, 16), (14, 11), (6, 2)):
        cv.rect(x + 1, y, 5, 6, ROCK[4]).grid(x, y, PAW, {"d": HAIR[2]})
    return cv


def lane(var: int, plain: bool = False) -> Cv:
    """짐승들이 다져 놓은 흙길"""
    cv = Cv(T, T)
    x, y = mesh(T, T)
    # 밝은 결은 타일 끝에 닿기 전에 잦아들어 네모난 자국이 남지 않는다
    n = vnoise(x / 6, y / 2.4, rng(6101, var).random((16, 16))) - (1 - np.minimum(rim(reach=8), 1)) ** 2 * 0.7
    lay(cv, clean((n > 0.62).astype(float), 2), [ROCK[3], HAIR[3]])
    for i, (x, y) in enumerate(spots(6110 + var, 4, 1, T - 6, 7)):
        if i == 0 and not plain and var % 2 == 0:
            pebble(cv, x, y, [HAIR[2], STEEL[1], STEEL[2], IVORY[1]], big=var == 0)
        else:
            cv.line([(x, y), (x + 2 + i % 3, y)], HAIR[2]).line([(x + 1, y + 1), (x + 2 + i % 2, y + 1)], ROCK[4])
    if var == 3 and not plain:
        cv.grid(8, 9, PAW, {"d": HAIR[2]})
    return cv


def lane_edge(mask: int) -> Cv:
    """억새 뿌리가 덮고 들어온 길. mask 1 위, 2 오른쪽, 4 아래, 8 왼쪽"""
    cv, g = lane(mask % 4, plain=True), turf(mask % 6)
    x, y = mesh(T, T)
    wob = 3.4 + (tile_noise(6, 6133, mask) - 0.5) * 7
    near = np.full(x.shape, 99.0)
    for bit, d in ((1, y), (2, T - 1 - x), (4, T - 1 - y), (8, x)):
        if mask & bit:
            near = np.minimum(near, d)
    # 두 변이 만나는 모서리는 둥글린다
    for bits, (cx, cy) in ((3, (16, 7)), (6, (16, 16)), (12, (7, 16)), (9, (7, 7))):
        if mask & bits == bits:
            out = (np.sign(cx - 11) * (x - cx) > 0) & (np.sign(cy - 11) * (y - cy) > 0)
            near = np.where(out, np.minimum(near, 8 - np.hypot(x - cx, y - cy)), near)
    grass = clean((near < wob).astype(float), 2) > 0
    lay(cv, x * 0, [HAIR[2]], ~grass & (near < wob + 1.2))
    arr, top = np.array(cv.im), np.array(g.im)
    arr[grass] = top[grass]
    cv.im = Image.fromarray(arr, "RGBA")
    lay(cv, x * 0, [HAIR[2]], ~grass & (np.roll(grass, 1, 0) | np.roll(grass, 1, 1)) & (x > 0) & (y > 0))
    # Cv.d는 옛 그림을 가리키므로 풀은 grid(px)로만 찍는다
    for i, (tx, ty) in enumerate(spots(6150 + mask, 40, 1, T - 5, 4)):
        if abs((near - wob)[ty + 2, tx + 1]) < 1.6:
            tuft(cv, tx, ty, i, (PAPER[2], PAPER[1], HAIR[2]) if i % 2 else (IVORY[2], ROCK[5], HAIR[2]))
    return cv


def wall_top(var: int) -> Cv:
    """벼랑 위에 바람을 맞아 누운 억새밭. 이삭이 달빛에 흐리게 빛난다"""
    cv = Cv(T, T).rect(0, 0, T, T, HAIR[0])
    r, own = rng(6210), rng(6211, var)
    pts: list[tuple[int, int]] = []
    # 맞은편 끝까지 셈한 거리로 자리를 골라 타일 이음에 빈 줄이 생기지 않는다
    for _ in range(3000):
        p = (int(r.integers(T)), int(r.integers(T)))
        if all(math.hypot(min(abs(p[0] - q[0]), T - abs(p[0] - q[0])) * 0.62, min(abs(p[1] - q[1]), T - abs(p[1] - q[1]))) >= 3.1 for q in pts):
            pts.append(p)
    for i, (x, y) in enumerate(sorted(pts, key=lambda q: q[1])):
        ln = 6 + i % 3
        tone = [0, 1, 0, 0, 2, 0, 1, 0, 0, 0, 1][i % 11]
        if x + ln < T - 2 and x > 1 and 4 < y < T - 3:
            x, y = x + int(own.integers(-1, 2)), y + int(own.integers(-1, 2))
            tone = int(own.choice([0, 0, 0, 0, 1, 1, 2]))
        back, under = [(HAIR[1], STEEL[0]), (ROCK[1], HAIR[1]), (HAIR[2], HAIR[1])][tone]
        for k in range(ln):
            up = min(k, 2) - (k == ln - 1)
            cv.px((x + k) % T, (y - up) % T, back)
            if 1 < k < ln - 1:
                cv.px((x + k) % T, (y - up + 1) % T, under)
    return cv


# 층마다 다른 돌의 이음 자리. 처음과 마지막 값은 모든 번호가 같아 옆 칸과 이어진다
CUTS = [
    [[3, 15], [9], [2, 13], [6, 19]],
    [[3, 11], [9, 18], [2, 16], [6]],
    [[3], [9, 15], [2, 10], [6, 14]],
]
LEDGE = [5, 13, 24, 32, 48]
EYES = 1


def cliff(var: int) -> tuple[Cv, Cv]:
    """층이 진 벼랑 두 칸(24x48)을 한 번에 그려 위아래 칸으로 나눈다"""
    h = T * 2
    cv = Cv(T, h)
    x, y = mesh(T, h)
    r = rng(6301, var)
    xs = np.arange(T)
    lines = []
    for b, base in enumerate(LEDGE):
        # 두 칸이 갈리는 가운데 층은 번호와 상관없이 같은 물결을 쓴다
        wave = rng(6302, b) if b == 2 else r
        knots = [0] + [float(v) for v in wave.uniform(-2.0, 2.0, 4)] + [0]
        lines.append(np.round(base + np.interp(xs, [0, 4, 9, 14, 19, 23], knots)))
    n = moss_noise(h, 6303, var)
    lev = np.zeros((h, T))
    for b in range(4):
        up, dn = lines[b][None, :], lines[b + 1][None, :]
        inside = (y >= up) & (y < dn)
        cuts = CUTS[var][b]
        tone_r, common = rng(6310 + b, var), rng(6311 + b)
        edge_tone = common.random()
        tones = [edge_tone] + [float(v) for v in tone_r.random(len(cuts) - 1)] + [edge_tone]
        lean = (y - up) * (0.16 if b % 2 else -0.14)
        q = x + np.round(lean * np.clip(np.minimum(x, T - 1 - x) / 4, 0, 1))
        k = np.searchsorted(np.array(cuts), q, side="right")
        left = np.array([cuts[-1] - T] + cuts)[k]
        right = np.array(cuts + [cuts[0] + T])[k]
        a = 3.2 + (np.array(tones)[k] - 0.5) * 1.5 - (y - up) / (dn - up) * 1.3 + (n - 0.5) * 1.5
        a = a + (q - left < 2) * 0.5 - (right - q < 3.5) * 0.9
        a = np.where((q - left < 1) & (y > up + 1) & (y - up < (dn - up) * (0.55 + 0.5 * np.array(tones)[k])), 0.9, a)
        a = np.where(y == up + 1, np.maximum(a, 3.2), a)
        a = np.where(y == up, np.where(right - q < 2, 3, 5), a)
        a = np.where(y >= dn - 1, 0, np.where(y >= dn - 2, np.minimum(a, 1.4), a))
        lev = np.where(inside, a, lev)
    lev = lev - np.interp(y, [0, 30, 48], [0, 0, 0.8]) * (lev < 4.5)
    lay(cv, clean(np.clip(np.floor(lev), 0, 5)), GREY)
    # 턱에 걸린 마른 풀
    for i, b in enumerate((1, 3)):
        gx = int(r.integers(3, T - 8))
        tuft(cv, gx, int(lines[b][gx + 1]) - 3, i + var, (ROCK[5], ROCK[4], HAIR[1]))
    if var == EYES:
        # 바위 틈에서 내다보는 눈 한 쌍
        cv.poly([(5, 21), (7, 15), (12, 13), (17, 15), (19, 21), (12, 22)], NIGHT[0])
        cv.line([(6, 15), (11, 12), (17, 14)], STEEL[3]).px(5, 17, STEEL[2]).px(4, 19, STEEL[1])
        for ex, d in ((7, 1), (14, -1)):
            cv.rect(ex, 17, 4, 2, BRASS[3]).px(ex + (0 if d > 0 else 3), 16, BRASS[2]).px(ex + (3 if d > 0 else 0), 19, BRASS[2])
            cv.rect(ex + (2 if d > 0 else 1), 17, 1, 2, INK)

    # 벼랑 끝에서 바람에 누워 늘어진 억새
    lip = [4] + [int(v) for v in r.integers(3, 7, 7)] + [4]
    top = np.round(np.interp(xs, np.linspace(0, T, 9), lip)).astype(int)
    for i in range(T):
        jag = int(top[i]) + (i * 7 + var * 3) % 5 % 3 - 1
        cv.rect(i, 0, 1, jag, HAIR[1] if i % 3 else ROCK[1]).rect(i, jag, 1, 2, NIGHT[0])
        cv.px(i, jag - 1, ROCK[4] if (i + var) % 3 else ROCK[3]).px(i, jag - 2, HAIR[2])
        cv.px(i, 0, HAIR[2] if (i + var) % 4 == 0 else HAIR[1])
    for i, (lx, ly) in enumerate(((0, 2), (4, 1), (8, 3), (12, 1), (16, 2))):
        cv.dots([(lx, ly + 3), (lx + 1, ly + 1), (lx + 2, ly), (lx + 3, ly), (lx + 1, ly + 2)], ROCK[3])
        cv.dots([(lx + 4, ly), (lx + 5, ly + 1), (lx + 6, ly + 2), (lx + 6, ly + 3)], ROCK[5] if (i + var) % 2 else IVORY[2]).dots([(lx + 4, ly + 1), (lx + 5, ly + 2), (lx + 5, ly + 3)], ROCK[4])

    # 발치의 부스러진 돌과 마른 풀
    foot = [44] + [int(v) for v in r.integers(42, 46, 5)] + [44]
    bot = np.round(np.interp(xs, np.linspace(0, T, 7), foot)).astype(int)
    for i in range(T):
        for j in range(int(bot[i]), h):
            cv.px(i, j, NIGHT[0] if j == bot[i] else HAIR[1] if j < 46 else HAIR[2])
    pebble(cv, int(r.integers(1, 8)), 42, [NIGHT[0], STEEL[1], STEEL[2], STEEL[3]], big=True)
    pebble(cv, int(r.integers(12, 19)), 43, [NIGHT[0], STEEL[1], IVORY[0], IVORY[1]], big=var == 2)
    for i, bx in enumerate((0, 5, 10, 15, 19)):
        tuft(cv, bx + var % 2, 44, i + var, (ROCK[5] if i % 2 else ROCK[4], ROCK[3], HAIR[1]))
    up_, dn_ = Cv(T, T), Cv(T, T)
    up_.paste(cv.im.crop((0, 0, T, T)), 0, 0)
    dn_.paste(cv.im.crop((0, T, T, h)), 0, 0)
    return up_, dn_


def tiles() -> dict[str, Cv]:
    out = {f"floor{i}": turf(i) for i in range(6)} | {f"extra{i}": extra(i) for i in range(2)} | {f"top{i}": wall_top(i) for i in range(2)}
    out |= {f"path{i}": lane(i) for i in range(4)} | {f"edge{i}": lane_edge(i) for i in range(1, 16)}
    for i in range(3):
        out[f"face{i}"], out[f"base{i}"] = cliff(i)
    return {f"wolfden_{k}": v for k, v in out.items()}


# ---------------------------------------------------------------- 소품 부품

def strata(x: np.ndarray, y: np.ndarray, cw: float, ch: float, seed: int, bend: float = 3.0) -> np.ndarray:
    """층층이 갈라진 바위의 밝기(대략 0~6). cw, ch는 돌 한 장의 어림 폭과 높이"""
    r = rng(seed)
    jit, tab, thick = r.random((64, 64)), r.random((64, 64)), r.random(64)
    v = (y + (fbm(x, y * 0, cw * 1.6, 9, seed + 1, 2) - 0.5) * bend) / ch + 20
    b = np.floor(v).astype(int)
    # 층의 두께를 들쭉날쭉하게
    cutv = b + (thick[b % 64] - 0.5) * 0.5
    b = np.where(v < cutv, b - 1, b)
    lo, hi = b + (thick[b % 64] - 0.5) * 0.5, b + 1 + (thick[(b + 1) % 64] - 0.5) * 0.5
    u = (x + (v - lo) * ch * 0.18 * np.where(b % 2, 1, -1)) / cw + 20 + jit[b % 64, 63]
    i = np.floor(u).astype(int)
    i = np.where(u < i + (jit[b % 64, i % 64] - 0.5) * 0.7, i - 1, i)
    left = i + (jit[b % 64, i % 64] - 0.5) * 0.7
    i2 = np.where(u >= i + 1 + (jit[b % 64, (i + 1) % 64] - 0.5) * 0.7, i + 1, i)
    left = np.where(i2 > i, i2 + (jit[b % 64, i2 % 64] - 0.5) * 0.7, left)
    right = i2 + 1 + (jit[b % 64, (i2 + 1) % 64] - 0.5) * 0.7
    dl, dr, dt, db = (u - left) * cw, (right - u) * cw, (v - lo) * ch, (hi - v) * ch
    lev = 3.1 + (tab[b % 64, i2 % 64] - 0.5) * 1.5 - (v - lo) / (hi - lo) * 1.3 + (fbm(x, y, 3.2, 2.4, seed + 2, 2) - 0.5) * 1.5
    lev = lev + (dl < 2.2) * 0.4 - (dr < 4) * 0.7
    lev = np.where((dl < 1) & (dt < (hi - lo) * ch * (tab[i2 % 64, b % 64] * 1.3 - 0.15)), 0.9, lev)
    lev = np.where(dt < 2, np.maximum(lev, 3.3), lev)
    lev = np.where((dt < 1) & (dr > 1.5), 5.2, lev)
    return np.where(db < 1, 0.2, lev)


def rock(cv: Cv, pts: list[Pt], cw: float, ch: float, seed: int, bias: np.ndarray | float = 0.0, ramp: list[str] = GREY) -> np.ndarray:
    """다각형 안을 층 진 바위로 채운다"""
    m = Cv(cv.w, cv.h)
    m.poly([(round(a), round(b)) for a, b in pts], INK)
    mask = alpha(m)
    x, y = mesh(cv.w, cv.h)
    lev = strata(x, y, cw, ch, seed) + bias
    # 왼쪽 위 테두리는 달빛, 오른쪽 테두리는 그늘
    pad = np.pad(mask, 1)
    up, lf, rt = pad[:-2, 1:-1], pad[1:-1, :-2], pad[1:-1, 2:]
    lev = np.where(mask & (~up | ~lf), np.maximum(lev, 4.2), lev)
    lev = np.where(mask & ~rt & up, np.minimum(lev, 1), lev)
    lay(cv, clean(np.clip(np.floor(lev), 0, len(ramp) - 1)), ramp, mask)
    return mask


def bone(cv: Cv, a: Pt, b: Pt, fat: int = 2, line: str = INK) -> None:
    """양 끝에 옹이가 둘씩 달린 뼈"""
    one = Cv(cv.w, cv.h)
    dx, dy = b[0] - a[0], b[1] - a[1]
    ln = math.hypot(dx, dy)
    nx, ny = -dy / ln * 1.6, dx / ln * 1.6
    one.line([(round(a[0]), round(a[1])), (round(b[0]), round(b[1]))], BONE[2], fat)
    for px, py in (a, b):
        for s in (-1, 1):
            one.oval(round(px + nx * s) - 1, round(py + ny * s) - 1, 3, 3, BONE[3] if s * ny < 0 or s * nx < 0 else BONE[2])
    one.line([(round(a[0]), round(a[1])), (round(b[0]), round(b[1]))], BONE[3])
    m = alpha(one)
    lay(one, np.zeros((cv.h, cv.w)), [BONE[1]], m & ~np.roll(m, -1, 0))
    over(cv, one, line)


def grass_at(cv: Cv, y: int, xs: tuple[int, ...], cols: tuple[str, str, str] = (ROCK[5], ROCK[4], HAIR[2])) -> None:
    for i, x in enumerate(xs):
        tuft(cv, x, y - i % 2, i, cols)


def bell(cv: Cv, x: int, y: int) -> None:
    """빼앗은 방울. (x, y)는 꼭지"""
    cv.grid(x - 3, y, ["..kkk..", ".kyybk.", "kyyybbk", "kywybok", "kkkkkkk", "kybkbok", ".kkkkk."], {"k": INK, "w": BRASS[3], "y": BRASS[2], "b": BRASS[1], "o": BRASS[0]})


# ---------------------------------------------------------------- 소품

# 이삭 줄 (밝기 단계, 길이, [(목 x, 목 y)]). 뒤에서 앞으로. 곧은 줄기 끝에서 모두 깃발처럼 오른쪽으로 눕혀 벌린 손가락처럼 보이지 않게 한다
EARS = [(0, 10, [(3, 14), (9, 11), (16, 15)]), (1, 9, [(1, 20), (18, 21)]), (2, 11, [(12, 12), (6, 16), (14, 20)]), (2, 9, [(2, 25), (9, 24)])]
SILVER = [(HAIR[2], ROCK[4], ROCK[5]), (ROCK[4], ROCK[5], IVORY[2]), (IVORY[1], IVORY[2], IVORY[3])]
BLADE = [HAIR[1], HAIR[2], DIRT[2], DIRT[3], PAPER[1]]


def blade(cv: Cv, bx: float, by: float, ln: float, out: float, c: str, tip: str) -> None:
    """밑동에서 곧게 서다가 바람 쪽으로 휘는 잎"""
    for i in range(round(ln * 1.6) + 1):
        t = i / (ln * 1.6)
        px, py = bx + out * t**1.8, by - ln * (t - 0.30 * t**4 * min(1.0, abs(out) / 8))
        cv.rect(round(px), round(py), 2 if t < 0.45 else 1, 1, tip if t > 0.72 else c)


def plume(cv: Cv, x: float, y: float, ln: int, lean: float, cols: tuple[str, str, str]) -> None:
    """바람에 끌려 눕는 가는 이삭. 가운데만 통통하고 끝은 한 점으로 빠진다. cols는 어두운 색부터"""
    ang = -math.pi / 2 + lean
    for i in range(ln * 2):
        t = i / (ln * 2 - 1)
        fat = 3.3 * math.sin(math.pi * (0.1 + 0.85 * t)) - (i % 4 == 3) * 0.7
        for q in range(max(1, round(fat)) - 1, -1, -1):
            cv.px(round(x + q * 0.3), round(y + q), cols[2 - min(2, q)])
        x, y = x + 0.5 * math.cos(ang), y + 0.5 * math.sin(ang)
        ang += 1.15 * t / ln


def reed(k: int) -> Cv:
    """억새 한 포기. 두 장은 같은 포기가 바람에 더 눕고 덜 눕는 모습이다"""
    cv = Cv(28, 40)
    r = rng(6401)
    # 밑동을 넓게 벌려 심어 한 점에서 뻗은 손처럼 보이지 않게 한다
    for i in range(26):
        blade(cv, 7 + i * 0.42, 38, r.uniform(17, 24) - abs(i - 12) * 0.5, (i - 12) * 0.55 + 1 + k * 1.4, BLADE[i % 3], BLADE[1 + i % 3])
    for tone, ln, necks in EARS:
        for x, y in necks:
            tx, ty = x + k * (38 - y) * 0.05, y + k * 0.6
            cv.line([(round(9 + x * 0.35), 36), (round(4 + x * 0.75), 27), (round(tx), round(ty))], BLADE[2 + tone])
            one = Cv(28, 40)
            plume(one, tx, ty, ln, 0.45 + k * 0.25, SILVER[tone])
            over(cv, one, HAIR[2])
    for bx, ln, out, c in ((8, 13, -6, 2), (17, 15, 6, 2), (10, 15, -3, 3), (15, 13, 3, 1), (12, 14, 1, 3), (9, 8, -5, 3), (16, 9, 6, 3), (11, 10, -2, 2), (14, 9, 2, 3), (13, 6, 0, 2)):
        blade(cv, bx, 38, ln, out + k * 1.1, BLADE[c], BLADE[c + 1])
    return ink(cv)


def bones() -> Cv:
    """뼈다귀 더미 위에 얹힌 소 머리뼈"""
    cv = Cv(34, 24)
    for a, b in (((4, 11), (24, 17)), ((29, 10), (12, 17)), ((3, 20), (20, 17)), ((30, 20), (14, 18))):
        bone(cv, a, b, 2)
    one = Cv(34, 24)
    one.grid(8, 1, [
        "ii................w",
        "wi...............ww",
        "wwi..............wi",
        "iwwi.wwwwwwwww.wwwi",
        ".iwwwwwwwwwwwwwwwi.",
        "..iiwwwwwwwwwwiii..",
        "....wkkkwwwkkki....",
        "....wkkkwwwkkki....",
        "....wwkkwwwkkwi....",
        ".....wwwwwwwii.....",
        "......wwwwwii......",
        "......wwwwwi.......",
        "......wkwkwi.......",
        "......wkwkii.......",
        ".......wwii........",
    ], {"w": BONE[3], "i": BONE[1], "k": HAIR[0]})
    over(cv, one)
    grass_at(cv, 19, (1, 29))
    return ink(cv)


def den() -> Cv:
    """바위를 쌓아 만든 굴. 안에서 눈 한 쌍이 빛난다"""
    w, h = 50, 42
    cv = Cv(w, h)
    rock(cv, [(2, 40), (3, 30), (6, 21), (11, 12), (18, 6), (27, 2), (36, 5), (42, 12), (46, 22), (48, 32), (48, 40)], 13, 8.5, 6501, 0.1)
    # 굴 위로 내민 처마 바위
    one = Cv(w, h)
    rock(one, [(5, 21), (7, 14), (17, 9), (31, 8), (43, 13), (46, 20), (42, 22), (34, 19), (24, 18), (13, 20)], 16, 6, 6503, 0.8)
    x, y = mesh(w, h)
    cx, top = 25, 18
    half = np.interp(y, [top, top + 6, top + 14, 41], [4, 11.5, 13.5, 13])
    hole = (np.abs(x - cx + (fbm(x, y, 4, 4, 6505, 1) - 0.5) * 2) < half) & (y >= top) & (y < 40)
    lay(cv, x * 0, [INK], hole)
    lay(cv, np.where(y > 36, 1, 0) + (y > 38) * 1.0, [INK, HAIR[0], HAIR[1]], hole & (y > 34))
    over(cv, one)
    for ex, d in ((17, 1), (27, -1)):
        cv.poly([(ex, 26 if d > 0 else 28), (ex + 5, 28 if d > 0 else 26), (ex + 4, 30), (ex + 1, 30)], BRASS[2])
        cv.rect(ex + 1, 28, 4, 1, BRASS[3]).rect(ex + (3 if d > 0 else 2), 27, 1, 3, INK)
    # 이빨처럼 드러난 문턱 돌과 물어다 둔 뼈
    for sx, sy, rx, ry in ((8, 37, 6, 4), (43, 37, 6, 4)):
        st = Cv(w, h)
        stone(st, sx, sy, rx, ry, 6510 + sx, GREY, facet=5, bias=0.4, flat=0.9)
        over(cv, st)
    bone(cv, (19, 38), (30, 37), 2)
    # 벼랑 위와 같은 누운 풀이 지붕을 덮었다
    m = alpha(cv)
    for i in range(9, 42):
        t = int(m[:, i].argmax())
        d = round(6.5 - abs(i - 25) * 0.16) + (i * 5) % 7 % 3 - 1
        cv.rect(i, t, 1, d, HAIR[2]).rect(i, t, 1, max(1, d - 2), ROCK[3] if i % 4 else ROCK[4]).px(i, t, ROCK[5]).px(i, t + d - 1, ROCK[4] if i % 3 == 0 else HAIR[2])
    grass_at(cv, 37, (1, 34, 44))
    return ink(cv)


def pole() -> Cv:
    """사냥꾼에게서 빼앗은 털벙거지와 가죽신을 건 장대"""
    cv = Cv(30, 54)
    tube(cv, [(15, 52, 2.2), (14.5, 30, 2.0), (15, 12, 1.8)], WOOD, 6601, 0.8)
    one = Cv(30, 54)
    tube(one, [(3, 24, 1.5), (15, 23, 1.8), (27, 21, 1.4)], WOOD, 6602, 0.8)
    over(cv, one)
    # 가로대를 묶은 끈
    cv.line([(12, 21), (17, 26)], PAPER[2]).line([(17, 21), (12, 26)], PAPER[2]).line([(13, 21), (18, 26)], PAPER[0])
    # 가죽신 두 짝. 목이 긴 신을 거꾸로 매달았다
    for bx, by, ramp in ((4, 27, (HAIR[1], DIRT[1], DIRT[2])), (23, 25, (HAIR[1], HAIR[2], HAIR[3]))):
        cv.line([(bx + 1, by - 3), (bx + 1, by + 1)], PAPER[1])
        bt = Cv(30, 54)
        bt.poly([(bx - 1, by + 1), (bx + 4, by + 1), (bx + 4, by + 9), (bx + 3, by + 13), (bx - 4 + 1, by + 13), (bx - 3, by + 11), (bx - 1, by + 9)], ramp[1])
        bt.rect(bx - 1, by + 1, 6, 3, ROCK[4]).dots([(bx - 1, by + 1), (bx + 1, by + 1), (bx, by + 2), (bx + 2, by + 3)], PAPER[2]).rect(bx + 4, by + 1, 1, 3, HAIR[2]).line([(bx - 1, by + 4), (bx - 1, by + 9)], ramp[2]).line([(bx + 4, by + 4), (bx + 4, by + 9), (bx + 3, by + 12)], ramp[0])
        bt.line([(bx - 3, by + 13), (bx + 3, by + 13)], INK).line([(bx - 2, by + 11), (bx, by + 11)], ramp[2]).line([(bx, by + 6), (bx + 3, by + 7)], PAPER[1])
        over(cv, bt)
    # 털벙거지. 붉은 술과 이빨 자국
    hat = Cv(30, 54)
    hat.oval(3, 11, 24, 7, HAIR[1]).oval(3, 11, 24, 5, HAIR[2]).line([(6, 12), (14, 11)], HAIR[3])
    hat.poly([(9, 13), (9, 6), (12, 3), (18, 3), (21, 6), (21, 13), (15, 15)], HAIR[1])
    hat.line([(10, 7), (13, 4), (16, 4)], HAIR[3]).line([(10, 8), (10, 11)], HAIR[2]).rect(19, 7, 2, 6, HAIR[0])
    hat.poly([(9, 11), (15, 13), (21, 11), (21, 13), (15, 15), (9, 13)], RED[1]).line([(9, 11), (15, 13)], RED[2])
    hat.oval(13, 1, 4, 3, BRASS[2]).px(14, 1, BRASS[3])
    hat.line([(16, 2), (20, 2), (22, 5), (23, 9)], RED[2]).line([(17, 3), (20, 4), (21, 8)], RED[1])
    hat.dots([(24, 13), (25, 14), (24, 14)], None)
    over(cv, hat)
    # 갓끈
    cv.line([(8, 17), (9, 20), (11, 21)], RED[2]).px(8, 18, RED[1])
    for i, (sx, rx, ry) in enumerate(((10, 5, 3.4), (20, 5.5, 3.6), (15, 5, 3))):
        st = Cv(30, 54)
        stone(st, sx, 50 + (i == 2), rx, ry, 6610 + i, GREY, facet=4, bias=0.4, flat=0.85)
        over(cv, st)
    grass_at(cv, 49, (3, 22))
    return ink(cv)


def sign() -> Cv:
    """늑대 얼굴을 그린 팻말. 발톱 자국이 났다"""
    cv = Cv(28, 36)
    tube(cv, [(14, 35, 2.2), (14, 20, 2.0)], WOOD, 6701, 0.8)
    board = Cv(28, 36)
    board.poly([(3, 5), (7, 3), (13, 4), (20, 2), (25, 4), (24, 12), (25, 21), (18, 22), (10, 24), (3, 22), (4, 13)], PAPER[1])
    board.line([(3, 5), (7, 3), (13, 4), (20, 2), (24, 4)], PAPER[3]).line([(4, 6), (5, 13), (4, 21)], PAPER[2])
    board.line([(4, 22), (10, 24), (18, 22), (24, 21)], DIRT[2]).line([(24, 5), (23, 12), (24, 20)], PAPER[0])
    board.line([(5, 9), (8, 9)], PAPER[0]).line([(20, 8), (23, 8)], PAPER[0]).line([(5, 19), (7, 19)], PAPER[0]).line([(21, 17), (23, 17)], PAPER[0])
    over(cv, board)
    cv.grid(8, 5, [
        "k...........k",
        "kk.........kk",
        "kkk.......kkk",
        "kkkk.kkk.kkkk",
        "kkkkkkkkkkkkk",
        "kkrkkkkkkkrkk",
        "kkrrrkkkrrrkk",
        ".kkkkkkkkkkk.",
        "kk.kkkkkkk.kk",
        "k...kkkkk...k",
        "....kkkkk....",
        "....wkkkw....",
        "....wkkkw....",
        ".....kkk.....",
    ], {"k": INK, "r": RED[2], "w": IVORY[3]})
    cv.dots([(4, 5), (22, 4), (4, 20), (22, 19)], STEEL[1])
    # 아래쪽 귀퉁이를 할퀸 자국
    for i in range(3):
        cv.line([(18 + i * 2, 15 + i), (16 + i * 2, 20 + i % 2)], LACQ[1])
    for i, (sx, rx) in enumerate(((10, 4.5), (18, 5))):
        st = Cv(28, 36)
        stone(st, sx, 33, rx, 3.2, 6710 + i, GREY, facet=4, bias=0.4, flat=0.8)
        over(cv, st)
    grass_at(cv, 31, (4, 20))
    return ink(cv)


# 불꽃 혀 (밑동 x, 끝 x, 끝 y, 반폭). 장마다 끝이 옮겨 다닌다
TONGUES = [
    [(8, 5, 11, 3.4), (18, 20, 9, 3.4), (13, 12, 2, 5.6)],
    [(8, 7, 7, 3.4), (18, 21, 12, 3.2), (13, 14, 3, 5.6)],
    [(8, 4, 13, 3.2), (17, 18, 6, 3.6), (13, 10, 4, 5.4)],
]


def flames(cv: Cv, k: int, base: float = 21) -> None:
    x, y = mesh(cv.w, cv.h)
    heat = np.full(x.shape, -1.0)
    for i, (bx, tx, ty, half) in enumerate(TONGUES[k]):
        t = np.clip((base - y) / (base - ty), 0, 1)
        mid = bx + (tx - bx) * t**1.6 + np.sin(t * 5 + k * 2 + i) * 0.8 * t
        wide = half * np.interp(t, [0, 0.25, 0.6, 1], [0.8, 1.0, 0.55, 0.12])
        inner = 1 - np.abs(x - mid) / np.maximum(wide, 0.6)
        heat = np.maximum(heat, np.where((y <= base) & (y >= ty), np.where(inner > 0, inner * (1.25 - t), -1), -1))
    m = heat > 0
    lay(cv, clean((heat > 0.22) + (heat > 0.48) + (heat > 0.80).astype(float)), [FIRE[1], FIRE[2], FIRE[3], FIRE[4]], m)


def fire(k: int) -> Cv:
    """사냥꾼의 불자리를 빼앗은 모닥불"""
    cv = Cv(26, 30)
    back = Cv(26, 30)
    for i, sx in enumerate((6, 13, 20)):
        stone(back, sx, 22, 4, 2.8, 6810 + i, GREY, facet=4, bias=0.0, flat=0.9)
    over(cv, back)
    log = [HAIR[0], LACQ[0], LACQ[1], DIRT[1], DIRT[2]]
    one = Cv(26, 30)
    tube(one, [(4, 25, 1.8), (20, 19, 1.7)], log, 6801, 0.8)
    over(cv, one)
    one = Cv(26, 30)
    tube(one, [(22, 25, 1.8), (6, 19, 1.7)], log, 6802, 0.8)
    over(cv, one)
    fl = Cv(26, 30)
    flames(fl, k)
    over(cv, fl, FIRE[0])
    # 불티
    cv.dots([[(20, 4), (6, 6)], [(8, 3), (21, 7)], [(16, 2), (4, 9)]][k], FIRE[3])
    front = Cv(26, 30)
    for i, (sx, sy, rx) in enumerate(((4, 26, 3.6), (22, 26, 3.6), (9.5, 27, 4), (16.5, 27, 4))):
        st = Cv(26, 30)
        stone(st, sx, sy, rx, 3.0, 6820 + i, GREY, facet=4, bias=0.7, flat=0.7)
        over(front, st)
    over(cv, front)
    cv.dots([(9, 25), (10, 25), (16, 25), (17, 25), (15, 25)], FIRE[3 if k != 2 else 2])
    return ink(cv)


# 고개를 젖히고 우는 늑대의 윤곽(48x47). 선 모습과 앉은 모습
HEAD = [(7, 1), (9, 0), (15, 8), (18, 8), (24, 9), (21, 14)]
THROAT = [(12, 27), (14, 25), (11, 21), (13, 19), (10, 15), (4, 8), (3, 5), (10, 9)]
STAND = HEAD + [(25, 19), (30, 22), (38, 23), (43, 25), (47, 30), (48, 38), (45, 42), (44, 36), (42, 33), (40, 37), (42, 43), (43, 45), (38, 45), (37, 39), (33, 33),
                (24, 33), (22, 38), (22, 45), (17, 45), (18, 38), (16, 31)] + THROAT
SIT = HEAD + [(24, 19), (29, 24), (34, 31), (37, 38), (43, 40), (47, 37), (46, 43), (41, 46), (24, 46), (25, 42), (23, 38), (20, 46), (14, 46), (17, 40), (16, 32)] + THROAT


def howl_rock(w: int, h: int) -> Cv:
    """고개를 젖히고 우는 늑대를 닮은 선바위. 왕의 등 위로 머리와 귀, 목덜미가 보인다"""
    cv = Cv(w, h)
    x, y = mesh(w, h)
    far = Cv(w, h)
    far.poly([(112, 22), (127, 6), (127, 24)], STEEL[1]).line([(113, 21), (126, 7)], STEEL[2])
    body = Cv(w, h)
    body.poly([(88, 4), (92, 1), (97, 3), (103, 12), (109, 18), (117, 20), (124, 26), (130, 35), (139, 47), (134, 48), (142, 62), (137, 63), (146, 82), (147, 98), (96, 98),
               (101, 84), (95, 82), (103, 72), (96, 68), (104, 58), (99, 52), (104, 45), (97, 39), (87, 30), (79, 19), (80, 15), (85, 16), (97, 25), (97, 18), (91, 11)], INK)
    m = alpha(body)
    # 층을 목이 뻗은 쪽으로 기울여 쌓은 벽돌로 보이지 않게 한다
    c, s = math.cos(0.95), math.sin(0.95)
    lev = strata(x * c + y * s, y * c - x * s, 34, 13, 6901, 4) + 0.6 - np.clip((x - y * 0.32 - 96) / 26, 0, 1) * 1.7
    pad = np.pad(m, 1)
    lev = np.where(m & (~pad[:-2, 1:-1] | ~pad[1:-1, :-2]), 5, np.where(m & ~pad[1:-1, 2:], 0.5, lev))
    lay(cv, clean(np.clip(np.floor(lev), 0, 5)), [STEEL[1], IVORY[0], STEEL[2], IVORY[1], STEEL[3], IVORY[2]], m)
    # 벌린 입 안, 코, 질끈 감은 눈
    cv.poly([(85, 16), (90, 12), (97, 18), (98, 25), (93, 22)], STEEL[0]).line([(92, 11), (97, 17)], STEEL[4]).dots([(90, 18), (93, 21)], IVORY[3])
    cv.poly([(88, 4), (92, 1), (95, 3), (92, 7), (89, 8)], NIGHT[0]).px(91, 3, STEEL[2])
    cv.line([(103, 21), (107, 24), (112, 24)], INK, 2).line([(102, 18), (106, 20)], IVORY[3])
    near = Cv(w, h)
    near.poly([(116, 32), (136, 13), (134, 30), (127, 41)], STEEL[2]).line([(117, 31), (136, 13)], IVORY[2]).line([(118, 32), (135, 16)], STEEL[3])
    near.poly([(122, 33), (133, 20), (131, 30), (126, 37)], STEEL[0])
    out = Cv(w, h)
    over(out, far)
    over(out, cv)
    over(out, near)
    # 목덜미와 등에 앉은 마른 이끼
    for i, (gx, gy) in enumerate(((131, 34), (137, 45), (139, 59))):
        tuft(out, gx - 4, gy - 1, i, (ROCK[5], ROCK[4], HAIR[2]))
    return out


def seat() -> Cv:
    """달을 보고 우는 너럭바위. 왕의 몸에 가리지 않게 소나무는 왼쪽 끝, 우는 늑대를 닮은 바위는 오른쪽 끝에 세운다"""
    w, h = 150, 118
    cv = Cv(w, h)
    x, y = mesh(w, h)
    # 고개를 젖히고 우는 늑대를 닮은 선바위
    over(cv, howl_rock(w, h))
    # 벼락에 부러진 소나무
    bark = [HAIR[0], HAIR[1], ROCK[1], HAIR[2], HAIR[3], ROCK[4]]
    needles = [NIGHT[1], LEAF[0], TEAL[0], TEAL[1], TEAL[2]]
    one = Cv(w, h)
    foliage(one, [(14, 45, 12, 6, -0.2), (48, 38, 13, 6, -0.25)], needles, 6910, ragged=0.34, cell=(1.8, 3.2), rough=0.45, flat=0.62)
    tube(one, [(32, 96, 10), (30, 76, 7.6), (31, 55, 6.6), (28, 34, 6), (30, 20, 5.4)], bark, 6911, 1.3)
    tube(one, [(29, 58, 3.4), (18, 52, 2.6), (8, 47, 1.6)], bark, 6912, 0.9)
    tube(one, [(30, 46, 3.4), (44, 40, 2.6), (62, 37, 1.6)], bark, 6913, 0.9)
    # 뾰족뾰족 부러진 자리
    one.poly([(24, 24), (24, 12), (26, 17), (28, 5), (30, 14), (32, 9), (34, 16), (36, 13), (36, 24), (30, 28)], PAPER[1])
    one.poly([(31, 27), (32, 9), (34, 16), (36, 13), (36, 24)], PAPER[0]).line([(25, 14), (25, 22)], PAPER[3]).line([(28, 6), (28, 20)], PAPER[3]).line([(33, 14), (33, 23)], DIRT[1]).line([(30, 15), (30, 24)], DIRT[2])
    for bx, by in ((24, 25), (26, 27), (28, 26), (30, 28), (32, 27), (34, 26), (35, 25)):
        one.rect(bx, by - 2, 1, 4, bark[3])
    # 그을린 자국과 발톱 자국
    one.poly([(33, 28), (36, 26), (36, 40), (34, 46)], HAIR[0])
    for i in range(3):
        one.line([(26 + i * 3, 60), (24 + i * 3, 70)], HAIR[0]).line([(27 + i * 3, 61), (25 + i * 3, 69)], ROCK[4])
    foliage(one, [(9, 44, 8.5, 5, 0.0), (20, 49, 7, 4, -0.05), (57, 35, 11, 5.5, 0.0), (45, 40, 8, 4, -0.05), (66, 38, 7, 4, -0.02)], needles, 6914, ragged=0.34, cell=(1.8, 3.2), rough=0.45, flat=0.62)
    over(cv, one)
    # 부러진 윗동이 옆에 걸쳐 있다
    top = Cv(w, h)
    tube(top, [(37, 28, 3.6), (50, 20, 3.2), (62, 15, 2.4), (72, 12, 1.6)], bark, 6915, 1.1)
    top.poly([(33, 25), (39, 24), (40, 31), (35, 34), (37, 29)], PAPER[1]).line([(34, 26), (39, 25)], PAPER[3]).line([(37, 31), (40, 31)], DIRT[2])
    foliage(top, [(50, 13, 10, 5, 0.0), (63, 18, 9, 4.5, -0.1), (66, 9, 11, 5.5, 0.06)], needles, 6916, ragged=0.34, cell=(1.8, 3.2), rough=0.45, flat=0.62)
    over(cv, top)
    # 가지에 매단 방울
    for bx, by, ln in ((8, 49, 8), (16, 52, 5), (52, 41, 6), (63, 40, 9)):
        cv.line([(bx, by), (bx, by + ln)], INK).line([(bx, by + 1), (bx, by + ln - 1)], RED[2])
        bell(cv, bx, by + ln - 1)
    # 너럭바위. 달빛이 고인 윗면과 층 진 앞면
    slab = Cv(w, h)
    rock(slab, [(2, 116), (3, 102), (6, 92), (14, 88), (134, 88), (145, 93), (148, 103), (148, 116)], 30, 10, 6920, 0.1)
    n = fbm(x, y, 9, 2.2, 6921, 2)
    face = 88 + np.round((fbm(x, y * 0, 11, 9, 6922, 2) - 0.5) * 5)
    plate = (y >= 76) & (y < face) & (x >= 5 + np.clip(84 - y, 0, 9) * 1.4) & (x <= 145 - np.clip(86 - y, 0, 10) * 1.6)
    lay(slab, clean(np.where(y >= face - 1, 6, 3.4 + (n > 0.5) + (n > 0.68) - (n < 0.3) - (x > 112)), 1), SLAB, plate)
    over(cv, slab)
    # 곰 가죽. 왕이 왼쪽을 보고 앉으므로 곰 머리는 등 뒤인 오른쪽 끝에 늘어뜨린다
    pelt = Cv(w, h)
    fur = (fbm(x, y, 1.6, 3.4, 6930, 2) - 0.5) * 3
    hem = np.interp(x, [16, 26, 40, 56, 72, 88, 104, 118, 126], [88, 101, 103, 97, 101, 97, 102, 101, 86]) + fur
    m = (y >= 79 + fur * 0.3) & (y < hem) & (x > 17 + fur * 0.5) & (x < 125 + fur * 0.5)
    lev = 2.6 - (y - 79) / 26 * 1.6 + (fbm(x, y, 2.2, 5, 6931, 2) - 0.5) * 3.4 + (y < 82) * 1.2
    lay(pelt, clean(np.clip(np.floor(lev), 0, 5)), PELT, m)
    lay(pelt, x * 0, [PELT[0]], m & ~np.roll(m, -1, 0))
    over(cv, pelt)
    for px in (26, 41, 108):
        paw = Cv(w, h)
        paw.oval(px - 6, 95, 12, 12, PELT[3]).oval(px - 5, 95, 8, 7, PELT[4])
        paw.line([(px - 2, 101), (px - 2, 105)], PELT[0]).line([(px + 1, 101), (px + 1, 105)], PELT[0])
        for c in (-4, -1, 2):
            paw.rect(px + c, 105, 2, 4, IVORY[3]).px(px + c + 1, 108, IVORY[1])
        over(cv, paw)
    bear_head(cv, 134, 98)
    # 흩어진 뼈와 억새
    bone(cv, (7, 113), (22, 111), 2)
    for i, (gx, s) in enumerate(((4, 1.0), (118, 0.6), (62, 0.5), (88, 0.5))):
        for out in (-7, -4, -1, 3, 6):
            leaf(cv, gx + out * 0.2, 115, out * s + 1, (14 - abs(out)) * s, (HAIR[2], ROCK[5] if out % 2 else ROCK[4]))
    return ink(cv)


def bear_head(cv: Cv, cx: int, cy: int) -> None:
    """가죽에 달린 곰 머리. 눈은 가위표로 감겼고 혀를 빼물었다"""
    one = Cv(cv.w, cv.h)
    for ex in (cx - 13, cx + 5):
        one.oval(ex, cy - 13, 9, 9, PELT[1]).oval(ex, cy - 13, 8, 8, PELT[4]).oval(ex + 2, cy - 11, 5, 5, LACQ[2])
    x, y = mesh(cv.w, cv.h)
    nx, ny = (x - cx) / 13, (y - cy) / 10.5
    lev = 3.4 - nx * 1.0 - ny * 1.5 + (fbm(x, y, 1.8, 3, 6940, 1) - 0.5) * 1.8
    lay(one, clean(np.clip(np.floor(lev), 1, 5)), PELT, np.hypot(nx, ny) < 1 + (fbm(x, y, 1.5, 1.5, 6941, 1) - 0.5) * 0.12)
    one.oval(cx - 7, cy + 1, 14, 10, PAPER[0]).oval(cx - 7, cy + 1, 12, 8, PAPER[1]).oval(cx - 5, cy + 2, 6, 4, PAPER[2])
    one.oval(cx - 3, cy + 1, 6, 4, INK).px(cx - 2, cy + 2, IVORY[1])
    one.line([(cx, cy + 5), (cx, cy + 7)], INK).line([(cx - 5, cy + 7), (cx - 2, cy + 8), (cx + 2, cy + 8), (cx + 5, cy + 7)], INK)
    one.rect(cx + 1, cy + 9, 4, 5, RED[2]).rect(cx + 4, cy + 9, 1, 5, RED[1]).px(cx + 1, cy + 9, RED[3])
    for ex in (cx - 8, cx + 5):
        one.line([(ex, cy - 4), (ex + 3, cy - 1)], INK).line([(ex + 3, cy - 4), (ex, cy - 1)], INK)
    over(cv, one)


def props() -> dict[str, Cv]:
    out = {"reed0": reed(0), "reed1": reed(1), "bones": bones(), "den": den(), "pole": pole(), "sign": sign(), "seat": seat()}
    out |= {f"fire{i}": fire(i) for i in range(3)}
    return {f"wolfden_{k}": v for k, v in out.items()}


# ---------------------------------------------------------------- 전투 배경

MOON = (316, 47, 41)


def howler(size: int, pts: list[tuple[int, int]], flip: bool = False) -> np.ndarray:
    k = 8
    im = Image.new("L", (size * k, size * k), 0)
    ImageDraw.Draw(im).polygon([(a * size * k / 48, b * size * k / 47) for a, b in pts], fill=255)
    a = np.array(im.resize((size, size), Image.Resampling.BOX)) > 105
    return a[:, ::-1] if flip else a


def stamp(cv: Cv, m: np.ndarray, x0: int, y0: int, body: str, lit: str | None, from_right: bool = False) -> None:
    """그림자 하나를 찍고 달을 마주한 가장자리에 빛을 두른다"""
    pad = np.pad(m, 1)
    edge = m & (~pad[:-2, 1:-1] | (~pad[1:-1, 2:] if from_right else ~pad[1:-1, :-2]))
    h, w = m.shape
    for j in range(h):
        for i in range(w):
            if m[j, i]:
                cv.px(x0 + i, y0 + j, lit if lit and edge[j, i] else body)


def smooth_line(pts: list[Pt], seed: int, rough: float, wide: float = 14) -> np.ndarray:
    px, py = zip(*pts)
    line = np.interp(np.arange(BW), px, py)
    k = np.hanning(17) / np.hanning(17).sum()
    line = np.convolve(np.pad(line, 8, mode="edge"), k, "valid")
    x = np.arange(BW, dtype=float)[None, :]
    return np.round(line + (fbm(x, x * 0, wide, 9, seed, 3)[0] - 0.5) * rough)


def sky(cv: Cv) -> None:
    x, y = mesh(BW, BH)
    mx, my, mr = MOON
    n = fbm(x, y, 80, 6, 7001, 3)
    # 왼쪽 산 아래로 갈수록 남은 노을이 짙다
    west = np.clip((300 - x) / 260, 0, 1)
    v = y / 104 + (n - 0.5) * 0.34
    lev = (v > 0.13).astype(float) + (v > 0.38) + (v > 0.62)
    lay(cv, clean(np.where(y < 4, 0, lev), 3), [NIGHT[1], NIGHT[2], NIGHT[3], NIGHT[4]])
    glow = v + west * 0.46
    lay(cv, clean((glow > 0.88) + (glow > 0.97).astype(float), 2), [STEEL[2], PAPER[1], FOX[3]], clean((glow > 0.78).astype(float), 3) > 0)
    # 달무리
    up = np.clip(my - y, 0, None)
    d = np.hypot((x - mx) * 0.86, y - my + up * 0.1) + np.clip(16 - y, 0, 16) * 1.6
    for rad, c in ((mr + 34, NIGHT[3]), (mr + 15, NIGHT[4])):
        lay(cv, x * 0, [c], (clean((d + (n - 0.5) * 24 < rad).astype(float), 3) > 0) & (y >= 4) & (lev < (3 if c == NIGHT[4] else 2)))
    r = rng(7002)
    for _ in range(70):
        sx, sy = int(r.integers(0, BW)), int(r.integers(4, 44))
        if d[sy, sx] > mr + 32:
            cv.px(sx, sy, [NIGHT[4], STEEL[2], STEEL[3], STEEL[4]][int(r.integers(4))])
    for sx, sy in ((36, 12), (112, 24), (170, 10), (226, 20), (430, 10)):
        cv.dots([(sx - 1, sy), (sx + 1, sy), (sx, sy - 1), (sx, sy + 1)], STEEL[2]).px(sx, sy, IVORY[3])
    # 눈앞까지 다가온 둥근 달
    m = fbm(x, y, 15, 13, 7003, 2)
    q = ((x - mx) + (y - my) * 0.8) / mr
    face = 2.0 - (m > 0.55) - (q > 0.95)
    face = np.where(np.hypot(x - mx, y - my) > mr - 2, np.minimum(face, 1 + (q < 0.2)), face)
    lay(cv, clean(np.clip(face, 0, 2), 3), [STEEL[3], STEEL[4], IVORY[3]], np.hypot(x - mx, y - my) < mr + 0.3)
    for cx, cy, w, h_ in ((262, 66, 52, 4), (372, 30, 40, 3), (70, 34, 74, 4), (178, 44, 50, 3)):
        c = fbm(x, y, 40, 4, 7004, 3)
        e = np.hypot((x - cx) / w, (y - cy) / h_) + (c - 0.5) * 1.5
        band = clean((e < 0.75).astype(float), 2) > 0
        lay(cv, np.where(y < cy, 1.0, 0.0), [NIGHT[3], STEEL[2]] if cx > 200 else [NIGHT[3], NIGHT[4]], band)


def mountain(cv: Cv, line: np.ndarray, seed: int, cols: tuple[str, str, str], mist: float) -> None:
    """먼 산 한 겹. cols는 달빛 받은 비탈, 몸, 골짜기 안개"""
    x, y = mesh(BW, BH)
    depth = y - line[None, :]
    slope = np.gradient(np.convolve(np.pad(line, 6, mode="edge"), np.ones(13) / 13, "valid"))[None, :]
    n = fbm(x + depth * 0.8, y, 8, 12, seed, 3)
    lit = (depth < 1.5) | (n - np.clip(depth, 0, 40) * 0.010 - slope * 0.35 > 0.60)
    lev = np.where(depth + (n - 0.5) * 14 > mist, 2, np.where(lit, 0, 1))
    lay(cv, clean(lev.astype(float), 3), list(cols), depth >= 0)


def hut(cv: Cv, x: int, y: int, s: int) -> None:
    """산 아래 마을의 초가. (x, y)는 처마 왼쪽 끝"""
    cv.rect(x + 1, y + 2, s - 2, 3, NIGHT[1]).poly([(x, y + 2), (x + 2, y), (x + s - 3, y), (x + s - 1, y + 2)], HAIR[2]).line([(x + 2, y), (x + s - 4, y)], ROCK[4])
    cv.rect(x - 1, y + 5, s + 2, 1, NIGHT[2]).rect(x + 1, y + 6, s - 2, 1, NIGHT[3])
    cv.rect(x + 2 + s % 3, y + 3, 2, 2, FIRE[3]).px(x + 2 + s % 3, y + 3, FIRE[4])


def village(cv: Cv) -> None:
    """골짜기 안개 속에 불 켠 마을"""
    r = rng(7101)
    for hx, hy, s in ((66, 80, 9), (80, 78, 8), (92, 81, 10), (74, 85, 11), (106, 79, 8), (117, 83, 10), (100, 87, 11), (130, 80, 8), (142, 84, 9), (58, 87, 10), (126, 88, 11), (86, 90, 10)):
        hut(cv, hx, hy, s)
    for sx, sy in ((84, 77), (121, 81)):
        for j in range(16):
            px = sx + round(math.sin(j * 0.5) * 1.2 + j * 0.25)
            cv.rect(px, sy - j, 2 if j > 5 else 1, 1, STEEL[3] if j < 9 else IVORY[2])
    for _ in range(10):
        cv.px(int(r.integers(56, 156)), int(r.integers(80, 94)), FIRE[3])


CRAG = [(172, 104), (184, 99), (204, 95), (205, 91), (230, 88), (244, 86), (245, 79), (268, 76), (284, 74), (285, 66), (304, 63), (344, 62), (362, 65), (376, 67), (377, 58), (396, 55),
        (414, 53), (415, 42), (440, 39), (441, 28), (466, 25), (480, 24)]


def crag_top() -> np.ndarray:
    px, py = zip(*CRAG)
    i = np.arange(BW, dtype=float)
    return np.round(np.interp(i, px, py, left=300) + (fbm(i[None, :], i[None, :] * 0, 7, 9, 7201, 2)[0] - 0.5) * 3)


def crag(cv: Cv) -> None:
    """오른쪽에서 달 앞까지 층층이 뻗어 나온 벼랑과 그 위의 늑대들"""
    x, y = mesh(BW, BH)
    top = crag_top()[None, :]
    m = (y >= top) & (y < 108)
    # 달을 등진 앞머리는 어둡고 오른쪽으로 갈수록 달빛이 든다
    lit = np.interp(x, [180, 290, 350, 420], [-0.1, -0.7, -0.4, 0.5])
    # 단층처럼 어긋나게 해 돌계단으로 보이지 않게 한다
    fault = np.floor(fbm(x + y * 0.4, y * 0, 26, 9, 7205, 2) * 6) * 3.4
    lev = strata(x, y + fault, 34, 12, 7202, 7) - np.clip((y - top) / 60, 0, 1) * 1.1 + lit
    lev = np.where((y - top) < 1, 5, lev)
    lay(cv, clean(np.clip(np.floor(lev), 0, 5)), [NIGHT[0], NIGHT[1], STEEL[0], STEEL[1], STEEL[2], STEEL[3]], m)
    # 턱마다 난 억새
    r = rng(7203)
    for _ in range(64):
        gx = int(r.integers(206, 478))
        gy = int(crag_top()[gx])
        if 296 < gx < 350 and r.random() < 0.8:
            continue
        for q in range(3):
            cv.line([(gx + q, gy), (gx + q + 2, gy - int(r.integers(3, 7)))], (STEEL[1], ROCK[4], IVORY[1])[q])
    t = crag_top()
    for wx, sz, pts, f in ((300, 44, STAND, False), (258, 20, SIT, False), (222, 17, STAND, False), (190, 13, SIT, False), (386, 24, SIT, False), (420, 21, STAND, False), (452, 24, SIT, False)):
        base = int(round((t[wx + sz // 3] + t[min(wx + sz * 4 // 5, BW - 1)]) / 2))
        stamp(cv, howler(sz, pts, f), wx, base - sz + 2, NIGHT[0], NIGHT[2] if sz > 40 else STEEL[2])


def reed_sea(cv: Cv, y0: float, size: float, seed: int, gap: float, cols: tuple[str, str, str], stem: str, swell: float) -> None:
    """바람에 일렁이는 억새 한 줄. 물결의 마루는 높고 밝고 골은 낮고 어둡다"""
    r = rng(seed)
    xx = -6.0
    while xx < BW + 4:
        wave = math.sin(xx * 0.034 + seed * 1.7) * 0.6 + math.sin(xx * 0.081 + seed) * 0.4
        h = size * (1 + wave * 0.28) * r.uniform(0.88, 1.12)
        by = y0 + wave * -swell + r.uniform(-1, 1)
        lean = 0.35 + r.uniform(-0.12, 0.2)
        tx = xx + h * 0.35
        cv.line([(round(xx), round(by)), (round(xx + h * 0.12), round(by - h * 0.5)), (round(tx), round(by - h * 0.8))], stem)
        c = cols if wave > -0.35 else (cols[0], cols[0], cols[1])
        ear(cv, tx, by - h * 0.75, max(4, h * 0.42), lean, c)
        xx += gap * r.uniform(0.6, 1.4)


def ground(cv: Cv) -> np.ndarray:
    """늑대들이 뛰놀아 다져진 마당과 둘레의 누운 풀"""
    x, y = mesh(BW, BH)
    u, v, _ = ground_uv()
    n = fbm(u, v, 18, 4, 7302, 3)
    seam = HORIZON + 2
    lev = 1 + (fbm(u, v, 10, 2, 7301, 2) > 0.46).astype(float)
    side = np.clip(np.abs(x - 240) / 240, 0, 1) ** 2
    lev = np.where(n < 0.26 + side * 0.14, 0, lev)
    lay(cv, clean(lev, 2), [ROCK[3], ROCK[4], IVORY[1]], y >= seam)
    wear = 1.0 - ((x - 240) / 205) ** 2 - ((y - 176) / 46) ** 2 + (n - 0.5) * 1.3
    dirt = clean(((wear > 0.22) & (y >= seam)).astype(float), 3) > 0
    d = fbm(u, v, 22, 3, 7303, 3)
    lay(cv, x * 0, [HAIR[2]], (y >= seam) & (wear > 0.12) & (wear <= 0.22))
    lay(cv, clean((d > 0.31) + (d > 0.72).astype(float), 2), [HAIR[2], ROCK[3], HAIR[3]], dirt)
    # 달에서 뻗어 내린 빛이 스친 자리
    beam = np.exp(-(((x - 300 + (y - 104) * 0.3) / 70) ** 2)) * np.clip(1.2 - (y - 104) / 90, 0, 1)
    lay(cv, x * 0, [ROCK[4]], clean(((fbm(u, v, 14, 1.4, 7304, 2) + beam * 0.16 > 0.76) & dirt).astype(float)) > 0)
    return wear


def scatter(cv: Cv, wear: np.ndarray) -> None:
    """누운 풀포기와 잔돌. 싸우는 자리에는 드물다"""
    r = rng(7401)
    yy = 108.0
    while yy < BH + 8:
        s = (yy - 60) / 45
        gap = 6 + s * 7
        xx = r.uniform(-gap, 0)
        while xx < BW:
            px, py = int(xx), int(yy + r.uniform(-1.6, 1.6) * s)
            w = wear[min(max(py, 0), BH - 1), min(max(px, 0), BW - 1)]
            if w < 0.08 and r.random() < 0.75:
                size = max(1, round(s * r.uniform(0.8, 1.4)))
                for k in range(-size, size + 1):
                    ln = max(2, round(size * 2.3 - abs(k) * 0.7 + r.uniform(-1.4, 1.0)))
                    for j in range(ln):
                        cv.px(px + k + round(j * j * 0.16 + k * j * 0.12), py - j, ROCK[3] if j < ln * 0.4 or k % 2 else ROCK[5] if j < ln * 0.8 else PAPER[2])
            elif w > 0.4 and r.random() < 0.07:
                k = max(1, round(s * 0.7))
                cv.oval(px, py, k * 2 + 2, k + 1, ROCK[3]).oval(px, py - 1, k * 2, k + 1, STEEL[2]).rect(px + 1, py - 1, k, 1, STEEL[3])
            xx += gap * r.uniform(0.6, 1.4)
        yy += 2.6 + s * 3


def ledges(cv: Cv) -> None:
    """풀 사이로 드러난 납작한 너럭바위. 싸우는 자리의 양옆에만 둔다"""
    x, y = mesh(BW, BH)
    for i, (cx, cy, rx, ry) in enumerate(((22, 150, 34, 7), (58, 178, 24, 5), (8, 198, 26, 7), (458, 160, 36, 8), (424, 190, 22, 5), (476, 208, 30, 8))):
        n = (fbm(x, y, 9, 4, 7450 + i, 2) - 0.5) * 0.5
        d = np.hypot((x - cx) / rx, (y - cy) / ry) + n
        m = clean((d < 1).astype(float), 2) > 0
        side = np.zeros_like(m)
        for k in range(1, 5):
            side |= np.roll(m, k, 0)
        side &= ~m
        lay(cv, strata(x, y, 13, 9, 7460 + i, 2) - 1.4, [NIGHT[0], STEEL[0], STEEL[0], STEEL[1]], side)
        t = fbm(x, y, 10, 2, 7470 + i, 2)
        lay(cv, clean((t > 0.42) + (t > 0.66).astype(float) + (m & ~np.roll(m, 1, 0)) * 2, 1), [STEEL[1], IVORY[0], STEEL[2], STEEL[3]], m)
        lay(cv, x * 0, [HAIR[2]], np.roll(side, 1, 0) & ~side & ~m)


def bone_one() -> Cv:
    cv = Cv(24, 12)
    bone(cv, (4, 8), (19, 4), 2)
    return ink(cv)


def corner(cv: Cv, xs: tuple[int, ...], seed: int, grow: float) -> None:
    """앞쪽 귀퉁이의 억새 덤불. 화면 끝으로 갈수록 높다"""
    r = rng(seed)
    for k, rx in enumerate(xs):
        h = 24 + k * grow + r.uniform(-3, 3)
        for j in range(11):
            q = -1 + j / 5
            leaf(cv, rx + q * 3, 244, q * h * 0.5 + 5, h * (0.74 - abs(q) * 0.2) * r.uniform(0.8, 1.1), [(HAIR[1], HAIR[2]), (HAIR[2], ROCK[4]), (ROCK[3], ROCK[5])][j % 3])
        for off, tall in ((-3, 0.80), (4, 1.0), (9, 0.72))[k % 2:]:
            ty = 244 - h * tall * 0.95
            cv.line([(rx, 244), (rx + off // 2, round(ty + h * 0.4)), (rx + off, round(ty))], PAPER[0])
            one = Cv(BW, BH)
            ear(one, rx + off, ty, round(h * 0.36), r.uniform(0.15, 0.45), (IVORY[1], IVORY[2], IVORY[3]))
            over(cv, one, HAIR[1])


def bg() -> Cv:
    cv = Cv(BW, BH)
    sky(cv)
    mountain(cv, smooth_line([(0, 58), (44, 46), (90, 60), (140, 50), (190, 64), (240, 60), (300, 72), (480, 70)], 7011, 12), 7012, (STEEL[2], NIGHT[4], IVORY[1]), 22)
    mountain(cv, smooth_line([(0, 60), (30, 64), (70, 76), (120, 78), (170, 74), (210, 66), (260, 70), (480, 80)], 7021, 8), 7022, (NIGHT[4], NIGHT[3], STEEL[2]), 12)
    village(cv)
    mountain(cv, smooth_line([(0, 70), (24, 76), (52, 88), (90, 97), (130, 98), (170, 92), (206, 90), (260, 96), (480, 96)], 7031, 6), 7032, (NIGHT[4], NIGHT[2], NIGHT[2]), 99)
    crag(cv)
    wear = ground(cv)
    scatter(cv, wear)
    reed_sea(cv, 103, 13, 7501, 2.6, (ROCK[3], ROCK[4], ROCK[5]), HAIR[2], 2.0)
    reed_sea(cv, 108, 15, 7502, 3.6, (ROCK[4], ROCK[5], IVORY[2]), HAIR[2], 2.5)
    reed_sea(cv, 114, 17, 7503, 5.2, (IVORY[1], IVORY[2], IVORY[3]), ROCK[3], 3.0)
    ledges(cv)
    for one, px, py in ((pole(), 2, 92), (den(), 36, 96), (sign(), 398, 96), (fire(1), 440, 122), (bones(), 444, 176), (bone_one(), 24, 178)):
        paste_in(cv, one, px, py)
    corner(cv, (50, 34, 18, 4), 7601, 7)
    corner(cv, (430, 446, 462, 476), 7602, 7)
    return cv


# ---------------------------------------------------------------- 예시 지도와 검사

def cell(name: str, i: int, j: int, fw: int, fh: int) -> Image.Image:
    return Image.open(OUT / name).convert("RGBA").crop((i * fw, j * fh, (i + 1) * fw, (j + 1) * fh))


def mobs() -> str:
    """이 사냥터의 몹이 아직 없으면 개미 둑의 몹을 빌려 세운다(미리보기 전용)"""
    return "mobs_wolfden.png" if (OUT / "mobs_wolfden.png").exists() else "mobs_anthill.png"


def king() -> tuple[str, int, int]:
    return ("boss_oneeye.png", 144, 112) if (OUT / "boss_oneeye.png").exists() else ("boss_bullfrog.png", 128, 112)


def demo(ts: dict[str, Cv], ps: dict[str, Cv]) -> Cv:
    """20x15칸 예시 지도. FieldScene.paintMap과 같은 순서로 깐다"""
    plan = ["####################", "####################", "#######......#######", "#####..........#####", "####............####", "###..............###", "##...............###",
            "##.......##.......##", "##......####......##", "##................##", "##.................#", "###.......##......##", "####.....####....###", "####################", "####################"]
    ch, cw = len(plan), len(plan[0])
    lane_ = [(9, 5), (9, 6), (8, 6), (7, 7), (6, 7), (6, 8), (6, 9), (7, 10), (7, 11), (7, 12)]
    way = {(i + k, j) for i, j in lane_ for k in (0, 1)} | {(i, 10) for i in range(8, 16)} | {(15, 9), (15, 8), (16, 8), (15, 11), (15, 12)}
    solid = lambda i, j: not (0 <= i < cw and 0 <= j < ch) or plan[j][i] == "#"
    way = {p for p in way if not solid(*p)}
    r = rng(5900)
    cv = Cv(cw * T, ch * T)
    dark = Image.new("RGBA", cv.im.size, (0, 0, 0, 0))
    for j in range(ch):
        for i in range(cw):
            if solid(i, j):
                name = f"base{r.integers(3)}" if not solid(i, j + 1) else f"face{r.integers(3)}" if not solid(i, j + 2) else f"top{r.integers(2)}"
            elif (i, j) in way:
                near = [(i, j - 1), (i + 1, j), (i, j + 1), (i - 1, j)]
                mask = sum(1 << k for k, p in enumerate(near) if p not in way and not solid(*p))
                name = f"edge{mask}" if mask else f"path{r.integers(4)}"
            else:
                name = f"extra{r.integers(2)}" if r.random() < 0.07 else f"floor{r.integers(6)}"
            cv.paste(ts[f"wolfden_{name}"], i * T, j * T)
            if not solid(i, j):
                for hit, box in ((solid(i, j - 1), (T, 5)), (solid(i - 1, j), (2, T))):
                    if hit:
                        dark.paste((24, 16, 16, 82), (i * T, j * T, i * T + box[0], j * T + box[1]))
    cv.im.alpha_composite(dark)
    put = [(ps[f"wolfden_{n}"].im, i, j) for n, i, j in (
        ("seat", 9.5, 4), ("reed0", 5, 4), ("reed1", 6, 4), ("reed0", 4, 5), ("pole", 14, 5), ("den", 4, 7), ("sign", 12, 7), ("bones", 3, 9), ("fire0", 12, 11), ("fire1", 5, 10),
        ("reed0", 17, 9), ("reed1", 17, 10), ("reed0", 3, 11), ("bones", 14, 12), ("reed1", 16, 12), ("reed0", 9, 9), ("pole", 4, 12), ("den", 16, 6))]
    field = Image.open(OUT / "heroes_field.png").convert("RGBA")
    put += [(field.crop((0, k * 144, 48, k * 144 + 48)), i, j) for k, (i, j) in enumerate(((9, 10), (7, 9), (6, 11), (10, 11)))]
    put += [(cell(mobs(), 0, k, 48, 48), i, j) for k, (i, j) in enumerate(((5, 9), (12, 10), (14, 8), (16, 11)))]
    for im, i, j in sorted(put, key=lambda q: q[2]):
        px, py = round(i * T + 12), j * T + 21
        if im.size == (48, 48):
            shade_oval(cv, px, py, 18, 6)
            py += 3
        paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - im.width // 2, py - im.height + 1)
    name, kw, kh = king()
    paste_in(cv, Cv(kw, kh).paste(cell(name, 0, 0, kw, kh), 0, 0), round(9.5 * T + 12) - kw // 2, 5 * T + 21 - kh + 2)
    return cv


def battle(back: Cv, boss: bool) -> Cv:
    cv = back.copy()
    name, kw, kh = king()
    who = [("heroes_battle.png", 0, k, 64, 64, px, py) for k, (px, py) in enumerate(((198, 156), (206, 216), (140, 140), (148, 200)))]
    who += [(name, 0, 0, kw, kh, 320, 206)] if boss else [(mobs(), 0, k, 48, 48, px, py) for k, px, py in ((0, 280, 150), (1, 276, 214), (2, 340, 142), (3, 336, 196))]
    for file, i, j, fw, fh, px, py in sorted(who, key=lambda q: q[6]):
        shade_oval(cv, px, py, 26 if fw < 100 else 90, 8)
        paste_in(cv, Cv(fw, fh).paste(cell(file, i, j, fw, fh), 0, 0), px - fw // 2, py - fh + 3)
    return cv


def gather(out: Path) -> None:
    """마지막 미리보기를 한 장에 모은다"""
    ims = [Image.open(out / f"{n}.png") for n in ("map", "bg", "battle", "battle_king", "props", "tiles")]
    w = 1440
    ims = [im.resize((w if im.width >= 1400 else im.width, round(im.height * w / im.width) if im.width >= 1400 else im.height), Image.Resampling.NEAREST) for im in ims]
    left, right = [ims[0], ims[4], ims[5]], [ims[1], ims[2], ims[3]]
    big = Image.new("RGB", (w * 2 + 12, max(sum(i.height + 12 for i in left), sum(i.height + 12 for i in right))), (24, 16, 16))
    for x0, col in ((0, left), (w + 12, right)):
        at = 0
        for im in col:
            big.paste(im, (x0, at))
            at += im.height + 12
    big.save(out / "all.png")


def main() -> None:
    ts, ps, back = tiles(), props(), bg()
    if len(sys.argv) > 1:
        out = Path(sys.argv[1])
        preview(atlas(ts, width=264)[0], out / "tiles.png", 5, bg="#ffffff")
        preview(atlas(ps, width=160)[0], out / "props.png", 6)
        preview(back.im, out / "bg.png", 3)
        preview(battle(back, False).im, out / "battle.png", 3)
        preview(battle(back, True).im, out / "battle_king.png", 3)
        preview(demo(ts, ps).im, out / "map.png", 3)
        gather(out)
    want = {f"wolfden_{k}{i}" for k, n in IDS for i in range(n)} | {f"wolfden_edge{i}" for i in range(1, 16)}
    if want != set(ts):
        raise ValueError(f"타일 이름이 규격과 다름 {want ^ set(ts)}")
    for n, c in ts.items():
        if not alpha(c).all() or (c.w, c.h) != (T, T):
            raise ValueError(f"타일 {n}: 빈 픽셀 또는 크기 오류")
    if {n: (c.w, c.h) for n, c in ps.items()} != {f"wolfden_{n}": size for n, size in SIZES.items()}:
        raise ValueError("소품 이름 또는 크기가 규격과 다름")
    for n, c in ps.items():
        ys = np.nonzero(alpha(c).any(1))[0]
        if len(ys) == 0 or c.h - 1 - ys[-1] > 2:
            raise ValueError(f"소품 {n}: 비었거나 아래 여백이 2px 초과")
        if clipped(c):
            raise ValueError(f"소품 {n}: 캔버스 끝에서 잘림")
    if not alpha(back).all() or (back.w, back.h) != (BW, BH):
        raise ValueError("bg_wolfden: 빈 픽셀 또는 크기 오류")
    flat_top(back, "bg_wolfden")
    tim, tpos = atlas(ts, width=264, pad=1)
    pim, ppos = atlas(ps, width=160, pad=1)
    for im, n in ((tim, "tiles_wolfden"), (pim, "props_wolfden"), (back.im, "bg_wolfden")):
        check(im, n)
    save(tim, "tiles_wolfden.png", tpos)
    save(pim, "props_wolfden.png", ppos)
    save(back.im, "bg_wolfden.png")


if __name__ == "__main__":
    main()
