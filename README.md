# 🤖 Bot de Gerenciamento de Ordens de Serviço (OS)

## 📖 Sobre o Projeto

Este é um bot para Discord desenvolvido em Python com a biblioteca `discord.py` para gerenciar o fluxo de Ordens de Serviço (OS). Ele permite criar, rastrear, atualizar e receber notificações sobre OSs diretamente pelo Discord, centralizando a comunicação e o acompanhamento de tarefas de forma eficiente.

O sistema utiliza um banco de dados MySQL para persistir os dados e organiza os comandos em uma estrutura de Cogs para facilitar a manutenção e escalabilidade.

## ✨ Funcionalidades Principais

- **Criação de OS:** Envie novas Ordens de Serviço através de um formulário interativo (`/enviar`).
- **Atualização de Status:** Marque OSs como `recebidas` ou `canceladas`.
- **Listagem e Consulta:** Liste todas as OSs por status (`pendente`, `recebido`, etc.) e veja detalhes específicos de cada uma.
- **Notificações Automáticas:** O bot verifica a cada 15 minutos e envia lembretes por mensagem direta para os responsáveis por OSs pendentes que atingiram a data de notificação.
- **Persistência de Dados:** Todas as informações são armazenadas em um banco de dados MySQL.
- **Interface Moderna:** Utiliza Slash Commands e Modals (formulários) do Discord para uma melhor experiência de usuário.

## 🛠️ Instalação e Configuração

Siga os passos abaixo para configurar e executar o bot em seu ambiente.

### 1. Pré-requisitos

 - **Software:**
   - **Python 3.8+**: A linguagem de programação base do projeto.
   - **MySQL ou MariaDB**: O sistema de gerenciamento de banco de dados para armazenar os dados das Ordens de Serviço.
 - **Bibliotecas Python (`requirements.txt`):**
   - `discord.py`: A biblioteca principal para interagir com a API do Discord.
   - `aiomysql`: Driver assíncrono para conectar ao banco de dados MySQL.
   - `python-dotenv`: Para gerenciar variáveis de ambiente a partir de um arquivo `.env`.
 - **Conta de Desenvolvedor Discord:**
   - Uma **Aplicação de Bot** criada no Portal de Desenvolvedores do Discord.
   - O bot precisa ter as **Privileged Gateway Intents** (`Server Members Intent`) ativadas no portal.

### 2. Instalação das Dependências

Clone o repositório (ou use os arquivos que você já possui) e instale as bibliotecas Python necessárias:

```bash
pip install -r requirements.txt
```

### 3. Configuração do Banco de Dados

O bot foi projetado para criar a tabela `items` automaticamente na primeira vez que é executado. Você só precisa garantir que o banco de dados (schema) exista.

1.  Crie um banco de dados no seu servidor MySQL. Por exemplo, `discord_bot`.
2.  O bot cuidará da criação da tabela `items` com a estrutura correta.

### 4. Arquivo de Configuração

Crie um arquivo chamado `.env` na raiz do projeto e preencha com as suas credenciais. Use o exemplo abaixo como modelo:

```dotenv
DISCORD_TOKEN="SEU_TOKEN_AQUI"

GUILD_ID="ID_DO_SEU_SERVIDOR_AQUI"

# ID do seu usuário do Discord. Necessário para comandos de dono (ex: /reload).
BOT_OWNER_ID="SEU_ID_DE_USUARIO_AQUI"

DB_HOST="127.0.0.1"
DB_PORT="3306"
DB_NAME="discord_bot"
DB_USER="root"
DB_PASSWORD=""
```

---

## 🚀 Executando o Bot

Para iniciar o bot, execute o arquivo `bot.py`:

```bash
python bot.py
```

Se tudo estiver configurado corretamente, você verá mensagens no console indicando que o bot está online, o Cog foi carregado e o banco de dados foi inicializado.

---

## 🤖 Comandos Disponíveis

Todos os comandos são executados usando a barra (`/`).

| Comando | Parâmetros | Descrição |
| :--- | :--- | :--- |
| `/enviar` | `responsavel`, `urgente` | Abre um formulário para criar uma nova Ordem de Serviço. |
| `/receber` | `numero_pedido` | Confirma o recebimento de uma OS, mudando seu status para "recebido". |
| `/cancelar` | `identificador`, `motivo` | Cancela uma OS e registra o motivo no canal de logs. |
| `/listar` | `status` | Exibe uma lista de todas as OSs com o status selecionado. |
| `/detalhes` | `identificador` | Mostra todos os detalhes de uma OS específica (por ID ou Nº do Pedido). |
| `/editar` | `identificador` | Edita os detalhes de uma OS existente através de um formulário. |
| `/prorrogar` | `identificador`, `dias` | Prorroga a data de notificação de uma OS por um número de dias. |
| `/reload` | - | **[Dono]** Recarrega os comandos do bot sem precisar reiniciá-lo. |
| `/ping` | - | Verifica a latência do bot com o Discord. |
| `/userinfo` | `membro` (opcional) | Mostra informações sobre um membro do servidor. |

---

## 📂 Estrutura do Projeto

```plaintext
discord_bot_project/
├── cogs/
│   └── commands.py       # Cog com todos os comandos de OS.
├── core/
│   └── database.py       # Gerencia a conexão e as operações com o banco de dados.
├── bot.py                # Ponto de entrada principal: inicializa o bot e carrega os Cogs.
├── .env                  # Arquivo de configuração com as credenciais (NÃO versionar).
├── .gitignore            # Arquivos e pastas a serem ignorados pelo Git.
├── requirements.txt      # Lista de dependências Python.
└── README.md             # Este arquivo.
```

- **`bot.py`**: Arquivo principal que inicia o bot, carrega as extensões (Cogs) e gerencia tarefas de fundo, como a verificação de notificações.
- **`cogs/commands.py`**: Contém a classe `OSLynix`, um Cog que agrupa todos os comandos da aplicação. É aqui que a maior parte da lógica de interação com o usuário reside.
- **`core/database.py`**: Abstrai toda a comunicação com o banco de dados MySQL, fornecendo funções assíncronas para criar, ler, atualizar e deletar registros.

---