#### Credit Card Optimization Engine
##   optimization logic using linear programming (PuLP).
##

import pulp

import config.constants as const
from utilities import canonical, get_cards_table, load_txns

##    This is the main API to run credit card optimization to maximize rewards.
#
#    Argumentss:
#        txn_df: Transaction DataFrame or filename
#        entity_level: Aggregation level ('ALL', 'DEPT_NAME', 'DIV_NAME')
#        hyper_override: Dict to override default hyperparameters
#        top_n: Number of top individual cards to return
#
#    Returns:
#        Dictionary with optimization results:
#        - Z: Net value ($)
#        - y: Primary card
#        - x: Category assignments {category: card}
#        - g: Gross rewards ($)
#        - details: Full optimization details
##       - top_cards: (if top_n) Top individual card rankings


def run_optimization(txn_df, entity_level="ALL", hyper_override=None, top_n=None):
    cards = get_cards_table()

    hyper = dict(const.DEFAULT_HYPER)
    if hyper_override:
        hyper.update(hyper_override)

    tx = load_txns(txn_df, entity_level)
    g = tx.groupby(["ENTITY", "MODEL_CAT"])["MERCHANDISE_AMT"].sum().reset_index()
    agg = {
        e: dict(zip(sub["MODEL_CAT"], sub["MERCHANDISE_AMT"]))
        for e, sub in g.groupby("ENTITY")
    }

    # Helper function to format result
    def to_app_shape(res):
        if res.get("status") != "Optimal":
            return {"Z": 0.0, "y": None, "x": {}, "g": 0.0, "details": res}
        Z = round(res["summary"]["net_value_$"], 2)
        gval = round(res["summary"]["gross_rewards_$"], 2)
        y = res.get("primary_card")
        x = res["assign"]
        out = {"Z": Z, "y": y, "x": x, "g": gval}
        out["details"] = res
        return out

    # Run optimization for each entity
    results = {
        ent: to_app_shape(solve_one(sp, cards, hyper)) for ent, sp in agg.items()
    }

    # If only one entity, return single object
    if len(results) == 1:
        single = next(iter(results.values()))
    else:
        single = results

    # Add top_n cards if requested
    if top_n and isinstance(single, dict) and "details" in single:
        if single["details"].get("status") == "Optimal":
            single["top_cards"] = calculate_top_cards(
                single["details"].get("by_category", []), cards, top_n
            )

    return single


## This is the solver for one entity.
# Arguments:
#     spend: Dict {category: amount}
#     cards: Dict of card data from get_cards_table()
#     hyper: Hyperparameters dict
# Returns:
##     Dictionary with optimization results


