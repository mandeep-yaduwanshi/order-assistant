from agent import createCustomerAgent, createAdminAgent
import streamlit as st
import os
from dotenv import load_dotenv


load_dotenv()
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "admin123")


st.set_page_config(page_title="Order Assistant", page_icon="🛒")


if "customer_agent" not in st.session_state:
    st.session_state.customer_agent = createCustomerAgent()
if "admin_agent" not in st.session_state:
    st.session_state.admin_agent = createAdminAgent()
if "customer_msgs" not in st.session_state:
    st.session_state.customer_msgs = []
if "admin_msgs" not in st.session_state:
    st.session_state.admin_msgs = []
if "admin_ok" not in st.session_state:
    st.session_state.admin_ok = False
if "role" not in st.session_state:
    st.session_state.role = "Customer"


with st.sidebar:
    st.markdown("### Mode")
    role = st.radio("Choose a role", ["Customer", "Admin"], label_visibility="collapsed")
    st.session_state.role = role

    st.divider()

    if role == "Customer":
        st.markdown("### Customer prompts")
        st.markdown("- Show me all TVs under ₹70000")
        st.markdown("- Recommend a mobile phone")
        st.markdown("- I want to buy 1 iPhone 15 Pro")
        st.markdown("- Track my order 1")
        st.markdown("- Cancel my order")
        st.markdown("- I want to return order 1")
        st.markdown("- Show my order history")
    else:
        st.markdown("### Admin prompts")
        st.markdown("- Ship order 2")
        st.markdown("- Mark order 1 as delivered")
        st.markdown("- Show me the sales report")
        st.markdown("- Analytics for iPhone 15 Pro")
        st.markdown("- How many orders are cancelled")

        st.divider()

        if st.session_state.admin_ok:
            st.success("Admin logged in")
            if st.button("Logout"):
                st.session_state.admin_ok = False
                st.session_state.admin_msgs = []
                st.rerun()
        else:
            pwd = st.text_input("Admin password", type="password")
            if st.button("Login"):
                if pwd == ADMIN_PASSWORD:
                    st.session_state.admin_ok = True
                    st.rerun()
                else:
                    st.error("Wrong password")


if st.session_state.role == "Customer":
    st.subheader("🛒 Customer Chat")
    st.caption("Order TVs, Fridges, Microwaves and Mobiles via chat")

    for msg in st.session_state.customer_msgs:
        st.chat_message(msg["role"]).markdown(msg["content"])

    q = st.chat_input("Ask me about products or your orders ...")
    if q:
        st.chat_message("user").markdown(q)
        st.session_state.customer_msgs.append({"role": "user", "content": q})
        with st.spinner("Thinking ..."):
            res = st.session_state.customer_agent.invoke(
                {"messages": [{"role": "user", "content": q}]},
                {"configurable": {"thread_id": "customer-1"}},
            )
            ans = res["messages"][-1].content
        st.session_state.customer_msgs.append({"role": "ai", "content": ans})
        st.chat_message("ai").markdown(ans)

else:
    st.subheader("🔒 Admin Chat")

    if not st.session_state.admin_ok:
        st.info("Please log in from the sidebar to use the admin chat.")
    else:
        st.caption("Manage orders and view sales analytics")

        for msg in st.session_state.admin_msgs:
            st.chat_message(msg["role"]).markdown(msg["content"])

        q = st.chat_input("Admin command ...")
        if q:
            st.chat_message("user").markdown(q)
            st.session_state.admin_msgs.append({"role": "user", "content": q})
            with st.spinner("Thinking ..."):
                res = st.session_state.admin_agent.invoke(
                    {"messages": [{"role": "user", "content": q}]},
                    {"configurable": {"thread_id": "admin-1"}},
                )
                ans = res["messages"][-1].content
            st.session_state.admin_msgs.append({"role": "ai", "content": ans})
            st.chat_message("ai").markdown(ans)
