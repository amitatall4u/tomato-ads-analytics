# M1 Ambiguity Log

- **Gross GMV (items_value_inr) vs. Net GMV (items_value_inr - discount_inr):** Primary headline GMV is locked to delivered orders using items_value_inr so order volume/merchandise scale is stable, while net_gmv_inr / gmv_net is tracked alongside it so promo leakage is explicit in M4 decomposition.
- **CTR denominator (impressions vs. viewable_impressions):** CTR uses total impressions as the denominator. viewable_impressions is retained as a separate diagnostic field rather than swapped into CTR so historical comparability stays intact.
- **Attribution & status locks:** Defaults enforce status = delivered, 7-day post-click attribution, same restaurant_id matching, and NULLIF division-by-zero protection.
