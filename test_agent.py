#!/usr/bin/env python3
"""
Simple test script for the improved News Agent.
"""

import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

def test_fallback_queries():
    """Test the fallback query generation."""
    try:
        from agents.news_agent import _generate_search_queries
        
        print("🧪 Testing fallback query generation")
        print("=" * 40)
        
        test_cases = [
            "Fight Club Movie",
            "The Dark Knight",
            "Inception",
            "Non-existent Movie 12345"
        ]
        
        for topic in test_cases:
            queries = _generate_search_queries(topic, {})
            print(f"\n🎯 Topic: '{topic}'")
            print(f"🔍 Queries: {queries}")
            
    except ImportError as e:
        print(f"❌ Import error: {e}")
    except Exception as e:
        print(f"❌ Error: {e}")

def test_movie_metadata():
    """Test movie metadata lookup."""
    try:
        from agents.news_agent import _get_movie_metadata
        
        print("\n🧪 Testing movie metadata lookup")
        print("=" * 40)
        
        # Mock movie metadata
        mock_movies = [
            {"title": "Fight Club", "year": 1999, "type": "Movie"},
            {"title": "The Dark Knight", "year": 2008, "type": "Movie"},
            {"title": "Inception", "year": 2010, "type": "Movie"}
        ]
        
        test_topics = ["Fight Club", "Dark Knight", "Inception", "Unknown Movie"]
        
        for topic in test_topics:
            movie_info = _get_movie_metadata(topic, mock_movies)
            if movie_info:
                print(f"✅ Found: '{topic}' -> {movie_info['title']} ({movie_info['year']})")
            else:
                print(f"❌ Not found: '{topic}'")
                
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    print("🚀 Testing Improved News Agent")
    print("=" * 50)
    
    test_fallback_queries()
    test_movie_metadata()
    
    print("\n" + "=" * 50)
    print("🏁 Testing completed!")
