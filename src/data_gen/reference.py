"""Generate reference tables: dark_stores, skus, and customers."""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.config import CHANNEL_CAC_INR, CITY_METADATA

ZONE_TYPES = ["Residential Dense", "Tech Corridor", "Commercial CBD", "Suburban"]

SKU_CATALOG_BY_CATEGORY = {
    "Fresh Produce": [
        ("Farm Tomato 500g", 34, 0.28, 48, 0.052),
        ("Red Onion 1kg", 48, 0.24, 168, 0.028),
        ("Baby Spinach 250g", 45, 0.34, 36, 0.068),
        ("Robusta Banana 6pcs", 42, 0.26, 60, 0.055),
        ("Coriander Bunch 100g", 20, 0.40, 24, 0.075),
        ("Ooty Carrot 500g", 38, 0.27, 96, 0.036),
        ("Tender Coconut 1pc", 55, 0.25, 72, 0.040),
        ("Green Chilli 100g", 18, 0.36, 72, 0.042),
        ("Hass Avocado 1pc", 149, 0.33, 60, 0.058),
        ("Shimla Apple 4pcs", 165, 0.26, 144, 0.030),
        ("English Cucumber 500g", 36, 0.29, 72, 0.044),
        ("Button Mushroom 200g", 58, 0.32, 36, 0.065),
        ("Sweet Corn 2pcs", 44, 0.30, 72, 0.045),
        ("Pomegranate 500g", 125, 0.27, 120, 0.032),
        ("Curry Leaves 50g", 15, 0.42, 36, 0.070),
        ("Hydroponic Lettuce 200g", 89, 0.35, 48, 0.062),
        ("Alphonso Mango Pack", 240, 0.29, 72, 0.048),
        ("Ginger 200g", 35, 0.28, 168, 0.025),
        ("Garlic 200g", 46, 0.26, 240, 0.020),
        ("Watermelon Kiran 1pc", 85, 0.25, 96, 0.038),
    ],
    "Dairy & Bread": [
        ("Toned Milk 500ml", 29, 0.11, 36, 0.022),
        ("Full Cream Milk 1L", 68, 0.12, 48, 0.024),
        ("Classic Curd Cup 400g", 42, 0.18, 96, 0.028),
        ("Malai Paneer 200g", 92, 0.22, 120, 0.032),
        ("Salted Butter 100g", 58, 0.16, 720, 0.008),
        ("Brown Bread 400g", 50, 0.22, 72, 0.042),
        ("Multigrain Loaf 400g", 65, 0.25, 72, 0.045),
        ("Cheddar Cheese Slices 200g", 135, 0.20, 1080, 0.009),
        ("Greek Yogurt Blueberry 90g", 60, 0.28, 144, 0.030),
        ("Farm Fresh Eggs 6pcs", 54, 0.19, 168, 0.026),
        ("Cold Coffee Bottle 200ml", 45, 0.24, 360, 0.012),
        ("Buttermilk Spiced 200ml", 20, 0.25, 168, 0.018),
        ("Sourdough Artisan Loaf", 145, 0.31, 48, 0.052),
        ("Ghee Cow Pure 500ml", 345, 0.17, 2160, 0.004),
        ("Almond Milk Unsweetened 1L", 220, 0.26, 1440, 0.008),
        ("Burger Buns 4pcs", 40, 0.24, 96, 0.036),
        ("Fresh Cream 250ml", 72, 0.20, 360, 0.015),
        ("Probiotic Drink Pack 5x65ml", 90, 0.22, 240, 0.018),
        ("Mozzarella Shredded 200g", 130, 0.23, 720, 0.012),
        ("Croissant Butter 2pcs", 95, 0.32, 48, 0.048),
    ],
    "Snacks & Beverages": [
        ("Classic Salted Chips 90g", 50, 0.24, 2160, 0.004),
        ("Masala Peanuts 150g", 45, 0.26, 2160, 0.004),
        ("Dark Chocolate Bar 100g", 160, 0.28, 2880, 0.003),
        ("Cola Zero Can 330ml", 40, 0.22, 4320, 0.002),
        ("Sparkling Water 500ml", 60, 0.27, 4320, 0.002),
        ("Roasted Makhana Peri-Peri 60g", 110, 0.34, 2160, 0.004),
        ("Filter Coffee Decoction 200ml", 115, 0.29, 1440, 0.005),
        ("Energy Drink 250ml", 125, 0.26, 4320, 0.002),
        ("Butter Murukku 200g", 85, 0.30, 1440, 0.006),
        ("Protein Bar Choco Almond 50g", 120, 0.33, 2880, 0.003),
        ("Mango Juice Tetra 1L", 110, 0.23, 2880, 0.004),
        ("Nacho Cheese Tortillas 150g", 90, 0.27, 2160, 0.004),
        ("Green Tea Honey Lemon 25bags", 165, 0.31, 4320, 0.002),
        ("Cashew Roasted Salted 100g", 175, 0.25, 2160, 0.004),
        ("Biscuit Digestive Pack 400g", 95, 0.22, 2880, 0.003),
        ("Instant Popcorn Butter 90g", 40, 0.29, 2880, 0.003),
        ("Electrolyte Drink 500ml", 55, 0.26, 3600, 0.002),
        ("Oat Cookies 150g", 85, 0.28, 2160, 0.004),
        ("Cold Brew Can 250ml", 110, 0.32, 2160, 0.004),
        ("Trail Mix Berries 150g", 195, 0.30, 2160, 0.004),
    ],
    "Staples & Pantry": [
        ("Sona Masoori Rice 5kg", 340, 0.14, 4320, 0.002),
        ("Chakki Fresh Atta 5kg", 265, 0.15, 2160, 0.004),
        ("Toor Dal Unpolished 1kg", 175, 0.16, 4320, 0.002),
        ("Cold-Pressed Gingelly Oil 1L", 390, 0.19, 4320, 0.002),
        ("Sunflower Cooking Oil 1L", 155, 0.13, 4320, 0.002),
        ("Iodized Crystal Salt 1kg", 28, 0.21, 4320, 0.001),
        ("Turmeric Powder 200g", 68, 0.27, 4320, 0.002),
        ("Idli Dosa Batter 1kg", 78, 0.26, 96, 0.032),
        ("Rolled Oats 1kg", 195, 0.25, 4320, 0.002),
        ("Organic Honey 500g", 295, 0.29, 4320, 0.002),
        ("Basmati Classic 1kg", 145, 0.18, 4320, 0.002),
        ("Peanut Butter Creamy 340g", 185, 0.27, 4320, 0.002),
        ("Instant Noodles 4-Pack", 60, 0.19, 4320, 0.002),
        ("Pasta Penne 500g", 130, 0.24, 4320, 0.002),
        ("Garam Masala 100g", 88, 0.31, 4320, 0.002),
        ("Filter Coffee Powder 250g", 160, 0.25, 2880, 0.003),
        ("Sugar Sulphurless 1kg", 58, 0.12, 4320, 0.002),
        ("Poha Thick 500g", 48, 0.20, 2880, 0.003),
        ("Soy Sauce 200ml", 75, 0.28, 4320, 0.002),
        ("Tomato Ketchup 500g", 115, 0.23, 4320, 0.002),
    ],
    "Personal Care": [
        ("Sunscreen SPF50 Gel 50g", 399, 0.36, 4320, 0.001),
        ("Gentle Face Wash 100ml", 225, 0.34, 4320, 0.001),
        ("Herbal Shampoo 340ml", 260, 0.30, 4320, 0.001),
        ("Toothpaste Fresh Gel 150g", 110, 0.26, 4320, 0.001),
        ("Body Wash Citrus 250ml", 215, 0.33, 4320, 0.001),
        ("Deodorant Spray 150ml", 230, 0.32, 4320, 0.001),
        ("Hand Sanitizer 100ml", 55, 0.35, 4320, 0.001),
        ("Moisturizing Lotion 200ml", 240, 0.31, 4320, 0.001),
        ("Lip Balm Berry 4.5g", 150, 0.38, 4320, 0.001),
        ("Wet Wipes Pack 72pcs", 165, 0.34, 4320, 0.002),
        ("Razor Cartridge 2pcs", 285, 0.29, 4320, 0.001),
        ("Cotton Pads 100pcs", 120, 0.37, 4320, 0.001),
        ("Micellar Water 125ml", 199, 0.35, 4320, 0.001),
        ("Hair Serum Argan 50ml", 295, 0.36, 4320, 0.001),
        ("Antiseptic Liquid 250ml", 140, 0.24, 4320, 0.001),
        ("Bandage Strips 20pcs", 65, 0.32, 4320, 0.001),
        ("Laundry Detergent Liquid 1L", 235, 0.22, 4320, 0.002),
        ("Dishwash Gel 500ml", 125, 0.25, 4320, 0.002),
        ("Garbage Bags Medium 30pcs", 95, 0.35, 4320, 0.001),
        ("Kitchen Paper Towels 2-Roll", 145, 0.29, 4320, 0.002),
    ],
    "Instant & Frozen": [
        ("Vanilla Ice Cream Tub 700ml", 210, 0.28, 720, 0.018),
        ("Choco Cone Pack 4pcs", 160, 0.27, 720, 0.018),
        ("Frozen Green Peas 500g", 115, 0.25, 1440, 0.010),
        ("Veg Momos Frozen 10pcs", 155, 0.31, 720, 0.016),
        ("Chicken Nuggets 300g", 245, 0.29, 720, 0.018),
        ("French Fries Classic 425g", 135, 0.26, 1440, 0.012),
        ("Ready-to-Eat Paneer Meal", 140, 0.30, 1440, 0.008),
        ("Malabar Parotta 5pcs", 95, 0.28, 720, 0.015),
        ("Frozen Sweet Corn 500g", 110, 0.26, 1440, 0.010),
        ("Chocolate Gelato Cup 125ml", 135, 0.33, 720, 0.018),
        ("Cheese Corn Nuggets 250g", 165, 0.30, 720, 0.016),
        ("Cold Brew Ice Cubes Pack", 99, 0.36, 720, 0.015),
        ("Frozen Pizza Margherita", 249, 0.31, 720, 0.016),
        ("Mango Sorbet Stick", 65, 0.32, 720, 0.018),
        ("Mini Samosa Frozen 12pcs", 145, 0.31, 720, 0.015),
        ("Masala Oats Cup 55g", 45, 0.29, 2880, 0.004),
        ("Cup Noodles Spicy 70g", 55, 0.27, 2880, 0.004),
        ("Frozen Edamame Pods 400g", 220, 0.32, 1440, 0.012),
        ("Kulfi Malai Stick 2pcs", 90, 0.31, 720, 0.018),
        ("Garlic Bread Frozen 200g", 125, 0.30, 720, 0.016),
    ],
}


