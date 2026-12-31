import type { Rng } from './rng';

export type ClassId = 'warrior' | 'rogue' | 'mage' | 'taoist';
/** 이야기가 흐르는 사냥터 */
export type StoryRegion = 'meadow' | 'ratden' | 'foxden' | 'goblin' | 'haunt' | 'lake' | 'void';

/** 곁 사냥터마다 사는 것과 쓰는 기술. 사냥터 하나가 한 줄이다. 저마다의 자료는 data/dens에 있다 */
export interface Dens {
  beehill: { mob: 'bee' | 'bumble' | 'wasp' | 'grub'; king: 'beequeen'; charm: 'honeypot'; skill: 'beesting' | 'lidbash' | 'waspdive' | 'royalsting' | 'fanwind' | 'callbee' };
  frogpond: { mob: 'tadpole' | 'treefrog' | 'frog' | 'diver'; king: 'bullfrog'; charm: 'croaksac'; skill: 'upkick' | 'frogleap' | 'divespin' | 'tongue' | 'croak' | 'gulp' | 'bellyflop' };
  anthill: { mob: 'ant' | 'soldierant' | 'fireant' | 'antlion' | 'antegg'; king: 'antqueen'; charm: 'feeler'; skill: 'graindrop' | 'jaws' | 'acid' | 'pitbite' | 'queenclaw' | 'marchall' | 'layegg' };
  cabbage: { mob: 'caterpillar' | 'butterfly' | 'snail' | 'ladybug'; king: 'snailking'; charm: 'snailhouse'; skill: 'wingdust' | 'housebash' | 'fanslap' | 'roofcrush' | 'slime' | 'bodypush' | 'rebuild' };
  ricefield: { mob: 'sparrow' | 'leech' | 'mudfish' | 'magpie'; king: 'stork'; charm: 'storkclog'; skill: 'peck' | 'bloodsuck' | 'mudsplash' | 'snatch' | 'longkick' | 'wingwind' | 'soar' | 'plunge' };
  molehill: { mob: 'worm' | 'molecricket' | 'whitegrub' | 'beetle'; king: 'moleking'; charm: 'stonebuddha'; skill: 'bodylash' | 'digout' | 'shellram' | 'shovel' | 'disguise' | 'sunblaze' | 'cloudburst' | 'whirlwind' | 'stonegaze' };
  snakepit: { mob: 'viper' | 'keelback' | 'lizard' | 'snakeegg' | 'slough'; king: 'housesnake'; charm: 'moltskin'; skill: 'venomfang' | 'belldance' | 'packswing' | 'housebite' | 'bellysweep' | 'shed' };
  centden: { mob: 'centling' | 'millipede' | 'pillbug' | 'scorpion'; king: 'centking'; charm: 'strawshoes'; skill: 'stinkbomb' | 'rollram' | 'needletail' | 'acupuncture' | 'venomjaw' | 'stampede' };
  mushroom: { mob: 'puffball' | 'toadstool' | 'mold' | 'hericium'; king: 'reishi'; charm: 'sporebag'; skill: 'bellybump' | 'sporefan' | 'fuzz' | 'hotpour' | 'decoction' | 'staffblow' | 'sporerain' | 'sowspore' };
  oldwell: { mob: 'newt' | 'crayfish' | 'waterbug' | 'cavefish'; king: 'wellfrog'; charm: 'wellpail'; skill: 'pebbleroll' | 'backthrust' | 'sicklehook' | 'drumroll' | 'bucketsmash' | 'royalcroak' | 'welllid' | 'nightleap' };
  granary: { mob: 'weevil' | 'roach' | 'cricket' | 'silverfish' | 'roachling'; king: 'roachking'; charm: 'roachhorn'; skill: 'riceprick' | 'shellslam' | 'bowscrape' | 'lullaby' | 'nibble' | 'cloakslam' | 'bellydrum' };
  wolfden: { mob: 'wolf' | 'whitewolf' | 'wilddog' | 'dhole'; king: 'oneeye'; charm: 'wolfcollar'; skill: 'packbite' | 'pawslam' | 'anklebite' | 'rakepass' | 'maul' | 'kinghowl' };
  deerwood: { mob: 'waterdeer' | 'roe' | 'stagbeetle' | 'deer' | 'redbud' | 'whitebud' | 'goldbud'; king: 'flowerstag'; charm: 'blossom'; skill: 'scream' | 'hindkick' | 'pincerthrow' | 'antlerhook' | 'petalstorm' | 'antlerpush' | 'shakebuds' | 'redbloom' | 'whitebloom' | 'goldbloom' };
  spiderwood: { mob: 'jumper' | 'orbweaver' | 'trapdoor' | 'spiderling' | 'bobbin'; king: 'weaver'; charm: 'spool'; skill: 'stompdown' | 'netthrow' | 'hatchburst' | 'shuttledart' | 'scissorcut' | 'wrapup' };
  chestnut: { mob: 'burr' | 'nutweevil' | 'jay' | 'piglet' | 'nut2' | 'nut3'; king: 'nutbros'; charm: 'burrthorn'; skill: 'hug' | 'drillnose' | 'fancut' | 'bowlbutt' | 'nutpunch' | 'ointment' | 'rollover' | 'shieldpush' };
  flowerbed: { mob: 'nettle' | 'burweed' | 'sunflower' | 'dandelion'; king: 'flytrap'; charm: 'pollen'; skill: 'leafslap' | 'burstick' | 'facebutt' | 'sneeze' | 'perfume' | 'vinewhip' | 'gobble' | 'munch' };
  cliffnest: { mob: 'goat' | 'hawk' | 'nestegg' | 'martin'; king: 'eagle'; charm: 'eaglefeather'; skill: 'cliffbutt' | 'talondive' | 'swallowcut' | 'talonrake' | 'wingstorm' | 'takeoff' | 'skyfall' };
  ginsengvale: { mob: 'rootling' | 'bellflower' | 'lacquer' | 'pitviper' | 'sprout'; king: 'oldginseng'; charm: 'oldroot'; skill: 'bellring' | 'tonic' | 'lacquerflick' | 'sevensteps' | 'rootkick' | 'rootsnare' | 'digin' };
  owlwood: { mob: 'owl' | 'scops' | 'wildcat' | 'flyingsq'; king: 'eagleowl'; charm: 'owleye'; skill: 'nightgrip' | 'ladlescoop' | 'bushclaw' | 'blanketdrop' | 'moonpounce' | 'gongstrike' | 'cloudwing' };
  badgerden: { mob: 'badger' | 'weasel' | 'marten' | 'shrew'; king: 'weaselking'; charm: 'debtpaper'; skill: 'barpush' | 'sleevegrab' | 'somersault' | 'weightblow' | 'longarm' | 'stolenblow' | 'stolencure' | 'stolenboost' };
  bamboo: { mob: 'shoot' | 'stickbug' | 'mantis' | 'panda' | 'stalk'; king: 'mantisking'; charm: 'mantisscythe'; skill: 'twigthrust' | 'crosscut' | 'bellyroll' | 'stalkwhip' | 'drawcut' | 'fourcut' };
  pinepass: { mob: 'pinecat' | 'pinecone' | 'treesquirrel' | 'woodpecker'; king: 'hornking'; charm: 'beetlehorn'; skill: 'needleflick' | 'slingshot' | 'drumpeck' | 'hornlift' | 'sandwave' | 'ringout' };
  cicadavale: { mob: 'nymph' | 'cicada' | 'mayfly' | 'katydid'; king: 'cicadaking'; charm: 'drumstick'; skill: 'trumpet' | 'partypop' | 'fiddlecut' | 'fanfold' | 'highnote' };
  burntpass: { mob: 'firelizard' | 'ashcrane' | 'charstump' | 'clickbeetle'; king: 'flametiger'; charm: 'tigerember'; skill: 'coalspit' | 'ashsweep' | 'sparkbump' | 'pestledrop' | 'flameclaw' | 'flameroar' | 'firesea' };
  graveyard: { mob: 'hyena' | 'vulture' | 'burier' | 'jackdaw'; king: 'laughing'; charm: 'hyenafang'; skill: 'sobbite' | 'pickmeat' | 'gobbleup' | 'bierbell' | 'earlynotice' | 'bigbite' | 'hollowlaugh' | 'clearplate' | 'callmourners' };
  oldhouse: { mob: 'dustbug' | 'gecko' | 'bedbug' | 'moneybug'; king: 'beamtoad'; charm: 'toadbelly'; skill: 'dustroll' | 'trowelslap' | 'snuggle' | 'ticklelegs' | 'palmpress' | 'belchout' };
  silkhouse: { mob: 'silkworm' | 'pupa' | 'firemoth' | 'mulberry'; king: 'silklady'; charm: 'redstring'; skill: 'silkwrap' | 'popout' | 'metoo' | 'wingpowder' | 'lovedive' | 'servemore' | 'longneedle' | 'silkwave' | 'tieknot' };
  belltower: { mob: 'fruitbat' | 'bellrat' | 'woodfish' | 'windfish'; king: 'batlord'; charm: 'twofacefan'; skill: 'persimmon' | 'tollbell' | 'bodyknock' | 'chimewind' | 'furclaw' | 'stompwave' | 'beakdart' | 'featherstorm' };
  lanternyard: { mob: 'lotuslamp' | 'kaloula' | 'stonelion' | 'stoneturtle'; king: 'haetae'; charm: 'beads'; skill: 'bloomlight' | 'bellyram' | 'pawpress' | 'stretchbite' | 'hornrush' | 'ropeflick' };
  shrine: { mob: 'talismoth' | 'candlesnail' | 'papermagpie' | 'driedfish'; king: 'cursetiger'; charm: 'torntalisman'; skill: 'sealbrow' | 'hotwax' | 'foldcut' | 'bodyslap' | 'cakefling' | 'maskroar' | 'crouchclaw' };
  mosquito: { mob: 'gnat' | 'wriggler' | 'horsefly' | 'dragonfly'; king: 'bloodrich'; charm: 'strawtube'; skill: 'strawpoke' | 'stickyhug' | 'flagdash' | 'lendcups' | 'collectdue' | 'longstraw' | 'buzzear' };
  crocriver: { mob: 'croc' | 'plover' | 'hippo' | 'piranha'; king: 'weepcroc'; charm: 'croctear'; skill: 'chompdown' | 'toothscrub' | 'bigyawn' | 'bitewhole' | 'weepaloud' | 'dragunder' | 'bigsnap' | 'tailwave' | 'pressdown' };
  mudflat: { mob: 'mudskipper' | 'octolet' | 'hermit' | 'fiddler'; king: 'inkmaster'; charm: 'inkstone'; skill: 'sledslide' | 'clawnip' | 'snipoff' | 'bigbrush' | 'legslap' | 'caneflick' | 'goodstamp' };
  carpfalls: { mob: 'salmon' | 'mandarin' | 'snakehead' | 'eel'; king: 'carpking'; charm: 'dragonscale'; skill: 'giftswing' | 'punchticket' | 'headram' | 'coilshock' | 'finslap' | 'fallscall' | 'dragonclaw' | 'dragonroar' };
  reedbed: { mob: 'bittern' | 'strider' | 'fishspider' | 'cuckoo' | 'cuckooegg' | 'chick'; king: 'cranescholar'; charm: 'cranesleeve'; skill: 'springneck' | 'iceglide' | 'hookpull' | 'leaveegg' | 'hipshove' | 'reedthrust' | 'sleevedance' | 'flowback' };
  watermill: { mob: 'pondsnail' | 'whirligig' | 'donkey' | 'longhopper'; king: 'millotter'; charm: 'millwheel'; skill: 'servemeal' | 'spinbump' | 'backkick' | 'poledrop' | 'malletblow' | 'millpestle' | 'sluice' | 'eatcake' | 'branblow' | 'grindstone' };
  blankfield: { mob: 'xhopper' | 'xpheasant' | 'xfrog' | 'xwolf'; king: 'xtusk'; charm: 'lagtusk'; skill: 'glitchkick' | 'filmwhip' | 'boxspill' | 'brushclaw' | 'lagrush' | 'lagroll' };
  scrapyard: { mob: 'windchick' | 'tindog' | 'magnetcow' | 'bulbfly'; king: 'clocktiger'; charm: 'mainspring'; skill: 'alarmpeck' | 'springbite' | 'hornpull' | 'chargeup' | 'bulbbump' | 'geargrind' | 'ironpaw' | 'steamjet' | 'tighten' | 'rocketfire' };
  dinovale: { mob: 'clawdino' | 'crestdino' | 'clubdino' | 'pterosaur'; king: 'tyrant'; charm: 'tagflag'; skill: 'clawhook' | 'hornblast' | 'tailhammer' | 'winggust' | 'gotcha' | 'tailsweep' | 'countstomp' };
  snowfield: { mob: 'penguin' | 'seal' | 'lemming' | 'reindeer'; king: 'mammoth'; charm: 'snowscarf'; skill: 'bellyslide' | 'frostbreath' | 'tumblein' | 'antlercharge' | 'startledash' | 'snowstomp' | 'avalanche' | 'tuskscoop' | 'trunkblow' };
  dunes: { mob: 'fennec' | 'camel' | 'meerkat' | 'dungbeetle'; king: 'sandwhale'; charm: 'drycanteen'; skill: 'mirrorflash' | 'waterspit' | 'sandkick' | 'sandroll' | 'sandgulp' | 'sandspray' | 'whalesong' };
  cloudsea: { mob: 'cloudsheep' | 'wildgoose' | 'cloudjelly' | 'thunderbare'; king: 'stargazer'; charm: 'starchart'; skill: 'fencehop' | 'windshove' | 'raincloud' | 'bootkick' | 'drumbolt' | 'starfall' | 'cloudpuff' | 'necksweep' | 'starpick' };
  testroom: { mob: 'dummy' | 'noname' | 'copypaste' | 'todo'; king: 'finalking'; charm: 'patchnote'; skill: 'spinarm' | 'mismatch' | 'gluebrush' | 'pastebox' | 'pencilstab' | 'patchnotes' | 'bearpalm' | 'partsrain' };
  foldroom: { mob: 'foldcrane' | 'ddakji' | 'foldfrog' | 'cupphone'; king: 'papertiger'; charm: 'pupbell'; skill: 'creasedart' | 'ddakjislam' | 'foldhop' | 'cupcall' | 'paperroar' | 'paperpaw' };
  tigeryard: { mob: 'gulgak' | 'iol' | 'yukhon' | 'gotgam'; king: 'sangun'; charm: 'tigerclaw'; skill: 'potswing' | 'trapsnap' | 'nametags' | 'sugarpuff' | 'mooncleave' | 'mountainroar' };
  /** 띠의 신은 노리개 대신 기운을 준다 */
  kitehill: { mob: 'stingkite' | 'shieldkite' | 'reelspool' | 'dragonlet'; king: 'kitedragon'; charm: never; skill: 'tailspin' | 'framepush' | 'linelash' | 'beanfire' | 'linedrop' | 'reelin' | 'cloudbite' | 'longwind' };
  longporch: { mob: 'slysnake' | 'silkpython' | 'snakeberry' | 'dicesnake'; king: 'riddlesnake'; charm: never; skill: 'slybite' | 'silkroll' | 'rightseal' | 'grannybite' | 'sleeptale' };
  yutfield: { mob: 'pony' | 'yutstick' | 'stakemask' | 'anemone'; king: 'yuthorse'; charm: never; skill: 'trotbump' | 'whipcrack' | 'stingtap' | 'matstomp' | 'yutthrow' | 'snortbutt' | 'dustrun' };
  yarnyard: { mob: 'sock' | 'skein' | 'onion' | 'alleycat'; king: 'yarnsheep'; charm: never; skill: 'heelkick' | 'yarnbind' | 'rollbump' | 'threadlink' | 'hornbump' | 'warmblanket' };
  trickfair: { mob: 'mockape' | 'discus' | 'jegi' | 'stringdoll'; king: 'rpsmonkey'; charm: never; skill: 'discthrow' | 'discback' | 'tasseldrop' | 'jointslap' | 'stringyank' | 'fistdrop' | 'snipsnip' | 'palmcover' | 'sangmospin' };
  roostyard: { mob: 'gamecock' | 'silkie' | 'vanecock' | 'gongpan'; king: 'dawncock'; charm: never; skill: 'twospur' | 'darkpeck' | 'vanewhirl' | 'gongshout' | 'beakdrop' | 'wingbuffet' | 'hoarsecall' | 'topple' };
  ballalley: { mob: 'yellowdog' | 'pillowling' | 'rubber' | 'pancake'; king: 'balldog'; charm: never; skill: 'gatebite' | 'huskdrop' | 'rubaway' | 'batterslap' | 'ballcatch' | 'pawpounce' | 'frontsweep' | 'boredbite' };
  fortuneyard: { mob: 'piggybank' | 'luckybag' | 'lotjar' | 'ricesieve'; king: 'lotpig'; charm: never; skill: 'coingulp' | 'bagswing' | 'lotthrow' | 'sifthit' | 'lotdraw' | 'spoonslam' | 'tableflip' };
  dashlane: { mob: 'embercan' | 'fishjerky' | 'ricesack' | 'mousetrap'; king: 'dashrat'; charm: never; skill: 'whirlburn' | 'tailflap' | 'sackflop' | 'snapjump' | 'heelbite' | 'tailwhip' | 'laprush' };
  bellhill: { mob: 'calf' | 'wicker' | 'cowbell' | 'primer'; king: 'deafox'; charm: never; skill: 'calfbutt' | 'scooptoss' | 'bellbump' | 'pageflap' | 'answerhorn' | 'hornsweep' | 'slowstomp' | 'tailswish' };
  ricepass: { mob: 'swallowtail' | 'ricelog' | 'skyrope' | 'topstudent'; king: 'tolltiger'; charm: never; skill: 'scaledust' | 'doughlash' | 'ropewhip' | 'chalkshot' | 'pawdrop' | 'tailbrush' | 'cakepounce' };
  moonmill: { mob: 'mallet' | 'stonemortar' | 'crescent' | 'claypot'; king: 'moonhare'; charm: never; skill: 'malletdrop' | 'mortarroll' | 'moonnip' | 'potbump' | 'malletswing' | 'flourtoss' | 'poundmiss' };
}
/** 이야기의 땅과 따로 묶어 보이는 사냥터의 묶음 */
export type RingId = 'zodiac';
export type DenId = keyof Dens;
export type RegionId = StoryRegion | DenId;
export type FloorId = `${RegionId}${number}`;

