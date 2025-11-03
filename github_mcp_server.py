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
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Union, Tuple
from urllib.parse import urljoin
from dataclasses import dataclass
from collections import defaultdict
import hashlib
import time

import httpx
from mcp.server import NotificationOptions, Server
from mcp.server.models import InitializationOptions
import mcp.server.stdio
import mcp.types as types

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("github-mcp-server")

@dataclass
class CacheEntry:
    """Cache entry with TTL support."""
    data: Any
    timestamp: float
    ttl: int = 300  # 5 minutes default

    def is_expired(self) -> bool:
        return time.time() - self.timestamp > self.ttl

@dataclass 
class RepositoryAnalytics:
    """Repository analytics data structure."""
    total_commits: int
    contributors: List[Dict[str, Any]]
    languages: Dict[str, int]
    activity_timeline: List[Dict[str, Any]]
    code_metrics: Dict[str, Any]
    health_score: float

class SmartCache:
    """Intelligent caching system with TTL and invalidation."""
    
    def __init__(self):
        self._cache: Dict[str, CacheEntry] = {}
        self._access_count: Dict[str, int] = defaultdict(int)
        
    def get(self, key: str) -> Optional[Any]:
        if key in self._cache:
            entry = self._cache[key]
            if not entry.is_expired():
                self._access_count[key] += 1
                return entry.data
            else:
                del self._cache[key]
        return None
    
    def set(self, key: str, data: Any, ttl: int = 300):
        self._cache[key] = CacheEntry(data, time.time(), ttl)
    
    def invalidate_pattern(self, pattern: str):
        """Invalidate cache entries matching pattern."""
        keys_to_remove = [k for k in self._cache.keys() if pattern in k]
        for key in keys_to_remove:
            del self._cache[key]
    
    def get_stats(self) -> Dict[str, Any]:
        return {
            "entries": len(self._cache),
            "access_counts": dict(self._access_count),
            "expired": sum(1 for entry in self._cache.values() if entry.is_expired())
        }

