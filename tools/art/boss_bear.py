"""넷째 사냥터의 주인 반달 장사. 반달가슴곰 씨름꾼이다.

실행: python3 tools/art/boss_bear.py
결과: public/assets/boss_dokkaebi.png/json(128x112, 9칸), public/assets/face_dokkaebi.png(72x72, 3칸)
파일 이름은 저장본이 가리키는 id라서 옛 이름을 그대로 쓴다.
왼쪽을 본다. 발바닥 외곽선은 y=109.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, replace

import numpy as np

from boss_kit import GROUND, Big, Leg, build, coin, polar, twist
from faces_boss import Bust, area, oval, put, tufts
from mob_kit import WHITE, Pt
from pix import INK, PAL

P = PAL
NI, IV, PA, DI, RED, TE, ROSE = P["night"], P["ivory"], P["paper"], P["dirt"], P["red"], P["teal"], P["rose"]
FUR = [NI[0], NI[1], P["steel"][0], NI[3], NI[4]]  # 검은 털. 푸른 기 도는 끝 두 단계로 결을 살린다
FAR = FUR[:4]  # 먼 쪽 팔다리
MUZ = [DI[2], DI[3], PA[2], PA[3]]  # 주둥이와 눈썹 자리
WOOD = DI[:5]
GRAIN = [DI[2], DI[3], DI[4], DI[5]]  # 떡메의 자른 면
PANTS = [DI[3], PA[1], PA[2], PA[3]]
CLAW = IV[2]


@dataclass(frozen=True)
class Bear:
    head: Pt
    lean: float
    off: Pt
    far_leg: Leg
    near_leg: Leg
    far_arm: tuple[Pt, Pt]  # 팔꿈치, 앞발
    near_arm: tuple[Pt, Pt]
    mallet: tuple[Pt, float, float, str]  # 쥔 곳, 자루 각도(위가 90, 왼쪽이 180), 자루 길이, 그리는 순서
    mood: str = "smile"
    tilt: float = 0  # 고개가 기운 각도
    tails: tuple[Pt, Pt] = ((9, 5), (13, 15))  # 이마 띠 꼬리가 날리는 자리
    puff: float = 0
    sh: Pt = (88, 52)  # 가까운 어깨. 몸을 숙이면 등 선보다 솟지 않게 내린다
    paws: str = ""  # far: 먼 앞발을 편다, wide: 둘 다 편다, belt: 샅바를 당긴다, scratch: 뒤통수를 긁는다
    coins: tuple[tuple[int, int, int], ...] = ()
    dust: bool = False  # 떡메가 땅에 부딪혀 흙이 튄다


def bristle(a: Big, m: np.ndarray, box: tuple[int, int, int, int], seed: int, flow: Pt = (-1, 3)) -> None:
    """털끝을 짧게 찍는다. 자리는 몸 기준이라 숨을 쉬어도 결이 흔들리지 않는다"""
    rng = np.random.default_rng(seed)
    hit = np.zeros(m.shape, bool)
    x0, y0, x1, y1 = box
    for j, y in enumerate(range(y0, y1, 6)):
        for x in range(x0 + (j % 2) * 3, x1, 7):
            jx, jy, go = rng.integers(-1, 2), rng.integers(-1, 2), rng.random() < 0.7
            for t in (0, 0.34, 0.67, 1) if go else ():
                px, py = a.ip(x + jx + flow[0] * t, y + jy + flow[1] * t)
                if 0 <= px < a.w and 0 <= py < a.h:
                    hit[py, px] = True
    a.tone(hit & m, FUR, 1)


def mallet(a: Big, p: Pt, deg: float, k: float) -> None:
    """통나무를 자루에 끼운 떡메. 내려다보는 눈이라 위로 온 자른 면이 보인다"""
    c = polar(p, deg, k)
    a.limb([polar(p, deg, -11), p, c], [2.6, 2.4, 2.6], WOOD, sep=INK, full=True, bias=0.1)
    u = deg + 90
    s = -1 if math.sin(math.radians(u)) < -0.01 else 1

    def q(along: float, out: float) -> Pt:
        return polar(polar(c, u, along * s), deg, out)

    clip = a.poly_mask([q(-16, -10.5), q(-16, 10.5), q(14, 10.5), q(14, -10.5)]) & (a.yy < GROUND)
    m = a.limb([q(-15, 0), q(15, 0)], [10, 10], WOOD, sep=INK, full=True, clip=clip, bias=0.04)
    for out, t0, t1 in ((-6, -12, 0), (-2.6, -4, 9), (1.4, -14, -3), (4.6, -6, 8), (7, -13, -5)):
        a.tone(a.wedge([q(t0, out), q((t0 + t1) / 2, out + 0.6), q(t1, out)], 0.6) & m, WOOD, -1)
    # 터지지 않게 감은 새끼줄
    for t in (-9, 7):
        for i, col in enumerate((DI[1], PA[1], PA[3], PA[1], DI[1])):
            a._put(a.wedge([q(t + i - 2, -10), q(t + i - 2, 10)], 0.6, 0.6) & m, np.zeros(m.shape, int), [col])
    # 자른 면과 나이테, 묻은 떡
    a.ell(*q(14, 0), 4.6, 10, GRAIN, rot=-u, sep=INK, full=True, bias=0.25)
    a.ell(*q(14.3, 0), 2.6, 6, [GRAIN[1]], rot=-u)
    a.ell(*q(14.3, 0), 1.8, 4.4, [GRAIN[3]], rot=-u)
    a.ell(*q(14.3, 0), 0.8, 1.8, [GRAIN[0]], rot=-u)


def fist(a: Big, x: float, y: float) -> None:
    """쥔 앞발. 발가락 골과 발톱이 왼쪽에 보인다"""
    a.ell(x, y, 7.4, 6.8, FUR, sep=INK, full=True, bias=-0.08)
    for j in (-3, 0, 3):
        a.line([(x - 6, y + j), (x - 3, y + j)], FUR[0])
    for j in (-4, -1, 2, 5):
        a.px([(x - 7 + abs(j) // 3, y + j - 0.5), (x - 6 + abs(j) // 3, y + j - 0.5)], CLAW)


def palm(a: Big, x: float, y: float, deg: float = 90) -> None:
    """활짝 편 앞발. 분홍 발바닥이 보인다. deg는 발가락이 향하는 쪽"""
    for t in (-52, -18, 18, 52):
        a.limb([polar((x, y), deg + t, 8.6), polar((x, y), deg + t, 10.8)], [1.1, 0.6], [IV[2], IV[3]])
        a.ell(*polar((x, y), deg + t, 6.4), 3.3, 3.3, FUR, sep=INK, full=True, bias=0.06)
    a.ell(x, y, 7, 6.6, FUR, bias=0.06)
    a.ell(*polar((x, y), deg + 180, 1.2), 4, 3.2, ROSE, rot=90 - deg, bias=0.1)
    for t in (-52, -18, 18, 52):
        a.ell(*polar((x, y), deg + t, 6.2), 1.4, 1.4, ROSE[1:], bias=0.1)


def foot(a: Big, g: Leg, far: bool) -> None:
    """맨발. toe가 40을 넘으면 발바닥이 이쪽으로 들린다"""
    ax, ay = g.ankle
    fr = FAR if far else FUR
    keep = a.ang, a.piv, a.off
    if g.toe > 40:
        for i, t in enumerate((-58, -28, 4, 36)):
            c = polar((ax, ay), 100 + t, 10.4)
            a.limb([c, polar((ax, ay), 100 + t, 14)], [1.6, 0.6], [IV[1], IV[3]], sep=INK, full=True)
            a.ell(*c, 3.3, 3.3, fr, sep=INK, full=True, bias=0.1)
        a.ell(ax, ay, 10, 11, fr, rot=8, sep=INK, full=True, bias=0.08)
        a.ell(ax - 0.4, ay + 1, 6.8, 7.4, [ROSE[0], ROSE[1], ROSE[2]], rot=8, sep=FUR[0], full=True, bias=0.05)
        for t in (-58, -28, 4, 36):
            a.ell(*polar((ax, ay), 100 + t, 10), 1.7, 1.7, ROSE[1:], bias=0.1)
        return
    a.pose(g.toe, (ax, ay))
    m = a.shape([(ax + 8, ay - 3), (ax + 9, ay + 3), (ax + 7, ay + 4.4), (ax - 13, ay + 4.4), (ax - 16, ay + 2), (ax - 14, ay - 2), (ax - 6, ay - 5)]) & (a.yy < GROUND)
    a.puff(m, fr, 5, sep=INK, full=True, bias=-0.1)
    for i in (-12, -8, -4):
        a.line([(ax + i, ay), (ax + i - 1, ay + 3)], FUR[0])
    for i in (-15, -11, -7):
        a.px([(ax + i, ay + 3), (ax + i, ay + 4), (ax + i - 1, ay + 4)], CLAW)
    a.ang, a.piv, a.off = keep


def leg(a: Big, g: Leg, far: bool) -> None:
    """털 난 종아리와 무릎 위로 걷어 올린 바지"""
    (hx, hy), (kx, ky), (ax, ay) = g.hip, g.knee, g.ankle
    fr = FAR if far else FUR
    m = a.limb([(kx, ky), ((kx + ax) / 2, (ky + ay) / 2), (ax, ay)], [8.4, 8, 5.2], fr, sep=INK, full=True, bias=-0.1)
    dx, dy = ax - kx, ay - ky
    for t, s in ((0.55, -3), (0.7, 1), (0.5, 3)):
        p = (kx + dx * t + s, ky + dy * t)
        a.tone(a.wedge([p, (p[0] - 0.6, p[1] + 3)], 0.6) & m, fr, 1)
    foot(a, g, far)
    pr = PANTS[:3] if far else PANTS
    m = a.limb([(hx, hy), ((hx + kx) / 2, (hy + ky) / 2), (kx, ky)], [g.r + 1.5, g.r + 1, g.r - 1], pr, sep=INK, full=True)
    ln = math.hypot(kx - hx, ky - hy) or 1
    sx, sy = (kx - hx) / ln, (ky - hy) / ln
    # 걷은 단은 무릎에서 발목 쪽으로 두른다
    vx, vy = (sx + dx / (math.hypot(dx, dy) or 1)) / 2, (sy + dy / (math.hypot(dx, dy) or 1)) / 2
    vl = math.hypot(vx, vy) or 1
    ux, uy = vx / vl, vy / vl
    w = g.r - 0.6
    for s in (-0.5, 0.05, 0.55):
        q = w * s
        a.fold([(kx - uy * q, ky + ux * q), (kx - ux * 8 - uy * q * 1.2, ky - uy * 8 + ux * q * 1.2)], m, pr, 1.0)
    c = (kx + ux * 3, ky + uy * 3)
    a.band([(c[0] - uy * w, c[1] + ux * w), (c[0] + ux * 2, c[1] + uy * 2), (c[0] + uy * w, c[1] - ux * w)], 2.6, pr, sep=PANTS[0])


def arm(a: Big, sh: Pt, el: Pt, hd: Pt, far: bool) -> None:
    """소매를 걷어붙인 굵은 팔"""
    fr = FAR if far else FUR
    m = a.limb([el, ((el[0] + hd[0]) / 2, (el[1] + hd[1]) / 2), hd], [8.4, 8.2, 6.4], fr, sep=INK, full=True, bias=-0.12)
    fx, fy = hd[0] - el[0], hd[1] - el[1]
    fl = math.hypot(fx, fy) or 1
    fx, fy = fx / fl, fy / fl
    for t, s in ((0.42, -3), (0.6, 2), (0.72, -2), (0.5, 5)):
        p = (el[0] + fx * fl * t - fy * s, el[1] + fy * fl * t + fx * s)
        a.tone(a.wedge([p, (p[0] + fx * 3 - fy, p[1] + fy * 3 + fx)], 0.7) & m, fr, 1)
    jr = TE[:3] if far else TE
    m = a.limb([sh, ((sh[0] + el[0]) / 2, (sh[1] + el[1]) / 2), el], [11.4, 10.6, 9.6], jr, sep=INK, full=True)
    dx, dy = el[0] - sh[0], el[1] - sh[1]
    ln = math.hypot(dx, dy) or 1
    ux, uy = dx / ln, dy / ln
    for t0, s0, t1, s1, w in ((2, 6, 13, 2, 1.3), (ln - 9, -7, ln - 2, -1, 1.2), (ln - 3, 8, ln - 9, 2, 1.1)):
        a.fold([(sh[0] + ux * t0 - uy * s0, sh[1] + uy * t0 + ux * s0), (sh[0] + ux * t1 - uy * s1, sh[1] + uy * t1 + ux * s1)], m, jr, w)
    c = (el[0] + fx * 4.6, el[1] + fy * 4.6)
    a.band([(c[0] - fy * 8, c[1] + fx * 8), (c[0] + fx * 1.6, c[1] + fy * 1.6), (c[0] + fy * 8, c[1] - fx * 8)], 2.3, IV[1:3] if far else IV[1:], sep=INK)


def torso(a: Big, d: Bear) -> None:
    """둥근 배와 가슴의 반달. a.pose가 이미 걸려 있고 좌표는 서 있는 몸 기준"""
    b = d.puff
    body = a.limb([(67, 52), (65, 64), (65, 71)], [22, 26 + b, 24.5 + b], FUR, sep=INK, full=True, bias=-0.24)
    # 턱 밑 그늘
    a.tone(body & a.shape([(38, 26), (88, 26), (76, 52), (62, 57), (44, 52)]), FUR, -1)
    bristle(a, body, (40, 48, 74, 92), 7)
    # 반달. 풀어 헤친 옷깃 사이에 크게 걸린다
    moon = body & a.shape([(44, 50), (47, 58), (55, 62), (64, 58), (69, 49), (70, 58), (65, 67), (55, 71), (46, 67), (42, 59)])
    a._sep(moon, FUR[0], True)
    a.puff(moon, IV[1:] + [WHITE], 4, bias=0.16)
    # 저고리
    near = body & a.shape([(72, 24), (70, 48), (72, 60), (77, 72), (84, 84), (104, 84), (108, 26)], False)
    a.puff(near, TE, 14, sep=INK, bias=-0.02)
    if d.lean > -20:
        far = body & a.shape([(46, 26), (43, 46), (41, 58), (38, 70), (34, 82), (24, 80), (26, 28)], False)
        a.puff(far, TE, 9, bias=-0.1)
        a.limb([(46, 34), (43, 46), (41, 58), (38, 70), (35, 80)], [2.3] * 5, IV[1:], sep=INK, full=True, clip=body, bias=0.1)
    for p, w in (([(89, 80), (86, 70), (88, 62)], 1.5), ([(82, 80), (79, 71), (78, 64)], 1.3), ([(92, 70), (89, 64), (85, 61)], 1.1)):
        a.fold(p, near, TE, w)
    a.limb([(71, 34), (70, 48), (72, 60), (77, 72), (84, 84)], [2.3] * 5, IV[1:], sep=INK, full=True, clip=body, bias=0.1)
    twist(a, [(40 - b, 80), (48, 89), (64, 94), (80, 90), (89 + b, 80)], [3, 3.8, 4.2, 4, 3.2], 13)


def thigh_band(a: Big, g: Leg) -> None:
    """허벅지에 두른 샅바 고리"""
    (hx, hy), (kx, ky) = g.hip, g.knee
    ln = math.hypot(kx - hx, ky - hy) or 1
    ux, uy = (kx - hx) / ln, (ky - hy) / ln
    cx, cy, w = hx + (kx - hx) * 0.3, hy + (ky - hy) * 0.3, g.r + 0.8
    twist(a, [(cx - uy * w, cy + ux * w), (cx + ux * 2.5, cy + uy * 2.5), (cx + uy * w, cy - ux * w)], [2.4, 2.6, 2.4], 12)


def knot(a: Big, x: float, y: float, sway: float, k: float) -> None:
    a.limb([(x + 1, y), (x + 4 + sway, y + 8 * k), (x + 3 + sway * 1.6, y + 16 * k)], [1.8, 2.6, 3], RED, sep=INK, full=True)
    a.limb([(x, y), (x - 3 + sway, y + 6 * k), (x - 2 + sway * 1.4, y + 12 * k)], [1.6, 2.4, 2.4], RED, sep=INK, full=True)
    a.ell(x, y, 4.4, 4, RED, sep=INK, full=True)
    a.line([(x - 1, y - 1), (x + 1, y + 1)], RED[0])


# 눈. k 먹, w 흰자, v 흰자 그늘, f 밝은 털, b 볼, c 감은 눈. 왼쪽이 먼 눈
# 감은 눈은 검은 털에 묻히지 않게 밝은 색으로 긋는다
EYES = {
    "open": ([".www.", "wwkkw", "wkkkw", "wkkkv", ".fff.", "bb..."], ["wwwww.", "wwkkww", "wkkkww", "wkkkwv", ".ffff.", "..bbb."]),
    "keen": (["ww...", "wkkw.", "wkkkw", ".wwv.", "....."], ["....ww", "..wkkw", "wkkkwv", ".wwvv.", "......"]),
    "joy": (["..c..", ".ccc.", "cc.cc", "c...c", ".....", "bb..."], ["..cc..", ".cccc.", "cc..cc", "c....c", "......", "..bbb."]),
    "shut": (["cc...", ".ccc.", "...cc", ".ccc.", "cc..."], ["....cc", "..ccc.", "ccc...", "..ccc.", "....cc"]),
}
MOOD_EYES = {"smile": "open", "laugh": "joy", "grit": "keen", "roar": "keen", "hold": "keen", "strain": "shut", "hurt": "shut", "sheepish": "joy"}


def mouth(a: Big, x: float, y: float, mood: str) -> None:
    """주둥이 아래의 입. (x, y)는 코 바로 밑"""
    lg = {"k": INK, "w": WHITE, "r": RED[0], "t": RED[2], "p": ROSE[2], "v": IV[2]}
    art = {
        "smile": ["......k......", "k.....k.....k", ".kk..kkk..kk.", "..kkkpppkkk..", "....kpppk....", ".....kkk....."],
        "laugh": ["kk....k....kk", ".kkkkkkkkkkk.", ".kwwwwwwwwwk.", ".kwrrrrrrrwk.", "..krrrrrrrk..", "..krtttttrk..", "...kttpttk...", "....kkkkk...."],
        "roar": ["kkkkkkkkkkkkk", "kwwwwwwwwwwwk", "kwwrrrrrrrwwk", "kwrrrrrrrrrwk", "krrrrrrrrrrrk", "krrtttttttrrk", "kwrttppptttwk", ".kwwttttttwk.", "..kkkkkkkkk.."],
        "grit": [".kkkkkkkkkkk.", "kwwvwwvwwvwwk", "kwwvwwvwwvwwk", "kkkkkkkkkkkkk", "kwvwwvwwvwwk.", ".kkkkkkkkkk.."],
        "hold": ["......k......", ".....kkk.....", "..kkk...kkk..", ".k.........k."],
        "hurt": ["....kkkkk....", "...krrrrrk...", "...krtttrk...", "...krtttrk...", "....kkkkk...."],
        "sheepish": ["k.....k.....k", "kkkkkkkkkkkkk", ".kwwvwwvwwvk.", ".kwwvwwvwwk..", "..kkkkkkkk..."],
    }
    a.grid(x - 6, y, art["grit" if mood == "strain" else mood], lg)


def head(a: Big, d: Bear) -> None:
    x, y = d.head
    a.pose(d.tilt, (x, y + 10))
    # 이마 띠 꼬리. 몸이 가는 반대쪽으로 날린다
    kx, ky = x + 18, y - 7
    for i, (tx, ty) in enumerate(d.tails):
        a.limb([(kx, ky), (kx + tx * 0.5 + i, ky + ty * 0.35), (kx + tx, ky + ty)], [1.8, 2.8, 2.2], RED, sep=INK, full=True)
    a.ell(kx, ky, 3.4, 3.2, RED, sep=INK, full=True)
    # 둥근 귀
    for ex, ey, fr in ((x - 12, y - 14, FAR), (x + 13, y - 14.5, FUR)):
        a.ell(ex, ey, 6.8, 6.8, fr, sep=INK, full=True)
        a.ell(ex - 0.6, ey + 1.2, 3.8, 4, [ROSE[0], ROSE[0], ROSE[1]])
    # 볼털
    for r, c, t, w in (
        ((x + 13, y + 1), (x + 18, y + 4), (x + 23, y + 5), 5),
        ((x + 12, y + 6), (x + 17, y + 10), (x + 21, y + 13), 5),
        ((x + 8, y + 9), (x + 12, y + 14), (x + 14, y + 18), 5),
        ((x - 13, y + 4), (x - 18, y + 8), (x - 21, y + 10), 4),
        ((x - 11, y + 8), (x - 14, y + 13), (x - 17, y + 16), 4),
    ):
        a.limb([r, c, t], [w, w * 0.8, 0.5], FUR, sep=INK, full=True)
    skull = a.ell(x, y, 20.3, 17.3, FUR, bias=-0.24)
    bristle(a, skull, (int(x + 6), int(y + 2), int(x + 20), int(y + 16)), 3, (2, 2))
    # 이마 띠
    twist_band = a.limb([(x - 18, y - 7), (x - 8, y - 10.4), (x + 6, y - 10.4), (x + 18, y - 7)], [2.4] * 4, RED, sep=INK, full=True, clip=skull)
    a.tone(twist_band & a.wedge([(x + 8, y - 12), (x + 12, y - 7)], 0.7), RED, -1)
    # 주둥이
    mx, my = x - 7, y + 8
    a.ell(mx, my, 10.7, 8.2, MUZ, sep=FUR[0], full=True, bias=0.18)
    if d.mood in ("laugh", "roar", "sheepish"):
        a.ell(mx + 0.5, my + 6, 8.4, 5.4, MUZ, bias=0.05)
    # 코
    a.ell(mx - 1.5, my - 5, 5, 3.6, [INK, INK, NI[1], NI[4]], bias=-0.1)
    mouth(a, mx - 1.5, my + (1 if d.mood == "hurt" else -1), d.mood)
    # 눈과 눈썹
    ey = y - 1
    for ex, rows in zip((x - 18, x + 3), EYES[MOOD_EYES[d.mood]]):
        a.grid(ex, ey - 2, rows, {"k": INK, "w": WHITE, "v": IV[2], "f": FUR[3], "b": ROSE[1], "c": PA[3]})
    inner, outer = {"smile": (0, 0.6), "laugh": (-0.6, 0.6), "grit": (1.6, -1), "roar": (1.6, -1), "hold": (1, -0.6), "strain": (1, 0), "hurt": (-1, 1.6), "sheepish": (-1, 1.6)}[d.mood]
    a.limb([(x - 12, ey - 5 + inner), (x - 14.5, ey - 5.8), (x - 17, ey - 5 + outer)], [1.4, 1.5, 0.8], MUZ[1:], sep=FUR[0], full=True, bias=0.1)
    a.limb([(x + 1.5, ey - 5 + inner), (x + 4.5, ey - 5.8), (x + 8, ey - 5 + outer)], [1.4, 1.6, 0.8], MUZ[1:], sep=FUR[0], full=True, bias=0.1)
    if d.mood == "sheepish":
        # 땀방울
        a.grid(x - 25, y - 15, ["..s..", "..s..", ".sls.", "swlls", "sllls", ".sss."], {"s": P["blue"][2], "l": P["blue"][4], "w": WHITE})
    a.pose()


def bear(d: Bear) -> Big:
    a = Big(128, 112)
    up = (d.lean, (68, 86), d.off)

    def world(p: Pt) -> Pt:
        a.pose(*up)
        r = a.at(*p)
        a.pose()
        return r

    p, deg, k, layer = d.mallet
    if layer == "back":
        mallet(a, p, deg, k)
    front = d.paws == "belt"  # 먼 팔도 몸 앞으로 나온다
    if not front:
        arm(a, world((47, 50)), *d.far_arm, True)

    def legs() -> None:
        leg(a, d.far_leg, True)
        leg(a, d.near_leg, False)
        thigh_band(a, d.near_leg)

    fell = d.mood == "sheepish"
    if not fell:
        legs()
    a.pose(*up)
    torso(a, d)
    a.pose()
    if fell:
        legs()
    knot(a, *world((89, 82)), {"roar": 6, "hurt": 3, "grit": 5}.get(d.mood, 1), {"sheepish": 0.4, "hold": 0.7, "strain": 0.6}.get(d.mood, 0.9))
    if front:
        arm(a, world((47, 50)), *d.far_arm, True)
    if d.paws in ("far", "wide"):
        palm(a, *d.far_arm[1], 180 if d.paws == "wide" else 100)
    elif d.paws != "belt":
        fist(a, *d.far_arm[1])
    if layer == "mid":
        mallet(a, p, deg, k)
    if d.paws == "scratch":
        arm(a, world(d.sh), *d.near_arm, False)
    head(a, d)
    if d.paws == "scratch":
        fist(a, *d.near_arm[1])
        return a
    if d.paws == "belt":
        f, n = d.far_arm[1], d.near_arm[1]
        twist(a, [(f[0] - 13, f[1] + 12), (f[0] - 8, f[1] + 3), f, ((f[0] + n[0]) / 2, (f[1] + n[1]) / 2 + 3), n], [3, 2.6, 2.4, 2.8, 2.4], 11)
        fist(a, *f)
    arm(a, world(d.sh), *d.near_arm, False)
    if d.paws == "wide":
        palm(a, *d.near_arm[1], 180)
    else:
        fist(a, *d.near_arm[1])
    return a


IDLE = Bear(
    head=(56, 29), lean=0, off=(0, -4), tails=((13, 3), (14, 12)),
    far_leg=Leg((54, 87), (47, 93), (47, 103), r=11), near_leg=Leg((78, 87), (85, 93), (86, 103), r=11),
    far_arm=((30, 62), (38, 78)), near_arm=((103, 66), (88, 70)), mallet=((88, 70), 62, 42, "mid"),
)
FRAMES: list[Bear] = [
    IDLE,
    replace(IDLE, head=(56, 30), off=(0, -3), puff=1, far_arm=((29, 63), (37, 79)), near_arm=((104, 67), (88, 71)), mallet=((88, 71), 61, 42, "mid")),
    # 앞으로 쏠림: 몸이 거의 눕고 뒷다리가 쭉 뻗는다
    Bear(
        head=(35, 46), lean=-37, off=(8, 2), mood="grit", paws="wide", tails=((14, -5), (17, 2)), sh=(80, 63),
        far_leg=Leg((58, 90), (46, 93), (44, 103), r=11), near_leg=Leg((86, 88), (101, 92), (113, 99), -20, 11),
        far_arm=((27, 72), (14, 78)), near_arm=((74, 78), (45, 92)), mallet=((92, 72), 40, 20, "back"),
    ),
    # 내려치기: 온몸을 던져 떡을 치듯 땅을 친다
    Bear(
        head=(57, 43), lean=-28, off=(14, 2), mood="roar", dust=True, tails=((13, -7), (17, 1)), sh=(82, 62),
        far_leg=Leg((68, 90), (60, 93), (58, 103), r=11), near_leg=Leg((94, 88), (106, 92), (114, 99), -20, 11),
        far_arm=((37, 76), (44, 89)), near_arm=((84, 82), (54, 89)), mallet=((47, 90), 186, 30, "mid"),
    ),
    # 뚝딱
    Bear(
        head=(58, 36), lean=2, off=(0, 0), mood="laugh", paws="far", tails=((12, 6), (12, 15)),
        far_leg=Leg((54, 90), (44, 94), (42, 103), r=11), near_leg=Leg((80, 90), (90, 94), (92, 103), r=11),
        far_arm=((27, 60), (20, 44)), near_arm=((108, 62), (106, 46)), mallet=((106, 46), 88, 28, "mid"),
        coins=((12, 26, 3), (25, 18, 2), (33, 9, 3), (8, 62, 2)),
    ),
    # 맞음
    Bear(
        head=(76, 34), lean=16, off=(6, -1), mood="hurt", paws="far", tilt=10, tails=((-2, 14), (6, 16)),
        far_leg=Leg((66, 88), (53, 91), (44, 99), 22, 11), near_leg=Leg((86, 88), (93, 93), (93, 103), r=11),
        far_arm=((44, 48), (30, 34)), near_arm=((110, 72), (98, 84)), mallet=((98, 84), 80, 44, "mid"),
    ),
    # 버티고 섬: 다리를 넓게 벌리고 두 앞발로 무릎을 짚는다
    Bear(
        head=(64, 36), lean=0, off=(1, 0), mood="hold", puff=2, tails=((9, 6), (10, 15)),
        far_leg=Leg((54, 91), (34, 92), (28, 103), r=11), near_leg=Leg((80, 91), (99, 92), (105, 103), r=11),
        far_arm=((25, 66), (31, 84)), near_arm=((108, 68), (101, 85)), mallet=((78, 60), 62, 40, "back"),
    ),
    # 뒤로 뺌: 엉덩이를 빼고 앞발 뒤축으로 버틴다
    Bear(
        head=(92, 41), lean=30, off=(8, 3), mood="strain", paws="belt", tails=((2, 14), (7, 16)),
        far_leg=Leg((66, 91), (44, 94), (26, 100), 24, 11), near_leg=Leg((88, 90), (99, 94), (97, 103), r=11),
        far_arm=((50, 62), (28, 66)), near_arm=((84, 82), (52, 82)), mallet=((90, 93), 0, 25, "back"),
    ),
    # 엉덩방아: 멋쩍어서 뒤통수를 긁는다
    Bear(
        head=(74, 44), lean=8, off=(4, 9.5), mood="sheepish", paws="scratch", tilt=-6, tails=((8, 12), (13, 14)),
        far_leg=Leg((60, 94), (39, 86), (22, 90), 50, 10), near_leg=Leg((80, 96.5), (63, 91), (47, 96), 48, 10),
        far_arm=((37, 63), (42, 76)), near_arm=((108, 59), (95, 38)), mallet=((90, 93), 0, 24, "back"),
    ),
]


def frame(d: Bear) -> Big:
    a = bear(d)
    for c in d.coins:
        coin(a, *c)
    if d.dust:
        for x, y, r in ((4, 78, 1.6), (9, 70, 1.2), (34, 103, 2.4), (39, 98, 1.5), (3, 104, 2.4), (22, 72, 1.3)):
            a.ell(x, y, r, r * 0.9, DI[1:5], bias=0.1)
    a.outline()
    return a


# ================================================================ 대화창 얼굴
MOODS = ("laugh", "grin", "content")
SNOUT = [DI[2], DI[3], DI[4], PA[2], PA[3]]


def face(mood: str) -> Bust:
    b = Bust()
    # 어깨에 멘 떡메
    b.form(b.strand([(63, 30), (60, 44), (57, 60)], [2.6, 2.6, 2.6]), WOOD, 3, 0.1)
    log = area((60, 4, 1), (67, 3), (70, 10), (70, 22), (66, 28), (60, 29, 1))
    b.form(log, WOOD, 5, 0, INK)
    b.form(oval(61, 17, 7.6, 11.4), GRAIN, 4, 0.2, INK)
    for rx, ry in ((5.4, 8.4), (2.8, 4.6)):
        b.fill(oval(61, 17, rx, ry) & ~oval(61, 17, rx - 1, ry - 1.2), GRAIN[1])
    b.px(GRAIN[0], (61, 17), (61, 18))
    # 몸과 저고리, 가슴의 반달
    body = area((1, 73, 1), (4, 65), (14, 57), (34, 53), (54, 56), (66, 62), (70, 73, 1))
    b.form(body, TE, 9, 0.02, INK)
    chest = area((14, 52, 1), (54, 50, 1), (50, 62), (45, 74, 1), (23, 74, 1), (17, 63))
    b.form(chest, FUR, 10, -0.3)
    moon = area((18.6, 52, 1), (23, 58), (33, 61), (43, 58), (48, 51, 1), (47, 60), (42, 65.6), (33, 68), (25, 65.6), (20, 60))
    b.form(moon, IV[1:] + [WHITE], 4, 0.12, FUR[0], clip=chest)
    for x, y in ((28, 70), (36, 70), (42, 68), (22, 66)):
        b.line([(x, y), (x + 1, y + 2)], FUR[3], chest)
    for off, c in ((-1, TE[0]), (0, IV[1]), (1, IV[3]), (2, IV[3]), (3, IV[2]), (4, INK)):
        b.line([(56 - off, 54), (53 - off, 63), (47 - off, 74)], c, body)
    for off, c in ((-1, TE[0]), (0, IV[2]), (1, IV[3]), (2, IV[3]), (3, INK)):
        b.line([(12 + off, 56), (15 + off, 64), (22 + off, 74)], c, body)
    for p in ([(64, 64), (61, 72)], [(6, 66), (9, 72)]):
        b.line(p, TE[0], body)
    # 귀
    for x, y, r, ramp in ((17, 11, 7.6, FAR), (47, 10.4, 8, FUR)):
        b.form(oval(x, y, r, r), ramp, 6, -0.1, INK)
        b.form(oval(x - 0.6, y + 1.4, r - 3.4, r - 3), ROSE, 4, -0.1)
    # 이마 띠의 매듭
    for p, r in (([(55, 23), (61, 26), (66, 34)], [1.6, 3, 2.4]), ([(55, 23), (58, 31), (58, 41)], [1.6, 3, 2.6])):
        b.form(b.strand(p, r), RED, 3, 0.05, INK, soft=1)
    # 볼털과 머리
    tufts(b, [(48, 34, 11, 5, 5), (47, 40, 12, 9, 5), (44, 46, 9, 11, 5), (14, 40, -7, 6, 4), (16, 46, -5, 9, 4)], FUR, INK, -0.2)
    skull = area((33, 9), (47, 13), (56, 25), (55, 40), (46, 51), (32, 54), (18, 51), (9, 41), (8, 27), (17, 13))
    b.form(skull, FUR, 17, -0.2, INK)
    for x, y in ((50, 34), (45, 40), (51, 41), (46, 46), (40, 50), (53, 29), (49, 37), (43, 47), (48, 43)):
        b.line([(x, y), (x + 2, y + 3)], FUR[3 if y % 2 else 2], skull)
    for x, y in ((25, 27), (30, 23), (34, 27), (31, 30), (24, 12), (31, 10), (37, 12)):
        b.line([(x, y), (x - 1, y + 3)], FUR[4] if y < 15 else FUR[3], skull)
    # 띠
    band = area((8, 21, 1), (18, 16), (34, 14), (48, 16.6), (57, 23, 1), (57, 28.5, 1), (47, 22.4), (34, 19.8), (19, 21.6), (8, 26.5, 1)) & skull
    b.form(band, RED, 4, 0.1, INK, clip=skull)
    for p in ([(46, 16), (50, 24)], [(51, 19), (54, 26)], [(12, 19), (10, 28)]):
        b.line(p, RED[1], band)
    # 주둥이와 코
    muz = area((24, 32), (35, 34), (40, 42), (36, 51), (25, 54), (13, 51), (8, 43), (13, 35))
    if mood == "laugh":
        muz |= area((14, 48), (35, 47), (34, 56), (24, 59), (15, 56))
    b.form(muz, SNOUT, 9, 0.12, FUR[0])
    b.form(oval(21, 36, 6.8, 4.8), [INK, NI[0], NI[1], NI[3]], 5, -0.1)
    b.px(NI[4], (17, 33), (18, 33), (19, 33), (17, 34))
    b.px(WHITE, (18, 33))
    b.line([(21, 40), (21, 43)], INK)
    # 입
    if mood == "laugh":
        m = area((10, 42, 1), (21, 44), (36, 41, 1), (33, 51), (23, 56.4), (13, 51))
        b.fill(m, RED[0])
        b.sep(m, INK)
        b.form(oval(22, 54, 7, 4), [RED[2], ROSE[2]], 4, 0.1, clip=m)
        t = area((10, 42, 1), (21, 44), (36, 41, 1), (34, 46), (22, 48.6), (12, 46))
        b.fill(t & m, IV[3])
        for x in (15, 19, 24, 29):
            b.line([(x, 42), (x, 48)], IV[1], t & m)
    elif mood == "grin":
        m = area((9, 43, 1), (20, 45), (37, 39, 1), (33, 47), (22, 51), (13, 48.6))
        b.fill(m, IV[3])
        b.sep(m, INK)
        for x in (13, 17, 22, 27, 31):
            b.line([(x, 40), (x, 52)], IV[1], m)
        b.line([(38, 37), (39, 40), (38, 42)], SNOUT[0])
    else:
        b.line([(10, 42), (14, 45.6), (18, 46), (21, 43)], INK)
        b.line([(21, 43), (24, 46), (30, 46), (36, 41)], INK)
        b.line([(19, 49), (22, 50), (26, 49)], SNOUT[1])
    # 눈. 감은 눈은 검은 털에 묻히지 않게 밝은 색으로 긋는다
    lg = {"K": INK, "w": WHITE, "v": IV[2], "b": P["lacquer"][1], "B": P["lacquer"][3], "c": PA[3], "d": PA[1], "f": FUR[3]}
    if mood == "laugh":
        b.grid(36, 27, ["...cccc...", "..cccccc..", ".ccd..dcc.", "ccd....dcc", "cd......dc"], lg)
        b.grid(9, 28, ["..ccc..", ".ccccc.", "ccd.dcc", "cd...dc"], lg)
        brows = ([(35, 25), (41, 22.6), (49, 26)], [(17, 25), (13, 23.6), (9, 26.6)])
    elif mood == "grin":
        b.grid(36, 27, ["wwwwwwwww.", "wKKKKwwwww", "KKwwKKwwwv", "KBKKKKwwv.", "wKBBKwwv..", ".ffffff..."], lg)
        b.grid(9, 28, ["wwwwww.", "wKKKKww", "KwwKKwv", "wKBKwv.", ".ffff.."], lg)
        brows = ([(35, 24), (42, 21.6), (50, 25)], [(17, 27), (13, 25.6), (8, 25)])
    else:
        b.grid(36, 29, ["...cccc...", ".cccddccc.", "cd......dc"], lg)
        b.grid(9, 30, ["..ccc..", ".cdddc.", "cd...dc"], lg)
        brows = ([(35, 23), (41, 22.6), (49, 27)], [(17, 24), (13, 23.6), (9, 27)])
    for p in brows:
        b.form(b.strand(p, [1.6, 2, 0.8]), MUZ[1:], 2, 0.1, FUR[0], soft=1)
    # 볼
    for m in (oval(43, 36, 4, 1.8), oval(8.6, 35.4, 2, 1.6)):
        b.fill(m & skull & ~muz, ROSE[1])
    return b


def main() -> None:
    cols = ("idle", "breathe", "ready", "strike", "cast", "hurt", "lean", "back", "fall")
    build("boss_dokkaebi", [frame(d) for d in FRAMES], cols, 128, 112, 66)
    put("dokkaebi", [(m, lambda m=m: face(m)) for m in MOODS])


if __name__ == "__main__":
    main()
