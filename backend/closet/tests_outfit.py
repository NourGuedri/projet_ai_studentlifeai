"""Tests de la tenue du jour : filtre de style, météo du jour, position (GPS / carte) et détourage pour le mannequin."""
import os
import shutil
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

import numpy as np
import requests
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, override_settings
from PIL import Image, ImageDraw
from rest_framework.test import APITestCase

from . import outfit, weather as weather_module
from .models import ClothingItem
from .tests import fake, weather
from .weather import WeatherError, get_weather

MEDIA = tempfile.mkdtemp()


def types(result):
    return {i.item_type for i in result["items"]}


# ------------------------------------------------------------------ style : un filtre, pas une préférence
class StyleFilterTests(SimpleTestCase):
    def test_sport_never_gets_formal_pieces_and_says_what_is_missing(self):
        wardrobe = [fake("T-shirt", "Blanc"), fake("Pantalon", "Noir", "Formel"), fake("Chemise", "Blanc", "Formel"),
                    fake("Baskets", "Blanc", "Sport"), fake("Talons", "Noir", "Formel")]
        for seed in range(20):
            result = outfit.recommend(wardrobe, weather(feels=20), style="Sport", seed=seed)
            self.assertFalse(types(result) & {"Pantalon", "Chemise", "Talons"})
            self.assertEqual(types(result), {"T-shirt", "Baskets"})
        self.assertEqual(result["style_gaps"], ["Bas"])
        self.assertTrue(any("bas de style Sport" in m and "un jogging ou un short" in m for m in result["missing"]))

    def test_formal_never_gets_sport_pieces(self):
        wardrobe = [fake("Chemise", "Blanc", "Formel"), fake("Pantalon", "Noir", "Formel"),
                    fake("Chaussures casual", "Noir"), fake("Jogging", "Noir", "Sport"), fake("Short", "Beige"),
                    fake("Baskets", "Blanc", "Sport"), fake("T-shirt", "Blanc")]
        for seed in range(20):
            result = outfit.recommend(wardrobe, weather(feels=20), style="Formel", seed=seed)
            self.assertEqual(types(result), {"Chemise", "Pantalon", "Chaussures casual"})

    def test_an_explicit_style_label_overrides_the_type_rule(self):
        wardrobe = [fake("T-shirt", "Blanc"), fake("Pantalon", "Noir", "Sport"), fake("Baskets", "Blanc", "Sport")]
        self.assertIn("Pantalon", types(outfit.recommend(wardrobe, weather(feels=20), style="Sport", seed=1)))

    def test_cold_formal_outfit_is_layered_with_formal_pieces(self):
        wardrobe = [fake("Chemise", "Blanc", "Formel"), fake("Pantalon", "Noir", "Formel"), fake("Pull", "Gris", "Formel"),
                    fake("Veste", "Noir", "Formel"), fake("Sweat", "Gris"), fake("Chaussures casual", "Noir")]
        for seed in range(10):
            result = outfit.recommend(wardrobe, weather(feels=5), style="Formel", seed=seed)
            self.assertEqual(types(result), {"Chemise", "Pantalon", "Pull", "Veste", "Chaussures casual"})   # jamais le Sweat

    def test_strict_mode_leaves_a_gap_instead_of_a_wrong_piece(self):
        wardrobe = [fake("T-shirt", "Blanc"), fake("Jean", "Bleu"), fake("Baskets", "Blanc")]
        result = outfit.recommend(wardrobe, weather(feels=20), style="Formel", seed=1)
        self.assertEqual(result["items"], [])
        self.assertEqual(result["style_gaps"], ["Haut", "Bas", "Chaussures"])
        self.assertEqual(len(result["missing"]), 3)

    def test_relaxed_mode_falls_back_to_other_styles_and_says_so(self):
        wardrobe = [fake("T-shirt", "Blanc"), fake("Jean", "Bleu"), fake("Baskets", "Blanc")]
        result = outfit.recommend(wardrobe, weather(feels=20), style="Formel", seed=1, strict=False)
        self.assertEqual(types(result), {"T-shirt", "Jean", "Baskets"})
        self.assertEqual(result["style_gaps"], [])
        self.assertTrue(any("non imposé" in a for a in result["advice"]))

    def test_casual_and_no_style_accept_everything(self):
        wardrobe = [fake("T-shirt", "Blanc"), fake("Jean", "Bleu"), fake("Baskets", "Blanc")]
        for style in (None, "Casual"):
            self.assertEqual(types(outfit.recommend(wardrobe, weather(feels=20), style=style, seed=1)),
                             {"T-shirt", "Jean", "Baskets"})

    def test_sport_hot_day_can_use_shorts_but_cold_day_cannot(self):
        wardrobe = [fake("T-shirt", "Blanc"), fake("Short", "Noir", "Sport"), fake("Jogging", "Noir", "Sport"),
                    fake("Baskets", "Blanc", "Sport"), fake("Sweat", "Gris", "Sport"), fake("Veste", "Noir", "Sport")]
        cold = outfit.recommend(wardrobe, weather(feels=5), style="Sport", seed=2)
        self.assertNotIn("Short", types(cold))
        self.assertIn("Jogging", types(cold))
        hot = outfit.recommend(wardrobe, weather(feels=30), style="Sport", seed=2)
        self.assertFalse(types(hot) & {"Sweat", "Veste"})

    def test_same_seed_gives_the_same_outfit_with_a_style(self):
        wardrobe = [fake("T-shirt", "Blanc"), fake("Short", "Noir", "Sport"), fake("Jogging", "Noir", "Sport"),
                    fake("Baskets", "Blanc", "Sport")]
        a = outfit.recommend(wardrobe, weather(feels=20), style="Sport", seed=5)["items"]
        b = outfit.recommend(wardrobe, weather(feels=20), style="Sport", seed=5)["items"]
        self.assertEqual(a, b)