def solve_one(spend, cards, hyper):
    # Normalize spend dict
    spend = {canonical(k): float(v) for k, v in spend.items() if float(v) != 0.0}
    cats = list(spend.keys())

    # Filter cards by fee cap
    cap = hyper.get("fee_cap_per")
    pool = [c for c in cards if (cap is None or float(cards[c].get("fee", 0.0)) <= cap)]
    if not pool:
        return {"status": "no eligible cards"}

    # Build allow mask (pruning low-value card-category pairs)
    allow = {c: {k: 1 for k in cats} for c in pool}
    thr = float(hyper.get("min_cbpd_dollars", 0.0) or 0.0)

    # Helper to get point value
    def val(c):
        pv = cards[c].get("point_value")
        if pv is not None:
            return pv
        return const.POINT_VAL.get(cards[c].get("program", ""), 0.01)

    # Helper to get multiplier for card-category pair
    def mult(c, k):
        cat = canonical(k)
        rate = cards[c]["rate"]
        if cat in rate:
            return rate[cat]
        if "all_other" in rate:
            return rate["all_other"]
        raise KeyError(
            f'Card "{c}" missing multiplier for "{cat}" and no all_other set.'
        )

    # Apply threshold pruning
    if thr > 0:
        for c in pool:
            v = val(c)
            for k in cats:
                if mult(c, k) * v < thr:
                    allow[c][k] = 0

    # Check feasibility
    for k in cats:
        if all(allow[c][k] == 0 for c in pool):
            return {
                "status": "infeasible",
                "reason": f'no eligible card for category "{k}" after filters',
            }

    # Build LP model
    m = pulp.LpProblem("opt", pulp.LpMaximize)
    x = pulp.LpVariable.dicts("x", (pool, cats), 0, 1, cat="Binary")
    y = pulp.LpVariable.dicts("y", pool, 0, 1, cat="Binary")

    # Apply allow mask
    for c in pool:
        for k in cats:
            if allow[c][k] == 0:
                x[c][k].upBound = 0

    # Objective: maximize (rewards - fees)
    gross_rewards = pulp.lpSum(
        spend[k] * mult(c, k) * val(c) * x[c][k] for c in pool for k in cats
    )
    fees_total = pulp.lpSum(float(cards[c].get("fee", 0.0)) * y[c] for c in pool)
    m += gross_rewards - fees_total

    # Constraints
    # 1. Each category assigned to exactly one card
    for k in cats:
        m += pulp.lpSum(x[c][k] for c in pool) == 1

    # 2. Card must be selected if any category assigned to it
    for c in pool:
        for k in cats:
            m += x[c][k] <= y[c]

    # 3. Max number of cards
    m += pulp.lpSum(y[c] for c in pool) <= hyper.get("M", 3)

    # 4. Total fee cap
    if hyper.get("fee_cap_total"):
        m += pulp.lpSum(
            float(cards[c].get("fee", 0.0)) * y[c] for c in pool
        ) <= hyper.get("fee_cap_total")

    # Solve
    status = m.solve(pulp.PULP_CBC_CMD(msg=False))
    if pulp.LpStatus[status] != "Optimal":
        return {"status": pulp.LpStatus[status]}

    # Extract solution
    chosen = [c for c in pool if y[c].value() > 0.5]
    assign = {k: max(pool, key=lambda c: x[c][k].value()) for k in cats}
    gross = float(pulp.value(gross_rewards) or 0.0)
    total_fees = float(pulp.value(fees_total) or 0.0)
    net = gross - total_fees

    # Build category details
    cat_rows = []
    contrib_by_card = {c: 0.0 for c in chosen}
    for k in cats:
        c = assign[k]
        gr = spend[k] * mult(c, k) * val(c)
        cat_rows.append(
            {
                "category": k,
                "assigned_card": c,
                "spend": spend[k],
                "multiplier": mult(c, k),
                "point_value": val(c),
                "gross_return_$": gr,
            }
        )
        if c in contrib_by_card:
            contrib_by_card[c] += gr

    # Determine primary card (highest contribution)
    primary = (
        max(contrib_by_card, key=contrib_by_card.get)
        if contrib_by_card
        else (chosen[0] if chosen else None)
    )

    return {
        "status": "Optimal",
        "cards": [{"card": c, "fee": float(cards[c].get("fee", 0.0))} for c in chosen],
        "assign": assign,
        "summary": {
            "gross_rewards_$": round(gross, 2),
            "total_fees_$": round(total_fees, 2),
            "net_value_$": round(net, 2),
            "effective_cashback_pct": round(
                100 * (net / sum(spend.values()) if spend else 0.0), 3
            ),
        },
        "by_category": cat_rows,
        "primary_card": primary,
    }


## This function calculates top N cards by individual performance.
# Returns what each card would earn if used alone for all spending.
# Arguments:
#     by_category: List of category spending details
#     cards: Dictionary of card data
#     top_n: Number of top cards to return
# Returns:
#     List of dictionarys: [{card, fee, gross_return_$}, ...]


def calculate_top_cards(by_category, cards, top_n):
    all_card_gross = {}

    for c in cards.keys():
        gross = 0.0
        for r in by_category:
            cat = r.get("category")
            spend_amt = float(r.get("spend", 0.0) or 0.0)

            try:
                # Get multiplier
                cat_norm = canonical(cat)
                rate = cards[c]["rate"]
                multv = rate.get(cat_norm, rate.get("all_other", 1.0))

                # Get point value
                pv = cards[c].get("point_value")
                if pv is None:
                    pv = const.POINT_VAL.get(cards[c].get("program", ""), 0.01)

                gross += spend_amt * multv * pv
            except Exception:
                gross += 0.0

        all_card_gross[c] = gross

    # Rank and return top N
    ranked = sorted(all_card_gross.items(), key=lambda kv: kv[1], reverse=True)
    top = []
    for c, g in ranked[: max(1, top_n)]:
        top.append(
            {
                "card": c,
                "fee": float(cards[c].get("fee", 0.0)),
                "gross_return_$": round(g, 2),
            }
        )

    return top
