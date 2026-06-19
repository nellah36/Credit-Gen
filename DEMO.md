# 🎬 Credit-Gen: Management Presentation Script

> **Goal:** Run through a flawless 15-minute demo to your internship manager, showing off both the UI aesthetics and the robust backend logic.

---

## 🛠 Pre-Demo Checklist
1. Make sure your Python virtual environment is activated (`source venv/bin/activate`).
2. Run the server using `bash run.sh` and ensure it says "Application startup complete".
3. Keep `http://localhost:8000/ui` open in your browser tab.
4. Have your `sample_transactions.csv` or code snippets ready in your code editor as backup.

---

## 🎤 The Script

### 1. The Hook (1-2 minutes)
**What to say:**
> "Hi [Manager's Name], today I'm excited to walk you through **Credit-Gen**. As we know, millions of fresh graduates in India lack a formal credit history. To solve this, I built an AI-powered Trust Score generator. It analyzes organic behavioral footprints—like UPI habits and utility bills—to underwrite them safely for Gupshup's fintech partners."

### 2. Live Platform Demo (3-4 minutes)
**What to do:**
- Go to the `localhost:8000/ui` page.
- Briefly gesture to the **"How It Works"** section.
- Type in a mock phone number (e.g., `9876543210`) but hit backspace to leave it blank and click **"Generate Score"** to casually show the red error handling you built (shows attention to detail).
- Then type the number again and hit **"Generate Score"**. 
- Wait for the spinner and the staggering animations to load.

**What to say:**
> "Let's run a live assessment. I enter the user's mobile number. In the background, this queries the mocked data schema we built for our MVP.
> 
> *[Animations Load]* 
> Notice the UI: I implemented Tailwind CSS with glass-morphic styles to make it feel premium. 
> The system has parsed their data and generated a score of **[Read the score, e.g., 685]**. The color dynamically changes based on the score risk tranche.
> 
> More importantly, our model isn't a black box. Below the score, you can see the LLM extracted exact **Stability Signals**, **Risk Signals**, and customized **Actionable Tips**. Up top, it even summarizes their **Financial Personality**."

### 3. Showcasing "Under the Hood" Logic (4-5 minutes)
**What to do:**
- Bring up your code editor. Open `app/prompts/scoring_prompts.py` and `app/services/llm_scoring.py`.

**What to say:**
> "To achieve this, I used **LangChain** and **Google Gemini 1.5**. Look at our core prompt here: I strictly constrained the persona to be an Indian fintech risk officer. 
> 
> The magic is in the fallback and edge-case handling. Even if the LLM API fails, I built a procedural behavioral fallback that mathematically evaluates `total_credits`, `total_debits`, and `avg_monthly_balances` to organically shift the score. It is never just a static dummy response; it reacts to real math."

### 4. Demonstrating the Score History (2 minutes)
**What to do:**
- In the browser, click the **"View Past Assessments"** link right under the header.
- On the history page, paste the exact same phone number you just used and click **"View History"**.

**What to say:**
> "Of course, lending requires tracking risk across time. I built a dedicated SQLite SQLAlchemy backend mapping users to their assessments. Our `/ui/history` route natively tracks their timeline. As you can see, the data is pulled directly from the database and sorted chronologically."

### 5. Closing & Trajectory (1-2 minutes)
**What to say:**
> "I built this entirely using modern tooling—FastAPI, Langchain, and Tailwind. I'm really proud of how the error handling and dynamic data integrations turned out. Next quarter, my goal is to eventually swap the mock database integrations with the official Account Aggregator (AA) framework.
> 
> Thank you for your time! I'm open to any questions about the system architecture or UI."
