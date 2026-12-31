import { autoOrders, followOrders, soften } from '../core/ai';
import { questioned, riddleOf, BUDDY, bossUnit, buddyName, canAct, dueIn, FULL, has, living, masteryLv, posture, ratio, ready, resolveRound, skillTargets, unitOf, veiled } from '../core/battle';
import { tallyBattle, tallyRound } from '../core/deeds';
import type { MobGroup } from '../core/field';
import { buddiesOf, buddyOf, caveOf, closeBattle, flagged, landsOf, leader, lossesTo, met, openBattle, raiseFlag, revive, type Spoils } from '../core/run';
import { dressIn } from '../core/party';
import { learning, quarryOf } from '../core/story';
import { Ledger, openYard, type Drill, type Rival } from '../core/yard';
import type { Battle, BattleEvent, BattleResult, BossId, FloorId, LinkId, MobId, Order, RegionId, StatusId, Unit } from '../core/types';
import { BESTIARY } from '../data/bestiary';
import { matName } from '../data/craft';
import { ALL_FLOORS, REGIONS, type RegionDef } from '../data/floors';
import { CLOSE_LINES, WIN_LINES } from '../data/lines';
import { MOBS } from '../data/mobs';
import { COMBOS, MOB_SKILLS, SKILLS, STANCES, comboOf } from '../data/skills';
import { LINKS } from '../data/links';
import type { Switches } from '../ui/BattlePanel';
import { bolt, chain, hindsight, revival } from '../ui/advice';
import { dialOf } from '../ui/BossBar';
import type { Star } from '../ui/CutIn';
import { unitVital } from '../ui/PartyBar';
import { infoWindow } from '../ui/infoWindow';
import { fallWindow, onceMoreWindow } from '../ui/spotWindows';
import { jeon, josa, subject } from '../ui/words';
import { anyOf, type Host } from './host';

/** 체력이 이만큼 아래면 다친 사람으로 친다 */
const HURT = 0.7;
/** 체력이 이만큼 아래로 떨어진 적은 떡에 마음을 열 만하다 */
/** 체력이 이만큼 아래로 떨어진 사람이 있으면 아슬아슬하게 이긴 것이다 */
const CLOSE = 0.3;

/** 싸우는 법을 하나씩, 그 일이 처음 눈앞에 벌어졌을 때 알려 준다 */
const LESSONS: { id: string; text(b: Battle, me: Unit, lead: boolean): string | null }[] = [
  { id: 'lead', text: (b, _, lead) => (lead && living(b, 'ally').length > 1 ? '동료의 명령도 차례로 고른다. ‘맡기기’를 누르면 이번 턴은 스스로 싸운다' : null) },
  { id: 'fallen', text: (b) => (b.units.some((u) => u.side === 'ally' && u.hp <= 0) ? revival(b) : null) },
  {
    id: 'strike',
    text: (b, me) => {
      const first = me.cls === 'mage' ? bolt(b, me) : null;
      if (first) return `적을 누르면 ${josa(SKILLS[first].name, '이', '가')} 나간다. 뒷줄에도 닿는다`;
      const cure = me.slots.map((id) => SKILLS[id]).find((s) => s.mend && s.target === 'ally');
      return cure ? `적을 눌러 때린다. 누가 다치면 ${josa(cure.name, '을', '를')} 고르고 그 사람을 누른다` : '적을 눌러 때린다. 기술은 골라서 한 번 더 누른다';
    },
  },
  {
    id: 'omen',
    text: (b) => {
      const f = living(b, 'enemy').find((x) => posture(x) !== 'normal' && !veiled(x));
      return f ? `${f.name} 머리 위에 ${josa(STANCES[posture(f)].name, '이', '가')} 떴다. 이번 턴에 할 일이다. 보고 자세를 고른다` : null;
    },
  },
  {
    id: 'combo',
    text: (b, me) => {
      const all = b.momentum >= FULL ? living(b, 'ally').filter((u) => ready(b, me, u)).map((u) => comboOf(me.cls!, u.cls!)) : [];
      if (all.some((c) => !c.heals)) return '기세가 가득 찼다. 합격기를 누르고 한 번 더 누르면 둘이 함께 나선다';
      // 살리는 합격기뿐이면 다친 사람이 생길 때까지 기다린다. 멀쩡할 때 쓰면 헛되이 보인다
      return all[0] && living(b, 'ally').some((u) => ratio(u) < HURT) ? `기세가 가득 찼다. 합격기를 두 번 누르면 ${josa(all[0].name, '으로', '로')} 모두를 살린다` : null;
    },
  },
  {
    id: 'link',
    text: (b, me) => {
      const now = chain(b, me);
      return now ? `앞사람이 걸어 둔 것을 이어받으면 연계가 터진다. ${now}` : null;
    },
  },
  { id: 'stance', text: (b) => (b.round > 1 ? '수비는 절반만 맞고, 반격은 다가와서 때리는 적을 되받아친다' : null) },
  {
    id: 'mastery',
    text: (_b, me) => {
      const id = me.slots.find((x) => masteryLv(me, x) > 1);
      return id ? `${josa(SKILLS[id].name, '이', '가')} 손에 익었다. 기술은 거듭 쓸수록 세지고 마력이 덜 든다` : null;
    },
  },
  { id: 'rush', text: (b) => (b.round > 2 ? '싸우는 모습을 볼 때 화면을 누르면 빨리 지나간다' : null) },
];
const REST: Order = { stance: 'normal', cmd: { kind: 'rest' } };