/** 이야기의 주인 */
export type LordId = 'tusk' | 'ratlord' | 'gumiho' | 'dokkaebi' | 'reaper' | 'imugi' | 'bulgasari';
/** 곁 사냥터의 왕 */
export type KingId = Dens[DenId]['king'];
/** 사냥터의 끝에서 기다리는 것 */
export type BossId = LordId | KingId;
export type DenMob = Dens[DenId]['mob'];
export type MobId =
  | 'squirrel' | 'hopper' | 'pheasant'
  | 'rat' | 'bat' | 'snake'
  | 'fox' | 'firefox' | 'whitefox'
  | 'dokbul' | 'broom' | 'onefoot'
  | 'egg' | 'maiden' | 'shade'
  | 'drowned' | 'crab' | 'turtle'
  | 'xsquirrel' | 'xbat' | 'xfox'
  | 'lostwarrior' | 'lostrogue' | 'lostmage' | 'losttaoist'
  | 'orb'
  /** 연습장의 허수아비 */
  | 'straw'
  /** 결말 뒤에 따라다니는 작은 불가살이 */
  | 'mini'
  | DenMob
  | BossId;

/** 몹의 성질. 같은 답으로 두 무리를 이기지 못하게 하는 것 */
export type TraitId = 'swarm' | 'guard' | 'chief' | 'enrage' | 'hatch' | 'bluff' | 'shell' | 'burrow' | 'regen' | 'slippery' | 'thief' | 'split' | 'burst' | 'sturdy' | 'blind' | 'flurry' | 'decoy'
  | 'hunter' | 'leap' | 'nimble' | 'thorns' | 'pierce' | 'parrot' | 'rash' | 'grow' | 'runner' | 'bloom' | 'wrap' | 'kin' | 'bait'
  | 'seer' | 'glide' | 'lurk' | 'filch' | 'twin' | 'train' | 'lazy' | 'tinder' | 'peck' | 'din' | 'mayfly' | 'choir' | 'ignite' | 'rise'
  | 'cackle' | 'feed' | 'raiser' | 'omen' | 'clump' | 'cling' | 'fortune' | 'swaddle' | 'envy' | 'lured' | 'chime' | 'vigil' | 'seesaw' | 'queue' | 'melt' | 'paper' | 'scapegoat'
  | 'siphon' | 'stick' | 'dart' | 'grip' | 'groom' | 'shoal' | 'mire' | 'arms' | 'rehome' | 'snip' | 'upstream' | 'avenge' | 'battery' | 'skate' | 'cuckoo' | 'usurp' | 'cook' | 'stubborn' | 'vault'
  | 'late' | 'undo' | 'overflow' | 'leftover' | 'unwind' | 'scrapon' | 'magnet' | 'charger' | 'probe' | 'herald' | 'thick' | 'gale' | 'share' | 'chiller' | 'domino' | 'skittish'
  | 'mirage' | 'waterskin' | 'lookout' | 'rolling' | 'counting' | 'headwind' | 'rainy' | 'stray' | 'testrun' | 'adapt' | 'paste' | 'todo'
  | 'wish' | 'flip' | 'spring' | 'wired' | 'famine' | 'unstring' | 'namecall' | 'dread'
  | 'tug' | 'windguard' | 'reel' | 'hiccup' | 'sidelong' | 'long' | 'mellow' | 'dice' | 'kickback' | 'toss' | 'hitch' | 'harbor' | 'parted' | 'snarl' | 'peel' | 'aloof'
  | 'ape' | 'boomerang' | 'juggle' | 'puppet' | 'sworn' | 'dusky' | 'vane' | 'clang' | 'beg' | 'cozy' | 'rub' | 'fry' | 'piggy' | 'lucky' | 'refute' | 'sieve'
  | 'whirl' | 'savory' | 'leaky' | 'snap' | 'ram' | 'scoop' | 'clatter' | 'lull' | 'waft' | 'dough' | 'hoist' | 'drill' | 'pound' | 'tipover' | 'moonpick' | 'shards';
