import { describe, expect, it } from 'vitest';
import { FLOORS } from '../src/data/floors';
import { josa, subject } from '../src/ui/words';

describe('조사', () => {
  it('받침이 있으면 앞의 것, 없으면 뒤의 것을 붙인다', () => {
    expect(josa('뱀', '이', '가')).toBe('뱀이');
    expect(josa('토끼', '이', '가')).toBe('토끼가');
    expect(josa('시궁쥐 2마리', '이', '가')).toBe('시궁쥐 2마리가');
  });

  it('ㄹ 받침 뒤에는 로가 온다', () => {
    expect(FLOORS.map((f) => josa(f.name, '으로', '로'))).toEqual(['성 밖 풀밭으로', '쥐굴로', '여우굴로']);
    // 주격 조사에는 ㄹ 예외가 없다
    expect(josa('쥐굴', '이', '가')).toBe('쥐굴이');
  });

  it('주인공이 주어면 내가로 쓴다', () => {
    expect(subject('나')).toBe('내가');
    expect(subject('무쇠주먹')).toBe('무쇠주먹이');
  });
});
