# BIM 온톨로지 기반 BEMS 데모

Machbase Neo에서 Clinic 건물의 공간·설비 관계와 에너지 시계열을 연결해 3D 공간, 관계 그래프, 차트를 함께 탐색하는 데모다.

- [개발 설계서](docs/design.md)에 시나리오, Linux 패키지 확보 방법, 데이터 모델, API와 인수 기준을 정리했다.
- [개발용 Neo Linux x64 보관본](https://github.com/machbase/bim-demo/releases/tag/neo-linux-x64-49454285161)은 설계서 2.2절의 명령으로 내려받고 해시를 확인한다.
- [07. Energy Tree](docs/energy-tree.md)는 Building Data Genome 2의 계량기 사용량을 계층별로 집계하고 연간 부하 곡선을 비교하는 추가 시나리오다.
- [시험 이슈 목록](docs/test-issues.md)에서 실행을 막는 환경 문제, 시험에서 발견한 오류와 재시험 결과를 관리한다.
- [Machbase 매뉴얼 이슈 #169](https://github.com/machbase/machbase/issues/169)에서 기능별 원고와 검증 이력을 확인할 수 있다.

현재 단계는 개발 설계다. 구현과 시험에는 설계서 2절의 Linux x64 패키지를 사용한다.
