"""물레방아 수달의 대화창 얼굴.

실행: python3 tools/art/face_millotter.py [--preview 폴더]
결과: public/assets/face_millotter.png(72x72, normal·dizzy), sheets/faces_watermill.json(표정 순서)
색과 장식은 몸 그림(den_watermill.py의 물레방아 수달)을 따른다. 왼쪽을 본다. 빛은 왼쪽 위.
"""
from __future__ import annotations

import math
from collections.abc import Callable, Sequence

from faces_boss import BR, DI, HA, IV, LA, PA, RED, ROSE, SK, ST, WHITE, XX, YY, Bust, Mask, area, oval, put
from pix import INK, Cv, rgba

Pt = Sequence[float]
At = Callable[..., tuple[float, ...]]

PELT = [DI[0], DI[1], SK[0], SK[1]]
PELT_FAR = [LA[0], DI[0], DI[1]]
FLOUR = [IV[1], IV[2], IV[3], WHITE]
BELLY = [PA[1], PA[2], PA[3], IV[3]]
WOOD = [DI[1], DI[2], DI[3], DI[4], DI[5]]
ROPE = [PA[0], PA[2], PA[3]]
MOODS = ("normal", "dizzy")
INNER = (XX > 0) & (XX < 71) & (YY > 0)  # 칸 가장자리에 외곽선이 설 자리를 남긴다

# K 테두리와 눈동자, w 흰자, v 흰자의 그늘, g 눈동자에 비친 빛
EYE = {"K": INK, "w": WHITE, "v": IV[2], "g": HA[2]}
GLAD = [
    "....KKKKKK....",
    "..KKKKKKKKKK..",
    ".KKwwwwwwwwKK.",
    ".KwKKKKwwwwwK.",
    "KwKKKKKKwwwwwK",
    "KwKwwKKKKwwwwK",
    "KwKwwKKKKwwwwK",
    "KwKKKKKKKwwwwK",
    "KwKKKKwKKwwwvK",
    "KwKKKKKKKwwvvK",
    ".KKKggKKwwwvK.",
    ".KwKKKKwwwvvK.",
    "..KKvvvvvvKK..",
    "....KKKKKK....",
]
GLAD_FAR = [
    "...KKKKK...",
    ".KKKKKKKKK.",
    ".KwwwwwwwK.",
    "KwwKKKwwwwK",
    "KwKKKKKwwwK",
    "KwKwwKKKwwK",
    "KwKwwKKKwwK",
    "KwKKKKKKwwK",
    "KwKKKwKKwvK",
    "KwKKKKKKvvK",
    ".KwKggKwvK.",
    ".KwwKKwvvK.",
    "..KKvvvKK..",
    "....KKK....",
]
# 소용돌이는 곡선으로 그으면 뭉개져 한 점씩 찍는다
SPIN = [
    "....KKKKKK....",
    "..KKwwwwwwKK..",
    ".KwwwKKKKwwwK.",
    ".KwKKwwwwKKwK.",
    "KwwKwwwwwwKwwK",
    "KwKwwwKKwwwKwK",
    "KwKwwKwwKwwKwK",
    "KwKwwKwKKwwKwK",
    "KwKwwKwwwwKwvK",
    "KwwKwwKKKKwwvK",
    ".KwKKwwwwwwvK.",
    ".KwwwKKKKwvvK.",
    "..KKwwwwwvKK..",
    "....KKKKKK....",
]
SPIN_FAR = [
    "...KKKKK...",
    ".KKwwwwwKK.",
    ".KwwKKKwwK.",
    "KwwKwwwKwwK",
    "KwKwwwwwKwK",
    "KwKwKKwwKwK",
    "KwKwKwKwKwK",
    "KwKwwwKwKvK",
    "KwwKKKwwKvK",
    "KwwwwwwKwvK",
    ".KwKKKKwvK.",
    ".KKwwwvvKK.",
    "...KKKKK...",
]


