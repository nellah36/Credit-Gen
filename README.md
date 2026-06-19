# 💳 Credit-Gen: Trust Score for New India

> **A Next-Gen AI-powered financial behavioral analysis engine generating reliable trust scores for unbanked and new-to-credit graduates.**

---

## 🎯 Overview & Problem Statement

India has a massive demographic of fresh college graduates who are entering the workforce without a formal credit history (New-to-Credit / NTC). Without a traditional credit score, these individuals are heavily penalized by legacy lending architectures and denied access to primary financial tools. 

**Credit-Gen** solves this by bridging the gap between passive behavioral data and reliable underwriting analytics. By parsing digital footprints—such as UPI volume, bill payment regularity, income consistency, and average bank balance—Credit-Gen utilizes a state-of-the-art LLM reasoning engine to organically output an organic, 300-900 normalized **Trust Score**.

## ✨ Key Features
- **Intelligent Behavioral Scoring:** Replaces legacy scoring with an AI-driven behavioral analysis model.
- **Dynamic Score Modeling:** Emits dynamic trust scores (between 520 and 780 for fresh graduates) based on mathematical and LLM-driven organic transaction variance.
- **Dual-Channel Assessment:** Seamlessly supports both a unified Web UI for visual assessment and background hook integrations (e.g., WhatsApp via Gupshup).
- **Explainable AI:** Does not treat scores as a black box. Each score yields rich *Stability Signals*, *Risk Signals*, actionable *Tips*, and a 1-sentence *Financial Personality*.
- **Score History Tracking:** Generates full interactive timeline tracking of user behavioral assessments.

---

## 🛠 Tech Stack

| Domain | Technology | Status |
|--------|------------|--------|
| **Backend** | ⚡ FastAPI | High-performance asynchronous REST API |
| **Database** | 🗄️ SQLite + SQLAlchemy | Lightweight footprint with ORM support |
| **LLM Engine** | 🧠 Google Gemini 1.5 + LangChain | Dynamic prompt reasoning & organic risk profiling |
| **Frontend** | 🎨 HTML + Tailwind CSS | Responsive, glass-morphism dashboard UI |
| **Integrations** | 💬 Gupshup Sandbox Webhooks | Automated omni-channel WhatsApp replies |

---

## 🏗 Architecture / System Design

1. **Client Interface:** User inputs data/phone through the modern web application or triggers a payload via the Gupshup WhatsApp webhook.
2. **Data Mock/Ingestion:** The FastAPI routing layer queries `mock_data` to simulate real-world Indian bank and UPI data schemas using randomized seed generation.
3. **Core Engine:** Transactions pass through procedural risk filters establishing a base assessment constraint based on liquidity ratios and income.
4. **LLM Orchestration:** `ChatGoogleGenerativeAI` consumes the data map along with stringent NTC guardrails to emit structured semantic analysis as JSON constraints. 
5. **Storage & Delivery:** Outputs are mapped into `TrustScoreResponse` structured models, cached via `SQLAlchemy`, and rendered intuitively back into the animated Tailwind DOM.

---

## 🚀 How to Run Locally

### For Ubuntu / Linux / macOS
```bash
# 1. Clone the repository
git clone https://github.com/your-username/credit-gen.git
cd credit-gen

# 2. Setup your virtual environment
python3 -m venv venv
source venv/bin/activate

# 3. Install requirements
pip install -r requirements.txt

# 4. Configure environmental variables
cp .env.example .env
# Edit .env with your Google Gemini / Gupshup API keys

# 5. Run the Server
bash run.sh
# The API will be live at http://localhost:8000
# The Web Dashboard will be live at http://localhost:8000/ui
```

### For Windows (PowerShell)
```powershell
# 1. Clone the repository
git clone https://github.com/your-username/credit-gen.git
cd credit-gen

# 2. Setup virtual environment
python -m venv venv
.\venv\Scripts\Activate

# 3. Install requirements
pip install -r requirements.txt

# 4. Configure environmental variables
copy .env.example .env

# 5. Run Uvicorn directly
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

---

## 📸 Screenshots & Demo

*(Replace placeholder links with actual hosted image assets when publishing)*

- **Main Dashboard UI:** `![Main Generator](https://via.placeholder.com/800x400?text=Credit-Gen+Dashboard)`
- **Dynamic Trust Score Result:** `![Score Breakdown](https://via.placeholder.com/800x400?text=Trust+Score+Animations)`
- **Score History UI:** `![Timeline Tracking](https://via.placeholder.com/800x400?text=Historical+Scores+View)`

---

## 🛣 Future Roadmap
Our goal is transitioning this high-fidelity prototype into a production-grade lending asset:
1. **Account Aggregator (AA) Integration:** Sunsetting the mock data pipeline in favor of official Sahamati AA pipelines to securely extract real bank statements.
2. **Advanced Weighting Models:** Furthering the Gemini LLM analysis to catch nuanced patterns like cross-bank wallet spoofing and hyper-local lending dependencies.
3. **Caching & Queue Architecture:** Refactoring the LLM execution pipeline into Celery + Redis workers to prevent API timeout snarls for high-volume WhatsApp concurrent webhooks.

---

## 🧠 Learnings & Challenges
Building Credit-Gen presented an invaluable foray into applying modern ML tooling to legacy fintech environments. 
- Structuring raw LLM text into predictable backend models required meticulous guardrails and strict prompt engineering limits to avoid "AI Hallucination" on critical financial metrics.
- Establishing dual channels (Web + WhatsApp webhook) taught crucial software architectural resilience, proving the need for abstracting core scoring services distinctly from the URL routers.
- The Tailwind frontend drastically enhanced the impact of the prototype, proving that algorithmic excellence requires great UX to command user trust.
