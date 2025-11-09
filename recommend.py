"""
Car Recommendation System

This script generates personalized car recommendations using:
- User quiz responses (quiz_response.json)
- Car inventory data (data.json)
- Feature ontology mapping (feature_ontology.json)
- OpenAI GPT-4 via OpenRouter API

The script:
1. Loads user preferences from quiz_response.json
2. Loads car inventory and feature ontology
3. Sends structured prompt to LLM for scoring and ranking
4. Returns top 5 car recommendations in result.json
5. Falls back to local scoring if API fails

Output: result.json with top_picks array containing ranked recommendations.
"""
import os
import json
import requests
import traceback
import sys
import time
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# ========== Configuration ==========
MODEL = "openai/gpt-4.1-mini"  # LLM model for recommendations
TEMPERATURE = 0.2  # Lower temperature for more consistent results
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"

# ========== File Paths ==========
ROOT = Path(os.getcwd())  # Current working directory (where quiz_response.json is copied)
LOG_DIR = ROOT / "logs"
LOG_DIR.mkdir(exist_ok=True)
LOG_FILE = LOG_DIR / "recommend.log"


def log(msg: str):
    """Write timestamped message to log file."""
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(time.strftime("[%Y-%m-%d %H:%M:%S] ") + msg + "\n")


def load_json(p: Path) -> dict:
    """Load JSON file, raising error if not found."""
    if not p.exists():
        raise FileNotFoundError(f"Missing file: {p}")
    with p.open("r", encoding="utf-8") as f:
        return json.load(f)


def normalize_inventory(inv):
    """
    Normalize feature names in inventory data.
    Handles aliases like 'adaptive_cruise' -> 'adaptive_cruise_control'.
    """
    alias = {
        "adaptive_cruise": "adaptive_cruise_control",
        "adaptive_cruise_control": "adaptive_cruise_control",
    }
    for item in inv:
        if isinstance(item, dict) and "trims" in item:
            for t in item["trims"]:
                feats = t.get("features", [])
                # Normalize feature names using aliases
                t["features"] = sorted(set([alias.get(x, x) for x in feats]))
    return inv


def local_fallback_score(inv, user):
    """
    Simple local scoring fallback if API fails.
    Ensures UI never shows "no recs" even if API is down.
    
    Scoring criteria:
    - Body type (SUV preferred): 30 points
    - Price fit ($45-55k ideal): 20 points
    - Use case (hybrid, mpg, AWD): 25 points
    - Requested features: 15 points
    - Nice-to-have features: 10 points
    """
    # Hardcoded preferences for fallback (can be extracted from user profile)
    desired_price_low, desired_price_high = 45000, 55000
    must_have = {"wireless_carplay"}  # From quiz
    nice_pool = {"heated_front_seats", "blind_spot_monitor", "panoramic_roof", 
                 "moonroof", "ventilated_seats"}
    
    rows = []
    for item in inv:
        body = (item.get("body_type") or "").lower()
        for t in item.get("trims", []):
            msrp = t.get("msrp_usd", 10**9)
            drivetrain = (t.get("drive_type") or "").upper()
            fuel = t.get("fuel_type")
            mpg_city = t.get("mpg", {}).get("city", 0)
            ft = set(t.get("features", []))
            score = 0
            
            # Body type scoring
            if body == "suv":
                score += 30
            
            # Price scoring
            if desired_price_low <= msrp <= desired_price_high:
                score += 20
            elif msrp < desired_price_low:
                score += 12
            
            # Use case scoring (hybrid, mpg, AWD)
            use = 0
            if fuel == "hybrid": 
                use += 12
            if mpg_city >= 35: 
                use += 8
            if drivetrain in ("AWD", "4X4"): 
                use += 5
            score += min(use, 25)
            
            # Requested feature scoring
            if "wireless_carplay" in ft: 
                score += 15
            
            # Nice-to-have features scoring
            score += min(len(ft & nice_pool) * 3, 10)
            
            rows.append({
                "rank": 0,  # Set later after sorting
                "trim_id": t["id"],
                "score": int(round(score)),
                "msrp_usd": msrp,
                "why": f"{item.get('body_type')} {fuel} {drivetrain} | city mpg {mpg_city}" + 
                       (" | CarPlay" if "wireless_carplay" in ft else ""),
                "key_matches": [],
                "image": t.get("image", ""),
            })
    
    # Sort by score (descending), then by price (ascending)
    rows.sort(key=lambda r: (-r["score"], r["msrp_usd"]))
    
    # Assign ranks to top 5
    for i, r in enumerate(rows[:5], 1):
        r["rank"] = i
    
    return {"top_picks": rows[:5], "alternates": [], "debug": {"notes": ["local fallback used"]}}


