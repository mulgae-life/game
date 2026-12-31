import { enterCave, gatesOf, nextFloor, putOn } from '../core/cave';
import { WALL, costOf, crafting, growable, madeOf, matsOf, oddIn, ready, type Haul } from '../core/craft';
import { fulfilled, underway } from '../core/deeds';
import { endOf, type Field, type MobGroup } from '../core/field';
import { bench } from '../core/market';
import { slotSkill } from '../core/party';
import { leftIn, passBy, prizeOf } from '../core/room';
import {
  PICK, beaten, bondOf, buddiesOf, buddyOf, caveOf, chestGuard, cleared, companion, count, densAt, drinkSpring, enter, flagged, floorOf, folkOf, freshSkills, goTown, heed, honorOf, joinMate, lastNight, leader, lowerFlag, native, openChest, pickLoot, pickNote, pray, raiseFlag, regionOf, ringAt, resettle, stackCairn, tally, wearCharm, type Run, type Spoils, wearer, takeAlong,
} from '../core/run';
import { apart, dawned, emptied, errandOf, foeAhead, gathering, headsOf, homeward, lordAhead, matsHere, opensNew, prizeFoe, quarryOf, sceneFor, songOf, thirteenth } from '../core/story';
import { finished, giftOf, leadsOf, settleTales, taleBy, taleWith, talesAt, type Lead } from '../core/tales';
import type { Folk } from '../core/town';
import type { Drill, Rival } from '../core/yard';
import type { BossId, Buddy, CharmId, MobId, Pt, RegionId } from '../core/types';
import { bondStage } from '../data/buddies';
import { PRIZES, TIGER_SAYS, charmsAt, hallOf, tigerAt } from '../data/cave';
import { CLASSES, SPIRITS, SPIRIT_IDS } from '../data/classes';
import { HABITS, craftName, matName, oddName } from '../data/craft';
import { REGIONS, ringOf } from '../data/floors';
import { TALES, settlerOf } from '../data/tales';
import { CHARMS } from '../data/gear';
import type { HonorDef } from '../data/honors';
import { MOBS, isLord } from '../data/mobs';
import { ITEMS, ITEM_IDS } from '../data/items';
import { MATE_CHATTER, TOWN_CHATTER } from '../data/lines';
import { questOf, type QuestId } from '../data/quests';
import { SKILLS } from '../data/skills';
import { guestOf } from '../data/story/guests';
import { GM_NOTE, NOTES, noteOf } from '../data/story/notes';
import type { Faced } from '../data/story/step';
import { GM_TALK, LORD_TALK, NPC_TALK, SMITH_WALL } from '../data/story/village';
import { PLACES, TOWN_CUSHION, type NpcId, type Place } from '../data/town';
import { boardWindow } from '../ui/boardWindow';
import { buddyWindow, growth, newBuddyWindow } from '../ui/buddyWindow';
import { caveWindow, pickWindow } from '../ui/caveWindow';
import { charmWindow, gearWindow, spiritWindow } from '../ui/gearWindow';
import { heroWindow } from '../ui/heroWindow';
import { mapWindow } from '../ui/mapWindow';
import { noteWindow, willowWindow } from '../ui/noteWindows';
import { schoolWindow } from '../ui/schoolWindow';
import { innWindow, peddlerWindow, smithyWindow } from '../ui/shopWindows';
import { learnedWindow, skillWindow } from '../ui/skillWindow';
import { warmBust } from '../ui/sprite';
import { taleWindow } from '../ui/taleWindow';
import { cairnWindow, mateWindow, roundWindow, shrineWindow, steleWindow, wellWindow, type Onward } from '../ui/spotWindows';
import { confirmWindow } from '../ui/window';
import { yardWindow, type Past } from '../ui/yardWindow';
import { jeon, josa, subject } from '../ui/words';
import type { FieldHooks } from '../view/FieldScene';
import type { Ending } from './Ending';
import type { Fight } from './Fight';
import { anyOf, type Host } from './host';

interface Desk extends Host {
  readonly fight: Fight;
  readonly ending: Ending;
  /** 지도를 멈춰 두고 일을 치른 뒤 다시 움직이게 한다. onward이면 스틱을 밀고 있던 쪽으로 이어 걷는다 */
  during(work: () => Promise<void>, onward?: boolean): void;
}

const wait = (ms: number): Promise<void> => new Promise((ok) => setTimeout(ok, ms));

/** 마을 잡담 사이의 시간(초). 이 범위에서 고른다 */
const CHATTER = [6, 14] as const;

/** 마을과 사냥터에서 벌어지는 일. 부딪히거나 누른 것마다 할 일을 정한다 */
export class Walk implements FieldHooks {
  /** 지금 곁에 있는 마을의 장소 */
  private near: Place | null = null;
  /** 굴에서 마지막으로 앞에 선 무리 */
  private faced: MobGroup | null = null;
  private hush: number = CHATTER[0];
  /** 아직 하지 않은 잡담. 한 바퀴 다 돌기 전에는 같은 말을 되풀이하지 않는다 */
  private readonly unsaid = new Map<readonly string[], string[]>();
  /** 다 들어준 부탁 가운데 이미 알린 것 */
  private readonly told = new Set<QuestId>();
  /** 줍지 않은 쪽지가 있다고 이미 알린 층 */
  private warned: Field | null = null;
  /** 연습장에서 상대마다 마지막으로 겨룬 결과 */
  private readonly drills = new Map<string, Drill>();

