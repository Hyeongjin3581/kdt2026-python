import { useEffect, useState } from 'react'
import { predict, getRecords, USE_MOCK } from './api/client'
import UploadZone from './components/UploadZone'
import ResultImage from './components/ResultImage'
import StatusCard from './components/StatusCard'
import DetailCard from './components/DetailCard'
import RuleCard from './components/RuleCard'
import RecordBoard from './components/RecordBoard'

export default function App() {
  const [file, setFile] = useState(null)          // 선택한 사진 파일
  const [preview, setPreview] = useState('')      // 미리보기 주소
  const [result, setResult] = useState(null)      // 서버 응답
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [layers, setLayers] = useState({ face: true, cand: true, points: true, person: true })  // 얼굴 박스 · 낮은 후보 · 얼굴 점 · 사람 박스 표시 여부
  const [records, setRecords] = useState([])      // 등록 기록 ( 서버에 저장 , 모든 접속자가 같이 봄 )
  const [recordError, setRecordError] = useState('')

  // 등록 기록 불러오기
  const loadRecords = async () => {
    try {
      setRecords(await getRecords())
      setRecordError('')
    } catch (err) {
      setRecordError('등록 기록을 불러오지 못했어요.')
    }
  }
  useEffect(() => { loadRecords() }, [])   // 첫 화면에서 1번

  // 1) 사진 선택
  const onSelect = (f) => {
    setFile(f)
    setPreview(URL.createObjectURL(f))
    setResult(null)
    setError('')
  }

  // 2) 흡연 여부 확인 --> 서버가 사진 + 결과를 등록 기록에 저장 --> 기록 새로고침
  const onCheck = async () => {
    setLoading(true)
    setError('')
    try {
      setResult(await predict(file))
      loadRecords()
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="page">
      <header className="header">
        <div>
          <p className="eyebrow">YOLO 담배 탐지 × Pose 관절 결합</p>
          <h1>금연구역 흡연 감지</h1>
          <p className="desc">관절탐지로 찾은 얼굴(코·눈·귀) 영역 안에 담배가 들어오면 흡연으로 판단해요.</p>
        </div>
        {USE_MOCK && <span className="mock-badge" title=".env 의 VITE_USE_MOCK=false 로 바꾸면 실제 서버를 사용해요">MOCK 모드</span>}
      </header>

      <main className="layout">
        {/* 왼쪽 : 사진 */}
        <section className="card image-card">
          {preview ? (
            <ResultImage src={preview} result={result} loading={loading} layers={layers} />
          ) : (
            <UploadZone onSelect={onSelect} />
          )}
          <div className="actions">
            {preview && <UploadZone onSelect={onSelect} compact />}
            <button className="primary" onClick={onCheck} disabled={!file || loading}>
              {loading ? '분석 중...' : '흡연 여부 확인'}
            </button>
          </div>
          <p className="notice">확인한 사진은 결과와 함께 아래 <b>등록 기록</b>에 익명으로 남아요.</p>
          {error && <p className="error">{error}</p>}
        </section>

        {/* 오른쪽 : 결과 */}
        <aside className="side">
          <StatusCard result={result} loading={loading} />
          {result && <DetailCard result={result} layers={layers} setLayers={setLayers} />}
          <RuleCard />
        </aside>
      </main>

      <RecordBoard records={records} error={recordError} />
    </div>
  )
}
