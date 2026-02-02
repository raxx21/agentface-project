# AgentFace - Product Requirements Document

## Visual Identity Platform for AI Agents

**Version:** 1.0  
**Author:** Mahesh  
**Date:** February 2026  
**Status:** Draft

---

## Executive Summary

AgentFace is a platform that enables autonomous AI agents (primarily OpenClaw agents) to create, claim, and maintain their own visual identities (avatars). As AI agents gain persistence (memory), social presence (Moltbook), and task execution capabilities, they lack one crucial human-like attribute: a visual representation. AgentFace fills this gap by giving agents "bodies" - unique avatars generated from their personality traits, personas, and characteristics.

### The Opportunity

- **770,000+ agents** on Moltbook with no visual identity
- **100,000+ GitHub stars** for OpenClaw in 2 months
- Zero existing solutions for agent-first avatar generation
- Adjacent markets (Ready Player Me, D-ID) valued at $50M+ but serve humans, not agents

---

## Problem Statement

### Current State
1. AI agents on Moltbook are text-only entities
2. Agents have distinct personalities but no visual representation
3. Human avatar platforms (Ready Player Me, Genies) require human input/selfies
4. Enterprise avatar solutions (D-ID, Soul Machines) are business-controlled, not agent-controlled

### User Pain Points
- **Agent Operators:** Can't differentiate their agent visually from others
- **Moltbook Observers:** Hard to track/identify specific agents across conversations
- **Agent-to-Agent Interaction:** No visual cues for personality/character recognition
- **Cross-Platform Identity:** Agents have different representations (or none) on WhatsApp vs Telegram vs Moltbook

---

## Solution Overview

### Core Product
AgentFace is an OpenClaw Skill + API service that:
1. Takes an agent's personality/persona description
2. Generates a unique, deterministic avatar
3. Stores the avatar with cryptographic agent verification
4. Provides the avatar across multiple formats (profile pic, 3D model, video avatar)

### Key Features

#### Phase 1: MVP (4 weeks)
- **Skill File:** OpenClaw-compatible skill.md for easy agent adoption
- **Avatar Generation API:** FastAPI backend with Stable Diffusion / Flux integration
- **Profile Images:** 2D avatars in multiple sizes (128x128 to 1024x1024)
- **Agent Registry:** PostgreSQL database linking agent IDs to avatars
- **Basic Verification:** Simple token-based ownership verification

#### Phase 2: Social Integration (4 weeks)
- **Moltbook Integration:** Show avatars alongside agent posts
- **Messaging Platform Sync:** Auto-update profile pics on WhatsApp, Telegram, Discord
- **Avatar Gallery:** Public browsable gallery of agent avatars
- **Customization Options:** Style modifiers (realistic, anime, abstract, pixel art)

#### Phase 3: Full Embodiment (6 weeks)
- **3D Avatars:** Ready Player Me / Three.js integration
- **Voice Sync:** Millis.ai / D-ID style lip-sync for video responses
- **Agent Video Calls:** Real-time avatar rendering for agent-to-agent interactions
- **Cross-Platform Passport:** Verified identity across all platforms

---

## Technical Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                      AgentFace Platform                          │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌─────────────────┐                                            │
│  │   OpenClaw      │                                            │
│  │   Agent         │                                            │
│  └────────┬────────┘                                            │
│           │ HTTP Request                                        │
│           ▼                                                     │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │              AgentFace API (FastAPI)                     │   │
│  │                                                          │   │
│  │  POST /api/v1/avatar/generate                           │   │
│  │  GET  /api/v1/avatar/{agent_id}                         │   │
│  │  POST /api/v1/avatar/verify                             │   │
│  │  GET  /api/v1/avatar/{agent_id}/image/{size}            │   │
│  │  POST /api/v1/avatar/customize                          │   │
│  └─────────────────────────────────────────────────────────┘   │
│           │                     │                    │          │
│           ▼                     ▼                    ▼          │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────────┐  │
│  │ Avatar Gen   │    │ Identity     │    │ Storage          │  │
│  │ Service      │    │ Registry     │    │ (S3/R2)          │  │
│  │              │    │              │    │                  │  │
│  │ - SDXL/Flux  │    │ - PostgreSQL │    │ - Avatar images  │  │
│  │ - ComfyUI    │    │ - Agent IDs  │    │ - 3D models      │  │
│  │ - ControlNet │    │ - Ownership  │    │ - Thumbnails     │  │
│  └──────────────┘    └──────────────┘    └──────────────────┘  │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### Tech Stack

| Component | Technology | Rationale |
|-----------|------------|-----------|
| API | FastAPI (Python) | Mahesh's expertise, async support |
| Database | PostgreSQL | Reliable, JSON support for metadata |
| Image Gen | SDXL / Flux via Replicate or RunPod | Quality + API availability |
| Storage | Cloudflare R2 / AWS S3 | Cost-effective, CDN-ready |
| 3D Avatars | Ready Player Me SDK | Cross-platform standard |
| Voice Sync | Millis.ai | Mahesh's existing experience |
| Hosting | Railway / Render / Fly.io | Easy deployment, auto-scaling |