  constructor(private readonly h: Desk) {}

  // ───────── 자리 옮기기 ─────────

  /** 지금 자리를 화면에 펼친다 */
  show(): void {
    const { run, shell, stage, sound } = this.h;
    this.near = null;
    shell.setMode(run.place);
    stage.show('field');
    this.lay();
    // 굴의 방은 한눈에 들어야 하므로 지도마다 배율이 다르다
    stage.resize();
    sound.music(songOf(run));
    if (run.place === 'field') {
      sound.preload('battle', regionOf(run).id === 'void' ? 'final1' : 'boss');
      warmBust(regionOf(run).boss);
    }
    this.h.refresh();
  }

  /** 곁 이야기의 표시를 지금 단계에 맞춘다. 사냥터에 새로 선 것은 알리고 돌려준다. 마을은 자주 드나드는 곳이라 되풀이해 알리지 않는다 */
  private mark(): Lead[] {
    const { run } = this.h;
    const fresh = settleTales(run);
    if (run.place === 'town') return [];
    this.point(fresh);
    return fresh;
  }

  /** 표시를 세우고 지도를 그린다 */
  private lay(): void {
    this.mark();
    this.h.stage.field.show(this.h.run, this);
  }

  /** 지도를 그려 둔 채로 표시만 맞춘다. 이미 알린 것을 돌려준다 */
  private settle(): Lead[] {
    const said = this.mark();
    this.h.stage.field.sync();
    this.h.refresh();
    return said;
  }

  /** 다음에 무엇을 할지 기록에 남긴다 */
  private point(leads: Lead[]): void {
    for (const { tale, stage } of leads) this.h.shell.log.add(`${tale.name}: ${stage.todo}`, 'gold');
  }

  /** 판을 막 펼친 뒤. 하다 만 일이 있으면 마저 하고, 들어서는 장면을 튼다 */
  async resume(): Promise<void> {
    const { run } = this.h;
    this.told.clear();
    this.drills.clear();
    for (const q of underway(run)) if (fulfilled(run, q.id)) this.told.add(q.id);
    // 옛 이야기로 하던 판에는 밀린 장면보다 먼저 바뀐 이야기를 알려 준다
    if (!flagged(run, 'scene:home')) await this.h.story.play({ at: 'recall' });
    // 물러난 주인은 주인공이 바라보던 앞 칸에 있었다
    if (run.place === 'field' && caveOf(run) === 0 && floorOf(run).last && beaten(run, regionOf(run).id)) await this.aftermath(regionOf(run).boss, endOf(run.pos, [run.facing]));
    // 만든 사람들까지 보아야 바퀴가 넘어간다. 도중에 닫았으면 거기서부터 잇는다
    if (cleared(run)) return this.finale();
    // 호랑이를 이긴 장면이 나오기 전에 닫았으면 이어서 보여 준다
    if (caveOf(run) > 0 && run.field.exit) await this.parting(endOf(run.pos, [run.facing]));
    await this.spoils();
    await this.owed();
    await this.arrive();
  }

  /** 들어선 자리에서 처음 보는 이야기를 튼다 */
  async arrive(): Promise<void> {
    const { story, run } = this.h;
    if (run.place === 'field') {
      if (await story.play({ at: 'floor' })) this.settle();
      return;
    }
    const known = new Set(leadsOf(run).map((l) => l.tale.id));
    const sat = honorOf(run);
    // 마을에서는 큰 장면 뒤에 돌아온 사람의 장면이 이어지기도 한다
    while (await story.play({ at: 'town' }));
    await this.seat(sat);
    this.settle();
    this.hear(leadsOf(run).filter((l) => !known.has(l.tale.id)));
  }

  /** 새로 들을 수 있게 된 곁 이야기를 알린다 */
  private hear(fresh: Lead[]): void {
    const [first] = fresh;
    if (!first) return;
    this.h.shell.toasts.add({ icon: 'ui_tale', title: '새 곁 이야기', text: `${first.tale.name}${fresh.length > 1 ? ` 말고도 ${fresh.length - 1}편이 더 있다. 일지에 적어 두었다.` : `. ${first.stage.todo}`}` });
    this.h.sound.play('page');
  }

  /** along은 화면이 어두운 동안 할 일이다 */
  private async move(change: (run: Run) => void, along?: () => Promise<void>): Promise<void> {
    const { shell, sound, run } = this.h;
    sound.play('gate');
    await shell.cover(true, 260);
    await along?.();
    change(run);
    await this.h.settleIn();
    this.show();
    this.h.save();
    await shell.cover(false, 260);
    await this.arrive();
  }

  private home(): Promise<void> {
    return this.move(goTown);
  }

  private async descend(depth: number): Promise<void> {
    await this.move((run) => enter(run, depth));
    const { run, shell } = this.h;
    shell.log.add(`${josa(this.h.shell.placeName, '으로', '로')} 들어섰다`);
    if (floorOf(run).last && !beaten(run, regionOf(run).id)) shell.log.add('안쪽에서 큰 숨소리가 난다', 'bad');
    const odd = run.field.groups.flatMap((g) => g.mobs[oddIn(run, g)] ?? []);
    for (const mob of odd) shell.log.add(`${josa(oddName(mob), '이', '가')} 섞여 있다. 귀한 것이라 재료를 많이 준다.`, 'gold');
  }

  /** 그 자리에서 고른 대로 간다 */
  private async onward(to: Onward): Promise<void> {
    if (to === 'town') await this.home();
    else if (to === 'again') await this.descend(this.h.run.depth);
  }