export interface Outcome {
  result: BattleResult;
  spoils: Spoils | null;
  /** 떡을 받아먹고 따라온 것 */
  tamed: MobId[];
  /** 졌지만 그 자리에서 다시 붙기로 했다 */
  again?: boolean;
}

/** 싸움 한 번의 흐름. 여는 것부터 결과를 돌려주기까지 */
export class Fight {
  /** 전투 단축키를 받는 동안 */
  live = false;
  /** 이번 싸움에서 주인공이 얻은 경험치 */
  private gained = 0;
  /** 방금 쓴 기술에서 기록에 적은 연계 */
  private readonly linked = new Set<LinkId>();
  /** 이번 싸움에서 적이 주인공이 끊을 만한 기를 모은 적이 있다 */
  private charged = false;
  private now: Battle | null = null;
  /** 싸우는 모습이 나오는 사이에 정보를 눌러 두었다 */
  private curious = false;
  /** 화면에 보이는 왕의 모습. 둔갑하는 왕은 턴 가운데에서 바뀐다 */
  private guise: MobId | null = null;

  constructor(
    private readonly h: Host,
    private readonly switches: Switches,
  ) {}

  async run(g: MobGroup, ambush: boolean): Promise<Outcome> {
    const { run, shell, stage } = this.h;
    await stage.field.swallow();
    const b = openBattle(run, g, ambush);
    // 처음 맞서는 주인과 왕은 저절로 지나가지 않게 직접 싸우게 한다. 이야기만 보려는 사람은 그대로 둔다
    if (b.boss && this.switches.auto && run.difficulty !== 'story' && !met(run, b.boss)) {
      this.switches.auto = false;
      shell.battle.announce('자동', '처음 만나는 상대라 껐다. 다시 켜도 된다');
    }
    // 지도에서 쌓인 말이 싸움 기록에 섞이지 않게 비운다
    shell.log.clear();
    await this.begin(b);
    await this.rounds(b, (events) => tallyRound(run, b, events));
    return this.close(b, g);
  }

