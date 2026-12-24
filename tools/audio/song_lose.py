"""lose: 졌다(4초). 주제 A2(2 3 2 1 6,)가 6음으로 내려앉는다. 해금이 한숨 쉬고 가야금이 마지막 한 음을 놓는다."""
import sys

from kit import SR, Song

s = Song('lose', bpm=88, meter='12/8', key='D', mode='장', loop=None, lufs=-18, reverb='hall', seed=4, warm=.4, glue=.5, air=9)
s.tempo(1, 1, 92, 76)

s.track('해금', vol=0, pan=.08, rev=.4).play(1, r"2/(3) 3(2) 2(1) 1\(3) 6,~(3) | 6,_(4)", vel=(.7, .5))
s.track('가야금', vol=-4, pan=-.28, rev=.35, ring=1.8).play(1, "5,,+2,(3) 쉼(2) 5,(1) 4,,+1,(3) 6,,+3,(3) | 쉼(1) 6,(1) 1(1) 3~(3)", vel=(.6, .45))
s.track('아쟁', vol=-5, pan=-.1, rev=.35).play(1, "5,(6) 4,(3) 6,(3) | 6,(4)", oct=-1, vel=(.55, .42))
s.track('패드', vol=-10, rev=.5).play(1, "5,,+2,+6,(6) 4,,+1,+6,(3) 6,,+3,+6,(7)", vel=.6)
s.track('북', vol=-5, rev=.35).beat(1, '둥........두..', vel=.6).beat(2, '두', vel=.5)
s.track('징', vol=-2, pan=-.2, rev=.5, tune=47).beat(1, '.........웅', vel=.6)

s.tail = 4.0 - max(e.at + len(e.x) for t in s.tracks for e in t.events) / SR  # 여운을 4초에서 거둔다

if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else None  # 폴더를 주면 거기에 시험으로 쓴다
    s.lint()
    s.export(out)
    if out:
        s.draw(f'{out}/lose.png')
