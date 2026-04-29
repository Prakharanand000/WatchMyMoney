"""
CoinLog MCP Server
------------------
A standalone Model Context Protocol server that exposes CoinLog's
expense tracking tools to Claude Desktop and any MCP-compatible client.

Users run this directly:
    python mcp_server.py --user-id 1

Then configure Claude Desktop to connect to it.
"""

import argparse
import json
import sys
import os
from datetime import date, datetime

# Add project root to path so we can import database modules
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from mcp.server import Server
    from mcp.server.stdio import stdio_server
    from mcp import types
except ImportError:
    print("ERROR: 'mcp' package not found. Run: pip install mcp", file=sys.stderr)
    sys.exit(1)

from database.db import get_db, init_db
from database.queries import (
    get_summary_stats,
    get_recent_transactions,
    get_category_breakdown,
    add_expense,
    get_expense_by_id,
    delete_expense_by_id,
    update_expense,
)

# ---------------------------------------------------------------------------
# Argument parsing — user must pass --user-id so the server knows whose
# data to operate on. This keeps the server simple and single-user.
# ---------------------------------------------------------------------------

parser = argparse.ArgumentParser(description="CoinLog MCP Server")
parser.add_argument(
    "--user-id",
    type=int,
    required=True,
    help="The CoinLog user ID whose expenses to manage (find it in coinlog.db)",
)
args = parser.parse_args()
USER_ID = args.user_id

CATEGORIES = ["Food", "Transport", "Bills", "Health", "Entertainment", "Shopping", "Other"]

# ---------------------------------------------------------------------------
# Server setup
# ---------------------------------------------------------------------------

server = Server("watchmymoney")


# ---------------------------------------------------------------------------
# Tool definitions
# ---------------------------------------------------------------------------

@server.list_tools()
async def list_tools() -> list[types.Tool]:
    return [
        types.Tool(
            name="add_expense",
            description=(
                "Add a new expense to CoinLog. "
                "Use this when the user says they spent money on something."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "amount": {
                        "type": "number",
                        "description": "Amount spent in rupees (e.g. 250.00)",
                    },
                    "category": {
                        "type": "string",
                        "description": f"Expense category. Must be one of: {', '.join(CATEGORIES)}",
                        "enum": CATEGORIES,
                    },
                    "date": {
                        "type": "string",
                        "description": "Date in YYYY-MM-DD format. Use today's date if not specified.",
                    },
                    "description": {
                        "type": "string",
                        "description": "Short description of what was purchased (e.g. 'Lunch at cafe')",
                    },
                },
                "required": ["amount", "category", "date", "description"],
            },
        ),
        types.Tool(
            name="get_spending_summary",
            description=(
                "Get a summary of total spending, transaction count, top category, "
                "and a breakdown by category. Optionally filter by date range."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "date_from": {
                        "type": "string",
                        "description": "Start date in YYYY-MM-DD format (optional). Leave empty for all time.",
                    },
                    "date_to": {
                        "type": "string",
                        "description": "End date in YYYY-MM-DD format (optional). Leave empty for all time.",
                    },
                },
                "required": [],
            },
        ),
        types.Tool(
            name="list_expenses",
            description=(
                "List recent expenses. Returns date, description, category, and amount "
                "for the most recent transactions."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "limit": {
                        "type": "integer",
                        "description": "Number of expenses to return (default: 10, max: 50)",
                        "default": 10,
                    },
                    "date_from": {
                        "type": "string",
                        "description": "Filter start date YYYY-MM-DD (optional)",
                    },
                    "date_to": {
                        "type": "string",
                        "description": "Filter end date YYYY-MM-DD (optional)",
                    },
                },
                "required": [],
            },
        ),
        types.Tool(
            name="edit_expense",
            description=(
                "Edit an existing expense by its ID. "
                "Use list_expenses first to find the ID of the expense to edit."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "id": {
                        "type": "integer",
                        "description": "The expense ID to edit",
                    },
                    "amount": {
                        "type": "number",
                        "description": "New amount (optional - omit to keep existing)",
                    },
                    "category": {
                        "type": "string",
                        "description": f"New category (optional). One of: {', '.join(CATEGORIES)}",
                        "enum": CATEGORIES,
                    },
                    "date": {
                        "type": "string",
                        "description": "New date YYYY-MM-DD (optional)",
                    },
                    "description": {
                        "type": "string",
                        "description": "New description (optional)",
                    },
                },
                "required": ["id"],
            },
        ),
        types.Tool(
            name="delete_expense",
            description=(
                "Permanently delete an expense by its ID. "
                "Use list_expenses first to find the correct ID. "
                "Always confirm with the user before deleting."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "id": {
                        "type": "integer",
                        "description": "The expense ID to delete",
                    },
                },
                "required": ["id"],
            },
        ),
        types.Tool(
            name="get_category_breakdown",
            description=(
                "Get spending broken down by category with amounts and percentages. "
                "Useful for understanding spending patterns."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "date_from": {
                        "type": "string",
                        "description": "Start date YYYY-MM-DD (optional)",
                    },
                    "date_to": {
                        "type": "string",
                        "description": "End date YYYY-MM-DD (optional)",
                    },
                },
                "required": [],
            },
        ),
    ]


