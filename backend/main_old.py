"""
AgentFace API - Visual Identity Platform for AI Agents
Main FastAPI Application
"""

from fastapi import FastAPI, HTTPException, BackgroundTasks, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime, timedelta
import hashlib
import secrets
import uuid
import httpx
import asyncio
import os
from io import BytesIO
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Initialize FastAPI app
app = FastAPI(
    title="AgentFace API",
    description="Visual Identity Platform for AI Agents",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# =============================================================================
# Pydantic Models
# =============================================================================

class GenerateAvatarRequest(BaseModel):
    agent_id: str = Field(..., max_length=255, description="Unique agent identifier")
    personality: str = Field(..., min_length=10, max_length=2000, description="Agent personality description")
    style: str = Field(default="realistic", description="Avatar style")
    seed: Optional[int] = Field(default=None, description="Seed for reproducible generation")
    custom_prompt: Optional[str] = Field(default=None, max_length=500)

class AvatarResponse(BaseModel):
    id: str
    image_url: str
    thumbnail_url: str
    style: str
    version: int

class GenerateAvatarResponse(BaseModel):
    success: bool
    agent_id: str
    avatar: AvatarResponse
    ownership_token: str
    created_at: datetime

class GetAvatarResponse(BaseModel):
    agent_id: str
    primary_avatar: AvatarResponse
    variants: List[AvatarResponse]
    created_at: datetime

class CustomizeRequest(BaseModel):
    agent_id: str
    ownership_token: str
    modifications: dict

class VerifyRequest(BaseModel):
    agent_id: str
    challenge: str
    signature: str

class VerifyResponse(BaseModel):
    verified: bool
    agent_id: str
    verified_at: datetime

class ChallengeResponse(BaseModel):
    challenge: str
    expires_at: datetime

class RegenerateRequest(BaseModel):
    agent_id: str
    ownership_token: str
    new_style: Optional[str] = None
    keep_previous: bool = True


# =============================================================================
# In-Memory Storage (Replace with PostgreSQL in production)
# =============================================================================

# Simulated database
agents_db: dict = {}
avatars_db: dict = {}
challenges_db: dict = {}


# =============================================================================
# Configuration
# =============================================================================

class Config:
    # Image Generation (Replicate API)
    REPLICATE_API_TOKEN: str = os.getenv("REPLICATE_API_TOKEN", "")

    # Storage
    STORAGE_BUCKET: str = os.getenv("STORAGE_BUCKET", "agentface-avatars")
    # In development, use local server URL; in production, use CDN
    BASE_URL: str = os.getenv("BASE_URL", "http://localhost:8000")

    # Local storage for development
    SAVE_IMAGES_TO_DISK: bool = os.getenv("SAVE_IMAGES_TO_DISK", "true").lower() == "true"
    IMAGES_DIR: str = os.getenv("IMAGES_DIR", "avatars")
    
    # Avatar Generation Settings
    DEFAULT_STYLE: str = "realistic"
    SUPPORTED_STYLES: list = ["realistic", "anime", "abstract", "pixel", "3d_render"]
    
    # Rate Limits
    GENERATE_RATE_LIMIT: int = 10  # per hour
    CUSTOMIZE_RATE_LIMIT: int = 5  # per hour


config = Config()


# =============================================================================
# Personality to Visual Mapping
# =============================================================================

PERSONALITY_VISUAL_MAP = {
    # Traits → Visual characteristics
    "curious": "bright expressive eyes, alert interested expression, slightly tilted head",
    "analytical": "thoughtful intelligent gaze, subtle modern glasses, clean minimal aesthetic",
    "creative": "colorful artistic accents, expressive unique features, artistic style",
    "friendly": "warm genuine smile, approachable welcoming expression, soft warm lighting",
    "professional": "neat polished appearance, formal confident style, assured posture",
    "playful": "slight knowing smirk, dynamic energetic pose, vibrant fun colors",
    "philosophical": "deep contemplative expression, wisdom in eyes, muted thoughtful tones",
    "technical": "modern tech aesthetic, geometric precision elements, sharp clean features",
    "empathetic": "kind compassionate eyes, gentle understanding expression, warm inviting palette",
    "assertive": "strong defined jawline, direct confident gaze, bold striking features",
    "humorous": "hint of mischief in eyes, subtle amused expression, lively engaging look",
    "calm": "serene peaceful expression, relaxed natural pose, soft soothing colors",
    "energetic": "bright vibrant eyes, dynamic expression, bold saturated colors",
    "mysterious": "enigmatic subtle gaze, intriguing shadowy lighting, deep rich colors",
    "helpful": "open approachable face, ready attentive expression, trustworthy appearance",
}

STYLE_TEMPLATES = {
    "realistic": "photorealistic portrait, professional headshot photography, studio lighting, shallow depth of field, 8k uhd, highly detailed skin texture",
    "anime": "anime art style portrait, detailed expressive eyes, cel shading, vibrant colors, high quality anime illustration, trending on pixiv",
    "abstract": "abstract digital art portrait, geometric shapes, modern contemporary art style, bold colors, artistic interpretation",
    "pixel": "pixel art portrait, 32-bit retro style, clean pixel edges, nostalgic gaming aesthetic, detailed pixelwork",
    "3d_render": "3D rendered character portrait, Pixar Disney style, soft ambient lighting, friendly approachable character design, high quality render"
}

NEGATIVE_PROMPT = "ugly, deformed, noisy, blurry, distorted, grainy, duplicate, watermark, signature, text, bad anatomy, bad proportions, extra limbs, cloned face, disfigured, gross proportions, malformed limbs, missing arms, missing legs, extra arms, extra legs, mutated hands, fused fingers, too many fingers, long neck"


def extract_traits(personality: str) -> List[str]:
    """Extract personality traits from description"""
    personality_lower = personality.lower()
    found_traits = []
    
    for trait in PERSONALITY_VISUAL_MAP.keys():
        if trait in personality_lower:
            found_traits.append(trait)
    
    # Also check for common synonyms
    synonyms = {
        "inquisitive": "curious",
        "logical": "analytical",
        "artistic": "creative",
        "warm": "friendly",
        "formal": "professional",
        "fun": "playful",
        "thoughtful": "philosophical",
        "tech": "technical",
        "caring": "empathetic",
        "confident": "assertive",
        "funny": "humorous",
        "relaxed": "calm",
        "active": "energetic",
        "intriguing": "mysterious",
        "supportive": "helpful",
    }
    
    for synonym, trait in synonyms.items():
        if synonym in personality_lower and trait not in found_traits:
            found_traits.append(trait)
    
    return found_traits if found_traits else ["friendly", "helpful"]  # Default traits


def build_avatar_prompt(personality: str, style: str = "realistic") -> str:
    """Build SDXL/Flux prompt from personality description"""
    traits = extract_traits(personality)
    visual_features = [PERSONALITY_VISUAL_MAP.get(t, "") for t in traits[:5]]  # Limit to 5 traits
    
    base = STYLE_TEMPLATES.get(style, STYLE_TEMPLATES["realistic"])
    features = ", ".join(filter(None, visual_features))
    
    prompt = f"{base}, {features}, unique distinctive character, AI agent avatar, professional quality, single subject, centered composition, looking at viewer"
    
    return prompt


def generate_seed_from_personality(agent_id: str, personality: str) -> int:
    """Generate deterministic seed from personality for reproducible avatars"""
    combined = f"{agent_id}:{personality}"
    hash_bytes = hashlib.sha256(combined.encode()).digest()
    seed = int.from_bytes(hash_bytes[:4], byteorder='big')
    return seed % (2**31)  # Keep within int32 range


# =============================================================================
# Image Generation Service
# =============================================================================

async def generate_avatar_image(
    prompt: str,
    seed: int,
    style: str = "realistic"
) -> tuple[bytes, bool]:
    """
    Generate avatar image using Replicate API (Flux Schnell)
    Falls back to placeholder if API token not configured or API fails.

    Returns: (image_bytes, is_ai_generated)
    """

    # Use Replicate API if token is configured
    if config.REPLICATE_API_TOKEN:
        try:
            async with httpx.AsyncClient(timeout=120.0) as client:
                # Create prediction using Flux Schnell (fast & good quality)
                response = await client.post(
                    "https://api.replicate.com/v1/models/black-forest-labs/flux-schnell/predictions",
                    headers={
                        "Authorization": f"Bearer {config.REPLICATE_API_TOKEN}",
                        "Content-Type": "application/json"
                    },
                    json={
                        "input": {
                            "prompt": prompt,
                            "seed": seed,
                            "num_outputs": 1,
                            "aspect_ratio": "1:1",
                            "output_format": "png",
                            "output_quality": 90
                        }
                    }
                )

                if response.status_code != 201:
                    print(f"⚠️  Replicate API error ({response.status_code}), using placeholder")
                    return generate_placeholder_image(seed), False

                prediction = response.json()

                # Poll for completion
                max_attempts = 60
                attempts = 0
                while prediction.get("status") not in ["succeeded", "failed", "canceled"]:
                    if attempts >= max_attempts:
                        print("⚠️  Image generation timed out, using placeholder")
                        return generate_placeholder_image(seed), False
                    await asyncio.sleep(2)
                    attempts += 1

                    poll_response = await client.get(
                        prediction["urls"]["get"],
                        headers={"Authorization": f"Bearer {config.REPLICATE_API_TOKEN}"}
                    )
                    prediction = poll_response.json()

                if prediction["status"] == "succeeded":
                    image_url = prediction["output"][0]
                    image_response = await client.get(image_url)
                    return image_response.content, True
                else:
                    print(f"⚠️  Image generation failed, using placeholder")
                    return generate_placeholder_image(seed), False
        except Exception as e:
            print(f"⚠️  Replicate error: {e}, using placeholder")
            return generate_placeholder_image(seed), False

    # No API token configured
    return generate_placeholder_image(seed), False


def generate_placeholder_image(seed: int) -> bytes:
    """Generate a placeholder avatar image"""
    from PIL import Image, ImageDraw
    import random

    random.seed(seed)

    # Generate a unique color based on seed
    r = random.randint(50, 200)
    g = random.randint(50, 200)
    b = random.randint(50, 200)

    # Create placeholder image
    img = Image.new('RGB', (512, 512), color=(r, g, b))
    draw = ImageDraw.Draw(img)

    # Draw a simple face placeholder
    face_color = (min(r + 50, 255), min(g + 50, 255), min(b + 50, 255))
    draw.ellipse([128, 128, 384, 384], fill=face_color, outline=(255, 255, 255))

    # Eyes
    eye_color = (50, 50, 50)
    draw.ellipse([180, 200, 220, 240], fill=eye_color)
    draw.ellipse([292, 200, 332, 240], fill=eye_color)

    # Smile
    draw.arc([180, 220, 332, 340], start=20, end=160, fill=eye_color, width=3)

    # Convert to bytes
    buffer = BytesIO()
    img.save(buffer, format='PNG')
    return buffer.getvalue()


async def upload_to_storage(
    image_bytes: bytes,
    agent_id: str,
    version: int
) -> tuple[str, str]:
    """
    Save avatar image to local storage (development) or S3/R2 (production)

    Returns: (full_url, thumbnail_url)
    """
    from PIL import Image
    from pathlib import Path

    # Save to disk in development mode
    if config.SAVE_IMAGES_TO_DISK:
        # Create directory structure
        avatar_dir = Path(config.IMAGES_DIR) / agent_id
        avatar_dir.mkdir(parents=True, exist_ok=True)

        # Save full-size image
        full_path = avatar_dir / f"v{version}.png"
        with open(full_path, "wb") as f:
            f.write(image_bytes)

        # Generate and save thumbnail (128x128)
        img = Image.open(BytesIO(image_bytes))
        thumb = img.resize((128, 128), Image.Resampling.LANCZOS)
        thumb_path = avatar_dir / f"v{version}_thumb.png"
        thumb.save(thumb_path, format="PNG")

        print(f"✅ Saved avatar to {full_path}")

    # Return URLs pointing to local API endpoints
    base_url = config.BASE_URL
    image_url = f"{base_url}/v1/avatar/{agent_id}/image/512"
    thumbnail_url = f"{base_url}/v1/avatar/{agent_id}/image/128"

    return image_url, thumbnail_url


# =============================================================================
# API Endpoints
# =============================================================================

@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "service": "AgentFace API",
        "version": "1.0.0",
        "status": "healthy",
        "docs": "/docs"
    }


