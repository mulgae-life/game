"""win: 이겼다. 주제 A의 첫 마디를 태평소와 해금이 부르고 높은 1로 뛰어 끝난다. 한 번만 돈다."""
import sys

from kit import SR, Song, fade2

LEN = 3.5  # 징의 긴 여운은 여기서 거둔다


class Short(Song):
    def mix(self, only=None):
        return fade2(super().mix(only)[:, :int(LEN * SR)], 0, .9)


s = Short('win', bpm=140, meter='12/8', key='D', mode='장', loop=None, lufs=-17, reverb='room', seed=35, tail=0, warm=.35, glue=.6, air=3)

tune = "5,*(3) 1(2) 2(1) 3*(3) 2(2) 1(1) | {5}1'*~(7.5)"
s.track('태평소', vol=-2, pan=.05, rev=.25, eq=[('hs', 5000, -4)]).play(1, tune.replace("{5}1'", '{3}5'), oct=1, vel=.62)
s.track('해금', vol=-2, pan=-.2, rev=.25).play(1, tune, vel=.66)
s.track('가야금', vol=-4, pan=-.35, rev=.25, ring=.7).play(1, "1,(1) 5,(1) 1(1) 3(1) 5(1) 1'(1) 5,(1) 2(1) 5(1) 6(1) 1'(1) 2'(1) | 3+5+1'+3'(7)", vel=.6, strum=.03)
s.track('거문고', vol=-5, pan=-.1, rev=.12, ring=.5).play(1, "1,(2) 1,(1) 5,(2) 1(1) 5,(2) 5,(1) 5,(2) 5,(1) | 1,(7)", oct=-1, vel=.7)
s.track('베이스', vol=-6, rev=.04).play(1, "1(3) 1(3) 5,(3) 5,(3) | 1(7)", oct=-2, vel=.7)
s.track('양금', vol=-8, pan=.4, rev=.35, ring=.9).play(2, "1(.5) 3(.5) 5(.5) 1'(.5) 3'(5)", oct=1, vel=.55)
s.track('장구', vol=-3, pan=.08, rev=.14).beat(1, '덩..쿵.덕쿵덕쿵덕.더 덩', vel=.7)
s.track('북', vol=-5, rev=.16).beat(1, '둥.....둥..둥.. 둥', vel=.7)
s.track('꽹과리', vol=-10, pan=.28, rev=.2).beat(1, '갱.지갱.지갱지갱갱.지 갱', vel=.5)
s.track('징', vol=-9, pan=-.1, rev=.25, tune=50).beat(2, '징', vel=.65)

if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else None
    s.lint()
    s.export(out)
    if out:
        s.draw(f'{out}/win.png')
