"""Legacy shim — import from ui/ instead."""

from ui.primitives import render_agent_status_chips, render_route_button as render_route_block
from ui.views.housing_listing import render_listing_card
from ui.views.career import render_internship_card
from ui.views.government import render_scholarship_card

__all__ = [
    "render_agent_status_chips",
    "render_route_block",
    "render_listing_card",
    "render_internship_card",
    "render_scholarship_card",
]