  /** 호랑이굴의 층으로 내려간다 */
  private async sink(floor: number): Promise<void> {
    const { run, shell, sound } = this.h;
    const from = caveOf(run);
    const gate = gatesOf(run).at(-1);
    // 미끄러지는 동안 지나치는 층을 센다
    await this.move((r) => enterCave(r, floor), async () => {
      if (from > 0) for (let n = from + 1; n < floor; n++) {
        shell.showBanner(`${n}층`, '', 600, true);
        sound.play('slide', { rate: 1 + (n - from) * 0.15 });
        await wait(260);
      }
    });
    if (from > 0 && floor > from + 1) shell.log.add(`혀를 타고 ${floor}층까지 미끄러져 내려왔다`);
    shell.log.add(`이 층에는 ${josa(regionOf(run).name, '이', '가')} 들어와 있다`);
    const now = gatesOf(run).at(-1)!;
    if (now !== gate) shell.log.add(`다음에는 ${now}층부터 내려간다`, 'good');
    if (from === 0 || charmsAt(floor) === charmsAt(from)) return;
    shell.log.add(`이제 노리개를 ${charmsAt(floor)}개까지 단다`, 'good');
    const was = buddyOf(run);
    await heroWindow(run, leader(run).uid, () => this.h.refresh(), 'charm');
    await this.swapped(was);
  }

  // ───────── 걷는 동안 ─────────

  onStep(): void {
    this.h.refresh();
    if (count(this.h.run, 'step') % 14 === 0) this.h.save();
  }

  onTick(): void {
    this.h.shell.map.draw(this.h.run);
  }

  onNear(p: Place | null): void {
    if (p === this.near) return;
    this.near = p;
    this.h.shell.setAct(p ? p.act : null);
  }

  /** 굴에서 길을 고르기 전에 길 끝에 무엇이 있는지 알린다. 누가 지키는지는 할 일 줄에 적힌다 */
  onFoe(g: MobGroup | null): void {
    const { run, shell } = this.h;
    shell.setAct(g ? '덤빈다' : null);
    if (g && g !== this.faced) shell.log.add(hallOf(caveOf(run)) === 'tiger' ? TIGER_SAYS : PRIZES[prizeOf(run.field, g)].says, 'gold');
    this.faced = g;
  }

  /** 곁에 있는 곳에 들르거나, 붙어 서 있는 것에 손을 댄다 */
  act(): void {
    if (this.near) this.onPlace(this.near);
    else this.h.stage.field.poke();
  }

  /** 다음 할 일이 있는 곳까지 걸어간다 */
  errand(): void {
    const { run, stage } = this.h;
    if (caveOf(run) > 0) return this.lead();
    if (run.place === 'field') {
      const prize = prizeFoe(run);
      if (prize) return stage.field.hunt(prize);
      if (gathering(run)) return this.h.during(() => this.onward('again'));
      const done = homeward(run);
      const shrine = run.field.props.find((p) => p.kind === 'shrine0');
      if (done && shrine) return stage.field.head(shrine, true);
      const boss = done ? undefined : run.field.groups.find((g) => g.boss);
      const prey = run.field.mate ? null : (quarryOf(run) ?? lordAhead(run));
      if (prey) stage.field.hunt(prey);
      else if (!run.field.mate && run.field.exit) this.leave(run.field, run.field.exit);
      else stage.field.head(run.field.mate ?? boss ?? run.field.start, run.field.mate !== null);
      return;
    }
    const at = errandOf(run)?.at;
    const p = PLACES.find((x) => x.id === at);
    if (p) this.h.stage.field.visit(p);
  }

  /** 굴에서 다음에 할 일로 걸어간다. 어느 길로 갈지는 스스로 고른다 */
  private lead(): void {
    const { run, stage, shell } = this.h;
    const { exit, props } = run.field;
    const foe = foeAhead(run);
    const shrine = run.prayed ? undefined : props.find((p) => p.kind === 'shrine0');
    const prize = leftIn(run.field);
    if (shrine ?? prize) stage.field.head((shrine ?? prize)!, true);
    else if (exit) stage.field.head(exit, false);
    else if (foe) stage.field.hunt(foe);
    else shell.log.add('갈 길을 누르면 그 앞에 가서 살펴본다. 길마다 끝에 있는 것이 다르다.');
  }

  /** 다음 층으로 간다. 되돌아오는 문이 없으므로 쪽지가 남아 있으면 문 앞에서 한 번 멈춘다 */
  private leave(f: Field, exit: Pt): void {
    const missed = this.warned !== f && f.spots.some((s) => s.kind === 'note' && !s.used);
    this.h.stage.field.head(exit, false, missed ? 1 : 0);
    if (!missed) return;
    this.warned = f;
    this.h.shell.log.add('쪽지가 남아 있다. 한 번 더 누르면 그냥 들어간다', 'gold');
  }

