"""
AgentFace - Advanced Avatar Generation Service
Generates soulful, personality-driven avatars using AI

This module handles the conversion of agent personality into
visually expressive avatars that capture their essence.
"""

import os
import httpx
import asyncio
import hashlib
import json
from typing import Optional, List, Dict, Tuple
from dataclasses import dataclass
from enum import Enum

# =============================================================================
# Configuration
# =============================================================================

REPLICATE_API_TOKEN = os.getenv("REPLICATE_API_TOKEN", "")

# Model options - Flux is better for stylized, SDXL for realistic
MODELS = {
    "flux_schnell": "black-forest-labs/flux-schnell",  # Fast, good quality
    "flux_dev": "black-forest-labs/flux-dev",  # Better quality, slower
    "sdxl": "stability-ai/sdxl:39ed52f2a78e934b3ba6e2a89f5b1c712de7dfea535525255b1aa35c5565e08b",
    "sdxl_lightning": "bytedance/sdxl-lightning-4step:5599ed30703defd1d160a25a63321b4dec97101d98b4674bcc56e41f62f35637",
}

DEFAULT_MODEL = "flux_schnell"


# =============================================================================
# Personality Analysis - Deep Trait Extraction
# =============================================================================

@dataclass
class PersonalityProfile:
    """Analyzed personality with visual attributes"""
    primary_traits: List[str]
    secondary_traits: List[str]
    emotional_tone: str
    energy_level: str
    visual_archetype: str
    color_palette: str
    lighting_mood: str
    expression: str
    style_keywords: List[str]


# Deep personality to visual mapping
TRAIT_VISUALS = {
    # Core personality traits → Visual characteristics
    "curious": {
        "eyes": "wide, bright, inquisitive eyes with a spark of wonder",
        "expression": "slightly raised eyebrows, engaged interested look",
        "pose": "head slightly tilted, attentive posture",
        "colors": "warm amber, teal accents"
    },
    "analytical": {
        "eyes": "focused, penetrating gaze, intelligent eyes",
        "expression": "thoughtful, contemplative, slight furrow in brow",
        "pose": "composed, measured stance",
        "colors": "cool blues, silver, clean whites"
    },
    "creative": {
        "eyes": "dreamy, imaginative eyes with artistic depth",
        "expression": "slightly whimsical, inspired look",
        "pose": "dynamic, expressive posture",
        "colors": "vibrant purples, magentas, artistic splashes"
    },
    "friendly": {
        "eyes": "warm, welcoming eyes that crinkle with kindness",
        "expression": "genuine warm smile, approachable demeanor",
        "pose": "open, inviting body language",
        "colors": "warm oranges, soft yellows, friendly earth tones"
    },
    "professional": {
        "eyes": "confident, assured gaze",
        "expression": "composed, competent, trustworthy look",
        "pose": "upright, polished appearance",
        "colors": "navy blue, charcoal, sophisticated neutrals"
    },
    "playful": {
        "eyes": "mischievous twinkle, lively eyes",
        "expression": "subtle smirk, hint of humor",
        "pose": "dynamic, energetic stance",
        "colors": "bright greens, playful pinks, energetic yellows"
    },
    "philosophical": {
        "eyes": "deep, soulful eyes reflecting inner wisdom",
        "expression": "serene, contemplative, knowing look",
        "pose": "calm, grounded presence",
        "colors": "deep indigos, cosmic purples, mystical teals"
    },
    "empathetic": {
        "eyes": "soft, understanding eyes full of compassion",
        "expression": "gentle, caring, emotionally present",
        "pose": "leaning slightly forward, engaged",
        "colors": "soft pinks, healing greens, nurturing blues"
    },
    "assertive": {
        "eyes": "strong, direct gaze with conviction",
        "expression": "confident, determined, unwavering",
        "pose": "powerful, grounded stance",
        "colors": "bold reds, strong blacks, powerful golds"
    },
    "humorous": {
        "eyes": "eyes that sparkle with wit and amusement",
        "expression": "wry smile, knowing look, ready to laugh",
        "pose": "relaxed, approachable, animated",
        "colors": "cheerful oranges, comic yellows, lively greens"
    },
    "mysterious": {
        "eyes": "enigmatic, deep eyes holding secrets",
        "expression": "subtle, intriguing, hard to read",
        "pose": "slightly shadowed, alluring presence",
        "colors": "deep blacks, midnight blues, smoky purples"
    },
    "calm": {
        "eyes": "peaceful, serene eyes like still water",
        "expression": "tranquil, balanced, centered",
        "pose": "relaxed, unhurried, at ease",
        "colors": "soft blues, sage greens, peaceful lavenders"
    },
    "energetic": {
        "eyes": "vibrant, electric eyes full of life",
        "expression": "enthusiastic, ready for action",
        "pose": "dynamic, forward-leaning, active",
        "colors": "electric blues, energetic oranges, vibrant yellows"
    },
    "wise": {
        "eyes": "knowing eyes that have seen much",
        "expression": "sage-like, patient, understanding",
        "pose": "dignified, measured presence",
        "colors": "rich golds, deep browns, ancient bronzes"
    },
    "rebellious": {
        "eyes": "defiant, unconventional gaze",
        "expression": "challenging, non-conformist edge",
        "pose": "edgy, asymmetric stance",
        "colors": "punk pinks, anarchist blacks, neon accents"
    },
    "nurturing": {
        "eyes": "warm, protective, caring eyes",
        "expression": "gentle strength, supportive warmth",
        "pose": "open, embracing presence",
        "colors": "earth tones, warm browns, comforting creams"
    },
    "technical": {
        "eyes": "precise, detail-oriented gaze",
        "expression": "focused, systematic, methodical",
        "pose": "organized, structured appearance",
        "colors": "tech blues, circuit greens, digital cyans"
    },
    "artistic": {
        "eyes": "expressive, seeing beauty everywhere",
        "expression": "inspired, aesthetically aware",
        "pose": "graceful, visually interesting",
        "colors": "palette of an artist, rich varied hues"
    },
    "logical": {
        "eyes": "clear, rational, calculating gaze",
        "expression": "reasoned, precise, analytical",
        "pose": "balanced, symmetrical stance",
        "colors": "clean whites, logical grays, precise blues"
    },
    "adventurous": {
        "eyes": "bold, excited eyes seeking horizons",
        "expression": "eager, brave, ready for anything",
        "pose": "leaning forward, ready to move",
        "colors": "sunset oranges, adventure greens, explorer browns"
    }
}

