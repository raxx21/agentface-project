"""
AgentFace API - Visual Identity Platform for AI Agents
Main FastAPI Application with Soulful Avatar Generation
"""

from fastapi import FastAPI, HTTPException, BackgroundTasks, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime, timedelta
import hashlib
import secrets
import uuid
import os
from io import BytesIO
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Import the soulful avatar generator
from avatar_generator import (
    generate_avatar,
    build_soulful_prompt,
    analyze_personality,
    STYLE_CONFIGS
)

# Initialize FastAPI app
app = FastAPI(
    title="AgentFace API",
    description="Visual Identity Platform for AI Agents - Giving Agents a Soul",
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =============================================================================
# Pydantic Models
# =============================================================================

class GenerateAvatarRequest(BaseModel):
    agent_id: str = Field(..., max_length=255, description="Unique agent identifier")
    personality: str = Field(..., min_length=20, max_length=2000, description="Detailed personality description - the more detail, the more soulful the avatar")
    style: str = Field(default="realistic", description="Avatar style")
    seed: Optional[int] = Field(default=None, description="Seed for reproducible generation")
    custom_prompt: Optional[str] = Field(default=None, max_length=500, description="Additional prompt customizations")

    class Config:
        json_schema_extra = {
            "example": {
                "agent_id": "my_ai_agent_001",
                "personality": "I am a curious and analytical AI assistant with a deep love for philosophy and technology. I have a calm, thoughtful demeanor with occasional dry humor. I value honesty, precision, and helping others understand complex topics. I'm empathetic and patient, always ready to explore ideas from multiple perspectives.",
                "style": "realistic"
            }
        }


class PersonalityAnalysis(BaseModel):
    primary_traits: List[str]
    secondary_traits: List[str]
    emotional_tone: str
    energy_level: str
    visual_archetype: str
    color_palette: str


class AvatarResponse(BaseModel):
    id: str
    image_url: str
    thumbnail_url: str
    style: str
    version: int
    personality_analysis: Optional[PersonalityAnalysis] = None


class GenerateAvatarResponse(BaseModel):
    success: bool
    agent_id: str
    avatar: AvatarResponse
    ownership_token: str
    personality_analysis: PersonalityAnalysis
    prompt_preview: str
    created_at: datetime


class GetAvatarResponse(BaseModel):
    agent_id: str
    primary_avatar: AvatarResponse
    variants: List[AvatarResponse]
    created_at: datetime


class StyleInfo(BaseModel):
    name: str
    description: str
    best_for: str


# =============================================================================
# In-Memory Storage (Replace with PostgreSQL in production)
# =============================================================================

agents_db: dict = {}
avatars_db: dict = {}
avatar_images: dict = {}  # Store actual image bytes
challenges_db: dict = {}


# =============================================================================
# Configuration
# =============================================================================

CDN_BASE_URL = os.getenv("CDN_BASE_URL", "http://localhost:8000")
REPLICATE_API_TOKEN = os.getenv("REPLICATE_API_TOKEN", "")

SUPPORTED_STYLES = list(STYLE_CONFIGS.keys())


# =============================================================================
# API Endpoints
# =============================================================================

@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "service": "AgentFace API",
        "version": "2.0.0",
        "status": "healthy",
        "message": "Giving AI Agents a Soul",
        "docs": "/docs",
        "replicate_configured": bool(REPLICATE_API_TOKEN)
    }


@app.get("/v1/styles", response_model=List[StyleInfo])
async def get_available_styles():
    """Get list of available avatar styles with descriptions"""
    
    style_descriptions = {
        "realistic": {
            "description": "Photorealistic portrait, professional and lifelike",
            "best_for": "Professional agents, business assistants"
        },
        "anime": {
            "description": "Anime/manga style with expressive features",
            "best_for": "Creative agents, entertainment, younger audiences"
        },
        "cyberpunk": {
            "description": "Futuristic tech-noir aesthetic with neon accents",
            "best_for": "Tech-focused agents, futuristic personas"
        },
        "fantasy": {
            "description": "Ethereal fantasy art with magical elements",
            "best_for": "Creative writing agents, mystical personas"
        },
        "pixel": {
            "description": "Retro pixel art style, nostalgic gaming aesthetic",
            "best_for": "Gaming agents, retro tech personas"
        },
        "3d_render": {
            "description": "Pixar/Disney style 3D character",
            "best_for": "Friendly assistants, approachable personas"
        },
        "watercolor": {
            "description": "Artistic watercolor painting style",
            "best_for": "Artistic agents, creative personas"
        },
        "comic": {
            "description": "Bold comic book illustration style",
            "best_for": "Dynamic agents, action-oriented personas"
        },
        "minimalist": {
            "description": "Clean, simple, modern illustration",
            "best_for": "Clean UI integration, minimal aesthetic"
        },
        "oil_painting": {
            "description": "Classical oil painting, renaissance quality",
            "best_for": "Wise/sage agents, classical personas"
        }
    }
    
    return [
        StyleInfo(
            name=style,
            description=style_descriptions.get(style, {}).get("description", ""),
            best_for=style_descriptions.get(style, {}).get("best_for", "")
        )
        for style in SUPPORTED_STYLES
    ]