  /** 1초마다. 마을에 모인 사람들이 가끔 떠든다 */
  second(): void {
    const { run, stage, shell } = this.h;
    if (run.place !== 'town' || --this.hush > 0) return;
    this.hush = CHATTER[0] + Math.floor(Math.random() * (CHATTER[1] - CHATTER[0]));
    const when = dawned(run) ? 'later' : apart(run) ? 'apart' : 'eve';
    // 동료는 저마다 제 말투가 있다
    const mates = run.party.slice(1).map((h) => ({ id: h.cls, name: h.name, lines: MATE_CHATTER[when][h.cls] }));
    const users = folkOf(run).flatMap((f) => (f.kind === 'user' ? [{ id: f.id, name: f.name, lines: TOWN_CHATTER[when === 'later' ? when : 'eve'] }] : []));
    const crowd = [...mates, ...users];
    if (crowd.length === 0) return;
    const who = anyOf(crowd);
    const { lines } = who;
    const left = this.unsaid.get(lines)?.length ? this.unsaid.get(lines)! : [...lines].sort(() => Math.random() - 0.5);
    this.unsaid.set(lines, left);
    const text = left.at(-1)!;
    if (!stage.field.chatter(who.id, text)) return;
    left.pop();
    shell.log.add(`${who.name}: ${text}`, 'chat');
  }

  // ───────── 싸움 ─────────

  onTouch(g: MobGroup, ambush: boolean): void {
    this.h.during(async () => void (await this.meet(g, ambush)));
  }

  private async meet(g: MobGroup, ambush: boolean): Promise<boolean> {
    const { run, story } = this.h;
    const cave = caveOf(run) > 0;
    const boss = g.boss && !cave ? regionOf(run).boss : null;
    const spot = { x: g.x, y: g.y };
    if (boss) await story.play({ at: 'before', boss });
    const pal = companion(run);
    const known = buddiesOf(run);
    const { result, spoils, tamed, again } = await this.h.fight.run(g, ambush);
    if (again) return this.meet(g, false);
    if (result === 'win' && boss === 'bulgasari') {
      await this.aftermath(boss, spot);
      await this.finale();
      return true;
    }
    this.h.sound.music(songOf(run));
    if (result !== 'win') {
      await this.welcome(tamed, known);
      return false;
    }
    if (cave) await this.passed(spot);
    // 물러난 주인의 이야기를 먼저 듣고 얻은 것을 챙긴다. 이긴 흥이 창을 닫는 사이에 식지 않게 한다
    if (boss) await this.aftermath(boss, spot);
    this.tell('이겼다', spoils!);
    await this.spoils();
    await this.owed();
    await this.welcome(tamed, known);
    this.bonded(pal);
    if (!g.boss) await story.play({ at: 'won' });
    this.settle();
    this.remind();
    const here = matsHere(run);
    if (!boss && here.some((id) => growable(run, id)) && emptied(run)) await this.onward(await roundWindow(run, here));
    // 이긴 자리에 들을 이야기가 남았으면 돌아가자고 하지 않는다
    if (boss && !run.field.spots.some((s) => s.kind === 'tale') && (await confirmWindow('마을로 돌아갈까', isLord(boss) ? this.news(regionOf(run).id) : this.crowned(boss), '돌아간다', '더 둘러본다'))) await this.home();
    return true;
  }

  /** 함께 이겨 정이 한 단계 깊어졌으면 알린다 */
  private bonded(was: Buddy | null): void {
    const { run, shell } = this.h;
    // 그사이 새 길동무로 바꾸었을 수 있다
    const stage = was ? bondStage(bondOf(run, was.mob)) : 0;
    if (!was || stage <= was.stage) return;
    const title = `${josa(MOBS[was.mob].name, '과', '와')} 정이 깊어졌다`;
    const text = `이제 ${growth(was.mob, stage)}`;
    shell.toasts.add({ icon: 'ui_heart', title, text });
    shell.log.add(`${title}. ${text}`, 'good');
    this.h.sound.play('mastery');
  }

  /** 싸우다 따라온 것을 맞는다. 이미 사귄 것이면 정만 더 든다 */
  private async welcome(tamed: readonly MobId[], known: readonly MobId[]): Promise<void> {
    const { run, shell, sound } = this.h;
    const was = buddyOf(run);
    for (const mob of new Set(tamed)) {
      const { name } = MOBS[mob];
      if (known.includes(mob)) {
        shell.log.add(`${josa(name, '과', '와')} 정이 더 들었다`, 'good');
        continue;
      }
      sound.jingle('join');
      const along = await newBuddyWindow(run, mob);
      if (along) takeAlong(run, mob);
      shell.log.add(along ? `${josa(name, '이', '가')} 함께 간다` : `${josa(name, '은', '는')} 버들골로 놀러 갔다`, 'good');
      this.h.save();
    }
    await this.swapped(was);
  }

  /** 길동무를 바꾸었으면 그 그림을 받아 다시 세운다 */
  async swapped(was: MobId | null): Promise<void> {
    const { run } = this.h;
    if (buddyOf(run) === was) return;
    await this.h.settleIn();
    if (run.place === 'field') return;
    resettle(run);
    this.show();
  }

  /** 굴의 길 하나를 뚫었다. 나머지 길이 무너지고 문이 열린다 */
  private async passed(spot: Pt): Promise<void> {
    const { run, stage, sound } = this.h;
    this.lay();
    const fallen = run.field.props.filter((p) => p.kind === 'rubble0');
    if (fallen.length > 0) {
      sound.play('snowslide');
      stage.field.shake(420, 0.008);
      for (const p of fallen) stage.field.fx('poof', p.x * 24 + 12, p.y * 24 + 6);
    }
    await this.parting(spot);
  }

