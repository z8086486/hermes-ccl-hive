# 서버 운영

Python 3.12 환경에서 저장소 루트를 기준으로 실행합니다. 연구실에서 승인한 OpenAI 호환 모델 서버를 사용합니다.

```sh
umask 077
python -m venv .venv
. .venv/bin/activate
pip install -r server/requirements.txt
export LLM_BASE_URL='http://127.0.0.1:8000/v1'
export LLM_MODEL='your-model-id'
python server/set_admin.py
python -m uvicorn server.main:app --host 127.0.0.1 --port 8080 --no-access-log
```

- 위 예시는 내부 전용입니다. 외부에서는 HTTPS 역방향 프록시를 사용하거나 `config/tls/server.crt`와 `server.key`를 준비하고 위 uvicorn 명령 대신 `python -m server.tls`를 실행합니다. TCP 포워딩 대상은 루프백의 `HIVE_TLS_PORT`입니다. 평문 API는 외부에 노출하지 않습니다.
- 서버가 DB를 만든 후 같은 작업 폴더에서 `python server/account.py member01`로 사용자마다 별도 계정을 만듭니다. 생성된 `data/users/member01.key`를 `invite.key`로 이름을 바꿔 해당 사용자에게만 전달합니다. 내장 TLS 인증서가 있으면 인증서 지문도 키에 포함됩니다. 인증서 교체 시 지문을 갱신해야 합니다.
- 개인 연결 키와 로컬 모델 토큰은 사용자 프로필의 설정 파일에 평문으로 저장됩니다. 설치 ZIP은 서명되지 않았습니다. 설정 변경 전 백업은 기본 프로필의 backups 및 plugin-data/ccl-workspace에 있습니다.
- 새 세션은 약 10초마다 텍스트를 동기화합니다. 기존 브리지의 전체 동기화는 중지하세요. 로컬 편집과 삭제는 원문에 소급 적용되지 않습니다. 공유 자료 검색은 키워드 기반이며 최대 3건을 모델에 제공합니다.
- macOS 기본 설치 및 Windows 네이티브 기본 프로필을 대상으로 합니다. 분기는 Hermes 1.1.2 SessionDB에 의존합니다. WSL과 다른 버전은 별도 확인이 필요합니다.