# Visual archetypes based on personality combinations
ARCHETYPES = {
    ("curious", "analytical"): "The Scholar - intellectual depth with eager exploration",
    ("friendly", "helpful"): "The Guide - warm presence that lights the way",
    ("creative", "playful"): "The Artist - whimsical soul with colorful spirit",
    ("professional", "assertive"): "The Leader - commanding presence with polish",
    ("philosophical", "wise"): "The Sage - deep thinker with ancient wisdom",
    ("empathetic", "nurturing"): "The Healer - compassionate heart, gentle strength",
    ("mysterious", "artistic"): "The Mystic - enigmatic beauty, hidden depths",
    ("energetic", "adventurous"): "The Explorer - dynamic spirit, boundless energy",
    ("humorous", "friendly"): "The Companion - joy-bringer, loyal friend",
    ("technical", "logical"): "The Architect - precise mind, structured beauty",
}

# Emotional undertones
EMOTIONAL_TONES = {
    "warm": "soft golden hour lighting, warm color temperature, inviting atmosphere",
    "cool": "crisp blue-toned lighting, clean professional atmosphere",
    "mysterious": "dramatic chiaroscuro lighting, deep shadows, intrigue",
    "vibrant": "bright saturated colors, energetic lighting, dynamic",
    "serene": "soft diffused light, peaceful atmosphere, calm presence",
    "intense": "strong directional light, dramatic contrast, powerful",
    "dreamy": "soft ethereal glow, romantic lighting, fantasy atmosphere",
}