  /** 연습장에서 겨룬다. 판에는 아무것도 남기지 않는다 */
  async spar(r: Rival): Promise<Drill> {
    const { run, shell, stage, sound, settings } = this.h;
    // 그림을 다 받은 뒤에 덮는다. 덮은 것은 곧 걷히므로 먼저 덮으면 받는 동안 마을이 다시 드러난다
    const buddy = buddyOf(run);
    await this.h.prepare([...new Set([regionAt(r.floor), ...landsOf(buddy ? [...r.mobs, buddy] : r.mobs)])]);
    await stage.field.swallow();
    const b = openYard(run, r, (Math.random() * 0xffffffff) >>> 0);
    const ledger = new Ledger(b);
    // 마을에서 쌓인 잡담이 싸움 기록에 섞이지 않게 비운다
    shell.log.clear();
    await this.begin(b);
    await this.rounds(b, (events) => ledger.read(events));
    const { drill } = ledger;
    sound.music(null);
    if (drill.result !== 'flee') {
      const won = drill.result === 'win';
      sound.jingle(won ? 'win' : 'lose');
      shell.boss.hide();
      shell.showBanner(won ? '이겼다!' : '쓰러졌다', won ? `${drill.rounds}턴 걸렸다` : '연습이라 잃은 것은 없다', 1500);
      await pause(settings.fast ? 500 : 1000);
    }
    shell.log.clear();
    shell.setMode(run.place);
    stage.show('field');
    stage.field.sync();
    this.h.refresh();
    return drill;
  }

  /** 싸움판을 펴고 적을 알린다 */
  private async begin(b: Battle): Promise<void> {
    const { run, shell, stage, sound } = this.h;
    // 지난 싸움이 끝난 뒤에 누른 정보는 잊는다
    this.wait(false);
    this.score(b);
    shell.setMode('battle');
    stage.show('battle');
    shell.battle.reset(b.yard !== null);
    this.vitals(b);
    shell.momentum.set(b.momentum);
    this.announce(b);
    shell.setPlace('1턴');
    shell.setGoal('');
    const boss = bossUnit(b);
    // 고친 뒤에 다시 싸울 때는 와 준 사람들이 처음부터 뒤에 서 있다
    const joined = boss?.mob === 'bulgasari' && boss.form > 0;
    // 주인의 체력은 이름을 알린 뒤에 떠오른다
    shell.root.classList.toggle('entering', boss !== null);
    await stage.battle.open(b, () => {
      if (joined) this.h.story.muster();
    });
    if (joined) {
      stage.battle.cheer();
      await pause(900);
      await this.h.story.watch(false, 900);
    }
    if (boss) {
      sound.play('bossname');
      const { bossTitle, bossAgain } = lairOf(b.boss!);
      await shell.cutin.lord(boss.name, (run.loop > 0 && bossAgain) || bossTitle);
      shell.root.classList.remove('entering');
    }
  }

  /** 끝날 때까지 턴을 거듭한다. count는 턴마다 벌어진 일을 센다 */
  private async rounds(b: Battle, count: (events: BattleEvent[]) => void): Promise<void> {
    const { run, shell, stage, sound } = this.h;
    this.live = true;
    this.gained = 0;
    this.charged = false;
    this.now = b;
    while (!b.over) {
      shell.setPlace(`${b.round}턴`);
      shell.momentum.escort(b.buddy?.mob ?? null, dueIn(b) ?? 0);
      if (this.curious) await this.info(b);
      if (!b.yard) this.teach(b);
      const events = resolveRound(b, await this.collect(b));
      shell.battle.watch();
      count(events);
      await stage.battle.play(events, {
        onEvent: (e) => this.follow(b, e),
        onBanner: (text, sub) => shell.showBanner(text, sub, this.h.settings.fast ? 700 : 1100),
        onCombo: (e) => {
          const [one, two] = e.uids.map((id) => starOf(b.units.find((u) => u.uid === id)!));
          return shell.cutin.combo(one!, two!, COMBOS[e.combo].name, this.h.settings.fast);
        },
        onScene: async (id) => {
          await this.h.story.play({ at: 'battle', id });
          // 싸움을 다시 열 때 규칙이 이것을 본다
          raiseFlag(run, id);
          if (id === 'void-fixed') shell.boss.mend(null);
          if (id === 'void-go') sound.music('final2');
          // 이어 틀 곡을 미리 풀어 두어 가장 큰 장면 앞에서 조용해지지 않게 한다
          if (id === 'void-lords') sound.ready('final2');
          if (id === 'void-last') sound.ready('ending');
        },
      });
      // 왕의 막대가 높아지기도 하므로, 그것을 먼저 맞춘 뒤 그 아래에 글을 놓는다
      this.vitals(b);
      stage.battle.refreshIntents();
    }
    this.live = false;
    this.now = null;
    this.wait(false);
  }