def generate_dark_stores(rng: np.random.Generator) -> pd.DataFrame:
    """Create 18 dark stores across 5 Indian cities with realistic fixed cost profiles."""
    rows = []
    city_codes = {
        "Bengaluru": "BLR",
        "Mumbai": "MUM",
        "Delhi-NCR": "DEL",
        "Chennai": "CHE",
        "Coimbatore": "CBE",
    }
    for city, meta in CITY_METADATA.items():
        code = city_codes[city]
        for idx in range(1, meta["stores"] + 1):
            store_age = int(rng.integers(3, 28))
            zone = ZONE_TYPES[(idx - 1) % len(ZONE_TYPES)]
            zone_rent_mult = {
                "Commercial CBD": 1.18,
                "Tech Corridor": 1.12,
                "Residential Dense": 1.00,
                "Suburban": 0.86,
            }[zone]
            fixed_cost = round(meta["fixed_cost_base"] * zone_rent_mult * rng.uniform(0.95, 1.06), -2)
            daily_cap = int(rng.integers(140, 230) if meta["tier"] == "Tier-1" else rng.integers(105, 170))
            fleet_size = int(max(12, round(daily_cap * 0.16)))
            rows.append(
                {
                    "store_id": f"DS-{code}-{idx:02d}",
                    "city": city,
                    "city_tier": meta["tier"],
                    "zone_type": zone,
                    "store_age_months": store_age,
                    "monthly_fixed_cost": float(fixed_cost),
                    "daily_capacity_orders": daily_cap,
                    "rider_fleet_size": fleet_size,
                }
            )
    return pd.DataFrame(rows)


