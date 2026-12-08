/**
 * FastAPI 없이 화면을 만들기 위한 가짜 응답 ( .env 의 VITE_USE_MOCK=true 일 때만 사용 )
 * 사진을 올릴 때마다 흡연 중 --> 담배 감지 --> 정상 순서로 바뀜
 */
const SCENARIOS = ['smoking', 'cigarette', 'normal']
const MESSAGES = {
  smoking: '🚭 흡연 중입니다. 이곳은 금연구역입니다. 흡연을 즉시 중단해 주세요.',
  cigarette: 'ℹ️ 담배가 감지되었지만 흡연 중인 사람은 없습니다.',
  normal: '✅ 흡연이 감지되지 않았습니다.',
}
let turn = 0

// 사진의 실제 가로·세로 크기 읽기
const imageSize = (file) =>
  new Promise((resolve) => {
    const img = new Image()
    img.onload = () => resolve({ width: img.naturalWidth, height: img.naturalHeight })
    img.onerror = () => resolve(null)
    img.src = URL.createObjectURL(file)
  })

export async function predict(file) {
  const size = await imageSize(file)
  if (!size) throw new Error('이미지 파일(jpg, png)만 업로드할 수 있어요.')
  await new Promise((r) => setTimeout(r, 900))   // 서버 추론 시간 흉내

  const { width: W, height: H } = size
  const status = SCENARIOS[turn++ % SCENARIOS.length]
  // 사진 가운데에 사람 1명 , 머리 크기 = 귀 ~ 귀
  const nose = [W * 0.5, H * 0.28]
  const head = W * 0.12
  const person = {
    box: [W * 0.3, H * 0.12, W * 0.7, H * 0.98],
    conf: 91.4,
    face_box: [nose[0] - head, nose[1] - head * 0.5, nose[0] + head, nose[1] + head * 1.5],
    points: {
      nose,
      left_eye: [W * 0.53, H * 0.25], right_eye: [W * 0.47, H * 0.25],
      left_ear: [W * 0.56, H * 0.26], right_ear: [W * 0.44, H * 0.26],
    },
  }
  const cig = (cx, cy, conf, near) => ({
    box: [cx - W * 0.035, cy - H * 0.012, cx + W * 0.035, cy + H * 0.012], conf, near,
  })
  const cigarettes = {
    smoking: [cig(W * 0.53, H * 0.33, 84.2, 'face')],
    cigarette: [cig(W * 0.12, H * 0.85, 63.5, null)],
    normal: [],
  }[status]

  const result = { status, message: MESSAGES[status], width: W, height: H, cigarettes, people: [person] }

  // 서버가 하는 일 흉내 : 사진 + 결과를 등록 기록 맨 앞에 저장
  const now = new Date()
  const pad = (n) => String(n).padStart(2, '0')
  records.unshift({
    image: URL.createObjectURL(file),
    time: `${pad(now.getMonth() + 1)}-${pad(now.getDate())} ${pad(now.getHours())}:${pad(now.getMinutes())}`,
    people: result.people.length,
    status,
    conf: cigarettes.length ? Math.max(...cigarettes.map((c) => c.conf)) : null,
    cigarettes: cigarettes.length,
  })
  return result
}

// 가짜 등록 기록 ( 새로고침하면 사라짐 , 실제 서버는 파일로 저장 )
const records = []
export async function getRecords() {
  return records.slice(0, 20)
}
