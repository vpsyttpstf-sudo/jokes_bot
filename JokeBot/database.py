import aiosqlite

DB_NAME = "jokebot.db"

async def init_db():
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("""CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY, category TEXT)""")
        await db.execute("""CREATE TABLE IF NOT EXISTS deliveries (
            id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL,
            joke TEXT NOT NULL, category TEXT NOT NULL,
            sent_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""")
        await db.execute("""CREATE TABLE IF NOT EXISTS ratings (
            delivery_id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL,
            score INTEGER NOT NULL CHECK(score BETWEEN 1 AND 5))""")
        await db.commit()

async def add_user(user_id):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("INSERT OR IGNORE INTO users (user_id) VALUES (?)", (user_id,))
        await db.commit()

async def set_category(user_id, category):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("UPDATE users SET category=? WHERE user_id=?", (category, user_id))
        await db.commit()

async def get_category(user_id):
    async with aiosqlite.connect(DB_NAME) as db:
        async with db.execute("SELECT category FROM users WHERE user_id=?", (user_id,)) as cur:
            row = await cur.fetchone()
            return row[0] if row else None

async def get_all_users():
    async with aiosqlite.connect(DB_NAME) as db:
        async with db.execute("SELECT user_id, category FROM users WHERE category IS NOT NULL") as cur:
            return await cur.fetchall()

async def save_delivery(user_id, joke, category):
    async with aiosqlite.connect(DB_NAME) as db:
        cur = await db.execute(
            "INSERT INTO deliveries (user_id, joke, category) VALUES (?, ?, ?)",
            (user_id, joke, category))
        await db.commit()
        return cur.lastrowid

async def save_rating(delivery_id, user_id, score):
    async with aiosqlite.connect(DB_NAME) as db:
        async with db.execute("SELECT user_id FROM deliveries WHERE id=?", (delivery_id,)) as cur:
            row = await cur.fetchone()
        if not row or row[0] != user_id:
            return False
        await db.execute(
            "INSERT OR REPLACE INTO ratings (delivery_id, user_id, score) VALUES (?, ?, ?)",
            (delivery_id, user_id, score))
        await db.commit()
        return True

async def get_stats(user_id):
    async with aiosqlite.connect(DB_NAME) as db:
        async with db.execute("SELECT COUNT(*) FROM deliveries WHERE user_id=?", (user_id,)) as cur:
            total = (await cur.fetchone())[0]
        async with db.execute("SELECT COUNT(*), AVG(score) FROM ratings WHERE user_id=?", (user_id,)) as cur:
            rated, average = await cur.fetchone()
        return total, rated, average
