# admin_dashboard.py
import json
import networkx as nx
import plotly.graph_objects as go
from dash import Dash, dcc, html, Input, Output, callback_context
import dash_bootstrap_components as dbc
from datetime import datetime
import numpy as np

# ========== CONFIG ==========
class Config:
    MATCH_WEIGHTS = {
        'budget': 20,
        'cleanliness': 15,
        'personality': 15,
        'noise': 15,
        'smoking': 10,
        'interests': 15,
        'age': 10
    }
    
    GRAPH_COLORS = {
        'highlight_node': '#FF6B6B',
        'top5_node': '#FFC107',
        'normal_node': '#4ECDC4',
        'top5_edge': '#2CA02C',
        'normal_edge': '#A0A0A0'
    }

# ========== CLASS USER ==========
class User:
    def __init__(self, data, is_dummy=True):
        self.id = data.get("id")
        self.name = data.get("name")
        self.birthday = data.get("birthday")
        self.location = data.get("location")
        self.gender = data.get("gender")
        self.interests = data.get("interests", [])
        self.personality = data.get("personality")
        self.smoking = data.get("smoking")
        self.cleanliness = data.get("cleanliness")
        self.noise_tolerance = data.get("noise_tolerance")
        self.budget = data.get("budget")
        
        pref = data.get("preference", {})
        self.pref_budget_diff = pref.get("budget_diff", 500000)
        self.pref_cleanliness = pref.get("cleanliness", "dont care")
        self.pref_personality = pref.get("personality", "either")
        self.pref_noise = pref.get("noise_tolerance", "dont care")
        self.pref_smoking = pref.get("smoking", "i dont mind")
        self.pref_interest_option = pref.get("interest_option", "dont mind")
        self.pref_age_option = pref.get("age_option", "dont mind")
        
        self.is_dummy = is_dummy
    
    def get_age(self):
        if not self.birthday:
            return 22
        try:
            born = datetime.strptime(self.birthday, "%Y-%m-%d")
            today = datetime.now()
            age = today.year - born.year
            if (today.month, today.day) < (born.month, born.day):
                age -= 1
            return age
        except (ValueError, TypeError):
            return 22
    
    def calculate_match_score(self, other_user):
        # Same gender only
        if self.gender != other_user.gender:
            return 0
        
        score = 0
        total_weight = 0
        
        # Budget (20%)
        w = Config.MATCH_WEIGHTS['budget']
        total_weight += w
        budget_diff = abs(self.budget - other_user.budget)
        if budget_diff <= self.pref_budget_diff:
            score += w
        elif budget_diff <= self.pref_budget_diff * 2:
            score += w * 0.6
        elif budget_diff <= self.pref_budget_diff * 3:
            score += w * 0.3
        else:
            score += w * 0.1
        
        # Cleanliness (15%)
        w = Config.MATCH_WEIGHTS['cleanliness']
        total_weight += w
        cleanliness_order = {"very clean": 3, "moderate": 2, "dont care": 1}
        pref_val = cleanliness_order.get(self.pref_cleanliness, 2)
        other_val = cleanliness_order.get(other_user.cleanliness, 2)
        if self.pref_cleanliness == "dont care":
            score += w
        elif other_val >= pref_val:
            score += w
        elif other_val == pref_val - 1:
            score += w * 0.5
        else:
            score += w * 0.2
        
        # Personality (15%)
        w = Config.MATCH_WEIGHTS['personality']
        total_weight += w
        if self.pref_personality == "either":
            score += w
        elif self.pref_personality == other_user.personality:
            score += w
        else:
            score += 0
        
        # Noise (15%)
        w = Config.MATCH_WEIGHTS['noise']
        total_weight += w
        noise_order = {"easily disturbed": 3, "moderate": 2, "dont care": 1}
        pref_noise = noise_order.get(self.pref_noise, 2)
        other_noise = noise_order.get(other_user.noise_tolerance, 2)
        if self.pref_noise == "dont care":
            score += w
        elif other_noise <= pref_noise:
            score += w
        elif other_noise == pref_noise + 1:
            score += w * 0.5
        else:
            score += w * 0.2
        
        # Smoking (10%)
        w = Config.MATCH_WEIGHTS['smoking']
        total_weight += w
        if self.pref_smoking == "i dont mind":
            score += w
        elif self.pref_smoking == "i prefer someone who dont smoke" and other_user.smoking == "i don't smoke":
            score += w
        else:
            score += 0
        
        # Interests (15%)
        w = Config.MATCH_WEIGHTS['interests']
        total_weight += w
        if self.pref_interest_option == "dont mind":
            score += w
        else:
            shared = len(set(other_user.interests) & set(self.interests))
            if shared >= 3:
                score += w
            elif shared == 2:
                score += w * 0.66
            elif shared == 1:
                score += w * 0.33
            else:
                score += 0
        
        # Age (10%)
        w = Config.MATCH_WEIGHTS['age']
        total_weight += w
        if self.pref_age_option == "dont mind":
            score += w
        else:
            age_diff = abs(self.get_age() - other_user.get_age())
            if age_diff == 0:
                score += w
            elif age_diff <= 2:
                score += w * 0.7
            elif age_diff <= 4:
                score += w * 0.4
            else:
                score += w * 0.1
        
        return (score / total_weight) * 100
    
    # Calculate match score IGNORING gender (for layout purposes only)
    def calculate_match_score_no_gender(self, other_user):
        score = 0
        total_weight = 0
        
        # Budget (20%)
        w = Config.MATCH_WEIGHTS['budget']
        total_weight += w
        budget_diff = abs(self.budget - other_user.budget)
        if budget_diff <= self.pref_budget_diff:
            score += w
        elif budget_diff <= self.pref_budget_diff * 2:
            score += w * 0.6
        elif budget_diff <= self.pref_budget_diff * 3:
            score += w * 0.3
        else:
            score += w * 0.1
        
        # Cleanliness (15%)
        w = Config.MATCH_WEIGHTS['cleanliness']
        total_weight += w
        cleanliness_order = {"very clean": 3, "moderate": 2, "dont care": 1}
        pref_val = cleanliness_order.get(self.pref_cleanliness, 2)
        other_val = cleanliness_order.get(other_user.cleanliness, 2)
        if self.pref_cleanliness == "dont care":
            score += w
        elif other_val >= pref_val:
            score += w
        elif other_val == pref_val - 1:
            score += w * 0.5
        else:
            score += w * 0.2
        
        # Personality (15%)
        w = Config.MATCH_WEIGHTS['personality']
        total_weight += w
        if self.pref_personality == "either":
            score += w
        elif self.pref_personality == other_user.personality:
            score += w
        else:
            score += 0
        
        # Noise (15%)
        w = Config.MATCH_WEIGHTS['noise']
        total_weight += w
        noise_order = {"easily disturbed": 3, "moderate": 2, "dont care": 1}
        pref_noise = noise_order.get(self.pref_noise, 2)
        other_noise = noise_order.get(other_user.noise_tolerance, 2)
        if self.pref_noise == "dont care":
            score += w
        elif other_noise <= pref_noise:
            score += w
        elif other_noise == pref_noise + 1:
            score += w * 0.5
        else:
            score += w * 0.2
        
        # Smoking (10%)
        w = Config.MATCH_WEIGHTS['smoking']
        total_weight += w
        if self.pref_smoking == "i dont mind":
            score += w
        elif self.pref_smoking == "i prefer someone who dont smoke" and other_user.smoking == "i don't smoke":
            score += w
        else:
            score += 0
        
        # Interests (15%)
        w = Config.MATCH_WEIGHTS['interests']
        total_weight += w
        if self.pref_interest_option == "dont mind":
            score += w
        else:
            shared = len(set(other_user.interests) & set(self.interests))
            if shared >= 3:
                score += w
            elif shared == 2:
                score += w * 0.66
            elif shared == 1:
                score += w * 0.33
            else:
                score += 0
        
        # Age (10%)
        w = Config.MATCH_WEIGHTS['age']
        total_weight += w
        if self.pref_age_option == "dont mind":
            score += w
        else:
            age_diff = abs(self.get_age() - other_user.get_age())
            if age_diff == 0:
                score += w
            elif age_diff <= 2:
                score += w * 0.7
            elif age_diff <= 4:
                score += w * 0.4
            else:
                score += w * 0.1
        
        return (score / total_weight) * 100


