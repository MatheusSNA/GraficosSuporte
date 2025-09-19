# -*- coding: utf-8 -*-
import pandas as pd
import plotly.express as px
from dash import dcc, html
import locale
locale.setlocale(locale.LC_ALL, 'pt_BR.UTF-8')


def process_data(df):
    """
    Processa o DataFrame de tickets para limpeza e cálculo de KPIs.
    """
    try:
        # Conversão de tipos de dados e tratamento de valores ausentes
        df['OpenDate'] = pd.to_datetime(df['OpenDate'], format='%Y-%m-%d %H:%M:%S.%f', errors='coerce')
        df['CloseDate'] = pd.to_datetime(df['CloseDate'], format='%Y-%m-%d %H:%M:%S.%f', errors='coerce')
        df['FirstResponseDate'] = pd.to_datetime(df['FirstResponseDate'], format='%Y-%m-%d %H:%M:%S.%f', errors='coerce')
        df['QueueTime'] = pd.to_timedelta(df['QueueTime'], errors='coerce')
        df['FirstResponseTime'] = pd.to_timedelta(df['FirstResponseTime'], errors='coerce')
        df['AverageAgentResponseTime'] = pd.to_timedelta(df['AverageAgentResponseTime'], errors='coerce')
        
        # Filtra linhas com datas de abertura inválidas
        df = df.dropna(subset=['OpenDate'])

        # Preenche valores NaN nas colunas de tempo com zero
        time_cols = ['QueueTime', 'FirstResponseTime', 'AverageAgentResponseTime']
        for col in time_cols:
            df.loc[:, col] = df[col].fillna(pd.Timedelta(seconds=0))

        # Calcula KPIs iniciais para a data mais recente
        kpis_data = {
            "total_tickets": len(df),
            "resolved_tickets": len(df[df['Status'] == 'ClosedAttendant']),
            "avg_response_time": df['AverageAgentResponseTime'].mean().total_seconds() if not df['AverageAgentResponseTime'].isnull().all() else 0,
            "avg_first_response_time": df['FirstResponseTime'].mean().total_seconds() if not df['FirstResponseTime'].isnull().all() else 0,
            "avg_queue_time": df['QueueTime'].mean().total_seconds() if not df['QueueTime'].isnull().all() else 0,
        }
        
        # Converte o DataFrame para formato JSON
        df_json = df.to_json(orient='split', date_format='iso')
        message = "Dados processados com sucesso!"
        team_options = sorted(df['Team'].unique().tolist())
        
        return df_json, kpis_data, message, team_options

    except Exception as e:
        print(f"Erro no processamento de dados: {e}")
        return None, None, f"Erro no processamento de dados: {e}", None


def get_graph_data(df, start_date, end_date):
    """
    Cria e retorna os gráficos para o dashboard com base no dataframe e nas datas.
    """
    if df.empty:
        return html.Div("Não há dados para exibir. Por favor, ajuste o seu filtro.")

    # Converte as datas de string para objetos de data do pandas para filtragem
    df['OpenDate'] = pd.to_datetime(df['OpenDate'])

    # Converte as datas de string para objetos de data do pandas para filtragem
    start_date_obj = pd.to_datetime(start_date)
    end_date_obj = pd.to_datetime(end_date)

    # Adiciona 1 dia à data de fim para garantir que todos os dados do dia sejam incluídos
    end_date_adjusted = end_date_obj + pd.Timedelta(days=1)

    # Filtra os dados com base na data selecionada
    filtered_df = df[(df['OpenDate'] >= start_date_obj) & (df['OpenDate'] < end_date_adjusted)]

    # Se não houver dados no intervalo de tempo, retorna uma mensagem.
    if filtered_df.empty:
        return html.Div("Não há tickets no período selecionado.", style={'textAlign': 'center', 'color': '#ff9999'})

    # Agrupa tickets por equipe (fila)
    tickets_by_team = filtered_df['Team'].value_counts().reset_index()
    tickets_by_team.columns = ['Team', 'Count']
    fig_tickets_team = px.bar(tickets_by_team, x='Team', y='Count',
                              title='Tickets por Fila',
                              labels={'Team': 'Fila', 'Count': 'Número de Tickets'},
                              template='plotly_dark')
    
    
    # Agrupa tickets por agente
    tickets_by_agent = filtered_df['AgentName'].value_counts().reset_index()
    tickets_by_agent.columns = ['AgentName', 'Count']
    fig_tickets_agent = px.bar(tickets_by_agent.head(10), x='Count', y='AgentName',
                               title='Top 10 Agentes por Tickets',
                               labels={'AgentName': 'Agente', 'Count': 'Número de Tickets'},
                               template='plotly_dark')
    
    fig_tickets_agent.update_layout(
        yaxis={'categoryorder':'total ascending'}
    )

    # Agrupa tickets por hora
    hourly_counts = filtered_df.groupby(filtered_df['OpenDate'].dt.hour).size().reset_index(name='Count')
    hourly_counts.columns = ['Hour', 'Count']
    # Cria o gráfico de linhas em vez do gráfico de barras
    fig_tickets_hour = px.line(
        hourly_counts,
        x='Hour',
        y='Count',
        title='Tickets por Hora do Dia',
        labels={'Hour': 'Hora do Dia', 'Count': 'Número de Tickets'},
        template='plotly_dark'
    )
    
