# 늘봄 v40.3 공개 시험판

**[Windows 64비트 다운로드](https://github.com/viagnobar-commits/newkoogle/archive/refs/heads/neulbom-win64-40.3.zip)** · [사용 설명서](https://viagnobar-commits.github.io/newkoogle/) · [배포 파일](https://github.com/viagnobar-commits/newkoogle/tree/neulbom-win64-40.3)

ZIP을 모두 풀고 Neulbom.exe를 실행하세요. Python 3.14 포함, 게시자 서명 없음, Windows 실기기 검증 전입니다. 모듈 7은 최초 이용 시 Godot 4.8 다운로드가 필요할 수 있습니다.

**2027년 검증 수가표 미포함** · 요양 관리의 금액과 서식은 연습용입니다. 실제 청구 또는 정산에 사용하지 마세요. 현재 시험판은 제공일별 적용 여부를 표시합니다. cryptography 미포함으로 신규 서명 자료 적용에는 별도 환경이 필요합니다.

main의 기존 프로그램 코드는 이전 버전입니다. 위의 전용 배포 링크를 이용하세요.

---

## 이전 버전 안내

# NEW KOOGLE v40.1

[뉴 쿠글 공식 홈페이지와 사용 설명서](https://viagnobar-commits.github.io/newkoogle/)

[웹 설명서 9편](https://viagnobar-commits.github.io/newkoogle/#guides) · [인터넷 TV](https://viagnobar-commits.github.io/newkoogle/tv.html) · [오류 해결](https://viagnobar-commits.github.io/newkoogle/support.html)

[Windows 정식 배포 다운로드](https://github.com/viagnobar-commits/newkoogle/releases/latest) · [이전 버전](https://github.com/viagnobar-commits/newkoogle/releases) · [설치와 복구](RELEASE_NOTES.md)

일반 사용자는 NEW_KOOGLE_Windows_v40.1.zip을 새 폴더에 풀고 new_koogle_launcher.exe를 실행합니다. 모듈 6의 전체 확인은 새 버전을 알려주며 자동으로 EXE를 실행하지 않습니다.

### 개발자 배포 절차

main에 RELEASE_VERSION을 변경해 푸시하면 테스트와 빌드를 거쳐 정식 발행합니다. 버전은 40.1과 같은 숫자 형식입니다. 다음 버전은 CLIENT_VERSION과 화면 버전, README, RELEASE_NOTES.md를 같이 갱신하세요. 통합 PY와 TXT는 빌드가 현재 코드에서 생성합니다. Actions 수동 실행은 기본적으로 빌드만 하며 publish를 선택해야 발행합니다. 기존 태그와 기존 릴리스는 덮어쓰지 않습니다. 업로드 실패 시 Releases 초안과 태그를 먼저 확인하세요. 발행 작업에만 contents 쓰기 권한을 부여합니다.

[개발자 발행 관리 및 키 등록](PUBLISHER.md) · 일반 사용자는 발행 키 생성이 필요 없습니다.

**F1**으로 현재 화면의 사용법을 열고 **Esc**로 닫습니다. 마우스를 올리거나 Tab으로 이동하면 한글 풍선 도움말이 표시됩니다. TV·리모컨·구독 관리에서도 도우미를 사용할 수 있습니다. [도움말 발행 및 갱신](updates/HELP.md)
모듈 6의 **전체 확인**에서 9개 자료 출처와 수가표를 조회합니다. [업데이트 설정·전자서명·버전 전환](updates/README.md)을 참고하세요. 인터넷 문서는 변경 알림에 쓰며, 검토한 설정만 자동 적용합니다.

중앙 허브와 모듈 1~6을 한 PC에서 실행합니다. 기존 KOOGLE과 별도 프로젝트입니다. 로그인 없는 프로그램이므로 외부에 포트를 공개하거나 실제 개인정보를 입력하지 마세요. 배포 라이선스는 권리자 확인 후 확정합니다.

## 실행 방법

1. 저장소 ZIP을 새 폴더에 모두 풀고 Python 3.10 이상을 설치하고 저장소 루트에서 `python -m pip install -r requirements.txt`로 서명 검증 라이브러리를 설치합니다. 저장소에는 내장 Python이나 EXE가 없습니다.
2. Windows에서는 00_START_WINDOWS.cmd를 실행합니다. Linux에서는 저장소 루트에서 bash new_koogle_start.sh 를 실행합니다.
3. 실행 창을 유지한 채 http://127.0.0.1:8890/ 을 엽니다. 전체 실행은 1·3·4·5·6을 시작합니다. 스마트 TV는 모듈 2 탭에서 시작합니다. 종료 전 전체 중지를 누르세요.
4. 통합본만 사용할 때는 python -m pip install cryptography 실행 후 NEW_KOOGLE_v40.1_All_Source.py 를 Python으로 실행하세요. --extract-only 옵션은 파일만 풉니다. 같은 이름의 TXT는 내용이 동일합니다.

| 포트 | 기능 |
|---|---|
| 8890 | 허브, 백업, 사용설명서 및 F1 도움말 |
| 8891 | 검색과 논리식, 웹 출처 대기 5초 제한 |
| 8892 | 스마트 TV, 리모컨, 구독 관리 |
| 8893 | 재가요양센터 관리, 예시 데이터 |
| 8894 | 음악 설정 및 선택형 외부 서비스 |
| 8895 | 파일 검사 및 무결성 비교 |
| 8896 | 로컬 업데이트, TXT 동기화, 롤백 |

수가는 모듈 6이 자동으로 확인하며 모듈 3에서 제공일로 선택합니다. [발행·운영 안내](rates/README.md)를 확인하세요. 기존 R3 설치에는 최초 한 번 새 프로그램이 필요합니다. 2026년 내장값은 예시이며 새 서명본이 없으면 다른 연도 계산은 중단됩니다. 이전 기준과 다르면 원본을 확인한 뒤 기준 갱신 여부를 결정하세요. DB, 백업, API 키, 사용자 설정과 개인 구독 내역은 커밋하지 마세요. 모듈 6에는 신뢰하는 코드만 적용하세요.

## 검사 및 빌드

저장소 루트에서 python -m unittest discover -v 와 python new_koogle_launcher.py --check 를 실행합니다. Windows 빌드는 Actions에서 수동 실행합니다. 빌드 결과의 파일과 tv_m2 폴더를 함께 유지하고 new_koogle_hub.exe 를 실행합니다. 방송에 따라 FFmpeg 및 Streamlink가 필요합니다. 자동 검사만으로 실제 Windows 방송 재생, 외부 AI 서비스나 요양 수가 정확성이 확인되지는 않습니다.
