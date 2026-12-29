"""Météo du jour via Open-Meteo (gratuit, sans clé API) : https://open-meteo.com
Position : par nom de ville (géocodage Open-Meteo) ou par coordonnées (GPS / carte)."""
import requests

GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
REVERSE_URL = "https://nominatim.openstreetmap.org/reverse"          # nom de la ville à partir des coordonnées
USER_AGENT = "StudentLifeAI/1.0 (projet universitaire)"                # exigé par la politique d'usage de Nominatim
DEFAULT_PLACE = "Ma position"

CODES = {
    0: "Ciel dégagé", 1: "Plutôt dégagé", 2: "Partiellement nuageux", 3: "Couvert",
    45: "Brouillard", 48: "Brouillard givrant",
    51: "Bruine légère", 53: "Bruine", 55: "Bruine dense", 56: "Bruine verglaçante", 57: "Bruine verglaçante",
    61: "Pluie légère", 63: "Pluie", 65: "Forte pluie", 66: "Pluie verglaçante", 67: "Pluie verglaçante",
    71: "Neige légère", 73: "Neige", 75: "Forte neige", 77: "Grains de neige",
    80: "Averses légères", 81: "Averses", 82: "Fortes averses", 85: "Averses de neige", 86: "Fortes averses de neige",
    95: "Orage", 96: "Orage avec grêle", 99: "Orage avec forte grêle",
}
WET_CODES = set(range(51, 68)) | set(range(71, 78)) | {80, 81, 82, 85, 86, 95, 96, 99}


class WeatherError(Exception):
    pass


def reverse_geocode(lat, lon):
    """(nom de la ville, pays) pour des coordonnées ; (None, "") si le service ne répond pas (jamais bloquant)."""
    try:
        resp = requests.get(REVERSE_URL, timeout=5, headers={"User-Agent": USER_AGENT},
                            params={"format": "jsonv2", "lat": lat, "lon": lon, "zoom": 10, "accept-language": "fr"})
        resp.raise_for_status()
        address = resp.json().get("address") or {}
        name = next((address[k] for k in ("city", "town", "village", "municipality", "county", "state") if address.get(k)), None)
        return name, address.get("country", "")
    except (requests.RequestException, ValueError, AttributeError):
        return None, ""


def _first(values):
    return values[0] if values else None


def get_weather(city=None, lat=None, lon=None) -> dict:
    """Météo actuelle + prévisions du jour. Les coordonnées, si fournies, remplacent la ville.
    Elles sont arrondies à 3 décimales (~100 m) avant tout appel externe : inutile d'être plus précis pour la météo."""
    try:
        if lat is not None and lon is not None:
            lat, lon = round(float(lat), 3), round(float(lon), 3)
            name, country = reverse_geocode(lat, lon)
            name = name or DEFAULT_PLACE
        else:
            geo = requests.get(GEOCODE_URL, params={"name": city, "count": 1, "language": "fr"}, timeout=8)
            geo.raise_for_status()
            results = geo.json().get("results")
            if not results:
                raise WeatherError(f"Ville introuvable : « {city} ».")
            place = results[0]
            lat, lon, name, country = place["latitude"], place["longitude"], place["name"], place.get("country", "")
        resp = requests.get(FORECAST_URL, timeout=8, params={
            "latitude": lat, "longitude": lon,
            "current": "temperature_2m,apparent_temperature,precipitation,weather_code",
            "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max",
            "forecast_days": 1, "timezone": "auto"})
        resp.raise_for_status()
        data = resp.json()
        cur = data["current"]
    except WeatherError:
        raise
    except (requests.RequestException, KeyError, ValueError, TypeError) as exc:
        raise WeatherError("Impossible de récupérer la météo pour le moment.") from exc

    daily = data.get("daily") or {}
    tmin, tmax = _first(daily.get("temperature_2m_min")), _first(daily.get("temperature_2m_max"))
    probability = _first(daily.get("precipitation_probability_max"))
    code = int(cur.get("weather_code", 0))
    return {
        "city": name,
        "country": country,
        "latitude": lat,
        "longitude": lon,
        "temp": round(cur["temperature_2m"]),
        "feels_like": round(cur.get("apparent_temperature", cur["temperature_2m"])),
        "rain": code in WET_CODES or (cur.get("precipitation") or 0) > 0,
        "description": CODES.get(code, "Météo variable"),
        "code": code,
        "temp_min": None if tmin is None else round(tmin),
        "temp_max": None if tmax is None else round(tmax),
        "rain_probability": None if probability is None else int(probability),
    }
