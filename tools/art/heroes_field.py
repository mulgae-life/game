"""사냥터에서 걸어 다니는 네 직업.

- 프레임 48x48. 가로: 서기, 걷기A(왼발 앞), 걷기B(오른발 앞)
- 세로: warrior 삽살개, rogue 고양이, mage 너구리, taoist 토끼 순서로 각각 아래, 위, 오른쪽
- 몸 중심 x=24, 외곽선을 포함한 신발 바닥 y=44
- 부위마다 외곽선을 두른 뒤 뒤에서 앞으로 겹친다
"""
from __future__ import annotations

import math
from collections.abc import Callable, Sequence

from heroes_battle import Pt, flow, tube
from pix import INK, PAL, Cv, off_palette, save, sheet

FW = FH = 48
STAND, STEP_A, STEP_B = 0, 1, 2
SWAY = {STAND: 0, STEP_A: 1, STEP_B: -1}

HAIR, PAPER, ROCK, ROSE = PAL["hair"], PAL["paper"], PAL["rock"], PAL["rose"]
BASE = {"K": INK, "W": "#ffffff", "Q": HAIR[0], "q": HAIR[1], "e": HAIR[2], "r": HAIR[3]}
STEEL = dict(zip("asdfg", PAL["steel"]))
BRASS = dict(zip("wxyz", PAL["brass"]))
RED = dict(zip("hijU", PAL["red"]))
WOOD = dict(zip("tTcC", PAL["dirt"]))
IVORY = dict(zip("5678", PAL["ivory"]))

# 1234는 저마다의 털색이다. 앞발도 이 글자로 찍는다
WAR = {**BASE, **STEEL, **BRASS, **RED, **WOOD, **dict(zip("lmnop", PAL["lacquer"])), **dict(zip("1234", PAPER))}
ROG = {**BASE, **STEEL, **IVORY, **dict(zip("bnmB", PAL["blue"])), **dict(zip("1234", (ROCK[1], *ROCK[3:]))), "R": ROSE[1], "Y": PAL["brass"][3]}
MAG = {**BASE, **BRASS, **RED, **WOOD, **dict(zip("ovpPu", PAL["purple"])), **dict(zip("FGHI", PAL["fire"])),
       **dict(zip("1234", (HAIR[0], *HAIR[:3]))), **dict(zip("ABDE", ROCK[1:5])), "S": ROSE[0], "V": PAL["ivory"][3]}
TAO = {**BASE, **WOOD, **IVORY, **dict(zip("ghjk", PAL["teal"])), **dict(zip("1234", PAL["ivory"])), "N": ROSE[1], "n": ROSE[2]}


def part(rows: Sequence[str], x: int, y: int, legend: dict[str, str], line: str | None = INK) -> Cv:
    """글자 지도 한 부위를 찍고 외곽선을 두른다"""
    widths = {len(r) for r in rows}
    assert len(widths) == 1, f"줄 길이 불일치: {[(i, len(r)) for i, r in enumerate(rows)]} {rows[0]!r}"
    cv = Cv(FW, FH).grid(x, y, rows, legend)
    return cv.outline(line) if line else cv


def fuse(*layers: Cv) -> Cv:
    """여러 조각을 한 층으로 합친다"""
    out = Cv(FW, FH)
    for layer in layers:
        out.paste(layer, 0, 0)
    return out


def stack(*layers: Cv) -> Cv:
    """한 프레임을 이루는 층. costumes.py가 가로채 갈아입히므로 한 그림에서 한 번만 부른다"""
    return fuse(*layers)


def mirror(rows: Sequence[str]) -> list[str]:
    return [r[::-1] for r in rows]


def small(cv: Cv, line: str | None = INK) -> Cv:
    """64칸 도형을 지도 크기로 자른다"""
    out = Cv(FW, FH)
    out.im.paste(cv.im.crop((0, 0, FW, FH)), (0, 0))
    return out.outline(line) if line else out

# ---------------------------------------------------------------- 꼬리

# 뿌리, 흐르는 방향(시작, 끝), 길이. 앞모습에서는 몸 옆으로 끝만 보인다
TAILS: dict[str, tuple[Pt, float, float, float]] = {
    "warrior_down": ((31, 38), 0, -120, 14), "warrior_up": ((24, 38), -20, -190, 13), "warrior_right": ((18, 36), 185, 300, 14),
    "rogue_down": ((29, 38), 20, -130, 20), "rogue_up": ((24, 37), 40, -130, 22), "rogue_right": ((18, 36), 165, 310, 22),
    "mage_down": ((30, 37), 10, -100, 17), "mage_up": ((24, 30), 85, 230, 17), "mage_right": ((18, 36), 170, 270, 17),
    "taoist_up": ((24, 35), 0, 0, 0), "taoist_right": ((16, 35), 0, 0, 0),
}


