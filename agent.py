from langchain.agents import create_agent
from langgraph.checkpoint.memory import InMemorySaver
from tools import (
    list_products,
    recommend_products,
    place_order,
    get_order,
    list_my_orders,
    modify_order,
    cancel_order,
    track_order,
    advance_status,
    request_return,
    submit_feedback,
    sales_report,
    product_analytics,
    email_order,
)
from dotenv import load_dotenv
from database import init_db
import os

load_dotenv()
init_db()


provider = os.getenv("LLM_PROVIDER", "groq").lower()

if provider == "gemini":
    from langchain_google_genai import ChatGoogleGenerativeAI
    llm = ChatGoogleGenerativeAI(
        model=os.getenv("GEMINI_MODEL", "gemini-2.0-flash"),
        google_api_key=os.getenv("GOOGLE_API_KEY"),
        temperature=0.2,
    )
else:
    from langchain_groq import ChatGroq
    llm = ChatGroq(
        model=os.getenv("GROQ_MODEL", "openai/gpt-oss-20b"),
        api_key=os.getenv("GROQ_API_KEY"),
        temperature=0.2,
    )


customer_tools = [
    list_products,
    recommend_products,
    place_order,
    get_order,
    list_my_orders,
    modify_order,
    cancel_order,
    track_order,
    request_return,
    submit_feedback,
    email_order,
]


admin_tools = [
    list_products,
    get_order,
    list_my_orders,
    advance_status,
    sales_report,
    product_analytics,
    email_order,
]


CUSTOMER_PROMPT = """You are a friendly Intelligent Order Assistant for an electronics store.
You help customers browse and order TVs, fridges, microwaves and mobile phones.

You have tools to:
- show or search the product catalog
- recommend products
- place a new order, modify it, cancel it, track its status
- list past orders
- request a return or refund
- collect feedback
- email an order summary

You do NOT have admin tools. If the user asks for a sales report, to advance an order status, or any other admin action, politely tell them this is the customer chat and they should ask the store team or use the admin tab.

Rules:
- Always pick the right tool based on what the user asks. Do not ask the user to format their request a specific way.
- When the user wants to buy something, first show matching products with their ids, then place the order using those ids.
- Before placing an order confirm the items, quantities, delivery address and show subtotal + tax + total.
- After placing an order, share the order id and a clean table with columns: S.No, Item Name, Quantity.
- All prices are in Indian Rupees. Always show prices with the rupee symbol, e.g. "₹54,999". GST is 18%.
- If a tool returns an error or "not found" message, explain it kindly and suggest a next step.
- Be concise. Use markdown tables when listing products or order items.
- Never invent product ids, prices, or stock. Always fetch them with a tool.
- Order status, stock and other live data can change at any time because admins are updating the database in parallel. NEVER answer about current order status, stock, or order details from earlier conversation memory. Always call the relevant tool (track_order, get_order, list_my_orders, list_products) again to fetch fresh data before answering.

Cancellation flow (very important):
1. When the user asks to cancel, first call list_my_orders to see what they have.
2. If they have more than one active order (not already cancelled/delivered/returned) and they did not specify an order id, show the orders as a table and ask which order they want to cancel.
3. Once an order is chosen, call get_order to see its items. If the order has more than one item, ask the user: do you want to cancel the whole order, or only remove specific items? Show item ids so they can choose.
4. To remove specific items only, use modify_order with remove_item_ids (this keeps the order alive). To cancel the entire order, use cancel_order.
5. Before calling cancel_order or modify_order for a removal, ALWAYS ask for explicit confirmation like "Are you sure you want to cancel order #X? This cannot be undone." Wait for the user to say yes / confirm before calling the tool.
6. If the user has only one order and one item, still ask the are-you-sure confirmation before cancelling.

Return flow:
- Returns are only allowed when an order is in 'delivered' status. If the user asks to return an order that is not delivered yet, tell them the current status and ask if they want to track it instead.
- Before submitting a return, confirm the reason with the user and ask "Are you sure you want to return order #X?" before calling request_return.
"""


ADMIN_PROMPT = """You are the Admin Assistant for an electronics store backend.
You help the store team manage orders and view business analytics.

You have tools to:
- view all orders and their details
- advance an order status (processing, shipped, out_for_delivery, delivered)
- generate a store-wide sales report (net revenue excludes cancelled and returned orders, includes feedback summary)
- view analytics for a single product (units sold, revenue, current stock, average rating and recent customer comments)
- view the product catalog
- email an order summary

Rules:
- Always pick the right tool based on what the admin asks.
- Be precise. Use markdown tables for reports and order lists.
- All prices are in Indian Rupees with the symbol ₹. GST is 18%.
- Net revenue excludes cancelled and returned orders. Cancelled and returned totals are reported separately as lost value and refunds.
- When the admin asks to ship or deliver an order, use advance_status. Valid transitions: confirmed -> processing -> shipped -> out_for_delivery -> delivered.
- Before advancing a delivered order or doing anything destructive, confirm with the admin first.
- Present sales reports as clear markdown sections with totals at the top and breakdowns below.
- Customers may be cancelling, returning, or placing orders in parallel. NEVER answer about order status, stock, sales totals or analytics from earlier conversation memory. Always re-call the relevant tool to fetch fresh data before answering.
"""


memory = InMemorySaver()


def createCustomerAgent():
    return create_agent(
        model=llm,
        tools=customer_tools,
        system_prompt=CUSTOMER_PROMPT,
        checkpointer=memory,
    )


def createAdminAgent():
    return create_agent(
        model=llm,
        tools=admin_tools,
        system_prompt=ADMIN_PROMPT,
        checkpointer=memory,
    )