  /** 정보를 본다. 명령을 고르는 중이 아니면 이번 턴이 끝난 뒤에 연다. 싸우는 모습과 정보가 어긋나지 않게 한다 */
  look(): void {
    if (this.now && this.h.shell.battle.asking) void this.info(this.now);
    else this.wait(!this.curious);
  }

  private wait(on: boolean): void {
    this.curious = on;
    this.h.shell.battle.promiseInfo(on);
  }

  private info(b: Battle): Promise<void> {
    this.wait(false);
    return infoWindow(b, this.h.run, { guide: () => void this.h.guide(), tune: () => void this.h.tune() });
  }

  /** 한 턴에 하나씩만 가르친다. 급한 귀띔에 밀려 보이지 않은 것은 다음에 다시 꺼낸다 */
  private teach(b: Battle): void {
    const { run, shell } = this.h;
    const me = living(b, 'ally').find((u) => u.uid === leader(run).uid);
    if (run.loop > 0 || this.switches.auto || !me) return;
    for (const l of LESSONS) {
      const text = flagged(run, `lesson:${l.id}`) ? null : l.text(b, me, this.switches.command);
      if (!text) continue;
      shell.battle.teach(text, () => raiseFlag(run, `lesson:${l.id}`));
      return;
    }
  }

  private score(b: Battle): void {
    if (b.boss === 'bulgasari') this.h.sound.preload('final2', 'ending');
    this.h.sound.music(b.boss === 'bulgasari' ? (this.h.run.loop > 0 || flagged(this.h.run, 'void-fixed') ? 'final2' : 'final1') : b.boss ? 'boss' : 'battle');
  }

  private announce(b: Battle): void {
    const { log } = this.h.shell;
    const boss = bossUnit(b);
    log.add(boss ? `${subject(boss.name)} 천천히 돌아본다` : b.yard ? '연습을 시작한다' : `${foeNames(b)} 앞을 막는다`, boss ? 'bad' : 'plain');
    if (boss && b.tired > 0) log.add('지난번 싸움으로 조금 지친 기색이다', 'good');
    if (!b.ambush) return;
    log.add('뒤를 잡았다! 적은 첫 턴에 움직이지 못한다', 'good');
    this.h.shell.showBanner('뒤를 잡았다!', '적은 첫 턴을 쉰다', 1700);
  }

