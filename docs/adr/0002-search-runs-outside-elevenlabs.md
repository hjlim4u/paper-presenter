# 자료 검색은 ElevenLabs 밖에서, 기다리는 클라이언트 도구로 한다

답변 에이전트는 `search_materials` 클라이언트 도구(응답 대기, 제한 90초, 호출 전 "찾아보겠습니다" 발화)로 자료 검색을 요청한다. 페이지가 이 요청을 받아 자료 카드를 띄우고, 발췌문과 출처를 돌려준다. 실제 검색은 2단계에서 PC의 로컬 릴레이를 거쳐 Claude Code(오케스트레이터)가 맡는다. 그 전까지는 페이지가 미리 넣어 둔 시험용 ReAct 자료로 대신 답한다. 검색과 화면 제어는 Claude Code와 wcu/Aside가 더 잘하고, 공개 엔드포인트도 필요 없기 때문이다.

## Considered Options

- **ElevenLabs 서버 도구(webhook)나 custom_llm**: 외부에서 접근할 수 있는 HTTPS 엔드포인트가 필요하다. 회사망이 cloudflared 터널(포트 7844)을 막고, 공개 터널은 사용자가 직접 열어야 한다.
- **Claude Code가 모든 대화를 진행**: 청중 질문마다 응답이 수십 초씩 늦어진다.

## Consequences

- https 페이지(GitHub Pages)가 `http://127.0.0.1` 릴레이를 호출해야 한다. Chrome의 CORS와 Private Network Access 허용은 아직 검증하지 않았다.
- 검색이 진행 중일 때는 재개하지 않는다.
