import struct
import unittest

from script_test_support import load_script

MODULE = load_script("launch_check", "launch-check.py")
WIDTH, HEIGHT = 100, 200


def bitmap(color_at, height=HEIGHT):
    header = bytearray(54)
    struct.pack_into("<I", header, 10, 54)
    struct.pack_into("<ii", header, 18, WIDTH, height)
    struct.pack_into("<H", header, 28, 32)
    rows = range(HEIGHT) if height < 0 else reversed(range(HEIGHT))
    return bytes(header) + b"".join(bytes((*color_at(x, y), 255)) for y in rows for x in range(WIDTH))


class LaunchCheckTests(unittest.TestCase):
    def test_blank_ignores_the_status_bar_in_either_row_order(self):
        def black_with_clock(_x, y):
            return (255, 255, 255) if y < HEIGHT * 0.08 else (0, 0, 0)

        for height in (HEIGHT, -HEIGHT):
            self.assertTrue(MODULE.is_blank(bitmap(black_with_clock, height)))

    def test_dark_screen_with_content_is_not_blank(self):
        def message(x, y):
            return (90, 180, 210) if 40 < x < 60 and 100 < y < 110 else (12, 12, 12)

        self.assertFalse(MODULE.is_blank(bitmap(message)))

    def test_rarer_problems_need_more_launches(self):
        self.assertEqual(MODULE.launches_needed(3, 3), 1)
        self.assertEqual(MODULE.launches_needed(3, 9), 8)
        self.assertEqual(MODULE.launches_needed(3, 30), 29)


if __name__ == "__main__":
    unittest.main()
