import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from plotly.utils import PlotlyJSONEncoder
import json
import logging
import re
from collections import defaultdict

class IPLDataAnalyzer:
    def __init__(self):
        self.matches_df = None
        self.players_df = None
        self.deliveries_df = None
        self.data_loaded = False
    
    def load_data(self, matches_file, players_file, deliveries_file):
        """Load IPL data from CSV files"""
        try:
            logging.info("Loading IPL data files...")
            
            # Load matches data
            self.matches_df = pd.read_csv(matches_file)
            logging.info(f"Loaded {len(self.matches_df)} matches")
            
            # Load player stats data
            self.players_df = pd.read_csv(players_file)
            logging.info(f"Loaded {len(self.players_df)} player records")
            
            # Load the complete delivery dataset so delivery-based statistics and charts
            # represent the full dataset rather than an arbitrary first-50,000-row sample.
            self.deliveries_df = pd.read_csv(deliveries_file, low_memory=False)
            logging.info("Loaded %s delivery records", len(self.deliveries_df))
            
            # Data preprocessing
            self._preprocess_data()
            
            self.data_loaded = True
            logging.info("Data loading completed successfully")
            
        except Exception as e:
            logging.error(f"Error loading data: {str(e)}")
            raise e
    
    def _preprocess_data(self):
        """Preprocess the loaded data"""
        try:
            # Check if dataframes are loaded
            if self.matches_df is None or self.players_df is None or self.deliveries_df is None:
                raise ValueError("Data not loaded properly")
            
            # Convert date column to datetime
            if 'date' in self.matches_df.columns:
                self.matches_df['date'] = pd.to_datetime(self.matches_df['date'])
            
            # Fill NaN values
            self.matches_df = self.matches_df.fillna('Unknown')
            self.players_df = self.players_df.fillna(0)
            self.deliveries_df = self.deliveries_df.fillna(0)
            
            # Create additional derived columns
            self.matches_df['year'] = self.matches_df['date'].dt.year
            
        except Exception as e:
            logging.error(f"Error preprocessing data: {str(e)}")
            raise e
    
    def get_data_status(self):
        """Return data loading status"""
        return {
            'loaded': self.data_loaded,
            'matches_count': len(self.matches_df) if self.matches_df is not None else 0,
            'players_count': len(self.players_df) if self.players_df is not None else 0,
            'deliveries_count': len(self.deliveries_df) if self.deliveries_df is not None else 0
        }
    
    def get_overview_stats(self):
        """Get overview statistics"""
        try:
            if not self.data_loaded or self.matches_df is None or self.players_df is None:
                raise ValueError("Data not loaded")
            
            stats = {}
            
            # Basic counts
            stats['total_matches'] = len(self.matches_df)
            stats['total_seasons'] = self.matches_df['season'].nunique()
            stats['total_teams'] = len(set(self.matches_df['team1'].unique().tolist() + self.matches_df['team2'].unique().tolist()))
            stats['total_venues'] = self.matches_df['venue'].nunique()
            
            # Win percentage by teams
            wins_df = self.matches_df[self.matches_df['winner'] != 'Unknown']['winner'].value_counts()
            total_matches_by_team = {}
            
            for _, row in self.matches_df.iterrows():
                total_matches_by_team[row['team1']] = total_matches_by_team.get(row['team1'], 0) + 1
                total_matches_by_team[row['team2']] = total_matches_by_team.get(row['team2'], 0) + 1
            
            win_percentages = {}
            for team in wins_df.index:
                if team in total_matches_by_team:
                    win_percentages[team] = round((wins_df[team] / total_matches_by_team[team]) * 100, 2)
            
            # Top performers
            if not self.players_df.empty:
                top_run_scorers = self.players_df.nlargest(10, 'batting_runs')[['player', 'batting_runs', 'season']]
                top_wicket_takers = self.players_df.nlargest(10, 'bowling_wickets')[['player', 'bowling_wickets', 'season']]
                
                # Convert to native Python types for JSON serialization
                top_run_scorers_data = []
                for _, row in top_run_scorers.iterrows():
                    top_run_scorers_data.append({
                        'player': str(row['player']),
                        'batting_runs': int(row['batting_runs']),
                        'season': str(row['season'])  # Keep as string to handle formats like '2020/21'
                    })
                
                top_wicket_takers_data = []
                for _, row in top_wicket_takers.iterrows():
                    top_wicket_takers_data.append({
                        'player': str(row['player']),
                        'bowling_wickets': int(row['bowling_wickets']),
                        'season': str(row['season'])  # Keep as string to handle formats like '2020/21'
                    })
                
                stats['top_run_scorers'] = top_run_scorers_data
                stats['top_wicket_takers'] = top_wicket_takers_data
            
            # Toss statistics
            toss_decisions = self.matches_df['toss_decision'].value_counts()
            stats['toss_decisions'] = toss_decisions.to_dict()
            
            # Create win percentage chart
            win_chart = self._create_win_percentage_chart(win_percentages)
            stats['win_percentage_chart'] = win_chart
            
            # Create matches per season chart
            matches_per_season = self.matches_df.groupby('season').size()
            season_chart = self._create_matches_per_season_chart(matches_per_season)
            stats['season_chart'] = season_chart
            
            return stats
            
        except Exception as e:
            logging.error(f"Error getting overview stats: {str(e)}")
            raise e
    
    def get_team_analysis(self):
        """Get team analysis data"""
        try:
            if not self.data_loaded or self.matches_df is None:
                raise ValueError("Data not loaded")
            
            analysis = {}
            
            # Team performance over seasons
            team_season_performance = {}
            for team in sorted(set(self.matches_df['team1'].dropna()) | set(self.matches_df['team2'].dropna())):
                team_matches = self.matches_df[(self.matches_df['team1'] == team) | (self.matches_df['team2'] == team)]
                team_wins = team_matches[team_matches['winner'] == team]
                
                season_performance = {}
                for season in team_matches['season'].unique():
                    season_matches = team_matches[team_matches['season'] == season]
                    season_wins = team_wins[team_wins['season'] == season]
                    win_rate = len(season_wins) / len(season_matches) * 100 if len(season_matches) > 0 else 0
                    season_performance[season] = {
                        'matches': len(season_matches),
                        'wins': len(season_wins),
                        'win_rate': round(win_rate, 2)
                    }
                
                team_season_performance[team] = season_performance
            
            analysis['team_season_performance'] = team_season_performance
            
            # Team performance by venue
            venue_performance = {}
            for team in sorted(set(self.matches_df['team1'].dropna()) | set(self.matches_df['team2'].dropna())):
                team_matches = self.matches_df[(self.matches_df['team1'] == team) | (self.matches_df['team2'] == team)]
                team_wins = team_matches[team_matches['winner'] == team]
                
                venue_stats = {}
                for venue in team_matches['venue'].unique():
                    venue_matches = team_matches[team_matches['venue'] == venue]
                    venue_wins = team_wins[team_wins['venue'] == venue]
                    win_rate = len(venue_wins) / len(venue_matches) * 100 if len(venue_matches) > 0 else 0
                    venue_stats[venue] = {
                        'matches': len(venue_matches),
                        'wins': len(venue_wins),
                        'win_rate': round(win_rate, 2)
                    }
                
                venue_performance[team] = venue_stats
            
            analysis['venue_performance'] = venue_performance
            
            # Create team performance chart
            teams = list(team_season_performance.keys())[:8]  # Limit to 8 teams for readability
            performance_chart = self._create_team_performance_chart(teams, team_season_performance)
            analysis['performance_chart'] = performance_chart
            
            return analysis
            
        except Exception as e:
            logging.error(f"Error getting team analysis: {str(e)}")
            raise e
    
    def get_player_analysis(self):
        """Get player analysis data"""
        try:
            if not self.data_loaded or self.players_df is None:
                raise ValueError("Data not loaded")
            
            analysis = {}
            
            if self.players_df.empty:
                return analysis
            
            # Top batsmen by runs
            top_batsmen = self.players_df.nlargest(20, 'batting_runs')[['player', 'batting_runs', 'batting_balls', 'strike_rate', 'season']]
            top_batsmen_data = []
            for _, row in top_batsmen.iterrows():
                top_batsmen_data.append({
                    'player': str(row['player']),
                    'batting_runs': int(row['batting_runs']),
                    'batting_balls': int(row['batting_balls']),
                    'strike_rate': float(row['strike_rate']),
                    'season': str(row['season'])  # Keep as string to handle formats like '2020/21'
                })
            analysis['top_batsmen'] = top_batsmen_data
            
            # Top bowlers by wickets
            top_bowlers = self.players_df.nlargest(20, 'bowling_wickets')[['player', 'bowling_wickets', 'bowling_runs', 'economy', 'season']]
            top_bowlers_data = []
            for _, row in top_bowlers.iterrows():
                top_bowlers_data.append({
                    'player': str(row['player']),
                    'bowling_wickets': int(row['bowling_wickets']),
                    'bowling_runs': int(row['bowling_runs']),
                    'economy': float(row['economy']),
                    'season': str(row['season'])  # Keep as string to handle formats like '2020/21'
                })
            analysis['top_bowlers'] = top_bowlers_data
            
            # Player performance trends over seasons
            player_trends = {}
            for player in self.players_df['player'].unique():
                player_data = self.players_df[self.players_df['player'] == player].sort_values('season')
                if len(player_data) > 1:  # Only players with multiple seasons
                    trends = {
                        'seasons': [str(x) for x in player_data['season'].tolist()],  # Keep as string
                        'batting_runs': [int(x) for x in player_data['batting_runs'].tolist()],
                        'bowling_wickets': [int(x) for x in player_data['bowling_wickets'].tolist()],
                        'strike_rate': [float(x) for x in player_data['strike_rate'].tolist()],
                        'economy': [float(x) for x in player_data['economy'].tolist()]
                    }
                    player_trends[player] = trends
            
            # Limit to top 10 players by total runs for trends
            top_players_for_trends = self.players_df.groupby('player')['batting_runs'].sum().nlargest(10).index.tolist()
            analysis['player_trends'] = {player: player_trends.get(player, {}) for player in top_players_for_trends if player in player_trends}
            
            # Create player statistics chart
            player_chart = self._create_player_stats_chart(top_batsmen.head(10))
            analysis['player_chart'] = player_chart
            
            # All players for dropdown
            analysis['all_players'] = sorted(self.players_df['player'].unique().tolist())
            
            return analysis
            
        except Exception as e:
            logging.error(f"Error getting player analysis: {str(e)}")
            raise e
    
    def get_match_insights(self):
        """Get match insights data"""
        try:
            if not self.data_loaded or self.matches_df is None or self.deliveries_df is None:
                raise ValueError("Data not loaded")
            
            insights = {}
            
            # Toss impact analysis
            toss_decisions = self.matches_df['toss_decision'].value_counts()
            insights['toss_decisions'] = toss_decisions.to_dict()
            
            # Toss winner vs match winner
            toss_match_correlation = {}
            for decision in ['bat', 'field']:
                decision_matches = self.matches_df[self.matches_df['toss_decision'] == decision]
                toss_wins = len(decision_matches[decision_matches['toss_winner'] == decision_matches['winner']])
                total_matches = len(decision_matches)
                toss_match_correlation[decision] = {
                    'toss_wins': toss_wins,
                    'total_matches': total_matches,
                    'win_percentage': round((toss_wins / total_matches * 100), 2) if total_matches > 0 else 0
                }
            
            insights['toss_match_correlation'] = toss_match_correlation
            
            # Results distribution
            results_distribution = self.matches_df['result'].value_counts()
            insights['results_distribution'] = results_distribution.to_dict()
            
            # Venue analysis for toss decisions
            venue_toss_analysis = {}
            for venue in self.matches_df['venue'].unique():
                venue_matches = self.matches_df[self.matches_df['venue'] == venue]
                toss_decisions_venue = venue_matches['toss_decision'].value_counts()
                venue_toss_analysis[venue] = toss_decisions_venue.to_dict()
            
            insights['venue_toss_analysis'] = venue_toss_analysis
            
            # Create toss impact chart
            toss_chart = self._create_toss_impact_chart(toss_match_correlation)
            insights['toss_chart'] = toss_chart
            
            return insights
            
        except Exception as e:
            logging.error(f"Error getting match insights: {str(e)}")
            raise e
    
    def get_trends_analysis(self):
        """Get trends over seasons analysis"""
        try:
            if not self.data_loaded or self.matches_df is None or self.deliveries_df is None:
                raise ValueError("Data not loaded")
            
            trends = {}
            
            # Matches per season
            matches_per_season = self.matches_df.groupby('season').size()
            trends['matches_per_season'] = matches_per_season.to_dict()
            
            # Average runs per season (from deliveries data if available)
            if not self.deliveries_df.empty:
                match_runs = self.deliveries_df.groupby(['season', 'match_id'])['runs_total'].sum().reset_index()
                runs_per_season = match_runs.groupby('season')['runs_total'].mean().round(2)
                trends['avg_runs_per_season'] = runs_per_season.to_dict()
                
                # Boundary analysis
                boundaries_df = self.deliveries_df[self.deliveries_df['runs_batter'].isin([4, 6])]
                boundaries_per_season = boundaries_df.groupby('season').size()
                total_balls_per_season = self.deliveries_df.groupby('season').size()
                boundary_percentage = (boundaries_per_season / total_balls_per_season * 100).fillna(0)
                trends['boundary_percentage_per_season'] = boundary_percentage.to_dict()
            
            # Team dominance over seasons
            team_wins_per_season = {}
            for season in self.matches_df['season'].unique():
                season_matches = self.matches_df[self.matches_df['season'] == season]
                season_wins = season_matches[season_matches['winner'] != 'Unknown']['winner'].value_counts()
                team_wins_per_season[season] = season_wins.to_dict()
            
            trends['team_wins_per_season'] = team_wins_per_season
            
            # Player performance evolution
            if not self.players_df.empty:
                avg_runs_per_season = self.players_df.groupby('season')['batting_runs'].mean()
                avg_wickets_per_season = self.players_df.groupby('season')['bowling_wickets'].mean()
                avg_strike_rate_per_season = self.players_df.groupby('season')['strike_rate'].mean()
                avg_economy_per_season = self.players_df.groupby('season')['economy'].mean()
                
                trends['avg_runs_per_season_players'] = avg_runs_per_season.to_dict()
                trends['avg_wickets_per_season'] = avg_wickets_per_season.to_dict()
                trends['avg_strike_rate_per_season'] = avg_strike_rate_per_season.to_dict()
                trends['avg_economy_per_season'] = avg_economy_per_season.to_dict()
            
            # Create trends chart
            trends_chart = self._create_trends_chart(matches_per_season)
            trends['trends_chart'] = trends_chart
            
            return trends
            
        except Exception as e:
            logging.error(f"Error getting trends analysis: {str(e)}")
            raise e
    
    def get_venue_analysis(self):
        """Get venue analysis data"""
        try:
            if not self.data_loaded or self.matches_df is None or self.deliveries_df is None:
                raise ValueError("Data not loaded")
            
            analysis = {}
            
            # Matches per venue
            matches_per_venue = self.matches_df['venue'].value_counts()
            analysis['matches_per_venue'] = matches_per_venue.head(20).to_dict()
            
            # Venue-wise team performance
            venue_team_performance = {}
            for venue in matches_per_venue.head(10).index:  # Top 10 venues
                venue_matches = self.matches_df[self.matches_df['venue'] == venue]
                team_performance = {}
                
                for team in sorted(set(venue_matches['team1'].dropna()) | set(venue_matches['team2'].dropna())):
                    team_venue_matches = venue_matches[(venue_matches['team1'] == team) | (venue_matches['team2'] == team)]
                    team_venue_wins = team_venue_matches[team_venue_matches['winner'] == team]
                    win_rate = len(team_venue_wins) / len(team_venue_matches) * 100 if len(team_venue_matches) > 0 else 0
                    
                    team_performance[team] = {
                        'matches': len(team_venue_matches),
                        'wins': len(team_venue_wins),
                        'win_rate': round(win_rate, 2)
                    }
                
                venue_team_performance[venue] = team_performance
            
            analysis['venue_team_performance'] = venue_team_performance
            
            # High scoring venues (using deliveries data if available)
            if not self.deliveries_df.empty:
                venue_runs = {}
                for match_id in self.deliveries_df['match_id'].unique():
                    match_info = self.matches_df[self.matches_df['match_id'] == match_id]
                    if not match_info.empty:
                        venue = match_info.iloc[0]['venue']
                        match_runs = self.deliveries_df[self.deliveries_df['match_id'] == match_id]['runs_total'].sum()
                        if venue not in venue_runs:
                            venue_runs[venue] = []
                        venue_runs[venue].append(match_runs)
                
                # Calculate average runs per match for each venue
                avg_runs_per_venue = {}
                for venue, runs_list in venue_runs.items():
                    if runs_list:
                        avg_runs_per_venue[venue] = round(sum(runs_list) / len(runs_list), 2)
                
                # Sort by average runs (highest scoring venues)
                highest_scoring_venues = dict(sorted(avg_runs_per_venue.items(), key=lambda x: x[1], reverse=True)[:10])
                analysis['highest_scoring_venues'] = highest_scoring_venues
            
            # Create venue analysis chart
            venue_chart = self._create_venue_chart(matches_per_venue.head(10))
            analysis['venue_chart'] = venue_chart
            
            return analysis
            
        except Exception as e:
            logging.error(f"Error getting venue analysis: {str(e)}")
            raise e
    
    def get_player_comparison(self, players):
        """Get player comparison data for radar chart"""
        try:
            if not self.data_loaded or self.players_df is None or not players or len(players) < 2:
                return {'error': 'At least 2 players required for comparison'}
            
            comparison_data = {}
            
            for player in players:
                player_data = self.players_df[self.players_df['player'] == player]
                if not player_data.empty:
                    # Aggregate stats across seasons
                    total_runs = player_data['batting_runs'].sum()
                    total_wickets = player_data['bowling_wickets'].sum()
                    avg_strike_rate = player_data['strike_rate'].mean()
                    avg_economy = player_data['economy'].mean()
                    
                    comparison_data[player] = {
                        'runs': int(total_runs),
                        'wickets': int(total_wickets),
                        'strike_rate': round(float(avg_strike_rate), 2),
                        'economy': round(float(avg_economy), 2)
                    }
            
            # Create radar chart
            radar_chart = self._create_player_radar_chart(comparison_data)
            
            return {
                'comparison_data': comparison_data,
                'radar_chart': radar_chart
            }
            
        except Exception as e:
            logging.error(f"Error getting player comparison: {str(e)}")
            return {'error': str(e)}
    
    def get_team_head_to_head(self, team1, team2):
        """Get head-to-head comparison between two teams"""
        try:
            if not self.data_loaded or self.matches_df is None:
                return {'error': 'Data not loaded'}
            
            h2h_matches = self.matches_df[
                ((self.matches_df['team1'] == team1) & (self.matches_df['team2'] == team2)) |
                ((self.matches_df['team1'] == team2) & (self.matches_df['team2'] == team1))
            ]
            
            if h2h_matches.empty:
                return {'error': 'No matches found between these teams'}
            
            team1_wins = len(h2h_matches[h2h_matches['winner'] == team1])
            team2_wins = len(h2h_matches[h2h_matches['winner'] == team2])
            total_matches = len(h2h_matches)
            
            # Season-wise breakdown
            season_breakdown = {}
            for season in h2h_matches['season'].unique():
                season_matches = h2h_matches[h2h_matches['season'] == season]
                season_team1_wins = len(season_matches[season_matches['winner'] == team1])
                season_team2_wins = len(season_matches[season_matches['winner'] == team2])
                
                season_breakdown[season] = {
                    'total_matches': len(season_matches),
                    f'{team1}_wins': season_team1_wins,
                    f'{team2}_wins': season_team2_wins
                }
            
            return {
                'team1': team1,
                'team2': team2,
                'total_matches': total_matches,
                'team1_wins': team1_wins,
                'team2_wins': team2_wins,
                'team1_win_percentage': round((team1_wins / total_matches * 100), 2),
                'team2_win_percentage': round((team2_wins / total_matches * 100), 2),
                'season_breakdown': season_breakdown
            }
            
        except Exception as e:
            logging.error(f"Error getting head-to-head: {str(e)}")
            return {'error': str(e)}
    
    def _create_win_percentage_chart(self, win_percentages):
        """Create win percentage chart"""
        try:
            teams = list(win_percentages.keys())
            percentages = list(win_percentages.values())
            
            fig = go.Figure(data=[
                go.Bar(
                    x=teams,
                    y=percentages,
                    marker_color='#1f77b4',
                    text=[f'{p}%' for p in percentages],
                    textposition='outside'
                )
            ])
            
            fig.update_layout(
                title='Team Win Percentages',
                xaxis_title='Teams',
                yaxis_title='Win Percentage (%)',
                template='plotly_dark',
                height=500
            )
            
            return json.dumps(fig, cls=PlotlyJSONEncoder)
            
        except Exception as e:
            logging.error(f"Error creating win percentage chart: {str(e)}")
            return '{}'
    
    def _create_matches_per_season_chart(self, matches_per_season):
        """Create matches per season chart"""
        try:
            ordered = matches_per_season.copy()
            ordered.index = ordered.index.map(str)
            ordered = ordered.groupby(level=0).sum()
            seasons = sorted(ordered.index.tolist(), key=lambda value: (int(re.search(r'\d{4}', value).group()) if re.search(r'\d{4}', value) else 9999, value))
            match_counts = [int(ordered.loc[season]) for season in seasons]
            
            fig = go.Figure(data=[
                go.Scatter(
                    x=seasons,
                    y=match_counts,
                    mode='lines+markers',
                    marker_color='#ff7f0e',
                    line=dict(width=3)
                )
            ])
            
            fig.update_layout(
                title='Matches per Season',
                xaxis_title='Season',
                yaxis_title='Number of Matches',
                template='plotly_dark',
                height=400
            )
            
            return json.dumps(fig, cls=PlotlyJSONEncoder)
            
        except Exception as e:
            logging.error(f"Error creating season chart: {str(e)}")
            return '{}'
    
    def _create_team_performance_chart(self, teams, team_season_performance):
        """Create team performance over seasons chart"""
        try:
            fig = go.Figure()
            
            colors = ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd', '#8c564b', '#e377c2', '#7f7f7f']
            
            for i, team in enumerate(teams):
                if team in team_season_performance:
                    seasons = sorted(
                        team_season_performance[team].keys(),
                        key=lambda value: (int(re.search(r'\d{4}', str(value)).group()) if re.search(r'\d{4}', str(value)) else 9999, str(value))
                    )
                    win_rates = [team_season_performance[team][season]['win_rate'] for season in seasons]
                    
                    fig.add_trace(go.Scatter(
                        x=seasons,
                        y=win_rates,
                        mode='lines+markers',
                        name=team,
                        marker_color=colors[i % len(colors)]
                    ))
            
            fig.update_layout(
                title='Team Performance Over Seasons',
                xaxis_title='Season',
                yaxis_title='Win Rate (%)',
                template='plotly_dark',
                height=500,
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
            )
            
            return json.dumps(fig, cls=PlotlyJSONEncoder)
            
        except Exception as e:
            logging.error(f"Error creating team performance chart: {str(e)}")
            return '{}'
    
    def _create_player_stats_chart(self, top_batsmen):
        """Create player statistics chart"""
        try:
            players = top_batsmen['player'].tolist()
            runs = top_batsmen['batting_runs'].tolist()
            strike_rates = top_batsmen['strike_rate'].tolist()
            
            fig = go.Figure()
            
            # Add runs bar
            fig.add_trace(go.Bar(
                name='Runs',
                x=players,
                y=runs,
                yaxis='y',
                marker_color='#1f77b4'
            ))
            
            # Add strike rate line
            fig.add_trace(go.Scatter(
                name='Strike Rate',
                x=players,
                y=strike_rates,
                yaxis='y2',
                mode='lines+markers',
                marker_color='#ff7f0e',
                line=dict(width=3)
            ))
            
            fig.update_layout(
                title='Top Batsmen - Runs vs Strike Rate',
                xaxis=dict(title='Players', tickangle=-45),
                yaxis=dict(title='Runs', side='left'),
                yaxis2=dict(title='Strike Rate', side='right', overlaying='y'),
                template='plotly_dark',
                height=500,
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
            )
            
            return json.dumps(fig, cls=PlotlyJSONEncoder)
            
        except Exception as e:
            logging.error(f"Error creating player stats chart: {str(e)}")
            return '{}'
    
    def _create_toss_impact_chart(self, toss_match_correlation):
        """Create toss impact chart"""
        try:
            decisions = list(toss_match_correlation.keys())
            win_percentages = [toss_match_correlation[decision]['win_percentage'] for decision in decisions]
            
            fig = go.Figure(data=[
                go.Bar(
                    x=decisions,
                    y=win_percentages,
                    marker_color=['#2ca02c', '#d62728'],
                    text=[f'{p}%' for p in win_percentages],
                    textposition='outside'
                )
            ])
            
            fig.update_layout(
                title='Toss Decision Impact on Match Outcome',
                xaxis_title='Toss Decision',
                yaxis_title='Win Percentage (%)',
                template='plotly_dark',
                height=400
            )
            
            return json.dumps(fig, cls=PlotlyJSONEncoder)
            
        except Exception as e:
            logging.error(f"Error creating toss impact chart: {str(e)}")
            return '{}'
    
    def _create_trends_chart(self, matches_per_season):
        """Create a chronologically ordered line chart of matches per IPL season."""
        try:
            ordered = matches_per_season.copy()
            ordered.index = ordered.index.map(str)
            ordered = ordered.groupby(level=0).sum()

            def season_sort_key(value):
                # Handles ordinary years and labels such as 2020/21.
                match = re.search(r'\d{4}', str(value))
                return (int(match.group()) if match else 9999, str(value))

            ordered = ordered.reindex(sorted(ordered.index, key=season_sort_key))
            seasons = ordered.index.tolist()
            match_counts = ordered.astype(int).tolist()

            fig = go.Figure(data=[
                go.Scatter(
                    x=seasons,
                    y=match_counts,
                    mode='lines+markers',
                    name='Matches',
                    line=dict(width=3, color='#9467bd'),
                    marker=dict(size=8),
                    hovertemplate='Season %{x}<br>Matches %{y}<extra></extra>'
                )
            ])
            fig.update_layout(
                title='IPL Matches Across Seasons',
                xaxis=dict(title='Season', type='category', categoryorder='array', categoryarray=seasons, tickangle=-35),
                yaxis=dict(title='Number of Matches', rangemode='tozero'),
                template='plotly_dark',
                height=420,
                margin=dict(b=90),
                hovermode='x unified'
            )
            return json.dumps(fig, cls=PlotlyJSONEncoder)
        except Exception as e:
            logging.exception("Error creating trends chart: %s", e)
            return json.dumps({'data': [], 'layout': {'title': 'Trends chart unavailable'}})

    def _create_venue_chart(self, matches_per_venue):
        """Create venue analysis chart"""
        try:
            venues = matches_per_venue.index.tolist()
            match_counts = matches_per_venue.values.tolist()
            
            fig = go.Figure(data=[
                go.Bar(
                    y=venues,
                    x=match_counts,
                    orientation='h',
                    marker_color='#8c564b',
                    text=match_counts,
                    textposition='outside'
                )
            ])
            
            fig.update_layout(
                title='Top Venues by Number of Matches',
                xaxis_title='Number of Matches',
                yaxis_title='Venues',
                template='plotly_dark',
                height=600
            )
            
            return json.dumps(fig, cls=PlotlyJSONEncoder)
            
        except Exception as e:
            logging.error(f"Error creating venue chart: {str(e)}")
            return '{}'
    
    def _create_player_radar_chart(self, comparison_data):
        """Create radar chart for player comparison"""
        try:
            fig = go.Figure()
            
            categories = ['Runs', 'Wickets', 'Strike Rate', 'Economy']
            colors = ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd']
            
            for i, (player, stats) in enumerate(comparison_data.items()):
                values = [
                    stats['runs'] / 100,  # Normalize runs
                    stats['wickets'] * 10,  # Scale wickets
                    stats['strike_rate'],
                    stats['economy'] * 10  # Scale economy
                ]
                
                fig.add_trace(go.Scatterpolar(
                    r=values,
                    theta=categories,
                    fill='toself',
                    name=player,
                    marker_color=colors[i % len(colors)]
                ))
            
            fig.update_layout(
                polar=dict(
                    radialaxis=dict(
                        visible=True,
                        range=[0, 200]
                    )),
                showlegend=True,
                title="Player Comparison Radar Chart",
                template='plotly_dark',
                height=500
            )
            
            return json.dumps(fig, cls=PlotlyJSONEncoder)
            
        except Exception as e:
            logging.error(f"Error creating radar chart: {str(e)}")
            return '{}'
