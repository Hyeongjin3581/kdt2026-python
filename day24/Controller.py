# [1] 라우터 : 특정 도메인(주소) 묶어주는 역할
from fastapi import APIRouter, UploadFile
# router = APIRouter (prefix = "공통URL")
router = APIRouter(prefix="/api")

# [2] 서비스 불러오기 # from 파일명 import 변수명
from Service import smoke_service

# 1) 흡연 감지 : 사진 업로드 --> 담배 · 얼굴 탐지 --> 흡연 판단 결과
@router.post("/onnx") # 자바 : 타입 변수명 , # 파이썬 변수명 : 타입명
async def onnx( file: UploadFile ) : # UploadFile 객체로 비동기
    image_bytes = await file.read()          # 업로드 파일 --> 바이트
    # 서비스내 함수 호출
    return smoke_service.predict( image_bytes )

# 2) 등록 기록 전체 조회 ( 최신 20개 )
@router.get("/records")
async def records() :
    return smoke_service.records()
