import { connect } from 'node:net';
import { afterEach, describe, expect, it } from 'vitest';
import { sizeOf } from '../../server/db';
import { fromOf } from '../../server/http';
import type { Shelf } from '../../src/net';
import { openDesk, ORIGIN, PASS } from './desk';

let desk: Awaited<ReturnType<typeof openDesk>>;
afterEach(() => desk.close());

const join = async (id = '콩이네', from?: string) => (await desk.call('join', { id, pass: PASS }, { from })).got as { token: string; spare: string; mark: string };

describe('길', () => {
  it('가입하고, 저장하고, 다른 기기에서 로그인해 받는다', async () => {
    desk = await openDesk();
    const { token } = await join();
    const { era } = (await desk.call('saves', { token })).got as unknown as Shelf;
    expect((await desk.call('put', { token, slot: 1, era, after: [''], id: 'mark-0001', text: 'SJz1abc' })).code).toBe(200);
    const other = (await desk.call('login', { id: ' 콩이네', pass: PASS })).got;
    const { code, got } = await desk.call('saves', { token: other.token });
    expect([code, got]).toMatchObject([200, { name: '콩이네', era, saves: [{ slot: 1, id: 'mark-0001', text: 'SJz1abc' }] }]);
    expect(await desk.call('put', { token, slot: 1, era, after: [''], id: 'mark-0002', text: 'SJz1abd' })).toMatchObject({ code: 409, got: { why: 'stale' } });
  });
  it('세션이 없거나 틀리면 아무것도 보여 주지 않는다', async () => {
    desk = await openDesk();
    await join();
    for (const name of ['saves', 'put', 'change', 'leave']) {
      expect(await desk.call(name, { token: 'x'.repeat(43), pass: PASS, next: PASS }), name).toMatchObject({ code: 401, got: { why: 'login' } });
      expect(await desk.call(name, { pass: PASS, next: PASS }), name).toMatchObject({ code: 400 });
    }
    const { token } = (await desk.call('login', { id: '콩이네', pass: PASS })).got;
    expect((await desk.call('logout', { token })).code).toBe(200);
    expect((await desk.call('saves', { token })).code).toBe(401);
  });
  it('남의 칸을 보거나 고칠 길이 없다', async () => {
    desk = await openDesk();
    const [a, b] = [await join('하나'), await join('두리')];
    const { era } = (await desk.call('saves', { token: a.token })).got as unknown as Shelf;
    await desk.call('put', { token: a.token, slot: 0, era, after: [''], id: 'mark-0001', text: 'SJz1mine' });
    expect((await desk.call('saves', { token: b.token, id: '하나', account: 1, mark: a.mark })).got.saves).toEqual([]);
    expect((await desk.call('put', { token: b.token, account: 1, slot: 0, era, after: ['mark-0001'], id: 'mark-0002', text: 'SJz1hack' })).code).toBe(409);
  });
  it('계정을 지우면 표를 적어 둔다', async () => {
    desk = await openDesk();
    const { token, mark } = await join();
    expect((await desk.call('leave', { token, pass: 'plum-tree_8' })).code).toBe(403);
    expect(desk.gone.times).toBe(0);
    expect((await desk.call('leave', { token, pass: PASS })).code).toBe(200);
    expect(desk.gone.times).toBe(1);
    expect(desk.db.prepare('SELECT mark FROM gone').all()).toEqual([{ mark }]);
  });
  it('없는 길, 다른 방법, 꼴이 틀린 몸통을 갈라 답한다', async () => {
    desk = await openDesk();
    for (const name of ['nothing', 'constructor', '__proto__', 'join/x']) expect((await desk.call(name, {})).code, name).toBe(404);
    expect((await fetch(`${desk.url}/v1/saves`)).status).toBe(404);
    expect(await (await fetch(`${desk.url}/v1/health`)).json()).toEqual({ ok: true });
    for (const raw of ['', '{', '[]', 'null', '"x"', '1']) expect((await desk.call('login', null, { raw })).code, raw).toBe(400);
    for (const body of [{}, { id: 1, pass: PASS }, { id: '콩이', pass: 'x'.repeat(201) }]) expect((await desk.call('login', body)).code).toBe(400);
    expect((await desk.call('join', { id: '콩 이', pass: PASS })).code).toBe(400);
  });
  it('너무 큰 몸통은 읽지 않는다', async () => {
    desk = await openDesk();
    expect((await desk.call('login', { id: 'x'.repeat(200_000) })).code).toBe(400);
  });
});

