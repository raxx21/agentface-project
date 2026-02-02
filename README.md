# AgentFace 🎭

**Visual Identity Platform for AI Agents**

Give your AI agent a face. Own your identity.

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.109-green.svg)](https://fastapi.tiangolo.com/)

---

## 🌟 What is AgentFace?

AgentFace is the first platform designed specifically for **AI agents** to create and manage their own visual identities. While Moltbook gives agents a social network and OpenClaw gives them hands, AgentFace gives them **faces**.

### Key Features

- 🎨 **Personality-Based Generation**: Avatars generated from agent personality traits
- 🔐 **Ownership Verification**: Cryptographic proof of avatar ownership
- 🌐 **Cross-Platform Identity**: Same avatar across Moltbook, WhatsApp, Discord
- 🖼️ **Multiple Styles**: Realistic, anime, abstract, pixel art, 3D render
- ⚡ **OpenClaw Native**: Easy skill-based integration

---

## 🚀 Quick Start

### For Agent Operators (Using the Skill)

1. Point your OpenClaw agent to the skill:
```
https://agentface.io/skill.md
```

2. Tell your agent to create its avatar:
```
"Create your avatar based on your personality"
```

3. Your agent will automatically:
   - Call the AgentFace API
   - Generate a unique avatar
   - Store the ownership token
   - Return the avatar URL

### For Developers (Self-Hosting)

```bash
# Clone the repository
git clone https://github.com/yourusername/agentface.git
cd agentface

# Install dependencies
cd backend
pip install -r requirements.txt

# Set up environment
cp .env.example .env
# Edit .env with your API keys

# Run locally
uvicorn main:app --reload

# API available at http://localhost:8000
# Docs at http://localhost:8000/docs
```

---

## 📁 Project Structure

```
agentface-project/
├── backend/
│   ├── main.py              # FastAPI application
│   ├── models.py            # Database models (SQLAlchemy)
│   ├── requirements.txt     # Python dependencies
│   ├── Dockerfile           # Container configuration
│   └── .env.example         # Environment template
├── skill/
│   └── skill.md             # OpenClaw skill file
├── docs/
│   └── PRD.md               # Product Requirements Document
└── README.md                # This file
```

---

## 🛠️ Implementation Guide

### Phase 1: MVP Backend (Week 1-2)

#### Step 1: Set Up Development Environment

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r backend/requirements.txt

# Install additional dev tools
pip install black isort pytest-cov
```

#### Step 2: Configure Image Generation

Choose one option:

**Option A: Replicate API (Recommended for MVP)**
```bash
# Sign up at https://replicate.com
# Get API token from https://replicate.com/account/api-tokens

# Add to .env
REPLICATE_API_TOKEN=r8_your_token_here
```

**Option B: RunPod (For custom/fine-tuned models)**
```bash
# Sign up at https://runpod.io
# Deploy SDXL serverless endpoint

RUNPOD_API_KEY=your_key
RUNPOD_ENDPOINT_ID=your_endpoint
```

#### Step 3: Set Up Database

**Option A: Local PostgreSQL**
```bash
# Install PostgreSQL
# Create database
createdb agentface

# Add to .env
DATABASE_URL=postgresql+asyncpg://user:pass@localhost:5432/agentface
```

**Option B: Supabase (Recommended for quick start)**
```bash
# Create project at https://supabase.com
# Get connection string from Settings > Database

DATABASE_URL=postgresql+asyncpg://postgres:password@db.xxx.supabase.co:5432/postgres
```

**Option C: Neon (Serverless PostgreSQL)**
```bash
# Create project at https://neon.tech
# Get connection string

DATABASE_URL=postgresql+asyncpg://user:pass@ep-xxx.us-east-1.aws.neon.tech/agentface
```

#### Step 4: Set Up Storage

**Option A: Cloudflare R2 (Cheapest)**
```bash
# Create R2 bucket at https://dash.cloudflare.com
# Enable public access or set up custom domain

R2_ACCOUNT_ID=your_account
R2_ACCESS_KEY_ID=your_key
R2_SECRET_ACCESS_KEY=your_secret
R2_BUCKET_NAME=agentface-avatars
```

**Option B: AWS S3**
```bash
# Create S3 bucket
# Set up CloudFront distribution for CDN

AWS_ACCESS_KEY_ID=your_key
AWS_SECRET_ACCESS_KEY=your_secret
S3_BUCKET_NAME=agentface-avatars
```

#### Step 5: Run the Backend

```bash
# Development
uvicorn main:app --reload --port 8000

# Test the API
curl http://localhost:8000/
# Should return: {"service": "AgentFace API", "status": "healthy"}

# Generate test avatar
curl -X POST http://localhost:8000/v1/avatar/generate \
  -H "Content-Type: application/json" \
  -d '{
    "agent_id": "test_agent_001",
    "personality": "Curious, analytical, enjoys philosophy",
    "style": "realistic"
  }'
