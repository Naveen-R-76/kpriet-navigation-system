import streamlit as st
import heapq
import networkx as nx
import matplotlib.pyplot as plt
import sqlite3
from datetime import datetime
import pandas as pd

# ---------------- PAGE CONFIG ----------------
st.set_page_config(page_title="KPRIET Navigation", layout="centered")

# ---------------- SESSION ----------------
if "login" not in st.session_state:
    st.session_state.login = False

# ---------------- DATABASE ----------------
conn = sqlite3.connect("kpriet.db", check_same_thread=False)
c = conn.cursor()

c.execute("""
CREATE TABLE IF NOT EXISTS history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    start TEXT,
    end TEXT,
    path TEXT,
    cost INTEGER,
    time TEXT
)
""")
conn.commit()

# ---------------- LOGIN ----------------
if not st.session_state.login:
    st.title("🔐 KPRIET Login")

    username = st.text_input("Username")
    password = st.text_input("Password", type="password")

    if st.button("Login"):
        if username == "admin" and password == "123":
            st.session_state.login = True
            st.success("Login successful!")
            st.rerun()
        else:
            st.error("Invalid credentials")

# ---------------- MAIN APP ----------------
else:
    st.title("🏫 KPRIET Smart Campus Navigation System")
    st.write("Navigate easily inside KPRIET campus.")

    # Optional Image
    try:
        st.image("kpriet.jpg", caption="KPRIET Campus")
    except:
        pass

    if st.sidebar.button("Logout"):
        st.session_state.login = False
        st.rerun()

    menu = st.sidebar.selectbox("Menu", ["Navigate", "History", "Analytics"])

    # ---------------- CAMPUS MAP ----------------
    campus = {
        "Main Gate": {"Admin Block": 4, "Parking": 3},
        "Admin Block": {"Main Gate": 4, "CSE Block": 5, "ECE Block": 6},
        "CSE Block": {"Admin Block": 5, "Library": 3, "Canteen": 4},
        "ECE Block": {"Admin Block": 6, "Mechanical Block": 4},
        "Mechanical Block": {"ECE Block": 4, "Workshop": 3},
        "Library": {"CSE Block": 3, "Auditorium": 5},
        "Auditorium": {"Library": 5, "Playground": 6},
        "Canteen": {"CSE Block": 4, "Hostel": 7},
        "Hostel": {"Canteen": 7},
        "Playground": {"Auditorium": 6},
        "Workshop": {"Mechanical Block": 3},
        "Parking": {"Main Gate": 3}
    }

    # ---------------- BUILDING INFO ----------------
    info = {
        "Library": "📚 Central Library - Open 9AM to 5PM",
        "Canteen": "🍴 Food Court - Open till 6PM",
        "Auditorium": "🎤 Events and Seminars Hall",
        "Hostel": "🏠 Student Accommodation",
        "Playground": "🏏 Sports Area"
    }

    # ---------------- DIJKSTRA ----------------
    def shortest_path(graph, start, end):
        queue = [(0, start, [])]
        visited = set()

        while queue:
            cost, node, path = heapq.heappop(queue)

            if node in visited:
                continue

            path = path + [node]
            visited.add(node)

            if node == end:
                return cost, path

            for neighbor, weight in graph[node].items():
                heapq.heappush(queue, (cost + weight, neighbor, path))

        return float("inf"), []

    # ---------------- GRAPH ----------------
    def draw_graph(graph, path):
        G = nx.Graph()

        for node in graph:
            for neighbor in graph[node]:
                G.add_edge(node, neighbor)

        pos = nx.spring_layout(G)

        fig, ax = plt.subplots()
        nx.draw(G, pos, with_labels=True, node_size=2000, ax=ax)

        if len(path) > 1:
            edges = list(zip(path, path[1:]))
            nx.draw_networkx_edges(G, pos, edgelist=edges, width=4, ax=ax)

        return fig

    # ---------------- NAVIGATION ----------------
    if menu == "Navigate":
        st.header("📍 Find Shortest Path")

        locations = list(campus.keys())

        col1, col2 = st.columns(2)
        start = col1.selectbox("Start Location", locations)
        end = col2.selectbox("Destination", locations)

        if start in info:
            st.info(info[start])

        if st.button("Find Path"):
            if start == end:
                st.warning("Start and destination cannot be same")
            else:
                cost, path = shortest_path(campus, start, end)

                st.success(f"📏 Distance: {cost}")
                st.info(" ➝ ".join(path))

                fig = draw_graph(campus, path)
                st.pyplot(fig)

                # Save history
                c.execute("INSERT INTO history (start, end, path, cost, time) VALUES (?, ?, ?, ?, ?)",
                          (start, end, str(path), cost, datetime.now().strftime("%Y-%m-%d %H:%M")))
                conn.commit()

    # ---------------- HISTORY ----------------
    elif menu == "History":
        st.header("📜 Navigation History")

        data = c.execute("SELECT * FROM history").fetchall()

        if data:
            for row in data:
                st.write(f"📍 {row[1]} ➝ {row[2]}")
                st.write(f"🧭 Path: {row[3]}")
                st.write(f"📏 Distance: {row[4]}")
                st.write(f"⏱️ {row[5]}")
                st.write("---")
        else:
            st.info("No history available")

    # ---------------- ANALYTICS ----------------
    elif menu == "Analytics":
        st.header("📊 Usage Analytics")

        data = c.execute("SELECT start FROM history").fetchall()

        if data:
            df = pd.DataFrame(data, columns=["Start"])
            st.bar_chart(df["Start"].value_counts())
        else:
            st.info("No data to analyze")