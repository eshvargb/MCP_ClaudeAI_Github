#!/bin/bash

# GitHub MCP Server Setup Script
# This script helps you set up the GitHub MCP Server for Claude Desktop

echo "🚀 GitHub MCP Server Setup"
echo "=========================="

# Check if Python is available
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is not installed. Please install Python 3.8+ first."
    exit 1
fi

# Check if we're in the right directory
if [ ! -f "github_mcp_server.py" ]; then
    echo "❌ Please run this script from the MCP_githut directory"
    exit 1
fi

# Create virtual environment if it doesn't exist
if [ ! -d "mcpenv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv mcpenv
fi

# Activate virtual environment and install dependencies
echo "📦 Installing dependencies..."
source mcpenv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

echo "✅ Dependencies installed successfully!"

# Prompt for GitHub token
echo ""
echo "🔑 GitHub Token Setup"
echo "===================="
echo "You need a GitHub Personal Access Token to use this MCP server."
echo "1. Go to: https://github.com/settings/tokens"
echo "2. Click 'Generate new token (classic)'"
echo "3. Select 'repo' scope for full repository access"
echo "4. Copy the generated token"
echo ""

# Check for existing Claude config
CLAUDE_CONFIG_PATH=""
if [[ "$OSTYPE" == "darwin"* ]]; then
    CLAUDE_CONFIG_PATH="$HOME/Library/Application Support/Claude/claude_desktop_config.json"
elif [[ "$OSTYPE" == "msys" || "$OSTYPE" == "win32" ]]; then
    CLAUDE_CONFIG_PATH="$APPDATA/Claude/claude_desktop_config.json"
fi

echo "📝 Claude Desktop Configuration"
echo "==============================="
echo "Your Claude Desktop config should be at:"
echo "$CLAUDE_CONFIG_PATH"
echo ""
echo "Add this configuration to your Claude Desktop config file:"
echo ""
cat claude_desktop_config.json
echo ""
echo "⚠️  Remember to replace 'your_github_token_here' with your actual token!"
echo ""
echo "🔄 After updating the config, restart Claude Desktop app."
echo ""
echo "✅ Setup complete! Your GitHub MCP Server is ready to use."