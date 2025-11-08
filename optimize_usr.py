# ---------------------------------------------------------
# Credit Card Cash Back Optimizer
# ---------------------------------------------------------
# Goal: choose up to M cards and assign each spend category to exactly one card
# so that (estimated rewards in $) − (annual fees) is maximized.
#
# Return shape expected by the app:
#   {"Z": <net_value_$>, "y": <primary_card>, "x": {cat: card, ...}, "g": <gross_rewards_$>}
# Plus: a "details" field with full results for debugging/UI if needed.
# ---------------------------------------------------------

import os
import pandas as pd
import pulp
import warnings
from utils import get_data_path, load_carddata, load_cat_map

# ======= File paths (local dev defaults) =======
DELAWARE_CSV = get_data_path("delaware_sample.csv")   # transactions 

# Diagnostics
WRITE_WIDE_PREVIEW = False
PRINT_WIDE_PREVIEW = False

# ======= Config =======
ENTITY_LEVEL = 'DEPT_NAME'   # set to 'ALL' to treat the whole DF as one user

hyper = {
    'M': 3,                    # max cards in wallet
    'fee_cap_per': None,       # e.g., 95
    'fee_cap_total': None,     # e.g., 300
    'min_cbpd_dollars': 0.0    # prune (card,category) if multiplier*point_value < threshold
}

# ======= Program point valuations ($/pt) =======
point_val = {'UR': 0.010, 'MR': 0.006, 'CAP1': 0.010, 'BILT': 0.0125, 'CASH': 0.010}

# ======= Canonical categories =======
CANONICAL_CATS = [
    'all_other','dining','entertainment','ev_charging','gas','groceries',
    'gym','phone_plans','portal_flights','portal_hotels','salon',
    'streaming','transit','travel'
]

CATEGORY_ALIAS = {
    'other':'all_other','allother':'all_other','all other':'all_other','everything':'all_other',
    'phoneplans':'phone_plans','evcharging':'ev_charging',
    'portalflights':'portal_flights','portal flight':'portal_flights','portalflghts':'portal_flights','flightsportal':'portal_flights',
    'portalhotels':'portal_hotels','portal hotel':'portal_hotels','portalhotelscars':'portal_hotels',
    'portal_hotels_cars':'portal_hotels','hotelportal':'portal_hotels',
}

def canonical(cat):
    if pd.isna(cat): return 'all_other'
    s = str(cat).strip().lower().replace(' ', '').replace('-', '').replace('/', '')
    return CATEGORY_ALIAS.get(s, s if s in CANONICAL_CATS else 'all_other')

# ======= Delaware to model category map =======
cat_map = {
    # Dining
    'Eating Places Restaurants':'dining','Fast Food Restaurants':'dining','Caterers':'dining',
    'Bar Lounge Disco Nightclub Tavern-Alcoholic Drinks':'dining',
    # Groceries
    'Grocery Stores Supermarkets':'groceries','Misc Food Store-Convenience Mrkt Splty Vendng Macs':'groceries',
    'Bakeries':'groceries','Candy Nut Confectionery Stores':'groceries','Dairy Products Stores':'groceries',
    'Drug Stores Pharmacies':'groceries','Drugs Drup Proprietaries And Druggists Supplies':'groceries',
    # Gas/Transit
    'Service Stations With Or Without Ancillary Service':'gas','Fuel Dispenser Automated':'gas',
    'Bridge And Road Fees Tolls':'transit','Parking Lots And Garages':'transit',
    'Railroads - Freight':'transit','Transportation Services Not Elsewhere Classified':'transit',
    # Travel
    'Airline':'travel','Travel':'travel','Car Rental':'travel','Lodging':'travel',
    'Campgrounds And Trailer Parks':'travel','Tourist Attractions And Exhibits':'travel',
    # Entertainment
    'Amusement Parks Carnivals Circus Fortune Tellers':'entertainment','Movie Theaters':'entertainment',
    'Bowling Alleys':'entertainment','Golf Courses-Public':'entertainment',
    'Aquariums Dolphinariums And Seaquariums':'entertainment','Dance Halls Schools And Studios':'entertainment',
    'Bands Orchestras Misc Entrtnrs-Not Elswhr Clas':'entertainment',
    # Fitness/Health
    'Health And Beauty Spas':'gym','Barber And Beauty Shops':'salon','Florists':'all_other',
    # Utilities/Telecom
    'Telecom Incl Prepaid-Recurring Phone Svcs':'phone_plans','Utlts-Elctrc Gas Heating Oil Sanitary Water':'all_other',
    # Portals/Online & catch-all
    'Large Digital Goods Merchant':'all_other','Applications - Excludes Games':'all_other','Media- BooksMoviesMusic':'all_other',
    'Book Stores':'all_other','Advertising Services':'all_other','Hardware Stores':'all_other','Department Stores':'all_other',
}

