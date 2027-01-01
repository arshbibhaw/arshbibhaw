import os
import re
import requests
from datetime import datetime

# Environment Variables Setup
GITHUB_TOKEN = os.getenv('GITHUB_TOKEN')
VERCEL_TOKEN = os.getenv('VERCEL_TOKEN')
VERCEL_PROJECT_ID = os.getenv('VERCEL_PROJECT_ID')
APIFY_TOKEN = os.getenv('APIFY_TOKEN')
APIFY_LINKEDIN_ACTOR = os.getenv('APIFY_LINKEDIN_ACTOR')
LINKEDIN_PROFILE_URL = os.getenv('LINKEDIN_PROFILE_URL')

headers_github = {
    "Authorization": f"Bearer {GITHUB_TOKEN}" if GITHUB_TOKEN else "",
    "Accept": "application/vnd.github.v3+json"
}

def get_github_stats(username):
    # Fetch user data
    user_resp = requests.get(f"https://api.github.com/users/{username}", headers=headers_github)
    user_data = user_resp.json()
    public_repos = user_data.get("public_repos", 0)

    # Fetch all repos to calculate total stars
    repos_url = f"https://api.github.com/users/{username}/repos?per_page=100"
    repos_resp = requests.get(repos_url, headers=headers_github)
    repos = repos_resp.json()
    
    total_stars = 0
    if isinstance(repos, list):
        total_stars = sum(repo.get("stargazers_count", 0) for repo in repos)
    else:
        repos = []
    
    return public_repos, total_stars, repos

def get_vercel_views():
    if not VERCEL_TOKEN or not VERCEL_PROJECT_ID:
        return None

    # Fetch total visits count
    url = "https://api.vercel.com/v1/query/web-analytics/visits/count"
    headers = {
        "Authorization": f"Bearer {VERCEL_TOKEN}"
    }
    params = {
        "projectId": VERCEL_PROJECT_ID
    }
    
    try:
        resp = requests.get(url, headers=headers, params=params)
        data = resp.json()
        if "count" in data:
            return data["count"]
        return None
    except Exception as e:
        print(f"Error fetching Vercel Analytics: {e}")
        return None

def get_linkedin_followers():
    if not APIFY_TOKEN or not APIFY_LINKEDIN_ACTOR:
        return None

    # Apify API v2 expects "~" instead of "/" in "username/actor-name"
    actor_id = APIFY_LINKEDIN_ACTOR.strip().replace("/", "~")
    url = f"https://api.apify.com/v2/acts/{actor_id}/run-sync-get-dataset-items"
    params = {"token": APIFY_TOKEN}
    payload = {"profileUrls": [LINKEDIN_PROFILE_URL]}

    try:
        resp = requests.post(url, params=params, json=payload, timeout=90)
        if resp.status_code not in (200, 201):
            print(f"Apify API returned status code {resp.status_code}")
            return None

        items = resp.json()
        if not isinstance(items, list) or not items:
            print("Apify API returned no dataset items for LinkedIn profile.")
            return None

        item = items[0]
        if not isinstance(item, dict):
            return None

        # Support common field names returned by cookie-free LinkedIn profile Actors
        sources = [item]
        for nested_key in ("data", "profile", "basic_info"):
            nested = item.get(nested_key)
            if isinstance(nested, dict):
                sources.append(nested)

        for source in sources:
            for key in ("followersCount", "followerCount", "followers_count", "follower_count", "followers"):
                value = source.get(key)
                if isinstance(value, bool):
                    continue
                if isinstance(value, (int, float)) and value > 0:
                    return int(value)
                if isinstance(value, str):
                    cleaned = value.replace(",", "").replace("+", "").strip()
                    if cleaned.isdigit() and int(cleaned) > 0:
                        return int(cleaned)

        print("Could not find a valid follower count field in Apify response.")
        return None
    except Exception as e:
        print(f"Error fetching LinkedIn followers via Apify: {e}")
        return None

