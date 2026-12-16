# BIM 설계 정보가 에너지 차트가 되기까지

**시연 대본 2안 · 8분 48초 · 한국어 자막 88개 · 화면 녹화 전 검토용**

BIM과 온톨로지를 처음 접하는 개발자와 건물 운영자가 함께 보는 영상이다. 2층 회의실 `2D20`을 처음부터 끝까지 따라간다. 시청자는 방 번호와 다른 이름을 쓰는 온도 태그가 왜 이 방의 측정값인지 직접 확인할 수 있다.

- 왼쪽 열은 장면 시작 시각, 가운데는 시연자의 조작, 오른쪽은 [SRT 초안](bim-demo.ko.srt)에 들어가는 문구다. 6초 단위의 예상 시간이며 최종 자막은 촬영본에 맞춘다.
- 설치 장면에서 준비 과정을 먼저 한 번 보여 준다. 다음 장면은 설치 중 실행된 코드를 다시 펼쳐 보는 순서다. 동영상에는 설치 대기 시간을 생략했음을 표시한다.
- 실제 서비스는 REST와 재귀 SQL을 사용한다. 6장의 GraphQL은 연동 형태를 설명하는 설계 예시다. GraphQL 실행 결과로 오인하지 않도록 예시 화면과 실제 요청 화면을 구분한다.
- 화면에는 인증 정보, 토큰, 개인 경로를 노출하지 않는다. 측정값의 출처와 시연용 합성 구간은 범례에 남긴다.

## 전체 순서

| 구간 | 내용 |
|---|---|
| 00:00–00:48 | 1. 어떤 데이터를 쓸까요? |
| 00:48–01:30 | 2. 온톨로지는 무엇을 연결할까요? |
| 01:30–02:24 | 3. Linux에 Neo와 데모를 설치합니다 |
| 02:24–03:24 | 4. IFC에서 온톨로지를 추출합니다 |
| 03:24–04:12 | 5. 관계와 시간별 측정값을 저장합니다 |
| 04:12–05:06 | 6. 그래프에서 계측점을 찾아 질의합니다 |
| 05:06–05:48 | 7. 경고를 확인하고 실시간 입력을 봅니다 |
| 05:48–07:36 | 8. Ollama로 질문을 분석하고 벡터 검색 방식을 비교합니다 |
| 07:36–08:24 | 9. Energy Tree로 여러 건물을 비교합니다 |
| 08:24–08:48 | 10. 결과를 독립적으로 검증합니다 |

## 1. 어떤 데이터를 쓸까요?