# ========== LOAD DATA ==========
def load_dummy_users(filepath="data/dummy_users.json"):
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return [User(u, is_dummy=True) for u in data.get("users", [])]
    except FileNotFoundError:
        print(f"Warning: {filepath} not found. Using empty dataset.")
        return []
    except json.JSONDecodeError:
        print(f"Warning: {filepath} contains invalid JSON. Using empty dataset.")
        return []


real_user_data = {
    "id": "nestie_001",
    "name": "Nestie",
    "birthday": "2002-03-15",
    "location": "Bandung",
    "gender": "Female",
    "interests": ["animals", "literature/books", "culinary and food"],
    "personality": "introvert",
    "smoking": "i don't smoke",
    "cleanliness": "very clean",
    "noise_tolerance": "easily disturbed",
    "budget": 1500000,
    "preference": {
        "budget_diff": 500000,
        "cleanliness": "very clean",
        "personality": "introvert",
        "noise_tolerance": "easily disturbed",
        "smoking": "i prefer someone who dont smoke",
        "interest_option": "share interest",
        "age_option": "same age"
    }
}

real_user = User(real_user_data, is_dummy=False)

all_dummy = load_dummy_users()
available_locations = sorted(set([u.location for u in all_dummy] + [real_user.location]))


# ========== FUNGSI GRAF PER LOKASI ==========
def build_graph_for_location(location, min_match=0):
    users_in_location = [u for u in all_dummy if u.location == location]
    if real_user.location == location:
        users_in_location = [real_user] + users_in_location
    
    if len(users_in_location) < 2:
        return None, [], None, None
    
    n = len(users_in_location)
    
    # Pre-calculate user data
    user_data = [{
        'name': u.name, 
        'gender': u.gender, 
        'personality': u.personality,
        'cleanliness': u.cleanliness, 
        'noise': u.noise_tolerance,
        'smoking': u.smoking, 
        'budget': u.budget,
        'interests': ", ".join(u.interests),
        'type': "real" if u.id == real_user.id else "dummy",
        'age': u.get_age()
    } for u in users_in_location]
    
    # BUILD LAYOUT GRAPH (ignoring gender - so nodes cluster naturally)
    layout_graph = nx.Graph()
    for i, data in enumerate(user_data):
        layout_graph.add_node(i, **data)
    
    # Calculate match scores ignoring gender for layout
    layout_matrix = np.zeros((n, n))
    for i in range(n):
        for j in range(n):
            if i != j:
                layout_matrix[i][j] = users_in_location[i].calculate_match_score_no_gender(users_in_location[j])
    
    # Add edges for layout (all pairs, weighted by match)
    for i in range(n):
        for j in range(i+1, n):
            weight = (layout_matrix[i][j] + layout_matrix[j][i]) / 2
            if weight > 0:
                layout_graph.add_edge(i, j, weight=weight)
    
    # BUILD ACTUAL GRAPH (with gender filter)
    G = nx.Graph()
    for i, data in enumerate(user_data):
        G.add_node(i, **data)
    
    # Calculate real match scores (same gender only)
    match_matrix = np.zeros((n, n))
    for i in range(n):
        for j in range(n):
            if i != j:
                match_matrix[i][j] = users_in_location[i].calculate_match_score(users_in_location[j])
    
    # Add edges for real matches
    for i in range(n):
        for j in range(i+1, n):
            weight = (match_matrix[i][j] + match_matrix[j][i]) / 2
            if weight >= min_match:
                G.add_edge(i, j, weight=weight, label=f"{weight:.0f}%")
    
    # Compute positions using layout graph (natural clustering)
    pos = nx.spring_layout(layout_graph, k=2.5, seed=42, iterations=100)
    
    return G, users_in_location, match_matrix, pos


