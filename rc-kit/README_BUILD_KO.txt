늘봄 40.5 RC1 — 정식 배포 전 후보 빌드
기준: 40.5-review.4 (실제 누적 소스), 기존 UI 미변경.
RC1 표시는 정식 발행이 아닌 후보 빌드를 구분하기 위해 사용했습니다.

실제 Windows x64 EXE는 Go 1.27.5로 Linux에서 교차 컴파일함.
새 EXE는 번들 Python을 셸 없이 직접 시작합니다. 단독 EXE가 아니라
ZIP 전체(내장 Python, 소스, Godot 및 자원)를 함께 풀어야 합니다.
Windows 게시자 전자서명은 적용하지 않았습니다.

Windows 검증: 운영 데이터 없는 새 폴더에 전체 압축 해제:
  04_VERIFY_TRIAL.cmd
  Neulbom.exe --check --no-browser
  powershell -NoProfile -File verify_rc_windows.ps1 -AppRoot .
Windows 테스트 스크립트는 실행, HTTP 허브, 서명 라이브러리, Godot 11개
장면을 확인함. 실제 디스플레이·TV 채널·스마트폰·2027년 수가는 별도 확인.
실패 시 배포하지 말고 로그를 확인할 것.

Go 1.27.5 설치된 Windows/Linux 개발환경에서 launcher 폴더:
  go test ./...
  GOOS=windows GOARCH=amd64 CGO_ENABLED=0 go build -buildvcs=false -trimpath -ldflags="-s -w" -o ../Neulbom.exe .
Windows PowerShell에서는 환경 변수를 $env:GOOS='windows' 형태로 설정.

정식 배포 계획:
- 명시적 시험 브랜치에서 read-only CI (publish 없음).
- Windows/운영 안전성/배포 권리 검증 후만 정식 새 태그와 새 ZIP 발행.
- Google Drive에 늘봄 전용 별도 폴더(기존 KOOGLE 폴더 변경 금지).
- 실제 공개 ZIP의 URL과 SHA-256을 확인한 뒤 기존 홈페이지 업데이트.
- 웹 문서 공개 시 noindex 초안을 제거하고 canonical, sitemap, 문서와
  배포실제 URL 검증, 검색 도구 등록. 검색엔진 색인 시점은 보장하지 않음.
