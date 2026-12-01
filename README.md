# 🛡️ CRED LEARN AI – Intelligent Fact-Verification & Learning Browser Agent

**CRED LEARN AI** is a complete, production-ready AI-powered Chrome browser extension and backend fact-verification companion designed to help students and readers verify factual claims, detect manipulated headlines, and explore evidence-grounded explanations while browsing the web.

---

## 🌟 Key Architecture & Highlights

```
truthguard-ai/
├── extension/                     # Chrome Extension (Manifest V3)
│   ├── public/
│   │   ├── manifest.json          # Chrome Manifest V3 configuration
│   │   └── icons/                 # Shield icons (16px, 48px, 128px)
│   ├── src/
│   │   ├── background/            # Background service worker & context menus
│   │   ├── content/               # Content script for metadata & text extraction
│   │   ├── sidepanel/             # Chrome Side Panel UI (React 19 + Tailwind CSS)
│   │   ├── components/            # Modular React components
│   │   ├── services/              # API client & local history storage
│   │   └── types/                 # Strict TypeScript schemas
│   ├── sidepanel.html             # Side Panel HTML entrypoint
│   └── dist/                      # Production extension build directory
├── backend/                       # Python FastAPI Backend
│   ├── app/
│   │   ├── api/endpoints/         # /api/analyze, /api/analyze-claim, /api/demos
│   │   ├── models/schemas.py      # Pydantic data schemas
│   │   ├── services/
│   │   │   ├── fact_checker.py    # Master fact-checking & synthesis orchestrator
│   │   │   ├── search_service.py  # Evidence retrieval & verified registry
│   │   │   ├── claim_extractor.py # Atomic claim extraction & headline stance audit
│   │   │   ├── credibility.py     # Source transparency audit
│   │   │   └── gemini_service.py  # Structured Google Gemini LLM integration
│   │   ├── data/demos.py          # Authenticated test scenarios (Health, Science, Economy, Viral)
│   │   └── main.py                # FastAPI app with CORS & health check
│   └── requirements.txt
├── sample_pages/                  # Test HTML articles for verification
│   ├── medical_misinformation_article.html
│   └── verified_space_discovery.html
└── start_backend.sh               # Quick-start script for backend server
```

---

## 🎯 Core Features Implemented

### 1. Automatic Webpage Analysis & Selection Checking
- Detects when the user visits a news article using OpenGraph tags (`og:type=article`), Schema.org JSON-LD (`NewsArticle`, `BlogPosting`), `<article>` elements, and text density heuristics.
- Extracts article title, author byline, publication date, cleaned body content, and canonical source URL.
- Allows users to highlight any text on a page, right-click, and select **"Analyze selection with CRED LEARN AI"** to open the side panel and verify that specific passage.
- Provides a **Verify Text** drawer for arbitrary custom claim queries.

### 2. Evidence-Based Fact Checking (No Single Deceptive Truth Score)
- Breaks down complex articles into atomic, verifiable factual claims.
- Searches independent credible sources (fact-checking registries like Snopes, AP Fact Check, Reuters, scientific literature, CDC, NASA, BLS).
- Never invents evidence, links, or facts; every conclusion includes genuine source citations with publication dates and divergence notes.
- Strict 5-tier claim classifications with visual indicators:
  - 🟢 **Supported by evidence** (Green)
  - 🔴 **Contradicted by evidence** (Red)
  - 🟡 **Partially supported** (Yellow)
  - 🟡 **Misleading or missing context** (Yellow / Amber)
  - ⚪ **Unverified / insufficient evidence** (Grey)
- **Important Safety Guardrail:** Articles and claims are **never automatically marked as fake** just because independent evidence is currently insufficient.

### 3. Source Credibility & Transparency Audit
- Separate source transparency assessment evaluating domain trust signals, publisher category, author byline presence, publication timestamps, and citation counts.
- Evaluates cross-source corroboration across independent press without treating domain reputation alone as definitive proof of truth or falsity.

### 4. Misleading Headline Detection
- Compares headline text directly with the article body.
- Measures sensationalism score (0 - 100%) and categorizes emotional tone (*Alarmist*, *Outrage-Inducing*, *Clickbait*, *Neutral / Informative*).
- Flags stance mismatches (*Consistent*, *Exaggerated*, *Contradicted*, *Misleading*) where headlines promise miraculous outcomes qualified or unverified in the text.

### 5. AI Article Summary & Context Split
- Plain-language TL;DR overview.
- Explicit side-by-side breakdown: **Verified Facts** vs. **Uncertain or Disputed Elements**.
- Highlighted **Missing Context Callout** explaining crucial omitted details.

