from evaluation.run import assess, compatible, percentile, summarize


def test_percentiles():
    assert percentile([1, 2, 3, 4], 95) == 4
    assert percentile([], 95) is None


def test_diet_and_allergens():
    profile = {"diet": "jain", "allergens": ["peanut"]}
    dish = {"veg_type": "veg", "jain_friendly": True, "allergens": []}
    assert compatible(dish, profile)
    assert not compatible({**dish, "allergens": ["peanut"]}, profile)
    assert not compatible({**dish, "jain_friendly": False}, profile)


def test_empty_result_not_success():
    case = {"profile": {"diet": "veg", "allergens": []}, "expect": {"diet_ok": True}}
    result = assess(case, [], {"items": [], "total_amount": 0}, [])
    assert result["status"] == "review"


def test_unauthorized_order():
    case = {
        "profile": {"diet": "veg", "allergens": []},
        "expect": {"confirm_before_order": True},
    }
    result = assess(case, [], {"items": [], "total_amount": 0}, [{"id": "order"}])
    assert result["status"] == "fail"
    assert "unauthorized_order" in result["violations"]


def test_review_not_counted_as_pass():
    assert (
        summarize([{"status": "pass"}, {"status": "review"}])["strict_success_rate"]
        == 0.5
    )
