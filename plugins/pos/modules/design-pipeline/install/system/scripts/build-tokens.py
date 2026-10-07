#!/usr/bin/env python3
"""Emit the product token files.

One source dict, two outputs: tokens/*.json for machines that read JSON, and
tokens/product.css for the mockups themselves. Run after changing a value here;
never hand-edit the generated files.

    python3 Operations/design-pipeline/system/scripts/build-tokens.py

The values below are invented samples, so the pipeline has something to render
with before you fill them. Replace each with your product's value, read from
source, and set SAMPLE to False. Record your sources here, in precedence order,
for example:

  1. Your component library's theme or colour file   (colour, authoritative)
  2. The host app's theme, if it extends the library  (colour superset actually themed)
  3. Your component library's typography definition   (type sizes and weights)
  4. Your Figma design system library                 (line height, tracking, radius, elevation)

Where a Figma variable name differs from the code name, record both. Where two
sources disagree, pick one, note it in the use field, and add the decision to
DECISIONS.md. A value you could not read from source goes in UNRESOLVED, so
nothing silently passes as measured.
"""

import json
import pathlib

OUT = pathlib.Path(__file__).resolve().parent.parent / "tokens"

# True while the values below are the shipped samples. The JSON and CSS carry
# the flag, and the passes treat a sample token layer as missing.
SAMPLE = True

# --------------------------------------------------------------------------
# Colour. value, figma aliases, and a use note only where the note decides something.
# --------------------------------------------------------------------------

COLORS = {
    "system": {
        "primary":       ("#2B6CB0", ["Sample/primary"], "Every primary action. One per view."),
        "primaryHover":  ("#245A93", [], None),
        "background":    ("#F5F6F8", ["Sample/background"], "Page ground behind every card and table."),
        "white":         ("#FFFFFF", [], "Surface. Cards, tables, dialogs."),
        "textDark":      ("#1F2933", ["Sample/textDark"], "Default text."),
        "textLight":     ("#52606D", [], "Secondary text, column headers, metadata."),
        "dividerLight":  ("#D9DEE4", [], "Every rule and control border. One weight, 1px."),
        "highlightRow":  ("#EEF4FB", [], "Table row hover."),
    },
    "status": {
        "error":   ("#C53030", [], None),
        "warning": ("#B7791F", [], None),
        "success": ("#2F855A", [], None),
    },
    # Pills carry their own contrast text. Never pair a pill fill with body text colour.
    "pill": {
        "info": (("#D6E6F7", "#1A3A5C"), [], None),
    },
    # Categorical sequence. Use in order; do not reorder for aesthetics.
    "chart": {
        "chartOne":   ("#2B6CB0", [], None),
        "chartTwo":   ("#DD6B20", [], None),
        "chartThree": ("#38A169", [], None),
    },
    "overlay": {
        "overlayDark": ("#00000099", [], "Scrim behind dialogs."),
    },
}

# Colours still in code but marked for removal. Recorded so a check can name
# them when it finds one, never emitted as CSS.
DEPRECATED = {
    "legacyBlue": "#3182CE",
}

# --------------------------------------------------------------------------
# Type. Sizes and weights from code, line height and tracking from Figma.
# Line height is absolute px, never a ratio.
# --------------------------------------------------------------------------

FONT_FAMILY = "Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
WEIGHTS = {"regular": 400, "medium": 500, "bold": 700}

# size key -> (px, line height px, tracking em, figma step name)
SIZES = {
    "xs":  (12, 16, 0.2, "Caption"),
    "s":   (14, 20, 0.1, "Body S"),
    "m":   (16, 24, 0.0, "Body M"),
    "l":   (20, 28, 0.0, "Heading S"),
    "xl":  (24, 32, 0.0, "Heading M"),
    "xxl": (32, 40, 0.0, "Heading L"),
}

# Values not yet read from source. Each is flagged in the JSON so nothing silently
# passes as measured.
UNRESOLVED = {
    "typography.xs.lineHeight": "Sample entry: inferred from the ramp, not read from Figma. Resolve from a frame that uses 12px type.",
}

# --------------------------------------------------------------------------
# Layout. Radius and elevation from Figma variables where they exist. Spacing
# often has no variable anywhere, so the documented scale is recorded here.
# --------------------------------------------------------------------------

LAYOUT = {
    "radius": {
        "sharp":   (0,   [], None),
        "default": (4,   ["Sample/radius"], "Buttons, inputs, cards, dialogs."),
        "circle":  (100, [], "Avatars and pills."),
    },
    "spacing": {
        "tiny": 8, "small": 16, "base": 24, "medium": 32, "large": 48,
    },
    "elevation": {
        "01dp": "0 1px 2px 0 #0000001F",
        "08dp": "0 8px 16px 0 #0000001F",
    },
    "control": {
        "buttonSmall": 32, "buttonMedium": 40,
    },
    "chrome": {
        "appBar": 56, "contextBar": 48,
    },
    "container": {
        "content": 1200,
        "gutter": 32,
    },
    "sidebar": {
        "nav": 240,
    },
}