# ========== FUNGSI PLOTLY ==========
def create_figure(G, location_name, pos, highlight_node=None, top5_indices=None):
    if G is None or len(G.nodes) < 2:
        fig = go.Figure()
        fig.add_annotation(text="Not enough users in this location", x=0.5, y=0.5, showarrow=False)
        return fig
    
    edges_top5 = []
    edges_others = []
    
    if highlight_node is not None and top5_indices is not None:
        for edge in G.edges():
            u, v = edge
            if u == highlight_node or v == highlight_node:
                other = v if u == highlight_node else u
                if other in top5_indices:
                    edges_top5.append(edge)
                else:
                    edges_others.append(edge)
            else:
                edges_others.append(edge)
    else:
        edges_others = list(G.edges())
    
    traces = []
    
    # Edge biasa (opacity 0.3)
    if edges_others:
        x, y = [], []
        for u, v in edges_others:
            x += [pos[u][0], pos[v][0], None]
            y += [pos[u][1], pos[v][1], None]
        traces.append(go.Scatter(
            x=x, y=y, mode='lines', 
            line=dict(width=1.5, color=Config.GRAPH_COLORS['normal_edge']),
            opacity=0.3, hoverinfo='none', name='All Connections'
        ))
    
    # Edge top5 (opacity 1)
    if edges_top5:
        x, y = [], []
        for u, v in edges_top5:
            x += [pos[u][0], pos[v][0], None]
            y += [pos[u][1], pos[v][1], None]
        traces.append(go.Scatter(
            x=x, y=y, mode='lines', 
            line=dict(width=4, color=Config.GRAPH_COLORS['top5_edge']),
            opacity=1.0, hoverinfo='none', name='Top 5 Connection'
        ))
    
    # Node
    node_x, node_y, node_colors, node_sizes, node_text, node_names = [], [], [], [], [], []
    for node in G.nodes():
        node_x.append(pos[node][0])
        node_y.append(pos[node][1])
        node_names.append(G.nodes[node]['name'])
        
        if highlight_node == node:
            node_colors.append(Config.GRAPH_COLORS['highlight_node'])
            node_sizes.append(38)
        elif top5_indices and node in top5_indices:
            node_colors.append(Config.GRAPH_COLORS['top5_node'])
            node_sizes.append(30)
        else:
            # Color by gender for visual distinction
            if G.nodes[node]['gender'] == 'Female':
                node_colors.append('#FF69B4')  # Pink for female
            else:
                node_colors.append('#4169E1')  # Blue for male
            node_sizes.append(24)
        
        node_text.append(
            f"<b>{G.nodes[node]['name']}</b><br>"
            f"Gender: {G.nodes[node]['gender']}<br>"
            f"Personality: {G.nodes[node]['personality']}<br>"
            f"Cleanliness: {G.nodes[node]['cleanliness']}<br>"
            f"Noise: {G.nodes[node]['noise']}<br>"
            f"Smoking: {G.nodes[node]['smoking']}<br>"
            f"Budget: Rp{G.nodes[node]['budget']:,}<br>"
            f"Interests: {G.nodes[node]['interests']}"
        )
    
    traces.append(go.Scatter(
        x=node_x, y=node_y, mode='markers+text', 
        text=node_names, textposition="bottom center", 
        hoverinfo='text', hovertext=node_text,
        marker=dict(size=node_sizes, color=node_colors, line=dict(width=2, color='white')),
        name='Users'
    ))
    
    fig = go.Figure(data=traces, layout=go.Layout(
        title=dict(text=f"<b>Roommate Compatibility Graph - {location_name}</b>", font=dict(size=16), x=0.5),
        showlegend=True, hovermode='closest',
        margin=dict(b=40, l=40, r=40, t=80),
        xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        plot_bgcolor='#f8f9fa', paper_bgcolor='#f8f9fa'
    ))
    return fig