def main():
    """
    Main execution flow:
    1. Check API key
    2. Load data files (inventory, ontology, user preferences)
    3. Build LLM prompts
    4. Call OpenRouter API
    5. Parse and validate response
    6. Write result.json
    7. Fallback to local scoring if API fails
    """
    try:
        log("--- run start ---")
        
        # 1) Check API key
        api_key = os.getenv("OPENROUTER_API_KEY", "")
        if not api_key:
            raise RuntimeError("OPENROUTER_API_KEY missing (not visible to this process)")
        
        # 2) Load required files
        data_path = ROOT / "data.json"
        ont_path = ROOT / "feature_ontology.json"
        user_path = ROOT / "quiz_response.json"
        
        inventory = normalize_inventory(load_json(data_path))
        ontology = load_json(ont_path)
        user_prefs = load_json(user_path)
        
        # 3) Build LLM prompts
        system = """
You are an automotive matchmaker. Given inventory, a feature-ontology, and a user profile:
1) Treat `adaptive_cruise` == `adaptive_cruise_control`.
2) Score each trim (0–100):
   - Body type pref (SUV) ... 30
   - Price fit ($45–55k ideal; under ok; over penalized) ... 20
   - Use case (city + road trips → hybrid & good city mpg; AWD preferred) ... 25
   - Requested features (Wireless Apple CarPlay) ... 15
   - Comfort/safety extras (heated seats, blind spot, panoramic roof) ... 10
3) Return top 5.
Return JSON only with this schema:
{
  "top_picks": [
    {"rank":1,"trim_id":"","score":0,"msrp_usd":0,"why":"","key_matches":[],"image":""}
  ],
  "alternates":[{"trim_id":"","why":""}],
  "debug":{"weights":{},"notes":[]}
}
""".strip()
        
        user = f"""
INVENTORY_JSON <<<
{json.dumps(inventory, ensure_ascii=False)}
>>>

FEATURE_ONTOLOGY_JSON <<<
{json.dumps(ontology, ensure_ascii=False)}
>>>

USER_PROFILE_JSON <<<
{json.dumps(user_prefs, ensure_ascii=False)}
>>>

Important:
- Treat `adaptive_cruise` and `adaptive_cruise_control` as equivalent.
- If Wireless Apple CarPlay is not explicitly listed, do NOT assume it.
- Return valid JSON only.
""".strip()
        
        # 4) Call OpenRouter API
        payload = {
            "model": MODEL,
            "temperature": TEMPERATURE,
            "response_format": {"type": "json_object"},  # Force JSON response
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        }
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://toyota-car-selector.com",  # Optional but recommended
            "X-Title": "Toyota Car Selector",  # Optional but recommended
        }
        
        resp = requests.post(OPENROUTER_URL, headers=headers, json=payload, timeout=90)
        raw_text = resp.text
        
        # Save raw response for debugging
        (ROOT / "openrouter_raw.json").write_text(raw_text, encoding="utf-8")
        
        if not resp.ok:
            log(f"OpenRouter HTTP {resp.status_code}: {raw_text[:500]}")
            raise RuntimeError(f"OpenRouter error {resp.status_code}")
        
        # 5) Parse response
        data = resp.json()
        content = data.get("choices", [{}])[0].get("message", {}).get("content", "{}")
        result = json.loads(content)
        
        # 6) Guard: ensure top_picks exists and non-empty
        if not isinstance(result, dict) or not result.get("top_picks"):
            log("Empty top_picks from model; using local fallback.")
            fallback = local_fallback_score(inventory, user_prefs)
            (ROOT / "result.json").write_text(json.dumps(fallback, indent=2), encoding="utf-8")
            print("fallback")  # Signal to frontend that fallback was used
            return
        
        # 7) Write result.json for popup display
        (ROOT / "result.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
        print("ok")  # Signal successful completion
        
    except Exception as e:
        # Log error and write error-shaped result so popup can show a message
        tb = traceback.format_exc()
        log(f"ERROR: {e}\n{tb}")
        error_payload = {
            "top_picks": [],
            "alternates": [],
            "error": f"{type(e).__name__}: {e}",
        }
        (ROOT / "result.json").write_text(json.dumps(error_payload, indent=2), encoding="utf-8")
        print("error")  # Signal error to frontend

if __name__ == "__main__":
    main()
