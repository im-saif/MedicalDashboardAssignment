import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from dash import Dash, html, dcc
import dash_bootstrap_components as dbc

# Load and preprocess the data
df = pd.read_csv("KaggleV2-May-2016.csv")
df['ScheduledDay'] = pd.to_datetime(df['ScheduledDay'])
df['AppointmentDay'] = pd.to_datetime(df['AppointmentDay'])
df['No-show'] = df['No-show'].map({'No': 0, 'Yes': 1})
df = df[df['Age'] >= 0]
df['Appointment Weekday'] = df['AppointmentDay'].dt.day_name()
df['WaitingDays'] = (df['AppointmentDay'] - df['ScheduledDay']).dt.days

df['WaitingDays'] = df['WaitingDays'].apply(lambda x: max(x, 0))
age_bins = [0, 18, 30, 45, 60, 100]
age_labels = ['0-18', '19-30', '31-45', '46-60', '60+']
df['Age Group'] = pd.cut(df['Age'], bins=age_bins, labels=age_labels)
df['SMS_received'] = df['SMS_received'].map({0: 'No', 1: 'Yes'})

# KPI values
total_appointments = len(df)
total_no_shows = df['No-show'].sum()
avg_age = df['Age'].mean()
no_show_rate = (total_no_shows / total_appointments) * 100

# KPI cards
kpi_cards = dbc.Row([
    dbc.Col(dbc.Card([
        dbc.CardBody([
            html.H5("Total Appointments", className="card-title"),
            html.H2(f"{total_appointments:,}", className="card-text"),
            html.I(className="bi bi-calendar-check", style={'fontSize': '2rem'})
        ])
    ], color="primary", inverse=True), md=3),

    dbc.Col(dbc.Card([
        dbc.CardBody([
            html.H5("Total No-Shows", className="card-title"),
            html.H2(f"{total_no_shows:,}", className="card-text"),
            html.I(className="bi bi-x-circle", style={'fontSize': '2rem'})
        ])
    ], color="danger", inverse=True), md=3),

    dbc.Col(dbc.Card([
        dbc.CardBody([
            html.H5("Average Age", className="card-title"),
            html.H2(f"{avg_age:.1f}", className="card-text"),
            html.I(className="bi bi-person-lines-fill", style={'fontSize': '2rem'})
        ])
    ], color="info", inverse=True), md=3),

    dbc.Col(dbc.Card([
        dbc.CardBody([
            html.H5("No-Show Rate", className="card-title"),
            html.H2(f"{no_show_rate:.2f}%", className="card-text"),
            html.I(className="bi bi-bar-chart-line", style={'fontSize': '2rem'})
        ])
    ], color="warning", inverse=True), md=3),
], className="mb-4")

# Graphs
fig_age_group_dist = px.histogram(df, x='Age Group', color='Age Group', title='Age Group Distribution', category_orders={'Age Group': age_labels})

age_noshow = df.groupby(['Age Group', 'No-show'], observed=True).size().unstack().rename(columns={0: 'No', 1: 'Yes'}).reset_index()
fig_age_noshow = px.bar(age_noshow, x='Age Group', y=['No', 'Yes'], title='No-show by Age Group', barmode='group')

gender_noshow = df.groupby(['Gender', 'No-show'], observed=True).size().unstack().rename(columns={0: 'No', 1: 'Yes'}).reset_index()
fig_gender = px.bar(gender_noshow, x='Gender', y=['No', 'Yes'], title='No-show by Gender', barmode='group')

sms_noshow = df.groupby(['SMS_received', 'No-show'], observed=True).size().unstack().rename(columns={0: 'No', 1: 'Yes'}).reset_index()
fig_sms = px.bar(sms_noshow, x='SMS_received', y=['No', 'Yes'], title='No-show by SMS Received', barmode='group')

