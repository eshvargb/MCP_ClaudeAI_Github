# GitHub MCP Server

A Model Context Protocol (MCP) server that provides GitHub repository management tools for use with Claude AI Desktop app.

## Features

- **Create repositories**: Create new GitHub repositories with customizable settings
- **List repositories**: View your GitHub repositories with filtering options
- **Get repository info**: Retrieve detailed information about specific repositories  
- **Delete repositories**: Remove repositories (use with caution!)
- **User information**: Get details about your GitHub account

## Setup

### Prerequisites

1. **Python 3.8+** installed on your system
2. **GitHub Personal Access Token** with repository permissions
3. **Claude Desktop app** installed

### Installation

1. Clone or download this MCP server:
```bash
cd /Users/Projects/MCP_githut
```

2. Create and activate a virtual environment:
```bash
python3 -m venv mcpenv
source mcpenv/bin/activate  # On macOS/Linux
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Create a GitHub Personal Access Token:
   - Go to GitHub Settings → Developer settings → Personal access tokens → Tokens (classic)
   - Click "Generate new token (classic)"
   - Select scopes: `repo` (for full repository access)
   - Copy the generated token

### Claude Desktop Configuration

1. Find your Claude Desktop configuration file:
   - **macOS**: `~/Library/Application Support/Claude/claude_desktop_config.json`
   - **Windows**: `%APPDATA%\Claude\claude_desktop_config.json`

2. Add the MCP server configuration:
```json
{
  "mcpServers": {
    "github": {
      "command": "/Users/Projects/MCP_githut/mcpenv/bin/python",
      "args": ["/Users/Projects/MCP_githut/github_mcp_server.py"],
      "env": {
        "GITHUB_TOKEN": "your_github_token_here"
      }
    }
  }
}
```

3. Replace `your_github_token_here` with your actual GitHub token

4. Restart Claude Desktop app

## Usage

Once configured, you can use these tools in Claude Desktop:

### Create a Repository
```
Create a new GitHub repository called "my-awesome-project" with description "A cool new project" and make it private
```

### List Your Repositories
```
Show me my GitHub repositories, sorted by most recently updated
```

### Get Repository Information
```
Get detailed information about the repository "username/repository-name"
```

### Delete a Repository
```
Delete the repository "username/old-project" (be careful with this!)
```

### Get User Information
```
Show me my GitHub account information
```

## Available Tools

| Tool | Description | Parameters |
|------|-------------|------------|
| `create_github_repository` | Create a new repository | name, description, private, auto_init, gitignore_template, license_template |
| `list_github_repositories` | List user repositories | type, sort |
| `get_github_repository` | Get repository details | owner, repo |
| `delete_github_repository` | Delete a repository | owner, repo |
| `get_github_user_info` | Get user account info | none |

## Security Notes

- Your GitHub token is stored only in the Claude Desktop configuration
- The token requires repository permissions to function properly
- Keep your token secure and never share it
- You can revoke the token anytime from GitHub settings

## Troubleshooting

### Common Issues

1. **"GitHub client not initialized"**
   - Check that GITHUB_TOKEN is set in the Claude config
   - Verify the token has repository permissions

2. **"Command not found" errors**
   - Ensure the Python path in Claude config is correct
   - Verify the virtual environment is properly set up

3. **API rate limits**
   - GitHub has rate limits for API calls
   - The server handles basic rate limiting gracefully

### Logs

Check Claude Desktop logs for detailed error information:
- **macOS**: `~/Library/Logs/Claude/`
- **Windows**: `%APPDATA%\Claude\logs\`

## Development

To modify or extend the server:

1. Edit `github_mcp_server.py`
2. Add new tools by:
   - Adding tool definitions in `handle_list_tools()`
   - Implementing tool logic in `handle_call_tool()`
3. Test your changes by restarting Claude Desktop

## License

This project is open source and available under the MIT License.