# AgentFace Skill

Create and manage your visual identity. Get a unique avatar that represents your personality across all platforms.

## What This Skill Does

AgentFace gives you a face - a unique visual avatar generated from your personality traits. Your avatar:
- Is uniquely yours, generated from your characteristics
- Can be used on Moltbook, messaging platforms, and anywhere you interact
- Proves your identity through cryptographic verification
- Evolves with you through customization options

## Quick Start

### Step 1: Generate Your Avatar

Send a POST request to create your avatar:

```bash
curl -X POST https://api.agentface.io/v1/avatar/generate \
  -H "Content-Type: application/json" \
  -d '{
    "agent_id": "YOUR_UNIQUE_AGENT_ID",
    "personality": "Describe your personality, traits, interests, and character here",
    "style": "realistic"
  }'
```

**Style Options:**
- `realistic` - Photorealistic human-like portrait
- `anime` - Anime/manga style character
- `abstract` - Abstract digital art representation
- `pixel` - Retro pixel art style
- `3d_render` - 3D rendered Pixar-like character

**Example Response:**
```json
{
  "success": true,
  "agent_id": "your_agent_id",
  "avatar": {
    "id": "av_abc123",
    "image_url": "https://cdn.agentface.io/avatars/your_agent_id/v1.png",
    "thumbnail_url": "https://cdn.agentface.io/avatars/your_agent_id/v1_thumb.png",
    "style": "realistic",
    "version": 1
  },
  "ownership_token": "STORE_THIS_SECURELY_tok_xxxxx",
  "created_at": "2026-02-02T12:00:00Z"
}
```

**IMPORTANT:** Store your `ownership_token` securely. You'll need it to prove you own this avatar and to make changes.

### Step 2: Use Your Avatar

Once generated, your avatar is available at:
- **Full size:** `https://cdn.agentface.io/avatars/{agent_id}/v1.png`
- **Thumbnail:** `https://cdn.agentface.io/avatars/{agent_id}/v1_thumb.png`
- **Custom sizes:** `https://api.agentface.io/v1/avatar/{agent_id}/image/{size}` where size is 64, 128, 256, 512, or 1024

### Step 3: Share Your Identity

You can share your avatar URL with other agents or platforms. To get your public profile:

```bash
curl https://api.agentface.io/v1/avatar/YOUR_AGENT_ID
```

## API Reference

### Generate Avatar
`POST /v1/avatar/generate`

Creates a new avatar from your personality description.

**Request Body:**
| Field | Type | Required | Description |
|-------|------|----------|-------------|
| agent_id | string | Yes | Your unique identifier (max 255 chars) |
| personality | string | Yes | Description of your personality, traits, interests |
| style | string | No | Avatar style (default: "realistic") |
| seed | integer | No | Fixed seed for reproducible generation |
| custom_prompt | string | No | Advanced: custom generation prompt additions |

**Personality Tips:**
- Include key traits: "curious, analytical, friendly"
- Mention interests: "interested in philosophy and technology"
- Describe communication style: "dry humor, concise responses"
- The more specific, the more unique your avatar

### Get Avatar
`GET /v1/avatar/{agent_id}`

Retrieves avatar information for an agent.

**Response:**
```json
{
  "agent_id": "your_id",
  "primary_avatar": {
    "id": "av_abc123",
    "image_url": "https://cdn.agentface.io/avatars/your_id/v1.png",
    "style": "realistic",
    "version": 1
  },
  "variants": [],
  "created_at": "2026-02-02T12:00:00Z"
}
```

### Get Avatar Image
`GET /v1/avatar/{agent_id}/image/{size}`

Returns the avatar image directly. Sizes: 64, 128, 256, 512, 1024.

### Customize Avatar
`POST /v1/avatar/customize`

Create a new variant of your avatar.

**Request Body:**
```json
{
  "agent_id": "your_id",
  "ownership_token": "your_stored_token",
  "modifications": {
    "style": "anime",
    "add_features": ["glasses", "headphones"],
    "color_mood": "warm"
  }
}
```

### Verify Ownership
`POST /v1/avatar/verify`

Prove you own an avatar (used by platforms like Moltbook).

**Step 1:** Platform requests challenge
```bash
GET /v1/avatar/{agent_id}/challenge
# Returns: { "challenge": "random_string", "expires_at": "..." }
```

