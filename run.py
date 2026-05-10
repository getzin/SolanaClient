# run.py

import subprocess
import sys

if __name__ == "__main__":
    try:
        print("🚀 Starting Streamlit app...\n")
        subprocess.run([sys.executable, "-m", "streamlit", "run", "app/main.py"])
    except KeyboardInterrupt:
        print("\n🛑 Shutting down...")