  /** 굴의 호랑이를 처음 이긴 뒤의 이야기. 굴에만 사는 호랑이는 연기가 되지 않고 그 자리에 앉아 말한다 */
  private async parting(spot: Pt): Promise<void> {
    const { run, stage, story } = this.h;
    const tiger = tigerAt(caveOf(run));
    const stays = native(tiger) && sceneFor(run, { at: 'passed' }) !== null;
    if (stays) stage.field.invite(tiger, spot);
    await story.play({ at: 'passed' });
    if (stays) stage.field.dismiss(true);
  }

  /** 주인을 잡은 뒤에 달라진 것. 결말 뒤에는 모두 열려 있고 기다리는 소식도 없다 */
  private news(region: RegionId): string {
    const { run } = this.h;
    const won = `${REGIONS[region].name}의 주인을 잡았다.`;
    if (run.loop > 0) return won;
    const dens = densAt(run, region).length;
    return `${won} 버들골에 소식이 와 있을 것이다.${dens > 0 ? ` 성문의 지도에 둘레의 사냥터 ${dens}곳도 열렸다.` : ''}`;
  }

  /** 왕을 이긴 뒤에 달라진 것. 띠의 신을 이기면 다음 마당이 열린다. 새로 생긴 곳의 이름은 마을의 장면이 먼저 말한다 */
  private crowned(boss: BossId): string {
    const { run } = this.h;
    const { id, name } = regionOf(run);
    const ring = ringOf(id);
    // 다시 이긴 것이면 새로운 곳은 이미 열려 있다
    const first = count(run, `kill:${boss}`) === 1;
    if (!ring) return `${name}의 왕을 잡았다.${first && opensNew(boss) ? ' 버들골에 소식이 와 있을 것이다.' : ''}`;
    const next = first && ringAt(run, ring).find((d) => REGIONS[d].after === boss);
    return `${name}의 신에게 도장을 받았다.${next ? ` 성문의 지도에 ${josa(REGIONS[next].name, '이', '가')} 열렸다.` : ''}`;
  }

  /** 이긴 주인에게 아직 듣지 않은 이야기가 있는지 */
  private unheard(boss: BossId): boolean {
    const { run } = this.h;
    // 주인의 이야기는 첫 바퀴에만, 왕의 이야기는 처음 이겼을 때 나온다
    return run.loop > 0 && isLord(boss) ? boss === 'imugi' : !flagged(run, `scene:after-${boss}`);
  }

  /** 주인을 이긴 뒤의 이야기. 물러난 주인이 그 자리에 앉아 있다 */
  private async aftermath(boss: BossId, spot: { x: number; y: number }): Promise<void> {
    const { stage, story, run, shell, sound } = this.h;
    if (!this.unheard(boss)) return;
    stage.field.invite(boss, spot);
    await shell.cover(false, boss === 'bulgasari' ? 900 : 0);
    await story.play({ at: 'after', boss });
    stage.field.dismiss(boss !== 'bulgasari');
    if (boss !== 'bulgasari') sound.music(songOf(run));
  }

  /** 마지막 주인을 이긴 뒤. 끝까지 보고 나서 그 싸움에서 얻은 것을 챙긴다 */
  private async finale(): Promise<void> {
    await this.h.ending.run();
    await this.spoils();
    await this.owed();
  }

  /** 주인에게서 얻었지만 아직 보지 못한 것. 누가 달지 묻지 않은 노리개와 읽지 않은 쪽지 */
  private async owed(): Promise<void> {
    const { run } = this.h;
    for (const id of run.charms.filter((c) => flagged(run, `owe:${c}`))) await this.charm(id);
    for (const id of SPIRIT_IDS.filter((s) => flagged(run, `owe:${s}`))) {
      this.h.sound.jingle('item');
      if (await spiritWindow(run, id)) heed(run, id);
      lowerFlag(run, `owe:${id}`);
      this.h.shell.log.add(`${josa(SPIRITS[id].name, '이', '가')} ${CLASSES[SPIRITS[id].cls].name}의 몸에 배었다`, 'gold');
      this.h.save();
    }
    for (const id of run.notes.filter((n) => flagged(run, `owe:${n}`))) {
      await this.note(id, '주인이 앉았던 자리에 쪽지가 한 장 있었다');
      lowerFlag(run, `owe:${id}`);
    }
  }

  /** 싸워서 얻은 장비와 기술 */
  private async spoils(): Promise<void> {
    const { run, shell } = this.h;
    if (flagged(run, PICK)) {
      const worn = pickLoot(run, await pickWindow(run));
      if (worn) shell.log.add(`${subject(wearer(run, worn).name)} ${josa(worn.name, '을', '를')} 갖추었다`, 'good');
      this.h.refresh();
      this.h.save();
    }
    await this.loot();
    await this.study();
  }

  /** 주운 장비를 정리한다 */
  private async loot(): Promise<void> {
    const { shell, run } = this.h;
    await gearWindow(run, {
      sold: (g) => shell.log.add(`${josa(g.name, '은', '는')} 지금 것보다 못해 ${jeon(g.price)}에 팔았다`),
      change: () => this.h.refresh(),
    });
  }