def tail(name: str, f: int) -> Cv:
    """걸으면 끝이 좌우로 흔들린다"""
    (x, y), d0, d1, ln = TAILS[name]
    who, k = name.split("_")[0], SWAY[f]
    y += abs(k)
    if who == "taoist":
        return small(tube([(x + k, y)], [3.3], PAL["ivory"][1:]))
    path = flow((x, y), d0 + k * 4, d1 + k * 14, ln)
    m = len(path) - 1
    if who == "warrior":
        return small(tube(path, [1.6 + 1.6 * math.sin(math.pi * (0.2 + 0.7 * i / m)) - (i % 2) * 0.4 for i in range(m + 1)], PAPER,
                          tex=lambda t, s, n: n - 1 if (round(t) + round(s)) % 5 == 0 else n))
    if who == "rogue":
        return small(tube(path, [1.5 - 0.3 * i / m for i in range(m + 1)], [ROCK[1], ROCK[3], ROCK[4]], tex=lambda t, _s, n: 0 if int(t) % 5 >= 3 else n))
    # 앞의 두 색은 짙은 띠, 뒤의 두 색은 옅은 털이다
    cv = tube(path, [1.8 + 1.5 * math.sin(math.pi * (0.1 + 0.8 * i / m)) for i in range(m + 1)], [HAIR[0], HAIR[1], ROCK[3], ROCK[4]],
              tex=lambda t, _s, n: n // 2 + (0 if int(t) % 6 >= 4 or t > ln - 2 else 2))
    return small(tube(path[2:4], [2.3, 2.3], PAL["red"][:3], flat=True, into=cv))

# ---------------------------------------------------------------- 전사

W_HEAD_F = [
    ".....sdfdss....",
    "...sdfggfdss...",
    "..sdfggfdddss..",
    ".sdfggfddddsss.",
    ".sdfgfdddddssa.",
    "sddffddddddsssa",
    "xyzzyyyyyyyyxxw",
    "wxxxxxxxxxxxwww",
    "..13243423231..",
    "..24143431421..",
    "..3WK44444WK2..",
    "..3KK44444KK2..",
    "..3444KKK4432..",
    "..2444KKK4431..",
    "...33KUUUK32...",
    "...2.23U32.1...",
]
W_EAR = [
    ".cT.",
    "ccT.",
    "ccT.",
    "ccT.",
    "ccTt",
    "cTTt",
    "cTTt",
    ".Tt.",
]
W_TUFT_F = [
    "...Uj..",
    ".Ujjjj.",
    "Ujjjjii",
    "jjjiiih",
    ".jiihh.",
]
W_HEAD_B = [
    ".....sdfdss....",
    "...sdfggfdss...",
    "..sdfggfdddss..",
    ".sdfggfddddsss.",
    ".sdfgfdddddssa.",
    "sddffddddddsssa",
    "xyzzyyyyyyyyxxw",
    "wxxxxxxxxxxxwww",
    "..13243423231..",
    "..24143431421..",
    "..34243412431..",
    "..24342431321..",
    "..13432342321..",
    "..2.3142.3121..",
    "....2.31..2....",
]
W_HEAD_S = [
    "....sdfddss.....",
    "..sdfggfddss....",
    ".sdfggfddddss...",
    ".sdfgfdddddsss..",
    "sdfggfdddddssa..",
    "sdffddddddddssa.",
    "xyzzyyyyyyyyyxx.",
    "wxxxxxxxxxxxxww.",
    ".12...4314231...",
    ".231..3431423...",
    ".121..4444WK3...",
    ".232..4444KK34KK",
    ".121..344444444K",
    "..21..2434444443",
    "...1...2344KKKK.",
    "........1323UU2.",
    ".........2.1.1..",
]
W_EAR_S = [
    ".ccTt",
    "cccTt",
    "ccTTt",
    "ccTTt",
    "ccTTt",
    "cTTTt",
    "cTTt.",
    ".Tt..",
]
W_PAD_L = [
    "..dffd.",
    ".dfgfds",
    "dffddds",
    "xyyyyxw",
    "dfdddss",
    ".sssaa.",
]
W_PAD_R = [
    ".dfdds.",
    "ddfddss",
    "ddddssa",
    "xyyyxxw",
    "dddsssa",
    ".sssaa.",
]
W_ARM = [
    "mnm.",
    "nnnm",
    "nnnm",
    "dfds",
    "dfds",
    "ssaa",
    "3443",
    "2332",
]
W_LEGS = {"cloth": ("T", "t"), "boot": ("r", "e", "q")}


def scales(mask: Sequence[str], x: int, y: int, light_to: int, dark_from: int) -> Cv:
    """비늘 갑옷. 세 줄이 비늘 한 단이고, 단마다 반 칸씩 어긋난다"""
    cv = Cv(FW, FH)
    c = PAL["lacquer"]
    tones = [(c[4], c[3], c[1]), (c[3], c[2], c[1]), (c[2], c[2], c[0])]
    for j, row in enumerate(mask):
        band, r = divmod(j, 3)
        for i, ch in enumerate(row):
            if ch == ".":
                continue
            side = 0 if i < light_to else 2 if i >= dark_from else 1
            seam = (i + band * 2) % 4 == 3
            tone = tones[side][r]
            if seam and r < 2:
                tone = tones[side][min(r + 1, 2)] if r == 0 else c[1]
            cv.px(x + i, y + j, tone)
    return cv


def leg(x: int, top: int, bottom: int, cloth: Sequence[str], boot: Sequence[str], legend: dict[str, str], w: int = 5, toe: int = 0) -> Cv:
    """앞뒤로 본 다리 하나. bottom은 신발 마지막 줄, toe는 신발 코의 좌우 치우침"""
    cv = Cv(FW, FH)
    lit, dark = (legend[k] for k in cloth)
    b_lit, b_mid, b_dark = (legend[k] for k in boot)
    ankle = bottom - 3
    cv.rect(x, top, w, ankle - top + 1, lit).rect(x + w - 2, top, 2, ankle - top + 1, dark)
    cv.rect(x, ankle, w, 4, b_mid).rect(x + w - 1, ankle, 1, 4, b_dark)
    cv.rect(x, ankle, w - 1, 1, b_lit).rect(x + 1, ankle + 1, 1, 2, b_lit)
    cv.rect(x, bottom, w, 1, b_dark)
    if toe:
        cv.rect(x + (w if toe > 0 else -1), bottom - 1, 1, 2, b_dark if toe > 0 else b_mid)
    return cv.outline()


def warrior_down(f: int) -> Cv:
    d = 0 if f == STAND else 1
    lb, rb = {STAND: (43, 43), STEP_A: (41, 43), STEP_B: (43, 41)}[f]
    la, ra = {STAND: (0, 0), STEP_A: (1, -1), STEP_B: (-1, 1)}[f]
    sword = part(W_HILT, 10, 14 + d, WAR)
    # 늘어진 귀는 걸을 때 발 딛는 쪽만 들썩인다
    head = fuse(part(W_HEAD_F, 17, 8 + d, WAR), part(W_EAR, 15 - (f == STEP_A), 16 + d, WAR), part(mirror(W_EAR), 30 + (f == STEP_B), 16 + d, WAR))
    torso = scales(["..#########..", ".###########.", "#############", "#############", "#############", "#############", "#############", ".###########.", ".###########."], 18, 22 + d, 4, 10).outline()
    skirt = scales([".#############.", "###############", "###############", "###############", "######...######"], 17, 33 + d, 5, 11).outline()
    belt = part(["xyyyyzzzyyxxw", "wxxxxyyyxxwww"], 18, 31 + d, WAR)
    return stack(
        tail("warrior_down", f),
        sword,
        leg(18, 36, lb, *W_LEGS.values(), WAR, toe=-1),
        leg(25, 36, rb, *W_LEGS.values(), WAR, toe=1),
        part(W_ARM, 14, 27 + d + la, WAR),
        part(mirror(W_ARM), 31, 27 + d + ra, WAR),
        skirt,
        torso,
        belt,
        part(W_PAD_L, 14, 22 + d, WAR),
        part(W_PAD_R, 28, 22 + d, WAR),
        part(W_TUFT_F, 21, 4 + d, WAR),
        head,
    )

W_HILT = [
    "xy.....",
    "wxT....",
    "..cTt..",
    "...cTty",
    "....cyx",
    "....yxw",
    "...yx..",
]
W_BLADE = [
    ".............gfds",
    "............gffds",
    "...........gffds.",
    "..........gffds..",
    ".........gffds...",
    "........gffds....",
    ".......gffds.....",
    "......gffds......",
    ".....gffds.......",
    "....gffds........",
    "...gffds.........",
    "..gffds..........",
    ".gffds...........",
    ".ffds............",
    ".fd..............",
]


def warrior_up(f: int) -> Cv:
    d = 0 if f == STAND else 1
    lb, rb = {STAND: (43, 43), STEP_A: (41, 43), STEP_B: (43, 41)}[f]
    la, ra = {STAND: (0, 0), STEP_A: (1, -1), STEP_B: (-1, 1)}[f]
    torso = scales(["..#########..", ".###########.", "#############", "#############", "#############", "#############", "#############", ".###########.", ".###########."], 18, 22 + d, 4, 10).outline()
    skirt = scales([".#############.", "###############", "###############", "###############", "#######.#######"], 17, 33 + d, 5, 11).outline()
    head = fuse(part(W_HEAD_B, 17, 8 + d, WAR), part(W_EAR, 15 - (f == STEP_A), 16 + d, WAR), part(mirror(W_EAR), 30 + (f == STEP_B), 16 + d, WAR))
    return stack(
        leg(18, 36, lb, *W_LEGS.values(), WAR),
        leg(25, 36, rb, *W_LEGS.values(), WAR),
        part(W_ARM, 14, 27 + d + la, WAR),
        part(mirror(W_ARM), 31, 27 + d + ra, WAR),
        skirt,
        torso,
        part(["xyyyyyyyyyxxw", "wxxxxxxxxxwww"], 18, 31 + d, WAR),
        part(W_PAD_L, 14, 22 + d, WAR),
        part(W_PAD_R, 28, 22 + d, WAR),
        part(W_BLADE, 17, 20 + d, WAR),
        part(mirror(W_HILT), 32, 14 + d, WAR),
        tail("warrior_up", f),
        part(W_TUFT_F, 21, 4 + d, WAR),
        head,
    )

SIDE_LEG = {
    # A 바지 밝음, B 바지 어두움 / 1 2 3 목 부분 / 4 5 6 신발
    "stand": (0, ["AAAB...", "AAAB...", "1123...", "2123...", "24455..", "444555.", "666666."]),
    "front": (0, ["AAAB......", ".AAAB.....", "..1123....", "...1123...", "...244555.", "....444555", "....66666."]),
    "back": (-5, ["....AAAB", "...AAAB.", "..1123..", ".1123...", "4423....", "4445....", ".6455..."]),
}


def side_leg(kind: str, x: int, top: int, tones: str, legend: dict[str, str], far: bool = False) -> Cv:
    """오른쪽을 보는 다리. tones는 바지 2, 목 3, 신발 3단계 글자. 먼 다리는 한 단계 어둡다"""
    a, b, l, m, k, s1, s2, s3 = tones
    if far:
        a, l, m, s1, s2 = b, m, k, s2, s3
    ox, rows = SIDE_LEG[kind]
    table = str.maketrans({"A": a, "B": b, "1": l, "2": m, "3": k, "4": s1, "5": s2, "6": s3})
    return part([r.translate(table) for r in rows], x + ox, top, legend)


def side_legs(f: int, x: int, top: int, tones: str, legend: dict[str, str]) -> list[Cv]:
    """[먼 다리, 가까운 다리]. 오른쪽을 보므로 먼 쪽이 왼발이다"""
    if f == STAND:
        return [side_leg("stand", x + 4, top, tones, legend, True), side_leg("stand", x, top, tones, legend)]
    far, near = ("front", "back") if f == STEP_A else ("back", "front")
    return [side_leg(far, x + 2, top, tones, legend, True), side_leg(near, x + 2, top, tones, legend)]

W_ARM_S = {
    STAND: ["nnnm.", "nnnm.", "nnnm.", "dfds.", "dfds.", "ssaa.", "3443.", "2332."],
    STEP_A: ["nnnm...", ".nnnm..", "..nnnm.", "...dfds", "...dfds", "...ssa3", "....344", "....233"],
    STEP_B: ["...nnnm", "..nnnm.", ".nnnm..", "dfds...", "dfds...", "ssaa...", "344....", "233...."],
}
W_SWORD_SIDE = [
    ".....xy.",
    ".....Tw.",
    ".....cT.",
    ".....cT.",
    "...yyyyx",
    "...gfds.",
    "...gfds.",
    "...gfds.",
    "..gfds..",
    "..gfds..",
    "..gfds..",
    ".gfds...",
    ".gfds...",
    ".gfds...",
    "gfds....",
    "gfds....",
    "ffs.....",
    "fd......",
]


def warrior_right(f: int) -> Cv:
    d = 0 if f == STAND else 1
    torso = scales([".########..", "##########.", "###########", "###########", "###########", "###########", "###########", "###########", ".##########"], 18, 22 + d, 3, 8).outline()
    skirt = scales([".###########.", "#############", "#############", "#############", "######.######"], 17, 33 + d, 4, 10).outline()
    ax = {STAND: 21, STEP_A: 22, STEP_B: 17}[f]
    return stack(
        tail("warrior_right", f),
        *side_legs(f, 20, 37, "TtreqreQ", WAR),
        skirt,
        torso,
        part(["xyyyyyyyyzx", "wxxxxxxxxyw"], 18, 31 + d, WAR),
        part(W_SWORD_SIDE, 10, 15 + d, WAR),
        part(W_ARM_S[f], ax, 27 + d, WAR),
        part(W_PAD_L, 19, 22 + d, WAR),
        part(W_TUFT_F, 20, 4 + d, WAR),
        fuse(part(W_HEAD_S, 17, 8 + d, WAR), part(W_EAR_S, 20 - SWAY[f], 16 + d, WAR)),
    )

# ---------------------------------------------------------------- 도적

R_HEAD_F = [
    "..n.........n..",
    ".nRn.......nRb.",
    ".nRRn.nnn.nRRb.",
    ".nRRnnmmnnnRRb.",
    ".nnnmmnnnnnnnb.",
    "nnmmnnnnnnnnnbb",
    "nmmnnnnnnnnnbbb",
    "nnnnnnnnnnnnbbb",
    "bbbbbbbbbbbbbbb",
    ".1323132313231.",
    ".2KKK33333KKK2.",
    "13YKY33333YKY21",
    ".3YKY38883YKY2.",
    "13338888888321.",
    "..23888R88832..",
    "...288K8K882...",
]
R_KNOT_F = [
    "...nmn",
    ".nmnnb",
    "nnbb..",
    "nnnn..",
    ".bnmn.",
    "..bnnb",
    "...bb.",
]
R_HEAD_B = [
    "..n.........n..",
    ".nmn.......nnb.",
    ".nmnn.nnn.nnnb.",
    ".nnnnnmmnnnnnb.",
    ".nnnmmnnnnnnnb.",
    "nnmmnnnnnnnnnbb",
    "nmmnnnnnnnnnbbb",
    "nnnnnnnnnnnnbbb",
    "bbbbbbbbbbbbbbb",
    ".bbnnnnnnnnbbb.",
    ".33bbnnnnbb322.",
    "1333bbbbbb33221",
    ".3331133311322.",
    "13333333333321.",
    "..23311311322..",
    "...222222221...",
]
R_KNOT_B = [
    "..nmn..",
    "..mnb..",
    ".nmbmn.",
    ".nm.nnb",
    "nmn.nnb",
    "nnb..nb",
    "nb...b.",
]
R_HEAD_S = [
    "...n......n.....",
    "..nRn....nnb....",
    "..nRRn..nnnb....",
    ".nnRRnmmnnnb....",
    ".nnnnmmnnnnnb...",
    "nnnmmnnnnnnnnb..",
    "nnmmnnnnnnnnnbb.",
    "nnnnnnnnnnnnnbb.",
    "bbbbbbbbbbbbbbb.",
    "bnnnb3132313231.",
    ".bnb33313333KKK.",
    "..b31333333YYK3.",
    "...1331333388K8R",
    "...333133388888.",
    "....2333338888K.",
    ".....2223388KK..",
    ".......22288....",
]
R_KNOT_S = [
    "..nmnn",
    ".nmnnb",
    "..bbnn",
    ".nmnnb",
    "nmnb..",
    "nnb...",
    ".b....",
]
R_SCARF_F = [
    ".nmmmmnnnnb.",
    "nmmnnnnmnnbb",
    "bnnmmmnnnnbb",
    ".bbnnnnnbbb.",
]
R_TORSO_F = [
    "..qqqqqqqqq..",
    ".qeqqqqqqqQQ.",
    ".qeqqqqqqQQQ.",
    ".qeeqqqqQqQQ.",
    ".qqeqqqQqqQQ.",
    "..qqqqQqqQQ..",
    "..665655555..",
    "..qqqqQqqqQ..",
    ".qeqqqQqqqQQ.",
    ".qeqqqQqqqQQ.",
    "qqqqqQQqqqqQQ",
]
R_ARM = [
    "eqq.",
    "eqqQ",
    "qqqQ",
    "qqQQ",
    "7665",
    "6655",
    "3443",
    "2332",
]
R_DAGGER = ["wxw", "gfs", "gfs", "gfs", "fds", ".d."]


def rogue_leg(x: int, top: int, bottom: int, lean: int) -> Cv:
    """무릎을 굽혀 벌린 다리. 정강이에 회색 각반, 검은 신"""
    cv = Cv(FW, FH)
    top -= 2
    q, dk = PAL["hair"][1], PAL["hair"][0]
    g = PAL["ivory"]
    shin = bottom - 6
    cv.rect(x, top, 5, shin - top, q).rect(x + 3, top, 2, shin - top, dk)
    for i, y in enumerate(range(shin, bottom - 1)):
        cv.rect(x + lean, y, 4, 1, g[1] if i % 2 == 0 else g[0]).px(x + lean + 3, y, g[0])
        if i % 2 == 0:
            cv.px(x + lean, y, g[2])
    cv.rect(x + lean + min(0, lean), bottom - 1, 5, 1, PAL["hair"][2]).rect(x + lean + min(0, lean), bottom, 5, 1, dk)
    return cv.outline()


def rogue_dagger(x: int, y: int, flip: bool = False) -> Cv:
    leg_ = {**ROG, **BRASS}
    return part(mirror(R_DAGGER) if flip else R_DAGGER, x, y, leg_)


def rogue_down(f: int) -> Cv:
    d = 0 if f == STAND else 1
    lb, rb = {STAND: (43, 43), STEP_A: (41, 43), STEP_B: (43, 41)}[f]
    la, ra = {STAND: (0, 0), STEP_A: (1, -1), STEP_B: (-1, 1)}[f]
    end = {STAND: ["mn..", "nmn.", ".nnb", ".nnb", "..bb"], STEP_A: ["mnn.", "nmnn", ".bnb", "..bb", "...."], STEP_B: ["mn..", "nmn.", ".nnb", "..nb", "..bb"]}[f]
    return stack(
        tail("rogue_down", f),
        part(end, 32, 23 + d, ROG),
        rogue_leg(18, 35, lb, -1),
        rogue_leg(25, 35, rb, 1),
        rogue_dagger(14, 33 + d + la),
        rogue_dagger(32, 33 + d + ra, True),
        part(R_TORSO_F, 18, 24 + d, ROG),
        part(R_ARM, 15, 26 + d + la, ROG),
        part(mirror(R_ARM), 30, 26 + d + ra, ROG),
        part(R_KNOT_F, 31, 12 + d, ROG),
        part(R_HEAD_F, 17, 7 + d, ROG),
        part(R_SCARF_F, 18, 23 + d, ROG),
    )


def rogue_up(f: int) -> Cv:
    d = 0 if f == STAND else 1
    lb, rb = {STAND: (43, 43), STEP_A: (41, 43), STEP_B: (43, 41)}[f]
    la, ra = {STAND: (0, 0), STEP_A: (1, -1), STEP_B: (-1, 1)}[f]
    end = {
        STAND: ["nmnn..", "bnmnn.", ".nmnn.", ".nmnb.", ".bnmnb", "..nmnb", "..bnbb", "...bb."],
        STEP_A: ["nmnn..", "bnmnn.", "..nmnn", "..nmnb", "..bnmb", "...nmb", "...bnb", "....b."],
        STEP_B: ["nmnn..", "bnmnn.", ".nmnb.", ".nmnb.", "nmnb..", "nmnb..", "bnb...", ".b...."],
    }[f]
    back = [r.replace("Qq", "qq") if i != 6 else r for i, r in enumerate(R_TORSO_F)]
    return stack(
        rogue_leg(18, 35, lb, -1),
        rogue_leg(25, 35, rb, 1),
        rogue_dagger(14, 33 + d + la),
        rogue_dagger(32, 33 + d + ra, True),
        part(R_ARM, 15, 26 + d + la, ROG),
        part(mirror(R_ARM), 30, 26 + d + ra, ROG),
        part(back, 18, 24 + d, ROG),
        tail("rogue_up", f),
        part(R_HEAD_B, 17, 7 + d, ROG),
        part(R_SCARF_F, 18, 23 + d, ROG),
        part(end, 24, 26 + d, ROG),
        part(R_KNOT_B, 21, 14 + d, ROG),
    )

R_ARM_S = {
    STAND: ["eqqQ.", "eqqQ.", "qqqQ.", ".qqQQ", ".7665", ".6655", "..344", "..233"],
    STEP_A: ["eqqQ...", ".eqqQ..", "..qqqQ.", "...7665", "...6655", "....344", "....233"],
    STEP_B: ["..eqqQ", ".eqqQ.", ".qqqQ.", "7665..", "6655..", "344...", "233..."],
}
R_TAIL_S = {
    STAND: ["....mnnn", "..mmnnnb", "mmnnnbb.", "nnnbb...", "bb......"],
    STEP_A: ["mm...nnn", "nnmmmnnb", ".bnnnnbb", "...bbb..", "........"],
    STEP_B: ["......nn", ".mmmnnnb", "mnnnnnbb", "nnb.bb..", "bb......"],
}


def rogue_right(f: int) -> Cv:
    d = 0 if f == STAND else 1
    torso = [
        "..qqqqqqq..",
        ".qeqqqqqqQ.",
        ".qeqqqqqqQQ",
        ".qeeqqqqqQQ",
        ".qqeqqqqqQQ",
        "..qqqqqqqQQ",
        "..QQQQQQQQ.",
        "..qqqqqqqQ.",
        ".qeqqqqqqQQ",
        "qqeqqqqqqQQ",
        "qqeqqqqqqQQ",
        "qqqqqqqqqQQ",
    ]
    ax, hx = {STAND: (21, 24), STEP_A: (22, 27), STEP_B: (17, 17)}[f]
    hy = 34 if f == STAND else 33
    return stack(
        tail("rogue_right", f),
        part(R_TAIL_S[f], 10, 23 + d, ROG),
        *side_legs(f, 20, 37, "qQ765eqQ", ROG),
        part(torso, 18, 24 + d, ROG),
        rogue_dagger(hx, hy + d, f != STEP_B),
        part(R_ARM_S[f], ax, 26 + d, ROG),
        part(R_KNOT_S, 13, 12 + d, ROG),
        part(R_HEAD_S, 18, 7 + d, ROG),
        part(R_SCARF_F, 19, 23 + d, ROG),
    )

# ---------------------------------------------------------------- 주술사

M_HEAD_F = [
    "..qq.........qq..",
    ".qSSq.......qSSq.",
    ".qSSqBBDDDBBqSSq.",
    ".qqBBDDEEEDDBBqq.",
    "..ABDEEEEEEEDBA..",
    ".ABDEEEEEEEEEDBA.",
    ".ABDEEEEEEEEEDBA.",
    "ABDVVVEEEEEVVVDBA",
    "ABVVqqqEEEqqqVVBA",
    "ABVqqWKqEqWKqqVBA",
    "ABVqqKKqVqKKqqVBA",
    ".AVqqqqVVVqqqqVA.",
    ".ABVqqVKKKVqqVBA.",
    "..ABVVVKKKVVVBA..",
    "...ABVKVVVKVBA...",
    "....AVVKKKVVA....",
    ".....AAVVVAA.....",
]
M_HEAD_B = [
    "..qq.........qq..",
    ".qeqq.......qqqq.",
    ".qeqqBBDDDBBqqqq.",
    ".qqBBDDEEEDDBBqq.",
    "..ABDEEEEEEDDBA..",
    ".ABDEEEEEEEDDBBA.",
    ".ABDEEEEEEEDDBBA.",
    "ABDDEEEEEEDDDBBAA",
    "ABDDDEEEDDDDDBBAA",
    "VBDDDDDBDDDDBBBAV",
    "VVBDDDDBDDDBBBAVV",
    ".VVBDDBBBDDBBAVV.",
    ".AVBBBBABBBBBAVA.",
    "..AABBBABBBBAAA..",
    "...AAABBBBBAAA...",
    ".....AAAAAAA.....",
]
M_HEAD_S = [
    "...qq.....qq.....",
    "..qSSq...qqqq....",
    "..qSSqBBDqqqq....",
    "..qqqBDDEEDqqB...",
    "..ABDDEEEEEEDB...",
    ".ABDDEEEEEEEEDB..",
    ".ABDEEEEEEEEEEB..",
    "ABDDEEEEEEVVVVD..",
    "ABDDEEEEVVqqqqV..",
    "ABBDDEEVqqqWKqV..",
    "ABBDDDVqqqqKKqVV.",
    "AABDDDVqqqqqqVVKK",
    ".AABDDDVqqqqVVVKK",
    ".AABBDDVVVVVVVVV.",
    "..AABBDDVVVVKKK..",
    "....AABBDVVVVV...",
    "......AAABBB.....",
]

M_BODY_F = {
    STAND: [
        ".....pP4344pv.....",
        "...pPPPp43pvpvv...",
        "...pPPPpp3vvppvv..",
        "...pPPppppvppvvv..",
        "...pPppppvpppvvv..",
        "....pppppvpppvv...",
        "....xyyyyzyyyxw...",
        "....wxxxxyxxxww...",
        "...pPPppvyppvpvv..",
        "...pPPppvyppvpvv..",
        "...pPPppvyppvppvo.",
        "..pPPpppvppppvpvo.",
        "..pPPppvpppppvpvo.",
        "..pPPppvpppppvpvvo",
        ".pPPpppvppppppvpvo",
        ".pPPpppvppppppvpvo",
        ".vpppppvpppppvvvvo",
        "..vvvvvovvvvvooo..",
    ],
}
M_BODY_F[STEP_A] = M_BODY_F[STAND][:10] + [
    "...pPPppvyppvpvv..",
    "...pPPppvppppvpvo.",
    "..pPPpppvppppvppvo",
    "..pPPppvppppppvpvo",
    "..pPPppvppppppvppv",
    "..vpPppvppppppvpvo",
    "...vvvvopppppvvvo.",
    ".......vvvvvooo...",
]
M_BODY_F[STEP_B] = M_BODY_F[STAND][:10] + [
    "...pPPppvyppvpvv..",
    "..pPPpppvppppvpv..",
    ".pPPppppvppppvpvo.",
    ".pPPppppvpppvppvo.",
    "pPPpppppvpppvppvo.",
    ".pPPppppvpppvpvvo.",
    ".vpppppvovvvvvoo..",
    "...vvvvvoo........",
]
M_SLEEVE_L = [
    "...pPp",
    "..pPPp",
    "..pPpp",
    ".pPPpv",
    ".pPppv",
    "pPPppv",
    "pPpppv",
    "pppvvo",
    ".voo..",
]
M_SLEEVE_R = [
    "ppv...",
    "pppv..",
    "vppv..",
    "vpppv.",
    "vpppv.",
    "vppppv",
    "vpppvo",
    "ovvvvo",
    "..ooo.",
]


def staff(x: int, y: int, length: int) -> Cv:
    """붉은 구슬이 박힌 나무 지팡이. 갈라진 가지가 구슬을 감싼다"""
    head = [
        "..GGF..",
        ".GIHGF.",
        "cGHHGFt",
        "cGGGFFt",
        "cTFFFTt",
        ".cTTTt.",
        "..cTt..",
    ]
    shaft = ("..cT...", "..cT...", "..Tt...")
    return part(head + [shaft[i % 3] for i in range(length - 7)], x, y, MAG)


def shoe(x: int, y: int, c: tuple[str, str], w: int = 5) -> Cv:
    """자락 밑으로 나온 신발 코"""
    return Cv(FW, FH).rect(x, y, w, 2, c[0]).rect(x, y + 1, w, 1, c[1]).outline()

M_SHOE = (PAL["red"][1], PAL["red"][0])


def mage_down(f: int) -> Cv:
    d = 0 if f == STAND else 1
    ly, ry = {STAND: (42, 42), STEP_A: (40, 42), STEP_B: (42, 40)}[f]
    la, ra = {STAND: (0, 0), STEP_A: (1, -1), STEP_B: (0, 1)}[f]
    return stack(
        tail("mage_down", f),
        shoe(18, ly, M_SHOE),
        shoe(25, ry, M_SHOE),
        part(M_BODY_F[f], 15, 23 + d, MAG),
        part(M_SLEEVE_R, 29, 25 + d + ra, MAG),
        part(M_SLEEVE_L, 14, 25 + d + la, MAG),
        staff(10, 9 + d + la, 34 - d - la),
        part(["344", "443", "332"], 11, 30 + d + la, MAG),
        part(M_HEAD_F, 16, 6 + d, MAG),
    )


def no_collar(rows: Sequence[str]) -> list[str]:
    """앞섶을 지워 등판으로 바꾼다"""
    out = [r for r in rows]
    out[0] = out[0].replace("4344", "pppp")
    out[1] = out[1].replace("43p", "ppp")
    out[2] = out[2].replace("3", "p")
    return [r.replace("yp", "pp") if 8 <= i <= 10 else r for i, r in enumerate(out)]


def mage_up(f: int) -> Cv:
    d = 0 if f == STAND else 1
    ly, ry = {STAND: (42, 42), STEP_A: (40, 42), STEP_B: (42, 40)}[f]
    la, ra = {STAND: (0, 0), STEP_A: (1, -1), STEP_B: (-1, 1)}[f]
    return stack(
        staff(32, 9 + d + ra, 34 - d - ra),
        shoe(18, ly, M_SHOE),
        shoe(25, ry, M_SHOE),
        part(no_collar(M_BODY_F[f]), 15, 23 + d, MAG),
        part(M_SLEEVE_L, 14, 25 + d + la, MAG),
        part(M_SLEEVE_R, 29, 25 + d + ra, MAG),
        tail("mage_up", f),
        part(M_HEAD_B, 16, 6 + d, MAG),
    )

M_BODY_S = {
    STAND: [
        "....pppp43...",
        "...pPPppp3v..",
        "..pPPpppppvv.",
        "..pPPppppppv.",
        "..pPpppppppv.",
        "..pppppppppv.",
        "..xyyyyyyyzx.",
        "..wxxxxxxxyw.",
        "..pPPppvppyv.",
        "..pPPppvppyv.",
        ".pPPpppvppyvo",
        ".pPPppvpppyvo",
        ".pPPppvppppvo",
        "pPPpppvppppvo",
        "pPPppvpppppvo",
        "pPPppvpppppvo",
        "vppppvppppvvo",
        ".vvvvvvvvvoo.",
    ],
    STEP_A: [
        "....pppp43....",
        "...pPPppp3v...",
        "..pPPpppppvv..",
        "..pPPppppppv..",
        "..pPpppppppv..",
        "..pppppppppv..",
        "..xyyyyyyyzx..",
        "..wxxxxxxxyw..",
        "..pPPppvppyv..",
        "..pPPppvppyv..",
        ".pPPpppvppyyv.",
        ".pPPppvppppyvo",
        "pPPpppvppppyvo",
        "pPPppvpppppppv",
        "pPPppvpppppppv",
        "vpPppvppppppvo",
        ".vvvvovvvvvvo.",
    ],
    STEP_B: [
        "....pppp43....",
        "...pPPppp3v...",
        "..pPPpppppvv..",
        "..pPPppppppv..",
        "..pPpppppppv..",
        "..pppppppppv..",
        "..xyyyyyyyzx..",
        "..wxxxxxxxyw..",
        "..pPPppvppyv..",
        "..pPPpppvpyv..",
        ".pPPppppvpyvo.",
        ".pPPpppppvpyvo",
        "pPPppppppvpyvo",
        "pPPpppppppvppv",
        "vpPpppppppvppv",
        ".vvppppppvvpvo",
        "...vvvvvvoovo.",
    ],
}
M_SLEEVE_S = {
    STAND: ["pPpv...", "pPppv..", "pPpppv.", "ppPppv.", ".pPpppv", ".pPpppv", ".vppppv", "..vvvoo"],
    STEP_A: ["pPpv....", "pPppv...", "ppPppv..", ".pPpppv.", ".ppPpppv", "..pPpppv", "..vppppv", "...vvvoo"],
    STEP_B: ["pPpv...", "pPppv..", "pPpppv.", "ppPppv.", "pPpppv.", "pPppppv", "vppppvo", ".vvvoo."],
}


def mage_right(f: int) -> Cv:
    d = 0 if f == STAND else 1
    dx = 0 if f == STAND else -1
    # 발: 먼 쪽(왼발), 가까운 쪽(오른발)
    (fx, fy), (nx, ny) = {STAND: ((25, 42), (21, 42)), STEP_A: ((28, 42), (17, 41)), STEP_B: ((18, 41), (27, 42))}[f]
    sx = {STAND: 0, STEP_A: 1, STEP_B: 0}[f]
    return stack(
        tail("mage_right", f),
        shoe(fx, fy, (PAL["red"][0], PAL["red"][0])),
        shoe(nx, ny, M_SHOE),
        part(M_BODY_S[f], 18 + dx, 23 + d, MAG),
        part(M_SLEEVE_S[f], 23, 25 + d, MAG),
        staff(32 + sx, 9 + d, 34 - d),
        part(["34444", "44443", "33332"], 31 + sx, 30 + d, MAG),
        part(M_HEAD_S, 16, 6 + d, MAG),
    )

# ---------------------------------------------------------------- 도사

T_HEAD_F = [
    ".....reeqq.....",
    "....reeqqqQ....",
    "...88QQQQQ88...",
    ".8WW888888887..",
    ".8W88888888887.",
    "8W8888888888877",
    "888WK88888WK887",
    "888KK88888KK887",
    "788KK88888KK877",
    "7nn888NNN888nn7",
    ".7n8888N8888n7.",
    "..778KK8KK877..",
    "...667777766...",
]
T_HEAD_B = [
    ".....reeqq.....",
    "....reeqqqQ....",
    "...88QQQQQ88...",
    ".8WW888888887..",
    ".8W88888888887.",
    "8WW88888888877.",
    "8W8888888888877",
    "888888888888777",
    "888888888887777",
    "788888888877776",
    ".7888888777776.",
    "..77777777766..",
    "...667777666...",
]
T_HEAD_S = [
    ".......reqq....",
    "......reqqqQ...",
    "....88QQQQQ8...",
    "..8WW88888888..",
    ".8WW8888888888.",
    ".8W888888888888",
    "7888888888WK888",
    "7888888888KK888",
    "7788888888KK88N",
    "778888888nn888N",
    ".778888888888K.",
    "..777888888KK..",
    "....66777777...",
]
# 분홍 속이 보이는 귀와 뒤에서 본 귀
T_EAR = [
    ".87..",
    "8887.",
    "8n87.",
    "8nn7.",
    "8nn87",
    "8nnN7",
    ".8nN7",
    ".8nN7",
    "..8N7",
    "..887",
    "..887",
]
T_EAR_B = [
    ".87..",
    "8887.",
    "88877",
    "W8887",
    "W8887",
    "W8887",
    ".8887",
    ".8887",
    "..887",
    "..877",
    "..877",
]
T_EAR_S = [
    ".87....",
    "8887...",
    "8n887..",
    "8nn87..",
    ".8nn87.",
    ".8nn87.",
    "..8nn87",
    "..8nN87",
    "...8N87",
    "...8887",
    "....887",
]


def ears(rows: Sequence[str], f: int, d: int) -> Cv:
    """앞과 뒤에서 본 두 귀. 걸으면 한쪽씩 벌어진다"""
    return fuse(part(rows, 17 - (f == STEP_A), 2 + d, TAO), part(mirror(rows), 27 + (f == STEP_B), 2 + d, TAO))


T_BODY_F: dict[int, list[str]] = {}
T_BODY_F[STAND] = [
    ".....QQ4343QQ.....",
    "...788QQ43QQ776...",
    "...8888QQQQ7776...",
    "...88877QQ77766...",
    "...8877QQ777766...",
    "...887QQ7777766...",
    "....jjjjjjjjhh....",
    "....hhhhjjhhhg....",
    "...8887jj677766...",
    "...88877jh77766...",
    "...88877jh777666..",
    "..888877jh7767766.",
    "..8887777h7767766.",
    "..888776777776766.",
    ".88887767777767766",
    ".88887767777767766",
    ".78877767777766766",
    "..76666666666655..",
]
T_BODY_F[STEP_A] = T_BODY_F[STAND][:10] + [
    "...88877jh77766...",
    "...888776jh77666..",
    "..8888776jh7767766",
    "..8887767777776776",
    "..8887767777776776",
    "..7887767777776766",
    "...666657777766665",
    ".......5666666655.",
]
T_BODY_F[STEP_B] = T_BODY_F[STAND][:10] + [
    "...88877jh77766...",
    "..88887jh7776766..",
    ".88887jh77776766..",
    ".888877677776776..",
    "8888777677776776..",
    "7888777677776766..",
    ".78777776566665...",
    "..666666655.......",
]
T_SLEEVE_L = [
    "...887",
    "..8887",
    "..8877",
    ".88877",
    ".88776",
    "888776",
    "887776",
    "QQQQQQ",
    ".566..",
]
T_SLEEVE_R = [
    "776...",
    "7776..",
    "6776..",
    "67776.",
    "67776.",
    "677776",
    "677766",
    "QQQQQQ",
    "..655.",
]
T_WHISK = [
    "....cT....",
    "...jjcT...",
    "..jhhg.T..",
    ".88776.cT.",
    "8876876.cT",
    "8867867..T",
    "8867867...",
    "8867867...",
    "8867867...",
    "8876876...",
    "8876876...",
    "8867867...",
    "88.78.6...",
    ".8.78.6...",
    ".8.7..6...",
]


def whisk(x: int, y: int, sway: int = 0, flip: bool = False) -> Cv:
    """불진. sway만큼 술의 아래쪽이 밀린다"""
    rows = []
    for i, r in enumerate(T_WHISK):
        r = f".{r}."
        k = sway if i >= 8 else 0
        rows.append(r if k == 0 else "." + r[:-1] if k > 0 else r[1:] + ".")
    return part(mirror(rows) if flip else rows, x - 1, y, TAO)

T_SHOE = (PAL["hair"][1], PAL["hair"][0])


def tao_down(f: int) -> Cv:
    d = 0 if f == STAND else 1
    ly, ry = {STAND: (42, 42), STEP_A: (40, 42), STEP_B: (42, 40)}[f]
    la, ra = {STAND: (0, 0), STEP_A: (1, -1), STEP_B: (-1, 1)}[f]
    return stack(
        shoe(18, ly, T_SHOE),
        shoe(25, ry, T_SHOE),
        part(T_BODY_F[f], 15, 23 + d, TAO),
        part(T_SLEEVE_R, 29, 25 + d + ra, TAO),
        part(T_SLEEVE_L, 14, 25 + d + la, TAO),
        whisk(7, 21 + d + la, {STAND: 0, STEP_A: 1, STEP_B: -1}[f]),
        part(["344", "443", "332"], 13, 26 + d + la, TAO),
        fuse(ears(T_EAR, f, d), part(T_HEAD_F, 17, 10 + d, TAO)),
    )


def tao_back(rows: Sequence[str]) -> list[str]:
    """검은 깃과 띠 끝을 지워 등판으로 바꾼다"""
    out = []
    for i, r in enumerate(rows):
        if i == 0:
            r = ".....QQQQQQQQ....."
        elif i < 6:
            r = r.replace("43", "77").replace("Q", "7")
        elif i >= 8:
            r = r.replace("j", "7").replace("h", "6")
        out.append(r)
    return out


def tao_up(f: int) -> Cv:
    d = 0 if f == STAND else 1
    ly, ry = {STAND: (42, 42), STEP_A: (40, 42), STEP_B: (42, 40)}[f]
    la, ra = {STAND: (0, 0), STEP_A: (1, -1), STEP_B: (-1, 1)}[f]
    return stack(
        shoe(18, ly, T_SHOE),
        shoe(25, ry, T_SHOE),
        whisk(32, 21 + d + ra, {STAND: 0, STEP_A: 1, STEP_B: -1}[f], flip=True),
        part(tao_back(T_BODY_F[f]), 15, 23 + d, TAO),
        part(T_SLEEVE_L, 14, 25 + d + la, TAO),
        part(T_SLEEVE_R, 29, 25 + d + ra, TAO),
        tail("taoist_up", f),
        fuse(ears(T_EAR_B, f, d), part(T_HEAD_B, 17, 10 + d, TAO)),
    )

ROBE_TO_TAO = str.maketrans({"P": "8", "p": "7", "v": "6", "o": "5", "x": "j", "y": "j", "z": "j", "w": "h"})


def tao_side_body(f: int) -> list[str]:
    rows = [r.translate(ROBE_TO_TAO) for r in M_BODY_S[f]]
    rows[0] = rows[0].replace("43", "QQ")
    rows[1] = rows[1].replace("36", "QQ")
    rows[7] = rows[7].replace("j", "h")
    return rows


def tao_right(f: int) -> Cv:
    d = 0 if f == STAND else 1
    dx = 0 if f == STAND else -1
    (fx, fy), (nx, ny) = {STAND: ((25, 42), (21, 42)), STEP_A: ((28, 42), (17, 41)), STEP_B: ((18, 41), (27, 42))}[f]
    sx = {STAND: 0, STEP_A: 1, STEP_B: 0}[f]
    sleeve = [r.translate(ROBE_TO_TAO) for r in M_SLEEVE_S[f]]
    sleeve[-1] = "".join("Q" if c != "." else c for c in sleeve[-1])
    head = fuse(part(T_EAR_B, 23 + (f == STEP_B), 2 + d, TAO), part(T_EAR_S, 17 - (f == STEP_A), 2 + d, TAO), part(T_HEAD_S, 17, 10 + d, TAO))
    return stack(
        tail("taoist_right", f),
        shoe(fx, fy, (PAL["hair"][0], PAL["hair"][0])),
        shoe(nx, ny, T_SHOE),
        part(tao_side_body(f), 18 + dx, 23 + d, TAO),
        part(sleeve, 23, 25 + d, TAO),
        whisk(30 + sx, 21 + d, {STAND: 0, STEP_A: 1, STEP_B: -1}[f], flip=True),
        part(["3444", "4443", "3332"], 29 + sx, 26 + d, TAO),
        head,
    )

ROWS: list[tuple[str, Callable[[int], Cv]]] = [
    ("warrior_down", warrior_down), ("warrior_up", warrior_up), ("warrior_right", warrior_right),
    ("rogue_down", rogue_down), ("rogue_up", rogue_up), ("rogue_right", rogue_right),
    ("mage_down", mage_down), ("mage_up", mage_up), ("mage_right", mage_right),
    ("taoist_down", tao_down), ("taoist_up", tao_up), ("taoist_right", tao_right),
]


def main() -> None:
    im = sheet([[draw(f) for f in (STAND, STEP_A, STEP_B)] for _, draw in ROWS], FW, FH)
    assert im.size == (FW * 3, FH * 12)
    assert not off_palette(im)
    save(im, "heroes_field.png")


if __name__ == "__main__":
    main()