class GitHubClient:
    """Advanced GitHub API client with analytics and caching."""
    
    def __init__(self, token: str):
        self.token = token
        self.base_url = "https://api.github.com"
        self.headers = {
            "Authorization": f"token {token}",
            "Accept": "application/vnd.github.v3+json",
            "User-Agent": "GitHub-MCP-Server-Advanced/2.0"
        }
        self.cache = SmartCache()
        self._rate_limit_remaining = 5000
        self._rate_limit_reset = time.time() + 3600
    
    async def _make_request(self, method: str, url: str, **kwargs) -> httpx.Response:
        """Enhanced HTTP request with rate limiting and retry logic."""
        max_retries = 3
        backoff_factor = 1
        
        for attempt in range(max_retries):
            try:
                async with httpx.AsyncClient(timeout=30.0) as client:
                    response = await client.request(method, url, headers=self.headers, **kwargs)
                    
                    # Update rate limit info
                    self._rate_limit_remaining = int(response.headers.get('X-RateLimit-Remaining', 0))
                    self._rate_limit_reset = int(response.headers.get('X-RateLimit-Reset', time.time()))
                    
                    if response.status_code == 403 and 'rate limit' in response.text.lower():
                        wait_time = max(self._rate_limit_reset - time.time(), 60)
                        logger.warning(f"Rate limit exceeded. Waiting {wait_time}s")
                        await asyncio.sleep(wait_time)
                        continue
                    
                    if response.status_code >= 500 and attempt < max_retries - 1:
                        wait_time = backoff_factor * (2 ** attempt)
                        logger.warning(f"Server error {response.status_code}. Retrying in {wait_time}s")
                        await asyncio.sleep(wait_time)
                        continue
                    
                    return response
                    
            except httpx.TimeoutException:
                if attempt < max_retries - 1:
                    wait_time = backoff_factor * (2 ** attempt)
                    logger.warning(f"Request timeout. Retrying in {wait_time}s")
                    await asyncio.sleep(wait_time)
                    continue
                raise
            except Exception as e:
                logger.error(f"Request failed: {str(e)}")
                if attempt == max_retries - 1:
                    raise
                await asyncio.sleep(backoff_factor * (2 ** attempt))
        
        raise Exception("Max retries exceeded")
    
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
        cache_key = "user_info"
        cached = self.cache.get(cache_key)
        if cached:
            return cached
        
        response = await self._make_request("GET", f"{self.base_url}/user")
        if response.status_code == 200:
            data = response.json()
            self.cache.set(cache_key, data, ttl=600)  # Cache for 10 minutes
            return data
        else:
            response.raise_for_status()
    
    async def get_repository_analytics(self, owner: str, repo: str) -> RepositoryAnalytics:
        """Get comprehensive repository analytics."""
        cache_key = f"analytics_{owner}_{repo}"
        cached = self.cache.get(cache_key)
        if cached:
            return cached
        
        # Gather analytics data in parallel
        tasks = [
            self._get_commit_activity(owner, repo),
            self._get_contributors_stats(owner, repo),
            self._get_languages(owner, repo),
            self._get_code_frequency(owner, repo),
            self._get_participation_stats(owner, repo)
        ]
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        commits_data = results[0] if not isinstance(results[0], Exception) else []
        contributors_data = results[1] if not isinstance(results[1], Exception) else []
        languages_data = results[2] if not isinstance(results[2], Exception) else {}
        frequency_data = results[3] if not isinstance(results[3], Exception) else []
        participation_data = results[4] if not isinstance(results[4], Exception) else {}
        
        # Calculate metrics
        total_commits = sum(week.get('total', 0) for week in commits_data)
        health_score = self._calculate_health_score(
            total_commits, len(contributors_data), languages_data, frequency_data
        )
        
        analytics = RepositoryAnalytics(
            total_commits=total_commits,
            contributors=contributors_data,
            languages=languages_data,
            activity_timeline=commits_data,
            code_metrics={
                'frequency': frequency_data,
                'participation': participation_data,
                'contributors_count': len(contributors_data),
                'primary_language': max(languages_data.keys(), key=languages_data.get) if languages_data else None
            },
            health_score=health_score
        )
        
        self.cache.set(cache_key, analytics, ttl=1800)  # Cache for 30 minutes
        return analytics
    
    async def _get_commit_activity(self, owner: str, repo: str) -> List[Dict[str, Any]]:
        """Get commit activity by week."""
        response = await self._make_request("GET", f"{self.base_url}/repos/{owner}/{repo}/stats/commit_activity")
        return response.json() if response.status_code == 200 else []
    
    async def _get_contributors_stats(self, owner: str, repo: str) -> List[Dict[str, Any]]:
        """Get contributors statistics."""
        response = await self._make_request("GET", f"{self.base_url}/repos/{owner}/{repo}/stats/contributors")
        return response.json() if response.status_code == 200 else []
    
    async def _get_languages(self, owner: str, repo: str) -> Dict[str, int]:
        """Get repository languages."""
        response = await self._make_request("GET", f"{self.base_url}/repos/{owner}/{repo}/languages")
        return response.json() if response.status_code == 200 else {}
    
    async def _get_code_frequency(self, owner: str, repo: str) -> List[List[int]]:
        """Get code frequency (additions/deletions per week)."""
        response = await self._make_request("GET", f"{self.base_url}/repos/{owner}/{repo}/stats/code_frequency")
        return response.json() if response.status_code == 200 else []
    
    async def _get_participation_stats(self, owner: str, repo: str) -> Dict[str, Any]:
        """Get participation statistics."""
        response = await self._make_request("GET", f"{self.base_url}/repos/{owner}/{repo}/stats/participation")
        return response.json() if response.status_code == 200 else {}
    
    def _calculate_health_score(self, commits: int, contributors: int, languages: Dict, frequency: List) -> float:
        """Calculate repository health score based on various metrics."""
        score = 0.0
        
        # Commit activity score (0-30 points)
        if commits > 1000:
            score += 30
        elif commits > 500:
            score += 25
        elif commits > 100:
            score += 20
        elif commits > 10:
            score += 10
        
        # Contributors diversity score (0-25 points)
        if contributors > 20:
            score += 25
        elif contributors > 10:
            score += 20
        elif contributors > 5:
            score += 15
        elif contributors > 1:
            score += 10
        
        # Language diversity score (0-15 points)
        lang_count = len(languages)
        if lang_count > 5:
            score += 15
        elif lang_count > 3:
            score += 12
        elif lang_count > 1:
            score += 8
        elif lang_count == 1:
            score += 5
        
        # Recent activity score (0-30 points)
        if frequency:
            recent_activity = sum(week[1] + abs(week[2]) for week in frequency[-4:])  # Last 4 weeks
            if recent_activity > 1000:
                score += 30
            elif recent_activity > 500:
                score += 25
            elif recent_activity > 100:
                score += 20
            elif recent_activity > 10:
                score += 10
        
        return min(score, 100.0)  # Cap at 100
    
    async def get_repository_insights(self, owner: str, repo: str) -> Dict[str, Any]:
        """Get AI-powered repository insights."""
        cache_key = f"insights_{owner}_{repo}"
        cached = self.cache.get(cache_key)
        if cached:
            return cached
            
        # Get basic repo info and analytics
        repo_info = await self.get_repository(owner, repo)
        analytics = await self.get_repository_analytics(owner, repo)
        
        # Get additional insights
        issues_response = await self._make_request("GET", f"{self.base_url}/repos/{owner}/{repo}/issues", params={"state": "all", "per_page": 100})
        prs_response = await self._make_request("GET", f"{self.base_url}/repos/{owner}/{repo}/pulls", params={"state": "all", "per_page": 100})
        
        issues = issues_response.json() if issues_response.status_code == 200 else []
        pulls = prs_response.json() if prs_response.status_code == 200 else []
        
        # Analyze patterns
        insights = {
            "repository_health": {
                "score": analytics.health_score,
                "grade": self._get_health_grade(analytics.health_score),
                "factors": self._analyze_health_factors(analytics, repo_info)
            },
            "development_patterns": {
                "commit_frequency": self._analyze_commit_patterns(analytics.activity_timeline),
                "contributor_activity": self._analyze_contributor_patterns(analytics.contributors),
                "code_evolution": self._analyze_code_evolution(analytics.code_metrics.get('frequency', []))
            },
            "maintenance_insights": {
                "issue_resolution_rate": self._calculate_issue_resolution_rate(issues),
                "pr_merge_rate": self._calculate_pr_merge_rate(pulls),
                "maintenance_burden": self._assess_maintenance_burden(issues, pulls)
            },
            "recommendations": self._generate_recommendations(analytics, repo_info, issues, pulls)
        }
        
        self.cache.set(cache_key, insights, ttl=3600)  # Cache for 1 hour
        return insights
    
    def _get_health_grade(self, score: float) -> str:
        """Convert health score to letter grade."""
        if score >= 90: return "A+"
        elif score >= 85: return "A"
        elif score >= 80: return "B+"
        elif score >= 75: return "B"
        elif score >= 70: return "C+"
        elif score >= 65: return "C"
        elif score >= 60: return "D+"
        elif score >= 55: return "D"
        else: return "F"
    
    def _analyze_health_factors(self, analytics: RepositoryAnalytics, repo_info: Dict) -> List[str]:
        """Analyze factors contributing to repository health."""
        factors = []
        
        if analytics.total_commits > 500:
            factors.append("Strong commit history")
        if len(analytics.contributors) > 5:
            factors.append("Active contributor community")
        if len(analytics.languages) > 2:
            factors.append("Technology diversity")
        if repo_info.get('stargazers_count', 0) > 100:
            factors.append("Community recognition")
        if repo_info.get('has_wiki') and repo_info.get('has_pages'):
            factors.append("Good documentation practices")
        
        return factors
    
    def _analyze_commit_patterns(self, timeline: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze commit patterns over time."""
        if not timeline:
            return {"trend": "insufficient_data", "consistency": 0, "peak_activity": None}
        
        recent_weeks = timeline[-12:]  # Last 12 weeks
        total_recent = sum(week.get('total', 0) for week in recent_weeks)
        avg_per_week = total_recent / len(recent_weeks) if recent_weeks else 0
        
        # Calculate consistency (coefficient of variation)
        if avg_per_week > 0:
            variance = sum((week.get('total', 0) - avg_per_week) ** 2 for week in recent_weeks) / len(recent_weeks)
            std_dev = variance ** 0.5
            consistency = 1 - (std_dev / avg_per_week)  # Higher is more consistent
        else:
            consistency = 0
        
        # Determine trend
        if len(timeline) >= 8:
            early_avg = sum(week.get('total', 0) for week in timeline[:4]) / 4
            late_avg = sum(week.get('total', 0) for week in timeline[-4:]) / 4
            
            if late_avg > early_avg * 1.2:
                trend = "increasing"
            elif late_avg < early_avg * 0.8:
                trend = "decreasing"
            else:
                trend = "stable"
        else:
            trend = "insufficient_data"
        
        # Find peak activity week
        peak_week = max(timeline, key=lambda w: w.get('total', 0)) if timeline else None
        
        return {
            "trend": trend,
            "consistency": max(0, min(1, consistency)),
            "avg_commits_per_week": round(avg_per_week, 2),
            "peak_activity": peak_week
        }
    
    def _analyze_contributor_patterns(self, contributors: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze contributor patterns."""
        if not contributors:
            return {"diversity": "low", "bus_factor": 0, "top_contributors": []}
        
        total_commits = sum(c.get('total', 0) for c in contributors)
        
        # Calculate contribution distribution
        contributions = [c.get('total', 0) for c in contributors]
        contributions.sort(reverse=True)
        
        # Bus factor: number of contributors making up 50% of commits
        bus_factor = 0
        cumulative = 0
        for commits in contributions:
            bus_factor += 1
            cumulative += commits
            if cumulative >= total_commits * 0.5:
                break
        
        # Diversity assessment
        if len(contributors) >= 10 and bus_factor >= 3:
            diversity = "high"
        elif len(contributors) >= 5 and bus_factor >= 2:
            diversity = "medium"
        else:
            diversity = "low"
        
        return {
            "diversity": diversity,
            "bus_factor": bus_factor,
            "total_contributors": len(contributors),
            "top_contributors": contributors[:5]  # Top 5 contributors
        }
    
    def _analyze_code_evolution(self, frequency_data: List[List[int]]) -> Dict[str, Any]:
        """Analyze code evolution patterns."""
        if not frequency_data:
            return {"net_growth": 0, "activity_level": "low", "churn_rate": 0}
        
        recent_data = frequency_data[-12:]  # Last 12 weeks
        
        total_additions = sum(week[1] for week in recent_data)
        total_deletions = sum(abs(week[2]) for week in recent_data)
        net_growth = total_additions - total_deletions
        
        # Calculate churn rate (deletions / additions)
        churn_rate = total_deletions / max(total_additions, 1)
        
        # Activity level
        total_changes = total_additions + total_deletions
        if total_changes > 10000:
            activity_level = "very_high"
        elif total_changes > 5000:
            activity_level = "high"
        elif total_changes > 1000:
            activity_level = "medium"
        elif total_changes > 100:
            activity_level = "low"
        else:
            activity_level = "very_low"
        
        return {
            "net_growth": net_growth,
            "activity_level": activity_level,
            "churn_rate": round(churn_rate, 3),
            "total_additions": total_additions,
            "total_deletions": total_deletions
        }
    
    def _calculate_issue_resolution_rate(self, issues: List[Dict[str, Any]]) -> float:
        """Calculate issue resolution rate."""
        if not issues:
            return 0.0
        
        closed_issues = sum(1 for issue in issues if issue.get('state') == 'closed' and not issue.get('pull_request'))
        total_issues = sum(1 for issue in issues if not issue.get('pull_request'))
        
        return closed_issues / max(total_issues, 1)
    
    def _calculate_pr_merge_rate(self, pulls: List[Dict[str, Any]]) -> float:
        """Calculate pull request merge rate."""
        if not pulls:
            return 0.0
        
        merged_prs = sum(1 for pr in pulls if pr.get('merged_at'))
        total_prs = len(pulls)
        
        return merged_prs / max(total_prs, 1)
    
    def _assess_maintenance_burden(self, issues: List[Dict[str, Any]], pulls: List[Dict[str, Any]]) -> str:
        """Assess maintenance burden level."""
        open_issues = sum(1 for issue in issues if issue.get('state') == 'open' and not issue.get('pull_request'))
        open_prs = sum(1 for pr in pulls if pr.get('state') == 'open')
        
        total_open = open_issues + open_prs
        
        if total_open > 100:
            return "very_high"
        elif total_open > 50:
            return "high"
        elif total_open > 20:
            return "medium"
        elif total_open > 5:
            return "low"
        else:
            return "very_low"
    
    def _generate_recommendations(self, analytics: RepositoryAnalytics, repo_info: Dict, issues: List, pulls: List) -> List[str]:
        """Generate actionable recommendations."""
        recommendations = []
        
        if analytics.health_score < 60:
            recommendations.append("Consider increasing development activity and contributor engagement")
        
        if len(analytics.contributors) < 3:
            recommendations.append("Encourage more contributors to improve project resilience")
        
        if not repo_info.get('description'):
            recommendations.append("Add a clear repository description to improve discoverability")
        
        if not repo_info.get('has_wiki') and not repo_info.get('has_pages'):
            recommendations.append("Set up documentation (Wiki or GitHub Pages) to help contributors")
        
        open_issues = sum(1 for issue in issues if issue.get('state') == 'open' and not issue.get('pull_request'))
        if open_issues > 20:
            recommendations.append("Address open issues to reduce maintenance burden")
        
        if analytics.total_commits < 10:
            recommendations.append("Increase commit frequency to show active development")
        
        return recommendations
    
    async def get_issues_analysis(self, owner: str, repo: str) -> Dict[str, Any]:
        """Get comprehensive issues analysis."""
        cache_key = f"issues_analysis_{owner}_{repo}"
        cached = self.cache.get(cache_key)
        if cached:
            return cached
        
        # Get issues and pull requests
        issues_response = await self._make_request("GET", f"{self.base_url}/repos/{owner}/{repo}/issues", 
                                                 params={"state": "all", "per_page": 100})
        
        if issues_response.status_code != 200:
            return {"error": "Failed to fetch issues"}
        
        all_items = issues_response.json()
        issues = [item for item in all_items if not item.get('pull_request')]
        pulls = [item for item in all_items if item.get('pull_request')]
        
        analysis = {
            "summary": {
                "total_issues": len(issues),
                "open_issues": sum(1 for issue in issues if issue['state'] == 'open'),
                "closed_issues": sum(1 for issue in issues if issue['state'] == 'closed'),
                "total_prs": len(pulls),
                "open_prs": sum(1 for pr in pulls if pr['state'] == 'open'),
                "closed_prs": sum(1 for pr in pulls if pr['state'] == 'closed')
            },
            "issue_patterns": self._analyze_issue_patterns(issues),
            "pr_patterns": self._analyze_pr_patterns(pulls),
            "label_analysis": self._analyze_labels(issues + pulls),
            "contributor_involvement": self._analyze_contributor_involvement(issues + pulls),
            "time_to_resolution": self._calculate_resolution_times(issues + pulls)
        }
        
        self.cache.set(cache_key, analysis, ttl=1800)  # Cache for 30 minutes
        return analysis
    
    def _analyze_issue_patterns(self, issues: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze issue creation and resolution patterns."""
        if not issues:
            return {"trend": "no_data", "peak_months": [], "resolution_efficiency": 0}
        
        # Group by month
        monthly_created = defaultdict(int)
        monthly_closed = defaultdict(int)
        
        for issue in issues:
            created_date = datetime.fromisoformat(issue['created_at'].replace('Z', '+00:00'))
            month_key = created_date.strftime('%Y-%m')
            monthly_created[month_key] += 1
            
            if issue['state'] == 'closed' and issue.get('closed_at'):
                closed_date = datetime.fromisoformat(issue['closed_at'].replace('Z', '+00:00'))
                closed_month = closed_date.strftime('%Y-%m')
                monthly_closed[closed_month] += 1
        
        # Find peak activity months
        sorted_months = sorted(monthly_created.items(), key=lambda x: x[1], reverse=True)
        peak_months = [month for month, count in sorted_months[:3]]
        
        # Calculate resolution efficiency
        total_created = len(issues)
        total_closed = sum(1 for issue in issues if issue['state'] == 'closed')
        resolution_efficiency = total_closed / max(total_created, 1)
        
        return {
            "monthly_created": dict(monthly_created),
            "monthly_closed": dict(monthly_closed),
            "peak_months": peak_months,
            "resolution_efficiency": round(resolution_efficiency, 3)
        }
    
    def _analyze_pr_patterns(self, pulls: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze pull request patterns."""
        if not pulls:
            return {"merge_rate": 0, "avg_time_to_merge": 0, "review_patterns": {}}
        
        merged_prs = [pr for pr in pulls if pr.get('merged_at')]
        merge_rate = len(merged_prs) / len(pulls)
        
        # Calculate average time to merge
        merge_times = []
        for pr in merged_prs:
            created = datetime.fromisoformat(pr['created_at'].replace('Z', '+00:00'))
            merged = datetime.fromisoformat(pr['merged_at'].replace('Z', '+00:00'))
            merge_times.append((merged - created).total_seconds() / 86400)  # Days
        
        avg_time_to_merge = sum(merge_times) / len(merge_times) if merge_times else 0
        
        return {
            "merge_rate": round(merge_rate, 3),
            "avg_time_to_merge_days": round(avg_time_to_merge, 2),
            "total_merged": len(merged_prs),
            "merge_time_distribution": {
                "same_day": sum(1 for t in merge_times if t < 1),
                "within_week": sum(1 for t in merge_times if 1 <= t < 7),
                "within_month": sum(1 for t in merge_times if 7 <= t < 30),
                "longer": sum(1 for t in merge_times if t >= 30)
            }
        }
    
    def _analyze_labels(self, items: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze label usage patterns."""
        label_counts = defaultdict(int)
        label_categories = defaultdict(list)
        
        for item in items:
            for label in item.get('labels', []):
                label_name = label['name']
                label_counts[label_name] += 1
                
                # Categorize labels
                if any(keyword in label_name.lower() for keyword in ['bug', 'error', 'fix']):
                    label_categories['bugs'].append(label_name)
                elif any(keyword in label_name.lower() for keyword in ['feature', 'enhancement', 'improvement']):
                    label_categories['features'].append(label_name)
                elif any(keyword in label_name.lower() for keyword in ['doc', 'documentation']):
                    label_categories['documentation'].append(label_name)
                elif any(keyword in label_name.lower() for keyword in ['help', 'question', 'support']):
                    label_categories['support'].append(label_name)
                else:
                    label_categories['other'].append(label_name)
        
        # Get most common labels
        most_common = sorted(label_counts.items(), key=lambda x: x[1], reverse=True)[:10]
        
        return {
            "most_common_labels": dict(most_common),
            "label_categories": {k: list(set(v)) for k, v in label_categories.items()},
            "total_unique_labels": len(label_counts)
        }
    
    def _analyze_contributor_involvement(self, items: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze contributor involvement in issues and PRs."""
        contributors = defaultdict(lambda: {"issues": 0, "prs": 0, "comments": 0})
        
        for item in items:
            author = item['user']['login']
            if item.get('pull_request'):
                contributors[author]["prs"] += 1
            else:
                contributors[author]["issues"] += 1
            
            contributors[author]["comments"] += item.get('comments', 0)
        
        # Sort by total activity
        sorted_contributors = sorted(
            contributors.items(),
            key=lambda x: x[1]["issues"] + x[1]["prs"] + x[1]["comments"],
            reverse=True
        )
        
        return {
            "top_contributors": dict(sorted_contributors[:10]),
            "total_contributors": len(contributors),
            "contribution_distribution": {
                "high_activity": sum(1 for c in contributors.values() if c["issues"] + c["prs"] >= 10),
                "medium_activity": sum(1 for c in contributors.values() if 3 <= c["issues"] + c["prs"] < 10),
                "low_activity": sum(1 for c in contributors.values() if c["issues"] + c["prs"] < 3)
            }
        }
    
    def _calculate_resolution_times(self, items: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Calculate resolution times for issues and PRs."""
        resolution_times = []
        
        for item in items:
            if item['state'] == 'closed' and item.get('closed_at'):
                created = datetime.fromisoformat(item['created_at'].replace('Z', '+00:00'))
                closed = datetime.fromisoformat(item['closed_at'].replace('Z', '+00:00'))
                resolution_time = (closed - created).total_seconds() / 86400  # Days
                resolution_times.append(resolution_time)
        
        if not resolution_times:
            return {"avg_resolution_days": 0, "median_resolution_days": 0, "distribution": {}}
        
        resolution_times.sort()
        n = len(resolution_times)
        
        avg_resolution = sum(resolution_times) / n
        median_resolution = resolution_times[n // 2] if n % 2 == 1 else (resolution_times[n // 2 - 1] + resolution_times[n // 2]) / 2
        
        return {
            "avg_resolution_days": round(avg_resolution, 2),
            "median_resolution_days": round(median_resolution, 2),
            "distribution": {
                "same_day": sum(1 for t in resolution_times if t < 1),
                "within_week": sum(1 for t in resolution_times if 1 <= t < 7),
                "within_month": sum(1 for t in resolution_times if 7 <= t < 30),
                "longer": sum(1 for t in resolution_times if t >= 30)
            },
            "fastest_resolution_days": min(resolution_times),
            "slowest_resolution_days": max(resolution_times)
        }
    
    async def search_repositories_advanced(self, query: str, sort: str = "stars", order: str = "desc", language: str = None, 
                                         created_after: str = None, size_range: str = None) -> Dict[str, Any]:
        """Advanced repository search with multiple filters."""
        cache_key = f"search_{hashlib.md5(f'{query}_{sort}_{order}_{language}_{created_after}_{size_range}'.encode()).hexdigest()}"
        cached = self.cache.get(cache_key)
        if cached:
            return cached
        
        # Build search query
        search_parts = [query]
        
        if language:
            search_parts.append(f"language:{language}")
        if created_after:
            search_parts.append(f"created:>{created_after}")
        if size_range:
            search_parts.append(f"size:{size_range}")
        
        search_query = " ".join(search_parts)
        
        params = {
            "q": search_query,
            "sort": sort,
            "order": order,
            "per_page": 30
        }
        
        response = await self._make_request("GET", f"{self.base_url}/search/repositories", params=params)
        
        if response.status_code != 200:
            return {"error": f"Search failed: {response.status_code}"}
        
        data = response.json()
        
        # Enhance results with additional metrics
        enhanced_results = []
        for repo in data.get('items', []):
            enhanced_repo = {
                **repo,
                "health_indicators": {
                    "has_recent_activity": self._check_recent_activity(repo),
                    "good_documentation": bool(repo.get('has_wiki') or repo.get('has_pages')),
                    "active_issues": repo.get('open_issues_count', 0) > 0,
                    "community_size": repo.get('stargazers_count', 0) + repo.get('forks_count', 0)
                }
            }
            enhanced_results.append(enhanced_repo)
        
        result = {
            "total_count": data.get('total_count', 0),
            "items": enhanced_results,
            "search_metadata": {
                "query": search_query,
                "sort": sort,
                "order": order,
                "cached": False
            }
        }
        
        self.cache.set(cache_key, result, ttl=900)  # Cache for 15 minutes
        return result
    
    def _check_recent_activity(self, repo: Dict[str, Any]) -> bool:
        """Check if repository has recent activity."""
        if not repo.get('updated_at'):
            return False
        
        updated = datetime.fromisoformat(repo['updated_at'].replace('Z', '+00:00'))
        days_since_update = (datetime.now(updated.tzinfo) - updated).days
        
        return days_since_update <= 30
    
    async def get_trending_repositories(self, language: str = None, since: str = "daily") -> Dict[str, Any]:
        """Get trending repositories (simulated since GitHub doesn't provide official API)."""
        cache_key = f"trending_{language}_{since}"
        cached = self.cache.get(cache_key)
        if cached:
            return cached
        
        # Search for recently created repositories with high activity
        date_filter = ""
        if since == "daily":
            date_filter = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
        elif since == "weekly":
            date_filter = (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d")
        elif since == "monthly":
            date_filter = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")
        
        query = f"created:>{date_filter}"
        if language:
            query += f" language:{language}"
        
        trending = await self.search_repositories_advanced(
            query=query,
            sort="stars",
            order="desc"
        )
        
        # Add trending indicators
        if not isinstance(trending, dict) or "items" not in trending:
            return {"error": "Failed to fetch trending repositories"}
        
        for repo in trending["items"]:
            repo["trending_indicators"] = {
                "rapid_growth": repo.get("stargazers_count", 0) > 10,
                "recent_creation": True,
                "active_development": repo.get("open_issues_count", 0) > 0
            }
        
        result = {
            **trending,
            "period": since,
            "language_filter": language
        }
        
        self.cache.set(cache_key, result, ttl=3600)  # Cache for 1 hour
        return result
    
    async def get_organization_insights(self, org: str) -> Dict[str, Any]:
        """Get comprehensive organization insights."""
        cache_key = f"org_insights_{org}"
        cached = self.cache.get(cache_key)
        if cached:
            return cached
        
        try:
            # Get organization info
            org_response = await self._make_request("GET", f"{self.base_url}/orgs/{org}")
            if org_response.status_code != 200:
                return {"error": "Organization not found or not accessible"}
            
            org_info = org_response.json()
            
            # Get organization repositories
            repos_response = await self._make_request("GET", f"{self.base_url}/orgs/{org}/repos", 
                                                    params={"per_page": 100, "sort": "updated"})
            repos = repos_response.json() if repos_response.status_code == 200 else []
            
            # Get organization members (public)
            members_response = await self._make_request("GET", f"{self.base_url}/orgs/{org}/members", 
                                                      params={"per_page": 100})
            members = members_response.json() if members_response.status_code == 200 else []
            
            # Analyze repositories
            total_stars = sum(repo.get('stargazers_count', 0) for repo in repos)
            total_forks = sum(repo.get('forks_count', 0) for repo in repos)
            languages = defaultdict(int)
            
            for repo in repos:
                if repo.get('language'):
                    languages[repo['language']] += 1
            
            insights = {
                "organization": {
                    "name": org_info.get('name', org),
                    "description": org_info.get('description'),
                    "location": org_info.get('location'),
                    "blog": org_info.get('blog'),
                    "public_repos": org_info.get('public_repos', 0),
                    "followers": org_info.get('followers', 0),
                    "created_at": org_info.get('created_at')
                },
                "repository_metrics": {
                    "total_repositories": len(repos),
                    "total_stars": total_stars,
                    "total_forks": total_forks,
                    "avg_stars_per_repo": round(total_stars / max(len(repos), 1), 2),
                    "top_repositories": sorted(repos, key=lambda r: r.get('stargazers_count', 0), reverse=True)[:10]
                },
                "technology_stack": {
                    "primary_languages": dict(sorted(languages.items(), key=lambda x: x[1], reverse=True)[:10]),
                    "language_diversity": len(languages)
                },
                "community": {
                    "public_members": len(members),
                    "community_engagement": self._assess_community_engagement(repos),
                    "project_activity": self._assess_project_activity(repos)
                }
            }
            
            self.cache.set(cache_key, insights, ttl=3600)  # Cache for 1 hour
            return insights
            
        except Exception as e:
            logger.error(f"Error getting organization insights: {str(e)}")
            return {"error": str(e)}
    
    def _assess_community_engagement(self, repos: List[Dict[str, Any]]) -> str:
        """Assess community engagement level."""
        total_engagement = sum(
            repo.get('stargazers_count', 0) + 
            repo.get('forks_count', 0) + 
            repo.get('watchers_count', 0)
            for repo in repos
        )
        
        if total_engagement > 10000:
            return "very_high"
        elif total_engagement > 5000:
            return "high"
        elif total_engagement > 1000:
            return "medium"
        elif total_engagement > 100:
            return "low"
        else:
            return "very_low"
    
    def _assess_project_activity(self, repos: List[Dict[str, Any]]) -> str:
        """Assess overall project activity."""
        now = datetime.now()
        recent_updates = 0
        
        for repo in repos:
            if repo.get('updated_at'):
                updated = datetime.fromisoformat(repo['updated_at'].replace('Z', '+00:00'))
                if (now - updated.replace(tzinfo=None)).days <= 30:
                    recent_updates += 1
        
        activity_ratio = recent_updates / max(len(repos), 1)
        
        if activity_ratio > 0.7:
            return "very_active"
        elif activity_ratio > 0.5:
            return "active"
        elif activity_ratio > 0.3:
            return "moderate"
        elif activity_ratio > 0.1:
            return "low"
        else:
            return "inactive"

# Initialize the MCP server
server = Server("github-mcp-server")

# GitHub client will be initialized with token from environment
github_client: Optional[GitHubClient] = None

@server.list_tools()
async def handle_list_tools() -> List[types.Tool]:
    """List all available GitHub tools with advanced analytics and management capabilities."""
    return [
        # Original Core Tools (Enhanced)
        types.Tool(
            name="create_github_repository",
            description="Create a new GitHub repository with advanced configuration options",
            inputSchema={
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "Repository name"},
                    "description": {"type": "string", "description": "Repository description", "default": ""},
                    "private": {"type": "boolean", "description": "Whether the repository should be private", "default": False},
                    "auto_init": {"type": "boolean", "description": "Whether to initialize with README", "default": True},
                    "gitignore_template": {"type": "string", "description": "Gitignore template (Python, Node, React, etc.)"},
                    "license_template": {"type": "string", "description": "License template (mit, apache-2.0, gpl-3.0, etc.)"}
                },
                "required": ["name"]
            }
        ),
        types.Tool(
            name="list_github_repositories",
            description="List GitHub repositories with enhanced filtering and sorting",
            inputSchema={
                "type": "object",
                "properties": {
                    "type": {"type": "string", "enum": ["all", "owner", "member"], "description": "Repository type", "default": "owner"},
                    "sort": {"type": "string", "enum": ["created", "updated", "pushed", "full_name"], "description": "Sort order", "default": "updated"}
                }
            }
        ),
        types.Tool(
            name="get_github_repository",
            description="Get comprehensive repository information and basic metrics",
            inputSchema={
                "type": "object",
                "properties": {
                    "owner": {"type": "string", "description": "Repository owner username"},
                    "repo": {"type": "string", "description": "Repository name"}
                },
                "required": ["owner", "repo"]
            }
        ),
        types.Tool(
            name="delete_github_repository",
            description="Delete a GitHub repository (DESTRUCTIVE - use with extreme caution!)",
            inputSchema={
                "type": "object",
                "properties": {
                    "owner": {"type": "string", "description": "Repository owner username"},
                    "repo": {"type": "string", "description": "Repository name"}
                },
                "required": ["owner", "repo"]
            }
        ),
        types.Tool(
            name="get_github_user_info",
            description="Get comprehensive authenticated user information and statistics",
            inputSchema={"type": "object", "properties": {}}
        ),
        
        # Advanced Analytics Tools
        types.Tool(
            name="get_repository_analytics",
            description="Get comprehensive repository analytics including commit patterns, contributor stats, code metrics, and health scoring",
            inputSchema={
                "type": "object",
                "properties": {
                    "owner": {"type": "string", "description": "Repository owner username"},
                    "repo": {"type": "string", "description": "Repository name"}
                },
                "required": ["owner", "repo"]
            }
        ),
        types.Tool(
            name="get_repository_insights",
            description="Get AI-powered repository insights with health assessment, development patterns, and actionable recommendations",
            inputSchema={
                "type": "object",
                "properties": {
                    "owner": {"type": "string", "description": "Repository owner username"},
                    "repo": {"type": "string", "description": "Repository name"}
                },
                "required": ["owner", "repo"]
            }
        ),
        types.Tool(
            name="analyze_repository_issues",
            description="Comprehensive analysis of repository issues and pull requests with patterns, resolution times, and contributor involvement",
            inputSchema={
                "type": "object",
                "properties": {
                    "owner": {"type": "string", "description": "Repository owner username"},
                    "repo": {"type": "string", "description": "Repository name"}
                },
                "required": ["owner", "repo"]
            }
        ),
        
        # Advanced Search and Discovery
        types.Tool(
            name="search_repositories_advanced",
            description="Advanced repository search with multiple filters including language, creation date, size, and enhanced results",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Search query"},
                    "sort": {"type": "string", "enum": ["best-match", "stars", "forks", "help-wanted-issues", "updated"], "description": "Sort by", "default": "stars"},
                    "order": {"type": "string", "enum": ["asc", "desc"], "description": "Sort order", "default": "desc"},
                    "language": {"type": "string", "description": "Filter by programming language"},
                    "created_after": {"type": "string", "description": "Filter by creation date (YYYY-MM-DD)"},
                    "size_range": {"type": "string", "description": "Filter by repository size (e.g., '>=1000', '<5000')"}
                },
                "required": ["query"]
            }
        ),
        types.Tool(
            name="get_trending_repositories",
            description="Discover trending repositories with activity indicators and growth metrics",
            inputSchema={
                "type": "object",
                "properties": {
                    "language": {"type": "string", "description": "Filter by programming language (optional)"},
                    "since": {"type": "string", "enum": ["daily", "weekly", "monthly"], "description": "Trending period", "default": "daily"}
                }
            }
        ),
        
        # Organization Management
        types.Tool(
            name="get_organization_insights",
            description="Comprehensive organization analysis including repository metrics, technology stack, and community engagement",
            inputSchema={
                "type": "object",
                "properties": {
                    "organization": {"type": "string", "description": "Organization name"}
                },
                "required": ["organization"]
            }
        ),
        
        # System and Cache Management
        types.Tool(
            name="get_cache_statistics",
            description="Get caching system performance statistics and health metrics",
            inputSchema={"type": "object", "properties": {}}
        ),
        types.Tool(
            name="clear_cache",
            description="Clear the internal cache (optionally with pattern matching)",
            inputSchema={
                "type": "object",
                "properties": {
                    "pattern": {"type": "string", "description": "Clear cache entries matching this pattern (optional)"}
                }
            }
        ),
        types.Tool(
            name="get_rate_limit_status",
            description="Check GitHub API rate limit status and usage statistics",
            inputSchema={"type": "object", "properties": {}}
        )
    ]

@server.call_tool()
async def handle_call_tool(
    name: str, arguments: Dict[str, Any]
) -> List[types.TextContent]:
    """Handle all tool calls with comprehensive error handling and response formatting."""
    if not github_client:
        return [types.TextContent(
            type="text",
            text="🚫 GitHub client not initialized. Please check your GITHUB_TOKEN environment variable."
        )]
    
    try:
        # Original Core Tools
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
                text=f"✅ Successfully created repository '{result['name']}'!\n\n"
                     f"🔗 Repository URL: {result['html_url']}\n"
                     f"📥 Clone URL (HTTPS): {result['clone_url']}\n"
                     f"🔑 Clone URL (SSH): {result['ssh_url']}\n"
                     f"📝 Description: {result.get('description', 'No description')}\n"
                     f"🔒 Private: {'Yes' if result['private'] else 'No'}\n"
                     f"📅 Created: {result['created_at']}"
            )]
        
        elif name == "list_github_repositories":
            repos = await github_client.list_repositories(
                type=arguments.get("type", "owner"),
                sort=arguments.get("sort", "updated")
            )
            
            if not repos:
                return [types.TextContent(type="text", text="📭 No repositories found.")]
            
            repo_list = []
            for i, repo in enumerate(repos[:20], 1):  # Limit to top 20
                stars = f"⭐ {repo.get('stargazers_count', 0)}"
                forks = f"🍴 {repo.get('forks_count', 0)}"
                lang = f"💻 {repo.get('language', 'N/A')}"
                private = "🔒" if repo.get('private') else "🌐"
                
                repo_info = f"{i}. {private} **{repo['name']}** ({repo['full_name']})"
                if repo.get('description'):
                    repo_info += f"\n   📝 {repo['description'][:100]}{'...' if len(repo.get('description', '')) > 100 else ''}"
                repo_info += f"\n   {stars} | {forks} | {lang} | 🔗 {repo['html_url']}\n"
                repo_list.append(repo_info)
            
            return [types.TextContent(
                type="text",
                text=f"📚 Found {len(repos)} repositories (showing top 20):\n\n" + "\n".join(repo_list)
            )]
        
        elif name == "get_github_repository":
            repo = await github_client.get_repository(arguments["owner"], arguments["repo"])
            
            return [types.TextContent(
                type="text",
                text=f"📊 **Repository Analysis: {repo['full_name']}**\n\n"
                     f"📝 **Description:** {repo.get('description', 'No description')}\n"
                     f"🔗 **URL:** {repo['html_url']}\n"
                     f"📥 **Clone (HTTPS):** {repo['clone_url']}\n"
                     f"🔑 **Clone (SSH):** {repo['ssh_url']}\n"
                     f"💻 **Primary Language:** {repo.get('language', 'Not specified')}\n"
                     f"⭐ **Stars:** {repo.get('stargazers_count', 0):,}\n"
                     f"🍴 **Forks:** {repo.get('forks_count', 0):,}\n"
                     f"🐛 **Open Issues:** {repo.get('open_issues_count', 0)}\n"
                     f"👀 **Watchers:** {repo.get('watchers_count', 0):,}\n"
                     f"📏 **Size:** {repo.get('size', 0):,} KB\n"
                     f"🔒 **Private:** {'Yes' if repo.get('private') else 'No'}\n"
                     f"📅 **Created:** {repo.get('created_at', 'Unknown')}\n"
                     f"🔄 **Last Updated:** {repo.get('updated_at', 'Unknown')}\n"
                     f"🌿 **Default Branch:** {repo.get('default_branch', 'main')}\n"
                     f"📄 **License:** {repo.get('license', {}).get('name', 'No license') if repo.get('license') else 'No license'}"
            )]
        
        elif name == "delete_github_repository":
            success = await github_client.delete_repository(arguments["owner"], arguments["repo"])
            
            if success:
                return [types.TextContent(
                    type="text",
                    text=f"🗑️ Successfully deleted repository **{arguments['owner']}/{arguments['repo']}**\n"
                         f"⚠️ This action is irreversible!"
                )]
            else:
                return [types.TextContent(
                    type="text",
                    text=f"❌ Failed to delete repository **{arguments['owner']}/{arguments['repo']}**\n"
                         f"Check permissions and repository existence."
                )]
        
        elif name == "get_github_user_info":
            user = await github_client.get_user_info()
            
            return [types.TextContent(
                type="text",
                text=f"👤 **GitHub User Profile**\n\n"
                     f"🆔 **Username:** {user.get('login', 'N/A')}\n"
                     f"👋 **Name:** {user.get('name', 'Not specified')}\n"
                     f"✉️ **Email:** {user.get('email', 'Not public')}\n"
                     f"📝 **Bio:** {user.get('bio', 'No bio')}\n"
                     f"📍 **Location:** {user.get('location', 'Not specified')}\n"
                     f"🏢 **Company:** {user.get('company', 'Not specified')}\n"
                     f"🌐 **Blog:** {user.get('blog', 'None')}\n"
                     f"📚 **Public Repos:** {user.get('public_repos', 0):,}\n"
                     f"📄 **Public Gists:** {user.get('public_gists', 0):,}\n"
                     f"👥 **Followers:** {user.get('followers', 0):,}\n"
                     f"👤 **Following:** {user.get('following', 0):,}\n"
                     f"🔗 **Profile URL:** {user.get('html_url', 'N/A')}\n"
                     f"📅 **Account Created:** {user.get('created_at', 'Unknown')}"
            )]
        
        # Advanced Analytics Tools
        elif name == "get_repository_analytics":
            analytics = await github_client.get_repository_analytics(arguments["owner"], arguments["repo"])
            
            return [types.TextContent(
                type="text",
                text=f"📈 **Repository Analytics: {arguments['owner']}/{arguments['repo']}**\n\n"
                     f"🏥 **Health Score:** {analytics.health_score:.1f}/100 ({github_client._get_health_grade(analytics.health_score)})\n"
                     f"📊 **Total Commits:** {analytics.total_commits:,}\n"
                     f"👥 **Contributors:** {len(analytics.contributors)}\n"
                     f"💻 **Languages:** {len(analytics.languages)}\n"
                     f"🔝 **Primary Language:** {analytics.code_metrics.get('primary_language', 'N/A')}\n\n"
                     f"**Language Breakdown:**\n" +
                     "\n".join([f"  • {lang}: {bytes:,} bytes" for lang, bytes in sorted(analytics.languages.items(), key=lambda x: x[1], reverse=True)[:5]]) +
                     f"\n\n**Top Contributors:**\n" +
                     "\n".join([f"  • {contrib.get('author', {}).get('login', 'Unknown')}: {contrib.get('total', 0)} commits" 
                               for contrib in analytics.contributors[:5]])
            )]
        
        elif name == "get_repository_insights":
            insights = await github_client.get_repository_insights(arguments["owner"], arguments["repo"])
            
            health = insights["repository_health"]
            patterns = insights["development_patterns"]
            maintenance = insights["maintenance_insights"]
            
            return [types.TextContent(
                type="text",
                text=f"🧠 **AI-Powered Repository Insights: {arguments['owner']}/{arguments['repo']}**\n\n"
                     f"🏥 **Health Assessment**\n"
                     f"  • Score: {health['score']:.1f}/100 (Grade: {health['grade']})\n"
                     f"  • Factors: {', '.join(health['factors']) if health['factors'] else 'None identified'}\n\n"
                     f"📊 **Development Patterns**\n"
                     f"  • Commit Trend: {patterns['commit_frequency']['trend'].replace('_', ' ').title()}\n"
                     f"  • Avg Commits/Week: {patterns['commit_frequency']['avg_commits_per_week']}\n"
                     f"  • Contributor Diversity: {patterns['contributor_activity']['diversity'].title()}\n"
                     f"  • Bus Factor: {patterns['contributor_activity']['bus_factor']}\n\n"
                     f"🔧 **Maintenance Health**\n"
                     f"  • Issue Resolution Rate: {maintenance['issue_resolution_rate']*100:.1f}%\n"
                     f"  • PR Merge Rate: {maintenance['pr_merge_rate']*100:.1f}%\n"
                     f"  • Maintenance Burden: {maintenance['maintenance_burden'].replace('_', ' ').title()}\n\n"
                     f"💡 **Recommendations**\n" +
                     "\n".join([f"  • {rec}" for rec in insights["recommendations"]]) if insights["recommendations"] else "  • No specific recommendations at this time"
            )]
        
        elif name == "analyze_repository_issues":
            analysis = await github_client.get_issues_analysis(arguments["owner"], arguments["repo"])
            
            if "error" in analysis:
                return [types.TextContent(type="text", text=f"❌ {analysis['error']}")]
            
            summary = analysis["summary"]
            patterns = analysis["issue_patterns"]
            pr_patterns = analysis["pr_patterns"]
            resolution = analysis["time_to_resolution"]
            
            return [types.TextContent(
                type="text",
                text=f"🐛 **Issues & PR Analysis: {arguments['owner']}/{arguments['repo']}**\n\n"
                     f"📊 **Summary**\n"
                     f"  • Total Issues: {summary['total_issues']} (Open: {summary['open_issues']}, Closed: {summary['closed_issues']})\n"
                     f"  • Total PRs: {summary['total_prs']} (Open: {summary['open_prs']}, Closed: {summary['closed_prs']})\n\n"
                     f"📈 **Issue Patterns**\n"
                     f"  • Resolution Efficiency: {patterns['resolution_efficiency']*100:.1f}%\n"
                     f"  • Peak Activity Months: {', '.join(patterns['peak_months'][:3])}\n\n"
                     f"🔀 **PR Patterns**\n"
                     f"  • Merge Rate: {pr_patterns['merge_rate']*100:.1f}%\n"
                     f"  • Avg Time to Merge: {pr_patterns['avg_time_to_merge_days']:.1f} days\n\n"
                     f"⏱️ **Resolution Times**\n"
                     f"  • Average: {resolution['avg_resolution_days']:.1f} days\n"
                     f"  • Median: {resolution['median_resolution_days']:.1f} days\n"
                     f"  • Same Day: {resolution['distribution']['same_day']} items\n"
                     f"  • Within Week: {resolution['distribution']['within_week']} items"
            )]
        
        # Advanced Search Tools
        elif name == "search_repositories_advanced":
            results = await github_client.search_repositories_advanced(
                query=arguments["query"],
                sort=arguments.get("sort", "stars"),
                order=arguments.get("order", "desc"),
                language=arguments.get("language"),
                created_after=arguments.get("created_after"),
                size_range=arguments.get("size_range")
            )
            
            if "error" in results:
                return [types.TextContent(type="text", text=f"❌ Search Error: {results['error']}")]
            
            items = results.get("items", [])[:10]  # Show top 10
            
            if not items:
                return [types.TextContent(type="text", text="🔍 No repositories found matching your criteria.")]
            
            search_results = []
            for i, repo in enumerate(items, 1):
                health = repo.get("health_indicators", {})
                health_emoji = "🟢" if health.get("has_recent_activity") else "🟡"
                doc_emoji = "📚" if health.get("good_documentation") else "📄"
                
                search_results.append(
                    f"{i}. {health_emoji} **{repo['full_name']}** ⭐ {repo.get('stargazers_count', 0):,}\n"
                    f"   📝 {repo.get('description', 'No description')[:100]}{'...' if len(repo.get('description', '')) > 100 else ''}\n"
                    f"   💻 {repo.get('language', 'N/A')} | 🍴 {repo.get('forks_count', 0):,} | {doc_emoji} | 🔗 {repo['html_url']}"
                )
            
            return [types.TextContent(
                type="text",
                text=f"🔍 **Advanced Search Results** (Found {results.get('total_count', 0):,} total)\n"
                     f"Query: `{results['search_metadata']['query']}`\n\n" +
                     "\n\n".join(search_results)
            )]
        
        elif name == "get_trending_repositories":
            trending = await github_client.get_trending_repositories(
                language=arguments.get("language"),
                since=arguments.get("since", "daily")
            )
            
            if "error" in trending:
                return [types.TextContent(type="text", text=f"❌ {trending['error']}")]
            
            items = trending.get("items", [])[:10]
            
            if not items:
                return [types.TextContent(type="text", text="📈 No trending repositories found for the specified criteria.")]
            
            trending_list = []
            for i, repo in enumerate(items, 1):
                indicators = repo.get("trending_indicators", {})
                trend_emoji = "🚀" if indicators.get("rapid_growth") else "📈"
                
                trending_list.append(
                    f"{i}. {trend_emoji} **{repo['full_name']}** ⭐ {repo.get('stargazers_count', 0):,}\n"
                    f"   📝 {repo.get('description', 'No description')[:100]}{'...' if len(repo.get('description', '')) > 100 else ''}\n"
                    f"   💻 {repo.get('language', 'N/A')} | 🍴 {repo.get('forks_count', 0):,} | 📅 {repo.get('created_at', '')[:10]}"
                )
            
            return [types.TextContent(
                type="text",
                text=f"📈 **Trending Repositories** ({trending.get('period', 'daily').title()})\n" +
                     (f"Language: {trending.get('language_filter')}\n" if trending.get('language_filter') else "") +
                     f"\n" + "\n\n".join(trending_list)
            )]
        
        # Organization Tools
        elif name == "get_organization_insights":
            insights = await github_client.get_organization_insights(arguments["organization"])
            
            if "error" in insights:
                return [types.TextContent(type="text", text=f"❌ {insights['error']}")]
            
            org = insights["organization"]
            metrics = insights["repository_metrics"]
            tech = insights["technology_stack"]
            community = insights["community"]
            
            return [types.TextContent(
                type="text",
                text=f"🏢 **Organization Insights: {org['name'] or arguments['organization']}**\n\n"
                     f"📝 **About**\n"
                     f"  • Description: {org.get('description', 'No description')}\n"
                     f"  • Location: {org.get('location', 'Not specified')}\n"
                     f"  • Website: {org.get('blog', 'None')}\n"
                     f"  • Created: {org.get('created_at', 'Unknown')[:10]}\n\n"
                     f"📊 **Repository Metrics**\n"
                     f"  • Total Repositories: {metrics['total_repositories']:,}\n"
                     f"  • Total Stars: {metrics['total_stars']:,}\n"
                     f"  • Total Forks: {metrics['total_forks']:,}\n"
                     f"  • Avg Stars/Repo: {metrics['avg_stars_per_repo']}\n\n"
                     f"💻 **Technology Stack**\n" +
                     "\n".join([f"  • {lang}: {count} repos" for lang, count in list(tech['primary_languages'].items())[:5]]) +
                     f"\n\n👥 **Community**\n"
                     f"  • Public Members: {community['public_members']}\n"
                     f"  • Engagement Level: {community['community_engagement'].replace('_', ' ').title()}\n"
                     f"  • Activity Level: {community['project_activity'].replace('_', ' ').title()}"
            )]
        
        # System Management Tools
        elif name == "get_cache_statistics":
            stats = github_client.cache.get_stats()
            
            return [types.TextContent(
                type="text",
                text=f"💾 **Cache Statistics**\n\n"
                     f"📊 **Overview**\n"
                     f"  • Total Entries: {stats['entries']}\n"
                     f"  • Expired Entries: {stats['expired']}\n"
                     f"  • Active Entries: {stats['entries'] - stats['expired']}\n\n"
                     f"📈 **Access Patterns**\n" +
                     "\n".join([f"  • {key}: {count} accesses" for key, count in sorted(stats['access_counts'].items(), key=lambda x: x[1], reverse=True)[:5]])
            )]
        
        elif name == "clear_cache":
            pattern = arguments.get("pattern")
            if pattern:
                github_client.cache.invalidate_pattern(pattern)
                return [types.TextContent(type="text", text=f"🗑️ Cleared cache entries matching pattern: `{pattern}`")]
            else:
                github_client.cache._cache.clear()
                github_client.cache._access_count.clear()
                return [types.TextContent(type="text", text="🗑️ All cache entries cleared successfully.")]
        
        elif name == "get_rate_limit_status":
            remaining = github_client._rate_limit_remaining
            reset_time = datetime.fromtimestamp(github_client._rate_limit_reset)
            time_until_reset = reset_time - datetime.now()
            
            status_emoji = "🟢" if remaining > 1000 else "🟡" if remaining > 100 else "🔴"
            
            return [types.TextContent(
                type="text",
                text=f"⚡ **GitHub API Rate Limit Status**\n\n"
                     f"{status_emoji} **Current Status**\n"
                     f"  • Remaining Requests: {remaining:,}/5,000\n"
                     f"  • Usage: {((5000-remaining)/5000)*100:.1f}%\n"
                     f"  • Reset Time: {reset_time.strftime('%Y-%m-%d %H:%M:%S')}\n"
                     f"  • Time Until Reset: {str(time_until_reset).split('.')[0]}\n\n"
                     f"💡 **Status:** {'Healthy' if remaining > 1000 else 'Monitor Usage' if remaining > 100 else 'Rate Limited Soon'}"
            )]
        
        else:
            return [types.TextContent(
                type="text",
                text=f"❌ **Unknown Tool:** `{name}`\n\n"
                     f"Available tools: create_github_repository, list_github_repositories, get_github_repository, "
                     f"delete_github_repository, get_github_user_info, get_repository_analytics, "
                     f"get_repository_insights, analyze_repository_issues, search_repositories_advanced, "
                     f"get_trending_repositories, get_organization_insights, get_cache_statistics, "
                     f"clear_cache, get_rate_limit_status"
            )]
    
    except Exception as e:
        logger.error(f"Error in tool {name}: {str(e)}")
        return [types.TextContent(
            type="text",
            text=f"❌ **Error executing {name}:**\n```\n{str(e)}\n```\n\n"
                 f"Please check your parameters and try again. If the issue persists, "
                 f"it may be a rate limiting or network connectivity issue."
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