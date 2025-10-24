import discord
from discord import app_commands, ui
from discord.ext import commands
from datetime import datetime, timedelta
from core import database
import os
from dotenv import load_dotenv

class EnvioModal(ui.Modal, title="Formulário de Envio de OS"):
    nome_item = ui.TextInput(label="Nome do item", placeholder="Ex: Arte para Campanha X", required=True)
    tipo = ui.TextInput(label="Tipo", placeholder="alteração, novo, regravação, amostra, GMG")
    numero_pedido = ui.TextInput(label="Número do pedido")
    numero_pa = ui.TextInput(label="Número da PA")
    data_envio_str = ui.TextInput(label="Data de Envio (opcional)", placeholder="DD/MM/AAAA HH:MM - Deixe em branco para agora", required=False)
    observacao = ui.TextInput(label="Observações (opcional)", style=discord.TextStyle.long, required=False)

    def __init__(self, responsavel: discord.Member, urgente: bool):
        super().__init__()
        self.responsavel = responsavel
        self.urgente = urgente

    async def on_submit(self, interaction: discord.Interaction):
        if self.data_envio_str.value:
            try:
                data_envio = datetime.strptime(self.data_envio_str.value, '%d/%m/%Y %H:%M')
            except ValueError:
                await interaction.response.send_message("Formato de data inválido. Use `DD/MM/AAAA HH:MM`. A OS não foi criada.", ephemeral=True)
                return
        else: # type: ignore
            data_envio = datetime.now()

        if self.urgente:
            data_notificacao = data_envio + timedelta(hours=24)
        else:
            data_notificacao = data_envio + timedelta(hours=48)

        if data_notificacao.weekday() == 5:
            data_notificacao += timedelta(days=2)
        elif data_notificacao.weekday() == 6:
            data_notificacao += timedelta(days=1)

        dados_item = {'nome': self.nome_item.value, 'tipo': self.tipo.value, 'numero_pedido': self.numero_pedido.value, 'numero_pa': self.numero_pa.value, 'funcionario': self.responsavel.display_name, 'empresa': "Não especificada", 'observacao': self.observacao.value, 'data_envio': data_envio, 'autor_nome': interaction.user.display_name, 'autor_id': interaction.user.id, 'responsavel_id': self.responsavel.id, 'data_notificacao': data_notificacao} # type: ignore

        await database.adicionar_item(dados_item)

        canal_enviados = discord.utils.get(interaction.guild.text_channels, name='enviados')
        if canal_enviados:
            embed = discord.Embed(title="📦 Nova OS Enviada", color=discord.Color.blue())
            embed.add_field(name="Nome", value=dados_item['nome'], inline=False)
            embed.add_field(name="Tipo", value=dados_item['tipo'], inline=False)
            embed.add_field(name="Pedido", value=dados_item['numero_pedido'], inline=False) # type: ignore
            embed.add_field(name="Responsável", value=self.responsavel.mention, inline=False)
            embed.add_field(name="Lembrete em", value=data_notificacao.strftime('%d/%m/%Y às %H:%M'), inline=False) # type: ignore
            embed.set_footer(text=f"Enviado por {interaction.user.display_name} (ID da OS: {dados_item.get('id', 'N/A')})")
            await canal_enviados.send(embed=embed)
        
        await interaction.response.send_message("Ordem de Serviço enviada com sucesso!", ephemeral=True)

