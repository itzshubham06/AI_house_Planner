"""
AI-House Plan Generator 
"""

import sys
import json
import io
from pathlib import Path

import streamlit as st
import matplotlib.pyplot as plt

# Make sure project root is on the path
sys.path.insert(0, str(Path(__file__).parent.parent))

from config import (
    GEMINI_API_KEY, MAX_RETRIES, TEMPERATURE,
    VASTU_RULES_FILE, SAMPLE_INPUTS_FILE, OUTPUTS_DIR
)
from house_plan_generator import HousePlanGenerator, PlanVisualizer

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Vastu House Plan Generator",
    page_icon="🏠",
    layout="wide",
)

# ── Load static data ──────────────────────────────────────────────────────────
@st.cache_data
def load_vastu_rules() -> dict:
    with open("Knowledge Base/vastu_rules.json") as f:
        return json.load(f)

@st.cache_data
def load_sample_inputs() -> list:
    with open("Knowledge Base/sample_input.json") as f:
        return json.load(f)["presets"]

vastu_rules   = load_vastu_rules()
sample_inputs = load_sample_inputs()


if "plan"   not in st.session_state: st.session_state.plan   = None
if "errors" not in st.session_state: st.session_state.errors = []

st.title("🏠 AI-House Plan Generator")
st.caption("Generate AI-powered, Vastu-compliant residential floor plans.")
st.divider()

with st.sidebar:
    st.header("⚙️ Configuration")

    api_key = st.text_input(
        "Gemini API Key",
        value=GEMINI_API_KEY,
        type="password",
        help="Your Google Gemini API key. Stored only for this session.",
    )

    st.subheader("📐 Plot & House Details")


    preset_labels = ["-- Custom --"] + [p["label"] for p in sample_inputs]
    preset_choice = st.selectbox("Load a Preset", preset_labels)
    preset_data   = {}
    if preset_choice != "-- Custom --":
        preset_data = next(p["data"] for p in sample_inputs if p["label"] == preset_choice)

    col1, col2 = st.columns(2)
    with col1:
        plot_width = st.number_input(
            "Plot Width (ft)", min_value=20, max_value=200,
            value=int(preset_data.get("plot_size", "40x60").split("x")[0]) if preset_data else 40
        )
    with col2:
        plot_height = st.number_input(
            "Plot Height (ft)", min_value=20, max_value=200,
            value=int(preset_data.get("plot_size", "40x60").split("x")[1].split()[0]) if preset_data else 60
        )

    bhk = st.selectbox(
        "BHK Type",
        ["1BHK", "2BHK", "3BHK", "4BHK"],
        index=["1BHK","2BHK","3BHK","4BHK"].index(preset_data.get("bhk","3BHK")) if preset_data else 2,
    )

    facing = st.selectbox(
        "Plot Facing Direction",
        ["North", "East", "South", "West",
         "North-East", "North-West", "South-East", "South-West"],
        index=["North","East","South","West","North-East","North-West","South-East","South-West"]
              .index(preset_data.get("facing","North")) if preset_data else 0,
    )

    family_size = st.slider(
        "Family Size", 1, 10,
        value=preset_data.get("family_size", 4) if preset_data else 4
    )

    style = st.selectbox(
        "Architectural Style",
        ["Modern Indian", "Traditional", "Modern", "Contemporary", "Minimalist"],
        index=0,
    )

    st.subheader("🛏️ Rooms Required")

    default_rooms = preset_data.get("requirements", [
        "1 Master Bedroom", "2 Bedrooms", "1 Kitchen",
        "1 Dining Room", "1 Living Room", "2 Bathrooms",
        "1 Pooja Room", "1 Store Room"
    ]) if preset_data else [
        "1 Master Bedroom", "2 Bedrooms", "1 Kitchen",
        "1 Dining Room", "1 Living Room", "2 Bathrooms",
        "1 Pooja Room", "1 Store Room"
    ]
    rooms_text = st.text_area(
        "One room per line (e.g. 2 Bedrooms)",
        value="\n".join(default_rooms),
        height=180,
    )

    st.subheader("🔧 Generator Settings")
    max_retries = st.slider("Max Retries", 1, 5, value=MAX_RETRIES)
    temperature = st.slider("Creativity (Temperature)", 0.0, 1.0,
                            value=TEMPERATURE, step=0.05)

    generate_btn = st.button("✨ Generate Floor Plan", use_container_width=True, type="primary")