def generate_skus() -> pd.DataFrame:
    """Create the 120-SKU catalog across 6 quick-commerce categories."""
    rows = []
    sku_counter = 1
    for category, items in SKU_CATALOG_BY_CATEGORY.items():
        for name, mrp, margin_pct, shelf_life_hr, spoilage_rate in items:
            unit_cogs = round(mrp * (1.0 - margin_pct), 2)
            rows.append(
                {
                    "sku_id": f"SKU-{sku_counter:04d}",
                    "sku_name": name,
                    "category": category,
                    "mrp": float(mrp),
                    "unit_cogs": float(unit_cogs),
                    "gross_margin_pct": round((mrp - unit_cogs) / mrp, 4),
                    "is_perishable": bool(shelf_life_hr <= 1440),
                    "shelf_life_hours": int(shelf_life_hr),
                    "spoilage_rate": float(spoilage_rate),
                }
            )
            sku_counter += 1
    return pd.DataFrame(rows)


def generate_customers(
    rng: np.random.Generator,
    n_customers: int,
    stores_df: pd.DataFrame,
) -> pd.DataFrame:
    """Create customers assigned to cities, acquisition channels, and signup cohorts."""
    cities = list(CITY_METADATA.keys())
    city_weights = np.array([0.30, 0.25, 0.22, 0.14, 0.09])
    channels = ["Organic", "Referral", "Performance Ads", "Deep-Discount Coupon"]
    channel_weights = np.array([0.34, 0.18, 0.28, 0.20])

    # Cohorts from 2025-12 through 2026-09 so every cohort has >=2 follow-up months
    cohort_months = pd.date_range("2025-12-01", "2026-09-01", freq="MS").strftime("%Y-%m").tolist()
    cohort_weights = np.linspace(1.3, 0.8, len(cohort_months))
    cohort_weights = cohort_weights / cohort_weights.sum()

    tier_map = stores_df.set_index("city")["city_tier"].to_dict()

    chosen_cities = rng.choice(cities, size=n_customers, p=city_weights)
    chosen_channels = rng.choice(channels, size=n_customers, p=channel_weights)
    chosen_cohorts = rng.choice(cohort_months, size=n_customers, p=cohort_weights)

    rows = []
    for i in range(n_customers):
        ch = str(chosen_channels[i])
        city = str(chosen_cities[i])
        cac = round(CHANNEL_CAC_INR[ch] * rng.uniform(0.90, 1.12), 2)
        rows.append(
            {
                "customer_id": f"CUST-{i + 1:05d}",
                "city": city,
                "city_tier": tier_map[city],
                "acquisition_channel": ch,
                "cohort_month": str(chosen_cohorts[i]),
                "cac_inr": float(cac),
            }
        )
    return pd.DataFrame(rows)