scholarship_noshow = df.groupby(['Scholarship', 'No-show'], observed=True).size().unstack().rename(columns={0: 'No', 1: 'Yes'}).reset_index()
scholarship_noshow['Scholarship'] = scholarship_noshow['Scholarship'].map({0: 'No Scholarship', 1: 'Has Scholarship'})
fig_scholarship = px.bar(scholarship_noshow, x='Scholarship', y=['No', 'Yes'], title='No-show by Scholarship Status', barmode='group')

weekday_noshow_counts = df.groupby(['Appointment Weekday', 'No-show'], observed=True).size().unstack(fill_value=0)
weekday_noshow_counts.columns = ['Showed Up', 'No-show']
weekday_noshow_counts['No-show Rate'] = weekday_noshow_counts['No-show'] / weekday_noshow_counts['No-show'].sum() * 100
weekday_noshow_counts = weekday_noshow_counts.reindex(['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'])
fig_weekday = px.line(weekday_noshow_counts, x=weekday_noshow_counts.index, y='No-show Rate', title='No-show Rate by Appointment Weekday')

no_show_rate_by_wait = df.groupby('WaitingDays')['No-show'].mean() * 100
fig_wait = go.Figure()
fig_wait.add_trace(go.Scatter(x=no_show_rate_by_wait.index, y=no_show_rate_by_wait.values, mode='lines', name='No-show Rate'))
fig_wait.update_layout(title='No-Show Rate vs Waiting Days', xaxis_title='Waiting Days', yaxis_title='No-Show Rate (%)')

avg_waiting = df.groupby('Neighbourhood')['WaitingDays'].mean().sort_values()
fig_neigh = px.bar(x=avg_waiting.index, y=avg_waiting.values, labels={'x': 'Neighbourhood', 'y': 'Average Waiting Days'}, title='Average Waiting Days by Neighbourhood')
fig_neigh.update_layout(xaxis_tickangle=90)

# Dash App
app = Dash(__name__, external_stylesheets=[dbc.themes.BOOTSTRAP, "https://cdn.jsdelivr.net/npm/bootstrap-icons@1.10.5/font/bootstrap-icons.css"])

app.layout = dbc.Container([
    html.H1("📊 Medical Appointment No-Show Dashboard", className="my-4 text-center"),
    kpi_cards,

    dbc.Row([
        dbc.Col(dbc.Card([
            dbc.CardHeader("Age Group Distribution"),
            dbc.CardBody([dcc.Graph(figure=fig_age_group_dist)])
        ]), md=6),

        dbc.Col(dbc.Card([
            dbc.CardHeader("No-show by Age Group"),
            dbc.CardBody([dcc.Graph(figure=fig_age_noshow)])
        ]), md=6),
    ], className="mb-4"),

    dbc.Row([
        dbc.Col(dbc.Card([
            dbc.CardHeader("No-show by Gender"),
            dbc.CardBody([dcc.Graph(figure=fig_gender)])
        ]), md=6),

        dbc.Col(dbc.Card([
            dbc.CardHeader("No-show by SMS Received"),
            dbc.CardBody([dcc.Graph(figure=fig_sms)])
        ]), md=6),
    ], className="mb-4"),

    dbc.Row([
        dbc.Col(dbc.Card([
            dbc.CardHeader("No-show by Scholarship Status"),
            dbc.CardBody([dcc.Graph(figure=fig_scholarship)])
        ]), md=6),

        dbc.Col(dbc.Card([
            dbc.CardHeader("No-show Rate by Weekday"),
            dbc.CardBody([dcc.Graph(figure=fig_weekday)])
        ]), md=6),
    ], className="mb-4"),

    dbc.Row([
        dbc.Col(dbc.Card([
            dbc.CardHeader("No-show Rate vs Waiting Days"),
            dbc.CardBody([dcc.Graph(figure=fig_wait)])
        ]), md=6),

        dbc.Col(dbc.Card([
            dbc.CardHeader("Average Waiting Days by Neighbourhood"),
            dbc.CardBody([dcc.Graph(figure=fig_neigh)])
        ]), md=6),
    ], className="mb-4"),
], fluid=True)


if __name__ == '__main__':
    app.run(debug=True)