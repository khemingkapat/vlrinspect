from src.models.match_history import MatchHistory
from .logic.map import (
    get_players_map_agent_pool,
    get_team_pick_ban,
    get_team_side_bias,
    get_map_pistol_impact,
)
from plotly.graph_objects import Figure
import plotly.express as px
import pandas as pd
import plotly.graph_objects as go


def plot_team_pick_ban(matches: MatchHistory) -> Figure:
    team_pick_ban = get_team_pick_ban(matches).reset_index()

    # Create figure
    fig = go.Figure()

    # Add connecting lines between pick and ban markers (bans as negative)
    for _, row in team_pick_ban.iterrows():
        fig.add_trace(
            go.Scatter(
                y=[row["pick"], -row["ban"]],
                x=[row["map"], row["map"]],
                mode="lines",
                line=dict(color="#E0E0E0", width=2),
                showlegend=False,
                hoverinfo="skip",
            )
        )

    # Add pick markers (positive side - top)
    fig.add_trace(
        go.Scatter(
            y=team_pick_ban["pick"],
            x=team_pick_ban["map"],
            mode="markers",
            name="Pick",
            marker=dict(size=14, color="#4ECDC4", line=dict(color="#3DB8B0", width=2)),
            hovertemplate="<b>%{x}</b><br>Picks: %{y}<extra></extra>",
        )
    )

    # Add ban markers (negative side - bottom, but show positive values in hover)
    fig.add_trace(
        go.Scatter(
            y=-team_pick_ban["ban"],
            x=team_pick_ban["map"],
            mode="markers",
            name="Ban",
            marker=dict(size=14, color="#FF6B6B", line=dict(color="#E85555", width=2)),
            customdata=team_pick_ban["ban"],
            hovertemplate="<b>%{x}</b><br>Bans: %{customdata}<extra></extra>",
        )
    )

    # Calculate max value for symmetric axis
    max_pick = team_pick_ban["pick"].max()
    max_ban = team_pick_ban["ban"].max()
    max_val = max(max_pick, max_ban)
    axis_limit = max_val + (max_val * 0.1)  # Add 10% padding

    # Create custom tick values and labels (showing positive numbers on both sides)
    tick_interval = max(1, int(axis_limit / 5))
    tick_vals = list(range(-int(axis_limit), int(axis_limit) + 1, tick_interval))
    tick_labels = [str(abs(val)) for val in tick_vals]

    # Update layout
    fig.update_layout(
        title=f"{matches.full_name}'s Pick and Ban Counts by Map",
        yaxis_title="Count",
        xaxis_title="Map",
        hovermode="closest",
        plot_bgcolor="white",
        showlegend=True,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        yaxis=dict(
            showgrid=True,
            gridcolor="#F0F0F0",
            zeroline=True,
            zerolinecolor="#666666",
            zerolinewidth=2,
            tickvals=tick_vals,
            ticktext=tick_labels,
            range=[-axis_limit, axis_limit],
        ),
        xaxis=dict(showgrid=False),
        margin=dict(l=80, r=50, t=80, b=100),
        # Add annotations to label the sides
        annotations=[
            dict(
                y=axis_limit * 0.7,
                x=0.5,
                xref="paper",
                yref="y",
                text="Picks ↑",
                showarrow=False,
                font=dict(size=12, color="#4ECDC4"),
                textangle=0,
            ),
            dict(
                y=-axis_limit * 0.7,
                x=0.5,
                xref="paper",
                yref="y",
                text="↓ Bans",
                showarrow=False,
                font=dict(size=12, color="#FF6B6B"),
                textangle=0,
            ),
        ],
    )

    return fig


def plot_team_side_bias(matches: MatchHistory) -> Figure:

    # Get the side bias data
    team_side_win = get_team_side_bias(matches).reset_index()

    # Pivot the data to have maps as rows and sides as columns
    heatmap_data = team_side_win.pivot(
        index="map", columns="team_side", values="win_rate"
    )

    heatmap_data = heatmap_data.loc[heatmap_data.mean(axis=1).sort_values().index]

    # Create the heatmap
    fig = px.imshow(
        heatmap_data,
        text_auto=".2f",
        aspect="auto",  # vertical layout
        color_continuous_scale="Viridis",
        labels={"x": "Side", "y": "Map", "color": "Win Rate (%)"},
        title=f"{matches.full_name}'s Side Bias",
    )

    # Reverse Y axis so top map appears at top
    fig.update_yaxes(autorange="reversed")

    return fig


