# 코랩에서 전이학습한 YOLO 모델(best.onnx)로 사진 속 헬멧 수를 반환하는 FASTAPI 서버
import uvicorn
from fastapi import FastAPI, UploadFile
from fastapi.responses import FileResponse   # [수업 밖] html 파일을 그대로 응답
from fastapi.staticfiles import StaticFiles  # [수업 밖] 폴더 안 사진을 주소로 보여주기
import onnxruntime as ort   # ONNX 모델 실행(추론) 라이브러리 , 파이토치·ultralytics 없이 추론 가능
import numpy as np
from PIL import Image, ImageOps   # 이미지 처리 , ImageOps : 휴대폰 사진 회전 정보 반영
import io                   # 바이트 데이터를 파일처럼 읽기
import os                   # 폴더 만들기 , 파일 있는지 확인
import json                 # 등록 기록을 파일로 저장/불러오기
import uuid                 # [수업 밖] 겹치지 않는 사진 파일명 만들기
from datetime import datetime
# 1) 서버 실행
app = FastAPI()

# 서버 시작 시 1번만 모델 불러오기 (요청마다 불러오면 느림 , 재학습 X)
# 주의 : best.onnx 가 onnx.py 와 같은 폴더에 있어야 함
session = ort.InferenceSession( './best.onnx' )
input_name = session.get_inputs()[0].name # 모델 입력 이름 'images' , 모양 [1, 3, 640, 640]

HELMET_ID = 0   # 학습한 클래스 번호 { 0: 'helmet', 1: 'gloves', 2: 'vest', ... , 6: 'no_helmet', ... }
CONF = 0.5      # 임계값 , 코랩의 model.predict( conf=0.5 ) 와 같음

# 등록 기록 : 사진은 uploads 폴더 , 결과는 records.json 에 저장 ( 서버를 껐다 켜도 남음 )
UPLOAD_DIR = './uploads'
RECORD_FILE = './records.json'
os.makedirs( UPLOAD_DIR, exist_ok=True )                  # 폴더 없으면 만들기
records = []                                              # 등록 기록 리스트 [ { 사진 , 헬멧 수 , 확률 , 좌표 , 시간 } , ... ]
if os.path.exists( RECORD_FILE ) :
    with open( RECORD_FILE, 'r', encoding='utf-8' ) as f :
        records = json.load( f )
app.mount( '/uploads', StaticFiles( directory=UPLOAD_DIR ), name='uploads' ) # /uploads/파일명 으로 사진 보기

if __name__ == "__main__":
    uvicorn.run('onnx:app', host="127.0.0.1", port=8000, reload=True)

# 2) 첫 화면 : http://127.0.0.1:8000/ 접속 시 index.html 보여주기
# 같은 서버에서 html 을 주면 cloudflare 주소 하나로 화면 + API 모두 사용 가능 ( CORS 설정 불필요 )
@app.get("/")
def index() :
    return FileResponse( './index.html' )

# 3) 업로드 파일 REST
@app.post("/onnx") # 자바 : 타입 변수명 , # 파이썬 변수명 : 타입명
async def onnx( file: UploadFile ) : # UploadFile 객체로 비동기
    try :
        # 1. 업로드된 이미지 가져오기
        data = await file.read()                          # 업로드 파일 --> 바이트
        # 2. RGB와 변환 또는 리사이징
        img = Image.open( io.BytesIO( data ) )            # 바이트 --> 이미지
        img = ImageOps.exif_transpose( img ).convert('RGB')  # 휴대폰 사진이 눕지 않게 회전 반영 , 칼라 3채널
        original = img                                    # 기록용 원본 크기 사진
        img = img.resize( (640, 640) )                    # 학습 때와 같은 640*640 ( 코랩의 imgsz=640 )
        # 3. 텐서 타입과 동일한 차원으로 정규화 = (1 ,3, 640, 640)
        arr = np.array( img, dtype=np.float32 ) / 255.0  # (640, 640, 3) , 0~255 --> 0~1
        arr = arr.transpose( 2, 0, 1 )                    # (3, 640, 640) 채널을 앞으로 ( 파이토치 순서 )
        arr = np.expand_dims( arr, axis=0 )               # (1, 3, 640, 640) 배치 차원 추가
        # 4. ONNX추론모드
        boxes = session.run( None, { input_name : arr } )[0][0] # (300, 6) 박스 300개 후보
        # 박스 1개 = [ x1, y1, x2, y2, conf(확률/신뢰도), cls(클래스 번호) ]
        helmets = [ box for box in boxes if int( box[5] ) == HELMET_ID and box[4] >= CONF ]
        result = { 'helmet' : len( helmets ) ,                                   # 헬멧 수
                   'conf' : [ round( float( box[4] ) * 100 , 2 ) for box in helmets ] , # 헬멧별 확률(%)
                   'boxes' : [ [ round( float( v ), 1 ) for v in box[:4] ] for box in helmets ] } # 헬멧별 좌표 ( 640*640 기준 , html 에서 박스 그리기용 )
        # 5. 등록 기록 저장 ( 누가 올렸는지는 저장하지 않음 = 익명 )
        filename = uuid.uuid4().hex + '.jpg'              # 원래 파일명 대신 랜덤 이름 ( 개인정보 · 이름 겹침 방지 )
        original.save( f'{UPLOAD_DIR}/{filename}' )       # 사진 저장 ( jpg 로 저장하면서 촬영 위치 등 정보도 지워짐 )
        records.insert( 0, { 'image' : f'/uploads/{filename}' ,
                             'time' : datetime.now().strftime('%m-%d %H:%M') , **result } ) # 최신 기록이 맨 앞
        with open( RECORD_FILE, 'w', encoding='utf-8' ) as f :
            json.dump( records, f, ensure_ascii=False )
        # 6. 반환
        return result
    except Exception as e :
        return { 'error' : '이미지 파일(jpg, png)만 업로드할 수 있어요.' }

# 4) 등록 기록 목록 REST ( 최신 20개 )
@app.get("/records")
def get_records() :
    return records[:20]
