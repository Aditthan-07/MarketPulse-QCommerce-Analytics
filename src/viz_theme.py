"""Consistent publication-grade visual theme for MarketPulse charts."""

from __future__ import annotations

import matplotlib.pyplot as plt

PALETTE = {
    "navy": "#0F172A",
    "slate": "#334155",
    "muted": "#64748B",
    "teal": "#0D9488",
    "emerald": "#10B981",
    "amber": "#F59E0B",
    "rose": "#E11D48",
    "indigo": "#4F46E5",
    "sky": "#0284C7",
    "bg": "#FFFFFF",
    "grid": "#E2E8F0",
}

CHANNEL_COLORS = {
    "Organic": PALETTE["emerald"],
    "Referral": PALETTE["sky"],
    "Performance Ads": PALETTE["amber"],
    "Deep-Discount Coupon": PALETTE["rose"],
}


def apply_marketpulse_theme() -> None:
    """Apply clean matplotlib styling across notebooks and generated infographics."""
    plt.rcParams.update(
        {
            "figure.facecolor": PALETTE["bg"],
            "axes.facecolor": PALETTE["bg"],
            "axes.edgecolor": PALETTE["grid"],
            "axes.linewidth": 0.9,
            "axes.grid": True,
            "grid.color": PALETTE["grid"],
            "grid.linestyle": "--",
            "grid.linewidth": 0.6,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.titlesize": 12,
            "axes.titleweight": "bold",
            "axes.labelsize": 10,
            "xtick.labelsize": 9,
            "ytick.labelsize": 9,
            "legend.frameon": False,
            "font.family": "DejaVu Sans",
        }
    )
