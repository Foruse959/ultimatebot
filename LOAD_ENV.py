#!/usr/bin/env python3
"""Load .env file manually without dotenv dependency"""
import os

def load_env():
    if os.path.exists('.env'):
        with open('.env', 'r') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    os.environ[key] = value

if __name__ == "__main__":
    load_env()
    print("Environment loaded from .env")
