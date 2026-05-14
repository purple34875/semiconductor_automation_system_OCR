# TODO: PaddleOCR 기반 수기 공정 기록표 DB 저장 시스템 구현 계획

## 0. 구현 목표

수기로 작성된 반도체 공정 기록표 이미지를 업로드하면, 시스템이 표를 셀 단위로 분리하고 **PaddleOCR**로 각 셀의 텍스트를 인식한 뒤, 1차 후처리와 사용자 검토를 거쳐 MySQL DB에 공정 로그 데이터를 저장하는 프로그램을 구현한다.

핵심 목표는 다음과 같다.

- 수기 공정 기록표 이미지를 웹 인터페이스에서 업로드한다.
- 고정 표 양식을 기준으로 **8개 열 × 12개 행**의 셀을 분리한다.
- PaddleOCR을 사용해 각 셀의 텍스트를 인식한다.
- OCR 결과에 대해 1차 후처리를 수행한다.
- 원본 이미지, bbox 표시 이미지, recognition overlay 이미지, OCR 결과 테이블을 사용자 화면에 표시한다.
- 정확도가 낮거나 자동 보정된 항목을 별도로 표시한다.
- 사용자가 직접 OCR 결과를 확인하고 수정할 수 있도록 한다.
- 확인 버튼 클릭 후 2차 후처리와 저장 전 검증을 수행한다.
- 검증을 통과한 데이터만 MySQL DB에 저장한다.
- 분석 과정에서 생성되는 중간 산출물을 로그 폴더에 저장한다.
- PaddleOCR 실행 환경 충돌을 줄이기 위해 `venv` 기반 가상환경에서 개발한다.

---

## 1. 전제 조건 및 설계 기준

### 1.1 사용 표 양식

앞으로 사용할 수기 표 이미지는 고정 양식을 사용한다.

표의 컬럼은 다음 8개이다.

1. 번호
2. 카세트 번호
3. 공정 번호
4. 작업자 번호
5. 작업 날짜
6. 시작 시간
7. 끝나는 시간
8. 비고

한 장의 표에는 데이터가 12행 존재한다.

즉, OCR 대상 데이터 영역은 다음 구조를 가진다.

```text
8개 컬럼 × 12개 데이터 행 = 총 96개 셀
```

비고 열은 공정 과정에서 문제가 발생한 경우에만 작성되며, 공란을 허용한다.

---

### 1.2 OCR 모델

OCR 모델은 **PaddleOCR**을 사용한다.

단, 초기 구현 단계에서는 다음 항목을 나중에 확정한다.

- PaddleOCR 모델 다운로드 방식
- 로컬 모델 저장 위치
- 세부 모델 경로 설정
- PaddleOCR 세부 API 옵션
- CPU/GPU 사용 여부
- 한글 인식 모델 사용 여부

따라서 우선 `ocr_client.py`는 PaddleOCR 사용을 전제로 인터페이스를 설계하고, 실제 모델 설정은 추후 변경 가능하도록 분리한다.

---

### 1.3 백엔드 및 프론트엔드

- 백엔드: FastAPI
- OCR 엔진: PaddleOCR
- DB: MySQL
- 프론트엔드: HTML, CSS, JavaScript
- 이미지 처리: OpenCV, Pillow 등
- 데이터 검증: Pydantic, Python validation logic
- 환경 관리: Python `venv`

---

## 1.4 개발 환경 및 가상환경 관리

본 프로젝트는 PaddleOCR, OpenCV, FastAPI, MySQL 연동 라이브러리 등 여러 Python 패키지를 사용하므로, 전역 Python 환경이 아니라 `venv` 기반의 독립 가상환경에서 개발한다.

가상환경을 사용하면 다음 장점이 있다.

- PaddleOCR 실행에 필요한 패키지 버전을 프로젝트 단위로 고정할 수 있다.
- 기존 PC에 설치된 Python 패키지와 충돌을 줄일 수 있다.
- `paddlepaddle`, `opencv`, `numpy`, `pillow` 등의 버전 문제를 추적하기 쉽다.
- 다른 개발자가 동일한 환경을 재현하기 쉽다.
- 추후 서버 배포나 Docker 환경 구성 시 기준 환경으로 활용할 수 있다.

### Windows PowerShell 기준 가상환경 생성

프로젝트 루트 디렉토리에서 다음 명령어를 실행한다.

```powershell
python -m venv .venv
```

가상환경 활성화:

```powershell
.\.venv\Scripts\Activate.ps1
```

만약 PowerShell 실행 정책 문제로 활성화가 되지 않는다면 다음 명령어를 먼저 실행한다.

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

그 후 다시 활성화한다.

```powershell
.\.venv\Scripts\Activate.ps1
```

정상적으로 활성화되면 터미널 앞에 다음과 같이 표시된다.

```text
(.venv)
```

### macOS/Linux 기준 가상환경 생성

```bash
python3 -m venv .venv
source .venv/bin/activate
```

---

## 1.5 패키지 설치 및 의존성 관리

가상환경을 활성화한 뒤 필요한 패키지를 설치한다.

초기 개발 단계에서 필요한 주요 패키지는 다음과 같다.

```text
fastapi
uvicorn
python-multipart
paddleocr
paddlepaddle
opencv-python
pillow
numpy
sqlalchemy
pymysql
python-dotenv
pydantic
```

설치 예시:

```bash
pip install fastapi uvicorn python-multipart
pip install paddleocr
pip install paddlepaddle
pip install opencv-python pillow numpy
pip install sqlalchemy pymysql python-dotenv pydantic
```

단, PaddleOCR과 PaddlePaddle은 CPU/GPU 환경에 따라 설치 방식이 달라질 수 있으므로, 실제 구현 단계에서 사용 환경에 맞는 설치 방법을 확인한 뒤 버전을 고정한다.

설치가 완료되면 현재 환경의 패키지 목록을 저장한다.

