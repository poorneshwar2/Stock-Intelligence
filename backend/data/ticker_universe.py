"""Curated ticker universes — real NYSE/NASDAQ and BSE/NSE names by sector.

Two dicts (US_UNIVERSE, INDIA_UNIVERSE) map a Sector to a list of
(ticker, company_name) tuples, mixing large- and mid-cap per sector. The
stock-picker filters these by the profile's market and sector preferences.

India tickers carry the .NS (NSE) suffix; market_data.resolve_symbol handles
any that don't and can switch to .BO for BSE.
"""

from __future__ import annotations

from backend.data.schemas import Market, Sector

# --------------------------------------------------------------------------- #
# US — NYSE / NASDAQ  (~66 names)
# --------------------------------------------------------------------------- #
US_UNIVERSE: dict[Sector, list[tuple[str, str]]] = {
    Sector.TECHNOLOGY: [
        ("AAPL", "Apple Inc."),
        ("MSFT", "Microsoft Corp."),
        ("NVDA", "NVIDIA Corp."),
        ("GOOGL", "Alphabet Inc."),
        ("AMZN", "Amazon.com Inc."),
        ("META", "Meta Platforms Inc."),
        ("AVGO", "Broadcom Inc."),
        ("ORCL", "Oracle Corp."),
        ("CRM", "Salesforce Inc."),
        ("AMD", "Advanced Micro Devices"),
        ("ADBE", "Adobe Inc."),
        ("NOW", "ServiceNow Inc."),
        ("SNOW", "Snowflake Inc."),
        ("PLTR", "Palantir Technologies"),
    ],
    Sector.HEALTHCARE: [
        ("JNJ", "Johnson & Johnson"),
        ("UNH", "UnitedHealth Group"),
        ("PFE", "Pfizer Inc."),
        ("ABBV", "AbbVie Inc."),
        ("MRK", "Merck & Co."),
        ("LLY", "Eli Lilly and Co."),
        ("TMO", "Thermo Fisher Scientific"),
        ("ABT", "Abbott Laboratories"),
        ("DHR", "Danaher Corp."),
        ("ISRG", "Intuitive Surgical"),
        ("MDT", "Medtronic plc"),
    ],
    Sector.FINANCE: [
        ("JPM", "JPMorgan Chase & Co."),
        ("V", "Visa Inc."),
        ("MA", "Mastercard Inc."),
        ("GS", "Goldman Sachs Group"),
        ("BAC", "Bank of America Corp."),
        ("WFC", "Wells Fargo & Co."),
        ("MS", "Morgan Stanley"),
        ("BLK", "BlackRock Inc."),
        ("SCHW", "Charles Schwab Corp."),
        ("AXP", "American Express Co."),
        ("C", "Citigroup Inc."),
    ],
    Sector.ENERGY: [
        ("XOM", "Exxon Mobil Corp."),
        ("CVX", "Chevron Corp."),
        ("COP", "ConocoPhillips"),
        ("SLB", "Schlumberger Ltd."),
        ("EOG", "EOG Resources Inc."),
        ("PSX", "Phillips 66"),
        ("MPC", "Marathon Petroleum"),
        ("OXY", "Occidental Petroleum"),
        ("WMB", "Williams Companies"),
    ],
    Sector.CONSUMER: [
        ("PG", "Procter & Gamble Co."),
        ("KO", "Coca-Cola Co."),
        ("PEP", "PepsiCo Inc."),
        ("WMT", "Walmart Inc."),
        ("COST", "Costco Wholesale Corp."),
        ("MCD", "McDonald's Corp."),
        ("NKE", "Nike Inc."),
        ("SBUX", "Starbucks Corp."),
        ("HD", "Home Depot Inc."),
        ("TGT", "Target Corp."),
    ],
    Sector.INDUSTRIAL: [
        ("CAT", "Caterpillar Inc."),
        ("BA", "Boeing Co."),
        ("HON", "Honeywell International"),
        ("GE", "GE Aerospace"),
        ("UPS", "United Parcel Service"),
        ("LMT", "Lockheed Martin Corp."),
        ("DE", "Deere & Co."),
        ("RTX", "RTX Corp."),
        ("UNP", "Union Pacific Corp."),
        ("EMR", "Emerson Electric Co."),
        ("MMM", "3M Co."),
    ],
}

