# Data Dictionary

All raw CSVs reside in `data/raw/`, analytical Parquet tables in `data/processed/`, and the unified SQL warehouse in `data/warehouse/marketpulse.duckdb`.

---

## 1. `dark_stores` (18 rows)
| Column | Type | Description |
| :--- | :--- | :--- |
| `store_id` | `VARCHAR` | Primary key (`DS-BLR-01`, etc.) |
| `city` | `VARCHAR` | `Bengaluru`, `Mumbai`, `Delhi-NCR`, `Chennai`, `Coimbatore` |
| `city_tier` | `VARCHAR` | `Tier-1` or `Tier-2` |
| `zone_type` | `VARCHAR` | `Tech Corridor`, `Residential Dense`, `Commercial CBD`, `Suburban` |
| `store_age_months` | `INTEGER` | Operating tenure at end of analysis window |
| `monthly_fixed_cost` | `DOUBLE` | Rent, dark-store pickers, utilities, cold storage (INR/month) |
| `daily_capacity_orders` | `INTEGER` | Design throughput capacity before picker congestion |
| `rider_fleet_size` | `INTEGER` | Assigned active riders for the store |

## 2. `skus` (120 rows)
| Column | Type | Description |
| :--- | :--- | :--- |
| `sku_id` | `VARCHAR` | Primary key (`SKU-0001` .. `SKU-0120`) |
| `sku_name` | `VARCHAR` | Product name |
| `category` | `VARCHAR` | `Fresh Produce`, `Dairy & Bread`, `Snacks & Beverages`, `Staples & Pantry`, `Personal Care`, `Instant & Frozen` |
| `mrp` | `DOUBLE` | Maximum Retail Price (INR) |
| `unit_cogs` | `DOUBLE` | Wholesale procurement cost (INR) |
| `gross_margin_pct` | `DOUBLE` | `(mrp - unit_cogs) / mrp` |
| `is_perishable` | `BOOLEAN` | Whether SKU experiences shelf-life spoilage |
| `shelf_life_hours` | `INTEGER` | Shelf life (`24`–`4320` hours) |
| `spoilage_rate` | `DOUBLE` | Baseline shrinkage fraction allocated per unit |

## 3. `customers` (6,000 rows)
| Column | Type | Description |
| :--- | :--- | :--- |
| `customer_id` | `VARCHAR` | Primary key (`CUST-00001` ..) |
| `city` | `VARCHAR` | Primary ordering city |
| `city_tier` | `VARCHAR` | `Tier-1` or `Tier-2` |
| `acquisition_channel` | `VARCHAR` | `Organic`, `Referral`, `Performance Ads`, `Deep-Discount Coupon` |
| `cohort_month` | `VARCHAR` | Signup month (`YYYY-MM`) |
| `cac_inr` | `DOUBLE` | Customer acquisition cost (INR) |

## 4. `orders` (42,000 rows)
| Column | Type | Description |
| :--- | :--- | :--- |
| `order_id` | `VARCHAR` | Primary key (`ORD-000001` ..) |
| `customer_id` | `VARCHAR` | Foreign key → `customers` |
| `store_id` | `VARCHAR` | Foreign key → `dark_stores` |
| `order_ts` | `TIMESTAMP` | Order placement timestamp |
| `order_month` | `VARCHAR` | `YYYY-MM` |
| `weather_condition` | `VARCHAR` | `Clear`, `Cloudy`, `Rain`, `Heavy Rain` |
| `is_peak_hour` | `BOOLEAN` | `18:00–22:00` or `08:00–10:30` rush window |
| `distance_km` | `DOUBLE` | Last-mile distance (`0.4`–`3.5` km) |
| `gmv_mrp` | `DOUBLE` | Sum of line-item MRP |
| `item_discount` | `DOUBLE` | Sum of line-item discounts |
| `net_item_revenue` | `DOUBLE` | `gmv_mrp - item_discount` |
| `delivery_fee` | `DOUBLE` | Customer delivery charge |
| `rain_surge_fee` | `DOUBLE` | Weather surcharge |
| `handling_fee` | `DOUBLE` | Platform handling fee |
| `net_revenue` | `DOUBLE` | `net_item_revenue + delivery_fee + rain_surge_fee + handling_fee` |
| `cogs` | `DOUBLE` | Sum of line-item wholesale cost |
| `spoilage_alloc` | `DOUBLE` | Allocated perishable shrinkage cost |
| `cm1` | `DOUBLE` | `net_revenue - cogs - spoilage_alloc` |
| `rider_payout` | `DOUBLE` | Delivery partner payout |
| `packaging_cost` | `DOUBLE` | Bag + cold-pack cost |
| `payment_gateway_fee` | `DOUBLE` | `1.6%` of `net_revenue` |
| `cm2` | `DOUBLE` | `cm1 - rider_payout - packaging_cost - payment_gateway_fee` |
| `store_overhead_alloc` | `DOUBLE` | Allocated dark-store fixed cost |
| `cm3` | `DOUBLE` | `cm2 - store_overhead_alloc` |
| `pick_pack_min` | `DOUBLE` | Dark-store picking & packing time (min) |
| `rider_wait_min` | `DOUBLE` | Rider assignment & dispatch wait (min) |
| `transit_min` | `DOUBLE` | Rider travel time (min) |
| `total_delivery_min` | `DOUBLE` | `pick_pack_min + rider_wait_min + transit_min` |
| `sla_breached` | `BOOLEAN` | `total_delivery_min > 12.0` |

## 5. `order_items`
| Column | Type | Description |
| :--- | :--- | :--- |
| `order_id` | `VARCHAR` | Foreign key → `orders` |
| `sku_id` | `VARCHAR` | Foreign key → `skus` |
| `quantity` | `INTEGER` | Units ordered (`>= 1`) |
| `line_mrp` | `DOUBLE` | `quantity * mrp` |
| `line_discount` | `DOUBLE` | Discount applied on line |
| `line_net_revenue` | `DOUBLE` | `line_mrp - line_discount` |
| `line_cogs` | `DOUBLE` | `quantity * unit_cogs` |
| `line_spoilage_alloc` | `DOUBLE` | `line_cogs * spoilage_rate` |

## 6. `store_inventory_daily`
| Column | Type | Description |
| :--- | :--- | :--- |
| `date` | `DATE` | Calendar date |
| `store_id` | `VARCHAR` | Foreign key → `dark_stores` |
| `category` | `VARCHAR` | SKU category |
| `opening_units` | `INTEGER` | Starting inventory units |
| `sold_units` | `INTEGER` | Units fulfilled |
| `spoiled_units` | `INTEGER` | Expired/damaged units written off |
| `stockout_events` | `INTEGER` | Unfulfilled demand incidents |
| `spoilage_loss_inr` | `DOUBLE` | Financial write-off (INR) |

## 7. `ab_experiments` (8,000 rows)
| Column | Type | Description |
| :--- | :--- | :--- |
| `session_id` | `VARCHAR` | Unique checkout session (`SESS-00001` ..) |
| `customer_id` | `VARCHAR` | Customer identifier |
| `city_tier` | `VARCHAR` | `Tier-1` or `Tier-2` |
| `variant` | `VARCHAR` | `control_199` vs. `treatment_299` |
| `converted` | `BOOLEAN` | Whether session placed an order |
| `net_item_revenue` | `DOUBLE` | Basket value (`0.0` if abandoned) |
| `delivery_fee` | `DOUBLE` | Fee charged (`0.0` if abandoned) |
| `cm2_inr` | `DOUBLE` | Realized CM2 (`0.0` if abandoned) |
