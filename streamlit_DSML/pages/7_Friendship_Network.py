import streamlit as st
import networkx as nx
import matplotlib.pyplot as plt
import pandas as pd
import plotly.express as px
from networkx.algorithms.community import greedy_modularity_communities


# ============================================================
# Page Setup
# Sets the browser tab title/icon and shows the page title.
# ============================================================
st.set_page_config(page_title="Friendship network", page_icon="🕸️")
st.title("Friendship Network")


# ============================================================
# Build the Friendship Graph
# Creates an empty network, then adds each friendship as an edge.
# Every pair below means those two people are friends.
# ============================================================
G = nx.Graph()

G.add_edges_from([
    ("Alice", "Bob"),
    ("Alice", "Charlie"),
    ("Bob", "Charlie"),
    ("Charlie", "Diana"),
    ("Diana", "Eve"),
    ("Bob", "Diana"),
    ("Frank", "Eve"),
    ("Eve", "Ian"),
    ("Diana", "Ian"),
    ("Ian", "Grace"),
    ("Grace", "Hannah"),
    ("Hannah", "Jack"),
    ("Grace", "Jack"),
    ("Charlie", "Frank"),
    ("Alice", "Eve"),
    ("Bob", "Jack"),
])


# ============================================================
# Most Connected People (Maximum Degree)
# Loops through each person's number of friends and keeps a
# list of everyone tied for the highest count, then shows them.
# ============================================================
max_degree = 0
max_person = []

for person, count in G.degree():
    if count >= max_degree:
        if count == max_degree:
            max_person.append(person)   # tie with the current highest: add to the list
        else:
            max_person = [person]       # new highest: start a fresh list
        max_degree = count

st.write(f"People with maximum degree (RED): {', '.join(max_person)}")


# ============================================================
# Network Drawing
# Draws the friendship graph with matplotlib and shows it on
# the page. People with the maximum degree are red, everyone
# else is light blue. Lines are friendships.
# seed=42 keeps the layout the same every time the page loads.
# ============================================================
pos = nx.spring_layout(G, seed=42)

# Build list of colors for drawing: red if maximum degree, light blue if not
degree_colors = ["tab:red" if n in max_person else "lightblue" for n in G.nodes()]

fig, ax = plt.subplots()
nx.draw(G, pos, ax=ax, with_labels=True, node_color=degree_colors, font_weight="bold", node_size=2000, font_size=10, edge_color="gray", arrows=True)
st.pyplot(fig)


# ============================================================
# Degree Centrality Heat Map
# Calculates each person's degree centrality (share of everyone
# else they're friends with), puts it in a table sorted highest
# first, and shows it as a heat map: light = low, dark = high.
# ============================================================
centrality = nx.degree_centrality(G)

cent_df = (
    pd.DataFrame(centrality.items(), columns=["Person", "Degree Centrality"])
    .sort_values("Degree Centrality", ascending=False)
    .set_index("Person")
)

fig = px.imshow(
    cent_df,
    color_continuous_scale=["#fde68a", "#4c1d95"],  # low = light yellow, high = dark purple
    text_auto=".3f",  # print each value with 3 decimals
    aspect="auto",
)
fig.update_traces(xgap=2, ygap=2, hovertemplate="%{y}: %{z:.3f}<extra></extra>")

st.subheader("Degree Centrality Heat Map")
st.plotly_chart(fig)


# ============================================================
# Betweenness & Closeness Centrality
# Betweenness: how often each person sits on the shortest path
# between two other people (who acts as a "bridge").
# Closeness: how few steps each person needs to reach everyone
# else (higher = closer to everybody).
# Shown as two tables side by side, highest first.
# ============================================================
betweenness_centrality = nx.betweenness_centrality(G)
closeness_centrality = nx.closeness_centrality(G)

left, right = st.columns(2)

with left:
    st.subheader("Betweenness Centrality")
    st.write("Identifies nodes that act as bridges in the network.")
    between_df = pd.DataFrame(betweenness_centrality.items(), columns=["Person", "Betweenness"])
    st.dataframe(between_df.sort_values("Betweenness", ascending=False).round(3), hide_index=True)

with right:
    st.subheader("Closeness Centrality")
    st.write("Measures how close a node is to all other nodes in the network.")
    close_df = pd.DataFrame(closeness_centrality.items(), columns=["Person", "Closeness"])
    st.dataframe(close_df.sort_values("Closeness", ascending=False).round(3), hide_index=True)




# ============================================================
# Community Detection
# Groups people into communities (friend groups) using greedy
# modularity: it starts with everyone alone and keeps merging
# the groups that are most tightly connected, then lists them.
# ============================================================
st.subheader("Community Detection")
st.write("Groups people who are more connected to each other than to the rest of the network.")

