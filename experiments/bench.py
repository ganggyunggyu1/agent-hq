#!/usr/bin/env python3
"""같은 문제를 자리만 바꿔 풀게 하고 정답, 토큰, 시간을 잰다.

  bench.py questions.json              무엇을 몇 번 돌릴지 보여 준다
  bench.py questions.json --run        돌리고 결과를 my-runs.tsv에 더한다
  bench.py questions.json --run --rep 2  두 번째 바퀴

questions.json
  conditions  자리 이름과 폴더. {room}은 문제의 room으로 바뀐다
  models      claude-…는 claude -p로, 나머지는 codex exec로 푼다
  questions   ask(물음), must(모두 들어 있어야 하는 정규식), not(있으면 틀리는 정규식)

모두 읽기만 하는 문제여야 한다. 답을 채점한 뒤 틀린 답은 사람이 한 번 읽는다. 맞은 답을 채점 낱말이 못 알아보는 일이 잦다.
"""
import argparse
import json
import os
import re
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor

END = '\n파일은 고치지 말고, 앱이나 서버를 켜지 마.'
READ = 'Read,Grep,Glob,' + ','.join(f'Bash({c}:*)' for c in ('ls', 'rg', 'grep', 'cat', 'sed -n', 'head', 'tail', 'hq'))
COLUMNS = 'experiment condition model effort question rep score input_tokens new_input_tokens output_tokens steps seconds usd note'.split()


def claude(folder, ask, model, effort):
    out = subprocess.run(
        ['claude', '-p', ask, '--output-format', 'json', '--model', model, '--effort', effort, '--no-session-persistence',
         '--strict-mcp-config', '--mcp-config', '{"mcpServers":{}}', '--allowedTools', READ,
         '--disallowedTools', 'Edit,Write,NotebookEdit,Agent,WebSearch,WebFetch'],
        cwd=folder, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=300).stdout
    result = json.loads(out)
    if isinstance(result, list):
        result = [x for x in result if x.get('type') == 'result'][-1]
    use = result['usage']
    new = use.get('input_tokens', 0) + use.get('cache_creation_input_tokens', 0)
    return result.get('result') or '', new + use.get('cache_read_input_tokens', 0), new, use.get('output_tokens', 0), result.get('num_turns'), result.get('total_cost_usd')


def codex(folder, ask, model, effort):
    out = subprocess.run(
        ['codex', 'exec', '--json', '--ephemeral', '--skip-git-repo-check', '-s', 'read-only', '-m', model,
         '-c', f'model_reasoning_effort="{effort}"', '-C', folder, ask],
        capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=300).stdout
    answer, total, cached, wrote, steps = '', 0, 0, 0, 0
    for line in out.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        item = event.get('item', {})
        if event.get('type') == 'turn.completed':
            use = event.get('usage', {})
            total += use.get('input_tokens', 0)
            cached += use.get('cached_input_tokens', 0)
            wrote += use.get('output_tokens', 0)
        elif event.get('type') == 'item.completed' and item.get('type') == 'agent_message':
            answer = item.get('text', '')
        elif event.get('type') == 'item.completed' and item.get('type') == 'command_execution':
            steps += 1
    return answer, total, total - cached, wrote, steps, None


def right(answer, question):
    return all(re.search(x, answer) for x in question['must']) and not (question.get('not') and re.search(question['not'], answer))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('questions')
    parser.add_argument('--run', action='store_true')
    parser.add_argument('--rep', type=int, default=1)
    parser.add_argument('--together', type=int, default=4)
    args = parser.parse_args()
    with open(args.questions, encoding='utf-8') as file:
        plan = json.load(file)
    jobs = [(c, d, m, q) for q in plan['questions'] for c, d in plan['conditions'].items() for m in plan['models']]
    print(f"문제 {len(plan['questions'])}개 × 자리 {len(plan['conditions'])}곳 × 모델 {len(plan['models'])}개 = {len(jobs)}번")
    if not args.run:
        return

    def go(job):
        condition, folder, model, question = job
        folder = os.path.expandvars(os.path.expanduser(folder.replace('{room}', question.get('room', ''))))
        began = time.time()
        answer, total, new, wrote, steps, usd = (claude if model.startswith('claude') else codex)(folder, question['ask'] + END, model, plan['effort'])
        score = int(right(answer, question))
        row = [plan['name'], condition, model, plan['effort'], question['id'], args.rep, score, total, new, wrote, steps, f'{time.time() - began:.1f}', f'{usd:.4f}' if usd else '', '']
        print('맞음' if score else '틀림', condition, model, question['id'], f'{total / 1000:.0f}K', answer[:80].replace('\n', ' '), flush=True)
        return row

    with ThreadPoolExecutor(args.together) as pool:
        rows = list(pool.map(go, jobs))
    fresh = not os.path.exists('my-runs.tsv')
    with open('my-runs.tsv', 'a', encoding='utf-8') as file:
        if fresh:
            file.write('\t'.join(COLUMNS) + '\n')
        for row in rows:
            file.write('\t'.join(map(str, row)) + '\n')


if __name__ == '__main__':
    main()