/** 기술의 성질. 몹마다 잘 듣는 것과 안 듣는 것이 다르다 */
export type Elem = 'fire' | 'ice' | 'bolt' | 'venom';

export type SkillId =
  | 'double' | 'taegeuk' | 'pierce' | 'last' | 'roar' | 'quake' | 'oath' | 'skysplit'
  | 'backstab' | 'hide' | 'dance' | 'drain' | 'venom' | 'smoke' | 'vital' | 'shadow'
  | 'fire' | 'shock' | 'mana' | 'hell' | 'thunder' | 'frost' | 'ember' | 'meteor'
  | 'heal' | 'healall' | 'curse' | 'vajra' | 'purify' | 'revive' | 'might' | 'judge'
  /** 결말 뒤에 한 번 더 승급하며 배우는 것 */
  | 'rout' | 'phantom' | 'dragoneye' | 'favor';

/** 두 사람이 함께 쓰는 기술 */
export type ComboId = 'cross' | 'flamesword' | 'bulwark' | 'firedance' | 'lifeline' | 'stormcall';

/** 한 사람이 걸어 둔 것을 다른 사람이 쳐서 터뜨리는 것 */
export type LinkId = 'shadowed' | 'shatter' | 'wildfire' | 'spirited' | 'sharing' | 'piling';

