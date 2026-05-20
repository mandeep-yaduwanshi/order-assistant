# 🛒 Order Assistant

An AI-powered order management chatbot built with **Streamlit**, **LangChain**, and **LangGraph**. Supports both Customer and Admin roles with natural language interaction.

---

## ✨ Features

- 🤖 **AI Chat Interface** — Talk to an intelligent agent to browse, order, and track products
- 👤 **Customer Mode** — Browse products, place orders, track delivery, cancel or return orders
- 🔒 **Admin Mode** — Password-protected admin panel to manage orders and view sales analytics
- 📦 **Order Management** — Full order lifecycle: pending → shipped → delivered
- 📊 **Sales Analytics** — AI-generated sales reports and product analytics
- 📧 **Email Notifications** — Automatic order confirmation emails via SMTP
- 🧠 **Dual LLM Support** — Works with both Groq and Google Gemini

---

## 🛠️ Tech Stack

| Layer | Technology |
|-------|------------|
| Frontend | Streamlit |
| AI Agent | LangChain + LangGraph |
| LLM | Groq / Google Gemini |
| Database | SQLite + SQLAlchemy |
| Email | SMTP (Gmail) |
| Language | Python |

---

## 📁 Project Structure

```
OrderAssistant/
├── app.py           # Streamlit UI — Customer & Admin chat
├── agent.py         # LangChain/LangGraph agent setup
├── tools.py         # Agent tools (place order, track, analytics...)
├── database.py      # SQLAlchemy models & DB seed data
├── requirements.txt
├── .env.example     # Environment variable template
└── README.md
```

---

## 🚀 Getting Started

### 1. Clone the Repository
```bash
git clone https://github.com/mandeep-yaduwanshi/order-assistant.git
cd order-assistant
```

### 2. Create a Virtual Environment
```bash
python -m venv env
env\Scripts\activate   # Windows
source env/bin/activate  # Mac/Linux
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Set Up Environment Variables
```bash
cp .env.example .env
```
Then edit `.env` and fill in your API keys.

### 5. Run the App
```bash
streamlit run app.py
```

Open your browser at: `http://localhost:8501`

---

## 💬 Example Prompts

**Customer:**
- "Show me all TVs under ₹70000"
- "I want to buy 1 iPhone 15 Pro"
- "Track my order 1"
- "Cancel my order"

**Admin:**
- "Ship order 2"
- "Show me the sales report"
- "Analytics for iPhone 15 Pro"

---

## ⚙️ Environment Variables

| Variable | Description |
|----------|-------------|
| `LLM_PROVIDER` | `groq` or `gemini` |
| `GROQ_API_KEY` | Your Groq API key |
| `GOOGLE_API_KEY` | Your Google API key |
| `SMTP_USER` | Gmail address for sending emails |
| `SMTP_PASS` | Gmail app password |
| `ADMIN_PASSWORD` | Password for admin login |

---

## 👨‍💻 Author

**Mandeep Yaduwanshi**
- 📧 mandeepyaduwanshi5@gmail.com
- 🔗 [LinkedIn](https://linkedin.com/in/mandeep-yaduwanshi)
- 🐙 [GitHub](https://github.com/mandeep-yaduwanshi)

---

## 📄 License

This project is open source and available under the [MIT License](LICENSE).
