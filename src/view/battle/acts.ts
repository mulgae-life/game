import { ATLAS } from '../../assets';
import type { ArtId, ClassId, ComboId, HabitId, MobId, MobSkillId, SkillId, StatusId, TraitId } from '../../core/types';
import { DEN_SKILLS } from '../../data/dens';
import { HELP_SKILLS } from '../../data/helps';
import { MOBS, type Strike } from '../../data/mobs';
import type { MobSkillDef } from '../../data/skills';
import type { Rgb } from './Effects';
import type { Pose } from './Fighter';

// 기술마다 어떻게 움직이고 무슨 소리를 내는지

/**
 * close 다가가서 치기, leap 뛰어올라 내려찍기, bolt 날려 보내기,
 * each 대상마다 효과, wide 무리 한가운데에 큰 효과 하나, self 제자리에서 자기에게
 */
export type How = 'close' | 'leap' | 'bolt' | 'each' | 'wide' | 'self';

/** 0 기본 공격, 1 기술, 2 큰 기술, 3 합격기. 무거울수록 앞뒤로 숨을 들이고, 오래 멈추고, 멀리 밀리고, 숫자가 크다 */
export type Weight = 0 | 1 | 2 | 3;

export interface Act {
  how: How;
  /** 때리는 기술이면 가장 크게 울리는 때를 닿는 순간에 맞춘다 */
  sfx: string;
  /** 적지 않으면 1 */
  weight?: Weight;
  /** 그림이 시작될 때 먼저 나는 소리 */
  first?: string;
  /** 치기 전에 쓰는 사람의 몸에 일어나는 효과 */
  rise?: string;
  /** 치는 자세 */
  pose?: Pose;
  /** 이 기술을 쓰려고 기를 모으는 동안의 자세. 적지 않으면 cast */
  brew?: Pose;
  /** 이 기술을 쓰려는 턴 내내 잡고 있는 자세. 기를 모으지 않아도 하려는 일이 몸으로 보이게 한다 */
  eager?: Pose;
  /** 연기 속으로 사라졌다가 등 뒤에서 나타난다 */
  behind?: true;
  /** 뒤로 당겼다가 들이받는다 */
  ram?: true;
  /** 맞은 사람이 공중에 떴다가 떨어진다 */
  hurl?: true;
  /** 그림을 제 몸이 아니라 이어서 나타나는 것에 튼다 */
  joins?: true;
  /** 몸을 물속이나 땅속에 감추거나(down) 드러낸다(up) */
  veil?: 'down' | 'up';
  /** 화면 흔들림의 길이와 세기 */
  shake?: [number, number];
  /** 화면이 번쩍이는 빛깔 */
  flash?: Rgb;
}

const A = (how: How, sfx: string, more: Omit<Act, 'how' | 'sfx'> = {}): Act => ({ how, sfx, ...more });

export const HERO_ACTS: Record<SkillId, Act> = {
  taegeuk: A('close', 'bigslash', { weight: 2, shake: [260, 0.01] }), double: A('self', 'buff'), pierce: A('close', 'bigslash', { weight: 2, shake: [260, 0.01] }), last: A('close', 'bigslash', { weight: 2, first: 'slash', shake: [420, 0.014], flash: [240, 120, 80] }),
  roar: A('self', 'roar', { shake: [360, 0.006] }), quake: A('leap', 'quake', { shake: [620, 0.012] }), oath: A('close', 'bigslash', { first: 'buff', rise: 'blood', shake: [220, 0.009] }), skysplit: A('close', 'bigslash', { weight: 2, shake: [520, 0.014], flash: [250, 230, 150] }),
  backstab: A('close', 'stab'), hide: A('close', 'stab'), dance: A('close', 'bigslash', { weight: 2, first: 'slash2', shake: [300, 0.01] }), drain: A('each', 'drain', { weight: 2 }), venom: A('self', 'venom'), smoke: A('each', 'smoke'), vital: A('close', 'stab', { shake: [160, 0.008] }), shadow: A('self', 'shadow'),
  fire: A('bolt', 'fire'), shock: A('each', 'shock'), mana: A('bolt', 'fire', { first: 'buff', rise: 'mpup' }), hell: A('each', 'bigfire', { weight: 2, shake: [460, 0.012], flash: [240, 130, 40] }), thunder: A('each', 'thunder', { shake: [420, 0.01], flash: [220, 230, 255] }), frost: A('each', 'frost'), ember: A('each', 'fire'), meteor: A('wide', 'meteor', { weight: 2, shake: [760, 0.016], flash: [250, 200, 120] }),
  heal: A('each', 'heal'), curse: A('each', 'curse'), healall: A('each', 'heal'), vajra: A('each', 'buff'), purify: A('each', 'heal'), revive: A('each', 'revive'), might: A('each', 'buff'), judge: A('each', 'holy', { weight: 2, shake: [420, 0.012], flash: [250, 250, 230] }),
  rout: A('close', 'bigslash', { weight: 2, shake: [260, 0.012] }), phantom: A('close', 'stab', { behind: true, shake: [120, 0.005] }), dragoneye: A('wide', 'bigroar', { weight: 2, first: 'wind', shake: [560, 0.014], flash: [250, 230, 160] }), favor: A('each', 'holy', { first: 'page' }),
};

export const COMBO_ACTS: Record<ComboId, { fx: string; at: 'target' | 'foes' | 'allies' | 'none'; sfx: string; shake?: [number, number]; flash?: Rgb }> = {
  cross: { fx: 'combo_cross', at: 'target', sfx: 'bigslash', shake: [520, 0.016], flash: [250, 240, 200] },
  flamesword: { fx: 'combo_flame', at: 'foes', sfx: 'bigfire', shake: [560, 0.014], flash: [240, 120, 40] },
  bulwark: { fx: 'combo_ward', at: 'allies', sfx: 'holy' },
  // 불꽃과 벼락은 맞는 자리마다 떨어진다
  firedance: { fx: 'combo_spark', at: 'none', sfx: 'fire' },
  lifeline: { fx: 'combo_life', at: 'allies', sfx: 'revive' },
  stormcall: { fx: 'combo_storm', at: 'foes', sfx: 'thunder', shake: [700, 0.014], flash: [220, 230, 255] },
};

/** 그림마다 어울리는 소리 */
const VOICE: Record<string, string> = {
  nick: 'stab', vital: 'stab', slash: 'slash', claw: 'claw', bite: 'bite', bash: 'blunt', slam: 'quake', gust: 'wind', roar: 'roar', devour: 'bite', drain: 'drain',
  venom: 'venom', splash: 'water', healrain: 'water', hellfire: 'bigfire', curse: 'curse', mpup: 'buff', gather: 'buff', vajra: 'buff', poof: 'smoke',
  heal: 'heal', revive: 'revive', broomdust: 'wind', ripple: 'water', melody: 'squeak',
  web: 'debuff', coil: 'debuff', scent: 'curse', lacquer: 'venom', spines: 'stab', drill: 'stab', hooves: 'blunt', roots: 'stone', petals: 'wind', feathers: 'wind', seeds: 'snort', wail: 'wail', scream: 'wail', howl: 'howl',
  redbloom: 'buff', whitebloom: 'heal', goldbloom: 'smoke', coins: 'coins', orbglow: 'orb',
  taegeuk: 'bigslash', quake: 'quake', ember: 'fire', firebolt: 'fire', talon: 'claw', ladle: 'drink', snatch: 'wind', scythe: 'bigslash', sandwave: 'quake', pinecones: 'blunt', chisel: 'stone', songring: 'cicada', drumbeat: 'deong', firecracker: 'crackers', ashcloud: 'smoke', firetide: 'bigfire',
  laughter: 'hyena', gravelift: 'stone', blackletter: 'page', dustpuff: 'smoke', belch: 'belch', silkcoil: 'debuff', redthread: 'shrine', mulberries: 'eat', lotusglow: 'spring', stonecrack: 'stone', horncharge: 'rush',
  splat: 'water', belltoll: 'toll', woodknock: 'knock', twofaces: 'wind', talisman: 'page', waxdrop: 'fire', papercut: 'slash2', ricecakes: 'blunt', hexburst: 'bigroar',
  cut: 'slash', redsip: 'drain', redcups: 'drink', taffy: 'debuff', outrun: 'wind', chomp: 'bite', scrub: 'scrub', yawn: 'yawn', mudslap: 'mud', snipsnap: 'snip', inkstroke: 'wind',
  caneswish: 'cane', goodmark: 'stamp', falls: 'wave', dragonup: 'bigroar', sparkcoil: 'shock', reedcut: 'slash2', sleevering: 'wind', spinripple: 'water', millpound: 'quake', weepsplash: 'sob', ricepowder: 'smoke',
  glitchcut: 'glitch', rewind: 'rewind', overflow: 'glitch', pastebox: 'paste', patchscroll: 'page', pencilstab: 'stab', gluebrush: 'mud', alarmbell: 'alarm', springbite: 'boing', magnetpull: 'magnet', rocketfire: 'crackers', gearspin: 'gears', clawmark: 'claw', hornblast: 'horn', tailhammer: 'quake', watchout: 'bite',
  avalanche: 'snowslide', frostbreath: 'frost', bellyslide: 'slide', mirrorflash: 'glint', sandball: 'quake', sandgulp: 'bite', raincloud: 'water', drumbolt: 'thunder', starfall: 'starfall', onestar: 'glint', shock: 'shock', smoke: 'smoke',
  creasedart: 'stab', ddakjislam: 'blunt', foldhop: 'boing', cupcall: 'cupcall', paperroar: 'bigroar', paperpaw: 'claw', potswing: 'iron', trapsnap: 'snip', nametags: 'name', sugarpuff: 'smoke', mooncleave: 'sweep', mountainroar: 'bigroar',
  kitegust: 'wind', linesnap: 'quake', reelwind: 'chain', hiccup: 'fire', silkwind: 'debuff', berryburst: 'eat', diceroll: 'knock', skinscroll: 'page', rightseal: 'stamp', yutthrow: 'yut', hoofstamp: 'quake', hindkick: 'blunt', tendrils: 'stab', yarncast: 'debuff', threadlink: 'shrine', onionmist: 'smoke',
  fistclash: 'blunt', scissorclash: 'snip', palmclash: 'quake', streamer: 'wind', hoarsecrow: 'hoarse', featherfall: 'quake', ballcatch: 'bark', packbite: 'bite', lotshake: 'lots', goodluck: 'glint', badluck: 'curse', dawnray: 'spring',
  discspin: 'spin', tasselburst: 'blunt', stringpull: 'chain', spurkick: 'slash2', vanespin: 'wind', gongring: 'gong', huskpuff: 'smoke', rubout: 'scrub', sizzle: 'sizzle', coinmunch: 'coins', bagburst: 'crackers', sticktoss: 'knock', ricesift: 'sift',
  heelbite: 'bite', laprush: 'rush', overtake: 'wind', hornbutt: 'blunt', hornsweep: 'sweep', bellheard: 'cowbell', pawdrop: 'quake', cakepounce: 'bigroar', cakegulp: 'eat', bigmallet: 'kung', flourcloud: 'smoke', ricecakeup: 'deok',
  emberwheel: 'bigfire', roastwhiff: 'sizzle', ricespill: 'sift', jawclap: 'snip', browbump: 'blunt', basketdrop: 'blunt', bellclap: 'cowbell', pagefan: 'page', stripedust: 'wind', doughlash: 'slash2', doughsnap: 'snip', ropecut: 'snip', chalkdart: 'stab', stonetip: 'quake', moonnip: 'bite', potcrack: 'pot',
};
const HOW: Record<Exclude<MobSkillDef['reach'], 'front' | 'all'>, How> = { near: 'close', any: 'each', mates: 'each', self: 'self' };
/** 여럿을 덮치는 그림이 이만큼 넓으면 무리 한가운데에 하나만, 좁으면 맞는 사람마다 그린다(도트) */
const SPAN = 80;
/** 기술의 자료에서 몸짓을 정한다. 닿는 거리가 움직임을, 그림이 소리를 정하고, 한 사람을 노리는 큰 한 방은 무겁다 */
function usual({ reach, fx, brace }: MobSkillDef): Act {
  const sfx = VOICE[fx];
  if (!sfx) throw new Error(`소리가 정해지지 않은 그림입니다: ${fx}`);
  const how = reach === 'front' || reach === 'all' ? (ATLAS.fx[fx]!.w >= SPAN ? 'wide' : 'each') : HOW[reach];
  return A(how, sfx, brace ? { weight: 2, shake: [360, 0.012] } : {});
}
const acts = <K extends MobSkillId>(table: Record<K, MobSkillDef>): Record<K, Act> => Object.fromEntries(Object.entries<MobSkillDef>(table).map(([id, s]) => [id, usual(s)])) as Record<K, Act>;

