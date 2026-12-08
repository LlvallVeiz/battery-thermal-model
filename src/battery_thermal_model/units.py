"""Unit conversions used across the model (temperatures, C-rate)."""

CELSIUS_OFFSET_K = 273.15


def c_to_k(temp_c: float) -> float:
    """Convert degrees Celsius to kelvin."""
    return temp_c + CELSIUS_OFFSET_K


def k_to_c(temp_k: float) -> float:
    """Convert kelvin to degrees Celsius."""
    return temp_k - CELSIUS_OFFSET_K


def c_rate_to_current(c_rate: float, capacity_ah: float) -> float:
    """Convert a C-rate to current in amperes (discharge positive)."""
    if capacity_ah <= 0:
        raise ValueError("capacity_ah must be positive")
    return c_rate * capacity_ah


def current_to_c_rate(current_a: float, capacity_ah: float) -> float:
    """Convert current in amperes to a C-rate."""
    if capacity_ah <= 0:
        raise ValueError("capacity_ah must be positive")
    return current_a / capacity_ah
