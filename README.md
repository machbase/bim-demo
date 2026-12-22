# BIM 온톨로지 기반 BEMS 데모

[공간 분석을 연다](http://127.0.0.1:16654/web/services/bems/ui/). 이 주소는 Neo가 실행 중인 Linux 장비에서 사용한다. 상단에서 **공간 분석**, **Energy Tree**, **운영 대시보드**를 전환한다.

![실제 Clinic 3D 화면과 야간 누수 그래프](docs/screens/clinic.png)

- **공간 분석**에서 3D 실을 클릭하거나 목록에서 201호·202호·탕비실을 고른다. 드래그로 회전하고 +, −로 확대·축소한다. 관계 그래프의 센서를 누르면 같은 계측 항목의 차트가 열린다.
- **경고 카드**에서 누수 36 L/h, 기저부하 대비 2.5배, 공조 온도 편차 +3 °C를 확인한다. 고정 시각은 2026-12-16 12시 KST다. 모든 경고는 시연용으로 주입했다.
- **질문하기**에서 빈 입력으로 실행하면 두 층의 면적당 전력을 비교한다. 답변에는 비교 가능한 실 수, 공동 순위와 선택한 실의 최근 계측값이 표시된다. **SQL 보기**에서 실제 질의와 바인드, 처리 시간을 확인한다.
- **Energy Tree**에서 Bobcat → Education → Bobcat_education_Miki → electricity를 누른다. 2016년과 2017년 곡선을 비교하고 NPY·NPZ를 내보낸 뒤 ‘파일 저장’을 누른다. 연간 전 계량기 보간은 150만 개 이상의 위치를 계산하므로 첫 7일부터 살펴보는 편이 빠르다.
- **운영 대시보드**에는 배포 시 Neo TQL로 집계한 1층 사무실 전력량과 2층 탕비실 수도 사용량이 표시된다.

[개발 설계서](docs/design.md) · [Energy Tree 설계](docs/energy-tree.md) · [Linux 시험 결과](docs/verification.md) · [시험 이슈](docs/test-issues.md) · [매뉴얼 #169](https://github.com/machbase/machbase/issues/169)

[시연 대본 7안](docs/demo-script.md) · [한국어 자막](docs/bim-demo.ko.srt) · [빌드별 이슈 판정](docs/test-issues.md)

## Linux x64에서 처음 설치하기

Python 3.11과 venv, Node.js 18과 npm, curl, unzip, GitHub CLI가 필요하다. Actions 아티팩트를 받을 수 있는 계정으로 gh에 로그인한다. 저장소 루트에서 실행한다. Neo의 SYS 암호는 터미널에서 입력한다.

```bash
read -rsp 'Neo SYS password > ' BEMS_DB_PASSWORD
export BEMS_DB_PASSWORD
bash setup.sh
```

setup.sh는 [Neo CI 50766201477](https://github.com/machbase/neo-server/actions/runs/50766201477) (커밋 `1dbde5e1`)의 ZIP과 바이너리 SHA-256을 검증한다. [설계서 2.2절](docs/design.md#22-배포-zip-보관과-재현)에 빌드별 ZIP 보관 위치를 기록했다. 원본 파일, Python·Three.js, 로컬 Ollama 모델을 준비하고 전용 Neo에 두 시나리오를 적재한다. 로컬 DB, 토큰, 모델, 원자료, 내보낸 파일은 모두 `.cache/` 아래에 있다. 원자료나 매핑을 바꿀 때는 빈 데이터 디렉터리에서 다시 준비한다. 기존 DB의 일부 데이터만 덮어쓰지 않는다.

| 로컬 서비스 | 포트 |
|---|---|
| Neo HTTP / MQTT / shell / Mach | 16654 / 16653 / 16652 / 16656 |
| JSH bems / Ollama | 18890 / 21434 |

화면이나 SQL만 변경하면 `bash deploy.sh`로 다시 배포한다. 장비를 재시작하면 `bash start-models.sh`와 `bash start-neo.sh -d`로 모델과 DB를 기동한다. Neo의 bems 서비스는 자동 시작으로 설치한다. 기동 후 `curl -fsS http://127.0.0.1:16654/web/services/bems/api/health`로 확인한다.

시연이 끝나면 저장소 루트에서 `bash stop.sh`를 실행한다. 이 설치본의 PID와 실행 파일을 확인한 후 Neo와 전용 Ollama를 중지한다. JSH 서비스는 Neo 종료 시 함께 내려간다. DB와 모델은 다음 실행을 위해 보존한다.

## MQTT와 시험

```bash
source .cache/venv/bin/activate
playwright install chromium --only-shell
python loader/simulate.py --minutes 1
python loader/simulate.py --minutes 1
bash checks/run.sh
```

시뮬레이터는 마지막 저장 분을 확인하고 다음 분부터 보낸다. 처음 두 번 실행하면 12:00·12:01에 각 187건이 들어간다. 화면의 ‘고정 시각’을 눌러 가상 시각을 확인한다. 연속 재생은 `python loader/simulate.py --minutes 60`으로 시작한다. 1분마다 한 번 발행하고 60회 후 종료한다. 같은 DB에는 한 번에 한 시뮬레이터만 실행한다.

추가 시험은 [검증 절차](docs/verification.md)를 따른다. `checks/outage.sh`는 이 저장소에서 시작한 전용 Ollama를 잠시 종료한 뒤 복구한다. `checks/replay.py`는 별도 시험 테이블에 30일치를 재생한다.

## 자료 출처

- [buildingSMART Clinic·Duplex IFC2x3](https://github.com/buildingSMART-Community/Community-Sample-Test-Files/tree/9246c02f479e39f928ce11545f89c9b53023a932) · CC BY 4.0. IfcOpenShell로 공간, 설비, 급기 포트를 추출해 BOT·Brick 관계와 단순화한 3D 형상을 생성했다.
- [Hong 외, Building 59](https://doi.org/10.5281/zenodo.5951008) · CC0. 다른 건물의 실측 패턴을 Clinic에 재배분했다. 수도와 이상 구간은 합성 데이터다.
- [Miller 외, Building Data Genome 2 v1.0](https://doi.org/10.5281/zenodo.3887306) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) · [논문](https://doi.org/10.1038/s41597-020-00712-x). Bobcat·Fox 시간별 자료를 긴 CSV와 연간 배열로 변환했다.