export const MOB_ACTS: Record<MobSkillId, Act> = {
  ...acts(DEN_SKILLS), ...acts(HELP_SKILLS),
  kick: A('close', 'blunt'), gust: A('close', 'wind'), leech: A('close', 'drain'), venom: A('close', 'bite'), gnaw: A('close', 'bite'),
  wisp: A('bolt', 'fire'), scratch: A('close', 'claw'), charm: A('each', 'curse'), liver: A('close', 'drain'), sweep: A('each', 'claw'), foxstorm: A('wide', 'bigfire', { weight: 2, shake: [620, 0.014], flash: [120, 230, 230] }), callfox: A('self', 'foxcry'), foxrain: A('each', 'heal'),
  catchfire: A('each', 'fire'), broomsweep: A('wide', 'wind'), merry: A('each', 'buff'), stomp: A('close', 'quake', { weight: 2, brew: 'ready', shake: [360, 0.012] }),
  facesteal: A('each', 'curse'), wail: A('wide', 'wail'), hairbind: A('each', 'debuff'), shadowclaw: A('close', 'claw'),
  drag: A('each', 'water'), pinch: A('close', 'claw'), latch: A('close', 'bite'),
  lostblow: A('close', 'bigslash', { shake: [200, 0.008] }), loststep: A('close', 'stab'), lostfire: A('bolt', 'fire'), lostheal: A('each', 'heal'),
  gore: A('close', 'blunt', { shake: [160, 0.006] }), rush: A('close', 'rush', { weight: 2, brew: 'ready', ram: true, shake: [420, 0.016] }), howl: A('wide', 'roar'),
  nail: A('self', 'smoke'), callrat: A('self', 'squeak'), ratblow: A('close', 'bigslash', { weight: 2, shake: [200, 0.008] }), ratstep: A('close', 'stab'), ratfire: A('bolt', 'fire'), ratheal: A('self', 'heal'),
  club: A('close', 'blunt', { shake: [200, 0.008] }), wrestle: A('close', 'wrestle', { weight: 2, shake: [420, 0.014] }), gold: A('wide', 'coins', { shake: [420, 0.008] }), calldokbul: A('self', 'laugh'),
  rope: A('each', 'chain'), deathwind: A('wide', 'wind', { first: 'wail', shake: [600, 0.008] }), callname: A('each', 'name'),
  waterbite: A('close', 'bite', { shake: [180, 0.008] }), coil: A('each', 'hiss', { shake: [300, 0.008] }), tailswipe: A('wide', 'water', { pose: 'tail', shake: [260, 0.008] }), tidal: A('wide', 'wave', { weight: 2, pose: 'cast', shake: [820, 0.016], flash: [150, 220, 220] }), dive: A('self', 'water', { veil: 'down' }), surge: A('wide', 'wave', { weight: 2, veil: 'up', shake: [620, 0.014] }), neworb: A('self', 'orb', { pose: 'cast' }),
  devour: A('each', 'iron', { pose: 'eat' }), needles: A('wide', 'iron', { pose: 'cast', shake: [420, 0.008] }), trample: A('close', 'quake', { weight: 2, shake: [420, 0.014] }), inferno: A('wide', 'bigfire', { weight: 2, pose: 'cast', shake: [820, 0.016], flash: [240, 120, 40] }),

  // 곁 사냥터의 기술 가운데 움직임이 남다른 것
  burrow: A('self', 'stone', { veil: 'down' }), pitbite: A('close', 'bite', { veil: 'up', first: 'stone' }), digout: A('close', 'claw', { veil: 'up', first: 'stone' }),
  waspdive: A('leap', 'slash2'), callbee: A('self', 'wind'), royalsting: A('close', 'stab', { shake: [200, 0.008] }),
  frogleap: A('leap', 'quake', { weight: 2, shake: [360, 0.012] }), tongue: A('close', 'slash2'), gulp: A('close', 'bite', { weight: 2, shake: [260, 0.01] }), bellyflop: A('leap', 'quake', { shake: [420, 0.012] }), croak: A('wide', 'roar', { shake: [360, 0.006] }),
  roofcrush: A('leap', 'quake', { shake: [420, 0.012] }), rebuild: A('self', 'forge_ok'),
  belldance: A('each', 'shrine'), shed: A('self', 'smoke'),
  rollram: A('close', 'rush', { weight: 2, brew: 'ready', ram: true, shake: [420, 0.014] }), stampede: A('wide', 'quake', { shake: [460, 0.01] }),
  sowspore: A('self', 'smoke'),
  drumroll: A('each', 'blunt'), royalcroak: A('wide', 'roar', { shake: [360, 0.006] }), welllid: A('self', 'stone'), nightleap: A('leap', 'quake', { shake: [360, 0.012] }),
  lullaby: A('wide', 'heal'), bellydrum: A('each', 'blunt'),
  snatch: A('leap', 'coin'), soar: A('self', 'wind', { pose: 'fly' }), plunge: A('leap', 'quake', { weight: 2, pose: 'fly', brew: 'fly', shake: [520, 0.016] }),
  rakepass: A('leap', 'claw'), maul: A('close', 'bite', { shake: [200, 0.008] }), kinghowl: A('self', 'howl', { shake: [420, 0.006] }),
  antlerpush: A('close', 'blunt', { shake: [220, 0.008] }), shakebuds: A('self', 'wind'),
  stompdown: A('leap', 'quake', { shake: [200, 0.008] }), hatchburst: A('close', 'claw', { veil: 'up', first: 'stone' }), wrapup: A('each', 'debuff', { weight: 2, shake: [260, 0.01] }),
  bowlbutt: A('close', 'rush', { weight: 2, brew: 'ready', ram: true, shake: [420, 0.014] }), rollover: A('leap', 'quake', { shake: [420, 0.012] }),
  gobble: A('close', 'bite', { weight: 2, shake: [260, 0.01] }),
  cliffbutt: A('close', 'rush', { weight: 2, brew: 'ready', ram: true, shake: [420, 0.016] }), talondive: A('leap', 'claw'), swallowcut: A('leap', 'slash2'), takeoff: A('self', 'wind', { pose: 'fly' }), skyfall: A('leap', 'quake', { weight: 2, pose: 'fly', brew: 'fly', shake: [520, 0.016] }),
  bellring: A('each', 'shrine'), digin: A('self', 'stone', { pose: 'hide', veil: 'down' }),
  nightgrip: A('leap', 'claw'), bushclaw: A('leap', 'claw', { first: 'wind' }), blanketdrop: A('leap', 'blunt'), moonpounce: A('leap', 'claw', { shake: [260, 0.01] }), gongstrike: A('each', 'gong', { shake: [420, 0.006] }), cloudwing: A('wide', 'wind', { shake: [360, 0.006] }),
  sleevegrab: A('each', 'coin', { pose: 'strike' }), somersault: A('leap', 'blunt'), weightblow: A('close', 'blunt', { shake: [220, 0.01] }), stolenblow: A('close', 'bigslash', { weight: 2, shake: [260, 0.01] }),
  bellyroll: A('close', 'rush', { weight: 2, ram: true, shake: [420, 0.014] }), drawcut: A('close', 'bigslash', { shake: [200, 0.008] }), fourcut: A('each', 'slash2', { pose: 'strike' }),
  needleflick: A('each', 'wind', { pose: 'strike' }), slingshot: A('each', 'blunt', { pose: 'strike' }), hornlift: A('close', 'blunt', { hurl: true, shake: [260, 0.01] }), sandwave: A('wide', 'quake', { shake: [420, 0.01] }), ringout: A('wide', 'quake', { weight: 2, first: 'roar', pose: 'strike', hurl: true, shake: [820, 0.016] }),
  partypop: A('each', 'crackers', { weight: 2, shake: [420, 0.01], flash: [255, 220, 140] }), fiddlecut: A('each', 'slash2', { first: 'squeak' }), highnote: A('wide', 'cicada', { shake: [520, 0.008] }),
  bigbite: A('close', 'bite', { shake: [220, 0.008] }), clearplate: A('self', 'eat', { pose: 'eat' }), callmourners: A('self', 'hyena'), gobbleup: A('self', 'eat', { pose: 'strike' }), bierbell: A('self', 'shrine', { joins: true }),
  palmpress: A('close', 'quake', { shake: [260, 0.01] }), belchout: A('wide', 'belch', { weight: 2, pose: 'cast', eager: 'ready', shake: [620, 0.012], flash: [220, 190, 90] }),
  silkwrap: A('each', 'debuff'), silkshare: A('each', 'buff'), popout: A('leap', 'blunt'), lovedive: A('close', 'bigfire', { ram: true, shake: [220, 0.008] }),
  longneedle: A('each', 'stab', { pose: 'strike', shake: [200, 0.008] }), tieknot: A('each', 'shrine', { weight: 2, eager: 'ready' }),
  tollbell: A('self', 'toll', { shake: [520, 0.006] }), chimewind: A('each', 'wind', { first: 'shrine' }),
  furclaw: A('close', 'claw', { shake: [200, 0.008] }), stompwave: A('each', 'quake', { pose: 'cast', shake: [360, 0.01] }), beakdart: A('leap', 'stab', { shake: [200, 0.008] }), featherstorm: A('wide', 'wind', { shake: [420, 0.008] }),
  bellyram: A('close', 'blunt', { ram: true, shake: [200, 0.008] }), pawpress: A('leap', 'stone', { shake: [260, 0.01] }), stretchbite: A('each', 'stone', { pose: 'strike' }),
  hornrush: A('close', 'rush', { weight: 2, eager: 'ready', ram: true, shake: [420, 0.016] }), ropeflick: A('each', 'stone', { pose: 'cast' }),
  cakefling: A('each', 'blunt', { pose: 'strike' }), maskroar: A('wide', 'bigroar', { shake: [420, 0.01] }), crouchclaw: A('close', 'claw', { shake: [200, 0.008] }),
  coalspit: A('bolt', 'fire'), pestledrop: A('leap', 'quake', { shake: [240, 0.01] }), flameclaw: A('close', 'claw', { first: 'fire', shake: [200, 0.008] }), flameroar: A('wide', 'roar', { first: 'bigfire', shake: [420, 0.01] }), firesea: A('each', 'bigfire', { weight: 2, shake: [820, 0.016], flash: [240, 120, 40] }),
  strawpoke: A('close', 'drain'), flagdash: A('close', 'wind', { ram: true }), lendcups: A('each', 'drink', { pose: 'cast' }), collectdue: A('each', 'drain', { weight: 2, eager: 'ready', pose: 'strike' }), longstraw: A('close', 'drain', { shake: [200, 0.008] }), buzzear: A('wide', 'buzz'),
  chompdown: A('close', 'bite', { shake: [200, 0.008] }), toothscrub: A('each', 'scrub', { pose: 'strike' }), weepaloud: A('wide', 'sob', { eager: 'cast', shake: [420, 0.006] }), dragunder: A('each', 'water', { pose: 'strike', shake: [260, 0.01] }), bigsnap: A('close', 'bite', { shake: [240, 0.01] }), tailwave: A('wide', 'water', { pose: 'strike', shake: [260, 0.008] }), pressdown: A('wide', 'water', { pose: 'strike', shake: [260, 0.008] }),
  sledslide: A('close', 'mud', { ram: true }), snipoff: A('each', 'snip', { pose: 'strike' }), bigbrush: A('wide', 'wind', { shake: [260, 0.008] }), legslap: A('each', 'blunt', { pose: 'strike', shake: [200, 0.008] }), caneflick: A('each', 'cane', { pose: 'strike' }), goodstamp: A('each', 'stamp', { pose: 'stamp' }),
  headram: A('close', 'blunt', { ram: true, shake: [240, 0.01] }), finslap: A('close', 'blunt', { shake: [220, 0.01] }), fallscall: A('each', 'wave', { shake: [300, 0.008] }), dragonclaw: A('close', 'claw', { shake: [220, 0.01] }), dragonroar: A('wide', 'bigroar', { weight: 2, shake: [720, 0.014], flash: [150, 220, 220] }),
  springneck: A('each', 'stab', { pose: 'strike', shake: [200, 0.008] }), iceglide: A('close', 'water', { ram: true }), hookpull: A('each', 'chain', { pose: 'strike' }), leaveegg: A('self', 'smoke', { joins: true }), hipshove: A('close', 'blunt', { ram: true, shake: [240, 0.01] }), reedthrust: A('close', 'slash2', { shake: [200, 0.008] }), flowback: A('each', 'slash2', { pose: 'strike' }),
  servemeal: A('each', 'heal', { pose: 'strike' }), spinbump: A('close', 'spin', { ram: true }), backkick: A('close', 'blunt', { shake: [240, 0.01] }), poledrop: A('leap', 'quake', { weight: 2, shake: [420, 0.014] }), malletblow: A('close', 'quake', { shake: [240, 0.01] }), millpestle: A('each', 'quake', { pose: 'strike', shake: [300, 0.01] }), sluice: A('each', 'wave', { shake: [360, 0.008] }), eatcake: A('self', 'eat', { pose: 'breathe' }), grindstone: A('wide', 'stone', { shake: [520, 0.01] }),
  glitchkick: A('leap', 'glitch'), lagrush: A('close', 'rush', { weight: 2, ram: true, shake: [420, 0.016] }), lagroll: A('each', 'quake', { first: 'rewind', pose: 'strike', shake: [320, 0.01] }),
  alarmpeck: A('close', 'alarm', { ram: true }), bulbbump: A('close', 'shock', { ram: true }), geargrind: A('each', 'gears', { pose: 'strike', shake: [260, 0.008] }), ironpaw: A('close', 'claw', { shake: [260, 0.01] }), steamjet: A('each', 'hiss'), tighten: A('self', 'gears'), rocketfire: A('wide', 'crackers', { weight: 2, shake: [620, 0.014], flash: [240, 130, 40] }),
  clawhook: A('close', 'claw'), tailhammer: A('close', 'quake', { shake: [240, 0.01] }), gotcha: A('close', 'bite', { shake: [300, 0.012] }), tailsweep: A('each', 'blunt', { shake: [300, 0.01] }), countstomp: A('each', 'quake', { shake: [420, 0.01] }),
  bellyslide: A('close', 'slide', { ram: true }), tumblein: A('leap', 'blunt'), antlercharge: A('close', 'blunt', { ram: true, shake: [240, 0.01] }), startledash: A('wide', 'rush', { shake: [360, 0.012] }), snowstomp: A('each', 'quake', { pose: 'ready', shake: [420, 0.012] }), avalanche: A('wide', 'snowslide', { weight: 2, shake: [1000, 0.018], flash: [230, 240, 255] }), tuskscoop: A('close', 'blunt', { hurl: true, shake: [260, 0.01] }),
  mirrorflash: A('each', 'glint', { flash: [255, 250, 220] }), sandroll: A('wide', 'quake', { shake: [320, 0.01] }), sandgulp: A('each', 'bite', { weight: 2, first: 'quake', pose: 'strike', shake: [520, 0.014] }), sandspray: A('each', 'wind', { pose: 'strike' }), whalesong: A('wide', 'whale', { shake: [420, 0.006] }),
  fencehop: A('leap', 'blunt'), bootkick: A('close', 'water'), drumbolt: A('each', 'thunder', { weight: 2, first: 'deong', shake: [420, 0.014], flash: [220, 230, 255] }), starfall: A('self', 'starfall', { weight: 2, pose: 'ready', shake: [820, 0.016], flash: [255, 250, 210] }), necksweep: A('each', 'blunt', { pose: 'strike', shake: [280, 0.01] }), cloudpuff: A('each', 'wind'), starpick: A('bolt', 'glint'),
  spinarm: A('close', 'spin'), mismatch: A('close', 'blunt'), pastebox: A('self', 'paste', { joins: true }), bearpalm: A('close', 'quake', { shake: [280, 0.012] }), partsrain: A('each', 'glitch', { shake: [420, 0.01] }),
  creasedart: A('each', 'stab', { first: 'page', pose: 'strike' }), ddakjislam: A('close', 'blunt', { shake: [240, 0.01] }), foldhop: A('leap', 'boing'), cupcall: A('each', 'cupcall', { pose: 'strike' }),
  paperroar: A('wide', 'bigroar', { weight: 2, first: 'page', shake: [620, 0.014] }), paperpaw: A('close', 'claw', { weight: 2, first: 'crumple', shake: [360, 0.012] }),
  potswing: A('close', 'iron', { shake: [260, 0.01] }), trapsnap: A('each', 'snip', { first: 'chain', pose: 'strike' }), nametags: A('each', 'name', { pose: 'strike' }), sugarpuff: A('each', 'smoke', { pose: 'strike' }),
  mooncleave: A('wide', 'sweep', { pose: 'strike', shake: [320, 0.01] }), mountainroar: A('wide', 'bigroar', { weight: 2, shake: [820, 0.014], flash: [210, 225, 255] }),
  tailspin: A('each', 'wind', { pose: 'strike' }), framepush: A('close', 'blunt', { ram: true, shake: [200, 0.008] }), linelash: A('each', 'chain', { pose: 'strike' }), linedrop: A('wide', 'quake', { weight: 2, first: 'sweep', pose: 'strike', shake: [820, 0.016] }), cloudbite: A('close', 'bite', { shake: [240, 0.01] }), longwind: A('wide', 'wind', { shake: [420, 0.008] }),
  slybite: A('close', 'bite'), silkroll: A('each', 'debuff', { pose: 'strike' }), grannybite: A('close', 'bite', { shake: [220, 0.008] }), sleeptale: A('wide', 'yawn', { pose: 'cast' }),
  trotbump: A('close', 'blunt', { ram: true, shake: [180, 0.006] }), whipcrack: A('each', 'cane', { pose: 'strike' }), stingtap: A('each', 'stab', { pose: 'strike' }), matstomp: A('wide', 'quake', { weight: 2, first: 'neigh', pose: 'strike', shake: [820, 0.016] }), snortbutt: A('close', 'rush', { first: 'snort', ram: true, shake: [320, 0.012] }), dustrun: A('wide', 'quake', { pose: 'strike', shake: [360, 0.01] }),
  heelkick: A('leap', 'blunt'), rollbump: A('close', 'blunt', { ram: true, shake: [200, 0.008] }), hornbump: A('close', 'blunt', { ram: true, shake: [260, 0.01] }), warmblanket: A('wide', 'debuff', { pose: 'cast', shake: [260, 0.008] }),
  discthrow: A('each', 'spin', { pose: 'strike' }), discback: A('each', 'spin', { pose: 'strike' }), tasseldrop: A('leap', 'blunt'), stringyank: A('each', 'chain', { pose: 'strike' }),
  fistdrop: A('leap', 'blunt', { weight: 2, shake: [360, 0.014] }), snipsnip: A('each', 'snip', { pose: 'strike', shake: [200, 0.008] }), palmcover: A('wide', 'quake', { pose: 'strike', shake: [360, 0.012] }), sangmospin: A('wide', 'wind', { weight: 2, first: 'monkey', pose: 'cast', shake: [620, 0.01] }),
  twospur: A('leap', 'slash2'), beakdrop: A('leap', 'stab', { shake: [260, 0.01] }), wingbuffet: A('wide', 'wind', { pose: 'strike', shake: [260, 0.008] }), hoarsecall: A('wide', 'hoarse', { pose: 'cast' }), topple: A('wide', 'quake', { weight: 2, pose: 'hurt', shake: [820, 0.016] }),
  huskdrop: A('leap', 'smoke', { shake: [200, 0.008] }), rubaway: A('each', 'scrub', { pose: 'strike' }), ballcatch: A('self', 'bark', { pose: 'ready' }), pawpounce: A('leap', 'quake', { shake: [260, 0.01] }), frontsweep: A('wide', 'wind', { pose: 'strike', shake: [240, 0.008] }), boredbite: A('wide', 'bite', { weight: 2, first: 'bark', shake: [520, 0.012] }),
  lotdraw: A('self', 'lots', { pose: 'cast' }), lotthrow: A('each', 'knock', { pose: 'strike' }), spoonslam: A('close', 'quake', { shake: [260, 0.01] }), tableflip: A('wide', 'quake', { first: 'oink', pose: 'strike', shake: [420, 0.012] }),
  whirlburn: A('each', 'bigfire', { pose: 'strike' }), tailflap: A('close', 'blunt'), sackflop: A('leap', 'quake', { shake: [260, 0.01] }), heelbite: A('close', 'bite', { first: 'squeak' }), laprush: A('wide', 'rush', { weight: 2, first: 'squeak', pose: 'strike', shake: [820, 0.014] }),
  calfbutt: A('close', 'blunt', { ram: true, shake: [200, 0.008] }), bellbump: A('close', 'cowbell', { ram: true }), answerhorn: A('close', 'blunt', { weight: 2, first: 'moo', ram: true, hurl: true, shake: [420, 0.014] }), hornsweep: A('wide', 'sweep', { first: 'moo', pose: 'strike', shake: [420, 0.01] }), slowstomp: A('close', 'quake', { shake: [320, 0.012] }),
  doughlash: A('wide', 'slash2', { pose: 'strike' }), ropewhip: A('each', 'cane', { pose: 'strike' }), chalkshot: A('each', 'stab', { pose: 'strike' }), pawdrop: A('each', 'quake', { pose: 'strike', shake: [320, 0.012] }), cakepounce: A('leap', 'bigroar', { weight: 2, shake: [620, 0.016] }),
  malletdrop: A('leap', 'kung', { weight: 2, shake: [420, 0.014] }), mortarroll: A('close', 'quake', { ram: true, shake: [260, 0.01] }), malletswing: A('close', 'kung', { shake: [320, 0.012] }), flourtoss: A('wide', 'smoke', { pose: 'cast' }), poundmiss: A('each', 'kung', { pose: 'strike', shake: [260, 0.01] }),
};

