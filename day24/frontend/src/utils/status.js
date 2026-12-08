// 판단 결과별 화면 표시 ( FastAPI 의 status 값과 같아야 함 )
export const STATUS = {
  smoking:   { title: '흡연 중',   icon: '🚭', tone: 'danger', desc: '담배가 얼굴 영역 안에 있어요' },
  cigarette: { title: '담배 감지', icon: 'ℹ️', tone: 'info',   desc: '얼굴 영역 밖에 담배만 있어요' },
  normal:    { title: '정상',      icon: '✅', tone: 'ok',     desc: '담배가 보이지 않아요' },
}

export const NEAR_TEXT = { face: '얼굴 영역 안' }
export const POINT_TEXT = { nose: '코', left_eye: '왼눈', right_eye: '오른눈', left_ear: '왼귀', right_ear: '오른귀' }

// 판단 기준 안내 ( FastAPI 의 FACE_SIDE / FACE_UP / FACE_DOWN 숫자와 맞추기 )
export const RULES = [
  { tone: 'danger', text: '담배 박스가 얼굴 박스와 겹침', result: '흡연 중' },
  { tone: 'info',   text: '담배는 있지만 얼굴 박스 밖', result: '담배 감지' },
  { tone: 'ok',     text: '담배 없음', result: '정상' },
]
