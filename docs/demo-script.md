# BIM 설계 정보가 에너지 차트가 되기까지

**시연 대본 3안 · 9분 36초 · 한국어 자막 96개 · 화면 녹화 전 검토용**

BIM과 온톨로지를 처음 접하는 개발자와 건물 운영자가 함께 보는 영상이다. 2층 회의실 `2D20`을 처음부터 끝까지 따라간다. 먼저 회의실과 도서실이 왜 같은 온도 그래프를 보는지 알아본다. 이어서 “면적당 전기를 가장 많이 쓴 방은 어디일까?”라고 질문하고, 검색한 층에서 전력계를 찾아 2D20과 2B8이 공동 1위가 된 이유를 확인한다.

- 왼쪽 열은 장면 시작 시각, 가운데는 시연자의 조작, 오른쪽은 [SRT 초안](bim-demo.ko.srt)에 들어가는 문구다. 6초 단위의 예상 시간이며 최종 자막은 촬영본에 맞춘다.
- 설치 장면에서 준비 과정을 먼저 한 번 보여 준다. 다음 장면은 설치 중 실행된 코드를 다시 펼쳐 보는 순서다. 동영상에는 설치 대기 시간을 생략했음을 표시한다.
- 실제 서비스는 REST와 재귀 SQL을 사용한다. 6장의 GraphQL은 연동 형태를 설명하는 설계 예시다. GraphQL 실행 결과로 오인하지 않도록 예시 화면과 실제 요청 화면을 구분한다.
- 8장에서는 실제 앱의 질문 처리와 별도 표에서 진행하는 HNSW 실험을 화면 상단에 구분해 표시한다. 실험이 끝나면 같은 질문의 응답으로 돌아온다.
- 화면에는 인증 정보, 토큰, 개인 경로를 노출하지 않는다. 측정값의 출처와 시연용 합성 구간은 범례에 남긴다.

## 전체 순서

| 구간 | 내용 |
|---|---|
| 00:00–00:48 | 1. 샘플 데이터 설명 |
| 00:48–01:30 | 2. 온톨로지 개념 |
| 01:30–02:24 | 3. Neo와 데모 패키지 설치 |
| 02:24–03:24 | 4. IFC에서 공간과 설비 관계 추출 |
| 03:24–04:24 | 5. 관계와 검색 벡터, 시계열 데이터 저장 |
| 04:24–05:18 | 6. 그래프 탐색과 시계열 질의 |
| 05:18–06:00 | 7. 이상 경고와 실시간 입력 |
| 06:00–08:24 | 8. Ollama 자연어 질의와 Neo 벡터 인덱스 비교 |
| 08:24–09:12 | 9. Energy Tree 다중 건물 비교 |
| 09:12–09:36 | 10. 독립 검증 결과 |

## 1. 샘플 데이터 설명