REQUIRED_CARD_COLS = {'card_name','issuer','annual_fee','category','multiplier','point_value'}
PROGRAM_BY_ISSUER = {
    'chase':'UR','jpmorgan chase':'UR','american express':'MR','amex':'MR','capital one':'CAP1',
    'wells fargo':'CASH','bilt':'BILT','us bank':'CASH','citi':'CASH','citibank':'CASH',
    'bank of america':'CASH','boa':'CASH','discover':'CASH'
}

def _entity_series(df, level):
    if isinstance(level, str) and level.strip().lower() == 'all':
        return pd.Series(['ALL_USERS'] * len(df), name='ENTITY')
    if level in df.columns:
        return df[level].rename('ENTITY')
    raise KeyError(f"ENTITY_LEVEL '{level}' not found in transactions: {list(df.columns)}")

def _infer_program(row):
    if 'program' in row and pd.notnull(row['program']) and str(row['program']).strip():
        return str(row['program']).strip().upper()
    issuer = str(row.get('issuer','')).strip().lower()
    return PROGRAM_BY_ISSUER.get(issuer, 'CASH')

def _inject_all_other_if_missing(df_cards):
    have = set(df_cards.loc[df_cards['category']=='all_other','card_name'])
    all_cards = set(df_cards['card_name'])
    missing = sorted(all_cards - have)
    if not missing: return df_cards
    base = (df_cards[df_cards['card_name'].isin(missing)]
            .sort_values('card_name').drop_duplicates(subset=['card_name']).copy())
    base['category'] = 'all_other'
    base['multiplier'] = 1.0
    return pd.concat([df_cards, base], ignore_index=True)

def load_cards_from_csv(path_or_df):
    if isinstance(path_or_df, str):
        df = pd.read_csv(path_or_df)
        card_csv_path = path_or_df
    else:
        df = path_or_df.copy()
        # when caller provided a DataFrame, there is no on-disk CSV path to reference
        card_csv_path = None

    df.columns = [c.strip().lower() for c in df.columns]
    missing = REQUIRED_CARD_COLS - set(df.columns)
    if missing:
        raise ValueError(f"Card CSV missing columns: {sorted(missing)}")

    for c in ('annual_fee','point_value','multiplier'):
        df[c] = (df[c].astype(str).str.replace(',','',regex=False)
                 .replace({'':'None','nan':'None'}).replace('None', None)).astype(float)

    df['category'] = df['category'].map(canonical)
    df['program']  = df['program'].astype(str).str.strip().str.upper() if 'program' in df.columns else df.apply(_infer_program, axis=1)
    df = _inject_all_other_if_missing(df)

    cards_local = {}
    for card, sub in df.groupby('card_name', sort=True):
        rate = dict(zip(sub['category'], sub['multiplier'].fillna(1.0)))
        cards_local[card] = {
            'program': sub['program'].iloc[0],
            'fee': float(sub['annual_fee'].iloc[0] or 0.0),
            'point_value': float(sub['point_value'].iloc[0]) if pd.notnull(sub['point_value'].iloc[0]) else None,
            'rate': rate,
        }

    if WRITE_WIDE_PREVIEW or PRINT_WIDE_PREVIEW:
        base = df[['card_name','issuer','annual_fee','point_value','program','category','multiplier']].copy()
        wide = base.pivot_table(
            index=['card_name','issuer','annual_fee','point_value','program'],
            columns='category', values='multiplier', aggfunc='max'
        ).reset_index()
        for c in CANONICAL_CATS:
            if c not in wide.columns: wide[c] = 1.0
        wide = wide[['card_name','issuer','annual_fee','point_value','program'] + CANONICAL_CATS]
        wide[CANONICAL_CATS] = wide[CANONICAL_CATS].fillna(1.0)
        sus = wide.loc[wide['all_other'] > 5, ['card_name','all_other']]
        if not sus.empty:
            warnings.warn(f"Suspicious all_other multipliers:\n{sus}")
        if WRITE_WIDE_PREVIEW and card_csv_path:
            root,_ = os.path.splitext(card_csv_path)
            out = f"{root}_WIDE_PREVIEW.csv"
            wide.to_csv(out, index=False)
            print(f"[Derived artifact] WIDE preview written: {out}")
        if PRINT_WIDE_PREVIEW:
            print("\n[Derived artifact] WIDE preview (head):")
            print(wide.head(10).to_string(index=False))

    return cards_local