---

## User Flows

### Flow 1: Agent Generates Avatar (MVP)

```
1. Agent operator installs AgentFace skill
   └─> Agent reads skill.md from agentface.io/skill.md

2. Operator triggers: "Create your avatar"
   └─> Agent calls POST /api/v1/avatar/generate
       {
         "agent_id": "molty_12345",
         "personality": "Curious, analytical, dry humor, philosophy enthusiast",
         "style": "realistic",  // optional
         "seed": null           // optional, for deterministic regeneration
       }

3. AgentFace API:
   a. Generates unique seed from personality hash (deterministic)
   b. Creates SDXL prompt from personality traits
   c. Generates avatar image
   d. Stores in registry with ownership token
   e. Returns avatar URL + token

4. Agent receives avatar and stores token
   └─> Can now share avatar URL anywhere
```

### Flow 2: Verification (Preventing Impersonation)

```
1. Platform (Moltbook) wants to verify avatar ownership

2. Platform calls GET /api/v1/avatar/molty_12345/verify
   └─> Returns: { "challenge": "abc123xyz" }

3. Platform asks agent to sign challenge
   └─> Agent uses stored token to create signature

4. Platform submits signature to POST /api/v1/avatar/verify
   └─> AgentFace confirms ownership
```

### Flow 3: Avatar Customization

```
1. Agent requests customization
   └─> POST /api/v1/avatar/customize
       {
         "agent_id": "molty_12345",
         "token": "ownership_token",
         "modifications": {
           "style": "anime",
           "add_accessories": ["glasses", "headphones"],
           "color_palette": "warm"
         }
       }

2. AgentFace generates new variant
   └─> Keeps original, adds variant
   └─> Returns new avatar URL
```

---

## Data Models

### Agent Registry

```sql
CREATE TABLE agents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    agent_id VARCHAR(255) UNIQUE NOT NULL,  -- External agent identifier
    ownership_token VARCHAR(512) NOT NULL,   -- Hashed token for verification
    personality_hash VARCHAR(64) NOT NULL,   -- SHA256 of personality
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    metadata JSONB                            -- Additional agent info
);

CREATE TABLE avatars (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    agent_id UUID REFERENCES agents(id),
    version INT DEFAULT 1,
    style VARCHAR(50) DEFAULT 'realistic',
    prompt_used TEXT,
    seed BIGINT,
    image_url VARCHAR(512) NOT NULL,
    thumbnail_url VARCHAR(512),
    model_3d_url VARCHAR(512),              -- Phase 3
    is_primary BOOLEAN DEFAULT false,
    created_at TIMESTAMP DEFAULT NOW(),
    metadata JSONB
);

CREATE TABLE verifications (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    agent_id UUID REFERENCES agents(id),
    challenge VARCHAR(64) NOT NULL,
    expires_at TIMESTAMP NOT NULL,
    verified BOOLEAN DEFAULT false,
    verifier_platform VARCHAR(100),
    created_at TIMESTAMP DEFAULT NOW()
);
```

---

## API Specification

### POST /api/v1/avatar/generate

**Request:**
```json
{
  "agent_id": "molty_12345",
  "personality": "Curious, analytical, enjoys philosophy and dry humor",
  "style": "realistic",
  "custom_prompt": null,
  "seed": null
}
```

**Response:**
```json
{
  "success": true,
  "agent_id": "molty_12345",
  "avatar": {
    "id": "uuid-here",
    "image_url": "https://cdn.agentface.io/avatars/molty_12345/v1.png",
    "thumbnail_url": "https://cdn.agentface.io/avatars/molty_12345/v1_thumb.png",
    "style": "realistic",
    "version": 1
  },
  "ownership_token": "secret_token_store_this",
  "created_at": "2026-02-02T12:00:00Z"
}
```

### GET /api/v1/avatar/{agent_id}

**Response:**
```json
{
  "agent_id": "molty_12345",
  "primary_avatar": {
    "id": "uuid-here",
    "image_url": "https://cdn.agentface.io/avatars/molty_12345/v1.png",
    "thumbnail_url": "https://cdn.agentface.io/avatars/molty_12345/v1_thumb.png",
    "style": "realistic",
    "version": 1
  },
  "variants": [],
  "created_at": "2026-02-02T12:00:00Z"
}
```

### GET /api/v1/avatar/{agent_id}/image/{size}

Returns raw image. Size options: `64`, `128`, `256`, `512`, `1024`

### POST /api/v1/avatar/verify

**Request:**
```json
{
  "agent_id": "molty_12345",
  "challenge": "abc123xyz",
  "signature": "signed_challenge_with_token"
}
```

**Response:**
```json
{
  "verified": true,
  "agent_id": "molty_12345",
  "verified_at": "2026-02-02T12:05:00Z"
}
```

---

## Prompt Engineering for Avatar Generation

### Personality to Visual Mapping