# ========== DASH APP ==========
app = Dash(__name__, external_stylesheets=[dbc.themes.BOOTSTRAP])

app.layout = dbc.Container([
    dbc.Row(dbc.Col(html.H1("Admin Dashboard - Roommate Recommendation System", 
                            className="text-center mt-3 mb-4"), width=12)),
    
    # Controls Row
    dbc.Row([
        dbc.Col([
            html.Label("Select Location:", className="fw-bold"),
            dcc.Dropdown(id='location-dropdown',
                        options=[{'label': loc, 'value': loc} for loc in available_locations],
                        value='Bandung', clearable=False, className="mb-3")
        ], width=6),
        dbc.Col([
            html.Label("Minimum Match %:", className="fw-bold"),
            dcc.Slider(id='min-match-slider', min=0, max=100, step=5, value=0,
                      marks={i: f'{i}%' for i in range(0, 101, 20)},
                      tooltip={"placement": "bottom", "always_visible": True})
        ], width=6)
    ], className="mb-3"),
    
    # Main Content Row
    dbc.Row([
        dbc.Col([
            dcc.Loading(
                id="loading-graph",
                type="circle",
                children=[dcc.Graph(id='graph', style={'height': '700px'})]
            )
        ], width=12, lg=9, className="mb-3"),
        
        dbc.Col([
            dbc.Card([
                dbc.CardHeader(html.H5("📌 Node Information", className="mb-0")), 
                dbc.CardBody(html.Div(id='node-info', style={'maxHeight': '300px', 'overflowY': 'auto'}))
            ], className="mb-3 shadow-sm"),
            
            dbc.Card([
                dbc.CardHeader(html.H5("🏆 Top 5 Recommendations", className="mb-0")), 
                dbc.CardBody(html.Div(id='top5-info', style={'maxHeight': '400px', 'overflowY': 'auto'}))
            ], className="mb-3 shadow-sm"),
            
            dbc.Card([
                dbc.CardHeader(html.H5("📖 Legend", className="mb-0")), 
                dbc.CardBody(html.Div([
                    html.Span("🔴 Red: Selected Node", className="d-block mb-1"),
                    html.Span("🟡 Yellow: Top 5 Matches", className="d-block mb-1"),
                    html.Span("🩷 Pink: Female Users", className="d-block mb-1"),
                    html.Span("💙 Blue: Male Users", className="d-block mb-1"),
                    html.Span("🟢 Green Edge: Top 5 Connection (100% opacity)", className="d-block mb-1"),
                    html.Span("⚪ Gray Edge: All Connections (30% opacity)", className="d-block mb-1"),
                    html.Hr(),
                    html.Small("🚫 Gender Filter: Same gender only for matching", className="d-block mb-1"),
                    html.Small("🔗 Layout: All users clustered naturally (ignoring gender)", className="d-block mb-1"),
                    html.Small("⚡ Tiebreaker: Shared Interests → Budget → Age", className="d-block")
                ]))
            ], className="shadow-sm")
        ], width=12, lg=3)
    ], className="g-4"),
    
    # Statistics Row
    dbc.Row([
        dbc.Col(dbc.Card([
            dbc.CardHeader(html.H5("📊 Statistics", className="mb-0")),
            dbc.CardBody(html.Div(id='stats-info'))
        ], className="shadow-sm"), width=12, className="mt-4")
    ])
], fluid=True)


