# BIM 온톨로지 기반 BEMS 데모 개발 설계서

2026-12-22 · Linux x86-64 · 단일 노드 · 1차 구현 기준

**시연 목표**는 사용자가 Clinic 건물의 실을 선택했을 때 그 실의 에너지 사용량과 함께 **어떤 설비와 계측점을 거쳐 얻은 값인지** 확인하는 것이다. 같은 화면에서 공조기 영향 범위, 야간 이상, 자연어로 찾은 공간까지 추적한다. 공간·설비 관계, 검색 벡터, 시계열은 지정한 Machbase Neo 한 인스턴스에 저장한다.

**개발 저장소**는 [machbase/bim-demo](https://github.com/machbase/bim-demo)다. 이 저장소에서 설계서, 구현 코드, SQL, 데이터 변환 스크립트, 시험 자료와 [시험 이슈 목록](test-issues.md)을 함께 관리한다. 문서의 파일 경로와 명령은 이 저장소 루트를 기준으로 한다.

## 1. 시연 순서와 완료 조건

| 순서 | 사용자 동작 | 한 화면에서 확인할 결과 |
|---|---|---|
| A 공간 탐색 | 2층 전체를 선택한 뒤 201호를 클릭한다. | 선택한 층·실의 GUID, 계량기와 센서까지의 경로, 최근 24시간의 시간별 전력량·수도 사용량이 함께 바뀐다. |
| B 공조 영향 | 그래프에서 AHU-02의 ‘영향 공간 및 온도 추적’을 누른다. | 담당 실 전체를 강조하고 회의실이 속한 구역과 비교 구역의 10분 평균 온도를 겹쳐 표시한다. 오후 편차는 +3°C다. |
| C 야간 이상 | ‘야간 비점유 에너지·누수 의심’을 누른다. | 2층 탕비실의 지속 유량과 1층 사무실의 과소비가 표시된다. 경고를 누르면 계측 경로, 임계값, 판정 구간이 보인다. |
| D 자연어 검색 | “1층과 2층 중 단위 면적당 전력 사용량이 가장 높은 공간의 계측기 상태 보여줘”를 입력한다. | 두 층의 전체 실 수와 비교 가능한 실 수를 밝히고 1위의 kWh/m², 면적, 계측기 최근 값·시각과 연결 근거를 보여 주고 A 화면으로 이동한다. |
| D-2 문서 답변 · 선택 | “AHU-02 계통 회의실이 더운 원인과 점검 순서 알려줘”를 입력한다. | B의 관측값과 해당 계통의 문서 청크를 인용해 가능한 원인과 확인 순서를 구분한다. |
| [07 Energy Tree](energy-tree.md) | 전체 → 사이트 → 용도 → 건물 → 계량기를 선택하고 두 해의 부하 곡선을 비교한다. | 하위 계량기 합계, 결측 처리 전후, 연간 ARRAY 길이와 NPY·NPZ 재조회 결과를 확인한다. |

1차 범위에는 A~D, Energy Tree, SQL·바인드 보기, MQTT 실시간 반영, TQL 운영 대시보드를 포함한다. D-2, 원본 IFC 정밀 뷰어, 주기적 이벤트 저장, OpenSmartHomeData 비교는 후속 범위다. 관계는 BOT·Brick 어휘와 명시한 탐색 규칙으로 해석한다. 자동 추론이나 모델이 작성한 임의 SQL 실행은 제공하지 않는다.

## 2. 개발 기준 패키지

[지정한 GitHub Actions 실행](https://github.com/machbase/neo-server/actions/runs/50766201477)의 [Linux x64 아티팩트](https://github.com/machbase/neo-server/actions/runs/50766201477/artifacts/17422898203)를 내려받았다. GitHub가 제공한 외부 ZIP의 SHA-256과 다운로드 결과가 일치했다. 압축을 해제하고 실행 파일의 `version` 출력과 GitHub 실행 정보를 대조해 아래 값을 확인했다.

| 항목 | 고정값 |
|---|---|
| 실행 / 아티팩트 | `50766201477` / `17422898203` · `machbase-neo-snapshot-linux-x64` |
| Neo 소스 | [machbase/neo-server@1dbde5e1](https://github.com/machbase/neo-server/commit/1dbde5e18148ea319d64a59cf5fb59b568ec47b2) |
| Neo / 내장 엔진 | `v8.7.5-snapshot` / `dev-9.0-rc1` · `standard` · `linux/amd64` |
| 내부 배포 ZIP | `machbase-neo-v8.7.5-snapshot-linux-amd64.zip` |
| Actions ZIP SHA-256 | `9615ca767ba735608378791bd127d6f468d5fb48a233dc3e83117bb2aa371697` |
| 배포 ZIP SHA-256 | `a82e7ee9d5f45d79e53ae21f563809f82bf13d7b66ca5f4530cff963cf263784` |
| 실행 파일 SHA-256 | `6da4bdbff1d8778364aeb8ca997d4fcfcf18f0856431599fbe0296e25649d72c` |

기획안의 Machbase 8.9 기능 목록은 **검증 대상**이다. [해당 빌드의 엔진 지정 파일](https://github.com/machbase/neo-server/blob/1dbde5e18148ea319d64a59cf5fb59b568ec47b2/magefiles/neo-engine-version.txt)은 `dev-9.0-rc1`이다. 이 빌드에서 기동, 적재, API, Chromium 시험을 수행했다. [실측 결과](verification.md)와 [호환성 이슈](test-issues.md)에 적용한 대체 경로와 제약을 정리했다.

### 2.1 매뉴얼 적용 기준

[machbase/machbase 이슈 #169](https://github.com/machbase/machbase/issues/169)를 기능별 원고와 검증 기록의 출발점으로 삼는다. 이슈 본문은 8.9 당시의 목차다. 이슈가 가리키는 `169-manual-for-v8.9` 브랜치의 [한국어 통합 매뉴얼](https://github.com/machbase/machbase/blob/703419a5999c50ccb45b445d495f059c809305c2/content/dbms/_index.kr.md)에서 이번 설계가 참조한 판은 `703419a5`이다. 현재 원고는 `content/dbms/`에 있고, 재귀 SQL·벡터 검색·LATEST ON에는 `v9.0.0` 태그가 붙어 있다.

| 설계 대상 | 매뉴얼 근거 | 지정된 Linux 패키지에서 대조할 결과 |
|---|---|---|
| A·B 관계 탐색 | [재귀 SQL](https://github.com/machbase/machbase/blob/703419a5999c50ccb45b445d495f059c809305c2/content/dbms/ai-search-graphrag/recursive-sql.kr.md) | 순환이 있는 그래프도 종료하며 서로 다른 경로를 거친 동일 태그의 값은 한 번만 합산된다. |
| A~D 집계 | [혼합 조인](https://github.com/machbase/machbase/blob/703419a5999c50ccb45b445d495f059c809305c2/content/dbms/rdb-table-usage/join-relational-query.kr.md) · [ROLLUP](https://github.com/machbase/machbase/blob/703419a5999c50ccb45b445d495f059c809305c2/content/dbms/tag-rollup-usage/query-syntax-rollup.kr.md) | 기준 시각을 고정한 뒤 결합 쿼리, 두 단계 조회, 원시 TAG의 구간별 결과가 일치한다. |
| D 계측기 상태 | [LATEST ON](https://github.com/machbase/machbase/blob/703419a5999c50ccb45b445d495f059c809305c2/content/dbms/time-series-sql/latest.kr.md) | 시연 기준 시각 및 그 이후의 행을 제외하고 각 태그의 최신 한 행과 미수집 태그를 구분한다. |
| D·D-2 검색 | [검색과 인덱스](https://github.com/machbase/machbase/blob/703419a5999c50ccb45b445d495f059c809305c2/content/dbms/ai-search-graphrag/search-indexes.kr.md) · [그래프 검색](https://github.com/machbase/machbase/blob/703419a5999c50ccb45b445d495f059c809305c2/content/dbms/ai-search-graphrag/graph-search.kr.md) | 필터 밖의 가장 가까운 후보를 넣어도 허용 범위 안에서 Top-K가 채워진다. 인용한 경로와 청크가 실제 검색 결과에 존재한다. |
| 변환 CSV 대조 · 선택 | [DFQ 파일 조회와 적재](https://github.com/machbase/machbase/blob/703419a5999c50ccb45b445d495f059c809305c2/content/dbms/dfq/analysis-load.kr.md) | 서버에서 읽을 수 있는 CSV 표본을 `READ`로 조회해 변환기의 행 수·단위·시각과 비교한다. 기본 적재는 5절의 HTTP 배치다. |

원고에 수록된 시험 결과는 참고 자료다. 이 데모의 통과 여부는 9절의 시험을 위 패키지에서 실행해 판정한다. 원고와 실행 결과가 다르면 매뉴얼 링크, 입력 SQL과 실제 출력을 10절의 절차로 기록한다. 판정 근거가 바뀌면 참조한 매뉴얼 리비전과 재시험 결과를 함께 갱신한다.

Energy Tree에는 [추가 매뉴얼과 핵심 SQL](energy-tree.md)을 적용한다. 시계열 FILL과 EXPECT KEYS, 선택 집계, 1,024개 초과 가변 ARRAY, 함수 인자 바인드, NPY·NPZ 읽기와 내보내기는 필수 시험 대상이다.

### 2.2 배포 ZIP 보관과 재현

GitHub Actions의 원본 아티팩트 만료 예정 시각은 2026-12-26 18:17:11 KST다. 원본 배포 ZIP은 [bim-demo 사전 릴리스](https://github.com/machbase/bim-demo/releases/tag/neo-linux-x64-50766201477)에 보관한다. `setup.sh`는 Actions에서 다운로드가 실패하면 이 보관본을 받아 `.cache/neo/50766201477/`에서 검증한다. 이전 실행과 파일명이 같으므로 실행 번호와 해시를 함께 확인한다.

보관 책임은 `bim-demo` 저장소 관리자에게 있다. 기존 릴리스 자산을 덮어쓰지 않고 새 빌드는 실행 번호별로 보관한다. 같은 소스의 재빌드라도 해시가 다르면 별도 빌드로 관리한다. 기준 빌드 변경은 9.1절의 결정과 재시험을 거친다.

저장소 읽기 권한이 있는 GitHub CLI 계정으로 다음을 실행한다. 로컬 ZIP이나 실행 파일이 이미 있고 해시가 다르면 사용을 중단하고 빈 디렉터리에서 다시 받는다.

```bash
(
    set -eu
    dest=.cache/neo/50766201477
    pkg=machbase-neo-v8.7.5-snapshot-linux-amd64
    mkdir -p "$dest"
    cd "$dest"
    if [ ! -f "$pkg.zip" ]; then
        gh release download neo-linux-x64-50766201477 --repo machbase/bim-demo \
            --pattern "$pkg.zip"
    fi
    echo "a82e7ee9d5f45d79e53ae21f563809f82bf13d7b66ca5f4530cff963cf263784  $pkg.zip" | sha256sum -c -
    unzip -n "$pkg.zip"
    echo "6da4bdbff1d8778364aeb8ca997d4fcfcf18f0856431599fbe0296e25649d72c  $pkg/machbase-neo" | sha256sum -c -
)
```

## 3. 실행 구조와 책임

```text
Clinic IFC → IfcOpenShell → 노드·관계 CSV와 배치 자료 ─┐
B59 CSV   → 단위·시각 변환 → 매핑·이상 주입 ───────────┴→ 일괄 적재기
                                                        ↓
브라우저 ── /web/services/bems/ui/  ─┐            Machbase Neo
         └─ /web/services/bems/api/ ─┴→ JSH bems ── machcli → TRANSACTION + TAG
                                         └─ HTTP → Ollama     ↑          ↑
운영 대시보드 ── TQL SQL() → CHART() ─────────────────────────┘          │
가상 시각 시뮬레이터 ── MQTT db/append/BEMS_DATA:json ──────────────────────┘
```

- **Neo**는 전용 데이터 디렉터리와 파일 루트, 사용 중이지 않은 포트로 시작한다. 기존 DBMS와 DB·포트를 공유하지 않는다. 초기 시연은 로컬 접속으로 제한한다.
- **JSH 서비스 하나**가 정적 화면과 모든 연동 API를 제공한다. 시작할 때 루프백 HTTP 리스너를 연 뒤 `/ui/`, `/api/` 두 경로를 등록한다. 두 경로 모두 `stripPrefix=/web/services/bems`를 적용해 내부 라우터까지 `/api/space/…` 형태가 유지되게 한다. 종료 시 등록을 해제하고 재시작 시 재등록한다. [Neo 서비스 프록시](https://docs.machbase.com/kr/neo/jsh/proxy/)와 [서비스 관리자](https://docs.machbase.com/kr/neo/jsh/services/)를 따른다.
- **브라우저**는 UI 파일과 API 결과만 받는다. 정적 제공 범위는 배포용 UI 폴더로 제한한다. DB와 모델 접속 설정은 서비스 환경에 둔다. 쿼리 실행은 [JSH machcli](https://docs.machbase.com/neo/jsh/modules/machcli/)가 맡는다.
- **TQL**은 운영 대시보드의 1층 사무실 전력량과 2층 탕비실 수도 사용량을 배포 시점에 집계한다. 이상 건수는 JSH 판정 결과를 사용한다. 이벤트 저장을 도입한 뒤에는 대시보드에서도 이력을 조회한다.
- **Ollama**는 로컬 HTTP로 호출한다. 노드와 질문 표현은 같은 버전의 bge-m3로 임베딩하고, 의도 분류와 선택적 문서 답변은 qwen 계열 모델에 맡긴다. 모델이 중단돼도 A~C를 시연할 수 있어야 한다.

### 구현 파일 배치

`bim-demo/`는 저장소 이름이고 `bems`는 Neo 서비스 이름이다. 배포 시 JSH가 읽을 파일을 Neo의 `/work/bim-demo/`에 대응시킨다. 서비스 URL은 `/web/services/bems/`로 유지한다. 브라우저 시작점은 `/web/services/bems/ui/`다. 대량 변환 파일은 `.cache/data/`에 생성한다.

소스와 함께 관리하는 데이터는 재현용 소형 입력, 매핑 규칙과 기대 결과로 한정한다. 내려받은 Neo 패키지, 원본 IFC·B59, 대량 변환 결과, 실행 DB, 원본 로그와 인증 정보는 커밋에서 제외한다. 시험 근거로 필요한 내용은 민감 정보를 제거한 뒤 목록이나 재현 파일에 남긴다.

```text
bim-demo/
  README.md
  docs/      design.md, energy-tree.md, test-issues.md
  sql/       01_ontology.sql, 02_tag.sql, 03_search.sql, energy_tree/, templates/
  loader/    extract_ifc.py, map_points.py, prepare_b59.py, load.py, simulate.py, annual.py, dashboard.py
  mapping/   aliases.csv, clinic.shacl.ttl, ifc.sha256
  jsh/       service.js, energy_tree.js, rules.js, search.js
  web/       index.html, app.js, scene.js, style.css
  tql/       power.tql, water.tql
  config/    rules.json
  checks/    run.sh, ifc.py, clinic.py, sql.py, browser.py, energy.py, aliases.json
```

## 4. BIM 변환과 계측점 연결

### 4.1 원본과 시연 대상

[buildingSMART의 Clinic IFC2x3](https://github.com/buildingSMART-Community/Community-Sample-Test-Files/tree/9246c02f479e39f928ce11545f89c9b53023a932/IFC%202.3.0.1%20%28IFC%202x3%29/Medical-Dental%20Clinic)에서 `Clinic_Architectural.ifc`와 `Clinic_HVAC.ifc`를 Git LFS로 받는다. 공간 기준은 건축 모델이다. [B59 공개 자료](https://zenodo.org/records/5951008)의 전력·온도·재실 패턴은 실과 설비에 재배치한다. 수도는 합성한다. 정보 패널에는 Clinic 출처와 CC BY 4.0, 변경 내역, B59 저자·DOI·CC0, “다른 건물의 실측 패턴을 Clinic에 재배치했으며 수도와 이상 구간은 합성했습니다”를 표시한다.

Clinic 건축 IFC의 IfcSpace에서 아래 실 번호와 원래 실 이름을 확인했다. 설비 연결과 4.2절의 수량은 변환 시 대조할 후보값이다. 원본 Mark와 한글 별칭은 별도로 보존한다.

| 표시 이름 | 모델 코드 | 확인한 연결 |
|---|---|---|
| 201호 사무실 | `2D18` | 2층, VAV-84, 전력 서브미터 |
| 202호 사무실 | `2D19` READINESS NCOIC OFFICE | AHU-2 → VAV-77, 전력 서브미터 |
| 2층 탕비실 / Pantry_202 | `2C22` LOUNGE | VAV-109, 수도 계량기, 재실 센서 |
| 2층 회의실 | `2D20` | VAV-78, 인접 실 `2D21`과 구역 공유 |
| 1층 사무실 | `1A03` | 전력 서브미터, 재실 센서, 직전 7개 야간 |
| AHU-02 / 2층 공조기 | `AHU-2` | 급기 방향으로 도달하는 VAV·구역·실 전체 |

`202호`는 `2D19`에만, `탕비실`과 `Pantry_202`는 `2C22`에만 연결한다. 별칭 시험의 정답 ID도 분리한다. B에는 실제 `feeds → hasPart` 경로가 확인된 실만 노출한다. `2D19`가 해당 계통에 없으면 다른 2층 사무실을 검수해 매핑과 정답을 함께 갱신한다.

### 4.2 변환 순서와 오류 처리

1. **공간** — IfcOpenShell로 건물·층·실의 GlobalId, 실 번호, 원래 이름, 단위, 면적, 형상을 추출한다. `IfcRelAggregates`에서 건물 → 층 → 실을 따라 `bot:hasStorey`와 `bot:hasSpace`를 생성한다. IRI는 건축 모델의 GUID 기준으로 한 번 발급한다. 예를 들어 실에는 `urn:clinic:Space:<GlobalId>`를 사용한다. 면적은 `GSA BIM Area`를 우선하고 대체 속성을 쓰면 출처와 m² 환산식을 남긴다. 건축 269실과 HVAC 263실은 초기 대조값이다. 차이가 나면 층·파일별 누락 목록을 남긴다.
2. **설비** — IFC2x3의 occurrence와 Type을 함께 보고 AHU·VAV·단말을 분류한다. 급기 출구부터 포트 방향을 따라 덕트·피팅을 건너뛰고 다음 장비를 잇는다. 환기·배기 경로는 제외한다. VAV별 급기 단말이 속한 실을 모아 구역을 만든다. 상류 AHU가 없는 VAV와 소속 실이 없는 단말을 보고한다.
3. **모델 간 대응** — GUID 일치, 층과 정규화한 실 번호, 동일 좌표계에서 내부 대표점과 실 경계의 거리 순으로 확인한다. GUID가 전혀 겹치지 않아도 뒤 단계로 진행한다. 복수 후보·미대응은 `space_match.csv`에 근거와 함께 기록한다. 검토한 보완 관계만 `MANUAL`로 추가한다.
4. **계측점** — `point_list.csv`의 열은 `point_id,parent_iri,brick_class,tag_name,unit,source_series`이다. 합성 계량기·구역도 참조할 수 있도록 부모를 IRI로 연결한다. 부모 IRI에서 계측점으로 `brick:hasPoint`를 생성하고 시계열 ID를 `tag_name`에 보존한다. 별칭은 검수한 `aliases.csv`에서 가져온다.
5. **병합** — 건축 IRI에 매핑한 공간과 설비·계측점을 합쳐 `ontology_nodes.csv`와 `ontology_edges.csv`를 직접 만든다. IRI별 ID 매핑을 보관한다. 중복 태그, 존재하지 않는 관계 끝점, 시연 대상의 미확정 연결이 있으면 해당 데이터 세트의 배포를 중단한다.
6. **화면 자료** — `space_layout.json`에 `ifc_guid, storey, outline, holes, centroid, elevation, height`를 동일한 지역 좌표계와 m 단위로 저장한다. 실 GUID와 노드를 일대일 대조한다. 층별 형상 누락 건수를 확인하고 누락된 실은 목록에서도 선택할 수 있게 한다.

**표준 호환 확인.** 같은 IRI와 관계 CSV에서 rdflib로 TTL을 내보내고 계측점에 `ref:hasExternalReference → ref:hasTimeseriesId`를 복원한다. SHACL로 공간의 층 연결, 계측점의 단일 시계열 ID와 구역의 공간 연결을 검증한다. TTL을 다시 읽어 DB를 만드는 단계는 없다. IFCtoLBD와 Java는 BOT 추출 결과를 별도로 비교할 때만 사용한다.

Duplex는 변환기 초기 시험에만 쓴다. OpenSmartHomeData 비교를 수행하면 별도 입력과 출력으로 격리한다. 원본 버전·해시, 도구 버전, 대응표 버전, 데이터 기준 시각과 난수 시드는 `dataset.json`에 모은다.

### 4.3 저장 계약

문자열 식별자는 원래 대소문자를 유지한다. `node_class`와 `predicate`에는 `bot:Space`, `brick:feeds` 같은 CURIE를 쓴다. 전력·수도 계량기는 각각 `brick:Electrical_Meter`와 `brick:Water_Meter`로 구분한다. 계측점의 클래스는 ELEC에 `brick:Electric_Energy_Sensor`, WATER에 `brick:Water_Flow_Sensor`, TEMP에 `brick:Zone_Air_Temperature_Sensor`, OCC에 `brick:Occupancy_Sensor`를 대응시킨다. 수도 센서의 원래 물리량과 저장하는 분당 사용량은 5절의 변환식으로 구분한다.

| 테이블 | 키와 주요 열 | 제약·용도 |
|---|---|---|
| `ONT_NODE` · TRANSACTION | `node_id LONG PK`, `iri`, `node_class`, `code`, `label`, `label_ko`, `origin`, `ifc_guid`, `area_m2`, `tag_name`, `unit`, `source_ref`, `search_text TEXT`, `embedding VECTOR(1024)` | IRI는 유일하다. GUID는 IFC 객체, 면적은 실, 태그는 계측점에만 둔다. `source_ref`로 원본 컬럼과 변환 규칙을 찾아간다. |
| `ONT_EDGE` · TRANSACTION | `edge_id LONG PK`, `source_id LONG`, `predicate`, `target_id LONG`, `origin` | 동일한 출발점·관계·도착점 조합은 한 번만 적재한다. |
| `ONT_DOC_CHUNK` · TRANSACTION · 선택 | `chunk_id LONG PK`, `node_id LONG`, `title`, `locator`, `body TEXT`, `origin`, `embedding VECTOR(1024)` | 한 청크에 대표 설비 또는 공간 한 개를 연결한다. 직접 작성한 문서는 `SYNTH`로 표시한다. |
| `BEMS_DATA` · TAG | `name VARCHAR(80) PRIMARY KEY`, `time DATETIME BASETIME`, `value DOUBLE SUMMARIZED` | `WITH ROLLUP`을 적용한다. `point_class, space_code, unit`은 표시용 메타데이터다. 공유 구역의 `space_code`는 비워 둔다. |

- `ONT_NODE.ifc_guid`와 `code`, `node_class`, `ONT_EDGE(target_id,predicate)`에 BTREE를 둔다. 정방향 탐색은 아래 고유 인덱스의 선두 열을 사용하도록 계획을 확인한다. `search_text`와 선택 문서의 `body`에는 BM25 `CJK_EN`을 사용한다. 데이터 반영 후 트랜잭션 밖에서 `ALTER INDEX … WAIT TIMEOUT 60`과 준비 상태를 확인한다.
- 태그는 `CLINIC.F2.2C22.WATER`처럼 건물·층·대상 코드·항목으로 정한다. RDF 시계열 ID, `ONT_NODE.tag_name`과 `BEMS_DATA.name`은 동일하다. 실과 태그의 관계 판단은 항상 그래프에서 수행한다.
- `origin`은 원본 IFC, 포트·형상에서 계산한 DERIVED, 검토 후 연결한 MANUAL, 합성 또는 재배치한 SYNTH로 구분한다. 노드와 관계에 각각 기록한다.

[TRANSACTION 인덱스 매뉴얼](https://github.com/machbase/machbase/blob/703419a5999c50ccb45b445d495f059c809305c2/content/dbms/rdb-table-usage/index-performance.kr.md)에 따라 관계의 세 열을 각각 `NOT NULL`로 선언하고 테이블 생성 후 다음 인덱스를 만든다.

```sql
CREATE UNIQUE INDEX ONT_EDGE_TRIPLE ON ONT_EDGE(source_id, predicate, target_id);
```

적재기는 항상 세 열의 조합을 검사한다. 동일한 출처를 가진 완전 중복은 한 번만 기록한다. 같은 관계에 서로 다른 출처가 있으면 검토 목록으로 보낸다. P07에서 패키지의 인덱스 지원을 확인한다. 미지원 시 단일 적재기만 관계를 쓰고 적재 전 키 검사와 적재 후 `GROUP BY source_id, predicate, target_id HAVING COUNT(*) > 1` 결과 0건을 요구한다. 이때 정방향 BTREE를 별도로 둔다.

## 5. 시계열 생성과 재현성

[Building 59 데이터 설명표](https://zenodo.org/records/5951008/files/data_description_table_3year_clean_data.xlsx?download=1)의 `Missing rate_3 years` 시트와 원본을 대조했다. 온도는 [BIM-002](test-issues.md#bim-002)의 해석을 적용한다. 원본 CSV의 실제 헤더, 타임스탬프가 구간 시작인지 종료인지, 시간대와 결측은 적재 전에 대조한다.

| 출력 | 원본 예시 | 1분 간격으로 변환하는 방법 | 시간 집계 |
|---|---|---|---|
| ELEC | `ele.csv`의 `mels_S`, `hvac_N` 등, 15분 kW | 구간 평균이 P kW이면 15분 총량은 P×0.25 kWh다. 각 분에 P/60 kWh를 배분한다. | SUM, kWh |
| WATER | 합성 유량 Q m³/h | 매분 Q/60 m³를 기록한다. | SUM, m³. 평균 유량은 사용량을 실제 경과 시간(h)으로 나눈다. |
| TEMP | `zone_temp_interior.csv`의 `cerc_templogger_*`, 16개 중 15개, 10분 | 관측 범위를 근거로 °C로 가정해 해당 10분 구간에 같은 값을 적용한다. 구역별 보정값은 변환표에 둔다. | AVG, °C |
| OCC | `occ.csv`의 `occ_third_south`, `occ_fourth_south`, 1분 인원수 | 실별 재배치 후 인원이 양수이면 1, 0명이면 0이다. 결측은 비워 둔다. | MAX, 0 또는 1 |

**고정 시연.** `asOf = 2026-12-16 12:00 KST`로 정한다. 검증한 겨울 B59 구간은 버클리 현지 시각 `[2019-01-14 12:00, 2019-02-13 12:00)`이다. 현지 달력에서 409주 이동해 같은 요일과 시각을 보존하고 `Asia/Seoul`을 적용한다. 시연 구간은 `[2026-11-16 12:00, 2026-12-16 12:00)`이다. 원본 2월 5~11일 각각 22시부터 다음 날 06시까지 7개 야간을 기준으로 사용한다. 판정 야간은 2월 12일 22시부터 13일 06시까지다.

30일·187태그의 고정 데이터는 8,078,400행이다. A·D는 직전 24개 완전한 시간, B는 전날 13~18시, C는 전날 22시부터 D일 06시까지 조회한다. 1분 변환은 적재기에서 수행하고 ROLLUP은 더 큰 구간으로 묶을 때 사용한다. API는 기준 시각을 ISO 8601로 표시한다. SQL은 KST 세션의 TO_DATE로 경계를 만들고 적재는 Unix 밀리초를 사용한다. 모든 구간은 시작을 포함하고 끝을 제외한다. 일 단위 집계는 KST 자정 경계를 UTC 전날 15시로 변환해 시간별 집계를 다시 묶는다.

**재실 분산.** `dataset.json`의 시드와 실 코드로 원본 두 계열 중 하나와 실별 시각 오프셋(−30~+30분)을 결정해 매핑표에 기록한다. 연속된 원본의 양끝을 30분씩 더 읽어 자정에서도 시계열을 유지한다. 원본 결측은 0으로 채우지 않는다. 실별 시차를 적용한 뒤 C의 두 양성 사례에는 해당 야간 480분의 재실 0을 명시적으로 주입하고 합성 구간으로 표시한다.

**전력 배분.** 층·공조기·실별 계량기를 분리한다. 실은 면적과 실별 시연 계수(0.85~1.15)를 곱해 가중치를 정하고 합이 1이 되도록 정규화한다. 면적만으로 배분하면 같은 층의 모든 실에서 면적당 전력량이 같아진다. 이상 주입 후에는 같은 계량 범위의 상위 전력량을 다시 계산한다. 합계에는 층 대표 계량기 또는 같은 범위의 하위 계량기 집합 중 한 쪽만 사용한다.

**적재와 재시작.** 새 데모 데이터 디렉터리에 스키마 → 관계·계측점 → TAG 메타데이터 → HTTP `/db/write/BEMS_DATA` 배치 → 인덱스·집계 검증 순으로 준비한다. HTTP 배치의 원본 행 수가 일치한 뒤 [ROLLUP 처리 차이](../sql/templates/rollup_gap.sql)를 확인한다. 남은 작업이 있으면 해당 테이블의 SEC → MIN → HOUR 순으로 EXEC ROLLUP_FORCE를 호출한다. 모든 단계의 처리 차이가 0인지 다시 확인하고 태그별 시작·끝, 분별 중복, 원본 대비 집계값을 대조한다. 고정 시연을 준비할 때 동기화하고 화면 조회마다 강제 실행하지 않는다. 실패한 배치를 무조건 다시 append하지 않는다. 적재 이력과 일치하면 건너뛰고, 불완전한 세트는 새 전용 디렉터리에서 재생성한다.

**실시간 시뮬레이션.** 배치의 마지막 표본은 가상 시각 11:59다. 벽시계의 시작 시각과 관계없이 첫 MQTT 표본은 `asOf`인 12:00이고 이후 실제 1분마다 가상 시각을 1분씩 전진시킨다. 같은 매핑으로 `db/append/BEMS_DATA:json`에 전송한다. 재시작 시 마지막으로 반영된 태그별 시각을 대조해 이어 보내고, 멈춰 있던 시간은 건너뛰지 않는다. 실시간 조회의 종료 경계는 마지막 완료 분의 다음 분이다. 고정 모드는 기존 `asOf`를 유지한다. 화면에 가상 시각을 표시하고 실시간 모드에서는 최근 원시 TAG 60분과 해당 시간의 누적 규칙 입력을 조회한다. 고정 차트와 별도로 표시한다. 진행 중인 야간 판정에는 ‘잠정’을 표시한다.

## 6. 쿼리와 판정 규칙

### 6.1 공통 탐색 정책

`→`는 저장된 방향, `←`는 역방향으로 읽는다. 경로를 반환할 때는 원래 관계 방향과 탐색 방향을 모두 보존한다.

| 용도 | 허용하는 경로 | 집계 단위 |
|---|---|---|
| A·C·D 범위 | Building → `bot:hasStorey` → Storey → `bot:hasSpace` → Space | 실 ID |
| 전력·수도 | Space ← `brick:meters` ← Meter → `brick:hasPoint` → Point | 실별 고유 태그 |
| 층 대표 전력 | Storey ← `brick:meters` ← Meter → `brick:hasPoint` → Point | 대표 계량기가 있을 때 A의 층 합계에만 사용 |
| 설치 설비·재실 | Space ← `brick:hasLocation` ← Equipment → `brick:hasPoint` → Point, 또는 Space → `brick:hasPoint` → Point | 설치 설비는 그래프에 표시한다. 재실은 실 직속 센서를 사용한다. |
| 구역 온도 | Space ← `brick:hasPart` ← HVAC_Zone → `brick:hasPoint` → Point | 구역별 고유 태그 |
| B 영향 범위 | AHU → `brick:feeds` → VAV → `brick:feeds` → HVAC_Zone → `brick:hasPart` → Space | 영향 실은 GUID별, 온도는 구역별 |

**선택 범위 고정.** [재귀 CTE](https://github.com/machbase/machbase/blob/703419a5999c50ccb45b445d495f059c809305c2/content/dbms/ai-search-graphrag/recursive-sql.kr.md)는 가변 깊이의 계층만 탐색한다. 방향을 뒤집은 간선을 하나의 탐색 집합에 넣으면 공유 구역이나 계량기를 거쳐 이웃 실에 도달한다. 이웃 실은 아직 방문하지 않았으므로 방문 검사나 깊이 제한만으로 차단할 수 없다.

- **A·C·D**는 [실별 태그 SQL](../sql/templates/space_points.sql)의 `scope_ids`에서 Building → Storey → Space 두 전이만 허용한다. 시작점이 실이면 그 실 하나에서 끝난다. `rooms`의 실 ID를 고정한 후 전용 계량기, 공유 구역 온도, 실 직속 재실을 각각 일반 조인으로 붙인다. 역방향으로 찾은 구역·계량기·설비에서 다른 실로 내려가지 않는다. 그래프 강조 경로도 같은 시작 실 ID와 고정 조인을 사용한다.
- **공유 계량기**는 전체 `brick:meters` 관계에서 대상 수를 센다. 선택 범위 밖에 다른 대상이 하나라도 있으면 실별 합산에서 제외하고 화면에 공유 사유를 표시한다. A의 층 대표 계량기는 별도 조회한다. 설치 설비는 표시용이다. 전용 계량기와 공유 계량기가 모두 있으면 전용 계량기의 계량 범위만 표시한다.
- **B**는 AHU에서 `brick:feeds`만 정방향으로 탐색한다. 각 구역에서 `hasPart`로 영향 실 목록, `hasPoint`로 온도 태그를 별도로 얻는다. 이때만 같은 구역의 이웃 실도 영향 범위에 포함한다. 공유 구역의 온도는 한 번만 집계한다.
- 그래프용 SELECT는 경로별 간선 ID를 유지한다. 집계용 SELECT는 `DISTINCT (대상 ID, tag_name)`으로 중복을 제거한다. 실 목록과 대조해 계측점이 없는 실도 그래프와 제외 통계에 남긴다. 사용자가 그래프를 확장해도 집계 범위는 새 선택이 있을 때만 바뀐다.

재귀부는 `UNION ALL`과 자기 참조 1회로 구성한다. 공간 계층은 클래스 전이와 2홉으로 종료한다. 설비 경로를 확장할 때는 최대 4홉과 `|12|123|` 형식의 방문 ID 검사(`VARCHAR(512)`)를 함께 적용한다. 집계·정렬·서브쿼리와 TEXT·VECTOR 조회는 재귀부 밖에서 처리한다. 메모리 한도나 시간 초과 시 부분 결과로 정상 판정을 내리지 않는다.

### 6.2 SQL 실행 방식 결정

TRANSACTION과 TAG의 혼합 조회에서 같은 스냅샷을 보장한다고 가정하지 않는다. 고정 시연 중에는 온톨로지와 과거 데이터를 변경하지 않는다. 실시간 조회는 요청별로 `asOf`를 한 번 정하고 그래프와 차트에 같은 데이터 버전을 적용한다.

우선 재귀 CTE의 태그 집합과 TAG 집계를 한 문장으로 결합한다. 아래는 B의 온도 집계 후보이며 실제 패키지에서 구문과 계획을 검증해야 한다. 도달 구역의 실 목록은 같은 `downstream`에 `brick:hasPart`를 적용해 별도로 얻는다. 예시는 AHU → VAV → 구역의 2단계로 한정한다.

```sql
WITH RECURSIVE downstream(node_id, depth) AS (
    SELECT node_id, 0 FROM ONT_NODE
    WHERE node_id = :ahu_id AND node_class = 'brick:AHU'
    UNION ALL
    SELECT E.target_id, D.depth + 1
    FROM downstream D, ONT_EDGE E
    WHERE E.source_id = D.node_id
      AND E.predicate = 'brick:feeds' AND D.depth < 2
),
points AS (
    SELECT DISTINCT Z.node_id AS zone_id, P.tag_name
    FROM downstream D, ONT_NODE Z, ONT_EDGE E, ONT_NODE P
    WHERE D.node_id = Z.node_id AND Z.node_class = 'brick:HVAC_Zone'
      AND E.source_id = Z.node_id AND E.predicate = 'brick:hasPoint'
      AND E.target_id = P.node_id
      AND P.node_class = 'brick:Zone_Air_Temperature_Sensor'
      AND P.tag_name IS NOT NULL
)
SELECT P.zone_id, T.bucket, T.temp_c
FROM points P,
     (SELECT name, ROLLUP('min', 10, time) AS bucket, AVG(value) AS temp_c
      FROM BEMS_DATA
      WHERE time >= TO_DATE(:from_ts) AND time < TO_DATE(:to_ts)
      GROUP BY name, bucket) T
WHERE T.name = P.tag_name
ORDER BY T.bucket, P.zone_id;
```

시연 구역당 대표 온도 센서는 하나다. 위 축약 예제는 깊이만으로 종료한다. 실제 그래프 응답에는 6.1의 경로 검사를 포함한다. `TO_DATE`에 전달할 값은 세션 시간대와 포맷을 검증한 DB용 문자열로 변환한다.

1. 위 결합형은 시간 조건만으로 TAG를 먼저 집계해 대상 밖의 태그를 읽을 수 있다. 결과가 맞더라도 같은 구역·5시간·10분 버킷에서 아래 분리형과 반드시 비교한다. 원시 TAG 직접 집계를 기준으로 태그 집합, 버킷, 표본 수와 평균을 대조한다.
2. 분리형은 JSH에서 구역별 고유 태그를 먼저 얻고 `WHERE name IN (…) AND time >= TO_DATE(:from_ts) AND time < TO_DATE(:to_ts)`로 집계한다. 태그는 값으로 바인드하고 확인한 한도에서 나눠 조회한다. 빈 집합이면 TAG SQL을 실행하지 않는다. 양쪽의 `EXPLAIN` 결과, 이름 조건 적용 여부, 대상·전체 태그 수, 첫 실행과 반복 5회 중앙값을 기록한다. 분리형은 태그 조회와 결과 병합까지 합한 시간도 비교한다. 정확성이 같은 방식 중 전체 응답이 빠른 쪽을 선택한다. 결합형 오류는 별도 이슈로 유지한다.

3. ROLLUP 주기는 허용한 양의 정수 리터럴로 고정한다. 적합한 ROLLUP이 없을 때 자동으로 원시 조회로 전환되지 않으므로 비교용 원시 SQL은 별도로 준비한다. 10분 ROLLUP이 지원되지 않으면 분별 SUM과 COUNT를 합산해 가중 평균을 구한다. 데이터가 아직 집계되지 않은 구간은 원시 TAG로 확인한다. 선택한 방법과 반환 건수를 `trace`에 남긴다.

### 6.3 B·C 시연 데이터와 판정

**B 공조 불균형.** 전날 13시부터 18시까지 회의실 구역의 각 10분 평균을 동일 AHU의 다른 유효 구역 평균보다 3°C 높게 만든다. 비교 평균에서 대상 구역을 제외한다. 공유 구역의 모든 실에 ‘구역 온도’라고 표시한다. 비교 대상이 없으면 편차를 표시하지 않는다. 경로로 확인되는 것은 공조 공급 범위이며 고장 원인은 확정하지 않는다.

**C 야간 규칙.** `date=D`는 야간 구간이 끝나는 날짜다. 시간당 유효한 분이 60개인 8개 구간에서 재실 최댓값이 0이어야 비점유다. 유효 분 수는 중복을 제외하고 확인한다. 재실 누락은 두 규칙 모두, 수도·전력 누락은 해당 규칙만 `UNKNOWN`으로 반환한다. 임계값은 시연 설정인 `rules.json`에 둔다. 유량 비교는 시간별 m³를 정수 mL로 반올림해 20,000 mL 이상인지 확인한다. 표시는 m³/h로 환산한다. 19,999·20,000·20,001 mL의 판정은 각각 정상·경고·경고다.

| 규칙 | 계산 | 검증 입력과 기대 결과 |
|---|---|---|
| 누수 의심 | 비점유이고 8개 시간별 평균 유량의 최솟값 ≥ 0.020 m³/h (20 L/h) | `2C22`에 전날 22시부터 06시까지 매분 0.0006 m³ 주입 → 최솟값 0.036 m³/h (36 L/h), 총 0.288 m³, 누수 의심 |
| 과소비 의심 | 비점유이고 야간 평균 전력 ≥ 직전 7개 야간 평균 전력의 2배 | `1A03`에 기준의 2.5배 주입 → 과소비 의심. 각 야간 평균 전력은 8시간 전력량을 8h로 나눈 kW다. |
| 판정 보류 | 기준 야간 부족, 기저부하 0 이하, 필수 시료 누락 | 원인과 누락 구간을 보여 준다. 결측을 0으로 채우지 않는다. |

**기획안에서 바꾼 검출 예시.** 22~02시 사용량이 0이고 02시부터 0.036 m³/h가 흐르면 8시간 최솟값은 0이다. 전 야간 최소 유량 규칙을 유지하기 위해 양성 사례의 시작을 22시로 옮겼다. 기존 02시 시작 사례는 사용량 0.144 m³, 누수 경고 없음으로 별도 검증한다. 이상 3건은 B에서 1건, C에서 2건이다.

### 6.4 D 자연어 처리와 문서 답변

1. JSH가 질문을 받아 모델에 의도와 슬롯 JSON만 요청한다. 허용 템플릿은 `SPACE_POINTS`, `EQUIP_IMPACT`, `NIGHT_RULE`, `EUI_RANK`와 선택 기능 `DOC_QA`다. 예를 들어 D의 분류 결과는 다음과 같다.

```json
{"template":"EUI_RANK","slots":{"scope":["1층","2층"],"metric":"ELEC","period":"24h","normalize":"area","top":1}}
```

2. 서버가 필수 슬롯, 타입, 기간, 측정항목, 순위 수(1~10)를 검사한다. 코드·별칭 일치를 먼저 확인하고 각 표현을 `HYBRID_SEARCH`로 검색한다. `FILTER` 안에서 층, 실, 설비 등 허용 클래스를 제한한다. `MODE EXACT`, COSINE, 벡터·텍스트 후보 각 50개, 최종 3개를 초기값으로 둔다. 단독 `TEXT_SEARCH`와 `VECTOR_SEARCH` 결과를 비교해 별칭 실패 원인을 확인한다. [검색 SQL 예시](https://github.com/machbase/machbase/blob/703419a5999c50ccb45b445d495f059c809305c2/content/dbms/ai-search-graphrag/graph-search.kr.md)를 참고한다.
3. 노드와 문서의 임베딩 공간은 각각 `bems-node-bge-m3`, `bems-doc-bge-m3`로 분리한다. 검색 SQL의 `SPACE`에는 해당 컬럼의 `EMBEDDING_SPACE`와 같은 문자열 리터럴을 쓴다. 모델·전처리 변경 시 새 공간으로 재생성한다. 이름이 같은 공간이나 동점 후보는 층·실 번호를 제시해 다시 선택하게 한다. 미지원 질문이나 잘못된 JSON은 지원 예시와 함께 반환한다.
4. `EUI_RANK`는 선택한 두 층의 실별 고유 전력 태그를 구해 `SUM(kWh) / area_m2` 내림차순, 허용 오차 이내 동점은 공동 순위와 `node_id` 오름차순으로 정렬한다. 면적 미상·0 이하, 계측점 부재, 기간 불완전은 제외하고 건수와 사유를 돌려준다. 답변 첫 줄은 **“선택한 두 층 전체 T개 실 중 전력 계량이 있고 비교 가능한 N개 실에서 1위는 …”**로 고정한다. 제외 사유는 전용 계량기 없음(공유만 있는 경우 포함) → 면적 오류 → 기간 불완전 순으로 실당 한 번만 센다. `N=0`이면 ‘비교 가능한 실 없음’과 제외 사유만 반환한다. 순위가 있으면 A와 같은 경로·차트를 연다. 계측기 상태는 `WHERE time < TO_DATE(:as_of)`와 태그 조건을 적용한 뒤 `LATEST ON time PARTITION BY name`으로 조회한다. 계측점 목록과 대조해 관측 행이 없는 태그는 ‘미수집’으로 남긴다. 주입한 과소비 실이 항상 1위라고 가정하지 않는다.
5. D-2는 B로 찾은 AHU·VAV 노드 ID를 `VECTOR_SEARCH`의 `FILTER`에 바인드해 문서 상위 5개만 취한다. 답변의 인용 ID를 반환 청크와 대조한다. 관련 청크가 없으면 관측 사실만 제공한다. 모델이 중단되면 D·D-2에만 오류를 표시하고 A~C의 직접 선택을 유지한다.

## 7. API 계약

기본 경로는 `/web/services/bems`다. 아래 경로를 뒤에 붙인다. 내부 LONG ID는 JSON에서 10진 문자열로 전달한다. 식별자는 서버에서 해석하고 시간·라벨·ID 등 값은 바인드한다. 관계명과 집계 함수는 서버에 등록된 템플릿에서만 선택한다.

| 메서드·경로 | 주요 입력 | `data` 반환값 |
|---|---|---|
| `GET /api/health` | 없음 | 데이터 버전, 기준 시각, DB·검색 인덱스·모델 준비 상태 |
| `GET /api/space/{ifc_guid}` | 층 또는 실 GUID, `period=24h` | 공간, 계측점, 경로, 시간별 시리즈, 계량 범위 |
| `GET /api/equip/{label}/impact` | `AHU-02` 등 고유 별칭 또는 코드, `metric=TEMP`, 날짜 | 실제 설비 ID, 영향 실 GUID 전체, 구역별 평균·편차, 비교 시리즈 |
| `GET /api/rules/night` | `date=YYYY-MM-DD`, 선택적 층 ID | 공간별 판정, 근거 경로, 규칙별 임계값·관측값·구간·누락 |
| `GET /api/graph` | `focus` 노드 ID, `depth` 기본 2, 최대 4 | 노드, 방향 있는 간선, 강조 경로와 출처 |
| `POST /api/ask` | `{"question":"…"}`, 선택적 후보 ID | 템플릿·슬롯, 후보와 점수, 결과 공간·값, 차트·경로, 선택적 인용. EUI 순위는 `population={totalRooms,eligibleRooms,excludedByReason}` 포함 |

응답은 `{requestId, asOf, data, trace, error}`로 통일한다. 그래프는 `nodes[{id,code,label,ifcGuid,origin}]`, `edges[{id,source,predicate,target,origin}]`, `paths[{nodeIds,edgeIds}]`로 보낸다. 시리즈는 `{tag,metric,unit,interval,points:[[time,value],…]}`이며 누락값은 `null`이다. 아래는 C 응답 중 한 판정의 예시다.

```json
{
  "spaceCode": "2C22",
  "rule": "NIGHT_LEAK",
  "status": "ALERT",
  "from": "2026-12-15T22:00:00+09:00",
  "to": "2026-12-16T06:00:00+09:00",
  "occupancyMax": 0,
  "validHours": 8,
  "observed": 0.036,
  "threshold": 0.020,
  "unit": "m3/h",
  "tag": "CLINIC.F2.2C22.WATER"
}
```

`trace[]`에는 단계, 실행 SQL, 바인드, 행 수, 경과 ms를 넣는다. 임베딩은 차원과 모델명으로 요약하고 접속 정보·토큰은 제외한다. 실패 시 `error={code,message}`를 제공한다. 잘못된 값은 400, 미등록 대상은 404, 후보 재선택은 409, 미지원 질문은 422, 의존 서비스 장애는 503으로 구분한다. 조회는 성공했으나 데이터가 부족하면 200과 빈 시리즈 또는 `UNKNOWN`을 반환한다.

## 8. 화면과 상태 연동

```text
┌ Clinic · 기준 시각 · 고정/실시간 ── 자연어 질문 [실행] ── 야간 이상 / 공조 불균형 ┐
│ 층 선택 · 3D 공간                         │ 관계 그래프 · 출처 범례 · SQL 보기  │
│ 선택 실 · 영향 공간 · 경고 배지           ├─────────────────────────────────────┤
│                                           │ 시계열 · 임계선 · 이상 구간         │
└───────────────────────────────────────────┴─────────────────────────────────────┘
```

- 화면 시작점은 `/web/services/bems/ui/`다. Neo의 `/web/echarts/echarts.min.js`와 `/web/echarts/echarts-gl.min.js`를 읽는다. 1차는 ECharts GL 블록 모델이다. 첫날 층별 평면의 클릭·색상·겹침을 시험한다. 다각형 표현에 제약이 있으면 중심점과 면적으로 근사한 `bar3D` 블록에 GUID를 연결한다. WebGL을 쓸 수 없으면 동일한 배치 자료로 2D 평면을 제공한다. 정밀 뷰어는 후속 단계에서 That Open Components로 검토한다.
- 화면 상태는 `{focusId, selectedGuid, scenario, range, mode, requestId}`로 관리한다. 클릭, 그래프 우클릭, 퀵 필터, 질문 결과 모두 같은 선택 처리 함수를 거친다. 최신 요청과 ID가 다른 응답은 폐기한다. B·C에서 특정 실을 선택해도 직전 영향 범위와 경고 목록으로 돌아갈 수 있게 한다.
- 그래프는 ECharts `graph`를 사용한다. IFC·DERIVED·MANUAL·SYNTH를 선 모양과 범례로 구분하고 적용 경로를 굵게 강조한다. 3D 상태는 정상 녹색, 주의 황색, 이상 적색, 미확인 회색이다. 영향 범위는 파란 외곽선과 텍스트로 표시해 이상 상태를 가리지 않는다.
- 차트는 전력량 막대, 유량 선, 온도 영역을 공통 시간축에 배치한다. 항목마다 단위와 축을 표시하고 `dataZoom`, `markLine`, `markArea`를 적용한다. B는 구역별 온도와 비교 평균을 표시한다. SQL 보기에는 그래프·시계열·검색·모델 호출별 시간을 보여 준다.

## 9. 개발 순서와 인수 검증

### 9.1 첫 2일에 확인할 패키지 호환성

전용 Neo에서 **실 2개, 공유 구역 1개, AHU·VAV 각 1개, 실별 전용 전력계와 공유 전력계, 구역 온도·실별 재실 태그와 검색용 별칭**만 먼저 적재한다. 원본 IFC 대량 변환에 앞서 다음 항목을 확인한다.

| 시험 | 통과 기준 | 실패 시 결정 |
|---|---|---|
| P01 기동과 서비스 | 빌드·엔진 정보, 전용 DB, JSH `machcli` 바인드, 프록시 재시작 후 UI·health 응답 확인 | 실행 파일 해시와 서비스 등록, 파일 루트, 포트, 경로 재작성부터 점검 |
| P02 재귀와 TAG | 같은 태그에 두 경로가 있어도 원본 합계와 일치하고 종료 시각 표본은 다음 구간에만 포함 | 6.2의 분리 조회로 대조하고 채택 방식 기록 |
| P03 벡터·텍스트 | 1024차원 저장, BM25 준비, 세 검색 함수와 클래스 FILTER의 Top-K 확인 | A~C는 계속 진행하고 D는 인수 보류. 아래 절차로 빌드와 일정 결정 |
| P04 수집과 차트 | HTTP로 일괄 적재한 데이터와 MQTT로 전송한 1분치 데이터를 읽고 10분·시간 집계를 원시값과 대조. GL 클릭이 같은 GUID를 반환 | 전송 형식·시간 단위와 집계 지연을 분리 점검. 3D 근사 방식 결정 |
| P05 최신값 | 기준 시각 직전·정각·직후 값을 넣고 직전 값만 선택되는지 확인. 별도 미수집 태그도 화면에 유지 | 태그별 시간 내림차순 첫 행과 대조하고 시간대와 범위 조건 점검 |

#### 추가 호환성 시험과 시연 판정

| 시험 | 입력과 기대 결과 |
|---|---|
| P06 공유 경로 격리 | 실 R1·R2가 구역 Z와 계량기 M을 공유한다. 각각 전용 전력계 E1·E2와 재실 O1·O2가 있다. R1 클릭 시 E1·O1·Z 온도만 남고 R2, E2, O2와 M 사용량은 없어야 한다. 반대 방향도 검사한다. B는 두 실과 온도 한 개를 반환한다. |
| P07 관계 유일성 | 같은 세 열에 서로 다른 `edge_id`로 재삽입하면 거부되고 원래 한 행만 남는다. NULL 키는 거부한다. 인덱스 생성이 거부되면 4.3절 대체 경로를 검증한다. |
| P08 B 조회 비용 | 6.2절 두 경로의 실행 계획과 전체 소요 시간을 같은 입력에서 기록한다. 결과 불일치가 있으면 성능에 관계없이 인수를 보류한다. |
| P09 D 모집단·별칭 | 계량·면적·기간 조건이 겹치는 실을 포함해 `T=N+제외 합계`와 N=0 문구를 대조한다. ‘202호’와 ‘탕비실’의 정답은 서로 다르고 ‘Pantry_202’는 탕비실과 같다. |
| P10 시각·규칙 | 409주 이동과 기준 야간 7개, 시드 재현, 6.3절의 유량 경계·양성·02시 사례를 확인한다. 11:59 → 12:00 전환과 재시작 후 누락·중복이 없고 고정 모드 결과는 같아야 한다. |

**지정 빌드 결과.** [검증 보고서](verification.md)의 P06·P07에서 Neo의 공유 경로 격리 및 관계 유일성을 확인했다.

**설계 단계 사전 대조.** 2026-12-16에 P06의 실별 태그 SQL을 SQLite 메모리 DB에서 확인했다. R1과 R2를 각각 선택했을 때 자기 전력·재실과 Z 온도만 나왔다. 층·건물 선택 시 실별 세 태그씩 나왔고, 공유 계량기와 구역 자체를 시작점으로 주면 0행이었다. 이 결과는 관계 선택 논리만 검증한다. 결합 질의의 실행 제약은 [BIM-003](test-issues.md#bim-003)에 기록했다.

**D는 필수 시연이다.** P03 실패 시 개발 담당자가 모델 호출·임베딩·인덱스 준비 문제와 엔진 기능 문제를 분리하고 최소 재현 SQL, 오류와 일정 영향을 시험 이슈에 남긴다. 첫 이틀 안에 해결되지 않으면 데모 책임자(요구사항 승인자)가 지정 빌드 유지와 일정 조정, 또는 별도 검증한 대체 빌드 승인 중 하나를 결정한다. 결정 전에는 지정 빌드를 유지한다. 대체 빌드는 별도 해시로 보관하고 P01~P10 및 영향받는 ET 시험을 다시 수행한다. 원래 빌드의 실패 이력은 보존한다.

### 9.2 15일 구현 일정

아래 수치와 일정은 1차 개발 목표다. API 응답의 ID 집합, 경고 종류와 건수가 기댓값과 정확히 일치해야 한다. 수치 비교는 반올림 전 값 기준으로 절대 오차 0.000001 또는 상대 오차 0.000001 이내를 허용한다.

| 기간 | 작업 | 완료 기준 |
|---|---|---|
| 1~2일 | 패키지 호환성, Duplex·Clinic 추출 시험, 모델 호출 시험 | 위 결과표, 실제 IFC 속성·단위, 사용 가능한 B59 구간 확정 |
| 3~6일 | BOT·Brick 변환, 공간 정합, 구역·배치 생성 | 원본 대비 클래스별 수량과 미대응 보고서, 시연 경로 누락 0건 |
| 7~8일 | 계측점 매핑, 30일 적재, 이상 주입, 별칭·임베딩 | 계측점의 태그 누락·데이터 없는 태그·중복 분 0건. 15분 4 kW 입력의 적재 총량 1 kWh |
| 9~10일 | A~C SQL과 API | 독립적으로 작성한 기대 실·태그 목록 일치, 순환 그래프 종료, 이상 3건 검출, 정상 대조군 오검출 0건 |
| 11~12일 | 3D·그래프·차트와 실시간 모드 | 연속 클릭 시 마지막 선택으로 일치, MQTT 추가분이 중복 없이 차트와 해당 규칙 입력에 반영 |
| 13~15일 | D, SQL 보기, TQL 대시보드, 출처·시연 점검 | 20개 단일 정답 별칭 중 Top-1 18개 이상을 초기 목표로 측정. D 순위와 별도 계산값 일치. 모호한 질문·모델 중단 처리 확인 |

검증 데이터는 변환 코드와 독립적으로 확인한 매핑과 계산값을 사용한다. 8시간 경계값, 02시 시작, 재실 1분, 누락 1분, 기저부하 0, 면적 0, 공유 구역, 중복 경로를 각각 분리해 시험한다. 고정 기준 시각과 동일 시드로 다시 적재한 뒤 결과를 비교한다. SQL·모델별 응답 시간과 원본·집계 간 오차는 데이터 규모 및 실행 방식과 함께 기록한다. 선택 기능 D-2를 구현하면 다른 계통 문서가 검색되지 않고 답변의 모든 청크 ID가 반환 근거에 포함되는지도 확인한다.

### 9.3 추가 시나리오 07

[Energy Tree 상세 설계](energy-tree.md)에 구현 단계, SQL, API, 90초 영상 구성과 ET01~ET09를 정의한다. 기존 15일 일정은 Clinic 기준이다. Energy Tree는 P01·P02의 공통 실행 환경에서 BDG2 데이터 준비 → 계층과 TAG 집계 → 결측 비교 → 연간 ARRAY와 파일 왕복 → 화면 연동 순으로 진행한다. 두 시나리오의 데이터와 시험 결과를 따로 관리한다. ET01~ET09의 검증 범위와 제한은 [시험 결과](verification.md)에 기록했다.

## 10. 시험 이슈 관리

[시험 이슈 목록](test-issues.md)을 각 시험이 끝날 때 갱신한다. 시험자는 9.1절의 P01~P10, 시나리오 A~D-2 또는 Energy Tree의 ET01~ET09와 연결해 실패, 실행 차단, 잘못된 수치, 매뉴얼과의 차이를 기록한다. 예상한 오류가 정확히 발생한 음성 시험은 통과로 처리한다.

1. **발견** — 같은 현상이 있는지 확인한다. 새 문제는 고유 ID를 부여하고 목록에 영향과 상태를 적는다. 실행 자체가 막힌 경우 환경 문제로 구분한다.
2. **재현** — 패키지와 코드 버전, 데이터 기준 시각, 최소 입력, 실행 순서, 기대값과 실제값을 남긴다. 매뉴얼 차이는 2.1절의 해당 원고와 비교한다.
3. **조치와 재시험** — 원인, 우회책과 수정 내용을 구분한다. 수정 후 원래 실패 조건과 관련 시나리오를 다시 실행하고 결과를 기록한 뒤 종결한다. 우회책만 통과한 원래 문제는 계속 추적한다.
4. **인수** — 시연 전 미해결 항목과 영향받는 시나리오를 확인한다. 필수 시험이 차단됐거나 수치 오류가 남아 있으면 해당 시나리오의 통과 판정을 보류한다.
