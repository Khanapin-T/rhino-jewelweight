"""User settings: density overrides and custom alloys (pure Python).

Only densities the user changed are stored, so improved defaults in a new
plugin version still reach users who never edited them.
"""

import dataclasses
import math
import uuid

from . import calc
from . import metals

NAME_MAX = 40
FINENESS_MAX = 10

DENSITY_ERROR = ("Плотность — число от {0:g} до {1:g} г/см³, например 13.17 или 13,17."
                 .format(metals.DENSITY_MIN, metals.DENSITY_MAX))

_STANDARD_IDS = frozenset(metal.id for metal in metals.DEFAULT_METALS)

# 3D print price: dollars per gram of resin. Grams = cm3 x resin density;
# density 1.0 means "1 cm3 counts as 1 g", as the workshop prices it.
PRINT_PRICE_DEFAULT = 17.0
PRINT_PRICE_MAX = 100000.0
PRINT_DENSITY_DEFAULT = 1.0
PRINT_DENSITY_MIN = 0.5
PRINT_DENSITY_MAX = 3.0

PRINT_PRICE_ERROR = "Цена — число больше 0, например 17 или 17,5."
PRINT_DENSITY_ERROR = ("Плотность смолы — число от {0:g} до {1:g} г/см³, например 1 или 1,17."
                       .format(PRINT_DENSITY_MIN, PRINT_DENSITY_MAX))


def parse_density(text):
    """Parse a density typed by the user; accepts a dot or a comma."""
    value_text = (text or "").strip().replace(",", ".")
    try:
        value = float(value_text)
    except ValueError:
        raise calc.UserError(DENSITY_ERROR)
    if not _is_valid_density(value):
        raise calc.UserError(DENSITY_ERROR)
    return value


def _parse_number(text, valid, error):
    value_text = (text or "").strip().replace(",", ".")
    try:
        value = float(value_text)
    except ValueError:
        raise calc.UserError(error)
    if not valid(value):
        raise calc.UserError(error)
    return value


def _is_valid_print_price(value):
    return (isinstance(value, (int, float)) and not isinstance(value, bool)
            and math.isfinite(value) and 0 < value <= PRINT_PRICE_MAX)


def _is_valid_print_density(value):
    return (isinstance(value, (int, float)) and not isinstance(value, bool)
            and math.isfinite(value) and PRINT_DENSITY_MIN <= value <= PRINT_DENSITY_MAX)


def parse_print_price(text):
    return _parse_number(text, _is_valid_print_price, PRINT_PRICE_ERROR)


def parse_print_density(text):
    return _parse_number(text, _is_valid_print_density, PRINT_DENSITY_ERROR)


def format_number(value):
    """Short form for a typed value: 17, 17.5, 1.17."""
    return "{0:.4f}".format(value).rstrip("0").rstrip(".")


def format_density(value):
    """At least two decimals, no trailing zeros beyond that: 13.17, 13.00, 13.175."""
    text = "{0:.4f}".format(value).rstrip("0")
    whole, _, fraction = text.partition(".")
    return "{0}.{1}".format(whole, fraction.ljust(2, "0"))


def alloy_label(name, fineness):
    return "{0} {1}".format(name, fineness) if fineness else name


def _is_valid_density(value):
    return (isinstance(value, (int, float)) and not isinstance(value, bool)
            and math.isfinite(value) and metals.DENSITY_MIN <= value <= metals.DENSITY_MAX)