# Verifica se a coluna 'Tags' existe e se não está vazia
    if 'Tags' in filtered_df.columns and not filtered_df['Tags'].isnull().all():
        # Etapa de pré-limpeza: preenche os valores NaN com uma string vazia '[]'
        # Isso garante que a contagem não inclua 'None' ou 'nan'
        all_tags = filtered_df['Tags'].fillna('[]').astype(str)
        
        # Separa as tags e faz uma limpeza mais robusta
        all_tags = (all_tags.str.split(',', expand=True)
                              .stack()
                              .str.strip()
                              .str.replace('[', '')
                              .str.replace(']', '')
                              .str.replace("'", '')
                              .str.replace('"', '')
                              .str.lower()  # Converte para minúsculas para unificar
                              .str.strip() # Remove espaços novamente após a conversão
                          )

        # Remove as tags que ficaram vazias após a limpeza
        all_tags = all_tags[all_tags != '']
        
        if all_tags.empty:
            fig_tags = px.bar(title='Não há tags válidas no período selecionado')
            fig_tags.update_layout(template='plotly_dark')
        else:
            tag_counts = all_tags.value_counts().reset_index()
            tag_counts.columns = ['Tag', 'Count']
            
            # Cria o gráfico de barras das tags mais usadas
            fig_tags = px.bar(tag_counts.head(10), x='Count', y='Tag',
                              title='Top 10 Tags Utilizadas',
                              labels={'Tag': 'Tag', 'Count': 'Número de Tickets'},
                              template='plotly_dark')
            # Adiciona a ordenação do maior para o menor
            fig_tags.update_layout(
                yaxis={'categoryorder':'total ascending'}
            )
    else:
        # Se a coluna de tags não existir ou estiver vazia, cria um gráfico vazio com uma mensagem
        fig_tags = px.bar(title='Tags não disponíveis')
        fig_tags.update_layout(template='plotly_dark')

    
    # Adiciona o preenchimento abaixo da linha e a transparência
    fig_tickets_hour.update_traces(
        mode='lines+markers',
        line=dict(color='#6495ED'), # Cor da linha
        fill='tozeroy',  # Preenche a área até o eixo y=0
        fillcolor='rgba(100, 149, 237, 0.4)'  # Cor de preenchimento com transparência (40% de opacidade)
    )

    # Garante que todas as 24 horas sejam exibidas no eixo X
    fig_tickets_hour.update_layout(
        xaxis={'tickmode': 'linear', 'dtick': 1, 'range': [-0.5, 23.5]}
    )

    # Agrupa tickets por dia
    daily_counts = filtered_df.groupby(filtered_df['OpenDate'].dt.date).size().reset_index(name='Count')
    daily_counts.columns = ['Date', 'Count']

    fig_tickets_daily = px.line(
        daily_counts,
        x='Date',
        y='Count',
        title='Tickets por Dia',
        labels={'Date': 'Dia', 'Count': 'Número de Tickets'},
        template='plotly_dark'
    )

    
    # Garante que a coluna 'Status' existe nos seus dados
    status_counts = filtered_df['Status'].value_counts().reset_index()
    status_counts.columns = ['Status', 'Count']

    fig_status_pie = px.pie(
        status_counts,
        values='Count',
        names='Status',
        title='Proporção de Tickets por Status',
        hole=0.4, # Deixa o gráfico em formato de rosquinha
        template='plotly_dark'
    )
    
    return html.Div(children=[
        # O gráfico de hora é movido para o topo e ocupa toda a largura
        html.Div(dcc.Graph(figure=fig_tickets_hour), className='graph-container-full'),
        # Os outros gráficos permanecem lado a lado abaixo
        html.Div(className='container-flex', children=[
            html.Div(dcc.Graph(figure=fig_tickets_team), className='graph-container'),
            html.Div(dcc.Graph(figure=fig_tickets_agent), className='graph-container'),
            html.Div(dcc.Graph(figure=fig_status_pie), className='graph-container'),
            html.Div(dcc.Graph(figure=fig_tags), className='graph-container'),

        ])
    ])

# Exemplo de uso da função, se necessário
if __name__ == '__main__':
    # Cria um DataFrame de exemplo para teste
    data = {
        'Team': ['Fila Comercial', 'Fila Suporte', 'Fila Comercial', 'Fila Suporte'],
        'OpenDate': pd.to_datetime(['2025-08-11 10:00:00', '2025-08-11 11:30:00', '2025-08-12 14:00:00', '2025-08-12 15:45:00']),
        'AgentIdentity': ['joao.silva', 'maria.souza', 'joao.silva', 'ana.oliveira'],
        'Status': ['ClosedAttendant', 'ClosedAttendant', 'ClosedAttendant', 'ClosedAttendant']
    }
    df_test = pd.DataFrame(data)
    
    # Chama a função para criar os gráficos para a data de hoje
    graphs_test = get_graph_data(df_test, '2025-08-11', '2025-08-12')
    print(graphs_test)