@app.callback(
    [Output('graph', 'figure'),
     Output('node-info', 'children'),
     Output('top5-info', 'children'),
     Output('stats-info', 'children')],
    [Input('location-dropdown', 'value'),
     Input('graph', 'clickData'),
     Input('min-match-slider', 'value')]
)
def update_graph(location, clickData, min_match):
    # Reset clickData saat ganti lokasi atau slider
    ctx = callback_context
    if ctx.triggered and ctx.triggered[0]['prop_id'] in ['location-dropdown.value', 'min-match-slider.value']:
        clickData = None
    
    # Build graph untuk lokasi ini
    G, users, matrix, pos = build_graph_for_location(location, min_match)
    
    # Statistics
    if G is None or len(users) < 2:
        empty_fig = go.Figure()
        empty_fig.add_annotation(text=f"Not enough users in {location} (need at least 2)", 
                                x=0.5, y=0.5, showarrow=False)
        
        stats_info = dbc.Row([
            dbc.Col(html.Div([html.H6("Total Users"), html.H3("0")]), width=3),
            dbc.Col(html.Div([html.H6("Connections"), html.H3("0")]), width=3),
            dbc.Col(html.Div([html.H6("Avg Match %"), html.H3("0%")]), width=3),
            dbc.Col(html.Div([html.H6("Gender Distribution"), html.P("N/A")]), width=3)
        ])
        
        return empty_fig, f"No users in {location}", "Add more users", stats_info
    
    # Calculate statistics
    total_users = len(users)
    total_connections = len(G.edges())
    avg_match = np.mean([d['weight'] for _, _, d in G.edges(data=True)]) if G.edges() else 0
    gender_dist = {}
    for _, d in G.nodes(data=True):
        gender_dist[d['gender']] = gender_dist.get(d['gender'], 0) + 1
    
    stats_info = dbc.Row([
        dbc.Col(html.Div([html.H6("Total Users"), html.H3(f"{total_users}")]), width=3),
        dbc.Col(html.Div([html.H6("Connections"), html.H3(f"{total_connections}")]), width=3),
        dbc.Col(html.Div([html.H6("Avg Match %"), html.H3(f"{avg_match:.1f}%")]), width=3),
        dbc.Col(html.Div([html.H6("Gender Distribution"), 
                         html.P(", ".join([f"{k}: {v}" for k, v in gender_dist.items()]))]), width=3)
    ])
    
    # Pre-compute top 5 dengan 3 TIEBREAKERS
    n = len(users)
    top5_cache = {}
    for i in range(n):
        scores = []
        for j in range(n):
            if i != j:
                other_user = users[j]
                
                # Tiebreaker metrics
                shared_interests = len(set(users[i].interests) & set(other_user.interests))
                budget_diff = abs(users[i].budget - other_user.budget)
                age_diff = abs(users[i].get_age() - other_user.get_age())
                
                # Normalize untuk sorting (semakin kecil diff, semakin bagus)
                budget_closeness = -budget_diff  # Negative karena sort descending
                age_closeness = -age_diff        # Negative karena sort descending
                
                scores.append({
                    'index': j,
                    'score': matrix[i][j],
                    'name': other_user.name,
                    'shared_interests': shared_interests,
                    'budget_diff': budget_diff,
                    'age_diff': age_diff,
                    'budget_closeness': budget_closeness,
                    'age_closeness': age_closeness
                })
        
        # Sorting dengan 3 tiebreakers
        scores.sort(key=lambda x: (
            x['score'],              # Primary: match score (descending)
            x['shared_interests'],   # Tiebreaker 1: shared interests (descending)
            x['budget_closeness'],   # Tiebreaker 2: budget closeness (descending - more negative = worse)
            x['age_closeness']       # Tiebreaker 3: age closeness (descending - more negative = worse)
        ), reverse=True)
        
        top5_cache[i] = scores[:5]
    
    highlight_node = None
    top5_indices = None
    node_info = html.Div([
        html.P("Click on any node to see details", className="text-muted")
    ])
    top5_info = html.Div([
        html.P("Top 5 matches will appear here", className="text-muted")
    ])
    
    if clickData:
        node_name = clickData['points'][0]['text']
        for i, user in enumerate(users):
            if user.name == node_name:
                highlight_node = i
                top5_indices = [t['index'] for t in top5_cache[i]]
                
                # Info node
                selected = users[i]
                node_info = html.Div([
                    html.P([html.B("Name: "), selected.name]),
                    html.P([html.B("Gender: "), selected.gender]),
                    html.P([html.B("Age: "), f"{selected.get_age()} years"]),
                    html.P([html.B("Personality: "), selected.personality]),
                    html.P([html.B("Cleanliness: "), selected.cleanliness]),
                    html.P([html.B("Noise Tolerance: "), selected.noise_tolerance]),
                    html.P([html.B("Smoking: "), selected.smoking]),
                    html.P([html.B("Budget: "), f"Rp{selected.budget:,}"]),
                    html.P([html.B("Interests: "), ", ".join(selected.interests)])
                ])
                
                # Top 5 dengan visual tiebreaker
                if top5_cache[i]:
                    top5_items = []
                    for idx, match in enumerate(top5_cache[i], 1):
                        # Badge rank dengan warna
                        if idx == 1:
                            badge_color = "warning"  # Gold
                        elif idx == 2:
                            badge_color = "secondary"  # Silver
                        elif idx == 3:
                            badge_color = "danger"  # Bronze
                        else:
                            badge_color = "info"  # Blue
                        
                        # Cek apakah score sama dengan rank sebelumnya (TIE)
                        is_tie = False
                        if idx > 1 and match['score'] == top5_cache[i][idx-2]['score']:
                            is_tie = True
                        
                        # Format budget diff
                        budget_diff_display = f"Rp{match['budget_diff']:,}"
                        
                        top5_items.append(
                            html.Li([
                                dbc.Badge(f"#{idx}", color=badge_color, className="me-2"),
                                html.Span(f"{match['name']} - ", className="fw-bold"),
                                html.Span(f"{match['score']:.1f}%", className="text-success"),
                                html.Span(" ⚡" if is_tie else "", className="text-warning ms-1"),
                                html.Br(),
                                html.Div([
                                    html.Small(f"🔄 {match['shared_interests']} shared interests", className="text-muted me-3"),
                                    html.Small(f"💰 Budget diff: {budget_diff_display}", className="text-muted me-3"),
                                    html.Small(f"📅 Age diff: {match['age_diff']} years", className="text-muted")
                                ], className="ms-4 mt-1")
                            ], className="mb-2")
                        )
                    top5_info = html.Ol(top5_items, style={'list-style': 'none', 'padding-left': '0'})
                    
                    # Tambahin penjelasan tiebreaker
                    top5_info = html.Div([
                        top5_info,
                        html.Hr(),
                        html.Small("⚡ = Tie in match score (sorted by shared interests → budget → age)", 
                                  className="text-muted fst-italic")
                    ])
                else:
                    top5_info = html.P("No matches found with current minimum match %", className="text-warning")
                break
    
    fig = create_figure(G, location, pos, highlight_node, top5_indices)
    return fig, node_info, top5_info, stats_info


if __name__ == "__main__":
    print("\n" + "="*60)
    print("RUNNING ADMIN DASHBOARD")
    print("="*60)
    print(f"Available locations: {available_locations}")
    print(f"Total users loaded: {len(all_dummy) + 1} (including real user)")
    print("Open http://127.0.0.1:8050 in your browser")
    print("="*60 + "\n")
    app.run(debug=True, port=8050)