export type MobSkillId =
  | 'kick' | 'gust'
  | 'leech' | 'venom' | 'gnaw'
  | 'wisp' | 'scratch' | 'charm' | 'liver' | 'sweep' | 'foxstorm' | 'callfox' | 'foxrain'
  | 'catchfire' | 'broomsweep' | 'merry' | 'stomp'
  | 'facesteal' | 'wail' | 'hairbind' | 'shadowclaw'
  | 'drag' | 'pinch' | 'latch'
  | 'lostblow' | 'loststep' | 'lostfire' | 'lostheal'
  | 'gore' | 'rush' | 'howl'
  | 'nail' | 'callrat' | 'ratblow' | 'ratstep' | 'ratfire' | 'ratheal'
  | 'club' | 'wrestle' | 'gold' | 'calldokbul'
  | 'rope' | 'deathwind' | 'callname'
  | 'waterbite' | 'coil' | 'tailswipe' | 'tidal' | 'dive' | 'surge' | 'neworb'
  | 'devour' | 'needles' | 'trample' | 'inferno'
  /** 땅속으로 숨는다. 여러 몹이 함께 쓴다 */
  | 'burrow'
  | HelpSkill
  | Dens[DenId]['skill'];
/** 길동무가 되었을 때만 쓰는 기술 */
export type HelpSkill =
  | 'acornflick' | 'honeyshare' | 'splashing' | 'leafshare' | 'shinyfind' | 'tumble' | 'hundredkicks' | 'darkram' | 'threadspray' | 'eggroll'
  | 'rootbroth' | 'snackfind' | 'tailtrain' | 'growcheer' | 'emberroll' | 'wakebell' | 'silkshare' | 'badnews' | 'riseandshine' | 'puddlebeat' | 'pickclean' | 'cuckoocall' | 'hotmeal' | 'ironbite' | 'lastspark'
  | 'barricade' | 'widengap' | 'nightmark' | 'wingscare' | 'packhowl' | 'summerchorus' | 'meadowtune' | 'sporepuff' | 'rashleaf' | 'sunshare' | 'fluffsneeze' | 'sipshare' | 'mudspray' | 'ladleshare' | 'watershare'
  | 'pennydrop' | 'icesplash' | 'sheepcount' | 'calmknock' | 'warding' | 'bushcover' | 'marchhorn' | 'foxlight' | 'darkblot' | 'wishfold' | 'giggle' | 'rewindtape' | 'rainrinse' | 'vshape' | 'wetgrip'
  | 'berryshare' | 'luckydice' | 'stickthrow' | 'doorgift' | 'eyesting'
  | 'copycheer' | 'stringtie' | 'naptime' | 'smudgewipe' | 'oilsplash' | 'goodlot' | 'luckshare'
  | 'sparkspin' | 'jerkyshare' | 'riceshare' | 'anklesnap' | 'headnudge' | 'handback' | 'bellcheer' | 'studytime' | 'wingfan' | 'ricepiece' | 'ropelower' | 'answerkey' | 'poundbeat' | 'moonpeck' | 'potbroth';

