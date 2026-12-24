"""item: 귀한 것을 얻음. 다섯 음이 반짝 굴러 올라 3음에서 빛난다. 한 번만 돈다."""
import sys

from kit import SR, Song

s = Song('item', bpm=126, meter='12/8', key='D', mode='장', loop=None, lufs=-17, reverb='hall', seed=7, warm=.3, glue=.4, air=4)

yang = s.track('양금', vol=0, pan=.15, rev=.4, ring=1.2)
yang.play(1, "1(.5) 2(.5) 3(.5) 5(.5) 6(.5) 1'(.5) 3'(1) 5'(4)", vel=(.36, .78))
gaya = s.track('가야금', vol=-2, pan=-.25, rev=.34, ring=1.2)
gaya.play(1, "쉼(3) 1,+5,+1+3(5)", vel=.6, strum=.03)
gaya.play(1, "쉼(4) 1'(.5) 3'(.5) 1'(.5) 3'(3)", vel=(.4, .3))
dae = s.track('대금', vol=-5, pan=0, rev=.5)
dae.play(1, "쉼(3) 5(1) 1'~(4)", oct=0, vel=.5)

bell = s.track('방울', vol=-8, pan=.3, rev=.5)
bell.beat(1, '...랑', vel=.6)

# 여운까지 딱 2.0초
s.tail = 2.0 - max(e.at + len(e.x) for t in s.tracks for e in t.events) / SR

if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else None  # 폴더를 주면 거기에 시험으로 쓴다
    s.lint()
    s.export(out)
    if out:
        s.draw(f'{out}/item.png')
