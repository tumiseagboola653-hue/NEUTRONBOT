import os
import asyncio
from pyrogram import Client
from pyrogram.errors import FloodWait

# Pull credentials safely from Railway environment variables
API_ID = int(os.getenv("API_ID", "0"))
API_HASH = os.getenv("API_HASH", "")
SESSION_STRING = os.getenv("SESSION_STRING", "")
CHANNEL_USERNAME = os.getenv("CHANNEL_USERNAME", "")

app = Client(
    "channel_cleaner_session",
    api_id=API_ID,
    api_hash=API_HASH,
    session_string=SESSION_STRING if SESSION_STRING else None
)

async def clean_channel():
    async with app:
        if not CHANNEL_USERNAME:
            print("Error: CHANNEL_USERNAME is not set in environment variables.")
            return

        print(f"Connecting to channel: {CHANNEL_USERNAME}...")
        chat = await app.get_chat(CHANNEL_USERNAME)
        
        # Get total member count to calculate 80% target
        total_count = chat.members_count
        target_remove_count = int(total_count * 0.80)
        
        print(f"Total members found: {total_count}")
        print(f"Target: Removing up to 80% ({target_remove_count} members) consisting of deleted/inactive accounts.")

        removed_count = int(0)

        async for member in app.get_chat_members(chat.id):
            if removed_count >= target_remove_count:
                print("Reached the 80% mass removal limit quota.")
                break

            user = member.user
            
            # Criteria for removal: Deleted accounts or users with no profile/bot flags
            is_deleted = user.is_deleted
            is_bot = user.is_bot
            
            if is_deleted or is_bot:
                try:
                    # Ban and immediately unban (effectively kicks them out)
                    await app.ban_chat_member(chat.id, user.id)
                    await app.unban_chat_member(chat.id, user.id)
                    
                    removed_count += 1
                    print(f"[{removed_count}/{target_remove_count}] Removed target -> ID: {user.id} | Deleted: {is_deleted} | Bot: {is_bot}")
                    
                    # Small delay to prevent hitting Telegram FloodWait limits
                    await asyncio.sleep(1.2)
                    
                except FloodWait as e:
                    print(f"Rate limit hit. Sleeping for {e.value} seconds...")
                    await asyncio.sleep(e.value)
                except Exception as ex:
                    print(f"Could not remove user {user.id}: {ex}")

        print(f"Cleanup complete. Total accounts removed: {removed_count}")

if __name__ == "__main__":
    if not SESSION_STRING:
        # Local helper notice if running manually to generate string session
        print("Starting interactive client to generate session string...")
        with app:
            print("Your Session String (Copy this for Railway environment variables):")
            print(app.export_session_string())
    else:
        asyncio.run(clean_channel())
