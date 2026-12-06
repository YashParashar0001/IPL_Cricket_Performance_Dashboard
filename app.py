
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="IPL Player Stats Dashboard", layout="wide")

def create_sample_data():
    batters = ["V Kohli", "RG Sharma", "MS Dhoni", "SK Raina", "AB de Villiers", "DA Warner", "S Dhawan", "KL Rahul", "SA Yadav", "HH Pandya"]
    bowlers = ["JJ Bumrah", "YS Chahal", "R Ashwin", "SP Narine", "Rashid Khan", "B Kumar", "SL Malinga", "A Mishra", "RA Jadeja", "Mohammed Shami"]
    teams = ["Royal Challengers Bengaluru", "Mumbai Indians", "Chennai Super Kings", "Sunrisers Hyderabad", "Kolkata Knight Riders"]
    seasons = [2021, 2022, 2023, 2024]
    runs = [0, 1, 2, 3, 4, 6]
    probabilities = [0.35, 0.35, 0.08, 0.02, 0.13, 0.07]
    data = []
    match_id = 1
    random = np.random.default_rng(42)

    for season in seasons:
        for match in range(15):
            team1, team2 = random.choice(teams, size=2, replace=False)
            for over in range(1, 21):
                batting_team = team1 if over <= 10 else team2
                bowling_team = team2 if over <= 10 else team1
                for ball in range(1, 7):
                    batter = random.choice(batters)
                    bowler = random.choice(bowlers)
                    run = int(random.choice(runs, p=probabilities))
                    wicket = random.random() < 0.05
                    data.append({
                        "match_id": match_id,
                        "season": season,
                        "batting_team": batting_team,
                        "bowling_team": bowling_team,
                        "over": over,
                        "ball": ball,
                        "batter": batter,
                        "bowler": bowler,
                        "batter_runs": run,
                        "total_runs": run,
                        "dismissal_kind": "caught" if wicket else None,
                        "player_dismissed": batter if wicket else None
                    })
            match_id += 1
    return pd.DataFrame(data)

@st.cache_data
def load_data():
    try:
        matches = pd.read_csv("matches.csv")
        deliveries = pd.read_csv("deliveries.csv")
        deliveries.rename(columns={"batsman": "batter", "batsman_runs": "batter_runs"}, inplace=True)

        if "id" in matches.columns:
            matches.rename(columns={"id": "match_id"}, inplace=True)

        df = pd.merge(deliveries, matches[["match_id", "season", "venue", "winner"]], on="match_id", how="left")
        return df, False
    except FileNotFoundError:
        return create_sample_data(), True

def batting_stats(df):
    df = df.copy()
    df["Fours"] = df["batter_runs"] == 4
    df["Sixes"] = df["batter_runs"] == 6
    df["Out"] = df["player_dismissed"].notna()

    stats = df.groupby("batter").agg(
        Runs=("batter_runs", "sum"),
        Balls=("ball", "count"),
        Fours=("Fours", "sum"),
        Sixes=("Sixes", "sum"),
        Dismissals=("Out", "sum")
    ).reset_index()

    stats["Strike Rate"] = (stats["Runs"] / stats["Balls"] * 100).round(2)
    stats["Average"] = np.where(stats["Dismissals"] > 0, stats["Runs"] / stats["Dismissals"], stats["Runs"]).round(2)

    return stats.sort_values(by="Runs", ascending=False)

def bowling_stats(df):
    df = df.copy()
    wicket_types = ["caught", "bowled", "lbw", "stumped", "caught and bowled", "hit wicket"]
    df["Wicket"] = df["dismissal_kind"].isin(wicket_types)

    stats = df.groupby("bowler").agg(
        Balls=("ball", "count"),
        Runs_Conceded=("total_runs", "sum"),
        Wickets=("Wicket", "sum")
    ).reset_index()

    stats["Overs"] = (stats["Balls"] / 6).round(1)
    stats["Economy"] = (stats["Runs_Conceded"] / (stats["Balls"] / 6)).round(2)

    return stats.sort_values(by="Wickets", ascending=False)

def main():
    st.title("IPL Player Performance Dashboard")
    df, sample_data = load_data()

    if sample_data:
        st.warning("Sample data is being displayed. Add matches.csv and deliveries.csv to get actual IPL statistics.")

    st.sidebar.header("Filter Matches")
    seasons = sorted(df["season"].dropna().unique())
    selected_seasons = st.sidebar.multiselect("Select Seasons", seasons, default=seasons)
    teams = sorted(df["batting_team"].dropna().unique())
    selected_teams = st.sidebar.multiselect("Select Teams", teams, default=teams)

    filtered_data = df[(df["season"].isin(selected_seasons)) & (df["batting_team"].isin(selected_teams))]

    if filtered_data.empty:
        st.error("No data available for the selected filters.")
        return

    bat_data = batting_stats(filtered_data)
    bowl_data = bowling_stats(filtered_data)

    st.subheader("IPL Match Summary")
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Runs", f"{int(filtered_data['total_runs'].sum()):,}")
    col2.metric("Total Sixes", int(bat_data["Sixes"].sum()))
    col3.metric("Total Fours", int(bat_data["Fours"].sum()))
    col4.metric("Total Wickets", int(bowl_data["Wickets"].sum()))

    st.markdown("---")
    batting_tab, bowling_tab, compare_tab = st.tabs(["Batting Stats", "Bowling Stats", "Compare Players"])

    with batting_tab:
        st.subheader("Top 10 Run Scorers")
        batting_chart = px.bar(bat_data.head(10), x="batter", y="Runs", color="Strike Rate", text="Runs", color_continuous_scale="Blues")
        st.plotly_chart(batting_chart, use_container_width=True)
        st.subheader("Complete Batting Records")
        st.dataframe(bat_data, use_container_width=True, hide_index=True)

    with bowling_tab:
        st.subheader("Top 10 Wicket Takers")
        bowling_chart = px.bar(bowl_data.head(10), x="bowler", y="Wickets", color="Economy", text="Wickets", color_continuous_scale="Reds_r")
        st.plotly_chart(bowling_chart, use_container_width=True)
        st.subheader("Complete Bowling Records")
        st.dataframe(bowl_data, use_container_width=True, hide_index=True)

    with compare_tab:
        st.subheader("Compare Batting Performance")
        players = sorted(bat_data["batter"].unique())
        selected_players = st.multiselect("Choose Players", players, default=players[:3])

        if selected_players:
            player_data = bat_data[bat_data["batter"].isin(selected_players)]
            st.dataframe(player_data, use_container_width=True, hide_index=True)

            season_data = filtered_data[filtered_data["batter"].isin(selected_players)]
            season_runs = season_data.groupby(["season", "batter"], as_index=False)["batter_runs"].sum()

            line_chart = px.line(season_runs, x="season", y="batter_runs", color="batter", markers=True, labels={"season": "Season", "batter_runs": "Total Runs"})
            st.plotly_chart(line_chart, use_container_width=True)

if __name__ == "__main__":
    main()
