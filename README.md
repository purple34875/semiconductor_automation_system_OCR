# PaddleOCR 기반 수기 공정 기록표 DB 저장 시스템

## 1. 프로젝트 개요

이 프로젝트는 **수기로 작성된 반도체 공정 기록표 이미지**를 업로드하면,

1. 표 영역을 기준으로 이미지를 정규화하고
2. 고정 양식에 맞춰 **8열 × 12행 = 96개 셀**로 분리한 뒤
3. **PaddleOCR**로 각 셀의 텍스트를 인식하고
4. 1차 후처리와 사용자 검토를 거쳐
5. 최종 데이터를 **MySQL DB**에 저장하는 웹 프로그램입니다.

핵심 목표는 OCR 결과를 바로 DB에 넣지 않고, 사람이 한 번 더 확인한 뒤 저장하는 **반자동 데이터 입력 시스템**을 만드는 것입니다.

---

## 2. 주요 기능

- 웹 화면에서 공정 기록표 이미지 업로드
- 고정 양식 기준 96개 셀 자동 분리
- PaddleOCR 기반 셀 단위 OCR
- 숫자/날짜/시간/카세트 번호에 대한 1차 자동 보정
- 원본 이미지, 표 crop 이미지, bbox overlay, recognition overlay 생성
- OCR 결과를 수정 가능한 표 형태로 표시
- 사용자가 수정한 뒤 2차 검증 수행
- 검증 통과 데이터만 MySQL `process_log` 테이블에 저장
- 실행별 중간 산출물 로그 저장

---

## 3. 현재 구현 상태

현재 버전에서는 아래 기능이 구현되어 있습니다.

- FastAPI 서버 및 기본 UI
- `/ocr/analyze`, `/ocr/confirm`, `/ocr/runs/{run_id}` API
- 이미지 업로드 및 실행 로그 폴더 생성
- 96개 셀 분리
- PaddleOCR 연동
- 1차 후처리
- OCR 결과 시각화 이미지 생성
- 수정 가능한 OCR 결과 테이블
- 2차 검증 및 MySQL 저장 로직

다만 아래 항목은 실제 운영 전 추가 조정이 필요합니다.

- 실제 수기 표 이미지 기준 좌표 보정
- 후처리 규칙 튜닝
- 실제 DB 저장 end-to-end 테스트
- UI 사용성 보완

---

## 4. 기술 스택

- Backend: FastAPI
- OCR Engine: PaddleOCR
- Image Processing: Pillow, NumPy, OpenCV 설치 가능
- Database: MySQL
- Frontend: HTML, CSS, JavaScript
- Runtime: Python `venv`

---

## 5. 프로젝트 구조

```text
1_project_Source_OCR/
├── main.py
├── README.md
├── requirements.txt
├── .env.example
├── api/
│   └── ocr_routes.py
├── config/
│   ├── settings.py
│   └── table_template.py
├── core/
│   ├── image_preprocessor.py
│   ├── table_cropper.py
│   ├── cell_splitter.py
│   ├── ocr_client.py
│   ├── postprocess_first.py
│   ├── postprocess_second.py
│   ├── row_assembler.py
│   ├── visualizer.py
│   └── log_manager.py
├── db/
│   ├── database.py
│   ├── models.py
│   └── process_log_repository.py
├── schemas/
│   ├── ocr_schema.py
│   └── process_log_schema.py
├── static/
│   ├── upload.html
│   ├── style.css
│   └── script.js
├── uploads/
├── logs/
│   └── ocr_runs/
└── PaddleOCR/
    ├── download_paddleocr_models.py
    └── local_model_manifest.json
```

---

## 6. 동작 흐름

```text
이미지 업로드
→ 표 crop
→ 96개 셀 분리
→ PaddleOCR 셀 단위 OCR
→ 1차 후처리
→ overlay 이미지 + 결과 테이블 생성
→ 사용자 수정
→ 2차 검증
→ MySQL 저장
```

---

## 7. 실행 전 준비

### 7.1 Python 버전

권장 Python 버전:

- Python 3.11.x

### 7.2 가상환경 생성

프로젝트 루트에서 실행:

```powershell
cd "프로젝트 경로"
python -m venv .venv
```

