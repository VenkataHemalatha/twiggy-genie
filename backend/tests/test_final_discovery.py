from app.agent.final_discovery import conflict, meal_query


def test_meal_query():
    assert meal_query("get me a light Jain lunch") == ""
    assert meal_query("vegetarian dinner without dairy") == ""
    assert meal_query("chicken biryani for two") == "chicken biryani"
    assert meal_query("order 10 paneer biryanis") == "paneer biryani"
    assert meal_query("Chinese food") is None


def test_conflict():
    assert conflict("egg fried rice please", {"egg"}) == "egg"
    assert conflict("prawn curry", {"shellfish"}) == "shellfish"
    assert conflict("egg fried rice please", set()) is None
