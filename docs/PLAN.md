# 구현 계획

최종 갱신: 2026-12-10. 다음 세션은 이 문서, `GLOSSARY.md`, `docs/adr/`를 읽고 시작한다. 이 문서가 생기기 전의 인터뷰 기록 `.agent/interview/brief.md`(gitignore)는 이 문서와 ADR로 대체됐다.

## 목표와 범위

- 논문 한 편(ReAct, arXiv 2210.03629)을 노트북 한 대로 발표한다. 테스트는 노트북 내장 마이크와 스피커로 한다.
- 발표는 스스로 계속 진행하고, **청중 발언**이 있을 때만 멈춘다. 청중에게 질문을 요청하지 않는다.
- 필요하면 **자료 검색**으로 자료를 화면에 띄우고, 그 자료를 근거로 답한다.
- 1단계: 릴레이 없이 GitHub Pages에서 원격 테스트한다. 2단계: PC에서 Claude Code 실제 검색을 붙인다.

## 현재 상태

| 항목 | 값 |
|---|---|
| 배포 | https://hjlim4u.github.io/paper-presenter/app/ (push 후 30~40초 뒤 반영) |
| 마지막 커밋 | 6559a51 (섹션 2 음성 재생성, 오탐 시 멈춘 지점부터 재개, 프롬프트 수정) |
| 에이전트 | `agent_1701m9860en3e8daygyj4sfnwc0c`, 도구 `search_materials` = `tool_4401m98a0wx8fhwsvyzpyrpp1e2k` |
| 음성 | `app/audio/s1~3.mp3/.json`, voice `cjVigY5qzO86Huf0OWal`, `eleven_flash_v2_5` |
| 키 | `~/.config/elevenlabs/api_key` (권한 600, 저장소 밖) |

## 작업 그래프

```
T1 음성·정렬 ✅ ─┐
T2 잡음·끼어들기 ◐ ─┼─→ T4 문턱값 조정 ─→ T7 실험 4(실제 검색) ─→ T8 정리
T3 검색 흐름(스텁) ⏳ ┘                    ↑
T5 로컬 릴레이 ─→ T6 Claude Code 검색·표시 ┘   (T5는 T3과 병렬 가능, PC 접근 필요)
```

크리티컬 패스: T3 → T4 → T7. 사용자 테스트(원격)가 병목이다.

### T1. 음성 생성과 정렬 ✅

- TTS 권한, 글자별 시간 정보, 섹션 전환 확인 완료.
- 실험 2에서 섹션 2에 깨진 음성(12.2~15.7초)이 발견돼 재생성했다. 이제 `make_audio.py`가 문장 중간의 긴 공백을 감지하면 다시 생성한다.
- 남은 확인: 에이전트 답변 목소리와 낭독 목소리가 같게 들리는지 사용자에게 물어볼 것.

### T2. 잡음과 끼어들기 ◐ (1회 완료, 재확인 필요)

- 확인됨:
  - 질문하면 멈추고 답한 뒤 끊긴 문장부터 재개한다.
  - 56초 침묵 동안 에이전트가 다시 말을 걸지 않았다.
  - 되울림이 받아 적힌 경우가 없었다.
- 미해결:
  - 받아 적힌 말 없이 같은 문장에서 세 번 **오탐**이 났다. 원인 후보는 두 가지다.
    - 무시 단어("어", "음")가 받아쓰기에서 걸러졌다.
    - 스피커 소리가 마이크로 들어갔다.
  - 오탐 뒤 재개 위치는 고쳤지만 오탐 자체는 그대로다.
  - 에이전트가 발표 위치 정보를 자기 도구 호출로 착각해 언급했다. 프롬프트를 고쳤으나 검증이 필요하다.
- 수락 기준: 1분 이상 재생하는 동안 침묵, 기침, 잡담에 오탐이 2회 이하이고, 에이전트가 발표 위치 정보를 언급하지 않는다.

### T3. 자료 검색 흐름(스텁) ⏳ 다음 할 일

- 사용자 테스트 시나리오:
  - 섹션이 바뀌기 직전에 "공식 코드는 어디서 볼 수 있어요?"라고 묻는다.
  - 답변 직후 "그 코드에 WebShop 실험도 있어요?"라고 이어서 묻는다.
