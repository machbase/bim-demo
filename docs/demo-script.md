# BIM 온톨로지 기반 건물 에너지 분석

**시연 대본 7안 · 9개 장 · 13분 28.2초 · 한국어 자막 126개**

BIM과 온톨로지를 처음 접하는 개발자와 건물 운영자가 함께 보는 영상이다. 초반에는 1층 휴게실과 사무실, 2층 201호·도서실·회의실을 직접 선택해 같은 24시간의 전력량을 비교한다. 다음으로 2층 회의실 `2D20`과 도서실이 왜 같은 온도 그래프를 보는지 알아본다. 이어서 “면적당 전기를 가장 많이 쓴 방은 어디일까?”라고 질문하고, 검색한 층에서 전력계를 찾아 2D20과 2B8이 공동 1위가 된 이유를 확인한다.

- 왼쪽 열은 장면 시작 시각, 가운데는 영상의 제목과 시연자의 조작, 오른쪽은 [한국어 SRT](bim-demo.ko.srt)에 들어가는 문구다. 각 장은 번호와 제목만 담은 장표로 시작한다. 제목은 자막 없이 3초간 표시한다. 본문은 화면과 자막을 0.2초 더 유지하는 시간을 포함해 한 화면에 6.2초다. 새 기능은 먼저 역할을 소개한 뒤 시연 데이터에 적용한 결과를 보여 준다.
- 설치 장면에서 준비 과정을 먼저 한 번 보여 준다. 다음 장면은 설치 중 실행된 코드를 다시 펼쳐 보는 순서다. 동영상에는 설치 대기 시간을 생략했음을 표시한다.
- 6장에서는 그래프 API로 이웃을 살펴본 뒤, Neo의 `WITH RECURSIVE`로 공급 경로를 양쪽에서 확인한다. 실에서 공조기로 거슬러 가는 질의는 별도 SQL 실습이고, 공조기에서 담당 구역으로 내려가는 질의는 앱의 실제 실행 코드다.
- 8장에서는 실제 앱의 질문 처리와 별도 표에서 진행하는 HNSW 실험을 화면 상단에 구분해 표시한다. 실험이 끝나면 같은 질문의 응답으로 돌아온다.
- 9장 마지막 31초는 **시연 요약**이다. Energy Tree의 계층별 집계부터 주요 질의까지 되짚고, 첫 장에서 선택한 201호와 회의실의 전력량을 두 가지 기준으로 비교한다.
- 화면에는 인증 정보, 토큰, 개인 경로를 노출하지 않는다. 측정값의 출처와 시연용 합성 구간은 범례에 남긴다.