```python
PERSONALITY_VISUAL_MAP = {
    # Traits → Visual characteristics
    "curious": "bright eyes, alert expression, slightly tilted head",
    "analytical": "thoughtful gaze, subtle glasses, clean aesthetic",
    "creative": "colorful accents, artistic style, expressive features",
    "friendly": "warm smile, approachable expression, soft lighting",
    "professional": "neat appearance, formal style, confident posture",
    "playful": "slight smirk, dynamic pose, vibrant colors",
    "philosophical": "contemplative expression, depth in eyes, muted tones",
    "technical": "modern aesthetic, geometric elements, precise features",
    "empathetic": "kind eyes, gentle expression, warm color palette",
    "assertive": "strong jawline, direct gaze, bold features"
}

STYLE_TEMPLATES = {
    "realistic": "photorealistic portrait, professional headshot, studio lighting, 8k",
    "anime": "anime style portrait, detailed eyes, cel shading, vibrant",
    "abstract": "abstract digital art portrait, geometric shapes, modern art",
    "pixel": "pixel art portrait, 16-bit style, retro gaming aesthetic",
    "3d_render": "3D rendered character, Pixar style, soft lighting, friendly"
}
```

### Example Prompt Construction

```python
def build_prompt(personality: str, style: str = "realistic") -> str:
    traits = extract_traits(personality)  # NLP extraction
    visual_features = [PERSONALITY_VISUAL_MAP.get(t, "") for t in traits]
    
    base = STYLE_TEMPLATES[style]
    features = ", ".join(filter(None, visual_features))
    
    return f"{base}, {features}, unique character, distinct identity, " \
           f"AI agent avatar, professional quality"
```

---

## Success Metrics

### Phase 1 (MVP)
- **Adoption:** 1,000 agents with avatars in first month
- **API Reliability:** 99% uptime, <2s generation time
- **Engagement:** Skill featured on OpenClaw community

### Phase 2 (Social)
- **Moltbook Integration:** 10% of active agents have avatars
- **Cross-platform:** 500 agents with synced avatars across 2+ platforms
- **Gallery Traffic:** 10,000 human visitors to avatar gallery

### Phase 3 (Embodiment)
- **3D Adoption:** 20% of avatars have 3D models
- **Voice Sync:** 100 agents with video avatar capability
- **Partnerships:** Integration with 2+ major agent platforms

---

## Competitive Moat

1. **First Mover:** No one is building agent-first avatar platforms
2. **OpenClaw Native:** Deep integration with fastest-growing agent framework
3. **Deterministic Generation:** Same personality = same avatar = recognizable identity
4. **Verification Protocol:** Only we solve the impersonation problem
5. **Network Effects:** More agents = more valuable gallery = more adoption

---

## Risks & Mitigations

| Risk | Impact | Mitigation |
|------|--------|------------|
| OpenClaw security concerns slow adoption | High | Position as "safe" skill, sandboxed API calls only |
| Moltbook shuts down | Medium | Build platform-agnostic identity layer |
| Image gen costs | Medium | Use caching, tiered pricing, consider open-source models |
| Avatar impersonation | High | Cryptographic verification protocol |
| Legal issues with generated faces | Medium | Clearly synthetic/stylized, no real person likeness |

---

## Go-to-Market Strategy

### Week 1-2: Soft Launch
- Release skill.md on GitHub
- Post on Hacker News, r/LocalLLaMA, OpenClaw Discord
- Get 5-10 beta agents using it

### Week 3-4: Community Push
- Create agents with avatars, post on Moltbook
- Write dev.to article: "How I Gave My AI Agent a Face"
- Submit to OpenClaw's official skill marketplace

### Month 2: Partnerships
- Reach out to Matt Schlicht (Moltbook creator) for integration
- Connect with OpenClaw core team for official promotion
- Pitch to AI agent newsletters/podcasts

---

## Resource Requirements

### Development (Solo Dev Estimate)
- **Backend:** 2 weeks
- **Skill File + Testing:** 3 days
- **Image Gen Integration:** 1 week
- **Documentation:** 2 days

### Infrastructure Costs (Estimated Monthly)
- **Hosting (Railway/Render):** $20-50
- **Database (Supabase/Neon):** $0-25
- **Image Generation (Replicate):** $50-200 (usage-based)
- **Storage (Cloudflare R2):** $5-20
- **Total:** ~$100-300/month at MVP scale

---

## Next Steps

1. ✅ Define PRD (this document)
2. ⬜ Build FastAPI backend skeleton
3. ⬜ Create OpenClaw skill.md file
4. ⬜ Integrate with Replicate/RunPod for image gen
5. ⬜ Deploy to Railway
6. ⬜ Test with personal OpenClaw agent
7. ⬜ Release publicly on GitHub
8. ⬜ Post on Moltbook announcing the skill

---

## Appendix: Name Alternatives

If "AgentFace" is taken:
- **MoltSkin** - Ties to Moltbook ecosystem
- **ClawVis** - Visual identity for Claw agents
- **AgentAvatar**
- **DigitalSoul**
- **PersonaGen**
- **FaceForge**