/** 효과가 실제로 닿는 때(ms). 숫자, 흔들림, 번쩍임, 멈춤, 소리의 가장 큰 순간을 여기에 맞춘다 */
export const IMPACT: Record<string, number> = {
  cut: 68, nick: 60, amulet: 148, bash: 72, slash: 75, claw: 75, bite: 185,
  taegeuk: 338, lastblow: 255, skysplit: 82, bigslash: 147, dance: 433, vital: 147, drain: 275,
  firebolt: 80, hellfire: 252, thunder: 75, frost: 390, ember: 40, meteor: 158, shock: 150, curse: 180, judgement: 88,
  combo_cross: 158, combo_flame: 158, combo_spark: 10, combo_storm: 80,
  slam: 75, quake: 80, gust: 80, broomdust: 145, foxfire: 275, foxstorm: 368, darkclaw: 75, wail: 335, hairbind: 420, splash: 220, roar: 170,
  coins: 310, chain: 390, deathwind: 235, ledger: 240, coil: 335, tidal: 458, devour: 160, ironrain: 300, inferno: 240,
  web: 250, petals: 290, scent: 330, spines: 100, seeds: 340, feathers: 120, lacquer: 90, howl: 180, drill: 140, hooves: 75, roots: 417, scream: 250, redbloom: 270, whitebloom: 270, goldbloom: 270,
  moonbeam: 170, talon: 145, ladle: 250, snatch: 235, scythe: 200, parry: 70, sandwave: 235, pinecones: 150, chisel: 80, songring: 250, drumbeat: 20, firecracker: 155, ashcloud: 170, firetide: 235, cooldown: 250,
  laughter: 170, gravelift: 275, blackletter: 170, dustpuff: 235, belch: 160, silkcoil: 310, redthread: 415, mulberries: 155, lotusglow: 185, stonecrack: 145, horncharge: 145, splat: 145,
  belltoll: 85, woodknock: 75, twofaces: 500, talisman: 170, waxdrop: 170, papercut: 200, ricecakes: 155, hexburst: 235, hexback: 540,
  redsip: 85, redcups: 420, paperfall: 80, taffy: 155, outrun: 100, chomp: 310, scrub: 290, yawn: 275, mudslap: 155, snipsnap: 155, inkstroke: 215,
  caneswish: 65, goodmark: 75, falls: 145, dragonup: 330, sparkcoil: 190, reedcut: 200, sleevering: 215, spinripple: 230, millpound: 80, weepsplash: 310, ricepowder: 230,
  glitchcut: 143, rewind: 250, overflow: 308, pastebox: 250, patchscroll: 333, workfence: 167, pencilstab: 154, gluebrush: 154, alarmbell: 111, springbite: 200, magnetpull: 286, rocketfire: 214, gearspin: 125, clawmark: 133, hornblast: 214, tailhammer: 143, watchout: 250,
  avalanche: 308, frostbreath: 250, bellyslide: 143, mirrorflash: 250, sandball: 231, sandgulp: 538, raincloud: 333, drumbolt: 308, starfall: 231, onestar: 182,
  creasedart: 385, wishcranes: 583, ddakjislam: 143, foldhop: 308, cupcall: 385, paperroar: 308, paperpaw: 143, crumple: 231, potswing: 214, trapsnap: 286, nametags: 462, sugarpuff: 143, mooncleave: 214, mountainroar: 333,
  kitegust: 286, linesnap: 462, reelwind: 571, hiccup: 333, silkwind: 385, berryburst: 71, diceroll: 154, skinscroll: 385, rightseal: 154, yutthrow: 583, hoofstamp: 143, hindkick: 143, tendrils: 308, yarncast: 538, threadlink: 333, onionmist: 231,
  fistclash: 143, scissorclash: 231, palmclash: 231, streamer: 267, hoarsecrow: 231, featherfall: 154, ballcatch: 250, packbite: 308, lotshake: 417, goodluck: 615, badluck: 250, dawnray: 333,
  discspin: 143, tasselburst: 231, stringpull: 333, spurkick: 133, vanespin: 214, gongring: 77, huskpuff: 250, rubout: 154, sizzle: 231, coinmunch: 615, bagburst: 231, sticktoss: 143, ricesift: 333,
  heelbite: 214, laprush: 267, overtake: 214, hornbutt: 231, hornsweep: 308, bellheard: 250, pawdrop: 154, cakepounce: 231, cakegulp: 333, bigmallet: 154, flourcloud: 333, ricecakeup: 417,
  emberwheel: 286, roastwhiff: 250, ricespill: 250, jawclap: 286, browbump: 154, basketdrop: 154, bellclap: 77, pagefan: 231, stripedust: 167, doughlash: 267, doughsnap: 308, ropecut: 308, chalkdart: 143, stonetip: 231, moonnip: 231, potcrack: 214,
  rout: 65, phantom: 60, dragoneye: 420, favor: 310, smite: 60,
  heal: 220, mpup: 200, vajra: 240, purify: 300, revive: 230, might: 150, healrain: 350, combo_ward: 190, combo_life: 190,
};