```bash
pip freeze > requirements.txt
```

이후 다른 개발자는 다음 명령어로 동일한 패키지 환경을 설치할 수 있다.

```bash
pip install -r requirements.txt
```

환경 정보를 더 자세히 남기고 싶다면 다음 명령어를 사용한다.

```bash
pip freeze --all > env_snapshot.txt
```

---

## 1.6 환경 설정 파일 관리

DB 접속 정보, PaddleOCR 모델 경로, 로그 저장 경로 등은 코드에 직접 작성하지 않고 `.env` 파일로 관리한다.

### `.env` 예시

```env
APP_ENV=development
DEBUG_MODE=True

DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your_password
DB_NAME=semiconductor_db

OCR_ENGINE=PaddleOCR
OCR_USE_GPU=False

UPLOAD_DIR=uploads
OCR_LOG_DIR=logs/ocr_runs
```

`.env` 파일은 민감한 정보를 포함할 수 있으므로 Git에 업로드하지 않는다.

`.gitignore`에 다음 내용을 추가한다.

```gitignore
.venv/
.env
__pycache__/
*.pyc
uploads/
logs/
```

---

## 1.7 개발 환경 재현 체크리스트

프로젝트를 새 환경에서 실행할 때는 다음 순서를 따른다.

```text
1. 프로젝트 코드 다운로드
2. Python 버전 확인
3. 가상환경 생성
4. 가상환경 활성화
5. requirements.txt 기반 패키지 설치
6. .env 파일 생성
7. MySQL DB 접속 정보 설정
8. FastAPI 서버 실행
9. PaddleOCR 단일 이미지 테스트
10. 전체 OCR 파이프라인 테스트
```

### Python 버전 확인

```bash
python --version
```

### 가상환경 활성화 확인

Windows 기준:

```bash
where python
```

macOS/Linux 기준:

```bash
which python
```

출력 경로가 프로젝트의 `.venv` 내부 Python을 가리켜야 한다.

예상 예시:

```text
프로젝트경로\.venv\Scripts\python.exe
```

### FastAPI 서버 실행

```bash
uvicorn main:app --reload
```

서버 실행 후 브라우저에서 다음 주소로 접속한다.

```text
http://127.0.0.1:8000
```

---

## 1.8 가상환경 관련 TODO

- [ ] 프로젝트 루트에 `.venv` 가상환경 생성
- [ ] 가상환경 활성화 방법 문서화
- [ ] FastAPI 기본 실행 확인
- [ ] PaddleOCR 설치 확인
- [ ] PaddleOCR 단일 이미지 인식 테스트
- [ ] OpenCV 이미지 로드 테스트
- [ ] MySQL 연결 테스트
- [ ] `requirements.txt` 생성
- [ ] `.env` 파일 생성
- [ ] `.gitignore`에 `.venv`, `.env`, `uploads`, `logs` 제외 설정 추가
- [ ] 다른 PC에서 `requirements.txt`로 환경 재현 테스트

---

## 1.9 환경 문제 발생 시 확인할 사항

PaddleOCR 실행 중 오류가 발생하면 다음 항목을 우선 확인한다.

- 현재 가상환경이 활성화되어 있는가?
- `python` 명령어가 `.venv` 내부 Python을 가리키는가?
- `paddleocr`가 현재 가상환경에 설치되어 있는가?
- `paddlepaddle` 설치가 정상적으로 되었는가?
- CPU/GPU 환경에 맞는 PaddlePaddle 버전을 설치했는가?
- `opencv-python`, `numpy`, `pillow` 버전 충돌이 발생하지 않는가?
- 전역 Python 환경에 설치된 패키지를 잘못 사용하고 있지 않은가?
- `requirements.txt`가 현재 정상 실행 환경을 기준으로 생성되었는가?

환경 확인 명령어:

```bash
python --version
pip list
pip show paddleocr
pip show paddlepaddle
pip show opencv-python
pip show pillow
pip show numpy
```

---

## 2. 전체 처리 흐름

```text
[1] 사용자가 수기 공정 기록표 이미지 업로드
        ↓
[2] FastAPI 서버가 이미지 수신 및 저장
        ↓
[3] 표 영역 crop 및 기준 크기 정규화
        ↓
[4] 고정 좌표/비율 기반으로 8×12 셀 분리
        ↓
[5] PaddleOCR로 셀 단위 OCR 수행
        ↓
[6] OCR bbox, recognition 결과, confidence 저장
        ↓
[7] 1차 후처리 수행
        ↓
[8] 원본 이미지, bbox overlay, recognition overlay, OCR 결과 테이블을 화면에 표시
        ↓
[9] 사용자가 OCR 결과 확인 및 직접 수정
        ↓
[10] 확인 버튼 클릭
        ↓
[11] 2차 후처리 및 저장 전 검증 수행
        ↓
[12] 검증 통과 데이터만 MySQL DB 저장
        ↓
[13] 저장 결과를 사용자에게 표시
```

---

## 3. 추천 프로젝트 디렉토리 구조

```text
project/
│
├── main.py
│
├── api/
│   └── ocr_routes.py
│
├── core/
│   ├── image_preprocessor.py
│   ├── table_cropper.py
│   ├── cell_splitter.py
│   ├── ocr_client.py
│   ├── visualizer.py
│   ├── row_assembler.py
│   ├── postprocess_first.py
│   ├── postprocess_second.py
│   └── log_manager.py
│
├── config/
│   ├── settings.py
│   └── table_template.py
│
├── db/
│   ├── database.py
│   ├── models.py
│   └── process_log_repository.py
│
├── schemas/
│   ├── ocr_schema.py
│   └── process_log_schema.py
│
├── static/
│   ├── upload.html
│   ├── style.css
│   └── script.js
│
├── logs/
│   └── ocr_runs/
│
├── uploads/
│
├── .env
├── .gitignore
├── requirements.txt
└── README.md
```

