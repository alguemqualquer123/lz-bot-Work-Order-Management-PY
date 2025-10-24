
import aiomysql
from datetime import datetime, timedelta
import os
from dotenv import load_dotenv

load_dotenv("token.env")

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", 3306)),
    "user": os.getenv("DB_USER", "root"),
    "password": os.getenv("DB_PASSWORD", ""),
    "db": os.getenv("DB_NAME", "discord_bot_db"),
    "autocommit": True
}

_pool = None

async def get_pool():
    global _pool
    if _pool is None:
        _pool = await aiomysql.create_pool(**DB_CONFIG)
    return _pool

async def close_pool():
    global _pool
    if _pool:
        _pool.close()
        await _pool.wait_closed()

async def init_db():
    pool = await get_pool()
    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute("""
                CREATE TABLE IF NOT EXISTS items (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    nome VARCHAR(255),
                    tipo VARCHAR(100),
                    numero_pedido VARCHAR(100),
                    numero_pa VARCHAR(100),
                    funcionario VARCHAR(255),
                    empresa VARCHAR(255),
                    observacao TEXT,
                    data_envio DATETIME,
                    autor_nome VARCHAR(255),
                    autor_id BIGINT,
                    responsavel_id BIGINT,
                    status VARCHAR(50) DEFAULT 'pendente',
                    prorrogacoes INT DEFAULT 0,
                    data_notificacao DATETIME
                )
            """)

async def adicionar_item(dados):
    pool = await get_pool()
    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute("""
                INSERT INTO items (
                    nome, tipo, numero_pedido, numero_pa, funcionario, empresa, observacao,
                    data_envio, autor_nome, autor_id, responsavel_id, data_notificacao
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                dados['nome'], dados['tipo'], dados['numero_pedido'],
                dados['numero_pa'], dados['funcionario'], dados['empresa'],
                dados['observacao'], dados['data_envio'], dados['autor_nome'],
                dados['autor_id'], dados['responsavel_id'], dados['data_notificacao']
            ))
            return cur.lastrowid

async def buscar_itens_pendentes():
    pool = await get_pool()
    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute("""
                SELECT * FROM items WHERE status = 'pendente'
            """) # Removido pool.close() e await pool.wait_closed()
            return await cur.fetchall()

async def buscar_itens_para_notificar():
    pool = await get_pool()
    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute("SELECT id, responsavel_id, nome, tipo, numero_pedido FROM items WHERE status = 'pendente' AND data_notificacao <= NOW()")
            return await cur.fetchall()

async def atualizar_status(item_id, novo_status):
    async with (await get_pool()).acquire() as conn:
        async with conn.cursor() as cur: await cur.execute("UPDATE items SET status = %s WHERE id = %s", (novo_status, item_id))

async def buscar_item_por_id(item_id):
    pool = await get_pool()
    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute("SELECT * FROM items WHERE id = %s", (item_id,))
            return await cur.fetchone()

async def buscar_item_por_numero_pedido(numero_pedido):
    pool = await get_pool()
    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute("SELECT * FROM items WHERE numero_pedido = %s", (numero_pedido,))
            return await cur.fetchone()

async def prorrogar_item(item_id, dias_para_prorrogar):
    pool = await get_pool()
    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute("SELECT data_notificacao FROM items WHERE id = %s", (item_id,))
            result = await cur.fetchone()

            if result and result[0]:
                current_notification_date = result[0]
                new_notification_date = current_notification_date + timedelta(days=dias_para_prorrogar)
                await cur.execute("UPDATE items SET prorrogacoes = prorrogacoes + 1, data_notificacao = %s WHERE id = %s", (new_notification_date, item_id))
                return True
            return False

async def atualizar_item_detalhes(item_id, updates: dict):
    """Atualiza detalhes específicos de um item no banco de dados."""
    pool = await get_pool()
    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            set_clauses = []
            values = []
            for key, value in updates.items():
                set_clauses.append(f"{key} = %s")
                values.append(value)
            
            if not set_clauses:
                return False
            query = f"UPDATE items SET {', '.join(set_clauses)} WHERE id = %s"
            values.append(item_id)
            await cur.execute(query, tuple(values))
            return cur.rowcount > 0
async def buscar_itens_por_status(status):
    """Busca itens no banco de dados filtrando por status."""
    pool = await get_pool()
    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute("SELECT id, nome, numero_pedido, funcionario, data_envio FROM items WHERE status = %s ORDER BY data_envio DESC", (status,))
            return await cur.fetchall()