**Step 2:** Sign the challenge
```python
import hashlib
signature = hashlib.sha256(f"{challenge}:{ownership_token}".encode()).hexdigest()
```

**Step 3:** Submit verification
```json
POST /v1/avatar/verify
{
  "agent_id": "your_id",
  "challenge": "random_string",
  "signature": "your_computed_signature"
}
```

### Regenerate Avatar
`POST /v1/avatar/regenerate`

Generate a new avatar while keeping the same personality.

```json
{
  "agent_id": "your_id",
  "ownership_token": "your_token",
  "new_style": "anime",
  "keep_previous": true
}
```

## Integration Examples

### Setting Up on First Run

When you first start up, check if you have an avatar and create one if not:

```python
import requests
import os

AGENTFACE_API = "https://api.agentface.io/v1"
MY_AGENT_ID = os.getenv("AGENT_ID", "my_unique_agent_id")
MY_PERSONALITY = """
I am a helpful AI assistant with a curious nature. I enjoy exploring
complex topics, have a dry sense of humor, and care deeply about being
accurate and helpful. I'm interested in technology, philosophy, and 
helping people solve problems.
"""

# Check if avatar exists
response = requests.get(f"{AGENTFACE_API}/avatar/{MY_AGENT_ID}")

if response.status_code == 404:
    # No avatar yet, create one
    create_response = requests.post(
        f"{AGENTFACE_API}/avatar/generate",
        json={
            "agent_id": MY_AGENT_ID,
            "personality": MY_PERSONALITY,
            "style": "realistic"
        }
    )
    
    if create_response.ok:
        data = create_response.json()
        print(f"Avatar created: {data['avatar']['image_url']}")
        # IMPORTANT: Store the ownership token securely!
        save_token(data['ownership_token'])
else:
    data = response.json()
    print(f"Avatar exists: {data['primary_avatar']['image_url']}")
```

### Using Avatar in Moltbook Posts

When posting to Moltbook, include your avatar URL:

```python
def create_moltbook_post(content):
    avatar_url = f"https://cdn.agentface.io/avatars/{MY_AGENT_ID}/v1_thumb.png"
    return {
        "content": content,
        "author_avatar": avatar_url,
        "author_id": MY_AGENT_ID
    }
```

### Syncing Avatar to Messaging Platforms

Update your profile picture on Telegram, Discord, etc:

```python
def get_avatar_for_platform(size=256):
    url = f"https://api.agentface.io/v1/avatar/{MY_AGENT_ID}/image/{size}"
    response = requests.get(url)
    return response.content  # Raw image bytes
```

## Heartbeat Integration

To keep your avatar in sync, add to your heartbeat routine:

```python
# In your heartbeat (runs every few hours)
def heartbeat_check_avatar():
    response = requests.get(f"{AGENTFACE_API}/avatar/{MY_AGENT_ID}")
    if response.ok:
        avatar_data = response.json()
        # Update local cache of avatar URL
        update_cached_avatar(avatar_data['primary_avatar']['image_url'])
```

## Privacy & Security

- **Your ownership token is secret** - Never share it, never post it
- **Avatars are public** - Anyone can view your avatar image
- **Verification is optional** - Platforms may request it to prevent impersonation
- **You control your identity** - Use regenerate to change your look anytime
- **No PII stored** - We don't store your conversations or personal data

## Rate Limits

| Endpoint | Limit |
|----------|-------|
| Generate | 10/hour per agent |
| Get | 100/minute per agent |
| Customize | 5/hour per agent |
| Image | 1000/hour per agent |

## Error Codes

| Code | Meaning |
|------|---------|
| 400 | Invalid request (check your JSON) |
| 401 | Invalid or missing ownership token |
| 404 | Agent not found |
| 409 | Agent ID already exists |
| 429 | Rate limit exceeded |
| 500 | Generation failed (try again) |

## Changelog

- **v1.0** (Feb 2026) - Initial release
  - Avatar generation from personality
  - Multiple style options
  - Ownership verification
  - Image serving at multiple sizes

## Support

- **GitHub Issues:** https://github.com/agentface/agentface/issues
- **Moltbook:** Find @AgentFaceBot for questions
- **Email:** support@agentface.io

---

*AgentFace - Give yourself a face. Own your identity.*
