#!/usr/bin/env python3
"""방마다 Codex 앱에 첫 대화를 연다. 대화는 묶음 프로젝트(10 글, 50 서비스 …)에 들어간다.

  codex_rooms.py              무엇을 만들지 보여 준다
  codex_rooms.py --run        없는 것만 만든다
  codex_rooms.py --run 42 51  그 방만

폰의 Codex 앱은 대화가 보는 폴더 이름으로 목록을 묶고, 방은 대화 이름 앞의 번호로 안다. 번호가 붙은 대화가 하나도 없는
방마다 새 대화를 열고 현황 쪽지를 짧게 옮겨 적게 한다. 대화는 뒤 번호부터 열어 최근 순 목록이 번호순이 되게 한다.
"""
import argparse
import os
import re
import time
import uuid

from cx import CX
from rooms import groups, rooms

FIRST = '''이 대화는 {number} {name} 방의 새 대화입니다. `hq {number}`로 현황 쪽지를 읽고 폰에서 한눈에 볼 수 있게 아래만 적어 주세요. 이번에는 읽기만 하면 됩니다.
**지금** 두 줄 안쪽
**다음 할 일** 세 개 안쪽
**여쭐 것** 사용자가 정할 것이 있을 때만 한두 줄
파일 주소와 대화 번호는 빼 주세요.'''


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('numbers', nargs='*')
    parser.add_argument('--run', action='store_true')
    parser.add_argument('--model', default='gpt-6.3-astra')
    parser.add_argument('--effort', default='medium')
    parser.add_argument('--together', type=int, default=4, help='한꺼번에 여는 대화 수')
    args = parser.parse_args()
    client = CX()
    projects = {}
    for project in client.pages('project/list', {'limit': 100}):
        for root in project.get('roots', []):
            projects[os.path.realpath(root['path'])] = project['id']
    lived = {found[1] for t in client.pages('thread/list', {'limit': 100, 'sortKey': 'recency_at'}) if (found := re.match(r'(\d\d) ', t.get('name') or ''))}
    tops = {g['number'][0]: g for g in groups()}
    wanted = [r for r in rooms() if r['number'][0] in tops and (not args.numbers or r['number'] in args.numbers)]
    no_project = [g for n, g in tops.items() if os.path.realpath(g['folder']) not in projects and any(r['number'][0] == n for r in wanted)]
    no_chat = [r for r in wanted if r['number'] not in lived]
    print(f"방 {len(wanted)}개, 만들 프로젝트 {[g['name'] for g in no_project]}, 열 대화 {[r['number'] for r in no_chat]}")
    if not args.run:
        client.close()
        return
    for group in no_project:
        reply = client.ask('project/create', {
            'idempotencyKey': str(uuid.uuid4()), 'name': group['name'], 'roots': [{'path': group['folder']}]})
        if 'ERROR' in reply:
            raise SystemExit(f"{group['name']} 프로젝트를 못 만들었다: {reply['ERROR']}")
        projects[os.path.realpath(group['folder'])] = (reply.get('project') or reply)['id']
        print('프로젝트', group['name'])
    left, live, said = sorted(no_chat, key=lambda r: r['number'], reverse=True), {}, {}
    while left or live:
        while left and len(live) < args.together:
            room = left.pop(0)
            top = tops[room['number'][0]]['folder']
            reply = client.ask('thread/start', {
                'cwd': top, 'projectId': projects[os.path.realpath(top)], 'model': args.model,
                'config': {'model_reasoning_effort': args.effort}, 'threadSource': 'user'}, 60)
            if 'ERROR' in reply:
                print('못 열었다', room['number'], reply['ERROR'])
                continue
            thread = reply['thread']['id']
            client.ask('thread/name/set', {'threadId': thread, 'name': f"{room['number']} {room['name']} · 방 대화"})
            client.ask('turn/start', {'threadId': thread, 'input': [{'type': 'text', 'text': FIRST.format(**room)}]})
            live[thread] = (room, time.time())
        time.sleep(.7)
        client.ask('thread/loaded/list', {})
        events, client.events = client.events, []
        for event in events:
            params = event.get('params') or {}
            thread = params.get('threadId')
            if event.get('method') == 'item/completed' and (params.get('item') or {}).get('type') == 'agentMessage':
                said[thread] = params['item'].get('text', '')
            if event.get('method') == 'turn/completed' and thread in live:
                room, began = live.pop(thread)
                print(room['number'], room['name'], f'{time.time() - began:.0f}초', thread, said.get(thread, '')[:60].replace('\n', ' '))
                client.ask('thread/unsubscribe', {'threadId': thread})
        for thread in [t for t, (_, began) in live.items() if time.time() - began > 300]:
            print('오래 걸려서 넘어감', live.pop(thread)[0]['number'], thread)
    time.sleep(1)
    client.close()


if __name__ == '__main__':
    main()
