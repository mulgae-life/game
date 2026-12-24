import type { ClassId } from '../core/types';

/** 동료들은 옛 온라인 게임에서 만난 이용자처럼 말한다 */
export const JOIN_LINES: Record<ClassId, string[]> = {
  warrior: ['같이 돌 사람 구함! 앞은 내가 설게', '몹은 내가 모을 테니 뒤만 봐줘'],
  rogue: ['혼자 돌기 심심했는데 껴도 됨?', '뒷줄은 나한테 맡겨. 금방 끊어 줄게'],
  mage: ['마력 꽉 채워 왔어. 태울 거 어디 있어?', '비켜 봐, 불 나간다!'],
  taoist: ['격수님, 회복 필요하시죠?', '한 분만 더 모시고 가려던 참이었어요'],
};

export const HURT_LINES: Record<ClassId, string[]> = {
  warrior: ['회복 좀! 회복!', '아야야 이거 아픈데'],
  rogue: ['잠깐, 나 스치면 간다', '이쪽도 좀 봐줘'],
  mage: ['종이 몸이라 살살 좀…', '누가 앞 좀 막아 줘!'],
  taoist: ['저 누우면 다 같이 눕습니다', '도사 살려!'],
};

export const WIN_LINES: Record<ClassId, string[]> = {
  warrior: ['가볍네', '다음!'],
  rogue: ['주울 거 없나', '깔끔하게 끝'],
  mage: ['바싹 익었네', '마력 채우고 가자'],
  taoist: ['다친 분 없으시죠?', '수고하셨습니다'],
};

export const HEAL_THANKS = ['오 살았다', '고마워!', '역시 도사님'];
