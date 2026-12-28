#!/usr/bin/env python3
"""이름 앞에 방 번호가 붙은 Codex 대화가 그 묶음 폴더(10-writing, 50-products …)를 보게 한다.

  codex_cwd.py                      무엇을 바꿀지 보여 준다
  codex_cwd.py --run                바꾸고, 바꾸기 전 폴더를 codex-cwd-<시각>.tsv에 남긴다
  codex_cwd.py --rooms --run        묶음 대신 방 폴더를 보게 한다
  codex_cwd.py --undo 기록.tsv      기록을 거꾸로 따라가 되돌린다
  codex_cwd.py --check              없는 폴더를 보는 대화를 찾는다

이름, 모델, 강도, 고정, 순서는 그대로다. 앱이 열어 둔 대화와 예약이 붙은 대화는 건너뛴다.
주소는 진짜 폴더로 적는다. 바로가기를 적으면 나중에 앱이 대화 파일을 다시 훑을 때 바로가기 주소로 되돌린다.
"""
import argparse
import glob
import os
import re
import subprocess
import time
import tomllib

from cx import CX
from rooms import groups, rooms


def scheduled():
    found = set()
    for path in glob.glob(os.path.expanduser('~/.codex/automations/*/automation.toml')):
        with open(path, 'rb') as file:
            job = tomllib.load(file)
        if job.get('status') == 'ACTIVE' and job.get('target_thread_id'):
            found.add(job['target_thread_id'])
    return found


def opened():
    """앱이 열어 둔 대화. 다른 프로세스가 바꾸려 하면 거절된다."""
    found = set()
    for pid in subprocess.run(['pgrep', '-f', 'app-server --analytics'], capture_output=True, text=True).stdout.split():
        files = subprocess.run(['lsof', '-p', pid], capture_output=True, text=True).stdout
        found |= set(re.findall(r'rollout-[\dT-]{19}-([0-9a-f-]{36})\.jsonl', files))
    return found


def move(client, thread, folder):
    reply = client.ask('thread/resume', {'threadId': thread, 'excludeTurns': True}, 60)
    if 'ERROR' not in reply:
        reply = client.ask('thread/settings/update', {'threadId': thread, 'cwd': folder}, 40)
        client.ask('thread/unsubscribe', {'threadId': thread})
    return reply.get('ERROR')


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--run', action='store_true')
    parser.add_argument('--rooms', action='store_true')
    parser.add_argument('--undo')
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    client = CX()
    if args.check:
        seen = {}
        for key in ('recency_at', 'created_at', 'updated_at'):
            for thread in client.pages('thread/list', {'limit': 100, 'sortKey': key}):
                seen.setdefault(thread['id'], set()).add(thread.get('cwd'))
        gone = {t: c for t, c in seen.items() if any(x and not os.path.isdir(x) for x in c)}
        print(f'대화 {len(seen)}개, 없는 폴더를 보는 것 {len(gone)}개')
        for thread, folders in gone.items():
            print(' ', thread, *folders)
    elif args.undo:
        with open(args.undo, encoding='utf-8') as file:
            for line in reversed(file.read().splitlines()):
                _, thread, before, _, name = line.split('\t')
                error = move(client, thread, before)
                print('못 되돌림' if error else '되돌림', name, error or '')
    else:
        tops = {g['number'][0]: g['folder'] for g in groups()}
        homes = {r['number']: os.path.realpath(r['folder'] if args.rooms else tops.get(r['number'][0], r['folder'])) for r in rooms()}
        skip, jobs, held = scheduled() | opened(), [], 0
        for thread in client.pages('thread/list', {'limit': 100, 'sortKey': 'recency_at'}):
            number = re.match(r'(\d\d) ', thread.get('name') or '')
            home = homes.get(number[1]) if number else None
            if not home or thread.get('cwd') == home:
                continue
            if thread['id'] in skip:
                held += 1
            else:
                jobs.append((thread['id'], thread.get('cwd') or '', home, thread['name'].replace('\n', ' ')[:60]))
        print(f'바꿀 대화 {len(jobs)}개, 열려 있거나 예약이 붙어 둔 것 {held}개')
        for thread, before, home, name in jobs:
            if not args.run:
                print(' ', name, '|', before, '→', home)
                continue
            error = move(client, thread, home)
            if error:
                print('못 바꿈', name, error)
                continue
            with open(f"codex-cwd-{time.strftime('%y%m%d-%H')}.tsv", 'a', encoding='utf-8') as file:
                file.write('\t'.join((time.strftime('%F %T'), thread, before, home, name)) + '\n')
    time.sleep(1)
    client.close()


if __name__ == '__main__':
    main()