def load_txns(path_or_df):
    df = pd.read_csv(path_or_df) if isinstance(path_or_df, str) else path_or_df.copy()
    df['MERCHANDISE_AMT'] = df['MERCHANDISE_AMT'].astype(str).str.replace(',','',regex=False).astype(float)
    # Choose mapping: if this looks like the Delaware dataset, use the JSON-based cat_map
    try:
        if isinstance(path_or_df, str) and os.path.abspath(path_or_df) == os.path.abspath(DELAWARE_CSV):
            mapping = load_cat_map()
        else:
            cols_up = [c.upper() for c in df.columns]
            if 'DEPT_NAME' in cols_up or 'DIV_NAME' in cols_up:
                mapping = load_cat_map()
            else:
                mapping = cat_map
    except Exception:
        mapping = cat_map

    df['MODEL_CAT'] = df['CAT_DESCR'].map(mapping).fillna('all_other').map(canonical)
    df['ENTITY'] = _entity_series(df, ENTITY_LEVEL)
    return df[['ENTITY','MODEL_CAT','MERCHANDISE_AMT']]

def agg_entity(df):
    g = df.groupby(['ENTITY','MODEL_CAT'])['MERCHANDISE_AMT'].sum().reset_index()
    return {e: dict(zip(sub['MODEL_CAT'], sub['MERCHANDISE_AMT'])) for e, sub in g.groupby('ENTITY')}

# ======= Helpers used by solver =======
cards = {}

def fee(c): return cards[c]['fee']
def val(c):
    pv = cards[c].get('point_value')
    if pv is not None: return pv
    return point_val.get(cards[c].get('program',''), 0.01)
def mult(c, k):
    cat = canonical(k); rate = cards[c]['rate']
    if cat in rate: return rate[cat]
    if 'all_other' in rate: return rate['all_other']
    raise KeyError(f'Card "{c}" missing multiplier for "{cat}" and no all_other set.')