export type StanceId = 'normal' | 'assault' | 'guard' | 'first' | 'counter';

export type StatusId =
  | 'double' | 'hide' | 'curse' | 'stun' | 'poison' | 'vajra' | 'charm' | 'steady' | 'grit'
  /** 화상. 턴 끝마다 피해 */
  | 'burn'
  /** 느려짐. 맨 나중에 움직이고 피하지 못한다 */
  | 'frost'
  /** 적이 이 사람만 노린다 */
  | 'taunt'
  /** 연막. 잘 피한다 */
  | 'dodge'
  /** 준 피해의 일부를 체력으로 되찾는다 */
  | 'vamp'
  /** 독칼. 칼에 맞은 적에게 독이 묻는다 */
  | 'venom'
  /** 분신. 공격과 기술이 한 번 더 나간다 */
  | 'echo'
  /** 강신. 주는 피해가 는다 */
  | 'might'
  /** 겁. 주는 피해가 줄고 자세를 바꾸지 못한다 */
  | 'fear'
  /** 뒷줄에서 앞줄로 끌려 나왔다 */
  | 'dragged'
  /** 무기를 삼켜졌다 */
  | 'eaten'
  /** 철옹성. 받는 피해가 절반 */
  | 'ward'
  /** 자세가 무너졌다. 더 아프게 맞는다 */
  | 'broken'
  /** 성이 났다. 싸움이 끝날 때까지 더 세게 때린다 */
  | 'rage'
  /** 물속이나 땅속에 숨었다. 아무도 건드리지 못한다 */
  | 'under'
  /** 하늘에 떠 있다. 가까이서 치는 공격이 닿지 않는다 */
  | 'aloft'
  /** 산 채로 삼켜졌다. 움직이지 못하고, 적도 건드리지 못한다 */
  | 'gulped'
  /** 실에 감겼다. 실뭉치가 깨질 때까지 삼켜진 것과 같다 */
  | 'wrapped'
  /** 뻗었다. 형제가 서 있으면 다시 일어난다. 그동안에는 아무도 건드리지 못한다 */
  | 'sprawled'
  /** 과녁이 되었다. 호령한 사람이 없으면 적이 모두 이 사람을 노린다 */
  | 'marked'
  /** 달빛이 비춘다. 왕이 이 사람을 노리고, 이 사람도 왕을 또렷이 본다 */
  | 'moonlit'
  /** 갑옷에 금이 갔다. 겹겹이 쌓이고, 쌓인 수는 mem에 적는다 */
  | 'cracked'
  /** 눈에 재가 들어갔다. 기본 공격이 자주 빗나간다 */
  | 'sooty'
  /** 부고를 받았다. 턴이 다하면 크게 다친다 */
  | 'doomed'
  /** 빈대가 붙었다. 되찾는 체력이 준다 */
  | 'mites'
  /** 이마에 부적이 붙었다. 기술을 쓰지 못한다 */
  | 'sealed'
  /** 두 사람이 한 실에 묶였다. 다치는 것도 낫는 것도 나눈다 */
  | 'tied'
  | 'snagged'
  /** 돼지가 뽑아 준 점괘. 좋은 것은 더 아프게, 나쁜 것은 덜 아프게 때린다 */
  | 'blessed'
  | 'jinxed'
  /** 왕의 저주를 나눠 졌다. 겹겹이 쌓이고, 쌓인 수는 mem에 적는다 */
  | 'hexed'
  /** 왕에게 체력을 꾸었다. 꾼 만큼은 mem에 적는다 */
  | 'owing'
  /** 울음소리에 꾀였다. 이번 턴 안에 누가 붙잡지 않으면 끌려간다 */
  | 'beckoned'
  /** 물속에 눌렸다. 움직이지 못하고 누구의 손도 닿지 않는다 */
  | 'pinned'
  /** 물렸다. 문 것만 겨눌 수 있다. 문 것은 mem에 적는다 */
  | 'bitten'
  /** 졸리다. 쉬거나 막기만 하면 잠든다 */
  | 'drowsy'
  /** 어지럽다. 하나만 겨눈 공격이 아무 적에게나 간다 */
  | 'dizzy'
  /** 한기가 스몄다. 겹겹이 쌓여 다 차면 언다. 쌓인 수는 mem에 적는다 */
  | 'chilled'
  /** 비에 젖었다. 번개가 더 아프고 불이 덜 듣는다 */
  | 'wet'
  /** 배고프다. 굴각이 서 있는 동안 되찾는 체력이 준다 */
  | 'starved'
  /** 노리개가 풀렸다. 이올이 서 있는 동안 듣지 않는다 */
  | 'unstrung'
  /** 천우신조. 이 사람을 때린 적에게 벼락이 떨어진다. 벼락의 힘과 부적을 붙인 사람은 mem에 적는다 */
  | 'favor';

