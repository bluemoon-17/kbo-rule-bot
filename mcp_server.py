"""[13주차 · 미니 프로젝트 ③] MCP 서버 — KBO 규정·기록 도구 + 메모 도구 (FastMCP)

   9주차 mcp_test/mcp_server.py 와 같은 모양입니다.  @mcp.tool 을 붙이면 MCP 도구가 됩니다.

       도구                          하는 일                               승인
       list_notes                  메모 목록 보기 (읽기)                 필요 없음
       add_note                    메모 하나 추가 (쓰기)                 ⏸ 필요 — bot_graph.DANGEROUS
       delete_note                 메모 하나 삭제 (되돌릴 수 없음)     ⏸ 필요 — bot_graph.DANGEROUS
       calc_winning_pct            승·패·무로 승률·게임차 요약 계산     필요 없음
       check_kbo_extra_inning_rule 이닝·동점·리그 단계로 연장/더블헤더 조건 안내  필요 없음

   ★ 승인(interrupt)은 이 서버가 아니라 봇 그래프(bot_graph.py 의 tools 노드)에서 겁니다.
     MCP 서버는 «무엇을 할 수 있나» 만 내놓고, «해도 되나» 는 봇이 사람에게 묻습니다 (9주차 방어 ④).

   메모는 이 폴더의 notes.json 에 저장됩니다 (없으면 처음 쓸 때 만들어집니다).
   미니 프로젝트에서는 이 도구들을 내 프로젝트 도구로 확장해 쓸 수 있습니다.

  ⚠️ 이 파일은 직접 실행하지 않습니다. bot_graph.py 가 자식 프로세스로 띄우고, 끝나면 종료합니다.
  ⚠️ 이 파일에서는 print() 를 쓰지 않습니다 — stdio 전송은 표준출력이 곧 통신 통로입니다 (9주차).
"""

import json
from datetime import datetime
from pathlib import Path

from fastmcp import FastMCP

NOTES = Path(__file__).with_name("notes.json")

mcp = FastMCP("kbo-rule-tools")


def _load() -> list[dict]:
    if not NOTES.exists():
        return []
    return json.loads(NOTES.read_text(encoding="utf-8"))


def _save(notes: list[dict]) -> None:
    NOTES.write_text(json.dumps(notes, ensure_ascii=False, indent=2), encoding="utf-8")


@mcp.tool
def list_notes() -> str:
    """저장된 메모 목록을 번호와 함께 보여 준다."""
    notes = _load()
    if not notes:
        return "저장된 메모가 없습니다."
    return "\n".join(f"{n['id']}. {n['text']}  ({n['at']})" for n in notes)


@mcp.tool
def add_note(text: str) -> str:
    """메모 하나를 저장한다. text 는 저장할 메모 내용이다."""
    notes = _load()
    new_id = max((n["id"] for n in notes), default=0) + 1
    notes.append({"id": new_id, "text": text, "at": datetime.now().strftime("%m-%d %H:%M")})
    _save(notes)
    return f"{new_id}번 메모를 저장했습니다: {text}"


@mcp.tool
def delete_note(note_id: int) -> str:
    """번호(note_id)로 메모 하나를 삭제한다. 되돌릴 수 없다."""
    notes = _load()
    left = [n for n in notes if n["id"] != note_id]
    if len(left) == len(notes):
        return f"{note_id}번 메모가 없습니다."
    _save(left)
    return f"{note_id}번 메모를 삭제했습니다."


@mcp.tool
def calc_winning_pct(wins: int, losses: int, draws: int = 0) -> str:
    """승(wins), 패(losses), 무(draws)를 받아 야구 승률을 계산한다.

    야구 승률 기본 공식: 승 / (승 + 패) (무승부는 승률 계산 분모·분자에서 제외).
    """
    if wins < 0 or losses < 0 or draws < 0:
        return "승·패·무 값은 0 이상이어야 합니다."
    decisions = wins + losses
    if decisions == 0:
        return f"전적 {wins}승 {losses}패 {draws}무 — 승패 결정 경기가 없어 승률을 산출할 수 없습니다."
    pct = wins / decisions
    total_games = wins + losses + draws
    return (
        f"전적: {wins}승 {losses}패 {draws}무 (총 {total_games}경기, 승패 {decisions}경기) / "
        f"승률: {pct:.3f} ({pct * 100:.1f}%)"
    )


@mcp.tool
def check_kbo_extra_inning_rule(
    current_inning: int,
    is_tied: bool,
    stage: str = "regular",
    max_innings: int = 12,
) -> str:
    """현재 이닝(current_inning), 동점 여부(is_tied), 단계(stage: regular/postseason), 최대 이닝(max_innings)을 받아 연장전 진행 여부를 안내한다."""
    if current_inning < 1 or max_innings < 9:
        return "이닝 입력값이 올바르지 않습니다. current_inning >= 1, max_innings >= 9로 입력하세요."
    normalized_stage = stage.strip().lower()
    stage_label = "정규시즌" if normalized_stage in {"regular", "정규", "정규시즌"} else "포스트시즌"

    if current_inning < 9:
        return f"[{stage_label}] 현재 {current_inning}회로 정규 9회 종료 전입니다. 동점 여부({is_tied})와 무관하게 경기가 계속 진행됩니다."
    if not is_tied:
        return f"[{stage_label}] {current_inning}회 시점 동점이 아니므로 연장전 없이 경기 종료(또는 종료 조건 충족) 상태입니다."
    if current_inning < max_innings:
        return (
            f"[{stage_label}] {current_inning}회 동점입니다. 설정된 최대 이닝({max_innings}회) 미만이므로 "
            f"{current_inning + 1}회 연장전으로 이어집니다."
        )
    return (
        f"[{stage_label}] {current_inning}회 동점으로 설정된 최대 이닝({max_innings}회)에 도달했습니다. "
        f"추가 연장 없이 {stage_label} 무승부 규정을 따르며, 실제 세부 적용은 해당 시즌 리그 규정 원문을 확인하세요."
    )


if __name__ == "__main__":
    mcp.run(show_banner=False)