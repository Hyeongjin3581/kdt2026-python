import { useRef, useState } from 'react'

// 사진 선택 : 클릭 또는 끌어다 놓기 ( compact = 사진을 고른 뒤 보이는 작은 "다른 사진" 버튼 )
export default function UploadZone({ onSelect, compact = false }) {
  const inputRef = useRef(null)
  const [dragging, setDragging] = useState(false)

  const pick = (files) => {
    const f = files && files[0]
    if (f) onSelect(f)
  }

  const input = (
    <input ref={inputRef} type="file" accept="image/*" hidden
           onChange={(e) => { pick(e.target.files); e.target.value = '' }} />
  )

  if (compact) {
    return (
      <>
        <button className="secondary" onClick={() => inputRef.current.click()}>다른 사진</button>
        {input}
      </>
    )
  }

  return (
    <div
      className={`dropzone ${dragging ? 'dragging' : ''}`}
      onClick={() => inputRef.current.click()}
      onDragOver={(e) => { e.preventDefault(); setDragging(true) }}
      onDragLeave={() => setDragging(false)}
      onDrop={(e) => { e.preventDefault(); setDragging(false); pick(e.dataTransfer.files) }}
    >
      <div className="dropzone-icon">📷</div>
      <p className="dropzone-title">사진을 끌어다 놓거나 클릭해서 선택하세요</p>
      <p className="dropzone-sub">JPG · PNG · 사람 얼굴과 손이 보이는 사진일수록 정확해요</p>
      {input}
    </div>
  )
}
