# KBO 야구규칙·리그 규정 안내 Slack 봇 (`kbo-rule-bot`)

KBO 공식 야구규칙 및 리그 규정(`2026_야구규칙.pdf`, 총 1,226개 청크)을 기반으로 질의응답을 수행하고, 스레드 기반 이어 묻기와 MCP(Model Context Protocol) 도구를 연동한 Slack Socket Mode 봇입니다.

## 주요 기능

- **규정 RAG 질의응답**: `2026_야구규칙.pdf` 인덱싱 데이터와 FAISS 벡터 검색을 통해 KBO 야구규칙 및 리그 규정 질의에 근거(출처·페이지)와 함께 답변합니다.
- **멀티턴 스레드 대화**: Slack 스레드 답글을 통해 이전 질문 맥락을 이어서 추가 질문할 수 있습니다.
- **MCP 도구 연동**: 승률 계산(`calc_winning_pct`), 연장전 규정 확인(`check_kbo_extra_inning_rule`), 메모 관리(`list_notes`, `add_note`, `delete_note` — `add_note`, `delete_note`는 사용자 승인 필요) 등 도구를 호출합니다.
- **로컬 LLM 기반 실행**: Ollama 로컬 모델(`gemma3:4b` 판단·답변, `llama3.2:3b` 도구 호출)로 동작하며 Slack Bolt Socket Mode로 연결됩니다.

## 프로젝트 구조

- `slack_agent_bot.py`: Slack Bolt Socket Mode 앱 진입점 및 이벤트/멘션/스레드 핸들러
- `bot_graph.py`: 규정 검색(`KBO규정`), 도구 호출(`도구`), 도움말, 일반 대화 갈래 처리 및 응답 생성 그래프
- `bot_config.py`: 모델명, 경로, 환경설정 등 봇 구성
- `build_my_index.py`: `2026_야구규칙.pdf` 문서 분할 및 FAISS 인덱스(`index_my/`) 생성 스크립트
- `faiss_io.py`: FAISS 인덱스 로드 및 검색 유틸리티
- `mcp_server.py`: KBO 승률 계산, 연장전 규정 확인, 메모 도구(`notes.json`) 제공 MCP 서버
- `notes.json`: MCP 메모 도구 저장소
- `requirements.txt`: Python 의존성 목록
- `.gitignore`: `.env`, `.venv/`, `__pycache__/`, `index_my/` 등 제외 설정

## 실행 방법

1. **가상환경 및 패키지 설치**
   ```cmd
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt


   | 테스트 항목 | 입력 / 시나리오 | 기대 동작 및 검증 내용 | 결과 | 비고 |
| :--- | :--- | :--- | :---: | :--- |
| Socket Mode 구동 | `python slack_agent_bot.py` 실행 | `.env` 토큰 로드 및 `Bolt app is running!` 출력 확인 | 성공 | `latin-1` 인코딩 이슈 점검 후 정상 동작 |
| KBO 규정 RAG 질의 | Slack에서 `@봇` 멘션으로 `2026_야구규칙.pdf` 기반 규칙 질문 | FAISS 검색 및 `gemma3:4b` 기반 규정 근거 포함 답변 출력 | 성공 | `index_my/`(1,226 청크) 활용 |
| 스레드 이어 묻기 | 봇 답변 스레드에 후속 질문 작성 | 이전 스레드 대화 맥락을 유지한 연속 응답 확인 | 성공 | 멀티턴 대화 흐름 검증 |
| MCP 도구 호출 | 승률 계산(`calc_winning_pct`), 연장전 규정(`check_kbo_extra_inning_rule`), 메모 조회(`list_notes`) 요청 | `llama3.2:3b` 도구 호출 및 결과 반환 (`add_note`/`delete_note` 승인 흐름 확인) | 성공 | `mcp_server.py` 및 `notes.json` 연동 |
| 로컬 추론 안정성 | 단일 규정 중심 질의 및 `ollama ps` 상태 점검 | 로컬 모델 워밍업 및 응답 지연 여부 확인 | 성공 | 질의 간결화 시 안정적 응답 |