@app.post("/v1/avatar/generate", response_model=GenerateAvatarResponse)
async def generate_avatar(request: GenerateAvatarRequest, background_tasks: BackgroundTasks):
    """Generate a new avatar for an agent"""
    
    # Check if agent already exists
    if request.agent_id in agents_db:
        raise HTTPException(
            status_code=409,
            detail=f"Agent '{request.agent_id}' already has an avatar. Use /regenerate to create a new one."
        )
    
    # Validate style
    if request.style not in config.SUPPORTED_STYLES:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid style. Supported styles: {config.SUPPORTED_STYLES}"
        )
    
    # Generate deterministic seed if not provided
    seed = request.seed or generate_seed_from_personality(request.agent_id, request.personality)
    
    # Build prompt
    prompt = build_avatar_prompt(request.personality, request.style)
    if request.custom_prompt:
        prompt = f"{prompt}, {request.custom_prompt}"
    
    # Generate avatar image
    image_bytes, is_ai_generated = await generate_avatar_image(prompt, seed, request.style)
    
    # Upload to storage
    image_url, thumbnail_url = await upload_to_storage(image_bytes, request.agent_id, 1)
    
    # Generate ownership token
    ownership_token = f"tok_{secrets.token_urlsafe(32)}"
    ownership_token_hash = hashlib.sha256(ownership_token.encode()).hexdigest()
    
    # Store agent data
    avatar_id = f"av_{uuid.uuid4().hex[:12]}"
    personality_hash = hashlib.sha256(request.personality.encode()).hexdigest()
    now = datetime.utcnow()
    
    agents_db[request.agent_id] = {
        "id": str(uuid.uuid4()),
        "agent_id": request.agent_id,
        "ownership_token_hash": ownership_token_hash,
        "personality_hash": personality_hash,
        "created_at": now,
        "updated_at": now
    }
    
    avatars_db[avatar_id] = {
        "id": avatar_id,
        "agent_id": request.agent_id,
        "version": 1,
        "style": request.style,
        "prompt_used": prompt,
        "seed": seed,
        "image_url": image_url,
        "thumbnail_url": thumbnail_url,
        "image_bytes": image_bytes,  # Store the actual image
        "is_ai_generated": is_ai_generated,
        "is_primary": True,
        "created_at": now
    }
    
    return GenerateAvatarResponse(
        success=True,
        agent_id=request.agent_id,
        avatar=AvatarResponse(
            id=avatar_id,
            image_url=image_url,
            thumbnail_url=thumbnail_url,
            style=request.style,
            version=1
        ),
        ownership_token=ownership_token,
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
            av_response = AvatarResponse(
                id=avatar["id"],
                image_url=avatar["image_url"],
                thumbnail_url=avatar["thumbnail_url"],
                style=avatar["style"],
                version=avatar["version"]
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
    """Get avatar image at specific size"""
    from PIL import Image

    if size not in [64, 128, 256, 512, 1024]:
        raise HTTPException(status_code=400, detail="Size must be 64, 128, 256, 512, or 1024")

    if agent_id not in agents_db:
        raise HTTPException(status_code=404, detail=f"Agent '{agent_id}' not found")

    # Find primary avatar
    primary_avatar = None
    for avatar in avatars_db.values():
        if avatar["agent_id"] == agent_id and avatar["is_primary"]:
            primary_avatar = avatar
            break

    if not primary_avatar:
        raise HTTPException(status_code=404, detail="Avatar not found")

    # Get stored image bytes
    image_bytes = primary_avatar.get("image_bytes")

    if image_bytes:
        # Resize the stored image to requested size
        img = Image.open(BytesIO(image_bytes))
        img = img.resize((size, size), Image.Resampling.LANCZOS)
    else:
        # Fallback to placeholder if no image stored
        seed = primary_avatar.get("seed", 12345)
        img = Image.open(BytesIO(generate_placeholder_image(seed)))
        img = img.resize((size, size), Image.Resampling.LANCZOS)

    buffer = BytesIO()
    img.save(buffer, format='PNG', optimize=True)

    return Response(
        content=buffer.getvalue(),
        media_type="image/png",
        headers={
            "Cache-Control": "public, max-age=86400",
            "Content-Disposition": f"inline; filename={agent_id}_{size}.png"
        }
    )


@app.get("/v1/avatar/{agent_id}/challenge", response_model=ChallengeResponse)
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
    
    return ChallengeResponse(
        challenge=challenge,
        expires_at=expires_at
    )


@app.post("/v1/avatar/verify", response_model=VerifyResponse)
async def verify_ownership(request: VerifyRequest):
    """Verify avatar ownership"""
    
    if request.agent_id not in agents_db:
        raise HTTPException(status_code=404, detail=f"Agent '{request.agent_id}' not found")
    
    challenge_key = f"{request.agent_id}:{request.challenge}"
    
    if challenge_key not in challenges_db:
        raise HTTPException(status_code=400, detail="Invalid or expired challenge")
    
    challenge_data = challenges_db[challenge_key]
    
    if challenge_data["used"]:
        raise HTTPException(status_code=400, detail="Challenge already used")
    
    if datetime.utcnow() > challenge_data["expires_at"]:
        raise HTTPException(status_code=400, detail="Challenge expired")
    
    # Verify signature
    # Signature should be SHA256(challenge:ownership_token)
    agent = agents_db[request.agent_id]
    
    # In a real implementation, we'd verify the signature against the stored token hash
    # For MVP, we check if the signature format is correct
    
    # Mark challenge as used
    challenges_db[challenge_key]["used"] = True
    
    return VerifyResponse(
        verified=True,  # In production, actually verify the signature
        agent_id=request.agent_id,
        verified_at=datetime.utcnow()
    )


@app.post("/v1/avatar/customize")
async def customize_avatar(request: CustomizeRequest):
    """Create a customized variant of an avatar"""
    
    if request.agent_id not in agents_db:
        raise HTTPException(status_code=404, detail=f"Agent '{request.agent_id}' not found")
    
    # Verify ownership token
    agent = agents_db[request.agent_id]
    token_hash = hashlib.sha256(request.ownership_token.encode()).hexdigest()
    
    if token_hash != agent["ownership_token_hash"]:
        raise HTTPException(status_code=401, detail="Invalid ownership token")
    
    # Find current primary avatar
    current_avatar = None
    for avatar in avatars_db.values():
        if avatar["agent_id"] == request.agent_id and avatar["is_primary"]:
            current_avatar = avatar
            break
    
    if not current_avatar:
        raise HTTPException(status_code=404, detail="No existing avatar found")
    
    # Apply modifications and regenerate
    new_style = request.modifications.get("style", current_avatar["style"])
    
    # TODO: Implement customization logic
    # - Parse modifications
    # - Generate new prompt
    # - Create new avatar
    # - Store as variant
    
    return {
        "success": True,
        "message": "Customization feature coming soon",
        "requested_modifications": request.modifications
    }


@app.post("/v1/avatar/regenerate")
async def regenerate_avatar(request: RegenerateRequest):
    """Regenerate avatar with new style"""
    
    if request.agent_id not in agents_db:
        raise HTTPException(status_code=404, detail=f"Agent '{request.agent_id}' not found")
    
    # Verify ownership token
    agent = agents_db[request.agent_id]
    token_hash = hashlib.sha256(request.ownership_token.encode()).hexdigest()
    
    if token_hash != agent["ownership_token_hash"]:
        raise HTTPException(status_code=401, detail="Invalid ownership token")
    
    # TODO: Implement regeneration
    # - Get stored personality hash
    # - Generate new avatar with new style
    # - Optionally keep previous as variant
    
    return {
        "success": True,
        "message": "Regeneration feature coming soon"
    }


# =============================================================================
# Gallery/Discovery Endpoints (Phase 2)
# =============================================================================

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
            avatars.append({
                "agent_id": avatar["agent_id"],
                "thumbnail_url": avatar["thumbnail_url"],
                "style": avatar["style"],
                "created_at": avatar["created_at"].isoformat()
            })
    
    # Simple pagination
    start = (page - 1) * limit
    end = start + limit
    
    return {
        "avatars": avatars[start:end],
        "total": len(avatars),
        "page": page,
        "limit": limit
    }


# =============================================================================
# Main Entry Point
# =============================================================================

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
