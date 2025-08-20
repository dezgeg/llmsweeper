#!/usr/bin/env python3
"""
Demo script to showcase the minesweeper system
Starts server and runs a quick mock LLM game
"""

import subprocess
import time
import signal
import sys
import os

def run_demo():
    print("🎮 Minesweeper LLM Demo")
    print("=" * 40)
    
    # Start server in background
    print("Starting server...")
    server_process = subprocess.Popen([sys.executable, "server.py"], 
                                    stdout=subprocess.PIPE, 
                                    stderr=subprocess.PIPE)
    
    # Give server time to start
    time.sleep(2)
    
    try:
        print("Running mock LLM client...")
        print("-" * 40)
        
        # Run mock LLM client
        result = subprocess.run([sys.executable, "mock_llm_client.py", "demo-gpt-4"], 
                              timeout=30)
        
        print("-" * 40)
        print("Demo completed!")
        
    except subprocess.TimeoutExpired:
        print("Demo timed out (this is normal for longer games)")
    except KeyboardInterrupt:
        print("\nDemo interrupted by user")
    finally:
        # Clean up server
        print("Stopping server...")
        server_process.terminate()
        try:
            server_process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            server_process.kill()
        
        print("Demo finished!")

if __name__ == "__main__":
    try:
        run_demo()
    except KeyboardInterrupt:
        print("\nDemo interrupted")
        sys.exit(1)