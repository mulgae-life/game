"""운영자의 시험장(끝을 못 낸 왕이 서 있는 무대 뒤 창고)의 타일, 소품, 전투 배경을 그린다.

실행: python3 tools/art/place_testroom.py [미리보기 폴더]
- 출력: public/assets/의 tiles_testroom·props_testroom(png)와 bg_testroom.png, tools/art/sheets/의 json
- 배경에 걸린 왕의 그림은 boss_finalking.png를, 벽에 기댄 판은 앞 사냥터의 bg_*.png를 줄여 쓴다. 그 그림이 바뀌면 다시 돌린다
- 미리보기 폴더를 주면 확대 그림, 예시 지도, 예시 전투를 그곳에 저장
"""
from __future__ import annotations

import json
import math
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image

from pix import ALL_COLORS, INK, OUT, PAL, SHEETS, Cv, atlas, preview, rgba, save
from place_granary import cut, turned
from place_snakepit import ball, over, timber
from region_goblin import cell, shade_oval
from region_lake import smooth
from world import (BH, BW, HORIZON, T, alpha, check, chest as coffer, clean, clipped, fbm, flat_top, gate, ground_uv, ink, lay, mesh, paste_in,
                   rng, spots)

ID = "testroom"
HAIR, ROCK, DIRT, PAPER, IVORY, SKIN = PAL["hair"], PAL["rock"], PAL["dirt"], PAL["paper"], PAL["ivory"], PAL["skin"]
STEEL, BRASS, RED, NIGHT, FIRE, BLUE = PAL["steel"], PAL["brass"], PAL["red"], PAL["night"], PAL["fire"], PAL["blue"]
LACQ, FOX, TEAL, ROSE, FOXF, HEAL, GRASS = PAL["lacquer"], PAL["fox"], PAL["teal"], PAL["rose"], PAL["foxfire"], PAL["heal"], PAL["grass"]
LEAF = PAL["leaf"]
WHITE = PAL["mono"][2]

# 어두운 색에서 밝은 색 순서
CARD = [DIRT[0], DIRT[1], DIRT[2], DIRT[3], DIRT[4], PAPER[1], PAPER[2]]
PINE = [DIRT[1], DIRT[2], DIRT[3], PAPER[1], PAPER[2], PAPER[3]]
MUSTARD = [DIRT[0], BRASS[0], BRASS[1], BRASS[2], BRASS[3], FIRE[4]]
CLOTH = [IVORY[0], IVORY[1], IVORY[2], IVORY[3], WHITE]
IRON = [INK, HAIR[0], STEEL[0], STEEL[1], STEEL[2], STEEL[3]]
RUBBER = [INK, HAIR[0], HAIR[1], STEEL[0], STEEL[1]]
# 붙임쪽지의 바탕, 그늘, 글씨
NOTES = [(BRASS[3], BRASS[2], BLUE[2]), (ROSE[2], ROSE[1], RED[0]), (TEAL[3], TEAL[2], TEAL[0]), (BLUE[4], BLUE[3], BLUE[1]), (IVORY[3], IVORY[2], STEEL[2])]


# ---------------------------------------------------------------- 함께 쓰는 붓