def get_codolio_stats(username="arshbibhaw"):
    url = f"https://api.codolio.com/profile?userKey={username}"
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
    try:
        resp = requests.get(url, headers=headers, timeout=10)
        if resp.status_code == 200:
            data = resp.json()
            profiles = data.get("data", {}).get("platformProfiles", {}).get("platformProfiles", [])
            stats = {}
            for p in profiles:
                platform = p.get("platform", "").lower()
                q_stats = p.get("totalQuestionStats") or {}
                u_stats = p.get("userStats") or {}
                c_stats = p.get("contestActivityStats") or {}
                
                stats[platform] = {
                    "total": q_stats.get("totalQuestionCounts") or 0,
                    "easy": q_stats.get("easyQuestionCounts") or 0,
                    "medium": q_stats.get("mediumQuestionCounts") or 0,
                    "hard": q_stats.get("hardQuestionCounts") or 0,
                    "rating": u_stats.get("currentRating"),
                    "stars": u_stats.get("stars"),
                    "contests": len(c_stats.get("contestActivityList") or [])
                }
            return stats
        else:
            print(f"Codolio API returned status code {resp.status_code}")
            return None
    except Exception as e:
        print(f"Error fetching Codolio data: {e}")
        return None

def generate_cp_dsa_table(codolio_stats):
    if not codolio_stats:
        return None, None, None
        
    cc = codolio_stats.get("codechef", {})
    lc = codolio_stats.get("leetcode", {})
    hr = codolio_stats.get("hackerrank", {})
    
    cc_solved = cc.get("total", 130)
    cc_rating = cc.get("rating", 1415)
    cc_stars = cc.get("stars", 2)
    cc_contests = cc.get("contests", 29)
    
    lc_solved = lc.get("total", 74)
    lc_easy = lc.get("easy", 60)
    lc_med = lc.get("medium", 13)
    lc_hard = lc.get("hard", 1)
    lc_contests = lc.get("contests", 3)
    
    hr_solved = hr.get("total", 56)
    
    total_solved = cc_solved + lc_solved + hr_solved
    total_contests = cc_contests + lc_contests
    
    table = "| Platform | Handle | Solved |\n"
    table += "|:---:|:---:|:---:|\n"
    table += f"| **CodeChef** | [arshbibhaw](https://www.codechef.com/users/arshbibhaw) | {cc_solved} |\n"
    table += f"| **LeetCode** | [arshbibhaw](https://leetcode.com/arshbibhaw) | {lc_solved} |\n"
    table += f"| **HackerRank** | [arshbibhaw](https://hackerrank.com/arshbibhaw) | {hr_solved} |\n"
    table += f"| **Total** | — | **{total_solved}** |\n"
    
    return table, total_solved, total_contests

def generate_projects_table(repos, username):
    # Filter out forks and keep active repos
    active_repos = [r for r in repos if not r.get("fork", False) and r.get("pushed_at")]
    
    # Fetch contribution count for each repo
    for repo in active_repos:
        repo_name = repo.get("name")
        commits_url = f"https://api.github.com/repos/{username}/{repo_name}/commits?author={username}&per_page=1"
        try:
            commits_resp = requests.get(commits_url, headers=headers_github)
            count = 0
            if "Link" in commits_resp.headers:
                match = re.search(r'page=(\d+)>; rel="last"', commits_resp.headers["Link"])
                if match:
                    count = int(match.group(1))
            else:
                if commits_resp.status_code == 200:
                    count = len(commits_resp.json())
            repo["contributions_count"] = count
        except Exception as e:
            print(f"Error fetching commits for {repo_name}: {e}")
            repo["contributions_count"] = 0
            
    # Sort by contributions count descending, then by pushed_at descending
    active_repos.sort(key=lambda x: (x.get("contributions_count", 0), x.get("pushed_at")), reverse=True)
    
    # Pick top 5 projects
    top_repos = active_repos[:5]
    
    table = "| Project | Description | Tech Stack | Links |\n"
    table += "|---|---|---|---|\n"
    
    for repo in top_repos:
        name = repo.get("name", "")
        description = repo.get("description", "") or "No description provided."
        url = repo.get("html_url", "")
        homepage = repo.get("homepage", "")
        
        # Determine Tech Stack (Using language and topics)
        language = repo.get("language")
        topics = repo.get("topics", [])
        tech_stack = []
        if language: tech_stack.append(language)
        tech_stack.extend([t.replace("-", " ").title() for t in topics[:3]]) # limit to 3 topics
        
        tech_stack_str = ", ".join(tech_stack) if tech_stack else "N/A"
        
        # Links
        links = f"[Repo]({url})"
        if homepage:
            links = f"[Live]({homepage}) · " + links
            
        table += f"| **{name}** | {description} | {tech_stack_str} | {links} |\n"
        
    return table

