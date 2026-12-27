from algorithms.astar import astar
from data.cities import cities


def test_cities_dataset_contains_major_cities():
    for name in ("Casablanca", "Rabat", "Tangier", "Marrakech", "Fes", "Agadir"):
        assert name in cities
        city = cities[name]
        assert -90 <= city.lat <= 90
        assert -180 <= city.lon <= 180


def test_astar_finds_valid_route_casablanca_to_rabat():
    result = astar("Casablanca", "Rabat")
    assert result is not None
    assert result["path"][0] == "Casablanca"
    assert result["path"][-1] == "Rabat"
    assert result["distance"] > 0
    assert "Casablanca" in result["visited"]
    assert "Rabat" in result["visited"]


def test_astar_same_city_returns_zero_distance():
    result = astar("Rabat", "Rabat")
    assert result is not None
    assert result["path"] == ["Rabat"]
    assert result["distance"] == 0


def test_astar_finds_cross_country_route():
    result = astar("Tangier", "Agadir")
    assert result is not None
    assert result["path"][0] == "Tangier"
    assert result["path"][-1] == "Agadir"
    assert len(result["path"]) >= 2
    assert result["distance"] > 500
