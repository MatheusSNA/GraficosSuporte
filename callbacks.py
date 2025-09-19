# -*- coding: utf-8 -*-
import dash
from dash import html, dcc
from dash.dependencies import Input, Output, State
import pandas as pd
import io # Adicionamos esta importação
import plotly.express as px
import base64
import re
import json
from data_processing import process_data, get_graph_data
from messages_dashboard import create_messages_dashboard_layout
import locale
locale.setlocale(locale.LC_ALL, 'pt_BR.UTF-8')

# Função auxiliar para criar o layout completo do dashboard de tickets
def create_tickets_dashboard_layout(df, df_json, kpis_data, message):
    team_options = sorted(df['Team'].unique().tolist())
    
    return html.Div(children=[
        html.Div(id='kpi-container', className='container-flex', style={'display': 'flex'}, children=[
            html.Div(id='total-tickets-kpi', className='kpi-card'),
            html.Div(id='resolved-tickets-kpi', className='kpi-card'),
            html.Div(id='avg-response-kpi', className='kpi-card'),
            html.Div(id='avg-first-response-kpi', className='kpi-card'),
            html.Div(id='avg-queue-kpi', className='kpi-card')
        ]),
        html.Div(id='filter-container', style={'width': '95%', 'margin': '20px auto', 'display': 'block'}, children=[
            html.Div(className='container-flex', style={'justifyContent': 'center', 'gap': '20px'}, children=[
                html.Div(style={'flexGrow': '1'}, children=[
                    html.Label('Filtrar por Equipe (Fila):', style={'fontSize': '1.1em', 'marginBottom': '10px', 'display': 'block', 'color': '#f0f0f0'}),
                    dcc.Dropdown(
                        id='team-selector',
                        options=[{'label': 'Todas as Filas', 'value': 'Todas as Filas'}] + [{'label': team, 'value': team} for team in team_options],
                        value='Todas as Filas',
                        placeholder="Selecione uma Fila...",
                        style={'borderRadius': '8px', 'boxShadow': '0 2px 4px rgba(0, 0, 0, 0.2)', 'backgroundColor': "#ffffff", 'color': '#f0f0f0'}
                    )
                ]),
                html.Div(style={'flexGrow': '1'}, children=[
                    html.Label('Filtrar por Agente:', style={'fontSize': '1.1em', 'marginBottom': '10px', 'display': 'block', 'color': '#f0f0f0'}),
                    dcc.Dropdown(
                        id='agent-selector',
                        options=[],
                        placeholder="Selecione um Agente...",
                        multi=False,
                        style={'borderRadius': '8px', 'boxShadow': '0 2px 4px rgba(0, 0, 0, 0.2)', 'backgroundColor': "#ffffff", 'color': '#f0f0f0'}
                    )
                ]),
                html.Div(style={'flexGrow': '1'}, children=[
                    html.Label('Selecione um período:', style={'fontSize': '1.1em', 'marginBottom': '10px', 'display': 'block', 'color': '#f0f0f0'}),
                    dcc.DatePickerRange(
                        id='date-picker-range',
                        display_format='DD/MM/YYYY',
                        minimum_nights=0,
                        start_date=df['OpenDate'].min().date(),
                        end_date=df['OpenDate'].max().date(),
                        style={'borderRadius': '8px', 'boxShadow': '0 2px 4px rgba(0, 0, 0, 0.2)'}
                    ),
                ])
            ])
        ]),
        html.Div(id='output-graphs'),
    ])