def plot_map_pistol_impact(matches: MatchHistory) -> Figure:
    map_pistol_impact = get_map_pistol_impact(matches)

    map_pistol_prob = (
        map_pistol_impact.xs("prob", level="type")
        .sort_values("pistol", ascending=False)
        .reset_index()
    )

    map_pistol_total = (
        map_pistol_impact.xs("total", level="type")
        .reindex(map_pistol_prob["map_name"])
        .reset_index()
    )

    map_pistol_wins = (
        map_pistol_impact.xs("win", level="type")
        .reindex(map_pistol_prob["map_name"])
        .reset_index()
    )

    df_melted = pd.melt(
        map_pistol_prob,
        id_vars=["map_name"],
        value_vars=["pistol", "second_round", "2_round"],
        var_name="round_type",
        value_name="win_probability",
    )

    df_total_melted = pd.melt(
        map_pistol_total,
        id_vars=["map_name"],
        value_vars=["pistol", "second_round", "2_round"],
        var_name="round_type",
        value_name="total_rounds",
    )

    df_wins_melted = pd.melt(
        map_pistol_wins,
        id_vars=["map_name"],
        value_vars=["pistol", "second_round", "2_round"],
        var_name="round_type",
        value_name="rounds_won",
    )

    df_combined = df_melted.merge(df_total_melted, on=["map_name", "round_type"]).merge(
        df_wins_melted, on=["map_name", "round_type"]
    )

    fig = px.bar(
        df_combined,
        x="map_name",
        y="win_probability",
        color="round_type",
        barmode="group",
        title=f"{matches.full_name}'s Pistol Impact by Map",
        labels={
            "map_name": "Map Name",
            "win_probability": "Win Probability",
            "round_type": "Round Type",
        },
        color_discrete_map={
            "pistol": "#FF6B6B",
            "second_round": "#4ECDC4",
            "2_round": "#45B7D1",
        },
        hover_data={
            "total_rounds": True,
            "rounds_won": True,
            "win_probability": ":.1%",  # Format as percentage
        },
        custom_data=["total_rounds", "rounds_won"],
    )

    fig.update_traces(
        hovertemplate="<b>%{x}</b><br>"
        + "Round Type: %{fullData.name}<br>"
        + "Win Rate: %{y:.1%}<br>"
        + "Rounds Won: %{customdata[1]:.0f}<br>"
        + "Total Rounds: %{customdata[0]:.0f}<br>"
        + "<extra></extra>"
    )

    return fig


def plot_players_map_agent_pool(matches: MatchHistory):
    players_map_agent_pool = get_players_map_agent_pool(matches)[
        ["game_id"]
    ].reset_index()

    # Create a more focused view on agent preferences
    players = sorted(players_map_agent_pool["name"].unique())
    agents = sorted(players_map_agent_pool["agent"].unique())

    # Enhanced labels with pick statistics
    player_stats = (
        players_map_agent_pool.groupby("name")
        .agg({"game_id": ["sum", "count"], "agent": "nunique", "map": "nunique"})
        .round(1)
    )

    player_labels = []
    for p in players:
        total_picks = player_stats.loc[p, ("game_id", "sum")]
        unique_agents = player_stats.loc[p, ("agent", "nunique")]
        player_labels.append(f"{p}\n{total_picks} picks\n{unique_agents} agents")

    agent_stats = players_map_agent_pool.groupby("agent").agg(
        {"game_id": "sum", "name": "nunique"}
    )

    agent_labels = []
    for a in agents:
        total_picks = agent_stats.loc[a, "game_id"]
        players_using = agent_stats.loc[a, "name"]
        agent_labels.append(f"{a}\n{total_picks} picks\n{players_using} players")

    all_nodes = player_labels + agent_labels

    # Create direct player → agent flow
    node_dict = {}
    for i, (original, enhanced) in enumerate(zip(players + agents, all_nodes)):
        node_dict[original] = i

    # Color nodes
    node_colors = ["rgba(70, 130, 180, 0.8)"] * len(
        players
    ) + [  # Steel blue for players
        "rgba(34, 139, 34, 0.8)"
    ] * len(
        agents
    )  # Forest green for agents

    sources, targets, values, link_colors, hover_labels = [], [], [], [], []

    # Create player → agent direct connections
    player_agent_picks = (
        players_map_agent_pool.groupby(["name", "agent"])["game_id"].sum().reset_index()
    )

    for _, row in player_agent_picks.iterrows():
        sources.append(node_dict[row["name"]])
        targets.append(node_dict[row["agent"]])
        values.append(row["game_id"])

        # Color based on pick frequency
        max_picks = player_agent_picks["game_id"].max()
        intensity = 0.3 + (row["game_id"] / max_picks) * 0.5
        link_colors.append(f"rgba(255, 99, 71, {intensity})")  # Tomato color

        # Get map details for this player-agent combo
        maps_played = players_map_agent_pool[
            (players_map_agent_pool["name"] == row["name"])
            & (players_map_agent_pool["agent"] == row["agent"])
        ]["map"].tolist()
        hover_labels.append(
            f"{row['name']} → {row['agent']}<br>Picked {row['game_id']} times<br>Maps: {', '.join(maps_played)}"
        )

    fig = go.Figure(
        data=[
            go.Sankey(
                node=dict(
                    pad=25,
                    thickness=30,
                    line=dict(color="black", width=1.5),
                    label=all_nodes,
                    color=node_colors,
                ),
                link=dict(
                    source=sources,
                    target=targets,
                    value=values,
                    color=link_colors,
                    customdata=hover_labels,
                    hovertemplate="%{customdata}<extra></extra>",
                ),
            )
        ]
    )

    fig.update_layout(
        title={
            "text": "Player Agent Preferences<br><sub>Direct flow showing who prefers which agents</sub>",
            "x": 0.5,
            "font": {"size": 18, "color": "darkgreen"},
        },
    )

    return fig


