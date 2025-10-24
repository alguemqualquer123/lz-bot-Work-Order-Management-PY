import discord
from discord.ext import commands, tasks
from dotenv import load_dotenv
import os 

from core import database

load_dotenv('token.env')

TOKEN = os.getenv('DISCORD_TOKEN')
GUILD_ID = os.getenv('GUILD_ID')
GUILD_ID_INT = int(GUILD_ID) if GUILD_ID else None
OWNER_ID = os.getenv('BOT_OWNER_ID')

if TOKEN is None:
    print("Erro: O token não foi encontrado no arquivo .env!")
    exit()

intents = discord.Intents.default()
intents.message_content = True
intents.members = True
bot = commands.Bot(command_prefix='!', intents=intents)

@bot.event
async def on_ready():
    print(f'{bot.user} está online!')
    
    await bot.load_extension('cogs.commands')
    print("Cog de comandos carregado.")

    if GUILD_ID_INT:
        await bot.tree.sync(guild=discord.Object(id=GUILD_ID_INT))
        print(f"Comandos de barra sincronizados para a guild {GUILD_ID}.")
    else:
        await bot.tree.sync()
        print("Comandos de barra sincronizados globalmente.")

    await database.init_db()
    print("Banco de dados inicializado.")

    verificar_notificacoes.start()
    print("Tarefa de verificação de notificações iniciada.")

@bot.event 
async def on_disconnect():
    """Garante que o pool de conexões seja fechado ao desligar o bot."""
    await database.close_pool()
    print(f'{bot.user} foi desconectado.')

@bot.tree.command(name="reload", description="[Dono] Recarrega os módulos de comando do bot.")
async def reload(interaction: discord.Interaction):
    """Recarrega a extensão de comandos do bot."""
    await interaction.response.defer(ephemeral=True)
    if not OWNER_ID or interaction.user.id != int(OWNER_ID):
        print(f"Reload command denied for {interaction.user} (ID: {interaction.user.id}) - Not owner.")
        await interaction.followup.send("Você não tem permissão para usar este comando.", ephemeral=True)
        return

    extension_name = 'cogs.commands'
    try:
        await bot.reload_extension(extension_name)
        if GUILD_ID_INT:
            await bot.tree.sync(guild=discord.Object(id=GUILD_ID_INT))
            await interaction.followup.send(f"✅ Extensão `{extension_name}` recarregada e comandos sincronizados para a guild {GUILD_ID} com sucesso!", ephemeral=True)
            print(f"Extensão {extension_name} recarregada e sincronizada para a guild {GUILD_ID} por {interaction.user}.")
        else:
            await bot.tree.sync()
            await interaction.followup.send(f"✅ Extensão `{extension_name}` recarregada e comandos sincronizados globalmente com sucesso!", ephemeral=True)
            print(f"Extensão {extension_name} recarregada e sincronizada globalmente por {interaction.user}.")

    except Exception as e:
        error_message = f"❌ Falha ao recarregar a extensão `{extension_name}`.\n```py\n{e}\n```"
        await interaction.followup.send(error_message, ephemeral=True)
        print(f"Falha ao recarregar extensão: {e}")

@tasks.loop(minutes=15)
async def verificar_notificacoes():
    itens_para_notificar = await database.buscar_itens_para_notificar()
    for item_id, responsavel_id, nome_item, tipo_item, num_pedido in itens_para_notificar:
        try:
            usuario = bot.get_user(responsavel_id) or await bot.fetch_user(responsavel_id)
            if usuario:
                embed = discord.Embed(
                    title="🔔 Lembrete de Verificação de OS",
                    description=f"Olá {usuario.mention}, por favor, verifique o andamento da OS abaixo.",
                    color=discord.Color.orange()
                )
                embed.add_field(name="Item", value=nome_item, inline=False)
                embed.add_field(name="Tipo", value=tipo_item, inline=True)
                embed.add_field(name="Pedido", value=num_pedido, inline=True)
                embed.set_footer(text=f"ID da OS: {item_id}")
                await usuario.send(embed=embed) # type: ignore
                await database.atualizar_status(item_id, 'notificado')
        except discord.NotFound:
            print(f"Não foi possível encontrar o usuário com ID {responsavel_id} para a OS {item_id}.")
        except Exception as e:
            print(f"Erro ao enviar notificação para OS {item_id}: {e}")

if __name__ == "__main__":
    if TOKEN:
        bot.run(TOKEN)
    else:
        print("O token do bot não foi configurado. Verifique seu arquivo 'token.env'.")
