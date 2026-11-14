import sqlite3

def run_migrations():
    conn = sqlite3.connect("storyverse.db")
    c = conn.cursor()
    
    # Check existing columns in story_series
    c.execute("PRAGMA table_info(story_series)")
    columns = [row[1] for row in c.fetchall()]
    
    if "track" not in columns:
        c.execute("ALTER TABLE story_series ADD COLUMN track VARCHAR(20) DEFAULT 'morning'")
        print("Added column 'track' to story_series.")
        
    if "preferred_voice" not in columns:
        c.execute("ALTER TABLE story_series ADD COLUMN preferred_voice VARCHAR(100) DEFAULT 'ta-IN-PallaviNeural'")
        print("Added column 'preferred_voice' to story_series.")
        
    conn.commit()
    conn.close()
    print("Migrations executed successfully.")

if __name__ == "__main__":
    run_migrations()

