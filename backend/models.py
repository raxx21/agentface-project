"""
AgentFace Database Models
SQLAlchemy models for PostgreSQL
"""

from sqlalchemy import Column, String, Integer, Boolean, DateTime, ForeignKey, Text, BigInteger, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship, declarative_base
from sqlalchemy.sql import func
import uuid

Base = declarative_base()


class Agent(Base):
    """Agent registry - stores agent identity information"""
    
    __tablename__ = "agents"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    agent_id = Column(String(255), unique=True, nullable=False, index=True)
    ownership_token_hash = Column(String(512), nullable=False)
    personality_hash = Column(String(64), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    metadata_ = Column("metadata", JSON, default={})
    
    # Relationships
    avatars = relationship("Avatar", back_populates="agent", cascade="all, delete-orphan")
    verifications = relationship("Verification", back_populates="agent", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Agent(agent_id='{self.agent_id}')>"


class Avatar(Base):
    """Avatar storage - stores generated avatar information"""
    
    __tablename__ = "avatars"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    agent_uuid = Column(UUID(as_uuid=True), ForeignKey("agents.id"), nullable=False)
    version = Column(Integer, default=1)
    style = Column(String(50), default="realistic")
    prompt_used = Column(Text)
    seed = Column(BigInteger)
    image_url = Column(String(512), nullable=False)
    thumbnail_url = Column(String(512))
    model_3d_url = Column(String(512))  # Phase 3
    is_primary = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    metadata_ = Column("metadata", JSON, default={})
    
    # Relationships
    agent = relationship("Agent", back_populates="avatars")
    
    def __repr__(self):
        return f"<Avatar(agent='{self.agent_uuid}', version={self.version}, style='{self.style}')>"


class Verification(Base):
    """Verification challenges for proving ownership"""
    
    __tablename__ = "verifications"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    agent_uuid = Column(UUID(as_uuid=True), ForeignKey("agents.id"), nullable=False)
    challenge = Column(String(64), nullable=False, index=True)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    verified = Column(Boolean, default=False)
    verifier_platform = Column(String(100))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    agent = relationship("Agent", back_populates="verifications")
    
    def __repr__(self):
        return f"<Verification(agent='{self.agent_uuid}', verified={self.verified})>"


class RateLimit(Base):
    """Rate limiting tracking"""
    
    __tablename__ = "rate_limits"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    agent_id = Column(String(255), nullable=False, index=True)
    endpoint = Column(String(100), nullable=False)
    request_count = Column(Integer, default=0)
    window_start = Column(DateTime(timezone=True), server_default=func.now())
    
    def __repr__(self):
        return f"<RateLimit(agent='{self.agent_id}', endpoint='{self.endpoint}', count={self.request_count})>"


# ============================================================================
# Database Connection and Session Management
# ============================================================================

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
import os

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+asyncpg://user:password@localhost:5432/agentface"
)

# For async operations
engine = create_async_engine(DATABASE_URL, echo=True)
AsyncSessionLocal = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


async def get_db():
    """Dependency for getting database sessions"""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()


async def init_db():
    """Initialize database tables"""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


# ============================================================================
# Database Operations (CRUD)
# ============================================================================

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional
import hashlib


class AgentRepository:
    """Repository for Agent operations"""
    
    def __init__(self, session: AsyncSession):
        self.session = session
    
    async def create(
        self,
        agent_id: str,
        ownership_token: str,
        personality: str
    ) -> Agent:
        """Create a new agent"""
        token_hash = hashlib.sha256(ownership_token.encode()).hexdigest()
        personality_hash = hashlib.sha256(personality.encode()).hexdigest()
        
        agent = Agent(
            agent_id=agent_id,
            ownership_token_hash=token_hash,
            personality_hash=personality_hash
        )
        
        self.session.add(agent)
        await self.session.commit()
        await self.session.refresh(agent)
        
        return agent
    
    async def get_by_agent_id(self, agent_id: str) -> Optional[Agent]:
        """Get agent by external agent_id"""
        result = await self.session.execute(
            select(Agent).where(Agent.agent_id == agent_id)
        )
        return result.scalar_one_or_none()
    
    async def verify_token(self, agent_id: str, token: str) -> bool:
        """Verify ownership token"""
        agent = await self.get_by_agent_id(agent_id)
        if not agent:
            return False
        
        token_hash = hashlib.sha256(token.encode()).hexdigest()
        return agent.ownership_token_hash == token_hash
    
    async def exists(self, agent_id: str) -> bool:
        """Check if agent exists"""
        agent = await self.get_by_agent_id(agent_id)
        return agent is not None


class AvatarRepository:
    """Repository for Avatar operations"""
    
    def __init__(self, session: AsyncSession):
        self.session = session
    
    async def create(
        self,
        agent_uuid: uuid.UUID,
        style: str,
        prompt: str,
        seed: int,
        image_url: str,
        thumbnail_url: str,
        is_primary: bool = True
    ) -> Avatar:
        """Create a new avatar"""
        
        # If this is primary, unset any existing primary
        if is_primary:
            existing = await self.session.execute(
                select(Avatar).where(
                    Avatar.agent_uuid == agent_uuid,
                    Avatar.is_primary == True
                )
            )
            for avatar in existing.scalars():
                avatar.is_primary = False
        
        # Get next version number
        result = await self.session.execute(
            select(func.max(Avatar.version)).where(Avatar.agent_uuid == agent_uuid)
        )
        max_version = result.scalar() or 0
        
        avatar = Avatar(
            agent_uuid=agent_uuid,
            version=max_version + 1,
            style=style,
            prompt_used=prompt,
            seed=seed,
            image_url=image_url,
            thumbnail_url=thumbnail_url,
            is_primary=is_primary
        )
        
        self.session.add(avatar)
        await self.session.commit()
        await self.session.refresh(avatar)
        
        return avatar
    
    async def get_primary(self, agent_uuid: uuid.UUID) -> Optional[Avatar]:
        """Get primary avatar for an agent"""
        result = await self.session.execute(
            select(Avatar).where(
                Avatar.agent_uuid == agent_uuid,
                Avatar.is_primary == True
            )
        )
        return result.scalar_one_or_none()
    
    async def get_all_for_agent(self, agent_uuid: uuid.UUID) -> list[Avatar]:
        """Get all avatars for an agent"""
        result = await self.session.execute(
            select(Avatar).where(Avatar.agent_uuid == agent_uuid).order_by(Avatar.version.desc())
        )
        return list(result.scalars().all())
    
    async def get_gallery(
        self,
        limit: int = 20,
        offset: int = 0,
        style: Optional[str] = None
    ) -> list[Avatar]:
        """Get avatars for public gallery"""
        query = select(Avatar).where(Avatar.is_primary == True)
        
        if style:
            query = query.where(Avatar.style == style)
        
        query = query.order_by(Avatar.created_at.desc()).limit(limit).offset(offset)
        
        result = await self.session.execute(query)
        return list(result.scalars().all())


class VerificationRepository:
    """Repository for Verification operations"""
    
    def __init__(self, session: AsyncSession):
        self.session = session
    
    async def create_challenge(
        self,
        agent_uuid: uuid.UUID,
        challenge: str,
        expires_at
    ) -> Verification:
        """Create a verification challenge"""
        verification = Verification(
            agent_uuid=agent_uuid,
            challenge=challenge,
            expires_at=expires_at
        )
        
        self.session.add(verification)
        await self.session.commit()
        await self.session.refresh(verification)
        
        return verification
    
    async def get_challenge(
        self,
        agent_uuid: uuid.UUID,
        challenge: str
    ) -> Optional[Verification]:
        """Get a verification challenge"""
        result = await self.session.execute(
            select(Verification).where(
                Verification.agent_uuid == agent_uuid,
                Verification.challenge == challenge
            )
        )
        return result.scalar_one_or_none()
    
    async def mark_verified(
        self,
        verification: Verification,
        platform: Optional[str] = None
    ) -> Verification:
        """Mark a challenge as verified"""
        verification.verified = True
        verification.verifier_platform = platform
        
        await self.session.commit()
        await self.session.refresh(verification)
        
        return verification
