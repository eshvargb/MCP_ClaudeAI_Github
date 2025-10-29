# GitHub MCP Server - Example Usage

Once you have the GitHub MCP Server configured with Claude Desktop, you can use natural language commands to manage your GitHub repositories. Here are some examples:

## Creating Repositories

### Basic Repository Creation
```
Create a new GitHub repository called "my-awesome-project"
```

### Repository with Description and Settings
```
Create a private GitHub repository called "secret-project" with description "My confidential work" and initialize it with a README
```

### Repository with Templates
```
Create a new repository called "python-ml-project" with description "Machine learning project" using Python gitignore template and MIT license
```

### Full-Featured Repository
```
Create a new public repository called "web-app" with description "My web application", using Node.js gitignore template, MIT license, and initialize with README
```

## Listing and Viewing Repositories

### List All Your Repositories
```
Show me all my GitHub repositories
```

### List Repositories with Sorting
```
List my GitHub repositories sorted by creation date
```

### Get Specific Repository Info
```
Show me detailed information about my repository "username/project-name"
```

## Account Information

### View Your GitHub Profile
```
Show me my GitHub account information
```

### Check Repository Statistics
```
What are the details of my most recent repository?
```

## Repository Management

### Delete a Repository (Use Carefully!)
```
Delete my GitHub repository "username/old-project"
```

⚠️ **Warning**: Repository deletion is permanent and cannot be undone!

## Advanced Examples

### Create Multiple Repositories
```
I need to create three repositories:
1. "frontend-app" - A React frontend application (private, Node.js gitignore, MIT license)
2. "backend-api" - A Python API backend (private, Python gitignore, MIT license)  
3. "docs" - Documentation repository (public, initialized with README)
```

### Repository with Specific Configuration
```
Create a repository called "data-analysis" with these settings:
- Description: "Data analysis and visualization project"
- Private repository
- Python gitignore template
- Apache 2.0 license
- Initialize with README
```

## Tips for Best Results

1. **Be Specific**: Include details like repository name, description, privacy settings, and templates
2. **Use Natural Language**: The MCP server understands conversational commands
3. **Combine Operations**: You can ask for multiple operations in one request
4. **Check Results**: Always verify the repository was created as expected

## Common Repository Templates

### Gitignore Templates
- `Python` - For Python projects
- `Node` - For Node.js projects
- `React` - For React applications
- `Java` - For Java projects
- `Go` - For Go projects
- `Ruby` - For Ruby projects
- `Swift` - For Swift/iOS projects
- `Android` - For Android projects

### License Templates
- `mit` - MIT License
- `apache-2.0` - Apache License 2.0
- `gpl-3.0` - GNU General Public License v3.0
- `bsd-2-clause` - BSD 2-Clause License
- `bsd-3-clause` - BSD 3-Clause License
- `unlicense` - The Unlicense

## Error Handling

If you encounter issues:

1. **"GitHub client not initialized"**: Check your GITHUB_TOKEN in Claude config
2. **Rate limiting**: Wait a moment and try again (GitHub has API limits)
3. **Permission errors**: Ensure your token has `repo` scope permissions
4. **Repository already exists**: Choose a different name or check existing repos

## Security Best Practices

- Keep your GitHub token secure and never share it
- Use the minimum required permissions (but `repo` scope is needed for full functionality)
- Regularly review and rotate your access tokens
- Be cautious with repository deletion commands