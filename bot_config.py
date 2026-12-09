"""✏️ 내 데이터 봇 설정 — 미니 프로젝트에서는 **이 파일 하나만** 고칩니다

   이 봇(bot_graph.py · slack_agent_bot.py)은 «무엇을 찾아 답하는 봇인가» 를 전부 여기서 읽습니다.
   기본값은 학칙 봇(10주차 학칙.pdf 전체)입니다. 내 데이터 봇으로 바꾸는 순서:

     ① 내 문서를  my_data/  폴더에 넣는다             (PDF · MD · TXT · CSV — 10주차 2교시 «형식»)
     ② python build_my_index.py                      → index_my/ 가 생긴다 (임베딩 · 저장)
     ③ 아래 «✏️» 표시 값을 내 주제로 바꾼다            (INDEX · TOPIC · 예시 질문 · 문서 이름 …)
     ④ python bot_graph.py                           → 터미널에서 먼저 확인
     ⑤ python slack_agent_bot.py                     → 슬랙에서

   ★ 10 · 12주차에 이미 만든 인덱스가 있으면 ① ② 를 건너뛰고 INDEX 에 그 폴더 경로만 적어도 됩니다.
     단, 그 인덱스를 만든 임베딩 모델과 .env 의 EMBED_MODEL 이 같아야 합니다 (다르면 차원이 달라 검색이 깨집니다).

  ⚠️ 아래 글자 안에 중괄호 { } 를 쓰지 마세요 — 프롬프트 틀(ChatPromptTemplate)이 변수로 읽습니다.
"""

import os
from pathlib import Path

HERE = Path(__file__).resolve().parent

# ── ✏️ ① 인덱스 — 어느 폴더의 벡터 인덱스를 읽나 (이 폴더 기준 경로) ─────────────
INDEX = os.getenv("BOT_INDEX", "index_my")
INDEX_DIR = (HERE / INDEX).resolve()

# ── ✏️ ② 무엇을 하는 봇인가 ──────────────────────────────────────────────
USE_RAG = True   # KBO 야구규칙·리그 규정 문서 검색 RAG
USE_MCP = True   # KBO MCP 도구 + 승인 흐름 (--no-mcp 없이 실행)

BOT_INTRO = "KBO 야구규칙·리그 규정 안내 봇"
TOPIC = "KBO규정"
TOPIC_DESC = "KBO 공식 야구규칙 및 리그 규정(인필드 플라이·보크·연장전·비디오 판독·더블헤더·우천 취소 등 경기 및 운영 규정)을 찾아봐야 답할 수 있는 질문"
TOPIC_EXAMPLES = [
    "인필드 플라이는 언제 선언돼?",
    "비디오 판독 신청 횟수랑 연장전 규정 알려줘",
    "우천 취소되면 더블헤더 어떻게 편성돼?",
]
DOC_NAME = "KBO 야구규칙 및 리그 규정 자료"
REWRITE_HINT = "야구·리그 규정 용어(인필드 플라이·보크·연장전·비디오 판독·더블헤더·서스펜디드·콜드게임 등)"
REWRITE_EXAMPLE = "'비디오 판독 몇 번까지 가능해?' → 'KBO 리그 비디오 판독 신청 횟수 및 기회 유지 규정은 어떻게 되나요?'"
CITE_EXAMPLE = "제2장 제5조 · kbo_rules.pdf p.14"
TOPIC_HELP = "경기 규칙·연장전·비디오 판독·더블헤더 등을 물으면 KBO 규정 자료에서 찾아 근거와 함께 답합니다"

# 터미널 데모 질문 — (스레드, 질문). 같은 스레드에서 이어 묻는 줄을 꼭 넣으세요 (① 기억 확인)
DEMO = [
    ("thread-A", "인필드 플라이가 성립하는 조건이 뭐예요?"),
    ("thread-A", "그럼 주자가 1루에만 있을 때도 적용되나요?"),
    ("thread-B", "안녕하세요!"),
    ("thread-B", "메모 남겨줘: 내일 경기 규정 체크"),
    ("thread-B", "내 메모 보여줘"),
    ("thread-B", "1번 메모 지워줘"),
]


# ── 출처 한 줄 — 슬랙 답 아래 «📚 근거» 에 쓰인다 (10주차 metadata 의 회수) ───────────
def source_label(doc) -> str:
    """metadata 로 «어디서 왔나» 한 줄을 만든다.

    학칙 인덱스(10주차 build_index.py): article «제29조(제적)» · page
    내 데이터 인덱스(build_my_index.py): title(문서 제목 · CSV 첫 칸) · page(PDF 쪽) · row(CSV 행)
    """
    m = doc.metadata
    head = m.get("article") or m.get("title") or m.get("chapter") or ""
    where = m.get("source", "?")
    if "page" in m:
        where += f" p.{m['page']}"
    if "row" in m:
        where += f" 행{m['row']}"
    return f"{head} · {where}" if head else where