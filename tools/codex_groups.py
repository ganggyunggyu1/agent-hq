#!/usr/bin/env python3
"""Codex 앱의 목록을 번호 묶음(10 글, 50 서비스 …)만 남는 모양으로 맞춘다.

  codex_groups.py                    무엇을 바꿀지 보여 준다
  codex_groups.py --run              묶음마다 프로젝트 하나를 만들고 대화를 옮긴다
  codex_groups.py --undo 기록.json   기록을 따라 소속과 폴더를 되돌린다

대화는 이름 앞의 방 번호, 지금 프로젝트 이름의 번호, 보고 있는 폴더 순서로 묶음을 찾는다.
어느 것으로도 못 찾은 대화는 --map 파일에 `대화 번호<탭>묶음 번호`로 적어 준다. 나머지는 그대로 둔다.
폰의 Codex 앱은 대화가 보는 폴더의 마지막 이름으로 목록을 묶는다. 그래서 번호가 붙은 대화는 묶음 폴더를 보게 한다.
폴더로만 묶음을 찾은 대화와 작업 폴더 밖을 보던 대화는 폴더를 그대로 둔다.
번호가 이름에 있는 방 프로젝트는 대화가 모두 옮겨 간 뒤에만 지운다. 사람이 만든 프로젝트는 그대로 두고 아래로 내린다.
"""
import argparse
import json
import os
import re
import time
import uuid

from codex_cwd import move, opened, scheduled
from cx import CX
from rooms import ROOT, groups


def number(text):
    found = re.match(r'(\d)\d ', text or '')
    return found[1] + '0' if found else None


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--run', action='store_true')
    parser.add_argument('--undo')
    parser.add_argument('--map')
    args = parser.parse_args()
    client = CX()
    if args.undo:
        undo(client, args.undo)
        client.close()
        return
    homes = {g['number']: g for g in groups()}
    chosen = {}
    if args.map:
        with open(args.map, encoding='utf-8') as file:
            chosen = dict(line.split('\t')[:2] for line in file.read().splitlines() if '\t' in line)
    projects = {p['id']: p for p in client.pages('project/list', {'limit': 100})}
    threads = client.pages('thread/list', {'limit': 100, 'sortKey': 'recency_at'})
    plan, stay = {n: [] for n in homes}, set()
    for thread in threads:
        name, folder = thread.get('name'), os.path.realpath(thread.get('cwd') or '/')
        inside = next((n for n, g in homes.items() if (folder + '/').startswith(os.path.realpath(g['folder']) + '/')), None)
        named = chosen.get(thread['id']) or number(name) or number((projects.get(thread.get('projectId')) or {}).get('name'))
        home = named or inside
        if not named or not (folder + '/').startswith(os.path.realpath(ROOT) + '/'):
            stay.add(thread['id'])
        if home in plan:
            plan[home].append(thread)
    for n, group in homes.items():
        print(group['name'], len(plan[n]), '폴더도 바꿀 것', sum(t['id'] not in stay and t.get('cwd') != group['folder'] for t in plan[n]))
    if not args.run:
        client.close()
        return
    record = {'projects': list(projects.values()), 'threads': [{k: t.get(k) for k in ('id', 'name', 'cwd', 'projectId')} for t in threads]}
    path = os.path.abspath(f"codex-groups-{time.strftime('%y%m%d-%H%M%S')}.json")
    with open(path, 'w', encoding='utf-8') as file:
        json.dump(record, file, ensure_ascii=False)
    print('되돌릴 기록', path)
    made, held = {}, scheduled() | opened()
    for n, group in homes.items():
        reply = client.ask('project/import', {
            'idempotencyKey': str(uuid.uuid4()), 'name': group['name'], 'roots': [{'path': group['folder']}],
            'threads': [t['id'] for t in plan[n]]}, 90)
        if 'ERROR' in reply:
            raise SystemExit(f"{group['name']} 묶음을 못 만들었다: {reply['ERROR']}")
        made[n] = reply['project']['id']
        left = 0
        for thread in plan[n]:
            if thread['id'] in stay or thread.get('cwd') == group['folder']:
                continue
            left += 1 if thread['id'] in held or move(client, thread['id'], group['folder']) else 0
        print('묶음', group['name'], '대화', len(plan[n]), '폴더를 그대로 둔 것', left)
    now = client.pages('thread/list', {'limit': 100, 'sortKey': 'recency_at'})
    busy = {t.get('projectId') for t in now}
    for project in client.pages('project/list', {'limit': 100}):
        if number(project['name']) in homes and project['id'] not in busy and project['id'] not in made.values():
            client.ask('project/delete', {'projectId': project['id']})
    rest = client.pages('project/list', {'limit': 100})
    first = next((p['id'] for p in rest if not re.match(r'\d\d ', p['name'])), None)
    for n in sorted(made):
        client.ask('project/move', {'projectId': made[n], 'beforeProjectId': first})
    print('남은 프로젝트', [p['name'] for p in client.pages('project/list', {'limit': 100})])
    time.sleep(1)
    client.close()


def undo(client, path):
    with open(path, encoding='utf-8') as file:
        record = json.load(file)
    alive = {p['id'] for p in client.pages('project/list', {'limit': 100})}
    held = scheduled() | opened()
    for project in record['projects']:
        threads = [t['id'] for t in record['threads'] if t['projectId'] == project['id']]
        if project['id'] in alive and not threads:
            continue
        reply = client.ask('project/import', {
            'idempotencyKey': str(uuid.uuid4()), 'name': project['name'], 'roots': project['roots'],
            'metadata': project.get('metadata') or {}, 'threads': threads}, 90)
        print(project['name'], '대화', len(threads), reply.get('ERROR') or '되돌림')
    for thread in record['threads']:
        if thread['projectId'] and thread['cwd'] and thread['id'] not in held:
            move(client, thread['id'], thread['cwd'])


if __name__ == '__main__':
    main()
