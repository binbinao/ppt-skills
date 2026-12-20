from __future__ import annotations

import unittest

from deckkit.layout import char_units, estimate_bullets_height, estimate_lines


class LayoutTests(unittest.TestCase):
    def test_cjk_char_is_wider_than_latin(self) -> None:
        self.assertGreater(char_units("汉"), char_units("a"))

    def test_estimate_lines_grows_with_text(self) -> None:
        short = estimate_lines("短句", 5.0, 18)
        long = estimate_lines("这是一个非常长的句子" * 10, 5.0, 18)
        self.assertEqual(short, 1)
        self.assertGreater(long, 3)

    def test_bullets_height_increases_with_items(self) -> None:
        one = estimate_bullets_height([(0, "一个要点")], 10.0, 18)
        many = estimate_bullets_height([(0, "一个要点")] * 8, 10.0, 18)
        self.assertGreater(many, one)


if __name__ == "__main__":
    unittest.main()
