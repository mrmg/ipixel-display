import subprocess
import sys
import os
from typing import Optional, List, Dict, Any

from .api import fetch_competitions, fetch_matches, fetch_match_by_id
from .formatter import TEMPLATES, _enhance_match, format_match


def run_interactive():
    print("\n⚽ Football Match Picker\n")
    
    # Validate API token
    from .api import API_TOKEN
    if not API_TOKEN:
        print("❌ Error: FOOTBALL_DATA_API_TOKEN environment variable not set")
        print("   Please set your API token and try again")
        return
    
    try:
        print("📡 Fetching competitions...", end=" ", flush=True)
        competitions = fetch_competitions()
        if not competitions:
            print("❌")
            print("❌ Failed to fetch competitions. Check your API token and internet connection.")
            return
        print("✅")
    except KeyboardInterrupt:
        print("\n\n⏹️  Cancelled by user")
        return
    except Exception as e:
        print("❌")
        print(f"❌ Error fetching competitions: {e}")
        return
    
    competitions_dict = {comp.get("code"): comp for comp in competitions if comp.get("code")}
    codes = list(competitions_dict.keys())
    
    print("\n📋 Available competitions:")
    for i, code in enumerate(codes, 1):
        name = competitions_dict[code].get("name", "Unknown")
        print(f"  {i}. {name} ({code})")
    
    selected_code: str = ""
    while True:
        try:
            choice = input(f"\nSelect competition (1-{len(codes)}): ").strip()
            idx = int(choice) - 1
            if 0 <= idx < len(codes):
                selected_code = str(codes[idx])
                selected_comp = competitions_dict[selected_code]
                break
            print(f"❌ Please enter a number between 1 and {len(codes)}")
        except ValueError:
            print(f"❌ Please enter a valid number")
        except KeyboardInterrupt:
            print("\n\n⏹️  Cancelled by user")
            return
    
    comp_name = selected_comp.get("name", selected_code)
    print(f"\n🔍 Searching for LIVE matches in {comp_name}...", end=" ", flush=True)
    
    try:
        live_matches = fetch_matches(selected_code, status="IN_PLAY", timeout=20)
    except KeyboardInterrupt:
        print("\n\n⏹️  Cancelled by user")
        return
    except Exception as e:
        print("❌")
        print(f"❌ Error fetching matches: {e}")
        return
    
    if not live_matches:
        print("✅")
        print("❌ No LIVE matches in this competition right now")
        return
    
    print(f"✅ Found {len(live_matches)} match(es)\n")
    
    print("🎮 LIVE matches:")
    for i, match in enumerate(live_matches, 1):
        home = match.get("home_team_short", "")
        away = match.get("away_team_short", "")
        score_h = match.get("home_score", 0) or 0
        score_a = match.get("away_score", 0) or 0
        minute = match.get("minute", 0) or 0
        print(f"  {i}. {home} {score_h}-{score_a} {away} ({minute}' - LIVE)")
    
    while True:
        try:
            choice = input(f"\nSelect match (1-{len(live_matches)}): ").strip()
            idx = int(choice) - 1
            if 0 <= idx < len(live_matches):
                selected_match_summary = live_matches[idx]
                break
            print(f"❌ Please enter a number between 1 and {len(live_matches)}")
        except ValueError:
            print(f"❌ Please enter a valid number")
        except KeyboardInterrupt:
            print("\n\n⏹️  Cancelled by user")
            return
    
    match_id_raw = selected_match_summary.get("id")
    home_short = selected_match_summary.get("home_team_short", "")
    away_short = selected_match_summary.get("away_team_short", "")
    
    if not match_id_raw:
        print("❌ Error: Could not determine match ID")
        return
    
    match_id = int(match_id_raw)
    print(f"\n📊 Fetching full match details for {home_short} vs {away_short}...", end=" ", flush=True)
    try:
        match_data = fetch_match_by_id(match_id)
    except KeyboardInterrupt:
        print("\n\n⏹️  Cancelled by user")
        return
    except Exception as e:
        print("❌")
        print(f"❌ Error fetching match details: {e}")
        return
    
    if not match_data:
        print("❌")
        print("❌ Failed to fetch match details")
        return
    print("✅")
    
    enhanced = _enhance_match(match_data)
    formatted = format_match(enhanced, TEMPLATES["led-scoreboard"])
    
    lines = formatted.split("\n")
    print(f"\n📺 Initial display:\n")
    for line in lines:
        print(f"  {line}")
    
    print(f"\n📡 Starting live score refresh (every 60 seconds)...", end=" ", flush=True)
    try:
        import shutil
        ipixel_path = shutil.which("ipixel-output") or "/home/mrmg/.local/bin/ipixel-output"
        football_data_path = shutil.which("football-data") or "/home/mrmg/.local/bin/football-data"
        
        exec_cmd = f"{football_data_path} --match-id {match_id} --format led-scoreboard --force-refresh"
        
        cmd = [
            ipixel_path,
            "--exec", exec_cmd,
            "--interval", "60",
            "--brightness", "80"
        ]
        
        print("✅")
        result = subprocess.run(cmd, env=os.environ.copy())
        
        if result.returncode != 0:
            print(f"⚠️  ipixel-output exited with code {result.returncode}")
    except FileNotFoundError as e:
        print("❌")
        print(f"❌ Command not found: {e}")
        print("   Make sure ipixel-output and football-data are installed")
    except KeyboardInterrupt:
        print("\n\n⏹️  Display stopped by user")
    except subprocess.TimeoutExpired:
        print("❌")
        print("❌ Display process timed out")
    except Exception as e:
        print("❌")
        print(f"❌ Error starting display: {e}")
