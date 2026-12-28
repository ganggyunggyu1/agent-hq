# 시험

| 파일 | 내용 |
|---|---|
| `runs.tsv` | 시험 일곱 가지 523번의 점수, 토큰, 시간, 움직인 횟수. 답 글은 넣지 않았다 |
| `questions.tsv` | 문제 이름과 무엇을 묻는지 |
| `summarize.py` | `runs.tsv`를 표로 만든다. `summarize.py 6 --by q`처럼 시험과 문제를 고른다 |
| `chart.py` | 6번 시험을 `docs/img/continue.svg`로 그린다 |
| `bench.py` | 자기 문제로 같은 시험을 돌린다 |
| `questions.example.json` | `bench.py`에 넣는 문제 보기 |

## 직접 재기

1. 자주 묻는 것 열 개쯤을 고른다. 답이 하나로 정해지는 것이 좋다. 파일 자리, 명령, 날짜, 최근에 바뀐 결정이 잘 맞는다.
2. `questions.example.json`을 복사해 폴더와 문제를 바꾼다.
3. `bench.py my-questions.json`으로 몇 번 돌지 보고 `--run`을 붙인다. 한 번에 3만에서 25만 토큰이 든다.
4. 틀렸다고 나온 답을 읽는다. 맞은 답을 채점 낱말이 못 알아본 경우면 정규식을 넓힌다.
5. 구조를 바꾼 뒤에는 새 문제를 따로 내서 한 번 더 잰다. 쪽지에 답을 미리 적어 둔 문제로만 재면 좋게 나온다.

토큰은 `claude -p --output-format json`의 `usage`와 `codex exec --json`의 `turn.completed`에서 읽는다. `claude -p --resume`이 돌려주는 `total_cost_usd`는 옛 대화의 값까지 더한 것이라 6번 시험에는 값을 적지 않았다.