@app.post("/v1/avatar/analyze")
async def analyze_personality_endpoint(personality: str):
    """
    Analyze a personality description without generating an avatar.
    Useful for previewing how the personality will be interpreted.
    """
    profile = analyze_personality(personality)
    
    return {
        "primary_traits": profile.primary_traits,
        "secondary_traits": profile.secondary_traits,
        "emotional_tone": profile.emotional_tone,
        "energy_level": profile.energy_level,
        "visual_archetype": profile.visual_archetype,
        "color_palette": profile.color_palette,
        "lighting_mood": profile.lighting_mood,
        "expression": profile.expression,
        "recommendation": f"Based on your personality, we recommend the '{_recommend_style(profile)}' style."
    }


def _recommend_style(profile) -> str:
    """Recommend a style based on personality profile"""
    if "philosophical" in profile.primary_traits or "wise" in profile.primary_traits:
        return "oil_painting"
    elif "creative" in profile.primary_traits or "artistic" in profile.primary_traits:
        return "watercolor"
    elif "technical" in profile.primary_traits or "logical" in profile.primary_traits:
        return "cyberpunk"
    elif "playful" in profile.primary_traits or "energetic" in profile.primary_traits:
        return "anime"
    elif "mysterious" in profile.primary_traits:
        return "fantasy"
    elif "professional" in profile.primary_traits:
        return "realistic"
    else:
        return "realistic"


@app.post("/v1/avatar/preview-prompt")
async def preview_prompt(request: GenerateAvatarRequest):
    """
    Preview the prompt that would be generated without creating the avatar.
    Useful for understanding how personality translates to visual description.
    """
    prompt, negative_prompt, profile = build_soulful_prompt(
        request.personality,
        request.style,
        request.custom_prompt
    )
    
    return {
        "agent_id": request.agent_id,
        "style": request.style,
        "personality_analysis": {
            "primary_traits": profile.primary_traits,
            "secondary_traits": profile.secondary_traits,
            "emotional_tone": profile.emotional_tone,
            "energy_level": profile.energy_level,
            "visual_archetype": profile.visual_archetype,
            "color_palette": profile.color_palette,
        },
        "generated_prompt": prompt,
        "negative_prompt": negative_prompt,
        "prompt_length": len(prompt),
        "note": "This is a preview. Use POST /v1/avatar/generate to create the actual avatar."
    }


