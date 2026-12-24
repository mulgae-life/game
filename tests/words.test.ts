import { describe, expect, it } from 'vitest';
import { REGIONS, REGION_IDS } from '../src/data/floors';
import { josa, subject } from '../src/core/korean';

describe('조사', () => {
  it('받침이 있으면 앞의 것, 없으면 뒤의 것을 붙인다', () => {
    expect(josa('뱀', '이', '가')).toBe('뱀이');
    expect(josa('토끼', '이', '가')).toBe('토끼가');
    expect(josa('시궁쥐 2마리', '이', '가')).toBe('시궁쥐 2마리가');
  });

  it('ㄹ 받침 뒤에는 로가 온다', () => {
    expect(REGION_IDS.map((r) => josa(REGIONS[r].name, '으로', '로'))).toEqual(['성 밖 풀밭으로', '쥐굴로', '여우굴로', '도깨비 고개로', '달 없는 절로', '이무기 늪으로', '하늘문으로']);
    // 주격 조사에는 ㄹ 예외가 없다
    expect(josa('쥐굴', '이', '가')).toBe('쥐굴이');
  });

  it('숫자와 영문으로 끝나는 별명은 읽는 소리에 맞춘다', () => {
    expect(['둘리123', '짱구7', '나이스2', '천재4', '홍길동10', 'Kim', 'Paul', 'Yuna'].map((w) => josa(w, '이', '가'))).toEqual(['둘리123이', '짱구7이', '나이스2가', '천재4가', '홍길동10이', 'Kim이', 'Paul이', 'Yuna가']);
    expect(['짱구7', '짱구8', '둘리123', 'Paul'].map((w) => josa(w, '으로', '로'))).toEqual(['짱구7로', '짱구8로', '둘리123으로', 'Paul로']);
  });

  it('주인공이 주어면 내가로 쓴다', () => {
    expect(subject('나')).toBe('내가');
    expect(subject('무쇠주먹')).toBe('무쇠주먹이');
  });
});