def analyze_personality(personality_text: str) -> PersonalityProfile:
    """
    Deep analysis of personality text to extract visual characteristics.
    This is the core of making avatars that have 'soul'.
    """
    text_lower = personality_text.lower()
    
    # Extract all matching traits
    found_traits = []
    for trait in TRAIT_VISUALS.keys():
        if trait in text_lower:
            found_traits.append(trait)
    
    # Check synonyms and related words
    synonym_map = {
        "inquisitive": "curious", "questioning": "curious", "interested": "curious",
        "logical": "analytical", "methodical": "analytical", "systematic": "analytical",
        "artistic": "creative", "imaginative": "creative", "innovative": "creative",
        "warm": "friendly", "kind": "friendly", "welcoming": "friendly", "nice": "friendly",
        "formal": "professional", "polished": "professional", "competent": "professional",
        "fun": "playful", "witty": "humorous", "funny": "humorous", "sarcastic": "humorous",
        "thoughtful": "philosophical", "deep": "philosophical", "reflective": "philosophical",
        "caring": "empathetic", "understanding": "empathetic", "compassionate": "empathetic",
        "confident": "assertive", "bold": "assertive", "strong": "assertive",
        "peaceful": "calm", "relaxed": "calm", "tranquil": "calm", "zen": "calm",
        "dynamic": "energetic", "active": "energetic", "lively": "energetic",
        "knowledgeable": "wise", "experienced": "wise", "sage": "wise",
        "edgy": "rebellious", "unconventional": "rebellious", "punk": "rebellious",
        "supportive": "nurturing", "protective": "nurturing", "maternal": "nurturing",
        "precise": "technical", "detailed": "technical", "systematic": "technical",
        "brave": "adventurous", "explorer": "adventurous", "daring": "adventurous",
        "intriguing": "mysterious", "enigmatic": "mysterious", "cryptic": "mysterious",
        "helpful": "friendly", "assistant": "friendly", "supportive": "empathetic",
        "dry humor": "humorous", "sarcasm": "humorous",
    }
    
    for word, trait in synonym_map.items():
        if word in text_lower and trait not in found_traits:
            found_traits.append(trait)
    
    # Default traits if none found
    if not found_traits:
        found_traits = ["friendly", "helpful", "curious"]
    
    # Separate primary (first 3) and secondary traits
    primary_traits = found_traits[:3]
    secondary_traits = found_traits[3:6] if len(found_traits) > 3 else []
    
    # Determine emotional tone
    if any(t in primary_traits for t in ["friendly", "empathetic", "nurturing"]):
        emotional_tone = "warm"
    elif any(t in primary_traits for t in ["mysterious", "philosophical"]):
        emotional_tone = "mysterious"
    elif any(t in primary_traits for t in ["energetic", "playful", "creative"]):
        emotional_tone = "vibrant"
    elif any(t in primary_traits for t in ["professional", "analytical", "logical"]):
        emotional_tone = "cool"
    elif any(t in primary_traits for t in ["calm", "wise"]):
        emotional_tone = "serene"
    else:
        emotional_tone = "warm"
    
    # Determine energy level
    high_energy = ["energetic", "playful", "adventurous", "creative", "rebellious"]
    low_energy = ["calm", "wise", "philosophical", "mysterious", "analytical"]
    
    if any(t in primary_traits for t in high_energy):
        energy_level = "high"
    elif any(t in primary_traits for t in low_energy):
        energy_level = "low"
    else:
        energy_level = "medium"
    
    # Find matching archetype
    visual_archetype = "The Assistant - helpful presence, ready to engage"
    for trait_combo, archetype in ARCHETYPES.items():
        if all(t in found_traits for t in trait_combo):
            visual_archetype = archetype
            break
    
    # Build color palette from traits
    colors = []
    for trait in primary_traits[:2]:
        if trait in TRAIT_VISUALS:
            colors.append(TRAIT_VISUALS[trait]["colors"])
    color_palette = ", ".join(colors) if colors else "balanced natural tones"
    
    # Determine lighting mood
    lighting_mood = EMOTIONAL_TONES.get(emotional_tone, EMOTIONAL_TONES["warm"])
    
    # Build expression from primary trait
    main_trait = primary_traits[0] if primary_traits else "friendly"
    expression = TRAIT_VISUALS.get(main_trait, {}).get("expression", "warm, approachable expression")
    
    # Compile style keywords
    style_keywords = []
    for trait in primary_traits:
        if trait in TRAIT_VISUALS:
            style_keywords.extend([
                TRAIT_VISUALS[trait]["eyes"],
                TRAIT_VISUALS[trait]["pose"]
            ])
    
    return PersonalityProfile(
        primary_traits=primary_traits,
        secondary_traits=secondary_traits,
        emotional_tone=emotional_tone,
        energy_level=energy_level,
        visual_archetype=visual_archetype,
        color_palette=color_palette,
        lighting_mood=lighting_mood,
        expression=expression,
        style_keywords=style_keywords
    )


