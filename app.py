import streamlit as st
import oracledb
import os
import uuid
from datetime import datetime

# ---------------------------
# Database Connection
# ---------------------------
def get_connection():
    return oracledb.connect(
        user="lostfound",
        password="lost123",
        dsn="localhost:1521/XEPDB1"
    )

# ---------------------------
# Streamlit Setup
# ---------------------------
st.set_page_config(page_title="Lost & Found | VIT", page_icon="🎒", layout="wide")

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

# ---------------------------
# Helper Functions
# ---------------------------
def register_user(email, password):
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT * FROM users WHERE email=:1", [email])
        if cur.fetchone():
            return False
        cur.execute("INSERT INTO users (email, password) VALUES (:1, :2)", [email, password])
        conn.commit()
        return True

def login_user(email, password):
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT * FROM users WHERE email=:1 AND password=:2", [email, password])
        return cur.fetchone() is not None

def add_item(data):
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO items (id, type, item_name, description, location, date_lost, email, image_path)
            VALUES (:1, :2, :3, :4, :5, :6, :7, :8)
        """, data)
        conn.commit()

def get_items(filter_type=None):
    with get_connection() as conn:
        cur = conn.cursor()
        if filter_type and filter_type != "All":
            cur.execute("SELECT * FROM items WHERE type=:1 ORDER BY date_lost DESC", [filter_type])
        else:
            cur.execute("SELECT * FROM items ORDER BY date_lost DESC")
        cols = [c[0] for c in cur.description]
        return [dict(zip(cols, row)) for row in cur.fetchall()]

def delete_item(item_id, email):
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT email FROM items WHERE id=:1", [item_id])
        row = cur.fetchone()
        if row and row[0] == email:
            cur.execute("DELETE FROM items WHERE id=:1", [item_id])
            conn.commit()
            return True
        return False

# ---------------------------
# Pages
# ---------------------------
def login_page():
    st.title("🎒 Lost & Found - VIT Portal")
    st.subheader("Login or Register with your VIT email")

    tab1, tab2 = st.tabs(["🔑 Login", "🆕 Register"])

    with tab1:
        email = st.text_input("Email", key="login_email")
        password = st.text_input("Password", type="password", key="login_pass")
        if st.button("Login"):
            if email.endswith("@vitstudent.ac.in") and login_user(email, password):
                st.session_state["user"] = email
                st.success("✅ Login successful")
                st.rerun()
            else:
                st.error("❌ Invalid credentials or email format.")

    with tab2:
        email = st.text_input("Email", key="reg_email")
        password = st.text_input("Password", type="password", key="reg_pass")
        if st.button("Register"):
            if not email.endswith("@vitstudent.ac.in"):
                st.error("Use your VIT email only!")
            elif register_user(email, password):
                st.success("✅ Registration successful! Please login.")
            else:
                st.error("User already exists.")

def add_item_page():
    st.header("🧳 Report Lost or Found Item")

    item_type = st.selectbox("Type", ["Lost", "Found"])
    name = st.text_input("Item Name")
    description = st.text_area("Description")
    location = st.text_input("Location")
    date_lost = st.date_input("Date")
    image = st.file_uploader("Upload Image", type=["jpg", "jpeg", "png"])

    if st.button("Submit"):
        img_path = ""
        if image:
            file_name = f"{uuid.uuid4().hex}_{image.name}"
            img_path = os.path.join(UPLOAD_DIR, file_name)
            with open(img_path, "wb") as f:
                f.write(image.getbuffer())

        add_item((
            str(uuid.uuid4()),
            item_type,
            name,
            description,
            location,
            date_lost,
            st.session_state["user"],
            img_path
        ))
        st.success("✅ Item added successfully!")

def view_items_page():
    st.header("📋 All Lost & Found Items")

    filter_type = st.selectbox("Filter by Type", ["All", "Lost", "Found"])
    items = get_items(filter_type)

    if not items:
        st.info("No items found.")
        return

    for item in items:
        st.subheader(f"{item['TYPE']} - {item['ITEM_NAME']}")
        st.write(f"📍 Location: {item['LOCATION']}")
        st.write(f"🗓 Date: {item['DATE_LOST']}")
        st.write(f"✉ Contact: {item['EMAIL']}")
        st.write(item['DESCRIPTION'])
        if item["IMAGE_PATH"] and os.path.exists(item["IMAGE_PATH"]):
            st.image(item["IMAGE_PATH"], width=300)
        if item["EMAIL"] == st.session_state["user"]:
            if st.button(f"🗑 Delete {item['ITEM_NAME']}", key=item["ID"]):
                if delete_item(item["ID"], item["EMAIL"]):
                    st.success("Item deleted.")
                    st.rerun()
        st.markdown("---")

# ---------------------------
# Navigation
# ---------------------------
if "user" not in st.session_state:
    login_page()
else:
    st.sidebar.title("🔎 Navigation")
    page = st.sidebar.radio("Go to", ["🏠 View Items", "➕ Add Item", "🚪 Logout"])
    st.sidebar.write(f"👤 Logged in as {st.session_state['user']}")

    if st.sidebar.button("Logout"):
        st.session_state.clear()
        st.rerun()

    if page == "🏠 View Items":
        view_items_page()
    elif page == "➕ Add Item":
        add_item_page()
