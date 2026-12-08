# React ↔ FastAPI 응답 형식

React 화면은 아래 형식으로 응답이 오면 그대로 표시해요. FastAPI를 만들 때 **키 이름과 값 종류**만 맞춰 주세요.

## 요청
| 항목 | 값 |
|---|---|
| 주소 | `POST /api/onnx` → FastAPI `Controller.py`: `router = APIRouter(prefix="/api")` + `@router.post("/onnx")` |
| 형식 | `multipart/form-data` |
| 필드 | `file` (사진 파일) → FastAPI: `async def onnx( file: UploadFile )` (교재와 같음) |

## 성공 응답
```json
{
  "status": "smoking",
  "message": "🚭 흡연 중입니다. 이곳은 금연구역입니다. 흡연을 즉시 중단해 주세요.",
  "width": 800,
  "height": 1000,
  "cigarettes": [
    { "box": [372.0, 318.0, 428.0, 342.0], "conf": 84.2, "near": "face" }
  ],
  "people": [
    {
      "box": [240.0, 120.0, 560.0, 980.0],
      "conf": 91.4,
      "face_box": [304.0, 232.0, 496.0, 424.0],
      "points": {
        "nose": [400.0, 280.0],
        "left_eye": [424.0, 250.0], "right_eye": [376.0, 250.0],
        "left_ear": [448.0, 260.0], "right_ear": null
      }
    }
  ]
}
```

| 키 | 값 | 설명 |
|---|---|---|
| `status` | `"smoking"` / `"cigarette"` / `"normal"` | 흡연 중 / 담배 감지 / 정상 → 화면 색과 제목이 바뀜 |
| `message` | 문자열 | 경고 문구 (그대로 화면에 표시) |
| `width`, `height` | 숫자 | **원본 사진** 가로·세로 픽셀 |
| `cigarettes[].box` | `[x1, y1, x2, y2]` | 담배 박스, **원본 사진 픽셀 좌표** |
| `cigarettes[].conf` | 숫자 (0~100) | 확률(%) |
| `cigarettes[].near` | `"face"` / `null` | 얼굴 박스와 겹침 🔴 / 안 겹침 🔵 |
| `people[].box` | `[x1, y1, x2, y2]` | 사람 박스, 원본 사진 픽셀 좌표 |
| `people[].conf` | 숫자 (0~100) | 확률(%) |
| `people[].face_box` | `[x1, y1, x2, y2]` 또는 `null` | 코 중심 정사각형 얼굴 박스 (코를 못 찾으면 `null`) |
| `people[].points` | `{ 이름: [x, y] 또는 null }` | 얼굴 점 `nose`, `left_eye`, `right_eye`, `left_ear`, `right_ear` (못 찾으면 `null`) |

### 얼굴 박스 만드는 법 (흡연 판단 기준)
```
머리 크기 = 보이는 얼굴 점(코·눈·귀, 신뢰도 0.5 이상) 중 가장 먼 두 점의 거리
얼굴 박스 = [ 코x - 머리×1.0 , 코y - 머리×0.5 , 코x + 머리×1.0 , 코y + 머리×1.5 ]
담배 박스와 얼굴 박스가 겹치면 → smoking
```
- 관절에 입이 없어서 코 아래(×1.5)를 더 넓게 잡아 입·턱을 포함해요.
- 정면은 귀~귀, 옆모습은 코~보이는 귀가 머리 크기가 돼서 **고개를 돌려도 같은 규칙**이 적용돼요.

### 좌표 주의
교재처럼 `ImageOps.pad`(Letterbox)로 640×640을 만들면 ONNX 출력 좌표도 **회색 여백이 포함된 640 기준**이에요. 여백을 빼고 비율을 되돌려서 보내 주세요.
```python
scale = max( W, H ) / 640            # 줄인 비율
pad_x = ( 640 - W / scale ) / 2      # 양옆 회색 여백
pad_y = ( 640 - H / scale ) / 2      # 위아래 회색 여백
x_원본 = ( x_640 - pad_x ) * scale
y_원본 = ( y_640 - pad_y ) * scale
```