---

## 4. 파일별 구현 TODO

## 4.1 `main.py`

FastAPI 애플리케이션의 진입점이다.

### TODO

- [ ] FastAPI 앱 생성
- [ ] `ocr_routes.py` 라우터 등록
- [ ] `static/` 폴더를 정적 파일 경로로 등록
- [ ] 기본 페이지에서 `upload.html`을 반환하도록 설정
- [ ] CORS 설정이 필요한 경우 추가

### 예상 역할

```text
- 서버 실행 진입점
- 라우터 연결
- 정적 파일 제공
```

---

## 4.2 `api/ocr_routes.py`

OCR 관련 API를 정의한다.

### 필요한 API

#### 1. 이미지 업로드 및 OCR 분석 API

```http
POST /ocr/analyze
```

역할:

- 이미지 파일 업로드
- run_id 생성
- 원본 이미지 저장
- 표 crop 및 셀 분리
- PaddleOCR 실행
- 1차 후처리
- 시각화 이미지 생성
- 분석 결과 JSON 반환

#### 2. 사용자 수정 결과 확인 및 DB 저장 API

```http
POST /ocr/confirm
```

역할:

- 사용자가 수정한 OCR 결과 수신
- 2차 후처리 수행
- 저장 전 검증
- 검증 통과 시 MySQL DB 저장
- 저장 결과 반환

#### 3. 로그 산출물 조회 API, 선택 사항

```http
GET /ocr/runs/{run_id}
```

역할:

- 특정 OCR 실행 결과의 이미지/JSON 경로 반환
- 디버깅용으로 사용

### TODO

- [ ] `/ocr/analyze` 구현
- [ ] `/ocr/confirm` 구현
- [ ] API 응답 형식 표준화
- [ ] 예외 처리 추가
- [ ] OCR 실패, 이미지 오류, DB 저장 실패에 대한 메시지 처리

---

## 4.3 `config/settings.py`

환경변수와 애플리케이션 설정을 관리한다.

### TODO

- [ ] `.env` 파일 읽기
- [ ] DB 설정 관리
- [ ] 업로드 폴더 경로 관리
- [ ] OCR 로그 폴더 경로 관리
- [ ] DEBUG_MODE 관리
- [ ] PaddleOCR 관련 설정값 관리

### 관리할 설정 예시

```text
APP_ENV
DEBUG_MODE
DB_HOST
DB_PORT
DB_USER
DB_PASSWORD
DB_NAME
OCR_ENGINE
OCR_USE_GPU
UPLOAD_DIR
OCR_LOG_DIR
```

---

## 4.4 `config/table_template.py`

고정 표 양식의 좌표 정보를 저장한다.

### TODO

- [ ] 컬럼명 정의
- [ ] 데이터 행 개수 정의
- [ ] 컬럼 개수 정의
- [ ] 표 경계 기준 비율 좌표 정의
- [ ] crop margin 값 정의
- [ ] 템플릿 버전 정의

### 예시

```python
TEMPLATE_VERSION = "v1"

COLUMNS = [
    "number",
    "cassette_id",
    "process_id",
    "operator_id",
    "work_date",
    "start_time",
    "end_time",
    "remarks",
]

COLUMN_LABELS = {
    "number": "번호",
    "cassette_id": "카세트 번호",
    "process_id": "공정 번호",
    "operator_id": "작업자 번호",
    "work_date": "작업 날짜",
    "start_time": "시작 시간",
    "end_time": "끝나는 시간",
    "remarks": "비고",
}

DATA_ROW_COUNT = 12
COLUMN_COUNT = 8

# 업로드한 기준 이미지에서 추정한 비율 좌표.
# 실제 구현 중 반드시 테스트하며 조정할 것.
X_RATIOS = [0.000, 0.058, 0.163, 0.252, 0.445, 0.634, 0.761, 0.888, 1.000]
Y_RATIOS = [
    0.000, 0.085, 0.160, 0.237, 0.312, 0.390, 0.467,
    0.542, 0.620, 0.695, 0.772, 0.847, 0.925, 1.000,
]

# Y_RATIOS[0]~Y_RATIOS[1]은 헤더 행.
# 실제 데이터 행은 Y_RATIOS[1]부터 시작.
HEADER_ROW_INDEX = 0
CELL_MARGIN_PX = 3
```

### 주의사항

- 절대 좌표를 하드코딩하기보다 비율 좌표를 사용하는 것을 우선한다.
- 이미지 크기나 스캔 해상도가 달라져도 동일 양식을 처리할 수 있도록 설계한다.
- 좌표 조정이 잦을 수 있으므로 이 파일은 반드시 로직과 분리한다.

---

## 4.5 `core/image_preprocessor.py`

이미지 전처리를 담당한다.

### TODO

- [ ] 업로드된 이미지 읽기
- [ ] RGB/BGR 변환 처리
- [ ] 필요 시 grayscale 변환
- [ ] 필요 시 이진화 처리
- [ ] 필요 시 노이즈 제거
- [ ] 필요 시 대비 향상
- [ ] 전처리 결과 이미지 저장

### 초기 구현 권장 범위

처음부터 과도한 전처리를 넣지 말고 다음 정도부터 시작한다.

- 이미지 로드
- 방향 확인
- 표 crop 전 원본 보존
- 필요 시 grayscale 변환

OCR 결과가 좋지 않을 때 추가 전처리를 확장한다.

---

## 4.6 `core/table_cropper.py`

원본 이미지에서 표 영역을 추출하고 기준 크기로 정규화한다.

### TODO

- [ ] 원본 이미지에서 표 외곽 영역을 추출하는 함수 구현
- [ ] 초기 버전에서는 이미지 전체 또는 수동 지정 영역을 표 영역으로 사용
- [ ] 표 영역 crop 이미지 저장
- [ ] 표 영역을 기준 크기로 resize하는 함수 구현
- [ ] 추후 OpenCV 기반 표 외곽 자동 검출로 확장 가능하게 설계

