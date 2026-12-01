import math
import random

def predict_weather_demo(temperature, humidity, rain_probability):
    """
    Educational rule-based demo, not a trained meteorological forecasting model.
    The forecast itself comes from the Open-Meteo forecast API.
    """
    try:
        temp = float(temperature)
        hum = float(humidity)
        rain = float(rain_probability)
    except (TypeError, ValueError):
        temp, hum, rain = 25.0, 60.0, 0.0

    if rain >= 70:
        advice = "High chance of rain. Carry rain protection and check local alerts."
        condition = "High rain probability"
    elif rain >= 35:
        advice = "Rain is possible. Check the forecast again before outdoor plans."
        condition = "Possible rain"
    elif temp >= 35:
        advice = "Hot conditions. Stay hydrated and avoid prolonged outdoor activity."
        condition = "Hot"
    elif hum >= 80:
        advice = "Humidity is high. Conditions may feel warmer than the temperature suggests."
        condition = "Humid"
    else:
        advice = "No major signal from these simple indicators. Check the live forecast for details."
        condition = "No major alert"

    return {
        "condition": condition,
        "advice": advice,
        "method": "Simple educational rule-based interpretation of live forecast values"
    }

def run_demo_ml_workload(seed=0):
    """Small deterministic numerical workload used for performance demonstration."""
    rng = random.Random(seed)
    values = [rng.random() for _ in range(1500)]
    mean = sum(values) / len(values)
    variance = sum((x - mean) ** 2 for x in values) / len(values)
    score = 1 / (1 + math.exp(-((mean * 3) - 1.5)))
    return {"mean": mean, "variance": variance, "score": score}
