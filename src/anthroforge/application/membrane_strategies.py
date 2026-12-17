"""Bind each Direct Membrane strategy to only its required numerical inputs."""

import numpy as np

from anthroforge.native import membrane_laws as laws


def band(prepared, settings):
    return laws.edge_band(prepared.distance, settings.edge_width, settings.power)


def belly(prepared, settings):
    profile = laws.beta(prepared.progress, settings.peak, settings.concentration)
    return band(prepared, settings) * profile


def section(prepared, settings):
    u, v = prepared.sections
    return laws.superellipse(u, v, settings.apex, settings.section_exponent, settings.power)


def screened(prepared, settings):
    return prepared.screened(settings.screen_length) ** settings.power


LAWS = {"EDGE_BAND": band, "BETA": belly, "SUPERELLIPSE": section, "SCREENED_POISSON": screened}


def baseline(prepared, settings):
    law = LAWS.get(settings.mode)
    if law is None:
        raise ValueError(f"Unsupported Direct Membrane strategy {settings.mode!r}.")
    prepared.check_cancelled()
    factor = law(prepared, settings)
    prepared.check_cancelled()
    if factor.shape != (prepared.base.counts[0],) or not np.all((0 <= factor) & (factor <= 1)):
        raise ValueError(f"{settings.mode} returned an invalid Membrane height field.")
    return settings.minimum + (settings.amount - settings.minimum) * factor
