# 비지니스 로직 = ONNX 모델 2개로 흡연 판단
#   best.onnx          : 코랩에서 CigDet 으로 파인튜닝한 담배 탐지   --> 출력 [1, 300, 6]  ( x1, y1, x2, y2, 신뢰도, 클래스 )
#   yolo26m-pose.onnx  : 사전학습 관절 탐지 ( 학습 X )              --> 출력 [1, 300, 57] ( 박스 6개 + 관절 17개 × (x, y, 신뢰도) )
import onnxruntime as ort
import numpy as np
from PIL import Image, ImageOps
import io, os, json, uuid
from datetime import datetime

CIG_CONF = 0.4      # 담배 신뢰도 기준 ( 40% 이상만 담배로 인정 )
CAND_CONF = 0.1     # [확인용] 0.1 ~ 0.4 담배는 "후보" 로 화면에만 표시 ( 판단에는 사용 X )
PERSON_CONF = 0.5   # 사람 신뢰도 기준
KPT_CONF = 0.5      # 관절 신뢰도 기준 ( 이보다 낮으면 못 찾은 관절 )
# 얼굴 박스 = 코 중심 정사각형 ( 관절에 입이 없어서 코 아래를 더 넓게 잡아 입 · 턱 포함 )
FACE_SIDE = 1.0     # 좌우 : 코 ± 머리 크기 × 1.0
FACE_UP = 0.5       # 위   : 코 - 머리 크기 × 0.5
FACE_DOWN = 1.5     # 아래 : 코 + 머리 크기 × 1.5
ZOOM_PAD = 0.5      # 확대 탐지 : 얼굴 박스를 사방으로 0.5배 넓혀서 정사각형으로 잘라냄
TRAIN_SIZE = 250    # 확대 탐지 : 잘라낸 사진을 학습 사진(CigDet)과 같은 250 크기로 줄인 뒤 640 으로 확대해서 탐지
# COCO 관절 번호 : 0 코 , 1 왼눈 , 2 오른눈 , 3 왼귀 , 4 오른귀
FACE_POINTS = { 'nose' : 0 , 'left_eye' : 1 , 'right_eye' : 2 , 'left_ear' : 3 , 'right_ear' : 4 }
MESSAGES = {
    'smoking'   : '🚭 흡연 중입니다. 이곳은 금연구역입니다. 흡연을 즉시 중단해 주세요.' ,
    'cigarette' : 'ℹ️ 담배가 감지되었지만 흡연 중인 사람은 없습니다.' ,
    'normal'    : '✅ 흡연이 감지되지 않았습니다.' ,
}