export type ItemId = 'meat' | 'wine' | 'ginseng' | 'talisman';

/** 승급하면 몸에 배는 재주. 앞줄이 첫째 갈래, 뒷줄이 둘째 갈래다 */
export type ArtId =
  | 'callus' | 'unyield' | 'quickfoot' | 'keeneye' | 'manaflow' | 'ember' | 'warmth' | 'care'
  | 'riposte' | 'laststand' | 'contagion' | 'vanish' | 'bloodink' | 'hail' | 'cower' | 'karma'
  | SpiritId;
/** 띠의 신이 나눠 주는 기운. 재주처럼 몸에 밴다 */
export type SpiritId = 'gustcall' | 'snakebite' | 'gallop' | 'fleece' | 'mimicry' | 'daybreak' | 'loyal' | 'bighand' | 'skipthree' | 'cudchew' | 'longeye' | 'offbeat';

/** 곁 이야기 */
export type TaleId = 'squirrel' | 'eve' | 'hoe' | 'shoes' | 'exam' | 'debt' | 'plea' | 'face' | 'lamp' | 'bow' | 'match' | 'names';
/** 곁 이야기에서 얻는 노리개 */
export type TaleCharmId =
  | 'acorntop' | 'winterstash' | 'lastcoin' | 'samecoins' | 'silkshoe' | 'newstraw' | 'paperflower' | 'inkstub' | 'laughmask' | 'crymask' | 'bowbell' | 'bentnail' | 'paintbrush';
/** 누구나 하나씩 다는 노리개. 사냥터의 주인과 왕이 주고, 곁 이야기를 마쳐도 얻는다 */
export type CharmId = 'tusk' | 'gat' | 'foxbead' | 'gamtu' | 'deathcoin' | 'pearl' | 'ironscale' | Dens[DenId]['charm'] | TaleCharmId;

export type Difficulty = 'story' | 'normal' | 'spicy';
export type WishKind = 'atk' | 'def' | 'exp';

export type Dir = 'up' | 'down' | 'left' | 'right';
export interface Pt {
  x: number;
  y: number;
}

export type Rarity = 0 | 1 | 2 | 3;
export type SlotId = 'weapon' | 'armor';

/** 재료를 모아 만든 장비에 깃든, 몹의 버릇 */
export type HabitId = 'sting' | 'steal' | 'halve' | 'slick' | 'mend' | 'husk';
/** 입고 있는 버릇과 그 세기 */
export type Habits = Partial<Record<HabitId, number>>;

export interface Gear {
  id: number;
  slot: SlotId;
  cls: ClassId;
  rarity: Rarity;
  name: string;
  atk: number;
  def: number;
  hp: number;
  mp: number;
  /** 준 피해의 몇 %를 체력으로 되돌리는지 */
  leech: number;
  /** 기술 위력 증가 % */
  power: number;
  /** 치명타 확률 증가 % */
  crit: number;
  price: number;
}

export interface Mastery {
  lv: number;
  /** 마지막으로 오른 뒤 쓴 횟수. 쌓일수록 오를 확률이 커진다 */
  tries: number;
}

export type Rank = 0 | 1 | 2;
/** 입은 옷. 승급을 따르고, 3은 결말 뒤에 한 번 더 승급한 사람의 것이다 */
export type Dress = Rank | 3;

export interface Hero {
  uid: string;
  cls: ClassId;
  name: string;
  level: number;
  exp: number;
  hp: number;
  mp: number;
  weapon: Gear | null;
  armor: Gear | null;
  charm: CharmId | null;
  /** 대장간에서 벼린 단계. 장비를 바꿔도 남는다 */
  forge: Record<SlotId, number>;
  /** 승급 단계 */
  rank: Rank;
  /** 전투에 들고 가는 기술. 네 개까지고, 결말 뒤에 한 번 더 승급하면 하나 는다 */
  slots: SkillId[];
  /** 기술을 직접 골라 끼웠는지. 그러면 권하는 기술로 바꾸지 않는다 */
  picked: boolean;
  mastery: Partial<Record<SkillId, Mastery>>;
}

export interface Bag extends Record<ItemId, number> {
  acorn: number;
}

export type FoePlan =
  | { kind: 'attack'; target?: string }
  | { kind: 'skill'; skill: MobSkillId; target?: string }
  | { kind: 'charge'; skill: MobSkillId; target?: string }
  | { kind: 'idle' }
  | { kind: 'flee' };

/** 적의 머리 위에 띄우는 예고 */
export interface Tell {
  text: string;
  tone: 'warn' | 'info';
  /** 노리는 사람 */
  target?: string;
}

export interface Unit {
  uid: string;
  side: 'ally' | 'enemy';
  name: string;
  cls?: ClassId;
  mob?: MobId;
  /** 보스의 변신 단계, 그림자두꺼비의 크기 */
  form: number;
  /** 둔갑한 모습. 서생원이 쓴다 */
  look: ClassId | null;
  level: number;
  exp: number;
  hp: number;
  maxHp: number;
  mp: number;
  maxMp: number;
  atk: number;
  def: number;
  spd: number;
  crit: number;
  leech: number;
  power: number;
  evade: number;
  /** 0 앞줄, 1 뒷줄 */
  row: 0 | 1;
  lane: number;
  stance: StanceId;
  /** 상태별 남은 턴 */
  status: Partial<Record<StatusId, number>>;
  /** 화상과 독이 턴마다 주는 피해. 걸 때 정해진다 */
  sting: Partial<Record<'burn' | 'poison', number>>;
  slots: SkillId[];
  cooldown: Partial<Record<SkillId, number>>;
  mastery: Partial<Record<SkillId, Mastery>>;
  arts: ArtId[];
  charm: CharmId | null;
  /** 호랑이굴에서 더 단 노리개 */
  strung?: CharmId[];
  /** 만든 장비에 깃든 버릇 */
  habits?: Habits;
  /** 한 전투에 한 번뿐인 것들을 썼는지 */
  spent: string[];
  counters: number;
  plan: FoePlan | null;
  tell: Tell | null;
  /** 기를 모으는 중인 기술 */
  charging: { skill: MobSkillId; target?: string } | null;
  /** 보스 규칙이 턴 사이에 기억하는 숫자 */
  mem: Record<string, number>;
  gone: boolean;
}

