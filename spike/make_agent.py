# /// script
# dependencies = ["requests"]
# ///
"""Spike: an ElevenLabs agent that the presenter page (app/index.html) drives section by section.

The page sends each section's script as a "[발표 대본]" user message; audience speech interrupts it.
Test 1 (say nodes) ignored the user's voice; test 2 (workflow subagents) kept asking for questions,
so the workflow is a single pass-through node: the page decides when to present and when to resume.

uv run make_agent.py --dry-run            # print the payload, no API calls
uv run make_agent.py ../paper/react.pdf   # first run: upload the PDF, create the agent (saved to agent.json)
                                          # later runs: update that agent in place
"""
import json, os, re, sys
from pathlib import Path

import requests

API = "https://api.elevenlabs.io/v1/convai"
HERE = Path(__file__).parent

SYSTEM_PROMPT = """너는 ReAct 논문(Yao et al., ICLR 2023)을 청중 앞에서 발표하는 발표자다.

메시지는 두 종류다.
1. "[발표 대본]"으로 시작하는 메시지는 발표 진행 시스템이 보낸 것이다. 첫 줄(섹션 표시)을 제외한 대본을 한 글자도 바꾸지 말고 그대로 읽는다. 숫자, 영어 약어, 고유명사도 쓰인 그대로 둔다. 인사, 요약, 덧붙임, 질문 유도를 절대 하지 않는다.
2. 그 밖의 메시지는 청중의 말이다. 질문이면 지식 베이스의 논문 내용에 근거해 한국어로 2~3문장 이내로 짧게 답하고, 의견이면 짧게 호응하거나 논문 내용으로 첨언한다. 논문에 없는 내용은 추측하지 말고 논문에서 다루지 않는다고 말한다. 답을 마치면 "그럼 발표를 이어가겠습니다"라고만 말하고 멈춘다. 발표 대본을 직접 이어서 읽지 않는다.

어떤 경우에도 청중에게 "질문 있으신가요?"처럼 질문을 요청하지 않는다. 전문 용어는 영어 그대로 쓴다."""


def payload(kb=None):
    return {
        "name": "paper-presenter-spike (ReAct)",
        "conversation_config": {
            "agent": {
                "language": "ko",
                "first_message": "",
                "prompt": {"prompt": SYSTEM_PROMPT, "llm": "claude-haiku-5-5", "knowledge_base": kb or []},
            },
            # numbers normalised by TTS, not by rewriting the script in the prompt (test 2 read "ICLR 2023" as Korean words)
            "tts": {"model_id": "eleven_flash_v2_5", "text_normalisation_type": "elevenlabs"},
            "turn": {
                "turn_timeout": 30,  # max: the agent must not re-engage the audience while the page waits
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
        r = requests.patch(f"{API}/agents/{prev['agent_id']}", headers=h, json=payload(prev["kb"]))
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
