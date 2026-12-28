# 구조와 이름

## 번호

| 번호 | 묶음 |
|---|---|
| 01 | 총괄 |
| 10~69 | 묶음마다 열 자리씩. 50번 묶음의 방은 51, 52로 이어진다 |
| 80 | 방 없이 쓰는 폴더 |
| 90 | 쉬는 것 |

번호는 사람이 부르기 쉬우라고 붙였다. 폰에서 "51번 이어서 해"라고 쓰면 통한다. 번호를 붙인다고 토큰이 줄지는 않는다. 이름 하나에 4토큰쯤 오히려 늘어난다. 토큰이 준 것은 방을 나누고 짧은 쪽지를 붙인 덕분이다.

묶음 안에서는 자주 쓰는 방을 앞 번호로 두었다. 순위가 바뀌어도 번호는 안 바꾼다.

## 방 안의 파일

| 파일 | 내용 |
|---|---|
| `STATUS.md` | 한 줄, 지금, 다음 할 일, 기다리는 것, 어디에 있나, 다른 방에서 온 부탁. 45줄과 3,000바이트 안. 지난 일은 지운다 |
| `AGENTS.md` | 이 방에서 일을 시작하는 법. 쪽지와 작업 지침을 한 번에 읽는 명령 |
| `CLAUDE.md` | `AGENTS.md`로 가는 바로가기 |
| `shop-app/` | 진짜 프로젝트. 폴더 이름은 저장소 이름과 같다 |
| `outputs/` | 이 방에서 만든 것 |

묶음 폴더(`50-products/`)에도 `AGENTS.md`가 있다. 묶음에서 연 대화는 제목 앞의 번호로 방을 알고, `hq 51 시작` 한 번으로 방 안내, 쪽지, 프로젝트 지침을 읽는다.

프로젝트를 옮긴 뒤에도 옛 주소는 숨은 바로가기로 남겼다. 도는 서버, 예약 작업, 열린 대화가 그 주소를 쓰고 있었다.

## 이름

- 폴더와 파일은 영어 소문자와 하이픈으로 쓴다. 같은 뜻의 한글 주소보다 토큰이 적고, 자모가 나뉜 파일 이름 때문에 검색이 빗나가는 일이 없다.
- 날짜는 `newyear-261231`처럼 뒤에 붙인다.
- 안내 문서만 대문자로 쓴다(`STATUS.md`, `AGENTS.md`, `MAP.md`).
- 사람이 부르는 이름은 `rooms.tsv`에 한글로 적고 `hq`가 찾아 준다.

## 두 도구가 지침을 읽는 규칙

공식 문서를 읽고 실제로 열어서 확인했다. Claude Code 2.1, Codex CLI 0.177과 데스크톱 앱 0.180 기준이다.

| | Claude Code | Codex |
|---|---|---|
| 시작할 때 | 시작 폴더와 그 위 폴더들의 `CLAUDE.md` | `~/.codex/AGENTS.md`, git 뿌리부터 현재 폴더까지의 `AGENTS.md`. git이 아니면 현재 폴더 것만 |
| 아래 폴더의 지침 | 그 폴더 파일을 읽을 때 붙는다 | 안 붙는다 |
| `AGENTS.md`만 있을 때 | 시작 폴더와 위쪽에 `CLAUDE.md`가 하나도 없으면 읽는다 | 읽는다 |
| 다른 파일 불러오기 | `@파일`이 된다 | 안 된다 |
| 길이 | 짧을수록 잘 지킨다. 자동 기억 목록은 200줄 또는 25KB까지 읽는다 | 프로젝트 지침을 합쳐 32KiB에서 자른다 |

여기서 나온 함정이 셋 있었다.

1. 맨 위 폴더에 `CLAUDE.md`가 있으면 아래 프로젝트의 `AGENTS.md`를 Claude가 안 읽는다. 방마다 `CLAUDE.md → AGENTS.md` 바로가기를 두어 풀었다.
2. 총괄실 폴더를 git 저장소로 만들면 그 아래 방에서 여는 Codex가 총괄 안내문까지 읽는다. 이 저장소를 총괄실 밖에 따로 둔 까닭이다.
3. `find`, `grep -r`, `rg`, `du`는 바로가기 폴더 속을 그냥은 안 본다. 옛 주소로 찾으면 빈 결과가 나오니 새 주소로 찾거나 끝에 `/`를 붙인다.

## 출처

- Claude Code: [기억과 지침](https://code.claude.com/docs/en/memory.md), [설정](https://code.claude.com/docs/en/settings.md), [데스크톱](https://code.claude.com/docs/en/desktop.md), [Remote Control](https://code.claude.com/docs/en/remote-control.md)
- Codex: [AGENTS.md](https://learn.chatgpt.com/docs/agent-configuration/agents-md), [프로젝트](https://learn.chatgpt.com/docs/projects), [설정 값](https://learn.chatgpt.com/docs/config-file/config-reference)
