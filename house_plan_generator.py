import os
import json
import logging
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import matplotlib.colors as mcolors
from dataclasses import dataclass, field
from typing import Optional
import google.generativeai as genai



logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)
log = logging.getLogger(__name__)




@dataclass
class Room:
    name: str
    zone: str
    x: float
    y: float
    width: float
    height: float
    adjacent_to: list[str] = field(default_factory=list)

    @property
    def x2(self) -> float:
        return self.x + self.width

    @property
    def y2(self) -> float:
        return self.y + self.height

    def overlaps(self, other: "Room", tolerance: float = 0.5) -> bool:
        """Return True if this room overlaps another (with small tolerance)."""
        return (
            self.x  < other.x2 - tolerance and
            self.x2 > other.x  + tolerance and
            self.y  < other.y2 - tolerance and
            self.y2 > other.y  + tolerance
        )


@dataclass
class FloorPlan:
    plot_width: float
    plot_height: float
    rooms: list[Room] = field(default_factory=list)



PLAN_PROMPT = """\
You are a professional architect, civil engineer, space planner, and Vastu consultant.

USER REQUIREMENTS:
{user_data}

VASTU RULES:
{vastu_rules}

{error_section}

TASK:
Generate a realistic residential floor plan strictly following ALL rules below.

RULES:
1.  Follow all Vastu rules provided.
2.  Rooms must NOT overlap each other.
3.  Every room must fit entirely within the plot (x >= 0, y >= 0,
    x+width <= plot.width, y+height <= plot.height).
4.  Kitchen must be adjacent to Dining Room.
5.  Living Room must be near the main entrance (North or East edge).
6.  Master Bedroom must be in the South-West zone.
7.  Bathrooms must NOT share walls with the Kitchen.
8.  Minimize wasted circulation space.
9.  Provide x, y, width, height for EVERY room.
10. Return ONLY a JSON object — no markdown, no explanation, no code fences.

OUTPUT FORMAT (follow exactly):
{{
  "plot": {{
    "width": <number>,
    "height": <number>
  }},
  "rooms": {{
    "<Room Name>": {{
      "zone": "<compass zone>",
      "x": <number>,
      "y": <number>,
      "width": <number>,
      "height": <number>,
      "adjacent_to": ["<Room Name>", ...]
    }}
  }}
}}
"""

ERROR_SECTION_TEMPLATE = """\
PREVIOUS ATTEMPT ERRORS (fix these in your new response):
{errors}
"""




class PlanValidator:

    """Validates a FloorPlan for structural and Vastu rule compliance."""

    def validate(self, plan: FloorPlan) -> list[str]:
        errors: list[str] = []
        errors.extend(self._check_boundaries(plan))
        errors.extend(self._check_overlaps(plan))
        errors.extend(self._check_adjacency(plan))
        errors.extend(self._check_bathroom_kitchen(plan))
        return errors



    def _check_boundaries(self, plan: FloorPlan) -> list[str]:
        errors = []
        for room in plan.rooms:
            if room.x < 0:
                errors.append(f"'{room.name}' x={room.x} is outside the left boundary.")
            if room.y < 0:
                errors.append(f"'{room.name}' y={room.y} is outside the bottom boundary.")
            if room.x2 > plan.plot_width:
                errors.append(
                    f"'{room.name}' right edge {room.x2} exceeds plot width {plan.plot_width}."
                )
            if room.y2 > plan.plot_height:
                errors.append(
                    f"'{room.name}' top edge {room.y2} exceeds plot height {plan.plot_height}."
                )
        return errors

    def _check_overlaps(self, plan: FloorPlan) -> list[str]:
        errors = []
        rooms = plan.rooms
        for i, r1 in enumerate(rooms):
            for r2 in rooms[i + 1:]:
                if r1.overlaps(r2):
                    errors.append(f"'{r1.name}' overlaps with '{r2.name}'.")
        return errors

    def _check_adjacency(self, plan: FloorPlan) -> list[str]:

        """Warn if Kitchen and Dining Room are not declared adjacent."""

        errors = []
        room_map = {r.name: r for r in plan.rooms}
        kitchen = room_map.get("Kitchen")
        dining  = room_map.get("Dining Room")
        if kitchen and dining:
            k_adj = "Dining Room" in kitchen.adjacent_to
            d_adj = "Kitchen"    in dining.adjacent_to
            if not (k_adj or d_adj):
                errors.append("Kitchen and Dining Room are not declared adjacent.")
        return errors

    def _check_bathroom_kitchen(self, plan: FloorPlan) -> list[str]:

        """Warn if any Bathroom shares a wall with the Kitchen."""

        errors = []
        room_map = {r.name: r for r in plan.rooms}
        kitchen = room_map.get("Kitchen")
        if not kitchen:
            return errors
        for room in plan.rooms:
            if "Bathroom" in room.name or "Toilet" in room.name:
                if self._shares_wall(kitchen, room):
                    errors.append(
                        f"'{room.name}' shares a wall with Kitchen — Vastu violation."
                    )
        return errors

    @staticmethod
    def _shares_wall(a: Room, b: Room, tol: float = 0.5) -> bool:
        x_touch = abs(a.x2 - b.x) < tol or abs(b.x2 - a.x) < tol
        y_touch = abs(a.y2 - b.y) < tol or abs(b.y2 - a.y) < tol
        x_overlap = a.x < b.x2 and a.x2 > b.x
        y_overlap = a.y < b.y2 and a.y2 > b.y
        return (x_touch and y_overlap) or (y_touch and x_overlap)