describe('출처', () => {
  it('허락한 화면에만 답을 보여 주고, 거절하는 답에도 머리말을 붙인다', async () => {
    desk = await openDesk();
    const no = await desk.call('login', { id: '콩이네', pass: PASS });
    expect([no.code, no.head.get('access-control-allow-origin')]).toEqual([403, ORIGIN]);
    const other = await desk.call('join', { id: '콩이네', pass: PASS }, { origin: 'https://evil.example' });
    expect([other.code, other.head.get('access-control-allow-origin')]).toEqual([403, null]);
    expect((await desk.call('login', { id: '콩이네', pass: PASS })).got.why).toBe('wrong');
  });
  it('바깥 통로가 맨 뒤에 적은 주소만 믿는다', () => {
    expect(fromOf('1.2.3.4')).toBe('1.2.3.4');
    expect(fromOf('9.9.9.9, 1.2.3.4')).toBe('1.2.3.4');
    expect([fromOf(undefined), fromOf('x'), fromOf('1.2.3.4, x')]).toEqual(['near', 'near', 'near']);
    expect(fromOf('::ffff:1.2.3.4')).toBe('1.2.3.4');
    // 한 집이 받는 만큼(56비트)은 한 곳으로 본다
    const home = fromOf('2001:db8:1:200:3:4:5:6');
    expect([fromOf('2001:DB8:0001:02ff::9'), fromOf('2001:db8:1:2a0::')]).toEqual([home, home]);
    expect([fromOf('2001:db8:1:300::1'), fromOf('2001:db8:1::1'), fromOf('::1')]).not.toContain(home);
  });
});