[Neo CI 50766201477](https://github.com/machbase/neo-server/actions/runs/50766201477) · Linux x64 · 커밋 `1dbde5e1` · [재시험 결과](test-issues.md)

## 전체 순서

| 구간 | 장 제목 |
|---|---|
| 00:00–01:29.8 | 1. BIM과 에너지 데이터 소개 |
| 01:29.8–02:16.2 | 2. 온톨로지 기본 개념 |
| 02:16.2–03:21.2 | 3. 데모 설치 방법 |
| 03:21.2–04:26.2 | 4. 온톨로지 추출 과정 |
| 04:26.2–05:43.6 | 5. 온톨로지와 시계열 데이터 적재 |
| 05:43.6–07:19.6 | 6. 그래프 검색 |
| 07:19.6–08:12.2 | 7. 이상 탐지와 실시간 모니터링 |
| 08:12.2–11:02.6 | 8. 자연어 질의 및 벡터 검색 |
| 11:02.6–13:28.2 | 9. Energy Tree |

## 1. BIM과 에너지 데이터 소개

**00:00–00:03** · 장 제목만 표시

[원자료 출처](../README.md#자료-출처) · [다운로드 명령](../loader/download.sh)

| 시작 | 화면 제목과 조작 | 한국어 자막 |
|---|---|---|
| 00:03 | **BIM 온톨로지 기반 건물 에너지 분석**<br>Clinic의 1층 평면에서 휴게실을 표시한다. 이번에 돌아볼 두 층과 다섯 공간을 소개한다. | 병원 건물의 1층과 2층을 돌아보겠습니다.<br>다섯 개의 방 중 어디서 전기를 가장 많이 썼을까요? |
| 00:09.2 | **BIM의 형상 정보와 공간 속성**<br>BIM의 전체 명칭과 1층 휴게실 1B10의 실 번호, 용도, 소속 층을 표시한다. | BIM은 건물을 디지털 모델로 만들어<br>형상, 공간, 설비 정보를 한데 관리하는 방식입니다. |
| 00:15.4 | **1층 휴게실**<br>1층 3D 화면에서 휴게실 1B10을 클릭한다. 태그 이름, 저녁 정점과 24시간 합계를 짚는다. | 1층 휴게실의 하루 전력량은 5.11킬로와트시입니다.<br>가장 많이 쓴 시간은 저녁 7시입니다. |
| 00:21.6 | **1층 사무실**<br>같은 층의 사무실 1A03을 클릭한다. 시연용 과소비 구간을 강조한다. | 사무실은 밤 10시부터 그래프가 높게 유지됩니다.<br>뒤에서 살펴볼 야간 과소비 사례입니다. |
| 00:27.8 | **201호 사무실**<br>2층으로 옮겨 201호 사무실 2D18을 클릭한다. 면적과 하루 합계를 나란히 둔다. | 2층 201호는 약 85제곱미터로 훨씬 넓습니다.<br>하루 전력량은 81.88킬로와트시입니다. |
| 00:34 | **2층 도서실**<br>도서실 2D21을 클릭한다. 그래프와 태그 이름이 함께 바뀌는 모습을 보여 준다. | 도서실을 선택하면 전력계도 바뀝니다.<br>같은 24시간 동안 26.36킬로와트시를 썼습니다. |
| 00:40.2 | **2층 회의실**<br>도서실 바로 옆 회의실 2D20을 클릭한다. 전용 전력 태그와 합계를 가리킨다. | 바로 옆 회의실은 40.12킬로와트시를 썼습니다.<br>도서실과 이웃해 있지만 전력량은 다르죠. |
| 00:46.4 | **다섯 공간의 24시간 전력량 비교**<br>다섯 공간의 최근 24시간 전력량을 같은 눈금의 막대그래프로 비교한다. | 다섯 방 중 201호가 전기를 가장 많이 썼습니다.<br>방 크기까지 고려하면 순위가 달라질까요? |
| 00:52.6 | **2층 회의실 2D20의 설계 정보**<br>회의실 코드 2D20과 면적 30.71 m²를 차례로 강조한다. | 이제 회의실 2D20을 자세히 살펴보겠습니다.<br>모델에 기록된 면적은 약 30.71제곱미터입니다. |
| 00:58.8 | **Clinic의 건축·설비 IFC 파일**<br>Clinic_Architectural.ifc와 Clinic_HVAC.ifc를 나란히 표시한다. | 이런 건물 정보를 주고받는 표준 파일 형식이 IFC입니다.<br>이번 예제에는 IFC 파일이 두 개 있습니다. |
| 01:05 | **회의실의 공간 구조와 급기 경로**<br>건축 파일의 IfcSpace와 설비 파일의 공조기·덕트·급기구를 비교한다. | 건축 파일에는 층과 방이 있습니다.<br>설비 파일에는 공조 장치와 그 연결 정보가 있습니다. |
| 01:11.2 | **Building 59의 시간대별 측정값**<br>Building 59의 ele.csv, occ.csv, zone_temp_interior.csv에서 시간 열과 관측 열을 확대한다. | 전력과 재실, 온도의 변화는 미국 버클리의<br>Building 59에서 측정한 자료를 사용합니다. |
| 01:17.4 | **시연 데이터의 출처와 가공 방식**<br>원자료와 시연용 계측점을 구분해 표시한다. 수도와 이상 구간에 ‘합성’ 표시를 붙인다. | 그 측정 패턴을 병원의 방과 설비에 맞게 나눠 배치했습니다.<br>수도 사용량과 이상 상황은 시연용으로 합성했습니다. |
| 01:23.6 | **다중 건물 비교용 BDG2 계량 데이터**<br>BDG2의 건물 메타데이터와 시간별 계량기 표를 보여 준 뒤 Clinic의 2D20으로 돌아온다. | 여러 건물을 비교할 때는 공개 계량 자료인<br>Building Data Genome 2를 씁니다. |

## 2. 온톨로지 기본 개념

**01:29.8–01:32.8** · 장 제목만 표시

[공간·설비 관계 정의](design.md) · [관계 검사 규칙](../mapping/clinic.shacl.ttl)

| 시작 | 화면 제목과 조작 | 한국어 자막 |
|---|---|---|
| 01:32.8 | **회의실 2D20과 구역 온도 태그의 관계**<br>2D20의 실 속성과 CLINIC.F2.Z-VAV-78.TEMP의 시계열을 좌우에 놓는다. | 방은 2D20, 온도 태그에는 VAV-78이 보입니다.<br>두 이름은 어떻게 연결될까요? |
| 01:39 | **건물 온톨로지의 주요 객체와 유형**<br>2D20, 2층, 회의실 구역, 온도 센서를 각각 한 개의 점으로 표시한다. | 먼저 방, 층, 공조 구역, 센서처럼<br>따로 구분해 다룰 대상을 정합니다. |
| 01:45.2 | **2층과 회의실의 포함 관계**<br>2층에서 2D20으로 화살표를 연결하고 ‘포함한다’를 붙인다. | 다음은 관계입니다. ‘2층은 회의실을 포함한다’처럼<br>대상과 대상이 어떻게 이어지는지 정합니다. |
| 01:51.4 | **온톨로지의 구성 요소와 관계**<br>공간·설비·센서의 종류와 관계 이름을 한 화면에서 보여 준다. | 어떤 대상이 있고 서로 어떻게 연결되는지<br>공통된 용어로 정리한 것이 온톨로지입니다. |
| 01:57.6 | **BOT · 건물·층·실의 포함 관계**<br>BOT의 Building → Storey → Space를 따라간다. | BOT는 건물 안의 공간 관계를 나타내는 표준 어휘입니다.<br>건물에서 층으로, 다시 방으로 내려갑니다. |
| 02:03.8 | **Brick · 설비의 공급 관계와 계측점**<br>Brick의 AHU → VAV → HVAC Zone, Zone → Point를 강조한다. | Brick은 설비와 센서의 역할과 관계를 표현합니다.<br>feeds는 공급, hasPoint는 계측점 연결입니다. |
| 02:10 | **두 방의 공용 온도 센서와 전용 전력계**<br>구역에서 2D20과 2D21로 갈라지는 경로를 표시한다. 두 전력계는 각각 따로 보인다. | 회의실과 도서실은 한 구역의 온도 센서를 공유합니다.<br>두 방의 전력계는 각각 따로 있습니다. |

## 3. 데모 설치 방법

**02:16.2–02:19.2** · 장 제목만 표시

[설치](../setup.sh) · [Neo 기동](../start-neo.sh) · [서비스 등록](../deploy.sh)

| 시작 | 화면 제목과 조작 | 한국어 자막 |
|---|---|---|
| 02:19.2 | **Linux 환경의 데모 저장소 복제**<br>Linux 터미널에서 git clone 후 저장소로 이동한다. README와 setup.sh를 연다. | 이제 Linux에 데모를 설치합니다.<br>저장소를 내려받고 설치 스크립트부터 살펴보겠습니다. |
| 02:25.4 | **검증용 Neo 패키지 다운로드**<br>CI 실행 50766201477과 Linux x64 패키지 이름, 커밋 1dbde5e1을 표시한다. | Linux x64용 Machbase Neo를 설치합니다.<br>GitHub에서 시험한 빌드 번호를 지정합니다. |
| 02:31.6 | **설치 스크립트 setup.sh 실행**<br>터미널에서 비밀번호를 비표시로 입력한 후 bash setup.sh를 실행한다. | 비밀번호는 화면에 보이지 않게 입력합니다.<br>설치는 bash setup.sh 한 줄로 시작합니다. |
| 02:37.8 | **압축 파일과 실행 파일의 SHA-256 검증**<br>배포 ZIP과 실행 파일의 SHA-256 검증 결과를 보여 준다. | 내려받은 파일의 해시를 비교해<br>검증에 쓴 패키지와 같은지 확인합니다. |
| 02:44 | **IFC 추출과 시계열 가공용 Python 환경**<br>Python 가상환경과 IfcOpenShell 설치, 데이터 파일 검증 결과를 보여 준다. | 설치 스크립트는 IFC를 읽는 도구와<br>시계열을 가공할 Python 환경을 준비합니다. |
| 02:50.2 | **Ollama의 언어 모델과 임베딩 모델**<br>Ollama 모델 목록의 qwen2.5:1.5b와 bge-m3를 강조한다. | Ollama는 이 컴퓨터에서 AI 모델을 실행합니다.<br>Qwen은 질문을 분류하고 BGE-M3는 검색을 돕습니다. |
| 02:56.4 | **전용 데이터 폴더 설정과 Neo 기동**<br>start-neo.sh의 --data, --file, --http-port와 실제 기동 결과를 보여 준다. | Neo는 데모 전용 데이터 폴더를 사용해 실행합니다.<br>웹 화면과 API는 16654 포트를 씁니다. |
| 03:02.6 | **데모 설치 순서와 서비스 등록**<br>setup.sh 하단의 Python 실행 순서와 deploy.sh를 한 화면에 둔다. | 이어서 공간과 설비를 추출하고 측정값을 적재합니다.<br>마지막으로 데모를 Neo 서비스로 등록합니다. |
| 03:08.8 | **Neo 서비스 · 데모 앱 등록과 실행**<br>servicectl로 등록한 bems와 브라우저에서 API로 이어지는 경로를 보여 준다. | Neo 서비스는 앱을 등록하고 실행 상태를 관리합니다.<br>이 데모에서는 웹 화면과 API를 함께 제공합니다. |
| 03:15 | **bems 서비스 등록 상태 확인**<br>deploy.sh에서 servicectl install, bems, service.js를 강조한다. 설치 완료 후 health 응답을 확인한다. | 서비스 이름은 bems입니다.<br>상태 API에서 노드 1,171개와 측정값 수를 확인합니다. |

## 4. 온톨로지 추출 과정

**03:21.2–03:24.2** · 장 제목만 표시

[IFC 추출 코드](../loader/extract_ifc.py) · [독립 대조 시험](../checks/ifc.py)

| 시작 | 화면 제목과 조작 | 한국어 자막 |
|---|---|---|
| 03:24.2 | **IfcOpenShell 기반 IFC 추출 코드**<br>설치 흐름 중 extract_ifc.py로 돌아온다. ifc.open과 by_type 호출을 확대한다. | IfcOpenShell은 IFC 객체와 관계를 읽습니다.<br>건축 파일과 설비 파일을 열어 보겠습니다. |
| 03:30.4 | **IFC 객체 유형별 건물·층·실 조회**<br>IfcBuilding, IfcBuildingStorey, IfcSpace와 해당 객체 목록을 차례로 보여 준다. | 객체 종류로 건물과 층을 찾고<br>IfcSpace에서 방마다 정보를 읽습니다. |
| 03:36.6 | **GlobalId 기반 설계 정보와 화면의 연결**<br>2D20의 GlobalId와 GSA BIM Area, 층 정보를 선택한다. | GlobalId는 IFC 객체를 구별하는 고유 번호입니다.<br>화면에서 누른 방을 원본 설계 정보와 연결합니다. |
| 03:42.8 | **윤곽선과 높이를 이용한 3D 공간 구성**<br>space_layout.json의 outline과 height, 같은 위치의 3D 공간을 나란히 보여 준다. | 방의 윤곽선과 높이도 따로 저장합니다.<br>화면의 3D 모델은 이 정보로 그립니다. |
| 03:49 | **건축·설비 파일의 공간 수 비교**<br>report.json의 arch 269, hvac 263을 강조한다. | 건축 파일에는 269실, 설비 파일에는 263실이 있습니다.<br>순서만 보고 짝지으면 엉뚱한 방끼리 연결될 수 있습니다. |
| 03:55.2 | **두 IFC 파일의 공간 일치 여부 판별**<br>space_match.csv의 2D20과 geometry 사례 한 줄을 각각 강조한다. | 설비 파일의 254실은 층과 실 번호로 연결했습니다.<br>7실은 방의 위치와 모양을 대조해 찾았습니다. |
| 04:01.4 | **미대응 옥상 공간 두 곳의 기록**<br>3R05·3R06의 미대응 행과 report.json의 routes를 나란히 확인한다. | 옥상의 두 공간은 짝을 찾지 못했습니다.<br>억지로 연결하지 않고 보고서에 남겼습니다. |
| 04:07.6 | **설비 연결 지점의 공기 흐름 방향**<br>IfcRelConnectsPortToElement와 IfcRelConnectsPorts, SOURCE → SINK를 강조한다. | 다음은 공기 흐름입니다. 설비의 연결 지점을 읽어<br>공기가 나가는 쪽에서 들어가는 쪽으로 따라갑니다. |
| 04:13.8 | **공조기와 회의실 사이의 급기 경로 복원**<br>AHU-2에서 VAV-78까지 이어지는 경로를 표시한다. | 공조기 AHU-2에서 나온 공기는<br>풍량 조절 장치인 VAV-78을 거쳐 방으로 갑니다. |
| 04:20 | **풍량 조절 장치별 공조 구역 구성**<br>VAV-78 아래의 두 실과 온도 계측점을 보여 준다. DERIVED 표시를 강조한다. | VAV-78이 공기를 보내는 방을 하나로 묶으면<br>회의실과 도서실이 속한 공조 구역이 됩니다. |

## 5. 온톨로지와 시계열 데이터 적재

**04:26.2–04:29.2** · 장 제목만 표시

[계측점 생성](../loader/map_points.py) · [관계 테이블](../sql/01_ontology.sql) · [시계열 테이블](../sql/02_tag.sql) · [ROLLUP 확인](../sql/templates/rollup_gap.sql)

| 시작 | 화면 제목과 조작 | 한국어 자막 |
|---|---|---|
| 04:29.2 | **공간·구역별 계측점 연결**<br>map_points.py의 point()와 point_list.csv의 2D20.ELEC, Z-VAV-78.TEMP를 비교한다. | 이제 시연용 계측점을 연결합니다.<br>회의실에는 전력계를, 공조 구역에는 온도 센서를 붙입니다. |
| 04:35.4 | **TRANSACTION · TAG · 관계와 측정값의 연결**<br>건물 관계와 전력량의 저장 위치를 좌우로 나눠 표시한다. | TRANSACTION 표에 방과 설비의 관계를 저장합니다.<br>분마다 들어오는 측정값은 TAG 테이블에 쌓습니다. |
| 04:41.6 | **ONT_NODE · 객체별 속성 저장**<br>ONT_NODE의 node_id, node_class, code, tag_name을 강조한다. | 층과 방처럼 구별할 대상 하나를 노드라고 합니다.<br>노드마다 번호를 붙여 이름이 비슷해도 구분합니다. |
| 04:47.8 | **ONT_EDGE · 출발점·관계명·도착점 저장**<br>ONT_EDGE의 실제 source_id, predicate, target_id를 읽고 코드명으로 표시한다. | 관계 한 줄에는 출발점과 관계, 도착점을 적습니다.<br>여기서는 VAV-78이 공기를 보내는 구역이 보입니다. |
| 04:54 | **SHACL 기반 관계 규칙 검증**<br>clinic.ttl과 SHACL OK 1171 1721 출력 및 관계 제약을 보여 준다. | SHACL은 그래프가 미리 정한 규칙을 지키는지 검사합니다.<br>방마다 소속 층이 하나인지도 확인합니다. |
| 05:00.2 | **동일 공간의 이름과 별칭 등록**<br>F2의 search_text에서 ‘2층’, ‘이층’, ‘Second Floor’를 가리킨다. 2D20의 ‘미팅룸’도 함께 표시한다. | 같은 층을 ‘2층’이나 ‘이층’이라고 부를 수 있습니다.<br>여러 이름을 F2라는 한 노드에 모아 둡니다. |
| 05:06.4 | **이름과 별칭의 검색용 벡터 변환**<br>loader/load.py에서 embed 호출과 ONT_NODE.embedding을 연결한다. 벡터가 있는 390개 노드를 표시한다. | 임베딩은 글의 의미를 숫자 목록인 벡터로 표현합니다.<br>뜻이 비슷한 이름을 찾도록 벡터 390개를 저장했습니다. |
| 05:12.6 | **태그별 측정 시각과 계측값 조회**<br>BEMS_DATA의 name, time, value와 point_list.csv에서 같은 태그를 강조한다. | TAG 테이블은 계측점 이름별로 시각과 값을 기록합니다.<br>회의실의 전력 태그로 1분 단위 전력량을 읽습니다. |
| 05:18.8 | **4 kW 부하의 15분 전력량 검증**<br>15분 4 kW 시험 입력과 1분 환산식, DB에서 계산한 1 kWh를 보여 준다. | 4킬로와트로 15분을 쓰면 1킬로와트시입니다.<br>1분 단위로 나눠 저장해도 합계가 그대로인지 확인합니다. |
| 05:25 | **TAG 테이블의 30일치 분 단위 데이터 적재**<br>고정 데이터 태그 수, 측정 분 수, 적재 건수를 차례로 표시한다. | 187개 태그의 30일치 분 단위 값,<br>모두 8,078,400건을 적재했습니다. |
| 05:31.2 | **ROLLUP · 시간 구간별 사전 집계**<br>1분 전력량 60개가 한 시간 합계로 묶이는 과정을 표시한다. | ROLLUP은 측정값을 시간 구간별로 미리 집계합니다.<br>한 시간의 전력량을 매번 다시 더하지 않아도 됩니다. |
| 05:37.4 | **ROLLUP 단계별 미처리 건수 확인**<br>SEC → MIN → HOUR 순서와 완료 후 GAP 0을 보여 준다. | ROLLUP은 원본 저장 뒤에도 진행될 수 있습니다.<br>ROLLUP_FORCE 실행 후 세 단계의 차이가 0입니다. |

## 6. 그래프 검색

**05:43.6–05:46.6** · 장 제목만 표시

[이웃 조회와 경로 검증](../checks/scene6.py) · [역추적 SQL](../sql/templates/upstream.sql) · [공간 SQL](../sql/templates/space_points.sql) · [공조 영향 SQL](../sql/templates/impact.sql) · [시연 화면](screens/ahu.png)

| 시작 | 화면 제목과 조작 | 한국어 자막 |
|---|---|---|
| 05:46.6 | **회의실 선택**<br>웹 화면에서 2층을 선택하고 2D20 회의실을 클릭한다. 선택 표시와 관계 그래프를 같이 잡는다. | 3D 화면에서 회의실을 눌러 보겠습니다.<br>전용 전력계와 구역 온도 센서가 함께 나타납니다. |
| 05:52.8 | **구역 온도**<br>회의실 관계 그래프에서 구역 온도 센서를 선택하고 태그의 Z-VAV-78을 가리킨다. | 온도 센서를 누르면 24시간 그래프가 열립니다.<br>이 구역에 어떤 방과 설비가 연결돼 있을까요? |
| 05:59 | **그래프 이웃 조회 · 회의실 구역의 직접 연결**<br>그래프 API에서 focus=3026, depth=1로 조회한다. 응답의 네 관계를 저장된 방향으로 그린다. | 이웃 조회는 기준점에 연결된 대상을 찾습니다.<br>구역 옆에 장치 하나와 방 두 개, 센서 하나가 보입니다. |
| 06:05.2 | **탐색 깊이에 따른 이웃 범위 비교**<br>같은 구역에서 depth만 1에서 2로 바꾼 두 응답을 비교한다. 중심 구역도 노드 수에 포함한다. | 탐색 깊이를 늘리면 이웃의 이웃까지 보입니다.<br>두 단계로 넓히니 노드가 5개에서 18개로 늘었습니다. |
| 06:11.4 | **WITH RECURSIVE · 공기 공급 경로 역추적**<br>별도 SQL 실습으로 전환한다. 구역에서 VAV를 거쳐 공조기로 거슬러 올라간다. 화살표는 공기 흐름을 나타낸다. | 재귀 SQL은 방금 찾은 대상을 다음 검색에 씁니다.<br>이 방식으로 회의실에 공기를 보내는 설비를 찾아봅니다. |
| 06:17.6 | **시작 행 · 회의실의 소속 구역 조회**<br>upstream.sql의 시작 SELECT에서 2D20을 바인드하고 hasPart의 도착점과 출발점을 짚는다. | 먼저 회의실을 포함한 구역을 찾습니다.<br>질의의 출발점은 깊이 0인 구역 Z-VAV-78입니다. |
| 06:23.8 | **재귀 단계 · 공급 관계의 역방향 탐색**<br>UNION ALL 아래의 target_id, source_id, brick:feeds와 깊이 제한을 강조한다. | 공기를 받는 쪽에서 보내는 쪽으로 거슬러 올라갑니다.<br>공급 관계만 두 번 따라가면 공조기를 찾을 수 있습니다. |
| 06:30 | **역추적 SQL 실행 · 네 방의 담당 공조기**<br>Linux에서 python -m checks.scene6을 실행한다. 네 방의 역추적 결과와 화면의 AHU-02 표기를 대조한다. | 회의실과 도서실은 같은 풍량 조절 장치를 씁니다.<br>201호는 장치가 달라도 담당 공조기는 같습니다. |
| 06:36.2 | **급기 경로**<br>실제 앱으로 돌아와 AHU-02 공급 범위를 클릭한다. 3D 화면에서 담당 공간을 확인한다. | 이번엔 찾은 공조기에서 공급 방향으로 내려가 봅니다.<br>이 공조기 한 대가 맡은 방은 모두 몇 개일까요? |
| 06:42.4 | **재귀 탐색**<br>앱에서 SQL 보기를 열어 impact.sql의 시작 조건과 단계별 탐색을 확인한다. | SQL 보기를 열면 앱이 실행한 질의가 나옵니다.<br>처음에 공조기 번호 2000을 넣어 탐색을 시작합니다. |
| 06:48.6 | **정방향 탐색 · 공조기의 공급 구역 조회**<br>impact.sql에서 source_id와 현재 노드를 맞춘 뒤 target_id를 읽는다. 깊이 1과 2의 예를 나란히 둔다. | 이번엔 공기를 보내는 쪽에서 받는 쪽을 찾습니다.<br>풍량 조절 장치를 한 번 더 따라가면 구역이 나옵니다. |
| 06:54.8 | **구역별 관계 선택 · 소속 공간과 온도 센서**<br>hasPart로 찾은 방 목록과 hasPoint로 찾은 온도 태그를 나란히 표시한다. SQL의 DISTINCT를 강조한다. | 구역에 속한 방은 두 개지만 온도 센서는 하나입니다.<br>같은 구역과 태그가 반복되면 한 번만 남깁니다. |
| 07:01 | **공조 영향 분석 · 그래프 질의와 시계열 집계**<br>공조 영향 API가 기록한 두 SQL의 실행 순서와 결과 행 수를 나란히 표시한다. | 첫 질의에서 찾은 온도 태그는 모두 61개입니다.<br>두 번째 질의는 이 태그들의 측정값만 읽습니다. |
| 07:07.2 | **ROLLUP · 구역별 10분 평균 온도**<br>name IN과 10분 ROLLUP을 한 구역의 예로 확대한다. 61개 구역에 구역당 30개 구간을 곱한다. | 다섯 시간의 온도를 10분씩 나눠 평균을 구합니다.<br>61개 구역에서 모두 1,830개 구간이 나옵니다. |
| 07:13.4 | **온도 편차**<br>SQL 창을 닫고 61구역·81실과 회의실 구역의 시연용 +3 °C 편차를 확인한다. | 이 공조기는 61개 구역, 81실에 공기를 보냅니다.<br>회의실 구역은 나머지 60개 구역 평균보다 3도 높았습니다. |

## 7. 이상 탐지와 실시간 모니터링

**07:19.6–07:22.6** · 장 제목만 표시

[판정 코드](../jsh/rules.js) · [MQTT 재생](../loader/simulate.py) · [TQL 결과](screens/tql.png)

| 시작 | 화면 제목과 조작 | 한국어 자막 |
|---|---|---|
| 07:22.6 | **야간 누수**<br>누수 카드를 클릭하고 2C22의 수도 그래프와 22~06시 강조 영역을 보여 준다. | 다음은 야간 누수 사례입니다.<br>밤 10시부터 아침 6시까지 탕비실 사용량을 살펴봅니다. |
| 07:28.8 | **재실과 유량**<br>재실 탭에서 0을 확인하고 수도 탭으로 돌아온다. 0.020 기준선을 가리킨다. | 8시간 내내 사람이 없었습니다.<br>사용량이 가장 적었던 한 시간에도 20리터를 넘겼습니다. |
| 07:35 | **탕비실 수도**<br>시간당 36 L, 총량 288 L를 계산해 보여 준다. | 매시간 36리터씩, 모두 288리터가 흘렀습니다.<br>그래서 누수 의심 경고가 한 건 발생했습니다. |
| 07:41.2 | **야간 과소비**<br>1층 사무실의 야간 과소비 카드와 전력량 차트, 7일 기준값을 보여 준다. | 1층 사무실은 지난 7일 밤의 평균과 비교합니다.<br>이번 밤의 평균 전력은 그 2.5배입니다. |
| 07:47.4 | **TQL · 질의 결과의 차트 변환**<br>power.tql의 SQL과 CHART가 한 흐름으로 이어지는 모습을 보여 준다. | TQL은 데이터 조회부터 차트 표시까지 순서대로 처리합니다.<br>여기서는 시간별 전력량을 막대그래프로 그립니다. |
| 07:53.6 | **TQL 차트**<br>운영 대시보드를 열고 power.tql의 SQL과 CHART, 실제 두 차트를 연결한다. | TQL로 만든 운영 대시보드입니다.<br>왼쪽은 사무실 전력량, 오른쪽은 탕비실 수도량입니다. |
| 07:59.8 | **MQTT 전송**<br>공간 분석으로 돌아와 실시간 모드를 켠다. 시뮬레이터로 1분치 데이터를 전송한다. | MQTT는 주제별로 메시지를 주고받는 통신 방식입니다.<br>계측점 187개의 1분치 값을 Neo에 보냅니다. |
| 08:06 | **새 표본 확인**<br>갱신 전후의 가상 시각과 규칙 입력 건수를 보여 준다. 고정 모드로 돌아간다. | 새 표본은 차트와 판정에 한 번씩만 반영됩니다.<br>이제 고정 시각으로 돌아가 두 층을 비교하겠습니다. |

## 8. 자연어 질의 및 벡터 검색

**08:12.2–08:15.2** · 장 제목만 표시

[Ollama 호출과 검색 SQL](../jsh/search.js) · [인덱스 비교 실험](../checks/scene8.py) · [공간 확정과 순위 계산](../jsh/service.js) · [답변 화면](screens/rank.png)

### 8-1. Ollama의 질문 분류와 검색어 변환

| 시작 | 화면 제목과 조작 | 한국어 자막 |
|---|---|---|
| 08:15.2 | **면적당 전력**<br>고정 모드에서 2D20의 면적과 전력량을 보여 준 뒤 질문란으로 이동한다. | 처음 다섯 방을 비교할 때는 201호가 가장 높았습니다.<br>면적으로 나눠도 같은 결과가 나올까요? |
| 08:21.4 | **질문 전송**<br>‘1층과 2층 중 면적당 전력 사용량이 가장 높은 공간은?’을 입력하고 질문하기를 누른다. | 1층과 2층을 통틀어 제곱미터당 전기를<br>가장 많이 쓴 방을 찾아보겠습니다. |
| 08:27.6 | **Ollama의 Qwen 모델 호출**<br>브라우저의 POST /api/ask에서 question을 강조한 뒤 서버의 /api/generate 호출로 이동한다. | Qwen은 자연어를 해석하는 언어 모델입니다.<br>Ollama로 질문을 보내 어떤 계산이 필요한지 묻습니다. |
| 08:33.8 | **서버의 질문 분류 결과 검증**<br>trace의 predicted와 intent에서 EUI_RANK를 짚고 서버의 ‘면적’, ‘전력’ 검사 조건을 보여 준다. | 모델은 면적당 전력 순위인 EUI_RANK를 제안했습니다.<br>서버가 질문을 다시 확인해 실행할 계산을 정합니다. |
| 08:40 | **검색어 ‘1층’과 ‘2층’의 임베딩 요청**<br>질문에서 ‘1층’, ‘2층’에 밑줄을 긋고 /api/embed의 input과 trace의 bge-m3 두 줄을 연결한다. | BGE-M3는 검색어를 벡터로 바꾸는 모델입니다.<br>질문 속 ‘1층’과 ‘2층’을 각각 벡터로 만듭니다. |
| 08:46.2 | **검색어와 공간 이름의 1,024차원 벡터**<br>‘2층’의 응답 길이 1,024와 5장에서 저장한 F2의 VECTOR(1024)를 나란히 보여 준다. | 저장된 이름과 검색어는 같은 모델로 변환합니다.<br>그래야 두 벡터가 얼마나 가까운지 비교할 수 있습니다. |

### 8-2. 벡터 인덱스의 후보 탐색 방식

| 시작 | 화면 제목과 조작 | 한국어 자막 |
|---|---|---|
| 08:52.4 | **VECTOR_SEARCH · 의미가 비슷한 이름 검색**<br>검색어와 이름 벡터를 비교하는 원리를 2차원 개념도로 설명한다. | 벡터 검색은 검색어와 의미가 가까운 후보를 찾습니다.<br>코사인 유사도는 두 벡터의 방향이 비슷할수록 높습니다. |
| 08:58.6 | **정확 검색과 근사 검색의 비교 조건**<br>**별도 실험 · 벡터 검색** 표시를 유지한다. checks.scene8의 복사 건수와 검색어 ‘2층’을 확대한다. | 잠시 ‘2층’만 가지고 두 검색 방식을 비교하겠습니다.<br>데모의 벡터 390개를 별도 표에 복사했습니다. |
| 09:04.8 | **EXACT · 전체 벡터의 유사도 비교**<br>VECTOR_SEARCH에서 METRIC COSINE, MODE EXACT, TOP_K 3을 짚고 SOURCE_ROWS=390을 표시한다. | EXACT는 모든 벡터를 빠짐없이 비교하는 방법입니다.<br>390개 중 방향이 가장 비슷한 세 개를 고릅니다. |
| 09:11 | **HNSW 벡터 인덱스 생성**<br>CREATE INDEX … INDEX_TYPE HNSW와 인덱스 준비가 끝난 상태를 보여 준다. | 벡터 인덱스는 가까운 후보를 찾기 위한 탐색 구조입니다.<br>HNSW는 이웃한 벡터끼리 미리 연결해 둡니다. |
| 09:17.2 | **HNSW · 계층별 이웃 탐색**<br>‘HNSW 개념도’에서 위쪽의 긴 연결과 아래쪽의 짧은 연결을 짚는다. ‘공조 관계’와 ‘벡터 유사도’를 구분한다. | HNSW는 연결망을 여러 단계로 나눕니다.<br>먼저 넓게 탐색하고 가까운 이웃으로 범위를 좁힙니다. |
| 09:23.4 | **실행 계획의 벡터 인덱스 사용 여부**<br>같은 벡터로 MODE AUTO를 실행한다. explain -f에서 HNSW, ACTUAL=ANN_DIRECT, CANDIDATES=100을 가리킨다. | 실행 계획에서 실제 검색 방식을 확인할 수 있습니다.<br>이번에는 HNSW로 후보 100개를 추렸습니다. |
| 09:29.6 | **‘2층’ 검색의 상위 세 후보와 순위 비교**<br>두 결과의 F2 → 2R02 → 2BS2를 위아래로 맞춘다. F2 옆에 ‘2층’을 붙인다. | 근사 검색은 정확 검색과 결과가 달라질 수 있습니다.<br>이번에는 상위 세 개가 순서까지 같았습니다. |

### 8-3. 하이브리드 검색과 ‘2층’의 공간 식별

| 시작 | 화면 제목과 조작 | 한국어 자막 |
|---|---|---|
| 09:35.8 | **HYBRID_SEARCH · 벡터 검색과 단어 검색의 결합**<br>벡터 검색과 BM25가 별도 후보 목록을 만들고 하나로 합쳐지는 과정을 보여 준다. | 하이브리드 검색은 의미와 단어를 함께 비교합니다.<br>표현이 비슷한 이름과 실제 단어가 일치하는 이름을 찾습니다. |
| 09:42 | **혼합 검색**<br>**실제 앱 · 하이브리드 검색**으로 전환한다. SQL 보기의 HYBRID_SEARCH에서 MODE EXACT를 짚는다. | 실제 앱의 하이브리드 검색으로 돌아오겠습니다.<br>여기서는 벡터를 직접 비교하고 글자 일치도 확인합니다. |
| 09:48.2 | **BM25 · ‘2층’의 단어 일치 점수**<br>F2와 2D20의 search_text에서 ‘2층’을 강조한다. ONT_NODE_BM25가 연결된 열을 보여 준다. | BM25는 검색 단어가 얼마나 잘 맞는지 점수를 매깁니다.<br>‘2층’이 들어 있는 층과 회의실 이름이 모두 후보입니다. |
| 09:54.4 | **RRF · 두 검색 결과의 순위 통합**<br>벡터와 텍스트의 후보 목록을 나란히 놓는다. VECTOR_CANDIDATES 50, TEXT_CANDIDATES 50, TOP_K 3을 강조한다. | RRF는 여러 검색의 순위를 합치는 방식입니다.<br>두 목록에서 고르게 상위에 든 후보가 유리합니다. |
| 10:00.6 | **‘2층’의 하이브리드 검색 결과**<br>응답의 entities에서 ‘2층’의 matches를 펼쳐 F2, 2D20, 2C08을 차례로 표시한다. | 첫 번째는 2층 전체를 가리키는 F2입니다.<br>처음에 본 회의실 2D20도 두 번째로 나옵니다. |
| 10:06.8 | **이름과 별칭을 통한 공간 확정**<br>resolve의 정확 일치 조건과 F2의 등록 이름 ‘2층’을 대조한다. 최종 노드 11·12를 F1·F2로 표시한다. | 등록한 이름이나 별칭과 딱 맞는 대상이 하나면 우선합니다.<br>이렇게 1층은 F1, 2층은 F2로 정해집니다. |
| 10:13 | **선택한 층의 공간별 전용 전력계 탐색**<br>응답의 검색 후보에서 F1·F2 아래 방 목록으로 전환한다. 2D20에서 전용 전력 태그로 이어지는 선을 강조한다. | 2D20이 검색에서 두 번째였죠. 전력 순위는 어떨까요?<br>두 층에 속한 방마다 전력계를 찾아보겠습니다. |

### 8-4. 면적당 전력량 순위와 공동 1위

| 시작 | 화면 제목과 조작 | 한국어 자막 |
|---|---|---|
| 10:19.2 | **면적당 사용량 비교 대상 31실**<br>population에서 totalRooms 263, noMeter 232, eligibleRooms 31을 보여 준다. | 두 층의 263실 중 232실에는 전용 전력계가 없습니다.<br>이번 비교 대상은 나머지 31실입니다. |
| 10:25.4 | **회의실 2D20의 면적당 전력량 계산**<br>고정 시각 기준 전날 정오부터 당일 정오 직전까지 24시간을 선택한다. 2D20의 합계와 면적을 나란히 놓는다. | 회의실의 24시간 전력량은 약 40.12킬로와트시입니다.<br>이 값을 BIM에서 읽은 방 면적으로 나눕니다. |
| 10:31.6 | **2D20과 2B8의 면적당 전력량 비교**<br>2D20과 2B8의 kWh, m², kWh/m²를 같은 표에 놓는다. 반올림한 표시값임을 명시한다. | 2B8은 회의실보다 작고 전력량도 적습니다.<br>그런데 두 방의 면적당 사용량은 거의 같습니다. |
| 10:37.8 | **공동 1위**<br>답변의 공동 1위 두 곳과 1.3063 kWh/m²를 강조한다. | 면적당 전력량 순위에서는 1위가 바뀝니다.<br>31실 중 회의실 2D20과 2B8이 공동 1위입니다. |
| 10:44 | **LATEST ON · 태그별 최신 기록 조회**<br>같은 태그의 최근 네 표본 중 기준 시각 직전의 한 행을 강조한다. | LATEST ON은 그룹별 최신 기록을 찾습니다.<br>여기서는 전력계별로 정오 직전의 한 행을 고릅니다. |
| 10:50.2 | **LATEST ON · 전력계의 마지막 표본 확인**<br>SQL 보기에서 LATEST ON과 기준 시각 조건을 확대한다. latest의 태그와 시각을 짚는다. | 정오 이전의 마지막 기록은 오전 11시 59분입니다.<br>회의실 전력계가 언제까지 값을 보냈는지 알 수 있습니다. |
| 10:56.4 | **자연어 질의의 단계별 처리 과정**<br>모델의 EUI_RANK, F1·F2, 전력량과 면적, 공동 1위를 한 줄씩 표시한다. | 모델이 질문의 뜻을 분류하고 Neo가 측정값을 모았습니다.<br>서버는 그 값을 면적으로 나눠 순위를 매겼습니다. |

## 9. Energy Tree

**11:02.6–11:05.6** · 장 제목만 표시

[계량기 조회 SQL](../sql/templates/meters.sql) · [연간 배열](../loader/annual.py) · [집계·내보내기](../jsh/energy_tree.js) · [화면](screens/energy.png)

| 시작 | 화면 제목과 조작 | 한국어 자막 |
|---|---|---|
| 11:05.6 | **두 사이트**<br>Energy Tree로 전환한다. BDG2의 Bobcat·Fox와 2017년 첫 7일, 전력 조건을 보여 준다. | 한 건물에서 여러 건물로 범위를 넓혀 보겠습니다.<br>두 사이트의 건물 173개와 계량기 422대를 비교합니다. |
| 11:11.8 | **READ(CSV) · SQL을 통한 CSV 파일 조회**<br>tree.csv의 행을 읽어 ET_NODE에 적재하는 SQL과 실제 계층을 보여 준다. | READ는 파일에 담긴 행을 SQL로 조회합니다.<br>트리의 건물과 계량기 목록을 CSV에서 읽어 저장합니다. |
| 11:18 | **계층별 합계 · 하위 전력계의 사용량 집계**<br>tree.sql의 meters와 ET_USAGE 조인 부분과 7일 합계를 나란히 보여 준다. | 계층 집계는 선택한 범위 아래의 계량기 값을 더합니다.<br>재귀 CTE와 TAG를 한 SQL에서 연결했습니다. |
| 11:24.2 | **계층 탐색**<br>전체 → Bobcat → Education → 건물 → electricity 순으로 클릭한다. | Bobcat에서 교육용 건물을 고른 뒤 전력계까지 갑니다.<br>선택할 때마다 그 아래 전력계의 합계가 바뀝니다. |
| 11:30.4 | **ARG_MAX · ARG_MIN · 최대·최소 사용 시각**<br>계량기 5의 관측 최댓값·최솟값과 각각에 대응하는 현지 시각을 표시한다. | ARG_MAX로 전기를 가장 많이 쓴 시각을 찾습니다.<br>ARG_MIN은 가장 적게 쓴 시각을 알려 줍니다. |
| 11:36.6 | **FIRST_NOT_NULL · KSUM · 첫 유효값과 보정 합계**<br>계량기 5의 첫 유효값과 첫 7일 관측 합계를 표시한다. | FIRST_NOT_NULL은 첫 유효값을 찾습니다.<br>KSUM은 숫자를 더할 때 쌓이는 반올림 오차를 줄입니다. |
| 11:42.8 | **SAMPLE BY · EXPECT KEYS · 누락 계량기 표시**<br>시험 데이터에서 계량기 A와 미수집 계량기 EMPTY를 8시간 격자로 표시한다. | SAMPLE BY는 시간을 일정한 간격으로 나눕니다.<br>EXPECT KEYS로 기록이 없는 계량기도 표시합니다. |
| 11:49 | **결측 처리**<br>전력량 합계와 수집 대수, 결측 유지·0 대입·선형 보간 선택 메뉴를 표시한다. | 관측값이 없으면 실제로 0을 쓴 것과 구분해야 합니다.<br>보정 방식을 바꾸더라도 관측 합계는 그대로 둡니다. |
| 11:55.2 | **FILL · MAX GAP · 결측 처리와 보간 한도**<br>빈칸 유지·0 가정·선형 보간의 차이를 01시 예시로 보여 준다. | FILL은 관측이 빠진 시간을 어떻게 처리할지 정합니다.<br>MAX GAP은 앞뒤 두 관측값 사이의 허용 간격입니다. |
| 12:01.4 | **최대 간격 3시간의 선형 보간 결과**<br>8시간 시험 데이터에서 0·3·7시 관측값과 FILL 정책별 결과를 비교한다. | 선형 보간은 앞뒤 관측값을 직선으로 이어 추정합니다.<br>간격 한도가 3시간이면 4시간 벌어진 곳은 비워 둡니다. |
| 12:07.6 | **가변 길이 ARRAY · 계량기별 연간 부하 곡선**<br>계량기 한 대의 두 해를 배열 한 행씩으로 나란히 놓고 최대 길이를 표시한다. | 배열은 여러 값을 순서대로 한 칸에 담는 자료형입니다.<br>이 데모는 계량기 한 대의 1년치 값을 한 행에 저장합니다. |
| 12:13.8 | **연간 곡선**<br>ET_ANNUAL 스키마와 2016·2017년 배열 길이, 연간 비교 차트를 확대한다. | ARRAY_LENGTH는 빈칸까지 포함한 배열 길이입니다.<br>윤년은 8,784칸, 평년은 8,760칸입니다. |
| 12:20 | **함수 인자 바인딩 · 실행 시점의 값 전달**<br>ARRAY_SLICE의 세 인자 자리에 시작 위치 0, 개수 24, 간격 1을 연결한다. | 바인딩은 SQL의 물음표 자리에 실행할 값을 전달합니다.<br>시작점과 개수, 간격을 숫자로 바로 넣습니다. |
| 12:26.2 | **연간 배열의 첫 24시간과 유효값 위치**<br>ARRAY_SLICE, ARRAY_VALID_MASK와 2월 29일 위치를 보여 준다. | ARRAY_SLICE로 첫날 24시간만 꺼냅니다.<br>ARRAY_VALID_MASK로 값이 있는 칸을 확인합니다. |
| 12:32.4 | **NPY · NPZ · 분석용 배열 파일 형식**<br>NumPy 배열 한 개와 이름이 붙은 배열 묶음의 차이를 설명한다. | NPY는 배열 하나를 저장하는 파일 형식입니다.<br>NPZ는 이름을 붙인 여러 배열을 한 파일로 묶습니다. |
| 12:38.6 | **파일 내보내기**<br>연간 배열을 직접 읽은 뒤 NPY·NPZ 내보내기를 누른다. | Neo가 두 파일에서 연간 배열을 직접 읽습니다.<br>내보낼 때는 시간별 값으로 펼쳐 파일에 씁니다. |
| 12:44.8 | **COPY · READ · 내보내기 전후의 값 비교**<br>SQL 결과가 파일로 나갔다가 다시 검증 쿼리로 돌아오는 순서를 시각화한다. | COPY는 조회 결과를 파일로 씁니다.<br>READ로 다시 읽어 값이 빠지거나 바뀌었는지 확인합니다. |
| 12:51 | **READ 기반 NPY·NPZ 파일 재검증**<br>계량기 5의 2017년 파일을 READ로 재조회한다. 8,760개 중 유효값 3,577개를 강조한다. | 8,760칸 중 값이 있는 칸은 3,577개입니다.<br>원본과 대조하니 빈칸 위치도 같습니다. |

### 9장 마무리 · 시연 요약

| 시작 | 화면 제목과 조작 | 한국어 자막 |
|---|---|---|
| 12:57.2 | **시연 요약 · Energy Tree의 계층별 전력량과 연간 비교**<br>Bobcat, Education, Miki를 차례로 표시하고 각 범위의 전력계 수와 7일 관측 합계를 연결한다. 연간 배열과 NPY·NPZ 내보내기를 함께 짚는다. | Energy Tree는 선택한 범위의 전력량을 더합니다.<br>계량기별 연간 곡선은 배열로 비교했습니다. |
| 13:03.4 | **시연 요약 · BIM 공간과 계측점의 연결**<br>Clinic 평면의 회의실과 도서실을 표시한다. IFC에서 추출한 공간에 BOT과 Brick 관계를 붙이고 시연용 계측점을 연결한 결과를 보여 준다. | BIM에서 추출한 공간과 설비를 온톨로지로 연결했습니다.<br>두 방은 온도 센서를 공유하고 전력계는 따로 씁니다. |
| 13:09.6 | **시연 요약 · 그래프 검색과 이상 탐지**<br>AHU-02의 공급 경로를 따라가며 61개 구역, 81실과 회의실 구역의 편차를 표시한다. 야간 누수·과소비 사례와 MQTT 반영도 함께 정리한다. | 재귀 SQL로 같은 공조기가 맡은 구역을 찾았습니다.<br>회의실 구역은 다른 구역 평균보다 3도 높았습니다. |
| 13:15.8 | **시연 요약 · 자연어 질의와 벡터 검색의 역할**<br>Ollama의 질문 분류와 임베딩, Neo의 하이브리드 검색과 집계, 서비스의 면적당 계산을 연결한다. 31실 중 공동 1위 두 곳을 표시한다. | Ollama가 질문을 해석하고 검색어를 벡터로 바꿉니다.<br>Neo가 두 층을 찾고 전력계별 사용량을 모읍니다. |
| 13:22 | **시연 요약 · 전력량과 면적당 전력량의 차이**<br>첫 장의 201호와 회의실로 돌아온다. 왼쪽에는 하루 전력량, 오른쪽에는 같은 값을 각 방의 BIM 면적으로 나눈 막대그래프를 표시한다. 두 그래프가 모두 보이는 화면에서 마친다. | 201호는 회의실보다 전기를 두 배쯤 썼습니다.<br>면적으로 나누면 회의실의 사용량이 더 높습니다. |

## 부록 · 시연 코드와 관계도

### 1장 · 다섯 방의 하루 전력량

2026년 12월 15일 정오부터 다음 날 정오 직전까지의 시연용 계측값이다. 3D 모델에서 각 방을 선택한 후 공간 API 응답의 `ELEC` 계열에서 24개 시간별 전력량을 더했다. 각 그래프는 세로축 범위가 달라 마지막 비교 막대에 공통 눈금을 사용한다.

| 코드 | 공간 | 24시간 전력량(kWh) |
|---|---|---:|
| 1B10 | 1층 휴게실 | 5.11 |
| 1A03 | 1층 사무실 · 야간 과소비 주입 | 7.45 |
| 2D18 | 201호 사무실 | 81.88 |
| 2D21 | 도서실 | 26.36 |
| 2D20 | 회의실 | 40.12 |

여기서는 위 다섯 방의 총량을 비교한다. 8장에서는 두 층의 비교 가능한 31실 전체로 범위를 넓히고, 각 방의 면적으로 나눈 값을 비교한다.

### 1~2장 · 공간과 계측점의 연결 구조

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
curl -fsS http://127.0.0.1:16654/web/services/bems/api/health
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

#### 노드별 이름과 별칭 저장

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

### 6장 · 구역 주변의 이웃 조회

앱의 [그래프 API](../jsh/service.js)는 IFC와 계측점 매핑으로 만든 `graph.json`에서 지정한 노드의 양쪽 이웃을 찾는다. `focus`는 중심 노드 ID이고 `depth`는 따라갈 최대 연결 수다. 방향과 관계 종류를 따로 제한하지 않아 같은 층이나 다른 설비도 포함될 수 있다. 응답의 각 연결은 저장된 방향을 유지한다.

```bash
api=http://127.0.0.1:16654/web/services/bems/api
for depth in 1 2; do
  curl -fsS "$api/graph?focus=3026&depth=$depth" |
    python3 -c 'import json,sys; g=json.load(sys.stdin)["data"]; print(len(g["nodes"]),len(g["edges"]))'
done
```

| 중심 구역 | 깊이 | 중심 포함 노드 수 | 연결 수 | 주요 이웃 |
|---|---:|---:|---:|---|
| Z-VAV-78 | 1 | 5 | 4 | VAV-78, 2D20, 2D21, 구역 온도 센서 |
| Z-VAV-78 | 2 | 18 | 23 | 위 대상과 공조기, 층, 각 방의 전력계 등 |

### 6장 · 실에서 공조기까지의 급기 경로 역추적

이제 “이 방에 공기를 보내는 공조기는 어느 것인가?”에 답한다. [역추적 실습 SQL](../sql/templates/upstream.sql)은 Neo에 저장된 `ONT_NODE`와 `ONT_EDGE`를 읽는다. `?`에 실 번호 `2D20`을 바인드하면 첫 SELECT가 `hasPart`의 도착점인 방에서 출발점인 구역을 찾는다. 재귀 단계는 직전 결과를 입력으로 받아 `feeds`의 도착점에서 출발점으로 이동한다. 이 모델에서는 구역과 공조기 사이에 풍량 조절 장치가 하나 있어 두 단계로 제한한다.

```sql
WITH RECURSIVE upstream(node_id, depth) AS (
    SELECT Z.node_id, 0
    FROM ONT_NODE R, ONT_EDGE E, ONT_NODE Z
    WHERE R.code = ? AND R.node_class = 'bot:Space'
      AND E.target_id = R.node_id AND E.predicate = 'brick:hasPart'
      AND E.source_id = Z.node_id AND Z.node_class = 'brick:HVAC_Zone'
    UNION ALL
    SELECT E.source_id, U.depth + 1
    FROM upstream U, ONT_EDGE E
    WHERE E.target_id = U.node_id
      AND E.predicate = 'brick:feeds' AND U.depth < 2
)
SELECT DISTINCT U.depth, N.node_id, N.code
FROM upstream U, ONT_NODE N
WHERE N.node_id = U.node_id
ORDER BY U.depth, N.node_id;
```

| 깊이 | 노드 ID | 코드 | 역할 |
|---:|---:|---|---|
| 0 | 3026 | Z-VAV-78 | 회의실과 도서실이 속한 구역 |
| 1 | 2026 | VAV-78 | 풍량 조절 장치 |
| 2 | 2000 | AHU-2 | 담당 공조기. 앱 표기는 AHU-02 |

저장소 루트에서 [6장 실습 코드](../checks/scene6.py)를 실행한다. 데모 설치 때 준비한 Python 환경과 기동 중인 Neo를 사용한다. 두 깊이의 이웃 수, 네 방의 경로, 층 코드를 넣었을 때의 빈 결과, 앱의 온도 편차와 질의별 결과 행 수를 대조한다.

```bash
source .cache/venv/bin/activate
python -m checks.scene6
```

```text
depth=1   nodes=5   edges=4
depth=2   nodes=18   edges=23
2D20  /  Z-VAV-78  →  VAV-78  →  AHU-2
2D21  /  Z-VAV-78  →  VAV-78  →  AHU-2
2D18  /  Z-VAV-84  →  VAV-84  →  AHU-2
1A03  /  Z-VAV-11  →  VAV-11  →  AHU-1
AHU-02   61구역   81실
CLINIC.F2.Z-VAV-78.TEMP +3.0 °C
```

### 6장 · 공조기에서 공급 구역까지의 정방향 탐색

실제 API를 통해 공조기가 담당하는 방과 구역 수, 편차가 큰 구역을 확인한다. 아래 예시는 응답을 간단히 표시한다.

```bash
curl -fsS http://127.0.0.1:16654/web/services/bems/api/equip/AHU-02/impact |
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

이번에는 `source_id`가 현재 노드인 행에서 `target_id`를 가져온다. 같은 공급 관계라도 두 ID의 역할을 바꾸면 탐색 방향이 바뀐다. `UNION ALL`은 반복 결과를 이어 붙이고 `depth < 2`가 추가 탐색을 제한한다. 구역까지 도달한 뒤에는 두 종류의 연결을 구분한다.

- `brick:hasPoint`로 온도 센서를 찾는다. SQL의 `DISTINCT`가 구역과 온도 태그의 중복 조합을 제거한다.
- `brick:hasPart`로 소속 방을 찾는다. [서비스의 impact 함수](../jsh/service.js)가 구역별 방 ID를 모아 중복을 제거한다. 회의실과 도서실은 각 한 실로 집계하고 온도는 공유 센서 하나로 읽는다.

### 6장 · 구역별 온도 시계열 집계

두 번째는 위에서 찾은 태그로 시계열을 읽는 질의다. 아래는 회의실 구역 하나를 확인하는 예시다. 실제 API에서는 같은 공조기의 전체 구역을 읽어 대상 구역을 뺀 평균과 비교한다. [결합 SQL](../sql/templates/impact_join.sql)도 같은 1,830개 결과를 내는지 별도로 검증한다.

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

61개 태그에서 5시간씩 10분 구간 30개를 읽어 총 1,830행을 얻는다. 서비스는 구간마다 합계를 표본 수로 나누고, 30개 구간에 각각 10개 표본이 있는 구역을 비교한다. 시연용 이상을 주입한 Z-VAV-78의 평균은 나머지 60개 구역 평균보다 3 °C 높다.

### 7장 · 실시간 반영

```bash
.cache/venv/bin/python loader/simulate.py --minutes 1
```

한 번 실행할 때마다 가상 시각이 1분씩 앞으로 이동한다. 자막에는 특정 분을 고정하지 않고 화면의 전후 시각을 비교한다.

### 8장 · 자연어 질의의 처리 과정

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
curl -fsS http://127.0.0.1:16654/web/services/bems/api/ask \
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

아래 SQL에서는 촬영용 표 이름을 `SCENE8_NODE`로 줄였다. 복사한 표에 인덱스를 만든 뒤 같은 질문 벡터를 바인드한다. 먼저 `MODE EXACT`로 기준 결과를 얻고, 모드만 `AUTO`로 바꿔 다시 실행한다. 두 질의 모두 텍스트 검색과 클래스 필터를 제외해 벡터 검색 경로만 비교한다. 인덱스는 비교 전에 한 번 만든다. 09:11에는 이미 실행한 생성문을 화면에 다시 띄운다.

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

### 9장 · 계량기별 집계와 결측 처리

[Energy Tree 조회 코드](../jsh/energy_tree.js)는 결측 확인용 목록을 구하고, [tree.sql](../sql/templates/tree.sql)로 재귀 CTE와 TAG를 한 번에 결합해 시간별로 합산한다. 화면의 극값과 첫 값은 선택한 전력계가 모두 관측된 시간만 대상으로 한다. 계량기 5의 2017년 첫 168시간 중 52시간에 값이 있었다. 사이트 현지 시각으로 1월 2일 16시 최대 71 kWh, 1월 3일 03시 최소 42.75 kWh였다. 첫 유효값은 50.75 kWh, 관측 합계는 2,891.7498 kWh다.

```sql
SELECT ARG_MAX(bucket,v), ARG_MIN(bucket,v), FIRST_NOT_NULL(v), KSUM(v)
FROM (
  SELECT time AS bucket, KSUM(value) AS v
  FROM ET_USAGE
  WHERE name = 'BDG2.M5'
    AND time >= TO_DATE('2017-01-01 00:00:00')
    AND time < TO_DATE('2017-01-08 00:00:00')
  GROUP BY time ORDER BY bucket
) hours;
```

[결측 시험](../checks/sql.py)에서는 00시·03시·07시에만 값이 있는 A와, 관측이 전혀 없는 EMPTY를 사용한다. `SAMPLE BY 1h`로 시간 칸을 만들고 `EXPECT KEYS('A','EMPTY')`로 두 계량기를 지정한다. 여덟 시간씩 총 16행이다. `FILL(NULL)`이면 빈칸은 NULL, `FILL(0)`이면 0이다. `FILL(LINEAR MAX GAP 3h)`이면 01시와 02시만 추정값으로 채운다.

### 9장 · 연간 배열과 파일 내보내기

[연간 적재기](../loader/annual.py)는 2016년 NPY와 2017년 NPZ를 직접 읽는다. 다음은 NPZ 멤버를 선택하는 부분이다. 실제 경로는 적재기가 지정한다.

```sql
SELECT mid, ARRAY_LENGTH(curve)
FROM READ('annual_2017.npz','format=npz','array=annual',
          'nan_as_null=true','project.mid=mid','type.mid=LONG',
          'project.curve=curve','type.curve=DOUBLE[8784]');
```

파일 투영과 HTTP 응답은 별개다. [BIM-010](test-issues.md#bim-010) 때문에 차트에서는 길이와 유효 마스크를 구하고 개별 값을 스칼라로 읽는다.

```sql
SELECT meter_id, yr, ARRAY_LENGTH(curve) AS hours,
       ARRAY_VALID_MASK(ARRAY_SLICE(curve,0,24,1)) AS first_day
FROM ET_ANNUAL
WHERE meter_id = 5
ORDER BY yr;
```

[실제 API](../jsh/energy_tree.js)는 위치·개수·간격을 숫자로 직접 바인드한다. 위 예시는 첫날 24시간을 선택한다. 파일 검증 화면에서 두 형식으로 내보낸 2017년 자료를 다시 읽어 8,760개 시간대 중 유효값 3,577개와 빈칸 위치가 원본과 일치하는지 확인한다.

### 9장 · 시연 요약의 비교 기준

건물의 구조는 IFC에서 가져오고 공간과 설비의 연결은 BOT과 Brick으로 표현했다. 회의실과 도서실은 같은 구역의 온도를 읽지만 전력량은 각 방의 전용 계량기에서 얻는다. 공조기에서 공급 관계를 따라가면 온도를 비교할 구역도 정해진다. 자연어 질문에서는 Ollama가 질문을 분류하고, Neo가 벡터와 단어로 공간을 찾은 뒤 해당 계측값을 집계한다.

첫 장에서 선택한 다섯 방 중 201호와 회의실을 같은 24시간 기준으로 비교한다. 전력량은 각 방 전용 전력계의 시간별 값을 합했고, 면적당 전력량은 합계를 IFC 실 면적으로 나눈 뒤에 반올림했다.

| 공간 | 하루 전력량 (kWh) | BIM 면적 (m²) | 면적당 전력량 (kWh/m²) |
|---|---:|---:|---:|
| 201호 사무실 2D18 | 81.88 | 84.80 | 0.9655 |
| 회의실 2D20 | 40.12 | 30.71 | 1.3063 |

이 두 방에서는 총전력량과 면적당 전력량의 순서가 바뀐다. 8장에서 비교한 31실 전체의 면적당 전력량 공동 1위는 2D20과 2B8이다.
