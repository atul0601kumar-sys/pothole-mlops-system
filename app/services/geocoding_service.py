import logging
from typing import Any

import requests

from app.config import get_settings

logger = logging.getLogger(__name__)


class GeocodingService:
    def __init__(self):
        self.settings = get_settings()

    def reverse_geocode(self, latitude: float | None, longitude: float | None) -> dict[str, Any]:
        if latitude is None or longitude is None:
            return {}
        provider = self.settings.geocoding_provider.strip().lower()
        try:
            if provider == "google" and self.settings.google_maps_api_key:
                return self._reverse_geocode_google(latitude, longitude)
            return self._reverse_geocode_osm(latitude, longitude)
        except Exception as exc:
            logger.warning("Reverse geocoding failed for %s,%s: %s", latitude, longitude, exc)
            return {}

    def _reverse_geocode_osm(self, latitude: float, longitude: float) -> dict[str, Any]:
        response = requests.get(
            "https://nominatim.openstreetmap.org/reverse",
            params={
                "lat": latitude,
                "lon": longitude,
                "format": "jsonv2",
                "addressdetails": 1,
            },
            headers={"User-Agent": self.settings.geocoding_user_agent},
            timeout=self.settings.geocoding_timeout_seconds,
        )
        response.raise_for_status()
        payload = response.json()
        address = payload.get("address", {})
        return {
            "road_name": address.get("road") or address.get("pedestrian") or payload.get("name"),
            "area_name": address.get("suburb") or address.get("neighbourhood") or address.get("county"),
            "city": address.get("city") or address.get("town") or address.get("village"),
            "state": address.get("state"),
            "country": address.get("country"),
            "pincode": address.get("postcode"),
        }

    def _reverse_geocode_google(self, latitude: float, longitude: float) -> dict[str, Any]:
        response = requests.get(
            "https://maps.googleapis.com/maps/api/geocode/json",
            params={"latlng": f"{latitude},{longitude}", "key": self.settings.google_maps_api_key},
            timeout=self.settings.geocoding_timeout_seconds,
        )
        response.raise_for_status()
        payload = response.json()
        if not payload.get("results"):
            return {}
        components = payload["results"][0].get("address_components", [])
        parsed: dict[str, Any] = {}
        for component in components:
            types = set(component.get("types", []))
            if "route" in types:
                parsed["road_name"] = component.get("long_name")
            elif "sublocality" in types or "neighborhood" in types:
                parsed["area_name"] = component.get("long_name")
            elif "locality" in types:
                parsed["city"] = component.get("long_name")
            elif "administrative_area_level_1" in types:
                parsed["state"] = component.get("long_name")
            elif "country" in types:
                parsed["country"] = component.get("long_name")
            elif "postal_code" in types:
                parsed["pincode"] = component.get("long_name")
        return parsed


geocoding_service = GeocodingService()