def plot_maps_agent_pool(matches: MatchHistory):
    players_map_agent_pool = get_players_map_agent_pool(matches)[
        ["game_id"]
    ].reset_index()

    # Create a focused view on agent-map relationships
    agents = sorted(players_map_agent_pool["agent"].unique())
    maps = sorted(players_map_agent_pool["map"].unique())

    # Enhanced labels with pick statistics for agents
    agent_stats = (
        players_map_agent_pool.groupby("agent")
        .agg({"game_id": ["sum", "count"], "map": "nunique", "name": "nunique"})
        .round(1)
    )
    agent_labels = []
    for a in agents:
        total_picks = agent_stats.loc[a, ("game_id", "sum")]
        unique_maps = agent_stats.loc[a, ("map", "nunique")]
        agent_labels.append(f"{a}\n{total_picks} picks\n{unique_maps} maps")

    # Enhanced labels with pick statistics for maps
    map_stats = players_map_agent_pool.groupby("map").agg(
        {"game_id": "sum", "agent": "nunique"}
    )
    map_labels = []
    for m in maps:
        total_picks = map_stats.loc[m, "game_id"]
        agents_used = map_stats.loc[m, "agent"]
        map_labels.append(f"{m}\n{total_picks} picks\n{agents_used} agents")

    all_nodes = agent_labels + map_labels

    # Create direct agent → map flow
    node_dict = {}
    for i, (original, enhanced) in enumerate(zip(agents + maps, all_nodes)):
        node_dict[original] = i

    # Color nodes
    node_colors = ["rgba(34, 139, 34, 0.8)"] * len(
        agents
    ) + [  # Forest green for agents
        "rgba(220, 20, 60, 0.8)"
    ] * len(
        maps
    )  # Crimson for maps

    sources, targets, values, link_colors, hover_labels = [], [], [], [], []

    # Create agent → map direct connections
    agent_map_picks = (
        players_map_agent_pool.groupby(["agent", "map"])["game_id"].sum().reset_index()
    )

    for _, row in agent_map_picks.iterrows():
        sources.append(node_dict[row["agent"]])
        targets.append(node_dict[row["map"]])
        values.append(row["game_id"])

        # Color based on pick frequency
        max_picks = agent_map_picks["game_id"].max()
        intensity = 0.3 + (row["game_id"] / max_picks) * 0.5
        link_colors.append(f"rgba(255, 165, 0, {intensity})")  # Orange color

        # Get player details for this agent-map combo
        players_used = players_map_agent_pool[
            (players_map_agent_pool["agent"] == row["agent"])
            & (players_map_agent_pool["map"] == row["map"])
        ]["name"].tolist()
        hover_labels.append(
            f"{row['agent']} → {row['map']}<br>Picked {row['game_id']} times<br>Players: {', '.join(players_used)}"
        )

    fig = go.Figure(
        data=[
            go.Sankey(
                node=dict(
                    pad=25,
                    thickness=30,
                    line=dict(color="black", width=1.5),
                    label=all_nodes,
                    color=node_colors,
                ),
                link=dict(
                    source=sources,
                    target=targets,
                    value=values,
                    color=link_colors,
                    customdata=hover_labels,
                    hovertemplate="%{customdata}<extra></extra>",
                ),
            )
        ]
    )

    fig.update_layout(
        title={
            "text": "Agent Map Distribution<br><sub>Direct flow showing which agents are played on which maps</sub>",
            "x": 0.5,
            "font": {"size": 18, "color": "darkgreen"},
        },
    )

    return fig


