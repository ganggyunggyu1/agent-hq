#!/usr/bin/env python3
"""runs.tsv의 6번 시험(대화를 이어 쓰는 방법)을 docs/img/continue.svg 그림으로 그린다."""
import csv
import os
import statistics as st

HERE = os.path.dirname(os.path.abspath(__file__))
WAYS = [('old-chat', '옛 대화 그대로'), ('old-chat-moved', '옛 대화를 방 폴더로'), ('compacted-in-room', '줄여서 방에서 잇기'),
        ('new-at-root', '맨 위 폴더에서 새 대화'), ('new-in-room', '방에서 새 대화')]
MODELS = [('claude-sonnet-5-6', '소넷 5.6 medium'), ('gpt-6.3-astra', 'Codex gpt-6.3-astra medium')]
WIDTH, LEFT, RIGHT, BAR, STEP = 760, 190, 70, 18, 32

with open(os.path.join(HERE, 'runs.tsv'), encoding='utf-8') as file:
    rows = [r for r in csv.DictReader(file, delimiter='\t') if r['experiment'] == '6-continue']
mean = {(m, w): st.mean(int(r['input_tokens']) for r in rows if (r['model'], r['condition']) == (m, w)) / 1000 for m, _ in MODELS for w, _ in WAYS}
scale = (WIDTH - LEFT - RIGHT) / max(mean.values())

out, y = [], 34
out.append(f'<text class="title" x="0" y="{y}">물음 하나에 읽은 토큰, 평균</text>')
for model, name in MODELS:
    y += 40
    out.append(f'<text class="name" x="0" y="{y}">{name}</text>')
    y += 14
    top = y
    for way, label in WAYS:
        w = mean[(model, way)] * scale
        mid = y + BAR / 2 + 4.5
        out.append(f'<text class="label" x="{LEFT - 12}" y="{mid}" text-anchor="end">{label}</text>')
        kind = 'bar pick' if way == 'new-in-room' else 'bar'
        out.append(f'<path class="{kind}" d="M{LEFT} {y}h{w - 4:.1f}a4 4 0 0 1 4 4v{BAR - 8}a4 4 0 0 1 -4 4h-{w - 4:.1f}z"/>')
        out.append(f'<text class="value" x="{LEFT + w + 8:.1f}" y="{mid}">{mean[(model, way)]:.0f}K</text>')
        y += STEP
    out.append(f'<line class="axis" x1="{LEFT}" x2="{LEFT}" y1="{top - 6}" y2="{y - STEP + BAR + 6}"/>')
height = y + 4
style = '''text{font-family:-apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo","Noto Sans KR","Segoe UI",sans-serif;fill:#191919}
.title{font-size:17px;font-weight:600}.name{font-size:13px;font-weight:600}.label{font-size:13px;fill:#666}.value{font-size:13px;font-variant-numeric:tabular-nums}
.bar{fill:#c9c9c9}.pick{fill:#257de0}.axis{stroke:#d9d9d9;stroke-width:1}
@media (prefers-color-scheme:dark){text{fill:#efefef}.label{fill:#9c9c9c}.bar{fill:#4a4a4a}.pick{fill:#338ced}.axis{stroke:#3a3a3a}}'''
alt = '; '.join(f'{n} ' + ', '.join(f'{l} {mean[(m, w)]:.0f}K' for w, l in WAYS) for m, n in MODELS)
svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {height}" width="{WIDTH}" height="{height}" role="img"><title>{alt}</title><style>{style}</style>\n' + '\n'.join(out) + '\n</svg>\n'
path = os.path.join(HERE, '..', 'docs', 'img', 'continue.svg')
with open(path, 'w', encoding='utf-8') as file:
    file.write(svg)
print(os.path.normpath(path), height)