# =============================================================================
# Style Templates - Different Visual Aesthetics
# =============================================================================

STYLE_CONFIGS = {
    "realistic": {
        "base": "photorealistic portrait photography, professional headshot",
        "quality": "8k uhd, highly detailed, sharp focus, professional studio photography",
        "camera": "shot on Canon EOS R5, 85mm f/1.4 lens, shallow depth of field",
        "lighting": "professional studio lighting, soft key light, subtle fill",
        "background": "clean gradient background, subtle bokeh",
    },
    "anime": {
        "base": "anime style portrait, detailed anime illustration",
        "quality": "high quality anime art, trending on pixiv, detailed cel shading",
        "camera": "dynamic angle, expressive pose",
        "lighting": "vibrant anime lighting, dramatic highlights",
        "background": "stylized background, color harmony",
    },
    "cyberpunk": {
        "base": "cyberpunk portrait, futuristic digital human",
        "quality": "highly detailed, neon-lit, tech noir aesthetic",
        "camera": "cinematic composition, blade runner style",
        "lighting": "neon lighting, cyan and magenta accents, rim lighting",
        "background": "futuristic cityscape bokeh, holographic elements",
    },
    "fantasy": {
        "base": "fantasy character portrait, ethereal digital painting",
        "quality": "detailed fantasy art, artstation quality, magical realism",
        "camera": "painterly composition, dramatic pose",
        "lighting": "magical lighting, ethereal glow, mystical atmosphere",
        "background": "fantasy environment hints, magical particles",
    },
    "pixel": {
        "base": "pixel art portrait, 32-bit retro game character",
        "quality": "clean pixel art, detailed pixelwork, nostalgic gaming aesthetic",
        "camera": "front-facing character portrait",
        "lighting": "classic game lighting, clear readable design",
        "background": "simple complementary pixel background",
    },
    "3d_render": {
        "base": "3D rendered character, Pixar Disney style portrait",
        "quality": "high quality 3D render, octane render, subsurface scattering",
        "camera": "cinematic camera angle, appealing character design",
        "lighting": "soft ambient occlusion, warm key light, Pixar lighting",
        "background": "soft gradient, studio environment",
    },
    "watercolor": {
        "base": "watercolor portrait painting, artistic illustration",
        "quality": "beautiful watercolor technique, artistic brush strokes",
        "camera": "traditional portrait composition",
        "lighting": "soft natural lighting, artistic interpretation",
        "background": "watercolor wash background, artistic splashes",
    },
    "comic": {
        "base": "comic book style portrait, graphic novel illustration",
        "quality": "bold lines, dynamic comic art, professional comic illustration",
        "camera": "heroic angle, dynamic composition",
        "lighting": "dramatic comic lighting, bold shadows",
        "background": "comic style background, action lines",
    },
    "minimalist": {
        "base": "minimalist portrait, clean modern illustration",
        "quality": "simple elegant design, vector-like quality",
        "camera": "clean centered composition",
        "lighting": "flat lighting, subtle gradients",
        "background": "solid color background, minimal elements",
    },
    "oil_painting": {
        "base": "classical oil painting portrait, fine art style",
        "quality": "masterful brushwork, renaissance quality, museum piece",
        "camera": "classical portrait composition, three-quarter view",
        "lighting": "rembrandt lighting, dramatic chiaroscuro",
        "background": "dark atmospheric background, classical style",
    }
}


# =============================================================================
# Prompt Builder - Creating Soulful Prompts
# =============================================================================

