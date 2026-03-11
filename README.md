# Local iRacing Endurance Stint Predictor

A lightweight local clone inspired by iPredictor-style endurance strategy planning.

## Features
- Race summary predictions (laps, stints, pit stops, total fuel)
- User creation and automatic user-to-stint rotation
- **Per-user** lap time and fuel usage per lap inputs
- Refuel estimate per stop
- Input-driven constraints for fuel capacity and max stint time

## Run locally
```bash
python app.py
```
Open http://localhost:5000

## Test
```bash
pytest
```
