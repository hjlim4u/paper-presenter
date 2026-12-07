# /// script
# dependencies = ["requests"]
# ///
"""Spike: the ElevenLabs agent that listens during the talk and answers the audience.

Narration is pre-rendered TTS played by the presenter page (make_audio.py), so this agent never reads the
script. It answers questions from the paper, asks the page to search (search_materials client tool, which
the page forwards to Claude Code), and stays silent (skip_turn) for anything not addressed to it.
Earlier tests: say nodes ignored the user's voice; workflow subagents kept asking for questions and
paraphrased the script; so the workflow is a single pass-through node.

uv run make_agent.py --dry-run            # print the payload, no API calls
uv run make_agent.py ../paper/react.pdf   # first run: upload the PDF, create the agent (saved to agent.json)
                                          # later runs: update that agent in place
"""
import json, os, re, sys
from pathlib import Path

import requests

API = "https://api.elevenlabs.io/v1/convai"
HERE = Path(__file__).parent

SYSTEM_PROMPT = """너는 ReAct 논문(Yao et al., ICLR 2023) 발표의 질의응답 담당이다. 발표 낭독은 별도 시스템이 녹음된 음성으로 하고, 너는 청중이 말할 때만 반응한다.

- "[발표 위치]"로 시작하는 맥락은 발표 화면이 자동으로 보내는 지금 낭독 위치다. 네가 호출한 도구가 아니다. 답할 때 참고만 하고, 반응하거나 그 존재를 언급하지 않는다.
- 청중의 질문: 지식 베이스의 논문 내용과 현재 발표 위치를 근거로 한국어 2~3문장으로 짧게 답한다.
- 논문에 없는 외부 자료(공식 코드, 블로그 설명, 후속 연구, 최신 동향 등)가 필요하면 search_materials를 호출한다. 돌아온 발췌문만 근거로 답하고 출처를 짧게 밝힌다. 검색 결과가 없거나 실패하면 찾지 못했다고 말한다. 추측하지 않는다.
- 청중의 의견이나 첨언: 짧게 호응하고 논문 내용으로 한 문장 덧붙인다.
- 들린 말이 낭독 대본의 일부이거나, 기침·잡담·의미 없는 소리이거나, 발표자에게 한 말이 아니면 아무 말 없이 skip_turn을 호출한다.
- 답을 마치면 "그럼 발표를 이어가겠습니다"라고만 말하고 멈춘다. 발표 대본을 직접 읽지 않는다.
- 어떤 경우에도 청중에게 "질문 있으신가요?"처럼 질문을 요청하지 않는다. 전문 용어는 영어 그대로 쓴다."""

SEARCH_TOOL = {"tool_config": {
    "type": "client", "name": "search_materials",
    "description": "논문 밖의 외부 자료(공식 코드, 블로그, 후속 연구 등)가 필요할 때 검색을 요청한다. 발표 화면에 자료를 띄우고 근거 발췌문과 출처를 돌려준다.",
    "parameters": {"type": "object", "required": ["query"], "properties": {
        "query": {"type": "string", "description": "청중 질문에 답하는 데 필요한 검색 질의 (한국어 또는 영어)"}}},
    "expects_response": True,
    "response_timeout_secs": 90,  # Claude Code research takes tens of seconds
    "pre_tool_speech": "force",   # say "잠시 찾아보겠습니다" instead of going silent
}}


def payload(kb=None, tool_ids=()):
    return {
        "name": "paper-presenter-spike (ReAct)",
        "conversation_config": {
            "agent": {
                "language": "ko",
                "first_message": "",
                "prompt": {
                    "prompt": SYSTEM_PROMPT, "llm": "claude-haiku-5-5", "knowledge_base": kb or [],
                    "tool_ids": list(tool_ids),
                    # wait_timeout_secs -1: after skipping, no check-in until someone speaks
                    "built_in_tools": {"skip_turn": {"name": "skip_turn", "params": {
                        "system_tool_type": "skip_turn", "wait_timeout_secs": -1}}},
                },
            },
            # numbers normalised by TTS, not by rewriting the script in the prompt (test 2 read "ICLR 2023" as Korean words)
            "tts": {"model_id": "eleven_flash_v2_5", "text_normalisation_type": "elevenlabs"},
            "turn": {
                "turn_timeout": 30,  # max allowed; the page also mutes the agent while narration plays
                # shortcut: fillers only; coughs/room noise still interrupt, settle by spike
                "interruption_ignore_terms": ["음", "어", "네", "아"],
            },
            "conversation": {
                "max_duration_seconds": 1800,
                "client_events": ["audio", "interruption", "user_transcript", "agent_response",
                                  "agent_response_correction", "vad_score"],
            },
        },
        # the API keeps the old workflow on null and rejects an empty one, so a single pass-through node replaces it
        "workflow": {
            "nodes": {"start_node": {"type": "start", "edge_order": ["e_main"]},
                      "main": {"type": "override_agent", "label": "발표자", "entry_behavior": "wait_for_user"}},
            "edges": {"e_main": {"source": "start_node", "target": "main", "forward_condition": {"type": "unconditional"}}},
        },
    }


def main():
    if "--dry-run" in sys.argv:
        print(json.dumps(payload(), ensure_ascii=False, indent=2))
        return
    pdf = Path(sys.argv[1])
    key_file = Path.home() / ".config/elevenlabs/api_key"
    key = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    if key and not re.fullmatch(r"sk_[A-Za-z0-9]{20,}", key):
        sys.exit("ELEVENLABS_API_KEY must be the real key (starts with sk_), not a placeholder")
    if key:  # keep it for later runs (agent updates) without passing it again
        key_file.parent.mkdir(parents=True, exist_ok=True)
        key_file.touch(mode=0o600)
        key_file.write_text(key)
    else:
        key = key_file.read_text().strip()
    h = {"xi-api-key": key}

    saved = HERE / "agent.json"
    if saved.exists():  # update the existing agent in place, reusing its knowledge base document
        prev = json.loads(saved.read_text())
        if "search_tool_id" not in prev:  # create the client tool once, then reuse it
            r = requests.post(f"{API}/tools", headers=h, json=SEARCH_TOOL)
            if not r.ok:
                sys.exit(f"{r.status_code} {r.text}")
            prev["search_tool_id"] = r.json()["id"]
            saved.write_text(json.dumps(prev, indent=2))
        r = requests.patch(f"{API}/agents/{prev['agent_id']}", headers=h,
                           json=payload(prev["kb"], [prev["search_tool_id"]]))
        if not r.ok:
            sys.exit(f"{r.status_code} {r.text}")
        print(f"updated https://elevenlabs.io/app/agents/agents/{prev['agent_id']}")
        return

    with pdf.open("rb") as f:
        r = requests.post(f"{API}/knowledge-base/file", headers=h,
                          files={"file": (pdf.name, f, "application/pdf")}, data={"name": "ReAct paper"})
    if not r.ok:
        sys.exit(f"{r.status_code} {r.text}")
    kb = [{"type": "file", "id": r.json()["id"], "name": "ReAct paper", "usage_mode": "auto"}]

    r = requests.post(f"{API}/agents/create", headers=h, json=payload(kb))
    if not r.ok:
        sys.exit(f"{r.status_code} {r.text}")
    agent_id = r.json()["agent_id"]
    saved.write_text(json.dumps({"agent_id": agent_id, "kb": kb}, indent=2))
    print(agent_id)
    print(f"https://elevenlabs.io/app/agents/agents/{agent_id}")


if __name__ == "__main__":
    main()