def note(cv: Cv, x: int, y: int, k: int, w: int = 7, h: int = 7, tilt: int = 0) -> None:
    """붙임쪽지 한 장. 글자 대신 물결줄. tilt는 오른쪽이 처진 높이"""
    c, d, s = NOTES[k]
    for i in range(w):
        t = y + round(tilt * i / w)
        cv.rect(x + i, t, 1, h, c).px(x + i, t + h - 1, d)
        # 작은 쪽지에 물결을 넣으면 눈과 입으로 보인다. 큰 쪽지에만 물결을 두고 나머지는 왼쪽에 붙은 줄이다
        if 1 <= i < w - 1:
            cv.px(x + i, t + 1 + (i % 2 if w > 7 else 0), s)
        for row in range(3 + (w > 7), h - 1, 2):
            if 1 <= i < (w - 2 if row < 5 else w // 2):
                cv.px(x + i, t + row, s)
    cv.px(x + w - 2, y + tilt + h - 2, d)


def strip(cv: Cv, a: tuple[float, float], b: tuple[float, float], half: float, cols: tuple[str, str, str]) -> None:
    """붙인 테이프. 끝이 톱니로 뜯겼다. cols는 그늘, 바탕, 빛"""
    x, y = mesh(cv.w, cv.h)
    ln = math.hypot(b[0] - a[0], b[1] - a[1])
    ux, uy = (b[0] - a[0]) / ln, (b[1] - a[1]) / ln
    t, s = (x - a[0]) * ux + (y - a[1]) * uy, (x - a[0]) * -uy + (y - a[1]) * ux
    tooth = (np.round(s) % 2 == 0) * 1.0
    m = (np.abs(s) <= half) & (t >= tooth) & (t <= ln - tooth)
    # 긴 변에 명암을 두면 둥근 막대로 보인다. 가로지르는 주름과 뜯긴 끝만 빛깔을 바꾼다
    fold = np.floor(t + s * 0.6) % 7
    lay(cv, 1 + (fold == 2).astype(float) - ((t > ln - 2) | (fold == 3) & (s > 0)), list(cols), m)


# 작은 별은 다각형으로 그리면 다리가 뭉개진다. l 빛, m 바탕, d 그늘
STARS = [
    ["....l....", "....m....", "...lmm...", "lllmmmmmd", ".lmmmmmd.", "..mmmmd..", "..mmmmd..", ".lmd.dmd.", ".m.....d."],
    [".....l.....", ".....m.....", "....lmm....", "....lmm....", "lllllmmmmmd", ".lllmmmmmd.", "..lmmmmmd..", "...mmmmd...", "..lmmmmmd..", "..mmd.dmd..", ".md.....dd."],
    ["......l......", "......m......", ".....lmm.....", ".....lmm.....", "....llmmm....", "lllllmmmmmmmd", ".lllmmmmmmmd.", "..lmmmmmmmd..", "...mmmmmmd...", "...lmmmmmd...", "..lmmmdmmmd..", "..mmd...dmd..",
     ".md.......dd."],
]


def star(cv: Cv, cx: float, cy: float, r: float, turn: float, cols: tuple[str, str, str]) -> None:
    """접어 만든 종이 별. 모서리마다 접힌 면의 밝기가 다르다. turn은 큰 별에만 쓴다"""
    if r < 8:
        rows = STARS[0 if r < 4.5 else 1 if r < 6 else 2]
        cv.grid(round(cx) - len(rows) // 2, round(cy) - len(rows) // 2, rows, {"d": cols[0], "m": cols[1], "l": cols[2]})
        return
    pts = [(cx + math.sin(turn + k * math.pi / 5) * (r if k % 2 == 0 else r * 0.46), cy - math.cos(turn + k * math.pi / 5) * (r if k % 2 == 0 else r * 0.46)) for k in range(10)]
    for k in range(10):
        a, b = pts[k], pts[(k + 1) % 10]
        cv.poly([(round(cx), round(cy)), (round(a[0]), round(a[1])), (round(b[0]), round(b[1]))], cols[(0 if k in (2, 3, 4) else 2 if k in (0, 7, 8, 9) and k % 2 else 1)])


def drape(cv: Cv, rows: list[tuple[float, float, float]], n: float, ramp: list[str], seed: int, bias: float = 0.0, hem: tuple[str, str] | None = None) -> np.ndarray:
    """주름진 천. rows는 (y, 왼쪽 끝, 오른쪽 끝). 주름은 폭을 따라 함께 좁아진다"""
    x, y = mesh(cv.w, cv.h)
    ys = [q[0] for q in rows]
    a, b = np.interp(y, ys, [q[1] for q in rows]), np.interp(y, ys, [q[2] for q in rows])
    u = (x - a) / np.maximum(b - a, 1)
    u2 = u + (fbm(y, y * 0, 22, 9, seed, 2) - 0.5) * 0.10 + (fbm(u * 40, y, 14, 30, seed + 1, 2) - 0.5) * 0.10
    wave = np.sin(u2 * n * 2 * math.pi)
    low = ys[-1] + np.sin(u2 * n * 2 * math.pi + 0.8) * 1.6
    m = (x >= a) & (x <= b) & (y >= ys[0]) & (y <= low)
    lev = len(ramp) * 0.5 + wave * len(ramp) * 0.32 - (u - 0.5) * 0.7 + bias
    lay(cv, clean(np.clip(np.floor(lev), 0, len(ramp) - 1)), ramp, m)
    if hem:
        lay(cv, (wave > 0) + 0.0, [hem[0], hem[1]], m & (y > low - 3))
    return m


def board(cv: Cv, x: int, y: int, w: int, h: int, seed: int, bias: float = 0.0, ramp: list[str] = CARD, flute: bool = True) -> None:
    """마분지 한 장. 결이 가로로 아주 옅고 네 변이 닳았다"""
    gx, gy = mesh(w, h)
    n = fbm(gx, gy, 9, 2.2 if flute else 6, seed, 2) - 0.5
    lev = 3.5 + n * 1.5 + bias - (gx / w - 0.5) * 0.6 - (gy / h - 0.5) * 0.5
    lay(cv, clean(np.clip(np.floor(lev), 0, len(ramp) - 1), 2), ramp, None, x, y)


def carton(cv: Cv, x: int, y: int, w: int, h: int, d: int, seed: int, opened: bool = False, bias: float = 0.0) -> None:
    """택배 상자. (x, y)는 앞면의 왼쪽 위. 윗면과 오른쪽 옆면이 d만큼 물러난다. 앞면의 흰 점선은 '여기서 접으시오'다"""
    one = Cv(cv.w, cv.h)
    one.poly([(x, y), (x + d, y - d // 2 - 1), (x + w + d - 1, y - d // 2 - 1), (x + w - 1, y)], CARD[5])
    one.poly([(x + w, y), (x + w + d - 1, y - d // 2 - 1), (x + w + d - 1, y + h - d // 2 - 2), (x + w, y + h - 1)], CARD[2])
    board(one, x, y, w, h, seed, bias)
    one.rect(x, y, w, 1, CARD[6]).rect(x, y, 1, h, CARD[5]).rect(x, y + h - 1, w, 1, CARD[1]).line([(x + w, y), (x + w, y + h - 1)], CARD[1])
    if opened:
        one.poly([(x + 1, y - 1), (x + d, y - d // 2 - 1), (x + w + d - 3, y - d // 2 - 1), (x + w - 1, y - 1)], CARD[0])
    else:
        # 이음매를 덮은 누런 테이프가 앞으로 넘어온다
        c = x + w // 2 - 2
        one.poly([(c, y), (c + d, y - d // 2 - 1), (c + d + 4, y - d // 2 - 1), (c + 4, y)], PAPER[3]).rect(c, y, 5, 5, PAPER[3]).rect(c + 4, y, 1, 5, PAPER[2]).px(c + 1, y + 4, CARD[3]).px(c + 3, y + 4, CARD[3])
    over(cv, one)


def dash(cv: Cv, x: int, y: int, w: int, h: int, c: str, on: int = 3, off: int = 2) -> None:
    """점선 네모"""
    for i in range(w):
        if i % (on + off) < on:
            cv.px(x + i, y, c).px(x + i, y + h - 1, c)
    for j in range(h):
        if j % (on + off) < on:
            cv.px(x, y + j, c).px(x + w - 1, y + j, c)


def up_arrows(cv: Cv, x: int, y: int, c: str) -> None:
    for a in (0, 5):
        cv.grid(x + a, y, [".r.", "rrr", ".r.", ".r."], {"r": c})


def cable(cv: Cv, pts: list[tuple[float, float]], cols: tuple[str, str, str], half: float = 1.0) -> None:
    """겉선이 있는 전선 한 가닥. cols는 그늘, 바탕, 빛"""
    one = Cv(cv.w, cv.h)
    line = smooth([(a, b, 0.0) for a, b in pts], 14)
    at = [(round(a), round(b)) for a, b, _ in line]
    for a, b in at:
        one.rect(a, b, 2, 2, cols[1])
    for a, b in at:
        if one.im.getpixel((min(cv.w - 1, a), max(0, b - 1)))[3] == 0:
            one.px(a, b, cols[2])
        if one.im.getpixel((min(cv.w - 1, a), min(cv.h - 1, b + 2)))[3] == 0:
            one.px(a, b + 1, cols[0])
    over(cv, one)


def hazard(cv: Cv, x: int, y: int, w: int, h: int, step: int = 4) -> None:
    """노랑과 검정 빗금"""
    for j in range(h):
        for i in range(w):
            c = BRASS[3] if (i + j) // step % 2 == 0 else INK
            cv.px(x + i, y + j, BRASS[2] if c != INK and j == h - 1 else c)


# ---------------------------------------------------------------- 타일

BASE, RULE, TICK = BLUE[2], NIGHT[3], BLUE[3]


def floor(var: int, plain: bool = False) -> Cv:
    """남빛 모눈 판. 줄은 바탕과 밝기가 거의 같은 빛깔이라 가까이서만 보인다"""
    cv = Cv(T, T)
    cv.rect(0, 0, T, T, BASE)
    # 신발에 닳아 빛바랜 자리. 타일 안에서 끝난다
    x, y = mesh(T, T)
    edge = np.clip(np.minimum(np.minimum(x, T - 1 - x), np.minimum(y, T - 1 - y)) / 5, 0, 1)
    n = (fbm(x, y, 6, 2.4, 9310 + var, 2) - 0.5) * edge
    lay(cv, x * 0, [RULE], clean((n > 0.16) + 0.0, 2) > 0)
    for q in (0, 12):
        cv.rect(q, 0, 1, T, RULE).rect(0, q, T, 1, RULE)
    for a in (0, 12):
        for b in (0, 12):
            cv.px(a, b, TICK)
    if plain:
        return cv
    if var == 1:
        # 길이를 재다 만 줄
        cv.rect(14, 19, 3, 1, TICK).rect(18, 19, 2, 1, TICK).rect(21, 19, 2, 1, TICK).rect(14, 18, 1, 3, TICK)
    elif var == 3:
        # 컴퍼스로 그은 활 모양
        for k in range(12):
            a = 0.35 + k * 0.10
            cv.px(round(5 + math.cos(a) * 13), round(4 + math.sin(a) * 13), RULE)
    elif var == 4:
        # 모서리를 맞춘 꺾쇠. 바탕과 밝기가 같은 빛깔로만 긋는다
        cv.rect(15, 4, 5, 1, RULE).rect(19, 4, 1, 5, RULE)
    return cv


def extra(var: int) -> Cv:
    cv = floor(var + 6, plain=True)
    if var == 0:
        # 설 자리를 짚어 둔 엑스 표 테이프
        cols = (BRASS[2], BRASS[3], FIRE[4])
        for a, b in (((4, 18), (19, 5)), ((4, 5), (19, 18))):
            one = Cv(T, T)
            strip(one, a, b, 2.1, cols)
            over(cv, one, BLUE[1])
        return cv
    for a, b, k, t in ((3, 4, 0, 0), (14, 3, 2, 1), (9, 13, 1, -1)):
        one = Cv(T, T)
        note(one, a, b, k, 7, 7, t)
        over(cv, one, BLUE[1])
    return cv


def wall_top(var: int) -> Cv:
    """무대 뒤를 덮은 잿빛 가림천과 그 위의 전선. 지도의 절반을 덮으므로 밝기를 붙여 둔다"""
    cv = Cv(T, T)
    cv.rect(0, 0, T, T, STEEL[0])
    # 천의 잔주름. 타일 끝까지 고르게 흩어야 칸이 보이지 않는다. 갈색으로 두거나 각목, 마분지 조각을 얹으면 흙벽과 나무껍질로 보인다
    r = rng(9400, var)
    for k, (a, b) in enumerate(spots(9401 + var, 22, 0, T, 4.1)):
        ln, down = int(r.integers(1, 4)), int(r.integers(3, 6))
        cv.line([(a, b), (a + ln, b + down)], NIGHT[2] if k % 4 else NIGHT[1])
    # 전선은 한 장에만 옅게 둔다. 두 장에 다 두거나 짙게 그으면 칸마다 같은 글자가 선다
    if var == 0:
        for a, b, _ in smooth([(3, 9, 0.0), (8, 13, 0.0), (14, 11, 0.0), (19, 15, 0.0)], 10):
            cv.px(round(a), round(b), NIGHT[2])
    return cv


RAIL, SILL = 20, 42


def stud(cv: Cv, x: int, y0: int, y1: int, w: int = 4) -> None:
    """세운 각목"""
    cv.rect(x - 1, y0, w + 2, y1 - y0, CARD[1]).rect(x, y0, w, y1 - y0, PINE[4]).rect(x, y0, 1, y1 - y0, PINE[5]).rect(x + w - 1, y0, 1, y1 - y0, PINE[2])
    r = rng(9450, x, y0)
    for _ in range(3):
        cv.rect(x + int(r.integers(1, w - 1)), int(r.integers(y0, max(y0 + 1, y1 - 5))), 1, 4, PINE[3])


def rail(cv: Cv, y: int, h: int, r: np.random.Generator) -> None:
    """가로 각목. 모든 변종에서 높이와 빛깔이 같다"""
    cv.rect(0, y - 1, T, h + 2, CARD[0]).rect(0, y, T, h, PINE[4]).rect(0, y, T, 1, PINE[5]).rect(0, y + h - 1, T, 1, PINE[2])
    for j in range(y + 1, y + h - 1):
        cv.rect(int(r.integers(1, 14)), j, int(r.integers(4, 9)), 1, PINE[3])


def wall_column(var: int) -> tuple[Cv, Cv]:
    """벽 두 칸을 한 번에 그려 나눈다. 윗대, 가운뎃대, 밑대의 높이가 모든 변종에서 같아 아무 번호나 이어진다"""
    h = T * 2
    cv = Cv(T, h)
    x, y = mesh(T, h)
    edge = np.clip(np.minimum(x, T - 1 - x) / 3, 0, 1)
    n = (fbm(x, y, 8, 2.4, 9460 + var, 2) - 0.5) * edge
    lay(cv, clean(np.clip(np.floor(3.5 + n * 1.8 - (y > 24) * 0.0), 2, 4), 2), CARD)
    r = rng(9470, var)
    if var == 0:
        # 뼈대만 선 칸. 비스듬한 버팀목 뒤로 캄캄한 무대 뒤가 보인다
        cv.rect(4, 6, 17, 14, NIGHT[0]).rect(4, 6, 17, 2, INK)
        one = Cv(T, h)
        timber(one, (6, 20), (19, 5), 1.7, PINE, 9471, 0.6, grain=0.5)
        over(cv, one)
        stud(cv, 3, 4, 20)
        stud(cv, 18, 4, 20)
        # 아래는 테이프로 때운 마분지
        one = Cv(T, h)
        board(one, 5, 27, 13, 12, 9472, 0.8)
        one.rect(5, 27, 13, 1, CARD[6])
        over(cv, one, CARD[1])
        for a, b in (((3, 31), (9, 26)), ((14, 40), (21, 35))):
            strip(cv, a, b, 1.6, (PAPER[2], PAPER[3], IVORY[3]))
    elif var == 1:
        # 붙임쪽지와 낙서가 다닥다닥 붙은 칸
        for a, b, k, t in ((2, 5, 4, 0), (12, 4, 0, 1), (17, 10, 1, 0), (1, 12, 3, 0), (9, 12, 2, -1), (4, 29, 0, 1)):
            one = Cv(T, h)
            note(one, a, b, k, 7 if a < 17 else 6, 7, t)
            over(cv, one, CARD[1])
        # 아래 칸은 쪽지 한 장과 마분지에 바로 그은 집 낙서뿐이다. 여기까지 다닥다닥 붙이면 벽마다 같은 무더기가 되풀이된다
        cv.line([(13, 32), (17, 28), (21, 32), (13, 32)], CARD[2]).line([(14, 32), (14, 38), (20, 38), (20, 32)], CARD[2]).rect(18, 35, 1, 3, CARD[2]).rect(15, 34, 2, 2, CARD[2])
        cv.dots([(4, 7), (4, 9), (3, 8), (5, 8), (6, 6), (7, 9)], BLUE[2])
        for a, b in ((5, 4), (15, 3), (19, 9), (4, 11), (12, 11)):
            cv.px(a, b, RED[2])
    else:
        # 작업등을 건 칸. 등 둘레의 마분지가 밝다
        d = np.hypot((x - 12) / 10, (y - 12) / 9)
        lay(cv, np.clip(np.floor((1.25 - d) * 3), 0, 2), [CARD[5], CARD[6], FIRE[4]], (d < 1.1) & (y > 4) & (y < 20))
        one = Cv(T, h)
        # 넓은 갓 밑으로 알전구가 반쯤 나온다. 철망을 두르면 1배에서 펭귄으로 보인다
        one.poly([(10, 5), (13, 5), (18, 10), (5, 10)], TEAL[1]).line([(10, 5), (5, 10)], TEAL[2]).rect(5, 10, 14, 1, TEAL[0])
        one.oval(9, 10, 6, 7, FIRE[3]).rect(10, 11, 4, 3, WHITE)
        over(cv, one, CARD[1])
        # 상자를 펴서 붙인 자리. 접는 점선과 '이쪽이 위' 화살표가 남았다
        dash(cv, 2, 27, 14, 12, CARD[6])
        up_arrows(cv, 5, 31, RED[1])
        # 덧대어 못질한 쪽나무
        cv.rect(18, 27, 5, 13, CARD[1]).rect(18, 27, 4, 12, PINE[3]).rect(18, 27, 1, 12, PINE[4]).dots([(20, 29), (20, 36)], INK)
    rail(cv, 1, 3, r)
    cv.rect(0, 0, T, 1, INK)
    rail(cv, RAIL, 5, r)
    rail(cv, SILL, 4, r)
    cv.rect(0, h - 1, T, 1, INK)
    for b in (RAIL + 2, SILL + 1):
        a = (5, 17, 11)[var]
        cv.px(a, b, INK)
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

def rings(cv: Cv, cx: float, cy: float, r: float, bands: int = 5) -> None:
    """붉고 흰 과녁. 오른쪽 아래가 한 단계 어둡다"""
    x, y = mesh(cv.w, cv.h)
    d = np.hypot(x - cx, y - cy)
    k = np.minimum(np.floor(d / r * bands), bands - 1).astype(int)
    dark = ((x - cx) + (y - cy) > r * 0.55)
    red = (bands - 1 - k) % 2 == 0
    for on, a, b in ((red, RED[2], RED[1]), (~red, IVORY[3], IVORY[2])):
        lay(cv, dark + 0.0, [a, b], (d < r) & on)


def target() -> Cv:
    """과녁을 그린 허수아비. 하도 맞아 짚이 비어지고 화살이 꽂혔다"""
    w, h = 34, 50
    cv = Cv(w, h)
    burlap = [ROCK[2], DIRT[2], PAPER[0], PAPER[1], PAPER[2], PAPER[3]]
    # 십자 받침과 기둥
    one = Cv(w, h)
    one.poly([(5, 46), (9, 43), (27, 43), (30, 46), (30, 48), (5, 48)], PINE[2]).line([(9, 43), (27, 43)], PINE[5]).rect(5, 46, 26, 1, PINE[4]).rect(5, 48, 26, 1, PINE[0])
    over(cv, one)
    one = Cv(w, h)
    timber(one, (16.5, 46), (16.5, 30), 2, PINE, 9501, 0.4)
    over(cv, one)
    # 가로대에 꿴 소매와 끝으로 비어져 나온 짚
    one = Cv(w, h)
    timber(one, (1, 17), (32, 17), 1.2, PINE, 9502, 0.2)
    over(cv, one)
    for s in (-1, 1):
        one = Cv(w, h)
        for k in range(5):
            one.line([(16.5 + s * 9, 17), (16.5 + s * (14 + k % 2), 12 + k * 2 + (k > 2))], (BRASS[2], BRASS[3])[k % 2])
        over(cv, one)
        one = Cv(w, h)
        one.poly([(16.5 + s * 4, 14), (16.5 + s * 10, 13), (16.5 + s * 11, 21), (16.5 + s * 4, 22)], BLUE[3 if s < 0 else 2]).line([(16.5 + s * 4, 14), (16.5 + s * 10, 13)], BLUE[4 if s < 0 else 3])
        one.line([(16.5 + s * 10, 13), (16.5 + s * 11, 21)], RED[2])
        over(cv, one)
    # 몸통
    one = Cv(w, h)
    ball(one, 16.5, 26, 10.5, 10.5, burlap, 0.05)
    over(cv, one)
    rings(cv, 16.5, 26, 9.4)
    # 자루 머리와 색이 다른 단추 눈
    one = Cv(w, h)
    ball(one, 16.5, 8.5, 7, 6.8, burlap, 0.15)
    one.rect(12, 14, 9, 2, RED[2]).rect(12, 14, 9, 1, RED[3])
    over(cv, one)
    cv.grid(11, 6, ["kk.......", "bk.....kk", ".......kr", "........."], {"k": INK, "b": BLUE[3], "r": RED[2]})
    cv.rect(11, 6, 3, 3, INK).px(12, 7, BLUE[4]).rect(18, 6, 3, 3, INK).px(19, 7, BRASS[3]).dots([(13, 11), (14, 12), (15, 12), (16, 12), (17, 12), (18, 11)], INK).dots([(14, 11), (16, 11)], INK)
    # 정수리의 짚
    for a, b, c in ((14, -1, 0), (16, 0, 1), (18, 1, 0), (20, 2, 1)):
        cv.line([(17, 3), (a, 1 + abs(b) // 2)], (BRASS[2], BRASS[3])[c])
    # 꽂힌 화살 둘과 헝겊 땜질
    for (a, b), (c, d) in (((18, 25), (28, 31)), ((12, 30), (4, 36))):
        cv.line([(a, b + 1), (c, d + 1)], INK).line([(a, b), (c, d)], PINE[5])
        s = 1 if c > a else -1
        cv.rect(c - (s < 0), d - 1, 2, 3, BLUE[3]).px(c + s, d - 2, BLUE[4]).px(c + s, d + 2, BLUE[2])
    cv.rect(21, 32, 4, 1, INK).dots([(8, 19), (9, 18), (10, 17)], burlap[1])
    return ink(cv)


def boxes() -> Cv:
    """점선이 그려진 상자 더미. 맨 위의 상자는 열려 남은 조각이 비어져 나왔다"""
    w, h = 46, 44
    cv = Cv(w, h)
    carton(cv, 2, 26, 19, 16, 5, 9521, bias=-0.1)
    dash(cv, 4, 32, 15, 8, IVORY[3])
    carton(cv, 23, 24, 17, 18, 4, 9522, bias=0.35)
    up_arrows(cv, 27, 33, RED[1])
    cv.rect(26, 39, 11, 1, CARD[1])
    note(cv, 32, 27, 0, 6, 6)
    # 열린 상자에서 삐져나온 것들
    one = Cv(w, h)
    ball(one, 18, 9, 4, 4, [RED[0], RED[1], RED[2], RED[3]], 0.1)
    over(cv, one)
    one = Cv(w, h)
    one.poly([(23, 12), (22, 4), (26, 2), (28, 12)], TEAL[2]).line([(22, 4), (23, 12)], TEAL[3]).line([(26, 3), (28, 12)], TEAL[1])
    over(cv, one)
    one = Cv(w, h)
    one.rect(30, 3, 3, 10, IVORY[3]).rect(32, 3, 1, 10, IVORY[1]).rect(29, 2, 5, 2, RED[2])
    over(cv, one)
    carton(cv, 11, 12, 20, 12, 5, 9523, True, 0.15)
    for pts, c in (([(11, 12), (30, 12), (33, 16), (13, 17)], CARD[5]), ([(11, 12), (15, 9), (9, 5), (5, 8)], CARD[4])):
        one = Cv(w, h)
        one.poly(pts, c).line([pts[0], pts[-1]], CARD[6])
        one.line([pts[-1], pts[-2]], CARD[2])
        over(cv, one)
    dash(cv, 14, 18, 14, 5, IVORY[3])
    return ink(cv)


def cup(cv: Cv, x: int, y: int, c: tuple[str, str], sticks: bool = False) -> None:
    """컵라면 하나. (x, y)는 아가리의 왼쪽 위"""
    one = Cv(cv.w, cv.h)
    if sticks:
        one.line([(x + 1, y), (x + 6, y - 6)], PINE[4]).line([(x + 3, y), (x + 8, y - 5)], PINE[2])
    one.poly([(x, y), (x + 6, y), (x + 5, y + 6), (x + 1, y + 6)], IVORY[3]).rect(x, y, 7, 1, WHITE).rect(x + 1, y + 2, 5, 2, c[0]).px(x + 5, y + 2, c[1]).px(x + 5, y + 3, c[1]).line([(x + 5, y + 1), (x + 5, y + 6)], IVORY[1])
    over(cv, one)


def desk(k: int) -> Cv:
    """운영자의 책상. 배불뚝이 화면에 남빛 창이 떠 있고 장마다 줄이 바뀐다"""
    w, h = 54, 44
    cv = Cv(w, h)
    # 다리와 서랍
    cv.rect(5, 29, 3, 13, PINE[1]).rect(5, 29, 1, 13, PINE[3]).rect(8, 29, 24, 9, HAIR[0]).rect(8, 36, 24, 2, PINE[1])
    cv.rect(32, 28, 17, 14, INK).rect(33, 29, 15, 12, PINE[2]).rect(33, 29, 1, 12, PINE[4])
    for b in (30, 36):
        cv.rect(34, b, 13, 5, PINE[3]).rect(34, b, 13, 1, PINE[5]).rect(34, b + 4, 13, 1, PINE[1]).rect(39, b + 2, 3, 1, STEEL[1])
    # 책상 밑의 휴지통과 구긴 종이
    one = Cv(w, h)
    one.poly([(13, 34), (22, 34), (21, 42), (14, 42)], STEEL[2]).rect(13, 34, 10, 1, STEEL[4]).rect(20, 35, 2, 7, STEEL[1]).rect(16, 36, 1, 5, STEEL[3])
    over(cv, one)
    one = Cv(w, h)
    ball(one, 17, 32, 3, 2.6, CLOTH, 0.1)
    ball(one, 26, 40, 2.6, 2.4, CLOTH, 0.0)
    over(cv, one)
    # 상판
    cv.rect(2, 26, 50, 3, PINE[3]).rect(2, 25, 50, 1, PINE[5]).rect(2, 28, 50, 1, PINE[0])
    # 화면
    one = Cv(w, h)
    one.poly([(35, 5), (40, 8), (40, 20), (35, 23)], IVORY[1]).line([(40, 8), (40, 20)], IVORY[0])
    one.rect(14, 3, 22, 20, IVORY[2]).rect(14, 3, 22, 1, IVORY[3]).rect(14, 3, 1, 20, IVORY[3]).rect(14, 22, 22, 1, IVORY[0]).rect(35, 4, 1, 19, IVORY[1])
    one.rect(19, 23, 12, 2, IVORY[1]).rect(17, 24, 16, 1, IVORY[0])
    over(cv, one)
    scr = [BLUE[1], BLUE[2]][k]
    cv.rect(16, 5, 18, 14, INK).rect(17, 6, 16, 12, scr).rect(17, 6, 16, 2, [BLUE[4], FOXF[3]][k]).px(31, 6, RED[2])
    lines = (((18, 9, 7, 0), (20, 11, 9, 1), (20, 13, 5, 2), (18, 15, 10, 0)), ((18, 9, 10, 0), (18, 11, 6, 2), (20, 13, 9, 1), (20, 15, 3, 0)))[k]
    for a, b, ln, c in lines:
        cv.rect(a, b, ln, 1, (FOXF[3], HEAL[2], FIRE[3])[c])
    cv.rect((29, 24)[k], 15, 2, 2, WHITE)
    cv.rect(32, 20, 2, 1, HEAL[2] if k == 0 else FIRE[3]).rect(17, 20, 6, 1, IVORY[1])
    # 화면 빛이 상판에 어린다
    cv.rect(17 + k, 25, 15 - k, 1, FOXF[3]).rect(18, 26, 10, 1, BLUE[4] if k else PINE[4])
    # 화면 옆에 붙은 쪽지
    one = Cv(w, h)
    note(one, 33, 2, 0, 6, 6, 1)
    over(cv, one)
    # 자판과 식은 커피
    one = Cv(w, h)
    one.poly([(17, 25), (31, 25), (33, 28), (16, 28)], IVORY[2]).rect(17, 25, 14, 1, IVORY[3])
    over(cv, one)
    for a in range(18, 31, 2):
        cv.px(a, 26, STEEL[2]).px(a + 1, 27, STEEL[2])
    # 줄지어 선 컵라면
    cup(cv, 42, 12, (RED[2], RED[1]), True)
    cup(cv, 39, 19, (RED[2], RED[1]))
    cup(cv, 46, 19, (FOX[2], FOX[1]))
    one = Cv(w, h)
    one.rect(5, 19, 6, 6, BLUE[3]).rect(5, 19, 1, 6, BLUE[4]).rect(10, 19, 1, 6, BLUE[2]).rect(5, 19, 6, 1, IVORY[3]).rect(6, 19, 4, 1, ROCK[0]).rect(3, 20, 2, 1, BLUE[3]).rect(2, 21, 1, 2, BLUE[3]).rect(3, 23, 2, 1, BLUE[2])
    over(cv, one)
    one = Cv(w, h)
    one.rect(9, 21, 4, 5, IVORY[3]).rect(12, 21, 1, 5, IVORY[1]).rect(9, 21, 4, 1, ROCK[1])
    over(cv, one)
    # 상판에서 늘어진 할 일 띠
    one = Cv(w, h)
    note(one, 24, 28, 1, 6, 6, 0)
    over(cv, one)
    return ink(cv)


def beacon(k: int) -> Cv:
    """붉은 경광등. 장마다 도는 불빛이 앞과 옆을 번갈아 비춘다"""
    w, h = 18, 38
    cv = Cv(w, h)
    # 세 발과 줄무늬 기둥
    one = Cv(w, h)
    one.poly([(3, 36), (6, 32), (11, 32), (14, 36)], RUBBER[3]).rect(3, 35, 12, 1, RUBBER[4]).rect(3, 36, 12, 1, RUBBER[1]).line([(6, 32), (11, 32)], STEEL[2])
    over(cv, one)
    one = Cv(w, h)
    for j in range(15, 33):
        for i in range(6, 12):
            c = (i + j) // 3 % 2
            one.px(i, j, (BRASS[3] if i < 9 else BRASS[2]) if c else (HAIR[1] if i == 6 else INK))
    over(cv, one)
    # 등받이와 유리 갓
    one = Cv(w, h)
    one.rect(4, 13, 10, 3, STEEL[1]).rect(4, 13, 10, 1, STEEL[3]).rect(12, 14, 2, 2, STEEL[0])
    over(cv, one)
    one = Cv(w, h)
    turned(one, 8.5, [(5, 2.2), (6, 3.4), (8, 4), (12, 4)], [RED[1], RED[2], RED[2], RED[3], FIRE[3]], 9560, 0.35 if k == 0 else -0.35, 0)
    over(cv, one)
    if k == 0:
        cv.rect(7, 7, 4, 5, FIRE[3]).rect(8, 8, 2, 4, WHITE)
        for a, b in (((8, 1), (8, 3)), ((9, 1), (9, 3)), ((2, 2), (4, 4)), ((15, 2), (13, 4)), ((1, 9), (2, 9)), ((15, 9), (16, 9))):
            cv.line([a, b], RED[3])
    else:
        cv.rect(5, 7, 2, 5, RED[3]).rect(5, 8, 1, 3, FIRE[3]).rect(10, 7, 1, 4, RED[2])
        cv.line([(1, 6), (3, 7)], RED[2]).line([(1, 10), (2, 10)], RED[2])
    # 불빛 줄에는 외곽선을 두르지 않는다
    body = cut(cv, ~(np.add.outer(np.arange(h), np.zeros(w)) >= 4) | (np.abs(np.add.outer(np.zeros(h), np.arange(w)) - 8.5) > 6) & (np.add.outer(np.arange(h), np.zeros(w)) < 13))
    out = ink(body)
    base = out.copy()
    out = Cv(w, h)
    out.paste(cv, 0, 0).paste(base, 0, 0)
    return out


def cables() -> Cv:
    """뒤엉킨 전선 뭉치와 구멍이 모자란 콘센트"""
    w, h = 46, 28
    cv = Cv(w, h)
    dark, amber, mint, pink = (INK, STEEL[0], STEEL[2]), (FOX[1], FOX[2], FOX[3]), (TEAL[1], TEAL[2], TEAL[3]), (RED[1], RED[2], RED[3])
    cable(cv, [(3, 22), (6, 12), (15, 6), (24, 10), (20, 19), (9, 19), (8, 11), (18, 9), (29, 15)], dark)
    cable(cv, [(2, 16), (10, 23), (22, 18), (24, 8), (15, 3), (6, 8), (12, 16), (27, 20)], amber)
    cable(cv, [(12, 24), (4, 14), (12, 11), (20, 14), (28, 6), (36, 4), (42, 9)], mint)
    cable(cv, [(16, 23), (22, 12), (12, 7), (18, 2), (27, 4), (30, 13), (33, 16)], pink)
    # 콘센트. 구멍 넷에 다섯을 꽂으려 했다
    one = Cv(w, h)
    one.poly([(18, 17), (41, 17), (44, 25), (16, 25)], IVORY[3]).rect(18, 17, 24, 1, WHITE).poly([(16, 24), (44, 24), (44, 26), (16, 26)], IVORY[1])
    over(cv, one)
    for k, a in enumerate((20, 26, 32)):
        cv.oval(a, 19, 5, 4, IVORY[1]).px(a + 1, 21, INK).px(a + 3, 21, INK)
    for a, b, c in ((25, 14, amber), (31, 12, pink)):
        one = Cv(w, h)
        one.rect(a, b, 5, 7, c[1]).rect(a, b, 1, 7, c[2]).rect(a + 4, b, 1, 7, c[0]).rect(a + 1, b + 7, 1, 1, STEEL[4]).rect(a + 3, b + 7, 1, 1, STEEL[4])
        over(cv, one)
    cv.rect(38, 19, 4, 4, INK).rect(38, 19, 3, 3, RED[2]).px(38, 19, FIRE[3])
    # 갈 곳을 잃은 플러그
    one = Cv(w, h)
    one.rect(38, 9, 6, 4, mint[1]).rect(38, 9, 6, 1, mint[2]).rect(38, 12, 6, 1, mint[0]).rect(39, 13, 1, 3, STEEL[4]).rect(42, 13, 1, 3, STEEL[4])
    over(cv, one)
    return ink(cv)


def splat(cv: Cv, x: int, y: int, c: tuple[str, str], k: int = 0) -> None:
    """떨어져 흘러내린 물감"""
    cv.rect(x, y, 3, 2, c[0]).rect(x + (k % 2), y + 2, 1, 2 + k % 3, c[0]).px(x + 2, y + 1, c[1])


def ladder() -> Cv:
    """물감 묻은 사다리. 꼭대기에 하늘색 물감통과 붓을 얹어 두고 내려왔다"""
    w, h = 34, 54
    cv = Cv(w, h)
    # 뒷다리
    for a, b in (((23, 13), (31, 49)), ((14, 13), (18, 46))):
        one = Cv(w, h)
        timber(one, b, a, 1.2, PINE, 9580 + a[0], -1.2, grain=0.5)
        over(cv, one)
    cv.line([(17, 40), (29, 41)], PINE[1]).line([(17, 41), (29, 42)], INK)
    # 디딤대와 앞다리
    for k, b in enumerate((18, 26, 34, 42)):
        s = (b - 12) * 0.17
        one = Cv(w, h)
        one.rect(round(10 - s), b, round(12 + s * 1.2), 3, PINE[4]).rect(round(10 - s), b, round(12 + s * 1.2), 1, PINE[5]).rect(round(10 - s), b + 2, round(12 + s * 1.2), 1, PINE[1])
        over(cv, one)
    for a, b in (((10, 12), (3, 52)), ((22, 12), (25, 52))):
        one = Cv(w, h)
        timber(one, b, a, 1.7, PINE, 9590 + a[0], 0.5, grain=0.6)
        over(cv, one)
    one = Cv(w, h)
    one.rect(7, 11, 19, 4, PINE[4]).rect(7, 11, 19, 1, PINE[5]).rect(7, 14, 19, 1, PINE[1])
    over(cv, one)
    # 물감통과 붓
    one = Cv(w, h)
    one.line([(18, 5), (25, 1)], PINE[3], 2).rect(24, 0 + 1, 3, 2, BLUE[4])
    over(cv, one)
    one = Cv(w, h)
    turned(one, 14, [(4, 5), (11, 4.6)], [STEEL[1], STEEL[2], STEEL[3], STEEL[4]], 9595, 0.4, 0)
    one.oval(9, 2, 11, 4, STEEL[4]).oval(10, 3, 9, 2, BLUE[3])
    one.rect(10, 5, 3, 3, BLUE[3]).rect(11, 8, 1, 2, BLUE[3]).rect(15, 5, 2, 2, BLUE[3])
    over(cv, one)
    # 층층이 떨어진 빛깔
    splat(cv, 19, 12, (BLUE[3], BLUE[2]), 1)
    splat(cv, 12, 18, (RED[2], RED[1]), 2)
    splat(cv, 17, 26, (BRASS[3], BRASS[2]), 1)
    splat(cv, 9, 34, (TEAL[2], TEAL[1]), 0)
    splat(cv, 21, 34, (ROSE[2], ROSE[1]), 2)
    splat(cv, 14, 42, (BLUE[4], BLUE[3]), 1)
    cv.rect(6, 30, 2, 3, HEAL[2]).rect(24, 38, 2, 3, FIRE[2]).rect(4, 46, 2, 2, RED[2])
    return ink(cv)


def cot() -> Cv:
    """간이침대. 담요는 걷어찼고 신발은 한 짝이 넘어졌다"""
    w, h = 56, 34
    cv = Cv(w, h)
    # 엇갈린 다리
    for a in (8, 43):
        for p, q in (((a, 18), (a + 6, 29)), ((a + 6, 18), (a, 29))):
            one = Cv(w, h)
            timber(one, q, p, 1.0, IRON[1:], 9600 + a + p[0], 0.8, grain=0.3)
            over(cv, one)
    # 천 침대와 테
    canvas = [LEAF[0], LEAF[1], LEAF[2], LEAF[3], LEAF[4]]
    one = Cv(w, h)
    one.poly([(7, 11), (51, 11), (53, 17), (3, 17)], canvas[2]).poly([(7, 11), (51, 11), (51, 12), (6, 13)], canvas[3])
    one.rect(3, 17, 51, 3, canvas[1]).rect(3, 17, 51, 1, canvas[4]).rect(2, 17, 2, 3, STEEL[3]).rect(52, 17, 2, 3, STEEL[2])
    over(cv, one)
    # 눌린 베개
    one = Cv(w, h)
    x, y = mesh(w, h)
    # 귀가 뾰족한 베갯잇. 둥글게만 그리면 달걀로 보인다
    q = np.maximum(np.abs(x - 12.5) / 8.5, np.abs(y - 10) / 4.6) * 0.75 + np.hypot((x - 12.5) / 8.5, (y - 10) / 4.6) * 0.25
    lay(one, np.clip(np.floor(4.9 - (x - 5) * 0.09 - (y - 6) * 0.24 - (np.hypot((x - 13) / 4, (y - 9) / 1.4) < 1) * 1.0), 1, 4), CLOTH, q < 1)
    one.rect(5, 6, 1, 8, BLUE[3]).rect(7, 6, 1, 8, BLUE[3])
    over(cv, one)
    # 줄무늬 담요. 납작하게 덮였다가 앞으로 흘러내렸다. 봉긋하게 뭉치면 고깃덩이로 보인다
    top = np.interp(x, [20, 23, 34, 38, 51, 53], [11, 8, 9, 7, 9, 11])
    low = np.interp(x, [20, 27, 33, 40, 46, 53], [20, 24, 22, 25, 22, 20]) + np.sin(x * 0.8) * 0.5
    lean = x + np.clip(y - 16, 0, 9) * 0.3
    m = (x >= 20) & (x <= 53) & (y >= top) & (y <= low)
    fall = y > 16.5
    lev = np.where(fall, 1.7 + np.sin(lean * 0.85) * 0.9, 2.9 + np.sin(lean * 0.5 + y) * 0.45)
    one = Cv(w, h)
    lay(one, np.clip(np.floor(lev), 0, 3), [TEAL[0], TEAL[1], TEAL[2], TEAL[3]], m)
    band = (np.floor(lean) % 9 >= 6)
    lay(one, np.clip(np.floor(lev), 0, 3), [IVORY[1], IVORY[2], IVORY[3], WHITE], m & band)
    lay(one, x * 0, [BRASS[2]], m & (y > low - 1.2) & (np.floor(x) % 2 == 0))
    # 접힌 윗단
    lay(one, x * 0, [IVORY[3]], m & (lean < 24) & (y < 17))
    lay(one, x * 0, [IVORY[1]], m & (np.floor(lean) == 24) & (y < 17))
    over(cv, one)
    # 신발
    one = Cv(w, h)
    one.grid(14, 25, ["..bbb....", ".bbbbbb..", "wbbwbwbb.", "wbbbbbbbb", "wwwwwwwww"], {"b": BLUE[3], "w": IVORY[3]})
    over(cv, one)
    one = Cv(w, h)
    one.grid(25, 27, ["ww.......", "wbbb..bb.", "wbbbbbbbb", "wbbbbbbb.", "ww......."], {"b": BLUE[2], "w": IVORY[2]})
    over(cv, one)
    return ink(cv)


SEAT = (160, 170)
NIGHTSKY = [NIGHT[1], BLUE[0], BLUE[1], BLUE[2], BLUE[3]]


def spotlight(cv: Cv, cx: int, cy: int, s: int) -> None:
    """무대 조명 하나. s가 -1이면 왼쪽, 1이면 오른쪽 아래를 본다"""
    one = Cv(cv.w, cv.h)
    timber(one, (cx, cy - 1), (cx + s * 7, cy + 6), 4.4, IRON[1:], 9700 + cx, 0.3, grain=0.2)
    over(cv, one)
    one = Cv(cv.w, cv.h)
    one.oval(cx + s * 6 - 4, cy + 3, 9, 9, FIRE[3]).oval(cx + s * 6 - 2, cy + 5, 5, 5, WHITE)
    over(cv, one)
    cv.rect(cx - 1, cy - 7, 3, 5, IRON[4]).rect(cx - 1, cy - 7, 1, 5, IRON[5])


def seat() -> Cv:
    """막이 반쯤 걷힌 작은 무대. 왼쪽은 칠을 마쳤고 오른쪽은 나무 뼈대 그대로다"""
    w, h = SEAT
    cv = Cv(w, h)
    x, y = mesh(w, h)
    # 뒷막. 마분지에 칠한 밤하늘을 두 줄기 조명이 비춘다
    back = (x >= 18) & (x < 142) & (y >= 24) & (y < 146)
    n = fbm(x, y, 22, 12, 9701, 3) - 0.5
    beam_ = np.zeros((h, w))
    for px, s in ((40, 1), (120, -1)):
        t = np.clip((y - 22) / 120, 0, 1)
        beam_ += (np.abs(x - (px + s * t * 46)) < 7 + t * 20) * 0.95
    lay(cv, clean(np.clip(np.floor(1.35 + n * 1.3 + (y - 60) / 110 + beam_), 0, 4), 2), NIGHTSKY, back)
    # 바닥 가까이의 마분지 언덕
    for base, amp, c, e, sd in ((122, 26, TEAL[0], TEAL[1], 9703), (134, 20, TEAL[1], TEAL[2], 9704)):
        line = np.round(base - fbm(x, x * 0, 30, 9, sd, 2) * amp)
        lay(cv, (y <= line + 1) + 0.0, [c, e], back & (y >= line))
        # 넓은 붓으로 쓱쓱 칠한 자국
        lay(cv, x * 0, [e], back & (y > line + 3) & (clean((fbm(x + y * 0.5, y, 11, 2.0, sd + 20, 2) > 0.62) + 0.0, 3) > 0))
    # 줄에 매단 종이 별. 크기와 높이가 저마다 다르다
    for k, (a, b, r) in enumerate(((60, 52, 6), (76, 46, 5), (91, 50, 7), (104, 64, 5), (68, 70, 5), (84, 66, 4), (50, 80, 5), (98, 84, 6))):
        cv.line([(a, 22), (a, b)], STEEL[2])
        one = Cv(w, h)
        star(one, a, b, r, (0.1, -0.2, 0.25, 0.0)[k % 4], (BRASS[2], BRASS[3], FIRE[4]) if k % 3 else (IVORY[2], IVORY[3], WHITE))
        over(cv, one)
    # 무대 바닥. 가까운 널일수록 넓다
    one = Cv(w, h)
    deck = (y >= 140) & (y < 153) & (np.abs(x - 79.5) < 66 + (y - 140) * 1.05)
    u = (x - 79.5) / (66 + (y - 140) * 1.05)
    lay(one, clean(np.clip(np.floor(3.4 + (fbm(u * 60, y, 7, 2, 9705, 2) - 0.5) * 2.4 - np.abs(u) * 0.9), 0, 5)), PINE, deck)
    for k in range(-5, 6):
        one.line([(round(79.5 + k * 12.4), 140), (round(79.5 + k * 14.6), 152)], PINE[1])
    over(cv, one)
    # 오른쪽: 칠도 마분지도 없는 뼈대
    for a, b, half, s in (((131, 112), (149, 84), 2.0, 3), ((131, 58), (149, 84), 2.0, 4), ((149, 165), (149, 14), 3.6, 1), ((133, 146), (133, 26), 2.6, 2), ((130, 56), (153, 56), 2.4, 5), ((130, 113), (153, 113), 2.4, 6)):
        one = Cv(w, h)
        timber(one, a, b, half, PINE, 9710 + s, 0.4, grain=0.7)
        over(cv, one)
    for a, b in ((148, 57), (150, 85), (148, 114), (133, 57), (133, 113)):
        cv.px(a, b, INK).px(a + 1, b, STEEL[3])
    for a, b, k, t in ((143, 66, 0, 0), (146, 94, 1, 1), (143, 120, 2, 0)):
        one = Cv(w, h)
        note(one, a, b, k, 9, 9, t)
        over(cv, one)
    # 오른쪽 막. 고리가 몇 개 빠져 윗단이 처졌다
    one = Cv(w, h)
    drape(one, [(27, 110, 137), (60, 113, 138), (100, 111, 137), (143, 108, 140)], 3.4, MUSTARD, 9720, -0.3, (IVORY[1], IVORY[3]))
    over(cv, one)
    # 왼쪽 막. 끈으로 묶었다
    one = Cv(w, h)
    drape(one, [(26, 14, 58), (60, 14, 50), (92, 14, 32), (96, 14, 30), (102, 13, 33), (143, 12, 42)], 4.2, MUSTARD, 9722, 0.1, (IVORY[1], IVORY[3]))
    over(cv, one)
    one = Cv(w, h)
    one.poly([(12, 90), (22, 94), (32, 93), (32, 98), (22, 100), (12, 96)], RED[2]).line([(12, 90), (22, 94), (32, 93)], RED[3]).line([(12, 96), (22, 100), (32, 98)], RED[1])
    over(cv, one)
    # 매듭에서 갈라져 늘어진 두 가닥과 술
    for (a, b), (c, d) in (((27, 99), (24, 111)), ((30, 99), (33, 107))):
        one = Cv(w, h)
        one.poly([(a - 1, b), (a + 2, b), (c + 2, d), (c - 2, d)], RED[2]).line([(a - 1, b), (c - 2, d)], RED[3]).line([(a + 2, b), (c + 2, d)], RED[1])
        one.rect(c - 2, d, 5, 3, BRASS[3]).rect(c + 2, d, 1, 3, BRASS[1]).px(c - 1, d + 2, BRASS[1]).px(c + 1, d + 2, BRASS[1])
        over(cv, one)
    one = Cv(w, h)
    one.oval(25, 92, 8, 9, RED[2]).rect(27, 93, 3, 2, RED[3]).rect(28, 98, 4, 2, RED[1])
    over(cv, one)
    # 왼쪽 기둥은 줄무늬까지 다 칠했다
    one = Cv(w, h)
    m = (x >= 4) & (x < 15) & (y >= 16) & (y < 152)
    lev = np.clip(np.floor(3 - np.abs(x - 7) * 0.45), 0, 2)
    lay(one, lev, [TEAL[1], TEAL[2], TEAL[3]], m)
    lay(one, lev, [IVORY[1], IVORY[2], IVORY[3]], m & ((x * 0.9 + y) % 18 < 8))
    over(cv, one)
    for b, q in ((146, 8), (18, 6)):
        one = Cv(w, h)
        one.rect(2, b, 15, q, BRASS[2]).rect(2, b, 15, 2, BRASS[3]).rect(2, b + q - 2, 15, 2, BRASS[1])
        over(cv, one)
    # 윗대. 가운데의 별 장식을 경계로 오른쪽은 마분지가 드러났다
    one = Cv(w, h)
    top = 13 - 7 * np.clip(1 - np.abs(x - 79.5) / 44, 0, 1) ** 0.7
    m = (x >= 1) & (x < 159) & (y >= top) & (y < 27)
    rough = (fbm(x, y, 4, 3, 9730, 2) - 0.5) * 16
    done = x + rough + (y - 20) * 1.2 < 100
    lay(one, clean(np.clip(np.floor(3.4 + (fbm(x, y, 12, 2.4, 9731, 2) - 0.5) * 2 - (y - 18) * 0.09), 1, 5)), CARD, m)
    lay(one, np.clip(np.floor(2.6 - (y - top) * 0.13 + (fbm(x, y, 9, 4, 9732, 2) - 0.5)), 0, 2), [TEAL[0], TEAL[1], TEAL[2]], m & done)
    # 남은 자리에는 연필 자국
    for k in range(6):
        a = 106 + k * 9
        one.line([(a, 18), (a + 4, 22), (a + 9, 18)], STEEL[2])
    lay(one, x * 0, [BRASS[3]], m & (y < top + 1.6) & done)
    lay(one, x * 0, [CARD[6]], m & (y < top + 1.0) & ~done)
    lay(one, x * 0, [BRASS[2]], m & (y >= 25) & done)
    for k in range(5):
        a = 10 + k * 14
        if a < 64:
            star(one, a + 4, 19, 3.4, 0.0, (BRASS[1], BRASS[2], BRASS[3]))
    over(cv, one)
    strip(cv, (112, 14), (122, 26), 2.2, (PAPER[2], PAPER[3], IVORY[3]))
    strip(cv, (138, 25), (149, 15), 2.2, (PAPER[2], PAPER[3], IVORY[3]))
    # 짧은 겉막이 윗대 밑으로 물결친다
    for k in range(6):
        a = 15 + k * 22
        one = Cv(w, h)
        q = np.hypot((x - a - 10.5) / 12, (y - 26) / (12 if k < 5 else 8))
        lay(one, clean(np.clip(np.floor(3.4 + np.sin((x - a) * 1.15 + (y - 26) * 0.12) * 1.3 - q * 1.5), 1, 4)), MUSTARD, (q < 1) & (y >= 26))
        lay(one, x * 0, [IVORY[3]], (q < 1) & (q > 0.86) & (y >= 28))
        over(cv, one)
    # 가운데의 큰 별 간판
    one = Cv(w, h)
    star(one, 79.5, 15, 14, 0.0, (BRASS[2], BRASS[3], FIRE[4]))
    over(cv, one)
    # 양 끝의 조명
    spotlight(cv, 34, 9, 1)
    spotlight(cv, 125, 9, -1)
    # 무대 앞판. 왼쪽 셋은 덮었고 오른쪽 칸은 뼈대가 보인다
    one = Cv(w, h)
    one.rect(1, 152, 158, 16, HAIR[0])
    for k in range(4):
        a = 3 + k * 26
        board(one, a, 154, 25, 13, 9740 + k, 0.0)
        one.rect(a, 154, 25, 1, CARD[5]).rect(a, 166, 25, 1, CARD[1]).rect(a + 24, 154, 1, 13, CARD[1])
        dash(one, a + 3, 157, 19, 8, TEAL[3] if k % 2 else IVORY[3])
    for a in (108, 128, 153):
        one.rect(a, 153, 4, 15, PINE[4]).rect(a, 153, 1, 15, PINE[5]).rect(a + 3, 153, 1, 15, PINE[1])
    one.line([(113, 166), (127, 155)], PINE[3], 2).line([(133, 155), (152, 166)], PINE[3], 2)
    one.rect(1, 150, 158, 4, PINE[4]).rect(1, 150, 158, 1, PINE[5]).rect(1, 153, 158, 1, PINE[0]).rect(1, 167, 158, 1, PINE[1])
    over(cv, one)
    # 발치 조명. 셋은 켜졌고 하나는 나갔다
    for k, a in enumerate((20, 46, 72, 98, 124)):
        one = Cv(w, h)
        on = k != 3
        one.poly([(a, 151), (a + 2, 146), (a + 9, 146), (a + 11, 151)], IRON[3]).line([(a + 2, 146), (a + 9, 146)], IRON[5])
        one.oval(a + 3, 144, 6, 5, FIRE[3] if on else STEEL[1]).rect(a + 4, 145, 3, 2, WHITE if on else STEEL[2])
        over(cv, one)
    return ink(cv)


def props() -> dict[str, Cv]:
    out = {"target": target(), "boxes": boxes(), "desk0": desk(0), "desk1": desk(1), "beacon0": beacon(0), "beacon1": beacon(1), "cables": cables(), "ladder": ladder(), "cot": cot(), "seat": seat()}
    return {f"{ID}_{n}": c for n, c in out.items()}


# ---------------------------------------------------------------- 전투 배경

MAT = [BLUE[0], BLUE[1], BLUE[2], BLUE[2], BLUE[3]]
SHED = [NIGHT[1], NIGHT[2], STEEL[0], STEEL[1], STEEL[1], STEEL[2], STEEL[3]]
# 하늘 막이 걸린 자리
X0, X1, Y0, Y1 = 116, 364, 15, 100
LAMPS = (14, 98, 382, 466)


def halve(im: Image.Image) -> Image.Image:
    """그림을 반으로 줄인다. 네 점 가운데 둘이 외곽선이면 외곽선을 남긴다"""
    line = rgba(INK)
    out = Image.new("RGBA", (im.width // 2, im.height // 2), (0, 0, 0, 0))
    for j in range(out.height):
        for i in range(out.width):
            c = Counter(im.getpixel((i * 2 + a, j * 2 + b)) for b in (0, 1) for a in (0, 1))
            if c[(0, 0, 0, 0)] > 2:
                continue
            if c[line] >= 2:
                out.putpixel((i, j), line)
                continue
            rest = [(n, q) for q, n in c.items() if q[3] and q != line]
            out.putpixel((i, j), max(rest)[1] if rest else line)
    return out


def nearest(im: Image.Image) -> Image.Image:
    """공용 색 가운데 가장 가까운 색으로 바꾼다"""
    cols = np.array([rgba(c)[:3] for c in sorted(ALL_COLORS)], int)
    a = np.array(im.convert("RGB"), int)
    d = ((a[:, :, None, :] - cols[None, None]) ** 2 * np.array([3, 5, 2])).sum(-1)
    return Image.fromarray(cols[d.argmin(-1)].astype(np.uint8), "RGB").convert("RGBA")


def mural() -> tuple[Cv, Cv]:
    """왕을 그려 넣은 하늘 막. 다 칠한 것과 연필 밑그림 두 장을 같은 자리에 겹치게 만든다"""
    w, h = X1 - X0, Y1 - Y0
    x, y = mesh(w, h)
    col, pen = Cv(w, h), Cv(w, h)
    # 칠한 하늘
    n = fbm(x, y, 30, 7, 9801, 3) - 0.5
    lay(col, clean(np.clip(np.floor(0.6 + y / 34 + n * 1.5), 0, 2), 2), [BLUE[3], BLUE[4], BLUE[4]])
    # 모눈을 친 종이
    pen.rect(0, 0, w, h, IVORY[3])
    for a in range(0, w, 12):
        pen.rect(a, 0, 1, h, STEEL[4])
    for b in range(5, h, 12):
        pen.rect(0, b, w, 1, STEEL[4])
    # 뭉게구름. 칠한 쪽은 부피가, 밑그림에는 테두리만 있다
    for cx, cy, s in ((34, 30, 1.0), (72, 16, 0.7), (168, 22, 0.8), (214, 36, 1.1)):
        m = np.zeros((h, w), bool)
        for a, b, r in ((-15, 3, 7), (-6, -3, 9), (6, -1, 8), (15, 4, 6)):
            m |= np.hypot(x - cx - a * s, (y - cy - b * s) * 1.15) < r * s
        m &= y < cy + 8 * s
        lay(col, np.clip(np.floor(2.6 - (y - cy) / (7 * s) + (fbm(x, y, 7, 4, 9802, 2) - 0.5) * 1.6), 0, 2), [BLUE[4], STEEL[4], WHITE], m)
        e = m & ~(np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1))
        lay(pen, x * 0, [STEEL[2]], e)
    # 언덕 두 겹
    for base, amp, cols, sd in ((66, 18, [LEAF[2], LEAF[3], LEAF[4]], 9803), (76, 12, [GRASS[2], GRASS[4], LEAF[4]], 9804)):
        line = np.round(base - fbm(x, x * 0, 38, 9, sd, 2) * amp)
        lay(col, np.clip(np.floor(2.2 - (y - line) / 9 + (fbm(x, y, 9, 3, sd + 5, 2) - 0.5) * 2.4), 0, 2), cols, y >= line)
        lay(pen, x * 0, [IVORY[3]], y > line)
        lay(pen, x * 0, [STEEL[2]], y == line)
    for k in range(9):
        a = 150 + k * 11
        pen.line([(a, 78), (a + 4, 74)], STEEL[3])
    # 온갖 조각을 뿌리는 왕
    box = json.loads((SHEETS / "boss_finalking.json").read_text(encoding="utf-8"))
    small = halve(cell("boss_finalking.png", box["rows"][0]["cast"], 0, box["fw"], box["fh"]))
    kx, ky = (w - small.width) // 2 - 2, h - small.height - 1
    col.im.alpha_composite(small, (kx, ky))
    a = np.array(small)
    solid, line = a[:, :, 3] > 0, (a[:, :, :3] == rgba(INK)[:3]).all(2)
    lum = a[:, :, :3] @ np.array([0.3, 0.59, 0.11])
    gx, gy = mesh(small.width, small.height)
    lay(pen, x[:small.height, :small.width] * 0, [IVORY[3]], solid, kx, ky)
    # 짙은 빛깔은 빗금으로 눌러 둔다
    lay(pen, gx * 0, [STEEL[3]], solid & ~line & (lum < 110) & ((gx + gy) % 3 == 0), kx, ky)
    edge = solid & ~(np.roll(solid, 1, 0) & np.roll(solid, -1, 0) & np.roll(solid, 1, 1) & np.roll(solid, -1, 1))
    lay(pen, gx * 0, [STEEL[1]], solid & (line | edge), kx, ky)
    return col, pen


def shed(cv: Cv) -> None:
    """창고의 골함석 벽과 높은 창. 창으로 낮빛이 든다"""
    x, y = mesh(BW, BH)
    n = fbm(x, y, 40, 14, 9811, 3) - 0.5
    # 골의 그늘과 등의 빛. 얼룩의 폭을 줄여야 함석이 되고, 크게 두면 위장 무늬로 보인다
    rib = np.where(x % 10 < 1, -1.4, np.where(x % 10 < 2, 1.9, 0.0))
    # 창에서 비스듬히 내려오는 낮빛. 양쪽이 가운데를 향한다
    ray = np.zeros((BH, BW))
    for a, s in ((52, 1), (428, -1)):
        t = (y - 24) / 80
        ray += ((x - a) * s > -24 + t * 34) & ((x - a) * s < 24 + t * 50) & (y > 22)
    lamp_ = np.zeros((BH, BW))
    for a in LAMPS:
        lamp_ = np.maximum(lamp_, np.clip(1.25 - np.hypot(x - a, (y - 24) * 0.9) / 44, 0, 1))
    lev = 3.4 + n * 0.8 + rib * 0.8 + ray * 1.3 + lamp_ * 1.5 - np.clip((22 - y) / 10, 0, 1) * 1.6
    lay(cv, clean(np.clip(np.floor(lev), 0, 5), 1), SHED, y < 108)
    # 벽을 가로지르는 띠쇠
    for b in (56, 97):
        cv.rect(0, b, BW, 1, STEEL[2]).rect(0, b + 1, BW, 2, STEEL[0])
    for a in (28, 404):
        one = Cv(BW, BH)
        one.rect(a, 24, 48, 24, IRON[2]).rect(a + 2, 26, 44, 20, BLUE[4])
        gx, gy = mesh(BW, BH)
        lay(one, clean((fbm(gx, gy, 16, 6, 9812 + a, 2) > 0.52) + 0.0, 2), [STEEL[4], WHITE], (gx >= a + 2) & (gx < a + 46) & (gy >= 26) & (gy < 46))
        for k in (1, 2, 3):
            one.rect(a + 1 + k * 11, 26, 2, 20, IRON[2])
        one.rect(a + 2, 35, 44, 2, IRON[2]).rect(a, 24, 48, 1, IRON[4]).rect(a - 1, 47, 50, 2, IRON[4])
        over(cv, one)


def rigging(cv: Cv) -> None:
    """천장의 트러스와 매달린 조명"""
    cv.rect(0, 0, BW, 13, INK)
    for a in range(0, BW + 20, 20):
        cv.line([(a - 10, 11), (a, 3)], STEEL[1], 2).line([(a, 3), (a + 10, 11)], STEEL[0], 2)
    cv.rect(0, 2, BW, 2, STEEL[1]).rect(0, 2, BW, 1, STEEL[2]).rect(0, 11, BW, 2, STEEL[1]).rect(0, 11, BW, 1, STEEL[3]).rect(0, 13, BW, 1, INK)
    for a in LAMPS:
        spotlight(cv, a, 20, 1 if a < 240 else -1)


def hang(cv: Cv) -> None:
    """가운데의 하늘 막. 왼쪽은 칠했고 오른쪽은 밑그림이며 오른쪽 아래 귀가 떨어져 뒤의 뼈대가 보인다"""
    col, pen = mural()
    w, h = col.w, col.h
    x, y = mesh(w, h)
    # 붓이 지나간 만큼만 칠해졌다. 붓질마다 끝나는 자리가 다르다
    stroke = rng(9821).random(64)[(np.floor(y / 7) % 64).astype(int)]
    end = 137 + (stroke - 0.5) * 15 - (y - 40) * 0.16 + (fbm(x, y, 5, 1.6, 9822, 2) - 0.5) * 7
    done = x < end
    one = pen.copy()
    arr, top = np.array(one.im), np.array(col.im)
    arr[done] = top[done]
    one = Cv(w, h).paste(Image.fromarray(arr, "RGBA"), 0, 0)
    # 떨어져 말린 귀
    gone = (x - (w - 40)) + (y - (h - 34)) * 1.15 > 40
    curl = ~gone & ((x - (w - 40)) + (y - (h - 34)) * 1.15 > 30)
    lay(one, np.clip(np.floor(((x - (w - 40)) + (y - (h - 34)) * 1.15 - 30) / 3.4), 0, 2), [IVORY[1], IVORY[2], WHITE], curl)
    one = cut(one, gone)
    big = Cv(BW, BH)
    # 막 뒤의 나무 뼈대
    for a, b, s in (((X0 - 5, 104), (X0 - 5, 10), 1), ((X1 + 4, 104), (X1 + 4, 10), 2), ((X1 - 46, 104), (X1 + 4, 62), 3), ((X1 - 40, 92), (X1 + 6, 92), 4)):
        t = Cv(BW, BH)
        timber(t, a, b, 3, PINE, 9830 + s, 0.4, grain=0.7)
        over(big, t)
    cloth = Cv(BW, BH)
    cloth.paste(one, X0, Y0)
    over(big, cloth)
    # 윗대와 집게
    t = Cv(BW, BH)
    timber(t, (X0 - 10, 16), (X1 + 10, 16), 2.4, PINE, 9836, 0.5, grain=0.6)
    over(big, t)
    for a in range(X0 + 8, X1, 29):
        big.rect(a, 14, 4, 6, INK).rect(a + 1, 15, 2, 4, STEEL[3])
    over(cv, big)
    for a, b in (((X1 - 10, 19), (X1 + 4, 24)), ((X1 - 54, 95), (X1 - 44, 88))):
        t = Cv(BW, BH)
        strip(t, a, b, 2.4, (PAPER[2], PAPER[3], IVORY[3]))
        over(cv, t, PAPER[0])


def moon(cv: Cv) -> None:
    """줄에 매단 종이 달과 별. 달의 옆얼굴이 졸고 있다"""
    x, y = mesh(BW, BH)
    cx, cy = 150, 42
    one = Cv(BW, BH)
    m = (np.hypot(x - cx, y - cy) < 17) & (np.hypot(x - cx - 9, y - cy + 3) > 13.5)
    for a in (141, 152):
        cv.line([(a, 12), (a, int(m[:, a].argmax()))], INK)
    lay(one, np.clip(np.floor(2.6 - (x - cx + 14) / 12 - (y - cy) / 16), 0, 2), [BRASS[2], BRASS[3], FIRE[4]], m)
    over(cv, one)
    cv.dots([(139, 41), (140, 42), (141, 41)], INK).dots([(142, 47), (143, 48)], INK).rect(138, 45, 2, 1, ROSE[2])
    for a, b, r, k in ((108, 40, 6, 0), (182, 26, 5, 1), (372, 36, 6, 2), (92, 60, 4, 1), (390, 58, 4, 0)):
        cv.line([(a, 11), (a, b)], INK if 116 < a < 364 else STEEL[3])
        one = Cv(BW, BH)
        star(one, a, b, r, (0.15, -0.2, 0.0)[k], [(BRASS[2], BRASS[3], FIRE[4]), (IVORY[2], IVORY[3], WHITE), (BRASS[2], BRASS[3], FIRE[4])][k])
        over(cv, one)


def panel(cv: Cv, name: str, px: int, foot: int, w: int, lean: float) -> None:
    """앞 사냥터의 배경을 작게 그린 판. 벽에 기대어 위쪽이 lean만큼 밀렸다"""
    h = w // 2
    pic = nearest(Image.open(OUT / f"bg_{name}.png").convert("RGB").resize((w, h), Image.Resampling.BOX))
    one = Cv(w + 6, h + 6)
    one.rect(0, 0, w + 6, h + 6, PINE[3]).rect(0, 0, w + 6, 1, PINE[5]).rect(0, 0, 1, h + 6, PINE[5]).rect(0, h + 5, w + 6, 1, PINE[1]).rect(w + 5, 0, 1, h + 6, PINE[1]).rect(2, 2, w + 2, h + 2, INK)
    one.paste(pic, 3, 3)
    big = Cv(BW, BH)
    for j in range(one.h):
        paste_in(big, Cv(one.w, 1).paste(one.im.crop((0, j, one.w, j + 1)), 0, 0), px + round((1 - j / one.h) * lean), foot - one.h + j)
    over(cv, big)


def ground(cv: Cv) -> None:
    """남빛 모눈 판을 깐 바닥. 가운데로 조명이 떨어지고 끝으로 갈수록 어둡다"""
    x, _ = mesh(BW, BH)
    u, v, y = ground_uv()
    n = fbm(u, v, 34, 7, 9851, 3) - 0.5
    away = np.clip(np.hypot((x - 240) / 262, (y - 166) / 96) - 0.62, 0, 1)
    lit = np.clip(1.25 - np.hypot((x - 240) / 190, (y - 104) / 42), 0, 1)
    # 책상의 화면 빛
    lit = np.maximum(lit, np.clip(1 - np.hypot((x - 446) / 64, (y - 142) / 16), 0, 1) * 1.2)
    lev = 2.9 + n * 0.8 - away * 2.1 + lit * 2.4
    # 높은 창으로 든 낮빛. 창살의 그늘까지 바닥에 눕는다
    edge = (fbm(x, y, 7, 3, 9852, 2) - 0.5) * 0.10
    for a, s in ((56, 1), (424, -1)):
        t = (y - 150) / 46
        q = ((x - a) * s - t * 40) / (34 + t * 12) * 2 + 2 + edge
        r = t * 2 + edge
        pane = (q > 0) & (q < 4) & (r > 0) & (r < 2) & (q % 1 > 0.09) & (r % 1 > 0.10)
        lev = np.where(pane, np.maximum(lev, 4), lev)
    lev = np.where(y < 107, lev - 1, lev)
    lev = clean(np.clip(np.floor(lev), 0, 4), 3).astype(int)
    lay(cv, lev, MAT, y >= HORIZON + 6)
    # 닳아 빛바랜 자리. 싸우는 땅의 가운데에는 거의 두지 않는다
    calm = np.clip(1.25 - ((x - 240) / 190) ** 2 - ((y - 172) / 66) ** 2, 0, 1)
    lay(cv, x * 0, [NIGHT[3]], (clean((fbm(u, v, 12, 2.6, 9853, 3) > 0.66 + calm * 0.13) + 0.0, 3) > 0) & (lev >= 2) & (lev < 4) & (y > 110))
    # 모눈. 가까운 곳은 한 점, 먼 곳은 성기게
    per_v, per_u = (y - 52) ** 2 / 9000, (y - 52) / 100
    cu, cw = 26.0, 9.0
    fu, fv = (u + 13) % cu, v % cw
    slope = np.maximum(1.0, np.abs(x - 240) / np.maximum(y - 52, 1))
    across, along = (fv * per_v < 1.0) & (y > 112), (fu * per_u < slope) & (y > 108)
    rule = [BLUE[1], NIGHT[2], NIGHT[3], NIGHT[3], NIGHT[4]]
    lay(cv, lev, rule, (across | along) & (y >= HORIZON + 6))
    lay(cv, lev, [BLUE[1], BLUE[2], BLUE[3], BLUE[3], BLUE[4]], across & along & (y > 116))
    # 바닥에 그어 둔 설계도. 무대가 돌아갈 동그라미 둘과 중심선, 폭을 잰 줄. 바탕보다 한 단계만 밝다
    cx, cy = 240, 178
    one = np.zeros((BH, BW), bool)
    for rx, ry, on in ((132, 43, 1.0), (62, 20, 0.6)):
        for k in range(1600):
            t = k / 1600
            if (t * (48 if on < 1 else 1)) % 1 < on:
                one[round(cy + math.sin(t * 2 * math.pi) * ry), round(cx + math.cos(t * 2 * math.pi) * rx)] = True
    for k in range(24):
        t = k / 24 * 2 * math.pi
        for q in np.linspace(1.0, 1.05 if k % 4 else 1.09, 6):
            one[round(cy + math.sin(t) * 43 * q), round(cx + math.cos(t) * 132 * q)] = True
    for a in range(-150, 151):
        one[cy, cx + a] |= (a % 14 < 9) or (a % 14 == 11)
    one[230, cx - 132:cx + 133] = True
    for s in (-1, 1):
        for k in range(5):
            one[230 - k // 2:231 + k // 2, cx + s * (132 - k)] = True
        one[226:235, cx + s * 133] = True
    lay(cv, lev, [BLUE[2], BLUE[3], BLUE[3], BLUE[3], BLUE[4]], one)


def mark(cv: Cv, px: int, py: int, s: float) -> None:
    """설 자리를 짚어 둔 엑스 표 테이프. 바닥에 누워 납작하다"""
    a, b = 11 * s, 4.4 * s
    for p, q in (((-a, b), (a, -b)), ((-a, -b), (a, b))):
        one = Cv(BW, BH)
        strip(one, (px + p[0], py + p[1]), (px + q[0], py + q[1]), 1.4 * s, (BRASS[2], BRASS[3], FIRE[4]))
        over(cv, one, BLUE[1])


def bg(ps: dict[str, Cv]) -> Cv:
    cv = Cv(BW, BH)
    cv.rect(0, 0, BW, BH, INK)
    shed(cv)
    ground(cv)
    rigging(cv)
    # 벽에 기댄 판들
    for name, px, foot, w, lean in (("reedbed", 62, 100, 44, -3), ("beehill", 4, 101, 48, 4), ("lanternyard", 36, 110, 52, -4), ("field", -14, 114, 52, 3),
                                    ("silkhouse", 372, 101, 46, 4), ("frogpond", 392, 110, 50, -3)):
        panel(cv, name, px, foot, w, lean)
    hang(cv)
    moon(cv)
    # 밑그림 쪽에 기대 놓은 긴 사다리와 물감통
    for a, b in (((306, 108), (318, 30)), ((324, 108), (331, 30))):
        one = Cv(BW, BH)
        timber(one, a, b, 1.7, PINE, 9860 + a[0], 0.2, grain=0.6)
        over(cv, one)
    for k in range(9):
        b = 102 - k * 8
        t = (108 - b) / 78
        one = Cv(BW, BH)
        one.rect(round(306 + 12 * t), b, round(18 - 5 * t), 2, PINE[4]).rect(round(306 + 12 * t), b + 1, round(18 - 5 * t), 1, PINE[2])
        over(cv, one)
    for a, c in ((286, (BLUE[4], BLUE[3])), (296, (RED[2], RED[1])), (276, (BRASS[3], BRASS[2]))):
        one = Cv(BW, BH)
        one.rect(a, 101, 8, 8, STEEL[3]).rect(a, 101, 1, 8, STEEL[4]).rect(a + 6, 101, 2, 8, STEEL[1]).rect(a, 101, 8, 2, c[0]).rect(a + 1, 103, 2, 3, c[0]).px(a + 5, 103, c[1])
        over(cv, one)
    for px, py, s in ((240, 117, 0.8), (64, 224, 1.5)):
        mark(cv, px, py, s)
    # 책상에서 무대 앞을 지나 경광등까지 늘어진 전선
    line = smooth([(436, 136, 0), (404, 128, 0), (380, 117, 0), (340, 114, 0), (322, 118, 0), (296, 112, 0), (262, 110, 0), (200, 111, 0), (150, 115, 0), (122, 122, 0), (96, 142, 0)], 40)
    for a, b, _ in line:
        cv.rect(round(a), round(b), 2, 2, NIGHT[1])
    for a, b, _ in line:
        cv.px(round(a), round(b), STEEL[2] if round(a) % 7 < 3 else STEEL[1])

    def near(n: str, px: int, foot: int) -> None:
        one = ps[f"{ID}_{n}"]
        cv.oval(px + 1, foot - 4, one.w - 2, 7, BLUE[0])
        paste_in(cv, one, px, foot - one.h + 1)
    near("desk1", 426, 142)
    near("beacon0", 78, 146)
    near("target", 16, 172)
    near("cables", 418, 176)
    near("boxes", -5, 236)
    near("cot", 420, 235)
    return cv


# ---------------------------------------------------------------- 예시 화면과 검사

PLAN = ["####################", "####################", "####################", "####################", "####............####", "###..............###", "###..............###", "#.................##",
        "#......####.......##", "#......####.......##", "#.................##", "##...............###", "###......##.....####", "####################", "####################"]


def mobs() -> list[Image.Image]:
    return [cell(f"mobs_{ID}.png", 0, k % 4, 48, 48) for k in range(6)]


def king(col: int = 0) -> tuple[Image.Image, int, int]:
    d = json.loads((SHEETS / "boss_finalking.json").read_text(encoding="utf-8"))
    return cell("boss_finalking.png", col, 0, d["fw"], d["fh"]), d["ox"], d["oy"]


def demo(ts: dict[str, Cv], ps: dict[str, Cv]) -> Cv:
    ch, cw = len(PLAN), len(PLAN[0])
    cv = Cv(cw * T, ch * T)
    r = rng(9900)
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
    put = [(ps[f"{ID}_{n}"].im, i, j, None) for n, i, j in (
        ("seat", 13, 5), ("boxes", 4, 3), ("desk0", 8, 3), ("target", 5, 5), ("ladder", 2, 6), ("beacon0", 10, 3), ("beacon1", 17, 7), ("cot", 15, 9),
        ("boxes", 14, 10), ("cables", 12, 9), ("desk1", 3, 9), ("beacon1", 6, 9), ("cables", 8, 9), ("target", 11, 8))]
    put += [(gate().im, 6, 2, None), (coffer(False).im, 1, 8, None)]
    put += [(cell("heroes_field.png", 0, k * 3, 48, 48), i, j, (24, 45)) for k, (i, j) in enumerate(((9, 4), (9, 5), (4, 7), (8, 8)))]
    put += [(im, i, j, (24, 45)) for im, (i, j) in zip(mobs(), ((5, 7), (6, 4), (7, 5), (12, 10), (16, 8), (13, 8)))]
    im, ox, oy = king()
    put.append((im, 13, 6, (ox, oy)))
    for im, i, j, o in sorted(put, key=lambda q: q[2]):
        # 높은 무대가 잘리지 않게 위에 벽 두 줄을 더 깔았다
        px, py = round(i * T) + 12, (j + 2) * T + 21
        if o:
            shade_oval(cv, px, py, 56 if im.width > 48 else 18, 12 if im.width > 48 else 6)
        ox, oy = o or (im.width // 2, im.height - 1)
        paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - ox, py - oy)
    return cv


def battle(back: Cv, lord: bool) -> Cv:
    cv = back.copy()
    who = [(cell("heroes_battle.png", 0, k, 64, 64), px, py, 32, 61) for k, (px, py) in enumerate(((190, 150), (198, 212), (128, 134), (136, 194)))]
    if lord:
        im, ox, oy = king()
        who.append((im, 318, 196, ox, oy))
    else:
        ms = mobs()
        who += [(ms[k], px, py, 24, 45) for k, (px, py) in enumerate(((280, 150), (272, 212), (336, 136), (332, 178), (376, 220), (384, 160)))]
    for im, px, py, ox, oy in sorted(who, key=lambda q: q[2]):
        shade_oval(cv, px, py, 60 if im.width > 64 else 26, 14 if im.width > 64 else 8)
        paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - ox, py - oy)
    return cv


def spread(ts: dict[str, Cv]) -> Cv:
    """바닥, 벽 윗면, 벽 앞면을 넓게 깔아 되풀이되는 무늬가 보이는지 본다"""
    cv, r = Cv(20 * T, 8 * T), rng(9950)
    for j in range(8):
        for i in range(20):
            name = f"floor{r.integers(6)}" if i < 10 else f"top{r.integers(2)}" if j < 6 else f"{('face', 'base')[j - 6]}{r.integers(3)}"
            cv.paste(ts[f"{ID}_{name}"], i * T, j * T)
    return cv


def wide(back: Cv) -> Cv:
    """넓은 화면. 게임처럼 좌우로 뒤집어 양옆에 이어 붙인다"""
    cv = Cv(BW + 240, BH)
    side = back.flip().im
    cv.im.paste(side.crop((BW - 120, 0, BW, BH)), (0, 0))
    cv.im.paste(back.im, (120, 0))
    cv.im.paste(side.crop((0, 0, 120, BH)), (BW + 120, 0))
    return cv


def gather(out: Path, names: list[str]) -> None:
    """미리보기를 두 줄로 모아 한 장(all.png)에 담는다"""
    ims = [Image.open(out / f"{n}.png") for n in names]
    cols = [ims[0::2], ims[1::2]]
    big = Image.new("RGB", (sum(max(i.width for i in c) + 12 for c in cols), max(sum(i.height + 12 for i in c) for c in cols)), rgba(STEEL[0])[:3])
    x = 0
    for c in cols:
        y = 0
        for im in c:
            big.paste(im, (x, y))
            y += im.height + 12
        x += max(i.width for i in c) + 12
    big.save(out / "all.png")


SIZES = {"target": (34, 50), "boxes": (46, 44), "desk0": (54, 44), "desk1": (54, 44), "beacon0": (18, 38), "beacon1": (18, 38), "cables": (46, 28), "ladder": (34, 54), "cot": (56, 34), "seat": SEAT}


def main() -> None:
    ts, ps = tiles(), props()
    back = bg(ps)
    tim, tpos = atlas(ts, width=264, pad=1)
    pim, ppos = atlas(ps, width=160, pad=1)
    if len(sys.argv) > 1:
        out = Path(sys.argv[1])
        preview(tim, out / "tiles.png", 5, bg="#ffffff")
        preview(pim, out / "props.png", 6, bg=ROCK[3])
        preview(back.im, out / "bg.png", 3)
        preview(battle(back, False).im, out / "battle.png", 3)
        preview(battle(back, True).im, out / "battle_king.png", 3)
        preview(demo(ts, ps).im, out / "map.png", 3)
        preview(spread(ts).im, out / "spread.png", 3)
        preview(wide(back).im, out / "wide.png", 2)
        gather(out, ["map", "battle", "bg", "battle_king", "props", "tiles", "spread", "wide"])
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