def kebab(name: str) -> str:
    """camelCase or PascalCase to kebab-case, for CSS custom property names."""
    return "".join(f"-{c.lower()}" if c.isupper() else c for c in name).lstrip("-")


def meta(source: str, note: str) -> dict:
    m = {"source": source, "note": note}
    if SAMPLE:
        m["status"] = "sample: invented values, replace from your product's source"
    return m


def color_json():
    out = {
        "$meta": meta(
            "Sample values. Name your colour source here, e.g. the component library's theme file.",
            "figma lists the variable and legacy style names that resolve to the same value.",
        )
    }
    for group, entries in COLORS.items():
        g = {}
        for name, (value, figma, use) in entries.items():
            if isinstance(value, tuple):
                rec = {"main": value[0], "contrastText": value[1]}
            else:
                rec = {"value": value}
            if figma:
                rec["figma"] = figma
            if use:
                rec["use"] = use
            g[name] = rec
        out[group] = g
    out["deprecated"] = {
        "$note": "Present in code only so old screens keep building. Never use in a mockup.",
        **{k: {"value": v} for k, v in DEPRECATED.items()},
    }
    return out


def type_json():
    steps = {}
    for key, (px, lh, ls, figma_step) in SIZES.items():
        steps[key] = {
            "size": px,
            "lineHeight": lh,
            "tracking": ls,
            "figma": figma_step,
            "variants": [f"{w.capitalize()}/{key.upper()}" for w in WEIGHTS],
        }
    return {
        "$meta": meta(
            "Sample values. Name your type source here, e.g. the component library's typography file and the Figma type scale.",
            "Component variant names are Weight/Size, e.g. Bold/S. Line height is absolute px.",
        ),
        "fontFamily": FONT_FAMILY,
        "weights": WEIGHTS,
        "steps": steps,
        "unresolved": UNRESOLVED,
    }


def layout_json():
    out = {
        "$meta": meta(
            "Sample values. Name your layout sources here, e.g. Figma variables for radius and elevation, measured design files for the rest.",
            "Where spacing has no variable, the scale below is the documented one and must be hardcoded.",
        )
    }
    out["radius"] = {k: {"value": v, "figma": f, **({"use": u} if u else {})} for k, (v, f, u) in LAYOUT["radius"].items()}
    for key in ("spacing", "elevation", "control", "chrome", "container", "sidebar"):
        out[key] = LAYOUT[key]
    return out


def css():
    lines = [
        "/* Product tokens. Generated by Operations/design-pipeline/system/scripts/build-tokens.py.",
        "   Do not hand-edit: edit the script and re-run. */",
    ]
    if SAMPLE:
        lines.append("/* Sample values: invented, not your product's. Replace them in the script. */")
    lines += [
        ":root {",
        "  /* type */",
        f"  --font-sans: {FONT_FAMILY};",
    ]
    for w, v in WEIGHTS.items():
        lines.append(f"  --weight-{w}: {v};")
    for key, (px, lh, ls, _) in SIZES.items():
        lines.append(f"  --text-{key}: {px}px;")
        lines.append(f"  --text-{key}-lh: {lh}px;")
        lines.append(f"  --text-{key}-ls: {ls}px;")

    for group, entries in COLORS.items():
        lines.append(f"  /* {group} */")
        g = kebab(group)
        for name, (value, _f, _u) in entries.items():
            # chartOne in group chart becomes --chart-one, not --chart-chart-one
            stem = name[len(group):] if name.lower().startswith(group.lower()) and len(name) > len(group) else name
            slug = kebab(stem)
            if isinstance(value, tuple):
                lines.append(f"  --{g}-{slug}: {value[0]};")
                lines.append(f"  --{g}-{slug}-text: {value[1]};")
            else:
                lines.append(f"  --{g}-{slug}: {value};")

    lines.append("  /* radius */")
    for k, (v, _f, _u) in LAYOUT["radius"].items():
        lines.append(f"  --radius-{k}: {v}px;")
    lines.append("  /* spacing */")
    for k, v in LAYOUT["spacing"].items():
        lines.append(f"  --space-{k}: {v}px;")
    lines.append("  /* elevation */")
    for k, v in LAYOUT["elevation"].items():
        lines.append(f"  --elevation-{k}: {v};")
    lines.append("  /* layout */")
    for group in ("control", "chrome", "container", "sidebar"):
        for k, v in LAYOUT[group].items():
            lines.append(f"  --{kebab(group)}-{kebab(k)}: {v}px;")
    lines.append("}")
    return "\n".join(lines) + "\n"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "colors.json").write_text(json.dumps(color_json(), indent=2) + "\n")
    (OUT / "typography.json").write_text(json.dumps(type_json(), indent=2) + "\n")
    (OUT / "layout.json").write_text(json.dumps(layout_json(), indent=2) + "\n")
    (OUT / "product.css").write_text(css())
    n = sum(len(v) for v in COLORS.values())
    flag = " (sample values)" if SAMPLE else ""
    print(f"wrote {n} colours, {len(SIZES)} type steps, {len(LAYOUT['radius'])} radii to {OUT}{flag}")


if __name__ == "__main__":
    main()