### 초기 구현 방식

- 스캔 이미지가 항상 동일한 양식과 비슷한 위치로 들어온다면, 우선 원본 전체를 표 영역으로 간주한다.
- 이후 필요하면 표 외곽 검출 기능을 추가한다.

---

## 4.7 `core/cell_splitter.py`

표 이미지를 8개 열 × 12개 데이터 행으로 분리한다.

### TODO

- [ ] `table_template.py`의 X/Y 비율 좌표 불러오기
- [ ] 표 이미지 크기를 기준으로 실제 픽셀 좌표 계산
- [ ] 헤더 행 제외
- [ ] 12개 데이터 행 × 8개 열 = 96개 셀 crop
- [ ] 각 셀 이미지 저장, 디버그 모드에서만 저장 가능
- [ ] 각 셀에 row_index, col_index, field_name 부여
- [ ] 셀 경계선이 OCR에 방해되지 않도록 margin 적용

### 셀 데이터 구조 예시

```python
{
    "cell_id": "r01_c01",
    "row_index": 1,
    "col_index": 1,
    "field_name": "number",
    "bbox_cell": [x1, y1, x2, y2],
    "cell_image_path": "logs/ocr_runs/{run_id}/images/cells/r01_c01.png"
}
```

### 주의사항

- 표 선까지 포함되면 OCR 정확도가 떨어질 수 있으므로 `CELL_MARGIN_PX`를 적용한다.
- 수기 글자가 셀 경계에 붙을 수 있으므로 margin은 2~4px 정도부터 테스트한다.
- 좌표가 틀어진 경우 `table_template.py`만 수정해서 보정할 수 있어야 한다.

---

## 4.8 `core/ocr_client.py`

PaddleOCR 실행 로직을 담당한다.

### TODO

- [ ] PaddleOCR 초기화 함수 작성
- [ ] 단일 셀 이미지 OCR 함수 작성
- [ ] 여러 셀 이미지 batch OCR 함수 작성
- [ ] OCR 결과에서 text, confidence, bbox 추출
- [ ] 비어 있는 셀 처리 로직 구현
- [ ] OCR 실패 시 빈 문자열과 낮은 confidence 반환

### 추후 결정할 항목

- [ ] PaddleOCR 모델 다운로드 경로
- [ ] 로컬 모델 저장 위치
- [ ] detection/recognition 모델 설정
- [ ] 한글 인식 모델 사용 여부
- [ ] GPU/CPU 사용 여부
- [ ] PaddleOCR 상세 옵션

### 반환 데이터 예시

```python
{
    "cell_id": "r03_c04",
    "row_index": 3,
    "field_name": "operator_id",
    "raw_text": "20202O181",
    "confidence": 0.78,
    "bbox_text": [[x1, y1], [x2, y2], [x3, y3], [x4, y4]],
}
```

### 주의사항

- 현재 구조에서는 셀 단위 OCR을 기본으로 한다.
- 셀 단위 OCR이므로 OCR bbox는 셀 내부 좌표일 수 있다.
- 원본 이미지에 bbox를 표시하려면 셀의 원본 좌표와 OCR 내부 bbox 좌표를 합산해 원본 기준 좌표로 변환해야 한다.

---

## 4.9 `core/postprocess_first.py`

OCR 직후 수행하는 1차 후처리를 담당한다.

### 목적

OCR이 잘못 인식한 값을 자동으로 어느 정도 보정하고, 사람이 확인해야 하는 항목을 표시한다.

### TODO

- [ ] OCR confidence 기준 상태 분류
- [ ] 컬럼별 문자 혼동 보정 규칙 구현
- [ ] 날짜 형식 정규화
- [ ] 시간 형식 정규화
- [ ] 숫자 필드 정규화
- [ ] 카세트 번호 형식 정규화
- [ ] 비고 필드는 강한 자동 보정 금지
- [ ] 자동 보정 사유 기록
- [ ] 검토 필요 여부 표시

### 상태값 정의

```text
normal        : 정상 인식
corrected     : 자동 보정됨
needs_review  : 사람 검토 필요
invalid       : 형식 오류
empty_allowed : 공란 허용
```

### confidence 기준 예시

```text
0.90 이상              → normal 후보
0.70 이상 0.90 미만    → corrected 또는 needs_review 후보
0.70 미만              → needs_review 후보
```

### 문자 혼동 보정 예시

숫자 필드:

```text
O → 0
o → 0
I → 1
l → 1
| → 1
S → 5
B → 8
```

시간 필드:

```text
O9:3O → 09:30
10 ; 00 → 10:00
10 . 00 → 10:00
```

날짜 필드:

```text
2026. 5. 1 → 2026-05-01
2026/O5/O1 → 2026-05-01
2026-O5-O1 → 2026-05-01
```

카세트 번호 필드:

```text
CSTOO1 → CST001
CST0O4 → CST004
```

### 결과 예시

```python
{
    "field_name": "operator_id",
    "raw_text": "20202O181",
    "corrected_text": "202020181",
    "confidence": 0.78,
    "status": "corrected",
    "reason": "작업자 번호는 숫자 필드이므로 O를 0으로 보정"
}
```

---

## 4.10 `core/row_assembler.py`

셀 단위 OCR 결과를 행 단위 공정 로그로 조립한다.

### TODO

- [ ] 같은 row_index를 가진 셀 8개를 묶기
- [ ] 컬럼 순서대로 하나의 row 객체 생성
- [ ] 총 12개의 공정 로그 후보 생성
- [ ] row 단위 상태 계산
- [ ] 하나라도 needs_review 또는 invalid가 있으면 row 상태를 검토 필요로 설정
- [ ] 비고가 공란이 아니면 `has_issue` 또는 `is_abnormal` 후보값 설정

### row 결과 예시