communities = greedy_modularity_communities(G)
for i, community in enumerate(communities, 1):
    st.write(f"Community {i}: {', '.join(sorted(community))}")


# ============================================================
# Community Drawing
# Gives each community its own color, then redraws the network
# (same layout as above) with each person colored by their group.
# ============================================================

# Assign a unique color to each community
palette = ["tab:blue", "tab:orange", "tab:green", "tab:red", "tab:purple"]
node_to_comm = {}

for c_index, comm in enumerate(communities):
    for node in comm:
        node_to_comm[node] = c_index

# Build list of colors for drawing
community_colors = [palette[node_to_comm[n]] for n in G.nodes()]

# Draw graph again with community colors
fig = plt.figure(figsize=(8, 6))
nx.draw(
    G, pos, with_labels=True, node_size=3000,
    node_color=community_colors, edge_color="gray",
    font_size=10, font_weight="bold", arrows=True
)
plt.title("Friendship Network Colored by Community")
st.pyplot(fig)


# ============================================================
# Influence
# Combines closeness (reaches everyone quickly) and betweenness
# (acts as a bridge) into one influence score:
#   1. Normalize each measure to 0-1 (lowest = 0, highest = 1)
#   2. Multiply them, then take the square root (geometric mean)
# Multiplying means a person must score well on BOTH to rank high.
# Then redraws the network (same layout) with the top person in green.
# ============================================================
st.subheader("Influence")
st.write("Who could spread information through the network the fastest?")
st.caption("Influence score combines closeness and betweenness centrality: Normalize each to 0-1, multiply, then take the square root. A high score means a person is both close to everyone and acts as a bridge.")

influence_df = pd.DataFrame({
    "Closeness": closeness_centrality,
    "Betweenness": betweenness_centrality,
})

# Step 1: normalize each column to 0-1 (min-max scaling)
normalized = (influence_df - influence_df.min()) / (influence_df.max() - influence_df.min())

# Step 2: multiply, then square root
influence_df["Influence Score"] = (normalized["Closeness"] * normalized["Betweenness"]) ** 0.5

influence_df = influence_df.sort_values("Influence Score", ascending=False)
st.dataframe(influence_df.round(3))

# The person at the top of the sorted table has the highest score
most_influential = influence_df.index[0]
st.write(f"Most influential person (GREEN): {most_influential}")

# Build list of colors for drawing: green if most influential, light blue if not
influence_colors = ["green" if n == most_influential else "lightblue" for n in G.nodes()]

fig, ax = plt.subplots()
nx.draw(
    G, pos, ax=ax, with_labels=True, node_size=2000,
    node_color=influence_colors, edge_color="gray",
    font_size=10, font_weight="bold",
)
st.pyplot(fig)


# ============================================================
# Findings
# Summary of what the analysis above shows about the network.
# ============================================================
st.subheader("Findings")
st.markdown("""
1. **Combining measures takes the right math.** Closeness and betweenness are on different scales
   (closeness runs 0.41–0.64 here, betweenness 0–0.25), so simply adding them lets one measure dominate.
   I first tried taking the squared log, but because every value is below 1, the logs are negative and
   squaring flips the order: Frank (0.009 betweenness) would have scored higher than Bob (0.250).
   What worked was to **normalize** each measure to 0–1, **multiply** them, then take the **square root**.
   Multiplying means a person has to score well on *both* to rank high, which fixes the problem
   of one really high score carrying someone who is weak in the other.

2. **Four people tie for the most friends.** Bob, Charlie, Diana and Eve each have 4 friends,
   so counting friends alone can't pick one most important person. The other measures were
   needed to break the tie.

3. **Being a bridge and reaching everyone fast are related.** Bob is first in both betweenness
   (0.250) and closeness (0.643), and Ian is near the top of both. People who sit between groups
   also tend to be a short distance from everyone. The two aren't the same thing, though:
   Diana is tied for 2nd in closeness but only 7th in betweenness.

4. **Combining closeness and betweenness gives a different ranking than either one alone.**
   Bob comes out on top every way, but the rest of the list moves. Diana drops from tied 2nd
   (closeness) to 5th, and Eve, who is 4th in both, rises to 3rd because she is solid at both.
   Grace drops from 5th in betweenness to 7th. Reading just one measure would give a different
   picture of who matters after Bob.

5. **The network has a weak point.** Community detection found three friend groups, and one of them
   (Grace, Hannah and Jack) connects to everyone else through only two friendships: Ian–Grace and
   Bob–Jack. If those two links broke, that group would be completely cut off.
""")
