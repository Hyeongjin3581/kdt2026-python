import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// 개발 중( npm run dev , 5173 ) 요청을 FastAPI( 8000 ) 로 넘겨줌 --> CORS 설정 불필요
//   /api/onnx      --> http://127.0.0.1:8000/api/onnx      ( Controller.py 의 router prefix="/api" )
//   /api/records   --> http://127.0.0.1:8000/api/records
//   /uploads/...   --> http://127.0.0.1:8000/uploads/...   ( 등록 기록 사진 , AppStart.py 의 app.mount )
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/api': 'http://127.0.0.1:8000',
      '/uploads': 'http://127.0.0.1:8000',
    },
    // cloudflared tunnel --url http://localhost:5173 로 공유할 때 trycloudflare 주소 접속 허용
    allowedHosts: ['.trycloudflare.com'],
  },
})
