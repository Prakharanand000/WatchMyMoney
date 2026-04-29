# WatchMyMoney

**AI-powered personal expense tracker with native Claude Desktop integration.**

🔗 **Live Demo:** [watchmymoney.onrender.com](https://watchmymoney.onrender.com/)
📦 **GitHub:** [github.com/Prakharanand000/WatchMyMoney](https://github.com/Prakharanand000/WatchMyMoney)

> Shipped a full-stack AI expense tracker (Flask, SQLite, Claude API) with LLM function calling for natural language expense logging and auto-categorization; built a native MCP server enabling direct Claude Desktop integration, deployed on Render.

---

## Features

- **Natural language logging** — type "I spent ₹450 on groceries" and Claude parses, categorizes, and saves it automatically via function calling
- **AI Assistant** — floating chat interface on every page powered by Claude Haiku with 4 tools: add, list, summarize, delete expenses
- **MCP Server** — connect WatchMyMoney to Claude Desktop and manage expenses without opening a browser
- **Dashboard** — total spent, transaction count, top category, category breakdown with progress bars
- **Date filters** — All Time, This Month, Last 3 Months, Last 6 Months, or custom range
- **Full CRUD** — add, edit, delete expenses via forms or AI chat
- **Black and white design** — clean, minimal, no distractions

---

## Tech Stack

| Layer | Tech |
|---|---|
| Backend | Python 3, Flask |
| Database | SQLite |
| AI | Anthropic Claude API (Haiku) — function calling |
| MCP | `mcp` Python library — stdio transport |
| Frontend | Jinja2, vanilla JS, CSS |
| Auth | Werkzeug password hashing, Flask sessions |
| Deployment | Render (free tier) |

---

## Project Structure

```
WatchMyMoney/
├── app.py                  # All Flask routes + AI chat endpoint
├── mcp_server.py           # Standalone MCP server for Claude Desktop
├── database/
│   ├── db.py               # SQLite connection, init, seed
│   └── queries.py          # CRUD + stats query functions
├── templates/
│   ├── base.html           # Shared layout + floating AI button
│   ├── landing.html        # Landing page + walkthrough modal
│   ├── profile.html        # Dashboard
│   ├── chat.html           # AI assistant interface
│   ├── mcp.html            # MCP setup guide
│   └── ...
├── static/
│   └── css/
│       ├── style.css
│       ├── landing.css
│       └── profile.css
├── render.yaml             # Render deployment config
├── requirements.txt
└── README.md
```

---

## Local Setup

```bash
git clone https://github.com/Prakharanand000/WatchMyMoney.git
cd WatchMyMoney

python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Mac / Linux

pip install -r requirements.txt
```

Create a `.env` file:
```
ANTHROPIC_API_KEY=sk-ant-your-key-here
```

Run:
```bash
python app.py
```

Open **http://localhost:5001**

---

## MCP Server — Claude Desktop Integration

Connect WatchMyMoney to Claude Desktop so you can manage expenses entirely through conversation.

### Config — Windows
```json
{
  "mcpServers": {
    "watchmymoney": {
      "command": "C:\\Users\\YourName\\WatchMyMoney\\venv\\Scripts\\python.exe",
      "args": [
        "C:\\Users\\YourName\\WatchMyMoney\\mcp_server.py",
        "--user-id",
        "1"
      ]
    }
  }
}
```

### Config — Mac / Linux
```json
{
  "mcpServers": {
    "watchmymoney": {
      "command": "/Users/YourName/WatchMyMoney/venv/bin/python",
      "args": [
        "/Users/YourName/WatchMyMoney/mcp_server.py",
        "--user-id",
        "1"
      ]
    }
  }
}
```

Add this to `%APPDATA%\Claude\claude_desktop_config.json` (Windows) or `~/Library/Application Support/Claude/claude_desktop_config.json` (Mac), restart Claude Desktop, and look for the hammer icon (⚒) in the chat input.

Full setup guide at [watchmymoney.onrender.com/mcp](https://watchmymoney.onrender.com/mcp)

---

## MCP Tools

| Tool | Description |
|---|---|
| `add_expense` | Log a new expense |
| `get_spending_summary` | Total, count, top category, breakdown |
| `list_expenses` | Recent transactions with IDs |
| `edit_expense` | Update any field by expense ID |
| `delete_expense` | Remove an expense by ID |
| `get_category_breakdown` | Spending by category with percentages |

---

## Demo Account

| Field | Value |
|---|---|
| Email | demo@watchmymoney.app |
| Password | demo123 |

---

## Deployment

Deployed on Render free tier. To deploy your own instance:

1. Fork the repo
2. Create a new Web Service on [render.com](https://render.com) connected to your fork
3. Add `ANTHROPIC_API_KEY` as an environment variable
4. Set start command to `python -m gunicorn app:app`
5. Deploy

---

## Notes

- `.env` and `*.db` files are gitignored — never committed
- The MCP server runs fully locally — expense data never leaves your machine when using Claude Desktop
- App runs on port 5001 locally, Render handles the port automatically in production
