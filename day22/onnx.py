# 코랩에서 학습한 ONNX 파일 추론하는 FASTAPI 서버
import uvicorn
from fastapi import FastAPI, UploadFile
import onnxruntime as ort   # ONNX 모델 실행(추론) 라이브러리 , 파이토치 없이 추론 가능
import numpy as np
from PIL import Image       # 이미지 처리
import io                   # 바이트 데이터를 파일처럼 읽기
# 1) 서버 실행
app = FastAPI()

# 서버 시작 시 1번만 모델 불러오기 (요청마다 불러오면 느림 , 재학습 X)
# 주의 : convnext_custom.onnx 와 convnext_custom.onnx.data 가 같은 폴더에 있어야 함
session = ort.InferenceSession( './convnext_custom.onnx' )
input_name = session.get_inputs()[0].name # 모델 입력 이름 ( 코랩에서 내보낼 때 정해짐 )

if __name__ == "__main__":
    uvicorn.run('onnx:app', host="127.0.0.1", port=8000, reload=True)
    
# 2) 업로드 파일 REST
@app.post("/onnx") # 자바 : 타입 변수명 , # 파이썬 변수명 : 타입명
async def onnx( file: UploadFile ) : # UploadFile 객체로 비동기
    try :
        # 1. 업로드된 이미지 가져오기
        data = await file.read()                          # 업로드 파일 --> 바이트
        # 2. RGB와 변환 또는 리사이징
        img = Image.open( io.BytesIO( data ) )            # 바이트 --> 이미지
        img = img.convert('RGB').resize( (32, 32) )       # 칼라 3채널 , 학습 사진과 같은 32*32
        # 3. 텐서 타입과 동일한 차원으로 정규화 = (1 ,3, 32, 32)
        arr = np.array( img, dtype=np.float32 ) / 255.0  # (32, 32, 3) , 0~255 --> 0~1 ( 학습 때와 동일 )
        arr = arr.transpose( 2, 0, 1 )                    # (3, 32, 32) 채널을 앞으로 ( 파이토치 순서 )
        arr = np.expand_dims( arr, axis=0 )               # (1, 3, 32, 32) 배치 차원 추가 ( unsqueeze(0) 과 같음 )
        # 4. ONNX추론모드
        logits = session.run( None, { input_name : arr } )[0][0] # 10개 숫자 점수(로짓)
        exp = np.exp( logits - logits.max() )             # 소프트맥스 : 지수 ( 최댓값을 빼서 너무 큰 수 방지 )
        probs = exp / exp.sum()                           # (내 점수) / (전체 점수 합) --> 확률 합 1
        pred = int( np.argmax( probs ) )                  # 확률이 가장 큰 숫자
        # 5. 반환
        return { 'pred' : pred , 'prob' : round( float( probs[pred] ) * 100 , 2 ) } # 예측 숫자 , 확률(%)
    except Exception as e :
        return { 'error' : '이미지 파일(jpg, png)만 업로드할 수 있어요.' }
