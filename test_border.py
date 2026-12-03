import unittest
from border import ActiveBorder, DWMWA_COLOR_DEFAULT


class BorderTests(unittest.TestCase):
    def test_supported_build(self):
        self.assertFalse(ActiveBorder.supports_build(19045))
        self.assertFalse(ActiveBorder.supports_build(21999))
        self.assertTrue(ActiveBorder.supports_build(22000))
        self.assertTrue(ActiveBorder.supports_build(26100))

    def test_disabled_config(self):
        border = ActiveBorder({'enabled': False})
        border.update(1)
        self.assertFalse(border.enabled)
        self.assertIsNone(border.current)

    def test_color(self):
        self.assertEqual(ActiveBorder.parse_color("#FF9800"), 0x0098FF)
        self.assertEqual(ActiveBorder.parse_color("#123456"), 0x563412)
        for value in ("orange", "#123", "#GG0000", None):
            with self.assertRaises(ValueError):
                ActiveBorder.parse_color(value)

    def test_focus_and_clear(self):
        border = ActiveBorder.__new__(ActiveBorder)
        border.enabled, border.color, border.current = True, 123, None
        calls = []
        border.apply = lambda hwnd, color: calls.append((hwnd, color)) or True
        border.update(1)
        border.update(1)
        border.update(2)
        border.enabled = False
        border.update(2)
        self.assertEqual(calls, [(1, 123), (1, DWMWA_COLOR_DEFAULT),
                                 (2, 123), (2, DWMWA_COLOR_DEFAULT)])
        self.assertIsNone(border.current)