```python
{
    "row_index": 1,
    "status": "corrected",
    "data": {
        "number": "1",
        "cassette_id": "CST001",
        "process_id": "101",
        "operator_id": "202020181",
        "work_date": "2026-05-01",
        "start_time": "10:00",
        "end_time": "12:00",
        "remarks": ""
    },
    "cells": [...]
}
```

---

## 4.11 `core/visualizer.py`

OCR 결과를 이미지로 시각화한다.

### 필수 생성 이미지

1. 원본 이미지
2. bbox overlay 이미지
3. recognition overlay 이미지

### TODO

- [ ] 원본 이미지에 셀 bbox 또는 OCR bbox 그리기
- [ ] bbox별 box_id 표시
- [ ] 상태별 색상 구분
- [ ] recognition 결과를 원본 text 위치에 맞춰 표시
- [ ] 시각화 이미지 저장
- [ ] 프론트엔드에서 접근 가능한 경로 반환

### 상태별 색상 추천

```text
normal        : green
corrected     : yellow/orange
needs_review  : red
invalid       : red
empty_allowed : gray
```

### 생성 파일 예시

```text
bbox_overlay.png
recognition_overlay.png
```

### 주의사항

- 이미지 위에 텍스트를 직접 표시할 때 한글 폰트 문제가 발생할 수 있다.
- 한글 overlay가 필요하면 사용 가능한 폰트를 명시적으로 지정해야 한다.
- 폰트 파일은 프로젝트에 포함할지, 시스템 폰트를 사용할지 추후 결정한다.

---

## 4.12 `core/postprocess_second.py`

사용자가 직접 수정한 뒤 확인 버튼을 눌렀을 때 수행하는 2차 후처리와 저장 전 검증을 담당한다.

### 목적

OCR 오류뿐 아니라 사용자가 직접 잘못 입력한 값까지 방지한다.

### 원칙

1차 후처리는 자동 보정 중심이다.

2차 후처리는 저장 전 검증 중심이다.

2차 후처리에서는 사용자가 입력한 값을 임의로 크게 바꾸지 않는다.

가능한 정규화:

```text
2026.5.1 → 2026-05-01
10 : 00 → 10:00
CST001  → CST001
```

금지해야 할 보정 예시:

```text
750 → 950 자동 변경 금지
101 → 107 자동 변경 금지
작업자 번호를 임의로 다른 번호로 변경 금지
```

### TODO

- [ ] 필수값 존재 여부 확인
- [ ] 번호 정수 검증
- [ ] 카세트 번호 형식 검증
- [ ] 공정 번호 정수 검증
- [ ] 작업자 번호 정수 검증
- [ ] 작업 날짜 날짜 형식 검증
- [ ] 시작 시간 HH:MM 형식 검증
- [ ] 끝나는 시간 HH:MM 형식 검증
- [ ] 끝나는 시간이 시작 시간보다 빠르지 않은지 검증
- [ ] 비고는 문자열 또는 공란 허용
- [ ] 검증 실패 시 DB 저장 중단
- [ ] 오류 메시지를 프론트엔드로 반환

### 검증 실패 예시

```text
작업 날짜: 2026-15-40 → invalid
시작 시간: 25:00 → invalid
공정 번호: ABC → invalid
작업자 번호: 20202A181 → invalid
```

---

## 4.13 `core/log_manager.py`

OCR 분석 중간 산출물을 저장하는 로그 관리 모듈이다.

### 목적

분석 실행마다 생성되는 이미지, JSON, 로그 파일을 별도 폴더에 저장하여 디버깅을 쉽게 한다.

### 실행 단위 폴더 구조

```text
logs/
└── ocr_runs/
    └── 20260513_101530_run001/
        ├── images/
        │   ├── original.png
        │   ├── preprocessed.png
        │   ├── table_cropped.png
        │   ├── bbox_overlay.png
        │   ├── recognition_overlay.png
        │   └── cells/
        │       ├── row01_col01.png
        │       ├── row01_col02.png
        │       └── ...
        │
        ├── json/
        │   ├── ocr_raw.json
        │   ├── first_postprocess.json
        │   ├── user_corrected.json
        │   ├── second_postprocess.json
        │   └── final_for_db.json
        │
        └── logs/
            ├── run.log
            └── metadata.json
```

### TODO

- [ ] run_id 생성 함수 구현
- [ ] 실행별 폴더 생성 함수 구현
- [ ] 이미지 저장 함수 구현
- [ ] JSON 저장 함수 구현
- [ ] metadata 저장 함수 구현
- [ ] run.log 기록 함수 구현
- [ ] DEBUG_MODE에 따라 cells 저장 여부 제어

### metadata 예시

```json
{
  "run_id": "20260513_101530_run001",
  "uploaded_file_name": "process_log_01.png",
  "timestamp": "2026-05-13T10:15:30",
  "table_template_version": "v1",
  "total_rows": 12,
  "total_cells": 96,
  "ocr_engine": "PaddleOCR",
  "status": "completed"
}
```

---

## 4.14 `schemas/ocr_schema.py`

OCR 처리 과정의 요청/응답 데이터 구조를 정의한다.

### TODO

- [ ] `OCRCellResult` 정의
- [ ] `OCRRowResult` 정의
- [ ] `OCRAnalyzeResponse` 정의
- [ ] `UserCorrectedCell` 정의
- [ ] `OCRConfirmRequest` 정의
- [ ] `OCRConfirmResponse` 정의

### 주요 필드

셀 단위 결과:

```text
cell_id
row_index
col_index
field_name
bbox_cell
bbox_text
raw_text
corrected_text
final_text
confidence
status
reason
```

행 단위 결과:

```text
row_index
status
data
cells
errors
```

분석 응답:

```text
run_id
image_urls
rows
summary
```

---

## 4.15 `db/database.py`

MySQL 연결을 담당한다.

### TODO

