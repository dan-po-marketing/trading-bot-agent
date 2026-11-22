"""Fixed universe and title aliases for the v2 news-shorts screen (frozen with PROTOCOL.md).
Universe: every single stock or pre-IPO company with a perpetual on Binance USDS-M (TradFi) or on Lighter
(Walt's venue), from the public listings saved 2026-11-22 in ../notes/. ETFs, leveraged ETFs, preferreds
(STRC) and symbols Yahoo could not name are out. Aliases are the company's own name with legal suffixes
removed; OVERRIDE replaces it where that name is an ordinary word, too long, or not how headlines name it.
Matching is case-sensitive on whole words of the headline (GDELT GKG PAGE_TITLE)."""
import json, re, pathlib
NOTES = pathlib.Path(__file__).resolve().parent.parent / "notes"
OVERRIDE = {
 "NVDA": ["Nvidia", "NVIDIA"], "GOOGL": ["Alphabet", "Google"], "META": ["Meta", "Facebook"], "AMZN": ["Amazon"],
 "AAPL": ["Apple"], "MSFT": ["Microsoft"], "TSLA": ["Tesla"], "AMD": ["AMD", "Advanced Micro Devices"],
 "OPENAI": ["OpenAI"], "ANT": ["Anthropic"], "MOONSHOT": ["Moonshot AI"], "OURA": ["Oura"], "SPCX": ["SpaceX"],
 "MSTR": ["MicroStrategy", "Strategy Inc"], "ARM": ["Arm Holdings"], "CRCL": ["Circle Internet"],
 "IBM": ["IBM"], "TSM": ["TSMC", "Taiwan Semiconductor"], "SKHY": ["SK hynix", "SK Hynix"], "SMCI": ["Super Micro", "Supermicro"],
 "HPE": ["Hewlett Packard Enterprise", "HPE"], "IBKR": ["Interactive Brokers"], "JNJ": ["Johnson & Johnson"],
 "JPM": ["JPMorgan", "JP Morgan"], "GS": ["Goldman Sachs"], "BAC": ["Bank of America"], "KO": ["Coca-Cola"],
 "MARA": ["MARA Holdings", "Marathon Digital"], "RUM": ["Rumble"], "NU": ["Nubank", "Nu Holdings"], "NIO": ["NIO", "Nio"],
 "PDD": ["PDD Holdings", "Pinduoduo"], "LLY": ["Eli Lilly"], "NVO": ["Novo Nordisk"], "EQT": ["EQT Corp"],
 "AMC": ["AMC Entertainment", "AMC Theatres"], "FLEX": ["Flex Ltd"], "PATH": ["UiPath"], "COHR": ["Coherent Corp"],
 "ZM": ["Zoom Video", "Zoom Communications"], "XOM": ["Exxon", "ExxonMobil"], "DJT": ["Trump Media"],
 "BRKB": ["Berkshire Hathaway"], "DIS": ["Disney"], "HD": ["Home Depot"], "BMNR": ["Bitmine", "BitMine"],
 "TTWO": ["Take-Two"], "OXY": ["Occidental"], "MCD": ["McDonald's", "McDonald’s"], "UNH": ["UnitedHealth"],
 "GEV": ["GE Vernova"], "CEG": ["Constellation Energy"], "BX": ["Blackstone"], "ASTS": ["AST SpaceMobile"],
 "HIMS": ["Hims & Hers"], "ONDS": ["Ondas"], "AXTI": ["AXT Inc"], "APLD": ["Applied Digital"], "AGPU": ["Axe Compute"],
 "HUT": ["Hut 8"], "TEM": ["Tempus AI"], "SHAZ": ["SharonAI"], "BSP": ["Bending Spoons"], "BNC": ["BNB Standard"],
 "BOT": ["Robostrategy"], "CYPH": ["Cypherpunk Technologies"], "FWDI": ["Forward Industries"], "PENG": ["Penguin Solutions"],
 "CRML": ["Critical Metals"], "SECZ": ["Securitize"], "PAYP": ["PayPay"], "STM": ["STMicroelectronics"], "MP": ["MP Materials"],
 "CRDO": ["Credo Technology"], "ANET": ["Arista Networks", "Arista"], "SNOW": ["Snowflake"], "NET": ["Cloudflare"],
 "TEAM": ["Atlassian"], "APP": ["AppLovin"], "BE": ["Bloom Energy"], "V": [], "VKTX": ["Viking Therapeutics"],
 "GLW": ["Corning"], "MDB": ["MongoDB"], "DDOG": ["Datadog"], "GTLB": ["GitLab"], "MELI": ["MercadoLibre", "Mercado Libre"],
 "IREN": ["IREN"], "NBIS": ["Nebius"], "CBRS": ["Cerebras"], "LITE": ["Lumentum"], "SNDK": ["Sandisk", "SanDisk"],
 "WDC": ["Western Digital"], "AAOI": ["Applied Optoelectronics"], "GME": ["GameStop"], "NOW": ["ServiceNow"], "ASML": ["ASML"],
 "BABA": ["Alibaba"], "CRWV": ["CoreWeave"], "RKLB": ["Rocket Lab"], "MRNA": ["Moderna"], "MRVL": ["Marvell"], "MU": ["Micron"],
 "INTC": ["Intel"], "QCOM": ["Qualcomm"], "AVGO": ["Broadcom"], "ORCL": ["Oracle"], "PLTR": ["Palantir"], "COIN": ["Coinbase"],
 "HOOD": ["Robinhood"], "COST": ["Costco"], "FRHC": ["Freedom Holding"], "MRK": ["Merck"], "NKE": ["Nike"],
 "RIVN": ["Rivian"], "SMR": ["NuScale"], "VRT": ["Vertiv"], "DELL": ["Dell"], "SOFI": ["SoFi"], "RDDT": ["Reddit"], "SHOP": ["Shopify"], "PYPL": ["PayPal"],
}
EXCLUDE = {"STRC", "SPCXUSD1", "QNTX", "BBX", "PREDICT"}
SUFFIX = re.compile(r"(,?\s+(Inc\.?|Incorporated|Corporation|Corp\.?|Company|Co\.|Holdings?|Group|plc|N\.V\.|Ltd\.?|Limited|Oyj|A/S|S\.p\.A\.|PBC|Technologies|Technology|Platforms|Global|Systems|Markets))+$")
def build():
    raw = json.load(open(NOTES / "universe_raw_20261122.json"))
    out = {}
    for t, r in raw.items():
        pre_ipo = t in ("OPENAI", "MOONSHOT", "OURA")
        if t in EXCLUDE or (r.get("qt") != "EQUITY" and not pre_ipo):
            continue
        if t in OVERRIDE:
            al = OVERRIDE[t]
        else:
            nm = re.sub(r"^The\s+", "", r.get("name") or "")
            nm = SUFFIX.sub("", nm).strip().rstrip(",")
            al = [nm] if nm else []
        if not al:
            continue
        listed = min(d for d in (r.get("binance"), r.get("lighter")) if d)
        out[t] = {"aliases": al, "listed": listed, "binance": r.get("binance"), "lighter": r.get("lighter")}
    return out
if __name__ == "__main__":
    u = build()
    print(len(u), "names")
    print("; ".join(f"{t}={'|'.join(v['aliases'])}" for t, v in sorted(u.items()) if t not in OVERRIDE))