class Otter(Bust):
    """수염은 외곽선을 두른 뒤에 그어야 굵어지지 않는다"""

    def __init__(self) -> None:
        super().__init__()
        self.hairs: list[tuple[list[Pt], str]] = []

    def done(self) -> Cv:
        cv = super().done()
        top = Bust()
        for pts, c in self.hairs:
            top.line(pts, c, INNER)
        for y, x in zip(*top.on.nonzero()):
            at = (int(x), int(y))
            under = cv.im.getpixel(at)
            # 흰 볼 위에서는 흰 수염이 묻히므로 회색으로 긋는다
            pale = under[3] > 0 and min(under[:3]) > 140
            cv.im.putpixel(at, rgba(IV[1]) if pale else tuple(int(v) for v in top.a[y, x]))
        return cv


def turn(cx: float, cy: float, deg: float) -> At:
    """머리의 가운데 (cx, cy)에서 잰 자리를 기울여 옮긴다. 셋째 값은 그대로 넘긴다"""
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return lambda x, y, *k: (cx + x * c - y * s, cy + x * s + y * c, *k)


# ---------------------------------------------------------------- 몸
def rope(b: Bust, pts: Sequence[Pt], w: float) -> None:
    """어깨를 두른 새끼줄"""
    m = b.strand(pts, [w] * len(pts)) & INNER
    b.form(m, ROPE, w, 0.05, INK, soft=1)
    b.fill(m & ((XX + YY) % 5 == 0), DI[2])


def straw(b: Bust, items: Sequence[tuple[Pt, Pt]]) -> None:
    """볏짚 가닥을 겹쳐 엮은 조끼. 끝이 들쭉날쭉하다"""
    locks = [b.strand([p, ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2 - 0.8), q], [2.2, 2.2, 0.6]) & INNER for p, q in items]
    for s in locks:
        b.sep(s, INK)
        b.fill(s, BR[1])
    for i, s in enumerate(locks):
        b.form(s, BR[1:] if i % 3 else BR[:3], 2.4, 0.12, BR[0], soft=1)


def body(b: Bust, arm: bool) -> None:
    """arm이 거짓이면 가까운 팔은 손을 든 자세로 따로 그린다"""
    trunk = area((8, 76, 1), (9, 64), (16, 54), (36, 48), (53, 47), (58, 60), (62, 76, 1))
    b.form(trunk, PELT, 12, -0.06, INK)
    b.form(oval(27, 74, 13, 15), BELLY, 10, 0.1, clip=trunk)
    if arm:
        b.form(b.strand([(57, 62), (62.4, 70), (62, 82)], [7, 7.6, 7.6]) & INNER, PELT, 8, 0.04, INK)
    straw(b, [((15, 62), (3, 71)), ((16, 63), (6, 76)), ((17, 64), (10, 79)), ((18, 65), (15, 80))])
    straw(b, [((42, 64), (38, 80)), ((45, 63), (43, 80)), ((48, 62), (48, 80)), ((60, 55), (69, 60.4)), ((58, 57), (68.4, 65)), ((51, 61), (53, 78)), ((56, 59), (64.4, 68)), ((54, 60), (58.6, 72))])
    rope(b, [(14, 49), (10, 58), (18, 64.6), (31, 67), (46, 63.4), (56, 56), (53, 46)], 2.7)