# ======= Solver =======
def solve_one(spend):
    spend = {canonical(k): float(v) for k,v in spend.items() if float(v) != 0.0}
    cats = list(spend.keys())
    cap = hyper.get('fee_cap_per')
    pool = [c for c in cards if (cap is None or fee(c) <= cap)]
    if not pool: return {'status':'no eligible cards'}

    allow = {c: {k:1 for k in cats} for c in pool}
    thr = float(hyper.get('min_cbpd_dollars', 0.0) or 0.0)
    if thr > 0:
        for c in pool:
            v = val(c)
            for k in cats:
                if mult(c,k)*v < thr: allow[c][k] = 0

    for k in cats:
        if all(allow[c][k]==0 for c in pool):
            return {'status':'infeasible','reason':f'no eligible card for category "{k}" after filters'}

    m = pulp.LpProblem('opt', pulp.LpMaximize)
    x = pulp.LpVariable.dicts('x',(pool,cats),0,1,cat='Binary')
    y = pulp.LpVariable.dicts('y',pool,0,1,cat='Binary')

    for c in pool:
        for k in cats:
            if allow[c][k]==0: x[c][k].upBound = 0

    gross_rewards = pulp.lpSum(spend[k]*mult(c,k)*val(c)*x[c][k] for c in pool for k in cats)
    fees_total   = pulp.lpSum(fee(c)*y[c] for c in pool)
    m += gross_rewards - fees_total

    for k in cats: m += pulp.lpSum(x[c][k] for c in pool) == 1
    for c in pool:
        for k in cats: m += x[c][k] <= y[c]
    m += pulp.lpSum(y[c] for c in pool) <= hyper['M']
    if hyper['fee_cap_total']:
        m += pulp.lpSum(fee(c)*y[c] for c in pool) <= hyper['fee_cap_total']

    status = m.solve(pulp.PULP_CBC_CMD(msg=False))
    if pulp.LpStatus[status] != 'Optimal':
        return {'status': pulp.LpStatus[status]}

    chosen = [c for c in pool if y[c].value() > 0.5]
    assign = {k: max(pool, key=lambda c: x[c][k].value()) for k in cats}
    gross = float(pulp.value(gross_rewards) or 0.0)
    total_fees = float(pulp.value(fees_total) or 0.0)
    net = gross - total_fees
    eff_cb = net / sum(spend.values()) if spend else 0.0

    cat_rows = []
    contrib_by_card = {c: 0.0 for c in chosen}
    for k in cats:
        c = assign[k]
        gr = spend[k]*mult(c,k)*val(c)
        cat_rows.append({
            'category': k, 'assigned_card': c, 'spend': spend[k],
            'multiplier': mult(c,k), 'point_value': val(c), 'gross_return_$': gr,
        })
        if c in contrib_by_card: contrib_by_card[c] += gr

    # "primary" card = card with highest gross contribution
    primary = max(contrib_by_card, key=contrib_by_card.get) if contrib_by_card else (chosen[0] if chosen else None)

    return {
        'status': 'Optimal',
        'cards': [{'card': c, 'fee': fee(c)} for c in chosen],
        'assign': assign,
        'summary': {
            'gross_rewards_$': round(gross, 2),
            'total_fees_$': round(total_fees, 2),
            'net_value_$': round(net, 2),
            'effective_cashback_pct': round(100 * eff_cb, 3),
        },
        'by_category': cat_rows,
        'primary_card': primary,
    }


