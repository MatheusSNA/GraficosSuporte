import pandas as pd
import plotly.express as px
from dash import dcc, html
import re

def create_messages_dashboard_layout(df):
    """
    Processa o DataFrame de mensagens e retorna os componentes de layout
    do Dash com os gráficos de análise.
    """
    # 1. Limpeza e processamento de dados
    df['CriadoEm'] = pd.to_datetime(df['CriadoEm'], errors='coerce')
    df.dropna(subset=['CriadoEm'], inplace=True)
    df['Remetente'] = df['From'].apply(lambda x: 'Agente' if 'blip.ai' in str(x) else 'Bot')

    # Função para determinar o tipo de mensagem
    def get_message_type(msg):
        msg = str(msg)
        if msg.startswith('{\"type\":\"image'):
            return 'Imagem'
        elif msg.startswith('{\"type\":\"application/vnd.lime.document'):
            return 'Documento'
        else:
            return 'Texto'
    
    df['TipoMensagem'] = df['Mensagem'].apply(get_message_type)

    # 2. Criação dos dados para os gráficos
    messages_by_sender = df['Remetente'].value_counts().reset_index()
    messages_by_sender.columns = ['Remetente', 'Contagem']

    messages_by_type = df['TipoMensagem'].value_counts().reset_index()
    messages_by_type.columns = ['TipoMensagem', 'Contagem']

    df['DiaSemana'] = df['CriadoEm'].dt.day_name(locale='pt_BR')
    messages_by_weekday = df['DiaSemana'].value_counts().reindex(['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']).fillna(0).reset_index()
    messages_by_weekday.columns = ['DiaSemana', 'Contagem']

    df['Hora'] = df['CriadoEm'].dt.hour
    messages_by_hour = df['Hora'].value_counts().sort_index().reset_index()
    messages_by_hour.columns = ['Hora', 'Contagem']

    messages_per_ticket = df.groupby('TicketId').size().reset_index(name='Contagem')

    # 3. Criação dos gráficos
    fig_sender = px.pie(messages_by_sender, values='Contagem', names='Remetente',
                        title='Distribuição de Mensagens por Remetente', template='plotly_dark')

    fig_type = px.bar(messages_by_type, x='TipoMensagem', y='Contagem',
                      title='Distribuição de Mensagens por Tipo', template='plotly_dark',
                      color_discrete_sequence=['#6495ED'])

    fig_weekday = px.bar(messages_by_weekday, x='DiaSemana', y='Contagem',
                         title='Volume de Mensagens por Dia da Semana', template='plotly_dark',
                         color_discrete_sequence=['#6495ED'])

    fig_hour = px.line(messages_by_hour, x='Hora', y='Contagem',
                       title='Volume de Mensagens por Hora do Dia', template='plotly_dark',
                       markers=True)
    fig_hour.update_layout(xaxis={'tickmode': 'linear', 'dtick': 1})
    fig_hour.update_traces(line_color='#6495ED')

    fig_messages_per_ticket = px.histogram(messages_per_ticket, x='Contagem',
                                           title='Distribuição de Mensagens por Ticket',
                                           labels={'Contagem': 'Número de Mensagens por Ticket'},
                                           template='plotly_dark', color_discrete_sequence=['#6495ED'])

    # 4. Retorno dos componentes de layout do Dash
    return [
        html.Div(className='container-flex', children=[
            html.Div(className='graph-container', children=[
                dcc.Graph(figure=fig_sender, style={'height': '400px'})
            ]),
            html.Div(className='graph-container', children=[
                dcc.Graph(figure=fig_type, style={'height': '400px'})
            ]),
        ]),
        html.Div(className='container-flex', children=[
            html.Div(className='graph-container', children=[
                dcc.Graph(figure=fig_weekday, style={'height': '400px'})
            ]),
            html.Div(className='graph-container', children=[
                dcc.Graph(figure=fig_hour, style={'height': '400px'})
            ]),
        ]),
        html.Div(className='graph-container-full', children=[
            dcc.Graph(figure=fig_messages_per_ticket, style={'height': '400px'})
        ])
    ]

# O código abaixo permite que o arquivo seja executado de forma independente para testes
# if __name__ == '__main__':
#     # Este bloco de código é apenas para testar o arquivo sozinho
#     # Você pode remover ou comentar quando a aplicação principal estiver funcionando
#     app = dash.Dash(__name__, assets_folder='assets')
#     app.layout = html.Div([
#         html.H1("Pré-visualização do Painel de Mensagens"),
#         # Carregue seu DataFrame de teste aqui
#         # df_test = pd.read_csv('seu_arquivo_de_mensagens.csv', sep=';')
#         # html.Div(create_messages_dashboard_layout(df_test))
#     ])
#     app.run_server(debug=True)