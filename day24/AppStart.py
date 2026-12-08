# 파이썬 파일 분리 ( 수업 day17 · project 와 같은 구조 )
# AppStart.py   : FastAPI 실행 파일
# Controller.py : HTTP REST 파일 ( 주소 )
# Service.py    : 로직 파일 ( ONNX 모델 2개로 흡연 판단 )

# 1) 서버 실행
import uvicorn
from fastapi import FastAPI

app = FastAPI()

if __name__ == "__main__":
    uvicorn.run("AppStart:app" , host="127.0.0.1" , port=8000 , reload=True)

# [2] 등록 기록 사진 보여주기 : http://127.0.0.1:8000/uploads/파일명.jpg
from fastapi.staticfiles import StaticFiles   # [수업 밖] 폴더 안 사진을 주소로 보여주기
import os
os.makedirs( './uploads' , exist_ok=True )
app.mount( '/uploads' , StaticFiles( directory='./uploads' ) , name='uploads' )

# [3] 컨트롤러에 라우터 연결
import Controller # import 파일명
# app.include_router(라우터) # 파일명.변수명
app.include_router(Controller.router)
# http://127.0.0.1:8000/docs
