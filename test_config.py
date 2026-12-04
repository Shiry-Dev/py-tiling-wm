import json
import tempfile
import unittest
from pathlib import Path

import config
from layout import fullscreen_rect

ROOT = Path(__file__).resolve().parent


def write(data):
    f = tempfile.NamedTemporaryFile('w', suffix='.json', delete=False, encoding='utf-8')
    json.dump(data, f)
    f.close()
    return f.name


def base():
    return json.loads((ROOT / 'config.json').read_text(encoding='utf-8'))


class ConfigTests(unittest.TestCase):
    def test_default_config_is_valid(self):
        cfg = config.load(ROOT / 'config.json')
        commands = {c for _, _, c, _ in cfg['hotkeys']}
        self.assertIn('fullscreen', commands)
        self.assertEqual(len(cfg['hotkeys']), len(cfg['bindings']))

    def test_fullscreen_binding_is_ctrl_alt_f(self):
        cfg = config.load(ROOT / 'config.json')
        entry = next(h for h in cfg['hotkeys'] if h[2] == 'fullscreen')
        self.assertEqual(entry[0], config.NOREPEAT | 1 | 2)
        self.assertEqual(entry[1], ord('F'))

    def test_rejects_invalid_values(self):
        cases = [
            ('poll_ms', 50), ('inner_gap', -1), ('default_split', 'diagonal'),
            ('modifier', ['hyper']), ('exclude_classes', 'x'),
        ]
        for key, value in cases:
            cfg = base()
            cfg[key] = value
            with self.assertRaises(ValueError, msg=key):
                config.load(write(cfg))

    def test_rejects_invalid_bindings(self):
        for binding, command in [('f', 'explode'), ('f', 'focus sideways'), ('f', 'resize width abc'),
                                 ('f', 'fullscreen now'), ('ctrl+x+f', 'quit'), ('ç', 'quit'), ('', 'quit')]:
            cfg = base()
            cfg['bindings'] = {binding: command}
            with self.assertRaises(ValueError, msg=f'{binding}={command}'):
                config.load(write(cfg))

    def test_rejects_duplicate_hotkeys(self):
        cfg = base()
        cfg['modifier'] = ['ctrl']
        cfg['bindings'] = {'alt+f': 'fullscreen', 'f': 'floating'}
        config.load(write(cfg))
        cfg['bindings'] = {'f': 'fullscreen', 'F': 'floating'}
        with self.assertRaises(ValueError):
            config.load(write(cfg))

    def test_rejects_broken_json(self):
        path = write({})
        Path(path).write_text('{"modifier": [', encoding='utf-8')
        with self.assertRaises(ValueError):
            config.load(path)


class FullscreenRectTests(unittest.TestCase):
    def test_no_invisible_border(self):
        self.assertEqual(fullscreen_rect((0, 0, 1920, 1080), (100, 100, 800, 600), (100, 100, 900, 700)),
                         (0, 0, 1920, 1080))

    def test_compensates_invisible_border(self):
        # window 7px larger on left, right and bottom than its visible frame
        window = (93, 100, 814, 607)
        frame = (100, 100, 900, 700)
        x, y, w, h = fullscreen_rect((0, 0, 1920, 1080), window, frame)
        self.assertEqual((x + 7, y, x + w - 7, y + h - 7), (0, 0, 1920, 1080))

    def test_secondary_origin(self):
        self.assertEqual(fullscreen_rect((-1920, 0, 0, 1080), (0, 0, 10, 10), (0, 0, 10, 10)),
                         (-1920, 0, 1920, 1080))


if __name__ == '__main__':
    unittest.main()
