# 프로젝트 컨텍스트 (`kbo-rule-bot`)

## 개요 및 목적
- **주제**: KBO 공식 야구규칙 및 리그 규정(`2026_야구규칙.pdf`) 기반 QA Slack 봇 미니 프로젝트
- **저장소**: `https://github.com/bluemoon-17/kbo-rule-bot` (`bluemoon-17/kbo-rule-bot.git`, `main` 브랜치)
- **핵심 목표**: 로컬 LLM과 RAG, MCP 도구를 결합해 규정 근거를 포함한 답변과 스레드 이어 묻기를 지원하는 Slack 봇 구현 및 검증

## 기술 스택 및 모델 구성
- **언어 및 환경**: Python (`.venv` 가상환경)
- **오케스트레이션 / RAG**: LangChain, FAISS 벡터 인덱스 (`index_my/`, `2026_야구규칙.pdf` 기준 1,226 청크)
- **로컬 LLM (Ollama)**:
  - 판단 및 답변 생성: `gemma3:4b`
  - 도구 호출 처리: `llama3.2:3b`
- **메신저 연동**: Slack Bolt (`Socket Mode`, `SLACK_BOT_TOKEN` `xoxb-`, `SLACK_APP_TOKEN` `xapp-`)
- **도구 서버**: FastMCP (`mcp_server.py` — `list_notes`, `add_note`, `delete_note`, `calc_winning_pct`, `check_kbo_extra_inning_rule`)

## 구현 및 트러블슈팅 이력
- **워크스페이스 및 이벤트 설정**: 공용 워크스페이스 앱 한도 이슈를 피하기 위해 별도 Slack 워크스페이스를 구성하고, Socket Mode 활성화, 필수 이벤트 구독, `App Home` 설정을 완료했습니다.
- **토큰 인코딩 오류 해결**: `.env` 토큰 값 점검을 통해 `urllib` `latin-1` 인코딩 오류를 해결하고 `Bolt app is running!` 구동을 확인했습니다.
- **로컬 추론 응답 시간 확인**: 로컬 환경에서 `gemma3:4b` 첫 추론 워밍업 및 컨텍스트 처리에 시간이 걸릴 수 있으므로, 단일 규정 위주의 간결한 질의와 `ollama ps` 상태 점검으로 검증했습니다.
- **Git 저장소 정리 및 푸시**: 상위 디렉토리에 있던 `.git`을 제거하고 `kbo_rule_bot` 독립 저장소를 초기화한 뒤 `.gitignore`(`.env`, `.venv/`, `index_my/` 등 제외)를 적용해 `origin/main`과 동기화 및 푸시를 완료했습니다.

## MCP 도구 목록
- `list_notes`: 저장된 메모 조회
- `add_note`: 메모 추가 (승인 필요)
- `delete_note`: 메모 삭제 (승인 필요)
- `calc_winning_pct`: 승·패·무 기록 기반 승률 계산
- `check_kbo_extra_inning_rule`: KBO 연장전 규정 확인
