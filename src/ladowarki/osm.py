"""Model stacji ładowania i zamiana tagów OpenStreetMap na ten model."""
import re
from dataclasses import astuple, dataclass, fields

# Tag OSM -> nazwa złącza używana w projekcie
SOCKET_TAGS = {
    "socket:type2": "Type2",
    "socket:type2_cable": "Type2",
    "socket:type2_combo": "CCS",
    "socket:chademo": "CHAdeMO",
}


@dataclass
class ChargingStation:
    id: int
    nazwa: str
    operator: str
    dzielnica: str
    lat: float
    lon: float
    liczba_punktow: int
    moc_kw: float
    zlacza: str
    dostep_24h: int

    @classmethod
    def column_names(cls) -> list[str]:
        return [f.name for f in fields(cls)]

    def as_row(self) -> tuple:
        return astuple(self)


def max_power_kw(tags: dict) -> float:
    """Największa moc z tagów typu 'socket:type2_combo:output' = '50 kW'."""
    values = [
        float(number)
        for key, value in tags.items()
        if key.endswith(":output")
        for number in re.findall(r"\d+(?:\.\d+)?", str(value))
    ]
    return max(values, default=0.0)


def connectors(tags: dict) -> str:
    """Lista złączy w postaci 'CCS;Type2' (bez powtórzeń, w stałej kolejności)."""
    names = dict.fromkeys(name for tag, name in SOCKET_TAGS.items() if tag in tags)
    return ";".join(names)


def capacity(tags: dict) -> int:
    """Liczba punktów ładowania; brak tagu oznacza co najmniej jeden punkt."""
    match = re.match(r"\d+", str(tags.get("capacity", "")))
    return int(match.group()) if match else 1


def station_from_tags(station_id: int, tags: dict, lat: float, lon: float) -> ChargingStation:
    return ChargingStation(
        id=station_id,
        nazwa=tags.get("name") or tags.get("brand") or tags.get("operator") or f"Stacja {station_id}",
        operator=tags.get("operator") or tags.get("network") or "nieznany",
        dzielnica=tags.get("addr:suburb", ""),
        lat=round(lat, 6),
        lon=round(lon, 6),
        liczba_punktow=capacity(tags),
        moc_kw=max_power_kw(tags),
        zlacza=connectors(tags),
        dostep_24h=int(tags.get("opening_hours") == "24/7"),
    )
