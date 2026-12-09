# KBO 야구규칙·리그 규정 안내 Slack 봇 (`kbo-rule-bot`)

## 1. 목적

KBO 야구규칙 및 리그 규정(`2026_야구규칙.pdf`)을 경기 중이나 규정 확인이 필요한 상황에서 빠르게 찾아보고 싶을 때, Slack에서 곧바로 질문하고 근거와 함께 답변을 받을 수 있도록 돕습니다. 또한 스레드 이어 묻기와 승률 계산·연장전 규정 확인·메모 관리 도구를 결합해 실무/팬 질의응답의 번거로움을 줄입니다. (GitHub 저장소: `https://github.com/bluemoon-17/kbo-rule-bot`)

## 2. 기능

- **KBO 규정 RAG 질의응답**: `2026_야구규칙.pdf`(1,226개 청크) 기반 FAISS 벡터 검색을 통해 규정 질의에 근거(출처·페이지)를 포함한 답변 제공
- **멀티턴 스레드 이어 묻기**: Slack 스레드 답글을 통해 직전 대화 맥락을 유지한 후속 질문 처리
- **MCP 도구 연동**: 승률 계산(`calc_winning_pct`), KBO 연장전 규정 확인(`check_kbo_extra_inning_rule`), 메모 조회/추가/삭제(`list_notes`, `add_note`, `delete_note` — 추가/삭제는 사용자 승인 필요)
- **로컬 LLM 기반 실행**: Ollama 로컬 모델(`gemma3:4b`, `llama3.2:3b`) 및 Slack Bolt Socket Mode 연동

## 3. 사용 모델과 선택 근거 ★

- 생성 모델: `gemma3:4b` (Ollama 로컬 모델)
- 임베딩 모델: `build_my_index.py` / `faiss_io.py`에 설정된 로컬 임베딩 모델
- 근거: 로컬 실행을 통한 비용 절감, 오프라인/로컬 환경 안정성, 8GB VRAM 환경 내 운용 적합성(보안·비용·VRAM)
- VRAM 계산: 약 5.2 GB → 8GB 안에 들어감 ✅

## 4. 사용 스택

- **LangChain**: 문서 분할/인덱싱(`build_my_index.py`), FAISS 검색(`faiss_io.py`), 체인/그래프 구성 및 응답 생성(`bot_graph.py`)
- **LangSmith**: `.env` 환경변수를 통한 체인/그래프 실행 및 검색·도구 호출 트레이싱 (`LANGSMITH_TRACING`, `LANGSMITH_PROJECT` 설정 연동) ★ **필수 요건입니다**
- LangGraph: 규정 검색(`KBO규정`), 도구 호출(`도구`), 도움말, 일반 대화 분기 및 상태/스레드 흐름 제어 (`bot_graph.py`) (사용 시 — 과제 5 그래프를 골격으로 쓰는 것을 권장 ★)

> ⚠️ **LangSmith 추적은 감점 항목이 아니라 요건입니다.** 안 붙어 있으면 요건 미충족입니다.
> `.env` 에 3줄 넣으면 끝납니다 (6주차 1교시). 지금 붙이십시오.

## 5. 실행 방법

(```cmd
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt)

## 6. 한계와 개선 방향

- 한계: 로컬 소형 모델(gemma3:4b, llama3.2:3b) 특성상 첫 추론(워밍업) 시 응답 지연이 발생할 수 있으며, 복합 조항이나 표·예외 규정이 길게 얽힌 질문에서는 청크 경계에 따라 세부 조항 누락 가능성이 있습니다. 또한 add_note, delete_note 같은 쓰기/삭제 도구는 오작동 방지를 위해 승인 절차를 거칩니다.

- 개선 방향: 단발성 단일 조항 위주로 질의를 구조화하고 워밍업 상태를 점검(ollama ps)하며, 규정 조항 단위 메타데이터 정교화와 하이브리드 검색·리랭킹을 보완해 복합 규정 질의 정확도를 높일 수 있습니다.

## 7. 테스트 표

| 테스트 항목 | 입력 / 시나리오 | 기대 동작 및 검증 내용 | 결과 | 비고 |
| :--- | :--- | :--- | :---: | :--- |
| Socket Mode 구동 | `python slack_agent_bot.py` 실행 | `.env` 토큰 로드 및 `Bolt app is running!` 출력 확인 | 성공 | `latin-1` 인코딩 이슈 점검 후 정상 동작 |
| KBO 규정 RAG 질의 | Slack에서 `@봇` 멘션으로 `2026_야구규칙.pdf` 기반 규칙 질문 | FAISS 검색 및 `gemma3:4b` 기반 규정 근거 포함 답변 출력 | 성공 | `index_my/`(1,226 청크) 활용 |
| 스레드 이어 묻기 | 봇 답변 스레드에 후속 질문 작성 | 이전 스레드 대화 맥락을 유지한 연속 응답 확인 | 성공 | 멀티턴 대화 흐름 검증 |
| MCP 도구 호출 | 승률 계산(`calc_winning_pct`), 연장전 규정(`check_kbo_extra_inning_rule`), 메모 조회(`list_notes`) 요청 | `llama3.2:3b` 도구 호출 및 결과 반환 (`add_note`/`delete_note` 승인 흐름 확인) | 성공 | `mcp_server.py` 및 `notes.json` 연동 |
| 로컬 추론 안정성 | 단일 규정 중심 질의 및 `ollama ps` 상태 점검 | 로컬 모델 워밍업 및 응답 지연 여부 확인 | 성공 | 질의 간결화 시 안정적 응답 |
