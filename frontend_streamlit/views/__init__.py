"""Domain views — re-export from ui.views for modular layout."""

from ui.views.academic import render_academic_tab
from ui.views.career import render_career_tab
from ui.views.finance import render_finance_tab
from ui.views.government import render_government_tab
from ui.views.housing import render_housing_tab
from ui.views.travel import render_travel_tab

__all__ = [
    "render_housing_tab",
    "render_career_tab",
    "render_academic_tab",
    "render_government_tab",
    "render_finance_tab",
    "render_travel_tab",
]
