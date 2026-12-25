"""갈무리에서 자주 쓰는 글자만 추려 첫 화면을 빨리 연다.

드문 글자는 원래 글꼴을 그때 받아 그린다(src/fonts.ts).
쓰기: python3 tools/font/subset.py   (fonttools와 brotli가 있어야 한다)
"""
from pathlib import Path

from fontTools import subset

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "node_modules/galmuri/dist"
OUT = ROOT / "src/fonts"
FACES = ["Galmuri9", "Galmuri11", "Galmuri14"]


def common_hangul() -> set[str]:
    """KS X 1001의 완성형 한글 2,350자. 별명과 대사에 쓰는 글자는 거의 다 여기에 있다."""
    return {bytes([a, b]).decode("euc-kr") for a in range(0xB0, 0xC9) for b in range(0xA1, 0xFF)}


def used() -> set[str]:
    """게임의 글에 실제로 쓰인 글자."""
    files = [*ROOT.glob("src/**/*.ts"), ROOT / "index.html"]
    return {c for f in files for c in f.read_text(encoding="utf-8")}


def main() -> None:
    jamo = {chr(c) for c in range(0x3131, 0x3164)}
    # Phaser가 글자 높이를 재는 말에 É가(배포본에는 깨져서 Ã‰로) 들어 있다. 빠지면 그것 하나 때문에 원래 글꼴을 받는다
    latin = {chr(c) for c in [*range(0x20, 0x7F), *range(0xA0, 0x180), *range(0x2010, 0x2040)]}
    text = "".join(sorted(common_hangul() | used() | jamo | latin))
    OUT.mkdir(exist_ok=True)
    for name in FACES:
        opts = subset.Options(flavor="woff2", layout_features=["*"], notdef_outline=True)
        font = subset.load_font(str(SRC / f"{name}.woff2"), opts)
        cut = subset.Subsetter(opts)
        cut.populate(text=text)
        cut.subset(font)
        out = OUT / f"{name}.woff2"
        subset.save_font(font, str(out), opts)
        print(f"{name}: {(SRC / f'{name}.woff2').stat().st_size // 1024}KB -> {out.stat().st_size // 1024}KB")


if __name__ == "__main__":
    main()