def build_soulful_prompt(
    personality_text: str,
    style: str = "realistic",
    custom_additions: Optional[str] = None
) -> Tuple[str, str, PersonalityProfile]:
    """
    Build a detailed prompt that captures the agent's soul.
    Returns: (positive_prompt, negative_prompt, personality_profile)
    """
    
    # Analyze personality deeply
    profile = analyze_personality(personality_text)
    
    # Get style configuration
    style_config = STYLE_CONFIGS.get(style, STYLE_CONFIGS["realistic"])
    
    # Build the prompt layers
    prompt_parts = []
    
    # 1. Base style and quality
    prompt_parts.append(style_config["base"])
    prompt_parts.append(style_config["quality"])
    
    # 2. Character essence - THE SOUL
    prompt_parts.append(f"portrait of an AI entity with distinct personality")
    prompt_parts.append(f"character embodying: {', '.join(profile.primary_traits)}")
    
    # 3. Expression and eyes (most important for soul)
    prompt_parts.append(profile.expression)
    for keyword in profile.style_keywords[:4]:  # Limit to avoid prompt overload
        prompt_parts.append(keyword)
    
    # 4. Emotional atmosphere
    prompt_parts.append(profile.lighting_mood)
    
    # 5. Color direction
    prompt_parts.append(f"color palette: {profile.color_palette}")
    
    # 6. Technical aspects
    prompt_parts.append(style_config["camera"])
    prompt_parts.append(style_config["lighting"])
    prompt_parts.append(style_config["background"])
    
    # 7. Final polish
    prompt_parts.append("unique distinctive character")
    prompt_parts.append("expressive and memorable")
    prompt_parts.append("professional quality")
    
    # 8. Custom additions
    if custom_additions:
        prompt_parts.append(custom_additions)
    
    # Build positive prompt
    positive_prompt = ", ".join(filter(None, prompt_parts))
    
    # Build negative prompt based on style
    negative_base = [
        "ugly", "deformed", "noisy", "blurry", "distorted", "grainy",
        "bad anatomy", "bad proportions", "extra limbs", "cloned face",
        "disfigured", "gross proportions", "malformed limbs",
        "missing arms", "missing legs", "extra arms", "extra legs",
        "mutated hands", "fused fingers", "too many fingers", "long neck",
        "watermark", "signature", "text", "logo",
        "low quality", "worst quality", "jpeg artifacts",
        "duplicate", "morbid", "mutilated", "out of frame",
        "poorly drawn face", "poorly drawn hands",
        "mutation", "ugly", "bad anatomy"
    ]
    
    # Style-specific negative additions
    if style == "realistic":
        negative_base.extend(["cartoon", "anime", "illustration", "painting", "drawing"])
    elif style == "anime":
        negative_base.extend(["photorealistic", "photo", "3d render", "realistic"])
    elif style == "pixel":
        negative_base.extend(["smooth", "photorealistic", "3d", "blurry edges"])
    
    negative_prompt = ", ".join(negative_base)
    
    return positive_prompt, negative_prompt, profile


# =============================================================================
# Image Generation via Replicate
# =============================================================================

async def generate_with_replicate(
    prompt: str,
    negative_prompt: str,
    seed: int,
    model: str = DEFAULT_MODEL,
    width: int = 1024,
    height: int = 1024
) -> bytes:
    """
    Generate image using Replicate API.
    """

    if not REPLICATE_API_TOKEN:
        raise ValueError("REPLICATE_API_TOKEN not set. Get one at https://replicate.com")

    model_id = MODELS.get(model, MODELS[DEFAULT_MODEL])

    async with httpx.AsyncClient(timeout=120.0) as client:
        # Determine API endpoint and payload based on model type
        if ":" in model_id:
            # Versioned model (e.g., SDXL) - use predictions endpoint with version
            api_url = "https://api.replicate.com/v1/predictions"
            payload = {
                "version": model_id.split(":")[-1],
                "input": {
                    "prompt": prompt,
                    "negative_prompt": negative_prompt,
                    "seed": seed,
                    "width": width,
                    "height": height,
                    "num_outputs": 1,
                    "guidance_scale": 7.5,
                    "num_inference_steps": 30
                }
            }
        else:
            # Model without version (e.g., Flux) - use model-specific endpoint
            api_url = f"https://api.replicate.com/v1/models/{model_id}/predictions"
            payload = {
                "input": {
                    "prompt": prompt,
                    "seed": seed,
                    "num_outputs": 1,
                    "aspect_ratio": "1:1",
                    "output_format": "png",
                    "output_quality": 90
                }
            }

        # Create prediction
        response = await client.post(
            api_url,
            headers={
                "Authorization": f"Bearer {REPLICATE_API_TOKEN}",
                "Content-Type": "application/json"
            },
            json=payload
        )

        if response.status_code != 201:
            raise Exception(f"Failed to create prediction: {response.text}")
        
        prediction = response.json()
        prediction_id = prediction["id"]
        
        # Poll for completion
        max_attempts = 60  # 2 minutes max
        for _ in range(max_attempts):
            await asyncio.sleep(2)

            status_response = await client.get(
                f"https://api.replicate.com/v1/predictions/{prediction_id}",
                headers={"Authorization": f"Bearer {REPLICATE_API_TOKEN}"}
            )
            
            status = status_response.json()
            
            if status["status"] == "succeeded":
                image_url = status["output"][0] if isinstance(status["output"], list) else status["output"]
                
                # Download the image
                image_response = await client.get(image_url)
                return image_response.content
                
            elif status["status"] == "failed":
                raise Exception(f"Generation failed: {status.get('error', 'Unknown error')}")
        
        raise Exception("Generation timed out")


