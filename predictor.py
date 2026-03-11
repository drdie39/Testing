from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any


@dataclass
class UserProfile:
    name: str
    lap_time_seconds: float
    fuel_usage_per_lap_liters: float


@dataclass
class RaceInputs:
    race_hours: float
    fuel_capacity_liters: float
    pit_stop_loss_seconds: float
    reserve_liters: float
    max_stint_minutes: float
    users: list[UserProfile]


class ValidationError(ValueError):
    pass


def _positive(value: Any, name: str) -> float:
    try:
        parsed = float(value)
    except (TypeError, ValueError) as exc:
        raise ValidationError(f"{name} must be a number") from exc
    if parsed <= 0:
        raise ValidationError(f"{name} must be greater than 0")
    return parsed


def _non_negative(value: Any, name: str) -> float:
    try:
        parsed = float(value)
    except (TypeError, ValueError) as exc:
        raise ValidationError(f"{name} must be a number") from exc
    if parsed < 0:
        raise ValidationError(f"{name} cannot be negative")
    return parsed


def _parse_users(raw: Any, fallback_lap_time: Any, fallback_fuel_usage: Any) -> list[UserProfile]:
    fallback_lap_time = _positive(fallback_lap_time, "lapTimeSeconds")
    fallback_fuel_usage = _positive(fallback_fuel_usage, "fuelUsagePerLapLiters")

    if raw is None:
        return [
            UserProfile(
                name="Driver 1",
                lap_time_seconds=fallback_lap_time,
                fuel_usage_per_lap_liters=fallback_fuel_usage,
            )
        ]

    if not isinstance(raw, list):
        raise ValidationError("users must be a list of user objects")

    users: list[UserProfile] = []
    for idx, user in enumerate(raw, start=1):
        if not isinstance(user, dict):
            raise ValidationError("each user must be an object with name/lapTimeSeconds/fuelUsagePerLapLiters")

        name = str(user.get("name", "")).strip()
        if not name:
            raise ValidationError(f"users[{idx}] name is required")

        lap_time_seconds = _positive(user.get("lapTimeSeconds", fallback_lap_time), f"users[{idx}].lapTimeSeconds")
        fuel_usage = _positive(
            user.get("fuelUsagePerLapLiters", fallback_fuel_usage),
            f"users[{idx}].fuelUsagePerLapLiters",
        )

        users.append(
            UserProfile(
                name=name,
                lap_time_seconds=lap_time_seconds,
                fuel_usage_per_lap_liters=fuel_usage,
            )
        )

    if not users:
        raise ValidationError("users must include at least one user")

    return users


def _parse_inputs(raw: dict[str, Any]) -> RaceInputs:
    # backwards compatibility
    capacity = raw.get("fuelCapacityLiters", raw.get("tankCapacityLiters"))
    fallback_lap_time = raw.get("lapTimeSeconds", 100)
    fallback_fuel_usage = raw.get("fuelUsagePerLapLiters", raw.get("fuelPerLapLiters", 2.5))

    return RaceInputs(
        race_hours=_positive(raw.get("raceHours"), "raceHours"),
        fuel_capacity_liters=_positive(capacity, "fuelCapacityLiters"),
        pit_stop_loss_seconds=_non_negative(raw.get("pitStopLossSeconds"), "pitStopLossSeconds"),
        reserve_liters=_non_negative(raw.get("reserveLiters", 0), "reserveLiters"),
        max_stint_minutes=_positive(raw.get("maxStintMinutes"), "maxStintMinutes"),
        users=_parse_users(raw.get("users"), fallback_lap_time, fallback_fuel_usage),
    )


def _format_time(total_seconds: float) -> str:
    total_seconds = max(0, int(round(total_seconds)))
    hours, remainder = divmod(total_seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}"


def calculate_strategy(raw: dict[str, Any]) -> dict[str, Any]:
    try:
        inputs = _parse_inputs(raw)
    except ValidationError as err:
        return {"ok": False, "error": str(err)}

    usable_tank = max(0.0, inputs.fuel_capacity_liters - inputs.reserve_liters)
    if usable_tank <= 0:
        return {"ok": False, "error": "reserveLiters is too high for fuel capacity"}

    race_seconds = inputs.race_hours * 3600
    elapsed = 0.0
    pit_stops = 0
    total_fuel = 0.0
    schedule: list[dict[str, Any]] = []

    stint_idx = 0
    while elapsed < race_seconds:
        user = inputs.users[stint_idx % len(inputs.users)]

        laps_by_fuel = math.floor(usable_tank / user.fuel_usage_per_lap_liters)
        if laps_by_fuel < 1:
            return {"ok": False, "error": f"{user.name} fuel usage is too high for at least one lap"}

        laps_by_time = math.floor((inputs.max_stint_minutes * 60) / user.lap_time_seconds)
        laps_this_stint = max(1, min(laps_by_fuel, laps_by_time))

        stint_seconds = laps_this_stint * user.lap_time_seconds

        # Prevent overshooting by trimming final stint lap count for time-left window.
        seconds_left = max(0.0, race_seconds - elapsed)
        max_laps_remaining = max(1, math.floor(seconds_left / user.lap_time_seconds))
        laps_this_stint = max(1, min(laps_this_stint, max_laps_remaining))
        stint_seconds = laps_this_stint * user.lap_time_seconds

        start_sec = elapsed
        end_sec = min(race_seconds, start_sec + stint_seconds)

        fuel_needed = laps_this_stint * user.fuel_usage_per_lap_liters + inputs.reserve_liters
        refuel = fuel_needed if stint_idx > 0 else max(0.0, fuel_needed - usable_tank)

        schedule.append(
            {
                "stint": stint_idx + 1,
                "user": user.name,
                "lapTimeSeconds": round(user.lap_time_seconds, 3),
                "fuelUsagePerLapLiters": round(user.fuel_usage_per_lap_liters, 3),
                "laps": laps_this_stint,
                "start": _format_time(start_sec),
                "end": _format_time(end_sec),
                "fuelNeededLiters": round(fuel_needed, 2),
                "refuelLiters": round(refuel, 2),
            }
        )

        total_fuel += laps_this_stint * user.fuel_usage_per_lap_liters
        elapsed = end_sec

        if elapsed < race_seconds:
            pit_stops += 1
            elapsed += inputs.pit_stop_loss_seconds

        stint_idx += 1

    total_pit_time = pit_stops * inputs.pit_stop_loss_seconds
    total_laps = sum(item["laps"] for item in schedule)

    return {
        "ok": True,
        "summary": {
            "totalLaps": total_laps,
            "stintCount": len(schedule),
            "pitStops": pit_stops,
            "userCount": len(inputs.users),
            "fuelCapacityLiters": round(inputs.fuel_capacity_liters, 2),
            "totalFuelLiters": round(total_fuel + inputs.reserve_liters, 2),
            "totalPitTime": _format_time(total_pit_time),
            "predictedFinishWithoutTraffic": _format_time(race_seconds + total_pit_time),
        },
        "users": [
            {
                "name": user.name,
                "lapTimeSeconds": round(user.lap_time_seconds, 3),
                "fuelUsagePerLapLiters": round(user.fuel_usage_per_lap_liters, 3),
            }
            for user in inputs.users
        ],
        "schedule": schedule,
    }