- [ ] MySQL 접속 설정 작성
- [ ] SQLAlchemy 사용 여부 결정
- [ ] DB session 생성 함수 작성
- [ ] 환경변수 기반 DB 설정 지원

### 환경변수 예시

```text
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your_password
DB_NAME=semiconductor_db
```

---

## 4.16 `db/models.py`

DB 테이블 모델을 정의한다.

### 기본 저장 대상 테이블

`process_log` 테이블에 최종 확정 데이터를 저장한다.

예상 컬럼:

```text
log_id INT PRIMARY KEY AUTO_INCREMENT
cassette_id VARCHAR(100)
process_id INT
operator_id INT
work_date DATE
start_time TIME
end_time TIME
remarks TEXT
```

### 선택적으로 추가할 수 있는 테이블

OCR 추적성을 높이려면 다음 테이블을 추가할 수 있다.

#### `ocr_run`

```text
run_id
original_image_path
bbox_overlay_path
recognition_overlay_path
created_at
status
```

#### `ocr_cell_result`

```text
id
run_id
row_index
field_name
raw_text
corrected_text
final_text
confidence
status
reason
```

초기 구현에서는 파일 JSON 로그만 사용하고, 추후 DB 테이블로 확장해도 된다.

---

## 4.17 `db/process_log_repository.py`

공정 로그 DB 저장 로직을 담당한다.

### TODO

- [ ] 단일 process_log insert 함수 구현
- [ ] 여러 행 bulk insert 함수 구현
- [ ] DB 저장 실패 시 rollback 처리
- [ ] 저장 결과 반환
- [ ] 저장된 log_id 반환 여부 결정

### 저장 대상 데이터 예시

```python
{
    "cassette_id": "CST001",
    "process_id": 101,
    "operator_id": 202020181,
    "work_date": "2026-05-01",
    "start_time": "10:00",
    "end_time": "12:00",
    "remarks": ""
}
```

---

## 4.18 `static/upload.html`

사용자 인터페이스 HTML 파일이다.

### 화면에 필요한 요소

- [ ] 이미지 업로드 input
- [ ] 업로드 이미지 미리보기
- [ ] OCR 분석 버튼
- [ ] 원본 이미지 표시 영역
- [ ] bbox overlay 이미지 표시 영역
- [ ] recognition overlay 이미지 표시 영역
- [ ] OCR 결과 테이블 표시 영역
- [ ] 수정 가능한 input 테이블
- [ ] 상태별 색상 표시
- [ ] 확인 및 DB 저장 버튼
- [ ] 저장 결과 메시지 표시 영역

### 화면 구성 추천

```text
상단: 이미지 업로드 영역
중단 왼쪽: 원본 이미지 / bbox 이미지 / recognition overlay 이미지
중단 오른쪽: 검토 필요 항목 요약
하단: 수정 가능한 OCR 결과 테이블
최하단: 확인 및 DB 저장 버튼
```

---

## 4.19 `static/style.css`

화면 스타일을 정의한다.

### TODO

- [ ] 이미지 표시 영역 스타일
- [ ] 결과 테이블 스타일
- [ ] 상태별 셀 색상 스타일
- [ ] 버튼 스타일
- [ ] 검토 필요 항목 강조 스타일

### 상태별 스타일 예시

```css
.cell-normal { background-color: #e8f5e9; }
.cell-corrected { background-color: #fff8e1; }
.cell-needs-review { background-color: #ffebee; }
.cell-invalid { background-color: #ffcdd2; }
```

---

## 4.20 `static/script.js`

프론트엔드 동작을 담당한다.

### TODO

- [ ] 이미지 업로드 이벤트 처리
- [ ] 업로드 이미지 미리보기
- [ ] `/ocr/analyze` API 호출
- [ ] 응답받은 이미지 경로 표시
- [ ] OCR 결과를 수정 가능한 테이블로 렌더링
- [ ] 상태별 색상 적용
- [ ] 사용자가 수정한 값 수집
- [ ] `/ocr/confirm` API 호출
- [ ] 저장 성공/실패 메시지 표시

### 사용자 수정 데이터 전송 형식 예시

```json
{
  "run_id": "20260513_101530_run001",
  "rows": [
    {
      "row_index": 1,
      "data": {
        "number": "1",
        "cassette_id": "CST001",
        "process_id": "101",
        "operator_id": "202020181",
        "work_date": "2026-05-01",
        "start_time": "10:00",
        "end_time": "12:00",
        "remarks": ""
      }
    }
  ]
}
```

---

## 5. API 응답 설계

## 5.1 `/ocr/analyze` 응답 예시

```json
{
  "run_id": "20260513_101530_run001",
  "summary": {
    "total_rows": 12,
    "total_cells": 96,
    "normal_cells": 72,
    "corrected_cells": 18,
    "needs_review_cells": 6
  },
  "images": {
    "original": "/logs/ocr_runs/20260513_101530_run001/images/original.png",
    "bbox_overlay": "/logs/ocr_runs/20260513_101530_run001/images/bbox_overlay.png",
    "recognition_overlay": "/logs/ocr_runs/20260513_101530_run001/images/recognition_overlay.png"
  },
  "rows": [
    {
      "row_index": 1,
      "status": "corrected",
      "data": {
        "number": "1",
        "cassette_id": "CST001",
        "process_id": "101",
        "operator_id": "202020181",
        "work_date": "2026-05-01",
        "start_time": "10:00",
        "end_time": "12:00",
        "remarks": ""
      },
      "cells": [
        {
          "cell_id": "r01_c04",
          "field_name": "operator_id",
          "raw_text": "20202O181",
          "corrected_text": "202020181",
          "confidence": 0.78,
          "status": "corrected",
          "reason": "숫자 필드에서 O를 0으로 보정"
        }
      ]
    }
  ]
}
```

## 5.2 `/ocr/confirm` 응답 예시

성공:

```json
{
  "success": true,
  "message": "12개의 공정 로그가 DB에 저장되었습니다.",
  "saved_count": 12,
  "failed_count": 0
}
```

