import { describe, expect, it } from 'vitest';
import { Accounts, COST, DEVICES, IDLE, LAST } from '../../server/accounts';
import { openDb } from '../../server/db';
import { idProblem, passProblem, tidyId, tidySpare } from '../../src/net';

const PASS = 'plum-tree 9'.replace(' ', '_');
const HOUR = 3600_000;
/** 규칙만 볼 때 쓰는 가벼운 셈 */
const LIGHT = { N: 2 ** 10, r: 8, p: 1 };

function desk(cost = LIGHT) {
  const clock = { now: 1_800_000_000_000 };
  const db = openDb(':memory:');
  return { clock, db, accounts: new Accounts(db, () => clock.now, cost) };
}
const count = (db: ReturnType<typeof openDb>, table: string): number => Object.values(db.prepare(`SELECT count(*) FROM ${table}`).get()!)[0] as number;

describe('적는 규칙', () => {
  it('아이디는 한글, 영문, 숫자 두 자부터 열두 자까지다', () => {
    for (const ok of ['콩이', 'kong2', '가나다라마바사아자차카타']) expect(idProblem(ok), ok).toBeNull();
    for (const no of ['콩', '콩 이', 'ㅋㅋㅋ', 'a-b', '가나다라마바사아자차카타파', '', '콩이\u200b', '😀😀']) expect(idProblem(no), no).not.toBeNull();
  });
  it('자판이 달라도 같은 아이디로 읽는다', () => {
    expect(tidyId(' 콩이Ab '.normalize('NFD'))).toBe('콩이ab');
  });
  it('비밀번호는 자판의 글자만 받고, 쉬운 것을 거른다', () => {
    expect(passProblem('콩이', PASS)).toBeNull();
    for (const no of ['short7!', '비밀번호열자넘게적음', 'aaaaaaaaaa', 'Password99', '12345678', 'with space 1', 'x'.repeat(65)]) expect(passProblem('콩이', no), no).not.toBeNull();
    expect(passProblem('kongi', 'my-KONGI-2026')).not.toBeNull();
  });
  it('되찾기 글은 띄어쓰기와 헷갈리는 글자가 달라도 같다', () => {
    expect(tidySpare('o1iL-abcde 7')).toBe('0111ABCDE7');
  });
});

describe('가입과 로그인', () => {
  it('가입하면 그 세션으로 알아보고, 비밀번호와 세션은 그대로 적지 않는다', async () => {
    const { db, accounts } = desk();
    const w = await accounts.join('콩이네', PASS);
    expect(accounts.nameOf(accounts.who(w.token))).toBe('콩이네');
    const all = JSON.stringify([db.prepare('SELECT * FROM accounts').all(), db.prepare('SELECT * FROM sessions').all()], (_, v: unknown) => (v instanceof Uint8Array ? Buffer.from(v).toString('latin1') : v));
    for (const secret of [PASS, w.token, w.spare!, tidySpare(w.spare!)]) expect(all).not.toContain(secret);
  });
  it('같은 아이디는 한 사람만 갖는다. 한꺼번에 와도 그렇다', async () => {
    const { db, accounts } = desk();
    const got = await Promise.allSettled([accounts.join('콩이네', PASS), accounts.join('콩이네', `${PASS}!`)]);
    expect(got.map((x) => x.status).sort()).toEqual(['fulfilled', 'rejected']);
    await expect(accounts.join(' 콩이네 ', PASS)).rejects.toThrow('taken');
    expect(count(db, 'accounts')).toBe(1);
  });
  it('없는 아이디와 틀린 비밀번호는 같은 말로 거절한다', async () => {
    const { accounts } = desk();
    await accounts.join('콩이네', PASS);
    await expect(accounts.login('콩이네', 'plum-tree_8')).rejects.toThrow('wrong');
    await expect(accounts.login('없는이', PASS)).rejects.toThrow('wrong');
    expect((await accounts.login('콩이네', PASS)).spare).toBeUndefined();
  });
  it('쓰지 않으면 반년 뒤에, 쓰고 있어도 한 해가 지나면 로그인이 풀린다', async () => {
    const { clock, accounts } = desk();
    const { token } = await accounts.join('콩이네', PASS);
    for (const gap of [IDLE - HOUR, IDLE - HOUR, LAST - 2 * IDLE + HOUR]) {
      clock.now += gap;
      expect(() => accounts.who(token)).not.toThrow();
      accounts.touch(token);
    }
    clock.now += 2 * HOUR;
    expect(() => accounts.who(token)).toThrow('login');
    const again = await accounts.login('콩이네', PASS);
    clock.now += IDLE + 1;
    expect(() => accounts.who(again.token)).toThrow('login');
  });
  it('기기가 많아지면 오래 안 쓴 것부터 풀린다', async () => {
    const { clock, accounts } = desk();
    const { token: first } = await accounts.join('콩이네', PASS);
    clock.now += 1;
    const { token: second } = await accounts.login('콩이네', PASS);
    for (let i = 0; i < DEVICES - 1; i++) {
      clock.now += 1;
      await accounts.login('콩이네', PASS);
    }
    expect(() => accounts.who(first)).toThrow('login');
    expect(() => accounts.who(second)).not.toThrow();
  });
});

