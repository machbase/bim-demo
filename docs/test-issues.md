# BIM 데모 시험 이슈 목록

[개발 설계서](design.md) 9절의 패키지 호환성 시험, 시나리오 시험과 [Energy Tree](energy-tree.md) ET01~ET09에서 발생한 문제를 관리한다. 날짜는 한국 시간 기준이다. 실행하지 않은 시험과 확인 전의 위험을 제품 결함으로 집계하지 않는다.

Energy Tree 이슈에는 시험 ID, 사이트·계량 종류·연도, 선택 경로와 시간 범위를 기록한다. 해당하는 경우 FILL 정책과 기대 키, ARRAY 길이·슬라이스 바인드·마스크, 파일 형식과 재조회 차이를 첨부한다.

## 이슈 현황

| ID | 발견일 | 시험 | 분류 | 현상과 영향 | 상태 |
|---|---|---|---|---|---|
| [BIM-001](#bim-001) | 2026-12-16 | P01 | 환경 | 초기 실행 환경에서 Neo 명령 차단 | 종결 |
| [BIM-002](#bim-002) | 2026-12-16 | P10 | 데이터 | B59 후보 구간 누락과 온도 단위 불일치 | 구간 변경, 온도 단위 가정 |
| [BIM-003](#bim-003) | 2026-12-16 | P02·P08·ET02 | 빌드 호환성 | 재귀 CTE와 TAG를 한 문장에 사용하면 2362 | 두 단계 조회, 원인 미확인 |
| [BIM-004](#bim-004) | 2026-12-16 | A·P04 | 시험 절차 | 시간 ROLLUP 완료 전에 조회해 66태그가 보이지 않음 | 동기화 후 정상, 종결 |
| [BIM-005](#bim-005) | 2026-12-16 | ET06·08 | 빌드 호환성 | NPY·NPZ의 구조화 연간 배열 투영 오류 2848 | JSONL 경유, 원인 미확인 |
| [BIM-006](#bim-006) | 2026-12-16 | ET05·07 | SQL | ARRAY_SLICE 바인드와 중첩 KSUM의 타입 오류 2037 | 명시적 형변환 적용 |
| [BIM-007](#bim-007) | 2026-12-16 | D·P09 | 데모 코드 | 의도 오분류와 동률 단독 1위 표시 | 수정 후 재시험 통과 |
| [BIM-008](#bim-008) | 2026-12-16 | ET01 | CSV 적재 | 부모의 빈 문자열 저장 오류 2233 | 비계량기 필드 표시값 적용 |
| [BIM-009](#bim-009) | 2026-12-16 | P01 | 프록시 | UI 시작 경로 301 이후 404 | 명시적 경로 등록 후 통과 |

공통 환경은 [검증 보고서](verification.md)의 Linux x64 및 Neo CI 49454285161이다. 원인 미확인 항목은 이 빌드에서 관측한 동작이다. 엔진 수정 여부와 재현 범위는 별도 확인이 필요하다.

## BIM-001

최초 준비 환경에서는 권한 상승이 필요한 런타임 명령이 실행 전에 거부됐다. 사용자가 지정한 독립 개발 저장소와 전용 데이터 디렉터리에서 패키지 해시와 기동, JSH 배포, SQL과 화면을 확인해 종결했다.

## BIM-002

B59 ele.csv의 2018-11-12 정오부터 30일간 필요한 2,880개 표본 중 1,806개만 있었다. [변환기](../loader/prepare_b59.py)는 2019-01-14 정오부터 2월 13일 정오를 선택해 전력 15분·재실 1분·온도 10분 원본의 시간축을 확인한다. 원본 설명표의 °F와 달리 실내 로거 수치가 22 근처다. 0~85까지 변한 채널 1을 제외하고 나머지 15개를 섭씨로 가정했다. 원저자 확인 전까지 절대 온도는 시연용이다.

## BIM-003

**중첩과 재귀를 분리한 시험.** [check_cte](../checks/compatibility.py)는 건물 4 아래의 계량기 5를 사용한다. 기존 tree.sql의 `subtree, meters`는 하나의 WITH 절에 순서대로 선언한 다중 CTE다. 다음과 같이 CTE 본문 안에 WITH를 선언하는 중첩도 별도로 시험했다.

| 실제 실행한 형태 | 결과 |
|---|---|
| 일반 CTE 안에 일반 WITH를 중첩하고 ET_USAGE와 조인 | BDG2.M5 원본과 같은 12,124건 |
| 일반 CTE 안에 재귀 WITH를 중첩하고 계층만 조회 | 건물 1개와 계량기 4개 |
| 재귀 CTE와 ET_NODE(TRANSACTION) 조인 | 계량기 5 한 건 |
| 재귀 CTE 하나와 ET_USAGE(TAG) 조인 | MACHCLI-ERR-2362 |

다음 SQL은 중첩이나 ROLLUP 없이 같은 오류를 재현한다. 같은 재귀 결과를 TAG의 IN 서브쿼리에 사용하거나 집계 없이 TAG 값을 한 행만 조회해도 오류가 발생했다. 해당 빌드에서 확인한 실행 조건이며 엔진 내부 원인은 미확인이다.

```sql
WITH RECURSIVE r(i,tag) AS (
    SELECT node_id,tag_name FROM ET_NODE WHERE node_id=4
    UNION ALL
    SELECT n.node_id,n.tag_name FROM ET_NODE n,r WHERE n.parent_id=r.i
)
SELECT COUNT(*) FROM r,ET_USAGE d WHERE r.tag=d.name AND r.i=5;
```

[공조 결합 SQL](../sql/templates/impact_join.sql)에 AHU ID 2000과 2026-12-15 13~18시를 지정하면 EXPLAIN은 가능하고 실행은 MACHCLI-ERR-2362로 종료한다. [Energy Tree 결합 SQL](../sql/templates/tree.sql)도 전체 노드, electricity, 2017년 1월 1일 24시간에서 같다. 리터럴과 바인드 모두 재현했다. [재귀 SQL 원고](https://github.com/machbase/machbase/blob/703419a5999c50ccb45b445d495f059c809305c2/content/dbms/ai-search-graphrag/recursive-sql.kr.md)를 기준으로 결합 가능 여부를 시험했다.

`bash checks/plans.sh`로 실행 계획을 비교한다. 배포 API는 재귀 결과에서 고유 이름을 얻어 TAG의 이름 조건에 전달한다. [호환성 시험](../checks/compatibility.py)에서 구역별 10분 평균과 [계층 시험](../checks/energy.py)에서 시간별 수량·합계를 독립 대조했다. 결합 SQL은 실행 결과가 없어 두 SQL 사이의 성능 배수나 결과 동등성을 주장할 수 없다.

## BIM-004

**종결 · 집계 완료 확인 누락.** 기존 적재기는 HTTP 전송 후 10초만 기다렸다. 시간 ROLLUP의 기동 주기는 3,600초였고 최초 조회 시 아직 처리할 원본이 남아 있었다. 같은 장비에서 재적재나 REBUILD 없이 [ROLLUP_FORCE](https://github.com/machbase/machbase/blob/703419a5999c50ccb45b445d495f059c809305c2/content/dbms/reference/sql/syntax/execute-procedure-syntax.kr.md#rollup-force)만 실행해 정상 결과를 확인했다. 제품 결함 집계에서 제외한다.

| 같은 인스턴스의 관측값 | 강제 처리 전 | 강제 처리 후 |
|---|---:|---:|
| SEC / MIN 처리 END_RID | 각 8,078,961 | 각 8,078,961 |
| HOUR 처리 END_RID | 5,242,880 | 8,078,961 |
| HOUR 소스 처리 차이 | 2,836,081 | 0 |
| 고정 24시간의 태그 수 | 121 | 187 |
| 시간 집계 행 수 | 2,904 | 4,488 |
| CLINIC.F2.Z-VAV-77.TEMP 시간 집계 | 0 | 24 |

END_RID는 MQTT 561건을 포함한 전체 처리 위치다. 고정 24시간은 2026-12-15 12시 이상 16일 12시 미만 KST로 제한했다. 직접 조회한 4,488개 시간 버킷 모두 60분씩 총 269,280개 원본 표본을 포함한다. 10분 버킷 26,928개와 시간 버킷 모두 태그·시각·표본 수·합계·최댓값을 변환 원본과 대조했다.

```sql
EXEC ROLLUP_FORCE(_BEMS_DATA_ROLLUP_SEC);
EXEC ROLLUP_FORCE(_BEMS_DATA_ROLLUP_MIN);
EXEC ROLLUP_FORCE(_BEMS_DATA_ROLLUP_HOUR);
```

[적재기](../loader/neo.py)는 원본 행 수를 먼저 확인하고 [단계별 처리 차이](../sql/templates/rollup_gap.sql)가 남은 경우에만 해당 테이블에 위 순서로 실행한다. 각 단계의 소스 TABLE_END_RID와 V$ROLLUP.END_RID가 같아야 다음 단계의 검증으로 넘어간다. `python -m checks.compatibility`는 API의 10분 병합을 거치지 않고 DB 결과를 검증한다. 실시간으로 수집하는 동안에는 확인 이후에도 새 행이 들어올 수 있어 고정 데이터 검증은 송신을 멈춘 상태에서 수행한다.

## BIM-005

[구조화 연간 파일 조회 SQL](energy-tree.md#44-연간-곡선-파일과-array)로 Bobcat·Fox 2016년의 8,784개 DOUBLE 필드를 읽으면 NPY와 NPZ 모두 MACHCLI-ERR-2848, projection value is missing을 반환했다. NaN이 없는 동일 길이 NPY에서도 재현됐다. 적재기는 두 파일을 비교한 뒤 NPY에서 결측을 JSON null로 바꿔 JSONL READ를 수행한다. 두 해 모두 원래 길이로 저장했다. 슬롯별 스칼라 열로 COPY한 파일은 두 형식 모두 READ로 재조회됐다.

## BIM-006

숫자 바인드로 `ARRAY_SLICE([1,2,3],?,?)`를 실행하면 인자 타입 오류가 발생했다. 위치 인자에 `CAST(? AS LONG)`을 적용했다. 집계 결과 KSUM을 외부 ARG_MAX의 비교 값에 사용했을 때도 2037이 발생해 `CAST(KSUM(value) AS DOUBLE)`을 적용했다. [배포 쿼리](../jsh/energy_tree.js)로 두 연도와 stride 1·24 및 극값을 대조했다.

## BIM-007

Qwen이 면적당 전력 질문을 SPACE_POINTS로 분류한 사례가 있었다. 기간·전력·면적 표현을 확인해 지원 템플릿으로 제한하고 원래 예측과 선택 결과를 trace에 남긴다. 독립 계산에서 2D20과 2B8은 허용 오차 안에서 같았지만 초기 정렬은 2B8만 1위로 표시했다. 오차 이내는 같은 순위를 부여하고 ID로 표시 순서를 고정했다. [질문 및 순위 시험](../checks/clinic.py)으로 확인했다.

## BIM-008

계량기 위쪽 노드의 빈 meter_kind·tag_name을 READ(CSV)로 저장할 때 MACHCLI-ERR-2233이 발생했다. TRANSACTION용 CSV에서만 해당 필드에 하이픈을 기록하고 kind가 METER인 행만 집계한다. 618노드 중 422개가 말단으로 확인됐다.

## BIM-009

프록시를 거쳐 `/web/services/bems/ui/`를 열었을 때 경로가 `ui/ui/`로 바뀌어 404가 발생했다. JSH에 내부 경로 `/ui`와 `/ui/`를 모두 등록하고 같은 HTML을 반환한다. 배포 후 Chromium에서 프록시로 3D·차트·다운로드를 확인했다.

## 기록 방법

새 이슈는 다음 번호로 현황 표에 한 줄을 추가하고 같은 ID의 제목 아래에 상세 내용을 적는다. 동일 조건에서 다시 발생하면 기존 기록에 재시험 결과를 추가한다. 분류는 환경, 데이터, 데모 코드, Neo, DBMS, 매뉴얼 중에서 고르며, 확인 전에는 원인 미확인으로 둔다.

| 기록 항목 | 남길 내용 |
|---|---|
| 식별과 영향 | ID, 발견일, 시험 번호 또는 시나리오, 막힌 동작과 사용자에게 보이는 영향 |
| 환경 | OS·아키텍처, Neo 빌드·엔진, 데모 리비전, 데이터 버전·시드·기준 시각 |
| 재현 | 최소 데이터, 순서, SQL·바인드 또는 API 요청, 필요하면 저장소의 재현 파일 링크 |
| 판정 근거 | 매뉴얼 절 또는 설계 기준, 기대값과 실제값, 오류 코드와 민감 정보를 제거한 출력 |
| 조치 | 확인된 원인, 우회책, 수정 파일과 변경 근거, 관련 이슈가 있으면 링크 |
| 재시험 | 날짜, 대상 버전, 원래 재현 조건과 영향받는 시나리오의 결과, 남은 제약 |

상태는 접수 → 분석 중 → 재시험 대기 → 종결 순으로 갱신한다. 실행할 수 없으면 차단 사유와 해제 조건을 적는다. 재시험에서 실패하면 분석 중으로 돌린다. 해결된 항목도 재현 조건과 결과를 보존한다.