# Custom PR Descriptions
CUSTOM_PR_DESCRIPTIONS = {
    "https://github.com/emmabostian/developer-portfolios/pull/3882": "Added DevHQ to the open-source developer portfolio directory",
    "https://github.com/Evavic44/portfolio-ideas/pull/677": "Added DevHQ to an open-source repository for inspiration of awesome portfolio ideas",
    "https://github.com/Quills-n-Stills-IIIT-KOTA/Q-n-S-Wbsite/pull/1": "Implemented the 'Connect-with-Us' Section and Enhanced the STRUCTURE.md file",
    "https://github.com/Quills-n-Stills-IIIT-KOTA/Interactive-Live-quiz-for-events-/pull/1": "Enhanced UI/UX Modernization, Independence Day Theme, and Performance Fixes"
}

def get_merged_prs(username):
    url = f"https://api.github.com/search/issues?q=is:pr+is:merged+author:{username}+-user:{username}&sort=updated&order=desc&per_page=10"
    try:
        resp = requests.get(url, headers=headers_github)
        data = resp.json()
        items = data.get("items", [])
        
        if not items:
            return ""
            
        # Group by organization and repository
        orgs = {}
        for item in items:
            pr_url = item.get("html_url")
            pr_title = item.get("title")
            pr_number = item.get("number")
            repo_url = item.get("repository_url", "").replace("api.github.com/repos/", "github.com/")
            repo_name = repo_url.split("github.com/")[-1]
            
            # Use custom description if available, otherwise fallback to PR title
            description = CUSTOM_PR_DESCRIPTIONS.get(pr_url, pr_title)
            
            try:
                org, repo = repo_name.split("/")
            except ValueError:
                org, repo = repo_name, repo_name
                
            if org not in orgs:
                orgs[org] = {}
            if repo not in orgs[org]:
                orgs[org][repo] = []
                
            orgs[org][repo].append({
                "pr_number": pr_number,
                "pr_url": pr_url,
                "description": description,
                "repo_url": repo_url
            })
            
        table = ""
        for org, repos in orgs.items():
            table += f"### [{org}](https://github.com/{org})\n"
            for repo, prs in repos.items():
                repo_url = prs[0]["repo_url"]
                table += f"- **[`{repo}`]({repo_url})**\n"
                for pr in prs:
                    table += f"  - [**#{pr['pr_number']}**]({pr['pr_url']}) — {pr['description']}\n"
            table += "\n"
            
        return table.strip() + "\n"
    except Exception as e:
        print(f"Error fetching PRs: {e}")
        return ""

