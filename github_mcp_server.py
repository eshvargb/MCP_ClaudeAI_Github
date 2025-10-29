#!/usr/bin/env python3
"""
GitHub MCP Server

A Model Context Protocol server that provides GitHub repository management tools
for use with Claude AI Desktop app.
"""

import asyncio
import json
import logging
import os
from typing import Any, Dict, List, Optional, Union
from urllib.parse import urljoin

import httpx
from mcp.server import NotificationOptions, Server
from mcp.server.models import InitializationOptions
import mcp.server.stdio
import mcp.types as types

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("github-mcp-server")

class GitHubClient:
    """GitHub API client for repository operations."""
    
    def __init__(self, token: str):
        self.token = token
        self.base_url = "https://api.github.com"
        self.headers = {
            "Authorization": f"token {token}",
            "Accept": "application/vnd.github.v3+json",
            "User-Agent": "GitHub-MCP-Server/1.0"
        }
    
    async def create_repository(
        self,
        name: str,
        description: str = "",
        private: bool = False,
        auto_init: bool = True,
        gitignore_template: Optional[str] = None,
        license_template: Optional[str] = None
    ) -> Dict[str, Any]:
        """Create a new GitHub repository."""
        async with httpx.AsyncClient() as client:
            payload = {
                "name": name,
                "description": description,
                "private": private,
                "auto_init": auto_init
            }
            
            if gitignore_template:
                payload["gitignore_template"] = gitignore_template
            
            if license_template:
                payload["license_template"] = license_template
            
            response = await client.post(
                f"{self.base_url}/user/repos",
                headers=self.headers,
                json=payload
            )
            
            if response.status_code == 201:
                return response.json()
            else:
                response.raise_for_status()
    
    async def list_repositories(self, type: str = "owner", sort: str = "updated") -> List[Dict[str, Any]]:
        """List user repositories."""
        async with httpx.AsyncClient() as client:
            params = {
                "type": type,
                "sort": sort,
                "per_page": 30
            }
            
            response = await client.get(
                f"{self.base_url}/user/repos",
                headers=self.headers,
                params=params
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                response.raise_for_status()
    
    async def get_repository(self, owner: str, repo: str) -> Dict[str, Any]:
        """Get repository information."""
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.base_url}/repos/{owner}/{repo}",
                headers=self.headers
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                response.raise_for_status()
    
    async def delete_repository(self, owner: str, repo: str) -> bool:
        """Delete a repository."""
        async with httpx.AsyncClient() as client:
            response = await client.delete(
                f"{self.base_url}/repos/{owner}/{repo}",
                headers=self.headers
            )
            
            return response.status_code == 204
    
    async def get_user_info(self) -> Dict[str, Any]:
        """Get authenticated user information."""
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.base_url}/user",
                headers=self.headers
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                response.raise_for_status()

# Initialize the MCP server
server = Server("github-mcp-server")

# GitHub client will be initialized with token from environment
github_client: Optional[GitHubClient] = None

@server.list_tools()
async def handle_list_tools() -> List[types.Tool]:
    """List available GitHub tools."""
    return [
        types.Tool(
            name="create_github_repository",
            description="Create a new GitHub repository",
            inputSchema={
                "type": "object",
                "properties": {
                    "name": {
                        "type": "string",
                        "description": "Repository name"
                    },
                    "description": {
                        "type": "string",
                        "description": "Repository description",
                        "default": ""
                    },
                    "private": {
                        "type": "boolean",
                        "description": "Whether the repository should be private",
                        "default": False
                    },
                    "auto_init": {
                        "type": "boolean",
                        "description": "Whether to initialize with README",
                        "default": True
                    },
                    "gitignore_template": {
                        "type": "string",
                        "description": "Gitignore template name (e.g., 'Python', 'Node', 'React')"
                    },
                    "license_template": {
                        "type": "string",
                        "description": "License template name (e.g., 'mit', 'apache-2.0', 'gpl-3.0')"
                    }
                },
                "required": ["name"]
            }
        ),
        types.Tool(
            name="list_github_repositories",
            description="List GitHub repositories for the authenticated user",
            inputSchema={
                "type": "object",
                "properties": {
                    "type": {
                        "type": "string",
                        "enum": ["all", "owner", "member"],
                        "description": "Type of repositories to list",
                        "default": "owner"
                    },
                    "sort": {
                        "type": "string",
                        "enum": ["created", "updated", "pushed", "full_name"],
                        "description": "Sort order",
                        "default": "updated"
                    }
                }
            }
        ),
        types.Tool(
            name="get_github_repository",
            description="Get detailed information about a specific repository",
            inputSchema={
                "type": "object",
                "properties": {
                    "owner": {
                        "type": "string",
                        "description": "Repository owner username"
                    },
                    "repo": {
                        "type": "string",
                        "description": "Repository name"
                    }
                },
                "required": ["owner", "repo"]
            }
        ),
        types.Tool(
            name="delete_github_repository",
            description="Delete a GitHub repository (use with caution!)",
            inputSchema={
                "type": "object",
                "properties": {
                    "owner": {
                        "type": "string",
                        "description": "Repository owner username"
                    },
                    "repo": {
                        "type": "string",
                        "description": "Repository name"
                    }
                },
                "required": ["owner", "repo"]
            }
        ),
        types.Tool(
            name="get_github_user_info",
            description="Get information about the authenticated GitHub user",
            inputSchema={
                "type": "object",
                "properties": {}
            }
        )
    ]

