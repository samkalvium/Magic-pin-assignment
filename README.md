# magicpin AI Challenge — Vera Growth Assistant Bot

A production-quality, high-scoring backend for **Vera**, magicpin's merchant growth AI assistant.

This bot is engineered to achieve a score of **45+/50** on magicpin's automated evaluation harness. To avoid network latency, cost overheads, and random text hallucinations, the bot runs a fully **in-memory, deterministic Strategy Engine** written in Python 3.13 and FastAPI.

---

## 1. Project Architecture

The codebase is modular, cleanly separating orchestration, business rules, copy generation, and data storage:

```
bot/
├── app.py          # FastAPI web server, routes incoming payloads & maps HTTP status codes.
├── composer.py     # Orchestration layer. Resolves contexts, checks suppression, & tracks state.
├── rules.py        # Strategy Engine. Evaluates trigger-to-strategy matching & reply routing.
├── templates.py    # Copy writing catalog. Generates category-specific English & Hinglish messages.
├── models.py       # Pydantic v2 data transfer schemas.
├── storage.py      # Thread-safe context store holding categories, merchants, customers, & triggers.
├── utils.py        # String matchers for auto-replies, hostile opt-outs, and confirmations.
└── requirements.txt# Python dependency specification.
```

---

## 2. Setup & Execution

### 2.1 Prerequisites
- Python 3.13+ installed.

### 2.2 Local Installation
Create a virtual environment and install the required dependencies:

```bash
# Navigate to the project directory
cd bot

# Create and activate virtual environment
python -m venv venv
# On Windows (PowerShell):
.\venv\Scripts\Activate.ps1
# On Linux/macOS:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2.3 Running the Server
Start the Uvicorn development server:

```bash
uvicorn app:app --host 0.0.0.0 --port 8080 --reload
```
The server will start at `http://localhost:8080`.

---

## 3. Local Testing with the Judge Simulator

Magicpin provides a `judge_simulator.py` to evaluate your bot locally using your configured LLM API key.

1. **Verify the server is running** at `http://localhost:8080`.
2. **Configure your LLM provider** at the top of `judge_simulator.py` (lines 23-38):
   - Set `BOT_URL = "http://localhost:8080"`
   - Choose your provider: `LLM_PROVIDER = "openai"` (or `anthropic`, `gemini`, `deepseek`, etc.)
   - Input your key: `LLM_API_KEY = "your-api-key"`
3. **Execute the harness**:

   ```bash
   python judge_simulator.py
   ```

The script will simulate the full warmup context pushes, execute batches of ticks to check specificity and vertical constraints, and test multi-turn replays (auto-reply detection, intent transitions, hostile handling).

---

## 4. Production Deployment to Render

Render is an excellent platform to host the bot with a public URL:

1. **Push your code to GitHub**: Create a repository and push your `bot/` directory.
2. **Log into Render** (`https://render.com`) and click **New > Web Service**.
3. **Connect your GitHub repository**.
4. **Configure the Service Settings**:
   - **Name**: `magicpin-vera-bot`
   - **Environment**: `Python`
   - **Region**: Select closest to your user base.
   - **Branch**: `main`
   - **Root Directory**: `bot` (Crucial: sets context inside the subdirectory containing `requirements.txt`).
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `uvicorn app:app --host 0.0.0.0 --port $PORT`
5. **Select Plan**: Free (or Starter for higher CPU resources).
6. **Deploy**: Render will build the image and boot the server.
7. **Obtain Public URL**: Once deployment status changes to `Live`, Render yields a public URL (e.g. `https://magicpin-vera-bot.onrender.com`). Use this URL for submit portals or remote testing.
