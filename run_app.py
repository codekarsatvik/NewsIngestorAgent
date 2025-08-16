#!/usr/bin/env python3
"""
Simple launcher for the News Ingestor Web Application.
"""

import os
import sys
import subprocess

def check_dependencies():
    """Check if required dependencies are installed."""
    required_packages = [
        'flask', 'langchain', 'langchain_groq', 'sentence_transformers'
    ]
    
    missing_packages = []
    for package in required_packages:
        try:
            __import__(package.replace('-', '_'))
        except ImportError:
            missing_packages.append(package)
    
    if missing_packages:
        print("❌ Missing required packages:")
        for package in missing_packages:
            print(f"   - {package}")
        print("\n💡 Install them with: pip install -r requirements.txt")
        return False
    
    return True

def check_env_file():
    """Check if .env file exists with required API keys."""
    if not os.path.exists('.env'):
        print("❌ .env file not found!")
        print("💡 Create a .env file with:")
        print("   GNEWS_API_KEY=your_gnews_api_key_here")
        print("   GROQ_API_KEY=your_groq_api_key_here")
        return False
    
    # Check if API keys are set
    from dotenv import load_dotenv
    load_dotenv()
    
    gnews_key = os.getenv('GNEWS_API_KEY')
    groq_key = os.getenv('GROQ_API_KEY')
    
    if not gnews_key:
        print("❌ GNEWS_API_KEY not found in .env file")
        return False
    
    if not groq_key:
        print("❌ GROQ_API_KEY not found in .env file")
        return False
    
    print("✅ Environment variables loaded successfully")
    return True

def main():
    """Main launcher function."""
    print("🚀 News Ingestor Launcher")
    print("=" * 30)
    
    # Check dependencies
    if not check_dependencies():
        sys.exit(1)
    
    # Check environment
    if not check_env_file():
        sys.exit(1)
    
    print("\n✅ All checks passed!")
    print("🌐 Starting News Ingestor Web Application...")
    print("📱 The app will open in your browser at: http://localhost:5000")
    print("🛑 Press Ctrl+C to stop the application")
    print("=" * 50)
    
    try:
        # Run the main application
        from src.main import main as run_app
        run_app()
    except KeyboardInterrupt:
        print("\n\n👋 Application stopped by user")
    except Exception as e:
        print(f"\n❌ Error running application: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()