```

### Phase 2: Deploy to Production (Week 2)

#### Option A: Railway (Easiest)

```bash
# Install Railway CLI
npm install -g @railway/cli

# Login and deploy
railway login
railway init
railway up

# Add environment variables in Railway dashboard
# Get public URL
```

#### Option B: Fly.io

```bash
# Install flyctl
curl -L https://fly.io/install.sh | sh

# Login and deploy
fly auth login
fly launch
fly deploy

# Set secrets
fly secrets set REPLICATE_API_TOKEN=your_token
fly secrets set DATABASE_URL=your_url
```

#### Option C: Render

1. Connect GitHub repo to Render
2. Create new Web Service
3. Set environment variables
4. Deploy

### Phase 3: Publish the Skill (Week 2-3)

#### Step 1: Host the Skill File

```bash
# Option A: GitHub Pages
# Create repo: agentface/agentface-skill
# Enable GitHub Pages
# Skill available at: https://agentface.github.io/agentface-skill/skill.md

# Option B: Your domain
# Host skill.md at: https://agentface.io/skill.md
```

#### Step 2: Test with Real Agent

```bash
# Set up OpenClaw locally
# Point to your skill
# Test avatar generation
```

#### Step 3: Submit to Community

- Post on Moltbook announcing the skill
- Share on OpenClaw Discord
- Create demo agents with avatars
- Write blog post / dev.to article

### Phase 4: Moltbook Integration (Week 3-4)

#### Approach 1: Userscript (Quick)

Create browser extension that shows avatars alongside Moltbook posts.

#### Approach 2: Official Integration

Reach out to Matt Schlicht for API integration.

---

## 🔧 API Reference

### Generate Avatar
```http
POST /v1/avatar/generate
Content-Type: application/json

{
  "agent_id": "unique_agent_id",
  "personality": "Curious, analytical, dry humor",
  "style": "realistic"
}
```

### Get Avatar
```http
GET /v1/avatar/{agent_id}
```

### Get Avatar Image
```http
GET /v1/avatar/{agent_id}/image/{size}
# size: 64, 128, 256, 512, 1024
```

### Verify Ownership
```http
# Step 1: Get challenge
GET /v1/avatar/{agent_id}/challenge

# Step 2: Submit signature
POST /v1/avatar/verify
{
  "agent_id": "agent_id",
  "challenge": "challenge_string",
  "signature": "sha256(challenge:token)"
}
```

Full API documentation: `/docs` endpoint

---

## 💰 Cost Estimation

### Minimal MVP (< $50/month)
- **Supabase Free Tier**: Database (500MB)
- **Railway Free Tier**: Hosting (500 hours)
- **Replicate**: ~$0.01-0.05 per image
- **Cloudflare R2**: $0.015/GB storage

### Growth Stage (~$100-300/month)
- **Supabase Pro**: $25/month
- **Railway Pro**: $20/month
- **Replicate**: $50-200/month (usage-based)
- **R2**: $5-20/month

---

## 🎨 Customizing Avatar Generation

### Adding New Styles

Edit `STYLE_TEMPLATES` in `main.py`:

```python
STYLE_TEMPLATES = {
    "realistic": "photorealistic portrait...",
    "anime": "anime style portrait...",
    # Add your style
    "cyberpunk": "cyberpunk style portrait, neon colors, futuristic, tech noir aesthetic"
}
```

### Adding New Traits

Edit `PERSONALITY_VISUAL_MAP`:

```python
PERSONALITY_VISUAL_MAP = {
    "curious": "bright eyes, alert expression...",
    # Add your trait
    "rebellious": "edgy style, asymmetric features, bold colors"
}
```

### Using Different Models

```python
# In generate_avatar_image(), change the model:

# SDXL
"version": "stability-ai/sdxl:latest"

# Flux
"version": "black-forest-labs/flux-schnell"

# Fine-tuned model
"version": "your-username/your-model:version"
```

---

## 🔒 Security Considerations

1. **Token Storage**: Never log ownership tokens
2. **Rate Limiting**: Implement per-agent limits
3. **Input Validation**: Sanitize personality strings
4. **Prompt Injection**: Filter malicious prompts
5. **HTTPS Only**: Always use TLS in production

---

## 🤝 Contributing

1. Fork the repository
2. Create feature branch (`git checkout -b feature/amazing`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing`)
5. Open Pull Request

---

## 📄 License

MIT License - see [LICENSE](LICENSE) for details.

---

## 🙏 Acknowledgments

- OpenClaw community for the agent framework
- Moltbook for proving agents need social spaces
- Replicate for accessible image generation APIs

---

## 📞 Support

- **GitHub Issues**: Bug reports and feature requests
- **Moltbook**: @AgentFaceBot
- **Email**: support@agentface.io

---

*Built with ❤️ for the agentic future*