def mallet(b: Bust, grip: Pt, top: Pt) -> None:
    """어깨 너머로 멘 떡메. 치는 면에 떡이 묻었다"""
    ln = math.hypot(top[0] - grip[0], top[1] - grip[1])
    ux, uy = (top[0] - grip[0]) / ln, (top[1] - grip[1]) / ln
    vx, vy = -uy, ux  # 나무토막의 축
    deg = math.degrees(math.atan2(vy, vx))
    b.form(b.strand([grip, top], [2.6, 2.6]), WOOD[:4], 2.8, 0, INK, soft=1)
    hl, r = 11.4, 8.2

    def at(s: float, t: float, *k: int) -> tuple[float, ...]:
        return (top[0] + vx * s + ux * t, top[1] + vy * s + uy * t, *k)

    m = area(at(-hl, -r, 1), at(hl, -r, 1), at(hl, r, 1), at(-hl, r, 1)) & INNER
    b.form(m, WOOD, 9, 0.02, INK)
    for t0, s0, s1 in ((2.6, -6, 1), (-1.6, -2, 7), (-4.6, -7, 0), (5, 2, 8)):
        b.line([at(s0, t0), at(s1, t0)], WOOD[1], m)
    for s in (-4.6, 5.4):
        b.line([at(s, -r), at(s + 1.2, 0), at(s, r)], LA[0], m)
        b.line([at(s - 1, -r), at(s + 0.2, 0), at(s - 1, r)], LA[2], m)
    for s in (hl, -hl):
        e = oval(*at(s, 0), 3.4, r, deg) & INNER
        b.form(e, WOOD[2:], 4, 0.2, INK, soft=1)
        if s < 0:
            b.form(oval(*at(s, 0.4), 2.3, r - 2, deg) & e, FLOUR[1:], 3, 0.2, soft=1)


def fist(b: Bust, x: float, y: float) -> None:
    """자루를 쥔, 쌀가루 묻은 손"""
    b.form(oval(x, y, 6.6, 5.8) & INNER, FLOUR, 6, 0.02, INK)
    for u in (-2.8, 0.4, 3.6):
        b.line([(x + u, y - 3.6), (x + u - 0.6, y + 2.4)], IV[0])


def paw(b: Bust, x: float, y: float) -> None:
    """어질어질해 허공을 짚는 손. 손가락 사이에 물갈퀴가 있다"""
    b.form(b.strand([(66, 80), (66, 70), (x + 1, y + 6)], [6, 5.4, 5]) & INNER, PELT, 6, 0, INK)
    b.form(oval(x, y, 6.2, 6) & INNER, FLOUR, 7, 0.04, INK)
    for dx, dy in ((-6, -5.6), (-1, -9), (4.6, -7)):
        b.form(b.strand([(x + dx * 0.4, y + dy * 0.4), (x + dx, y + dy)], [2.6, 2.2]) & INNER, FLOUR, 3, 0.1, IV[0], soft=1)
    b.form(oval(x - 0.4, y + 1, 2.8, 2.3), ROSE[1:], 3, 0.1)


# ---------------------------------------------------------------- 머리
def ear(b: Bust, x: float, y: float, r: float, deg: float, far: bool) -> None:
    m = b.form(oval(x, y, r, r * 0.92, deg), PELT, 6, 0.04, INK)
    b.form(oval(x + (0.8 if far else -0.4), y + 0.8, r * 0.52, r * 0.5, deg), ROSE[:2], 3, -0.1, clip=m)


def skull(b: Bust, h: At) -> Mask:
    pts = ((-15, -17), (0, -19.6), (15, -17), (24, -6), (26, 7), (18, 18), (2, 22), (-13, 20), (-23, 11), (-24, -4))
    m = area(*(h(*q) for q in pts))
    b.form(m, PELT, 15, 0.06, INK)
    # 쌀가루를 뒤집어쓴 볼과 턱. 털끝을 따라 톱니처럼 번진다
    edge = [(-30, 0), (-22, 1), (-19, 4), (-10, 0), (4, 0), (12, 1), (16, 3.4), (20, 5.6, 1), (21, 9), (25, 9, 1), (30, 26, 1), (-30, 26, 1)]
    b.form(area(*(h(*q) for q in edge)) & m, FLOUR, 11, 0.04, soft=2)
    # 정수리의 털결
    for x, y in ((-12, -13), (-8, -10.4), (-4, -13), (-2, -9.4), (-20, -9)):
        b.line([h(x, y), h(x - 1.4, y + 3)], PELT[1], m)
    for x, y in ((19, -9), (22, -5), (20, -1), (23.4, 2)):
        b.line([h(x, y), h(x - 1.6, y + 3)], PELT[0], m)
    # 흩뿌린 쌀가루
    for x, y in ((-10, -15), (-13.4, -11), (-6, -13.6), (-3, -10), (19, -11), (21, -7.4), (17, -5), (-20.6, -12), (-7, -17), (0, -13)):
        i, j = h(x, y)
        b.px(IV[3], (round(i), round(j)))
    return m