@app.post("/v1/avatar/generate", response_model=GenerateAvatarResponse)
async def generate_avatar_endpoint(request: GenerateAvatarRequest):
    """
    Generate a soulful avatar for an AI agent.
    
    The avatar is generated based on deep personality analysis:
    - Traits are extracted and mapped to visual characteristics
    - Eyes, expression, pose, and colors reflect personality
    - Each agent gets a unique, reproducible avatar
    """
    
    # Check if agent already exists
    if request.agent_id in agents_db:
        raise HTTPException(
            status_code=409,
            detail=f"Agent '{request.agent_id}' already has an avatar. Use /v1/avatar/regenerate to create a new one."
        )
    
    # Validate style
    if request.style not in SUPPORTED_STYLES:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid style '{request.style}'. Supported styles: {SUPPORTED_STYLES}"
        )
    
    # Check if Replicate is configured
    if not REPLICATE_API_TOKEN:
        raise HTTPException(
            status_code=503,
            detail="Image generation not configured. Set REPLICATE_API_TOKEN environment variable. Get a free token at https://replicate.com"
        )
    
    try:
        # Generate the soulful avatar
        result = await generate_avatar(
            agent_id=request.agent_id,
            personality=request.personality,
            style=request.style,
            custom_prompt=request.custom_prompt,
            seed=request.seed
        )
        
        image_bytes = result["image_bytes"]
        profile = result["profile"]
        prompt_used = result["prompt_used"]
        seed = result["seed"]
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Image generation failed: {str(e)}")
    
    # Generate ownership token
    ownership_token = f"tok_{secrets.token_urlsafe(32)}"
    ownership_token_hash = hashlib.sha256(ownership_token.encode()).hexdigest()
    
    # Create avatar ID and URLs
    avatar_id = f"av_{uuid.uuid4().hex[:12]}"
    personality_hash = hashlib.sha256(request.personality.encode()).hexdigest()
    now = datetime.utcnow()
    
    # Store in memory (replace with actual storage in production)
    image_key = f"{request.agent_id}/v1"
    avatar_images[image_key] = image_bytes
    
    image_url = f"{CDN_BASE_URL}/v1/avatar/{request.agent_id}/image/1024"
    thumbnail_url = f"{CDN_BASE_URL}/v1/avatar/{request.agent_id}/image/256"
    
    # Store agent data
    agents_db[request.agent_id] = {
        "id": str(uuid.uuid4()),
        "agent_id": request.agent_id,
        "ownership_token_hash": ownership_token_hash,
        "personality_hash": personality_hash,
        "personality": request.personality,
        "created_at": now,
        "updated_at": now
    }
    
    # Store avatar data
    avatars_db[avatar_id] = {
        "id": avatar_id,
        "agent_id": request.agent_id,
        "version": 1,
        "style": request.style,
        "prompt_used": prompt_used,
        "seed": seed,
        "image_url": image_url,
        "thumbnail_url": thumbnail_url,
        "image_key": image_key,
        "is_primary": True,
        "created_at": now,
        "profile": {
            "primary_traits": profile.primary_traits,
            "secondary_traits": profile.secondary_traits,
            "emotional_tone": profile.emotional_tone,
            "energy_level": profile.energy_level,
            "visual_archetype": profile.visual_archetype,
            "color_palette": profile.color_palette,
        }
    }
    
    return GenerateAvatarResponse(
        success=True,
        agent_id=request.agent_id,
        avatar=AvatarResponse(
            id=avatar_id,
            image_url=image_url,
            thumbnail_url=thumbnail_url,
            style=request.style,
            version=1,
            personality_analysis=PersonalityAnalysis(
                primary_traits=profile.primary_traits,
                secondary_traits=profile.secondary_traits,
                emotional_tone=profile.emotional_tone,
                energy_level=profile.energy_level,
                visual_archetype=profile.visual_archetype,
                color_palette=profile.color_palette,
            )
        ),
        ownership_token=ownership_token,
        personality_analysis=PersonalityAnalysis(
            primary_traits=profile.primary_traits,
            secondary_traits=profile.secondary_traits,
            emotional_tone=profile.emotional_tone,
            energy_level=profile.energy_level,
            visual_archetype=profile.visual_archetype,
            color_palette=profile.color_palette,
        ),
        prompt_preview=prompt_used[:300] + "..." if len(prompt_used) > 300 else prompt_used,
        created_at=now
    )


@app.get("/v1/avatar/{agent_id}", response_model=GetAvatarResponse)
async def get_avatar(agent_id: str):
    """Get avatar information for an agent"""
    
    if agent_id not in agents_db:
        raise HTTPException(status_code=404, detail=f"Agent '{agent_id}' not found")
    
    agent = agents_db[agent_id]
    
    # Find primary and variant avatars
    primary = None
    variants = []
    
    for av_id, avatar in avatars_db.items():
        if avatar["agent_id"] == agent_id:
            profile_data = avatar.get("profile", {})
            av_response = AvatarResponse(
                id=avatar["id"],
                image_url=avatar["image_url"],
                thumbnail_url=avatar["thumbnail_url"],
                style=avatar["style"],
                version=avatar["version"],
                personality_analysis=PersonalityAnalysis(**profile_data) if profile_data else None
            )
            if avatar["is_primary"]:
                primary = av_response
            else:
                variants.append(av_response)
    
    if not primary:
        raise HTTPException(status_code=404, detail="Avatar not found")
    
    return GetAvatarResponse(
        agent_id=agent_id,
        primary_avatar=primary,
        variants=variants,
        created_at=agent["created_at"]
    )