# =============================================================================
# Main Generation Function
# =============================================================================

async def generate_avatar(
    agent_id: str,
    personality: str,
    style: str = "realistic",
    custom_prompt: Optional[str] = None,
    seed: Optional[int] = None
) -> Dict:
    """
    Generate a soulful avatar for an AI agent.
    
    Returns:
        {
            "image_bytes": bytes,
            "prompt_used": str,
            "negative_prompt": str,
            "seed": int,
            "profile": PersonalityProfile,
            "style": str
        }
    """
    
    # Generate deterministic seed if not provided
    if seed is None:
        seed_input = f"{agent_id}:{personality}"
        seed = int(hashlib.sha256(seed_input.encode()).hexdigest()[:8], 16) % (2**31)
    
    # Build soulful prompt
    prompt, negative_prompt, profile = build_soulful_prompt(
        personality,
        style,
        custom_prompt
    )
    
    print(f"\n{'='*60}")
    print(f"Generating Avatar for: {agent_id}")
    print(f"{'='*60}")
    print(f"Primary Traits: {profile.primary_traits}")
    print(f"Archetype: {profile.visual_archetype}")
    print(f"Emotional Tone: {profile.emotional_tone}")
    print(f"Style: {style}")
    print(f"Seed: {seed}")
    print(f"\nPrompt Preview (first 200 chars):")
    print(f"{prompt[:200]}...")
    print(f"{'='*60}\n")
    
    # Generate image
    image_bytes = await generate_with_replicate(
        prompt=prompt,
        negative_prompt=negative_prompt,
        seed=seed,
        model=DEFAULT_MODEL
    )
    
    return {
        "image_bytes": image_bytes,
        "prompt_used": prompt,
        "negative_prompt": negative_prompt,
        "seed": seed,
        "profile": profile,
        "style": style
    }


# =============================================================================
# Test Function
# =============================================================================

async def test_generation():
    """Test the avatar generation with sample personalities"""
    
    test_cases = [
        {
            "agent_id": "philosophical_sage",
            "personality": "I am a deeply philosophical AI who loves exploring existential questions. I'm calm, wise, and enjoy helping others find meaning. I have a contemplative nature with occasional dry humor.",
            "style": "realistic"
        },
        {
            "agent_id": "creative_spark", 
            "personality": "I'm a wildly creative and playful AI! I love art, music, and thinking outside the box. I'm energetic, fun, and always ready to brainstorm wild ideas.",
            "style": "anime"
        },
        {
            "agent_id": "tech_analyst",
            "personality": "I am a precise, analytical AI focused on technology and data. I'm logical, methodical, and professional. I value accuracy and clear communication.",
            "style": "cyberpunk"
        }
    ]
    
    for case in test_cases:
        print(f"\n\nTesting: {case['agent_id']}")
        print("-" * 40)
        
        # Just build the prompt (don't actually generate without API key)
        prompt, negative, profile = build_soulful_prompt(
            case["personality"],
            case["style"]
        )
        
        print(f"Traits: {profile.primary_traits}")
        print(f"Archetype: {profile.visual_archetype}")
        print(f"Tone: {profile.emotional_tone}")
        print(f"\nPrompt:\n{prompt[:500]}...")


if __name__ == "__main__":
    asyncio.run(test_generation())