# ---------------------------------------------------------------------------
# Tool execution
# ---------------------------------------------------------------------------

@server.call_tool()
async def call_tool(name: str, arguments: dict) -> list[types.TextContent]:
    today = date.today().isoformat()

    try:
        if name == "add_expense":
            expense_id = add_expense(
                USER_ID,
                float(arguments["amount"]),
                arguments["category"],
                arguments.get("date", today),
                arguments.get("description", ""),
            )
            result = {
                "status": "success",
                "id": expense_id,
                "message": (
                    f"Added expense: {arguments['description']} - "
                    f"₹{arguments['amount']} under {arguments['category']} "
                    f"on {arguments.get('date', today)}"
                ),
            }

        elif name == "get_spending_summary":
            date_from = arguments.get("date_from") or None
            date_to = arguments.get("date_to") or None
            stats = get_summary_stats(USER_ID, date_from, date_to)
            categories = get_category_breakdown(USER_ID, date_from, date_to)
            period = (
                f"{date_from} to {date_to}"
                if date_from and date_to
                else "All time"
            )
            result = {
                "period": period,
                "total_spent": f"₹{stats['total']}",
                "transaction_count": stats["count"],
                "top_category": stats["top_category"],
                "by_category": [
                    {
                        "category": c["name"],
                        "amount": f"₹{c['amount']}",
                        "percent": f"{c['percent']}%",
                    }
                    for c in categories
                ],
            }

        elif name == "list_expenses":
            limit = min(int(arguments.get("limit", 10)), 50)
            date_from = arguments.get("date_from") or None
            date_to = arguments.get("date_to") or None
            expenses = get_recent_transactions(USER_ID, limit=limit, date_from=date_from, date_to=date_to)
            result = {
                "count": len(expenses),
                "expenses": [
                    {
                        "id": e["id"],
                        "date": e["date"],
                        "description": e["description"],
                        "category": e["category"],
                        "amount": f"₹{e['amount']}",
                    }
                    for e in expenses
                ],
            }

        elif name == "edit_expense":
            expense_id = int(arguments["id"])
            existing = get_expense_by_id(expense_id, USER_ID)
            if not existing:
                result = {"status": "error", "message": f"Expense ID {expense_id} not found."}
            else:
                update_expense(
                    expense_id,
                    USER_ID,
                    float(arguments.get("amount", existing["amount"])),
                    arguments.get("category", existing["category"]),
                    arguments.get("date", existing["date"]),
                    arguments.get("description", existing["description"]),
                )
                result = {
                    "status": "success",
                    "message": f"Expense ID {expense_id} updated successfully.",
                }

        elif name == "delete_expense":
            expense_id = int(arguments["id"])
            existing = get_expense_by_id(expense_id, USER_ID)
            if not existing:
                result = {"status": "error", "message": f"Expense ID {expense_id} not found."}
            else:
                delete_expense_by_id(expense_id, USER_ID)
                result = {
                    "status": "success",
                    "message": (
                        f"Deleted: {existing['description']} - "
                        f"₹{existing['amount']} ({existing['category']}) "
                        f"on {existing['date']}"
                    ),
                }

        elif name == "get_category_breakdown":
            date_from = arguments.get("date_from") or None
            date_to = arguments.get("date_to") or None
            categories = get_category_breakdown(USER_ID, date_from, date_to)
            result = {
                "breakdown": [
                    {
                        "category": c["name"],
                        "amount": f"₹{c['amount']}",
                        "percent": f"{c['percent']}%",
                    }
                    for c in categories
                ]
            }

        else:
            result = {"status": "error", "message": f"Unknown tool: {name}"}

    except Exception as e:
        result = {"status": "error", "message": str(e)}

    return [types.TextContent(type="text", text=json.dumps(result, indent=2))]


# ---------------------------------------------------------------------------
# Run
# ---------------------------------------------------------------------------

async def main():
    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            server.create_initialization_options(),
        )


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
