import json
import os
import requests
import time
from dotenv import load_dotenv

# --- CONFIGURATION ---
load_dotenv()
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")
if not GITHUB_TOKEN:
    raise ValueError("🚨 GITHUB_TOKEN is missing! Check your .env file.")

HEADERS = {
    "Authorization": f"Bearer {GITHUB_TOKEN}",
    "Accept": "application/vnd.github.v3+json"
}

BACKEND_EXTENSIONS = ('.py',)
FRONTEND_EXTENSIONS = ('.tsx', '.jsx', '.ts', '.js')

# --- HELPER FUNCTIONS ---

def is_english_only(text):
    # This built-in Python method returns False if it finds Chinese, Russian, emojis, etc.
    return text.isascii()

def get_pr_files_diff(owner, repo, pr_number):
    url = f"https://api.github.com/repos/{owner}/{repo}/pulls/{pr_number}/files"
    try:
        response = requests.get(url, headers=HEADERS, timeout=10)
        if response.status_code == 200:
            return response.json()
    except Exception as e:
        print(f"  [!] Failed to fetch diff for PR #{pr_number}: {e}")
    return []

def format_for_ai(python_code, react_code):
    system_prompt = (
        "You are an expert full-stack engineer. Analyze the provided Python backend code changes "
        "and generate the exact frontend React/TypeScript code required to support this update."
    )
    
    # We package it into the standard Hugging Face Chat Template
    return {
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Here are the backend Python changes:\n\n{python_code}"},
            {"role": "assistant", "content": f"Here are the corresponding frontend changes:\n\n{react_code}"}
        ]
    }

# --- MAIN ORCHESTRATOR ---

def run_transformer():
    print("🧠 Starting Data Transformation & Deep Fetch...")
    
    input_file = 'raw_dataset.jsonl'
    output_file = 'training_dataset.jsonl'
    
    if not os.path.exists(input_file):
        print(f"❌ Could not find {input_file}. Run scraper.py first!")
        return

    # Clear old output file if it exists
    if os.path.exists(output_file):
        os.remove(output_file)

    successful_transforms = 0
    skipped_language = 0

    with open(input_file, 'r') as infile, open(output_file, 'a') as outfile:
        lines = infile.readlines()
        print(f"📦 Found {len(lines)} raw records to process.")
        
        for index, line in enumerate(lines):
            pr_data = json.loads(line.strip())
            repo_owner = pr_data['repo'] # Note: In our previous script, we saved 'repo' as the repository name. If you saved it as a string, adjust if needed.
            
            # Quick check if your scraper saved 'owner' and 'repo' separately. 
            # If your target_repos.json had ("getsentry", "sentry"), and you saved "repo": "sentry", we need the owner.
            # Assuming you saved the full string or owner is available. 
            # *Fix based on earlier script*: Our earlier script didn't save the owner in the JSON! 
            # Let's dynamically extract it by doing a quick search, OR we can just assume you'll update your scraper. 
            # WAIT: If you used the script I gave you, it saved: {"repo": "sentry", "pr_number": ...}.
            # Let's read the target_repos.json to match the owner!
            owner = None
            try:
                with open('target_repos.json', 'r') as f:
                    targets = json.load(f)
                    for t_owner, t_repo in targets:
                        if t_repo == pr_data['repo']:
                            owner = t_owner
                            break
            except:
                pass
            
            if not owner:
                owner = pr_data.get('owner', 'unknown') # Fallback

            pr_number = pr_data['pr_number']
            title = pr_data.get('title', '')

            # 1. The Language Filter
            if not is_english_only(title):
                skipped_language += 1
                continue

            print(f"  [{index + 1}/{len(lines)}] Fetching code for {owner}/{pr_data['repo']} PR #{pr_number}...")

            # 2. The Deep Fetch
            files = get_pr_files_diff(owner, pr_data['repo'], pr_number)
            
            python_text = ""
            react_text = ""

            for file in files:
                filename = file['filename']
                patch = file.get('patch', '') # 'patch' contains the actual + and - code lines
                
                if not patch:
                    continue # Skip binary files or files with no text diff
                    
                if filename.endswith(BACKEND_EXTENSIONS):
                    python_text += f"--- {filename} ---\n{patch}\n\n"
                elif filename.endswith(FRONTEND_EXTENSIONS):
                    react_text += f"--- {filename} ---\n{patch}\n\n"

            # 3. Validation & Formatting
            if python_text and react_text:
                ai_formatted_row = format_for_ai(python_text, react_text)
                outfile.write(json.dumps(ai_formatted_row) + '\n')
                successful_transforms += 1
            
            time.sleep(1) # Protect against API limits

    print("\n==================================================")
    print(f"✅ Transformation Complete!")
    print(f"🗑️ Skipped (Non-English): {skipped_language}")
    print(f"💎 Final AI-Ready Examples: {successful_transforms}")
    print(f"💾 Saved to: {output_file}")
    print("==================================================")

if __name__ == "__main__":
    run_transformer()