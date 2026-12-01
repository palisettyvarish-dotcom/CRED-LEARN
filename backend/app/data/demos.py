"""
TruthGuard AI - Pre-configured Demonstrations & Realistic Fact-Checking Scenarios
Clearly labeled demonstration data adhering to strict real-world evidence.
"""
from typing import Dict, Any, List
from app.models.schemas import TruthGuardReport

DEMO_ARTICLES: Dict[str, Dict[str, Any]] = {
    "health_misinfo": {
        "id": "health_misinfo",
        "label": "Medical Misinformation (Miracle Berry Diabetes Claim)",
        "type": "misleading",
        "url": "https://naturalwellnessdaily-sample.org/miracle-berry-reverses-diabetes",
        "title": "SHOCKING: Rare Himalayan Berry Reverses Type 2 Diabetes in Just 7 Days, Big Pharma Terrified!",
        "author": "Natural Health Insider Staff",
        "published_date": "2024-05-12",
        "content": (
            "Medical researchers were stunned this week after discovering a rare wild berry from the Himalayan mountains "
            "that completely reverses Type 2 diabetes within just seven days of consumption. In an unpublished secret trial, "
            "100% of participants discontinued their insulin treatments entirely after drinking the berry extract. "
            "Big pharmaceutical companies are frantically attempting to ban the berry from being imported. "
            "Dr. Alistair Vance, a holistic wellness advocate, stated that high blood sugar is simply an easily reversible "
            "vitamin deficiency that modern medicine refuses to cure for profit."
        )
    },
    "science_verified": {
        "id": "science_verified",
        "label": "Verified Science (James Webb Telescope Discovery)",
        "type": "verified",
        "url": "https://space-chronicle-sample.org/jwst-exoplanet-water-atmosphere",
        "title": "NASA's James Webb Space Telescope Detects Water Vapor and Carbon Molecules in Distant Exoplanet Atmosphere",
        "author": "Dr. Elena Rostova",
        "published_date": "2024-04-18",
        "content": (
            "Astronomers utilizing the James Webb Space Telescope (JWST) have detected definitive spectroscopic signatures "
            "of water vapor and carbon-bearing molecules in the atmosphere of exoplanet WASP-96b. "
            "The data, gathered by Webb's Near-Infrared Spectrograph (NIRISS), shows unambiguous absorption bands corresponding to H2O. "
            "According to the research published in Nature Astronomy, the gas giant is situated approximately 1,150 light-years "
            "from Earth in the southern constellation Phoenix. International teams from NASA and the European Space Agency confirmed "
            "that while the planet's scorching 1,000-degree surface precludes liquid oceans, atmospheric water vapor is abundant."
        )
    },
    "economic_context": {
        "id": "economic_context",
        "label": "Missing Context / Exaggerated (Inflation 0% Headline)",
        "type": "missing_context",
        "url": "https://globalmarketbuzz-sample.com/inflation-drops-to-zero-crisis-over",
        "title": "Official Report: Inflation Drops to Absolute 0% Overnight as Cost of Living Crisis Vanishes",
        "author": "Marcus Sterling",
        "published_date": "2024-06-13",
        "content": (
            "In an astonishing turnaround, the Bureau of Labor Statistics released monthly Consumer Price Index data "
            "showing inflation dropped to exactly 0.0 percent. The news means that the cost-of-living crisis has effectively vanished. "
            "Prices across supermarket shelves and energy utilities are finally back to pre-pandemic normal. "
            "The Federal Reserve is now widely anticipated to slash interest rates immediately after this miraculous stabilization."
        )
    },
    "viral_unverified": {
        "id": "viral_unverified",
        "label": "Unverified Social Rumor (Airport Underground Tunnels)",
        "type": "unverified",
        "url": "https://conspiracywire-sample.net/secret-bunkers-beneath-terminal",
        "title": "Viral Investigation: Enormous Secret Underground Military Bunker Discovered Beneath International Airport",
        "author": "Anonymous Contributor",
        "published_date": "2024-02-08",
        "content": (
            "A series of viral TikTok videos and leaked maintenance photos have sparked widespread speculation "
            "that an enormous multi-story underground bunker exists directly beneath the airport baggage terminal. "
            "Commentators claim the subterranean complex spans over fifty square miles and is linked to clandestine government "
            "evacuation tunnels. Airport authorities maintain the basement merely houses automated conveyor belts and heating ductwork."
        )
    }
}

def get_demo_list() -> List[Dict[str, str]]:
    """List of available demonstration scenarios for testing."""
    return [
        {"id": k, "label": v["label"], "type": v["type"], "title": v["title"]}
        for k, v in DEMO_ARTICLES.items()
    ]
