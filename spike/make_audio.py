# /// script
# dependencies = ["requests"]
# ///
"""Render each section of scripts.md to narration audio with character timings, in the agent's voice.

uv run make_audio.py       # writes app/audio/s1.mp3, s1.json, ... (the page plays these and scrolls by the timings)
uv run make_audio.py 2     # regenerate only section 2
"""
import base64, json, re, sys
from pathlib import Path

import requests

HERE = Path(__file__).parent
OUT = HERE.parent / "app" / "audio"
AGENT = json.loads((HERE / "agent.json").read_text())["agent_id"]


def sections(md: str) -> list[str]:
    return [b.split("\n", 1)[1].strip() for b in re.split(r"^## ", md, flags=re.M)[1:]]


# The TTS model sometimes renders a comma as seconds of garbled sound; the alignment shows it as a long gap.
def glitch(text: str, starts: list[float]) -> str | None:
    for i in range(len(starts) - 1):
        gap, before = starts[i + 1] - starts[i], text[: i + 1].rstrip()[-1:]
        if gap > 2.0 or (gap > 1.0 and before not in ".?!"):
            return f"{gap:.1f}s gap after {text[max(0, i - 8):i + 1]!r}"
    return None


assert glitch("가나, 다라.", [0, .1, .2, 3.0, 3.1, 3.2, 3.3]) and not glitch("가나. 다라.", [0, .1, .2, 1.5, 1.6, 1.7, 1.8])


def main():
    h = {"xi-api-key": (Path.home() / ".config/elevenlabs/api_key").read_text().strip()}
    r = requests.get(f"https://api.elevenlabs.io/v1/convai/agents/{AGENT}", headers=h)
    r.raise_for_status()
    tts = r.json()["conversation_config"]["tts"]  # same voice and model as the agent's answers
    texts = sections((HERE / "scripts.md").read_text())
    OUT.mkdir(parents=True, exist_ok=True)
    only = {int(n) for n in sys.argv[1:]}
    for i, text in enumerate(texts, 1):
        if only and i not in only:
            continue
        for attempt in range(3):
            r = requests.post(
                f"https://api.elevenlabs.io/v1/text-to-speech/{tts['voice_id']}/with-timestamps",
                headers=h,
                json={"text": text, "model_id": tts["model_id"], "language_code": "ko",
                      "previous_text": texts[i - 2] if i > 1 else None,
                      "next_text": texts[i] if i < len(texts) else None},
            )
            if not r.ok:
                sys.exit(f"section {i}: {r.status_code} {r.text}")
            d = r.json()
            a = d["alignment"]
            assert "".join(a["characters"]) == text, f"section {i}: alignment does not cover the script text"
            bad = glitch(text, a["character_start_times_seconds"])
            if not bad:
                break
            print(f"s{i}: retry, {bad}")
        else:
            sys.exit(f"section {i}: still glitched after 3 tries")
        (OUT / f"s{i}.mp3").write_bytes(base64.b64decode(d["audio_base64"]))
        (OUT / f"s{i}.json").write_text(json.dumps(
            {"text": text, "starts": a["character_start_times_seconds"]}, ensure_ascii=False))
        print(f"s{i}: {len(text)} chars, {a['character_end_times_seconds'][-1]:.1f}s")


if __name__ == "__main__":
    main()
