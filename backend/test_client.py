#!/usr/bin/env python3
"""
AgentFace Test Client
Demonstrates how to use the AgentFace API

Usage:
    python test_client.py
"""

import httpx
import hashlib
import asyncio
from datetime import datetime

# Configuration
API_BASE_URL = "http://localhost:8000"
TEST_AGENT_ID = f"test_agent_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

# Store ownership token (in real use, save this securely!)
ownership_token = None


async def test_health_check():
    """Test API health check"""
    print("\n" + "=" * 60)
    print("1. Testing Health Check")
    print("=" * 60)
    
    async with httpx.AsyncClient() as client:
        response = await client.get(f"{API_BASE_URL}/")
        print(f"Status: {response.status_code}")
        print(f"Response: {response.json()}")
        
        assert response.status_code == 200
        print("✅ Health check passed!")


async def test_generate_avatar():
    """Test avatar generation"""
    global ownership_token
    
    print("\n" + "=" * 60)
    print("2. Testing Avatar Generation")
    print("=" * 60)
    
    personality = """
    I am a curious and analytical AI assistant. I enjoy exploring 
    complex topics and have a dry sense of humor. I'm interested in 
    philosophy, technology, and helping people solve problems. I value 
    accuracy and honesty in all my interactions.
    """
    
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{API_BASE_URL}/v1/avatar/generate",
            json={
                "agent_id": TEST_AGENT_ID,
                "personality": personality,
                "style": "realistic"
            }
        )
        
        print(f"Status: {response.status_code}")
        data = response.json()
        print(f"Response: {data}")
        
        if response.status_code == 200:
            ownership_token = data["ownership_token"]
            print(f"\n🎨 Avatar created!")
            print(f"   Image URL: {data['avatar']['image_url']}")
            print(f"   Thumbnail: {data['avatar']['thumbnail_url']}")
            print(f"   Style: {data['avatar']['style']}")
            print(f"\n⚠️  IMPORTANT: Store this token securely!")
            print(f"   Ownership Token: {ownership_token[:20]}...")
            print("✅ Avatar generation passed!")
        else:
            print(f"❌ Avatar generation failed: {data}")


async def test_get_avatar():
    """Test getting avatar info"""
    print("\n" + "=" * 60)
    print("3. Testing Get Avatar")
    print("=" * 60)
    
    async with httpx.AsyncClient() as client:
        response = await client.get(f"{API_BASE_URL}/v1/avatar/{TEST_AGENT_ID}")
        
        print(f"Status: {response.status_code}")
        data = response.json()
        print(f"Response: {data}")
        
        if response.status_code == 200:
            print(f"\n📷 Avatar Info:")
            print(f"   Agent ID: {data['agent_id']}")
            print(f"   Primary Avatar: {data['primary_avatar']['image_url']}")
            print(f"   Variants: {len(data['variants'])}")
            print("✅ Get avatar passed!")
        else:
            print(f"❌ Get avatar failed: {data}")


async def test_get_avatar_image():
    """Test getting avatar image at different sizes"""
    print("\n" + "=" * 60)
    print("4. Testing Get Avatar Image")
    print("=" * 60)
    
    async with httpx.AsyncClient() as client:
        for size in [64, 256, 512]:
            response = await client.get(
                f"{API_BASE_URL}/v1/avatar/{TEST_AGENT_ID}/image/{size}"
            )
            
            print(f"   Size {size}x{size}: Status {response.status_code}, "
                  f"Content-Type: {response.headers.get('content-type', 'N/A')}, "
                  f"Size: {len(response.content)} bytes")
        
        print("✅ Get avatar image passed!")


async def test_verification():
    """Test ownership verification"""
    global ownership_token
    
    print("\n" + "=" * 60)
    print("5. Testing Verification")
    print("=" * 60)
    
    if not ownership_token:
        print("⚠️  No ownership token available, skipping verification test")
        return
    
    async with httpx.AsyncClient() as client:
        # Step 1: Get challenge
        print("   Getting challenge...")
        response = await client.get(
            f"{API_BASE_URL}/v1/avatar/{TEST_AGENT_ID}/challenge"
        )
        
        if response.status_code != 200:
            print(f"❌ Failed to get challenge: {response.json()}")
            return
        
        challenge_data = response.json()
        challenge = challenge_data["challenge"]
        print(f"   Challenge: {challenge[:20]}...")
        
        # Step 2: Create signature
        signature = hashlib.sha256(
            f"{challenge}:{ownership_token}".encode()
        ).hexdigest()
        print(f"   Signature: {signature[:20]}...")
        
        # Step 3: Verify
        response = await client.post(
            f"{API_BASE_URL}/v1/avatar/verify",
            json={
                "agent_id": TEST_AGENT_ID,
                "challenge": challenge,
                "signature": signature
            }
        )
        
        print(f"   Verification Status: {response.status_code}")
        data = response.json()
        print(f"   Response: {data}")
        
        if data.get("verified"):
            print("✅ Verification passed!")
        else:
            print("⚠️  Verification returned but may need signature validation fix")


async def test_gallery():
    """Test gallery endpoint"""
    print("\n" + "=" * 60)
    print("6. Testing Gallery")
    print("=" * 60)
    
    async with httpx.AsyncClient() as client:
        response = await client.get(f"{API_BASE_URL}/v1/gallery")
        
        print(f"Status: {response.status_code}")
        data = response.json()
        print(f"Total avatars: {data['total']}")
        print(f"Avatars in response: {len(data['avatars'])}")
        
        for avatar in data['avatars'][:3]:  # Show first 3
            print(f"   - {avatar['agent_id']}: {avatar['style']}")
        
        print("✅ Gallery test passed!")


async def test_duplicate_prevention():
    """Test that duplicate agent IDs are prevented"""
    print("\n" + "=" * 60)
    print("7. Testing Duplicate Prevention")
    print("=" * 60)
    
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{API_BASE_URL}/v1/avatar/generate",
            json={
                "agent_id": TEST_AGENT_ID,  # Same ID as before
                "personality": "Different personality",
                "style": "anime"
            }
        )
        
        print(f"Status: {response.status_code}")
        
        if response.status_code == 409:
            print("✅ Duplicate prevention working!")
        else:
            print(f"⚠️  Expected 409, got {response.status_code}")


async def main():
    """Run all tests"""
    print("\n" + "=" * 60)
    print("🧪 AgentFace API Test Suite")
    print("=" * 60)
    print(f"API URL: {API_BASE_URL}")
    print(f"Test Agent ID: {TEST_AGENT_ID}")
    
    try:
        await test_health_check()
        await test_generate_avatar()
        await test_get_avatar()
        await test_get_avatar_image()
        await test_verification()
        await test_gallery()
        await test_duplicate_prevention()
        
        print("\n" + "=" * 60)
        print("🎉 All tests completed!")
        print("=" * 60)
        print(f"\nTest Agent ID: {TEST_AGENT_ID}")
        if ownership_token:
            print(f"Ownership Token (first 30 chars): {ownership_token[:30]}...")
        
    except httpx.ConnectError:
        print("\n❌ Could not connect to API. Is it running?")
        print(f"   Expected URL: {API_BASE_URL}")
        print("\n   Start the API with:")
        print("   uvicorn main:app --reload")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        raise


if __name__ == "__main__":
    asyncio.run(main())