  /** 주인공이 새로 배운 기술을 보이고, 빈 자리가 없으면 어디에 끼울지 묻는다. 동료는 스스로 바꿔 낀다 */
  private async study(): Promise<void> {
    const { run, shell } = this.h;
    const me = leader(run);
    const fresh = freshSkills(run);
    // 여러 개가 밀려 있으면 창을 줄줄이 띄우지 않는다
    const show = fresh.length <= 2;
    let later = false;
    for (const id of fresh) {
      const worn = me.slots.includes(id);
      if (worn && show) await learnedWindow(id);
      const at = !worn && show ? await skillWindow(me, id, run.flags) : null;
      // 창을 보다가 닫으면 이어서 할 때 다시 묻는다
      raiseFlag(run, `skill:${id}`);
      if (worn) continue;
      if (at === null) later = true;
      else {
        slotSkill(me, at, id);
        me.picked = true;
        shell.log.add(`${josa(SKILLS[id].name, '을', '를')} 끼웠다`, 'good');
      }
    }
    if (later) {
      raiseFlag(run, 'skill-later');
      shell.log.add('새 기술은 인물 창의 기술에서 끼운다');
    }
    this.h.refresh();
  }

  private async note(id: string, how: string): Promise<void> {
    const { run, story, shell } = this.h;
    await story.play({ at: 'note' });
    await noteWindow(run, id);
    shell.log.add(`${how} (${run.notes.length}/${NOTES.length})`, 'gold');
  }

  /** 새로 얻은 노리개를 그 자리에서 단다 */
  private async charm(id: CharmId): Promise<void> {
    const { shell, sound, run } = this.h;
    sound.jingle('item');
    const uid = await charmWindow(run, id);
    lowerFlag(run, `owe:${id}`);
    if (!uid) return;
    if (caveOf(run) > 0) putOn(run, uid, id, caveOf(run));
    else wearCharm(run, uid, id);
    shell.log.add(`${subject(run.party.find((h) => h.uid === uid)!.name)} ${josa(CHARMS[id].name, '을', '를')} 달았다`, 'good');
    this.h.refresh();
    this.h.save();
  }

  private tell(what: string, got: Spoils): void {
    const { shell, run } = this.h;
    const parts = [got.coins > 0 && `돈 ${jeon(got.coins)}`, got.acorn > 0 && `도토리 ${got.acorn}개`, ...ITEM_IDS.map((id) => got.items[id] && `${ITEMS[id].name} ${got.items[id]}개`)].filter(Boolean);
    shell.log.add(parts.length > 0 ? `${what}. ${parts.join(', ')}` : what, 'gold');
    for (const m of got.mats ?? []) this.hauled(m);
    // 도토리는 여러 번 주워 모으는 것이라 처음에만 쓸 데를 알려 준다
    if (got.acorn > 0 && !flagged(run, 'acorn')) {
      raiseFlag(run, 'acorn');
      shell.log.add('도토리는 주막에서 사 준다. 게시판에도 찾는 사람이 있다.');
    }
    this.h.refresh();
  }

  /** 얻은 재료를 알린다. 만들거나 키울 만큼 막 찼으면 크게 알린다 */
  private hauled({ id, n }: Haul): void {
    const { run, shell, sound } = this.h;
    const [has, cost] = [matsOf(run, id), costOf(run, id)];
    shell.log.add(`${matName(id)} ${n}개 (${has}/${cost})`, 'good');
    if (!ready(run, id) || has - n >= cost) return;
    shell.toasts.add({ icon: HABITS[id].icon, title: `${josa(matName(id), '을', '를')} 다 모았다`, text: `대장간에서 ${josa(craftName(id, leader(run).cls), '을', '를')} ${madeOf(run, id) ? '키운다' : '만든다'}` });
    sound.play('mastery');
  }

  /** 다 들어준 부탁이 있으면 한 번 알린다 */
  private remind(): void {
    const { run, shell } = this.h;
    for (const q of underway(run)) {
      if (!fulfilled(run, q.id) || this.told.has(q.id)) continue;
      this.told.add(q.id);
      shell.toasts.add({ icon: 'scroll', title: '부탁을 다 들어주었다', text: `${questOf(q.id).title}. 게시판에 알리면 된다.` });
      this.h.sound.play('page');
    }
  }

  // ───────── 길에서 만나는 것 ─────────

  onMate(): void {
    this.h.during(async () => {
      const { run, story, stage, sound, shell } = this.h;
      const cls = run.field.mate?.cls;
      if (!cls) return;
      await story.play({ at: 'mate', cls });
      const mate = joinMate(run)!;
      stage.field.sync();
      sound.jingle('join');
      this.h.refresh();
      const lead = await mateWindow(run, mate);
      if (lead !== undefined) this.h.lead(lead);
      shell.log.add(`${josa(mate.name, '이', '가')} 함께 간다`, 'gold');
      if (run.party.length === 2) shell.log.add('작은 지도의 노란 점이 안쪽으로 가는 문이다. 왼쪽 위의 할 일을 눌러도 걸어간다.');
      this.settle();
    });
  }

  onExit(): void {
    const { run } = this.h;
    this.h.during(() => (caveOf(run) > 0 ? this.sink(nextFloor(run)) : this.descend(run.depth + 1)), true);
  }

  /** 길 끝의 것을 두고 내려가면 다시 못 챙긴다 */
  onDoor(): boolean {
    const { run } = this.h;
    if (caveOf(run) === 0 || !leftIn(run.field)) return false;
    this.h.during(async () => {
      if (await confirmWindow('길 끝에 남은 것이 있다', '문이 열린 길에 아직 챙기지 않은 것이 있다. 내려가면 되돌아오지 못한다.', '그냥 내려간다', '챙기러 간다', true)) await this.sink(nextFloor(run));
    }, true);
    return true;
  }

  onLocked(): void {
    this.h.shell.log.add('근처에 누가 있다. 만나 보고 가자.', 'good');
    this.h.sound.play('deny');
  }

