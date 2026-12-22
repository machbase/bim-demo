# 07. 건물 에너지 계층 롤업 — Energy Tree

**전체 → 사이트 → 용도 → 건물 → 계량기**를 클릭할 때마다 선택 범위에 속한 계량기의 시간별 사용량과 합계가 바뀐다. 계량기 두 개를 선택하거나 한 계량기의 연도를 바꾸면 1년치 부하 곡선을 나란히 비교할 수 있다.

[개발 설계서](design.md)의 필수 추가 시나리오다. 같은 Linux x64 Neo 패키지와 JSH 서비스, ECharts, 실행 SQL 보기를 사용한다. Clinic과 BDG2는 서로 다른 건물 집합이므로 별도 탭과 `ET_` 테이블을 사용한다. 시간 단위 원자료를 계층에 따라 더하는 기능과 연간 ARRAY 비교 기능을 각각 검증한다.

## 1. 시연 화면과 범위

- 상단에 연도·기간·계량 종류와 현재 경로를 표시한다. 기본값은 2017년 전력량(kWh)이다. 왼쪽 트리에는 하위 계량기 수와 기간 내 관측된 계량기 수를 함께 표시한다. 전체 선택 시에도 대상은 가져온 사이트에 한정한다.
- 오른쪽 위에는 관측 합계, 유효 시간 수와 기대 시간 수, 최대·최소 사용 시각, 첫 유효값을 표시한다. 같은 시각에 일부만 관측되면 ‘부분 합계’, 하나도 없으면 ‘미관측’으로 표시한다. 계량 종류가 다른 값은 별도 계열로 나누고 태양광 발전량은 소비량과 구분한다.
- 오른쪽 아래에는 계량기별 결측 표시와 시간별 합계 차트를 둔다. ‘원본’, ‘단기 보간’, ‘0 가정’ 전환 시 **관측 합계는 고정**하고 비교 곡선과 보정 합계만 바꾼다. 범례와 툴팁에서 실측 0, 결측, 보간값, 가정값을 구분한다.
- ‘연간 비교’는 동일한 계량 종류의 두 곡선에 대해 전체 연도, 선택 주간, 같은 요일·시각을 보여 준다. 원본 ARRAY의 유효성 마스크를 사용한다. 결측을 선으로 연결하지 않는다.
- 범위는 BDG2 사이트 1~3곳과 2016·2017년이다. 사이트 간 실제 동시 최대수요, 요금 산정, 예측, Clinic 공간과의 임의 대응은 다루지 않는다.

## 2. 데이터 선정과 시간축

