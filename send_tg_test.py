import asyncio
import os
from dotenv import load_dotenv
load_dotenv(override=True)
from backend.services.notifications.telegram_bot import TelegramStoryVerseBot

async def send_test():
    bot = TelegramStoryVerseBot()
    print("Sending full story alert to Telegram Chat ID 5625416989...")
    res = await bot.send_full_story_alert(
        series_title_tamil="ஒரு தாயின் கடைசி கடிதம்",
        series_title_en="A Mother's Last Letter",
        category="family_emotions",
        episode_number=1,
        track="morning",
        opening_hook="ஒரு மகன் தன் அம்மாவை இவ்வளவு தவறாக புரிந்து கொள்ள முடியுமா?",
        narration_tamil="கார்த்திக் எப்போதும் தன் அலுவலகப் பணிகளில் பரபரப்பாக இருந்தான். கிராமத்திலிருந்து தாய் மீனாட்சி அம்மா தினமும் அழைப்பார். ஒரு நாள் அந்த அழைப்பு நின்று போனது. ஊருக்கு ஓடிவந்த கார்த்திக்கிற்கு அங்கே காத்திருந்தது ஒரு பழைய மரப்பெட்டி!",
        cliffhanger="ஊருக்கு ஓடிவந்த கார்த்திக்கிற்கு தாயின் படுக்கையறையில் காத்திருந்தது ஒரு பழைய மரப்பெட்டி!",
        next_teaser="அந்த மரப்பெட்டிக்குள் கார்த்திக் கண்ட அதிர்ச்சி என்ன? பகுதி 02-ல்...",
        caption="சில அன்புகள் நம்முடன் இருக்கும்போது புரிவதில்லை... அவை இல்லாதபோதுதான் அதன் அருமை தெரியும்.\n\nபகுதி 01 | ஒரு தாயின் கடைசி கடிதம் ❤️",
        hashtags="#TamilStories #TamilKadhaigal #Amma #TamilReels #TamilMotivation #TamilLifeLessons #StoryTimeTamil",
        duration_seconds=28.5,
        status="Ready to Publish on @well_ends_000"
    )
    print("API Response:", res)

if __name__ == "__main__":
    asyncio.run(send_test())