검증 실패:

```json
{
  "success": false,
  "message": "일부 데이터가 저장 전 검증에 실패했습니다.",
  "errors": [
    {
      "row_index": 3,
      "field_name": "start_time",
      "value": "25:00",
      "reason": "시간은 HH:MM 형식이며 00:00~23:59 범위여야 합니다."
    }
  ]
}
```

---

## 6. 후처리 규칙 정리

## 6.1 필드별 타입

```text
number       : int, 필수
cassette_id  : string, 필수, 예: CST001
process_id   : int, 필수
operator_id  : int, 필수
work_date    : date, 필수, YYYY-MM-DD
start_time   : time, 필수, HH:MM
end_time     : time, 필수, HH:MM
remarks      : string, 선택, 공란 허용
```

## 6.2 1차 후처리에서 적극 보정할 필드

```text
number
process_id
operator_id
work_date
start_time
end_time
cassette_id
```

## 6.3 1차 후처리에서 신중히 처리할 필드

```text
remarks
```

비고는 자유 텍스트이므로 숫자 필드와 같은 강한 자동 보정을 적용하지 않는다.

## 6.4 2차 후처리 원칙

- 형식 정규화는 허용한다.
- 의미가 달라질 수 있는 값 변경은 하지 않는다.
- 저장 가능 여부 검증을 중심으로 수행한다.
- 검증 실패 시 사용자에게 다시 수정하도록 요청한다.

---

## 7. 로그 저장 TODO

분석 실행마다 다음 산출물을 저장한다.

### 필수 저장

- [ ] 원본 이미지
- [ ] 표 crop 이미지
- [ ] bbox overlay 이미지
- [ ] recognition overlay 이미지
- [ ] OCR raw JSON
- [ ] 1차 후처리 JSON
- [ ] 최종 DB 저장 후보 JSON
- [ ] metadata JSON
- [ ] run.log

### 선택 저장

- [ ] 96개 셀 crop 이미지
- [ ] 사용자 수정본 JSON
- [ ] 2차 후처리 JSON

셀 crop 이미지는 파일 수가 많으므로 `DEBUG_MODE=True`일 때만 저장해도 된다.

---

## 8. 구현 순서 추천

### Phase 0. 개발 환경 구성

- [ ] Python 설치 여부 확인
- [ ] 프로젝트 루트 폴더 생성
- [ ] `.venv` 가상환경 생성
- [ ] 가상환경 활성화
- [ ] FastAPI 관련 패키지 설치
- [ ] PaddleOCR 관련 패키지 설치
- [ ] OpenCV, Pillow, NumPy 설치
- [ ] MySQL 연동 패키지 설치
- [ ] `.env` 파일 생성
- [ ] `.gitignore` 설정
- [ ] `requirements.txt` 생성
- [ ] `uvicorn main:app --reload`로 서버 실행 확인

### Phase 1. 프로젝트 기본 구조 생성

- [ ] FastAPI 프로젝트 생성
- [ ] 디렉토리 구조 생성
- [ ] `main.py` 작성
- [ ] 정적 파일 연결
- [ ] 기본 `upload.html` 화면 표시

### Phase 2. 이미지 업로드 구현

- [ ] 이미지 업로드 API 구현
- [ ] 업로드 이미지 저장
- [ ] 업로드 이미지 미리보기 구현
- [ ] run_id 생성 및 로그 폴더 생성

### Phase 3. 표 crop 및 셀 분리 구현

- [ ] `table_template.py` 좌표 설정
- [ ] 표 crop 구현
- [ ] 96개 셀 분리 구현
- [ ] 셀 crop 결과 저장
- [ ] 좌표가 맞는지 수동 검토

### Phase 4. PaddleOCR 연동

- [ ] `ocr_client.py` 기본 인터페이스 구현
- [ ] PaddleOCR 초기화 코드 작성
- [ ] 단일 셀 OCR 테스트
- [ ] 전체 셀 OCR 실행
- [ ] OCR raw 결과 JSON 저장

### Phase 5. 1차 후처리 구현

- [ ] confidence 기반 상태 분류
- [ ] 필드별 문자 혼동 보정
- [ ] 날짜/시간/숫자 정규화
- [ ] corrected/needs_review 상태 표시
- [ ] 1차 후처리 결과 JSON 저장

### Phase 6. 시각화 이미지 생성

- [ ] bbox overlay 이미지 생성
- [ ] recognition overlay 이미지 생성
- [ ] 상태별 색상 표시
- [ ] 프론트엔드에서 이미지 표시

### Phase 7. OCR 결과 확인 UI 구현

- [ ] OCR 결과 테이블 렌더링
- [ ] 각 셀을 input으로 수정 가능하게 구현
- [ ] 정확도 낮은 항목 강조
- [ ] 자동 보정 항목 강조
- [ ] 검토 필요 항목 요약 표시

### Phase 8. 2차 후처리 및 저장 전 검증

- [ ] 사용자 수정 데이터 수집
- [ ] `/ocr/confirm` API 구현
- [ ] 2차 후처리 구현
- [ ] 저장 전 검증 구현
- [ ] 검증 실패 시 오류 반환

### Phase 9. MySQL DB 저장

- [ ] MySQL 연결 설정
- [ ] `process_log` 테이블 생성
- [ ] repository 구현
- [ ] bulk insert 구현
- [ ] 저장 성공/실패 응답 구현

### Phase 10. 통합 테스트 및 디버깅

- [ ] 샘플 이미지 1장으로 전체 플로우 테스트
- [ ] 좌표값 조정
- [ ] OCR 결과 확인
- [ ] 후처리 규칙 조정
- [ ] 사용자 수정 후 저장 테스트
- [ ] DB 저장 결과 확인
- [ ] 로그 폴더 산출물 확인

---

## 9. 테스트 체크리스트

### 개발 환경

