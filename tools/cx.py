"""Codex app-server에 한 줄씩 묻고 답을 받는 작은 손님.

  from cx import CX
  c = CX()
  print(c.ask('thread/list', {'limit': 5, 'sortKey': 'recency_at'}))
  c.close()

답이 오류면 {'ERROR': ...}를 돌려준다. 묻지 않은 알림은 c.events에 쌓인다.
"""
import json
import queue
import subprocess
import threading
import time


class CX:
    def __init__(self):
        self.process = subprocess.Popen(
            ['codex', 'app-server'], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, text=True, bufsize=1)
        self.inbox, self.events, self.count = queue.Queue(), [], 0
        threading.Thread(target=self._read, daemon=True).start()
        self.ask('initialize', {
            'clientInfo': {'name': 'agent_hq', 'title': 'agent-hq', 'version': '1.0'},
            'capabilities': {'experimentalApi': True}})
        self._send({'method': 'initialized', 'params': {}})

    def _read(self):
        for line in self.process.stdout:
            try:
                self.inbox.put(json.loads(line))
            except ValueError:
                pass

    def _send(self, message):
        self.process.stdin.write(json.dumps(message) + '\n')
        self.process.stdin.flush()

    def ask(self, method, params, wait=30):
        self.count += 1
        number, end = self.count, time.time() + wait
        self._send({'id': number, 'method': method, 'params': params})
        while time.time() < end:
            try:
                reply = self.inbox.get(timeout=1)
            except queue.Empty:
                continue
            if reply.get('id') == number and 'method' not in reply:
                return reply['result'] if 'result' in reply else {'ERROR': reply.get('error')}
            self.events.append(reply)
        return {'ERROR': f'시간 초과 {method}'}

    def pages(self, method, params):
        """목록을 끝까지 읽는다."""
        found, cursor = [], None
        while True:
            reply = self.ask(method, {**params, **({'cursor': cursor} if cursor else {})}, 60)
            if 'ERROR' in reply:
                raise RuntimeError(f"{method}: {reply['ERROR']}")
            found += reply.get('data', [])
            cursor = reply.get('nextCursor')
            if not cursor:
                return found

    def close(self):
        try:
            self.process.stdin.close()
            self.process.wait(5)
        except Exception:
            self.process.terminate()