class OSLynix(commands.Cog):
    load_dotenv("token.env")
    GUILD_ID = os.getenv('GUILD_ID')
    GUILD_ID_INT = int(GUILD_ID) if GUILD_ID else None
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    class EditarOSModal(ui.Modal, title="Editar Ordem de Serviço"):
        def __init__(self, item_data: tuple):
            super().__init__()
            self.item_id = item_data[0]
            
            self.nome_item = ui.TextInput(label="Nome do item", default=item_data[1], required=True)
            self.tipo = ui.TextInput(label="Tipo", default=item_data[2], required=False)
            self.observacao = ui.TextInput(label="Observações (opcional)", style=discord.TextStyle.long, default=item_data[7] if item_data[7] else "", required=False)
            self.data_envio_str = ui.TextInput(label="Data de Envio (DD/MM/AAAA HH:MM)", default=item_data[8].strftime('%d/%m/%Y %H:%M'))
            self.responsavel_mention_str = ui.TextInput(label=f"Novo Responsável (atual: {item_data[5]})", placeholder="Mencione com @, opcional", required=False)

            self.add_item(self.nome_item)
            self.add_item(self.tipo)
            self.add_item(self.observacao)
            self.add_item(self.data_envio_str)
            self.add_item(self.responsavel_mention_str)

        async def on_submit(self, interaction: discord.Interaction):
            updates = {}
            
            try:
                new_data_envio = datetime.strptime(self.data_envio_str.value, '%d/%m/%Y %H:%M')
                updates['data_envio'] = new_data_envio
            except ValueError:
                await interaction.response.send_message("Formato de data de envio inválido. Use `DD/MM/AAAA HH:MM`. A OS não foi atualizada.", ephemeral=True)
                return

            new_responsavel_member = None
            if self.responsavel_mention_str.value:
                try:
                    mention_id = int(self.responsavel_mention_str.value.strip('<@!>'))
                    new_responsavel_member = interaction.guild.get_member(mention_id) # type: ignore
                    if new_responsavel_member: # type: ignore
                        updates['responsavel_id'] = new_responsavel_member.id
                        updates['funcionario'] = new_responsavel_member.display_name
                    else:
                        await interaction.response.send_message("Não foi possível encontrar o novo responsável mencionado. A OS não foi atualizada.", ephemeral=True)
                        return
                except (ValueError, AttributeError):
                    await interaction.response.send_message("Formato de menção de responsável inválido. Por favor, mencione um usuário válido com @. A OS não foi atualizada.", ephemeral=True)
                    return

            updates['nome'] = self.nome_item.value
            updates['tipo'] = self.tipo.value
            updates['observacao'] = self.observacao.value

            original_item = await database.buscar_item_por_id(self.item_id)
            if original_item:
                original_data_envio = original_item[8]
                original_data_notificacao = original_item[14]

                was_urgent = (original_data_notificacao - original_data_envio).total_seconds() <= (24 * 3600 + 60)

                if new_data_envio != original_data_envio:
                    if was_urgent:
                        new_data_notificacao = new_data_envio + timedelta(hours=24)
                    else:
                        new_data_notificacao = new_data_envio + timedelta(hours=48)
                    
                    if new_data_notificacao.weekday() == 5:
                        new_data_notificacao += timedelta(days=2) # type: ignore
                    elif new_data_notificacao.weekday() == 6:
                        new_data_notificacao += timedelta(days=1)
                    updates['data_notificacao'] = new_data_notificacao

            success = await database.atualizar_item_detalhes(self.item_id, updates)

            if success:
                await interaction.response.send_message(f"OS `{self.item_id}` atualizada com sucesso!", ephemeral=True)
            else:
                await interaction.response.send_message(f"Falha ao atualizar a OS `{self.item_id}`. Verifique os dados.", ephemeral=True)

    @app_commands.command(name="ping", description="Verifica a latência do bot.")
    async def ping(self, interaction: discord.Interaction):
        """Verifica a latência do bot com o servidor do Discord."""
        latency_ms = self.bot.latency * 1000
        await interaction.response.send_message(f"🏓 Pong! A latência é de **{latency_ms:.2f}ms**.")

    @app_commands.command(name="enviar", description="Abre um formulário para enviar uma nova Ordem de Serviço.")
    @app_commands.describe(
        responsavel="O funcionário que ficará responsável pela OS.",
        urgente="Marque 'Sim' se a notificação deve ser em 24h (padrão 48h)."
    )
    @app_commands.choices(urgente=[
        app_commands.Choice(name="Sim", value=1),
        app_commands.Choice(name="Não", value=0)
    ])
    async def enviar(self, interaction: discord.Interaction, responsavel: discord.Member, urgente: app_commands.Choice[int]):
        modal = EnvioModal(responsavel=responsavel, urgente=bool(urgente.value))
        await interaction.response.send_modal(modal)

    @app_commands.command(name="receber", description="Confirma o recebimento de uma OS.")
    @app_commands.describe(numero_pedido="O número do pedido da OS que foi recebida.")
    async def receber(self, interaction: discord.Interaction, numero_pedido: str):
        """Atualiza o status de uma OS para 'recebido'."""
        item = await database.buscar_item_por_numero_pedido(numero_pedido) # type: ignore

        if not item:
            await interaction.response.send_message(f"Nenhuma OS encontrada com o número de pedido **{numero_pedido}**.", ephemeral=True)
            return

        item_id = item[0]
        await database.atualizar_status(item_id, 'recebido')

        canal_aguardando = discord.utils.get(interaction.guild.text_channels, name='aguardando')
        
        if canal_aguardando:
            embed = discord.Embed(title="✅ Confirmação de Recebimento", color=discord.Color.green())
            embed.add_field(name="Número do Pedido", value=numero_pedido)
            embed.add_field(name="Item", value=item[1], inline=False)
            embed.set_footer(text=f"Confirmado por {interaction.user.display_name}")
            await canal_aguardando.send(embed=embed)
        
        await interaction.response.send_message(f"Recebimento do pedido **{numero_pedido}** (Item: **{item[1]}**) confirmado!", ephemeral=True)

    @app_commands.command(name="cancelar", description="Cancela uma Ordem de Serviço.")
    @app_commands.describe(
        identificador="O ID ou número do pedido da OS a ser cancelada.",
        motivo="O motivo pelo qual a OS está sendo cancelada."
    )
    async def cancelar(self, interaction: discord.Interaction, identificador: str, motivo: str):
        item = None
        try:
            item_id = int(identificador)
            item = await database.buscar_item_por_id(item_id)
        except ValueError:
            item = await database.buscar_item_por_numero_pedido(identificador)

        if not item:
            await interaction.response.send_message(f"Nenhuma OS encontrada com o identificador **{identificador}**.", ephemeral=True)
            return

        item_id = item[0]
        await database.atualizar_status(item_id, 'cancelado')

        canal_log = discord.utils.get(interaction.guild.text_channels, name='log')
        if canal_log:
            embed = discord.Embed(title="🚨 Cancelamento de Pedido", color=discord.Color.red())
            embed.add_field(name="Motivo", value=motivo, inline=False)
            embed.add_field(name="OS Cancelada", value=f"ID: {item_id}, Nome: {item[1]}, Pedido: {item[3]}", inline=False)
            embed.set_footer(text=f"Cancelado por {interaction.user.display_name}")
            await canal_log.send(embed=embed)

        await interaction.response.send_message(f"OS **{item[1]}** (Pedido: **{item[3]}**) cancelada com sucesso!", ephemeral=True)

    @app_commands.command(name="listar", description="Lista as Ordens de Serviço por status.")
    @app_commands.describe(status="O status das OSs que você deseja listar.")
    @app_commands.choices(status=[
        app_commands.Choice(name="Pendentes", value="pendente"),
        app_commands.Choice(name="Recebidas", value="recebido"),
        app_commands.Choice(name="Canceladas", value="cancelado"),
        app_commands.Choice(name="Notificadas", value="notificado"),
    ])
    async def listar(self, interaction: discord.Interaction, status: app_commands.Choice[str]):
        await interaction.response.defer(ephemeral=True)

        itens = await database.buscar_itens_por_status(status.value)

        if not itens:
            await interaction.followup.send(f"Nenhuma OS encontrada com o status '{status.name}'.")
            return

        itens_por_pagina = 10
        paginas = [itens[i:i + itens_por_pagina] for i in range(0, len(itens), itens_por_pagina)]

        status_cores = {
            "pendente": discord.Color.orange(),
            "recebido": discord.Color.green(),
            "cancelado": discord.Color.red(),
            "notificado": discord.Color.blue()
        }

        for i, pagina in enumerate(paginas):
            embed = discord.Embed(
                title=f"📋 Ordens de Serviço - {status.name}",
                description=f"Total de OSs encontradas: {len(itens)}",
                color=status_cores.get(status.value, discord.Color.default())
            )

            for item_id, nome, num_pedido, funcionario, data_envio in pagina:
                data_formatada = data_envio.strftime('%d/%m/%Y') # type: ignore
                embed.add_field(
                    name=f"🆔 `{item_id}` - {nome}",
                    value=f"**Pedido:** {num_pedido} | **Resp:** {funcionario} | **Data:** {data_formatada}",
                    inline=False
                )
            embed.set_footer(text=f"Página {i+1} de {len(paginas)}")
            
            if i == 0:
                await interaction.followup.send(embed=embed)
            else:
                await interaction.channel.send(embed=embed)

    @app_commands.command(name="detalhes", description="Mostra os detalhes completos de uma OS.")
    @app_commands.describe(identificador="O ID ou número do pedido da OS.")
    async def detalhes(self, interaction: discord.Interaction, identificador: str):
        """Busca e exibe todas as informações de uma OS específica."""
        item = None
        try:
            item_id = int(identificador)
            item = await database.buscar_item_por_id(item_id)
        except ValueError:
            item = await database.buscar_item_por_numero_pedido(identificador)

        if not item:
            await interaction.response.send_message(f"Nenhuma OS encontrada com o identificador `{identificador}`.", ephemeral=True)
            return

        (item_id, nome, tipo, num_pedido, num_pa, funcionario, empresa, obs, 
         data_envio, autor, _, responsavel_id, status, prorrogacoes, data_notificacao) = item

        data_envio_fmt = data_envio.strftime('%d/%m/%Y às %H:%M')
        data_notificacao_fmt = data_notificacao.strftime('%d/%m/%Y às %H:%M') if data_notificacao else "N/A"

        embed = discord.Embed(
            title=f"🔍 Detalhes da OS: {nome}",
            description=f"**ID:** `{item_id}` | **Status:** `{status.capitalize()}`",
            color=discord.Color.purple()
        )
        embed.add_field(name="Número do Pedido", value=num_pedido, inline=True)
        embed.add_field(name="Número da PA", value=num_pa, inline=True)
        embed.add_field(name="Tipo", value=tipo, inline=True)
        embed.add_field(name="Empresa", value=empresa, inline=True)
        embed.add_field(name="Responsável", value=f"<@{responsavel_id}> ({funcionario})", inline=True)
        embed.add_field(name="Prorrogações", value=str(prorrogacoes), inline=True)
        
        if obs: # type: ignore
            embed.add_field(name="Observações", value=obs, inline=False)

        embed.add_field(name="Data de Envio", value=data_envio_fmt, inline=True)
        embed.add_field(name="Data de Notificação", value=data_notificacao_fmt, inline=True)

        embed.set_footer(text=f"OS registrada por {autor}")

        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="userinfo", description="Mostra informações sobre um membro.")
    @app_commands.describe(membro="O membro sobre o qual você quer informações (opcional).")
    async def userinfo(self, interaction: discord.Interaction, membro: discord.Member | None = None):
        """Exibe informações detalhadas sobre um membro do servidor."""
        target_member = membro or interaction.user

        embed = discord.Embed(
            title=f"👤 Informações de {target_member.display_name}",
            color=target_member.color
        )
        embed.set_thumbnail(url=target_member.display_avatar.url)
        embed.add_field(name="Nome de Usuário", value=target_member.name, inline=True)
        embed.add_field(name="ID do Usuário", value=target_member.id, inline=True)
        embed.add_field(name="Status", value=str(target_member.status).title(), inline=True)

        embed.add_field(name="Conta Criada em", value=target_member.created_at.strftime("%d/%m/%Y às %H:%M"), inline=False)

        if isinstance(target_member, discord.Member) and target_member.joined_at:
            joined_at_fmt = target_member.joined_at.strftime("%d/%m/%Y às %H:%M") # type: ignore
            embed.add_field(name="Entrou no Servidor em", value=joined_at_fmt, inline=False)

        if isinstance(target_member, discord.Member):
            roles = [role.mention for role in target_member.roles[1:]]
            if roles:
                embed.add_field(name=f"Cargos ({len(roles)})", value=", ".join(roles), inline=False)
            else:
                embed.add_field(name="Cargos", value="Nenhum cargo.", inline=False)

        embed.set_footer(text=f"Solicitado por {interaction.user.display_name}", icon_url=interaction.user.display_avatar.url)
        embed.timestamp = datetime.utcnow()

        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="editar", description="Edita os detalhes de uma Ordem de Serviço existente.")
    @app_commands.describe(identificador="O ID ou número do pedido da OS a ser editada.")
    async def editar(self, interaction: discord.Interaction, identificador: str):
        item = None
        try:
            item_id = int(identificador)
            item = await database.buscar_item_por_id(item_id)
        except ValueError:
            item = await database.buscar_item_por_numero_pedido(identificador)

        if not item:
            await interaction.response.send_message(f"Nenhuma OS encontrada com o identificador `{identificador}`.", ephemeral=True)
            return
        
        modal = self.EditarOSModal(item_data=item)
        await interaction.response.send_modal(modal)


async def setup(bot: commands.Bot):
    """Função de setup para carregar o Cog."""
    await bot.add_cog(OSLynix(bot)) # type: ignore
    
    if OSLynix.GUILD_ID_INT:
        await bot.tree.sync(guild=discord.Object(id=OSLynix.GUILD_ID_INT))
        print(f"Sincronizados {len(bot.tree.get_commands())} comandos de barra para a guild {OSLynix.GUILD_ID}.")
    else:
        await bot.tree.sync()
        print(f"Sincronizados {len(bot.tree.get_commands())} comandos de barra globalmente.")
