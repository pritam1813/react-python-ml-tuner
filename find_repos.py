import requests
import os
import time
import json
from dotenv import load_dotenv

load_dotenv()
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")

if not GITHUB_TOKEN:
    raise ValueError("🚨 GITHUB_TOKEN is missing! Check your .env file.")

def get_diverse_polyglot_repos(limit_per_query=30):
    print("🔍 Deploying Multi-Query Dragnet to GitHub...")
    
    queries = [
        "language:python topic:react stars:>500",
        "language:python topic:nextjs stars:>500",
        "language:python topic:typescript stars:>500",
        "language:typescript topic:django stars:>500",
        "language:typescript topic:fastapi stars:>500",
        "language:typescript topic:python stars:>500"
    ]
    
    url = "https://api.github.com/search/repositories"
    headers = {
        "Authorization": f"Bearer {GITHUB_TOKEN}",
        "Accept": "application/vnd.github.v3+json"
    }
    
    unique_repos = set()
    
    for query in queries:
        print(f"  📡 Scanning for: {query}")
        params = {
            "q": query,
            "sort": "stars",
            "order": "desc",
            "per_page": limit_per_query
        }
        
        response = requests.get(url, headers=headers, params=params)
        
        if response.status_code == 200:
            data = response.json()
            repos = data.get("items", [])
            
            for repo in repos:
                owner = repo['owner']['login']
                name = repo['name']
                unique_repos.add((owner, name))
        else:
            print(f"  ❌ API Error {response.status_code} on query '{query}': {response.text}")
            
        time.sleep(3) 
        
    return list(unique_repos)

if __name__ == "__main__":
    target_list = get_diverse_polyglot_repos()
    
    # Sorting alphabetically
    target_list.sort(key=lambda x: x[0].lower())
    
    with open('target_repos.json', 'w') as f:
        json.dump(target_list, f, indent=4)
        
    print(f"\n✅ Dragnet Complete! Saved {len(target_list)} unique repositories to target_repos.json.")