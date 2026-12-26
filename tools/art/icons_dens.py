"""곁 사냥터 왕의 노리개와, 새 몹이 거는 상태의 아이콘(icons3.png).

실행: python3 tools/art/icons_dens.py [--preview 폴더]
- 노리개는 사냥터마다의 den_*.py에 있는 charm()을 모은다. 새 사냥터가 생기면 CHARMS의 맨 뒤에 붙인다
"""
from __future__ import annotations

import sys
from pathlib import Path

import den_anthill
import den_beehill
import den_cabbage
import den_centden
import den_chestnut
import den_cliffnest
import den_deerwood
import den_flowerbed
import den_frogpond
import den_ginsengvale
import den_granary
import den_molehill
import den_mushroom
import den_oldwell
import den_ricefield
import den_snakepit
import den_spiderwood
import den_wolfden
from icons_new import ramp_legend, small
from pix import INK, PAL, Cv, atlas, off_palette, preview, save

P = PAL
CHARMS = {
    "honeypot": den_beehill.charm, "croaksac": den_frogpond.charm, "feeler": den_anthill.charm,
    "snailhouse": den_cabbage.charm, "storkclog": den_ricefield.charm, "stonebuddha": den_molehill.charm,
    "moltskin": den_snakepit.charm, "strawshoes": den_centden.charm, "sporebag": den_mushroom.charm,
    "wellpail": den_oldwell.charm, "roachhorn": den_granary.charm,
    "wolfcollar": den_wolfden.charm, "blossom": den_deerwood.charm, "spool": den_spiderwood.charm, "burrthorn": den_chestnut.charm,
    "pollen": den_flowerbed.charm, "eaglefeather": den_cliffnest.charm, "oldroot": den_ginsengvale.charm,
}
STATUS = {
    # 이마에 선 힘줄과 뜨거운 김
    "s_rage": ([
        "f...ff...f",
        ".f.f..f.f.",
        "..333322..",
        ".33333322.",
        "3##3322##2",
        "33w#33#w22",
        "3333333222",
        "33#w#w#w22",
        ".3#w#w#w2.",
        "..333222..",
    ], ramp_legend(P["red"], f=P["fire"][3], w="#ffffff")),
    # 벌린 입 속으로 들어가는 두 손
    "s_gulped": ([
        ".44444433.",
        "4444444433",
        "4#w#w#w#w3",
        "4########3",
        "4#h#gg#h#3",
        "4#hhgghh#3",
        "4##hhhh##3",
        "4w#whhw#w3",
        ".33333332.",
        "..333322..",
    ], {**ramp_legend(P["leaf"]), "h": P["skin"][3], "g": P["skin"][1], "w": "#ffffff", "#": INK}),
    # 실에 둘둘 감겨 눈만 보인다
    "s_wrapped": ([
        "...3333...",
        "..wwwww3..",
        ".33222233.",
        ".wwwwwwww.",
        "3########2",
        "3#y##y###2",
        "wwwwwwwww3",
        ".33222233.",
        ".wwwwwww3.",
        "..r2222...",
    ], {**ramp_legend(P["ivory"], w="#ffffff", y=P["brass"][3], r=P["red"][2]), "2": P["ivory"][1]}),
    # 과녁의 두 고리와 한가운데
    "s_marked": ([
        "...3333...",
        ".33wwww32.",
        ".3w3333w2.",
        "3w33ww33w2",
        "3w3wrrw3w2",
        "3w3wrrw2w2",
        "3w33ww22w2",
        ".3w3322w2.",
        ".32wwww22.",
        "...2222...",
    ], ramp_legend(P["red"], w="#ffffff", r=P["red"][1])),
}


def check(name: str, c: Cv, size: int) -> None:
    assert (c.w, c.h) == (size, size), f"{name}: 크기 {c.w}x{c.h}"
    assert not (bad := off_palette(c.im)), f"{name}: 공용 색이 아니다 {bad}"
    assert {a for _, a in c.im.getchannel("A").getcolors()} <= {0, 255}, f"{name}: 반투명 픽셀"


def main() -> None:
    items = {f"ch_{n}": draw() for n, draw in CHARMS.items()}
    tiny = {n: small(rows, lg) for n, (rows, lg) in STATUS.items()}
    for n, c in items.items():
        check(n, c, 24)
    for n, c in tiny.items():
        check(n, c, 12)
    im, pos = atlas({**items, **tiny}, 256)
    if "--preview" in sys.argv:
        out = Path(sys.argv[sys.argv.index("--preview") + 1])
        for bg in ("#4c5c2c", "#2c2420", "#d8c090"):
            preview(im, out / f"icons3_{bg[1:]}.png", 8, bg)
    save(im, "icons3.png", pos)


if __name__ == "__main__":
    main()
