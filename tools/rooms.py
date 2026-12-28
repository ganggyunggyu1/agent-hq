"""rooms.tsv를 읽는다. hq와 같은 규칙을 쓴다."""
import os

ROOT = os.path.expanduser(os.environ.get('HQ_BASE', '~/Programing'))
HQ = os.path.join(ROOT, '00-hq')
MISC = '80-misc 개인'


def rooms():
    found = []
    with open(os.path.join(HQ, 'rooms.tsv'), encoding='utf-8') as file:
        for line in file:
            if not line.strip() or line.startswith('#'):
                continue
            number, area, slug, name = line.rstrip('\n').split('\t')[:4]
            folder = HQ if slug == '.' else os.path.join(ROOT, area.split(' ')[0], f'{number}-{slug}')
            found.append({'number': number, 'name': name, 'folder': folder})
    return found


def groups():
    """번호 묶음. rooms.tsv에 나온 순서대로이고 방 없이 쓰는 폴더가 마지막이다."""
    areas = []
    with open(os.path.join(HQ, 'rooms.tsv'), encoding='utf-8') as file:
        for line in file:
            if line.strip() and not line.startswith('#') and line.split('\t')[1] and line.split('\t')[1] not in areas:
                areas.append(line.split('\t')[1])
    found = []
    for area in sorted({*areas, MISC}):
        folder, name = area.split(' ', 1)
        found.append({'number': folder[:2], 'name': f'{folder[:2]} {name}', 'folder': os.path.join(ROOT, folder)})
    return found