# ======= Pure / non-mutating solver helpers =======
def _solve_one_pure(spend, cards_local, hyper_local):
    """Pure version of solve_one that uses passed in cards and hyper parameters and
    does not rely on module globals. Returns same shaped dict as `solve_one`.
    """
    # normalize spend dict
    spend = {canonical(k): float(v) for k, v in spend.items() if float(v) != 0.0}
    cats = list(spend.keys())
    cap = hyper_local.get('fee_cap_per')
    pool = [c for c in cards_local if (cap is None or float(cards_local[c].get('fee', 0.0)) <= cap)]
    if not pool:
        return {'status': 'no eligible cards'}

    # allow mask
    allow = {c: {k: 1 for k in cats} for c in pool}
    thr = float(hyper_local.get('min_cbpd_dollars', 0.0) or 0.0)
    def _val_local(c):
        pv = cards_local[c].get('point_value')
        if pv is not None: return pv
        return point_val.get(cards_local[c].get('program',''), 0.01)
    def _mult_local(c, k):
        cat = canonical(k); rate = cards_local[c]['rate']
        if cat in rate: return rate[cat]
        if 'all_other' in rate: return rate['all_other']
        raise KeyError(f'Card "{c}" missing multiplier for "{cat}" and no all_other set.')

    if thr > 0:
        for c in pool:
            v = _val_local(c)
            for k in cats:
                if _mult_local(c, k) * v < thr:
                    allow[c][k] = 0

    for k in cats:
        if all(allow[c][k] == 0 for c in pool):
            return {'status': 'infeasible', 'reason': f'no eligible card for category "{k}" after filters'}

    m = pulp.LpProblem('opt', pulp.LpMaximize)
    x = pulp.LpVariable.dicts('x', (pool, cats), 0, 1, cat='Binary')
    y = pulp.LpVariable.dicts('y', pool, 0, 1, cat='Binary')

    for c in pool:
        for k in cats:
            if allow[c][k] == 0:
                x[c][k].upBound = 0

    gross_rewards = pulp.lpSum(spend[k] * _mult_local(c, k) * _val_local(c) * x[c][k] for c in pool for k in cats)
    fees_total = pulp.lpSum(float(cards_local[c].get('fee', 0.0)) * y[c] for c in pool)
    m += gross_rewards - fees_total

    for k in cats: m += pulp.lpSum(x[c][k] for c in pool) == 1
    for c in pool:
        for k in cats: m += x[c][k] <= y[c]
    m += pulp.lpSum(y[c] for c in pool) <= hyper_local.get('M', 3)
    if hyper_local.get('fee_cap_total'):
        m += pulp.lpSum(float(cards_local[c].get('fee', 0.0)) * y[c] for c in pool) <= hyper_local.get('fee_cap_total')

    status = m.solve(pulp.PULP_CBC_CMD(msg=False))
    if pulp.LpStatus[status] != 'Optimal':
        return {'status': pulp.LpStatus[status]}

    chosen = [c for c in pool if y[c].value() > 0.5]
    assign = {k: max(pool, key=lambda c: x[c][k].value()) for k in cats}
    gross = float(pulp.value(gross_rewards) or 0.0)
    total_fees = float(pulp.value(fees_total) or 0.0)
    net = gross - total_fees

    cat_rows = []
    contrib_by_card = {c: 0.0 for c in chosen}
    for k in cats:
        c = assign[k]
        gr = spend[k] * _mult_local(c, k) * _val_local(c)
        cat_rows.append({'category': k, 'assigned_card': c, 'spend': spend[k], 'multiplier': _mult_local(c, k), 'point_value': _val_local(c), 'gross_return_$': gr})
        if c in contrib_by_card: contrib_by_card[c] += gr

    primary = max(contrib_by_card, key=contrib_by_card.get) if contrib_by_card else (chosen[0] if chosen else None)

    return {
        'status': 'Optimal',
        'cards': [{'card': c, 'fee': float(cards_local[c].get('fee', 0.0))} for c in chosen],
        'assign': assign,
        'summary': {'gross_rewards_$': round(gross, 2), 'total_fees_$': round(total_fees, 2), 'net_value_$': round(net, 2), 'effective_cashback_pct': round(100 * (net / sum(spend.values()) if spend else 0.0), 3)},
        'by_category': cat_rows,
        'primary_card': primary,
    }


def load_txns_local(path_or_df, entity_level):
    """Load Delaware-style transactions but use provided entity_level rather than module-global."""
    if isinstance(path_or_df, str):
        df = pd.read_csv(path_or_df)
    else:
        df = path_or_df.copy()
    df['MERCHANDISE_AMT'] = df['MERCHANDISE_AMT'].astype(str).str.replace(',','',regex=False).astype(float)
    # Choose mapping: prefer JSON mapping for Delaware dataset (path match or presence of DEPT_NAME/DIV_NAME)
    try:
        if isinstance(path_or_df, str) and os.path.abspath(path_or_df) == os.path.abspath(DELAWARE_CSV):
            mapping = load_cat_map()
        else:
            cols_up = [c.upper() for c in df.columns]
            if 'DEPT_NAME' in cols_up or 'DIV_NAME' in cols_up:
                mapping = load_cat_map()
            else:
                mapping = cat_map
    except Exception:
        mapping = cat_map

    df['MODEL_CAT'] = df['CAT_DESCR'].map(mapping).fillna('all_other').map(canonical)
    df['ENTITY'] = _entity_series(df, entity_level)
    return df[['ENTITY','MODEL_CAT','MERCHANDISE_AMT']]