describe('횟수', () => {
  it('만들지 못한 가입은 모두의 가입 한도를 깎지 않는다', async () => {
    desk = await openDesk();
    for (let i = 0; i < 120; i++) await desk.call('join', { id: 'a', pass: 'b' }, { from: `7.7.${i}.1` });
    expect((await desk.call('join', { id: '콩이네', pass: PASS }, { from: '1.1.1.1' })).code).toBe(200);
  });
  it('한 곳에서 거듭 틀리면 막히지만, 다른 곳의 주인은 들어온다', async () => {
    desk = await openDesk();
    await join('콩이네', '1.1.1.1');
    const codes: number[] = [];
    for (let i = 0; i < 10; i++) codes.push((await desk.call('login', { id: '콩이네', pass: 'plum-tree_8' }, { from: '6.6.6.6' })).code);
    expect(codes).toEqual([...Array(8).fill(403), 429, 429]);
    const no = await desk.call('login', { id: '콩이네', pass: PASS }, { from: '6.6.6.6' });
    expect(no.got).toMatchObject({ why: 'many' });
    expect(no.got.after).toBeGreaterThan(0);
    expect((await desk.call('login', { id: '콩이네', pass: PASS }, { from: '1.1.1.1' })).code).toBe(200);
  });
  it('한꺼번에 보내도 한도를 넘겨 맞혀 볼 수 없다', async () => {
    desk = await openDesk();
    await join('콩이네', '1.1.1.1');
    const got = await Promise.all(Array.from({ length: 12 }, () => desk.call('login', { id: '콩이네', pass: 'plum-tree_8' }, { from: '6.6.6.6' })));
    expect(got.filter((x) => x.code === 403).length).toBe(8);
  });
  it('맞게 들어온 것은 틀린 횟수로 세지 않는다', async () => {
    desk = await openDesk();
    await join('콩이네', '1.1.1.1');
    for (let i = 0; i < 12; i++) expect((await desk.call('login', { id: '콩이네', pass: PASS }, { from: '6.6.6.6' })).code).toBe(200);
  });
  it('아이디를 바꿔 가며 불러도 한 곳에서 셈을 끝없이 시킬 수 없다', async () => {
    desk = await openDesk();
    const codes: number[] = [];
    for (let i = 0; i < 25; i++) codes.push((await desk.call('login', { id: `이웃${i}`, pass: PASS }, { from: '6.6.6.6' })).code);
    expect(codes.filter((c) => c === 429).length).toBe(5);
  });
  it('남이 로그인을 막아 두어도 되찾기 글로는 들어온다', async () => {
    desk = await openDesk();
    const { spare } = await join('콩이네', '1.1.1.1');
    for (let from = 0; from < 13; from++) for (let i = 0; i < 8; i++) await desk.call('login', { id: '콩이네', pass: 'plum-tree_8' }, { from: `6.6.6.${from}` });
    expect((await desk.call('login', { id: '콩이네', pass: PASS }, { from: '1.1.1.1' })).code).toBe(429);
    expect((await desk.call('regain', { id: '콩이네', spare, pass: 'new-Plum_77' }, { from: '1.1.1.1' })).code).toBe(200);
  });
  it('남이 로그인을 막아 두어도, 들어와 있는 주인은 비밀번호를 바꾸고 계정을 지운다', async () => {
    desk = await openDesk();
    const { token } = await join('콩이네', '1.1.1.1');
    for (let from = 0; from < 13; from++) for (let i = 0; i < 8; i++) await desk.call('login', { id: '콩이네', pass: 'plum-tree_8' }, { from: `6.6.6.${from}` });
    const changed = await desk.call('change', { token, pass: PASS, next: 'new-Plum_77' }, { from: '1.1.1.1' });
    expect(changed.code).toBe(200);
    expect((await desk.call('leave', { token: changed.got.token, pass: 'new-Plum_77' }, { from: '1.1.1.1' })).code).toBe(200);
  });
  it('세션이 있어도 비밀번호를 끝없이 맞혀 볼 수 없다', async () => {
    desk = await openDesk();
    const { token } = await join('콩이네', '1.1.1.1');
    const codes: number[] = [];
    for (let i = 0; i < 10; i++) codes.push((await desk.call('leave', { token, pass: 'plum-tree_8' }, { from: '6.6.6.6' })).code);
    expect(codes).toEqual([...Array(8).fill(403), 429, 429]);
  });
  it('IPv6의 넓은 묶음 하나로 모두의 가입을 막을 수 없다', async () => {
    desk = await openDesk();
    let made = 0;
    for (let i = 0; i < 110; i++) made += Number((await desk.call('join', { id: `이웃${i}`, pass: PASS }, { from: `2001:db8:1:${(i % 200).toString(16).padStart(2, '0')}00::1` })).code === 200);
    expect(made).toBeLessThan(50);
    expect((await desk.call('join', { id: '콩이네', pass: PASS }, { from: '1.1.1.1' })).code).toBe(200);
  });
  it('읽을 수 없는 몸통도 횟수에 넣는다', async () => {
    desk = await openDesk();
    const codes: number[] = [];
    for (let i = 0; i < 140; i++) codes.push((await desk.call('login', null, { raw: '{', from: '6.6.6.6' })).code);
    expect(codes.at(-1)).toBe(429);
  });
  it('거절한 까닭의 수만 세고, 누구인지는 넘기지 않는다', async () => {
    desk = await openDesk();
    await join('콩이네', '1.1.1.1');
    await desk.call('login', { id: '콩이네', pass: 'plum-tree_8' }, { from: '6.6.6.6' });
    await desk.call('login', { id: '콩이네', pass: 'plum-tree_8' }, { from: '6.6.6.6' });
    await desk.call('nothing-here', {});
    expect(desk.refused).toEqual(['login wrong', 'login wrong', '? none']);
  });
  it('한 곳에서 계정을 끝없이 만들 수 없고, 자리가 차면 새 계정만 받지 않는다', async () => {
    desk = await openDesk();
    const codes: number[] = [];
    for (let i = 0; i < 10; i++) codes.push((await desk.call('join', { id: `이웃${i}`, pass: PASS }, { from: '6.6.6.6' })).code);
    expect(codes).toEqual([...Array(8).fill(200), 429, 429]);
    await desk.close();
    desk = await openDesk({ room: 1 });
    expect(await desk.call('join', { id: '콩이네', pass: PASS })).toMatchObject({ code: 507, got: { why: 'full' } });
    await desk.close();
    // 계정을 지워 빈 자리가 나면 다시 받는다
    desk = await openDesk({ room: 400_000 });
    const { token } = await join('하나', '1.1.1.1');
    const { era } = (await desk.call('saves', { token })).got as unknown as Shelf;
    for (let i = 0; i < 12; i++) await desk.call('put', { token, slot: 0, era, after: ['', ...(i ? [`mark-${1000 + i - 1}`] : [])], id: `mark-${1000 + i}`, text: `SJz1${i}${'y'.repeat(50_000)}`, aside: `SJz1${i}${'x'.repeat(50_000)}` });
    expect((await desk.call('join', { id: '두리', pass: PASS }, { from: '2.2.2.2' })).got.why).toBe('full');
    await desk.call('leave', { token, pass: PASS }, { from: '1.1.1.1' });
    expect((await desk.call('join', { id: '두리', pass: PASS }, { from: '2.2.2.2' })).code).toBe(200);
  });
  it('자리가 한도의 두 배를 넘으면 고르지 않은 것을 더 쌓지 않되, 보통 저장과 지우기는 받는다', async () => {
    const room = 300_000;
    desk = await openDesk({ room });
    const { token } = await join('하나', '1.1.1.1');
    const { era } = (await desk.call('saves', { token })).got as unknown as Shelf;
    let last = '';
    const put = async (id: string, more: object) => {
      const r = await desk.call('put', { token, slot: 0, era, after: [last], id, text: `SJz1${id}${'y'.repeat(50_000)}`, ...more });
      if (r.code === 200) last = id;
      return r;
    };
    const codes = new Set<number>();
    for (let i = 0; i < 20; i++) codes.add((await put(`mark-${1000 + i}`, { aside: `SJz1${i}${'x'.repeat(50_000)}` })).code);
    expect([...codes]).toEqual([200, 507]);
    expect(sizeOf(desk.db)).toBeLessThan(3 * room);
    expect((await put('mark-more', {})).code).toBe(200);
    expect((await put('mark-gone', { text: null })).code).toBe(200);
  });
});

