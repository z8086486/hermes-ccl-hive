<p align="center">
  <img src="assets/hive.png" width="112" alt="Hermes CCL Hive">
</p>
<h1 align="center">Hermes CCL Hive</h1>
<p align="center">Hermes Agent Desktop에서 연구실 대화를 검색하고, 필요한 시점부터 내 대화로 이어가세요.</p>
<p align="center">
  <a href="https://github.com/z8086486/hermes-ccl-hive/releases/latest/download/hermes-ccl-hive-macOS.zip">macOS 다운로드</a> ·
  <a href="https://github.com/z8086486/hermes-ccl-hive/releases/latest/download/hermes-ccl-hive-Windows.zip">Windows 다운로드</a> ·
  <a href="https://github.com/z8086486/hermes-ccl-hive/releases/latest">릴리스 및 SHA-256</a>
</p>

## 시작하기

Hermes Agent Desktop의 기본 프로필과 연구실 Hive 서버 계정이 필요합니다. 관리자로부터 **서버 URL**과 **개인 연결 키**를 별도로 받으세요. 설치 파일에는 계정과 서버 정보가 들어 있지 않습니다.

1. Hermes Agent Desktop을 한 번 실행해 기본 프로필을 만든 뒤 종료합니다.
2. 운영체제에 맞는 ZIP을 내려받아 **폴더 전체를 압축 해제**합니다.
   - **macOS**에서는 Hermes Agent를 응용 프로그램 폴더에 설치하고 `install.command`를 실행합니다. 앱 내장 Python을 사용합니다.
   - **Windows x64**에서는 `Install-Hive.exe`를 실행합니다. 기본 프로필이 Windows 사용자 홈의 `.hermes`에 있는 네이티브 설치를 대상으로 합니다. WSL 내부에만 있는 프로필은 대상에서 제외됩니다.
3. Hermes 게이트웨이와 Desktop을 재시작합니다. 왼쪽 **CCL Workspace → 연결 설정**을 엽니다.
4. 서버 URL, 내 표시 이름, 개인 연결 키를 입력하고 **연결 확인 후 저장**을 누릅니다. 대화 목록이 표시되면 연결된 상태입니다.

설치 파일은 코드 서명되지 않았습니다. 출처와 해시를 확인하고 조직의 실행 정책을 따르세요. 기존 설정 파일은 변경 전에 `~/.hermes/backups/ccl-workspace/`에 백업합니다.

### 연결 설정

- URL은 `https://hive.example.org`처럼 호스트까지만 입력합니다. 끝에 `/api`나 `/v1`을 붙이지 마세요. SSH 터널을 이미 열었다면 `http://127.0.0.1:포트`를 입력합니다. 플러그인은 SSH 터널을 직접 시작하지 않습니다.
- 같은 서버에서 이름만 바꿀 때는 키를 비워 두세요. 서버가 바뀌면 새 키가 필요합니다.
- **기존 대화와 새 대화 전체 공유**는 처음에 꺼져 있습니다. 켜면 기본 프로필의 기존·신규 질문과 답변 텍스트가 연구실 전체에 공개됩니다. 본문 속 민감정보도 포함됩니다. 첨부 원본과 도구 실행 로그는 제외합니다.
- 기존 Mac 동기화 브리지를 쓰면 플러그인 동기화는 꺼 두세요. 플러그인의 스위치는 별도 브리지를 중지하지 않습니다. 공유를 꺼도 기존 서버 기록은 남습니다.
- 연결 키는 사용자 프로필의 `plugin-data/ccl-workspace/connection.json`에 평문으로 저장됩니다. 이 파일과 설정 백업을 다른 사람에게 전달하지 마세요.

## 무엇을 할 수 있나요?

| 메뉴 | 사용 방법 |
| --- | --- |
| 전체 대화 | 키워드, 작성자, 프로젝트, 날짜를 조합해 찾습니다. 타인의 원문은 읽기 전용입니다. |
| 여기서 분기 | 원하는 메시지까지 복사해 내 Chats에서 이어갑니다. 분기본은 서버에도 생성되어 공유됩니다. |
| 공유 메모리 | 결정 사항이나 기술 정보를 메시지에 연결해 저장합니다. 항목을 누르면 근거 문장이 강조됩니다. |
| 내 참고 내역 | 최근 질문에서 모델에 전달한 참고 후보를 확인합니다. 실제 답변에 인용된 내용과는 다를 수 있습니다. |
| 프로젝트 변경 | 내가 작성한 대화를 프로젝트별로 분류합니다. |
| 대화 삭제 · 내 휴지통 | 본인만 삭제·복원합니다. 삭제된 원문과 연결 메모리는 검색과 AI 참고 대상에서 제외되고 기존 분기와 개인 Chats는 유지됩니다. |

동기화는 약 10초마다 추가된 메시지를 확인합니다. 로컬 편집과 삭제는 서버 원문을 덮어쓰지 않습니다. 분기는 Hermes 1.1.2의 SessionDB에 의존하므로 앱 버전 변경 시 호환성을 확인하세요.

### AI가 공유 자료를 참고하게 하려면

Workspace 연결과 모델 연결은 별개입니다. Hermes의 OpenAI 호환 공급자 설정에서 Hive 서버 URL 뒤에 `/v1`을 붙이고 개인 연결 키와 관리자가 알려 준 모델 ID를 사용합니다. 기존 모델 브리지가 연결되어 있으면 유지하세요. Hive를 거친 새 대화의 첫 질문에서 키워드로 관련 원문과 메모리를 최대 3개 검색합니다.

## 서버 관리자

이미 Hive 서버를 쓰는 연구원은 이 과정을 건너뜁니다. 새 서버는 Python 3.12 환경에서 저장소 루트를 기준으로 실행합니다. 모델 서버는 별도로 준비합니다.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r server/requirements.txt
export LLM_BASE_URL='http://127.0.0.1:8000/v1'
export LLM_MODEL='your-model-id'
umask 077
python -m uvicorn server.main:app --host 127.0.0.1 --port 8080
```

서버 시작 후 같은 저장소 루트의 다른 터미널에서 `python server/account.py member01`로 계정을 만듭니다. 생성된 `data/users/member01.key`는 해당 사용자에게만 안전하게 전달하세요. 기본 DB는 `data/shared/ccl.db`입니다. 외부 기기는 인증된 SSH 터널이나 HTTPS 역방향 프록시를 사용하세요. 모델 주소는 연구실에서 승인한 내부 서버를 사용하세요.

## 개발과 배포

- `plugin/`에 Desktop 화면, 게이트웨이 API, 설치 프로그램이 있습니다. `server/`는 공유 API와 모델 프록시입니다.
- 커밋 전에 `git add`로 배포할 코드만 선택하고 `python tools/check.py`와 `git diff --cached`로 확인하세요. 자동 검사는 모든 비밀값을 탐지하지는 못합니다.
- main 푸시와 PR에서 GitHub Actions가 두 OS의 설치 시험과 패키징을 실행합니다. `v*` 태그를 푸시하면 GitHub Releases에 ZIP과 SHA-256을 게시합니다.