  private async close(b: Battle, g: MobGroup): Promise<Outcome> {
    const { run, shell, stage, sound } = this.h;
    const result = b.over!;
    tallyBattle(run, b);
    const cave = caveOf(run);
    const spoils = closeBattle(run, b, g);
    // 되살아나면 굴 밖이라 그 전에 센다
    const times = b.self ? lossesTo(run, b.self) : 0;
    const fallen = result === 'lose' ? killerOf(b) : null;
    // 사람들이 모두 와 준 뒤의 마지막 싸움에서는 혼자 서낭당으로 돌려보내지 않는다
    const held = b.boss === 'bulgasari' && flagged(run, 'void-fixed');
    const lost = result === 'lose' ? revive(run, held) : 0;
    this.h.save();
    if (result === 'win' && b.boss === 'bulgasari') await this.triumph(spoils!);
    else if (result === 'win') {
      sound.music(null);
      sound.jingle('win');
      if (run.party.length > 1) {
        const talker = anyOf(run.party.slice(1));
        const lines = b.units.some((u) => u.side === 'ally' && ratio(u) < CLOSE) ? CLOSE_LINES : WIN_LINES;
        shell.log.add(`${talker.name}: ${anyOf(lines[talker.cls])}`, 'chat');
      }
      const lord = bossUnit(b);
      shell.boss.hide();
      shell.showBanner(lord ? `${josa(MOBS[lord.mob!].name, '을', '를')} 이겼다!` : '이겼다!', rewardText(spoils!, this.gained), lord ? 3000 : 1500, lord !== null);
      await pause(lord ? (this.h.settings.fast ? 1200 : 2100) : this.h.settings.fast ? 350 : 700);
    } else if (result === 'lose') {
      sound.music(null);
      sound.jingle('lose');
      await shell.cover(true, 700);
      // 지도에 돌아와서도 쓰러진 이름이 줄줄이 남아 있지 않게 한다
      shell.log.clear();
      shell.log.add(held ? '누가 손을 잡아 일으켰다' : cave === 0 ? '서낭당 앞에서 눈을 떴다' : run.place === 'town' ? '굴 밖에서 눈을 떴다' : '같은 층에서 눈을 떴다');
    }
    if (run.place === 'town') {
      await this.h.settleIn();
      this.h.show();
    }
    else {
      shell.setMode('field');
      stage.show('field');
      stage.field.sync();
      // 싸움 앞의 장면에서 왕 곁에 있던 산군은 지고 돌아온 자리에 남지 않는다
      if (result === 'lose') await stage.field.gone(true);
    }
    this.h.refresh();
    if (result === 'lose') {
      await shell.cover(false, 300);
      const lord = b.self && times > 0 ? { name: MOBS[b.self].name, times } : null;
      if (held) {
        const pick = await onceMoreWindow(run, lord!.times);
        if (pick === 'ease') this.ease();
        return { result, spoils, tamed: b.tamed, again: pick !== 'later' };
      }
      const tips = [fallen && BESTIARY[fallen] ? `${MOBS[fallen].name}: ${BESTIARY[fallen]![1]}` : null, b.boss && hindsight(leader(run).slots, this.charged)].filter((x) => x !== null);
      if (await fallWindow(run, { lost, tips, young: quarryOf(run) !== null, lord, cave })) this.ease();
    }
    return { result, spoils, tamed: b.tamed };
  }

  private ease(): void {
    this.h.run.difficulty = 'story';
    this.h.shell.log.add('난이도를 이야기로 바꾸었다. 설정에서 되돌린다.', 'good');
    this.h.save();
  }

  /** 마지막 껍질을 벗긴 순간. 곧바로 떠들썩해지지 않고 한참 조용하다 */
  private async triumph(spoils: Spoils): Promise<void> {
    const { shell, stage, sound, story } = this.h;
    sound.music(null, 0.3);
    shell.boss.hide();
    shell.log.add(`불가살이를 이겼다. ${rewardText(spoils, this.gained)}`, 'gold');
    await pause(1900);
    if (!(await story.play({ at: 'battle', id: 'void-won' }))) {
      sound.jingle('win');
      stage.battle.cheer(6);
      await pause(1800);
    }
    await shell.cover(true, 900);
  }

  // ───────── 명령 ─────────

  /** 이번 턴의 명령을 모은다. 직접 고르지 않는 사람은 스스로 정한다 */
  private async collect(b: Battle): Promise<Record<string, Order>> {
    const orders: Record<string, Order> = {};
    const able = living(b, 'ally').filter((u) => canAct(u) && !has(u, 'charm'));
    const asked: Unit[] = [];
    const buddies = [...buddiesOf(this.h.run), ...b.tamed];
    /** 합격기를 고른 사람과 그 짝. 짝은 함께 나서므로 따로 묻지 않는다 */
    let pair: { by: string; mate: string } | null = null;
    const held = questioned(b, leader(this.h.run).uid);
    // 고르는 도중에 지휘와 자동을 켜고 끌 수 있어 매번 다시 본다
    while (!this.switches.auto) {
      const u = able.find((x) => !orders[x.uid] && x.uid !== pair?.mate && (asked.length === 0 || this.switches.command || held.includes(x.uid)));
      if (!u) break;
      const a = await this.h.shell.battle.ask(b, u, orders, { undo: asked.length > 0, combo: pair === null, buddies });
      if (a.kind === 'auto' || a.kind === 'leave') break;
      if (a.kind === 'undo') {
        const last = asked.pop()!;
        delete orders[last.uid];
        if (pair?.by === last.uid) pair = null;
        continue;
      }
      orders[u.uid] = a.order;
      asked.push(u);
      // 한 사람이라도 그만두면 끝나므로 나머지에게는 묻지 않는다
      if (b.yard && a.order.cmd.kind === 'flee') break;
      if (a.order.cmd.kind === 'combo') pair = { by: u.uid, mate: a.order.cmd.mate };
    }
    const stuck = Object.fromEntries(living(b, 'ally').filter((u) => !able.includes(u)).map((u) => [u.uid, REST]));
    // 자동일 때는 처음부터 모두 함께 정한다
    if (this.switches.auto) return { ...stuck, ...autoOrders(b, able) };
    const own = followOrders(b, orders);
    return { ...stuck, ...orders, ...(!b.yard && learning(this.h.run) ? soften(b, own) : own) };
  }

