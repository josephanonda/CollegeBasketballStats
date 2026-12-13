"""
Python script that orchestrates the full college basketball pipline.
General workflow:
    1. Get data from ESPN's data endpoints initialized by the teams id
    2. Connect to Postgre SQL and create a table with team's name as the table name to store game
       by game overall teams box score.
    3. Get the data from the database and transform it for analysis.
    4. Analyse the data and create a dashboard of overall team's stats
"""


import sys
import subprocess
from extract_data import CollegeBasketballPipeline
from box_score_data import CollegeBasketballStatistics
import streamlit as st


class MainPipeline:

    def __init__(self, team_id):
        self.team_id = team_id

    def extract_data(self):
        # Initialize object with ESPN college basketball team id
        print("--------------------------INITIALIZED PROJECT: [EXTRACTION]--------------------------")
        team = CollegeBasketballPipeline(self.team_id)
        self.data, self.name = team.extract_teams_data()
        schedule = team.extract_teams_schedule()
        filtered_schedule = team.filter_teams_schedule()
        team.pull_team_statistics()
        return None

    def transform_data(self):
        print("--------------------------INITIALIZED PROJECT: [TRANSFORMATION]--------------------------")
        stats = CollegeBasketballStatistics(self.team_id)
        rows, columns = stats.get_raw_data()
        college_data = stats.load_raw_data_to_dataframe(rows, columns)
        college_data_df = stats.transform_data(college_data)
        print(college_data_df.describe())
        return None


    def run_pipeline(self):
        self.extract_data()
        self.transform_data()
        print("Pipeline run successfully")
        return None


if __name__ == "__main__":
    pipe = MainPipeline(8)
    pipe.run_pipeline()

    # Launch dashboard
    subprocess.run([sys.executable, "-m", "streamlit", "run", "dashboard.py"])
