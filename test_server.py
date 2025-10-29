#!/usr/bin/env python3
"""
Test script for GitHub MCP Server
"""

import asyncio
import json
import os
import sys
from github_mcp_server import GitHubClient

async def test_github_client():
    """Test the GitHub client functionality."""
    print("🧪 Testing GitHub MCP Server")
    print("============================")
    
    # Check for GitHub token
    github_token = os.getenv("GITHUB_TOKEN")
    if not github_token:
        print("❌ GITHUB_TOKEN environment variable not set")
        print("   Please set your GitHub token: export GITHUB_TOKEN=your_token_here")
        return False
    
    print("✅ GitHub token found")
    
    try:
        # Initialize client
        client = GitHubClient(github_token)
        print("✅ GitHub client initialized")
        
        # Test user info
        print("\n📋 Testing user info...")
        user_info = await client.get_user_info()
        print(f"✅ Connected as: {user_info['login']} ({user_info['name']})")
        
        # Test listing repositories
        print("\n📋 Testing repository listing...")
        repos = await client.list_repositories()
        print(f"✅ Found {len(repos)} repositories")
        
        if repos:
            print(f"   Latest repo: {repos[0]['name']}")
        
        print("\n✅ All tests passed! MCP server is ready to use.")
        return True
        
    except Exception as e:
        print(f"❌ Test failed: {str(e)}")
        return False

def print_usage_instructions():
    """Print instructions for using the MCP server."""
    print("\n🚀 Setup Instructions")
    print("====================")
    print("1. Get a GitHub Personal Access Token:")
    print("   - Go to: https://github.com/settings/tokens")
    print("   - Create new token with 'repo' scope")
    print("")
    print("2. Configure Claude Desktop:")
    print("   - Location: ~/Library/Application Support/Claude/claude_desktop_config.json")
    print("   - Add the configuration from claude_desktop_config.json")
    print("   - Replace 'your_github_token_here' with your actual token")
    print("")
    print("3. Restart Claude Desktop app")
    print("")
    print("4. Test in Claude with commands like:")
    print("   - 'Create a new GitHub repository called test-repo'")
    print("   - 'List my GitHub repositories'")
    print("   - 'Show my GitHub account information'")

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "test":
        # Run tests
        success = asyncio.run(test_github_client())
        if not success:
            sys.exit(1)
    else:
        # Show usage instructions
        print_usage_instructions()