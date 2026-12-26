"""벼랑 둥지(cliffnest)의 타일, 소품, 전투 배경을 그린다.

실행: python3 tools/art/place_cliffnest.py [미리보기 폴더]
- 출력: public/assets/의 tiles_cliffnest·props_cliffnest(png, json)와 bg_cliffnest.png
- 미리보기 폴더를 주면 확대 그림, 예시 지도, 예시 싸움을 그곳에 저장
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from pix import INK, OUT, PAL, Cv, atlas, preview, save
from region_goblin import shade_oval
from world import (BH, BW, T, alpha, check, clean, clipped, crag, fbm, flat_top, foliage, ground_uv, ink, lay, mesh, paste_in,
                   pebble, rim, rng, spots, tube, vnoise, worley)

GRASS, LEAF, DIRT, ROCK, HAIR = PAL["grass"], PAL["leaf"], PAL["dirt"], PAL["rock"], PAL["hair"]
STEEL, IVORY, PAPER, TEAL, LACQ = PAL["steel"], PAL["ivory"], PAL["paper"], PAL["teal"], PAL["lacquer"]
SKIN, ROSE, PURPLE, BLUE = PAL["skin"], PAL["rose"], PAL["purple"], PAL["blue"]
BRASS, RED, FIRE, FOX = PAL["brass"], PAL["red"], PAL["fire"], PAL["fox"]

# 어두운 색에서 밝은 색 순서
CLIFF = [PURPLE[0], LACQ[1], LACQ[2], LACQ[3], LACQ[4], SKIN[2]]
# 왕의 깃이 짙은 갈색이라 둥지와 판자는 바람에 바랜 은빛 나무로 한다
WOOD = [HAIR[0], HAIR[2], HAIR[3], ROCK[4], ROCK[5], IVORY[2]]
NEEDLE = [LEAF[0], TEAL[0], LEAF[1], LEAF[2], LEAF[3]]
PINE_BARK = [LACQ[0], LACQ[1], LACQ[2], LACQ[3], LACQ[4]]
SHELL = [IVORY[1], IVORY[2], PAPER[3], IVORY[3]]

IDS = ("top", 2), ("face", 3), ("base", 3), ("floor", 6), ("extra", 2), ("path", 4)
SIZES = {"nest": (46, 32), "pine": (60, 62), "ladder": (30, 50), "flag0": (36, 48), "flag1": (36, 48), "rock": (34, 46), "feathers": (32, 24), "seat": (156, 120)}

Pt = tuple[float, float]


def over(cv: Cv, one: Cv, line: str = INK) -> Cv:
    """이미 있는 그림 위에 얹는다. 겹치는 자리에는 line 색 테두리를 두른다"""
    lay(cv, np.zeros((cv.h, cv.w)), [line], alpha(one.copy().outline(line)) & alpha(cv) & ~alpha(one))
    return cv.paste(one, 0, 0)


# ---------------------------------------------------------------- 타일

# 바람에 눌려 납작하게 퍼진 풀
MATS = [[".ll.l.", "lmmlmm", ".dmmd."], ["..ll..", "lmmml.", ".mdmmd"], [".l.l", "lmml", ".dd."], ["ll.", "mml", ".d."]]
MAT_C = (GRASS[5], GRASS[4], GRASS[2])


def mat(cv: Cv, x: int, y: int, k: int, cols: tuple[str, str, str] = MAT_C) -> None:
    cv.grid(x, y, MATS[k % len(MATS)], {"l": cols[0], "m": cols[1], "d": cols[2]})


def wrapped(seed: int, var: int, cols: int, rows: int) -> np.ndarray:
    """맞은편과 이어지는 0~1 잡음. 가장자리 3px는 모든 번호가 같고 안쪽은 번호마다 다르다"""
    x, y = mesh(T, T)
    same, own = (vnoise(x * cols / T, y * rows / T, rng(*s).random((rows, cols))) for s in ((seed,), (seed, var + 1)))
    w = rim(reach=3)
    return same * (1 - w) + own * w


# 번호마다 풀이 난 자리. 고르게 흩지 않고 두 번호에만 모은다
FLOOR_MATS: list[list[tuple[int, int]]] = [[(9, 12)], [], [(3, 16), (8, 17), (6, 14)], [], [], [(13, 3), (17, 5)]]


def slab(var: int, plain: bool = False) -> Cv:
    """바람에 닳은 붉은 바위"""
    cv = Cv(T, T)
    # 얼룩이 타일 끝에서 끊기면 24px 간격의 점무늬가 된다. 가장자리에도 안쪽과 같은 세기의 얼룩을 두고 맞은편으로 잇는다
    lay(cv, clean((wrapped(7173, var, 3, 6) > 0.60).astype(float), 2), [SKIN[1], DIRT[3]])
    # 바람이 깎은 가로결. 끝에 걸친 것은 모든 번호가 함께 쓴다
    r = rng(7010 + var)
    marks = [(x, y, int(r.integers(3, 8)), i) for i, (x, y) in enumerate(spots(7020 + var, 5, 1, T - 6, 6))]
    marks = [(x, y, min(ln, T - 1 - x), i) for x, y, ln, i in marks] + [(20, 4, 7, 0), (22, 15, 4, 0)]
    for x, y, ln, i in marks:
        for ox in (0, -T):
            cv.rect(x + ox, y, ln, 1, (HAIR[3], SKIN[0], SKIN[2], HAIR[3], HAIR[3])[i])
    if plain:
        return cv
    if var == 3:
        # 갈라진 금. 아래 가장자리에 빛이 걸린다
        pts = [(5, 10), (9, 12), (13, 11), (18, 15)]
        cv.line([(a, b + 1) for a, b in pts[1:3]], SKIN[2]).line(pts, SKIN[0])
    for i, (x, y) in enumerate(FLOOR_MATS[var % 6]):
        mat(cv, x, y, i + var, (GRASS[5], GRASS[4], GRASS[3]))
    if var in (1, 4):
        x, y = spots(7050 + var, 1, 4, T - 7, 1)[0]
        pebble(cv, x, y, [SKIN[0], LACQ[4], SKIN[2], SKIN[3]], big=var == 4)
    return cv


def extra(var: int) -> Cv:
    cv = slab(6 + var, plain=True)
    if var == 0:
        # 떨어진 깃털. 끝이 검은 큰 깃과 솜깃
        cv.grid(2, 5, [
            "...............kk.",
            ".............kkddk",
            "..........kkkdddk.",
            ".......kkkwwwddk..",
            ".....kkwwwwqqdk...",
            "...kkwwwqqqwwk....",
            "..kwwqqqwwwwk.....",
            ".kwqqwwwiikk......",
            ".kqwiiikkk........",
            "kq.kkkk...........",
            "k.................",
        ], {"k": SKIN[0], "w": IVORY[3], "i": IVORY[2], "q": IVORY[1], "d": HAIR[2]})
        cv.grid(15, 17, [".w.w", "wwww", ".iw."], {"w": IVORY[3], "i": IVORY[2]})
        return cv
    # 깨진 알껍데기
    cv.grid(4, 8, [
        "...k.kk..k.",
        "..kwkwwkkwk",
        ".kwwwwwwwwk",
        ".kwwtwwwwik",
        ".kwwwwwtiik",
        "..kwwwiiik.",
        "...kkkkkk..",
    ], {"k": SKIN[0], "w": IVORY[3], "i": STEEL[3], "t": HAIR[3]})
    cv.grid(16, 16, ["kk..", "wwkk", "iwwk", ".kk."], {"k": SKIN[0], "w": IVORY[3], "i": STEEL[3]})
    cv.grid(14, 3, [".ww", "wik", "kk."], {"k": SKIN[0], "w": IVORY[3], "i": STEEL[3]})
    return cv


BOARD_TONE = (2, 3, 2)


def deck(var: int) -> Cv:
    """바위에 박은 판자 길. 판자 셋이 가로로 놓인다. 타일 끝에 닿는 판자의 밝기는 모든 번호가 같아 이음매가 보이지 않는다"""
    cv = Cv(T, T)
    r = rng(7101, var)
    for k in range(3):
        y, base = k * 8, BOARD_TONE[k]
        cv.rect(0, y, T, 8, WOOD[base]).rect(0, y, T, 1, WOOD[base + 1]).rect(0, y + 7, T, 1, HAIR[1])
        for _ in range(3):
            gx, gy = int(r.integers(1, 15)), y + int(r.integers(2, 6))
            cv.rect(gx, gy, int(r.integers(3, 8)), 1, WOOD[base - 1] if r.random() < 0.7 else WOOD[base + 1])
        if (k + var) % 3 != 1:
            # 판자의 이음과 못
            jx = int(r.integers(6, 18))
            cv.rect(jx, y, 1, 7, HAIR[1]).rect(jx + 1, y + 1, 1, 6, WOOD[base + 1])
            for nx in (jx - 2, jx + 3):
                cv.px(nx, y + 2, HAIR[1]).px(nx, y + 5, HAIR[1])
    if var == 3:
        cv.oval(9, 10, 5, 4, WOOD[1]).oval(10, 11, 3, 2, HAIR[1])
    return cv


def deck_edge(mask: int) -> Cv:
    """바위와 만나는 판자 끝. mask 1 위, 2 오른쪽, 4 아래, 8 왼쪽"""
    ground, wood = slab(mask % 6, plain=mask % 3 != 0), deck(mask % 4)
    keep = np.zeros((T, T), bool)
    r = rng(7201, mask)
    ends = []
    for k in range(3):
        x0 = [3, 1, 4][(k + mask) % 3] + int(r.integers(0, 2)) if mask & 8 else 0
        x1 = T - 1 - ([2, 4, 1][(k + mask) % 3] + int(r.integers(0, 2))) if mask & 2 else T - 1
        y0, y1 = k * 8, k * 8 + 7
        if k == 0 and mask & 1:
            y0 = 2
        if k == 2 and mask & 4:
            y1 = 18
        keep[y0:y1 + 1, x0:x1 + 1] = True
        ends.append((x0, x1, y0, y1))
    cv = ground
    # 판자 두께와 바위에 진 그늘
    low = np.zeros_like(keep)
    low[1:] = keep[:-1]
    side = np.zeros_like(keep)
    side[1:, 1:] = keep[:-1, :-1]
    arr, top = np.array(cv.im), np.array(wood.im)
    arr[keep] = top[keep]
    cv = Cv(T, T).paste(Image.fromarray(arr, "RGBA"), 0, 0)
    lay(cv, np.zeros((T, T)), [SKIN[0]], (low | side) & ~keep)
    for k, (x0, x1, y0, y1) in enumerate(ends):
        if k == 0 and mask & 1:
            cv.rect(x0, y0, x1 - x0 + 1, 1, WOOD[4])
        if k == 2 and mask & 4:
            cv.rect(x0, y1 - 1, x1 - x0 + 1, 1, WOOD[1]).rect(x0, y1, x1 - x0 + 1, 1, HAIR[1]).rect(x0, y1 + 1, x1 - x0 + 1, 1, HAIR[0]).rect(x0 + 1, y1 + 2, x1 - x0, 1, SKIN[0])
        # 잘린 끝의 나이테와 못
        if mask & 8:
            cv.rect(x0, y0, 1, y1 - y0, WOOD[4]).px(x0 + 3, y0 + 2, HAIR[0]).px(x0 + 3, y1 - 3, HAIR[0])
        if mask & 2:
            cv.rect(x1, y0, 1, y1 - y0 + 1, HAIR[1]).px(x1 - 3, y0 + 2, HAIR[0]).px(x1 - 3, y1 - 3, HAIR[0])
    return cv


def wall_top(var: int) -> Cv:
    """벼랑 위의 어두운 바위와 이끼. 넓은 자리를 덮으므로 얼룩을 타일 끝에서 끊지 않고 맞은편으로 잇는다"""
    cv = Cv(T, T).rect(0, 0, T, T, LEAF[0])
    # 드러난 바위는 이끼와 밝기가 같은 색이라야 넓게 깔아도 얼룩의 되풀이가 보이지 않는다
    lay(cv, clean((wrapped(7545, var, 3, 9) > 0.60).astype(float), 2), [LEAF[0], ROCK[0]])
    for i, (px, py) in enumerate(spots(7310 + var, 9, 0, T - 6, 5)):
        mat(cv, px, py, i, (GRASS[1], GRASS[0], ROCK[0]) if i % 4 == 0 else (GRASS[0], GRASS[0], ROCK[0]))
    # 이음매에 걸친 풀은 두 번호가 함께 쓴다. 없으면 24px마다 빈 줄이 보인다
    for i, (px, py) in enumerate(((20, 3), (21, 12), (22, 19), (4, 22), (14, 23))):
        for ox in (0, -T):
            for oy in (0, -T):
                mat(cv, px + ox, py + oy, i, (GRASS[0], GRASS[0], ROCK[0]))
    return cv


# 세로 금의 자리. 가운데 줄(y=24)에서는 모든 번호가 같은 자리를 지나 위아래 칸을 아무렇게나 이어도 맞는다
CUT = (4, 11, 19)
SWAY = [[(2, 1, 2, -1), (-2, 1, -1, 3), (0, -3, 2, 1)], [(-2, 2, 0, 3), (3, 1, 2, -2), (-2, 1, -3, -1)], [(3, 1, -2, 0), (3, -2, 2, 3), (1, 2, 0, -3)]]
# 기둥마다 가로로 끊긴 자리
BREAKS: list[list[tuple[int, ...]]] = [[(12,), (31,), (16, 38)], [(36,), (), (31,)], [(16, 39), (12, 33), ()]]
NESTED = 1


def cliff(var: int) -> tuple[Cv, Cv]:
    """세로로 갈라진 절벽 두 칸(24x48)을 한 번에 그려 위아래 칸으로 나눈다"""
    h = T * 2
    cv = Cv(T, h)
    x, y = mesh(T, h)
    r = rng(7401, var)
    ys = np.arange(h)
    cuts = [np.round(np.interp(ys, [0, 12, 24, 36, 47], [c + s[0], c + s[1], c, c + s[2], c + s[3]]))[:, None] for c, s in zip(CUT, SWAY[var])]
    # 0번 기둥은 타일 끝을 넘어 이어진다
    k = np.where((x >= cuts[0]) & (x < cuts[1]), 1, np.where((x >= cuts[1]) & (x < cuts[2]), 2, 0))
    left = np.choose(k, [np.where(x >= cuts[2], cuts[2], cuts[2] - T), cuts[0] + x * 0, cuts[1] + x * 0])
    right = np.choose(k, [np.where(x >= cuts[2], cuts[0] + T, cuts[0]), cuts[1] + x * 0, cuts[2] + x * 0])
    t = (x - left) / np.maximum(right - left, 1)
    tone = np.array([0.25, -0.35, 0.05])[k]
    n = vnoise(x * 6 / T, y / 5, rng(7402).random((16, 6)))
    own = vnoise(x / 2.5, y / 6, rng(7403, var).random((16, 16)))
    inner = np.clip(np.minimum(x, T - 1 - x) / 4, 0, 1) * np.clip(np.abs(y - 23.5) / 5, 0, 1)
    n = n * (1 - inner) + own * inner
    lev = 3.9 + tone - t * 2.3 + (n - 0.5) * 1.3
    lev = np.where(x - left < 1, 0.4, np.where(x - left < 2, lev + 0.7, lev))
    for c in range(3):
        for b in BREAKS[var][c]:
            slope = -1 if (c + var) % 2 else 1
            line = b + np.round(t * 3 * slope)
            # 위아래 칸이 만나는 줄은 비워 둔다. 단이 걸치면 다른 번호와 이을 때 어긋난다
            here = (k == c) & (x > 0 if c else True) & ((y < 21) | (y > 26))
            # 끊긴 자리 아래는 앞으로 나온 단이다. 윗면이 두 줄로 밝아야 널빤지가 아니라 바위로 읽힌다
            lev = np.where(here & (y > line) & (y < line + 10), lev + 0.5, lev)
            lev = np.where(here & (y == line + 2), np.maximum(lev, 4.3 - t * 1.2), lev)
            lev = np.where(here & (y == line + 1), 5.6 - t * 1.4, lev)
            lev = np.where(here & (y == line), 0.6, lev)
            lev = np.where(here & (y >= line - 3) & (y < line), np.minimum(lev, 2.4 - t), lev)
    lev = lev + np.interp(y, [0, 6, 24, 40, 48], [-0.6, 0.2, 0.0, -0.4, -1.0])
    lay(cv, clean(np.clip(np.floor(lev), 0, 5)), CLIFF)
    if var == NESTED:
        swallows(cv)

    # 벼랑 끝을 덮은 이끼
    xs = np.arange(T)
    lip = [4] + [int(v) for v in r.integers(3, 7, 7)] + [4]
    top = np.round(np.interp(xs, np.linspace(0, T, 9), lip)).astype(int)
    for i in range(T):
        jag = int(top[i]) + (i * 7 + var * 3) % 5 % 3 - 1
        cv.rect(i, 0, 1, jag, GRASS[2]).px(i, 0, GRASS[1]).px(i, 1, GRASS[4 if (i + var) % 4 else 3]).px(i, jag - 1, GRASS[3])
        cv.rect(i, jag, 1, 2, PURPLE[0])

    # 발치에 떨어진 돌과 풀
    foot = [44] + [int(v) for v in r.integers(42, 46, 5)] + [44]
    bot = np.round(np.interp(xs, np.linspace(0, T, 7), foot)).astype(int)
    for i in range(T):
        for j in range(int(bot[i]), h):
            cv.px(i, j, PURPLE[0] if j == bot[i] else SKIN[0] if j < 47 else HAIR[3])
    pebble(cv, int(r.integers(1, 8)), 42, [LACQ[0], LACQ[2], LACQ[4], SKIN[2]], big=True)
    pebble(cv, int(r.integers(12, 19)), 43, [LACQ[0], LACQ[2], LACQ[3], SKIN[2]], big=var == 2)
    for i, bx in enumerate((0, 9, 16)):
        mat(cv, bx + var, 44, i + var)
    up_, dn_ = Cv(T, T), Cv(T, T)
    up_.paste(cv.im.crop((0, 0, T, T)), 0, 0)
    dn_.paste(cv.im.crop((0, T, T, h)), 0, 0)
    return up_, dn_


def swallows(cv: Cv) -> None:
    """진흙을 물어다 붙인 제비집. 새끼 둘이 고개를 내밀었다"""
    cv.grid(2, 6, [
        "....kkkk...kkkk.....",
        "...kbbbbk.kbbbbk....",
        "..kbbBbbbkbbBbbbk...",
        "..kbwkbwkbkbwkwbk...",
        "..kbyyybbbkbyyybk...",
        "..krooorrbkrooork...",
        "kkkkwowwrkkkwowwkkk.",
        "kPpPkkkkPpPpkkkPpPdk",
        "kpqppqpPpqppqpPpqqdk",
        ".kqpPqqpqqpPqqpqqdk.",
        ".kdqpqdqpqdqpqdqddk.",
        "..kkdqqddqqddqqdkk..",
        "....kkkdddddddkk....",
        ".......kkkkkkk......",
    ], {"k": INK, "b": BLUE[2], "B": BLUE[3], "w": IVORY[3], "y": BRASS[3], "o": RED[1], "r": FIRE[1], "p": PAPER[1], "P": PAPER[3], "q": PAPER[0], "d": HAIR[2]})


def tiles() -> dict[str, Cv]:
    out = {f"floor{i}": slab(i) for i in range(6)} | {f"extra{i}": extra(i) for i in range(2)} | {f"top{i}": wall_top(i) for i in range(2)}
    out |= {f"path{i}": deck(i) for i in range(4)} | {f"edge{i}": deck_edge(i) for i in range(1, 16)}
    for i in range(3):
        out[f"face{i}"], out[f"base{i}"] = cliff(i)
    return {f"cliffnest_{k}": v for k, v in out.items()}


# ---------------------------------------------------------------- 소품 부품

def redrock(cv: Cv, pts: list[Pt], seed: int, cw: float = 7, ch: float = 13, bias: float = 0.0, ramp: list[str] = CLIFF) -> np.ndarray:
    """세로로 갈라진 붉은 바위. 왼쪽은 달빛, 오른쪽은 보랏빛 그늘"""
    m = Cv(cv.w, cv.h)
    m.poly([(round(a), round(b)) for a, b in pts], INK)
    mask = alpha(m)
    x, y = mesh(cv.w, cv.h)
    lf = np.where(mask.any(1), mask.argmax(1), 0)[:, None]
    rt = np.where(mask.any(1), mask.shape[1] - 1 - mask[:, ::-1].argmax(1), 1)[:, None]
    s = (x - lf) / np.maximum(rt - lf, 1)
    r = rng(seed)
    j = [(r.random((40, 40)) - 0.5) * 0.7 for _ in range(2)]
    wx = x + (fbm(x, y, 9, 9, seed + 1, 2) - 0.5) * 4
    ci, cj, f1, f2, dx, dy = worley(wx / cw + 3, y / ch + 3, *j)
    tone = r.random((40, 40))[cj, ci] - 0.5
    lev = 3.7 + bias + tone * 1.3 - dx * 1.5 - dy * 1.3 - s * 1.8 + (fbm(x, y, 2.5, 4, seed + 2, 1) - 0.5) * 0.8
    lev = np.where(f2 - f1 < 0.09, np.minimum(lev, 1), lev)
    pad = np.pad(mask, 1)
    up, lft = pad[:-2, 1:-1], pad[1:-1, :-2]
    lev = np.where(mask & (~up | ~lft) & (s < 0.7), np.maximum(lev, 4.4), lev)
    lay(cv, clean(np.clip(np.floor(lev), 0, len(ramp) - 1)), ramp, mask)
    return mask


def log(cv: Cv, pts: list[Pt], thick: int, tone: int, line: str = HAIR[0], cap: bool = False) -> None:
    """나뭇가지 하나. 위는 밝고 아래는 어둡다. cap이면 잘린 단면을 보인다"""
    one = Cv(cv.w, cv.h)
    p = [(round(a), round(b)) for a, b in pts]
    for j in range(thick):
        c = WOOD[min(5, tone + 1)] if j == 0 else WOOD[max(1, tone - 1)] if j == thick - 1 and thick > 1 else WOOD[tone]
        one.line([(a, b + j) for a, b in p], c)
    if cap:
        a, b = p[0]
        one.oval(a - 1, b - 1, 4, thick + 2, WOOD[4]).rect(a, b + thick // 2, 2, 1, WOOD[1])
    over(cv, one, line)


def bowl(cv: Cv, cx: float, rim_y: float, rx: float, ry: float, deep: float, seed: int, rows: int, thick: int) -> None:
    """나뭇가지를 엮은 둥지의 앞면. 아래에서 위로 쌓아 윗가지가 아랫가지를 덮는다"""
    r = rng(seed)
    x, y = mesh(cv.w, cv.h)
    half = lambda v: rx * np.sqrt(np.clip(1 - np.clip(v, 0, 1) ** 2.2 * 0.62, 0, 1))
    front = ry * np.sqrt(np.clip(1 - ((x - cx) / rx) ** 2, 0, 1)) * 0.75
    v = np.clip((y - rim_y - front) / (deep - ry * 0.75), 0, 1)
    lay(cv, x * 0, [WOOD[0]], (np.abs(x - cx) < half(v) - 1) & (y >= rim_y + front - 2) & (y <= rim_y + deep - ry * 0.3 * ((x - cx) / (rx * 0.6)) ** 2))
    for i in range(rows):
        v0 = 1 - i / max(rows - 1, 1)
        w, sag = float(half(v0)), ry * 0.75 * (1 - v0 * 0.7)
        cuts = [-1.42, -0.62 + r.uniform(-0.25, 0.25), 0.18 + r.uniform(-0.25, 0.25), 0.80 + r.uniform(-0.2, 0.2), 1.42]
        for k in r.permutation(4):
            a, b = max(-1.48, cuts[k] - 0.16), min(1.48, cuts[k + 1] + 0.16)
            tilt = r.uniform(-1.6, 1.6) * thick / 4
            pts = []
            for q in np.linspace(a, b, 8):
                py = rim_y + v0 * (deep - thick - sag) + sag * math.cos(q) + tilt * (q - (a + b) / 2) * 2
                pts.append((cx + w * math.sin(q), min(py, rim_y + deep - thick)))
            # 왼쪽은 달빛을 받고 오른쪽과 아래는 그늘진다
            tone = 3 - (k == 3) - (v0 > 0.8) + int(r.integers(0, 2)) * (k < 3)
            log(cv, pts, thick - int(r.integers(0, 2)) * (thick > 3), max(1, tone), cap=thick > 3 and r.random() < 0.5)


def egg(cv: Cv, cx: float, cy: float, rx: float, ry: float, seed: int, line: str = INK, ramp: list[str] = SHELL, dot: str = HAIR[3]) -> None:
    one = Cv(cv.w, cv.h)
    x, y = mesh(cv.w, cv.h)
    ny = (y - cy) / ry
    nx = (x - cx) / (rx * (1 - np.clip(-ny, 0, 1) * 0.22))
    lev = 2.9 - nx * 1.0 - ny * 1.1
    m = np.hypot(nx, ny) <= 1
    lay(one, np.clip(np.floor(lev), 0, 3), ramp, m)
    r = rng(seed)
    for _ in range(max(3, round(rx * ry / 7))):
        px, py = cx + r.uniform(-0.7, 0.7) * rx, cy + r.uniform(-0.6, 0.7) * ry
        if math.hypot((px - cx) / rx, (py - cy) / ry) < 0.72:
            one.rect(round(px), round(py), 1 + int(rx > 5 and r.random() < 0.6), 1, dot)
    over(cv, one, line)


def mats_at(cv: Cv, y: int, xs: tuple[int, ...]) -> None:
    for i, x in enumerate(xs):
        mat(cv, x, y + i % 2, i)


# ---------------------------------------------------------------- 소품

def nest() -> Cv:
    """알 셋을 담요로 덮어 둔 작은 둥지"""
    cv = Cv(46, 32)
    x, y = mesh(46, 32)
    lay(cv, x * 0, [INK], np.hypot((x - 22.5) / 19, (y - 14) / 6) < 1)
    # 뒤쪽 가장자리의 가지
    for i, (a, b, c) in enumerate((((4, 13), (12, 8), (22, 7)), ((18, 8), (30, 7), (41, 13)), ((7, 10), (16, 7), (27, 8)), ((25, 8), (36, 8), (42, 5)), ((3, 6), (9, 10), (15, 10)))):
        log(cv, [a, b, c], 2, 2 + i % 2)
    egg(cv, 15, 11.5, 5.5, 7.5, 7601)
    egg(cv, 31, 12, 5.5, 7.2, 7603)
    egg(cv, 23, 10.5, 6, 8.5, 7602)
    # 한쪽에 걸친 포대기
    one = Cv(46, 32)
    one.poly([(24, 13), (31, 11), (39, 14), (40, 21), (36, 24), (33, 20), (28, 19)], ROSE[1])
    one.line([(24, 13), (31, 11), (38, 13)], ROSE[2]).line([(36, 23), (40, 20)], ROSE[0]).dots([(29, 15), (33, 14), (32, 18), (36, 17), (36, 21)], IVORY[3])
    bowl(cv, 22.5, 12, 20, 6, 18, 7610, 5, 3)
    over(cv, one)
    for a, b in (((3, 20), (0, 15)), ((42, 19), (45, 14)), ((8, 27), (3, 29))):
        log(cv, [a, b], 1, 3)
    cv.grid(5, 10, ["l.l", "mlm", ".m."], {"l": LEAF[4], "m": LEAF[2]})
    return ink(cv)


def pine() -> Cv:
    """바람에 떠밀려 한쪽으로 휜 소나무. 가지도 모두 바람 쪽으로 쏠렸다"""
    w, h = 60, 62
    cv = Cv(w, h)
    pad = lambda pads, seed: foliage(cv, pads, NEEDLE, seed, ragged=0.34, cell=(3.2, 1.7), rough=0.5, flat=0.6)
    pad([(33, 27, 13, 5, -0.24), (46, 13, 10, 5, -0.2)], 7701)
    tube(cv, [(13, 57, 5.5), (12, 49, 4.4), (11, 41, 4.0), (14, 33, 3.7), (21, 26, 3.3), (29, 20, 2.8), (37, 15, 2.2), (46, 12, 1.5)], PINE_BARK, 7702, 1.4)
    tube(cv, [(12, 41, 2.6), (22, 38, 1.9), (33, 37, 1.4)], PINE_BARK, 7703, 1.2)
    tube(cv, [(18, 28, 2.2), (16, 19, 1.6), (22, 12, 1.2)], PINE_BARK, 7704, 1.2)
    # 바람 맞는 쪽에 부러져 남은 가지
    tube(cv, [(11, 45, 1.9), (4, 42, 1.0)], PINE_BARK, 7705, 1.0)
    pad([(38, 37, 14, 6, -0.02), (30, 35, 9, 5, 0.06), (47, 25, 11, 6, -0.06), (38, 23, 10, 5, 0.04), (27, 10, 11, 5.5, 0.06), (18, 11, 7, 4, 0.08), (44, 10, 13, 6, 0.06), (52, 14, 7, 4, -0.08)], 7710)
    for pts, sd in (([(3, 60), (4, 54), (10, 52), (17, 53), (24, 56), (27, 60)], 7720),):
        one = Cv(w, h)
        redrock(one, pts, sd, 7, 6)
        over(cv, one)
    mats_at(cv, 57, (1, 14, 23))
    return ink(cv)


def ladder() -> Cv:
    """말뚝 둘에 매어 바위에 드리운 밧줄 사다리"""
    w, h = 30, 50
    cv = Cv(w, h)
    rope = [DIRT[1], PAPER[0], PAPER[2]]
    pts = [(3, 48), (4, 34), (2, 22), (5, 13), (24, 13), (27, 24), (25, 36), (27, 48)]
    m = redrock(cv, pts, 7801, 13, 22, -0.4)
    # 사다리 뒤는 어둡게 눌러 발판이 또렷하다
    x, _ = mesh(w, h)
    lay(cv, np.where(x < 14, 1.0, 0.0), [LACQ[1], LACQ[2]], m & (x > 8) & (x < 22))
    cv.line([(12, 14), (13, 24), (11, 33), (13, 47)], PURPLE[0]).line([(18, 14), (17, 28), (19, 47)], PURPLE[0])
    for i in range(2, 28):
        t = int(alpha(cv)[:, i].argmax())
        cv.rect(i, t, 1, 2 + i % 3 % 2, GRASS[3]).px(i, t, GRASS[5 if i % 3 else 4])
    for px in (6, 20):
        one = Cv(w, h)
        one.rect(px, 3, 4, 13, WOOD[2]).rect(px, 3, 1, 13, WOOD[4]).rect(px + 3, 3, 1, 13, WOOD[1]).rect(px, 2, 4, 2, WOOD[5])
        over(cv, one)
    one = Cv(w, h)
    for i, ry in enumerate((17, 24, 31, 38)):
        d = i % 2
        one.line([(7, ry + d), (22, ry + 1 - d)], WOOD[5]).line([(7, ry + 1 + d), (22, ry + 2 - d)], WOOD[3])
    over(cv, one)
    # 줄이 발판 앞을 지나고 끝은 바닥에 늘어진다
    one = Cv(w, h)
    for side in ([(8, 9), (8, 20), (7, 30), (8, 40), (7, 45)], [(20, 9), (20, 20), (21, 30), (20, 40), (22, 45)]):
        one.line(side, rope[2]).line([(a + 1, b) for a, b in side], rope[1])
    over(cv, one)
    for px in (5, 19):
        cv.rect(px, 7, 6, 4, INK).rect(px, 8, 6, 2, rope[1]).rect(px, 8, 6, 1, rope[2])
    for i, ry in enumerate((17, 24, 31, 38)):
        for px, o in ((7, i % 2), (20, 1 - i % 2)):
            cv.rect(px, ry + o, 3, 2, rope[2]).rect(px, ry + 1 + o, 3, 1, rope[0])
    mats_at(cv, 46, (1, 12, 23))
    return ink(cv)


# 오방색. (어두운, 바탕, 밝은)
FIVE = [(BLUE[1], BLUE[2], BLUE[3]), (RED[1], RED[2], RED[3]), (BRASS[1], BRASS[2], BRASS[3]), (IVORY[1], IVORY[2], IVORY[3]), (TEAL[0], TEAL[1], TEAL[2])]


def streamer(cv: Cv, x0: float, y0: float, ln: int, wide: int, phase: float, cols: tuple[str, str, str], drop: float = 0.16) -> None:
    """바람에 펄럭이는 천 한 가닥. 물결의 오르막은 밝고 내리막은 어둡다"""
    one = Cv(cv.w, cv.h)
    for i in range(ln):
        t = i / ln
        amp = 0.6 + t * 2.4
        yy = y0 + math.sin(i * 0.42 + phase) * amp + i * drop
        slope = math.cos(i * 0.42 + phase)
        c = cols[2] if slope < -0.35 else cols[0] if slope > 0.55 else cols[1]
        tail = wide - (2 if i > ln - 3 else 0) - (i > ln - 6 and i % 2)
        for j in range(max(1, tail)):
            one.px(round(x0 + i), round(yy) + j, c if j else cols[2] if slope < 0.5 else cols[1])
    over(cv, one)


def flag(k: int) -> Cv:
    """돌무더기에 꽂은 장대와 오색 천"""
    cv = Cv(36, 48)
    tube(cv, [(8, 46, 1.9), (8, 24, 1.7), (7, 4, 1.4)], WOOD, 7901, 0.6)
    for i, (y0, ln) in enumerate(((26, 19), (21, 23), (16, 25), (11, 24), (6, 26))):
        streamer(cv, 9, y0, ln, 5, i * 1.3 + k * 2.2, FIVE[(i + 2) % 5], 0.10 + (0.10 if k else 0.0) + i * 0.02)
    # 천을 묶은 매듭과 방울
    cv.rect(6, 5, 4, 26, WOOD[3]).rect(6, 5, 1, 26, WOOD[5]).rect(9, 5, 1, 26, WOOD[1])
    for y0 in (7, 12, 17, 22, 27):
        cv.rect(6, y0, 4, 2, RED[2]).px(9, y0 + 1, RED[1])
    one = Cv(36, 48)
    one.oval(5, 1, 6, 5, BRASS[2]).rect(6, 2, 2, 1, BRASS[3]).px(9, 4, BRASS[1])
    over(cv, one)
    for i, pts in enumerate(([(1, 46), (2, 40), (7, 38), (9, 46)], [(8, 46), (9, 39), (14, 40), (17, 46)], [(4, 46), (5, 42), (11, 42), (13, 46)])):
        st = Cv(36, 48)
        redrock(st, pts, 7910 + i, 5, 5, 0.3)
        over(cv, st)
    mats_at(cv, 43, (1, 14))
    return ink(cv)


def rock() -> Cv:
    """넓적한 바위 위에 작은 돌 하나로 괴어 놓은 큰 바위. 한쪽으로 기울어 곧 굴러떨어질 듯하다"""
    w, h = 34, 46
    c = CLIFF
    cv = Cv(w, h)
    # 받침 바위
    cv.poly([(2, 44), (3, 38), (8, 34), (23, 33), (30, 37), (31, 44)], c[3])
    cv.poly([(3, 38), (8, 34), (23, 33), (26, 35), (12, 38)], c[5]).poly([(2, 44), (3, 38), (12, 38), (11, 44)], c[4]).poly([(21, 44), (22, 37), (26, 35), (30, 37), (31, 44)], c[1])
    cv.line([(12, 39), (11, 43)], c[1]).line([(16, 38), (17, 41), (16, 44)], c[0]).line([(21, 38), (21, 43)], c[2])
    # 괸 돌
    one = Cv(w, h)
    one.poly([(10, 34), (10, 29), (14, 26), (19, 27), (20, 32), (18, 35)], c[2]).poly([(10, 33), (10, 29), (14, 27), (15, 30), (13, 34)], c[4]).line([(10, 29), (14, 27)], c[5])
    over(cv, one)
    # 기운 큰 바위
    top = Cv(w, h)
    top.poly([(2, 6), (11, 2), (22, 5), (32, 14), (31, 21), (24, 27), (14, 28), (6, 21)], c[3])
    top.poly([(2, 6), (11, 2), (22, 5), (15, 11), (6, 11)], c[5]).poly([(2, 6), (6, 11), (9, 19), (6, 21)], c[4]).poly([(6, 11), (15, 11), (17, 19), (9, 19)], c[4])
    top.poly([(22, 5), (32, 14), (24, 17), (15, 11)], c[3]).poly([(32, 14), (31, 21), (24, 27), (24, 17)], c[1]).poly([(9, 19), (17, 19), (24, 17), (24, 27), (14, 28), (6, 21)], c[2])
    top.line([(6, 11), (15, 11), (24, 17), (31, 14)], c[5]).line([(15, 12), (17, 19), (24, 18)], c[1]).line([(9, 19), (17, 19)], c[1]).line([(24, 18), (24, 26)], c[0])
    # 물결처럼 새겨진 바위 결과 금
    top.line([(8, 14), (14, 14)], c[3]).line([(9, 16), (15, 16)], c[3]).line([(11, 22), (20, 22)], c[1]).line([(12, 25), (18, 25)], c[1]).line([(18, 8), (20, 11), (25, 13)], c[1])
    top.line([(5, 6), (11, 4)], SKIN[3])
    over(cv, top)
    m = alpha(top)
    for i in range(12, 28):
        t = int(m[:, i].argmax())
        if i % 7 < 5:
            cv.rect(i, t, 1, 2 + i % 2, GRASS[3]).px(i, t, GRASS[5])
    mats_at(cv, 41, (1, 13, 24))
    return ink(cv)


def plume(cv: Cv, a: Pt, b: Pt, wide: float, cols: tuple[str, str, str], tip: str | None = None) -> None:
    """깃 하나. a는 깃대 끝, b는 깃 끝"""
    one = Cv(cv.w, cv.h)
    x, y = mesh(cv.w, cv.h)
    vx, vy = b[0] - a[0], b[1] - a[1]
    ln = math.hypot(vx, vy)
    t = ((x - a[0]) * vx + (y - a[1]) * vy) / ln**2
    s = ((x - a[0]) * -vy + (y - a[1]) * vx) / ln
    half = wide * np.interp(t, [0.14, 0.35, 0.75, 1.0], [0.3, 0.9, 1.0, 0.25])
    m = (t > 0.14) & (t <= 1) & (np.abs(s) <= half)
    lev = np.where(np.abs(s) < 0.5, 0, np.where(s * (1 if vx > 0 else -1) < 0, 2, 1))
    lay(one, lev, list(cols), m)
    if tip:
        lay(one, x * 0, [tip], m & (t > 0.74) & (np.abs(s) >= 0.5))
    one.line([(round(a[0]), round(a[1])), (round(a[0] + vx * 0.2), round(a[1] + vy * 0.2))], PAPER[3])
    over(cv, one)


def feathers() -> Cv:
    """솜깃 더미에 큰 깃이 이리저리 꽂혔다"""
    w, h = SIZES["feathers"]
    cv = Cv(w, h)
    white, brown, navy = (IVORY[1], IVORY[2], IVORY[3]), (DIRT[0], DIRT[2], DIRT[4]), (BLUE[0], BLUE[2], BLUE[3])
    for a, b, wide, cols, tip in (((13, 22), (6, 2), 2.6, brown, HAIR[0]), ((19, 22), (27, 3), 2.6, navy, None), ((16, 23), (17.5, 1.5), 2.8, white, HAIR[1])):
        plume(cv, a, b, wide, cols, tip)
    # 솜깃 뭉치. 하나씩 둥글게 떼어 그려야 접시로 보이지 않는다
    for cx, cy, rx, ry in ((9, 17.5, 4.5, 3.6), (23, 17.5, 4.5, 3.6), (16, 16.5, 5.2, 4.2), (6, 20, 4.6, 2.8), (26.5, 20, 4.4, 2.8), (12, 20, 5, 3), (20.5, 20, 5, 3)):
        one = Cv(w, h)
        x, y = mesh(w, h)
        nx, ny = (x - cx) / rx, (y - cy) / ry
        lay(one, clean(np.clip(np.floor(2.9 - nx * 0.9 - ny * 1.5), 0, 3)), [IVORY[1], IVORY[2], PAPER[3], IVORY[3]], np.hypot(nx, ny) < 1)
        over(cv, one, IVORY[0])
    # 앞에 누운 깃 둘
    plume(cv, (18, 21), (3, 15), 2.2, white, HAIR[1])
    plume(cv, (15, 21), (30, 16), 2.2, brown, HAIR[0])
    return ink(cv)


def bib(cv: Cv, x: int, y: int, k: int, tilt: int = 0) -> None:
    """빨랫줄에 널린 턱받이. (x, y)는 왼쪽 끈이 줄에 걸린 자리"""
    cols = [(IVORY[1], IVORY[2], IVORY[3], RED[2]), (ROSE[0], ROSE[1], ROSE[2], IVORY[3]), (TEAL[1], TEAL[2], TEAL[3], IVORY[3]), (BRASS[1], BRASS[2], BRASS[3], RED[2]), (BLUE[2], BLUE[3], BLUE[4], IVORY[3])][k % 5]
    one = Cv(cv.w, cv.h)
    rows = ["bb.......bb", "mbb.....bbm", "mmbb...bbmd", "mmmbbbbbmmd", "mmmmmmmmmmd", "mmmmmmmmmmd", "mmmmmmmmmmd", "mmmmmmmmmmd", ".mmmmmmmmd.", "..mmmmmmd..", "...ddddd..."]
    for j, row in enumerate(rows):
        o = round(tilt * j / 9)
        one.grid(x + o, y + j, [row], {"b": cols[3], "m": cols[1], "d": cols[0]})
    o = round(tilt * 6 / 9)
    one.rect(x + o, y + 3, 1, 5, cols[2])
    mark = [["r.r", "rrr", ".r."], [".w.", "www", ".w."], ["w.w", ".w.", "w.w"], ["rr.", "rrr", ".rr"], [".w.", "w.w", ".w."]][k % 5]
    one.grid(x + 4 + o, y + 5, mark, {"r": cols[3], "w": cols[3]})
    over(cv, one)
    for px in (x + 1, x + 9):
        cv.rect(px, y - 2, 1, 4, PAPER[3]).px(px, y - 3, INK)


def seat() -> Cv:
    """통나무를 엮은 거대한 둥지. 왕이 가운데를 가리므로 볼 것은 양 끝과 왕의 머리 위 빨랫줄에 둔다"""
    w, h = SIZES["seat"]
    cv = Cv(w, h)
    x, y = mesh(w, h)
    cx, ry_ = 77.5, 70
    # 둥지 속. 뒤쪽 벽은 어둡고 가운데 마른풀이 깔렸다
    lay(cv, x * 0, [HAIR[0]], np.hypot((x - cx) / 68, (y - ry_) / 17) < 1)
    r = rng(8202)
    bed = np.hypot((x - cx) / 62, (y - ry_ - 3) / 13) < 1
    lay(cv, x * 0, [DIRT[1]], bed)
    for _ in range(420):
        px, py, ln = int(r.integers(12, 144)), int(r.integers(ry_ - 12, ry_ + 17)), int(r.integers(4, 10))
        if bed[py, px] and bed[py, min(px + ln, w - 1)]:
            cv.line([(px, py), (px + ln, py + int(r.integers(-2, 3)))], [DIRT[2], DIRT[3], DIRT[2], PAPER[1]][int(r.integers(4))])
    for i in range(16):
        a = -1.45 + i * 0.19 + r.uniform(-0.06, 0.06)
        b = a + r.uniform(0.3, 0.55)
        pts = [(cx + 70 * math.sin(q), ry_ + 2 - 17 * math.cos(q) + r.uniform(-1, 1)) for q in np.linspace(a, min(b, 1.5), 4)]
        log(cv, pts, 4, 1 + int(r.integers(0, 3)))
    # 빨랫줄 장대
    for px, top, lean in ((12, 3, 1), (143, 5, -1)):
        one = Cv(w, h)
        tube(one, [(px + lean * 3, 92, 3.0), (px + lean, 48, 2.7), (px, top, 2.2)], WOOD, 8210 + px, 0.8)
        over(cv, one)
        one = Cv(w, h)
        one.line([(px - 6, top + 7), (px + 6, top + 5)], WOOD[4]).line([(px - 6, top + 8), (px + 6, top + 6)], WOOD[2])
        over(cv, one)
        cv.rect(px - 3, top + 5, 7, 3, PAPER[1]).rect(px - 3, top + 5, 7, 1, PAPER[3]).rect(px - 3, top + 7, 7, 1, DIRT[1])
    line = lambda q: 9 + 9 * (1 - ((q - 77.5) / 65) ** 2)
    pts = [(q, round(line(q))) for q in range(13, 144)]
    cv.dots([(a, b + 1) for a, b in pts], INK).dots(pts, PAPER[3])
    for i, bx in enumerate((22, 41, 60, 79, 98, 117)):
        bib(cv, bx, round(line(bx + 5)) + 1, [0, 1, 3, 4, 2, 0][i] if i < 5 else 1, [1, 0, 1, 0, 1, 1][i])
    # 왼쪽에 고이 묻어 둔 알. 털모자를 씌웠다
    egg(cv, 36, 60, 9, 12, 8221)
    egg(cv, 21, 62, 9.5, 13, 8220)
    hat = Cv(w, h)
    hat.poly([(12, 56), (14, 49), (20, 46), (27, 49), (30, 56), (21, 56)], ROSE[1]).line([(13, 54), (16, 49), (20, 47)], ROSE[2]).line([(28, 51), (29, 55)], ROSE[0])
    hat.rect(12, 55, 19, 3, IVORY[2]).rect(12, 55, 14, 1, IVORY[3]).dots([(q, 57) for q in range(13, 31, 2)], IVORY[1])
    hat.oval(18, 42, 6, 6, IVORY[2]).rect(19, 43, 2, 2, IVORY[3])
    over(cv, hat)
    # 오른쪽 장대에 건 등
    lamp = Cv(w, h)
    lamp.rect(137, 26, 10, 2, LACQ[1]).rect(137, 38, 10, 2, LACQ[1]).rect(136, 28, 12, 10, FIRE[3]).rect(138, 29, 5, 8, FIRE[4]).rect(141, 28, 1, 10, FIRE[2]).rect(146, 28, 2, 10, FIRE[2]).rect(141, 40, 2, 5, RED[2])
    over(cv, lamp)
    cv.rect(142, 14, 1, 12, PAPER[2])
    bowl(cv, cx, ry_, 71, 22, 47, 8230, 8, 5)
    # 삐져나온 가지와 솔잎, 걸린 깃
    for a, b, th in (((10, 84), (1, 72), 3), ((146, 86), (154, 74), 3), ((20, 104), (6, 112), 3), ((136, 104), (150, 111), 3), ((18, 97), (3, 92), 3)):
        log(cv, [a, b], th, 3)
    foliage(cv, [(9, 78, 6, 4, 0.05), (147, 80, 6, 4, -0.05), (128, 111, 9, 5, -0.05), (24, 112, 9, 5, 0.02)], NEEDLE, 8240, ragged=0.4, cell=(1.8, 1.6), rough=0.5)
    plume(cv, (30, 88), (16, 101), 3, (IVORY[1], IVORY[2], IVORY[3]), HAIR[1])
    plume(cv, (120, 90), (136, 99), 3, (IVORY[1], IVORY[2], IVORY[3]), HAIR[1])
    return ink(cv)


def props() -> dict[str, Cv]:
    out = {"nest": nest(), "pine": pine(), "ladder": ladder(), "flag0": flag(0), "flag1": flag(1), "rock": rock(), "feathers": feathers(), "seat": seat()}
    return {f"cliffnest_{k}": v for k, v in out.items()}


# ---------------------------------------------------------------- 전투 배경

MOON = (128, 60, 37)
EDGE = 106


def brink() -> np.ndarray:
    """싸우는 봉우리의 가장자리. 양옆이 깎여 내려가 구름바다가 내려다보인다"""
    i = np.arange(BW, dtype=float)[None, :]
    a = np.clip((np.abs(i - 240) - 150) / 90, 0, 1)
    return np.round(EDGE + a**1.7 * 46 + (fbm(i, i * 0, 13, 9, 9204, 3) - 0.5) * 9)


def sky(cv: Cv) -> None:
    """아직 노을이 남은 청보라 하늘과 구름바다에서 떠오르는 달"""
    x, y = mesh(BW, BH)
    mx, my, mr = MOON
    n = fbm(x, y, 80, 7, 9001, 3)
    v = y / 100 + (n - 0.5) * 0.30
    lev = (v > 0.12).astype(float) + (v > 0.36) + (v > 0.58) + (v > 0.76)
    lay(cv, clean(np.where(y < 4, 0, lev), 3), [BLUE[0], BLUE[1], BLUE[2], PURPLE[2], PURPLE[3]])
    d = np.hypot((x - mx) * 0.9, y - my)
    for rad, c in ((mr + 26, PURPLE[2]), (mr + 11, PURPLE[3])):
        lay(cv, x * 0, [c], (clean((d + (n - 0.5) * 22 + np.clip(20 - y, 0, 20) * 1.2 < rad).astype(float), 3) > 0) & (y > 8) & (lev < (3 if c == PURPLE[2] else 4)))
    r = rng(9002)
    for _ in range(80):
        sx, sy = int(r.integers(0, BW)), int(r.integers(4, 46))
        if d[sy, sx] > mr + 26:
            cv.px(sx, sy, [PURPLE[3], BLUE[3], BLUE[4], PURPLE[4]][int(r.integers(4))])
    for sx, sy in ((30, 14), (206, 9), (258, 26), (350, 12), (446, 20)):
        cv.dots([(sx - 1, sy), (sx + 1, sy), (sx, sy - 1), (sx, sy + 1)], BLUE[4]).px(sx, sy, IVORY[3])
    m = fbm(x, y, 14, 12, 9003, 2)
    q = ((x - mx) + (y - my) * 0.8) / mr
    face = 2.0 - (m > 0.58) - (q > 0.95)
    lay(cv, clean(np.clip(face, 0, 2), 3), [FOX[3], PAL["glow"][0], IVORY[3]], np.hypot(x - mx, y - my) < mr + 0.3)
    # 달 앞을 스치는 엷은 구름 띠
    for cx, cy, w, h_ in ((100, 47, 40, 2.4), (168, 66, 44, 2.6), (236, 40, 60, 3), (420, 34, 60, 3), (20, 52, 40, 3)):
        c = fbm(x, y, 40, 4, 9004, 3)
        e = np.hypot((x - cx) / w, (y - cy) / h_) + (c - 0.5) * 1.5
        lay(cv, np.where(y < cy, 1.0, 0.0), [PURPLE[2], PURPLE[3]], clean((e < 0.75).astype(float), 2) > 0)


def puffs(cv: Cv, balls: list[tuple[float, float, float]], ramp: list[str], seed: int, low: np.ndarray | float) -> None:
    """구름 한 덩어리. balls는 (가운데 x, y, 반지름). 머리마다 위가 밝고 아래로 보랏빛에 잠긴다. low는 바닥의 y"""
    x, y = mesh(BW, BH)
    top, lean, size = np.full(x.shape, 999.0), np.zeros(x.shape), np.ones(x.shape)
    for cx, cy, rad in balls:
        nx = (x - cx) / (rad * 1.35)
        t = np.where(np.abs(nx) < 1, cy - np.sqrt(np.clip(1 - nx**2, 0, 1)) * rad, 999)
        near = t < top
        top, lean, size = np.where(near, t, top), np.where(near, nx, lean), np.where(near, rad, size)
    n = fbm(x, y, 9, 3, seed, 2)
    lev = 4.9 - (y - top) / size * 2.4 - lean * 0.9 + (n - 0.5) * 1.1
    lay(cv, clean(np.clip(np.floor(lev), 0, len(ramp) - 1), 3), ramp, (y >= np.round(top)) & (y <= low))


def clouds(cv: Cv, y0: float, size: float, seed: int, ramp: list[str], step: float, swell: float = 0.0) -> None:
    """구름바다 한 겹. 크고 작은 머리가 이어진다"""
    r = rng(seed)
    balls = []
    at = -10.0
    while at < BW + 12:
        s = size * r.uniform(0.6, 1.35)
        balls.append((at, y0 + math.sin(at * 0.021 + seed) * swell + r.uniform(-0.25, 0.25) * size, s))
        at += step * r.uniform(0.6, 1.3)
    # 머리 사이의 골이 깊이 파이지 않게 받친다
    balls += [(float(q), y0 + size * 0.55, size) for q in range(-10, BW + 12, round(size))]
    puffs(cv, balls, ramp, seed + 5, EDGE + 62)


def spire(cv: Cv, cx: float, top: float, tw: float, bw: float, seed: int, ramp: list[str], bias: float = 0.0, cell: tuple[float, float] = (8, 22), moss: tuple[str, str] | None = None) -> None:
    """구름 위로 솟은 바위 봉우리. 위아래 폭(tw, bw)을 잇는 옆선이 울퉁불퉁하다"""
    x, y = mesh(BW, BH)
    v = np.clip((y - top) / (EDGE - top), 0, 1.2)
    grow = tw + (bw - tw) * v**1.5
    lw = grow * (1 + (fbm(y, y * 0, 7, 9, seed, 2) - 0.5) * 0.35)
    rw = grow * (1 + (fbm(y, y * 0, 7, 9, seed + 1, 2) - 0.5) * 0.35)
    crown = top + (fbm(x, x * 0, 5, 9, seed + 2, 2) - 0.5) * 5 + np.clip(np.abs(x - cx) / tw - 0.7, 0, 1) ** 2 * 22
    m = (x > cx - lw) & (x < cx + rw) & (y >= crown) & (y < EDGE + 6)
    s = (x - cx + lw) / (lw + rw)
    crag(cv, m, ramp, seed + 3, cell[0], cell[1], 0.9 + bias - s * 2.3)
    # 달빛 받는 왼쪽 모서리
    edge = m & ~np.roll(m, 1, 1)
    lay(cv, x * 0, [ramp[-1]], edge | (m & ~np.roll(m, 1, 0) & (s < 0.6)))
    if moss:
        n = fbm(x, y, 2, 9, seed + 7, 1) * 4
        lay(cv, np.where(y - crown < 1.4, 1.0, 0.0), list(moss), m & (y - crown < 1.5 + n))


def far_nest(cv: Cv, cx: int, by: int, w: int, lit: bool = True) -> None:
    """봉우리 꼭대기의 작은 둥지와 처마 없는 등. (cx, by)는 바닥 가운데"""
    h = max(4, w // 3)
    for ex in (-w // 6, w // 6):
        cv.oval(cx + ex - 1, by - h - 3, 4, 5, IVORY[3]).rect(cx + ex + 2, by - h - 2, 1, 3, IVORY[1])
    for j in range(h):
        half = round(w / 2 * (0.62 + 0.38 * (1 - j / h) ** 0.6))
        cv.rect(cx - half, by - h + j, half * 2, 1, [ROCK[5], ROCK[3], HAIR[3], HAIR[2]][j % 4])
        for q in range(-half, half, 3):
            cv.px(cx + q + j % 3, by - h + j, HAIR[1])
    cv.line([(cx - w // 2 - 2, by - h - 2), (cx - w // 2 + 3, by - h + 2)], ROCK[4]).line([(cx + w // 2 + 1, by - h - 2), (cx + w // 2 - 4, by - h + 2)], HAIR[3])
    if lit:
        px = cx + w // 2 + 1
        cv.rect(px, by - h - 5, 1, h + 5, HAIR[1]).rect(px + 1, by - h - 5, 2, 1, HAIR[1])
        cv.rect(px + 1, by - h - 4, 3, 4, FIRE[2]).rect(px + 1, by - h - 3, 2, 2, FIRE[4])


def rope_bridge(cv: Cv, a: Pt, b: Pt, sag: float, wide: float, tone: tuple[str, str, str]) -> None:
    """출렁다리. 난간 줄 하나와 발판"""
    n = int(max(abs(b[0] - a[0]), abs(b[1] - a[1])))
    for i in range(n + 1):
        t = i / n
        px, py = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t + sag * 4 * t * (1 - t)
        cv.px(round(px), round(py - wide - sag * 0.2 * (1 - 4 * t * (1 - t))), tone[2])
        if i % 5 == 0:
            cv.line([(round(px), round(py - wide)), (round(px), round(py))], tone[1])
        cv.px(round(px), round(py), tone[2] if i % 3 else tone[0]).px(round(px), round(py) + 1, tone[0])


def big_nest(cv: Cv, cx: int, by: int) -> None:
    """왕이 사는 가장 큰 둥지"""
    one = Cv(110, 60)
    x, y = mesh(110, 60)
    lay(one, x * 0, [HAIR[0]], np.hypot((x - 54) / 42, (y - 24) / 8) < 1)
    lay(one, clean((np.hypot((x - 52) / 22, (y - 23) / 6) < 0.6).astype(float)), [DIRT[2], PAPER[0]], np.hypot((x - 54) / 36, (y - 24) / 7) < 1)
    for i, (ex, ey, rx, ry) in enumerate(((40, 20, 6, 8), (68, 21, 5.5, 7), (54, 19, 6.5, 9))):
        egg(one, ex, ey, rx, ry, 9100 + i, HAIR[0])
    # 가운데 알의 털모자와 둥지 양쪽의 등
    one.poly([(48, 16), (50, 11), (54, 9), (58, 11), (60, 16)], ROSE[1]).line([(50, 11), (54, 9)], ROSE[2]).rect(48, 15, 13, 2, IVORY[3]).rect(53, 7, 3, 3, IVORY[3])
    for px, d in ((16, 1), (90, -1)):
        one.rect(px, 6, 2, 24, HAIR[2]).rect(px, 6, 1, 24, ROCK[4]).rect(min(px, px + d * 5), 6, 7, 1, HAIR[2])
        q = px + d * 5 - 1
        one.rect(q - 1, 8, 5, 7, FIRE[2]).rect(q, 9, 3, 5, FIRE[3]).rect(q, 9, 2, 3, FIRE[4]).rect(q - 1, 7, 5, 1, LACQ[1]).rect(q - 1, 15, 5, 1, LACQ[1])
    bowl(one, 54, 23, 42, 10, 25, 9110, 7, 3)
    for a, b in (((14, 32), (4, 24)), ((94, 32), (104, 23)), ((22, 42), (12, 46)), ((86, 42), (98, 45))):
        log(one, [a, b], 2, 3)
    paste_in(cv, one.outline(HAIR[0]), cx - 54, by - 50)


def washing(cv: Cv, a: Pt, b: Pt, sag: float) -> None:
    """봉우리 사이에 건너지른 빨랫줄과 턱받이"""
    n = int(b[0] - a[0])
    at = lambda t: (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t + sag * 4 * t * (1 - t))
    for i in range(n + 1):
        px, py = at(i / n)
        cv.px(round(px), round(py), PAPER[3])
    cols = [(IVORY[3], RED[2]), (ROSE[2], IVORY[3]), (BRASS[3], RED[2]), (TEAL[3], IVORY[3]), (IVORY[3], BLUE[2]), (ROSE[2], IVORY[3])]
    k = max(3, n // 13)
    for i in range(k):
        px, py = at((i + 0.7) / (k + 0.4))
        c, t = cols[i % len(cols)]
        cv.grid(round(px) - 3, round(py) + 1, ["t....t", "ct..tc", "cccccc", "cctccc", "cccccc", ".cccc."], {"c": c, "t": t})


def eagle_far(cv: Cv, cx: int, cy: int) -> None:
    """달 앞을 도는 어미 수리의 그림자. 등에 포대기가 볼록하다"""
    cv.grid(cx - 22, cy - 9, [
        "kk........................................kk",
        ".kkk....................................kkk.",
        "kkkkkk...............kkk..............kkkkkk",
        ".kkkkkkkk...........kkkkk..........kkkkkkkk.",
        "..kkkkkkkkkk........rrrrr.......kkkkkkkkkk..",
        "...kkkkkkkkkkkkk...krrrrrk..kkkkkkkkkkkkk...",
        ".....kkkkkkkkkkkkkkkkrrrkkkkkkkkkkkkkkkk....",
        ".......kkkkkkkkkkkkkkkkkkkkkkkkkkkkkkk......",
        "..........kkkkkkkkkkkkkkkkkkkkkkkkk.........",
        "............yykkkkkkkkkkkkkkkkkk............",
        "...........yykkkkkkkkkkkkkkkkk..............",
        "...........y..kkk..kkkkkkkkkkkkk............",
        "....................k..k..kkkkkkk...........",
        "....................y..y....kkkk............",
    ], {"k": PURPLE[0], "r": ROSE[1], "y": BRASS[2]})


def ground(cv: Cv) -> np.ndarray:
    """봉우리 꼭대기의 너럭바위. 가운데는 금을 줄여 조용하다"""
    x, _ = mesh(BW, BH)
    u, v, y = ground_uv()
    r = rng(9201)
    j = [(r.random((40, 40)) - 0.5) * 0.8 for _ in range(2)]
    wu = u + (fbm(u, v, 16, 8, 9202, 2) - 0.5) * 18
    ci, cj, f1, f2, dx, dy = worley(wu / 58 + 20, v / 15, *j)
    n = fbm(u, v, 24, 4, 9203, 3)
    calm = np.clip(1.35 - ((x - 240) / 205) ** 2 - ((y - 176) / 62) ** 2, 0, 1)
    tone = (r.random((40, 40))[cj, ci] - 0.5) * (1.2 - calm)
    lev = 2.05 + calm * 0.22 + tone + (n - 0.5) * (2.2 - calm * 0.6)
    lev = np.where(f2 - f1 < 0.03 + 0.03 * (1 - calm), np.minimum(lev, 0.6 + calm * 0.6), lev)
    seam = brink()
    lev = np.where((y == seam) | (y == seam + 1), 3, lev)
    lay(cv, clean(np.clip(np.floor(lev), 0, 3), 2), [SKIN[0], HAIR[3], SKIN[1], SKIN[2]], y >= seam)
    return calm


def scatter(cv: Cv, calm: np.ndarray) -> None:
    """납작한 풀과 잔돌. 싸우는 자리에는 드물다"""
    r, brink_y = rng(9301), brink()[0]
    for _ in range(300):
        px, py = int(r.integers(-4, BW)), int(r.integers(EDGE + 6, BH))
        c, s = calm[py, min(max(px, 0), BW - 1)], (py - 60) / 60
        if r.random() < c * 0.97 + 0.05 or py < brink_y[min(max(px, 0), BW - 1)] + 6:
            continue
        if r.random() < 0.8:
            for k in range(max(1, round(s * 1.8))):
                mat(cv, px + k * 4, py + (k * 2) % 3, k + px)
        else:
            k = max(1, round(s))
            cv.oval(px, py, k * 2 + 3, k + 1, SKIN[0]).oval(px, py - 1, k * 2 + 1, k + 1, LACQ[3]).rect(px + 1, py - 1, k, 1, SKIN[2])


def near_bridge(cv: Cv) -> None:
    """왼쪽 화면 밖의 봉우리로 건너가는 출렁다리"""
    a, b = (-8, 124), (56, 139)
    at = lambda t, up: (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t + 5 * 4 * t * (1 - t) - up)
    for k in range(17):
        px, py = (round(q) for q in at(k / 16, 0))
        cv.poly([(px, py), (px + 3, py + 1), (px - 1, py + 12), (px - 4, py + 11)], WOOD[2 + k % 2]).line([(px, py), (px - 4, py + 11)], WOOD[4]).line([(px + 3, py + 1), (px - 1, py + 12)], HAIR[0])
    for dx, dy in ((2, 0), (-4, 11)):
        for k in range(121):
            px, py = at(k / 120, 12 - 2 * math.sin(k / 120 * math.pi))
            cv.px(round(px + dx), round(py + dy), PAPER[2]).px(round(px + dx), round(py + dy) + 1, DIRT[1])
        for k in range(0, 17, 4):
            px, py = at(k / 16, 0)
            cv.line([(round(px + dx), round(py + dy - 10)), (round(px + dx), round(py + dy))], PAPER[0])
        one = Cv(12, 26)
        one.rect(3, 2, 5, 22, WOOD[3]).rect(3, 2, 2, 22, WOOD[4]).rect(7, 2, 1, 22, WOOD[1]).rect(3, 1, 5, 2, WOOD[5])
        one.rect(3, 6, 5, 3, PAPER[1]).rect(3, 6, 5, 1, PAPER[3])
        paste_in(cv, ink(one), b[0] + dx - 4, b[1] + dy - 21)


def bg() -> Cv:
    cv = Cv(BW, BH)
    sky(cv)
    haze = [PURPLE[1], PURPLE[1], PURPLE[2], PURPLE[2], PURPLE[3]]
    for cx, top, tw, bw, sd in ((14, 54, 7, 14, 1), (60, 66, 5, 11, 2), (206, 58, 6, 13, 3), (236, 48, 7, 15, 4), (392, 46, 8, 16, 5), (440, 56, 6, 13, 6), (470, 44, 7, 14, 7)):
        spire(cv, cx, top, tw, bw, 9500 + sd * 20, haze, 0.2, (5, 14))
        far_nest(cv, cx, top + 1, 12, sd % 2 == 0)
    clouds(cv, 84, 6, 9601, [PURPLE[2], PURPLE[3], PURPLE[4], PURPLE[4], STEEL[4]], 9, 2)
    eagle_far(cv, MOON[0] + 2, MOON[1] - 6)
    dusk = [PURPLE[0], PURPLE[1], ROSE[0], LACQ[3], SKIN[1], SKIN[2]]
    for cx, top, tw, bw, sd in ((186, 64, 11, 19, 1), (256, 56, 12, 20, 2), (410, 40, 15, 25, 3)):
        spire(cv, cx, top, tw, bw, 9700 + sd * 20, dusk, 0.1, (6, 17), (GRASS[1], GRASS[3]))
    far_nest(cv, 186, 65, 18)
    far_nest(cv, 256, 57, 20)
    far_nest(cv, 412, 41, 24)
    rope_bridge(cv, (196, 67), (246, 60), 7, 4, (HAIR[1], HAIR[2], PAPER[2]))
    clouds(cv, 92, 8, 9602, [PURPLE[3], PURPLE[3], PURPLE[4], STEEL[4], IVORY[3]], 13, 2)
    # 왕의 봉우리
    spire(cv, 326, 48, 27, 46, 9800, CLIFF, 0.5, (10, 19), (GRASS[2], GRASS[4]))
    big_nest(cv, 326, 52)
    washing(cv, (366, 27), (404, 33), 4)
    rope_bridge(cv, (268, 60), (298, 56), 5, 4, (HAIR[1], HAIR[2], PAPER[3]))
    for y0, size, sd, step in ((101, 9, 9603, 15), (114, 11, 9604, 20), (130, 14, 9605, 25), (148, 16, 9606, 28)):
        clouds(cv, y0, size, sd, [PURPLE[3], PURPLE[4], STEEL[4], IVORY[3], IVORY[3]], step, 2)
    # 벼랑 끝 너머의 구름은 한 단 어둡게 눌러 땅과 하늘이 붙어 보이지 않게 한다
    x, y = mesh(BW, BH)
    gap = brink() - y + (fbm(x, y, 12, 4, 9401, 2) - 0.5) * 7
    lay(cv, clean((gap < 2.6).astype(float), 2), [PURPLE[4], PURPLE[3]], (gap < 5) & (y < brink()))
    calm = ground(cv)
    scatter(cv, calm)
    near_bridge(cv)
    for one, px, py in ((flag(0), 24, 194), (pine(), 440, 158), (nest(), 24, 235), (rock(), 460, 208), (feathers(), 450, 237)):
        paste_in(cv, one, px - one.w // 2, py - one.h + 1)
    return cv


# ---------------------------------------------------------------- 예시 지도와 검사

def cell(name: str, i: int, j: int, fw: int, fh: int) -> Image.Image:
    return Image.open(OUT / name).convert("RGBA").crop((i * fw, j * fh, (i + 1) * fw, (j + 1) * fh))


KING = (144, 128, 68, 126)


def demo(ts: dict[str, Cv], ps: dict[str, Cv]) -> Cv:
    """20x15칸 예시 지도. FieldScene.paintMap과 같은 순서로 깐다"""
    plan = ["####################", "####################", "#####..........#####", "#####..........#####", "####............####", "###..............###", "##...............###",
            "##.......##.......##", "##......####......##", "##................##", "##.................#", "###.......##......##", "####.....####....###", "####################", "####################"]
    ch, cw = len(plan), len(plan[0])
    lane_ = [(9, 5), (9, 6), (8, 6), (7, 7), (6, 7), (6, 8), (6, 9), (7, 10), (7, 11), (7, 12)]
    way = {(i + k, j) for i, j in lane_ for k in (0, 1)} | {(i, 10) for i in range(8, 16)} | {(15, 9), (15, 8), (16, 8), (15, 11), (15, 12)}
    solid = lambda i, j: not (0 <= i < cw and 0 <= j < ch) or plan[j][i] == "#"
    way = {p for p in way if not solid(*p)}
    r = rng(9900)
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
            cv.paste(ts[f"cliffnest_{name}"], i * T, j * T)
            if not solid(i, j):
                for hit, box in ((solid(i, j - 1), (T, 5)), (solid(i - 1, j), (2, T))):
                    if hit:
                        dark.paste((24, 16, 16, 82), (i * T, j * T, i * T + box[0], j * T + box[1]))
    cv.im.alpha_composite(dark)
    put = [(ps[f"cliffnest_{n}"].im, i, j) for n, i, j in (
        ("seat", 9.5, 4), ("nest", 5, 6), ("pine", 14, 5), ("pine", 3, 9), ("ladder", 13, 7), ("flag0", 4, 5), ("flag1", 17, 7), ("rock", 12, 8), ("feathers", 13, 9), ("nest", 17, 10),
        ("rock", 5, 12), ("feathers", 4, 10), ("ladder", 16, 12), ("feathers", 6, 5))]
    field = Image.open(OUT / "heroes_field.png").convert("RGBA")
    put += [(field.crop((0, k * 144, 48, k * 144 + 48)), i, j) for k, (i, j) in enumerate(((9, 9), (7, 9), (6, 11), (10, 11)))]
    put += [(cell("mobs_cliffnest.png", 0, k, 48, 48), i, j) for k, (i, j) in enumerate(((5, 8), (12, 10), (14, 9), (16, 11)))]
    for im, i, j in sorted(put, key=lambda q: q[2]):
        px, py = round(i * T + 12), j * T + 21
        if im.size == (48, 48):
            shade_oval(cv, px, py, 18, 6)
            py += 3
        paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - im.width // 2, py - im.height + 1)
    fw, fh, ox, oy = KING
    king = Cv(fw, fh).paste(cell("boss_eagle.png", 0, 0, fw, fh), 0, 0)
    paste_in(cv, king, round(9.5 * T + 12) - ox, 5 * T + 21 - oy)
    return cv


def battle(back: Cv, king: bool) -> Cv:
    cv = back.copy()
    who = [("heroes_battle.png", 0, k, 64, 64, 32, 61, px, py) for k, (px, py) in enumerate(((198, 156), (206, 216), (140, 140), (148, 200)))]
    who += [("boss_eagle.png", 0, 0, *KING, 320, 206)] if king else [("mobs_cliffnest.png", 0, k, 48, 48, 24, 45, px, py) for k, px, py in ((0, 280, 150), (1, 276, 214), (2, 340, 142), (3, 336, 196))]
    for name, i, j, fw, fh, ox, oy, px, py in sorted(who, key=lambda q: q[8]):
        shade_oval(cv, px, py, 26 if fw < 100 else 90, 8)
        cv.paste(cell(name, i, j, fw, fh), px - ox, py - oy)
    return cv


def main() -> None:
    ts, ps, back = tiles(), props(), bg()
    if len(sys.argv) > 1:
        out = Path(sys.argv[1])
        preview(atlas(ts, width=264)[0], out / "tiles.png", 4, bg="#ffffff")
        preview(atlas(ps, width=160)[0], out / "props.png", 6)
        preview(back.im, out / "bg.png", 3)
        preview(battle(back, False).im, out / "battle.png", 3)
        preview(battle(back, True).im, out / "battle_king.png", 3)
        preview(demo(ts, ps).im, out / "map.png", 3)
    want = {f"cliffnest_{k}{i}" for k, n in IDS for i in range(n)} | {f"cliffnest_edge{i}" for i in range(1, 16)}
    if want != set(ts):
        raise ValueError(f"타일 이름이 규격과 다름 {want ^ set(ts)}")
    for n, c in ts.items():
        if not alpha(c).all() or (c.w, c.h) != (T, T):
            raise ValueError(f"타일 {n}: 빈 픽셀 또는 크기 오류")
    if {n: (c.w, c.h) for n, c in ps.items()} != {f"cliffnest_{n}": size for n, size in SIZES.items()}:
        raise ValueError("소품 이름 또는 크기가 규격과 다름")
    for n, c in ps.items():
        ys = np.nonzero(alpha(c).any(1))[0]
        if len(ys) == 0 or c.h - 1 - ys[-1] > 2:
            raise ValueError(f"소품 {n}: 비었거나 아래 여백이 2px 초과")
        if clipped(c):
            raise ValueError(f"소품 {n}: 캔버스 끝에서 잘림")
    if not alpha(back).all() or (back.w, back.h) != (BW, BH):
        raise ValueError("bg_cliffnest: 빈 픽셀 또는 크기 오류")
    flat_top(back, "bg_cliffnest")
    tim, tpos = atlas(ts, width=264, pad=1)
    pim, ppos = atlas(ps, width=160, pad=1)
    for im, n in ((tim, "tiles_cliffnest"), (pim, "props_cliffnest"), (back.im, "bg_cliffnest")):
        check(im, n)
    save(tim, "tiles_cliffnest.png", tpos)
    save(pim, "props_cliffnest.png", ppos)
    save(back.im, "bg_cliffnest.png")


if __name__ == "__main__":
    main()
