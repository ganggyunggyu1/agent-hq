#!/usr/bin/env python3
"""옮긴 기록(moved.tsv)을 거꾸로 따라가 폴더와 바로가기를 되돌린다.

  undo_moves.py moved.tsv                      무엇을 되돌릴지만 보여 준다
  undo_moves.py moved.tsv --run                실제로 되돌린다
  undo_moves.py moved.tsv --run --backup 폴더   고쳐 쓴 글도 백업에서 되돌린다

기록은 '시각, 한 일, 주소, 상대'를 탭으로 나눈 줄이다.
  mv      옛 주소 → 새 주소
  link    바로가기를 만들었다 (상대는 가리키는 곳)
  unlink  바로가기를 지웠다 (상대는 가리키던 곳)
  rewrite 글을 고쳐 썼다 (원본은 백업 폴더에 있다)
  drop, repair  기록만 남긴 줄이라 되돌릴 것이 없다

옮긴 뒤에 누가 손댄 자리는 건너뛰고 까닭을 적는다. 이미 있는 파일을 덮어쓰지 않는다.
"""
import argparse
import os
import re
import shutil
import unicodedata


class Disk:
    """run이 아니면 디스크를 건드리지 않고, 바꿨다고 치고 다음 단계를 살핀다."""

    def __init__(self, run):
        self.run, self.steps = run, []

    def find(self, path):
        """지금까지 바꿨다고 친 것을 거꾸로 풀어 (실제 주소, 바로가기 내용)을 찾는다. 없으면 None."""
        for what, a, b in reversed(self.steps):
            if what == 'move':
                if path == b or path.startswith(b + '/'):
                    path = a + path[len(b):]
                elif path == a or path.startswith(a + '/'):
                    return None
            elif path == a:
                return (None, b) if what == 'link' else None
        return (path, os.readlink(path) if os.path.islink(path) else None) if os.path.lexists(path) else None

    def move(self, a, b):
        if self.run:
            os.makedirs(os.path.dirname(b), exist_ok=True)
            os.rename(a, b)
        else:
            self.steps.append(('move', a, b))

    def unlink(self, path):
        os.unlink(path) if self.run else self.steps.append(('unlink', path, None))

    def link(self, path, target):
        if self.run:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            os.symlink(target, path)
        else:
            self.steps.append(('link', path, target))


def backup_name(path):
    """백업 파일 이름은 주소에서 영문과 숫자가 아닌 글자를 -로 바꾼 것이다."""
    return re.sub(r'[^A-Za-z0-9]', '-', unicodedata.normalize('NFC', path.rstrip('/'))) + '.txt'


def undo(row, disk, backup):
    what, path, other = row[1], row[2].rstrip('/'), row[3]
    now = disk.find(path)
    if what == 'mv':
        other = other.rstrip('/')
        if not disk.find(other):
            return '건너뜀: 옮긴 자리에 없다'
        if now and path.lower() != other.lower():
            return '건너뜀: 원래 자리에 다른 것이 있다'
        disk.move(other, path)
        return '되돌림'
    if what == 'link':
        if not now or now[1] != other:
            return '건너뜀: 그 바로가기가 아니다'
        disk.unlink(path)
        return '되돌림'
    if what == 'unlink':
        if now:
            return '건너뜀: 이미 있다'
        disk.link(path, other)
        return '되돌림'
    if what == 'rewrite':
        kept = os.path.join(backup, backup_name(path)) if backup else ''
        if not kept or not os.path.exists(kept):
            return '건너뜀: 백업을 찾지 못했다'
        if not now or not now[0]:
            return '건너뜀: 글이 없다'
        with open(now[0], encoding='utf-8') as file:
            size = len(unicodedata.normalize('NFC', file.read()).encode())
        if size != int(other.split('→')[1]):
            return '건너뜀: 그 뒤에 글이 달라졌다'
        if disk.run:
            shutil.copy2(kept, path)
        return '되돌림'
    return '기록만'


def main():
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument('record')
    ask.add_argument('--run', action='store_true')
    ask.add_argument('--backup')
    args = ask.parse_args()
    with open(args.record, encoding='utf-8') as file:
        rows = [line.rstrip('\n').split('\t') for line in file if line.count('\t') == 3]
    disk, count = Disk(args.run), {}
    for row in reversed(rows):
        result = undo(row, disk, args.backup)
        count[result] = count.get(result, 0) + 1
        if not args.run or result.startswith('건너뜀'):
            print(f'{row[1]:8}{result}\t{row[2]}')
    print('실제로 되돌림:' if args.run else '미리 보기:', ', '.join(f'{k} {v}' for k, v in sorted(count.items())))


if __name__ == '__main__':
    main()
