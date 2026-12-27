"""Fare quoting for the Jakarta Midnight ojol payment agent.

Pure functions, no network. All money math uses Decimal so the XLM amounts
that end up on Stellar testnet match the quote shown to the passenger.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from decimal import Decimal, ROUND_HALF_UP

# Demo fare model (IDR). These mirror the in-game ojol economy of
# Jakarta Midnight: a base fare, per-km rate, night-shift and rain
# surcharges. The IDR/XLM rate is a fixed DEMO rate for testnet only,
# not a market price.
BASE_FARE_IDR = Decimal("9000")
PER_KM_IDR = Decimal("2500")
MIN_FARE_IDR = Decimal("12000")
NIGHT_SURCHARGE = Decimal("0.20")   # 23:00-05:00, the ojol night shift
RAIN_SURCHARGE = Decimal("0.15")
PLATFORM_FEE_RATE = Decimal("0.10")  # 10% of fare, tip goes 100% to driver
DEFAULT_IDR_PER_XLM = Decimal("5000")

XLM_QUANT = Decimal("0.0000001")  # Stellar amounts have 7 decimal places


def _xlm(idr: Decimal, rate: Decimal) -> Decimal:
    return (idr / rate).quantize(XLM_QUANT, rounding=ROUND_HALF_UP)


def is_night(hour: int) -> bool:
    """Jakarta Midnight ojol shift runs 23:00-05:00."""
    return hour >= 23 or hour < 5


@dataclass(frozen=True)
class Quote:
    distance_km: str
    hour: int
    raining: bool
    base_idr: str
    distance_idr: str
    night_surcharge_idr: str
    rain_surcharge_idr: str
    fare_idr: str
    tip_idr: str
    gross_idr: str
    platform_fee_idr: str
    driver_idr: str
    idr_per_xlm: str
    gross_xlm: str
    platform_fee_xlm: str
    driver_xlm: str

    def to_dict(self) -> dict:
        return asdict(self)


def quote(distance_km, hour: int, raining: bool = False, tip_idr=0,
          idr_per_xlm=DEFAULT_IDR_PER_XLM) -> Quote:
    distance = Decimal(str(distance_km))
    tip = Decimal(str(tip_idr))
    rate = Decimal(str(idr_per_xlm))
    if distance <= 0:
        raise ValueError("distance_km must be positive")
    if not 0 <= hour <= 23:
        raise ValueError("hour must be 0-23")
    if tip < 0:
        raise ValueError("tip_idr cannot be negative")
    if rate <= 0:
        raise ValueError("idr_per_xlm must be positive")

    distance_idr = PER_KM_IDR * distance
    subtotal = max(BASE_FARE_IDR + distance_idr, MIN_FARE_IDR)
    night_idr = subtotal * NIGHT_SURCHARGE if is_night(hour) else Decimal("0")
    rain_idr = subtotal * RAIN_SURCHARGE if raining else Decimal("0")
    fare = subtotal + night_idr + rain_idr
    gross = fare + tip
    platform_fee = fare * PLATFORM_FEE_RATE
    driver = gross - platform_fee

    gross_xlm = _xlm(gross, rate)
    platform_xlm = _xlm(platform_fee, rate)
    # Driver receives the remainder so the two on-chain payments always
    # sum exactly to the quoted gross, with no rounding dust lost.
    driver_xlm = gross_xlm - platform_xlm

    def s(v: Decimal) -> str:
        return format(v.normalize(), "f")

    return Quote(
        distance_km=s(distance), hour=hour, raining=raining,
        base_idr=s(BASE_FARE_IDR), distance_idr=s(distance_idr),
        night_surcharge_idr=s(night_idr), rain_surcharge_idr=s(rain_idr),
        fare_idr=s(fare), tip_idr=s(tip), gross_idr=s(gross),
        platform_fee_idr=s(platform_fee), driver_idr=s(driver),
        idr_per_xlm=s(rate),
        gross_xlm=format(gross_xlm, "f"),
        platform_fee_xlm=format(platform_xlm, "f"),
        driver_xlm=format(driver_xlm, "f"),
    )