### 7.3 가상환경 활성화

```powershell
.\.venv\Scripts\Activate.ps1
```

만약 PowerShell에서 실행 정책 오류가 나면:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

활성화가 번거로우면, 아래처럼 `.venv` Python을 직접 사용해도 됩니다.

```powershell
.\.venv\Scripts\python.exe --version
```

---

## 8. 패키지 설치

가상환경 활성화 후:

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

또는 활성화 없이:

```powershell
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

---

## 9. OCR 모델 준비

### 9.1 PaddleOCR / PaddlePaddle 설치 확인

```powershell
.\.venv\Scripts\python.exe -m pip show paddlepaddle paddleocr
```

### 9.2 로컬 OCR 모델 다운로드

이 프로젝트는 OCR 모델을 미리 로컬에 받아두고 사용합니다.

모델 다운로드 스크립트:

```powershell
.\.venv\Scripts\python.exe .\PaddleOCR\download_paddleocr_models.py --cache-dir "C:\Users\%USERNAME%\.paddlex" --skip-host-check
```

현재 코드가 기대하는 기본 모델은 아래 두 개입니다.

- `PP-OCRv5_server_det`
- `korean_PP-OCRv5_mobile_rec`

### 9.3 중요 주의사항

OCR 모델 경로는 **한글이 없는 ASCII 경로**를 권장합니다.

예:

```text
C:\Users\사용자명\.paddlex\official_models\...
```

프로젝트 경로처럼 한글이 포함된 경로에 모델을 저장하면, Windows 환경에서 Paddle 추론 엔진이 모델 파일을 정상적으로 열지 못하는 경우가 있습니다.

---

## 10. 환경 변수 설정

프로젝트 루트의 `.env.example`을 복사해서 `.env` 파일을 만든 뒤 사용합니다.

PowerShell 예시:

```powershell
Copy-Item .env.example .env
```

주요 항목 예시:

```env
APP_ENV=development
DEBUG_MODE=True

APP_HOST=127.0.0.1
APP_PORT=8000

DB_HOST=localhost
DB_PORT=3306
DB_NAME=project_DB
DB_USER=root
DB_PASSWORD=your_password

OCR_ENGINE=PaddleOCR
OCR_USE_GPU=False
OCR_DET_MODEL_NAME=PP-OCRv5_server_det
OCR_DET_MODEL_DIR=C:/Users/yourname/.paddlex/official_models/PP-OCRv5_server_det
OCR_REC_MODEL_NAME=korean_PP-OCRv5_mobile_rec
OCR_REC_MODEL_DIR=C:/Users/yourname/.paddlex/official_models/korean_PP-OCRv5_mobile_rec

UPLOAD_DIR=uploads
OCR_LOG_DIR=logs/ocr_runs
```

`.env`는 Git에 포함하지 않고, 각 개발 환경에서 직접 생성해서 사용합니다.
DB 계정, 비밀번호, OCR 모델 경로는 자신의 로컬 환경에 맞게 수정하세요.

---

## 11. MySQL 준비

### 11.1 MySQL 서버 실행

MySQL이 로컬에서 실행 중이어야 합니다.

### 11.2 DB 생성 확인

`.env`의 `DB_NAME`에 해당하는 데이터베이스가 존재해야 합니다.

예:

```sql
CREATE DATABASE project_DB CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci;
```

### 11.3 테이블 생성 방식

`process_log` 테이블은 저장 시점에 코드에서 `CREATE TABLE IF NOT EXISTS` 방식으로 자동 생성하도록 구현되어 있습니다.

---

## 12. 프로그램 실행 방법

프로젝트 루트에서 아래 명령어 실행:

```powershell
.\.venv\Scripts\python.exe -m uvicorn main:app --reload
```

서버가 정상 실행되면 브라우저에서 접속:

```text
http://127.0.0.1:8000
```

---

## 13. 사용 방법

1. 웹 페이지 접속
2. 공정 기록표 이미지 업로드
3. `OCR 분석 시작` 클릭
4. 결과 화면에서 다음 항목 확인
   - 원본 이미지
   - 표 crop 이미지
   - bbox overlay 이미지
   - recognition overlay 이미지
   - OCR 결과 테이블
5. 자동 보정되었거나 검토가 필요한 셀 수정
6. `확인 후 DB 저장` 클릭
7. 저장 성공 메시지 확인

---

## 14. API 요약

### `POST /ocr/analyze`

역할:

- 업로드 이미지 저장
- 96셀 분리
- OCR 수행
- 1차 후처리
- overlay 이미지 생성
- JSON 응답 반환

### `POST /ocr/confirm`

역할:

- 사용자가 수정한 데이터 수신
- 2차 검증 수행
- 검증 통과 데이터 DB 저장

### `GET /ocr/runs/{run_id}`

역할:

- 특정 OCR 실행 결과의 로그/산출물 경로 조회

---

## 15. 로그 및 산출물

OCR 실행마다 아래 경로에 결과가 저장됩니다.

```text
logs/ocr_runs/{run_id}/
├── images/
│   ├── original.png
│   ├── preprocessed.png
│   ├── table_cropped.png
│   ├── bbox_overlay.png
│   ├── recognition_overlay.png
│   └── cells/...
├── json/
│   ├── ocr_raw.json
│   ├── first_postprocess.json
│   ├── user_corrected.json
│   ├── second_postprocess.json
│   └── final_for_db.json
└── logs/
    ├── metadata.json
    └── run.log
