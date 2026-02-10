"""PostService — user-generated content operations."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.post import Post


class PostService:
    """CRUD for the abstract Post model.

    AdCreatePlugin uses ``post_type="ad"``; future plugins can reuse
    this for announcements, articles, etc.
    """

    async def create_post(
        self,
        session: AsyncSession,
        bot_id: str,
        user_id: int,
        post_type: str,
        title: str,
        content: str | None = None,
        metadata: dict | None = None,
    ) -> Post:
        post = Post(
            bot_id=bot_id,
            user_id=user_id,
            post_type=post_type,
            title=title,
            content=content,
            status="draft",
            metadata_=metadata,
        )
        session.add(post)
        await session.flush()
        return post

    async def get_posts_by_user(
        self,
        session: AsyncSession,
        bot_id: str,
        user_id: int,
        post_type: str | None = None,
    ) -> list[Post]:
        stmt = select(Post).where(
            Post.bot_id == bot_id,
            Post.user_id == user_id,
        )
        if post_type is not None:
            stmt = stmt.where(Post.post_type == post_type)
        result = await session.execute(stmt)
        return list(result.scalars().all())


post_service = PostService()