def update_readme():
    # Use GITHUB_REPOSITORY_OWNER if available (in GitHub Actions), else default to 'arshbibhaw'
    username = os.getenv("GITHUB_REPOSITORY_OWNER", "arshbibhaw")
    
    print("Fetching GitHub Stats...")
    public_repos, total_stars, repos = get_github_stats(username)
    
    print("Fetching Vercel Analytics...")
    vercel_views = get_vercel_views()
    
    print("Fetching Open Source PRs...")
    prs_table = get_merged_prs(username)
    
    print("Fetching Codolio Stats...")
    codolio_stats = get_codolio_stats("arshbibhaw")

    print("Fetching LinkedIn Followers...")
    linkedin_followers = get_linkedin_followers()
    
    # Generate new content
    projects_table = generate_projects_table(repos, username)
    
    # Read README
    with open("README.md", "r", encoding="utf-8") as f:
        readme = f.read()
    
    # Replace Projects
    projects_pattern = re.compile(r"<!-- START_PROJECTS -->.*?<!-- END_PROJECTS -->", re.DOTALL)
    new_projects_section = f"<!-- START_PROJECTS -->\n{projects_table}<!-- END_PROJECTS -->"
    readme = projects_pattern.sub(new_projects_section, readme)
    
    # Replace Open Source PRs
    if prs_table:
        prs_pattern = re.compile(r"<!-- START_OPEN_SOURCE -->.*?<!-- END_OPEN_SOURCE -->", re.DOTALL)
        new_prs_section = f"<!-- START_OPEN_SOURCE -->\n{prs_table}<!-- END_OPEN_SOURCE -->"
        readme = prs_pattern.sub(new_prs_section, readme)
        
    # Replace Competitive Programming & DSA from Codolio
    if codolio_stats:
        cp_dsa_table, total_solved, total_contests = generate_cp_dsa_table(codolio_stats)
        if cp_dsa_table:
            cp_dsa_pattern = re.compile(r"<!-- START_CP_DSA -->.*?<!-- END_CP_DSA -->", re.DOTALL)
            new_cp_dsa_section = f"<!-- START_CP_DSA -->\n{cp_dsa_table}<!-- END_CP_DSA -->"
            readme = cp_dsa_pattern.sub(new_cp_dsa_section, readme)
            
        if total_solved:
            solved_row_pattern = re.compile(r"\| Total Questions Solved \| .*? \| All platforms \|")
            readme = solved_row_pattern.sub(f"| Total Questions Solved | {total_solved} | All platforms |", readme)
            
        if total_contests:
            contests_row_pattern = re.compile(r"\| Contests Attended \| .*? \| LeetCode \+ CodeChef \|")
            readme = contests_row_pattern.sub(f"| Contests Attended | {total_contests} | LeetCode + CodeChef |", readme)
            
        cc_rating = codolio_stats.get("codechef", {}).get("rating")
        cc_stars = codolio_stats.get("codechef", {}).get("stars")
        if cc_rating and cc_stars:
            cc_badge_pattern = re.compile(r"CodeChef_\d+★_·_Rating_\d+")
            readme = cc_badge_pattern.sub(f"CodeChef_{cc_stars}★_·_Rating_{cc_rating}", readme)
    
    # Update GitHub Repositories count dynamically in the stats table
    repo_row_pattern = re.compile(r"\| GitHub Repositories \| .*? \| Public \|")
    readme = repo_row_pattern.sub(f"| GitHub Repositories | {public_repos} | Public |", readme)
    
    if vercel_views is not None:
        # Update Portfolio Page Views
        views_row_pattern = re.compile(r"\| Portfolio Page Views \| .*? \| Page Views \(Last 30 days\) \|")
        # Format the number with commas (e.g., 5,750)
        formatted_views = f"{vercel_views:,}"
        readme = views_row_pattern.sub(f"| Portfolio Page Views | {formatted_views}+ | Page Views (Last 30 days) |", readme)

    if linkedin_followers is not None:
        # Keep the existing row label ("LinkedIn Connections") and format in plus-style (e.g., 4,120+)
        linkedin_row_pattern = re.compile(r"\| LinkedIn Connections \| .*? \| At Present \|")
        formatted_followers = f"{linkedin_followers:,}+"
        readme = linkedin_row_pattern.sub(f"| LinkedIn Connections | {formatted_followers} | At Present |", readme)
    
    # Write back
    with open("README.md", "w", encoding="utf-8") as f:
        f.write(readme)
    
    print("README.md updated successfully!")

if __name__ == "__main__":
    update_readme()
