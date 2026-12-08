import requests
import pandas as pd
import psycopg2
from psycopg2 import OperationalError
from psycopg2.extras import execute_values
import os
from dotenv import load_dotenv

pd.set_option("display.max_rows", 20)
pd.set_option("display.max_columns", 20)

class CollegeBasketballPipeline:
    """
    This is a defined class that gets a teams schedule provided the "ESPN" id.
    The data is pulled from espn's json endpoint.
    The class will be initialized with the team's ESPN id.
    """
    def __init__(self, team_id):
        self.team_id = team_id

    def extract_teams_data(self):
        """
        Use requests data to get team data
        :return:
        """
        self.url = f"https://site.api.espn.com/apis/site/v2/sports/basketball/mens-college-basketball/teams/{self.team_id}/schedule"
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.5",
            "Referer": "https://google.com",
        }

        self.response = requests.get(self.url, self.headers)
        # Initiate data into a json format
        self.data = self.response.json()

        # Get team's identity
        self.team_name = self.data["team"]["displayName"]
        self.team_name = (self.team_name.replace(" ", "_")).lower()
        self.team_record = self.data["team"]["recordSummary"]
        print(f"Team name: {self.team_name}")
        print(f"Team record: {self.team_record}")
        return self.data, self.team_name


    def extract_teams_schedule(self) -> pd.DataFrame:
        print("=======================SCHEDULE=======================")
        """
        Extracts team schedule from the pulled data
        :return: a Dataframe of the teams schedule with various variables
        """
        self.events = self.data.get("events", {})
        self.schedule = []
        for event in self.events:
            game_id = event["id"]
            date = event["date"]
            short_name = event["shortName"]
            name = event["name"]
            season = event["season"]["year"]
            competition = event["competitions"][0]
            box_score_availability = competition["boxscoreAvailable"]
            attendance = competition["attendance"]
            competitors = competition["competitors"]
            for competitor in competitors:
                # Loop through the list of the two competitors
                # Get the home and away team and scores
                team_id = competitor["id"]
                team_id = int(team_id)
                if team_id == self.team_id:
                    # Get home away status
                    home_away_status = competitor["homeAway"]
                else:
                    pass
            game_row = {
                "game_id": game_id,
                "game_date": date,
                "name" : name,
                "short_name": short_name,
                "season": season,
                "box_score_available": box_score_availability,
                "attendance": attendance,
                "home_away": home_away_status,
            }
            self.schedule.append(game_row)

        # Get number of games to be played
        self.num_games = len(self.schedule)
        # Convert the list of games to a dataframe
        self.games_data = pd.DataFrame(self.schedule)
        print(self.games_data)
        print(f"Number of games(events) to be played: {self.num_games}")
        return self.games_data


    def filter_teams_schedule(self) -> pd.DataFrame:
        """
        Get games with box score available
        :return: filtered dataframe
        """
        self.filtered_games_data = self.games_data[self.games_data["box_score_available"] == True]
        return self.filtered_games_data


    def pull_team_statistics(self):
        """
        Pulls team statistics for every game using games id.
        These are overall teams statistics for each game.
        The statistics will then be stored in a database.
        :return: None
        """
        self.TEAMSTATS = []
        for game_id, short_name, name in zip(self.filtered_games_data["game_id"],
                                 self.filtered_games_data["short_name"],
                                 self.filtered_games_data["name"]):
            self.gameid = game_id
            self.short_game_name = short_name
            self.name = name

            # Url and headers to get team ststistics
            self.game_url = f"https://site.api.espn.com/apis/site/v2/sports/basketball/mens-college-basketball/summary?event={self.gameid}"
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
                "Accept-Language": "en-US,en;q=0.5",
                "Referer": "https://google.com",
            }

            self.game_response = requests.get(self.game_url, headers = headers)
            self.game_data = self.game_response.json()

            self.boxscore = self.game_data["boxscore"]
            self.team_stats = {}
            for team in self.boxscore["teams"]:
                if team["team"]["id"] == str(self.team_id):
                    self.team_id = team["team"]["id"]
                    self.slug_name = team["team"]["slug"]
                    for stat in team["statistics"]:
                        self.stat_name = stat["name"]
                        self.stat_display = stat["displayValue"]
                        self.team_stats[self.stat_name] = self.stat_display
                        self.team_stats["game_id"] = self.gameid
                        self.team_stats["short_game_name"] = self.short_game_name
                        self.team_stats["name"] = self.name
                    self.TEAMSTATS.append(self.team_stats)
                else:
                    pass

        # Create dataframe of the teams stats
        self.team_stats_df = pd.DataFrame(self.TEAMSTATS)
        self.team_stats_tuples = list(self.team_stats_df.itertuples(index = False, name = None))

        print("=======================DATA=======================")
        print(self.team_stats_df)

        # Establish SQL connection to load the data
        load_dotenv()
        host = os.getenv("HOST")
        database = os.getenv("DATABASE")
        user = os.getenv("USER")
        ultra_duper_super_secret_password = os.getenv("PASSWORD")
        port = os.environ.get("PORT")
        conn = None
        try:
            conn = psycopg2.connect(
                host = host,
                database = database,
                user = user,
                password = ultra_duper_super_secret_password,
                port = port
            )
            print("Successfull connection to SQL Database")

            # Open cursor and execute query
            with conn:
                with conn.cursor() as cuzz:
                    create_table = f"""
                    CREATE TABLE IF NOT EXISTS {self.team_name} (
                    fieldGoalsMade_fieldGoalsAttempted VARCHAR(100),
                    game_id INTEGER,
                    short_game_name VARCHAR(100),
                    name VARCHAR(100),
                    fieldGoalPct VARCHAR(100),
                    threePointFieldGoalsMade_threePointFieldGoalsAttempted VARCHAR(100),
                    threePointFieldGoalPct VARCHAR(100),
                    freeThrowsMade_freeThrowsAttempted VARCHAR(100),
                    freeThrowPct VARCHAR(100),
                    totalRebounds VARCHAR(100),
                    offensiveRebounds VARCHAR(100),
                    defensiveRebounds VARCHAR(100),
                    assits VARCHAR(100),
                    steals VARCHAR(100),
                    blocks VARCHAR(100),
                    turnovers VARCHAR(100),
                    teamTurnovers VARCHAR(100),
                    totalTurnovers VARCHAR(100),
                    technicalFouls VARCHAR(100),
                    totalTechnicalFouls VARCHAR(100),
                    flagrantFouls VARCHAR(100),
                    turnoverPoints VARCHAR(100),
                    fastBreakPoints VARCHAR(100),
                    pointsInPaint VARCHAR(100),
                    fouls VARCHAR(100),
                    largestLead VARCHAR(100),
                    leadChanges VARCHAR(100),
                    leadPercentage VARCHAR(100),
                    PRIMARY KEY (game_id)
                    );
                    """
                    
                    insert_data = f"""INSERT INTO {self.team_name} (
                    fieldGoalsMade_fieldGoalsAttempted,
                    game_id,
                    short_game_name,
                    name,
                    fieldGoalPct,
                    threePointFieldGoalsMade_threePointFieldGoalsAttempted,
                    threePointFieldGoalPct,
                    freeThrowsMade_freeThrowsAttempted,
                    freeThrowPct,
                    totalRebounds,
                    offensiveRebounds,
                    defensiveRebounds,
                    assits,
                    steals,
                    blocks,
                    turnovers,
                    teamTurnovers,
                    totalTurnovers,
                    technicalFouls,
                    totalTechnicalFouls,
                    flagrantFouls,
                    turnoverPoints,
                    fastBreakPoints,
                    pointsInPaint,
                    fouls,
                    largestLead,
                    leadChanges,
                    leadPercentage
                    ) VALUES %s
                    ON CONFLICT (game_id)
                    DO NOTHING;
                    """
                    cuzz.execute(create_table)
                    execute_values(cuzz, insert_data, self.team_stats_tuples)


        except OperationalError as e:
            print(f"Connection failed: {e}")

        finally:
            if conn is not None:
                conn.close()
                print("Connection closed. Goodbye!")

        return None


def run_pipeline():
    team = CollegeBasketballPipeline(8)
    data, name = team.extract_teams_data()
    schedule = team.extract_teams_schedule()
    filtered_schedule = team.filter_teams_schedule()
    team.pull_team_statistics()

if __name__ == "__main__":
    run_pipeline()