- 수락 기준:
  - 에이전트가 "찾아보겠습니다"를 말한 뒤 `search_materials`를 호출한다.
  - 자료 카드가 뜨고, 답변이 발췌문을 근거로 하며 출처를 밝힌다.
  - 검색 중에는 재개하지 않는다.
  - 이어지는 질문에 답한 뒤 한 번만 재개하고, 섹션 경계에서 엉뚱한 섹션으로 넘어가지 않는다.
- 담당 파일: `app/index.html` (`CANNED`, `runSearch`, `showMaterials`)

### T4. 문턱값 조정

- 선행: T2, T3
- `app/index.html`의 `VOICE_ON 0.6`, `VOICE_RUN 3`, `CONFIRM_MS 4000`, `QUIET_MS 3000`, 그리고 `make_agent.py`의 `interruption_ignore_terms`를 실험 기록을 보고 조정한다.
- 오탐 원인을 구분하려면 페이지 로그에 VAD 점수와 오탐 시각을 남기고, 사용자에게 로그 패널 캡처를 요청한다.

### T5. 로컬 릴레이 (2단계)

- 선행: 사용자가 PC 원격 접근을 확인해야 한다(미확인).
- `127.0.0.1` HTTP 서버 하나: `POST /search {query}`를 받아 `[{title, url, excerpt}]`를 돌려준다.
- https 페이지에서 호출할 수 있도록 CORS와 `Access-Control-Allow-Private-Network: true` 응답 헤더를 단다. Chrome에서 실제로 호출되는지 먼저 확인한다(ADR 0002).
- 페이지의 `runSearch`가 릴레이를 먼저 부르고, 실패하면 고정 자료로 대신한다.
- 공개 터널로 외부에 노출하지 않는다.

### T6. Claude Code 검색과 화면 표시

- 선행: T5
- 릴레이가 Claude Code를 헤드리스로 실행해 웹을 검색하고, 출처와 발췌문을 JSON으로 받는다. 응답은 90초 안에 와야 한다(도구 제한).
- 가장 관련 있는 자료를 wcu 또는 Aside로 별도 브라우저 창에 띄운다.
- 수락 기준: 질문부터 답변 시작까지 걸리는 시간을 재고, 답변이 실제 검색 결과의 발췌문만 근거로 한다.

### T7. 실험 4: PC에서 실제 검색

- 선행: T4, T6
- T3 시나리오를 실제 검색으로 다시 돌린다.

### T8. 정리

- 채팅에 노출된 ElevenLabs 키를 폐기한다.
- 저장소를 비공개로 돌리거나 에이전트 인증을 켠다(ADR 0003).
- 지식 베이스에 남은 중복 "ReAct paper" 문서 2개는 사용자 동의를 받은 뒤 지운다.

## 하지 않는 것

- 여러 논문, 여러 기기, 슬라이드 생성.
- 청중 질문을 유도하는 진행 멘트.
- 공개 터널(cloudflared, localhost.run)은 사용자가 직접 열지 않는 한 쓰지 않는다.

## 작업 방법

```bash
cd ~/paper-presenter
node --test app/resume.test.mjs                     # 문장 분할, 시간, 되울림 판정 테스트
cd spike
uv run -q make_agent.py ../paper/react.pdf          # 에이전트 설정 반영(agent.json이 있으면 PATCH)
uv run -q make_audio.py 2                           # 섹션 2 음성만 재생성(인자 없으면 전체)
```

- 대본: `spike/scripts.md`(`## ` 제목마다 한 섹션). 대본을 고치면 해당 섹션 음성을 다시 만든다.
- 실험 기록 분석:
  - `GET /v1/convai/conversations?agent_id=<id>&page_size=5`로 대화 목록을 가져온다.
  - `GET /v1/convai/conversations/<conversation_id>`의 `transcript`에서 `contextual_update` 항목을 빼고 사용자 발언, 에이전트 발언, 도구 호출을 시간순으로 본다.
  - `contextual_update`는 순서만 의미가 있고 시각은 0으로 찍힌다.
- 음성 결함 확인: 받아쓰기 `POST /v1/speech-to-text`(`model_id=scribe_v1`, `language_code=ko`) 결과에 `audio_event`가 있는지 본다.
- 커밋 메시지는 `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`로 끝낸다.

## 실험 기록

| 날짜 | 실험 | 결과 |
|---|---|---|
| 12-07 | 1·2 (conv `…s8pchh`, 213초, 650 크레딧) | 질의응답과 재개 성공. 침묵 중 다시 말 걸기 없음. 섹션 2 음성 결함, 같은 문장 오탐 3회, 발표 위치 정보 언급 → 6559a51에서 수정 |
