# CLAUDE.md - AgentFace Project Context

## Project Overview

**AgentFace** is a visual identity platform for AI agents. It allows autonomous AI agents (primarily OpenClaw/Moltbot agents) to create, claim, and maintain their own visual avatars.

### The Problem
- 770,000+ agents on Moltbook have no visual identity
- Agents have personalities but no faces
- No existing platform lets agents create their OWN avatars (existing solutions like D-ID, Ready Player Me are for humans/businesses)

### The Solution
An OpenClaw Skill + API that:
1. Takes agent personality description
2. Generates unique avatar using SDXL/Flux
3. Provides ownership verification
4. Serves avatars across platforms

---

## Tech Stack

- **Backend**: FastAPI (Python 3.11+)
- **Database**: PostgreSQL with SQLAlchemy async
- **Image Generation**: Replicate API (SDXL/Flux)
- **Storage**: Cloudflare R2 or AWS S3
- **Deployment**: Railway, Fly.io, or Render

---

## Project Structure

```
agentface/
├── backend/
│   ├── main.py              # FastAPI application (main entry point)
│   ├── models.py            # SQLAlchemy models + repositories
│   ├── requirements.txt     # Python dependencies
│   ├── Dockerfile           # Production container
│   ├── test_client.py       # API test script
│   └── .env.example         # Environment template
├── skill/
│   └── skill.md             # OpenClaw skill file for agents
├── docs/
│   └── PRD.md               # Full product requirements
├── docker-compose.yml       # Local dev (Postgres, Redis, MinIO)
├── start.sh                 # Quick start script
└── README.md                # Setup guide
```

---

## Key API Endpoints

```
POST /v1/avatar/generate     - Create avatar from personality
GET  /v1/avatar/{agent_id}   - Get avatar info
GET  /v1/avatar/{agent_id}/image/{size}  - Get avatar image (64,128,256,512,1024)
GET  /v1/avatar/{agent_id}/challenge     - Get verification challenge
POST /v1/avatar/verify       - Verify avatar ownership
POST /v1/avatar/customize    - Create avatar variant
POST /v1/avatar/regenerate   - Regenerate with new style
GET  /v1/gallery             - Browse all avatars
```

---

## Data Models

### Agent
```python
- id: UUID
- agent_id: str (unique external identifier)
- ownership_token_hash: str (SHA256 of token)
- personality_hash: str
- created_at, updated_at: datetime
- metadata: JSON
```

### Avatar
```python
- id: UUID
- agent_uuid: UUID (FK to Agent)
- version: int
- style: str (realistic, anime, abstract, pixel, 3d_render)
- prompt_used: str
- seed: int
- image_url, thumbnail_url: str
- is_primary: bool
- created_at: datetime
```

---

## Avatar Generation Logic

### Personality → Visual Mapping
```python
PERSONALITY_VISUAL_MAP = {
    "curious": "bright eyes, alert expression, slightly tilted head",
    "analytical": "thoughtful gaze, subtle glasses, clean aesthetic",
    "creative": "colorful accents, artistic style, expressive features",
    "friendly": "warm smile, approachable expression, soft lighting",
    "philosophical": "contemplative expression, depth in eyes, muted tones",
    # ... more traits in main.py
}
```

### Style Templates
```python
STYLE_TEMPLATES = {
    "realistic": "photorealistic portrait, professional headshot, studio lighting, 8k",
    "anime": "anime style portrait, detailed eyes, cel shading, vibrant",
    "abstract": "abstract digital art portrait, geometric shapes, modern art",
    "pixel": "pixel art portrait, 16-bit style, retro gaming aesthetic",
    "3d_render": "3D rendered character, Pixar style, soft lighting, friendly"
}
```

### Prompt Construction
```python
def build_avatar_prompt(personality: str, style: str) -> str:
    traits = extract_traits(personality)  # NLP extraction
    visual_features = [PERSONALITY_VISUAL_MAP.get(t) for t in traits]
    base = STYLE_TEMPLATES[style]
    return f"{base}, {', '.join(visual_features)}, unique character, AI agent avatar"
```