export type Command =
  | { kind: 'attack'; target: string }
  | { kind: 'skill'; skill: SkillId; target?: string }
  | { kind: 'combo'; combo: ComboId; mate: string; target?: string }
  | { kind: 'item'; item: ItemId; target: string }
  /** 싸우던 것에게 떡을 건넨다 */
  | { kind: 'feed'; target: string }
  | { kind: 'rest' }
  | { kind: 'flee' };

export interface Order {
  stance: StanceId;
  cmd: Command;
}

export type BattleResult = 'win' | 'lose' | 'flee';

/** 타격 하나. 누가 누구를 때렸는지다. bonus는 인과응보나 별똥별처럼, 이번 턴에 나서서 친 것이 아니라 덤으로 들어간 것이다 */
export interface Landed {
  by: string;
  to: string;
  bonus: boolean;
  /** 합격기에 함께 나선 짝의 몫인지. 명령은 고른 사람의 것 하나다 */
  mate?: boolean;
}

/** 다음 턴 끝에 떨어지는 별똥별처럼 늦게 오는 피해 */
export interface Pending {
  from: string;
  skill: SkillId;
  /** 이 턴이 끝날 때 떨어진다 */
  round: number;
  base: number;
}

/** 싸우는 도중에 읽힌 고친 내역. 거꾸로는 차례를, 맞바꿈은 맹공과 수비를, 상향은 기본 공격과 기술을, 조정은 직업을 바꾼다 */
export type NoteId = 'slow' | 'swap' | 'basic' | 'job';
/** 지금 통하는 고친 내역. 우리도 적도 따른다 */
export interface Law {
  id: NoteId;
  /** 오르고 내리는 배율 */
  up: number;
  down: number;
  /** 직업을 조정할 때, 오른 직업과 내린 직업 */
  gains?: ClassId;
  loses?: ClassId;
}

/** 데리고 온 길동무. stage는 정이 든 단계로, 1부터 센다 */
export interface Buddy {
  /** 횟수가 정해진 기술을 이번 싸움에서 쓴 수 */
  used?: number;
  mob: MobId;
  stage: number;
}

/** 한 사람이 실제로 나선 일 */
export interface Deed {
  uid: string;
  cmd: Command;
}

export interface Battle {
  rng: Rng;
  floor: FloorId;
  /** 몇 바퀴째인지. 0이 첫 바퀴 */
  loop: number;
  difficulty: Difficulty;
  boss: BossId | null;
  /** 싸움을 연 주인이나 왕. 왕이 둔갑하면 boss는 그 모습의 것으로 바뀌지만 이것은 그대로다 */
  self: BossId | null;
  ambush: boolean;
  round: number;
  units: Unit[];
  bag: Bag;
  /** 일행이 함께 쌓는 기세. 0~100 */
  momentum: number;
  pending: Pending[];
  /** 마지막 싸움에서 도와줄 돌아온 사람 수와 그들의 쪽지 번호 */
  helpers: number;
  friends: string[];
  /** 이무기가 용이 되었는지. 마지막 싸움에 비를 뿌리러 온다 */
  dragon: boolean;
  /** 거듭 싸운 주인이 지쳐 약해진 몫. 0이면 멀쩡하다 */
  tired: number;
  over: BattleResult | null;
  nextUid: number;
  coins: number;
  slain: MobId[];
  /** 지금까지 쓰러뜨린 적의 수. 얻을 것이 없는 적은 slain에 적지 않아도 여기에는 센다 */
  downs: number;
  /** 이번 턴에 들어간 타격을 차례대로 */
  landed: Landed[];
  /** 이번 턴에 우리가 움직이는 차례. 맨 앞이나 맨 뒤의 사람을 노리는 적이 본다 */
  line: string[];
  /** 이번 턴에 우리가 실제로 나선 일. 나선 차례대로다. 되받아치려고 기다린 것은 없고, 합격기는 고른 사람과 짝이 나란히 든다 */
  went: Deed[];
  /** 이번 턴에 방금 나선 일. 아직 아무도 나서지 않았으면 없다 */
  prior: Deed | null;
  /** 흉내 내는 사람 말고 우리가 마지막으로 쓴 속성. 턴이 바뀌어도 남는다 */
  hue: Elem | null;
  /** 돌탑에 빈 소원. 이 싸움에 힘을 보탠다 */
  wish: WishKind | null;
  growth: Record<string, Growth>;
  /** 싸움을 시작할 때 주머니에 있던 돈 */
  purse: number;
  /** 연습장에서 겨루는 중이면 적을 맞추는 값. 연습에서는 얻는 것이 없다 */
  yard: {
    /** 적을 이 레벨까지 올린다 */
    level: number;
    /** 적의 체력에 곱한다 */
    tough: number;
    /** 주인처럼 흡기공이 통하지 않고 기세가 빨리 찬다 */
    lordly?: boolean;
  } | null;
  /** 호랑이굴에서 이 층의 적이 서는 레벨과, 무리와 왕이 그 레벨의 바깥 적보다 센 배율. 굴 밖이면 null */
  deep: { level: number; might: Record<'pack' | 'boss', { hp: number; atk: number }> } | null;
  /** 싸우는 도중에 바뀐 세상의 규칙 */
  law: Law | null;
  /** 몇 턴마다 뛰어들어 거드는 길동무. 겨눠지지도 다치지도 않아 units에는 넣지 않는다 */
  buddy: Buddy | null;
  /** 떡을 건네 길동무로 데려올 수 있는 싸움인지 */
  feeds: boolean;
  /** 이 싸움에서 떡을 받아먹고 따라나선 것 */
  tamed: MobId[];
}

/** 레벨과 함께 능력치를 정하는 것. 전투 중 레벨이 오를 때 다시 셈하는 데 쓴다 */
export type Growth = Pick<Hero, 'cls' | 'weapon' | 'armor' | 'forge' | 'charm' | 'mastery'>;

export type Tone = 'plain' | 'good' | 'bad' | 'gold' | 'chat' | 'server';

