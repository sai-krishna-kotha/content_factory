import requests
import time
import os

# --- CONFIGURATION ---
# Make sure your FastAPI server is running before executing this script!
API_URL = "http://localhost:8000/api/v1/images/generate"
PROMPTS_FILE = "prompts.txt"

def run_batch_generation():
    # 1. Check if the text file exists
    if not os.path.exists(PROMPTS_FILE):
        print(f"❌ Error: '{PROMPTS_FILE}' not found!")
        print("Please create a 'prompts.txt' file in this folder and add your prompts (one per line).")
        return

    # 2. Read the prompts and ignore any blank lines
    with open(PROMPTS_FILE, "r", encoding="utf-8") as file:
        prompts = [line.strip() for line in file.readlines() if line.strip()]

    if not prompts:
        print(f"⚠️ '{PROMPTS_FILE}' is empty. Add some prompts first!")
        return

    print(f"🚀 Found {len(prompts)} prompts. Starting batch generation...\n")

    # 3. Loop through each prompt and hit the API
    for index, prompt in enumerate(prompts, start=1):
        print(f"▶️ Processing Image {index}/{len(prompts)}...")
        print(f"   Prompt: {prompt[:75]}...") # Prints first 75 chars to keep terminal clean
        
        payload = {
            "prompt": prompt,
            "scene_number": index  # This guarantees the images are saved in order (scene_1, scene_2, etc.)
        }
        
        try:
            # Send the request to your local FastAPI server
            response = requests.post(API_URL, json=payload, timeout=300) # 5 min timeout per image
            
            if response.status_code == 200:
                data = response.json()
                image_path = data.get("image_path")
                print(f"   ✅ Success! Saved to: {image_path}\n")
            else:
                print(f"   ❌ API Error ({response.status_code}): {response.text}\n")
                
        except requests.exceptions.RequestException as e:
            print(f"   ❌ Connection Error: Is your FastAPI server running? Details: {e}\n")
            break # Stop the script if the server is completely down
            
        # A tiny delay between requests to keep the server stable
        time.sleep(1)

    print("🎉 Batch generation complete!")

if __name__ == "__main__":
    run_batch_generation()