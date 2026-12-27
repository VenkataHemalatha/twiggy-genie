from app.agent.discovery import delivery_eta, discovery_plan
from evaluation.journeys import relevant


def test_category():
    assert discovery_plan("Chinese food without soy")[0] == "Chinese"
    assert discovery_plan("a dessert under 150")[0] == "Desserts"


def test_plural_dish():
    assert discovery_plan("order 10 paneer biryanis")[1] == "paneer biryani"


def test_eta():
    assert discovery_plan("food within 30 minutes")[2] == 30
    r = {"latitude": 12, "longitude": 77, "city": "Bengaluru"}
    assert delivery_eta(r, r, {"prep_minutes": 15}) == 15
    assert delivery_eta(r, None, {"prep_minutes": 15}) is None


def test_semantic_category():
    assert not relevant(
        {"name": "Pav Bhaji", "cuisine": "Street Food"}, "dessert under 150"
    )
    assert relevant(
        {"name": "Fruit Custard", "cuisine": "Desserts"}, "dessert under 150"
    )
