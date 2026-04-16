import os
import time
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import dash
from dash import dcc, html, Input, Output
from fredapi import Fred
from dotenv import load_dotenv

load_dotenv()

CACHE_FILE = os.path.join(os.path.dirname(__file__), 'fred_cache.csv')
START_DATE = '1990-01-01'

SERIES = {
    'fed_funds':    'FEDFUNDS',
    'cpi':          'CPIAUCSL',
    'unemployment': 'UNRATE',
    'recession':    'USREC',
}

def fetch_from_fred():
    fred = Fred(api_key=os.getenv('FRED_API_KEY'))
    data = {}
    for col, series_id in SERIES.items():
        print(f"  Fetching {series_id}...")
        data[col] = fred.get_series(series_id, observation_start=START_DATE)
        time.sleep(0.3)  # avoid rapid-fire 500s
    return pd.DataFrame(data)

if os.path.exists(CACHE_FILE):
    print("Loading data from local cache...")
    raw = pd.read_csv(CACHE_FILE, index_col=0, parse_dates=True)
else:
    print("Fetching data from FRED (will cache locally)...")
    raw = fetch_from_fred()
    raw.to_csv(CACHE_FILE)
    print(f"Cached to {CACHE_FILE}")

raw['cpi_yoy'] = raw['cpi'].pct_change(12, fill_method=None) * 100
df = raw[['fed_funds', 'cpi_yoy', 'unemployment', 'recession']].dropna()

print(f"Loaded {len(df)} observations: {df.index.min().date()} to {df.index.max().date()}")

# --- Helpers ---
def recession_shapes(df_slice):
    shapes, in_rec, start = [], False, None
    for date, row in df_slice.iterrows():
        if row['recession'] == 1 and not in_rec:
            in_rec, start = True, date
        elif row['recession'] == 0 and in_rec:
            in_rec = False
            shapes.append(dict(
                type='rect', xref='x', yref='paper',
                x0=start, x1=date, y0=0, y1=1,
                fillcolor='rgba(200,200,200,0.12)', line=dict(width=0), layer='below'
            ))
    return shapes

DARK = '#1a1a1a'
PANEL = '#242424'
GRID  = '#2e2e2e'
MUTED = '#888'

def base_layout(title, shapes):
    return dict(
        title=dict(text=title, font=dict(color='#eee', size=14)),
        paper_bgcolor=DARK, plot_bgcolor=PANEL,
        legend=dict(bgcolor='rgba(0,0,0,0)', font=dict(color='#ccc'), orientation='h',
                    yanchor='bottom', y=1.02, xanchor='right', x=1),
        hovermode='x unified',
        margin=dict(l=60, r=70, t=50, b=30),
        shapes=shapes,
        xaxis=dict(gridcolor=GRID, color=MUTED, showspikes=True, spikecolor='#555'),
    )

# --- App ---
app = dash.Dash(__name__, title='Fed Policy Dashboard')
app.layout = html.Div([

    # Header
    html.Div([
        html.H1('Federal Reserve Policy Dashboard',
                style={'color': '#fff', 'margin': 0, 'fontSize': '22px', 'fontWeight': 600}),
        html.P('FRED Economic Data  ·  Fed Funds Rate  ·  CPI Inflation  ·  Unemployment',
               style={'color': '#777', 'margin': '4px 0 0', 'fontSize': '12px'}),
    ], style={'padding': '20px 30px 12px', 'borderBottom': '1px solid #2a2a2a'}),

    # Controls row
    html.Div([
        html.Div([
            html.Label('Date Range', style={'color': '#777', 'fontSize': '11px',
                                            'textTransform': 'uppercase', 'letterSpacing': '1px'}),
            dcc.RangeSlider(
                id='date-slider',
                min=0, max=len(df) - 1,
                value=[
                    df.index.searchsorted(pd.Timestamp('2000-01-01')),
                    len(df) - 1
                ],
                marks={i: {'label': str(df.index[i].year), 'style': {'color': '#666', 'fontSize': '11px'}}
                       for i in range(0, len(df), 48)},
                tooltip={'placement': 'bottom', 'always_visible': False},
            ),
        ], style={'flex': 1}),
        html.Div([
            dcc.Checklist(
                id='recession-toggle',
                options=[{'label': '  Recession bands', 'value': 'show'}],
                value=['show'],
                style={'color': '#999', 'fontSize': '13px'},
            ),
        ], style={'paddingLeft': '24px', 'paddingTop': '18px', 'whiteSpace': 'nowrap'}),
    ], style={'padding': '14px 30px', 'display': 'flex', 'alignItems': 'center'}),

    # Stats panel
    html.Div(id='stats-panel', style={'padding': '0 30px 16px', 'display': 'flex', 'gap': '16px'}),

    # Charts
    dcc.Graph(id='main-chart',         style={'height': '370px', 'marginBottom': '2px'}),
    dcc.Graph(id='unemployment-chart', style={'height': '250px'}),

    # Footer
    html.Div(
        'Source: Federal Reserve Bank of St. Louis (FRED)  ·  FEDFUNDS · CPIAUCSL · UNRATE · USREC',
        style={'color': '#444', 'fontSize': '11px', 'padding': '8px 30px 18px', 'textAlign': 'right'}
    ),

], style={'backgroundColor': DARK, 'minHeight': '100vh', 'fontFamily': "'Inter', 'Segoe UI', sans-serif"})