class PlanParser:

    """Converts raw Gemini JSON response into a FloorPlan object."""


    def parse(self, raw: dict) -> FloorPlan:
        plot  = raw["plot"]
        rooms = [
            Room(
                name=name,
                zone=data.get("zone", ""),
                x=float(data["x"]),
                y=float(data["y"]),
                width=float(data["width"]),
                height=float(data["height"]),
                adjacent_to=data.get("adjacent_to", []),
            )
            for name, data in raw["rooms"].items()
        ]
        return FloorPlan(
            plot_width=float(plot["width"]),
            plot_height=float(plot["height"]),
            rooms=rooms,
        )




ROOM_COLORS = {
    "Living Room":    "#AED6F1",
    "Master Bedroom": "#A9DFBF",
    "Bedroom":        "#D5F5E3",
    "Kitchen":        "#FAD7A0",
    "Dining Room":    "#FDEBD0",
    "Bathroom":       "#D2B4DE",
    "Toilet":         "#E8DAEF",
    "Pooja Room":     "#FADBD8",
    "Store":          "#D5D8DC",
    "Garage":         "#CCD1D1",
}
DEFAULT_COLOR = "#F9E79F"


class PlanVisualizer:

    """Renders a FloorPlan using matplotlib."""

    def show(self, plan: FloorPlan, title: str = "Floor Plan") -> None:
        fig, ax = plt.subplots(figsize=(10, 12))
        ax.set_xlim(0, plan.plot_width)
        ax.set_ylim(0, plan.plot_height)
        ax.set_aspect("equal")
        ax.set_title(title, fontsize=14, fontweight="bold", pad=12)
        ax.set_xlabel("Width (ft)")
        ax.set_ylabel("Height (ft)")
        ax.grid(True, linestyle="--", alpha=0.3)

        for room in plan.rooms:
            color = self._room_color(room.name)
            rect  = patches.Rectangle(
                (room.x, room.y), room.width, room.height,
                linewidth=1.5, edgecolor="#2C3E50",
                facecolor=color, alpha=0.75
            )
            ax.add_patch(rect)


            # Room label

            ax.text(
                room.x + room.width  / 2,
                room.y + room.height / 2,
                f"{room.name}\n({int(room.width)}×{int(room.height)})",
                ha="center", va="center",
                fontsize=7.5, fontweight="bold", color="#1A252F",
                wrap=True
            )


            ax.text(
                room.x + 0.4, room.y + room.height - 1.0,
                room.zone,
                fontsize=6, color="#566573", style="italic"
            )

        # Plot border
        border = patches.Rectangle(
            (0, 0), plan.plot_width, plan.plot_height,
            linewidth=3, edgecolor="#1A252F", facecolor="none"
        )
        ax.add_patch(border)

        # Legend
        handles = [
            patches.Patch(facecolor=self._room_color(r.name), edgecolor="#2C3E50", label=r.name)
            for r in plan.rooms
        ]
        ax.legend(handles=handles, loc="upper left", bbox_to_anchor=(1.01, 1),
                  borderaxespad=0, fontsize=8)

        plt.tight_layout()
        plt.show()

    def save(self, plan: FloorPlan, filepath: str, title: str = "Floor Plan") -> None:
        self.show(plan, title)          # reuse — caller may override
        plt.savefig(filepath, bbox_inches="tight", dpi=150)
        log.info("Floor plan saved to %s", filepath)

    @staticmethod
    def _room_color(name: str) -> str:
        for key, color in ROOM_COLORS.items():
            if key.lower() in name.lower():
                return color
        return DEFAULT_COLOR




