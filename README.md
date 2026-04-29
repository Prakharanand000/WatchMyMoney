# WatchMyMoney

A full-stack AI-powered personal expense tracker built with Flask, SQLite, and the Claude API. Also ships with a standalone MCP server so you can manage your expenses directly from Claude Desktop.

**GitHub:** [github.com/Prakharanand000/WatchMyMoney](https://github.com/Prakharanand000/WatchMyMoney)

---

## What it does

WatchMyMoney lets you track every rupee through two interfaces:

1. **Web app** - Add, edit, delete expenses with a clean black-and-white UI and a full dashboard with filters and category breakdowns
2. **AI chat** - Type naturally ("I spent ₹200 on lunch") and the AI logs it, answers spending questions, and manages your data
3. **Claude Desktop MCP** - Connect WatchMyMoney to Claude Desktop and manage expenses entirely through conversation, no browser needed

---

## Tech Stack

| Layer | Tech |
|---|---|
| Backend | Python 3, Flask |
| Database | SQLite (watchmymoney.db) |
| AI - Web | Anthropic Claude API (Haiku) with function calling |
| AI - Desktop | MCP server using the `mcp` Python library |
| Frontend | Jinja2, vanilla JS, CSS (black and white theme) |
| Auth | Werkzeug password hashing, Flask sessions |

---

## Project Structure

```
WatchMyMoney/
├── app.py                  # All Flask routes + AI chat endpoint
├── mcp_server.py           # Standalone MCP server for Claude Desktop
├── database/
│   ├── db.py               # SQLite connection, init, seed
│   └── queries.py          # All SQL query functions (CRUD + stats)
├── templates/
│   ├── base.html           # Shared layout with floating AI button
│   ├── landing.html        # Landing page with walkthrough modal
│   ├── login.html
│   ├── register.html
│   ├── profile.html        # Dashboard - stats, filters, transactions
│   ├── add_expense.html
│   ├── edit_expense.html
│   ├── chat.html           # AI assistant chat interface
│   ├── mcp.html            # MCP setup guide page
│   ├── terms.html
│   └── privacy.html
├── static/
│   ├── css/
│   │   ├── style.css       # Global styles (black and white theme)
│   │   ├── landing.css     # Landing page + walkthrough modal
│   │   └── profile.css     # Dashboard, forms, buttons
│   └── js/
│       └── main.js
├── tests/
│   └── test_06_date_filter_profile.py
├── .env                    # API key - never commit this
├── .gitignore
├── requirements.txt
└── README.md
```

---

## Web App Setup

### 1. Clone the repo

```cmd
git clone https://github.com/Prakharanand000/WatchMyMoney.git
cd WatchMyMoney
```

### 2. Create a virtual environment

```cmd
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Mac / Linux
```

### 3. Install dependencies

```cmd
pip install -r requirements.txt
```

### 4. Add your Anthropic API key

Create a `.env` file in the root folder:

```
ANTHROPIC_API_KEY=sk-ant-your-key-here
```

Get your free key at [console.anthropic.com](https://console.anthropic.com). New accounts get $5 free credits.

### 5. Run the app

```cmd
python app.py
```

Open **http://localhost:5001**

---

## MCP Server Setup (Claude Desktop)

The MCP server lets you use WatchMyMoney directly inside Claude Desktop with no browser needed.

### Quick config

After cloning and installing, add this to your Claude Desktop config file:

**Windows** - `%APPDATA%\Claude\claude_desktop_config.json`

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

**Mac / Linux** - `~/Library/Application Support/Claude/claude_desktop_config.json`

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

Replace `YourName` with your actual username and `1` with your user ID (almost always 1 for the first account). See `/mcp` in the web app for the full step-by-step guide.

### MCP tools available

| Tool | What it does |
|---|---|
| `add_expense` | Logs a new expense |
| `get_spending_summary` | Total, count, top category, breakdown |
| `list_expenses` | Recent transactions with IDs |
| `edit_expense` | Update any field by expense ID |
| `delete_expense` | Remove an expense by ID |
| `get_category_breakdown` | Spending by category with percentages |

---

## Features

### Dashboard
- Total spent, transaction count, top spending category
- Filter by: All Time, This Month, Last 3 Months, Last 6 Months, custom range
- Category breakdown with visual progress bars
- All transactions with inline Edit and Delete

### Add / Edit / Delete Expenses
- 7 categories: Food, Transport, Bills, Health, Entertainment, Shopping, Other

### AI Assistant (Web)
- Powered by Claude Haiku via function calling
- Floating AI button visible on every page after login
- Quick suggestion chips for common actions

### MCP Server (Claude Desktop)
- Full expense management via natural language in Claude Desktop
- No web browser needed
- Data stays entirely on your machine

---

## Demo Account

| Field | Value |
|---|---|
| Email | demo@watchmymoney.app |
| Password | demo123 |

---

## Running Tests

```cmd
pytest
pytest tests/ -v
```

---

## Notes

- `.env` contains your API key - never commit it (already in `.gitignore`)
- `watchmymoney.db` is your local SQLite database - also gitignored
- App runs on port 5001 by default
- The MCP server does not require the Flask web app to be running