def heap(b: Bust, h: At, dizzy: bool) -> None:
    """정수리에 소복한 쌀가루. 어지러우면 한쪽으로 쏟아진다"""
    if dizzy:
        pts = ((-1, -17), (3, -22), (10, -22.6), (17, -18), (22, -10), (21.4, -5), (18.6, -8), (16.6, -4), (13.6, -10), (8, -14))
    else:
        pts = ((-5, -15.6), (-3.4, -20), (1, -23.6), (7, -24.4), (13, -21), (16, -14.6), (12, -13), (9.4, -14.6), (5, -12), (0, -14.6))
    b.form(area(*(h(*q) for q in pts)), FLOUR, 7, 0.06, SK[0], soft=2)


def grin(b: Bust, h: At, clip: Mask) -> None:
    """이를 드러낸 함박웃음"""
    m = area(*(h(*q) for q in ((-22, 4, 1), (-14, 9), (-6, 9), (8, 9), (19.6, 3.4, 1), (18.4, 10.6), (11.4, 17), (-2, 20), (-13.4, 17.6), (-20.4, 11)))) & clip
    b.sep(m, INK)
    b.fill(m, RED[0])
    b.form(oval(*h(-3, 20.4), 9, 3.4), ROSE[1:], 4, 0.1, clip=m)
    teeth = area(*(h(*q) for q in ((-22, 4, 1), (-6, 8), (20, 2.6, 1), (16.4, 10.2), (9, 14.4), (-4, 16), (-14, 14.2), (-20, 9)))) & m
    b.sep(teeth, INK, m)
    b.fill(teeth, WHITE)
    b.fill(teeth & (XX > h(8, 0)[0]), IV[3])
    for x in (-16.6, -11.6, -6, 0, 6, 11.4):
        b.line([h(x, 4), h(x, 15)], IV[1], teeth)
    # 볼을 밀어 올린 입꼬리
    b.line([h(18, 2.2), h(20.4, 2.6), h(21.6, 4.8)], INK, clip)


def reel(b: Bust, h: At, clip: Mask) -> None:
    """힘이 풀려 벌어진 입과 늘어진 혀"""
    m = area(*(h(*q) for q in ((-16, 9), (-6, 9.4), (5, 9), (11, 11), (8, 17), (-3, 19), (-14, 17)))) & clip
    b.sep(m, INK)
    b.fill(m, RED[0])
    for x in (-10.4, -6):
        t = area(h(x - 2, 6, 1), h(x + 2, 6, 1), h(x + 1.8, 13, 1), h(x - 1.8, 13, 1)) & m
        b.sep(t, INK, m)
        b.fill(t, WHITE)
    tongue = b.strand([h(1, 16), h(-1, 21), h(-2, 26)], [4.6, 4.8, 4.2])
    b.form(tongue, ROSE, 5, 0.16, INK, soft=3)