describe('되찾기와 바꾸기', () => {
  it('되찾기 글로 비밀번호를 새로 정하면 다른 기기가 모두 풀리고, 글은 한 번만 쓴다', async () => {
    const { accounts } = desk();
    const w = await accounts.join('콩이네', PASS);
    const back = await accounts.regain('콩이네', w.spare!.toLowerCase().replaceAll(' ', '-'), 'new-Plum_77');
    expect(() => accounts.who(w.token)).toThrow('login');
    expect(() => accounts.who(back.token)).not.toThrow();
    expect(back.mark).toBe(w.mark);
    await expect(accounts.login('콩이네', PASS)).rejects.toThrow('wrong');
    await expect(accounts.regain('콩이네', w.spare!, PASS)).rejects.toThrow('wrong');
    await expect(accounts.regain('콩이네', back.spare!, PASS)).resolves.toBeTruthy();
  });
  it('같은 글로 한꺼번에 되찾아도 하나만 된다', async () => {
    const { accounts } = desk();
    const w = await accounts.join('콩이네', PASS);
    const got = await Promise.allSettled([accounts.regain('콩이네', w.spare!, 'new-Plum_77'), accounts.regain('콩이네', w.spare!, 'new-Plum_88')]);
    expect(got.map((x) => x.status).sort()).toEqual(['fulfilled', 'rejected']);
  });
  it('되찾는 사이에 옛 비밀번호로 들어온 로그인은 살아남지 못한다', async () => {
    const { db, accounts } = desk();
    const w = await accounts.join('콩이네', PASS);
    const [late, back] = await Promise.allSettled([accounts.login('콩이네', PASS), accounts.regain('콩이네', w.spare!, 'new-Plum_77')]);
    expect(back.status).toBe('fulfilled');
    if (late.status === 'fulfilled') expect(() => accounts.who(late.value.token)).toThrow('login');
    expect(count(db, 'sessions')).toBe(1);
  });
  it('비밀번호를 바꾸려면 지금 것을 다시 적는다. 같은 것으로 바꾸면 되찾기 글만 새로 받는다', async () => {
    const { accounts } = desk();
    const w = await accounts.join('콩이네', PASS);
    const me = accounts.who(w.token);
    await expect(accounts.change(me, 'plum-tree_8', 'new-Plum_77')).rejects.toThrow('wrong');
    const again = await accounts.change(me, PASS, PASS);
    expect(again.spare).not.toBe(w.spare);
    expect(() => accounts.who(w.token)).toThrow('login');
    await expect(accounts.regain('콩이네', w.spare!, 'new-Plum_77')).rejects.toThrow('wrong');
    await expect(accounts.login('콩이네', PASS)).resolves.toBeTruthy();
  });
  it('한꺼번에 바꾸면 하나만 되고, 먼저 된 쪽이 받은 로그인과 되찾기 글이 살아 있다', async () => {
    const { accounts } = desk();
    const w = await accounts.join('콩이네', PASS);
    const me = accounts.who(w.token);
    for (const other of [() => accounts.change(me, PASS, 'new-Plum_88'), () => accounts.regain('콩이네', w.spare!, 'new-Plum_88')]) {
      const got = await Promise.allSettled([accounts.change(me, PASS, 'new-Plum_77'), other()]);
      const won = got.flatMap((x) => (x.status === 'fulfilled' ? [x.value] : []));
      expect(won).toHaveLength(1);
      expect(accounts.who(won[0]!.token)).toBe(me);
      const back = await accounts.regain('콩이네', won[0]!.spare!, PASS);
      w.spare = back.spare!;
    }
  });
  it('계정을 지우면 저장과 세션도 사라지고, 같은 아이디로 다시 가입하면 다른 계정이다', async () => {
    const { db, accounts } = desk();
    const w = await accounts.join('콩이네', PASS);
    db.prepare('INSERT INTO saves VALUES (?, 0, ?, 0, ?)').run(accounts.who(w.token), 'x', 'SJz1a');
    await expect(accounts.leave(accounts.who(w.token), 'plum-tree_8')).rejects.toThrow('wrong');
    expect(count(db, 'gone')).toBe(0);
    await accounts.leave(accounts.who(w.token), PASS);
    expect(db.prepare('SELECT mark FROM gone').all()).toEqual([{ mark: w.mark }]);
    for (const t of ['accounts', 'sessions', 'saves']) expect(count(db, t), t).toBe(0);
    expect((await accounts.join('콩이네', PASS)).mark).not.toBe(w.mark);
  });
});

it('공개하는 세기로도 셈이 되고, 세기를 바꾼 뒤에도 옛 비밀번호로 들어온다', async () => {
  const { db, accounts } = desk(COST);
  await accounts.join('콩이네', PASS);
  await expect(new Accounts(db, Date.now, LIGHT).login('콩이네', PASS)).resolves.toBeTruthy();
});

it('셈이 밀리면 줄이 끝없이 늘지 않고 바쁘다고 답한다', async () => {
  const { accounts } = desk();
  await accounts.join('콩이네', PASS);
  const got = await Promise.allSettled(Array.from({ length: 20 }, () => accounts.login('콩이네', PASS)));
  const busy = got.filter((x) => x.status === 'rejected' && (x.reason as Error).message === 'busy').length;
  expect(busy).toBe(6);
  await expect(accounts.login('콩이네', PASS)).resolves.toBeTruthy();
});