/** 기본 공격 */
export interface Blow {
  /** cast는 제자리에서 상대 몸에 바로 터뜨린다 */
  how: 'close' | 'bolt' | 'cast';
  fx: string;
  sfx: string;
  rate?: number;
  volume?: number;
  /** 두 번 그을 때, 둘째로 긋기까지 걸리는 시간(ms) */
  again?: number;
  /** 맞는 순간의 멈춤(ms) */
  stop: number;
}

const HERO_BLOWS: Record<ClassId, Blow> = {
  warrior: { how: 'close', fx: 'cut', sfx: 'slash', stop: 45 },
  rogue: { how: 'close', fx: 'nick', sfx: 'slash2', rate: 1.35, again: 90, stop: 25 },
  mage: { how: 'bolt', fx: 'firebolt', sfx: 'fire', volume: 0.6, stop: 30 },
  taoist: { how: 'cast', fx: 'amulet', sfx: 'holy', rate: 1.4, volume: 0.45, stop: 30 },
};
/** 모습이 바뀌는 순간의 연출 */
export interface Change {
  /** 몸에 피어오르는 그림과 소리 */
  fx?: string;
  sfx?: string;
  rate?: number;
  shake?: [number, number];
  flash?: Rgb;
  /** 싸움터의 빛이 사라지거나(true) 돌아온다(false) */
  night?: boolean;
  /** 띠에 적는 말. 적으면 옛 모습과 새 모습이 번갈아 비치다가 드러난다 */
  reveal?: string;
  /** 쉬어 가는 시간(ms) */
  wait: number;
}

