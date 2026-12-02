"""Centralized configuration, paths, and economic constants for MarketPulse."""

from __future__ import annotations

import os
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
WAREHOUSE_DIR = DATA_DIR / "warehouse"
DUCKDB_PATH = Path(os.getenv("MARKETPULSE_DUCKDB_PATH", str(WAREHOUSE_DIR / "marketpulse.duckdb")))
if not DUCKDB_PATH.is_absolute():
    DUCKDB_PATH = ROOT_DIR / DUCKDB_PATH

SQL_DIR = ROOT_DIR / "sql"
ASSETS_DIR = ROOT_DIR / "assets"
CHARTS_DIR = ASSETS_DIR / "charts"
NOTEBOOKS_DIR = ROOT_DIR / "notebooks"
DOCS_DIR = ROOT_DIR / "docs"

DEFAULT_SEED = int(os.getenv("MARKETPULSE_SEED", "42"))
DEFAULT_N_CUSTOMERS = int(os.getenv("MARKETPULSE_N_CUSTOMERS", "6000"))
DEFAULT_N_ORDERS = int(os.getenv("MARKETPULSE_N_ORDERS", "42000"))

SLA_TARGET_MIN = 12.0
FREE_DELIVERY_THRESHOLD_INR = 199.0
PAYMENT_GATEWAY_RATE = 0.016

DELIVERY_FEE_BY_TIER = {"Tier-1": 29.0, "Tier-2": 25.0}
HANDLING_FEE_BY_TIER = {"Tier-1": 7.0, "Tier-2": 5.0}
RAIN_SURGE_FEE_INR = 20.0

START_DATE = "2025-12-01"
END_DATE = "2026-11-30"

CITY_METADATA = {
    "Bengaluru": {"tier": "Tier-1", "stores": 5, "rain_prob": 0.17, "fixed_cost_base": 520_000},
    "Mumbai": {"tier": "Tier-1", "stores": 4, "rain_prob": 0.22, "fixed_cost_base": 580_000},
    "Delhi-NCR": {"tier": "Tier-1", "stores": 4, "rain_prob": 0.09, "fixed_cost_base": 500_000},
    "Chennai": {"tier": "Tier-2", "stores": 3, "rain_prob": 0.14, "fixed_cost_base": 360_000},
    "Coimbatore": {"tier": "Tier-2", "stores": 2, "rain_prob": 0.12, "fixed_cost_base": 295_000},
}

CHANNEL_CAC_INR = {
    "Organic": 45.0,
    "Referral": 120.0,
    "Performance Ads": 265.0,
    "Deep-Discount Coupon": 340.0,
}
