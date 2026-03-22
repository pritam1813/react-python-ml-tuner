import requests
import json
import time
import os
from dotenv import load_dotenv

# --- 1. PIPELINE CONFIGURATION (Easy to change for future projects!) ---
BACKEND_EXTENSIONS = ('.py',)
FRONTEND_EXTENSIONS = ('.tsx', '.jsx', '.ts', '.js')
BLOCKLIST_WORDS = ["lint", "format", "prettier", "black", "style", "chore", "bump", "deps"]
MAX_FILES_PER_PR = 15
PAGES_PER_REPO = 15

# --- 2. AUTHENTICATION ---
load_dotenv()
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")
if not GITHUB_TOKEN:
    raise ValueError("🚨 GITHUB_TOKEN is missing! Check your .env file.")

headers = {"Authorization": f"Bearer {GITHUB_TOKEN}", "Accept": "application/vnd.github.v3+json"}

# --- 3. CORE FUNCTIONS ---
def get_merged_prs(owner, repo, page):
    url = f"https://api.github.com/repos/{owner}/{repo}/pulls"
    params = {"state": "closed", "per_page": 100, "page": page}
    try:
        response = requests.get(url, headers=headers, params=params, timeout=10)
        if response.status_code == 200:
            return [pr for pr in response.json() if pr.get('merged_at') is not None]
    except Exception as e:
        print(f"  [!] Request failed: {e}")
    return []

def get_pr_files(owner, repo, pr_number):
    url = f"https://api.github.com/repos/{owner}/{repo}/pulls/{pr_number}/files"
    response = requests.get(url, headers=headers)
    return response.json() if response.status_code == 200 else []

def is_valid_bridge(pr_title, files):
    if len(files) > MAX_FILES_PER_PR:
        return False

    title_lower = pr_title.lower() 
    for word in BLOCKLIST_WORDS:
        if word in title_lower:
            return False
            
    has_backend = False
    has_frontend = False

    for file in files:
        if file['filename'].endswith(BACKEND_EXTENSIONS):
            has_backend = True
        if file['filename'].endswith(FRONTEND_EXTENSIONS):
            has_frontend = True
            
    return has_backend and has_frontend

# --- 4. THE MAIN PROCESS ---
def run_scraper():
    print("🚀 Starting Raw Data Extraction...")
    
    try:
        with open('target_repos.json', 'r') as f:
            target_repos = json.load(f)
    except FileNotFoundError:
        print("❌ target_repos.json not found! Please run find_repos.py first.")
        return

    output_filename = 'raw_dataset.jsonl'
    if os.path.exists(output_filename):
        os.remove(output_filename) # Start fresh

    total_matches = 0

    for owner, repo in target_repos:
        print(f"\n🎯 TARGETING: {owner}/{repo}")
        for page in range(1, PAGES_PER_REPO + 1):
            prs = get_merged_prs(owner, repo, page)
            if not prs:
                break

            for pr in prs:
                pr_number = pr['number']
                pr_title = pr['title']
                files = get_pr_files(owner, repo, pr_number)
                
                if is_valid_bridge(pr_title, files):
                    print(f"  🌟 MATCH FOUND! Storing PR #{pr_number}")
                    total_matches += 1
                    
                    # We save the raw dictionary.
                    pr_data = {"repo": repo, "pr_number": pr_number, "title": pr_title, "files": files}
                    
                    with open(output_filename, 'a') as f:
                        f.write(json.dumps(pr_data) + '\n')
                
                time.sleep(1) # Rate limit protection

    print(f"\n✅ Extraction complete! Found {total_matches} raw Polyglot Bridges.")

# If someone runs `python scraper.py` directly, execute run_scraper()
if __name__ == "__main__":
    run_scraper()