- [ ] `.venv` 가상환경이 정상 생성되는가?
- [ ] 가상환경 활성화 후 `python` 경로가 `.venv` 내부를 가리키는가?
- [ ] `requirements.txt`로 패키지가 정상 설치되는가?
- [ ] PaddleOCR import가 정상 동작하는가?
- [ ] FastAPI 서버가 정상 실행되는가?

### 이미지 처리

- [ ] 업로드한 이미지가 정상 저장되는가?
- [ ] 표 crop 이미지가 올바르게 생성되는가?
- [ ] 셀 96개가 정상적으로 crop되는가?
- [ ] 헤더 행이 OCR 대상에서 제외되는가?
- [ ] 셀 경계선이 OCR에 과도하게 포함되지 않는가?

### OCR

- [ ] 각 셀에서 텍스트가 추출되는가?
- [ ] 공란 셀은 공란으로 처리되는가?
- [ ] confidence 값이 저장되는가?
- [ ] OCR 실패 시 서버가 중단되지 않는가?

### 후처리

- [ ] `O`와 `0` 혼동이 숫자 필드에서 보정되는가?
- [ ] `l`과 `1` 혼동이 숫자 필드에서 보정되는가?
- [ ] 날짜가 `YYYY-MM-DD`로 정규화되는가?
- [ ] 시간이 `HH:MM`으로 정규화되는가?
- [ ] 비고 필드에 과도한 자동 보정이 적용되지 않는가?

### UI

- [ ] 원본 이미지가 표시되는가?
- [ ] bbox overlay 이미지가 표시되는가?
- [ ] recognition overlay 이미지가 표시되는가?
- [ ] OCR 결과 테이블이 표시되는가?
- [ ] 사용자가 각 셀 값을 수정할 수 있는가?
- [ ] 검토 필요 항목이 강조되는가?

### 저장 전 검증

- [ ] 잘못된 날짜가 저장되지 않는가?
- [ ] 잘못된 시간이 저장되지 않는가?
- [ ] 공정 번호에 문자가 들어가면 저장이 막히는가?
- [ ] 작업자 번호에 문자가 들어가면 저장이 막히는가?
- [ ] 끝나는 시간이 시작 시간보다 빠르면 저장이 막히는가?

### DB 저장

- [ ] 검증 통과 데이터가 DB에 저장되는가?
- [ ] 12개 행이 정상적으로 저장되는가?
- [ ] 저장 실패 시 rollback 되는가?
- [ ] 저장 결과 메시지가 사용자에게 표시되는가?

### 로그

- [ ] 실행별 로그 폴더가 생성되는가?
- [ ] 원본 이미지가 저장되는가?
- [ ] bbox 이미지가 저장되는가?
- [ ] recognition overlay 이미지가 저장되는가?
- [ ] JSON 결과가 저장되는가?
- [ ] metadata가 저장되는가?

---

## 10. 향후 확장 기능

초기 구현 이후 다음 기능을 추가할 수 있다.

- [ ] 표 외곽 자동 검출 고도화
- [ ] 이미지 기울기 자동 보정
- [ ] 셀 좌표 자동 보정 UI
- [ ] DB master table 기반 공정 번호/작업자 번호 검증
- [ ] 공정별 정상 범위 검증
- [ ] 비고 내용 기반 고장 유형 자동 분류
- [ ] OCR 결과 이력 관리 페이지
- [ ] OCR 실행 로그 검색 기능
- [ ] LLM 챗봇과 연동하여 저장된 공정 데이터 자연어 조회
- [ ] Docker 기반 실행 환경 구성

---

## 11. 핵심 구현 원칙

1. OCR 결과를 바로 DB에 저장하지 않는다.
2. OCR 직후 1차 후처리를 수행한다.
3. 사용자가 화면에서 OCR 결과를 확인하고 수정할 수 있어야 한다.
4. 사용자가 확인 버튼을 누른 뒤 2차 후처리와 저장 전 검증을 수행한다.
5. 검증을 통과한 데이터만 DB에 저장한다.
6. 표 좌표값은 코드 로직과 분리하여 관리한다.
7. 중간 산출물은 실행 단위 로그 폴더에 저장한다.
8. PaddleOCR 관련 코드는 별도 모듈로 분리하여 추후 모델 설정 변경이 쉽도록 한다.
9. 비고 필드는 공란을 허용하고, 강한 자동 보정을 적용하지 않는다.
10. 전체 구조는 디버깅과 확장을 고려해 모듈 단위로 분리한다.
11. 모든 Python 패키지는 `.venv` 가상환경 내부에 설치한다.
12. 재현 가능한 개발 환경을 위해 `requirements.txt`를 관리한다.

---

## 12. 최종 완료 기준

다음 조건을 만족하면 OCR 기반 DB 저장 기능의 1차 구현이 완료된 것으로 본다.

- [ ] `.venv` 기반 가상환경에서 프로젝트가 실행된다.
- [ ] 사용자가 웹 화면에서 수기 표 이미지를 업로드할 수 있다.
- [ ] 시스템이 표를 96개 셀로 분리할 수 있다.
- [ ] PaddleOCR을 통해 각 셀의 텍스트를 인식할 수 있다.
- [ ] 원본 이미지, bbox overlay 이미지, recognition overlay 이미지가 생성된다.
- [ ] OCR 결과가 수정 가능한 테이블로 화면에 표시된다.
- [ ] confidence가 낮거나 자동 보정된 항목이 강조 표시된다.
- [ ] 사용자가 직접 값을 수정할 수 있다.
- [ ] 확인 버튼 클릭 후 2차 검증이 수행된다.
- [ ] 검증 통과 데이터가 MySQL `process_log` 테이블에 저장된다.
- [ ] 실행별 로그 폴더에 중간 산출물이 저장된다.
- [ ] `requirements.txt`를 통해 다른 개발 환경에서도 재현 가능하다.