def muzzle(b: Bust, h: At, deg: float) -> None:
    """두툼한 수염 자리와 넓적한 코"""
    for x, rx, ry in ((3.4, 10, 7.2), (-14.4, 8.4, 6.8)):
        b.form(oval(*h(x, 4), rx, ry, deg), FLOUR, 8, 0.06, IV[0], soft=2)
        for i, j in ((-3, 1), (0.6, 3.4), (1.4, -0.4), (4.4, 1.6)):
            u, v = h(x + i, 4 + j)
            b.px(IV[0], (round(u), round(v)))
    b.line([h(-6.4, 4), h(-6.4, 9.6)], INK)
    n = area(*(h(*q) for q in ((-14.4, -5), (-10, -7.6), (-4, -7.6), (1.4, -5), (0.4, -0.6), (-3.6, 2.6), (-6.4, 3.8), (-9.4, 2.6), (-13.4, -0.6))))
    b.form(n, HA[:3], 5, 0.04, INK, soft=2)
    for x in (-10.4, -2.8):
        b.fill(oval(*h(x, -0.2), 1.9, 1.1, deg), INK)
    x, y = (round(v) for v in h(-10, -5.4))
    b.px(ST[3], (x, y), (x + 1, y), (x + 2, y), (x - 1, y + 1), (x, y + 1))


def whisk(b: Otter, h: At, dizzy: bool) -> None:
    for i, y in enumerate((1, 4.4, 7.6)):
        c = IV[2] if i % 2 else WHITE
        d = (y - 4.4) * 1.1
        if dizzy:  # 힘없이 처진다. 든 손에 닿지 않게 짧다
            b.hairs.append(([h(-23, y - 1 + d), h(-28.6, y + 3 + d)], c))
            if i < 2:
                b.hairs.append(([h(14, y - 1 + d * 0.4), h(21, y - 0.4 + d * 0.8), h(28, y + 2 + d * 1.2)], c))
        else:
            b.hairs.append(([h(-20, y), h(-26, y + d * 0.5), h(-32, y + d * 1.3)], c))
            # 맨 아래 가닥은 입꼬리를 가로지르지 않게 볼 바깥에서 시작한다
            b.hairs.append(([h(23, 6.4), h(31, 8.4)] if i == 2 else [h(14, (-1.4, 2)[i]), h(30, (-6, 1)[i])], c))


def star(b: Bust, x: int, y: int) -> None:
    b.grid(x - 3, y - 3, ["...a...", "...b...", ".cbbbc.", "abbwbba", ".cbbbc.", "...b...", "...a..."], {"a": BR[2], "b": BR[3], "c": BR[2], "w": WHITE})


def face(mood: str) -> Otter:
    b = Otter()
    dizzy = mood == "dizzy"
    deg = 12 if dizzy else 0
    h = turn(30, 37, deg) if dizzy else turn(28, 37, deg)
    body(b, not dizzy)
    if not dizzy:
        mallet(b, (4, 71), (57, 18))
    ear(b, *h(-17, -14), 5.8, deg, True)
    ear(b, *h(19, -13.6), 6.4, deg, False)
    m = skull(b, h)
    heap(b, h, dizzy)
    (reel if dizzy else grin)(b, h, m)
    muzzle(b, h, deg)
    near, far = (SPIN, SPIN_FAR) if dizzy else (GLAD, GLAD_FAR)
    x, y = h(9.4, -7.6)
    b.grid(round(x) - 7, round(y) - 7, near, EYE)
    x, y = h(-18, -7)
    b.grid(round(x) - 5, round(y) - 7, far, EYE)
    if dizzy:
        paw(b, 63, 57)
        for x, y in ((8, 13), (24, 7), (46, 7)):
            star(b, x, y)
        # 정수리에서 쏟아지는 쌀가루
        for x, y, r in ((60.6, 18, 2.6), (66, 25, 3.2), (63, 35, 2.5)):
            b.form(oval(x, y, r, r), FLOUR, 3, 0.06, INK, soft=1)
    else:
        fist(b, 12, 63)
    whisk(b, h, dizzy)
    return b


def main() -> None:
    put("millotter", [(m, lambda m=m: face(m)) for m in MOODS], book="faces_watermill")


if __name__ == "__main__":
    main()