def stat_card(label, value, detail, accent):
    return html.Div([
        html.Div(label, style={'color': '#666', 'fontSize': '11px',
                               'textTransform': 'uppercase', 'letterSpacing': '1px'}),
        html.Div(value, style={'color': accent, 'fontSize': '26px',
                               'fontWeight': 700, 'margin': '4px 0 2px'}),
        html.Div(detail, style={'color': '#555', 'fontSize': '11px'}),
    ], style={
        'flex': 1, 'backgroundColor': PANEL, 'borderRadius': '6px',
        'padding': '14px 18px', 'borderTop': f'2px solid {accent}',
    })


@app.callback(
    Output('stats-panel', 'children'),
    Input('date-slider', 'value'),
)
def update_stats(slider_range):
    d = df.iloc[slider_range[0]:slider_range[1] + 1]

    corr = d['fed_funds'].corr(d['cpi_yoy'])
    avg_unemp = d['unemployment'].mean()
    peak_idx = d['cpi_yoy'].idxmax()
    peak_cpi = d['cpi_yoy'].max()
    date_range = f"{d.index.min().strftime('%b %Y')} – {d.index.max().strftime('%b %Y')}"

    return [
        stat_card(
            'Fed Funds / CPI Correlation',
            f"{corr:+.2f}",
            f"over {date_range}",
            '#4FC3F7',
        ),
        stat_card(
            'Avg Unemployment Rate',
            f"{avg_unemp:.1f}%",
            f"over {date_range}",
            '#81C784',
        ),
        stat_card(
            'Peak CPI Inflation',
            f"{peak_cpi:.1f}%",
            f"reached {peak_idx.strftime('%b %Y')}",
            '#FF8A65',
        ),
    ]


@app.callback(
    Output('main-chart', 'figure'),
    Output('unemployment-chart', 'figure'),
    Input('date-slider', 'value'),
    Input('recession-toggle', 'value'),
)
def update(slider_range, recession_toggle):
    d = df.iloc[slider_range[0]:slider_range[1] + 1]
    shapes = recession_shapes(d) if 'show' in (recession_toggle or []) else []

    # --- Chart 1: Fed Funds Rate vs CPI Inflation ---
    fig1 = make_subplots(specs=[[{'secondary_y': True}]])
    fig1.add_trace(go.Scatter(
        x=d.index, y=d['fed_funds'], name='Fed Funds Rate',
        line=dict(color='#4FC3F7', width=2),
        hovertemplate='%{x|%b %Y}  Fed Funds: <b>%{y:.2f}%</b><extra></extra>',
    ), secondary_y=False)
    fig1.add_trace(go.Scatter(
        x=d.index, y=d['cpi_yoy'], name='CPI Inflation (YoY)',
        line=dict(color='#FF8A65', width=2),
        hovertemplate='%{x|%b %Y}  CPI YoY: <b>%{y:.2f}%</b><extra></extra>',
    ), secondary_y=True)
    fig1.add_hline(y=2, line_dash='dot', line_color='rgba(255,138,101,0.35)',
                   annotation_text='2% Fed target', annotation_font_color='rgba(255,138,101,0.6)',
                   annotation_position='bottom right', secondary_y=True)

    fig1.update_layout(**base_layout('Fed Funds Rate vs. CPI Inflation (Year-over-Year)', shapes))
    fig1.update_yaxes(title_text='Fed Funds Rate (%)', title_font_color='#4FC3F7',
                      gridcolor=GRID, color=MUTED, secondary_y=False)
    fig1.update_yaxes(title_text='CPI Inflation YoY (%)', title_font_color='#FF8A65',
                      gridcolor=GRID, color=MUTED, showgrid=False, secondary_y=True)

    # --- Chart 2: Unemployment ---
    fig2 = go.Figure()
    fig2.add_trace(go.Scatter(
        x=d.index, y=d['unemployment'], name='Unemployment Rate',
        fill='tozeroy', fillcolor='rgba(129,199,132,0.12)',
        line=dict(color='#81C784', width=2),
        hovertemplate='%{x|%b %Y}  Unemployment: <b>%{y:.1f}%</b><extra></extra>',
    ))
    fig2.update_layout(**base_layout('Unemployment Rate', shapes))
    fig2.update_yaxes(title_text='Unemployment (%)', title_font_color='#81C784',
                      gridcolor=GRID, color=MUTED)

    return fig1, fig2


if __name__ == '__main__':
    app.run(debug=False, port=8050)
