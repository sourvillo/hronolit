"""Хронолит: clean offline demo with original sample text and optional e-paper PNG."""
import argparse
import json
import re
import os
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
from pathlib import Path
from urllib.parse import urlsplit, parse_qs

BASE = Path(__file__).resolve().parent
CARDS = (
    ('exact', 450, 'В семь тридцать чайник подал голос, а дом ещё спал.'),
    ('exact', 840, 'В два часа дня тень ушла с крыльца.'),
    ('approximate', 1200, 'Около восьми за окнами загорелся первый фонарь.'),
    ('period', 'ночь', 'Ночью окна были темнее неба.'),
    ('period', 'утро', 'Утро начиналось с шагов на лестнице.'),
    ('period', 'день', 'Днём солнце медленно ползло по подоконнику.'),
    ('period', 'вечер', 'К вечеру из кухни потянуло хлебом.'),
    ('fallback', None, 'Стрелки шли, а книга оставалась на той же странице.'),
)

DEMO_SOURCE = 'Демонстрационный текст · не литературная цитата'

def load_corpus(path):
    rows = json.loads(Path(path).read_text(encoding='utf-8'))
    if not isinstance(rows, list) or not rows:
        raise ValueError('corpus must be a non-empty JSON array')
    cards = []
    for i, row in enumerate(rows, 1):
        if not isinstance(row, dict):
            raise ValueError(f'card {i}: expected object')
        kind, target = row.get('kind'), row.get('at')
        fields = [row.get(key) for key in ('text', 'author', 'work', 'source')]
        if any(not isinstance(v, str) or not v.strip() for v in fields):
            raise ValueError(f'card {i}: text, author, work, source are required')
        if kind in ('exact', 'approximate'):
            if not isinstance(target, str) or not re.fullmatch(r'(?:[01][0-9]|2[0-3]):[0-5][0-9]', target):
                raise ValueError(f'card {i}: expected at=HH:MM')
            h, m = map(int, target.split(':'))
            target = 60*h + m
        elif kind == 'period':
            if target not in ('ночь', 'утро', 'день', 'вечер'):
                raise ValueError(f'card {i}: unknown period')
        elif kind != 'fallback' or target is not None:
            raise ValueError(f'card {i}: unknown kind or unexpected at')
        text, *attribution = fields
        cards.append((kind, target, text, ' · '.join(attribution)))
    if not any(card[0] == 'fallback' for card in cards):
        raise ValueError('a custom corpus must include a fallback card')
    return tuple(cards)

def choose(minute, cards=tuple((*card, DEMO_SOURCE) for card in CARDS)):
    if not isinstance(minute, int) or not 0 <= minute < 1440:
        raise ValueError('minute outside 00:00–23:59')
    period = 'ночь' if minute < 300 else 'утро' if minute < 720 else 'день' if minute < 1080 else 'вечер'
    for kind in ('exact', 'approximate', 'period', 'fallback'):
        for layer, target, text, source in cards:
            if layer != kind:
                continue
            if kind == 'exact' and target != minute:
                continue
            if kind == 'approximate' and min(abs(target-minute), 1440-abs(target-minute)) > 7:
                continue
            if kind == 'period' and target != period:
                continue
            return dict(time=f'{minute//60:02}:{minute%60:02}', kind=kind, text=text,
                        source=source)
    raise RuntimeError('missing fallback')

def render(card, font_path):
    from PIL import Image, ImageDraw, ImageFont
    image = Image.new('1', (800, 480), 1)
    draw = ImageDraw.Draw(image)
    title = ImageFont.truetype(font_path, 42)
    body = ImageFont.truetype(font_path, 38)
    small = ImageFont.truetype(font_path, 19)
    draw.rectangle((21, 21, 778, 458), outline=0, width=3)
    draw.text((400, 90), card['time'], font=title, fill=0, anchor='mm')
    words, line, lines = card['text'].split(), '', []
    for word in words:
        candidate = (line+' '+word).strip()
        if line and draw.textlength(candidate, font=body) > 660:
            lines.append(line)
            line = word
        else:
            line = candidate
    lines.append(line)
    draw.multiline_text((400, 248), '\n'.join(lines), font=body, fill=0,
                        anchor='mm', align='center', spacing=15)
    source = card['source']
    while draw.textlength(source, font=small) > 700:
        source = source[:-2].rstrip() + '…'
    draw.text((400, 385), source, font=small, fill=0, anchor='mm')
    out = BytesIO()
    image.save(out, 'PNG')
    return out.getvalue()

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        url = urlsplit(self.path)
        if url.path == '/':
            return self.respond(200, 'text/html; charset=utf-8', (BASE/'index.html').read_bytes())
        if url.path not in ('/api/card', '/now.png'):
            return self.send_error(404)
        when = parse_qs(url.query).get('at', [''])[0]
        now = datetime.now()
        if when:
            if not re.fullmatch(r'(?:[01][0-9]|2[0-3]):[0-5][0-9]', when):
                return self.send_error(400, 'Use HH:MM in 24-hour format')
            h, m = map(int, when.split(':'))
        else:
            h, m = now.hour, now.minute
        card = choose(h*60+m, self.server.cards) if self.server.cards is not None else choose(h*60+m)
        if url.path == '/now.png':
            try:
                body = render(card, self.server.font)
            except (ImportError, OSError):
                return self.send_error(503, 'PNG output requires Pillow and a Cyrillic font')
            return self.respond(200, 'image/png', body)
        return self.respond(200, 'application/json; charset=utf-8',
                            json.dumps(card, ensure_ascii=False).encode())
    def respond(self, status, mime, data):
        self.send_response(status)
        self.send_header('Content-Type', mime)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(data)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host', default='127.0.0.1')
    parser.add_argument('--port', type=int, default=8000)
    parser.add_argument('--font', default=os.getenv('HRONOLIT_FONT', 'DejaVuSans.ttf'))
    parser.add_argument('--corpus', type=Path, help='load a custom UTF-8 JSON quote collection')
    args = parser.parse_args()
    try:
        cards = load_corpus(args.corpus) if args.corpus else None
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    with ThreadingHTTPServer((args.host, args.port), Handler) as server:
        server.font = args.font
        server.cards = cards
        print(f'Хронолит: http://{args.host}:{server.server_port}', flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass

if __name__ == '__main__':
    main()