def plot_players_agents_maps_pool(matches: MatchHistory, is_reversed: bool = False):
    players_map_agent_pool = get_players_map_agent_pool(matches)[
        ["game_id"]
    ].reset_index()

    # Get unique values for each level
    players = sorted(players_map_agent_pool["name"].unique())
    agents = sorted(players_map_agent_pool["agent"].unique())
    maps = sorted(players_map_agent_pool["map"].unique())

    # Enhanced labels with pick statistics for players
    player_stats = (
        players_map_agent_pool.groupby("name")
        .agg({"game_id": ["sum", "count"], "agent": "nunique", "map": "nunique"})
        .round(1)
    )
    player_labels = []
    for p in players:
        total_picks = player_stats.loc[p, ("game_id", "sum")]
        unique_agents = player_stats.loc[p, ("agent", "nunique")]
        player_labels.append(f"{p}\n{total_picks} picks\n{unique_agents} agents")

    # Enhanced labels with pick statistics for agents
    agent_stats = (
        players_map_agent_pool.groupby("agent")
        .agg({"game_id": ["sum"], "name": "nunique", "map": "nunique"})
        .round(1)
    )
    agent_labels = []
    for a in agents:
        total_picks = agent_stats.loc[a, ("game_id", "sum")]
        unique_players = agent_stats.loc[a, ("name", "nunique")]
        unique_maps = agent_stats.loc[a, ("map", "nunique")]
        agent_labels.append(f"{a}\n{total_picks} picks\n{unique_maps} maps")

    # Enhanced labels with pick statistics for maps
    map_stats = players_map_agent_pool.groupby("map").agg(
        {"game_id": "sum", "agent": "nunique", "name": "nunique"}
    )
    map_labels = []
    for m in maps:
        total_picks = map_stats.loc[m, "game_id"]
        agents_used = map_stats.loc[m, "agent"]
        map_labels.append(f"{m}\n{total_picks} picks\n{agents_used} agents")

    # Arrange nodes based on direction
    if is_reversed:
        all_nodes = map_labels + agent_labels + player_labels
        node_order = maps + agents + players
        node_colors = (
            ["rgba(220, 20, 60, 0.8)"] * len(maps) +      # Crimson for maps
            ["rgba(34, 139, 34, 0.8)"] * len(agents) +    # Forest green for agents
            ["rgba(70, 130, 180, 0.8)"] * len(players)    # Steel blue for players
        )
        title_text = "Map → Agent → Player Flow<br><sub>Reverse flow showing which maps lead to which agent and player combinations<br>Double-click any node to filter connected paths</sub>"
        arrow_1, arrow_2 = "→", "→"
    else:
        all_nodes = player_labels + agent_labels + map_labels
        node_order = players + agents + maps
        node_colors = (
            ["rgba(70, 130, 180, 0.8)"] * len(players) +  # Steel blue for players
            ["rgba(34, 139, 34, 0.8)"] * len(agents) +    # Forest green for agents
            ["rgba(220, 20, 60, 0.8)"] * len(maps)        # Crimson for maps
        )
        title_text = "Player → Agent → Map Flow<br><sub>Complete flow showing player preferences through agents to maps<br>Double-click any node to filter connected paths</sub>"
        arrow_1, arrow_2 = "→", "→"

    # Create node dictionary mapping original names to indices
    node_dict = {}
    for i, (original, enhanced) in enumerate(zip(node_order, all_nodes)):
        node_dict[original] = i

    sources, targets, values, link_colors, hover_labels = [], [], [], [], []

    # Create first level connections (player→agent or map→agent)
    if is_reversed:
        # Map → Agent connections
        map_agent_picks = (
            players_map_agent_pool.groupby(["map", "agent"])["game_id"].sum().reset_index()
        )
        max_first_picks = map_agent_picks["game_id"].max()

        for _, row in map_agent_picks.iterrows():
            sources.append(node_dict[row["map"]])
            targets.append(node_dict[row["agent"]])
            values.append(row["game_id"])

            intensity = 0.3 + (row["game_id"] / max_first_picks) * 0.5
            link_colors.append(f"rgba(255, 165, 0, {intensity})")

            players_used = players_map_agent_pool[
                (players_map_agent_pool["map"] == row["map"])
                & (players_map_agent_pool["agent"] == row["agent"])
            ]["name"].tolist()
            hover_labels.append(
                f"{row['map']} {arrow_1} {row['agent']}<br>Picked {row['game_id']} times<br>Players: {', '.join(set(players_used))}"
            )
    else:
        # Player → Agent connections
        player_agent_picks = (
            players_map_agent_pool.groupby(["name", "agent"])["game_id"].sum().reset_index()
        )
        max_first_picks = player_agent_picks["game_id"].max()

        for _, row in player_agent_picks.iterrows():
            sources.append(node_dict[row["name"]])
            targets.append(node_dict[row["agent"]])
            values.append(row["game_id"])

            intensity = 0.3 + (row["game_id"] / max_first_picks) * 0.5
            link_colors.append(f"rgba(255, 99, 71, {intensity})")

            maps_played = players_map_agent_pool[
                (players_map_agent_pool["name"] == row["name"])
                & (players_map_agent_pool["agent"] == row["agent"])
            ]["map"].tolist()
            hover_labels.append(
                f"{row['name']} {arrow_1} {row['agent']}<br>Picked {row['game_id']} times<br>Maps: {', '.join(set(maps_played))}"
            )

    # Create second level connections (agent→map or agent→player)
    if is_reversed:
        # Agent → Player connections
        agent_player_picks = (
            players_map_agent_pool.groupby(["agent", "name"])["game_id"].sum().reset_index()
        )
        max_second_picks = agent_player_picks["game_id"].max()

        for _, row in agent_player_picks.iterrows():
            sources.append(node_dict[row["agent"]])
            targets.append(node_dict[row["name"]])
            values.append(row["game_id"])

            intensity = 0.3 + (row["game_id"] / max_second_picks) * 0.5
            link_colors.append(f"rgba(255, 99, 71, {intensity})")

            maps_played = players_map_agent_pool[
                (players_map_agent_pool["agent"] == row["agent"])
                & (players_map_agent_pool["name"] == row["name"])
            ]["map"].tolist()
            hover_labels.append(
                f"{row['agent']} {arrow_2} {row['name']}<br>Picked {row['game_id']} times<br>Maps: {', '.join(set(maps_played))}"
            )
    else:
        # Agent → Map connections
        agent_map_picks = (
            players_map_agent_pool.groupby(["agent", "map"])["game_id"].sum().reset_index()
        )
        max_second_picks = agent_map_picks["game_id"].max()

        for _, row in agent_map_picks.iterrows():
            sources.append(node_dict[row["agent"]])
            targets.append(node_dict[row["map"]])
            values.append(row["game_id"])

            intensity = 0.3 + (row["game_id"] / max_second_picks) * 0.5
            link_colors.append(f"rgba(255, 165, 0, {intensity})")

            players_used = players_map_agent_pool[
                (players_map_agent_pool["agent"] == row["agent"])
                & (players_map_agent_pool["map"] == row["map"])
            ]["name"].tolist()
            hover_labels.append(
                f"{row['agent']} {arrow_2} {row['map']}<br>Picked {row['game_id']} times<br>Players: {', '.join(set(players_used))}"
            )

    fig = go.Figure(
        data=[
            go.Sankey(
                arrangement='snap',  # Better node arrangement
                node=dict(
                    pad=25,
                    thickness=30,
                    line=dict(color="black", width=1.5),
                    label=all_nodes,
                    color=node_colors,
                    hovertemplate='%{label}<br>%{value} total picks<extra></extra>',
                ),
                link=dict(
                    source=sources,
                    target=targets,
                    value=values,
                    color=link_colors,
                    customdata=hover_labels,
                    hovertemplate="%{customdata}<extra></extra>",
                    # This adds hover concentration effect
                    line=dict(color="rgba(0,0,0,0.3)", width=0.5),
                ),
                valueformat=".0f",
                valuesuffix=" picks",
            )
        ]
    )
    
    fig.update_layout(
        title={
            "text": title_text,
            "x": 0.5,
            "font": {"size": 18, "color": "darkgreen"},
        },
        height=800,
        hovermode='closest',
    )
    
    return fig
