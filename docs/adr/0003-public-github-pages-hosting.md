# 발표 페이지는 공개 GitHub Pages에 둔다

페이지는 공개 저장소의 GitHub Pages(https://hjlim4u.github.io/paper-presenter/app/)에서 제공한다. 사용자는 원격 환경에서 노트북 마이크로 테스트하는데, 마이크와 WebSocket에는 https가 필요하다. claude.ai 아티팩트 샌드박스는 마이크, WebSocket, WebRTC를 막고, 회사망은 cloudflared 터널을 막는다.

## Consequences

- 저장소가 공개이고 에이전트 인증이 꺼져 있다. 페이지 주소를 아는 사람은 누구나 크레딧을 쓸 수 있다. 테스트가 끝나면 저장소를 비공개로 돌리거나 에이전트 인증(signed URL)을 켠다.
- API 키는 저장소에 두지 않는다. 키는 `~/.config/elevenlabs/api_key`(권한 600)에만 있다. 논문 PDF와 `spike/agent.json`은 gitignore 대상이다.
- 낭독 음성 파일은 공개된다.
