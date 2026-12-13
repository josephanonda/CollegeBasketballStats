import pandas as pd
import numpy as np
import psycopg2
import os
from dotenv import load_dotenv
from extract_data import CollegeBasketballPipeline
pd.set_option("display.max_columns", 50)

class CollegeBasketballStatistics:

    def __init__(self, team_id):
        self.team_id = team_id

    def get_raw_data(self):

        # Get team name
        college = CollegeBasketballPipeline(self.team_id)
        self.team_data, self.team_name = college.extract_teams_data()

        # Get raw box score data from database
        # Get data and load it into a pandas dataframe
        # Establish SQL connection to load the data
        load_dotenv()
        host = os.getenv("HOST")
        database = os.getenv("DATABASE")
        user = os.getenv("USER")
        ultra_duper_super_secret_password = os.getenv("PASSWORD")
        port = os.environ.get("PORT")
        conn = None

        try:
            with psycopg2.connect(
                host = host,
                database = database,
                user = user,
                password = ultra_duper_super_secret_password,
                port = port
            ) as conn:
                with conn.cursor() as cuzz:
                    cuzz.execute(f"SELECT * FROM {self.team_name};")

                    rows = cuzz.fetchall()
                    columns = [desc[0] for desc in cuzz.description]
        except psycopg2.Error as e:
            print(e)
        finally:
            if conn is not None:
                conn.close()
                print("Database connection closed!")

        return rows, columns

    def load_raw_data_to_dataframe(self, rows, columns) -> pd.DataFrame:
        self.college_data_df = pd.DataFrame(rows, columns = columns)
        return self.college_data_df

    def transform_data(self, data: pd.DataFrame) -> pd.DataFrame:
        # Separate attempted and made field goals

        # fieldgoalsmade_fieldgoalsattempted
        data[["fieldgoalsmade", "fieldgoalsattempted"]] = (
            data["fieldgoalsmade_fieldgoalsattempted"].str.split("-", expand=True))

        # threepointfieldgoalsmade_threepointfieldgoalsattempted
        data[["threepointfieldgoalsmade", "threepointfieldgoalsattempted"]] = (
            data["threepointfieldgoalsmade_threepointfieldgoalsattempted"].str.split("-", expand=True))

        # freethrowsmade_freethrowsattempted
        data[["freethrowsmade", "freethrowsattempted"]] = (
            data["freethrowsmade_freethrowsattempted"].str.split("-", expand=True))

        # Drop unused columns
        data = data.drop(
            columns=['fieldgoalsmade_fieldgoalsattempted',
                     'threepointfieldgoalsmade_threepointfieldgoalsattempted',
                     'freethrowsmade_freethrowsattempted']
        )

        # Change columns datatypes
        columns_to_int = [
            'fieldgoalpct', 'fieldgoalsmade', 'fieldgoalsattempted',
            'threepointfieldgoalpct', 'threepointfieldgoalsmade', 'threepointfieldgoalsattempted',
            'freethrowpct', 'freethrowsmade', 'freethrowsattempted',
            'totalrebounds', 'offensiverebounds',
            'defensiverebounds', 'assits', 'steals', 'blocks', 'turnovers',
            'teamturnovers', 'totalturnovers', 'technicalfouls',
            'totaltechnicalfouls', 'flagrantfouls', 'turnoverpoints',
            'fastbreakpoints', 'pointsinpaint', 'fouls', 'largestlead',
            'leadchanges', 'leadpercentage']
        data[columns_to_int] = data[columns_to_int].astype(int)

        return data