describe('탈이 났을 때', () => {
  it('서버의 잘못은 500으로 답하고, 기록에 받은 것을 남기지 않는다', async () => {
    desk = await openDesk();
    const { token } = await join();
    desk.db.exec('DROP TABLE saves');
    expect(await desk.call('saves', { token })).toMatchObject({ code: 500, got: { why: 'broken' } });
    expect(desk.lines).toHaveLength(1);
    expect(desk.lines[0]).toContain('/v1/saves');
    expect(desk.lines[0]).not.toContain(token);
    await desk.call('login', null, { raw: '{"pass":"SECRET-MARK' });
    expect(desk.lines.join()).not.toContain('SECRET-MARK');
  });
  it('몸통을 흘려 보내는 연결은 정한 시간에 끊는다', { timeout: 20_000 }, async () => {
    desk = await openDesk();
    const { port } = new URL(desk.url);
    const s = connect(Number(port), '127.0.0.1');
    s.write('POST /v1/login HTTP/1.1\r\nhost: x\r\ncontent-length: 1000\r\n\r\n{');
    const drip = setInterval(() => s.write(' '), 500);
    const start = Date.now();
    s.on('error', () => undefined);
    s.resume();
    await new Promise((ok) => s.once('close', ok));
    clearInterval(drip);
    expect(Date.now() - start).toBeLessThan(13_000);
  });
});