left, right = st.columns([3, 2])

with left:
    st.subheader("🗺️ Floor Plan")

    if generate_btn:
        if not api_key:
            st.error("Please enter your Gemini API key in the sidebar.")
        else:
            user_data = {
                "plot_size":    f"{plot_width}x{plot_height} feet",
                "bhk":          bhk,
                "floors":       1,
                "facing":       facing,
                "family_size":  family_size,
                "requirements": [r.strip() for r in rooms_text.splitlines() if r.strip()],
                "style":        style,
            }

            with st.spinner("Generating your Vastu floor plan… this may take 15–30 seconds."):
                try:
                    generator = HousePlanGenerator(
                        api_key=api_key,
                        max_retries=max_retries,
                        temperature=temperature,
                    )
                    plan = generator.generate(user_data, vastu_rules, visualize=False)
                    st.session_state.plan   = plan
                    st.session_state.errors = []
                    st.success("✅ Floor plan generated successfully!")
                except RuntimeError as e:
                    st.session_state.errors = [str(e)]
                    st.error(f"Generation failed after {max_retries} retries.")
                except Exception as e:
                    st.error(f"Unexpected error: {e}")

    if st.session_state.plan:
        plan = st.session_state.plan
        viz  = PlanVisualizer()

        fig, ax = plt.subplots(figsize=(9, 11))
        ax.set_xlim(0, plan.plot_width)
        ax.set_ylim(0, plan.plot_height)
        ax.set_aspect("equal")
        ax.set_title(f"Vastu Floor Plan — {plot_width}×{plot_height} ft", fontsize=13, fontweight="bold")
        ax.set_xlabel("Width (ft)")
        ax.set_ylabel("Height (ft)")
        ax.grid(True, linestyle="--", alpha=0.3)

        import matplotlib.patches as patches
        for room in plan.rooms:
            color = viz._room_color(room.name)
            rect  = patches.Rectangle(
                (room.x, room.y), room.width, room.height,
                linewidth=1.5, edgecolor="#2C3E50", facecolor=color, alpha=0.75
            )
            ax.add_patch(rect)
            ax.text(
                room.x + room.width / 2, room.y + room.height / 2,
                f"{room.name}\n({int(room.width)}×{int(room.height)})",
                ha="center", va="center", fontsize=7.5, fontweight="bold", color="#1A252F"
            )
            ax.text(
                room.x + 0.4, room.y + room.height - 1.0,
                room.zone, fontsize=6, color="#566573", style="italic"
            )

        border = patches.Rectangle(
            (0, 0), plan.plot_width, plan.plot_height,
            linewidth=3, edgecolor="#1A252F", facecolor="none"
        )
        ax.add_patch(border)
        plt.tight_layout()
        st.pyplot(fig)

#download Button
        buf = io.BytesIO()
        fig.savefig(buf, format="png", bbox_inches="tight", dpi=150)
        buf.seek(0)
        st.download_button(
            "⬇️ Download Floor Plan (PNG)",
            data=buf,
            file_name="floor_plan.png",
            mime="image/png",
            use_container_width=True,
        )

    elif not generate_btn:
        st.info("Fill in your requirements in the sidebar and click **Generate Floor Plan**.")

with right:
    st.subheader("📋 Room Details")

    if st.session_state.plan:
        plan = st.session_state.plan
        for room in plan.rooms:
            with st.expander(f"🏠 {room.name}"):
                col_a, col_b = st.columns(2)
                col_a.metric("Width",  f"{room.width} ft")
                col_b.metric("Height", f"{room.height} ft")
                st.write(f"**Zone:** {room.zone}")
                st.write(f"**Position:** ({room.x}, {room.y})")
                if room.adjacent_to:
                    st.write(f"**Adjacent to:** {', '.join(room.adjacent_to)}")

    st.subheader("📖 Vastu Rules Applied")
    with st.expander("View all Vastu rules"):
        for rule in vastu_rules.get("general_rules", []):
            st.write(f"• {rule}")

    if st.session_state.errors:
        st.subheader("⚠️ Errors")
        for err in st.session_state.errors:
            st.error(err)

st.divider()
st.caption("Powered by Gemini API · Built with Streamlit | Developed by - @Shubham Kale")