# ------------------------------------------------------------------ météo du jour
class DailyWeatherAdviceTests(SimpleTestCase):
    WARDROBE = [fake("T-shirt", "Blanc"), fake("Jean", "Bleu"), fake("Baskets", "Blanc"), fake("Veste", "Noir")]

    def test_likely_rain_adds_a_jacket_even_if_it_is_dry_now(self):
        w = dict(weather(feels=20), rain_probability=80)
        result = outfit.recommend(self.WARDROBE, w, seed=1)
        self.assertIn("Veste", types(result))
        self.assertTrue(any("Pluie probable" in a for a in result["advice"]))

    def test_possible_rain_only_advises_an_umbrella(self):
        w = dict(weather(feels=20), rain_probability=40)
        result = outfit.recommend(self.WARDROBE, w, seed=1)
        self.assertNotIn("Veste", types(result))
        self.assertTrue(any("Risque d'averses" in a for a in result["advice"]))

    def test_temperature_swing_advice(self):
        w = dict(weather(feels=20), temp_min=10, temp_max=28)
        advice = " ".join(outfit.recommend(self.WARDROBE, w, seed=1)["advice"])
        self.assertIn("minimum du jour est de 10°C", advice)
        self.assertIn("jusqu'à 28°C", advice)

    def test_no_forecast_fields_means_no_extra_advice(self):
        result = outfit.recommend(self.WARDROBE, weather(feels=20), seed=1)
        self.assertEqual(result["advice"], [])

    def test_knit_is_used_as_rain_cover_when_no_jacket_is_recognised(self):
        wardrobe = [fake("T-shirt", "Blanc"), fake("Jean", "Bleu"), fake("Baskets", "Blanc"), fake("Pull", "Gris")]
        result = outfit.recommend(wardrobe, weather(feels=20, rain=True), seed=1)
        self.assertIn("Pull", types(result))
        self.assertEqual(result["missing"], [])
        self.assertTrue(any("protège mal" in a for a in result["advice"]))


# ------------------------------------------------------------------ requêtes Open-Meteo / Nominatim simulées
class FakeResponse:
    def __init__(self, data, fail=False):
        self.data, self.fail = data, fail

    def raise_for_status(self):
        if self.fail:
            raise requests.HTTPError("503")

    def json(self):
        return self.data


FORECAST = {"current": {"temperature_2m": 17.2, "apparent_temperature": 15.1, "precipitation": 0, "weather_code": 2},
            "daily": {"temperature_2m_max": [21.4], "temperature_2m_min": [11.6], "precipitation_probability_max": [35]}}
GEOCODE = {"results": [{"name": "Tunis", "country": "Tunisie", "latitude": 36.8, "longitude": 10.18}]}
REVERSE = {"address": {"city": "La Marsa", "country": "Tunisie"}}


def router(calls, reverse=None, forecast=None):
    def fake_get(url, **kwargs):
        calls.append((url, kwargs))
        if url == weather_module.GEOCODE_URL:
            return FakeResponse(GEOCODE)
        if url == weather_module.REVERSE_URL:
            if reverse == "down":
                raise requests.ConnectionError("hors ligne")
            return FakeResponse(reverse or REVERSE)
        return FakeResponse(forecast or FORECAST)
    return fake_get


