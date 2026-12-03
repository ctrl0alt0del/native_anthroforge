"""Deterministic synthetic geometry; names describe shapes, not anatomical claims."""

REGIONS = [
    dict(name="thoracic fan", y=1.5, z=1.2, length=2.2, width=1.6, angle=0.28, depth=0.06),
    dict(name="oblique overlap", y=1.65, z=0.65, length=2.1, width=0.8, angle=-0.45, depth=0.045),
    dict(name="pelvic fan", y=1.55, z=-6.1, length=1.7, width=1.15, angle=0.15, depth=0.07),
    dict(name="thigh ribbon", y=2.25, z=-10.8, length=3.3, width=0.6, angle=0.02, depth=0.055),
    dict(name="calf crescent", y=2.3, z=-16.0, length=2.5, width=0.45, angle=-0.06, depth=0.035),
    dict(name="upper arm", y=5.7, z=-0.2, length=1.7, width=0.55, angle=-0.9, depth=0.035),
    dict(
        name="dorsal fan",
        y=1.2,
        z=1.0,
        length=2.0,
        width=1.2,
        angle=-0.3,
        depth=0.045,
        x=8,
        reverse=False,
    ),
    dict(
        name="superficial oblique",
        y=1.5,
        z=1.2,
        length=1.7,
        width=1.0,
        angle=-0.35,
        depth=0.04,
        level=1,
    ),
]


def specifications():
    result = []
    for region in REGIONS:
        for sign, side in ((-1, "L"), (1, "R")):
            result.append(
                dict(
                    region,
                    name=f"Synthetic {region['name']} {side}",
                    y=sign * region["y"],
                    angle=sign * region["angle"],
                    curve=sign * 0.13,
                )
            )
    return result
