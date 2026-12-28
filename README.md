# agent-hq

Claude Code와 Codex에게 일을 나눠 맡길 때 쓰는 폴더 구조와 명령, 지시서 본보기를 모았다. 이 구조가 정말 도움이 되는지 523번 재 본 숫자도 같이 둔다.

프로젝트가 마흔 개를 넘고 대화가 수천 개로 늘자 에이전트가 같은 안내문을 매번 다시 읽었다. 긴 대화는 한 번 움직일 때마다 30만 토큰을 읽었다. 그래서 프로젝트마다 번호 붙은 방을 만들고, 방마다 45줄 안쪽의 현황 쪽지를 두었다. 사람은 총괄 대화 둘에게만 말하고, 일은 방에서 새 대화로 연다.

## 결과

같은 문제 18개를 모델마다 두 번씩 풀었다. 화살표 왼쪽이 바꾸기 전, 오른쪽이 바꾼 뒤다.

| 모델 | 다 맞힌 횟수(36번) | 평균 입력 토큰 | 평균 시간 | 한 번 값 |
|---|---|---|---|---|
| 소넷 5.6 medium | 35 → 35 | 229K → 127K | 15.3초 → 10.7초 | $0.21 → $0.14 |
| 오푸스 5.6 medium | 34 → 36 | 213K → 117K | 22.0초 → 8.4초 | $0.49 → $0.28 |
| Codex gpt-6.3-astra medium | 24 → 32 | 128K → 62K | 23.9초 → 12.8초 | |

바꾼 뒤의 소넷은 바꾸기 전의 오푸스와 비슷하게 맞혔고, 한 번 값은 3분의 1이 안 됐다.

가장 많이 아낀 것은 긴 대화를 끊고 새로 여는 일이었다. 방에서 연 새 대화는 옛 대화를 잇는 것보다 소넷에서 57%, Codex에서 85% 적게 읽었다.

![물음 하나에 읽은 평균 토큰. 소넷은 옛 대화 493K, 방에서 새 대화 211K. Codex는 614K와 93K.](docs/img/continue.svg)

하루 동안 한 사람의 작업 폴더에서 잰 값이다. 방법, 나머지 시험, 한계는 [시험 보고서](docs/report.md)에 있다.

## 구조

```
~/projects/
├── 00-hq/                    총괄실
│   ├── MAP.md                방 목록 한 장. hq가 만든다
│   ├── rooms.tsv             방 번호, 이름, 시작 폴더, 담당
│   ├── AGENTS.md             총괄이 일하는 순서
│   ├── roles.md              총괄 둘이 나눈 일
│   ├── questions.md          사람이 정할 것
│   └── improve-log.md        나온 문제와 고친 방법
├── 10-writing/
├── 50-products/
│   ├── AGENTS.md             묶음에서 연 대화가 읽는 안내
│   └── 51-shop-app/
│       ├── shop-app/         진짜 저장소
│       ├── outputs/          이 방에서 만든 것
│       ├── STATUS.md         현황 쪽지. 45줄, 3,000바이트 안
│       ├── AGENTS.md         이 방에서 일을 시작하는 법
│       └── CLAUDE.md  →      AGENTS.md
├── 80-misc/                  방 없이 쓰는 것
└── 90-archive/               쉬는 프로젝트
```

처음에는 방에 바로가기만 두고 진짜 프로젝트는 맨 위에 남겼다. 토큰은 줄었지만 파인더로 보면 여전히 어질러져 있어서, 이튿날 폴더 179개를 방 안으로 옮겼다. 서버와 예약 작업을 끄지 않고 옮긴 방법은 [docs/migration.md](docs/migration.md)에 있다.

## 써 보기

`hq`는 Python 3.9부터, Codex 앱 도구(`tools/codex_*.py`)는 3.11부터 된다. 따로 설치할 라이브러리는 없다. macOS에서 확인했다.

```bash
git clone https://github.com/ganggyunggyu1/agent-hq
export HQ_BASE=~/projects
mkdir -p "$HQ_BASE/00-hq"
cp agent-hq/templates/rooms.tsv agent-hq/templates/overseer/AGENTS.md "$HQ_BASE/00-hq/"
ln -s "$PWD/agent-hq/tools/hq" ~/.local/bin/hq
```

`HQ_BASE`를 정하지 않으면 `~/Programing`을 본다. 새 터미널에서도 쓰려면 `export` 줄을 셸 설정 파일에 넣는다.

`rooms.tsv`의 보기 줄을 자기 프로젝트로 바꾸고 방을 만든다.

```bash
hq 만들기
hq
```

## 담긴 것

| 자리 | 내용 |
|---|---|
| [docs/usage.md](docs/usage.md) | 사람이 말하는 법, `hq` 명령, 새 방, 대화를 끊는 때, 폰에서 보기 |
| [docs/report.md](docs/report.md) | 시험 일곱 가지의 방법, 표, 한계 |
| [docs/agents.md](docs/agents.md) | 총괄과 작업자, 모델과 강도, 지시서, 개선 반복 |
| [docs/structure.md](docs/structure.md) | 방 번호, 파일, 이름 규칙, 두 도구가 지침을 읽는 규칙 |
| [docs/migration.md](docs/migration.md) | 이미 쓰던 폴더를 끊김 없이 옮긴 순서와 되돌리는 법 |
| [tools/](tools) | `hq`, Codex 앱의 프로젝트와 대화를 맞추는 도구, 되돌리기 도구 |
| [templates/](templates) | 방 목록, 방 안내문, 현황 쪽지, 지시서, 총괄 안내문 |
| [experiments/](experiments) | 시험 숫자 원본과 다시 재는 도구 |
| [log/improve-log.md](log/improve-log.md) | 이 구조를 만들며 막힌 것과 고친 것 |
