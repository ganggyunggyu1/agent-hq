"""rooms.tsv를 읽는다. hq와 같은 규칙을 쓴다."""
import os

ROOT = os.path.expanduser(os.environ.get('HQ_BASE', '~/Programing'))
HQ = os.path.join(ROOT, '00-hq')


def rooms():
    found = []
    with open(os.path.join(HQ, 'rooms.tsv'), encoding='utf-8') as file:
        for line in file:
            if not line.strip() or line.startswith('#'):
                continue
            number, area, slug, name = line.rstrip('\n').split('\t')[:4]
            folder = HQ if slug == '.' else os.path.join(HQ, area.split(' ')[0], f'{number}-{slug}')
            found.append({'number': number, 'name': name, 'folder': folder})
    return found