/** 왕의 눈금이 바뀐 것을 알리는 그림과 소리와 말 */
interface Sign {
  fx?: string;
  sfx: string;
  word?: string;
  /** 잠깐 짓는 자세 */
  pose?: Pose;
  /** 한 칸 찰 때마다 소리가 높아지는 몫 */
  climbs?: number;
  /** 때릴 때마다 차는 눈금이라 쉬어 가지 않는다 */
  brisk?: true;
}
/** 위에서 아래로 번지는 두 빛깔 */
export type Dip = readonly [top: number, bottom: number];

/** 저마다 다른 연출. 적지 않은 것은 누구나 같은 것을 쓴다 */
export interface Flair {
  /** 눈과 입이 있는 높이(도트). 머리 꼭대기에서 잰다. 모자가 높거나 귀가 길어 얼굴이 낮은 주인만 적는다. 예고 글이 이 자리를 비켜 간다 */
  face?: readonly [from: number, to: number];
  /** 큰 기술을 쓸 때 모이는 기운의 빛깔 */
  aura?: number;
  /** 몸에서 튀는 불티 */
  spark?: string;
  /** 기를 모을 때 내는 소리 */
  growl?: string;
  /** 한 칸 다가오거나 물러날 때마다 옮겨 서는 거리(도트) */
  stride?: number;
  /** 눈금이 오를 때와 내릴 때 */
  dials?: { up?: Sign; down?: Sign };
  /** 수를 읽고 흘려 낼 때와, 박자를 칠 때 트는 그림 */
  wards?: string;
  drums?: string;
  /** 쓰러지지 않고 터질 때 피어오르는 그림들. 적지 않으면 포자가 퍼진다 */
  pops?: readonly string[];
  /** 이 모습일 때 가만히 서 있는 두 자세. 적지 않으면 서기와 숨쉬기다 */
  still?: Partial<Record<number, readonly [Pose, Pose]>>;
  /** 자세가 무너졌을 때 뜨는 말과 주저앉는 자세와 그림. eases는 다쳐서가 아니라 스스로 쉬는 것일 때, 부서지는 소리와 흔들림 대신 내는 소리다 */
  broken?: { word?: string; pose?: Pose; fx?: string; eases?: string };
  /** 쓰러지며 터지는 빛깔과 그 뒤의 그림 */
  burst?: number;
  last?: string;
  /** 유리처럼 깨지며 사라질 때 흩어지는 조각의 빛깔 */
  shards?: number;
  /** 숨었다가 드러날 때 튀는 그림. 적지 않으면 흙먼지다 */
  emerge?: string;
  /** 숨어 있는 자리에 되풀이해서 트는 그림. 적지 않으면 들썩이는 흙더미다 */
  trace?: string;
  /** 땅속이 아니라 바람에 날려 사라지는지. 빈자리에 아무것도 남지 않는다 */
  wafts?: true;
  /** 모습이 form으로 바뀔 때. 적지 않으면 연기가 오른다 */
  change?(form: number, from: number): Change;
  /** 모습마다 쓰는 그림의 줄. 적지 않으면 모습의 번호와 같다 */
  row?(form: number): number;
  /** 이 모습일 때 몸에 드는 빛깔. 머리 쪽과 발 쪽을 따로 정한다 */
  dip?(form: number): Dip | undefined;
  /** 이 모습일 때 자리를 뜨지 않고 몸만 내미는지. 물이나 물레처럼 딛고 선 것이 그림에 함께 들어 있다 */
  stays?(form: number): boolean;
}
/** 산군이 두르는 그림자의 빛깔과 두르는 순간. 순서는 규칙의 masks와 같다 */
const CLOAKS: readonly (Change & { dip: Dip })[] = [
  { dip: [0xffdcb4, 0xff6e28], fx: 'hellfire', sfx: 'bigfire', wait: 420 },
  { dip: [0xebd2ff, 0x9650e6], fx: 'curse', sfx: 'curse', wait: 420 },
  { dip: [0xfff0c8, 0xdc9632], fx: 'poof', sfx: 'gears', wait: 420 },
  { dip: [0xffebe1, 0xf096aa], fx: 'crumple', sfx: 'crumple', wait: 420 },
];
export const FLAIR: Partial<Record<MobId, Flair>> = {
  tusk: { growl: 'snort', last: 'slam' },
  ratlord: { last: 'smokescreen', change: () => ({ reveal: '둔갑이 풀렸다', sfx: 'squeak', wait: 620 }) },
  gumiho: { aura: 0x88f0f0, spark: 'foxfire', burst: 0xa8f4f4, last: 'foxstorm', change: () => ({ reveal: '본모습', sfx: 'foxcry', wait: 620 }) },
  dokkaebi: { broken: { pose: 'fall' }, last: 'coins' },
  reaper: { aura: 0xd0b0f0, broken: { word: '붓을 놓았다!' }, last: 'deathwind' },
  imugi: { aura: 0x90c8ff, burst: 0xa8d0ff, last: 'splash', emerge: 'splash', trace: 'ripple' },
  orb: { aura: 0x90c8ff, shards: 0x90d8f0, change: (form, from) => (form > from ? { fx: 'orbglow', sfx: 'orb', rate: 0.8 + form * 0.12, wait: 180 } : { wait: 180 }) },
  // 0과 1이 쇠빛, 2가 달궈진 몸이다
  bulgasari: { spark: 'ember', last: 'coins', row: (form) => (form === 2 ? 1 : 0), change: (form) => (form === 2 ? { fx: 'ember', sfx: 'bigfire', flash: [240, 120, 40], wait: 200 } : { sfx: 'iron', wait: 200 }) },
  shade: { change: () => ({ fx: 'smoke', sfx: 'shadow', wait: 220 }) },
  beequeen: { aura: 0xffd860, last: 'poof' },
  bullfrog: { aura: 0x90e0a0, last: 'splash', change: (form) => (form === 1 ? { sfx: 'drink', shake: [240, 0.008], wait: 300 } : { wait: 60 }) },
  antqueen: { aura: 0xffb088, last: 'broomdust' },
  // 0이 집을 쓴 몸, 1이 맨몸이다
  snailking: { aura: 0xb0d8ff, last: 'slam', change: (form) => (form === 1 ? { fx: 'slam', sfx: 'quake', shake: [420, 0.012], wait: 420 } : { fx: 'poof', sfx: 'stone', wait: 260 }) },
  stork: { broken: { word: '처박혔다!', pose: 'crash' }, last: 'gust' },
  moleking: { last: 'broomdust', change: () => ({ fx: 'poof', sfx: 'smoke', wait: 260 }) },
  // 0이 묵은 허물, 1이 막 벗은 속살이다
  housesnake: { aura: 0xffe0a0, broken: { word: '속살이 여리다!', pose: 'idle' }, last: 'poof', change: (form) => (form === 1 ? { fx: 'poof', sfx: 'buff', wait: 260 } : { wait: 60 }) },
  centking: { aura: 0xffb088, broken: { word: '발이 엉켰다!' }, last: 'broomdust', change: () => ({ fx: 'broomdust', sfx: 'orb_break', shake: [320, 0.01], wait: 320 }) },
  reishi: { aura: 0xe0b0ff, last: 'venom' },
  // 1이 캄캄한 모습이다
  wellfrog: { aura: 0xa0d8ff, broken: { word: '눈이 부시다!' }, last: 'splash', change: (form) => (form === 1 ? { shake: [280, 0.008], night: true, wait: 420 } : { sfx: 'stone', flash: [255, 240, 200], night: false, wait: 240 }) },
  roachking: { aura: 0xffc080, broken: { word: '뒤집혔다!' }, last: 'coins' },
  // 1이 부하를 잃고 성난 모습이다
  oneeye: { aura: 0xc0d0ff, last: 'howl', change: () => ({ fx: 'howl', sfx: 'howl', shake: [420, 0.01], wait: 460 }) },
  // 1이 꽃을 다 떨군 앙상한 뿔이다
  flowerstag: { aura: 0xffb8d0, last: 'petals', change: (form) => (form === 1 ? { wait: 60 } : { fx: 'petals', sfx: 'spring', wait: 300 }) },
  weaver: { aura: 0xd8d8f8, last: 'web' },
  nutbros: { aura: 0xf0c888, broken: { word: '껍데기가 깨졌다!' }, last: 'spines', change: () => ({ fx: 'spines', sfx: 'orb_break', shake: [420, 0.014], wait: 420 }) },
  flytrap: { aura: 0xa8e098, broken: { word: '턱이 빠졌다!' }, last: 'petals', change: (form) => (form === 1 ? { sfx: 'drink', shake: [240, 0.008], wait: 300 } : { wait: 60 }) },
  eagle: { aura: 0xffe0a0, broken: { word: '처박혔다!', pose: 'crash' }, last: 'feathers' },
  oldginseng: { aura: 0xf8e088, broken: { word: '뽑혔다!', pose: 'pulled' }, last: 'goldbloom', change: () => ({ wait: 60 }) },
  sunflower: { change: () => ({ fx: 'might', sfx: 'buff', wait: 260 }) },
  // 1이 구름에 달이 가려 눈만 빛나는 모습이다
  eagleowl: { aura: 0xc8d8ff, last: 'moonbeam', still: { 1: ['dark', 'dark'] }, change: (form) => (form === 1 ? { sfx: 'wind', night: true, wait: 320 } : { night: false, wait: 60 }) },
  // 1이 훔친 두루마리를 안은 모습이다
  weaselking: { aura: 0xd8a8f0, broken: { word: '떨어뜨렸다!' }, last: 'coins', change: (form) => (form === 1 ? { sfx: 'laugh', wait: 300 } : { fx: 'poof', sfx: 'coins', wait: 240 }) },
  // 1이 무릎을 꿇은 모습이다
  mantisking: { aura: 0xb8f0a8, dials: { up: { sfx: 'iron', word: '흔들렸다!' } }, wards: 'parry', broken: { word: '무릎을 꿇었다!', pose: 'idle' }, last: 'scythe', change: (form) => (form === 1 ? { sfx: 'iron', shake: [320, 0.01], wait: 260 } : { sfx: 'slash2', wait: 160 }) },
  // 1이 뒤집혀 버둥거리는 모습이다
  hornking: { aura: 0xffb070, growl: 'snort', stride: 10, broken: { word: '뒤집혔다!', pose: 'idle' }, last: 'sandwave', change: (form) => (form === 1 ? { fx: 'sandwave', sfx: 'quake', shake: [520, 0.014], wait: 420 } : { fx: 'slam', sfx: 'blunt', shake: [240, 0.008], wait: 240 }) },
  // 1이 흥에 겨워 춤추는 모습이다
  cicadaking: { aura: 0xffe0a0, dials: { up: { fx: 'note', sfx: 'crackers' } }, drums: 'drumbeat', still: { 1: ['trance', 'cast'] }, broken: { word: '흥에 겨웠다!', pose: 'idle' }, last: 'songring', change: (form) => (form === 1 ? { fx: 'songring', sfx: 'cicada', wait: 420 } : { sfx: 'deok', wait: 160 }) },
  // 0이 잦아든 불, 1이 크게 오른 불, 2가 다 꺼져 늘어진 몸이다
  flametiger: { aura: 0xff9048, spark: 'ember', dials: { up: { fx: 'ember', sfx: 'fire' }, down: { fx: 'smoke', sfx: 'hiss' } }, broken: { word: '불이 꺼졌다!', pose: 'idle' }, last: 'firetide', change: (form, from) => (form === 1 ? { fx: 'hellfire', sfx: 'bigfire', shake: [360, 0.01], ...(from === 2 ? { flash: [240, 130, 40] } : {}), wait: 260 } : form === 2 ? { fx: 'cooldown', sfx: 'hiss', wait: 420 } : { wait: 120 }) },
  // 1이 배가 불룩한 모습이다
  laughing: { aura: 0xf0c878, growl: 'hyena', dials: { up: { fx: 'might', sfx: 'buff', word: '더 세졌다!' } }, broken: { word: '빈틈투성이!', pose: 'ready' }, last: 'laughter', change: () => ({ sfx: 'drink', wait: 240 }) },
  // 1이 배가 반 넘게 찬 모습이다
  beamtoad: { aura: 0xf0d860, broken: { word: '배가 터졌다!', pose: 'burst' }, last: 'belch', change: (form, from) => (form > from ? { sfx: 'drink', shake: [240, 0.008], wait: 260 } : { wait: 60 }) },
  silklady: { aura: 0xff98a8, broken: { word: '제 실에 엉켰다!', pose: 'tangled' }, last: 'silkcoil', change: () => ({ wait: 60 }) },
  // 0이 새의 탈을 쓰고 떠 있는 모습, 1이 짐승의 탈을 쓰고 내려앉은 모습이다
  batlord: { aura: 0xd8b0f0, dials: { up: { sfx: 'miss', word: '갈팡질팡!' } }, broken: { word: '두 탈이 엉켰다!', pose: 'dizzy' }, last: 'twofaces', change: (form, from) => (form === from ? { wait: 60 } : { fx: 'poof', sfx: form === 1 ? 'roar' : 'wind', wait: 300 }) },
  haetae: { aura: 0x90c8ff, growl: 'snort', broken: { word: '뿔이 박혔다!', pose: 'stuck' }, last: 'stonecrack', change: () => ({ wait: 60 }) },
  // 0이 저주를 뒤집어쓴 모습, 1이 절반 넘게 덜어 네 발로 엎드린 모습, 2가 제정신이 든 모습이다
  cursetiger: { aura: 0xc090f0, dials: { up: { fx: 'hexback', sfx: 'curse' } }, broken: { word: '제정신이 들었다!', pose: 'idle' }, last: 'hexburst', change: (form) => (form === 2 ? { fx: 'purify', sfx: 'holy', flash: [255, 250, 230], wait: 420 } : form === 1 ? { fx: 'hexburst', sfx: 'bigroar', shake: [420, 0.012], wait: 380 } : { sfx: 'roar', wait: 240 }) },
  // 1이 이자로 배가 부푼 모습이다
  bloodrich: { aura: 0xff8890, dials: { up: { sfx: 'page' } }, broken: { word: '장부를 놓쳤다!', pose: 'drop', fx: 'paperfall' }, last: 'paperfall', change: (form, from) => (form > from ? { sfx: 'drink', shake: [240, 0.008], wait: 260 } : { wait: 60 }) },
  // 1이 물속에 엎드려 한 사람을 누르는 모습이다
  weepcroc: { aura: 0x90c8ff, broken: { word: '벌러덩!', pose: 'gag' }, last: 'weepsplash', stays: (form) => form === 1, change: (form, from) => (form === from ? { wait: 60 } : { fx: 'splash', sfx: form === 1 ? 'wave' : 'water', shake: [280, 0.008], wait: 240 }) },
  inkmaster: { aura: 0xc0a8f0, broken: { word: '흐뭇하다!', pose: 'tea', eases: 'drink' }, last: 'inkstroke', change: () => ({ wait: 60 }) },
  // 1과 2가 폭포를 오르는 모습, 3이 용이 된 모습이다
  carpking: { aura: 0x98e8e0, dials: { up: { fx: 'ripple', sfx: 'water' }, down: { sfx: 'flee' } }, broken: { word: '배를 뒤집었다!', pose: 'fall' }, last: 'falls', stays: (form) => form !== 3, change: (form, from) => (form === from ? { wait: 60 } : form === 3 ? { reveal: '용이 되었다', sfx: 'bigroar', wait: 620 } : form > from ? { fx: 'splash', sfx: 'wave', wait: 240 } : { fx: 'splash', sfx: 'quake', shake: [420, 0.014], wait: 320 }) },
  cranescholar: { aura: 0xd8e8f8, dials: { up: { sfx: 'knock', word: '좋은 판!' } }, wards: 'sleevering', broken: { word: '맞절!', pose: 'bow', eases: 'gong' }, last: 'reedcut', change: () => ({ wait: 60 }) },
  millotter: { aura: 0xf0d890, dials: { up: { sfx: 'mill' }, down: { sfx: 'mill' } }, broken: { word: '굴러떨어졌다!', pose: 'fall', fx: 'ricepowder' }, last: 'ricepowder', stays: () => true, change: () => ({ wait: 60 }) },
  // 1이 벽에 낀 모습, 2가 멎은 모습이다
  xtusk: { aura: 0xa8f0dc, growl: 'glitch', dials: { up: { sfx: 'glitch', word: '오류!' } }, still: { 1: ['stuck', 'stuck'], 2: ['hang', 'hang'] }, broken: { word: '응답이 없다!', pose: 'hang', fx: 'loading' }, last: 'glitchcut', change: (form) => (form === 1 ? { fx: 'broomdust', sfx: 'blunt', shake: [240, 0.01], wait: 200 } : form === 2 ? { sfx: 'glitch', wait: 160 } : { wait: 60 }) },
  clocktiger: { aura: 0xffb060, growl: 'gears', dials: { up: { sfx: 'gears' }, down: { sfx: 'orb_break', word: '나사가 빠졌다!' } }, broken: { word: '태엽이 풀렸다!', eases: 'gears' }, last: 'gearspin', change: () => ({ wait: 60 }) },
  // 0이 등을 돌리고 세는 모습, 1이 돌아본 모습이다
  tyrant: { aura: 0xa8e098, growl: 'roar', dials: { up: { sfx: 'ok', word: '안 들켰다!' } }, broken: { word: '술래가 잡혔다!', pose: 'drop' }, last: 'tailhammer', stays: (form) => form === 0, change: (form) => (form === 1 ? { sfx: 'encounter', shake: [200, 0.006], wait: 160 } : { wait: 60 }) },
  mammoth: { aura: 0xb8e0ff, growl: 'horn', dials: { up: { sfx: 'step_grass', climbs: 0.05, brisk: true } }, broken: { word: '눈에 파묻혔다!', pose: 'buried' }, last: 'avalanche', change: () => ({ wait: 60 }) },
  // 0이 모래에 잠긴 모습, 1이 떠오른 모습이다
  sandwhale: { aura: 0x90d8f0, growl: 'whale', dials: { up: { sfx: 'snort', word: '두리번두리번!' } }, broken: { word: '떠올랐다!', pose: 'idle' }, last: 'sandgulp', stays: () => true, change: (form, from) => (form === from ? { wait: 60 } : { fx: 'broomdust', sfx: form === 1 ? 'wave' : 'quake', shake: [360, 0.01], wait: 280 }) },
  stargazer: { aura: 0xf8f0a0, dials: { up: { fx: 'onestar', sfx: 'glint', climbs: 0.06 }, down: { fx: 'smoke', sfx: 'wind', word: '구름이 가렸다!' } }, broken: { word: '별에 맞았다!', pose: 'drop' }, last: 'starfall', change: () => ({ wait: 60 }) },
  finalking: { aura: 0x98c8f0, dials: { up: { sfx: 'glitch', word: '얼룩!' } }, broken: { word: '종이가 없다!', pose: 'fix', fx: 'workfence' }, last: 'patchscroll', change: () => ({ wait: 60 }) },
  // 1이 무서운 척만 하는 모습, 2가 구겨져 속의 강아지가 얼굴을 내민 모습이다
  papertiger: { aura: 0xffb870, growl: 'roar', dials: { up: { sfx: 'page', word: '빳빳해졌다!' }, down: { sfx: 'crumple', word: '흐늘흐늘!' } }, broken: { word: '멍멍!', pose: 'idle' }, last: 'crumple', change: (form, from) => (form === 2 ? { fx: 'crumple', sfx: 'bark', shake: [320, 0.01], wait: 420 } : from === 2 ? { fx: 'poof', sfx: 'page', wait: 260 } : form === 1 ? { sfx: 'bark', wait: 120 } : { wait: 60 }) },
  // 1이 엎드려 눈을 감은 모습, 2부터는 그림자를 두른 모습이다. 그림은 앉은 것과 엎드린 것 둘뿐이고, 그림자는 몸의 빛깔로 보인다
  sangun: { aura: 0xb8d0f8, growl: 'bigroar', dials: { down: { sfx: 'shrine', word: '벗겨졌다!' } }, broken: { word: '주저앉았다!', pose: 'idle' }, last: 'mountainroar', row: (form) => (form === 1 ? 1 : 0), dip: (form) => CLOAKS[form - 2]?.dip, change: (form, from) => CLOAKS[form - 2] ?? (form === 1 ? { fx: 'slam', sfx: 'quake', shake: [420, 0.012], wait: 320 } : { fx: 'poof', sfx: from === 1 ? 'shrine' : 'smoke', wait: 220 }) },
  kitedragon: { aura: 0x90e0c8, growl: 'wind', dials: { up: { sfx: 'chain', climbs: 0.05 }, down: { sfx: 'chain' } }, broken: { word: '칭칭 감겼다!', pose: 'tangled', fx: 'reelwind' }, last: 'kitegust', change: () => ({ wait: 60 }) },
  riddlesnake: { aura: 0xd8b0f0, dials: { up: { sfx: 'ok', word: '맞혔다!' } }, broken: { word: '답이 어디 갔더라!', pose: 'hush', fx: 'skinscroll', eases: 'page' }, last: 'skinscroll', change: () => ({ wait: 60 }) },
  yuthorse: { aura: 0xffd890, growl: 'neigh', broken: { word: '잡았다!', pose: 'upset' }, last: 'hoofstamp', change: () => ({ wait: 60 }) },
  // 1이 털이 조금 풀린 모습, 2가 다 풀려 목도리에 파묻힌 모습이다
  yarnsheep: { aura: 0xffd8e0, growl: 'bleat', dials: { up: { fx: 'poof', sfx: 'buff' }, down: { sfx: 'spring', word: '한 겹 풀렸다!' } }, broken: { word: '춥다!', pose: 'idle', eases: 'bleat' }, last: 'yarncast', change: (form, from) => (form > from ? { sfx: 'debuff', wait: 160 } : { wait: 60 }) },
  // 0이 바위, 1이 가위, 2가 보, 3이 삐쳐 돌아앉은 모습이다
  rpsmonkey: { face: [32, 64], aura: 0xffc890, growl: 'monkey', dials: { up: { sfx: 'ok', word: '한 판!' } }, broken: { word: '삐쳤다!', pose: 'idle', eases: 'monkey' }, last: 'streamer', change: (form) => (form === 3 ? { wait: 60 } : { sfx: 'monkey', rate: 1 + form * 0.12, wait: 160 }) },
  // 0이 곧게 선 모습, 1과 2가 앞과 뒤로 기운 모습, 3이 넘어진 모습이다
  dawncock: { aura: 0xffd0a0, growl: 'hoarse', broken: { word: '넘어졌다!', pose: 'idle' }, last: 'featherfall', change: (form) => (form === 3 ? { fx: 'featherfall', sfx: 'quake', shake: [520, 0.014], wait: 420 } : { sfx: 'boing', rate: 0.8, wait: 90 }) },
  // 0이 빈 입, 1이 공을 문 모습, 2가 뻗은 모습이다
  balldog: { face: [24, 60], aura: 0xffe0a0, growl: 'bark', dials: { up: { sfx: 'ok', word: '물어 왔다!' } }, broken: { word: '실컷 놀았다!', pose: 'idle', eases: 'bark' }, last: 'huskpuff', change: () => ({ wait: 60 }) },
  // 1이 배를 드러내고 누운 모습이다
  lotpig: { face: [42, 78], aura: 0xffc8d0, growl: 'oink', dials: { up: { sfx: 'eat', word: '꿀꺽!', pose: 'gulp' } }, broken: { word: '배가 불렀다!', pose: 'idle', eases: 'oink' }, last: 'lotshake', change: (form) => (form === 1 ? { fx: 'slam', sfx: 'quake', shake: [320, 0.01], wait: 320 } : { wait: 60 }) },
  // 0이 내달리는 모습, 1이 숨을 고르는 모습, 2가 뻗은 모습이다
  dashrat: { face: [26, 58], aura: 0xffb8a0, growl: 'squeak', dials: { up: { sfx: 'squeak' }, down: { sfx: 'ok', word: '따라잡았다!' } }, broken: { word: '뻗었다!', pose: 'idle', eases: 'squeak' }, last: 'laprush', change: (form) => (form === 2 ? { fx: 'slam', sfx: 'quake', shake: [320, 0.01], wait: 320 } : { wait: 60 }) },
  // 1이 귀를 세운 모습, 2가 주저앉은 모습이다
  deafox: { face: [36, 82], aura: 0xffd8a0, growl: 'moo', dials: { up: { fx: 'bellheard', sfx: 'cowbell', word: '알아들었다!' } }, broken: { word: '주저앉았다!', pose: 'idle', eases: 'moo' }, last: 'hornsweep', change: (form) => (form === 2 ? { fx: 'slam', sfx: 'quake', shake: [420, 0.012], wait: 320 } : form === 1 ? { sfx: 'cowbell', rate: 1.2, wait: 160 } : { wait: 60 }) },
  // 1이 볼에 떡을 문 모습, 2가 주저앉은 모습이다
  tolltiger: { face: [20, 66], aura: 0xffc080, growl: 'roar', dials: { up: { fx: 'cakegulp', sfx: 'eat', word: '꿀꺽!' } }, broken: { word: '무릎이 풀렸다!', pose: 'idle' }, last: 'cakepounce', change: (form) => (form === 2 ? { fx: 'slam', sfx: 'quake', shake: [320, 0.01], wait: 320 } : { wait: 60 }) },
  // 1이 주저앉아 떡을 먹는 모습이다
  moonhare: { face: [56, 92], aura: 0xffe8b0, growl: 'kung', dials: { up: { fx: 'ricecakeup', sfx: 'deok', word: '쿵, 떡!', climbs: 0.08 } }, broken: { word: '쉬었다 하자!', pose: 'idle', eases: 'boing' }, last: 'flourcloud', change: (form) => (form === 1 ? { sfx: 'boing', wait: 200 } : { sfx: 'kung', wait: 90 }) },
  gecko: { broken: { word: '떨어졌다!' }, change: (form) => ({ sfx: form === 1 ? 'blunt' : 'flee', wait: 90 }) },
  fruitbat: { broken: { word: '떨어졌다!' }, change: (form) => ({ sfx: form === 1 ? 'blunt' : 'flee', wait: 90 }) },
  dustbug: { change: () => ({ fx: 'poof', sfx: 'smoke', rate: 0.8, wait: 260 }) },
  candlesnail: { change: () => ({ fx: 'ember', sfx: 'hiss', rate: 1.3, wait: 140 }) },
  pinecone: { pops: ['smoke', 'hellfire'] },
  // 1이 문 만큼 배에 모은 모습이다
  gnat: { change: () => ({ sfx: 'drink', rate: 1.3, wait: 90 }) },
  // 번호가 클수록 떼가 줄고 다리가 떨어진 모습이다
  piranha: { change: () => ({ sfx: 'water', rate: 1.3, wait: 50 }) },
  octolet: { change: () => ({ wait: 50 }) },
  // 1이 집이 벗겨진 맨몸이다
  hermit: { change: (form) => (form === 1 ? { sfx: 'flee', wait: 160 } : { fx: 'poof', sfx: 'stone', wait: 240 }) },
  // 1이 붉게 물든 모습과 불이 켜진 모습이다
  salmon: { change: (form) => (form === 1 ? { fx: 'might', sfx: 'buff', wait: 300 } : { sfx: 'water', wait: 120 }) },
  eel: { change: (form) => (form === 1 ? { fx: 'shock', sfx: 'shock', wait: 260 } : { wait: 60 }) },
  // 1이 장대 위에 뛰어오른 모습이다
  longhopper: { change: () => ({ sfx: 'flee', wait: 90 }) },
  // 1이 태엽이 다 풀려 멎은 모습이다
  windchick: { broken: { word: '태엽이 풀렸다!', pose: 'idle', eases: 'gears' }, change: (form) => (form === 1 ? { wait: 40 } : { sfx: 'gears', rate: 1.3, wait: 120 }) },
  // 1이 전구가 나간 모습이다
  bulbfly: { change: (form) => (form === 1 ? { fx: 'smoke', sfx: 'interrupt', wait: 160 } : { fx: 'might', sfx: 'buff', rate: 1.2, wait: 160 }) },
  // 1이 신기루만 선 모습이다
  fennec: { change: (form) => (form === 1 ? { fx: 'smoke', sfx: 'wind', rate: 1.3, wait: 120 } : { sfx: 'flee', wait: 90 }) },
  // 1이 공이 커진 모습이다
  dungbeetle: { broken: { word: '공이 부서졌다!' }, change: (form) => (form === 1 ? { sfx: 'stone', wait: 120 } : { wait: 60 }) },
  // 1이 딸꾹질하는 모습, 익은 모습, 엎어진 모습, 성난 모습이다. 양파는 번호가 클수록 속이 드러난 것이다
  dragonlet: { change: (form) => (form === 1 ? { fx: 'hiccup', sfx: 'hiccup', wait: 180 } : { wait: 0 }) },
  snakeberry: { change: () => ({ fx: 'might', sfx: 'spring', wait: 240 }) },
  yutstick: { change: () => ({ sfx: 'knock', rate: 1.3, wait: 50 }) },
  onion: { change: () => ({ sfx: 'page', wait: 90 }) },
  alleycat: { change: () => ({ sfx: 'catspit', shake: [200, 0.006], wait: 260 }) },
  // 1이 불빛에 드러난 모습, 뒷줄을 보는 모습, 먹을 것을 쳐다보는 모습, 한쪽이 익은 모습, 배가 부른 모습이다. 복주머니는 배의 그림이 바뀐 것이다
  silkie: { change: (form) => (form === 1 ? { sfx: 'glint', rate: 0.8, wait: 120 } : { wait: 0 }) },
  vanecock: { change: () => ({ sfx: 'chain', rate: 1.4, wait: 70 }) },
  yellowdog: { change: (form) => (form === 1 ? { sfx: 'bark', rate: 1.3, wait: 160 } : { wait: 0 }) },
  pancake: { change: () => ({ fx: 'sizzle', sfx: 'sizzle', wait: 200 }) },
  piggybank: { change: () => ({ sfx: 'coins', wait: 200 }) },
  luckybag: { change: () => ({ sfx: 'page', rate: 1.3, wait: 40 }) },
  swallowtail: { wafts: true, emerge: 'gust' },
  // 1이 저마다 구멍이 난 모습, 입을 다문 모습, 나동그라진 모습, 가득 찬 모습, 길게 늘어난 모습, 썩은 줄, 들린 모습, 엎어진 모습, 눈을 치뜬 모습이다. 소리를 적지 않은 것은 성질의 순간에 난다
  ricesack: { change: () => ({ wait: 0 }) },
  mousetrap: { change: (form) => (form === 0 ? { sfx: 'chain', rate: 1.3, wait: 90 } : { wait: 0 }) },
  calf: { broken: { word: '이마를 찧었다!', pose: 'idle' }, change: () => ({ wait: 60 }) },
  wicker: { change: () => ({ wait: 60 }) },
  ricelog: { change: (form) => (form === 1 ? { sfx: 'boing', rate: 0.8, wait: 160 } : { wait: 60 }) },
  skyrope: { change: () => ({ sfx: 'wind', rate: 1.4, wait: 90 }) },
  mallet: { change: (form) => (form === 1 ? { sfx: 'flee', wait: 120 } : { wait: 0 }) },
  stonemortar: { change: () => ({ wait: 60 }) },
  crescent: { change: () => ({ sfx: 'glint', rate: 1.2, wait: 60 }) },
  // 1이 무너져 불씨만 남은 모습이다
  charstump: { change: (form) => (form === 1 ? { fx: 'smoke', sfx: 'stone', wait: 200 } : { fx: 'hellfire', sfx: 'fire', wait: 260 }) },
};
/** 쓰러지며 터질 때 퍼지는 포자 */
export const SPORES = ['smoke', 'venom'] as const;
/** 걸리는 순간을 따로 그리는 상태. drifts는 왕에게서 옮아오는 기운의 빛깔이다 */
export const STATUS_ACTS: Partial<Record<StatusId, { fx: string; sfx: string; drifts?: number }>> = { moonlit: { fx: 'moonbeam', sfx: 'spring' }, hexed: { fx: 'curse', sfx: 'curse', drifts: 0xb080e0 }, beckoned: { fx: 'ripple', sfx: 'sob', drifts: 0x90c8ff }, wet: { fx: 'splash', sfx: 'water' }, blessed: { fx: 'goodluck', sfx: 'glint' }, jinxed: { fx: 'badluck', sfx: 'curse' } };
/** 때가 되어 터지는 순간을 그리는 상태 */
export const DUES: Partial<Record<StatusId, { fx: string; sfx: string; word: string }>> = { doomed: { fx: 'blackletter', sfx: 'toll', word: '부고의 날!' } };
/** 몸에 밴 기운이 듣기 시작하는 순간 */
export const ART_ACTS: Partial<Record<ArtId, { fx: string; sfx: string; word: string }>> = { daybreak: { fx: 'dawnray', sfx: 'spring', word: '새벽!' }, cudchew: { fx: 'mpup', sfx: 'eat', word: '되새김!' } };
/** 만든 장비에 깃든 버릇이 듣는 순간. 늘 듣는 것은 적지 않는다 */
export const HABIT_ACTS: Partial<Record<HabitId, { sfx: string; word: string }>> = { halve: { sfx: 'slash', word: '두 토막!' }, husk: { sfx: 'equip', word: '새 껍데기!' } };
/** 성질이 제 몫을 하는 순간. good은 우리에게 좋은 일이고, alone은 기술에 딸리지 않고 턴이 끝날 때 벌어지는 일이다 */
export const QUIRKS: Partial<Record<TraitId, { fx?: string; sfx: string; word: string; good?: true; alone?: true }>> = {
  late: { sfx: 'cancel', word: '아야!', good: true, alone: true },
  undo: { fx: 'rewind', sfx: 'rewind', word: '되감기!', alone: true },
  testrun: { fx: 'rewind', sfx: 'rewind', word: '다시!', alone: true },
  overflow: { fx: 'overflow', sfx: 'glitch', word: '넘쳤다!' },
  leftover: { sfx: 'glitch', word: '아직이다!' },
  domino: { sfx: 'knock', word: '와르르!', good: true },
  gale: { sfx: 'wind', word: '자세가 풀렸다!' },
  wish: { fx: 'wishcranes', sfx: 'spring', word: '소원 성취!', alone: true },
  flip: { sfx: 'blunt', word: '홀랑!', good: true },
  wired: { sfx: 'chain', word: '실을 탔다!', good: true },
  namecall: { sfx: 'name', word: '대답했다!' },
  mellow: { fx: 'berryburst', sfx: 'eat', word: '잘 익었다!', good: true },
  peel: { fx: 'onionmist', sfx: 'smoke', word: '눈이 맵다!' },
  refute: { sfx: 'name', word: '도로 꽂았다!' },
  sieve: { fx: 'ricesift', sfx: 'sift', word: '복을 걸렀다!' },
  rub: { sfx: 'scrub', word: '지워졌다!' },
  clang: { fx: 'gongring', sfx: 'gong', word: '쟁!', good: true },
  fry: { fx: 'sizzle', sfx: 'eat', word: '다 익었다!', good: true },
  lucky: { fx: 'bagburst', sfx: 'crackers', word: '펑!' },
  savory: { fx: 'roastwhiff', sfx: 'sizzle', word: '구수하다!', good: true },
  leaky: { fx: 'ricespill', sfx: 'sift', word: '구멍 났다!', good: true },
  snap: { fx: 'jawclap', sfx: 'snip', word: '덥석!' },
  ram: { fx: 'browbump', sfx: 'blunt', word: '쿵!', good: true },
  scoop: { fx: 'basketdrop', sfx: 'blunt', word: '주워 담았다!' },
  clatter: { fx: 'bellclap', sfx: 'cowbell', word: '딸랑딸랑!' },
  lull: { sfx: 'yawn', word: '하늘 천, 땅 지……', alone: true },
  dough: { fx: 'doughsnap', sfx: 'snip', word: '뚝!', good: true },
  hoist: { fx: 'ropecut', sfx: 'snip', word: '끊어졌다!', good: true },
  tipover: { fx: 'stonetip', sfx: 'quake', word: '엎어졌다!', good: true },
  pound: { fx: 'slam', sfx: 'quake', word: '쿵!', good: true },
  shards: { fx: 'potcrack', sfx: 'pot', word: '와장창!' },
};
export const flairOf = ({ mob }: { mob?: MobId }): Flair => (mob && FLAIR[mob]) || {};
export const changeOf = (v: { mob?: MobId }, form: number, from: number): Change => flairOf(v).change?.(form, from) ?? { fx: 'smoke', wait: 200 };

