import axios from 'axios'
import * as mock from './mock'

export const USE_MOCK = import.meta.env.VITE_USE_MOCK === 'true'

// vite.config.js 의 proxy 가 /api 요청을 http://127.0.0.1:8000 ( FastAPI ) 으로 넘겨줌
const api = axios.create({ baseURL: '/api', timeout: 30000 })

/**
 * 흡연 감지 요청
 * @param file  사용자가 고른 사진 파일
 * @returns     { status, message, width, height, cigarettes: [...], people: [...] }  ( API_SPEC.md 참고 )
 */
export async function predict(file) {
  if (USE_MOCK) return mock.predict(file)

  const formData = new FormData()        // 파일은 JSON 이 아니라 FormData 로 보냄
  formData.append('file', file)          // 'file' = FastAPI 함수의 매개변수 이름 ( file: UploadFile )
  try {
    const { data } = await api.post("/onnx", formData)   // Controller.py 의 @router.post("/onnx") ( prefix /api )
    if (data.error) throw new Error(data.error)
    return data
  } catch (err) {
    if (err.response) throw new Error(`서버 오류가 발생했어요. (${err.response.status})`)
    if (err.request) throw new Error('서버와 통신하지 못했어요. FastAPI 서버가 켜져 있는지 확인하세요.')
    throw err
  }
}

/**
 * 등록 기록 ( 모든 접속자가 같은 기록을 봄 , 올린 사람은 익명 )
 * @returns [ { image, time, people, status, conf, cigarettes }, ... ]  최신순
 */
export async function getRecords() {
  if (USE_MOCK) return mock.getRecords()
  const { data } = await api.get('/records')
  return data
}