[원자료 출처](../README.md#자료-출처) · [다운로드 명령](../loader/download.sh)

| 시작 | 실행 화면과 조작 | 한국어 자막 |
|---|---|---|
| 00:00 | Clinic 건축 IFC의 2층 평면과 실 목록을 연다. 화면 제목은 ‘BIM으로 살펴보는 건물 에너지 관리 시스템(BEMS)’. 2D20을 선택한다. | 오늘 살펴볼 데이터는 병원 건물의 설계 정보입니다.<br>2층 회의실 한 곳을 따라가 보겠습니다. |
| 00:06 | BIM(Building Information Modeling)의 전체 이름과 실 외곽선, 속성 창의 Name·LongName·면적을 가리킨다. | BIM은 실제 건물을 디지털로 모델링해<br>형상과 공간, 설비 정보를 함께 관리하는 방법입니다. |
| 00:12 | 회의실 코드 2D20과 면적 30.71 m²를 차례로 강조한다. | 이 방의 번호는 2D20입니다.<br>모델에서 읽은 면적은 약 30.71제곱미터입니다. |
| 00:18 | Clinic_Architectural.ifc와 Clinic_HVAC.ifc를 나란히 표시한다. | 이런 건물 정보를 교환하는 파일 형식이 IFC입니다.<br>이번 예제에는 두 개의 IFC 파일이 있습니다. |
| 00:24 | 건축 파일의 IfcSpace와 설비 파일의 공조기·덕트·급기구를 비교한다. | 건축 파일에는 층과 방이 들어 있습니다.<br>설비 파일에는 공기를 보내는 장치와 연결 정보가 있습니다. |
| 00:30 | Building 59의 ele.csv, occ.csv, zone_temp_interior.csv에서 시간 열과 관측 열을 확대한다. | 시간에 따른 전력과 재실, 온도 변화는<br>미국 버클리의 다른 건물인 Building 59에서 가져왔습니다. |
| 00:36 | 원자료와 시연용 계측점을 구분해 표시한다. 수도와 이상 구간에 ‘합성’ 표시를 붙인다. | 이 건물의 측정 패턴을 병원 공간에 맞춰 배분했습니다.<br>수도 사용량과 이상 상황은 시연을 위해 만들었습니다. |
| 00:42 | BDG2의 건물 메타데이터와 시간별 계량기 표를 보여 준 뒤 Clinic의 2D20으로 돌아온다. | 마지막에 여러 건물을 비교할 때는<br>별도의 공개 자료인 Building Data Genome 2를 사용합니다. |

## 2. 온톨로지는 무엇을 연결할까요?

[공간·설비 관계 정의](design.md) · [관계 검사 규칙](../mapping/clinic.shacl.ttl)

| 시작 | 실행 화면과 조작 | 한국어 자막 |
|---|---|---|
| 00:48 | 2D20의 실 속성과 CLINIC.F2.Z-VAV-78.TEMP의 시계열을 좌우에 놓는다. | 방 번호는 2D20인데 온도 기록에는 VAV-78이 보입니다.<br>두 기록이 어떻게 연결되는지 알아보겠습니다. |
| 00:54 | 2D20, 2층, 회의실 구역, 온도 센서를 각각 한 개의 점으로 표시한다. | 먼저 방, 층, 공조 구역, 센서처럼<br>구분해서 관리할 대상을 정합니다. |
| 01:00 | 2층에서 2D20으로 화살표를 연결하고 ‘포함한다’를 붙인다. | 다음은 관계입니다. ‘2층은 회의실을 포함한다’처럼<br>두 대상 사이의 의미를 정합니다. |
| 01:06 | 공간·설비·센서의 종류와 관계 이름을 한 화면에서 보여 준다. | 어떤 종류의 대상이 있고 서로 어떻게 연결되는지<br>공통된 용어로 정리한 것이 온톨로지입니다. |
| 01:12 | BOT의 Building → Storey → Space를 따라간다. | 건물과 층, 실의 포함 관계는<br>건물 공간을 표현하는 표준 어휘인 BOT로 기록합니다. |
| 01:18 | Brick의 AHU → VAV → HVAC Zone, Zone → Point를 강조한다. | 설비와 센서에는 Brick이라는 어휘를 씁니다.<br>공기를 보내는 관계와 온도를 측정하는 관계를 구분합니다. |
| 01:24 | 구역에서 2D20과 2D21로 갈라지는 경로를 표시한다. 두 전력계는 각각 따로 보인다. | 회의실과 도서실은 같은 구역 온도를 봅니다.<br>전력 사용량은 각 방의 계량기로 따로 계산합니다. |

## 3. Linux에 Neo와 데모를 설치합니다

[설치](../setup.sh) · [Neo 기동](../start-neo.sh) · [서비스 등록](../deploy.sh)

| 시작 | 실행 화면과 조작 | 한국어 자막 |
|---|---|---|
| 01:30 | Linux 터미널에서 git clone 후 저장소로 이동한다. README와 setup.sh를 연다. | 이제 Linux에서 데모를 설치합니다.<br>저장소를 내려받아 설치 스크립트부터 살펴보겠습니다. |
| 01:36 | setup.sh의 패키지 이름과 보관 릴리스 이름을 확대한다. | 이 데모는 Linux x64용 Machbase Neo를 사용합니다.<br>시험에 사용한 버전과 같은 패키지를 받습니다. |
| 01:42 | 터미널에서 비밀번호를 비표시로 입력한 후 bash setup.sh를 실행한다. | 비밀번호는 화면에 표시하지 않고 입력합니다.<br>설치 명령은 bash setup.sh입니다. |
| 01:48 | 배포 ZIP과 실행 파일의 SHA-256 검증 결과를 보여 준다. | 다운로드한 파일의 해시를 대조해<br>시험에 사용한 패키지와 일치하는지 확인합니다. |
| 01:54 | Python 가상환경과 IfcOpenShell 설치, 데이터 파일 검증 결과를 보여 준다. | 설치 스크립트가 IFC를 읽을 도구와<br>시계열을 가공할 Python 환경을 준비합니다. |
| 02:00 | Ollama 모델 목록의 qwen2.5:1.5b와 bge-m3를 강조한다. | 자연어 질문을 처리할 두 모델도 준비합니다.<br>질문 분류와 검색에 각각 다른 모델을 씁니다. |
| 02:06 | start-neo.sh의 --data, --file, --http-port와 실제 기동 결과를 보여 준다. | Neo는 데모 전용 데이터 폴더에서 실행합니다.<br>웹 화면과 API가 사용할 포트는 15654입니다. |
| 02:12 | setup.sh 하단의 Python 실행 순서와 deploy.sh를 한 화면에 둔다. | 이어서 공간과 설비를 추출하고 측정값을 적재합니다.<br>준비가 끝나면 데모를 Neo 서비스로 등록합니다. |
| 02:18 | deploy.sh에서 servicectl install, bems, service.js를 강조한다. 설치 완료 후 health 응답을 확인한다. | 서비스 이름은 bems입니다. 설치가 끝나면<br>상태 조회 API에서 노드 수와 적재 건수를 확인할 수 있습니다. |

## 4. IFC에서 온톨로지를 추출합니다

[IFC 추출 코드](../loader/extract_ifc.py) · [독립 대조 시험](../checks/ifc.py)

| 시작 | 실행 화면과 조작 | 한국어 자막 |
|---|---|---|
| 02:24 | 설치 흐름 중 extract_ifc.py로 돌아온다. ifc.open과 by_type 호출을 확대한다. | 설치 중에 어떤 변환이 일어났을까요?<br>먼저 IfcOpenShell로 두 IFC 파일을 엽니다. |
| 02:30 | IfcBuilding, IfcBuildingStorey, IfcSpace와 해당 객체 목록을 차례로 보여 준다. | 객체 종류별로 건물과 층을 찾고<br>IfcSpace에서 각 방의 정보를 읽습니다. |
| 02:36 | 2D20의 GlobalId와 GSA BIM Area, 층 정보를 선택한다. | 화면에서 방을 클릭했을 때 같은 공간을 찾도록<br>고유 식별자와 층, 실 번호, 면적을 함께 저장합니다. |
| 02:42 | space_layout.json의 outline과 height, 같은 위치의 3D 공간을 나란히 보여 준다. | 실의 윤곽선과 높이를 따로 저장합니다.<br>화면의 3D 모델은 이 정보를 이용해 그립니다. |
| 02:48 | report.json의 arch 269, hvac 263을 강조한다. | 건축 파일에는 269실, 설비 파일에는 263실이 있습니다.<br>두 파일의 방을 순서대로 연결하면 잘못 짝지을 수 있습니다. |
| 02:54 | space_match.csv의 2D20과 geometry 사례 한 줄을 각각 강조한다. | 층과 실 번호로 254개를 연결했습니다.<br>번호로 찾기 어려운 7개는 공간의 위치로 찾았습니다. |
| 03:00 | 3R05·3R06의 미대응 행과 report.json의 routes를 나란히 확인한다. | 옥상의 두 공간은 대응하는 방을 찾지 못했습니다.<br>임의로 연결하지 않고 보고서에 남겼습니다. |
| 03:06 | IfcRelConnectsPortToElement와 IfcRelConnectsPorts, SOURCE → SINK를 강조한다. | 다음은 공기 흐름입니다. 설비의 연결 지점을 읽고<br>공기가 나가는 쪽에서 들어오는 쪽으로 따라갑니다. |
| 03:12 | AHU-2에서 VAV-78까지 이어지는 경로를 표시한다. | 공조기 AHU-2가 보낸 공기는<br>풍량을 조절하는 장치인 VAV-78을 거칩니다. |
| 03:18 | VAV-78 아래의 두 실과 온도 계측점을 보여 준다. DERIVED 표시를 강조한다. | 같은 장치가 공기를 공급하는 방들을 묶으면<br>회의실과 도서실을 포함하는 하나의 공조 구역이 됩니다. |

## 5. 관계와 시간별 측정값을 저장합니다

[계측점 생성](../loader/map_points.py) · [관계 테이블](../sql/01_ontology.sql) · [시계열 테이블](../sql/02_tag.sql) · [ROLLUP 확인](../sql/templates/rollup_gap.sql)

| 시작 | 실행 화면과 조작 | 한국어 자막 |
|---|---|---|
| 03:24 | map_points.py의 point()와 point_list.csv의 2D20.ELEC, Z-VAV-78.TEMP를 비교한다. | 설비와 공간에 시연용 계측점을 붙입니다.<br>전력은 방별로, 온도는 공조 구역별로 연결합니다. |
| 03:30 | ONT_NODE의 node_id, node_class, code, tag_name을 강조한다. | 대상 하나를 노드라고 부릅니다.<br>노드 표에는 각 대상의 번호와 종류, 태그 이름을 저장합니다. |
| 03:36 | ONT_EDGE의 실제 source_id, predicate, target_id를 읽고 코드명으로 표시한다. | 관계 표에는 출발점과 관계 이름, 도착점을 저장합니다.<br>예를 들어 VAV-78이 어느 구역에 공기를 보내는지 기록합니다. |
| 03:42 | clinic.ttl과 SHACL OK 1171 1721 출력 및 관계 제약을 보여 준다. | 공간이 어느 층에 속하는지, 센서에 태그가 하나씩 있는지<br>검사했습니다. 노드는 1,171개, 관계는 1,721개입니다. |
| 03:48 | BEMS_DATA의 name, time, value와 point_list.csv에서 같은 태그를 강조한다. | 태그는 측정값을 찾는 이름입니다.<br>관계에서 찾은 태그로 시계열 표의 시간과 값을 읽습니다. |
| 03:54 | 15분 4 kW 시험 입력과 1분 환산식, DB에서 계산한 1 kWh를 보여 준다. | 4킬로와트를 15분 동안 사용하면 1킬로와트시입니다.<br>1분씩 나눠 저장한 뒤에도 합계가 같은지 시험합니다. |
| 04:00 | 고정 데이터 태그 수, 측정 분 수, 적재 건수를 차례로 표시한다. | 30일 동안 187개 태그에 매분 한 번씩<br>총 8,078,400건을 적재했습니다. |
| 04:06 | SEC → MIN → HOUR 순서와 완료 후 GAP 0을 보여 준다. | 원본 적재가 끝나도 집계는 진행 중일 수 있습니다.<br>각 단계의 미처리 건수가 0인지 확인합니다. |

## 6. 그래프에서 계측점을 찾아 질의합니다

[공간 SQL](../sql/templates/space_points.sql) · [공조 영향 SQL](../sql/templates/impact.sql) · [시연 화면](screens/ahu.png)

| 시작 | 실행 화면과 조작 | 한국어 자막 |
|---|---|---|
| 04:12 | 웹 화면에서 2층을 선택하고 2D20 회의실을 클릭한다. 선택 표시와 관계 그래프를 같이 잡는다. | 이제 3D 화면에서 회의실을 선택합니다.<br>선택한 방과 연결된 계량기와 센서가 오른쪽에 나타납니다. |
| 04:18 | 관계 그래프에서 구역 온도 센서를 클릭한 뒤 태그 이름을 확대한다. | 온도 센서를 누르면 VAV-78 구역의<br>최근 24시간 온도 변화를 볼 수 있습니다. |
| 04:24 | AHU-02 공급 범위를 클릭한다. 그래프에서 공조기에서 구역으로 이동한다. | 이번에는 질문을 바꿔 보겠습니다.<br>이 공조기가 공기를 보내는 방은 모두 몇 개일까요? |
| 04:30 | 편집기에서 GraphQL 연동 설계 예시를 표시한다. ‘제안 예시 · 미구현’ 표기를 유지한다. | GraphQL로 요청한다면 공조기 번호를 주고<br>필요한 방과 구역 정보를 이렇게 지정할 수 있습니다. |
| 04:36 | 실제 GET /api/equip/AHU-02/impact 호출과 응답의 rooms, zones를 보여 준다. | 현재 데모는 REST API로 이 요청을 처리합니다.<br>서버가 Neo에 보내는 질의도 열어 보겠습니다. |
| 04:42 | SQL 보기에서 impact.sql의 시작 조건과 UNION ALL을 강조한다. | 재귀 SQL은 공조기에서 출발합니다.<br>방금 찾은 장비를 다음 탐색의 출발점으로 사용합니다. |
| 04:48 | brick:feeds와 depth 조건, brick:hasPoint와 DISTINCT를 차례로 강조한다. | 공기 공급 관계만 두 단계 따라가 구역을 찾습니다.<br>이어서 구역에 연결된 온도 태그의 중복을 제거합니다. |
| 04:54 | 다음 trace에서 name IN 조건과 ROLLUP('min',10,time)을 강조한다. | 찾은 태그 목록을 두 번째 SQL에 넘깁니다.<br>해당 구역의 온도를 10분 단위로 비교합니다. |
| 05:00 | SQL 창을 닫고 61구역·81실과 회의실 구역의 +3 °C 편차를 가리킨다. | 61개 구역, 81개 실에 공기를 공급합니다.<br>회의실 구역은 나머지 60개 구역 평균보다 3도 높습니다. |

## 7. 경고를 확인하고 실시간 입력을 봅니다

[판정 코드](../jsh/rules.js) · [MQTT 재생](../loader/simulate.py) · [TQL 결과](screens/tql.png)

| 시작 | 실행 화면과 조작 | 한국어 자막 |
|---|---|---|
| 05:06 | 누수 카드를 클릭하고 2C22의 수도 그래프와 22~06시 강조 영역을 보여 준다. | 다음은 야간 누수 시험입니다.<br>밤 10시부터 아침 6시까지 탕비실 사용량을 살펴봅니다. |
| 05:12 | 재실 탭에서 0을 확인하고 수도 탭으로 돌아온다. 0.020 기준선을 가리킨다. | 8시간 내내 사람이 없었는데도<br>시간당 최소 사용량이 기준인 20리터를 넘었습니다. |
| 05:18 | 시간당 36 L, 총량 288 L를 계산해 보여 준다. | 매시간 36리터씩, 총 288리터입니다.<br>이 조건에서 누수 의심 경고가 한 건 발생했습니다. |
| 05:24 | 1층 사무실의 야간 과소비 카드와 전력량 차트, 7일 기준값을 보여 준다. | 1층 사무실은 이전 일곱 번의 야간과 비교합니다.<br>이번 야간의 평균 전력은 기준의 2.5배입니다. |
| 05:30 | 운영 대시보드를 열고 power.tql의 SQL과 CHART, 실제 두 차트를 연결한다. | 운영 대시보드에서는 Neo의 TQL을 사용해<br>사무실 전력량과 탕비실 수도 사용량을 나란히 보여 줍니다. |
| 05:36 | 공간 분석으로 돌아와 실시간 모드를 켠다. 시뮬레이터 한 분 전송 명령을 실행한다. | 이제 MQTT로 한 분의 측정값을 추가합니다.<br>데모 시계는 마지막으로 저장된 시각에서 이어집니다. |
| 05:42 | 갱신 전후의 가상 시각과 규칙 입력 건수를 보여 준다. 고정 모드로 돌아간다. | 차트와 규칙 입력에 같은 분이 한 번씩 추가됩니다.<br>고정 모드로 돌아가면 원래 시험 구간을 다시 볼 수 있습니다. |

## 8. Ollama로 질문을 분석하고 벡터 검색 방식을 비교합니다

[모델 호출 및 검색](../jsh/search.js) · [질문 검증과 계산](../jsh/service.js) · [순위 화면](screens/rank.png)

| 시작 | 실행 화면과 조작 | 한국어 자막 |
|---|---|---|
| 05:48 | 질문 입력란에 ‘1층과 2층 중 면적당 전력 사용량이 가장 높은 공간은?’을 입력한다. | 공간이 넓을수록 전기를 더 많이 쓸 수 있습니다.<br>이번에는 면적당 사용량으로 두 층을 비교해 보겠습니다. |
| 05:54 | 질문하기를 누른다. 브라우저의 POST 요청에서 question 필드만 표시한다. | 브라우저가 질문을 데모 서버에 보냅니다.<br>서버는 먼저 어떤 종류의 계산이 필요한지 판단합니다. |
| 06:00 | jsh/search.js에서 /api/generate와 qwen2.5:1.5b, JSON 선택지를 보여 준다. | 로컬 Ollama에서 Qwen 모델을 호출합니다.<br>모델은 정해 둔 질문 유형 중 하나를 제안합니다. |
| 06:06 | jsh/service.js의 intent 검증 조건과 trace의 predicted, intent를 함께 보여 준다. | 서버가 질문에 포함된 ‘면적’과 ‘전력’을 확인해<br>면적당 전력 순위 계산을 선택합니다. |
| 06:12 | /api/embed 요청에서 bge-m3와 층 이름을 표시한다. 응답은 차원 수만 보여 준다. | 두 번째 모델인 BGE-M3는 ‘1층’과 ‘2층’을<br>각각 1,024개의 숫자로 된 검색 벡터로 바꿉니다. |
| 06:18 | F2 행의 search_text와 embedding을 열고 질문 ‘2층’ 옆에 놓는다. | 저장할 때도 같은 모델로 이름과 별칭을 벡터로 바꿨습니다.<br>이제 ‘2층’과 가까운 벡터를 찾아보겠습니다. |
| 06:24 | ‘벡터 인덱스 비교 실험’ 표시. checks.scene8에서 복사한 390개와 MODE EXACT를 짚는다. | 먼저 벡터 390개를 별도 표에 복사합니다.<br>정확 검색은 390개 모두와 유사도를 비교합니다. |
| 06:30 | CREATE INDEX의 HNSW와 DISTANCE=COSINE을 확대한다. | 데이터가 많아지면 매번 전부 비교하기가 부담스럽습니다.<br>이럴 때 쓰는 게 HNSW 벡터 인덱스입니다. |
| 06:36 | ‘벡터 간 유사도 연결’과 ‘온톨로지의 설비 관계’를 구분해 표시한다. ‘HNSW 개념도’에 먼 거리 연결과 가까운 이웃을 두 층으로 그린다. | HNSW는 가까운 벡터끼리 여러 층으로 연결합니다.<br>위층에서 방향을 잡고 아래층에서 이웃을 좁혀 갑니다. |
| 06:42 | 같은 ‘2층’ 벡터로 MODE AUTO 실행. explain -f의 HNSW, ANN_DIRECT, CANDIDATES=100을 강조한다. | 실행 기록을 보면 Neo가 HNSW 인덱스를 썼습니다.<br>이번 검색에서는 후보 100개를 골랐습니다. |
| 06:48 | ‘2층’의 EXACT와 HNSW 결과를 나란히 놓고 F2 → 2R02 → 2BS2를 차례로 짚는다. | 근사 검색은 정확 검색과 결과가 달라질 수 있습니다.<br>이번에는 상위 세 개가 순서까지 같았습니다. |
| 06:54 | ‘실제 질문 처리’로 전환. 앱 SQL 보기와 실행 계획의 VECTOR=EXACT, TEXT=BM25를 확대한다. | 이제 앱으로 돌아옵니다. 앱은 벡터를 직접 비교하고,<br>이름과 별칭은 BM25 텍스트 인덱스로 찾습니다. |
| 07:00 | ‘2층’의 벡터 단독 결과 옆에 HYBRID_SEARCH 결과 F2 → 2D20 → 2C08을 표시한다. | 두 순위를 합치면 2위와 3위에 다른 방이 나옵니다.<br>1위는 여전히 2층을 뜻하는 F2입니다. |
| 07:06 | HYBRID_SEARCH의 QUERY_TEXT, QUERY_VECTOR, FILTER, TOP_K를 표시한다. | Neo가 글자 일치와 벡터 유사도를 함께 검색합니다.<br>등록한 별칭도 대조해 어떤 층인지 확인합니다. |
| 07:12 | 실별 전력 태그와 면적의 연결 경로를 표시한 뒤 계산식을 보여 준다. | 계산은 미리 작성한 질의와 서버 코드가 담당합니다.<br>최근 24시간 전력량을 실별 면적으로 나눕니다. |
| 07:18 | 답변의 모집단과 API의 excludedByReason을 강조한다. | 1층과 2층의 263실 중 전용 전력계가 있는<br>31실을 비교했습니다. 나머지 232실은 제외했습니다. |
| 07:24 | 공동 순위 두 곳과 실제 계측 시각을 가리킨다. | 회의실 2D20과 2B8이 공동 1위입니다.<br>제곱미터당 약 1.3063킬로와트시를 사용했습니다. |
| 07:30 | SQL 보기에서 LATEST ON과 기준 시각 조건, 실제 최신 표본을 확인한다. | 계측기 상태도 확인해 보겠습니다.<br>정오 직전 마지막 기록은 오전 11시 59분입니다. |

## 9. Energy Tree로 여러 건물을 비교합니다

[계량기 조회 SQL](../sql/templates/meters.sql) · [연간 배열](../loader/annual.py) · [집계·내보내기](../jsh/energy_tree.js) · [화면](screens/energy.png)

| 시작 | 실행 화면과 조작 | 한국어 자막 |
|---|---|---|
| 07:36 | Energy Tree로 전환한다. BDG2의 Bobcat·Fox와 2017년 첫 7일, 전력 조건을 보여 준다. | 여기서부터는 여러 건물의 실제 계량 자료입니다.<br>두 사이트의 173개 건물과 422개 계량기를 사용합니다. |
| 07:42 | 전체 → Bobcat → Education → 건물 → electricity 순으로 클릭한다. | 사이트와 건물 용도를 고르면<br>선택한 범위 아래의 전력계만 다시 집계합니다. |
| 07:48 | 전력량 합계와 수집 대수, 결측 유지·0 대입·선형 보간 선택 메뉴를 표시한다. | 기록이 없는 시간과 실제 사용량이 0인 시간은 다릅니다.<br>그래서 먼저 관측된 값과 계량기 수를 보여 줍니다. |
| 07:54 | 8시간 시험 데이터에서 0·3·7시 관측값과 FILL 정책별 결과를 비교한다. | 보간은 관측값 사이의 빈칸을 추정해 채우는 방법입니다.<br>한도가 3시간이면 4시간 떨어진 구간은 그대로 둡니다. |
| 08:00 | ET_ANNUAL 스키마와 2016·2017년 배열 길이, 연간 비교 차트를 확대한다. | 계량기 한 대의 1년치 값을 배열 한 행에 넣습니다.<br>윤년은 8,784개, 평년은 8,760개입니다. |
| 08:06 | ARRAY_SLICE, ARRAY_VALID_MASK와 2월 29일 위치를 보여 준다. | 원하는 구간만 잘라 읽고 실제 값이 있는지 확인합니다.<br>두 연도를 비교할 때는 같은 월과 일을 맞춥니다. |
| 08:12 | 구조화 파일 입력과 JSONL 변환 경로를 보여 주고 NPY·NPZ 내보내기를 누른다. | 이 빌드에서는 긴 배열을 JSONL로 변환해 넣습니다.<br>내보낼 때는 시간별 값으로 펼쳐 NPY와 NPZ에 저장합니다. |
| 08:18 | 계량기 5의 2017년 파일을 READ로 재조회한다. 8,760개 중 유효값 3,577개를 강조한다. | 파일을 다시 읽어 보니 8,760개 시간 중<br>3,577개에 값이 있습니다. 결측 위치도 원본과 같습니다. |

## 10. 결과를 독립적으로 검증합니다

[시험 결과](verification.md) · [재현 시험](../checks/run.sh) · [제약과 재시험 이력](test-issues.md)

| 시작 | 실행 화면과 조작 | 한국어 자막 |
|---|---|---|
| 08:24 | checks/ifc.py 결과와 변환 방향을 반대로 그린 도식을 보여 준다. | 이번에는 급기구에서 공조기까지 거꾸로 따라갔습니다.<br>115개 구역 모두 담당하는 방이 일치했습니다. |
| 08:30 | checks/clinic.py와 checks/rules.cjs의 양성·경계·정상 대조 결과를 표시한다. | 준비한 이상 세 건을 모두 찾았습니다.<br>정상 대조군에서는 잘못된 경고가 없었습니다. |
| 08:36 | 별칭 시험 20/20과 별도 계산한 31실의 순위 검증 결과를 보여 준다. | 시험한 별칭 20개는 모두 첫 검색 결과가 맞았습니다.<br>31실의 전력 순위도 원본을 따로 계산해 확인했습니다. |
| 08:42 | 처음의 2D20 회의실로 돌아온다. 실, 구역, 센서, 그래프를 한 화면에 유지한다. | 처음 선택한 회의실로 돌아왔습니다.<br>이제 이 온도가 어느 설비와 센서에서 왔는지 따라갈 수 있습니다. |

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

### 8장 · Ollama와 Neo의 역할

```bash
curl -fsS http://127.0.0.1:15654/web/services/bems/api/ask \
  -H 'Content-Type: application/json' \
  -d '{"question":"1층과 2층 중 면적당 전력 사용량이 가장 높은 공간은?"}'
```

[모델 호출부](../jsh/search.js)에서 `model()`은 아래 두 요청을 로컬 `http://127.0.0.1:21434/api/`로 보낸다. 화면용 발췌 코드이며 분류 프롬프트와 응답 스키마는 원본 파일에 있다.

```javascript
// POST /api/generate
const response = model("generate", {
  model: "qwen2.5:1.5b", format, stream: false,
  options: { temperature: 0, num_predict: 48 }, prompt
}, trace);
const predicted = JSON.parse(response.response).intent;

// POST /api/embed
const vector = model("embed", {
  model: "bge-m3", input: [text]
}, trace).embeddings[0];
```

모델의 예측과 서버의 최종 선택은 trace에서 각각 `predicted`, `intent`로 확인한다. 검색 결과는 SQL 보기에서 `HYBRID_SEARCH`와 연결해 설명한다. 시청자가 결과의 근거를 확인하도록 계산식과 비교 가능한 실 수를 같이 보여 준다.

#### 벡터 인덱스 비교 촬영

데모 설치와 적재를 마친 후 저장소 루트에서 실행한다. [비교 코드](../checks/scene8.py)는 매번 새 표에 벡터가 있는 행만 복사한다. 비교가 끝나면 그 표를 삭제한다. 화면에 **벡터 인덱스 비교 실험**을 표시하고, 앱으로 돌아올 때 **실제 질문 처리**로 바꾼다.

```bash
read -rs -p 'Neo SYS 암호 ' BEMS_DB_PASSWORD
echo
BEMS_DB_PASSWORD="$BEMS_DB_PASSWORD" .cache/venv/bin/python -m checks.scene8
unset BEMS_DB_PASSWORD
```

아래 SQL에서는 촬영용 표 이름을 `SCENE8_NODE`로 줄였다. 복사한 표에 인덱스를 만든 뒤 같은 질문 벡터를 바인드한다. 먼저 `MODE EXACT`로 기준 결과를 얻고 같은 문장에서 `MODE AUTO`만 바꿔 실행한다. 두 질의 모두 텍스트 검색과 클래스 필터를 제외해 벡터 검색 경로만 비교한다.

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
- HNSW는 `VECTOR SEARCH (HNSW)` 경로에서 `ACTUAL=ANN_DIRECT`, `CANDIDATES=100`을 기록했다. 후보 수는 그래프를 탐색하며 방문한 노드 수와 구분한다. 두 검색어에서 순서가 일치한 결과만 보여 준다. 속도 향상이나 전체 검색어의 정확도를 추정하지 않는다.

#### 앱의 하이브리드 검색으로 복귀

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

### 9~10장 · 연간 배열과 검증

```sql
SELECT meter_id, yr, ARRAY_LENGTH(curve) AS hours,
       ARRAY_VALID_MASK(ARRAY_SLICE(curve,0,24,1)) AS first_day
FROM ET_ANNUAL
WHERE meter_id = 5
ORDER BY yr;
```

[실제 API](../jsh/energy_tree.js)는 위치·개수·간격을 LONG으로 변환해 바인드한다. 위 예시는 첫날 24시간을 선택한다. 검증 화면에는 [시험 보고서](verification.md)의 원본 대조 결과와 [시험 명령](../checks/run.sh)을 함께 보여 준다. 정상 대조군과 합성한 이상 사례의 시험 결과임을 마지막까지 표시한다.
