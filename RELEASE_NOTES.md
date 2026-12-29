## 뉴 쿠글 v40.1 · Windows x64

- 모듈 6 전체 확인에서 GitHub 정식 버전 확인과 최신·이전 버전 다운로드를 지원합니다.
- Windows 실행파일과 통합 Python 소스, 동일한 TXT 사본, SHA-256 검증 목록을 함께 제공합니다.
- 설정·도움말과 수가 자료 검증용 공개 키가 포함됩니다. 개발자 발행 도구는 별도로 관리합니다.

### 설치 및 복구

1. 일반 사용자는 NEW_KOOGLE_Windows_v40.1.zip을 내려받습니다. GitHub가 자동으로 붙이는 Source code ZIP은 개발용입니다.
2. PowerShell에서 Get-FileHash .\NEW_KOOGLE_Windows_v40.1.zip -Algorithm SHA256 결과를 SHA256SUMS.txt와 비교합니다.
3. 기존 허브와 모든 모듈을 종료하고 데이터와 기존 폴더를 별도 백업합니다. 새 폴더에 ZIP 전체를 풀고 new_koogle_launcher.exe를 실행합니다. 실행파일만 옮기지 마세요.
4. 문제가 생기면 새 버전을 종료하고 기존 폴더에서 이전 실행기를 시작합니다. 새 폴더로 업무 데이터가 자동 이동하지 않습니다.

인터넷에 포트를 공개하지 마세요. TV 외부 재생 도구는 별도 설치가 필요할 수 있습니다. 이 배포에는 Windows 게시자 인증서 서명이 없습니다.
