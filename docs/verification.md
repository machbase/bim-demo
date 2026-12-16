# Linux 구현 검증 결과

2026-12-16 KST에 개발 장비의 Linux x86-64에서 실행했다. 대상은 [Neo CI 49454285161 보관본](https://github.com/machbase/bim-demo/releases/tag/neo-linux-x64-49454285161), Neo v8.7.5-snapshot, 엔진 dev-9.0-rc1 standard다. ZIP과 실행 파일의 SHA-256은 [설계서 2절](design.md)과 일치했다. Python 3.11.2, IfcOpenShell 0.8.5, Ollama 0.9.6, Chromium의 소프트웨어 WebGL을 사용했다.

**판정 기준**은 반올림 전 절대 또는 상대 오차 0.000001 이내다. ID·태그·분 수·경고 종류와 건수·NULL 마스크는 정확히 비교했다. 아래 표에서 성공한 대체 경로와 실패한 원래 구문을 구분했다. [시험 이슈 목록](test-issues.md)에 재현 조건이 있다.

## Clinic 단계별 결과

| 단계 | 실행한 검증 | 관측 결과 |
|---|---|---|
| 1~2일 · P01, P03 | 기동, JSH 프록시 재시작, 원본 단위, 모델 호출 | Duplex 21실, 건축 269실, HVAC 263실. 건축 m·m², HVAC 길이 mm. 건축 GSA Space Areas의 GSA BIM Area 사용. bge-m3 1,024차원, qwen2.5:1.5b 호출 성공 |
| 3~6일 · P06, P07 | 공간 대응, 급기 포트 7,390개, RDF·SHACL, 제약 | 층·코드로 254개, 형상으로 7개 대응. 옥상 3R05·3R06 미대응. 설비 위치 미지정 0, 빈 구역 0, 시연 6개 경로 누락 0. 관계 중복과 NULL 거부 |
| 7~8일 · P02, P04, P10 | B59 겨울 구간 생성, HTTP 적재 및 별도 테이블 재적재 | 187태그 × 43,200분 = 8,078,400건. 계측점 태그 누락·무자료 태그·중복 분 모두 0. 4 kW를 15분간 분배해 DB 합계 1 kWh. 재생 전후 모든 배열과 태그별 집계 일치 |
| 9~10일 · P02, P06, P08 | 실별 전용 계량, 같은 태그로 가는 두 경로, 순환·공유, 공조·야간 규칙 | AHU-02 하위 61구역 81실. 경고 3건, 정상 대조군 오검출 0건. 재귀 SQL과 TAG를 두 쿼리로 분리해 원본과 일치. 단일 조인 오류 2362 |
| 11~12일 · P04, P05 | Playwright 실제 클릭, 연속 선택, MQTT 재시작, 실시간 차트 | WebGL에서 2D20 클릭 결과 GUID가 IFC와 일치. 201호 → 202호 → 탕비실의 최종 선택은 2C22. 가상 12:00·12:01·12:02에 각 187건, 총 561건. 화면과 규칙 입력이 2분에서 3분으로 갱신. 고정 조회 마지막 시각은 11:59 |
| 13~15일 · P03, P09 | TEXT·VECTOR·HYBRID, 계측기 상태, 자연어, SQL, TQL, 장애 | 20개 별칭 모두 HYBRID_SEARCH 자체 Top-1 일치. 전력 순위 31건 전부 독립 계산과 일치. 옥상 6실은 비교 대상 0. 모호한 질문 409, 범위 외 422. 모델 종료 시 D 503, A~C 정상. 두 TQL 차트 렌더링 확인 |

### 공간·설비 대응

| 원본 | 대상 | 수량 |
|---|---|---:|
| 건축 IfcBuilding / IfcBuildingStorey / IfcSpace | bot:Building / Storey / Space | 1 / 3 / 269 |
| HVAC 유닛 / 풍량 조절기 / 급기 단말 | brick:AHU / VAV / Terminal_Unit | 2 / 115 / 440 |
| 급기 단말 담당 실을 VAV별로 묶은 구역 | brick:HVAC_Zone | 115 |
| 합성 계량기 / 계측점 | 전력·수도 계량기 / 센서 | 39 / 187 |

노드 1,171개, 관계 1,721개, 검색 벡터 390개다. 건축 269개의 GUID 집합을 IFC, 배치 파일, DB와 대조했다. 변환기는 AHU에서 하류로 진행하고 [독립 시험](../checks/ifc.py)은 각 단말에서 상류 포트를 따라간다. 두 공조기 115개 구역의 실 집합이 일치했다. HVAC의 437개 단말은 실 컨테이너를 사용하고, 층에만 연결된 3개 단말은 1AC1로 매핑됐다. `.cache/data/report.json`, `space_match.csv`, `point_list.csv`에 상세 근거를 생성한다.

### 경고와 순위

| 구분 | 입력과 독립 대조 결과 |
|---|---|
| B | 12월 15일 13~18시 61구역 × 30개 10분 평균을 원시 분 데이터와 대조했다. VAV-78은 자기 구역을 제외한 평균 대비 +3 °C다. 2D20·2D21이 공유하는 **한 구역**의 경고다. 다른 114개 구역에는 경고가 없다. |
| C | 12월 15일 22시부터 16일 06시까지 재실 0. 2C22 시간당 최소 36 L, 총 288 L. 1A03 야간 평균 약 0.485165 kW, 직전 7개 야간의 평균 약 0.194066 kW. 37개 판정에서 경고 2건·정상 35건이다. |
| 경계 | 19,999·20,000·20,001 mL는 정상·경고·경고. 02시 시작과 재실 1분은 경고 없음. 1분 누락과 기저부하 0은 UNKNOWN. 면적 0은 비교에서 제외했다. |
| D | 1·2층 263실 중 전력 서브미터가 없는 232실을 제외했다. [독립 계산](../checks/clinic.py)은 건축 IFC의 면적과 B59의 원본 15분 kW를 직접 읽어 kWh로 적분한다. 2D20과 2B8이 약 1.3063 kWh/m²로 공동 1위다. 동점 표시 순서는 node_id 오름차순이다. |

### 실행 계획과 시간

같은 장비에서 개별 요청을 관측한 값이다. 응답 시간 보증이나 부하 시험 결과로 사용하지 않는다.

- B 결합 SQL의 계획에는 RECURSIVE CTE RESULT, NESTED LOOP JOIN, TAG READ (MIN), VOLATILE FULL SCAN이 나타났다. 실제 실행은 약 3 ms에 오류 2362로 종료했다. 분리 조회의 TAG 계획은 이름 조건과 VOLATILE INDEX SCAN을 사용했다. API 전체 약 203 ms, 별도 요청 trace에서 구역 조회 6 ms·TAG 집계 102 ms였다.
- 야간 판정의 공간 조회 36 ms, 시간 집계 291 ms와 19 ms를 관측했다. D의 예시 질문에서 Qwen 612 ms, 두 층 임베딩 110·113 ms, 하이브리드 검색 16·15 ms였다.
- 시간 ROLLUP은 121태그만 반환했다. 누락 시 10분 ROLLUP을 병합한 결과를 원본과 비교했다. [BIM-004](test-issues.md#bim-004)에 결과가 있다.

## Energy Tree

| 시험 | 실제 확인 결과 |
|---|---|
| ET01~02 | Bobcat·Fox 173개 건물, 422개 계량기, 618개 계층 노드, 시간별 관측 6,942,045건. 422개 계량기의 CSV·NPY·NPZ·TAG별 관측 수와 합계가 일치했다. 2017년 첫 168시간 전체 전력량 3,234,570.7686 kWh = Bobcat 98,102.9186 + Fox 3,136,467.85. 두 사이트의 Education을 구분하고 7개 경로의 시간별 수량·값·기대 태그를 CSV와 대조했다. 전체 약 1.3초, 말단 약 0.02초였다. |
| ET03~05 | 0·3·7시의 10·16·24에 LINEAR MAX GAP 3h 적용. 1·2시는 12·14, 4~6시는 NULL. 보간 합 76, 원본과 0 대입 합 50. EXPECT KEYS로 미수집 키를 포함한 16행 확인. 극값 동률, 실제 0, 첫 값, 큰 수·작은 수 KSUM 대조 |
| ET06~07 | 2016년 8,784개와 2017년 8,760개 각 422행. 1,024·1,025개 허용, 8,785개 거부. 첫 주, stride 24, 마지막 원소, 전체 연도 슬라이스와 마스크 확인. [10,NULL,30]의 마스크는 0x05. 범위 밖 ARRAY_AT 오류 확인 |
| ET08 | 연간 NPY·NPZ의 모든 레코드를 Python에서 대조했다. 구조화 배열의 DB 직접 투영은 오류 2848. JSONL로 적재하고 계량기 5의 두 해를 슬롯별로 COPY한 NPY와 NPZ 총 4개를 READ와 NumPy로 검증했다. 값·NULL·슬롯·합계 일치. 잘못된 NPZ 멤버와 기존 경로 덮어쓰기는 거부됐다. |
| ET09 | Chromium에서 5단계 클릭, 연속 클릭, 연도 전환, NPY 다운로드와 TQL 두 화면의 canvas를 확인했다. |

## 다시 시험하기

[설치 및 MQTT 두 분 준비](../README.md)를 먼저 수행한다. 아래 명령은 저장소 루트에서 실행한다.

```bash
source .cache/venv/bin/activate
bash checks/run.sh
bash checks/plans.sh
python -m checks.replay
python -m checks.browser --mqtt
bash checks/outage.sh
python -m checks.clinic
```

`checks/run.sh`는 임시 테이블을 만들어 공유·순환·집계·배열 경계를 시험하고 종료 시 삭제한다. 호환성 탐침에서 오류 2362, 2848이 출력되는 이유는 원래 구문의 실패를 보존하기 위해서다. `checks/plans.sh`는 설치 시 사용한 BEMS_DB_PASSWORD 환경 변수가 필요하다. `--mqtt`는 가상 시각을 한 분 전진시킨다. `checks/outage.sh`는 이 데모의 전용 모델 프로세스만 종료하고 재시작한다.

[공간 분석](screens/clinic.png) · [공조 영향](screens/ahu.png) · [자연어 순위](screens/rank.png) · [Energy Tree](screens/energy.png) · [TQL](screens/tql.png)
