"""
tests/test_validator.py
Run with:  python -m pytest tests/
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest
from house_plan_generator import Room, FloorPlan, PlanValidator, PlanParser


# ── Fixtures ──────────────────────────────────────────────────────────────────

def make_plan(*rooms: Room, w=40, h=60) -> FloorPlan:
    return FloorPlan(plot_width=w, plot_height=h, rooms=list(rooms))


# ── PlanValidator: boundary checks ────────────────────────────────────────────

class TestBoundaryChecks:
    def test_valid_room_no_errors(self):
        room = Room("Living Room", "North-East", 0, 0, 15, 16)
        errors = PlanValidator().validate(make_plan(room))
        assert errors == []

    def test_room_exceeds_right(self):
        room = Room("Living Room", "North-East", 35, 0, 10, 10)  # 35+10=45 > 40
        errors = PlanValidator().validate(make_plan(room))
        assert any("right edge" in e for e in errors)

    def test_room_exceeds_top(self):
        room = Room("Living Room", "North-East", 0, 55, 10, 10)  # 55+10=65 > 60
        errors = PlanValidator().validate(make_plan(room))
        assert any("top edge" in e for e in errors)

    def test_room_negative_x(self):
        room = Room("Kitchen", "South-East", -2, 0, 10, 10)
        errors = PlanValidator().validate(make_plan(room))
        assert any("left boundary" in e for e in errors)


# ── PlanValidator: overlap checks ─────────────────────────────────────────────

class TestOverlapChecks:
    def test_no_overlap(self):
        r1 = Room("Living Room", "NE", 0,  0, 15, 16)
        r2 = Room("Kitchen",     "SE", 15, 0, 10, 12)
        errors = PlanValidator().validate(make_plan(r1, r2))
        assert not any("overlap" in e for e in errors)

    def test_clear_overlap(self):
        r1 = Room("Living Room", "NE", 0, 0, 20, 20)
        r2 = Room("Kitchen",     "SE", 10, 10, 15, 15)  # clearly overlaps
        errors = PlanValidator().validate(make_plan(r1, r2))
        assert any("overlap" in e for e in errors)

    def test_touching_walls_not_overlap(self):
        r1 = Room("Living Room", "NE", 0,  0, 15, 20)
        r2 = Room("Bedroom",     "SW", 15, 0, 15, 20)  # share wall at x=15
        errors = PlanValidator().validate(make_plan(r1, r2))
        assert not any("overlap" in e for e in errors)


# ── PlanValidator: Vastu checks ───────────────────────────────────────────────

class TestVastuChecks:
    def test_kitchen_dining_not_adjacent_flagged(self):
        kitchen = Room("Kitchen",     "SE", 0,  0, 10, 10, adjacent_to=[])
        dining  = Room("Dining Room", "W",  10, 0, 10, 10, adjacent_to=[])
        errors  = PlanValidator().validate(make_plan(kitchen, dining))
        assert any("adjacent" in e.lower() for e in errors)

    def test_kitchen_dining_adjacent_ok(self):
        kitchen = Room("Kitchen",     "SE", 0,  0, 10, 10, adjacent_to=["Dining Room"])
        dining  = Room("Dining Room", "W",  10, 0, 10, 10, adjacent_to=["Kitchen"])
        errors  = PlanValidator().validate(make_plan(kitchen, dining))
        assert not any("adjacent" in e.lower() for e in errors)

    def test_bathroom_sharing_wall_with_kitchen(self):
        kitchen  = Room("Kitchen",  "SE", 0,  0, 10, 10)
        bathroom = Room("Bathroom", "NW", 10, 0, 8,  10)  # shares wall at x=10
        errors   = PlanValidator().validate(make_plan(kitchen, bathroom))
        assert any("wall" in e.lower() for e in errors)


# ── PlanParser ────────────────────────────────────────────────────────────────

class TestPlanParser:
    SAMPLE_JSON = {
        "plot": {"width": 40, "height": 60},
        "rooms": {
            "Living Room": {
                "zone": "North-East", "x": 0, "y": 20,
                "width": 15, "height": 16, "adjacent_to": ["Dining Room"]
            },
            "Kitchen": {
                "zone": "South-East", "x": 15, "y": 0,
                "width": 10, "height": 12, "adjacent_to": ["Dining Room"]
            }
        }
    }

    def test_parse_plot_dimensions(self):
        plan = PlanParser().parse(self.SAMPLE_JSON)
        assert plan.plot_width  == 40
        assert plan.plot_height == 60

    def test_parse_room_count(self):
        plan = PlanParser().parse(self.SAMPLE_JSON)
        assert len(plan.rooms) == 2

    def test_parse_room_fields(self):
        plan  = PlanParser().parse(self.SAMPLE_JSON)
        living = next(r for r in plan.rooms if r.name == "Living Room")
        assert living.x      == 0
        assert living.y      == 20
        assert living.width  == 15
        assert living.height == 16
        assert living.zone   == "North-East"
        assert "Dining Room" in living.adjacent_to

    def test_parse_room_x2_y2(self):
        plan  = PlanParser().parse(self.SAMPLE_JSON)
        kitchen = next(r for r in plan.rooms if r.name == "Kitchen")
        assert kitchen.x2 == 25   # 15 + 10
        assert kitchen.y2 == 12   # 0  + 12