[Building Data Genome 2 v1.0](https://zenodo.org/records/3887306)은 1,636개 건물, 3,053개 계량기의 2016~2017년 시간 자료다. 시연에는 Zenodo의 CC BY 4.0 배포본을 기준으로 사용하고 화면과 내보내기 설명에 Miller 외, [원 논문](https://doi.org/10.1038/s41597-020-00712-x), 데이터 DOI `10.5281/zenodo.3887306`, 라이선스와 가공 내용을 표시한다. [GitHub 기본 브랜치의 LICENSE](https://github.com/buds-lab/building-data-genome-project-2/blob/9b97ccbe90096aff42ed4fd6493bf7ae692d7118/LICENSE)는 ShareAlike로 표기되어 있으므로 출처를 혼용하지 않는다.

기본 사이트는 현지 시간대가 같은 Bobcat과 Fox다. [v1.0 메타데이터](https://github.com/buds-lab/building-data-genome-project-2/blob/3d0cbaf7ba281029ce04887503ab56f3c8344575/data/metadata/metadata.csv)에서 건물 수와 계량 종류별 `Yes` 개수를 대조했다. 배포본의 메타데이터와 cleaned 시계열 파일 헤더를 대조했다.

| 사이트 | 건물 | 용도 | 전력 | 가스 | 수도 | 냉수 | 온수 | 태양광 | 계량기 합계 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Bobcat | 36 | 8 | 35 | 8 | 30 | 22 | 16 | 5 | 116 |
| Fox | 137 | 12 | 137 | 0 | 0 | 101 | 68 | 0 | 306 |
| 전체 | 173 | 사이트별 분리 | 172 | 8 | 30 | 123 | 84 | 5 | 422 |

예상 연간 행 수는 422 × 2 = 844개다. 유효값이 없는 해에도 전체 길이의 NULL 원소 배열을 둔다. 두 해 총 7,403,568개 시간 위치 중 실제 관측이 있는 위치만 TAG에 적재한다.

**시간축 규약.** [원자료의 시각](https://pmc.ncbi.nlm.nih.gov/articles/PMC7591488/)은 사이트 현지 시각이다. 원본의 월·일·시를 유지하는 비교용 달력 축을 만든다. 1월 1일 00시를 0번으로 하고 하루를 24칸으로 배치한다. 원본 두 사이트의 시간대는 US/Mountain이다. 공통 Neo 세션에서 같은 연·월·일·시가 나오도록 KST 고정 오프셋에 달력 숫자를 넣는다. UI에는 ‘사이트 현지 시각 기준’과 원래 `timezone`을 표시한다. API도 이 축을 사용하며 Clinic의 KST 변환을 적용하지 않는다. 실제 UTC 동시 관측으로 해석하지 않는다.

원본 시간 위치가 없으면 결측을 유지한다. 같은 계량기·시간의 중복은 입력 행과 함께 보고하고 해결 전까지 공개하지 않는다. 2016년은 8,784칸, 2017년은 8,760칸이다. 연도 간 비교는 월·일·시로 맞추고 2월 29일에 평년 쪽은 ‘해당 날짜 없음’으로 표시한다. 3월 이후를 같은 배열 인덱스로 직접 대응시키지 않는다.

## 3. 구현 단계

| 순서 | 구현 파일 | 결과와 확인 기준 |
|---|---|---|
| 1 | `loader/annual.py` | 메타데이터의 `site_id`, `primaryspaceusage`, `building_id`와 `data/meters/cleaned/*.csv`의 열 이름을 대조한다. 원본 해시, 사이트, 종류별 단위와 시간축 규약을 기록한다. |
| 2 | `loader/annual.py` | Python으로 시각 × 건물 표를 읽고 `meter_id,slot_time,reading`의 긴 CSV로 변환한다. `(building_id, meter_kind)`에 고유 계량기 ID를 부여한다. 빈 칸은 건너뛰고 0은 보존한다. |
| 3 | `sql/energy_tree/schema.sql`, `loader/annual.py` | TRANSACTION에 계층과 연간 곡선, TAG에 관측값을 적재한다. `READ(CSV)` 행 수·합계를 Python과 대조한다. |
| 4 | `loader/annual.py` | 연도별 NPY와 NPZ를 만든다. Python에서 두 형식을 대조한 뒤 2016년 NPY와 2017년 NPZ를 READ로 직접 적재한다. 같은 계량기·연도의 중복을 차단한다. |
| 5 | `sql/templates/meters.sql`, `jsh/energy_tree.js` | 재귀 범위, 원본 합계, FILL 비교, 연간 슬라이스, 파일 내보내기를 등록한다. 함수 인자 바인드의 최초 실행과 재실행 결과를 비교한다. |
| 6 | `web/app.js`, `checks/energy.py` | 클릭 연동, 연도 비교, SQL 보기, 파일 재조회와 아래 ET01~ET09를 검증한다. 실패와 실행 차단은 [시험 이슈 목록](test-issues.md)에 연결한다. |

## 4. 저장 구조와 핵심 SQL

다음 SQL은 지정 패키지에서 실행 검증할 설계안이다. `:이름`은 값 바인드다. `{IN}`과 `{OUT}`은 서버에서 읽고 쓸 수 있는 전용 디렉터리로 배포 시 치환한다. 출력은 실행마다 새 경로로 만든다.

### 4.1 계층과 시계열

```sql
CREATE TRANSACTION TABLE ET_NODE (
    node_id LONG PRIMARY KEY, parent_id LONG, kind VARCHAR(16),
    label VARCHAR(160), meter_kind VARCHAR(32), tag_name VARCHAR(80)
);
CREATE INDEX ET_PARENT ON ET_NODE(parent_id) INDEX_TYPE BTREE;
CREATE TAG TABLE ET_USAGE (
    name VARCHAR(80) PRIMARY KEY, time DATETIME BASETIME, value DOUBLE SUMMARIZED
) WITH ROLLUP;
CREATE TRANSACTION TABLE ET_ANNUAL (
    curve_id LONG PRIMARY KEY, meter_id LONG, yr INTEGER, curve DOUBLE[8784]
);
CREATE TRANSACTION TABLE ET_AXIS (yr INTEGER, slot_no INTEGER);
```

`ET_NODE`는 ROOT, SITE, USE, BUILDING, METER 순서다. 용도 키는 `(site_id, primaryspaceusage)`로 구성하고 누락된 용도는 해당 사이트의 ‘미분류’에 넣는다. 계량기 말단만 `meter_kind`와 `tag_name`을 갖는다. `meter_id`는 말단의 `node_id`와 같고 태그 이름은 `BDG2.M<id>`로 만든다. 적재기가 부모 누락, 잘못된 단계, 순환, 중복 태그 및 중복 `(meter_id, yr)`를 거부한다. `ET_AXIS`에는 해마다 0부터 연말까지 시간 번호를 한 번씩 생성한다.

```sql
SELECT c1 AS tag_name, COUNT(*) AS samples, KSUM(c3) AS observed
FROM READ('{IN}/usage.csv', 'format=csv', 'header=false')
GROUP BY c1;
```

긴 CSV 열 순서는 태그명, Unix 밀리초, 원자료 값이다. 같은 CSV 행을 HTTP로 일괄 적재한다. 태그의 분 단위 환산은 하지 않는다.

### 4.2 클릭한 노드 아래 모든 계량기의 관측 합계

[결합 SQL](../sql/templates/tree.sql)은 하위 계량기를 찾고 TAG의 시간별 합계와 보고 수를 구한다. [실제 API](../jsh/energy_tree.js)에서 이 SQL을 실행한다. 결측 정책의 EXPECT KEYS에는 [별도 계량기 목록](../sql/templates/meters.sql)을 전달해 관측이 전혀 없는 태그도 포함한다. [BIM-003 재시험](test-issues.md#bim-003)에서 원래 오류 2362가 해소됐다.

```sql
WITH RECURSIVE subtree(node_id, depth) AS (
    SELECT node_id, 0 FROM ET_NODE WHERE node_id = :root_id
    UNION ALL
    SELECT N.node_id, S.depth + 1
    FROM ET_NODE N, subtree S
    WHERE N.parent_id = S.node_id AND S.depth < 4
),
meters AS (
    SELECT DISTINCT N.tag_name
    FROM subtree S, ET_NODE N
    WHERE S.node_id = N.node_id AND N.kind = 'METER'
      AND N.meter_kind = :meter_kind
)
SELECT D.time AS bucket, KSUM(D.value) AS observed, COUNT(*) AS reporting
FROM ET_USAGE D, meters M
WHERE D.name = M.tag_name
  AND D.time >= TO_DATE(:t0) AND D.time < TO_DATE(:t1)
GROUP BY D.time
ORDER BY bucket;
```

시작 노드도 포함하므로 말단 클릭 시 자기 계량기 한 개가 남는다. 계층 전체는 최대 4홉이다. 원본이 정시마다 최대 한 행이므로 시간으로 바로 묶는다. 동일 CTE에서 `SELECT tag_name FROM meters`로 기대 목록을 구한다. 목록이 비면 ‘해당 종류 없음’을 반환한다. 혼합 조인이 실패하면 목록과 TAG 조회를 분리해 원인을 좁힌다. 분리 조회만 성공하면 재귀 CTE와 TAG 결합 시험은 미통과로 남긴다.

### 4.3 결측 처리와 선택 집계

두 태그 예시다. 실제로는 선택한 하위 태그 집합을 `WHERE`와 `EXPECT KEYS` 양쪽에 동일하게 전달한다. 아래 두 키는 시험용 고정값이다. 키 목록 생성에는 등록된 숫자 ID에서 만든 태그만 사용한다.

```sql
SELECT name, time AS bucket, MAX(value) AS kwh
FROM ET_USAGE
WHERE name IN ('BDG2.M11', 'BDG2.M12')
  AND time >= TO_DATE(:t0) AND time < TO_DATE(:t1)
SAMPLE BY 1h FROM TO_DATE(:t0) TO TO_DATE(:t1)
FILL(LINEAR MAX GAP 3h)
EXPECT KEYS('BDG2.M11', 'BDG2.M12')
ORDER BY name, bucket;
```

같은 SQL에서 정책만 `FILL(NULL)`, `FILL(0)`, `FILL(LINEAR MAX GAP 3h)` 중 하나로 바꾼다. 이 3시간은 시연 설정값이다. `EXPECT KEYS`가 관측 키에 기대 키를 추가하므로 범위 밖 계량기를 제외하려면 `WHERE`가 필요하다. 계량기별 보간을 먼저 하고 시간별로 더한다. 원본 NULL 결과와 대조해 보정된 위치를 표시한다. 보간의 양끝을 조회 구간 안으로 한정한다.

아래는 한 계량기의 통계다. 상위 노드에는 4.2의 시간별 합계를 같은 순서로 넣되, 일부만 관측된 시간은 최대·최소 비교에서 제외하고 제외 건수를 표시한다.

```sql
SELECT ARG_MAX(bucket, v) AS peak_at, ARG_MIN(bucket, v) AS low_at,
       FIRST_NOT_NULL(v) AS first_value, KSUM(v) AS total
FROM (
    SELECT time AS bucket, value AS v
    FROM ET_USAGE
    WHERE name = :tag AND time >= TO_DATE(:t0) AND time < TO_DATE(:t1)
    ORDER BY time
) ordered_hours;
```

`FIRST_NOT_NULL`은 입력 순서에 의존하고 극값 동률은 처음 들어온 행이 남는다. 집계 전 정렬을 유지한다. 전체가 결측이면 유효 건수 0과 NULL 통계를 표시한다.

### 4.4 연간 곡선 파일과 ARRAY

[적재기](../loader/annual.py)는 2016년 NPY와 2017년 NPZ의 구조화 배열을 READ로 직접 투영한다. [회귀 시험](../checks/compatibility.py)에서는 두 해의 두 형식 모두에서 계량기 ID, 길이, 유효 마스크와 첫 원소를 확인한다. HTTP로 가변 배열 자체를 돌려주는 경우에는 [BIM-010](test-issues.md#bim-010)이 남아 있어 차트에는 스칼라 값을 보낸다.

Python에서 연도별로 구조화 레코드를 만든다. 각 레코드에 계량기 ID와 1차원 수치 배열을 넣는다. 단순한 2차원 행렬은 열로 펼쳐질 수 있다. 아래 `grid`는 한 해의 계량기 × 달력 시각 배열이며 결측은 NaN, 실제 0은 0이다. 무한값은 변환 오류로 처리한다.

```python
import numpy as np

n = 8784 if year == 2016 else 8760
rows = np.empty(len(ids), dtype=[("mid", "<i8"), ("curve", "<f8", (n,))])
rows["mid"] = ids
rows["curve"] = grid
np.save(f"annual_{year}.npy", rows, allow_pickle=False)
np.savez_compressed(f"annual_{year}.npz", annual=rows)
```

```sql
INSERT INTO ET_ANNUAL
SELECT mid * 10000 + 2016, mid, 2016, curve
FROM READ('{IN}/annual_2016.npy', 'format=npy', 'nan_as_null=true',
          'project.mid=mid', 'type.mid=LONG',
          'project.curve=curve', 'type.curve=DOUBLE[8784]');

SELECT mid, ARRAY_LENGTH(curve) AS n, ARRAY_VALID_MASK(curve) AS valid_bits
FROM READ('{IN}/annual_2016.npz', 'format=npz', 'array=annual',
          'nan_as_null=true', 'project.mid=mid', 'type.mid=LONG',
          'project.curve=curve', 'type.curve=DOUBLE[8784]')
ORDER BY mid;
```

2017년 파일도 같은 컬럼에 적재한다. `DOUBLE[8784]`는 상한이다. 평년을 8,784개로 늘리지 않는다. 파일별로 표본 위치의 숫자, NaN에서 변환한 NULL, 유효 마스크까지 비교한다. 변환이 실패하면 결측을 0으로 치환하지 않고 해당 입력과 위치를 기록한다.

### 4.5 함수 인자 바인드와 구간 비교

```sql
SELECT meter_id, yr, ARRAY_LENGTH(curve) AS year_size,
       ARRAY_LENGTH(ARRAY_SLICE(curve, ?, ?, ?)) AS slice_size,
       ARRAY_VALID_MASK(ARRAY_SLICE(curve, ?, ?, ?)) AS slice_mask
FROM ET_ANNUAL
WHERE meter_id = ? AND yr = ?;
```

위치 인자에 숫자를 그대로 전달한다. 두 번의 `ARRAY_SLICE`에 같은 `(start, count, stride)`를 순서대로 바인드한다. 0부터 시작하고 두 번째 수는 선택할 원소 개수다. 동일 prepared statement로 `(0,168,1)`과 `(0,7,24)`를 연이어 실행한다. 다음으로 연도와 마지막 원소 위치를 바꿔 이전 행의 길이·마스크가 남지 않는지 본다. 리터럴 SQL을 대조군으로 두고 바인드가 거부되면 오류를 기록한다.

실제 차트 값은 `ARRAY_AT(curve, ?)`로 표본을 확인하고, 여러 시각은 아래 4.6의 SELECT로 요청 범위만 가져온다. 전체 ARRAY의 직접 전송을 가정하지 않는다. 마스크는 하위 비트부터 읽으며 바이트 수는 2016년 1,098, 2017년 1,095다. DB 결과와 클라이언트 수신 길이를 각각 대조한다.

### 4.6 NPY·NPZ 내보내기와 재조회

입력용 구조화 ARRAY와 출력용 파일의 형식을 구분한다. 내보낼 연간 곡선은 `(meter_id, yr, slot_no, v)`로 펼쳐 저장한다. 이 방식은 NULL 위치와 길이가 다른 연도를 모두 보존하며, DFE에서 ARRAY 컬럼을 직접 직렬화할 수 있다는 가정이 필요 없다. 아래 11번은 시험용 계량기다.

```sql
COPY (
    SELECT A.meter_id, A.yr, I.slot_no, ARRAY_AT(A.curve, I.slot_no) AS v
    FROM ET_ANNUAL A, ET_AXIS I
    WHERE A.yr = I.yr AND A.meter_id = 11 AND A.yr = 2016
    ORDER BY I.slot_no
) TO FILE '{OUT}/m11_2016.npy' FORMAT NPY;

COPY (
    SELECT A.meter_id, A.yr, I.slot_no, ARRAY_AT(A.curve, I.slot_no) AS v
    FROM ET_ANNUAL A, ET_AXIS I
    WHERE A.yr = I.yr AND A.meter_id = 11 AND A.yr = 2016
    ORDER BY I.slot_no
) TO FILE '{OUT}/m11_2016.npz' FORMAT NPZ;

SELECT COUNT(*), COUNT(v), KSUM(v)
FROM READ('{OUT}/m11_2016.npy', 'format=npy', 'nan_as_null=true');

SELECT COUNT(*), COUNT(v), KSUM(v)
FROM READ('{OUT}/m11_2016.npz', 'format=npz',
          'arrays_as_columns=true', 'nan_as_null=true');
```

`arrays_as_columns=true`는 출력 NPZ의 길이가 같은 스칼라 열을 합칠 때만 지정한다. 입력 NPZ의 `array=annual`과 혼용하지 않는다. Python에서도 `np.load(..., allow_pickle=False)`로 읽고 시간 번호순으로 재구성한 뒤 원본 길이, 계량기 ID, 모든 위치의 유효 여부와 값을 검증한다.

## 5. API와 화면 반응

기존 `/web/services/bems/api` 아래에 다음 경로를 추가한다. 선택마다 `requestId`를 갱신해 이전 응답을 폐기한다. 기간은 종료 시각을 제외한다.

| 요청 | 응답과 처리 |
|---|---|
| `GET /energy/tree?parentId=…` | 직계 자식, 계량 종류별 수, 경로. 최초 요청은 전체 노드에서 시작한다. |
| `GET /energy/usage?nodeId=…&kind=electricity&year=2017&fill=null` | 관측 합계, 시간별 합계·관측 수, 기대 계량기 수, 선택 통계, 보정 여부, trace. `fill`은 `null`·`linear`·`zero` 중 하나다. |
| `GET /energy/curve?meterId=…&year=2016&start=0&count=168&stride=1` | 원래 길이, 선택 위치와 값, 유효 마스크. 두 곡선을 같은 달력 시각 기준으로 정렬한다. |
| `POST /energy/export` | 등록된 계량기·연도·형식을 받아 전용 출력 경로에 생성하고 재조회 건수와 다운로드 ID를 반환한다. 클라이언트가 파일 경로를 지정하지 않는다. |

첫 응답에는 범위 합계와 관측 건수를 먼저 표시한다. 상세 보간·곡선·파일 생성은 해당 기능을 열었을 때 수행한다. 모든 계량기의 연간 원소를 한꺼번에 브라우저로 보내지 않는다. 전체와 말단의 첫 조회 및 반복 클릭에서 SQL별 시간과 화면 갱신 시간을 구분해 기록한다.

## 6. 영상 구성안 · 90초

| 구간 | 조작과 화면 | 설명할 핵심 |
|---|---|---|
| 0~15초 | 전체 → Bobcat → Education → Bobcat_education_Miki → 전력 계량기 | 경로, 계량기 수와 kWh 합계를 함께 강조한다. 전체 전력 172개에서 한 계량기까지 좁힌다. |
| 15~30초 | 상위 노드로 돌아가 SQL 보기를 연다. | 재귀 탐색의 말단 목록과 TAG 합계를 보여 주고 최대·최소 시각, 첫 관측값을 짚는다. |
| 30~50초 | 결측이 있는 구간에서 원본 → 단기 보간 → 0 가정을 전환한다. | 짧은 공백과 긴 공백, 완전히 미관측인 계량기, 변하지 않는 관측 합계를 비교한다. 검증용 데이터를 쓰면 화면에 구분한다. |
| 50~75초 | 같은 계량기의 2016·2017년 곡선과 2월 말 주간을 확대한다. | 한 행의 길이 8,784와 8,760, 2월 29일, 바인드된 구간과 유효 마스크를 보여 준다. |
| 75~90초 | NPY와 NPZ를 내보내고 재조회 결과를 나란히 표시한다. | 행 수·유효 건수·총량·결측 위치의 일치 여부와 BDG2 출처를 보여 준다. |

## 7. 결함 확인 포인트와 인수 판정

다음은 시험 계획이다. 실제 발생한 문제만 [시험 이슈 목록](test-issues.md)에 시험 ID와 함께 기록한다. 숫자 공차는 개발 설계서 9.2절을 적용하며 정수·시각·마스크·태그 집합은 정확히 비교한다.

| ID | 조건 | 판정 기준 |
|---|---|---|
| ET01 | 원본 CSV, 긴 CSV, TAG 대조 | 메타데이터와 헤더 차이, 중복 시각, 단위 혼합을 탐지한다. 실제 0은 관측 건수에 포함한다. |
| ET02 | 전체·사이트·동일 이름의 용도·건물·말단 순회 | 각 단계에서 Python이 구한 고유 계량기 집합과 시간별 합계가 일치한다. 부모 합계는 같은 종류의 자식 합계와 같다. 순환 입력은 거부한다. |
| ET03 | 0·3·7시에 10·16·24를 넣고 0~7시 조회 | 3h 한도에서 1·2시는 12·14, 4~6시는 NULL이다. 원본 합은 50, 보간 합은 76이다. 0 가정의 합은 50이며 원본 관측은 3건이다. |
| ET04 | 같은 8시간에 미수집 키 추가, 범위 밖 키에도 실측 입력 | 선택한 두 키만 16행이 나온다. 미수집 키는 NULL 정책에서 8개 모두 NULL이다. 입력에 없는 키, 실측 0, 실제 NULL 집계와 빈 버킷을 구분한다. |
| ET05 | 극값 동률, 첫 값 결측, 큰 수·작은 수 혼합 | 정렬한 첫 유효값과 동률 중 이른 시각을 선택한다. KSUM은 Python `math.fsum`과 비교한다. |
| ET06 | 1,024·1,025·8,760·8,784·8,785개 원소 | 상한까지 실제 길이를 유지한다. 초과 입력은 잘림 없이 거부한다. 2월 29일과 두 해의 마지막 시각을 확인한다. |
| ET07 | 함수 인자 바인드 재사용, stride 변경, NULL 원소 | 리터럴과 결과가 같고 `[10,NULL,30]`의 마스크는 `0x05`다. 범위 밖 `ARRAY_AT` 호출은 오류다. |
| ET08 | NPY·NPZ 입력과 COPY 출력 왕복 | 원소의 위치·값·NULL, 파일별 행 수와 유효 건수가 일치한다. NPZ 멤버 이름 오류와 동일 경로 재출력도 확인한다. |
| ET09 | 상위·하위 노드 연속 클릭, 연도 전환 | 마지막 경로와 합계·차트가 일치한다. 미관측을 0으로 표시하거나 이전 연도의 마지막 원소가 남으면 실패다. |

### Linux 검증 결과

[실측 보고서](verification.md)를 참고한다. 173개 건물의 422개 계량기에서 실측 6,942,045건과 연간 844행을 적재했다. [시험 이슈](test-issues.md)에 재귀 조인과 구조화 배열 투영의 재시험 결과를 기록했다. 실제 영상은 [9장](demo-script.md#9-energy-tree)에서 브라우저 조작과 결과를 보여 준다.

## 8. 지정 매뉴얼

[매뉴얼 이슈 #169](https://github.com/machbase/machbase/issues/169)의 브랜치에서 [개발 설계서](design.md)와 같은 리비전을 참조한다.

- [11.4 재귀 SQL](https://github.com/machbase/machbase/blob/703419a5999c50ccb45b445d495f059c809305c2/content/dbms/ai-search-graphrag/recursive-sql.kr.md) · [14.7 선택 집계와 보정 합계](https://github.com/machbase/machbase/blob/703419a5999c50ccb45b445d495f059c809305c2/content/dbms/time-series-sql/aggregates.kr.md)
- [14.3.2 FILL 정책](https://github.com/machbase/machbase/blob/703419a5999c50ccb45b445d495f059c809305c2/content/dbms/time-series-sql/sample/fill.kr.md) · [14.3.3 LINEAR와 MAX GAP](https://github.com/machbase/machbase/blob/703419a5999c50ccb45b445d495f059c809305c2/content/dbms/time-series-sql/sample/linear-gap.kr.md) · [14.5 EXPECT KEYS](https://github.com/machbase/machbase/blob/703419a5999c50ccb45b445d495f059c809305c2/content/dbms/time-series-sql/sampling-advanced.kr.md)
- [숫자 ARRAY](https://github.com/machbase/machbase/blob/703419a5999c50ccb45b445d495f059c809305c2/content/dbms/reference/sql/types/array.kr.md) · [함수 레퍼런스](https://github.com/machbase/machbase/blob/703419a5999c50ccb45b445d495f059c809305c2/content/dbms/reference/sql/functions/functions-full.kr.md)
- [12.4.1 CSV](https://github.com/machbase/machbase/blob/703419a5999c50ccb45b445d495f059c809305c2/content/dbms/dfq/formats/csv.kr.md) · [12.4.6 NPY](https://github.com/machbase/machbase/blob/703419a5999c50ccb45b445d495f059c809305c2/content/dbms/dfq/formats/npy.kr.md) · [12.4.7 NPZ](https://github.com/machbase/machbase/blob/703419a5999c50ccb45b445d495f059c809305c2/content/dbms/dfq/formats/npz.kr.md) · [숫자 목록의 ARRAY 변환](https://github.com/machbase/machbase/blob/703419a5999c50ccb45b445d495f059c809305c2/content/dbms/dfq/read-options.kr.md)
- [13.4.6 NPY 내보내기](https://github.com/machbase/machbase/blob/703419a5999c50ccb45b445d495f059c809305c2/content/dbms/dfe/formats/npy.kr.md) · [13.4.7 NPZ 내보내기](https://github.com/machbase/machbase/blob/703419a5999c50ccb45b445d495f059c809305c2/content/dbms/dfe/formats/npz.kr.md) · [출력 타입과 NULL](https://github.com/machbase/machbase/blob/703419a5999c50ccb45b445d495f059c809305c2/content/dbms/dfe/types.kr.md)
