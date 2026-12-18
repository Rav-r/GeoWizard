# 🌍 GeoWizard — Smart Web Research & Extraction AI Agent

> **The idea might be simple, but the architecture solves real-world AI engineering bottlenecks**—cutting token waste, eliminating hallucinations, and surviving free-tier rate limits through deterministic parsing, gap-driven search routing, and multi-provider model orchestration.

---

## 💡 What Is GeoWizard? (In Plain English)

If you ask an AI chatbot to compile a structured database of every country in the world—including current Human Development Index (HDI) rankings, currencies, languages, religions, governments, and notable inventions—three things go wrong:
1. **It guesses (Hallucination):** On smaller nations, AI models confidently invent statistics.
2. **It uses outdated memory:** Rankings and governments change faster than an AI's training data.
3. **It burns money and hits rate limits:** Asking an AI to search the web blindly for every single fact wastes thousands of tokens and crashes halfway through.

**GeoWizard solves all three.** Instead of relying on AI memory or expensive brute-force searches, it acts like a disciplined human researcher: it reads a reliable reference page first, checks *only* for what is missing, searches the live web strictly for those missing gaps, compresses the notes, and turns everything into a clean, verified JSON database—displayed in an interactive **Streamlit** dashboard.

---

## ⚙️ How It Was Engineered (The 2-Agent / 2-Stage Pipeline)

Rather than throwing one massive prompt at an expensive AI model, GeoWizard splits the work into a **2-stage pipeline** where deterministic Python tools do the heavy lifting and the AI only steps in when intelligence is actually needed:

```text
[countries.world] ──► Stage 1: Deterministic Scraper & Gap Detector (Zero AI Tokens)
                            │
                            ├── Found on page? ──► Keep clean Key:Value pairs
                            └── Missing fields? ─► Targeted Tavily Web Search (Gaps Only)
                                                        │
                                                        ▼
[results.json] ◄── Stage 2: Structured Extraction Agent (OmniRoute Multi-LLM Gateway)
```

### 1. Cutting Token Costs by ~80% (Deterministic Parsing + Gap Routing)
* **Smart HTML Parsing over AI Scraping:** General AI web extractors strip out sidebars and dump noisy page text into the prompt. GeoWizard uses `BeautifulSoup` to target the exact `Key: Value` sidebar table on `countries.world`—spending **zero AI tokens** and **zero search credits** on facts already available.
* **Search Only What's Missing:** A deterministic gap detector inspects the scraped text against `data/config.json`. If 5 out of 8 fields are already found, GeoWizard only fires Tavily web searches for the remaining 3—cutting search API calls by more than half.
* **Context Compression & Abstraction:** Before calling the LLM, all scraped and searched snippets are stripped of URLs, HTML noise, and metadata, then merged into a single compact `Web Context` block.

### 2. Multi-Provider Model Orchestration (Zero-Downtime Failover)
Free-tier LLM APIs frequently hit daily token caps, throttle requests, or deprecate models overnight. Hardcoding a single model (like `llama-3.1-8b-instant` or `gemini-2.5-flash`) breaks batch pipelines mid-run.
* **The Solution:** GeoWizard routes all extraction requests through **OmniRoute** using a custom **`fill-first` Combo** across **4 independent cloud providers** (**Groq → Google Gemini → OpenRouter → Cohere**).
* **How it behaves:** It drains the fastest free model first (~250ms per country). The moment a provider hits a rate limit or quota wall, OmniRoute catches the error and seamlessly fails over to the next healthy model—with **zero changes to the Python code**.

### 3. Fault Tolerance & Incremental Checkpointing
Network drops happen. After every single country is validated and parsed into JSON, GeoWizard immediately writes progress to `data/results.json`. If stopped with `Ctrl+C` or interrupted by a connection drop, re-running the script automatically skips completed countries and resumes from the exact point it left off.

---

## 📁 Project Structure

```text
geowizard/
├── main.py             # Core 2-stage extraction & research agent pipeline
├── app.py               # Interactive Streamlit dashboard (Country Cards + Architecture)
├── data/
│   ├── config.json      # Metric definitions, field descriptions, and fallback search keywords
│   ├── countries.json   # Input list of countries & continents
│   └── results.json     # Output structured JSON dataset (incrementally saved)
├── .env                 # Your private API keys (ignored by Git)
└── requirements.txt     # Python dependencies
```

---

## 🚀 Quickstart: How to Run It Yourself

### 1. Clone the Repository & Set Up Python
```bash
git clone https://github.com
cd YOUR_REPO_NAME

python -m venv venv
source venv/bin/activate        # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Start OmniRoute (Local AI Gateway)
Run OmniRoute via Docker to pool your free LLM API keys behind one local endpoint (`http://localhost:20128/v1`):
```bash
docker run -d --name omniroute --restart unless-stopped \
  -p 127.0.0.1:20128:20128 \
  -v omniroute-data:/app/data \
  cheaperinference/omniroute:latest
```
1. Open **`http://localhost:20128`** in your browser.
2. Connect your free API keys under **Providers** (e.g., Groq, Google Gemini, OpenRouter, Cohere).
3. Create a **`fill-first` Combo** named **`geowizard`** containing your fast non-reasoning models.
4. Generate an OmniRoute API key under **API Keys**.

### 3. Configure Your `.env` File
Create a `.env` file in the root folder and add your keys:
```env
TAVILY_API_KEY=tvly-your_tavily_api_key
OPENAI_API_KEY=your_omniroute_api_key
OPENAI_BASE_URL=http://localhost:20128/v1
```

### 4. Run the Extraction Agent & View the Dashboard
```bash
# Run the research & extraction agent (resumable anytime)
python shade.py

# Launch the interactive visual dashboard
streamlit run app.py
```

---

## 🙏 Acknowledgments

* **[OmniRoute](https://github.com/cheaper-inference/OmniRoute#-omniroute-in-action):** Huge thanks to Diego Souza and the OmniRoute open-source community for building the free local AI gateway that made multi-provider routing, quota pooling, and automatic `fill-first` failover effortless.
* **[Tavily](https://tavily.com):** For providing clean, LLM-ready web search results for missing schema fields.
