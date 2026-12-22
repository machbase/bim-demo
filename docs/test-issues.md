# BIM 데모 시험 이슈 목록

2026-12-22 KST · Linux x86-64 · [Neo CI 50766201477](https://github.com/machbase/neo-server/actions/runs/50766201477) · `1dbde5e1` · v8.7.5-snapshot · dev-9.0-rc1 Standard

이전 [CI 49454285161의 시험 기록](https://github.com/machbase/bim-demo/blob/9a96e83f8d1703735272b87861bcc30ef2350d8b/docs/test-issues.md)에서 SQL·HTTP·프록시 관련 6건의 원래 실패 조건을 재시험했다. **4건은 해소됐고 2건은 재현됐다.** 두 빌드의 표시 버전은 같으므로 실행 번호와 해시로 구분한다. 해소 판정은 이 장비에서 아래 입력과 기대값이 일치했다는 뜻이다.

[Linux 시험 결과](verification.md) · [개발 설계서와 해시](design.md) · [Energy Tree](energy-tree.md)

| ID | 이전 빌드에서 관측한 현상 | 이번 판정 | 이번 빌드의 근거 |
|---|---|---|---|
| [BIM-003](#bim-003) | 재귀 CTE와 TAG 결합 2362 | **해소** | 12,124건, 공조 1,830행, 계층 24시간의 값 일치 |
| [BIM-005](#bim-005) | NPY·NPZ 배열 필드 투영 2848 | **해소** | 두 해 × 두 형식 × 422개 계량기 직접 READ |
| [BIM-006](#bim-006) | 숫자 바인드와 중첩 집계 2037 | **해소** | ARRAY_SLICE와 KSUM → ARG_MAX 모두 CAST 없이 성공 |
| [BIM-008](#bim-008) | CSV 빈 문자열 적재 2233 | **해소** | 618행 전 필드 일치. 196개 상위 노드에 빈 문자열 유지 |
| [BIM-009](#bim-009) | JSH 프록시의 UI 경로 중복 | **재현** | 301 → `/web/services/bems/ui/ui/` → 404. 두 경로를 등록하면 200 |
| [BIM-010](#bim-010) | 가변 ARRAY 직접 반환 2848 | **재현** | HTTP의 오류가 `MACHCLI invalid ARRAY payload size`로 변경. 스칼라 반환 성공 |
| [BIM-004](#bim-004) | 완료 전 시간 ROLLUP 조회 | 종결 유지 | 강제 처리 후 미처리 차이 0, 시간 4,488개와 10분 26,928개 일치 |
| [BIM-007](#bim-007) | 질문 분류와 동점 순위 | 종결 유지 | 20개 별칭 정답, 31개 실 순위 일치, 2D20·2B8 공동 1위 |
| [BIM-001](#bim-001) | 개발 환경 실행 권한 | 종결 유지 | 패키지 검증부터 기동·적재·실제 브라우저까지 통과 |
| [BIM-002](#bim-002) | Building 59의 온도 단위 | 원자료 확인 필요 | 겨울 30일 전력 2,880개 확보. 실내 온도 15개 채널은 여전히 섭씨로 가정 |

## 재현 및 판정 방법

[README](../README.md)에 따라 데모를 설치하고 MQTT로 2분치 데이터를 전송한다. 시뮬레이터가 멈춘 상태에서 아래 명령을 실행한다.

```bash
source .cache/venv/bin/activate
python -m checks.compatibility
python -m checks.energy
python -m checks.browser
```

[호환성 시험](../checks/compatibility.py)은 해소된 구문이 다시 실패하거나 값이 어긋나면 중단한다. BIM-010은 알려진 오류를 `OPEN`으로 표시하며 응답 성공 시에는 배열 값을 대조한다. [공간 시험](../checks/clinic.py)과 [계층 시험](../checks/energy.py)은 실제 앱 결과를 원자료와 대조한다. BIM-009의 단일 경로 대조 시험은 아래와 같이 서비스 설정을 바꿔 별도로 수행했다.

## BIM-003

중첩 CTE와 자기 참조 재귀 CTE를 구분했다. 일반 WITH를 중첩해 TAG에 연결한 경우 12,124건, 일반 CTE 안의 재귀 WITH로 계층만 읽은 경우 5행, 재귀 결과와 TRANSACTION 조인은 1건으로 기존과 같았다. 다음 단일 재귀 CTE의 TAG 조인은 과거 2362에서 이번에 **12,124건**으로 바뀌었다. 같은 계량기를 직접 지정한 결과 및 재귀 결과를 IN에 넘긴 결과와 같다. 집계 없이 한 행만 읽는 문장도 성공했다.

```sql
WITH RECURSIVE r(i,tag) AS (
    SELECT node_id,tag_name FROM ET_NODE WHERE node_id=4
    UNION ALL
    SELECT n.node_id,n.tag_name FROM ET_NODE n,r WHERE n.parent_id=r.i
)
SELECT COUNT(*) FROM r,ET_USAGE d WHERE r.tag=d.name AND r.i=5;
```

- [공조 결합 SQL](../sql/templates/impact_join.sql)에 AHU ID 2000과 2026-12-15 13~18시를 지정했다. 61구역 × 30개 구간의 ID·시각·온도를 대조했다. 1,830개 평균이 원시 분 데이터 및 앱의 두 단계 조회와 일치했다.
- [Energy Tree 결합 SQL](../sql/templates/tree.sql)에 전체 노드, electricity, 2017-01-01 첫 24시간을 지정했다. 시간별 보고 수와 합계가 172대의 연간 배열에서 구한 값과 일치했다. 앱에서 관측 합계에 이 SQL을 사용한다. 결측 확인용 계량기 목록은 별도로 조회한다.
- 두 결합 SQL 모두 바인드와 리터럴 결과가 같았다. 실행 계획과 실측 시간은 [검증 결과](verification.md)에 기록했다.

## BIM-005

기존 `projection value is missing` 오류가 발생했던 [구조화 파일 조회](energy-tree.md#44-연간-곡선-파일과-array)를 재실행했다. 2016년 8,784칸과 2017년 8,760칸을 NPY와 NPZ에서 직접 읽었다. 네 파일의 1,688개 레코드에서 계량기 ID, 길이, 모든 칸의 유효 마스크 및 첫 원소가 NumPy와 일치했다. 별도 시험 테이블로 네 파일의 INSERT도 확인했다.

[적재기](../loader/annual.py)는 JSONL 변환을 제거하고 2016년은 NPY, 2017년은 NPZ의 `annual` 멤버에서 직접 적재한다. 두 해의 DB 저장 행 수는 각 422개다. 8,785개 원소를 쓰는 별도 상한 초과 시험에서 발생하는 2848은 의도한 거부다.

## BIM-006

`ARRAY_LENGTH(ARRAY_SLICE([1,2,3],?,?))`에 0과 2를 전달하면 2가 나온다. 실제 앱에서 시작 위치·개수·간격을 직접 전달해 두 연도와 stride 1·24를 확인했다. `ARG_MAX(bucket,v)` 등에 서브쿼리의 `KSUM(value) AS v`를 전달한 결과도 DOUBLE 변환 대조군과 일치했다. 계량기 5의 2017년 첫 주 최대 시각은 1월 2일 16시, 최소는 1월 3일 03시, 관측 합계는 2,891.7498 kWh다.

## BIM-008

`tree.csv`의 상위 196개 노드에서 `meter_kind`와 `tag_name`을 빈 문자열로 저장했다. `INSERT INTO ET_NODE SELECT * FROM READ(…,'format=csv','header=true')` 실행 후 618행을 원래 계층과 필드별로 비교했다. 하이픈 대체 처리를 삭제했다.

## BIM-009

시험용으로 배포한 [서비스](../jsh/service.js)에서 UI 경로 등록 부분만 바꾸고 매번 bems를 재시작했다. 같은 Neo 프록시에 GET을 보내 리디렉션을 추적했다.

| JSH 내부 등록 | 외부 `/web/services/bems/ui/` | 외부 `/web/services/bems/ui/demo.html` |
|---|---|---|
| `server.static("/ui", base + "web")` | 301 → `/web/services/bems/ui/ui/` → 404 | 200 |
| 시작 HTML에 `/ui/`만 등록 | 같은 경로로 301 → 404 | 200 |
| 시작 HTML에 `/ui`와 `/ui/` 모두 등록 | 200, 리디렉션 없음 | 200 |

마지막 설정을 복원한 뒤 Chromium에서 공간 분석·질문·Energy Tree·다운로드를 확인했다. 어느 계층에서 경로가 중복되는지 내부 원인은 확정하지 않았다.

## BIM-010

Neo의 `POST /db/query`로 다음 문장을 한 번에 하나씩 실행했다.

```sql
SELECT [1,2,3];
SELECT ARRAY_SLICE([1,2,3],0,2);
SELECT ARRAY_LENGTH(ARRAY_SLICE([1,2,3],0,2)),
       ARRAY_AT(ARRAY_SLICE([1,2,3],0,2),0),
       ARRAY_AT(ARRAY_SLICE([1,2,3],0,2),1);
```

| 조회 조건 | CI 50766201477의 실제 응답 |
|---|---|
| 배열 리터럴 직접 반환 | `[1,2,3]` |
| 리터럴의 슬라이스 직접 반환 | `MACHCLI invalid ARRAY payload size` |
| 같은 슬라이스의 길이와 원소 | 2, 1, 2 |
| `ET_ANNUAL`에서 `curve_id=52016`의 `curve` 또는 `ARRAY_SLICE(curve,0,2)` 반환 | 둘 다 `MACHCLI invalid ARRAY payload size` |
| 위 슬라이스의 길이와 원소 | 2, 71.0001, 71.5 |

이전 2848과 메시지가 달라졌지만 결과 배열을 받을 수 없다는 현상은 남았다. 파일 없이도 재현되므로 BIM-005와 별개로 관리한다. [차트 API](../jsh/energy_tree.js)는 길이·마스크와 개별 측정값을 스칼라로 조회한다. 판정 범위는 이 빌드의 Neo HTTP 경로다.

## BIM-002

**B59 원본 구간과 온도 단위**

B59 ele.csv의 2018-11-12 정오부터 30일간 필요한 2,880개 표본 중 1,806개만 있었다. [변환기](../loader/prepare_b59.py)는 2019-01-14 정오부터 2월 13일 정오를 선택해 전력 15분·재실 1분·온도 10분 원본의 시간축을 확인한다. 원본 설명표의 °F와 달리 실내 로거 수치가 22 근처다. 0~85까지 변한 채널 1을 제외하고 나머지 15개를 섭씨로 가정했다. 원저자 확인 전까지 절대 온도는 시연용이다.

## BIM-004

**시간 ROLLUP 완료 확인**

2026-12-22에 SEC → MIN → HOUR 순으로 강제 처리했다. MQTT 4분 748건을 포함한 최종 처리 위치는 세 단계 모두 8,079,148이었다. 고정 24시간의 원본 269,280개와 모든 버킷이 다시 일치했다.

**2026-12-16 최초 조사 기록.** 기존 적재기는 HTTP 전송 후 10초만 기다렸다. 시간 ROLLUP의 기동 주기는 3,600초였고 최초 조회 시 아직 처리할 원본이 남아 있었다. 같은 장비에서 재적재나 REBUILD 없이 [ROLLUP_FORCE](https://github.com/machbase/machbase/blob/703419a5999c50ccb45b445d495f059c809305c2/content/dbms/reference/sql/syntax/execute-procedure-syntax.kr.md#rollup-force)만 실행해 정상 결과를 확인했다. 제품 결함 집계에서 제외한다.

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

## BIM-007

**자연어 질문 분류와 공동 순위**

Qwen이 면적당 전력 질문을 SPACE_POINTS로 분류한 사례가 있었다. 기간·전력·면적 표현을 확인해 지원 템플릿으로 제한하고 원래 예측과 선택 결과를 trace에 남긴다. 독립 계산에서 2D20과 2B8은 허용 오차 안에서 같았지만 초기 정렬은 2B8만 1위로 표시했다. 오차 이내는 같은 순위를 부여하고 ID로 표시 순서를 고정했다. [질문 및 순위 시험](../checks/clinic.py)으로 확인했다.

## BIM-001

**개발 환경의 실행 권한**

최초 준비 환경에서는 권한 상승이 필요한 런타임 명령이 실행 전에 거부됐다. 사용자가 지정한 독립 개발 저장소와 전용 데이터 디렉터리에서 패키지 해시와 기동, JSH 배포, SQL과 화면을 확인해 종결했다.

## 기록 방법

새 이슈는 발견일과 함께 해당 분류의 현황 표에 다음 번호로 한 줄을 추가하고 같은 ID의 제목 아래에 상세 내용을 적는다. 동일 조건에서 다시 발생하면 기존 기록에 재시험 결과를 추가한다. 분류는 환경, 데이터, 데모 코드, Neo, DBMS, 매뉴얼 중에서 고르며, 확인 전에는 원인 미확인으로 둔다.

| 기록 항목 | 남길 내용 |
|---|---|
| 식별과 영향 | ID, 발견일, 시험 번호 또는 시나리오, 막힌 동작과 사용자에게 보이는 영향 |
| 환경 | OS·아키텍처, Neo 빌드·엔진, 데모 리비전, 데이터 버전·시드·기준 시각 |
| 재현 | 최소 데이터, 순서, SQL·바인드 또는 API 요청, 필요하면 저장소의 재현 파일 링크 |
| 판정 근거 | 매뉴얼 절 또는 설계 기준, 기대값과 실제값, 오류 코드와 민감 정보를 제거한 출력 |
| 조치 | 확인된 원인, 우회책, 수정 파일과 변경 근거, 관련 이슈가 있으면 링크 |
| 재시험 | 날짜, 대상 버전, 원래 재현 조건과 영향받는 시나리오의 결과, 남은 제약 |

상태는 접수 → 분석 중 → 재시험 대기 → 종결 순으로 갱신한다. 실행할 수 없으면 차단 사유와 해제 조건을 적는다. 재시험에서 실패하면 분석 중으로 돌린다. 해결된 항목도 재현 조건과 결과를 보존한다.
