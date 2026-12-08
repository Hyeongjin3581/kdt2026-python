import { NEAR_TEXT } from '../utils/status'

// 어디서 막혔는지 알려주는 진단 ( 담배 탐지 문제 / 얼굴 관절 문제 / 겹침 기준 문제 )
function diagnose(result) {
  const cands = result.candidates || []
  const faces = result.people.filter((p) => p.face_box).length
  if (result.cigarettes.length === 0 && cands.length === 0)
    return { tone: 'none', text: '담배 모델이 담배를 전혀 찾지 못했어요. → 담배 탐지 문제 (학습 데이터와 다른 사진이거나 담배가 너무 작음)' }
  if (result.cigarettes.length === 0)
    return { tone: 'warn', text: `담배 후보는 있지만 확률이 기준(${result.cig_conf ?? 40}%)보다 낮아요. → 담배 탐지 문제 (기준을 낮추거나 학습을 더 하면 해결)` }
  if (result.people.length === 0)
    return { tone: 'warn', text: '담배는 찾았지만 사람을 찾지 못했어요. → 관절 탐지 문제' }
  if (faces === 0)
    return { tone: 'warn', text: '담배와 사람은 찾았지만 코를 못 찾아 얼굴 박스가 없어요. → 관절 탐지 문제 (뒤돌아 있거나 얼굴이 가려짐)' }
  if (result.status !== 'smoking')
    return { tone: 'warn', text: '담배와 얼굴 박스는 모두 있지만 서로 겹치지 않아요. → 얼굴 박스 크기 문제 (FACE_SIDE · FACE_DOWN 조정)' }
  return { tone: 'ok', text: '담배 박스가 얼굴 박스와 겹쳐서 흡연 중으로 판단했어요.' }
}

// 상세 결과 + 진단 + 표시 설정
export default function DetailCard({ result, layers, setLayers }) {
  const toggle = (key) => setLayers((prev) => ({ ...prev, [key]: !prev[key] }))
  const cands = result.candidates || []
  const faces = result.people.filter((p) => p.face_box).length
  const d = diagnose(result)

  return (
    <section className="card detail">
      <h2>탐지 결과</h2>
      <div className="stats three">
        <div className="stat"><b>{result.cigarettes.length}</b><span>담배 (기준 {result.cig_conf ?? 40}%↑)</span></div>
        <div className="stat"><b>{cands.length}</b><span>낮은 후보</span></div>
        <div className="stat"><b>{faces}/{result.people.length}</b><span>얼굴 박스/사람</span></div>
      </div>

      <p className={`diagnose ${d.tone}`}>{d.text}</p>
      {(result.zooms || []).length > 0 && (
        <p className="muted small zoom-note">🔍 = 얼굴 주변 {result.zooms.length}곳을 확대해서 다시 찾은 담배예요.</p>
      )}

      {(result.cigarettes.length > 0 || cands.length > 0) && (
        <ul className="cig-list">
          {result.cigarettes.map((c, i) => (
            <li key={`c${i}`}>
              <i className={`sw ${c.near || 'none'}`} />
              <span>담배 {i + 1}{c.zoom ? ' 🔍' : ''}</span>
              <span className="muted">확률 {c.conf}%</span>
              <span className={`tag ${c.near || 'none'}`}>{NEAR_TEXT[c.near] || '얼굴 영역 밖'}</span>
            </li>
          ))}
          {cands.map((c, i) => (
            <li key={`k${i}`}>
              <i className="sw cand" />
              <span>후보 {i + 1}{c.zoom ? ' 🔍' : ''}</span>
              <span className="muted">확률 {c.conf}%</span>
              <span className="tag cand">기준 미달</span>
            </li>
          ))}
        </ul>
      )}

      <div className="toggles">
        <label><input type="checkbox" checked={layers.face} onChange={() => toggle('face')} /> 얼굴 · 확대 영역</label>
        <label><input type="checkbox" checked={layers.cand} onChange={() => toggle('cand')} /> 낮은 후보</label>
        <label><input type="checkbox" checked={layers.points} onChange={() => toggle('points')} /> 얼굴 점</label>
        <label><input type="checkbox" checked={layers.person} onChange={() => toggle('person')} /> 사람 박스</label>
      </div>
    </section>
  )
}