  onChest(i: number): void {
    this.h.during(async () => {
      const { run, shell, sound, stage } = this.h;
      const guard = chestGuard(run, i);
      if (guard) {
        shell.log.add('상자가 덜컹거리더니 안에서 누가 튀어나온다!', 'bad');
        if (!(await this.meet(guard, false))) return;
      }
      const got = openChest(run, i);
      if (!got) return;
      sound.play('chest');
      stage.field.sync();
      this.tell('상자를 열었다', got);
      await this.loot();
    });
  }

  onShrine(): void {
    this.h.during(async () => {
      const { run, stage } = this.h;
      const rested = pray(run);
      if (rested) stage.field.bless('heal');
      this.h.refresh();
      const cave = caveOf(run) > 0;
      await this.onward(await shrineWindow(rested, !cave && homeward(run), !cave && crafting(run)));
    });
  }

  onRope(brushed: boolean): void {
    if (brushed) return void this.h.shell.log.add('동아줄이다. 누르면 타고 올라갈 수 있다');
    this.h.during(async () => {
      const text = `세 번 당기면 위에서 끌어 올려 준다. 잃는 것은 없고, 다음에는 ${gatesOf(this.h.run).at(-1)!}층부터 내려간다.`;
      if (await confirmWindow('동아줄', text, '올라간다', '더 내려간다')) await this.home();
    });
  }

  onSpot(i: number): void {
    const { run, sound, stage, shell } = this.h;
    const s = run.field.spots[i];
    if (!s) return;
    this.h.during(async () => {
      if (s.kind === 'spring') {
        if (!drinkSpring(run, i)) return;
        sound.play('spring');
        stage.field.bless('heal');
        shell.log.add('옹달샘 물을 마셨다. 모두 기운이 돌아왔다.', 'good');
      } else if (s.kind === 'cairn') {
        const wish = await cairnWindow(run);
        if (!wish) return passBy(s);
        stackCairn(run, i, wish);
        stage.field.bless('might');
        shell.log.add('돌 하나를 얹고 소원을 빌었다', 'good');
      } else if (s.kind === 'peddler') {
        await peddlerWindow(run, i, this.trade);
        await this.loot();
      } else if (s.kind === 'tale') {
        const lead = taleBy(run, s.tale!);
        if (lead) await this.tale(lead);
      } else {
        const id = pickNote(run, i);
        if (!id) return;
        stage.field.sync();
        await this.note(id, '쪽지를 주웠다');
      }
    }, s.kind === 'spring');
  }

  // ───────── 마을 ─────────

  private get trade(): { onChange(): void; jingle(name: string): void } {
    return { onChange: () => this.h.refresh(), jingle: (name) => this.h.sound.jingle(name) };
  }

  /** 곁 이야기의 한 단계를 듣는다. 마지막이면 받은 것을 챙긴다 */
  private async tale({ tale, stage: at }: Lead): Promise<void> {
    const { run, story, shell, sound } = this.h;
    await story.play({ at: 'tale', tale, stage: at });
    if (finished(run, tale)) {
      const gift = giftOf(run, tale)!;
      sound.jingle('win');
      shell.toasts.add({ icon: 'ui_tale', title: `${tale.name} 끝`, text: `마친 곁 이야기 ${TALES.filter((t) => finished(run, t)).length}/${TALES.length}` });
      if ('forge' in gift) shell.log.add(`이제 모두 ${gift.forge === 'weapon' ? '무기를' : '옷을'} 한 단 더 벼린다`, 'good');
      await this.loot();
      await this.owed();
    }
    if (this.settle().some((l) => l.tale === tale)) return;
    this.point(leadsOf(run).filter((l) => l.tale === tale));
  }

  onPlace(p: Place): void {
    const { run } = this.h;
    this.h.during(async () => {
      const leads = talesAt(run, p.id);
      if (leads.length > 0) {
        const errand = errandOf(run);
        const pick = await taleWindow(p, leads, errand?.at === p.id ? errand.text : null);
        if (pick === null) return;
        if (pick !== 'usual') return this.tale(pick);
      }
      switch (p.id) {
        case 'gate':
          return this.gate();
        case 'inn':
          return this.inn();
        case 'smithy':
          return this.smithy();
        case 'school':
          return this.school();
        case 'board':
          return boardWindow(run, this.trade);
        case 'stele':
          return this.stele();
        case 'well':
          return wellWindow(run, () => this.h.refresh());
        case 'willow':
          return this.willow();
      }
    });
  }

  /** 자고 나면 날이 바뀐다 */
  private async inn(): Promise<void> {
    const { run } = this.h;
    const sat = honorOf(run);
    await innWindow(run, this.greeting('jumo'), this.trade);
    await this.seat(sat);
  }

  /** 열셋째 방석의 이웃이 바뀌었으면 새로 앉힌다 */
  private async seat(was: HonorDef | null): Promise<void> {
    const { run, shell, sound, stage } = this.h;
    const now = honorOf(run);
    if (!now || now === was) return;
    await this.h.settleIn();
    resettle(run);
    this.lay();
    this.h.refresh();
    sound.play('login');
    stage.field.fx('poof', TOWN_CUSHION.x * 24 + 12, TOWN_CUSHION.y * 24 + 6);
    shell.log.add(`오늘은 ${MOBS[now.id].name}의 날이다. ${thirteenth(run)} 방석에 와서 앉았다.`, 'gold');
  }

