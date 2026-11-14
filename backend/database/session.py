import asyncio
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from backend.core.config import settings
from backend.database.models import Base, SystemSetting, HashtagGroup

# Async Engine (for FastAPI and Async Agents)
async_engine = create_async_engine(
    settings.DATABASE_URL,
    echo=False,
    future=True
)
AsyncSessionLocal = async_sessionmaker(
    bind=async_engine,
    class_=AsyncSession,
    expire_on_commit=False
)

# Sync Engine (for APScheduler persistent JobStore & Synchronous workers)
sync_engine = create_engine(
    settings.SYNC_DATABASE_URL,
    echo=False,
    future=True
)
SyncSessionLocal = sessionmaker(
    bind=sync_engine,
    autocommit=False,
    autoflush=False
)

async def get_db():
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()

def init_db():
    """Initializes tables and seeds base records."""
    Base.metadata.create_all(bind=sync_engine)
    
    with SyncSessionLocal() as session:
        # Seed default system settings
        default_settings = [
            ("automation_mode", "fully_automatic", "Operating mode: manual, semi_automatic, fully_automatic"),
            ("emergency_stop", "false", "Emergency stop flag pausing all automatic publishing"),
            ("morning_publish_time", "07:30", "Morning publication slot (HH:MM IST)"),
            ("evening_publish_time", "19:30", "Evening publication slot (HH:MM IST)"),
            ("morning_prep_time", "04:30", "Morning episode generation kickoff (HH:MM IST)"),
            ("evening_prep_time", "15:00", "Evening episode generation kickoff (HH:MM IST)"),
            ("active_timezone", "Asia/Kolkata", "Operational timezone"),
            ("morning_voice", "ta-IN-PallaviNeural", "Morning track voice (Female/Emotional)"),
            ("evening_voice", "ta-IN-ValluvarNeural", "Evening track voice (Male/Suspense/History)"),
            ("target_duration", "30", "Reel duration in seconds"),
            ("profile_bio_tamil", "✨ தினமும் இரு வேளை தமிழ் தொடர் கதைகள்\n🌅 காலை 7:30 | 🌆 மாலை 7:30\n📖 வாழ்க்கை பாடங்கள் & திரில்லிங் மர்மங்கள் ❤️\n🔔 Follow செய்து புதிய பகுதிகளை உடனே பாருங்கள்!", "Instagram Profile Bio"),
        ]
        for key, val, desc in default_settings:
            existing = session.query(SystemSetting).filter_by(key=key).first()
            if not existing:
                session.add(SystemSetting(key=key, value=val, description=desc))
        
        # Seed all 10 requested story categories into hashtag groups
        all_10_categories = [
            ("life_lessons", "#TamilLifeLessons #VazhkaiPadam #TamilMotivation #Nambikkai #TamilQuotes", "#LifeLessons #TamilStories #Inspiration #PersonalGrowth #TamilReels"),
            ("love_stories", "#TamilLoveStory #KadhalKadhaigal #UnmaiyanaAnbu #TamilFeelings #TamilRomance", "#TamilLove #Heartwarming #LoveStory #RelationshipGoals #TamilReels"),
            ("mystery_suspense", "#TamilMystery #Marmam #Thiruppam #TamilThriller #KadhaiNeram", "#Mystery #Suspense #TamilSuspense #TwistEnding #TamilReels"),
            ("inspirational", "#TamilMotivation #TamilInspiration #Vetrikadhaigal #Nambikkai #Thunivu", "#Motivation #TamilMotivation #InspirationalStories #SuccessStories #ReelsIndia"),
            ("tamil_history", "#TamilHistory #ChozhaVaralaru #PandiyaVaralaru #TamizhSarithiram #Veeram", "#TamilHistory #AncientIndia #HistoricalReels #CholaEmpire #IndianHistory"),
            ("moral_stories", "#TamilNeedhiKadhaigal #Nanneri #TamilMoralStories #GramathuKadhaigal", "#MoralStories #Wisdom #Values #IndianStories #StoryTimeTamil"),
            ("family_emotions", "#AmmaPasam #AppaAnbu #Kudumbam #TamilFamily #Pasamalar", "#FamilyEmotions #MothersLove #FathersLove #FamilyValues #EmotionalReels"),
            ("tamil_folklore", "#TamilNattuppuraKadhaigal #TamilParambariyam #GramathuKadhai #Tamizhan", "#TamilFolklore #Heritage #VillageStories #TamilCulture #StoriesOfTamilNadu"),
            ("thriller", "#TamilThriller #Bayankaram #Adhirchi #ThrillerStories #Payanam", "#Thriller #EdgeOfSeat #TamilThriller #ShockingTwist #StoryTime"),
            ("spiritual_philosophical", "#TamilThathuvam #Aanmigam #Mananirai #Gnanam #SiddharThathuvam", "#TamilPhilosophy #SpiritualWisdom #Mindfulness #AncientWisdom #Peace")
        ]
        for cat, tam, eng in all_10_categories:
            existing = session.query(HashtagGroup).filter_by(category=cat).first()
            if not existing:
                session.add(HashtagGroup(category=cat, tamil_tags=tam, english_tags=eng))
        
        session.commit()

if __name__ == "__main__":
    init_db()
    print("Database schema created and initial records seeded successfully.")

