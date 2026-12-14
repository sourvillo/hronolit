import os
import json
import tempfile
from pathlib import Path
import unittest
from demo import choose, render, load_corpus

class DemoTests(unittest.TestCase):
    def test_all_minutes(self):
        for minute in range(1440):
            card = choose(minute)
            self.assertEqual(card['time'], f'{minute//60:02}:{minute%60:02}')
            self.assertIn('не литературная цитата', card['source'])
            self.assertTrue(card['text'])

    def test_layers(self):
        self.assertEqual(choose(450)['kind'], 'exact')
        self.assertEqual(choose(1207)['kind'], 'approximate')
        self.assertEqual(choose(1208)['kind'], 'period')

    def test_custom_corpus(self):
        base = dict(text='Demo', author='Example', work='Synthetic', source='page 1')
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'quotes.json'
            rows = [dict(base, kind='exact', at='08:10'), dict(base, kind='fallback', text='Other')]
            path.write_text(json.dumps(rows), encoding='utf-8')
            cards = load_corpus(path)
            self.assertEqual(choose(490, cards)['source'], 'Example · Synthetic · page 1')
            self.assertEqual(choose(491, cards)['text'], 'Other')
            path.write_text(json.dumps(rows[:1]), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'fallback'):
                load_corpus(path)

    def test_invalid_minutes(self):
        for minute in (-1, 1440, 'foo'):
            with self.assertRaises(ValueError):
                choose(minute)

    @unittest.skipUnless(os.environ.get('HRONOLIT_TEST_FONT'), 'set HRONOLIT_TEST_FONT for PNG test')
    def test_png(self):
        from PIL import Image
        from io import BytesIO
        data = render(choose(840), os.environ['HRONOLIT_TEST_FONT'])
        image = Image.open(BytesIO(data))
        self.assertEqual((image.mode, image.size), ('1', (800, 480)))
        self.assertEqual(image.getextrema(), (0, 255))