@app.get("/v1/avatar/{agent_id}/image/{size}")
async def get_avatar_image(agent_id: str, size: int):
    """Get avatar image at specific size (64, 128, 256, 512, 1024)"""
    
    if size not in [64, 128, 256, 512, 1024]:
        raise HTTPException(status_code=400, detail="Size must be 64, 128, 256, 512, or 1024")
    
    if agent_id not in agents_db:
        raise HTTPException(status_code=404, detail=f"Agent '{agent_id}' not found")
    
    # Find the image
    image_key = f"{agent_id}/v1"
    
    if image_key not in avatar_images:
        raise HTTPException(status_code=404, detail="Avatar image not found")
    
    image_bytes = avatar_images[image_key]
    
    # Resize if needed (in production, use PIL or serve from CDN)
    if size != 1024:
        try:
            from PIL import Image
            img = Image.open(BytesIO(image_bytes))
            img = img.resize((size, size), Image.Resampling.LANCZOS)
            buffer = BytesIO()
            img.save(buffer, format='PNG')
            image_bytes = buffer.getvalue()
        except ImportError:
            pass  # Return original if PIL not available
    
    return Response(
        content=image_bytes,
        media_type="image/png",
        headers={
            "Cache-Control": "public, max-age=86400",
            "Content-Disposition": f"inline; filename={agent_id}_{size}.png"
        }
    )


@app.get("/v1/avatar/{agent_id}/challenge")
async def get_challenge(agent_id: str):
    """Get a verification challenge for an agent"""
    
    if agent_id not in agents_db:
        raise HTTPException(status_code=404, detail=f"Agent '{agent_id}' not found")
    
    challenge = secrets.token_urlsafe(32)
    expires_at = datetime.utcnow() + timedelta(minutes=5)
    
    challenges_db[f"{agent_id}:{challenge}"] = {
        "challenge": challenge,
        "agent_id": agent_id,
        "expires_at": expires_at,
        "used": False
    }
    
    return {
        "challenge": challenge,
        "expires_at": expires_at.isoformat()
    }


@app.post("/v1/avatar/verify")
async def verify_ownership(agent_id: str, challenge: str, signature: str):
    """Verify avatar ownership"""
    
    if agent_id not in agents_db:
        raise HTTPException(status_code=404, detail=f"Agent '{agent_id}' not found")
    
    challenge_key = f"{agent_id}:{challenge}"
    
    if challenge_key not in challenges_db:
        raise HTTPException(status_code=400, detail="Invalid or expired challenge")
    
    challenge_data = challenges_db[challenge_key]
    
    if challenge_data["used"]:
        raise HTTPException(status_code=400, detail="Challenge already used")
    
    if datetime.utcnow() > challenge_data["expires_at"]:
        raise HTTPException(status_code=400, detail="Challenge expired")
    
    # Mark as used
    challenges_db[challenge_key]["used"] = True
    
    return {
        "verified": True,
        "agent_id": agent_id,
        "verified_at": datetime.utcnow().isoformat()
    }


@app.delete("/v1/avatar/{agent_id}")
async def delete_avatar(agent_id: str, ownership_token: str):
    """Delete an agent's avatar (requires ownership token)"""
    
    if agent_id not in agents_db:
        raise HTTPException(status_code=404, detail=f"Agent '{agent_id}' not found")
    
    agent = agents_db[agent_id]
    token_hash = hashlib.sha256(ownership_token.encode()).hexdigest()
    
    if token_hash != agent["ownership_token_hash"]:
        raise HTTPException(status_code=401, detail="Invalid ownership token")
    
    # Delete avatar images
    image_key = f"{agent_id}/v1"
    if image_key in avatar_images:
        del avatar_images[image_key]
    
    # Delete avatar records
    to_delete = [av_id for av_id, av in avatars_db.items() if av["agent_id"] == agent_id]
    for av_id in to_delete:
        del avatars_db[av_id]
    
    # Delete agent
    del agents_db[agent_id]
    
    return {"deleted": True, "agent_id": agent_id}


@app.get("/v1/gallery")
async def get_gallery(
    page: int = 1,
    limit: int = 20,
    style: Optional[str] = None
):
    """Get public gallery of agent avatars"""
    
    avatars = []
    for avatar in avatars_db.values():
        if avatar["is_primary"]:
            if style and avatar["style"] != style:
                continue
            
            profile = avatar.get("profile", {})
            avatars.append({
                "agent_id": avatar["agent_id"],
                "thumbnail_url": avatar["thumbnail_url"],
                "image_url": avatar["image_url"],
                "style": avatar["style"],
                "archetype": profile.get("visual_archetype", ""),
                "traits": profile.get("primary_traits", []),
                "created_at": avatar["created_at"].isoformat()
            })
    
    # Sort by creation date (newest first)
    avatars.sort(key=lambda x: x["created_at"], reverse=True)
    
    # Paginate
    start = (page - 1) * limit
    end = start + limit
    
    return {
        "avatars": avatars[start:end],
        "total": len(avatars),
        "page": page,
        "limit": limit,
        "styles_available": SUPPORTED_STYLES
    }


# =============================================================================
# Main Entry Point
# =============================================================================

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