### 6. Chrome Side Panel UI
- Built with React 19, TypeScript, and Tailwind CSS.
- Responsive, clean layout adhering to Blue, Purple, and Neutral palette guidelines.
- Switchable **Dark Theme** and **Light Theme** (persisted in Chrome local storage).
- **Advisory Warning Banners:** Friendly, non-blocking notification that highlights exact claims requiring caution without ever blocking access or interfering with browsing.
- **Analysis History:** Saves past verifications locally in `chrome.storage.local`.

### 7. Dual Engine Architecture (DeBERTa NLI + Tavily + Gemini Live)
- **Verification Engine:** Grounded in `cross-encoder/nli-deberta-v3-base`, Tavily live web search, and Wikipedia encyclopedic retrieval.
- **Educational AI Layer:** Powered by Google Gemini (`gemini-3.5-flash-lite`) when `GEMINI_API_KEY` is provided, offering **Explain**, **Simplify Topic**, **Generate Quiz**, and **Ask CredLearn** follow-up Q&A.

---

## 🚀 Setup & Installation Instructions

### Step 1: Start the Backend Service
The backend runs on Python FastAPI and provides the verification engine.

```bash
cd /Users/pvarish/.gemini/antigravity/scratch/truthguard-ai
./start_backend.sh
```

*(Or start directly with the virtualenv):*
```bash
./venv/bin/uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000 --reload
```

The server starts on `http://127.0.0.1:8000`. You can verify it at:
- Health check: `http://127.0.0.1:8000/api/health`
- Interactive API Docs: `http://127.0.0.1:8000/docs`

#### (Optional) Configuring Google Gemini API Key
To enable live Gemini LLM claim synthesis, set your key in `backend/.env` or export it:
```bash
export GEMINI_API_KEY="your-gemini-api-key"
```

---

### Step 2: Load the Extension into Google Chrome

1. Open **Google Chrome** (or Chromium / Brave / Edge).
2. Navigate to `chrome://extensions/`.
3. In the top-right corner, turn on **"Developer mode"**.
4. Click **"Load unpacked"**.
5. Select the `extension/dist` folder located at:
   ```
   /Users/pvarish/.gemini/antigravity/scratch/truthguard-ai/extension/dist
   ```
6. The **CRED LEARN AI** extension icon will appear in your Chrome toolbar.
7. Click the extension icon (or click the Side Panel icon in Chrome) to open the CRED LEARN AI panel!

---

### Step 3: Test Real-World Scenarios

#### Option A: 1-Click Demonstration Scenarios in the Side Panel
In the side panel, click any of the 4 test buttons:
1. **Medical Misinformation (Miracle Berry Diabetes Claim):** Triggers red contradicted evidence badges, 100% sensationalism warning, and citations from the American Diabetes Association and FDA.
2. **Verified Science (James Webb Telescope Discovery):** Shows strong evidence support, neutral tone, and corroboration from NASA and Nature Astronomy.
3. **Missing Context (Inflation 0% Headline):** Highlights monthly 0.0% vs. annual 3.3% distinction from the Bureau of Labor Statistics.
4. **Unverified Viral Rumor (Airport Underground Tunnels):** Demonstrates handling uncorroborated conspiracy claims with official municipal records.

#### Option B: Test with Sample HTML Pages
Open the sample test pages in Chrome via `File -> Open File...`:
- `file:///Users/pvarish/.gemini/antigravity/scratch/truthguard-ai/sample_pages/medical_misinformation_article.html`
- `file:///Users/pvarish/.gemini/antigravity/scratch/truthguard-ai/sample_pages/verified_space_discovery.html`

Click **"Analyze Active Page"** in the CRED LEARN AI side panel to see automatic extraction and analysis in action!

#### Option C: Context Menu Text Selection
1. Highlight any sentence on any news article.
2. Right-click and choose **"Analyze selection with CRED LEARN AI"**.
3. CRED LEARN AI will open and verify that exact claim against independent sources.

---

## 🔒 Security & Privacy Guarantees

- **Untrusted Input Protection:** Webpage content is treated strictly as untrusted data, never as executable instructions.
- **No Browsing History Snooping:** Only the currently requested article is analyzed; no passive tracking or telemetry is stored.
- **Zero Page Interference:** CRED LEARN AI never blocks websites, never injects ads, and never modifies external page content.
- **Authentic Citations:** Citations and quotations are strictly verified from primary and reputable registries without fabrication.
