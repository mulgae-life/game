import place from './server.json';

/** 계정과 저장을 맡는 서버의 주소. 비어 있으면 계정에 관한 것이 화면에 하나도 나오지 않는다. 만들 때는 VITE_SERVER로 바꾼다 */
export const SERVER: string = import.meta.env.VITE_SERVER ?? place.url;