```

이 구조를 통해 OCR 결과를 다시 검토하거나 디버깅할 수 있습니다.

---

## 16. 현재 구현상의 제한사항

- 표 crop은 현재 **이미지 전체를 표 영역으로 간주**하는 단순 버전입니다.
- 실제 양식 이미지에 맞춰 `config/table_template.py`의 좌표 비율을 조정해야 할 수 있습니다.
- 수기 품질, 해상도, 기울기에 따라 OCR 정확도가 달라집니다.
- `remarks` 필드는 자유 텍스트라서 강한 자동 보정을 적용하지 않습니다.
- DB 저장 로직은 구현되어 있지만, 실제 운영 전에는 반드시 실데이터 테스트가 필요합니다.

---

## 17. 문제 해결 가이드

### 17.1 Activate.ps1 실행 오류

```text
running scripts is disabled on this system
```

해결:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

### 17.2 전역 Python과 `.venv` Python이 섞이는 문제

반드시 아래 방식 중 하나를 사용하세요.

- 가상환경 활성화 후 `python`
- 또는 `.venv\Scripts\python.exe` 직접 실행

### 17.3 OCR 모델 로딩 오류

모델이 한글 경로에 있으면 Windows에서 로딩 실패 가능성이 있습니다.

모델 경로를 ASCII 경로로 옮기고 `.env`를 수정하세요.

### 17.4 DB 연결 실패

아래 항목을 확인하세요.

- MySQL 서버 실행 여부
- `.env`의 DB 계정/비밀번호
- `project_DB` 존재 여부
- 로컬 방화벽/포트 문제

---

## 18. 향후 개선 방향

- 표 외곽 자동 검출
- 이미지 기울기 자동 보정
- 좌표 보정 UI
- 후처리 규칙 고도화
- DB master table 기반 검증
- OCR 이력 조회 페이지
- Docker 배포 환경 구성

---

## 19. 권장 개발 순서

실제 고도화를 진행할 때는 아래 순서를 권장합니다.

1. 실제 샘플 표 1장으로 96셀 좌표 보정
2. OCR 결과 확인
3. 1차 후처리 규칙 튜닝
4. UI에서 수정 검토 흐름 확인
5. DB 저장 테스트
6. 샘플 이미지 여러 장으로 통합 테스트

---

## 20. 서버 실행 예시

```powershell
cd "main.py 있는 경로"
.\.venv\Scripts\python.exe -m uvicorn main:app --reload
```

브라우저 접속:

```text
http://127.0.0.1:8000
```

---

## 21. 참고

- OCR 모델 다운로드 스크립트: [PaddleOCR/download_paddleocr_models.py](./PaddleOCR/download_paddleocr_models.py)
- 메인 서버 진입점: [main.py](./main.py)
- 좌표 템플릿: [config/table_template.py](./config/table_template.py)
- 환경 설정 예시: [.env.example](./.env.example)
