import { RULES } from '../utils/status'

// 판단 기준 안내 ( 발표 때 "어떻게 판단하나요?" 질문 대비 )
export default function RuleCard() {
  return (
    <section className="card rules">
      <h2>판단 기준</h2>
      <p className="muted small">
        ① 파인튜닝한 YOLO가 <b>담배</b>를 찾고 ② 사전학습 Pose 모델이 <b>코·눈·귀</b>를 찾아요.
        관절에는 입이 없어서, <b>코를 중심으로 입·턱까지 덮는 정사각형</b>을 얼굴 영역으로 만들어요.
        크기는 보이는 얼굴 점 사이 가장 먼 거리(머리 크기)를 기준으로 해서 <b>옆모습에서도</b> 같은 규칙이 적용돼요.
      </p>
      <ol>
        {RULES.map((r) => (
          <li key={r.result}>
            <span className={`tag ${r.tone}`}>{r.result}</span>
            <span>{r.text}</span>
          </li>
        ))}
      </ol>
    </section>
  )
}