  // ───────── 재생을 따라가며 ─────────

  private vitals(b: Battle): void {
    const { party, boss: bar } = this.h.shell;
    party.set(b.units.filter((u) => u.side === 'ally').map(unitVital));
    const boss = bossUnit(b);
    if (!boss) return;
    if (bar.root.hidden) bar.show(boss.name, boss.hp, boss.maxHp);
    const rule = MOBS[b.self!].rule;
    bar.parts(rule?.kind === 'guises' ? rule.masks.length + 1 : 1);
    this.lord(boss);
    // 묻지 않는 턴에도 줄을 남겨 둔다. 판의 높이가 달라지면 그 아래에 놓인 글이 덮인다
    bar.ask(rule?.kind === 'riddle' ? (riddleOf(b, boss, rule)?.ask ?? '……') : null);
  }
  /** 왕의 막대를 이 모습에 맞춘다 */
  private lord(boss: Unit): void {
    const { boss: bar } = this.h.shell;
    this.guise = boss.mob!;
    bar.set(boss.hp, boss.maxHp, boss.mem.brink ?? 0);
    bar.title(boss.name);
    bar.shell(boss.mem.shell ?? 0);
    bar.dial(dialOf(boss));
    bar.status(Object.keys(boss.status) as StatusId[]);
  }

  /** 주인공이 끼운 기술로 끊을 수 있는 적인지. 닿지 않는 적의 기는 끊지 못한다 */
  private cuttable(b: Battle, uid: string): boolean {
    const me = unitOf(b, leader(this.h.run).uid);
    return me.slots.some((id) => SKILLS[id].cuts && skillTargets(b, me, id).some((f) => f.uid === uid));
  }