def run_optimization_pure(txn_df_or_path, carddata_path_or_df=None, entity_level='ALL', hyper_override=None, top_n=None):
    """Pure API wrapper: accepts transactions (DataFrame or path), card data (path or DataFrame), an entity_level string (or 'ALL'),
    and an optional hyper_override dict. Returns app-friendly result(s) similar to `run_optimization` but without mutating module globals.
    If top_n is provided and entity_level == 'ALL', returns a dict that includes a 'top_cards' key like the old run_overall.
    """
    # If caller didn't provide card data, load canonical CardData via utils loader
    if carddata_path_or_df is None:
        carddata_path_or_df = load_carddata()
    cards_local = load_cards_from_csv(carddata_path_or_df)
    hyper_local = dict(hyper) if isinstance(hyper, dict) else {}
    if hyper_override:
        hyper_local.update(hyper_override)

    tx = load_txns_local(txn_df_or_path, entity_level)
    g = tx.groupby(['ENTITY','MODEL_CAT'])['MERCHANDISE_AMT'].sum().reset_index()
    agg = {e: dict(zip(sub['MODEL_CAT'], sub['MERCHANDISE_AMT'])) for e, sub in g.groupby('ENTITY')}

    def _to_app_shape(res):
        if res.get('status') != 'Optimal':
            return {"Z": 0.0, "y": None, "x": {}, "g": 0.0, "details": res}
        Z = round(res['summary']['net_value_$'], 2)
        gval = round(res['summary']['gross_rewards_$'], 2)
        y = res.get('primary_card')
        x = res['assign']
        out = {"Z": Z, "y": y, "x": x, "g": gval}
        out['details'] = res
        return out

    results = {ent: _to_app_shape(_solve_one_pure(sp, cards_local, hyper_local)) for ent, sp in agg.items()}
    # If only one entity, return single object
    if len(results) == 1:
        single = next(iter(results.values()))
    else:
        single = results

    # top_n support for overall spend like previous run_overall
    if top_n and (isinstance(single, dict)):
        # If we returned per-entity dicts, top_n only makes sense when entity_level collapses to single 'ALL_USERS'
        if isinstance(single, dict) and 'details' in single and single['details'].get('status') == 'Optimal':
            rows = single['details'].get('by_category', []) or []
            all_card_gross = {}
            for c in cards_local.keys():
                gross = 0.0
                for r in rows:
                    cat = r.get('category')
                    spend_amt = float(r.get('spend', 0.0) or 0.0)
                    # use local helpers
                    mv = _solve_one_pure.__globals__
                    # compute using local definitions
                    # reuse _solve_one_pure's local logic: multiply multiplier * point_value
                    try:
                        multv = cards_local[c]['rate'].get(canonical(cat), cards_local[c]['rate'].get('all_other', 1.0))
                        pv = cards_local[c].get('point_value') if cards_local[c].get('point_value') is not None else point_val.get(cards_local[c].get('program',''), 0.01)
                        gross += spend_amt * multv * pv
                    except Exception:
                        gross += 0.0
                all_card_gross[c] = gross

            ranked = sorted(all_card_gross.items(), key=lambda kv: kv[1], reverse=True)
            top = []
            for c, g in ranked[: max(1, top_n)]:
                top.append({'card': c, 'fee': float(cards_local[c].get('fee', 0.0)), 'gross_return_$': round(g, 2)})
            # attach to single result dict
            if isinstance(single, dict):
                single = dict(single)
                single['top_cards'] = top

    return single


# Note: compatibility wrappers and the older stateful `run_optimization` entrypoint
# were removed to encourage use of the pure, non-mutating API `run_optimization_pure`.
# If you need backward compatibility, re-introduce small shim functions that call
# `run_optimization_pure` and emit DeprecationWarning.