class SmokeService :
    # 생성자 : 서버 시작 시 1번만 실행 ( 모델은 요청마다 불러오면 느림 )
    def __init__( self ) :
        # self.변수명 = 값 # 멤버변수 선언
        self.cig_session = ort.InferenceSession( './best.onnx' )
        self.cig_name = self.cig_session.get_inputs()[0].name       # ONNX 입력 텐서 이름
        self.pose_session = ort.InferenceSession( './yolo26m-pose.onnx' )
        self.pose_name = self.pose_session.get_inputs()[0].name
        # 등록 기록 : 사진은 uploads 폴더 , 결과는 records.json ( 서버를 껐다 켜도 남음 )
        self.record_file = './records.json'
        self.record_list = []
        if os.path.exists( self.record_file ) :
            with open( self.record_file , 'r' , encoding='utf-8' ) as f :
                self.record_list = json.load( f )

    # ------------------------------------------------------------------
    # 1) 교재 Letterbox 전처리 : 비율 유지 + 남는 곳 회색(114) --> (1, 3, 640, 640)
    def preprocess( self , img ) :
        img = ImageOps.pad( img , (640, 640) , color=(114, 114, 114) )
        img = np.array( img , dtype=np.float32 ) / 255.0  # 이미지 ( H, W, C ) # 0 ~ 255 -> 0 ~ 1
        img = np.transpose( img , ( 2, 0, 1 ) )            # 이미지 ( C, H, W ) # 텐서 형식으로 변경
        return np.expand_dims( img , axis=0 )              # 이미지 ( N, C, H, W ) # (배치, 채널, 높이, 가로)

    # 2) 640 좌표 --> 사진 좌표 ( Letterbox 로 줄인 비율 · 회색 여백을 되돌림 )
    #    잘라낸 사진이면 : ratio = 250 으로 줄인 비율을 되돌림 , ox, oy = 잘라낸 위치만큼 더해서 원본 좌표로
    def to_original( self , img , x , y , ox=0 , oy=0 , ratio=1 ) :
        w, h = img.size
        scale = max( w, h ) / 640
        pad_x = ( 640 - w / scale ) / 2
        pad_y = ( 640 - h / scale ) / 2
        return ( round( ( float( x ) - pad_x ) * scale * ratio + ox , 1 ) ,
                 round( ( float( y ) - pad_y ) * scale * ratio + oy , 1 ) )

    # 3) 담배 탐지 ( 교재 코드처럼 한 줄씩 확인 ) --> [ { box, conf, zoom } , ... ]
    def find_cigs( self , img , ox=0 , oy=0 , zoom=False , ratio=1 ) :
        preds = self.cig_session.run( None , { self.cig_name : self.preprocess( img ) } )[0][0]
        cigs = []
        for row in preds :
            score = float( row[4] )  # 탐지 신뢰도 점수
            class_id = int( row[5] ) # 탐지 클래스 번호 (0: cigarette)
            if score >= CAND_CONF and class_id == 0 :
                x1, y1 = self.to_original( img , row[0] , row[1] , ox , oy , ratio )
                x2, y2 = self.to_original( img , row[2] , row[3] , ox , oy , ratio )
                cigs.append( { 'box' : [ x1, y1, x2, y2 ] , 'conf' : round( score * 100 , 1 ) , 'zoom' : zoom } )
        return cigs

    # 4) 관절 탐지 --> [ { box, conf, face_box, points } , ... ]
    def find_people( self , img ) :
        preds = self.pose_session.run( None , { self.pose_name : self.preprocess( img ) } )[0][0]
        people = []
        for row in preds :
            score = float( row[4] )
            if score >= PERSON_CONF :
                kpts = []                                    # 관절 17개 [ x, y, 신뢰도 ]
                for k in row[6:].reshape( 17, 3 ) :
                    x, y = self.to_original( img , k[0] , k[1] )
                    kpts.append( [ x, y, float( k[2] ) ] )
                x1, y1 = self.to_original( img , row[0] , row[1] )
                x2, y2 = self.to_original( img , row[2] , row[3] )
                people.append( {
                    'box' : [ x1, y1, x2, y2 ] ,
                    'conf' : round( score * 100 , 1 ) ,
                    'face_box' : self.make_face_box( kpts ) ,
                    # 화면 표시용 얼굴 점 ( 못 찾은 점은 None )
                    'points' : { name : ( [ kpts[i][0], kpts[i][1] ] if kpts[i][2] >= KPT_CONF else None )
                                 for name, i in FACE_POINTS.items() } ,
                } )
        return people

    # 5) 얼굴 박스 : 코 중심 정사각형 , 코를 못 찾으면 None ( 뒤돌아 있음 )
    def make_face_box( self , kpts ) :
        face = [ kpts[i] for i in FACE_POINTS.values() if kpts[i][2] >= KPT_CONF ]   # 보이는 얼굴 점
        nose = kpts[ FACE_POINTS['nose'] ]
        if nose[2] < KPT_CONF or len( face ) < 2 :
            return None
        # 머리 크기 = 보이는 얼굴 점 중 가장 먼 두 점의 거리 ( 정면 : 귀~귀 , 옆모습 : 코~보이는 귀 )
        head = max( ( ( a[0] - b[0] ) ** 2 + ( a[1] - b[1] ) ** 2 ) ** 0.5 for a in face for b in face )
        nx, ny = nose[0], nose[1]
        return [ round( nx - head * FACE_SIDE , 1 ) , round( ny - head * FACE_UP , 1 ) ,
                 round( nx + head * FACE_SIDE , 1 ) , round( ny + head * FACE_DOWN , 1 ) ]

    # 6) 두 박스가 겹치는지 ( 가로도 겹치고 세로도 겹치면 True )
    def overlap( self , a , b ) :
        return a[0] < b[2] and a[2] > b[0] and a[1] < b[3] and a[3] > b[1]

    # ------------------------------------------------------------------
    # 흡연 감지 ( Controller 에서 호출 )
    def predict( self , image_bytes ) :
        # [1] 바이트 --> 이미지 ( 이미지가 아니면 에러 응답 )
        try :
            original = ImageOps.exif_transpose( Image.open( io.BytesIO( image_bytes ) ) ).convert('RGB')  # 휴대폰 사진 회전 반영
        except Exception :
            return { 'error' : '이미지 파일(jpg, png)만 업로드할 수 있어요.' }
        W, H = original.size

        # [2] 사진 전체에서 담배 · 사람 관절 탐지
        found = self.find_cigs( original )
        people = self.find_people( original )

        # [3] 얼굴 주변 확대 탐지 ( 학습 사진처럼 만들어서 다시 찾기 , 최대 3명 )
        #     CigDet 학습 사진 = 얼굴 · 담배가 꽉 찬 250 x 250 사진
        #     --> 얼굴 주변을 정사각형으로 잘라 250 크기로 줄이고 , 교재 전처리로 640 으로 확대해서 담배 모델에 넣음
        zooms = []
        for p in [ p for p in people if p['face_box'] ][:3] :
            x1, y1, x2, y2 = p['face_box']
            cx, cy = ( x1 + x2 ) / 2 , ( y1 + y2 ) / 2                    # 얼굴 박스 중심
            half = ( x2 - x1 ) * ( 1 + ZOOM_PAD * 2 ) / 2                 # 정사각형 한 변의 절반
            zoom = [ max( 0, int( cx - half ) ) , max( 0, int( cy - half ) ) , min( W, int( cx + half ) ) , min( H, int( cy + half ) ) ]
            zooms.append( zoom )
            crop = original.crop( tuple( zoom ) )                         # 1. 얼굴 주변 자르기
            ratio = max( crop.size ) / TRAIN_SIZE                         #    원본 --> 250 으로 줄인 비율
            crop = crop.resize( ( max( 1, round( crop.size[0] / ratio ) ) , max( 1, round( crop.size[1] / ratio ) ) ) )  # 2. 250 크기로 축소
            found += self.find_cigs( crop , zoom[0] , zoom[1] , True , ratio )  # 3. 640 으로 확대해서 탐지 ( preprocess )

        # [4] 같은 담배를 전체 · 확대에서 두 번 찾았으면 확률 높은 것 하나만 남김
        merged = []
        for c in sorted( found , key=lambda c : c['conf'] , reverse=True ) :
            if not any( self.overlap( c['box'] , m['box'] ) for m in merged ) :
                merged.append( c )
        cigs = [ c for c in merged if c['conf'] >= CIG_CONF * 100 ]         # 담배로 인정
        candidates = [ c for c in merged if c['conf'] < CIG_CONF * 100 ]    # [확인용] 기준 미달 후보

        # [5] 판단 : 담배 박스가 누군가의 얼굴 박스와 겹치면 흡연 중
        for cig in cigs :
            cig['near'] = None
            for p in people :
                if p['face_box'] and self.overlap( cig['box'] , p['face_box'] ) :
                    cig['near'] = 'face'
        if any( c['near'] == 'face' for c in cigs ) : status = 'smoking'
        elif cigs : status = 'cigarette'
        else : status = 'normal'
        print( f'[판단] {status} / 담배 {len(cigs)}개 / 후보 {len(candidates)}개 / 사람 {len(people)}명 / 확대 {len(zooms)}곳' )

        # [6] 등록 기록 저장 ( 올린 사람 정보는 저장하지 않음 = 익명 )
        self.save_record( original , status , cigs , people )

        # [7] 반환 ( React 화면 형식 , 좌표는 원본 사진 픽셀 기준 )
        return {
            'status' : status ,
            'message' : MESSAGES[status] ,
            'width' : W , 'height' : H ,
            'cigarettes' : cigs ,
            'candidates' : candidates[:5] ,
            'cig_conf' : round( CIG_CONF * 100 ) ,
            'zooms' : zooms ,
            'people' : people ,
        }

    # 등록 기록 저장 : 사진 --> uploads 폴더 , 결과 --> records.json
    def save_record( self , original , status , cigs , people ) :
        filename = uuid.uuid4().hex + '.jpg'                  # 원래 파일명 대신 랜덤 이름 ( 익명 )
        original.save( f'./uploads/{filename}' )
        judged = [ c for c in cigs if c['near'] ] or cigs     # 판단에 쓴 담배
        self.record_list.insert( 0 , {                         # 최신 기록이 맨 앞
            'image' : f'/uploads/{filename}' ,
            'time' : datetime.now().strftime( '%m-%d %H:%M' ) ,
            'people' : len( people ) ,
            'status' : status ,
            'conf' : max( c['conf'] for c in judged ) if judged else None ,
            'cigarettes' : len( cigs ) ,
        } )
        with open( self.record_file , 'w' , encoding='utf-8' ) as f :
            json.dump( self.record_list , f , ensure_ascii=False )

    # 등록 기록 조회 ( 최신 20개 )
    def records( self ) :
        return self.record_list[:20]


smoke_service = SmokeService()   # 인스턴스 1개 생성 --> Controller 에서 import 해서 사용