# --------------------------------------------------------------------------- #
# India — NSE (.NS)  (~64 names)
# --------------------------------------------------------------------------- #
INDIA_UNIVERSE: dict[Sector, list[tuple[str, str]]] = {
    Sector.TECHNOLOGY: [
        ("TCS.NS", "Tata Consultancy Services"),
        ("INFY.NS", "Infosys Ltd."),
        ("WIPRO.NS", "Wipro Ltd."),
        ("HCLTECH.NS", "HCL Technologies"),
        ("TECHM.NS", "Tech Mahindra"),
        ("LTIM.NS", "LTIMindtree Ltd."),
        ("PERSISTENT.NS", "Persistent Systems"),
        ("COFORGE.NS", "Coforge Ltd."),
        ("MPHASIS.NS", "Mphasis Ltd."),
    ],
    Sector.HEALTHCARE: [
        ("SUNPHARMA.NS", "Sun Pharmaceutical"),
        ("DRREDDY.NS", "Dr. Reddy's Laboratories"),
        ("CIPLA.NS", "Cipla Ltd."),
        ("DIVISLAB.NS", "Divi's Laboratories"),
        ("APOLLOHOSP.NS", "Apollo Hospitals"),
        ("LUPIN.NS", "Lupin Ltd."),
        ("AUROPHARMA.NS", "Aurobindo Pharma"),
        ("BIOCON.NS", "Biocon Ltd."),
    ],
    Sector.FINANCE: [
        ("HDFCBANK.NS", "HDFC Bank Ltd."),
        ("ICICIBANK.NS", "ICICI Bank Ltd."),
        ("SBIN.NS", "State Bank of India"),
        ("KOTAKBANK.NS", "Kotak Mahindra Bank"),
        ("AXISBANK.NS", "Axis Bank Ltd."),
        ("BAJFINANCE.NS", "Bajaj Finance Ltd."),
        ("BAJAJFINSV.NS", "Bajaj Finserv Ltd."),
        ("HDFCLIFE.NS", "HDFC Life Insurance"),
        ("SBILIFE.NS", "SBI Life Insurance"),
        ("INDUSINDBK.NS", "IndusInd Bank"),
    ],
    Sector.ENERGY: [
        ("RELIANCE.NS", "Reliance Industries"),
        ("ONGC.NS", "Oil & Natural Gas Corp."),
        ("NTPC.NS", "NTPC Ltd."),
        ("POWERGRID.NS", "Power Grid Corp."),
        ("BPCL.NS", "Bharat Petroleum"),
        ("IOC.NS", "Indian Oil Corp."),
        ("GAIL.NS", "GAIL India Ltd."),
        ("TATAPOWER.NS", "Tata Power Co."),
        ("COALINDIA.NS", "Coal India Ltd."),
    ],
    Sector.CONSUMER: [
        ("HINDUNILVR.NS", "Hindustan Unilever"),
        ("ITC.NS", "ITC Ltd."),
        ("NESTLEIND.NS", "Nestle India Ltd."),
        ("BRITANNIA.NS", "Britannia Industries"),
        ("DABUR.NS", "Dabur India Ltd."),
        ("MARICO.NS", "Marico Ltd."),
        ("TITAN.NS", "Titan Co."),
        ("MARUTI.NS", "Maruti Suzuki India"),
        ("TATAMOTORS.NS", "Tata Motors Ltd."),
        ("ASIANPAINT.NS", "Asian Paints Ltd."),
    ],
    Sector.INDUSTRIAL: [
        ("LT.NS", "Larsen & Toubro"),
        ("SIEMENS.NS", "Siemens Ltd."),
        ("ABB.NS", "ABB India Ltd."),
        ("BEL.NS", "Bharat Electronics"),
        ("HAL.NS", "Hindustan Aeronautics"),
        ("BHEL.NS", "Bharat Heavy Electricals"),
        ("ADANIPORTS.NS", "Adani Ports & SEZ"),
        ("ULTRACEMCO.NS", "UltraTech Cement"),
        ("GRASIM.NS", "Grasim Industries"),
        ("SHREECEM.NS", "Shree Cement Ltd."),
    ],
}

_BY_MARKET: dict[str, dict[Sector, list[tuple[str, str]]]] = {
    Market.US.value: US_UNIVERSE,
    Market.INDIA.value: INDIA_UNIVERSE,
}


def filter_universe(market: str, sectors: list[str]) -> list[tuple[str, str, str]]:
    """Return (ticker, company_name, sector) tuples matching market and sectors.

    If sectors contains 'any', all sectors for that market are returned.
    """
    universe = _BY_MARKET.get(market, {})
    want_any = Sector.ANY.value in sectors
    out: list[tuple[str, str, str]] = []
    for sector, names in universe.items():
        if want_any or sector.value in sectors:
            for ticker, company in names:
                out.append((ticker, company, sector.value))
    return out