class HousePlanGenerator:

    """
    Generates a Vastu-compliant floor plan using Google Gemini-API,
    validates it, and retries with error feedback if needed.
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        model_name: str = "gemini-2.5-flash",
        max_retries: int = 3,
        temperature: float = 0.3,
    ) -> None:
        resolved_key = api_key or os.getenv("GEMINI_API_KEY")
        if not resolved_key:
            raise ValueError(
                "Gemini API key not found. "
                "Pass api_key= or set the GEMINI_API_KEY environment variable."
            )
        genai.configure(api_key=resolved_key)
        self.model = genai.GenerativeModel(
            model_name,
            generation_config=genai.GenerationConfig(
                temperature=temperature,
                response_mime_type="application/json",   
            ),
        )
        self.max_retries = max_retries
        self.validator   = PlanValidator()
        self.parser      = PlanParser()
        self.visualizer  = PlanVisualizer()

   

    def generate(
        self,
        user_data: dict,
        vastu_rules: dict,
        visualize: bool = True,
    ) -> FloorPlan:
        
        """
        Generate and return a validated FloorPlan.
        Retries up to max_retries times, feeding errors back to the model.
        """
        prior_errors: list[str] = []

        for attempt in range(1, self.max_retries + 1):
            log.info("Attempt %d / %d ...", attempt, self.max_retries)

            raw  = self._call_api(user_data, vastu_rules, prior_errors)
            plan = self.parser.parse(raw)

            errors = self.validator.validate(plan)
            if not errors:
                log.info("Valid plan generated on attempt %d.", attempt)
                if visualize:
                    self.visualizer.show(plan, title="Vastu Floor Plan")
                return plan

            log.warning("Attempt %d produced %d error(s): %s", attempt, len(errors), errors)
            prior_errors = errors

        raise RuntimeError(
            f"Could not generate a valid floor plan after {self.max_retries} attempts.\n"
            f"Last errors: {prior_errors}"
        )

    

    def _call_api(
        self,
        user_data: dict,
        vastu_rules: dict,
        prior_errors: list[str],
    ) -> dict:
        error_section = (
            ERROR_SECTION_TEMPLATE.format(errors="\n".join(f"- {e}" for e in prior_errors))
            if prior_errors else ""
        )
        prompt = PLAN_PROMPT.format(
            user_data=json.dumps(user_data, indent=2),
            vastu_rules=json.dumps(vastu_rules, indent=2),
            error_section=error_section,
        )
        response = self.model.generate_content(prompt)
        return json.loads(response.text)       # mime_type=json → always valid JSON




if __name__ == "__main__":

    # ── Sample inputs ─────────────────────────────────────────────────────────
    user_data = {
        "plot_size":    "40x60 feet",
        "bhk":          "3BHK",
        "floors":       1,
        "facing":       "North",
        "family_size":  4,
        "requirements": [
            "1 Master Bedroom",
            "2 Bedrooms",
            "1 Kitchen",
            "1 Dining Room",
            "1 Living Room",
            "2 Bathrooms",
            "1 Pooja Room",
            "1 Store Room",
        ],
        "style": "Modern Indian"
    }

    vastu_rules = {
        "entrance":        "North or East",
        "living_room":     "North-East",
        "master_bedroom":  "South-West",
        "kitchen":         "South-East (Agni corner)",
        "pooja_room":      "North-East",
        "bathrooms":       "North-West or South-East",
        "store":           "South or West",
        "dining_room":     "West or adjacent to Kitchen",
        "stairs":          "South, West, or South-West",
        "avoid":           "Bathroom next to Kitchen or Pooja Room",
    }

    # ── Run ───────────────────────────────────────────────────────────────────
    generator = HousePlanGenerator(
        # api_key="your-key-here",   # or set GEMINI_API_KEY in environment
        max_retries=3,
        temperature=0.3,
    )

    try:
        plan = generator.generate(user_data, vastu_rules, visualize=True)
        print("\n✅ Floor Plan Generated Successfully!")
        print(f"   Plot  : {plan.plot_width} × {plan.plot_height} ft")
        print(f"   Rooms : {len(plan.rooms)}")
        for room in plan.rooms:
            print(
                f"   • {room.name:<20} zone={room.zone:<12} "
                f"@ ({room.x},{room.y})  {room.width}×{room.height} ft"
            )
    except RuntimeError as err:
        print(f"\n❌ Generation failed: {err}")