[원자료 출처](../README.md#자료-출처) · [다운로드 명령](../loader/download.sh)

| 시작 | 실행 화면과 조작 | 한국어 자막 |
|---|---|---|
| 00:00 | Clinic 건축 IFC의 2층 평면과 실 목록을 연다. 화면 제목은 ‘BIM으로 살펴보는 건물 에너지 관리 시스템(BEMS)’. 2D20을 선택한다. | 병원 설계 파일에서 2층 회의실을 찾아보겠습니다.<br>이 방의 온도와 전력량은 어디서 읽을 수 있을까요? |
| 00:06 | BIM(Building Information Modeling)의 전체 이름과 실 외곽선, 속성 창의 Name·LongName·면적을 가리킨다. | BIM은 건물을 디지털 모델로 만들어<br>형상, 공간, 설비 정보를 한데 관리하는 방식입니다. |
| 00:12 | 회의실 코드 2D20과 면적 30.71 m²를 차례로 강조한다. | 이 방의 실 번호는 2D20입니다.<br>모델에 기록된 면적은 약 30.71제곱미터입니다. |
| 00:18 | Clinic_Architectural.ifc와 Clinic_HVAC.ifc를 나란히 표시한다. | 이런 건물 정보를 주고받는 표준 파일 형식이 IFC입니다.<br>이번 예제에는 IFC 파일이 두 개 있습니다. |
| 00:24 | 건축 파일의 IfcSpace와 설비 파일의 공조기·덕트·급기구를 비교한다. | 건축 파일에는 층과 방이 있습니다.<br>설비 파일에는 공조 장치와 그 연결 정보가 있습니다. |
| 00:30 | Building 59의 ele.csv, occ.csv, zone_temp_interior.csv에서 시간 열과 관측 열을 확대한다. | 전력과 재실, 온도의 변화는 미국 버클리의<br>Building 59에서 측정한 자료를 사용합니다. |
| 00:36 | 원자료와 시연용 계측점을 구분해 표시한다. 수도와 이상 구간에 ‘합성’ 표시를 붙인다. | 그 측정 패턴을 병원의 방과 설비에 맞게 나눠 배치했습니다.<br>수도 사용량과 이상 상황은 시연용으로 합성했습니다. |
| 00:42 | BDG2의 건물 메타데이터와 시간별 계량기 표를 보여 준 뒤 Clinic의 2D20으로 돌아온다. | 여러 건물을 비교할 때는 공개 계량 자료인<br>Building Data Genome 2를 씁니다. |

## 2. 온톨로지 개념

[공간·설비 관계 정의](design.md) · [관계 검사 규칙](../mapping/clinic.shacl.ttl)

| 시작 | 실행 화면과 조작 | 한국어 자막 |
|---|---|---|
| 00:48 | 2D20의 실 속성과 CLINIC.F2.Z-VAV-78.TEMP의 시계열을 좌우에 놓는다. | 방은 2D20, 온도 태그에는 VAV-78이 보입니다.<br>두 이름은 어떻게 연결될까요? |
| 00:54 | 2D20, 2층, 회의실 구역, 온도 센서를 각각 한 개의 점으로 표시한다. | 먼저 방, 층, 공조 구역, 센서처럼<br>따로 구분해 다룰 대상을 정합니다. |
| 01:00 | 2층에서 2D20으로 화살표를 연결하고 ‘포함한다’를 붙인다. | 다음은 관계입니다. ‘2층은 회의실을 포함한다’처럼<br>대상과 대상이 어떻게 이어지는지 정합니다. |
| 01:06 | 공간·설비·센서의 종류와 관계 이름을 한 화면에서 보여 준다. | 어떤 대상이 있고 서로 어떻게 연결되는지<br>공통된 용어로 정리한 것이 온톨로지입니다. |
| 01:12 | BOT의 Building → Storey → Space를 따라간다. | 건물, 층, 방의 포함 관계는<br>건물 공간을 표현하는 표준 어휘인 BOT로 기록합니다. |
| 01:18 | Brick의 AHU → VAV → HVAC Zone, Zone → Point를 강조한다. | 설비와 센서는 Brick으로 표현합니다.<br>공기를 보내는 관계와 센서를 갖는 관계를 구분합니다. |
| 01:24 | 구역에서 2D20과 2D21로 갈라지는 경로를 표시한다. 두 전력계는 각각 따로 보인다. | 회의실과 도서실은 한 구역의 온도 센서를 공유합니다.<br>두 방의 전력계는 각각 따로 있습니다. |

## 3. Neo와 데모 패키지 설치

[설치](../setup.sh) · [Neo 기동](../start-neo.sh) · [서비스 등록](../deploy.sh)

| 시작 | 실행 화면과 조작 | 한국어 자막 |
|---|---|---|
| 01:30 | Linux 터미널에서 git clone 후 저장소로 이동한다. README와 setup.sh를 연다. | 이제 Linux에 데모를 설치합니다.<br>저장소를 내려받고 설치 스크립트부터 살펴보겠습니다. |
| 01:36 | setup.sh의 패키지 이름과 보관 릴리스 이름을 확대한다. | Linux x64용 Machbase Neo를 설치합니다.<br>시험에 쓴 패키지를 그대로 내려받습니다. |
| 01:42 | 터미널에서 비밀번호를 비표시로 입력한 후 bash setup.sh를 실행한다. | 비밀번호는 화면에 보이지 않게 입력합니다.<br>설치는 bash setup.sh 한 줄로 시작합니다. |
| 01:48 | 배포 ZIP과 실행 파일의 SHA-256 검증 결과를 보여 준다. | 내려받은 파일의 해시를 비교해<br>검증에 쓴 패키지와 같은지 확인합니다. |
| 01:54 | Python 가상환경과 IfcOpenShell 설치, 데이터 파일 검증 결과를 보여 준다. | 설치 스크립트는 IFC를 읽는 도구와<br>시계열을 가공할 Python 환경을 준비합니다. |
| 02:00 | Ollama 모델 목록의 qwen2.5:1.5b와 bge-m3를 강조한다. | Ollama에서 Qwen은 질문을 분류합니다.<br>BGE-M3는 검색할 글을 숫자로 바꿉니다. |
| 02:06 | start-neo.sh의 --data, --file, --http-port와 실제 기동 결과를 보여 준다. | Neo는 데모 전용 데이터 폴더를 사용해 실행합니다.<br>웹 화면과 API는 15654 포트를 씁니다. |
| 02:12 | setup.sh 하단의 Python 실행 순서와 deploy.sh를 한 화면에 둔다. | 이어서 공간과 설비를 추출하고 측정값을 적재합니다.<br>마지막으로 데모를 Neo 서비스로 등록합니다. |
| 02:18 | deploy.sh에서 servicectl install, bems, service.js를 강조한다. 설치 완료 후 health 응답을 확인한다. | Neo에 등록한 서비스 이름은 bems입니다.<br>상태 API로 노드 수와 적재 건수를 확인합니다. |

## 4. IFC에서 공간과 설비 관계 추출

[IFC 추출 코드](../loader/extract_ifc.py) · [독립 대조 시험](../checks/ifc.py)

| 시작 | 실행 화면과 조작 | 한국어 자막 |
|---|---|---|
| 02:24 | 설치 흐름 중 extract_ifc.py로 돌아온다. ifc.open과 by_type 호출을 확대한다. | 설치하는 동안 데이터는 어떻게 변환됐을까요?<br>먼저 IfcOpenShell로 두 IFC 파일을 엽니다. |
| 02:30 | IfcBuilding, IfcBuildingStorey, IfcSpace와 해당 객체 목록을 차례로 보여 준다. | 객체 종류로 건물과 층을 찾고<br>IfcSpace에서 방마다 정보를 읽습니다. |
| 02:36 | 2D20의 GlobalId와 GSA BIM Area, 층 정보를 선택한다. | 화면에서 클릭한 방을 데이터에서 바로 찾을 수 있도록<br>고유 식별자와 층, 실 번호, 면적을 함께 저장합니다. |
| 02:42 | space_layout.json의 outline과 height, 같은 위치의 3D 공간을 나란히 보여 준다. | 방의 윤곽선과 높이도 따로 저장합니다.<br>화면의 3D 모델은 이 정보로 그립니다. |
| 02:48 | report.json의 arch 269, hvac 263을 강조한다. | 건축 파일에는 269실, 설비 파일에는 263실이 있습니다.<br>순서만 보고 짝지으면 엉뚱한 방끼리 연결될 수 있습니다. |
| 02:54 | space_match.csv의 2D20과 geometry 사례 한 줄을 각각 강조한다. | 설비 파일의 254실은 층과 실 번호로 연결했습니다.<br>7실은 방의 위치와 모양을 대조해 찾았습니다. |
| 03:00 | 3R05·3R06의 미대응 행과 report.json의 routes를 나란히 확인한다. | 옥상의 두 공간은 짝을 찾지 못했습니다.<br>억지로 연결하지 않고 보고서에 남겼습니다. |
| 03:06 | IfcRelConnectsPortToElement와 IfcRelConnectsPorts, SOURCE → SINK를 강조한다. | 다음은 공기 흐름입니다. 설비의 연결 지점을 읽어<br>공기가 나가는 쪽에서 들어가는 쪽으로 따라갑니다. |
| 03:12 | AHU-2에서 VAV-78까지 이어지는 경로를 표시한다. | 공조기 AHU-2에서 나온 공기는<br>풍량 조절 장치인 VAV-78을 거쳐 방으로 갑니다. |
| 03:18 | VAV-78 아래의 두 실과 온도 계측점을 보여 준다. DERIVED 표시를 강조한다. | VAV-78이 공기를 보내는 방을 하나로 묶으면<br>회의실과 도서실이 속한 공조 구역이 됩니다. |

## 5. 관계와 검색 벡터, 시계열 데이터 저장

[계측점 생성](../loader/map_points.py) · [관계 테이블](../sql/01_ontology.sql) · [시계열 테이블](../sql/02_tag.sql) · [ROLLUP 확인](../sql/templates/rollup_gap.sql)

| 시작 | 실행 화면과 조작 | 한국어 자막 |
|---|---|---|
| 03:24 | map_points.py의 point()와 point_list.csv의 2D20.ELEC, Z-VAV-78.TEMP를 비교한다. | 이제 시연용 계측점을 연결합니다.<br>회의실에는 전력계를, 공조 구역에는 온도 센서를 붙입니다. |
| 03:30 | ONT_NODE의 node_id, node_class, code, tag_name을 강조한다. | 온톨로지의 대상 하나하나를 노드라고 합니다.<br>노드 테이블에는 번호, 종류, 태그 이름을 저장합니다. |
| 03:36 | ONT_EDGE의 실제 source_id, predicate, target_id를 읽고 코드명으로 표시한다. | 관계 한 줄에는 출발점과 관계, 도착점을 적습니다.<br>여기서는 VAV-78이 공기를 보내는 구역이 보입니다. |
| 03:42 | clinic.ttl과 SHACL OK 1171 1721 출력 및 관계 제약을 보여 준다. | 방의 소속 층과 센서별 태그 수를 규칙으로 검사했습니다.<br>노드 1,171개와 관계 1,721개가 모두 통과했습니다. |
| 03:48 | F2의 search_text에서 ‘2층’, ‘이층’, ‘Second Floor’를 가리킨다. 2D20의 ‘미팅룸’도 함께 표시한다. | 같은 층을 ‘2층’이나 ‘이층’이라고 부를 수 있습니다.<br>여러 이름을 F2라는 한 노드에 모아 둡니다. |
| 03:54 | loader/load.py에서 embed 호출과 ONT_NODE.embedding을 연결한다. 벡터가 있는 390개 노드를 표시한다. | 이름을 숫자 목록으로 바꾸는 과정을 임베딩이라고 합니다.<br>BGE-M3로 검색용 벡터 390개를 만들었습니다. |
| 04:00 | BEMS_DATA의 name, time, value와 point_list.csv에서 같은 태그를 강조한다. | 태그는 측정값을 찾아갈 때 쓰는 이름입니다.<br>관계로 찾은 태그로 시계열 테이블의 시간과 값을 읽습니다. |
| 04:06 | 15분 4 kW 시험 입력과 1분 환산식, DB에서 계산한 1 kWh를 보여 준다. | 4킬로와트로 15분을 쓰면 1킬로와트시입니다.<br>1분 단위로 나눠 저장해도 합계가 그대로인지 확인합니다. |
| 04:12 | 고정 데이터 태그 수, 측정 분 수, 적재 건수를 차례로 표시한다. | 187개 태그의 30일치 분 단위 값,<br>모두 8,078,400건을 적재했습니다. |
| 04:18 | SEC → MIN → HOUR 순서와 완료 후 GAP 0을 보여 준다. | 저장이 끝나도 ROLLUP 집계는 계속될 수 있습니다.<br>단계마다 미처리 건수가 0인지 확인합니다. |

## 6. 그래프 탐색과 시계열 질의

[공간 SQL](../sql/templates/space_points.sql) · [공조 영향 SQL](../sql/templates/impact.sql) · [시연 화면](screens/ahu.png)

| 시작 | 실행 화면과 조작 | 한국어 자막 |
|---|---|---|
| 04:24 | 웹 화면에서 2층을 선택하고 2D20 회의실을 클릭한다. 선택 표시와 관계 그래프를 같이 잡는다. | 3D 화면에서 회의실을 눌러 보겠습니다.<br>전용 전력계와 구역 온도 센서가 함께 나타납니다. |
| 04:30 | 관계 그래프에서 구역 온도 센서를 클릭한 뒤 태그 이름을 확대한다. | 온도 센서를 누르면 24시간 그래프가 열립니다.<br>방 번호와 태그 이름이 달라도 구역을 통해 연결됩니다. |
| 04:36 | AHU-02 공급 범위를 클릭한다. 그래프에서 공조기에서 구역으로 이동한다. | 이번에는 반대로 공조기에서 출발해 보겠습니다.<br>이 공조기는 모두 몇 개의 방에 공기를 보낼까요? |
| 04:42 | 편집기에서 GraphQL 연동 설계 예시를 표시한다. ‘제안 예시 · 미구현’ 표기를 유지한다. | GraphQL을 연동한다면 요청은 이런 모습이 됩니다.<br>공조기 번호와 받고 싶은 방·구역 항목만 적습니다. |
| 04:48 | 실제 GET /api/equip/AHU-02/impact 호출과 응답의 rooms, zones를 보여 준다. | 지금 데모에서는 같은 요청을 REST API로 처리합니다.<br>서버가 Neo에 보내는 SQL을 열어 보겠습니다. |
| 04:54 | SQL 보기에서 impact.sql의 시작 조건과 UNION ALL을 강조한다. | 재귀 SQL은 공조기에서 출발해<br>찾아낸 장비를 다시 다음 탐색의 출발점으로 삼습니다. |
| 05:00 | brick:feeds와 depth 조건, brick:hasPoint와 DISTINCT를 차례로 강조한다. | 공기 공급 관계만 두 단계 따라가 구역을 찾고,<br>구역에 연결된 온도 태그를 중복 없이 모읍니다. |
| 05:06 | 다음 trace에서 name IN 조건과 ROLLUP('min',10,time)을 강조한다. | 이 태그 목록을 두 번째 SQL에 넘겨<br>구역별 온도를 10분 단위로 집계합니다. |
| 05:12 | SQL 창을 닫고 61구역·81실과 회의실 구역의 +3 °C 편차를 가리킨다. | 이 공조기는 61개 구역, 81실에 공기를 보냅니다.<br>회의실 구역은 나머지 60개 구역 평균보다 3도 높았습니다. |

## 7. 이상 경고와 실시간 입력

[판정 코드](../jsh/rules.js) · [MQTT 재생](../loader/simulate.py) · [TQL 결과](screens/tql.png)

| 시작 | 실행 화면과 조작 | 한국어 자막 |
|---|---|---|
| 05:18 | 누수 카드를 클릭하고 2C22의 수도 그래프와 22~06시 강조 영역을 보여 준다. | 다음은 야간 누수 사례입니다.<br>밤 10시부터 아침 6시까지 탕비실 사용량을 살펴봅니다. |
| 05:24 | 재실 탭에서 0을 확인하고 수도 탭으로 돌아온다. 0.020 기준선을 가리킨다. | 8시간 내내 사람이 없었습니다.<br>사용량이 가장 적었던 한 시간에도 20리터를 넘겼습니다. |
| 05:30 | 시간당 36 L, 총량 288 L를 계산해 보여 준다. | 매시간 36리터씩, 모두 288리터가 흘렀습니다.<br>그래서 누수 의심 경고가 한 건 발생했습니다. |
| 05:36 | 1층 사무실의 야간 과소비 카드와 전력량 차트, 7일 기준값을 보여 준다. | 1층 사무실은 지난 7일 밤의 평균과 비교합니다.<br>이번 밤의 평균 전력은 그 2.5배입니다. |
| 05:42 | 운영 대시보드를 열고 power.tql의 SQL과 CHART, 실제 두 차트를 연결한다. | 운영 대시보드는 Neo의 TQL로 만들었습니다.<br>사무실 전력량과 탕비실 수도 사용량을 나란히 보여 줍니다. |
| 05:48 | 공간 분석으로 돌아와 실시간 모드를 켠다. 시뮬레이터 한 분 전송 명령을 실행한다. | 이제 MQTT로 1분치 측정값을 보내 보겠습니다.<br>데모 시각은 마지막으로 저장된 시각에서 이어집니다. |
| 05:54 | 갱신 전후의 가상 시각과 규칙 입력 건수를 보여 준다. 고정 모드로 돌아간다. | 새 표본은 차트와 판정에 한 번씩만 반영됩니다.<br>이제 고정 시각으로 돌아가 두 층을 비교하겠습니다. |

## 8. Ollama 자연어 질의와 Neo 벡터 인덱스 비교

[Ollama 호출과 검색 SQL](../jsh/search.js) · [인덱스 비교 실험](../checks/scene8.py) · [공간 확정과 순위 계산](../jsh/service.js) · [답변 화면](screens/rank.png)

### 8-1. 질문을 어떤 계산으로 바꿀까?

| 시작 | 실행 화면과 조작 | 한국어 자막 |
|---|---|---|
| 06:00 | 고정 모드에서 2D20의 면적과 전력량을 보여 준 뒤 질문란으로 이동한다. | 처음에 본 회의실은 약 31제곱미터였습니다.<br>방 크기를 고려하면 전기를 얼마나 쓴 걸까요? |
| 06:06 | ‘1층과 2층 중 면적당 전력 사용량이 가장 높은 공간은?’을 입력하고 질문하기를 누른다. | 1층과 2층을 통틀어 제곱미터당 전기를<br>가장 많이 쓴 방을 찾아보겠습니다. |
| 06:12 | 브라우저의 POST /api/ask에서 question을 강조한 뒤 서버의 /api/generate 호출로 이동한다. | 데모 서버는 질문 전체를 로컬 Ollama로 보냅니다.<br>Qwen 모델에 어떤 계산이 필요한지 묻습니다. |
| 06:18 | trace의 predicted와 intent에서 EUI_RANK를 짚고 서버의 ‘면적’, ‘전력’ 검사 조건을 보여 준다. | 모델은 면적당 전력 순위를 제안했습니다.<br>서버가 ‘면적’과 ‘전력’을 확인해 계산 방식을 정합니다. |
| 06:24 | 질문에서 ‘1층’, ‘2층’에 밑줄을 긋고 /api/embed의 input과 trace의 bge-m3 두 줄을 연결한다. | 이제 비교할 층을 찾습니다. 서버가 질문에서<br>‘1층’과 ‘2층’을 골라 BGE-M3에 각각 보냅니다. |
| 06:30 | ‘2층’의 응답 길이 1,024와 5장에서 저장한 F2의 VECTOR(1024)를 나란히 보여 준다. | ‘2층’도 숫자 1,024개로 바뀌었습니다.<br>저장된 이름과 같은 방식으로 만든 벡터입니다. |

### 8-2. 벡터 인덱스는 어떻게 후보를 찾을까?

| 시작 | 실행 화면과 조작 | 한국어 자막 |
|---|---|---|
| 06:36 | **별도 실험 · 벡터 검색** 표시를 유지한다. checks.scene8의 복사 건수와 검색어 ‘2층’을 확대한다. | 잠시 ‘2층’만 가지고 두 검색 방식을 비교하겠습니다.<br>데모의 벡터 390개를 별도 표에 복사했습니다. |
| 06:42 | VECTOR_SEARCH에서 METRIC COSINE, MODE EXACT, TOP_K 3을 짚고 SOURCE_ROWS=390을 표시한다. | 정확 검색은 390개를 하나씩 비교합니다.<br>벡터의 방향이 가장 비슷한 세 개를 고릅니다. |
| 06:48 | CREATE INDEX … INDEX_TYPE HNSW와 인덱스 준비가 끝난 상태를 보여 준다. | 벡터가 많아지면 하나씩 비교하는 데 시간이 걸립니다.<br>그래서 가까운 벡터끼리 미리 연결해 둡니다. |
| 06:54 | ‘HNSW 개념도’에서 위쪽의 긴 연결과 아래쪽의 짧은 연결을 짚는다. ‘공조 관계’와 ‘벡터 유사도’를 구분한다. | HNSW 인덱스는 이 연결을 여러 단계로 나눕니다.<br>먼저 방향을 잡고 가까운 이웃을 찾아갑니다. |
| 07:00 | 같은 벡터로 MODE AUTO를 실행한다. explain -f에서 HNSW, ACTUAL=ANN_DIRECT, CANDIDATES=100을 가리킨다. | 실행 기록을 보니 Neo가 HNSW를 사용했습니다.<br>이번 검색에서 추린 후보는 100개입니다. |
| 07:06 | 두 결과의 F2 → 2R02 → 2BS2를 위아래로 맞춘다. F2 옆에 ‘2층’을 붙인다. | 근사 검색은 정확 검색과 결과가 달라질 수 있습니다.<br>이번에는 상위 세 개가 순서까지 같았습니다. |

### 8-3. 앱은 ‘2층’을 어떤 공간에 연결할까?

| 시작 | 실행 화면과 조작 | 한국어 자막 |
|---|---|---|
| 07:12 | **실제 앱 · 하이브리드 검색**으로 전환한다. SQL 보기의 HYBRID_SEARCH에서 MODE EXACT를 짚는다. | 앱으로 돌아가겠습니다. 실제 질문을 처리할 때는<br>벡터를 직접 비교하는 정확 검색을 씁니다. |
| 07:18 | F2와 2D20의 search_text에서 ‘2층’을 강조한다. ONT_NODE_BM25가 연결된 열을 보여 준다. | ‘2층’은 층 이름에도, ‘2층 회의실’에도 들어 있습니다.<br>이렇게 글자가 일치하는 후보는 BM25로 찾습니다. |
| 07:24 | 벡터와 텍스트의 후보 목록을 나란히 놓는다. VECTOR_CANDIDATES 50, TEXT_CANDIDATES 50, TOP_K 3을 강조한다. | Neo는 두 검색에서 각각 최대 50개를 뽑고,<br>두 목록의 순위를 합쳐 세 후보를 남깁니다. |
| 07:30 | 응답의 entities에서 ‘2층’의 matches를 펼쳐 F2, 2D20, 2C08을 차례로 표시한다. | 첫 번째는 2층 전체를 가리키는 F2입니다.<br>처음에 본 회의실 2D20도 두 번째로 나옵니다. |
| 07:36 | resolve의 정확 일치 조건과 F2의 등록 이름 ‘2층’을 대조한다. 최종 노드 11·12를 F1·F2로 표시한다. | 등록한 이름이나 별칭과 딱 맞는 대상이 하나면 우선합니다.<br>이렇게 1층은 F1, 2층은 F2로 정해집니다. |
| 07:42 | 응답의 검색 후보에서 F1·F2 아래 방 목록으로 전환한다. 2D20에서 전용 전력 태그로 이어지는 선을 강조한다. | 2D20이 검색에서 두 번째였죠. 전력 순위는 어떨까요?<br>두 층에 속한 방마다 전력계를 찾아보겠습니다. |

### 8-4. 면적당 전력량이 가장 높은 방은 어디일까?

| 시작 | 실행 화면과 조작 | 한국어 자막 |
|---|---|---|
| 07:48 | population에서 totalRooms 263, noMeter 232, eligibleRooms 31을 보여 준다. | 두 층의 263실 중 232실에는 전용 전력계가 없습니다.<br>이번 비교 대상은 나머지 31실입니다. |
| 07:54 | 고정 시각 기준 전날 정오부터 당일 정오 직전까지 24시간을 선택한다. 2D20의 합계와 면적을 나란히 놓는다. | 회의실의 24시간 전력량은 약 40.12킬로와트시입니다.<br>이 값을 BIM에서 읽은 방 면적으로 나눕니다. |
| 08:00 | 2D20과 2B8의 kWh, m², kWh/m²를 같은 표에 놓는다. 반올림한 표시값임을 명시한다. | 2B8은 약 16.51킬로와트시를 썼습니다.<br>사용량은 훨씬 적지만 방 크기도 그만큼 작습니다. |
| 08:06 | 답변의 공동 1위 두 곳과 1.3063 kWh/m²를 강조한다. | 두 방 모두 제곱미터당 약 1.31킬로와트시입니다.<br>31실 중 2D20과 2B8이 공동 1위입니다. |
| 08:12 | SQL 보기에서 LATEST ON과 기준 시각 조건을 확대한다. latest의 태그와 시각을 짚는다. | 회의실 전력계의 마지막 기록은 오전 11시 59분입니다.<br>기준 시각인 정오 바로 전까지 값이 들어왔습니다. |
| 08:18 | 모델의 EUI_RANK, F1·F2, 전력량과 면적, 공동 1위를 한 줄씩 표시한다. | 모델이 질문의 뜻을 분류하고 Neo가 측정값을 모았습니다.<br>서버는 그 값을 면적으로 나눠 순위를 매겼습니다. |

## 9. Energy Tree 다중 건물 비교

[계량기 조회 SQL](../sql/templates/meters.sql) · [연간 배열](../loader/annual.py) · [집계·내보내기](../jsh/energy_tree.js) · [화면](screens/energy.png)

| 시작 | 실행 화면과 조작 | 한국어 자막 |
|---|---|---|
| 08:24 | Energy Tree로 전환한다. BDG2의 Bobcat·Fox와 2017년 첫 7일, 전력 조건을 보여 준다. | 한 건물에서 여러 건물로 범위를 넓혀 보겠습니다.<br>두 사이트의 건물 173개와 계량기 422대를 비교합니다. |
| 08:30 | 전체 → Bobcat → Education → 건물 → electricity 순으로 클릭한다. | 사이트와 건물 용도를 고르면<br>그 아래에 있는 전력계만 골라 다시 집계합니다. |
| 08:36 | 전력량 합계와 수집 대수, 결측 유지·0 대입·선형 보간 선택 메뉴를 표시한다. | 기록이 없는 시간과 사용량이 0인 시간은 다릅니다.<br>합계 옆에 값을 보낸 계량기 수도 표시합니다. |
| 08:42 | 8시간 시험 데이터에서 0·3·7시 관측값과 FILL 정책별 결과를 비교한다. | 빈 시간을 앞뒤 값으로 채울 때도 한도를 둡니다.<br>한도가 3시간이면 4시간 떨어진 두 값 사이는 비워 둡니다. |
| 08:48 | ET_ANNUAL 스키마와 2016·2017년 배열 길이, 연간 비교 차트를 확대한다. | 계량기별로 1년치 시간별 값을 배열 하나에 담습니다.<br>윤년은 8,784개, 평년은 8,760개입니다. |
| 08:54 | ARRAY_SLICE, ARRAY_VALID_MASK와 2월 29일 위치를 보여 준다. | 필요한 구간만 잘라 읽고 값이 있는 칸을 확인합니다.<br>두 해를 비교할 때는 2월 29일을 고려해 날짜를 맞춥니다. |
| 09:00 | 구조화 파일 입력과 JSONL 변환 경로를 보여 주고 NPY·NPZ 내보내기를 누른다. | 이번 빌드에서는 긴 배열을 JSONL로 바꿔 적재합니다.<br>시간별 값은 NPY와 NPZ 파일로 내보냅니다. |
| 09:06 | 계량기 5의 2017년 파일을 READ로 재조회한다. 8,760개 중 유효값 3,577개를 강조한다. | 8,760시간 중 3,577시간에 값이 있습니다.<br>다시 읽어 보니 빈칸의 위치도 원본과 같습니다. |

## 10. 독립 검증 결과

[시험 결과](verification.md) · [재현 시험](../checks/run.sh) · [제약과 재시험 이력](test-issues.md)

| 시작 | 실행 화면과 조작 | 한국어 자막 |
|---|---|---|
| 09:12 | checks/ifc.py 결과와 변환 방향을 반대로 그린 도식을 보여 준다. | 급기구에서 공조기까지 거꾸로 따라가 봤습니다.<br>115개 구역 모두 담당 방 목록이 일치했습니다. |
| 09:18 | checks/clinic.py와 checks/rules.cjs의 양성·경계·정상 대조 결과를 표시한다. | 준비한 이상 사례 세 건을 모두 찾았고,<br>정상 대조군에서는 잘못된 경고가 한 건도 없었습니다. |
| 09:24 | 별칭 시험 20/20과 별도 계산한 31실의 순위 검증 결과를 보여 준다. | 별칭 20개 모두 첫 번째 검색 결과가 정답이었습니다.<br>31실의 전력 순위도 원본에서 다시 계산해 확인했습니다. |
| 09:30 | 처음의 2D20 회의실로 돌아온다. 실, 구역, 센서, 그래프를 한 화면에 유지한다. | 회의실의 온도는 구역 센서에서 읽었습니다.<br>전력량은 방 면적으로 나눠 다른 방과 비교했습니다. |

## 부록 · 화면에 띄울 코드와 그림

### 1~2장 · 서로 다른 데이터를 연결하는 그림

```text
건축 IFC     Clinic ──hasStorey──▶ 2층 ──hasSpace──▶ 2D20 회의실

설비 IFC     AHU-2 ──feeds──▶ VAV-78 ──feeds──▶ Z-VAV-78
                                               ├─hasPart──▶ 2D20 회의실
                                               ├─hasPart──▶ 2D21 도서실
                                               └─hasPoint─▶ 구역 온도 센서
                                                             │
시계열       CLINIC.F2.Z-VAV-78.TEMP  ◀─────────── 태그 이름 ─┘
```

건축 파일에 있는 원본 공간과 설비 파일에 있는 장비에는 IFC, 급기 경로를 따라 계산한 구역에는 DERIVED, 데모에서 추가한 계측점에는 SYNTH를 표시한다. 원본의 장비 코드는 AHU-2이고 화면 별칭은 AHU-02다. 회의실의 전용 전력 태그는 `CLINIC.F2.2D20.ELEC`다.

### 3장 · 설치와 서비스 확인

저장소 읽기 권한을 가진 계정으로 GitHub CLI에 로그인한 Linux x64 환경에서 시작한다. 터미널에 비밀번호 값과 인증 출력은 담지 않는다.

```bash
git clone https://github.com/machbase/bim-demo.git
cd bim-demo
read -rsp 'Neo SYS password > ' BEMS_DB_PASSWORD
export BEMS_DB_PASSWORD
bash setup.sh
curl -fsS http://127.0.0.1:15654/web/services/bems/api/health
```

설치 스크립트는 Neo 기동 후 아래 순서로 실행한다. 녹화에서는 명령을 두 번 실행하지 않고 설치 로그와 각 파일을 함께 보여 준다.

```bash
python loader/extract_ifc.py   # 공간과 급기 경로
python loader/map_points.py    # 계측점과 온톨로지 검증
python loader/prepare_b59.py   # 30일 분 단위 데이터
python loader/load.py          # 관계와 TAG 적재
python loader/annual.py        # 별도 BDG2 데이터 처리
bash deploy.sh                 # 서비스 등록과 TQL 차트 생성
```

신규 설치 시 [deploy.sh](../deploy.sh)가 Neo 셸에서 실행하는 서비스 등록 명령이다. 설치된 서비스가 있으면 파일을 배포하고 서비스를 재시작한다.

```text
servicectl install --name bems --executable /work/bim-demo/jsh/service.js --working-dir /work/bim-demo --enable
```

### 4~5장 · 추출과 변환 코드

[extract_ifc.py](../loader/extract_ifc.py)의 핵심 흐름을 줄인 설명용 코드다. 실제 코드에서는 단위 환산, 공간 대응, 중복 검사도 함께 수행한다.

```python
for sp in arch.by_type("IfcSpace"):
    storey = element.get_aggregate(sp)
    guid = sp.GlobalId
    area = element.get_psets(sp, qtos_only=True)["GSA Space Areas"]["GSA BIM Area"]
    print(storey.Name, sp.Name, guid, area)
```

```python
# v는 VAV, z는 이 장치가 담당하는 공조 구역이다.
edge(v, "brick:feeds", z, "DERIVED")
for terminal in feeds[v]:
    if terminal in locations:
        edge(z, "brick:hasPart", locations[terminal], "DERIVED")
```

이어서 `.cache/data/space_match.csv`에서 2D20을 찾고 `point_list.csv`의 전력 태그와 구역 온도 태그를 대조한다. `report.json`의 unmatched 두 건도 보여 준다.

#### 서로 다른 이름을 하나의 노드에 저장하기

[적재기](../loader/load.py)는 검색할 노드의 코드와 별칭을 한 줄로 모은 뒤 BGE-M3로 임베딩한다. 아래 조회로 8장의 질문에 쓰일 이름과 벡터가 있는 노드 수를 확인한다. 화면에서는 1,024개 숫자를 펼치지 않는다.

```sql
SELECT node_id, code, search_text FROM ONT_NODE
WHERE code IN ('F2', '2D20') ORDER BY node_id;
SELECT COUNT(*) FROM ONT_NODE WHERE embedding IS NOT NULL;
```

| 노드 | 코드 | search_text |
|---:|---|---|
| 12 | F2 | F2 2층 이층 두 번째 층 Second Floor |
| 1106 | 2D20 | 2D20 2층 회의실 회의실 미팅룸 CONF. ROOM |

`ONT_NODE`의 노드 1,171개 중 390개에 임베딩이 있다. 8장의 별도 실험은 이 390개를 복사한다. `ONT_EDGE`의 공조 관계는 IFC에서 추출한 설비 연결을 나타낸다. HNSW의 연결은 벡터 간 거리를 기준으로 인덱스를 만들 때 생긴다.

### 6장 · GraphQL 연동 설계 예시

아래는 GraphQL 계층을 추가할 때 사용할 수 있는 **제안 질의**다. 현재 서비스에는 이 스키마와 GraphQL 엔드포인트가 없다. 편집기에서 요청 구조만 보여 준다.

```graphql
query SupplyArea {
  impact(ahu: "AHU-02") {
    rooms { code label }
    zones { tag delta alert }
  }
}
```

### 6장 · 현재 서비스에서 실행하는 질의

실제 API를 통해 공조기가 담당하는 방과 구역 수, 편차가 큰 구역을 확인한다. 아래 예시는 응답을 간단히 표시한다.

```bash
curl -fsS http://127.0.0.1:15654/web/services/bems/api/equip/AHU-02/impact |
  python3 -c 'import json,sys; d=json.load(sys.stdin)["data"]; print(len(d["rooms"]),len(d["zones"])); print([(z["tag"], round(z["delta"], 3)) for z in d["zones"] if z["alert"]])'
```

첫 번째 질의는 [impact.sql](../sql/templates/impact.sql)이다. 화면의 AHU-02는 `:ahu_id`에 2000으로 바인드된다.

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
SELECT zone_id, tag_name FROM points;
```

두 번째는 위에서 찾은 태그로 시계열을 읽는 질의다. 아래는 회의실 구역 하나를 확인하는 예시다. 실제 API에서는 같은 공조기의 전체 구역을 읽어 대상 구역을 뺀 평균과 비교한다. 이 빌드의 단일 결합 SQL 실행 제약은 [BIM-003](test-issues.md#bim-003)에 기록했다.

```sql
SELECT name, ROLLUP('min',10,time) AS tm,
       SUM(value), MAX(value), COUNT(value)
FROM BEMS_DATA
WHERE name IN ('CLINIC.F2.Z-VAV-78.TEMP')
  AND time >= TO_DATE('2026-12-15 13:00:00')
  AND time <  TO_DATE('2026-12-15 18:00:00')
GROUP BY name, tm
ORDER BY tm;
```

### 7장 · 실시간 반영

```bash
.cache/venv/bin/python loader/simulate.py --minutes 1
```

한 번 실행할 때마다 가상 시각이 한 분 전진한다. 자막에는 특정 분을 고정하지 않고 화면의 전후 시각을 비교한다.

### 8장 · 한 질문이 답변으로 바뀌는 과정

#### 8-1. 서버의 요청과 응답 확인

```text
브라우저  POST /api/ask      "1층과 2층 중 면적당 전력 사용량이 가장 높은 공간은?"
    ├─ Ollama /api/generate  Qwen → EUI_RANK → 서버가 질문 유형 확인
    ├─ Ollama /api/embed     BGE-M3 → ‘1층’과 ‘2층’에 각각 1,024차원 벡터
    ├─ Neo HYBRID_SEARCH     벡터와 텍스트로 후보 검색 → 서버가 F1·F2 확정
    └─ Neo 시계열 집계        실별 24시간 전력량 → 서버가 면적으로 나눠 순위 계산
```

[데모 서버](../jsh/service.js)에 질문을 한 번 보내고 응답에서 촬영할 항목만 출력한다. 실제 앱 요청 한 건에는 두 번의 층 검색이 들어 있다. 아래 출력에서 `predicted`는 모델의 제안이고 `intent`는 서버의 결정이다.

```bash
curl -fsS http://127.0.0.1:15654/web/services/bems/api/ask \
  -H 'Content-Type: application/json' \
  -d '{"question":"1층과 2층 중 면적당 전력 사용량이 가장 높은 공간은?"}' |
python3 -c '
import json, sys
response = json.load(sys.stdin)
for step in response["trace"]:
    if "predicted" in step:
        print(step["predicted"], "→", step["intent"])
    elif step["name"] == "엔티티 연결":
        print(step["binds"])
    elif "sql" not in step:
        print(step["name"])
data = response["data"]
for entity in data["entities"]:
    print(entity["id"], [m["code"] for m in entity["matches"]])
print(data["population"])
for room in data["rank"][:2]:
    print(room["code"], room["kwh"], room["area"], room["eui"])
print(data["answer"], data["latest"][:2])
'
```

[모델 호출부](../jsh/search.js)의 두 요청을 화면에 맞게 발췌했다. `model()`은 로컬 Ollama의 `http://127.0.0.1:21434/api/` 아래로 JSON을 전송한다. `prompt`에는 질문과 분류 기준이, `format`에는 허용한 질문 유형이 들어간다.

```javascript
// POST /api/generate · 질문 한 문장을 분류한다.
const response = model("generate", {
  model: "qwen2.5:1.5b", format, stream: false,
  options: { temperature: 0, num_predict: 48 }, prompt
}, trace);
const predicted = JSON.parse(response.response).intent;

// POST /api/embed · text에 "1층", "2층"을 한 번씩 넣는다.
const vector = model("embed", {
  model: "bge-m3", input: [text]
}, trace).embeddings[0];
if (vector.length !== 1024) throw new Error("임베딩 차원 오류");
```

브라우저에는 서버와 주고받은 `/api/ask`가 보인다. 서버 내부의 두 Ollama 호출은 코드와 응답의 `trace`로 보여 준다. 긴 벡터는 바인드 목록에서 `[1024 dimensions]`로 축약된다.

#### 8-2. 벡터 인덱스 비교 촬영

데모 설치와 적재를 마친 후 저장소 루트에서 실행한다. [비교 코드](../checks/scene8.py)는 매번 새 표에 벡터가 있는 행만 복사한다. 비교가 끝나면 그 표를 삭제한다. 화면에 **벡터 인덱스 비교 실험**을 표시하고, 앱으로 돌아올 때 **실제 질문 처리**로 바꾼다.

```bash
read -rs -p 'Neo SYS 암호 ' BEMS_DB_PASSWORD
echo
BEMS_DB_PASSWORD="$BEMS_DB_PASSWORD" .cache/venv/bin/python -m checks.scene8
unset BEMS_DB_PASSWORD
```

아래 SQL에서는 촬영용 표 이름을 `SCENE8_NODE`로 줄였다. 복사한 표에 인덱스를 만든 뒤 같은 질문 벡터를 바인드한다. 먼저 `MODE EXACT`로 기준 결과를 얻고, 모드만 `AUTO`로 바꿔 다시 실행한다. 두 질의 모두 텍스트 검색과 클래스 필터를 제외해 벡터 검색 경로만 비교한다. 인덱스는 비교 전에 한 번 만든다. 06:48에는 이미 실행한 생성문을 화면에 다시 띄운다.

```sql
CREATE INDEX SCENE8_VEC ON SCENE8_NODE(embedding)
  INDEX_TYPE HNSW DISTANCE=COSINE;
ALTER INDEX SCENE8_VEC WAIT TIMEOUT 60;

SELECT R.node_id, R.code
FROM VECTOR_SEARCH(
  TABLE SCENE8_NODE AS N, VECTOR N.embedding,
  QUERY_VECTOR TO_VECTOR(?,1024), SPACE 'bems-node-bge-m3',
  METRIC COSINE, MODE AUTO, TOP_K 3
) R;
```

Neo 셸의 `explain -f`에서 실제 선택한 경로를 읽는다. `AUTO`만 보고 HNSW 사용을 판단할 수 없다. Linux x64에서 확인한 결과는 다음과 같다.

| 검색어 | EXACT 상위 3개 | HNSW 상위 3개 |
|---|---|---|
| 1층 | F1 → 1AS1 → 1D18 | F1 → 1AS1 → 1D18 |
| 2층 | F2 → 2R02 → 2BS2 | F2 → 2R02 → 2BS2 |

- 정확 검색은 `ACTUAL=EXACT`, `SOURCE_ROWS=390`으로 표시됐다.
- HNSW는 `VECTOR SEARCH (HNSW)` 경로에서 `ACTUAL=ANN_DIRECT`, `CANDIDATES=100`을 기록했다. 후보 수는 그래프를 탐색하며 방문한 노드 수와 구분한다. 두 검색어에서 관측한 결과로 범위를 한정한다. 속도 향상이나 전체 검색어의 정확도를 추정하지 않는다.

#### 8-3. 앱의 하이브리드 검색으로 복귀

[적재 코드](../loader/load.py)에서 코드·한국어 이름·별칭·원본 이름을 합쳐 BGE-M3로 임베딩한다. [앱의 인덱스 생성 SQL](../sql/03_search.sql)은 `search_text`에 BM25를 만든다. [실제 질의](../jsh/search.js)의 첫 바인드는 검색어 벡터, 두 번째는 검색어 원문이다.

```sql
SELECT R.node_id, R.code, R.__SEARCH_SCORE
FROM HYBRID_SEARCH(
  TABLE ONT_NODE AS N, VECTOR N.embedding, TEXT N.search_text,
  QUERY_VECTOR TO_VECTOR(?,1024), QUERY_TEXT ?,
  SPACE 'bems-node-bge-m3', METRIC COSINE, MODE EXACT,
  VECTOR_CANDIDATES 50, TEXT_CANDIDATES 50,
  FILTER(N.node_class IN ('bot:Storey','bot:Space','brick:AHU','brick:VAV')),
  TOP_K 3
) R ORDER BY R.__SEARCH_SCORE DESC, R.node_id;
```

‘2층’의 실행 계획에서 `VECTOR=EXACT`와 `TEXT=BM25`를 짚는다. 두 검색에서 각각 최대 50개 후보를 받아 순위를 결합하는 RRF 방식으로 세 개를 고른다. 실제 결과는 **F2 → 2D20 → 2C08**이다. 앞의 벡터 단독 검색과 후보 구성이 달라진다. [서버의 resolve](../jsh/service.js)는 코드·한국어 이름·별칭이 하나만 정확히 일치하면 그 노드를 우선한다. 이렇게 정한 F1과 F2 아래의 실을 찾아 면적당 전력량을 따로 계산한다.

[검색 방식과 인덱스 선택 매뉴얼](https://github.com/machbase/machbase/blob/703419a5999c50ccb45b445d495f059c809305c2/content/dbms/ai-search-graphrag/search-indexes.kr.md)

#### 8-4. 검색 결과와 실제 사용량 대조

화면 왼쪽에는 ‘2층’의 검색 후보를, 오른쪽에는 [ranking 함수](../jsh/service.js)가 계산한 순위를 놓는다. 왼쪽에서 2D20은 이름 검색 2위다. 오른쪽에서 2D20은 전력 사용량을 면적으로 나눈 값으로 공동 1위다. 2B8은 ‘2층’ 검색 후보 세 개에 들지 않아도 F2에 속하므로 계산 대상이 된다.

| 실 | 24시간 전력량(kWh) | IFC 면적(m²) | 면적당 전력량(kWh/m²) | 순위 |
|---|---:|---:|---:|---:|
| 2D20 | 40.1188 | 30.7120 | 1.3063 | 공동 1위 |
| 2B8 | 16.5122 | 12.6405 | 1.3063 | 공동 1위 |

2026년 12월 15일 정오부터 16일 정오 직전까지의 시연 데이터다. 시각은 한국 시간이다. [제외 조건](../jsh/rules.js)은 전력계 누락, 유효한 면적 누락, 분 단위 자료 누락을 검사한다. 263실 중 전력계가 없는 232실이 빠졌고 나머지 두 사유는 0건이다. 순위는 반올림 전 값으로 정하고 화면에서만 반올림한다.

```javascript
// 24개 시간대의 전력량을 합한 뒤 실별 면적으로 나눈다.
const kwh = samples.reduce((sum, p) => sum + p[1], 0);
const eui = kwh / room.area;
```

```sql
SELECT name, time, value FROM BEMS_DATA
WHERE name = ? AND time < TO_DATE(?)
LATEST ON time PARTITION BY name;
```

`CLINIC.F2.2D20.ELEC`와 기준 시각을 바인드한다. 마지막 표본은 11시 59분이다. 24시간의 완전성은 시간대별 60개 표본을 확인한 결과로 설명한다.

### 9~10장 · 연간 배열과 검증

```sql
SELECT meter_id, yr, ARRAY_LENGTH(curve) AS hours,
       ARRAY_VALID_MASK(ARRAY_SLICE(curve,0,24,1)) AS first_day
FROM ET_ANNUAL
WHERE meter_id = 5
ORDER BY yr;
```

[실제 API](../jsh/energy_tree.js)는 위치·개수·간격을 LONG으로 변환해 바인드한다. 위 예시는 첫날 24시간을 선택한다. 검증 화면에는 [시험 보고서](verification.md)의 원본 대조 결과와 [시험 명령](../checks/run.sh)을 함께 보여 준다. 정상 대조군과 합성한 이상 사례의 시험 결과임을 마지막까지 표시한다.