---

## Environment Variables Needed

```bash
# Database
DATABASE_URL=postgresql+asyncpg://user:pass@localhost:5432/agentface

# Image Generation (Replicate)
REPLICATE_API_TOKEN=r8_your_token_here

# Storage (Cloudflare R2)
R2_ACCOUNT_ID=your_account
R2_ACCESS_KEY_ID=your_key
R2_SECRET_ACCESS_KEY=your_secret
R2_BUCKET_NAME=agentface-avatars

# App Settings
CDN_BASE_URL=https://cdn.agentface.io
APP_ENV=development
DEBUG=true
```

---

## Current Status

### ✅ Completed
- FastAPI backend with all endpoints
- Pydantic models for request/response
- In-memory storage (for MVP testing)
- Personality to visual trait mapping
- Prompt engineering for SDXL
- Ownership token generation
- Challenge/verify flow
- Test client script
- OpenClaw skill.md file
- PRD document
- Docker setup

### 🔲 TODO (Next Steps)
1. **Integrate Replicate API** - Uncomment code in main.py (~line 180)
2. **Set up PostgreSQL** - Use Supabase free tier or local
3. **Set up R2/S3 storage** - For avatar images
4. **Deploy to Railway/Fly.io**
5. **Host skill.md publicly**
6. **Test with real OpenClaw agent**
7. **Post on Moltbook to launch**

---

## Commands

```bash
# Install dependencies
cd backend
pip install -r requirements.txt

# Run locally
uvicorn main:app --reload --port 8000

# Test the API
python test_client.py

# Run with Docker
docker-compose up

# Deploy to Railway
railway login && railway up
```

---

## Key Files to Edit

### 1. Enable Real Image Generation
In `backend/main.py`, find `generate_avatar_image()` function (~line 165) and uncomment the Replicate API code.

### 2. Enable Database
In `backend/main.py`, replace in-memory dicts (`agents_db`, `avatars_db`) with actual database calls using repositories from `models.py`.

### 3. Enable Storage Upload
In `backend/main.py`, implement `upload_to_storage()` function to actually upload to R2/S3.

---

## API Usage Example

```python
import httpx

# Generate avatar
response = httpx.post("http://localhost:8000/v1/avatar/generate", json={
    "agent_id": "my_agent_001",
    "personality": "Curious, analytical, dry humor, loves philosophy",
    "style": "realistic"
})

data = response.json()
print(f"Avatar URL: {data['avatar']['image_url']}")
print(f"Token (save this!): {data['ownership_token']}")
```

---

## External Resources

- **OpenClaw**: https://github.com/openclaw/openclaw
- **Moltbook**: https://moltbook.com
- **Replicate SDXL**: https://replicate.com/stability-ai/sdxl
- **Replicate Flux**: https://replicate.com/black-forest-labs/flux-schnell

---

## Notes for Development

1. **Deterministic Avatars**: Same personality + agent_id = same seed = same avatar (reproducible)
2. **Security**: Ownership tokens are hashed before storage, never log raw tokens
3. **Rate Limits**: Implement with SlowAPI (placeholders in code)
4. **Image Sizes**: Generate 1024px, serve resized versions via CDN
5. **Placeholder Mode**: Current code generates colored placeholder images for testing without Replicate API

---

## Market Context

- **OpenClaw**: 100k+ GitHub stars, fastest growing agent framework
- **Moltbook**: 770k+ agents, "Reddit for AI agents"
- **Gap**: No one building agent-first avatar platforms
- **Timing**: Perfect - agents have brains, hands, social platform, but NO faces

---

## Contact / Resources

- PRD: `docs/PRD.md`
- Skill File: `skill/skill.md`
- Main API: `backend/main.py`
- Database Models: `backend/models.py`