@server.call_tool()
async def handle_call_tool(
    name: str, arguments: Dict[str, Any]
) -> List[types.TextContent]:
    """Handle tool calls."""
    if not github_client:
        return [types.TextContent(
            type="text",
            text="GitHub client not initialized. Please check your GITHUB_TOKEN environment variable."
        )]
    
    try:
        if name == "create_github_repository":
            result = await github_client.create_repository(
                name=arguments["name"],
                description=arguments.get("description", ""),
                private=arguments.get("private", False),
                auto_init=arguments.get("auto_init", True),
                gitignore_template=arguments.get("gitignore_template"),
                license_template=arguments.get("license_template")
            )
            
            return [types.TextContent(
                type="text",
                text=f"Successfully created repository '{result['name']}'!\n\n"
                     f"Repository URL: {result['html_url']}\n"
                     f"Clone URL (HTTPS): {result['clone_url']}\n"
                     f"Clone URL (SSH): {result['ssh_url']}\n"
                     f"Description: {result['description']}\n"
                     f"Private: {result['private']}\n"
                     f"Created: {result['created_at']}"
            )]
        
        elif name == "list_github_repositories":
            repos = await github_client.list_repositories(
                type=arguments.get("type", "owner"),
                sort=arguments.get("sort", "updated")
            )
            
            if not repos:
                return [types.TextContent(
                    type="text",
                    text="No repositories found."
                )]
            
            repo_list = []
            for repo in repos:
                repo_info = f"• {repo['name']} ({repo['full_name']})"
                if repo['description']:
                    repo_info += f" - {repo['description']}"
                repo_info += f"\n  URL: {repo['html_url']}"
                repo_info += f"\n  Private: {repo['private']}"
                repo_info += f"\n  Updated: {repo['updated_at']}\n"
                repo_list.append(repo_info)
            
            return [types.TextContent(
                type="text",
                text=f"Found {len(repos)} repositories:\n\n" + "\n".join(repo_list)
            )]
        
        elif name == "get_github_repository":
            repo = await github_client.get_repository(
                owner=arguments["owner"],
                repo=arguments["repo"]
            )
            
            return [types.TextContent(
                type="text",
                text=f"Repository: {repo['full_name']}\n"
                     f"Description: {repo['description'] or 'No description'}\n"
                     f"URL: {repo['html_url']}\n"
                     f"Clone URL (HTTPS): {repo['clone_url']}\n"
                     f"Clone URL (SSH): {repo['ssh_url']}\n"
                     f"Language: {repo['language'] or 'Not specified'}\n"
                     f"Stars: {repo['stargazers_count']}\n"
                     f"Forks: {repo['forks_count']}\n"
                     f"Issues: {repo['open_issues_count']}\n"
                     f"Private: {repo['private']}\n"
                     f"Created: {repo['created_at']}\n"
                     f"Last Updated: {repo['updated_at']}\n"
                     f"Default Branch: {repo['default_branch']}"
            )]
        
        elif name == "delete_github_repository":
            success = await github_client.delete_repository(
                owner=arguments["owner"],
                repo=arguments["repo"]
            )
            
            if success:
                return [types.TextContent(
                    type="text",
                    text=f"Successfully deleted repository {arguments['owner']}/{arguments['repo']}"
                )]
            else:
                return [types.TextContent(
                    type="text",
                    text=f"Failed to delete repository {arguments['owner']}/{arguments['repo']}"
                )]
        
        elif name == "get_github_user_info":
            user = await github_client.get_user_info()
            
            return [types.TextContent(
                type="text",
                text=f"GitHub User Information:\n"
                     f"Username: {user['login']}\n"
                     f"Name: {user['name'] or 'Not specified'}\n"
                     f"Email: {user['email'] or 'Not public'}\n"
                     f"Bio: {user['bio'] or 'No bio'}\n"
                     f"Location: {user['location'] or 'Not specified'}\n"
                     f"Company: {user['company'] or 'Not specified'}\n"
                     f"Blog: {user['blog'] or 'None'}\n"
                     f"Public Repos: {user['public_repos']}\n"
                     f"Public Gists: {user['public_gists']}\n"
                     f"Followers: {user['followers']}\n"
                     f"Following: {user['following']}\n"
                     f"Profile URL: {user['html_url']}\n"
                     f"Created: {user['created_at']}"
            )]
        
        else:
            return [types.TextContent(
                type="text",
                text=f"Unknown tool: {name}"
            )]
    
    except Exception as e:
        logger.error(f"Error in tool {name}: {str(e)}")
        return [types.TextContent(
            type="text",
            text=f"Error executing {name}: {str(e)}"
        )]

async def main():
    """Main entry point for the MCP server."""
    import sys
    global github_client
    
    # Check if running in test mode
    if len(sys.argv) > 1 and sys.argv[1] == "--test":
        print("🧪 Running GitHub MCP Server in test mode")
        print("==========================================")
        print("This server is designed to run with Claude Desktop app.")
        print("For testing, please use: python test_server.py test")
        return
    
    # Initialize GitHub client with token from environment
    github_token = os.getenv("GITHUB_TOKEN")
    if not github_token:
        logger.error("GITHUB_TOKEN environment variable not set")
        logger.error("This server should be run by Claude Desktop app, not directly")
        logger.error("Please configure Claude Desktop with the provided configuration")
        raise ValueError("GITHUB_TOKEN environment variable is required")
    
    github_client = GitHubClient(github_token)
    logger.info("GitHub MCP Server initialized successfully")
    
    # Run the server using stdio transport
    async with mcp.server.stdio.stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            InitializationOptions(
                server_name="github-mcp-server",
                server_version="1.0.0",
                capabilities=server.get_capabilities(
                    notification_options=NotificationOptions(),
                    experimental_capabilities={},
                ),
            ),
        )

if __name__ == "__main__":
    asyncio.run(main())