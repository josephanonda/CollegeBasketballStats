import streamlit as st
from extract_data import CollegeBasketballPipeline
from box_score_data import CollegeBasketballStatistics

class StatsDashboard:

    def __init__(self, team_id):
        self.team_id = team_id

    def stats_dashboard(self):

        # Get team name
        college = CollegeBasketballPipeline(self.team_id)
        team_data, team_name = college.extract_teams_data()

        st.title(team_name)

        stats = CollegeBasketballStatistics(self.team_id)
        rows, columns = stats.get_raw_data()
        college_data = stats.load_raw_data_to_dataframe(rows, columns)
        college_data_df = stats.transform_data(college_data)

        describe = college_data_df.describe()

        mean_fieldgoalpct = describe.loc["mean", "fieldgoalpct"]
        mean_threepointpct = describe.loc["mean", "threepointfieldgoalpct"]
        mean_freethrowpct = describe.loc["mean", "freethrowpct"]

        st.write(f"Field goal pct: {mean_fieldgoalpct:.2f}%")
        st.write(f"Three point pct: {mean_threepointpct:.2f}%")
        st.write(f"Free throw pct: {mean_freethrowpct:.2f}%")
        return None

dash = StatsDashboard(8)
dash.stats_dashboard()