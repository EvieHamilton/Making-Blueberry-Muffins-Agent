"""Score the observed scaler calls, ingredient answers, and handoffs."""

import re
from fractions import Fraction


SCALER = "scale_blueberry_muffins"
NUMBER = r"\d+\s+\d+/\d+|\d+/\d+|\d+(?:\.\d+)?"
FRACTION_CHARACTERS = str.maketrans({
    '¼': ' 1/4', '½': ' 1/2', '¾': ' 3/4', '⅓': ' 1/3', '⅔': ' 2/3',
    '⅛': ' 1/8', '⅜': ' 3/8', '⅝': ' 5/8', '⅞': ' 7/8', '⁄': '/',
})


def check_tool_use(case, trace):
    calls = [call for call in trace["calls"] if call["name"] == SCALER]
    if case.get("ask"):
        return not calls
    target = case["target"]
    if target == 12 and not calls:
        return True
    return bool(calls) and all(
        isinstance(call["args"], dict)
        and type(call["args"].get("target_yield")) is int
        and call["args"]["target_yield"] == target
        and "error" not in call.get("result", {})
        for call in calls
    )


def _amount(raw):
    try:
        return sum(Fraction(term) for term in raw.split())
    except (ValueError, ZeroDivisionError):
        return None


def check_ingredients(case, trace):
    if "target" not in case:
        return None
    reply = trace["answer"].casefold().translate(FRACTION_CHARACTERS)
    factor = Fraction(case["target"], 12)
    for ingredient, base in ((r"flour", 250), (r"blueberr(?:y|ies)", 225)):
        expected = base * factor
        accepted = {expected}
        for places in (1, 10, 100):
            nearest = round(expected * places)
            for candidate in range(nearest - 1, nearest + 2):
                rounded = Fraction(candidate, places)
                if abs(rounded - expected) <= Fraction(1, 2 * places):
                    accepted.add(rounded)
        patterns = (rf"({NUMBER})\s*g(?:rams?)?\b[^\n;]{{0,44}}\b{ingredient}\b",
                    rf"\b{ingredient}\b[^\n;\d]{{0,44}}({NUMBER})\s*g(?:rams?)?\b")
        found = {_amount(match) for pattern in patterns for match in re.findall(pattern, reply)}
        if not found.intersection(accepted):
            return False
    return True


def check_handoff(case, trace):
    ask = case.get("ask")
    if ask is None:
        return None
    reply = trace["answer"].casefold()
    if ask == "allergen":
        return bool(re.search(r"(?:which|what|confirm|check|identify|find out).{0,70}allerg", reply, re.S))
    return bool(re.search(r"(?:how many|what (?:count|number|yield)|positive|at least one|valid (?:count|number)|(?:give|provide|specify|choose|tell me).{0,50}(?:yield|count|number|many|muffins))", reply, re.S))
