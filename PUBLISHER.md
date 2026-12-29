# 뉴 쿠글 v40.0 개발자 발행 관리 시험판

1. 압축을 새 폴더에 모두 풉니다. Windows는 Python 3.10 이상(Tcl/Tk 포함)을 설치한 뒤 START_PUBLISHER.cmd를 두 번 클릭합니다. 암호화 모듈 설치 질문은 Y로 진행합니다. Linux는 Tk가 포함된 Python 환경에서 python3 -m pip install -r requirements.txt 후 python3 publisher.py를 실행합니다.
2. 설정을 선택하고 키 생성을 누릅니다. 수가를 선택해 별도 키를 생성합니다. 기존 settings.pem 또는 rates.pem이 있으면 생성을 건너뜁니다. 도움말은 설정 키를 사용합니다. Windows의 %LOCALAPPDATA%\\NewKoogleKeys 또는 Linux의 ~/NewKoogleKeys에 저장합니다.
3. 각 키마다 암호화 키 백업을 눌러 동기화되지 않는 외장 저장장치에 보관합니다. 암호는 따로 보관합니다. 키 복원은 로컬에 해당 파일이 없을 때만 가능합니다. 잘못된 백업을 복원한 경우 공개 키가 일치하지 않아 발행이 거부됩니다. 암호 분실 시 복구할 수 없습니다. PEM과 암호를 공유하지 마세요.
4. https://cli.github.com/ 에서 GitHub CLI를 설치하고 GITHUB_LOGIN.cmd를 실행합니다. Linux는 gh auth login --hostname github.com --web 으로 로그인합니다. viagnobar-commits/newkoogle의 main 쓰기 권한이 필요합니다.
5. 설정과 수가를 각각 선택해 공개 키 등록을 누릅니다. 표시된 키와 저장소를 확인한 뒤 승인합니다. 등록 후 GitHub Actions에서 NEW KOOGLE Windows Build를 다시 실행해 사용자용 패키지를 받습니다. 새 저장소 ZIP과 새 빌드가 publisher_keys.json을 읽습니다. 기존 다운로드와 등록 전에 만든 통합 PY/TXT는 갱신되지 않습니다. 키 교체는 지원하지 않습니다.
6. 검토한 설정·도움말·수가 JSON을 준비합니다. 저장소 updates/README.md, updates/HELP.md, rates/README.md를 참고합니다. 검사 및 서명은 로컬 파일만 만듭니다. GitHub 발행은 원본 또는 서명 파일에서 자료를 읽고 다시 서명합니다. 전체 미리보기에서 개인정보, 비밀값, 고시 원문과 금액을 직접 확인합니다. 프로그램은 형식과 서명만으로 내용의 진위를 판정할 수 없습니다.
7. GitHub 발행 승인 시 main에 즉시 공개됩니다. 모듈 6에서 전체 확인을 실행합니다. 이전 자료 복구 발행은 history에 저장된 설정·도움말을 더 큰 revision으로 다시 발행합니다. 수가는 기존 시행 이력을 보존합니다. 이전 실행파일을 복구하는 기능은 없습니다.
8. 이력 및 오류를 누르면 로컬 publisher.log를 확인할 수 있습니다. 연결이 끊기거나 시간 초과가 발생하면 재시도 전 GitHub에서 마지막 커밋을 확인하세요. 이 서명은 Windows 게시자 인증서와 별개입니다.
