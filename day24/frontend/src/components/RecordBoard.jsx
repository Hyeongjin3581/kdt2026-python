import { STATUS } from '../utils/status'

// 등록 기록 : 서버(/api/records)에 저장된 최신 20개 , 올린 사람은 익명
export default function RecordBoard({ records, error }) {
  const smokingCount = records.filter((r) => r.status === 'smoking').length

  return (
    <section className="records">
      <div className="records-head">
        <h2>등록 기록</h2>
        {records.length > 0 && (
          <span className="muted small-inline">전체 {records.length}건 · 흡연 {smokingCount}건</span>
        )}
      </div>

      {error && <p className="muted">{error}</p>}
      {!error && records.length === 0 && <p className="muted">아직 등록된 사진이 없어요. 첫 사진을 확인해 보세요.</p>}

      <div className="record-list">
        {records.map((r, i) => {
          const s = STATUS[r.status] || STATUS.normal
          const isSmoking = r.status === 'smoking'
          return (
            <article key={`${r.image}-${i}`} className={`record ${s.tone}`}>
              <div className="record-img">
                <img src={r.image} alt="" loading="lazy" />
                <span className={`tag ${s.tone}`}>{s.icon} {s.title}</span>
              </div>
              <div className="record-info">
                <p className="record-meta"><b>익명</b> · {r.time}</p>
                <dl>
                  <div><dt>감지된 사람</dt><dd>{r.people}명</dd></div>
                  <div>
                    <dt>{isSmoking ? '흡연 확률' : '담배 확률'}</dt>
                    <dd className={isSmoking ? 'strong' : ''}>{r.conf != null ? `${r.conf}%` : '-'}</dd>
                  </div>
                </dl>
              </div>
            </article>
          )
        })}
      </div>
    </section>
  )
}
