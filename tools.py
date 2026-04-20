from langchain_core.tools import tool

MOCK_NEWS = {
    "crypto": [
        "Bitcoin hits new all-time high amid spot ETF approval wave",
        "Solana ecosystem sees 300% DeFi volume spike this quarter",
        "SEC greenlights Ethereum ETF; institutional money floods in",
    ],
    "ai": [
        "OpenAI releases GPT-5 with autonomous agent capabilities",
        "Google DeepMind's Gemini Ultra beats human experts on 10 new benchmarks",
        "Anthropic raises $4B as AI arms race intensifies",
    ],
    "tech": [
        "Apple Vision Pro 2 launched; spatial computing enters mainstream",
        "SpaceX Starship completes first commercial orbital flight",
        "Meta's AR glasses outsell iPhone in Q2 says leaked report",
    ],
    "market": [
        "S&P 500 hits 6200 as rate cut expectations grow",
        "Fed signals two rate cuts in H2; bond yields drop sharply",
        "Nvidia stock up 40% YTD driven by AI chip supercycle",
    ],
    "elon": [
        "Elon Musk's xAI valued at $80B after Grok 3 launch",
        "Tesla Robotaxi pilot launches in 5 US cities",
        "X (Twitter) revenue grows 20% YoY after ad business restructure",
    ],
    "capitalism": [
        "Amazon warehouse workers strike in 12 countries simultaneously",
        "UN report: top 1% own more wealth than bottom 60% combined",
        "Tech layoffs hit 200K workers globally in Q1",
    ],
    "privacy": [
        "EU fines Meta €1.2B for illegal data transfers",
        "Signal hits 100M users as WhatsApp trust erodes",
        "New EU AI Act bans mass surveillance tools",
    ],
    "ev": [
        "Tesla Model 3 battery retains 94% after 150,000 miles says study",
        "BYD overtakes Tesla in global EV sales for second straight quarter",
        "EU mandates all new cars to be electric by 2035",
    ],
    "finance": [
        "Goldman Sachs algo trading desk posts record $3.2B quarter",
        "Quant funds outperform passive ETFs for first time in 5 years",
        "Interest rate futures pricing in 75bps cut by year end",
    ],
}

REAL_SEARCH_PLACEHOLDER = False


@tool
def mock_searxng_search(query: str) -> str:
    """Search for recent news based on a query string."""
    if REAL_SEARCH_PLACEHOLDER:
        pass

    query_lower = query.lower()
    results = []

    for keyword, headlines in MOCK_NEWS.items():
        if keyword in query_lower:
            results.extend(headlines[:2])

    if not results:
        results = [
            "Global tech stocks rally as AI investment hits record highs",
            "Central banks signal cautious optimism on inflation trajectory",
        ]

    return "\n".join(f"- {h}" for h in results[:4])
