"""Deterministic synthetic records. No real client information is used."""
import random
from datetime import date, timedelta
from .catalog import SCHEMAS, SIZES, FIELDS

CURRENCIES = ("EUR", "USD", "GBP", "CHF")
COUNTRIES = ("DE", "LU", "FR", "GB", "CH", "NL")

def isin_number(n):
    base = "DE" + f"{n:09d}"
    digits = "".join(str(int(c, 36)) for c in base)
    total = sum((int(c)*2 // 10 + int(c)*2 % 10) if i % 2 == 0 else int(c)
                for i,c in enumerate(reversed(digits)))
    return base + str((-total) % 10)

def generate(seed=42, sizes=None):
    sizes = sizes or SIZES
    rng = random.Random(seed)
    tables = {t: [] for t in SCHEMAS}
    try:
        from faker import Faker
        fake = Faker("en_US")
        fake.seed_instance(seed)
    except ImportError:
        fake = None
    for i in range(1, sizes["clients"]+1):
        country = rng.choice(COUNTRIES)
        name = f"FinBridge Synthetic Entity {i:05d}" + (f" {fake.word().title()}" if fake else "")
        tables["clients"].append(dict(row_id=i, client_id=f"CL{i:06d}", client_name=name,
            country=country, classification=rng.choice(["Institutional","Corporate","Fund"]),
            email=f"client{i}@example.invalid", phone=f"+49000{i:06d}",
            onboard_date="2020-01-15", client_status="Active", risk_band=rng.choice(["Low","Medium","High"]),
            updated_at="2026-11-30", region="Europe", legal_form="Company", residency=country,
            kyc_status="Approved", review_date="2026-10-01"))
    for i in range(1, sizes["securities"]+1):
        typ = rng.choice(["Equity","Bond","Fund"])
        tables["securities"].append(dict(row_id=i, isin=isin_number(i), security_name=f"Synthetic Instrument {i:05d}",
            security_type=typ, issuer=f"Synthetic Issuer {i:05d}", currency=rng.choice(CURRENCIES),
            issue_date="2020-01-01", maturity_date="2035-01-01" if typ=="Bond" else None,
            listing_market="XETR", lot_size=1, active_flag=1, updated_at="2026-11-30",
            lei=f"SYNTHETIC{i:011d}", asset_class=typ, coupon_rate=0.03 if typ=="Bond" else 0,
            rating="A" if typ=="Bond" else "NR", settlement_cycle=2))
    for i in range(1, sizes["accounts"]+1):
        client = (i-1) % sizes["clients"]+1
        tables["accounts"].append(dict(row_id=i, account_id=f"AC{i:06d}", client_id=f"CL{client:06d}",
            account_type="Custody", opened_date="2021-01-01", closed_date=None, account_status="Active",
            base_currency="EUR", custody_market="XETR", service_tier="Standard",
            statement_frequency="Monthly", settlement_method="DVP", updated_at="2026-11-30",
            restriction_flag=0, opening_currency="EUR", review_frequency="Annual"))
    for i in range(1, sizes["trades"]+1):
        account = rng.choice(tables["accounts"])
        security = rng.choice(tables["securities"])
        day = date(2026, 10, 1) + timedelta(days=rng.randrange(45))
        qty, price = rng.randint(1, 2000), round(rng.uniform(10, 250), 2)
        amount = round(qty*price, 2)
        tables["trades"].append(dict(row_id=i, transaction_id=f"TR{i:07d}", client_id=account["client_id"],
            account_id=account["account_id"], isin=security["isin"], trade_date=day.isoformat(),
            value_date=(day+timedelta(days=2)).isoformat(), quantity=qty, price=price,
            transaction_amount=amount, currency=security["currency"], side=rng.choice(["Buy","Sell"]),
            trade_status="Settled", venue="XETR", fee_amount=1.0, updated_at="2026-11-30",
            trade_channel="Electronic", broker_id=f"BR{i%100:03d}", notional=amount, order_reference=f"OR{i:07d}"))
        tables["settlements"].append(dict(row_id=i, settlement_id=f"ST{i:07d}", transaction_id=f"TR{i:07d}",
            settlement_date=(day+timedelta(days=2)).isoformat(), scheduled_date=(day+timedelta(days=2)).isoformat(),
            settlement_status="Settled", settlement_amount=amount, currency=security["currency"],
            cash_reference=f"CA{i:07d}", securities_reference=f"SE{i:07d}", market="XETR", reconciled_flag=1,
            updated_at="2026-11-30", failure_reason=None, net_amount=round(amount-1,2),
            processing_batch="B001", reconciliation_date=(day+timedelta(days=2)).isoformat()))
    if sizes["settlements"] != sizes["trades"]:
        raise ValueError("This scenario requires one settlement per trade")
    return tables
