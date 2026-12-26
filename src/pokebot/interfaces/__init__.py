"""Human-Facing Interfaces — Companion Web Cockpit, 11-Chapter Doc Site & Portals."""

from .companion_web import CompanionAppState, CompanionWebServer
from .pipeline_guide import generate_pipeline_html
from .site_builder import generate_factory_hub_html
from .training_portal import generate_training_dashboard_html
from .visual_review import generate_visual_review_html

__all__ = [
    "CompanionAppState",
    "CompanionWebServer",
    "generate_factory_hub_html",
    "generate_pipeline_html",
    "generate_training_dashboard_html",
    "generate_visual_review_html",
]
