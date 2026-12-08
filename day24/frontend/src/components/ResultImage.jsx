import { POINT_TEXT } from '../utils/status'

// 사진 위에 박스 · 얼굴 점 그리기
// 서버 좌표는 원본 사진 픽셀 기준 --> width / height 로 나눠 % 로 바꾸면 화면 크기와 상관없이 맞음
export default function ResultImage({ src, result, loading, layers }) {
  const pct = (v, total) => `${(v / total) * 100}%`
  const boxStyle = (box) => ({
    left: pct(box[0], result.width),
    top: pct(box[1], result.height),
    width: pct(box[2] - box[0], result.width),
    height: pct(box[3] - box[1], result.height),
  })

  return (
    <div className="result-image">
      {/* frame = 사진 크기와 똑같은 틀 ( 박스 % 위치가 사진 기준이 되도록 ) */}
      <div className="frame">
        <img src={src} alt="확인할 사진" />

        {result && layers.person && result.people.map((p, i) => (
          <div key={`p${i}`} className="box person" style={boxStyle(p.box)}>
            <span>사람 {p.conf}%</span>
          </div>
        ))}

        {/* 확대 탐지 영역 : 이 부분만 원본 해상도로 잘라 담배를 다시 찾음 */}
        {result && layers.face && (result.zooms || []).map((z, i) => (
          <div key={`z${i}`} className="box zoom" style={boxStyle(z)}>
            <span>확대 탐지 영역</span>
          </div>
        ))}

        {/* 얼굴 박스 : 이 안으로 담배 박스가 들어오면 흡연 중 */}
        {result && layers.face && result.people.map((p, i) => p.face_box && (
          <div key={`f${i}`} className="box facebox" style={boxStyle(p.face_box)}>
            <span>얼굴 영역</span>
          </div>
        ))}

        {result && layers.points && result.people.map((p, i) =>
          Object.entries(p.points).map(([name, pt]) => pt && (
            <div key={`${i}-${name}`} className={`point ${name === 'nose' ? 'nose' : 'face-pt'}`}
                 style={{ left: pct(pt[0], result.width), top: pct(pt[1], result.height) }}
                 title={POINT_TEXT[name]} />
          ))
        )}

        {/* [확인용] 신뢰도가 기준보다 낮아 담배로 인정하지 않은 후보 */}
        {result && layers.cand && (result.candidates || []).map((c, i) => (
          <div key={`k${i}`} className="box cand" style={boxStyle(c.box)}>
            <span>후보 {c.conf}%</span>
          </div>
        ))}

        {result && result.cigarettes.map((c, i) => (
          <div key={`c${i}`} className={`box cig ${c.near || 'none'}`} style={boxStyle(c.box)}>
            <span>{c.zoom ? '🔍 ' : ''}담배 {c.conf}%</span>
          </div>
        ))}

        {loading && (
          <div className="scanning">
            <div className="scan-line" />
            <p>담배와 얼굴을 찾는 중...</p>
          </div>
        )}
      </div>
    </div>
  )
}