/** 피해가 크거나 작게 들어간 까닭. weak 약점을 찔렀다, broken 무너진 틈을 때렸다, guard 수비에 막혔다, dull 잘 듣지 않는다, shell 껍데기에 막혔다, cover 부하가 가렸다, lit 등불이 비춰 버텼다, rival 맞수로 겨룬다, late 아직 들어가지 않았다 */
export type Edge = 'weak' | 'broken' | 'guard' | 'dull' | 'shell' | 'cover' | 'lit' | 'rival' | 'late';

/** 덧씌운 껍데기. 실로 감싼 것과 부품을 붙인 것 */
export type Wrap = 'silk' | 'scrap';

export type BattleEvent =
  | { t: 'act'; uid: string }
  | { t: 'melee'; uid: string; target: string; counter?: boolean; behind?: boolean }
  | { t: 'skill'; uid: string; skill: SkillId; targets: string[]; lv: number; echo?: boolean }
  | { t: 'combo'; uids: [string, string]; combo: ComboId; targets: string[] }
  /** 연계가 터졌다. by는 터뜨린 사람, uid는 맞은 적이나 힘을 받은 사람 */
  | { t: 'link'; link: LinkId; by: string; uid: string }
  | { t: 'mobskill'; uid: string; skill: MobSkillId; targets: string[]; note?: 'win' | 'lose' | 'stuck' | 'held' }
  | { t: 'damage'; uid: string; amount: number; hp: number; crit?: boolean; kind: 'hit' | 'skill' | 'poison' | 'burn' | 'cost'; edge?: Edge }
  /** from은 체력을 빼앗긴 쪽, by는 움직이지 않고도 고쳐 준 사람 */
  | { t: 'heal'; uid: string; amount: number; hp: number; from?: string; by?: string }
  /** from은 두드려 마력을 얻은 적 */
  | { t: 'mp'; uid: string; mp: number; gain: number; from?: string }
  | { t: 'momentum'; value: number }
  /** read는 수를 읽고 흘려 낸 것이고, lit은 등불이 비춰 버틴 것이고, thick은 등딱지에 튕긴 것이다 */
  | { t: 'block'; uid: string; read?: true; lit?: true; thick?: true }
  | { t: 'miss'; uid: string }
  /** n은 겹겹이 쌓이는 상태의 겹 */
  | { t: 'status'; uid: string; status: StatusId; on: boolean; n?: number }
  /** 부적이 붙은 사람을 때린 적에게 벼락이 떨어진다. 이어서 다친다. by는 부적을 붙인 사람 */
  | { t: 'smite'; uid: string; by: string }
  /** 걸려 있던 것이 때가 되어 터진다. 이어서 다친다 */
  | { t: 'due'; uid: string; status: StatusId }
  | { t: 'row'; uid: string; row: 0 | 1; lane: number }
  | { t: 'down'; uid: string }
  /** 쓰러지며 터졌다 */
  | { t: 'burst'; uid: string }
  | { t: 'revive'; uid: string; hp: number }
  /** fades는 달아나지 않고 그 자리에서 사라지는 것이다 */
  | { t: 'leave'; uid: string; fades?: true }
  /** 알이나 애벌레가 다른 것이 되었다 */
  | { t: 'become'; uid: string; unit: Unit }
  /** 껍데기가 막아 줄 남은 수. wrap은 제 것이 아니라 덧씌운 것이다 */
  | { t: 'shell'; uid: string; left: number; wrap?: Wrap }
  | { t: 'mastery'; uid: string; skill: SkillId; lv: number }
  | { t: 'level'; uid: string; level: number; hp: number; maxHp: number; mp: number; maxMp: number }
  | { t: 'exp'; uid: string; exp: number; gain: number }
  | { t: 'learn'; uid: string; skill: SkillId }
  | { t: 'charge'; uid: string; skill: MobSkillId; target?: string }
  | { t: 'interrupt'; uid: string }
  /** hit은 맞은 자리에서 바뀐 것이라, 여럿을 때린 기술의 남은 타격과 함께 보여 준다 */
  | { t: 'form'; uid: string; form: number; hit?: true }
  | { t: 'look'; uid: string; look: ClassId | null }
  | { t: 'named'; uid: string; count: number }
  /** 마지막 싸움. 뒤에 선 사람의 외침, 서기가 갈라 놓은 쇠껍질만큼(0~1), 와 준 이들이 거드는 일 */
  | { t: 'cheer'; name: string; text: string }
  | { t: 'mend'; share: number }
  | { t: 'aid'; kind: 'arrows' | 'all' | 'rain' | 'rise' }
  /** 왕의 규칙이 세는 것이 바뀌었다. 칼끝의 흔들림, 걸음, 흥, 불길 */
  | { t: 'gauge'; uid: string; now: number; up: boolean }
  /** 노래하는 왕이 이번 턴의 박자를 쳤다 */
  | { t: 'beat'; uid: string; nth: number }
  /** 앞의 것에 걸려 넘어졌다 */
  | { t: 'trip'; uid: string }
  /** 타고난 버릇이 저절로 벌어졌다 */
  | { t: 'quirk'; uid: string; trait: TraitId }
  /** 몸에 밴 재주나 기운이 이번 턴에 듣기 시작했다 */
  | { t: 'art'; uid: string; art: ArtId }
  | { t: 'habit'; uid: string; habit: HabitId }
  /** 같은 것들이 체력을 고르게 나눴다 */
  | { t: 'even'; shares: { uid: string; hp: number }[] }
  /** 최대 체력이 바뀌었다. 불가살이의 쇠껍질을 벗길 때 쓴다 */
  | { t: 'maxhp'; uid: string; hp: number; maxHp: number }
  | { t: 'join'; unit: Unit }
  | { t: 'item'; uid: string; item: ItemId; target: string }
  /** 떡을 건넸다. joins면 따라나선 것이고, 아니면 먹기만 한 것이다 */
  | { t: 'feed'; uid: string; target: string; joins: boolean }
  /** 길동무가 뛰어들었다. 거들고 나면 떠난다(leave) */
  | { t: 'buddy'; unit: Unit }
  | { t: 'say'; uid: string; text: string }
  /** 싸움 도중에 끼어드는 이야기 장면 */
  | { t: 'scene'; id: string }
  | { t: 'log'; text: string; tone: Tone }
  | { t: 'over'; result: BattleResult };
