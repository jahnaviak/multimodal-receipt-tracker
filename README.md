# 🧾 Receipt Tracker

AI-powered receipt scanner that extracts, categorizes, and visualizes your expenses using Google Gemini and Streamlit.

## ✨ Features

- 📸 Upload a receipt photo and extract merchant, date, total, and line items automatically
- 🏷 Auto-categorizes expenses (Groceries, Dining, Transport, etc.)
- ✏️ Edit extracted fields before saving
- 📊 Dashboard with spending by category (donut chart) and monthly trends (bar chart)
- 🗂 History tab with search, category filter, and delete
- 💾 Persistent local storage — no database needed

---

## 🛠 Tech Stack

| Layer | Tool |
|---|---|
| UI | Streamlit |
| Vision AI | Google Gemini 2.5 Flash |
| Charts | Plotly |
| Data | Pandas |
| Storage | Local JSON file |

---

## 🚀 Getting Started

### 1. Clone the repo

```bash
git clone https://github.com/your-username/receipt-tracker.git
cd receipt-tracker
```

### 2. Create and activate a virtual environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Get a free Gemini API key

- Go to [aistudio.google.com](https://aistudio.google.com)
- Sign in with your Google account
- Click **Get API key** → **Create API key**
- Copy the key

### 5. Set up your `.env` file

Create a `.env` file in the project root:

```
GEMINI_API_KEY=your_key_here
```

### 6. Run the app

```bash
streamlit run app.py
```

---

## 📁 Project Structure

```
receipt-tracker/
├── app.py            # Streamlit UI (Upload, Dashboard, History tabs)
├── parser.py         # Gemini vision API — extracts structured data from receipt images
├── storage.py        # Read/write receipts to local JSON, analytics queries
├── requirements.txt
├── .env              # API key (never commit this)
├── .gitignore
└── data/
    └── receipts.json # Auto-created on first save
```

---

## 📦 Requirements

```
streamlit
google-genai
python-dotenv
pandas
plotly
pillow
```
