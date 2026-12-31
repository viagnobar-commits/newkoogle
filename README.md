# 늘봄 v40.2 시험판

**[늘봄 Windows x64 휴대용 빌드 40.2.1 다운로드](https://github.com/viagnobar-commits/newkoogle/archive/refs/heads/neulbom-win64-40.2.1.zip)**

이 ZIP은 Python 3.14를 포함합니다. 모두 압축 해제 후 Neulbom.exe를 실행하세요. 모듈 7 최초 실행에는 Godot 4.8 다운로드가 필요할 수 있습니다. 게임 창에서 F1 조작법, F2 셈 호출, F3 시범을 사용하세요. Windows 실기기 검증 전 시험판이며 서명 자료 갱신용 cryptography는 포함되지 않습니다.

## 이전 소스판

**[Windows x64 실행기와 모듈 1~7 ZIP 다운로드](https://github.com/viagnobar-commits/newkoogle/raw/refs/heads/neulbom-v40.2/downloads/Neulbom_v40.2_Windows_AllStart.zip)** · [SHA256 확인](downloads/SHA256SUMS.txt)

이 ZIP은 Python이 필요한 실행기 버전입니다. 전체 압축을 풀어 Neulbom.exe를 실행하세요. 모듈 7은 첫 실행 때 Godot 4.8 다운로드를 요청할 수 있습니다. Windows 게시자 서명은 없습니다.

[독립 실행판 빌드 상태](https://github.com/viagnobar-commits/newkoogle/actions/workflows/neulbom.yml) · [시험판 목록](https://github.com/viagnobar-commits/newkoogle/releases)

PC 허브에서 통합 검색, 스마트 TV, 요양 관리, 음악, 보안, 업데이트, 레트로 합팩을 엽니다.
전체 실행은 모듈 1·3·4·5·6·7을 함께 엽니다. 모듈 2는 선택할 때만 시작합니다. 전체 중지는 게임도 닫으니 먼저 저장하세요. 전체 실행 상태는 다음 허브 시작 때 복원됩니다.
허브와 모듈의 소스 이름은 neulbom으로 통일했습니다. 원래 저장소 주소와 서명된 자료의 식별자는 호환성을 위해 유지합니다.

## 실행
- Windows x64 소스판은 Python 3.10 이상을 설치하고 압축을 모두 푼 폴더에서 python -m pip install -r requirements.txt 를 실행한 뒤 Neulbom.exe 또는 00_START_WINDOWS.cmd를 실행합니다. Neulbom.exe는 동봉된 소스를 시작하는 실행기입니다. 단독으로 옮기지 마세요.
- Linux x86-64는 Python 환경에 requirements.txt를 설치한 뒤 bash neulbom_start.sh 를 실행합니다.
- 브라우저 주소는 http://127.0.0.1:8890/ 입니다. 기존 버전과 동시에 실행하지 마세요. 외부에 포트를 공개하지 마세요.
- 모듈 7에서 게임 시작을 누르세요. 내장판은 별도 설치 없이 시작하고 소스판은 첫 실행 때 공식 Godot 4.8 다운로드에 동의할 수 있습니다. 셈은 F2, 시범은 F3입니다. [게임 안내](games7/README.md)

## 기존 데이터
새 폴더에서 시작합니다. 기존 자료가 필요하면 양쪽 프로그램을 모두 종료하고 원본을 백업한 뒤 새 폴더에서 python migrate_neulbom.py "이전 폴더 경로" 를 실행하세요. 개인 설정과 DB, 금고 키를 복사합니다. 대상 파일이 있으면 중단합니다. 기존 음악과 백업 폴더는 원래 위치에 보관하세요. 개인 파일을 공개 저장소에 올리지 마세요.

## 빌드
Windows에서 Python 3.12로 BUILD_NEULBOM.cmd를 실행하면 PyInstaller가 허브와 모듈을 빌드하고 release에 Windows ZIP을 생성합니다. 이 빌드에서는 모듈 7이 허브에 포함됩니다. 별도로 내보낸 게임 실행 패키지가 없으면 첫 실행 시 Godot를 받습니다.
GitHub Actions 내장판 빌드는 .github/workflows/neulbom.yml을 사용합니다. 정식 릴리스와 시험 브랜치는 별개입니다.