## 실패 응답
```json
{ "error": "이미지 파일(jpg, png)만 업로드할 수 있어요." }
```
`error` 키가 있으면 화면에 빨간 글씨로 그 문구를 보여 줘요.

## 등록 기록 (day23 헬멧 등록 기록과 같은 방식)
`/onnx`가 성공할 때마다 **사진과 결과를 서버에 저장**하고, 화면은 `GET /api/records`로 목록을 받아 보여 줘요. 올린 사람 정보는 저장하지 않아요(익명).

### 요청
`GET /api/records` → `Controller.py`: `@router.get("/records")` → `Service.py`: `smoke_service.records()` → 최신순 최대 20개

### 응답
```json
[
  { "image": "/uploads/3f2a9c....jpg", "time": "12-02 10:40",
    "people": 1, "status": "smoking", "conf": 84.2, "cigarettes": 1 }
]
```
| 키 | 값 | 설명 |
|---|---|---|
| `image` | 문자열 | 저장한 사진 주소 `/uploads/파일명` (`AppStart.py`의 `app.mount`, Vite 프록시가 `/uploads`도 FastAPI로 넘겨줌) |
| `time` | `"월-일 시:분"` | 등록 시간 |
| `people` | 숫자 | 감지된 사람 수 |
| `status` | `smoking` 등 | 판단 결과 (위와 같음) |
| `conf` | 숫자 또는 `null` | 판단에 쓴 담배 확률(%). 흡연 중이면 얼굴 박스와 겹친 담배의 확률, 담배만 있으면 가장 높은 담배 확률, 담배가 없으면 `null` |
| `cigarettes` | 숫자 | 감지된 담배 수 |

### FastAPI 저장 코드 예시 (day23 코드 재사용)
```python
import os, json, uuid
from datetime import datetime
from fastapi.staticfiles import StaticFiles   # [수업 밖] 폴더 안 사진을 주소로 보여주기

UPLOAD_DIR = './uploads'
RECORD_FILE = './records.json'
os.makedirs( UPLOAD_DIR, exist_ok=True )
records = []
if os.path.exists( RECORD_FILE ) :
    with open( RECORD_FILE, 'r', encoding='utf-8' ) as f :
        records = json.load( f )
app.mount( '/uploads', StaticFiles( directory=UPLOAD_DIR ), name='uploads' )

# /onnx 안에서 판단이 끝난 뒤 ( img = 원본 PIL 이미지 , status / cigs / people = 판단 결과 )
filename = uuid.uuid4().hex + '.jpg'                     # 원래 파일명 대신 랜덤 이름 ( 익명 )
img.save( f'{UPLOAD_DIR}/{filename}' )
judged = [ c for c in cigs if c['near'] ] or cigs        # 판단에 쓴 담배 ( 없으면 전체 담배 )
records.insert( 0, {
    'image' : f'/uploads/{filename}' ,
    'time' : datetime.now().strftime( '%m-%d %H:%M' ) ,
    'people' : len( people ) ,
    'status' : status ,
    'conf' : round( max( c['conf'] for c in judged ) * 100, 1 ) if judged else None ,
    'cigarettes' : len( cigs ) ,
} )
with open( RECORD_FILE, 'w', encoding='utf-8' ) as f :
    json.dump( records, f, ensure_ascii=False )

@app.get( '/records' )
def get_records() :
    return records[:20]
```
- `uploads/`와 `records.json`은 `.gitignore`에 넣어 두세요. 다른 사람 사진이 GitHub에 올라가지 않게 해야 해요.
- 기록을 초기화하려면 서버를 끄고 `uploads` 폴더의 사진과 `records.json`을 지우세요.

## 실행 순서
1. FastAPI를 `8000`번 포트로 실행하세요. React 개발 서버가 `/api` 요청을 `http://127.0.0.1:8000`으로 넘겨줘요.
2. `frontend/.env`의 `VITE_USE_MOCK=false`로 바꾸세요. `true`면 서버 없이 가짜 결과를 보여 줘요.
3. `frontend` 폴더에서 `npm run dev` → http://localhost:5173
4. 공유할 때는 `cloudflared tunnel --url http://localhost:5173`을 실행하세요. FastAPI와 React 개발 서버가 **둘 다 켜져 있어야** 해요.