def register_callbacks(app):
    """
    Função para registrar todos os callbacks da aplicação Dash.
    """

    @app.callback(
        [Output('dynamic-content', 'children'),
         Output('upload-data', 'style'),
         Output('output-message', 'children'),
         Output('reset-button', 'style'),
         Output('storage-data', 'data'),
         Output('storage-kpis', 'data')],
        [Input('upload-data', 'contents'),
         Input('reset-button', 'n_clicks')],
        [State('upload-data', 'filename')]
    )
    def parse_and_store_file_or_reset(contents, reset_clicks, filename):
        ctx = dash.callback_context
        trigger_id = ctx.triggered[0]['prop_id'].split('.')[0]
        
        # Estilo para o estado inicial/reset
        initial_style_upload = {'borderStyle': 'dashed', 'borderColor': '#6495ED', 'boxShadow': '0 4px 6px rgba(0, 0, 0, 0.2)', 'backgroundColor': '#2c2c2c', 'color': '#f0f0f0'}
        hidden_button_style = {'display': 'none'}
        
        if trigger_id == 'reset-button' and reset_clicks > 0:
            return html.Div(), initial_style_upload, "Aguardando upload de arquivo...", hidden_button_style, None, None

        if contents is None:
            return html.Div(), initial_style_upload, "Aguardando upload de arquivo...", hidden_button_style, None, None

        try:
            content_type, content_string = contents.split(',')
            decoded = base64.b64decode(content_string)
            df = pd.DataFrame()

            if "Tickets" in filename:
                df = pd.read_csv(io.StringIO(decoded.decode('utf-8')), sep=';', on_bad_lines='skip')
                
                required_cols_tickets = ['Team', 'OpenDate', 'CloseDate', 'FirstResponseDate', 'QueueTime', 'FirstResponseTime', 'AverageAgentResponseTime', 'OperationalTime', 'TicketTotalTime', 'AgentIdentity']
                if not all(col in df.columns for col in required_cols_tickets):
                    missing_cols = [col for col in required_cols_tickets if col not in df.columns]
                    error_msg = f"Arquivo de Tickets inválido. As seguintes colunas estão em falta: {', '.join(missing_cols)}"
                    return html.Div(), {'borderStyle': 'dashed', 'borderColor': '#ff9999', 'boxShadow': '0 4px 6px rgba(0, 0, 0, 0.2)', 'backgroundColor': '#2c2c2c', 'color': '#f0f0f0'}, error_msg, hidden_button_style, None, None

                df_json, kpis_data, message, team_options = process_data(df)
                
                if df_json is None:
                    return html.Div(), {'borderStyle': 'dashed', 'borderColor': '#ff9999', 'boxShadow': '0 4px 6px rgba(0, 0, 0, 0.2)', 'backgroundColor': '#2c2c2c', 'color': '#f0f0f0'}, message, hidden_button_style, None, None

                layout = create_tickets_dashboard_layout(df, df_json, kpis_data, message)
                
                return layout, {'borderStyle': 'solid', 'borderColor': '#4CAF50', 'boxShadow': '0 4px 6px rgba(0, 0, 0, 0.2)', 'backgroundColor': '#2c2c2c', 'color': '#f0f0f0'}, "Arquivo de Tickets carregado com sucesso!", {'backgroundColor': '#FF6347', 'color': 'white', 'border': 'none', 'padding': '10px 20px', 'borderRadius': '8px', 'cursor': 'pointer'}, df_json, kpis_data
            
            elif "Messages" in filename:
                df = pd.read_csv(io.StringIO(decoded.decode('utf-8')), sep=';', on_bad_lines='skip')
                required_cols_messages = ['CriadoEm', 'From', 'Mensagem', 'TicketId']
                if not all(col in df.columns for col in required_cols_messages):
                    missing_cols = [col for col in required_cols_messages if col not in df.columns]
                    error_msg = f"Arquivo de Mensagens inválido. As seguintes colunas estão em falta: {', '.join(missing_cols)}"
                    return html.Div(), {'borderStyle': 'dashed', 'borderColor': '#ff9999', 'boxShadow': '0 4px 6px rgba(0, 0, 0, 0.2)', 'backgroundColor': '#2c2c2c', 'color': '#f0f0f0'}, error_msg, hidden_button_style, None, None
                
                layout = create_messages_dashboard_layout(df)
                return html.Div(children=layout), {'borderStyle': 'solid', 'borderColor': '#4CAF50', 'boxShadow': '0 2px 4px rgba(0, 0, 0, 0.2)', 'backgroundColor': '#2c2c2c', 'color': '#f0f0f0'}, "Arquivo de Mensagens carregado com sucesso!", {'backgroundColor': '#FF6347', 'color': 'white', 'border': 'none', 'padding': '10px 20px', 'borderRadius': '8px', 'cursor': 'pointer'}, None, None
            
            else:
                return html.Div(), {'borderStyle': 'dashed', 'borderColor': '#ff9999', 'boxShadow': '0 4px 6px rgba(0, 0, 0, 0.2)', 'backgroundColor': '#2c2c2c', 'color': '#f0f0f0'}, "Formato de arquivo não reconhecido. Por favor, envie um arquivo 'Tickets' ou 'Messages'.", hidden_button_style, None, None

        except Exception as e:
            print(f"Erro ao processar o arquivo: {e}")
            return html.Div(), {'borderStyle': 'dashed', 'borderColor': '#ff9999', 'boxShadow': '0 4px 6px rgba(0, 0, 0, 0.2)', 'backgroundColor': '#2c2c2c', 'color': '#f0f0f0'}, f"Houve um erro ao processar o arquivo. Verifique o formato, o separador e as colunas. Erro: {e}", hidden_button_style, None, None

    # Callback para atualizar as opções do Dropdown de Agente
    @app.callback(
        Output('agent-selector', 'options'),
        [Input('team-selector', 'value')],
        [State('storage-data', 'data')]
    )
    def update_agent_options(selected_team, stored_data):
        if not stored_data:
            return []
        
        # Correção do aviso: use io.StringIO()
        df = pd.read_json(io.StringIO(stored_data), orient='split')
        
        agent_options = []
        if selected_team == 'Todas as Filas':
            agents = sorted(df['AgentIdentity'].unique().tolist())
            agent_options = [{'label': agent, 'value': agent} for agent in agents if agent is not None]
        else:
            filtered_df = df[df['Team'] == selected_team]
            agents = sorted(filtered_df['AgentIdentity'].unique().tolist())
            agent_options = [{'label': agent, 'value': agent} for agent in agents if agent is not None]
            
        return [{'label': 'Todos os Agentes', 'value': 'Todos os Agentes'}] + agent_options

    # Callback principal para atualizar todos os componentes do dashboard
    @app.callback(
        [Output('total-tickets-kpi', 'children'),
         Output('resolved-tickets-kpi', 'children'),
         Output('avg-response-kpi', 'children'),
         Output('avg-first-response-kpi', 'children'),
         Output('avg-queue-kpi', 'children'),
         Output('output-graphs', 'children')],
        [Input('team-selector', 'value'),
         Input('agent-selector', 'value'),
         Input('date-picker-range', 'start_date'),
         Input('date-picker-range', 'end_date')],
        [State('storage-data', 'data'),
         State('storage-kpis', 'data')]
    )
    def update_all_dashboards(selected_team, selected_agent, start_date, end_date, stored_data, stored_kpis):
        if not stored_data:
            return (
                html.Div(), html.Div(), html.Div(), html.Div(), html.Div(),
                html.Div("Carregue um arquivo de tickets para visualizar os dados.", style={'textAlign': 'center', 'color': '#ff9999'})
            )
        
        # Novo código com a conversão
        df = pd.read_json(io.StringIO(stored_data), orient='split')
        df['OpenDate'] = pd.to_datetime(df['OpenDate'], errors='coerce')
        df.dropna(subset=['OpenDate'], inplace=True) # Remove linhas com datas inválidas, se houver
        kpis = stored_kpis
        
        # Filtros de dados
        filtered_df = df.copy()
        if selected_team and selected_team != 'Todas as Filas':
            filtered_df = filtered_df[filtered_df['Team'] == selected_team]
        
        if selected_agent and selected_agent != 'Todos os Agentes':
            filtered_df = filtered_df[filtered_df['AgentIdentity'] == selected_agent]

        if start_date and end_date:
            # Converte as datas de string para objetos de data do pandas
            start_date_obj = pd.to_datetime(start_date)
            end_date_obj = pd.to_datetime(end_date)
    
            # Adiciona 1 dia à data de fim para garantir que todos os dados do dia sejam incluídos
            end_date_adjusted = end_date_obj + pd.Timedelta(days=1)
    
            # Aplica o filtro ajustado
            filtered_df = filtered_df[(filtered_df['OpenDate'] >= start_date_obj) & (filtered_df['OpenDate'] < end_date_adjusted)]

        # Recalcula os KPIs com os dados filtrados
        if not filtered_df.empty:
            kpis_data_filtered = {
                "total_tickets": len(filtered_df),
                "resolved_tickets": len(filtered_df[filtered_df['Status'] == 'ClosedAttendant']),
                "avg_response_time": pd.to_timedelta(filtered_df['AverageAgentResponseTime']).mean().total_seconds() if 'AverageAgentResponseTime' in filtered_df else 0,
                "avg_first_response_time": pd.to_timedelta(filtered_df['FirstResponseTime']).mean().total_seconds() if 'FirstResponseTime' in filtered_df else 0,
                "avg_queue_time": pd.to_timedelta(filtered_df['QueueTime']).mean().total_seconds() if 'QueueTime' in filtered_df else 0,
            }
        else:
            kpis_data_filtered = {
                "total_tickets": 0, "resolved_tickets": 0, "avg_response_time": 0, "avg_first_response_time": 0, "avg_queue_time": 0
            }
            
        def format_duration(seconds):
            if seconds is None or seconds == 0:
                return 'N/A'
            minutes, seconds = divmod(seconds, 60)
            hours, minutes = divmod(minutes, 60)
            return f"{int(hours):02d}h {int(minutes):02d}m {int(seconds):02d}s"

        total_tickets_kpi = html.Div(children=[html.H2("Tickets Totais", className="kpi-title"), html.P(f"{kpis_data_filtered['total_tickets']}", className="kpi-value")])
        resolved_tickets_kpi = html.Div(children=[html.H2("Tickets Resolvidos", className="kpi-title"), html.P(f"{kpis_data_filtered['resolved_tickets']}", className="kpi-value")])
        avg_response_kpi = html.Div(children=[html.H2("Tempo Médio de Resposta", className="kpi-title"), html.P(f"{format_duration(kpis_data_filtered['avg_response_time'])}", className="kpi-value")])
        avg_first_response_kpi = html.Div(children=[html.H2("Tempo de 1ª Resposta", className="kpi-title"), html.P(f"{format_duration(kpis_data_filtered['avg_first_response_time'])}", className="kpi-value")])
        avg_queue_kpi = html.Div(children=[html.H2("Tempo Médio de Fila", className="kpi-title"), html.P(f"{format_duration(kpis_data_filtered['avg_queue_time'])}", className="kpi-value")])

        # Cria os gráficos com os dados filtrados
        graphs = get_graph_data(filtered_df, start_date, end_date)
        
        return (total_tickets_kpi, resolved_tickets_kpi, avg_response_kpi, avg_first_response_kpi, avg_queue_kpi, graphs)


    # Callback para o gráfico de tickets por hora (opcional)
    @app.callback(
        Output('tickets-by-hour-graph', 'figure'),
        Input('date-picker-range', 'start_date'),
        Input('date-picker-range', 'end_date'),
        State('storage-data', 'data')
    )
    def update_tickets_by_hour(start_date, end_date, stored_data):
        if not stored_data or not start_date or not end_date:
            return {}
        
        # Correção do aviso: use io.StringIO()
        df = pd.read_json(io.StringIO(stored_data), orient='split')
        
        # Filtra os dados com base na data selecionada
        # Converte as datas de string para objetos de data do pandas para filtragem
        start_date_obj = pd.to_datetime(start_date)
        end_date_obj = pd.to_datetime(end_date)

        # Adiciona 1 dia à data de fim para garantir que todos os dados do dia sejam incluídos
        end_date_adjusted = end_date_obj + pd.Timedelta(days=1)

        # Filtra os dados com base na data selecionada
        filtered_df = df[(df['OpenDate'] >= start_date_obj) & (df['OpenDate'] < end_date_adjusted)]
        
        # Se não houver dados, retorna um gráfico vazio.
        if filtered_df.empty:
            return {}

        # Agrupa os tickets por hora
        hourly_counts = filtered_df.groupby(pd.Grouper(key='OpenDate', freq='h')).size().reset_index(name='TicketCount')
        
        # Extrai a hora do dia
        hourly_counts['hour'] = hourly_counts['OpenDate'].dt.hour

        # Garante que todas as 24 horas estejam presentes
        full_hours = pd.DataFrame({'hour': range(24)})
        tickets_by_hour = pd.merge(full_hours, hourly_counts[['hour', 'TicketCount']], on='hour', how='left').fillna(0)
        
        # Cria o gráfico
        fig = px.line(tickets_by_hour, x='hour', y='TicketCount',
                      title='Tickets por Hora',
                      labels={'hour': 'Hora do Dia', 'TicketCount': 'Número de Tickets'},
                      markers=True,
                      template='plotly_dark')
        fig.update_traces(line_color='#6495ED')
        fig.update_layout(xaxis={'tickmode': 'linear', 'dtick': 1}, yaxis_title='Número de Tickets')
        return fig