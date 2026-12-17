import os
import sys
import unittest
from decimal import Decimal

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "lib"))

from jewelweight import calc  # noqa: E402
from jewelweight import settings as settings_mod  # noqa: E402


class PrintCostTests(unittest.TestCase):
    def test_one_cm3_at_density_one_is_one_gram(self):
        grams, cost = calc.print_cost(1000.0, 1.0, 17.0)
        self.assertEqual(grams, Decimal("1.00"))
        self.assertEqual(cost, Decimal("17.00"))

    def test_cost_uses_rounded_grams(self):
        grams, cost = calc.print_cost(1660.0, 1.0, 17.0)
        self.assertEqual((grams, cost), (Decimal("1.66"), Decimal("28.22")))

    def test_resin_density(self):
        grams, cost = calc.print_cost(1000.0, 1.17, 17.0)
        self.assertEqual((grams, cost), (Decimal("1.17"), Decimal("19.89")))

    def test_format(self):
        self.assertEqual(calc.format_money(17.0), "$17")
        self.assertEqual(calc.format_money(Decimal("28.2")), "$28.20")
        self.assertEqual(calc.format_print_result(Decimal("1.66"), Decimal("28.22"), 17.0, 1),
                         "Цена за печать: $28.22 (1.66 г × $17, 1 объект)")


class PrintSettingsTests(unittest.TestCase):
    def test_defaults(self):
        s = settings_mod.Settings()
        self.assertEqual((s.print_price, s.print_density), (17.0, 1.0))

    def test_old_settings_file_gets_defaults(self):
        s = settings_mod.Settings.from_dict({"density_overrides": {}, "custom_alloys": []})
        self.assertEqual((s.print_price, s.print_density), (17.0, 1.0))

    def test_round_trip_and_invalid_values(self):
        s = settings_mod.Settings()
        s.set_print_price(settings_mod.parse_print_price("20,5"))
        s.set_print_density(settings_mod.parse_print_density("1.17"))
        restored = settings_mod.Settings.from_dict(s.to_dict())
        self.assertEqual((restored.print_price, restored.print_density), (20.5, 1.17))
        broken = settings_mod.Settings.from_dict({"print_price": -1, "print_density": "x"})
        self.assertEqual((broken.print_price, broken.print_density), (17.0, 1.0))

    def test_parse_rejects_bad_input(self):
        for text in ("", "0", "-5", "abc"):
            with self.assertRaises(calc.UserError):
                settings_mod.parse_print_price(text)
        for text in ("0.1", "5", "abc"):
            with self.assertRaises(calc.UserError):
                settings_mod.parse_print_density(text)

    def test_format_number(self):
        self.assertEqual(settings_mod.format_number(17.0), "17")
        self.assertEqual(settings_mod.format_number(1.17), "1.17")


if __name__ == "__main__":
    unittest.main()
