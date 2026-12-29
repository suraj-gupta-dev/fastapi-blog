import asyncio
import httpx
import selectors

from datetime import UTC, datetime, timedelta
from pathlib import Path
from sqlalchemy import select, update, delete

import models
from data import USERS, POSTS, POST_44
from database import AsyncSessionLocal, engine
from utils.image import PROFILE_PICS_DIR
from main import app

POPULATE_IMAGES_DIR = Path("populate_images")


async def clear_existing_data() -> None:
    # Delete profile pictures from local storage
    if PROFILE_PICS_DIR.exists():
        for file in PROFILE_PICS_DIR.iterdir():
            if file.is_file() and file.name != ".gitkeep":
                file.unlink()
        print(f"Deleted profile picture from {PROFILE_PICS_DIR}")

    # Clear database tables (order respects foreign keys)
    async with AsyncSessionLocal() as db:
        await db.execute(delete(models.Post))
        await db.execute(delete(models.User))
        await db.commit()
    print("Cleared existing data")


async def update_post_dates() -> None:
    now = datetime.now(UTC)

    async with AsyncSessionLocal() as db:
        results = await db.execute(select(models.Post).order_by(models.Post.id))
        posts = results.scalars().all()

        if not posts:
            return

        # First post (POST_44) is the oldest - ~90 days ago
        await db.execute(
            update(models.Post)
            .where(models.Post.id == posts[0].id)
            .values(date_posted=now-timedelta(days=90))
        )

        # Remaining posts: each ~1.5 days newer than previous
        for i, post in enumerate(posts, start=1):
            days_ago = (len(posts) - i) * 1.5
            hours_offset = (i * 7) % 24
            post_date = now - timedelta(days=days_ago, hours=hours_offset)
            await db.execute(
                update(models.Post)
                .where(models.Post.id == i)
                .values(date_posted=post_date)
            )

        await db.commit()
    print("Updated post dates.")


async def populate() -> None:
    transport = httpx.ASGITransport(app=app)

    async with httpx.AsyncClient(
        transport=transport,
        base_url="http://localhost"
    ) as client:
        # Clear existing data (local images first, then database)
        await clear_existing_data()

        users: list[dict] = []

        print(f"Creating {len(USERS)} users...")
        for user_data in USERS:
            response = await client.post(
                "/api/users",
                json={
                    "username": user_data["username"],
                    "email": user_data["email"],
                    "password": user_data["password"]
                }
            )
            response.raise_for_status()
            user = response.json()
            print(f" Created: {user["username"]}")

            response = await client.post(
                "/api/users/token",
                data={
                    "username": user_data["email"],
                    "password": user_data["password"]
                }
            )
            response.raise_for_status()
            token = response.json()["access_token"]

            if image_name:= user_data.get("image"):
                image_path = POPULATE_IMAGES_DIR / image_name
                if image_path.exists():
                    response = await client.patch(
                        f"/api/users/{user["id"]}/picture",
                        files={
                            "file": (
                                image_name,
                                image_path.read_bytes(),
                                "image/png"
                            )
                        },
                        headers={"Authorization": f"Bearer {token}"}
                    )
                    response.raise_for_status()
                    print(f"Uploaded: {image_name}")

            users.append({"id": user["id"], "username": user["username"], "token": token})

        print(f"\nCreating {len(POSTS)+1} posts...")

        # First create POST_44 (will become oldest after date update)

        response = await client.post(
            "/api/posts",
            json={"title": POST_44["title"], "content": POST_44["content"]},
            headers={"Authorization": f"Bearer {users[0]['token']}"}
        )
        response.raise_for_status()
        print(f" Created: '{POST_44["title"]}'")

        # Create remaining posts in reverse (last in list = oldest, first = newest)
        for i, post_data in enumerate(reversed(POSTS)):
            user = users[i % len(users)]
            response = await client.post(
                "/api/posts",
                json={"title": post_data["title"], "content": post_data["content"]},
                headers={"Authorization": f"Bearer {user["token"]}"}
            )
            response.raise_for_status()
            title = post_data["title"]
            print(
                f" Created: {title[:50]}..."
                if len(title) > 50
                else f" Created: {title}"
            )
        print("\nUpdating post dates...")
        await update_post_dates()

    await engine.dispose()

    print("\nDone!")
    print(f" {len(USERS)} users")
    print(f" {len(POSTS)} posts")
    print(" Profile picture saved locally")


if __name__ == "__main__":
    asyncio.run(
        populate(),
        loop_factory=lambda: asyncio.SelectorEventLoop(
            selectors.SelectSelector()
        )
    )