  /** 재생 중인 사건을 일행의 상태와 기록에 옮긴다 */
  private follow(b: Battle, e: BattleEvent): void {
    const { party, log, boss: bar, momentum } = this.h.shell;
    const unit = (uid: string): Unit | undefined => b.units.find((u) => u.uid === uid);
    const name = (uid: string): string => unit(uid)?.name ?? (uid === BUDDY ? buddyName(b.buddy!.mob) : '');
    const lord = 'uid' in e && b.boss !== null && unit(e.uid)?.mob === b.boss;
    switch (e.t) {
      case 'damage':
      case 'heal':
      case 'revive':
        party.patch(e.uid, { hp: e.hp });
        if (!lord) return;
        bar.set(e.hp);
        // 마지막 일격이 들어간 순간부터는 무너지는 소리만 들린다
        if (e.hp === 0) this.h.sound.music(null, 0.12);
        return;
      case 'maxhp':
        if (lord) bar.set(e.hp, e.maxHp);
        return;
      case 'momentum':
        if (!momentum.set(e.value)) return;
        this.h.sound.play('momentum');
        log.add(`기세가 가득 찼다! ${living(b, 'ally').length > 1 ? '둘이 함께 합격기를 쓸 수 있다' : '곁에 동료가 서면 합격기를 쓸 수 있다'}`, 'gold');
        return;
      case 'mp':
        party.patch(e.uid, { mp: e.mp });
        return;
      case 'exp':
        if (e.uid === 'me') this.gained += e.gain;
        party.patch(e.uid, { exp: e.exp });
        return;
      case 'level':
        party.patch(e.uid, { level: e.level, hp: e.hp, maxHp: e.maxHp, mp: e.mp, maxMp: e.maxMp });
        return;
      case 'status':
        if (lord) bar.mark(e.status, e.on);
        party.mark(e.uid, e.status, e.on, e.n);
        return;
      case 'named':
        party.patch(e.uid, { named: e.count });
        return;
      case 'shell':
        if (lord) bar.shell(e.left);
        return;
      case 'gauge': {
        // 규칙은 이미 턴을 다 치렀으므로 사건에 적힌 눈금을 그린다
        bar.dial(dialOf({ mob: this.guise!, mem: { ...unit(e.uid)!.mem, gauge: e.now } }));
        return;
      }
      case 'become':
        if (lord) this.lord(e.unit);
        return;
      case 'cheer':
        this.h.shell.cheers.add(e.text, e.name);
        log.add(`${e.name}: ${e.text}`, 'chat');
        return;
      case 'charge':
        if (!MOB_SKILLS[e.skill].duel && this.cuttable(b, e.uid)) this.charged = true;
        return;
      case 'mend':
        bar.mend(e.share);
        log.add(`쇠껍질이 깨지는 중 ${Math.round(e.share * 100)}%`, 'server');
        return;
      case 'skill':
        this.linked.clear();
        if (!e.echo) log.add(`${name(e.uid)}, ${SKILLS[e.skill].name}`);
        return;
      case 'link':
        // 여럿에게 한꺼번에 터져도 한 번만 적는다
        if (this.linked.has(e.link)) return;
        this.linked.add(e.link);
        log.add(`연계 ${LINKS[e.link].name}! ${LINKS[e.link].then}`, 'gold');
        return;
      case 'combo':
        log.add(`${e.uids.map(name).join(', ')} 합격기! ${COMBOS[e.combo].name}`, 'gold');
        return;
      case 'mobskill':
        log.add(`${name(e.uid)}, ${MOB_SKILLS[e.skill].name}`);
        return;
      case 'down':
        party.patch(e.uid, { hp: 0, status: [], named: 0 });
        // 형제가 모두 쓰러져 함께 진 왕은 맞지 않고 쓰러진다
        if (lord) {
          bar.set(0);
          this.h.sound.music(null, 0.12);
        }
        log.add(`${subject(name(e.uid))} 쓰러졌다`, unit(e.uid)?.side === 'ally' ? 'bad' : 'plain');
        return;
      case 'say':
        log.add(`${name(e.uid)}: ${e.text}`, 'chat');
        return;
      case 'log':
        log.add(e.text, e.tone);
        return;
      default:
        return;
    }
  }
}

const regionAt = (floor: FloorId): RegionId => ALL_FLOORS.find((f) => f.id === floor)!.region;
/** 이 주인이나 왕이 사는 곳. 굴에서는 다른 곳에서 만난다 */
const lairOf = (boss: BossId): RegionDef => Object.values(REGIONS).find((r) => r.boss === boss)!;

/** 이긴 싸움에서 얻은 것. 얻지 못한 것은 적지 않는다 */
export const rewardText = ({ coins, mats = [] }: Spoils, exp: number): string =>
  [coins > 0 && `돈 ${jeon(coins)}`, exp > 0 && `경험 ${exp}`, ...mats.map((m) => `${matName(m.id)} ${m.n}개`)].filter(Boolean).join(', ');

const pause = (ms: number): Promise<void> => new Promise((ok) => setTimeout(ok, ms));

const starOf = (u: Unit): Star => ({ cls: u.cls!, rank: dressIn(u) });

/** 졌을 때 귀띔할 상대. 주인이 있으면 주인, 없으면 남은 적 가운데 가장 아프게 때리는 것 */
const killerOf = (b: Battle): MobId | null => b.self ?? living(b, 'enemy').reduce<Unit | null>((a, x) => (a && a.atk >= x.atk ? a : x), null)?.mob ?? null;

function foeNames(b: Battle): string {
  const list = new Map<string, number>();
  for (const u of b.units) if (u.side === 'enemy') list.set(u.name, (list.get(u.name) ?? 0) + 1);
  return josa([...list].map(([n, c]) => (c > 1 ? `${n} ${c}마리` : n)).join(', '), '이', '가');
}
