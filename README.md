<p align="center"><img src="assets/hive.png" width="96" alt="Hermes CCL Hive"></p>
<h1 align="center">Hermes CCL Hive</h1>
<p align="center">Hermes Agent Desktop에서 연구실 대화를 찾고, 원하는 지점부터 내 대화로 이어가세요.</p>
<p align="center">
<a href="https://github.com/z8086486/hermes-ccl-hive/releases/latest/download/hermes-ccl-hive-macOS.zip">macOS 다운로드</a>　·　
<a href="https://github.com/z8086486/hermes-ccl-hive/releases/latest/download/hermes-ccl-hive-Windows.zip">Windows 다운로드</a>　·　
<a href="https://github.com/z8086486/hermes-ccl-hive/releases/latest">릴리스 및 SHA-256</a>
</p>

## 시작하기

1. Hermes Agent Desktop을 한 번 실행한 뒤 종료하고 ZIP을 풉니다. 연구실에서 받은 개인용 `invite.key`를 설치 파일 옆에 둡니다.
2. macOS에서는 `install.command`, Windows x64에서는 `Install-Hive.exe`를 실행합니다.
3. Hermes를 열고 **CCL Workspace → 연결 설정**에서 서버 주소와 표시 이름을 입력합니다. 초대 파일이 없으면 개인 연결 키도 입력합니다.
4. **연결 확인 후 저장**을 누르고 게이트웨이와 앱을 재시작합니다. 기본 모델이 연구실 서버로 연결됩니다.

| 일반 사용자 | 관리자 |
| --- | --- |
| ![서버 주소와 이름 입력](assets/connect.png) | ![관리자 역할과 암호 입력](assets/admin.png) |
| 기본 역할입니다. 내 대화를 삭제·복원합니다. | 서버에서 암호를 확인한 후 전체 대화를 삭제·복원하고 휴지통에서 완전 삭제할 수 있습니다. |

화면은 예시 주소와 이름으로 촬영했습니다. 실제 주소와 관리자가 완전 삭제한 세션은 재공유되지 않습니다. 개인 키는 연구실에서 받으세요.

## 대화와 지식 공유

- **새 대화**는 독립된 맥락으로 시작합니다. 연결 이후 기본 프로필에서 시작한 대화의 질문과 답변은 연구실 전체에 자동 공유됩니다.
- **기존 대화 공유**에서 이 기기의 대화별 공유 상태를 확인합니다. 미공유 대화는 선택해 공유하고, 공유 중인 대화는 바로 열거나 삭제 후 휴지통에서 복원할 수 있습니다.
- **전체 대화**에서 작성자·작성일·프로젝트·키워드로 검색하고 **여기서 분기**로 원문을 보존한 채 이어갑니다.
- **공유 메모리**에 결정을 기록하세요. Hive 모델은 질문마다 등록한 메모리와 사용자 기록을 검색합니다. 검색 자료 표시는 답변 전체의 사실 검증을 의미하지 않습니다. **내 참고 내역**에서 원문을 확인할 수 있습니다.

- **전체 선택**은 검색·필터 결과에서 권한이 있는 대화만 선택합니다. 선택 삭제, 휴지통 일괄 복원, 관리자 일괄 완전 삭제를 지원합니다.

> 공유할 수 없는 정보는 입력하지 마세요. 개인 Chats에서 대화를 삭제하면 연결된 CCL 대화가 휴지통으로 이동합니다. 보관은 제외됩니다. CCL에서 삭제하거나 복원해도 개인 Chats와 기존 분기는 유지됩니다. 관리자가 완전 삭제한 세션은 재공유되지 않습니다. 개인 키는 로컬 사용자 설정에 저장됩니다.

[서버 설치 및 운영](server/README.md)