class WeatherModuleTests(SimpleTestCase):
    def test_city_lookup_returns_current_and_daily_values(self):
        calls = []
        with patch("closet.weather.requests.get", side_effect=router(calls)):
            w = get_weather("Tunis")
        self.assertEqual((w["city"], w["temp"], w["feels_like"]), ("Tunis", 17, 15))
        self.assertEqual((w["temp_min"], w["temp_max"], w["rain_probability"]), (12, 21, 35))
        forecast = calls[-1][1]["params"]
        self.assertEqual(forecast["forecast_days"], 1)
        self.assertIn("precipitation_probability_max", forecast["daily"])

    def test_coordinates_skip_the_city_search_and_are_rounded_before_any_external_call(self):
        calls = []
        with patch("closet.weather.requests.get", side_effect=router(calls)):
            w = get_weather(None, lat=36.806542, lon=10.181531)
        urls = [c[0] for c in calls]
        self.assertNotIn(weather_module.GEOCODE_URL, urls)
        for url, kwargs in calls:
            params = kwargs["params"]
            lat = params.get("lat", params.get("latitude"))
            lon = params.get("lon", params.get("longitude"))
            self.assertEqual((lat, lon), (36.807, 10.182))          # ~100 m : la position exacte ne part pas telle quelle
        self.assertEqual((w["city"], w["latitude"], w["longitude"]), ("La Marsa", 36.807, 10.182))

    def test_reverse_geocoding_identifies_the_app_as_required_by_nominatim(self):
        calls = []
        with patch("closet.weather.requests.get", side_effect=router(calls)):
            get_weather(None, lat=36.8, lon=10.18)
        reverse_call = [c for c in calls if c[0] == weather_module.REVERSE_URL][0]
        self.assertIn("StudentLifeAI", reverse_call[1]["headers"]["User-Agent"])

    def test_weather_still_works_when_the_place_name_service_is_down(self):
        with patch("closet.weather.requests.get", side_effect=router([], reverse="down")):
            w = get_weather(None, lat=36.8, lon=10.18)
        self.assertEqual(w["city"], "Ma position")
        self.assertEqual(w["temp"], 17)

    def test_missing_daily_forecast_is_tolerated(self):
        only_current = {"current": FORECAST["current"]}
        with patch("closet.weather.requests.get", side_effect=router([], forecast=only_current)):
            w = get_weather("Tunis")
        self.assertEqual((w["temp_min"], w["temp_max"], w["rain_probability"]), (None, None, None))

    def test_unknown_city_and_forecast_failure_raise_weather_error(self):
        with patch("closet.weather.requests.get", return_value=FakeResponse({"results": None})):
            with self.assertRaises(WeatherError):
                get_weather("zzzz")
        with patch("closet.weather.requests.get", side_effect=requests.ConnectionError("x")):
            with self.assertRaises(WeatherError):
                get_weather(None, lat=36.8, lon=10.18)


# ------------------------------------------------------------------ API
def garment_photo(color=(200, 40, 40), blank=False):
    image = Image.new("RGB", (120, 160), (245, 245, 245))
    if not blank:
        ImageDraw.Draw(image).rectangle([30, 20, 90, 140], fill=color)
    import io
    buffer = io.BytesIO()
    image.save(buffer, "PNG")
    return SimpleUploadedFile("photo.png", buffer.getvalue(), content_type="image/png")


@override_settings(MEDIA_ROOT=MEDIA, MEDIA_URL="/media/", PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class OutfitApiTests(APITestCase):
    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(MEDIA, ignore_errors=True)
        super().tearDownClass()

    def setUp(self):
        users = get_user_model()
        self.user = users.objects.create_user(email="a@example.com", password="password123")
        self.other = users.objects.create_user(email="b@example.com", password="password123")
        self.client.force_authenticate(self.user)

    def make(self, owner=None, **fields):
        data = dict(item_type="T-shirt", category="Haut", color="Rouge", style="Casual")
        data.update(fields)
        return ClothingItem.objects.create(owner=owner or self.user, image=garment_photo(), **data)

    # ---- position
    def test_coordinates_are_used_instead_of_a_city_and_rounded(self):
        with patch("closet.views.get_weather", return_value=weather()) as mocked:
            response = self.client.get("/api/closet/items/outfit/?lat=36.806542&lon=10.181531&city=Sfax")
        self.assertEqual(response.status_code, 200, response.data)
        mocked.assert_called_once_with(None, lat=36.807, lon=10.182)

    def test_invalid_coordinates_are_refused(self):
        for query in ("lat=abc&lon=10", "lat=36.8", "lon=10.1", "lat=95&lon=10", "lat=36&lon=200", "lat=nan&lon=10"):
            with patch("closet.views.get_weather", return_value=weather()) as mocked:
                response = self.client.get(f"/api/closet/items/outfit/?{query}")
            self.assertEqual(response.status_code, 400, query)
            mocked.assert_not_called()

    # ---- style
    def test_response_reports_strict_style_and_the_gaps(self):
        self.make()
        with patch("closet.views.get_weather", return_value=weather()):
            data = self.client.get("/api/closet/items/outfit/?style=Formel&seed=1").data
        self.assertEqual((data["style"], data["strict"]), ("Formel", True))
        self.assertEqual(data["items"], [])
        self.assertIn("Haut", data["style_gaps"])

    def test_relaxed_parameter_allows_other_styles(self):
        self.make()
        self.make(item_type="Jean", category="Bas", color="Bleu")
        self.make(item_type="Baskets", category="Chaussures", color="Blanc")
        with patch("closet.views.get_weather", return_value=weather()):
            data = self.client.get("/api/closet/items/outfit/?style=Formel&relaxed=1&seed=1").data
        self.assertFalse(data["strict"])
        self.assertEqual(len(data["items"]), 3)
        self.assertEqual(data["style_gaps"], [])

    def test_no_style_means_not_strict(self):
        with patch("closet.views.get_weather", return_value=weather()):
            data = self.client.get("/api/closet/items/outfit/").data
        self.assertFalse(data["strict"])

  