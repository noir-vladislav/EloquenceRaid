import os
import discord
from keep_alive import keep_alive
from discord.ext import commands
from discord import app_commands
from dotenv import load_dotenv
from database import init_db, load_raids, save_raid

load_dotenv()
TOKEN = os.getenv('DISCORD_TOKEN')
ALLOWED_ROLE_ID = int(os.getenv('ALLOWED_ROLE_ID', 0))

intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix="!", intents=intents)

raid_data = {}

class RaidView(discord.ui.View):
    def __init__(self, message_id: int):
        super().__init__(timeout=None)
        self.message_id = message_id
        self.roles = ["СФ", "ДЕФ", "Острие копья", "Подвал", "Разведка", "РЛ"]

    async def update_message(self, interaction: discord.Interaction):
        if self.message_id not in raid_data:
            await interaction.response.send_message("Рейд не найден.", ephemeral=True)
            return
        data = raid_data[self.message_id]
        title = data['title']
        datetime_str = data['datetime_str']
        roles_data = data['roles']
        
        embed = discord.Embed(
            title=f"⚔️ {title} • {datetime_str}",
            description="Выбери свою роль. Нажми ещё раз — отпишешься.",
            color=0x2ecc71
        )

        for role in self.roles:
            members = '\n'.join([f"<@{uid}>" for uid in roles_data[role]]) or "—"
            embed.add_field(name=f"{role} ({len(roles_data[role])})", value=members, inline=True)

        try:
            await interaction.response.edit_message(embed=embed, view=self)
            save_raid(self.message_id, title, datetime_str, roles_data)
        except discord.NotFound:
            await interaction.response.send_message("Сообщение с рейдом удалено.", ephemeral=True)
            raid_data.pop(self.message_id, None)

    def _toggle_role(self, user_id: int, selected_role: str):
        if self.message_id not in raid_data:
            return
        data = raid_data[self.message_id]
        roles_data = data['roles']
        
        if user_id in roles_data.get(selected_role, set()):
            roles_data[selected_role].discard(user_id)
        else:
            for role in self.roles:
                roles_data[role].discard(user_id)
            roles_data[selected_role].add(user_id)

    # Каждой кнопке добавляем уникальный custom_id
    @discord.ui.button(label="СФ", style=discord.ButtonStyle.primary, row=0, custom_id="raid_sf")
    async def sf_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        self._toggle_role(interaction.user.id, "СФ")
        await self.update_message(interaction)

    @discord.ui.button(label="ДЕФ", style=discord.ButtonStyle.success, row=0, custom_id="raid_def")
    async def def_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        self._toggle_role(interaction.user.id, "ДЕФ")
        await self.update_message(interaction)

    @discord.ui.button(label="Острие копья", style=discord.ButtonStyle.secondary, row=0, custom_id="raid_ostrie")
    async def ostrie_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        self._toggle_role(interaction.user.id, "Острие копья")
        await self.update_message(interaction)

    @discord.ui.button(label="Подвал", style=discord.ButtonStyle.danger, row=1, custom_id="raid_podval")
    async def podval_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        self._toggle_role(interaction.user.id, "Подвал")
        await self.update_message(interaction)

    @discord.ui.button(label="Разведка", style=discord.ButtonStyle.secondary, row=1, custom_id="raid_razvedka")
    async def razvedka_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        self._toggle_role(interaction.user.id, "Разведка")
        await self.update_message(interaction)

    @discord.ui.button(label="РЛ", style=discord.ButtonStyle.success, row=1, custom_id="raid_rl")
    async def rl_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        self._toggle_role(interaction.user.id, "РЛ")
        await self.update_message(interaction)


def has_allowed_role(interaction: discord.Interaction) -> bool:
    if ALLOWED_ROLE_ID == 0:
        return True
    if isinstance(interaction.user, discord.Member):
        return any(role.id == ALLOWED_ROLE_ID for role in interaction.user.roles)
    return False


@bot.tree.command(name="raid", description="Создать анонс рейда (только для РЛ/организаторов)")
@app_commands.describe(
    title="Название рейда",
    datetime="Дата и время (например: 15.12.2025 21:00)"
)
async def raid_command(interaction: discord.Interaction, title: str, datetime: str):
    if not has_allowed_role(interaction):
        await interaction.response.send_message(
            "🔒 У тебя нет прав для создания рейда. Обратись к организаторам.",
            ephemeral=True
        )
        return

    roles = ["СФ", "ДЕФ", "Острие копья", "Подвал", "Разведка", "РЛ"]
    
    embed = discord.Embed(
        title=f"⚔️ {title} • {datetime}",
        description="Выбери свою роль. Нажми ещё раз — отпишешься.",
        color=0x2ecc71
    )
    
    for role in roles:
        embed.add_field(name=f"{role} (0)", value="—", inline=True)

    view = RaidView(message_id=0)
    await interaction.response.send_message(embed=embed, view=view)
    
    msg = await interaction.original_response()
    view.message_id = msg.id

    raid_data[msg.id] = {
        'title': title,
        'datetime_str': datetime,
        'roles': {role: set() for role in roles}
    }
    save_raid(msg.id, title, datetime, raid_data[msg.id]['roles'])


@bot.event
async def on_ready():
    init_db()
    global raid_data
    raid_data = load_raids()
    print(f"✅ Загружено {len(raid_data)} активных рейдов из базы.")
    
    # 🔁 Восстанавливаем View для каждого сохранённого рейда
    for message_id in list(raid_data.keys()):
        bot.add_view(RaidView(message_id), message_id=message_id)
        print(f"🔁 Восстановлен View для сообщения {message_id}")

    await bot.tree.sync()
    status = f"Роль ID: {ALLOWED_ROLE_ID}" if ALLOWED_ROLE_ID else "⚠️ Роль не указана!"
    print(f'✅ {bot.user} успешно запущен. {status}')


if __name__ == "__main__":
    keep_alive()  # запускаем веб-сервер
    bot.run(TOKEN)

if __name__ == "__main__":
    bot.run(TOKEN)