class Settings(object):
    def __init__(self, density_overrides=None, custom_alloys=None,
                 print_price=PRINT_PRICE_DEFAULT, print_density=PRINT_DENSITY_DEFAULT):
        self._overrides = dict(density_overrides or {})
        self._custom = list(custom_alloys or [])
        self.print_price = float(print_price)
        self.print_density = float(print_density)

    # --- 3D print price ------------------------------------------------------

    def set_print_price(self, value):
        if not _is_valid_print_price(value):
            raise calc.UserError(PRINT_PRICE_ERROR)
        self.print_price = float(value)

    def set_print_density(self, value):
        if not _is_valid_print_density(value):
            raise calc.UserError(PRINT_DENSITY_ERROR)
        self.print_density = float(value)

    # --- queries ------------------------------------------------------------

    def standard_metals(self):
        return [self._with_density(metal) for metal in metals.DEFAULT_METALS]

    def custom_alloys(self):
        return list(self._custom)

    def all_metals(self):
        return self.standard_metals() + self.custom_alloys()

    def get_metal(self, metal_id):
        for metal in self.all_metals():
            if metal.id == metal_id:
                return metal
        raise calc.UserError("Металл не найден — возможно, сплав удалён.")

    def _with_density(self, metal):
        density = self._overrides.get(metal.id)
        return metal if density is None else dataclasses.replace(metal, density=density)

    # --- standard metals ----------------------------------------------------

    def set_density(self, metal_id, density):
        default = metals.get_metal(metal_id).density
        if not _is_valid_density(density):
            raise calc.UserError(DENSITY_ERROR)
        if abs(density - default) < 1e-9:
            self._overrides.pop(metal_id, None)
        else:
            self._overrides[metal_id] = float(density)

    def reset_standard(self):
        self._overrides.clear()

    # --- custom alloys ------------------------------------------------------

    def add_alloy(self, name, fineness, density_text):
        alloy = self._make_alloy("custom_" + uuid.uuid4().hex[:8], name, fineness, density_text)
        self._custom.append(alloy)
        return alloy

    def update_alloy(self, alloy_id, name, fineness, density_text):
        index = self._custom_index(alloy_id)
        alloy = self._make_alloy(alloy_id, name, fineness, density_text)
        self._custom[index] = alloy
        return alloy

    def remove_alloy(self, alloy_id):
        del self._custom[self._custom_index(alloy_id)]

    def _custom_index(self, alloy_id):
        for index, alloy in enumerate(self._custom):
            if alloy.id == alloy_id:
                return index
        raise calc.UserError("Сплав не найден — возможно, он уже удалён.")

    def _make_alloy(self, alloy_id, name, fineness, density_text):
        name = " ".join((name or "").split())
        fineness = (fineness or "").strip()
        if not name:
            raise calc.UserError("Введите название сплава.")
        if len(name) > NAME_MAX:
            raise calc.UserError("Название длиннее {0} символов.".format(NAME_MAX))
        if len(fineness) > FINENESS_MAX:
            raise calc.UserError("Проба длиннее {0} символов.".format(FINENESS_MAX))
        density = parse_density(density_text)
        label = alloy_label(name, fineness)
        for metal in self.all_metals():
            if metal.id != alloy_id and metal.label.lower() == label.lower():
                raise calc.UserError("Металл «{0}» уже есть.".format(label))
        return metals.Metal(alloy_id, label, name, fineness, density, standard=False)

    # --- serialization ------------------------------------------------------

    def to_dict(self):
        return {
            "density_overrides": dict(self._overrides),
            "custom_alloys": [
                {"id": a.id, "name": a.name, "fineness": a.fineness, "density": a.density}
                for a in self._custom
            ],
            "print_price": self.print_price,
            "print_density": self.print_density,
        }

    @classmethod
    def from_dict(cls, data):
        """Build settings from stored data, skipping entries that are invalid."""
        overrides = {}
        raw_overrides = data.get("density_overrides")
        if isinstance(raw_overrides, dict):
            for metal_id, value in raw_overrides.items():
                if metal_id in _STANDARD_IDS and _is_valid_density(value):
                    overrides[metal_id] = float(value)
        # Keys added in v1.1; files from v1.0 simply get the defaults.
        price = data.get("print_price")
        density = data.get("print_density")
        result = cls(overrides,
                     print_price=price if _is_valid_print_price(price) else PRINT_PRICE_DEFAULT,
                     print_density=(density if _is_valid_print_density(density)
                                    else PRINT_DENSITY_DEFAULT))

        raw_alloys = data.get("custom_alloys")
        for item in raw_alloys if isinstance(raw_alloys, list) else []:
            try:
                alloy_id = item["id"]
                if not isinstance(alloy_id, str) or not alloy_id or alloy_id in _STANDARD_IDS:
                    continue
                if not _is_valid_density(item["density"]):
                    continue
                alloy = result._make_alloy(alloy_id, item["name"], item.get("fineness", ""),
                                           repr(float(item["density"])))
            except (calc.UserError, AttributeError, KeyError, TypeError, ValueError):
                continue
            if all(existing.id != alloy.id for existing in result._custom):
                result._custom.append(alloy)
        return result