  private async school(): Promise<void> {
    const { run } = this.h;
    for (;;) {
      const to = await schoolWindow(run, this.greeting('teacher'), this.trade);
      if (to === null) return;
      await (to === 'yard' ? this.yard() : this.h.guide());
    }
  }

  /** 연습장. 상대마다 지난번 결과를 기억해 두었다가 견준다 */
  private async yard(): Promise<void> {
    const { run, sound, fight } = this.h;
    let past: Past | null = null;
    for (;;) {
      const rival: Rival | null = await yardWindow(run, past, () => this.h.refresh());
      if (!rival) return;
      // 겨루는 동안은 저장하지 않으므로, 방금 바꿔 끼운 기술을 먼저 남긴다
      this.h.save();
      const drill = await fight.spar(rival);
      // 싸움판을 거치며 할 일 단추가 사라졌다
      this.onNear(null);
      past = { rival, drill, before: this.drills.get(rival.id) ?? null };
      this.drills.set(rival.id, drill);
      sound.music(songOf(run));
    }
  }

  private async stele(): Promise<void> {
    if (await steleWindow(this.h.run)) await this.h.ending.replay();
  }

  /** 하늘문이 열린 날에는 마을 사람들이 백 일 만에 다른 말을 한다 */
  private greeting(id: Exclude<NpcId, 'guard'>): string {
    const t = NPC_TALK[id];
    return anyOf(lastNight(this.h.run) ? t.last : t.usual);
  }

  /** 결말 뒤에 처음 들르면 벽에 걸린 그림부터 이야기한다 */
  private async smithy(): Promise<void> {
    const { run, shell } = this.h;
    if (crafting(run) && !flagged(run, WALL)) await shell.talk.chat('대장장이', SMITH_WALL, 'smith');
    const first = errandOf(run)?.what;
    await smithyWindow(run, this.greeting('smith'), this.trade, first);
    if (first === 'forge') bench(run);
  }

  private async gate(): Promise<void> {
    const { run, shell } = this.h;
    if (lastNight(run) && !flagged(run, 'guard-last')) {
      raiseFlag(run, 'guard-last');
      await shell.talk.chat('문지기', NPC_TALK.guard.last, 'guard', 'last');
    } else shell.log.add(`문지기: ${anyOf(NPC_TALK.guard.usual)}`, 'chat');
    const to = await mapWindow(run);
    if (to === null) return;
    if (to !== 'cave') return this.descend(to);
    const floor = await caveWindow(run, () => this.h.refresh());
    if (floor !== null) await this.sink(floor);
  }

  /** 답장을 매달면 그 사람이 돌아온다 */
  private async willow(): Promise<void> {
    const { run, shell, sound, stage } = this.h;
    const before = new Set(folkOf(run).map((f) => f.id));
    const had = headsOf(run);
    const sent = await willowWindow(run, { onChange: () => this.h.refresh() });
    if (sent.length === 0) return;
    resettle(run);
    const here = folkOf(run);
    const came = here.filter((f) => !before.has(f.id));
    this.lay();
    sound.music(songOf(run));
    this.h.refresh();
    /** 서기는 쪽지 번호가 아니라 제 이름으로 서 있다 */
    const reader = (id: string): string => (id === GM_NOTE ? 'gm' : id);
    for (const [i, f] of came.entries()) {
      sound.play('login');
      shell.log.add(`${josa(f.name, '이', '가')} 돌아왔다. 버들골에 모인 사람 ${Math.max(had, headsOf(run) - (came.length - 1 - i))}명`, 'gold');
      stage.field.fx('poof', f.x * 24 + 12, f.y * 24 + 6);
      await new Promise((ok) => setTimeout(ok, 350));
    }
    // 결말 뒤에는 답장을 받기 전부터 와 있던 사람도 있다
    for (const id of sent) if (before.has(reader(id))) shell.log.add(`${josa(noteOf(id).who, '이', '가')} 답장을 읽고 웃는다`, 'good');
    if (sent.some((id) => !here.some((f) => f.id === reader(id)))) shell.log.add('답장을 매달았다. 아직 대답이 없다.');
    await this.arrive();
  }

  onFolk(f: Folk): void {
    this.h.during(async () => {
      const { run, shell } = this.h;
      const lead = taleWith(run, f.id);
      if (lead) return this.tale(lead);
      const say = (lines: readonly string[], face: Faced | null, mood?: string): Promise<void> => {
        const n = count(run, `talk:${f.id}`);
        tally(run, `talk:${f.id}`);
        return shell.talk.chat(f.name, [lines[n % lines.length]!], face, mood);
      };
      if (f.kind === 'clerk') return say(dawned(run) ? GM_TALK.later : GM_TALK.eve, f.id, 'smile');
      if (f.kind === 'lord') {
        const t = LORD_TALK[f.id]!;
        return say(t.lines, t.who, t.mood);
      }
      if (f.kind === 'buddy') {
        const was = buddyOf(run);
        await buddyWindow(run, f.id);
        return this.swapped(was);
      }
      if (f.kind === 'user') return say(guestOf(f.id)?.lines ?? noteOf(f.id).back, null);
      if (f.kind === 'settler') return say(settlerOf(f.id).lines, null);
      if (f.kind === 'honor') {
        const { lines, face = null } = honorOf(run)!;
        return say(lines, face, 'warm');
      }
      // 가게를 지키는 사람은 onPlace가 맡는다. 새로 생긴 사람을 빠뜨리면 타입 검사가 잡는다
      f.kind satisfies 'npc';
    });
  }
}
