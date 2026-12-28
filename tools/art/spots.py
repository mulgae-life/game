"""길에서 만나는 작은 자리(옹달샘, 쪽지, 돌탑)와 아기 불가살이를 그린다.

실행: python3 tools/art/spots.py [미리보기 폴더]
- 출력: public/assets/의 props_spots(png, json)와 mini.png, mob_mini.png(48x48 다섯 칸)
- mini 칸: 서기, 숨쉬기, 걷기1, 걷기2, 기뻐하기. 왼쪽을 보고 발바닥 외곽선은 y=44
- mob_mini 칸: 길동무로 싸울 때의 서기, 숨쉬기, 달려들기, 물기, 움찔하기. 다른 몹의 칸과 차례가 같다
- 미리보기 폴더를 주면 바닥색마다 올린 확대 그림을 그곳에 저장
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Sequence

import numpy as np
from PIL import Image

from mob_kit import Art, Pt
from pix import INK, PAL, Cv, atlas, preview, save, sheet
from world import alpha, check, clipped, ink, lay, mesh, stone

STEEL, IVORY, DIRT, PAPER = PAL["steel"], PAL["ivory"], PAL["dirt"], PAL["paper"]
WATER, TEAL, BRASS, RED = PAL["water"], PAL["teal"], PAL["brass"], PAL["red"]
BLUE, HAIR, ROSE, HEAL = PAL["blue"], PAL["hair"], PAL["rose"], PAL["heal"]
WHITE = "#ffffff"

STONE_S = [STEEL[0], STEEL[1], IVORY[0], STEEL[2], IVORY[1], IVORY[2]]


# ---------------------------------------------------------------- 소품

def pile(cv: Cv, stones: Sequence[tuple[float, float, float, float]], seed: int, flat: float = 0.85) -> None:
    """돌을 뒤에서 앞으로 얹는다. 겹치는 자리는 먹선으로 가른다"""
    for i, (cx, cy, rx, ry) in enumerate(stones):
        one = Cv(cv.w, cv.h)
        stone(one, cx, cy, rx, ry, seed + i, STONE_S, facet=5, bias=0.3, flat=flat)
        lay(cv, np.zeros((cv.h, cv.w)), [INK], alpha(one.copy().outline()) & alpha(cv))
        cv.paste(one, 0, 0)


GOURD = [
    "..kkkkkk......",
    ".kllmmmdkk....",
    "klddddddmlkkk.",
    "klmddddmmmllmk",
    "kmllmmmmdkkkk.",
    ".kmmmmddk.....",
    "..kkkkkk......",
]

# 반짝임 자리. 장마다 하나는 크게 피고 하나는 작게 남는다
GLINTS = [(11, 14), (29, 14), (26, 20)]


def spring(i: int) -> Cv:
    """돌로 두른 옹달샘. 물결이 세 장에 걸쳐 한 겹만큼 퍼져 첫 장으로 이어진다"""
    cv = Cv(40, 32)
    pile(cv, [(13, 7.5, 5, 3.6), (27, 7.5, 5, 3.6), (20, 6.5, 5, 3.8), (6.5, 11, 4.6, 4), (33.5, 11, 4.6, 4)], 2100)
    x, y = mesh(40, 32)
    d = np.hypot((x - 19.5) / 14.5, (y - 16) / 8.5)
    pool = d < 1
    lay(cv, np.zeros((32, 40)), [INK], (np.hypot((x - 19.5) / 15.6, (y - 16) / 9.6) < 1))
    lay(cv, 1 + (d < 0.86) * 1.0 + (np.hypot((x - 18) / 9, (y - 17.5) / 4.6) < 1), [WATER[0], WATER[1], WATER[2], WATER[2]], pool)
    # 표주박 둘레로 퍼지는 물결
    r = np.hypot((x - 19) / 1.7, y - 16.5)
    ring = (np.abs((r - 4.8 - i) % 3) < 0.9) & (r > 4.6) & (d < 0.92)
    lay(cv, (r < 7.7) * 1.0, [WATER[1], WATER[3]], ring & ((x + y * 2 + i * 3) % 11 > 2))
    lay(cv, x * 0, [WATER[0]], pool & (y < 10))
    cv.grid(13, 13, GOURD, {"k": DIRT[0], "l": PAPER[3], "m": PAPER[1], "d": DIRT[2]})
    for k, (gx, gy) in enumerate(GLINTS):
        if k == i:
            cv.dots([(gx - 1, gy), (gx + 1, gy), (gx, gy - 1), (gx, gy + 1)], WATER[4]).px(gx, gy, WHITE)
        elif k == (i + 2) % 3:
            cv.px(gx, gy, WATER[4])
    pile(cv, [(4.5, 17.5, 4.2, 4.6), (35.5, 17.5, 4.2, 4.6), (8, 23.5, 5.4, 4.8), (32, 23.5, 5.4, 4.8), (15.5, 26.5, 5.6, 4.6), (25, 26.5, 6, 4.6)], 2120)
    # 돌 틈의 이끼와 풀잎
    cv.dots([(11, 22), (12, 22), (12, 23), (28, 23), (29, 22), (4, 13), (5, 13), (34, 13)], TEAL[1])
    cv.dots([(11, 21), (29, 21), (4, 12)], TEAL[2])
    return ink(cv)


def note(i: int) -> Cv:
    """병풍처럼 세 번 접힌 한지 쪽지. 접힌 면마다 밝기가 달라 어느 바닥에서도 종이로 읽힌다"""
    cv = Cv(20, 18)
    cv.poly([(1, 7), (6, 5), (7, 14), (2, 16)], IVORY[3])
    cv.poly([(6, 5), (11, 7), (12, 16), (7, 14)], PAPER[2])
    cv.poly([(11, 7), (16, 6), (17, 15), (12, 16)], IVORY[3])
    cv.line([(6, 5), (7, 14)], PAPER[3]).line([(11, 7), (12, 16)], PAPER[0])
    cv.line([(2, 16), (7, 14)], IVORY[2]).line([(13, 16), (17, 15)], IVORY[2])
    # 붓글씨 석 줄과 붉은 도장
    cv.dots([(4, 8), (4, 9), (4, 11), (5, 12), (9, 8), (9, 9), (9, 11), (10, 12), (10, 13), (13, 9), (13, 10), (14, 12)], HAIR[1])
    cv.rect(15, 10, 2, 2, RED[2])
    ink(cv)
    if i == 0:
        cv.dots([(16, 1), (16, 2), (16, 4), (16, 5), (14, 3), (15, 3), (17, 3), (18, 3)], BRASS[3]).px(16, 3, WHITE)
    else:
        cv.dots([(16, 2), (16, 4), (15, 3), (17, 3)], BRASS[3]).px(16, 3, WHITE)
    return cv


CAIRN = [(6.5, 38.5, 6, 4.8), (23, 38.5, 6.4, 4.8), (14.5, 39, 6.6, 4.6), (9.5, 31.5, 6.6, 4.4), (20, 31.5, 6.6, 4.4),
         (14.5, 25.2, 8.6, 4.2), (14, 19.2, 7, 3.8), (15, 13.6, 6, 3.4)]


def cairn(done: bool) -> Cv:
    """소원 돌탑. 다 쌓은 탑은 6px 높고, 아래 38줄의 돌은 두 장이 같다"""
    cv = Cv(30, 44)
    pile(cv, CAIRN, 2200)
    cv.dots([(4, 35), (5, 35), (5, 36), (24, 35), (25, 35), (8, 28), (9, 28)], TEAL[1]).dots([(4, 34), (25, 34), (8, 27)], TEAL[2])
    if done:
        pile(cv, [(14, 6.8, 5, 4)], 2233)
        cloth(cv)
        return ink(cv)
    low = Cv(30, 38)
    low.paste(cv.im.crop((0, 6, 30, 44)), 0, 0)
    return ink(low)


# 오색 천. 소문자는 밝은 쪽, 대문자는 접힌 그늘
CLOTH = [
    "........bb.",
    ".....bbbbB.",
    "...bbbBB...",
    "..bbB......",
    "rrrrr..rrrr",
    "rrrrrrrrrR.",
    "rryRRRRR...",
    ".gyyyy.....",
    ".gwwyyyyy..",
    ".ggwwYyyyyy",
    ".Gg.www..YY",
    ".Gg..wwww..",
    "..gg..Wwww.",
    "..Ggg...WW.",
    "...Gg......",
    "...gg......",
    "..gg.......",
]
CLOTH_C = {"b": BLUE[3], "B": BLUE[2], "r": RED[2], "R": RED[1], "y": BRASS[3], "Y": BRASS[2], "w": IVORY[3], "W": IVORY[2], "g": HEAL[2], "G": HEAL[1]}


def cloth(cv: Cv) -> None:
    """맨 위 돌 밑동에 매어 오른쪽으로 날리는 오색 천"""
    one = Cv(cv.w, cv.h).line([(9, 9), (12, 11), (18, 11)], RED[2]).grid(18, 6, CLOTH, CLOTH_C)
    lay(cv, np.zeros((cv.h, cv.w)), [INK], alpha(one.copy().outline()) & alpha(cv))
    cv.paste(one, 0, 0)


def props() -> dict[str, Cv]:
    return {f"spring{i}": spring(i) for i in range(3)} | {f"note{i}": note(i) for i in range(2)} | {"cairn0": cairn(False), "cairn1": cairn(True)}


# ---------------------------------------------------------------- 아기 불가살이

IRON = [STEEL[0], STEEL[1], STEEL[2], STEEL[3]]
IRON_FAR = [STEEL[0], STEEL[0], STEEL[1]]
SOLE = 43  # 발바닥 마지막 줄. 외곽선은 44
FUR = [DIRT[1], DIRT[2], DIRT[3], DIRT[4]]
FUR_FAR = [DIRT[0], DIRT[1], DIRT[2]]


def leg(a: Art, x: float, y: float, fx: float, fy: float, far: bool = False) -> None:
    """범 무늬 짧은 다리. (x, y)는 어깨, (fx, fy)는 발 가운데. 발바닥은 땅에 맞춰 편평하다"""
    ramp = FUR_FAR if far else FUR
    m = a.limb([(x, y), (fx + 0.5, fy - 1), (fx - 0.5, fy)], [3.4, 2.9, 2.9], ramp, sep=INK, clip=a.yy <= SOLE)
    for t in (0.1, 0.65):
        mx, my = x + (fx - x) * t, y + (fy - y) * t
        a.line([(mx, my), (mx + 3, my - 1)], HAIR[0] if far else DIRT[0], clip=m)
    if not far:
        claws = [(fx - 3, fy - 1), (fx - 3, fy + 1), (fx - 1, fy + 2)] if fy < 39 else [(fx - 3, fy + 2), (fx - 1, fy + 2), (fx + 1, fy + 2)]
        a.px(claws, IVORY[3])


EYE = ([".kkk.", "kwwkk", "kwwkk", "kkkkk", "kbbbk", ".kkk."], [".kk.", "kwkk", "kwkk", "kkkk", "kbbk", ".kk."])


def jaws(a: Art, x: float, y: float) -> None:
    """쇠를 깨물려고 크게 벌린 입"""
    a.grid(x - 8, y + 2, [".kkkkkkk.", "kiirriirk", "krrrrrrrk", "krpppprrk", ".kipppik.", "..kkkkk.."], {"k": INK, "r": RED[0], "p": ROSE[2], "i": IVORY[3]})


def head(a: Art, x: float, y: float, trunk: Sequence[Pt], mood: str = "calm") -> None:
    """x, y는 머리통 중심. trunk는 중심에서 잰 코의 마디"""
    happy = mood == "happy"
    a.ell(x - 5, y - 6.5, 3.2, 3.2, IRON_FAR)
    for dx, h in ((0, 2), (3, 1)):
        a.poly([(x + dx - 2, y - 6), (x + dx + 1, y - 7 - h), (x + dx + 2, y - 6)], STEEL[2])
    a.ell(x, y, 9.4, 8.4, IRON, sep=INK, bias=0.24)
    a.ell(x + 8, y - 5.4, 4.2, 4.2, IRON, sep=INK, full=True, bias=0.1)
    a.ell(x + 8, y - 5, 2.4, 2.4, [ROSE[0], ROSE[1]])
    if happy:
        a.grid(x - 5, y + 3, ["kkkkkkk", "krrrrrk", ".krppk.", "..kkk.."], {"k": INK, "r": RED[1], "p": ROSE[2]})
    if mood == "bite":
        jaws(a, x, y)
    a.limb([(x + p, y + q) for p, q in trunk], [2.7, 2.5, 2.2, 1.9, 1.6], IRON, sep=STEEL[0], bias=0.14, full=True)
    if mood == "ouch":
        a.grid(x, y - 2, ["kk..k", "..kk.", "kk..k"], {"k": INK})
        a.grid(x - 7, y - 2, ["k.kk", ".k..", "k.kk"], {"k": INK})
    elif happy:
        a.grid(x, y - 2, [".kkk.", "kk.kk", "k...k"], {"k": INK})
        a.grid(x - 7, y - 2, [".kk.", "kkkk", "k..k"], {"k": INK})
    else:
        for rows, dx in zip(EYE, (0, -7)):
            a.grid(x + dx, y - 2 - (mood == "bite"), rows, {"k": INK, "w": WHITE, "b": BRASS[1]})
        # 갓 난 엄니
        if mood == "calm":
            a.px([(x - 1, y + 5), (x - 1, y + 6)], IVORY[3])
    a.px([(x + 4, y + 4), (x + 5, y + 4), (x + 6, y + 4)], ROSE[2])


HANG = [(-3.5, 1), (-6, 5), (-7.5, 9), (-10, 11), (-12, 9)]
SWAY = [(-3.5, 1), (-6, 5), (-7, 9), (-9, 12), (-11.5, 11.5)]
LIFT = [(-7, 1), (-10, 2.5), (-13, 0.5), (-13.5, -3.5), (-11.5, -6)]
RAISED = [(-6, -1), (-9.5, -2), (-12, -5), (-11.5, -9), (-9, -11)]


def scales(a: Art, m: np.ndarray, x: float, y: float) -> None:
    """몸통의 쇠 비늘. 작은 활꼴을 어긋나게 놓는다"""
    for j in range(3):
        for i in range(4):
            sx, sy = round(x + i * 4 + (j % 2) * 2), round(y + j * 3)
            a.px([p for p in ((sx, sy), (sx + 1, sy + 1), (sx + 2, sy + 1), (sx + 3, sy)) if m[p[1], p[0]]], STEEL[0 if j else 1])
            a.px([p for p in ((sx + 1, sy), (sx + 2, sy)) if m[p[1], p[0]]], STEEL[3 if j < 2 else 2])


def bell(a: Art, x: int, y: int) -> None:
    """목의 방울. 어미 몸에 남아 있던 것과 같다"""
    a.grid(x, y, [".rr.", "kbbk", "bybb", "bkkb", ".bb."], {"r": RED[2], "k": INK, "b": BRASS[2], "y": BRASS[3]})


def lunge() -> Art:
    """몸을 앞으로 던지며 문다"""
    a = Art(48, 48)
    a.limb([(38, 31), (43, 28), (45, 23)], [1.5, 1.2, 1], IRON[:3])
    a.ell(45, 21, 1.8, 2.6, IRON)
    leg(a, 18, 36, 12, 40, far=True)
    leg(a, 34, 38, 38, 41, far=True)
    for dx, h in ((28, 3), (32, 3), (36, 2)):
        a.poly([(dx - 2, 28), (dx + 2, 24 - h), (dx + 2, 29)], STEEL[2])
    m = a.ell(29.5, 32, 9.6, 7.2, IRON, bias=0.05)
    scales(a, m, 25, 28)
    leg(a, 24, 37, 18, 41)
    leg(a, 36, 36, 41, 41)
    head(a, 16, 25, RAISED, "bite")
    bell(a, 20, 34)
    return a.outline()


def flinch() -> Art:
    """고개를 젖히고 눈을 질끈 감는다"""
    a = Art(48, 48)
    a.limb([(36, 33), (41, 34), (44, 38)], [1.5, 1.2, 1], IRON[:3])
    a.ell(44, 40, 1.8, 2.4, IRON)
    leg(a, 20, 38, 16, 41, far=True)
    leg(a, 32, 38, 31, 41, far=True)
    for dx, h in ((29, 2), (33, 1), (37, 1)):
        a.poly([(dx - 2, 30), (dx + 2, 27 - h), (dx + 2, 31)], STEEL[2])
    m = a.ell(30, 34, 9, 7.4, IRON, bias=0.05)
    scales(a, m, 26, 30)
    leg(a, 25, 38, 22, 41)
    leg(a, 36, 38, 37, 41)
    head(a, 21, 25, SWAY, "ouch")
    bell(a, 22, 33)
    return a.outline()


def baby(f: int) -> Art:
    a = Art(48, 48)
    if f == 4:
        a.limb([(35, 39), (40, 38), (42, 33)], [1.5, 1.2, 1.2], IRON[:3])
        a.ell(42.5, 30, 2, 2.8, IRON)
        leg(a, 22, 36, 11, 32.5, far=True)
        m = a.limb([(27, 29), (30, 36)], [7, 7.6], IRON, bias=0.05, clip=a.yy <= SOLE)
        scales(a, m, 25, 32)
        leg(a, 33, 39, 29, 41)
        head(a, 21, 25, LIFT, "happy")
        leg(a, 27, 38, 17, 35)
        bell(a, 24, 33)
    else:
        b = 1 if f == 1 else 0
        step = {2: 1, 3: -1}.get(f, 0)
        w = 1 if f in (1, 3) else 0
        a.limb([(36, 32 + b), (41, 31 + b), (43, 27 + w)], [1.5, 1.2, 1], IRON[:3])
        a.ell(43 + w, 25 + w, 1.8, 2.6, IRON)
        leg(a, 19, 38, 17 + step * 2.5, 41 - (step < 0), far=True)
        leg(a, 31, 38, 29 - step * 2.5, 41 - (step > 0), far=True)
        for dx, h in ((28, 3), (32, 2), (36, 1)):
            a.poly([(dx - 2, 29 + b), (dx + 2, 26 - h + b), (dx + 2, 30 + b)], STEEL[2])
        m = a.ell(29.5, 33 + b, 9, 7.6, IRON, bias=0.05)
        scales(a, m, 25, 29 + b)
        leg(a, 24, 38, 23 - step * 2.5, 41 - (step > 0))
        leg(a, 35, 37, 35 + step * 2.5, 41 - (step < 0))
        head(a, 18, 25 + b, SWAY if w else HANG)
        bell(a, 19, 33 + b)
    return a.outline()


def mini() -> Image.Image:
    return sheet([[baby(f).cv for f in range(5)]], 48, 48)


def fighter() -> Image.Image:
    return sheet([[a.cv for a in (baby(0), baby(1), baby(2), lunge(), flinch())]], 48, 48)


FLOORS = {"dark": "#181010", "grass": "#6c8c3c", "gray": "#9c968c"}


def main() -> None:
    ps, mim, war = props(), mini(), fighter()
    for n, c in ps.items():
        ys = np.nonzero(alpha(c).any(1))[0]
        if len(ys) == 0 or c.h - 1 - ys[-1] > 2:
            raise ValueError(f"소품 {n}: 비었거나 아래 여백이 2px 초과")
        if clipped(c):
            raise ValueError(f"소품 {n}: 캔버스 끝에서 잘림")
    pim, ppos = atlas(ps, width=186, pad=1)
    for n, im in (("props_spots", pim), ("mini", mim), ("mob_mini", war)):
        check(im, n)
    save(pim, "props_spots.png", ppos)
    save(mim, "mini.png")
    save(war, "mob_mini.png")
    if len(sys.argv) > 1:
        out = Path(sys.argv[1])
        for k, bg in FLOORS.items():
            preview(pim, out / f"props_spots_{k}.png", 6, bg=bg)
            preview(mim, out / f"mini_{k}.png", 6, bg=bg)
            preview(war, out / f"mob_mini_{k}.png", 6, bg=bg)


if __name__ == "__main__":
    main()
