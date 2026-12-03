"""Hermes tool for scaling one standard blueberry muffin recipe."""

import json
from fractions import Fraction


BASE_YIELD = 12
# Keep the base amounts in sync with the ingredient table in skill/SKILL.md.
INGREDIENTS = (
    ("all-purpose flour", 250, "g"),
    ("baking powder", 2, "tsp"),
    ("fine salt", Fraction(1, 2), "tsp"),
    ("large eggs", 2, "count"),
    ("milk", 180, "g"),
    ("granulated sugar", 150, "g"),
    ("unsalted butter", 113, "g"),
    ("vanilla extract", 2, "tsp"),
    ("blueberries, fresh or frozen", 225, "g"),
)

SCHEMA = {
    "name": "scale_blueberry_muffins",
    "description": (
        "Return exact ingredient amounts for the blueberry-muffins skill's "
        "standard recipe. Use 12 for the original batch."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "target_yield": {
                "type": "integer",
                "minimum": 1,
                "description": "Number of standard-size muffins to make.",
            },
        },
        "required": ["target_yield"],
        "additionalProperties": False,
    },
}


def format_amount(amount: Fraction) -> str:
    whole, remainder = divmod(amount.numerator, amount.denominator)
    if remainder == 0:
        return str(whole)
    fraction = f"{remainder}/{amount.denominator}"
    return f"{whole} {fraction}" if whole else fraction


def handle_scale(args, **_kwargs):
    target_yield = args.get("target_yield")
    if type(target_yield) is not int or target_yield < 1:
        return json.dumps({"error": "target_yield must be a positive whole number."})

    scale_factor = Fraction(target_yield, BASE_YIELD)
    ingredients = [
        {"ingredient": name, "amount": format_amount(amount * scale_factor), "unit": unit}
        for name, amount, unit in INGREDIENTS
    ]
    return json.dumps({
        "base_yield": BASE_YIELD,
        "target_yield": target_yield,
        "scale_factor": str(scale_factor),
        "ingredients": ingredients,
    })


def register(ctx):
    ctx.register_tool(
        name=SCHEMA["name"],
        toolset="blueberry_muffin_scaler",
        schema=SCHEMA,
        handler=handle_scale,
    )
