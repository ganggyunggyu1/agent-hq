#!/usr/bin/env python3
"""runs.tsv를 읽어 시험마다 견준 표를 만든다.

  summarize.py             모든 시험
  summarize.py 6           6번 시험만
  summarize.py 6 --by q    문제마다 나눠 본다
"""
import collections
import csv
import os
import statistics as st
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
NAMES = {'claude-sonnet-5-6': '소넷 5.6', 'claude-opus-5-6': '오푸스 5.6', 'gpt-6.3-astra': 'Codex astra'}


def number(text):
    return float(text) if text else 0.0


def table(rows, keys):
    groups = collections.OrderedDict()
    for row in rows:
        groups.setdefault(tuple(row[k] for k in keys), []).append(row)
    print('| ' + ' | '.join([*keys, '번', '만점', '평균 토큰', '가운데', '초', '움직임', '값']) + ' |')
    print('|' + '---|' * (len(keys) + 7))
    for key, group in groups.items():
        tokens = [number(r['input_tokens']) / 1000 for r in group]
        cells = [NAMES.get(k, k) for k in key]
        cells += [str(len(group)), str(sum(number(r['score']) == 1 for r in group))]
        cells += [f'{st.mean(tokens):.0f}K', f'{st.median(tokens):.0f}K']
        cells += [f"{st.mean(number(r[k]) for r in group):.1f}" for k in ('seconds', 'steps')]
        paid = [number(r['usd']) for r in group if r['usd']]
        cells.append(f'${st.mean(paid):.2f}' if paid else '-')
        print('| ' + ' | '.join(cells) + ' |')


def main(args):
    keys = ['model', 'condition']
    if '--by' in args:
        at = args.index('--by')
        keys.append({'q': 'question'}.get(args[at + 1], args[at + 1]))
        del args[at:at + 2]
    with open(os.path.join(HERE, 'runs.tsv'), encoding='utf-8') as file:
        rows = list(csv.DictReader(file, delimiter='\t'))
    for name in sorted({r['experiment'] for r in rows}):
        if args and not any(name.startswith(a) for a in args):
            continue
        print(f'\n## {name}\n')
        table([r for r in rows if r['experiment'] == name], keys)


if __name__ == '__main__':
    main(sys.argv[1:])
