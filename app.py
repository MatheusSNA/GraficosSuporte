# -*- coding: utf-8 -*-
# Importa as bibliotecas necessárias
import dash
from dash import dcc, html
from callbacks import register_callbacks

# Inicializa o aplicativo Dash com a propriedade para suprimir exceções
app = dash.Dash(__name__, assets_folder='assets', suppress_callback_exceptions=True)

# Define o layout da aplicação
app.layout = html.Div(style={'fontFamily': 'Inter, sans-serif'}, children=[
    html.H1(children='Painel de Análise Dinâmico',
            style={'textAlign': 'center', 'color': '#f0f0f0', 'marginBottom': '30px'}),

    # Componente de upload de arquivo
    dcc.Upload(
        id='upload-data',
        children=html.Div([
            'Arraste e solte ou ',
            html.A('selecione um arquivo CSV', style={'color': '#6495ED'})
        ]),
        className='upload-container'
    ),
    
    # Contêiner onde o dashboard será renderizado dinamicamente
    html.Div(id='dynamic-content'),

    # Componentes de armazenamento de dados, agora no layout principal
    dcc.Store(id='storage-data'),
    dcc.Store(id='storage-kpis'),
    dcc.Store(id='storage-messages-data'),
    
    # Adiciona o botão de reset e a mensagem de saída ao layout principal
    html.Div(id='main-controls', style={'display': 'flex', 'justifyContent': 'flex-end', 'width': '95%', 'margin': '20px auto'}, children=[
        html.Button('Resetar Dashboard', id='reset-button', n_clicks=0,
                    style={'backgroundColor': '#FF6347', 'color': 'white', 'border': 'none',
                           'padding': '10px 20px', 'borderRadius': '8px', 'cursor': 'pointer', 'display': 'none'}), # Inicialmente oculto
        html.Div(id='output-message', style={'textAlign': 'center', 'marginTop': '20px', 'color': '#ff9999', 'fontWeight': 'bold'})
    ])
])

# Registra os callbacks importados do arquivo `callbacks.py`
register_callbacks(app)

# Executa o servidor Dash
if __name__ == '__main__':
    app.run(debug=True)