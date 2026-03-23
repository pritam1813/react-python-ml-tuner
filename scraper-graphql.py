import requests
import json
import os
import time
from dotenv import load_dotenv

# --- 1. PIPELINE CONFIGURATION ---
BACKEND_EXTENSIONS = ('.py',)
FRONTEND_EXTENSIONS = ('.tsx', '.jsx', '.ts', '.js')
BLOCKLIST_WORDS = ["lint", "format", "prettier", "black", "style", "chore", "bump", "deps"]
MAX_FILES_PER_PR = 15
PAGES_PER_REPO = 15  # 15 pages * 100 PRs = up to 1500 PRs per repo

# --- 2. AUTHENTICATION ---
load_dotenv()
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")
if not GITHUB_TOKEN:
    raise ValueError("🚨 GITHUB_TOKEN is missing! Check your .env file.")

HEADERS = {"Authorization": f"Bearer {GITHUB_TOKEN}"}
GRAPHQL_URL = "https://api.github.com/graphql"

# --- 3. THE GRAPHQL ENGINE ---
def fetch_graphql_page(owner, repo, cursor=None):
    # If we have a cursor, we tell GraphQL to fetch the page *after* it
    after_clause = f', after: "{cursor}"' if cursor else ""
    
    # This single query replaces 101 REST API calls!
    query = f"""
    {{
      repository(owner: "{owner}", name: "{repo}") {{
        pullRequests(states: MERGED, first: 100, orderBy: {{field: CREATED_AT, direction: DESC}}{after_clause}) {{
          pageInfo {{
            hasNextPage
            endCursor
          }}
          nodes {{
            number
            title
            files(first: 20) {{
              totalCount
              nodes {{
                path
              }}
            }}
          }}
        }}
      }}
    }}
    """
    
    try:
        response = requests.post(GRAPHQL_URL, json={'query': query}, headers=HEADERS, timeout=15)
        if response.status_code == 200:
            return response.json()
        else:
            print(f"  [!] API Error {response.status_code}: {response.text}")
    except Exception as e:
        print(f"  [!] Request failed: {e}")
        
    return None

# --- 4. FILTER LOGIC ---
def is_valid_bridge(pr_title, files_data):
    # 1. Size Filter: GraphQL tells us the total count instantly
    if files_data['totalCount'] > MAX_FILES_PER_PR:
        return False

    # 2. Blocklist Filter
    title_lower = pr_title.lower() 
    for word in BLOCKLIST_WORDS:
        if word in title_lower:
            return False
            
    # 3. Extension Filter
    has_backend = False
    has_frontend = False

    # GraphQL formats files as a list of 'nodes' with 'path' instead of 'filename'
    for file_node in files_data['nodes']:
        filename = file_node['path']
        if filename.endswith(BACKEND_EXTENSIONS):
            has_backend = True
        if filename.endswith(FRONTEND_EXTENSIONS):
            has_frontend = True
            
    return has_backend and has_frontend

# --- 5. THE MAIN PROCESS ---
def run_scraper():
    print("🚀 Starting High-Speed GraphQL Extraction...")
    
    try:
        with open('target_repos.json', 'r') as f:
            target_repos = json.load(f)
    except FileNotFoundError:
        print("❌ target_repos.json not found! Run find_repos.py first.")
        return

    output_filename = 'raw_dataset.jsonl'
    if os.path.exists(output_filename):
        os.remove(output_filename) 

    total_matches = 0

    for owner, repo in target_repos:
        print(f"\n🎯 TARGETING: {owner}/{repo}")
        
        cursor = None # This acts as our "page number" bookmark for GraphQL
        
        for page in range(1, PAGES_PER_REPO + 1):
            print(f"  --- Fetching Batch {page} ---")
            
            data = fetch_graphql_page(owner, repo, cursor)
            
            # Navigate the JSON response to find the PR list
            try:
                pr_connection = data['data']['repository']['pullRequests']
                prs = pr_connection['nodes']
            except (KeyError, TypeError):
                print("  [!] Could not parse repository data. Skipping to next repo.")
                break
                
            if not prs:
                break

            for pr in prs:
                # GraphQL returns an empty dict for title sometimes if it's weird, default to empty string
                pr_title = pr.get('title', '')
                pr_number = pr.get('number')
                files_data = pr.get('files', {'totalCount': 0, 'nodes': []})
                
                if is_valid_bridge(pr_title, files_data):
                    print(f"    🌟 MATCH FOUND! Storing PR #{pr_number}")
                    total_matches += 1
                    
                    # Save it in the exact format we need
                    pr_data = {"repo": repo, "pr_number": pr_number, "title": pr_title}
                    
                    with open(output_filename, 'a') as f:
                        f.write(json.dumps(pr_data) + '\n')
            
            # Check if there is another page. If so, update the cursor bookmark.
            if pr_connection['pageInfo']['hasNextPage']:
                cursor = pr_connection['pageInfo']['endCursor']
            else:
                break
            
            # Just a tiny 0.5s pause to be polite to the server
            time.sleep(0.5) 

    print(f"\n✅ GraphQL Extraction complete! Found {total_matches} raw Polyglot Bridges.")

if __name__ == "__main__":
    run_scraper()