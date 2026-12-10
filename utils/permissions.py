import discord
import config

def is_admin(member: discord.Member) -> bool:
    if member.guild_permissions.administrator or member.guild_permissions.manage_guild:
        return True
    return bool(config.ADMIN_ROLE_ID and any(r.id == config.ADMIN_ROLE_ID for r in member.roles))
