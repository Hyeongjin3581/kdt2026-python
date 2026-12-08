import { STATUS } from '../utils/status'

// 경고 문구 카드
export default function StatusCard({ result, loading }) {
  if (loading) {
    return (
      <section className="status-card idle">
        <p className="status-title">분석 중...</p>
        <p className="status-message">YOLO 두 모델로 담배와 얼굴 관절을 찾고 있어요.</p>
      </section>
    )
  }
  if (!result) {
    return (
      <section className="status-card idle">
        <p className="status-title">대기 중</p>
        <p className="status-message">사진을 선택하고 <b>흡연 여부 확인</b>을 눌러 주세요.</p>
      </section>
    )
  }
  const s = STATUS[result.status] || STATUS.normal
  return (
    <section className={`status-card ${s.tone}`} key={result.status + result.width}>
      <div className="status-head">
        <span className="status-icon">{s.icon}</span>
        <div>
          <p className="status-title">{s.title}</p>
          <p className="status-desc">{s.desc}</p>
        </div>
      </div>
      <p className="status-message">{result.message}</p>
    </section>
  )
}
