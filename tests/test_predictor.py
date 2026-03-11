from predictor import calculate_strategy


def test_per_user_lap_time_and_fuel_usage_are_applied():
    result = calculate_strategy(
        {
            "raceHours": 2,
            "fuelCapacityLiters": 100,
            "pitStopLossSeconds": 40,
            "reserveLiters": 2,
            "maxStintMinutes": 60,
            "users": [
                {"name": "Alice", "lapTimeSeconds": 100, "fuelUsagePerLapLiters": 2.5},
                {"name": "Bob", "lapTimeSeconds": 104, "fuelUsagePerLapLiters": 2.8},
            ],
        }
    )

    assert result["ok"] is True
    assert result["summary"]["userCount"] == 2
    assert result["summary"]["stintCount"] >= 2

    first = result["schedule"][0]
    second = result["schedule"][1]

    assert first["user"] == "Alice"
    assert first["lapTimeSeconds"] == 100
    assert first["fuelUsagePerLapLiters"] == 2.5

    assert second["user"] == "Bob"
    assert second["lapTimeSeconds"] == 104
    assert second["fuelUsagePerLapLiters"] == 2.8


def test_invalid_values_are_rejected():
    result = calculate_strategy(
        {
            "raceHours": 1,
            "fuelCapacityLiters": 50,
            "pitStopLossSeconds": -2,
            "reserveLiters": 1,
            "maxStintMinutes": 55,
            "users": [
                {"name": "Solo", "lapTimeSeconds": 95, "fuelUsagePerLapLiters": 3},
            ],
        }
    )

    assert result["ok"] is False
    assert "cannot be negative" in result["error"]


def test_requires_at_least_one_user():
    result = calculate_strategy(
        {
            "raceHours": 1,
            "fuelCapacityLiters": 50,
            "pitStopLossSeconds": 25,
            "reserveLiters": 1,
            "maxStintMinutes": 55,
            "users": [],
            "lapTimeSeconds": 95,
            "fuelUsagePerLapLiters": 3,
        }
    )

    assert result["ok"] is False
    assert "at least one user" in result["error"]
