# 🚀 GitHub MCP Server

[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![MCP Protocol](https://img.shields.io/badge/MCP-Compatible-green.svg)](https://modelcontextprotocol.io/)
[![Enterprise Ready](https://img.shields.io/badge/Enterprise-Ready-purple.svg)](./ENTERPRISE_DEPLOYMENT.md)

## 🎯 **Overview**

Comprehensive **Model Context Protocol (MCP) server** for GitHub integration with 15+ powerful tools for repository management, analytics, and insights. Transform your GitHub workflow with advanced search, AI-powered analysis, and organization intelligence.

**Key Capabilities:**
- 🛠️ Complete repository lifecycle management (create, analyze, manage, delete)
- 🧠 AI-powered repository health scoring and insights
- 🔍 Advanced search with filters, trending analysis, and discovery tools
- 🏢 Organization-wide analytics and technology stack insights
- � User profiles, contributor analysis, and team collaboration metrics

## 🛠️ **GitHub Tools Overview**

| Category | Tools | GitHub Capabilities |
|----------|-------|---------------------|
| **Repository Management** | 5 tools | Create repos with templates, list & filter repositories, get detailed repo info, safe deletion, user profiles |
| **Analytics & Intelligence** | 3 tools | Repository health scoring, contributor analytics, issue/PR pattern analysis, development insights |
| **Search & Discovery** | 2 tools | Multi-filter repository search, trending repository detection, technology discovery |
| **Organization Intelligence** | 1 tool | Organization portfolio analysis, technology stack insights, team collaboration metrics |
| **System Management** | 3 tools | Performance monitoring, API usage tracking, system health checks |

**What You Can Do:**
- 🏗️ **Repository Operations**: Create, configure, analyze, and manage GitHub repositories
- 📊 **Deep Analytics**: Get health scores, contributor patterns, and development insights  
- � **Smart Discovery**: Find repositories by language, activity, stars, and custom filters
- 🏢 **Organization Insights**: Analyze entire organization portfolios and technology stacks

## 🚀 **Quick Setup**

### Prerequisites
- Python 3.8+
- GitHub Personal Access Token (`repo`, `user` permissions)
- Claude Desktop app

### Installation
```bash
# 1. Clone repository
git clone https://github.com/your-username/github-mcp-server.git
cd github-mcp-server

# 2. Setup environment
python3 -m venv mcpenv
source mcpenv/bin/activate  # On Windows: mcpenv\Scripts\activate
pip install -r requirements.txt

# 3. Configure GitHub token
export GITHUB_TOKEN="your_github_token_here"  # Or create .env file
```

### Claude Desktop Configuration
Add to `~/.config/claude-desktop/claude_desktop_config.json`:
```json
{
  "mcp": {
    "servers": {
      "github": {
        "command": "python3",
        "args": ["/path/to/github_mcp_server.py"],
        "env": {
          "GITHUB_TOKEN": "your_github_token_here"
        }
      }
    }
  }
}
```

**Restart Claude Desktop** to activate the MCP server.

## 💡 **GitHub Tool Examples**

### Repository Management
```
Create a new repository "my-project" with Python template and MIT license
```
```
List all my repositories sorted by last activity with health indicators
```
```
Get detailed analytics for "facebook/react" including contributor diversity and code metrics
```

### Advanced Search & Discovery
```
Search for trending machine learning repositories created in 2024 with 1000+ stars
```
```
Find Go microservice repositories with active development and good documentation
```
```
Get trending repositories in artificial intelligence with growth metrics
```

### Organization Intelligence  
```
Analyze organization "microsoft" technology stack and portfolio health
```
```
Get insights on team collaboration patterns for "kubernetes/kubernetes"
```

### Analytics & Insights
```
Analyze issue resolution patterns and PR workflow efficiency for any repository
```
```
Get AI-powered repository health scoring with actionable recommendations
```

## 🎯 **Why This GitHub MCP Server?**

**Comprehensive GitHub Integration:**
- **Complete Workflow**: From repository creation to advanced analytics and insights
- **AI-Powered Analysis**: Intelligent health scoring, pattern recognition, and recommendations
- **Organization Scale**: Handle individual repos to entire organization portfolios
- **Developer Focused**: Built by developers, for developers, with real-world use cases

**Key GitHub Features:**
- 🏗️ **Repository Lifecycle**: Create, configure, analyze, manage, and delete repositories
- 📊 **Advanced Analytics**: Health scoring (A+ to F), contributor analysis, development patterns
- � **Smart Discovery**: Multi-dimensional search with language, activity, and quality filters
- 🏢 **Organization Intelligence**: Portfolio analytics, technology stack insights, team metrics

## 📚 **Complete GitHub Toolset** (15 Tools)

### 🏗️ **Repository Management** (5 tools)
- **`create_github_repository`** - Create repositories with templates, licenses, and configurations
- **`list_github_repositories`** - List and filter repositories with sorting and metadata
- **`get_github_repository`** - Get detailed repository information and statistics
- **`delete_github_repository`** - Safely delete repositories with confirmation
- **`get_github_user_info`** - Get user profiles, activity, and contribution metrics

### 🧠 **Analytics & Intelligence** (3 tools)  
- **`get_repository_analytics`** - Comprehensive repo health scoring and contributor analysis
- **`get_repository_insights`** - AI-powered insights and development pattern analysis
- **`analyze_repository_issues`** - Issue/PR workflow analysis and resolution patterns

### 🔍 **Search & Discovery** (2 tools)
- **`search_repositories_advanced`** - Multi-filter search by language, stars, activity, dates
- **`get_trending_repositories`** - Discover trending repositories with growth metrics

### 🏢 **Organization Intelligence** (1 tool)
- **`get_organization_insights`** - Organization portfolio analytics and technology stack insights

### ⚙️ **System Management** (3 tools)
- **`get_cache_statistics`** - Monitor system performance and usage patterns
- **`clear_cache`** - Manage cached data and refresh information  
- **`get_rate_limit_status`** - Track GitHub API usage and limits

## 🔒 **GitHub Integration & Security**

**GitHub API Integration:**
- Full GitHub REST API v3 integration with comprehensive error handling
- Support for personal access tokens with minimal required permissions
- Automatic rate limit detection and management
- Real-time API usage monitoring and optimization

**Security Best Practices:**
- Secure token storage in environment variables only
- Minimal required GitHub permissions (`repo`, `user`, optional `read:org`)
- HTTPS-only API communication with request validation
- No sensitive data logging or persistent storage

## 📚 **Documentation & Testing**

- **[Advanced Usage Guide](ADVANCED_USAGE_GUIDE.md)** - Complete feature walkthrough
- **[Enterprise Deployment](ENTERPRISE_DEPLOYMENT.md)** - Production setup and scaling  
- **[Comprehensive Tests](test_comprehensive.py)** - Full test suite with benchmarks
- **[Live Demo](showcase_demo.py)** - Interactive demonstration script

## 🧪 **Testing**

```bash
# Quick health check
python test_server.py --quick

# Full test suite  
python test_comprehensive.py

# Interactive demo
python showcase_demo.py
```

## 🤝 **Contributing**

Contributions welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Add tests for new functionality
4. Submit a pull request with clear description

## � **License**

MIT License - see LICENSE file for details.

---

**Built for enterprise-grade GitHub integration and AI-powered analytics** 🚀

---

## 🤝 **Contributing & Development**

### � **Development Setup**

<details>
<summary><strong>Developer Environment</strong> - Click to expand</summary>