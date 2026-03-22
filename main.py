import find_repos
import scraper
# import transform
# import upload

def run_full_pipeline():
    print("==================================================")
    print("🤖 POLYGLOT BRIDGE ML PIPELINE INITIATED")
    print("==================================================")
    
    # Step 1: Build the Target List
    print("\n[STEP 1/4] Finding target repositories...")
    find_repos.run_dragnet() # NOTE: You will need to wrap your find_repos.py logic in a run_dragnet() function just like we did with run_scraper()!
    
    # Step 2: Extract the Raw Data
    print("\n[STEP 2/4] Extracting raw code diffs...")
    scraper.run_scraper()
    
    # Step 3: Transform for AI (Coming Soon)
    # print("\n[STEP 3/4] Transforming raw data into conversational JSONL...")
    # transform.run_transformer()
    
    # Step 4: Upload to AWS (Coming Soon)
    # print("\n[STEP 4/4] Pushing final dataset to AWS S3...")
    # upload.run_upload()

    print("\n==================================================")
    print("✨ PIPELINE EXECUTED SUCCESSFULLY")
    print("==================================================")

if __name__ == "__main__":
    run_full_pipeline()