/** 몹이 기본 공격으로 치는 모양마다의 그림과 소리 */
const MOB_BLOWS: Record<Strike, Blow> = {
  claw: { how: 'close', fx: 'claw', sfx: 'claw', stop: 30 },
  bite: { how: 'close', fx: 'bite', sfx: 'bite', stop: 30 },
  bash: { how: 'close', fx: 'bash', sfx: 'blunt', stop: 30 },
  slash: { how: 'close', fx: 'slash', sfx: 'slash', stop: 30 },
  fire: { how: 'close', fx: 'ember', sfx: 'fire', stop: 30 },
  water: { how: 'close', fx: 'splash', sfx: 'water', stop: 30 },
  kick: { how: 'close', fx: 'hindkick', sfx: 'blunt', stop: 40 },
  dice: { how: 'close', fx: 'diceroll', sfx: 'knock', stop: 30 },
};

/** cls는 직업. 얼굴을 훔친 적은 훔친 얼굴의 직업이다 */
export function strikeOf(mob: MobId | undefined, cls: ClassId | undefined): Blow {
  const as = cls ?? (mob && MOBS[mob].was);
  return as ? HERO_BLOWS[as] : MOB_BLOWS[(mob && MOBS[mob].strike) ?? 'claw'];
}

/** 발밑을 기준으로 놓는 효과와, 그림의 아래 끝이 발바닥에서 내려가는 길이. 나머지는 몸 한가운데에 놓는다 */
export const GROUNDED: Record<string, number> = {
  hellfire: 8, heal: 14, mpup: 8, vajra: 8, shock: 8, curse: 8, quake: 8,
  blood: 4, skysplit: 4, smokescreen: 4, thunder: 4, frost: 4, ember: 4, meteor: 4, purify: 4, revive: 4, might: 4, judgement: 4, shadow: 4, favor: 4, smite: 4,
  combo_flame: 4, combo_ward: 4, combo_storm: 4, broomdust: 4,
  levelup: 14, slam: 14, splash: 11, tidal: 7, inferno: 8, ironrain: 20, coins: 18, healrain: 14, burst: 8, roots: 6,
  moonbeam: 11, sandwave: 5, pinecones: 5, drumbeat: 14, firetide: 5, cooldown: 5,
  gravelift: 6, dustpuff: 6, belch: 8, silkcoil: 6, mulberries: 8, lotusglow: 10, horncharge: 8, ricecakes: 8,
  ripple: 8, paperfall: 4, falls: 4, dragonup: 8, spinripple: 17, millpound: 8, weepsplash: 5, ricepowder: 4,
  avalanche: 6, sandball: 6, sandgulp: 10, raincloud: 5, drumbolt: 5, starfall: 8,
  ddakjislam: 8, foldhop: 8, trapsnap: 6, mountainroar: 6,
  linesnap: 8, berryburst: 6, diceroll: 6, skinscroll: 4, yutthrow: 8, hoofstamp: 14, tendrils: 6,
  stringpull: 8, vanespin: 6, huskpuff: 4, bagburst: 4, ricesift: 5,
  heelbite: 6, laprush: 8, overtake: 6, hornbutt: 8, hornsweep: 8, pawdrop: 8, bigmallet: 8, ricecakeup: 6, ricespill: 6, stonetip: 6, jawclap: 6, roastwhiff: 6,
};
