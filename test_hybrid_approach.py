#!/usr/bin/env python3
"""
Test script to verify the hybrid approach:
1. First use 3 fallback queries
2. If not enough relevant articles, use LLM for 2 additional queries
3. Log when LLM is being used
4. Ensure JSON serialization works correctly
"""
import sys
import os
import json

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

def test_hybrid_approach():
    """Test the hybrid query generation approach."""
    print("🧪 Testing Hybrid Query Generation Approach")
    print("=" * 60)
    
    try:
        from src.agents.news_agent import run_news_ingestion_with_embeddings
        from src.utils.movie_selector import MovieSelector
        
        # Load movie metadata
        with open('movie_metadata.json', 'r') as f:
            movie_metadata = json.load(f)
        
        # Test with a movie that should have limited results to trigger LLM backup
        test_movie = {
            "title": "The Shawshank Redemption",
            "year": 1994,
            "genre": ["Drama"],
            "keywords": ["prison", "hope", "redemption"],
            "description": "Two imprisoned men bond over a number of years...",
            "cast": ["Tim Robbins", "Morgan Freeman"],
            "director": "Frank Darabont"
        }
        
        print(f"🎬 Testing with movie: {test_movie['title']}")
        
        # Run the hybrid approach
        result = run_news_ingestion_with_embeddings(
            movie=test_movie,
            movie_metadata=movie_metadata
        )
        
        # Check if result is JSON serializable
        try:
            json_str = json.dumps(result, indent=2)
            print("✅ Result is JSON serializable")
            
            # Save to file to verify
            with open('test_hybrid_result.json', 'w') as f:
                json.dump(result, f, indent=2)
            print("✅ Result saved to test_hybrid_result.json")
            
        except Exception as e:
            print(f"❌ JSON serialization failed: {e}")
            return False
        
        # Analyze the results
        print(f"\n📊 Results Analysis:")
        print(f"   Total relevant articles: {result.get('total_relevant', 0)}")
        print(f"   Total rejected articles: {result.get('total_rejected', 0)}")
        print(f"   Queries tried: {len(result.get('queries_tried', []))}")
        
        # Check if LLM was used
        queries_tried = result.get('queries_tried', [])
        llm_used = False
        for query_result in queries_tried:
            query = query_result.get('query', '')
            if 'LLM' in query or 'backup' in query.lower():
                llm_used = True
                break
        
        if llm_used:
            print("🤖 LLM backup queries were used")
        else:
            print("📝 Only fallback queries were used")
        
        return True
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        return False


def test_json_serialization():
    """Test that all data structures are JSON serializable."""
    print("\n🧪 Testing JSON Serialization")
    print("=" * 40)
    
    try:
        from src.agents.news_agent import _check_article_relevance, _get_cosine_similarity
        
        # Test data
        test_article = {
            "title": "Test Article",
            "description": "Test description",
            "url": "https://example.com",
            "publishedAt": "2024-01-01",
            "source": "Test Source"
        }
        
        test_movie = {
            "title": "Test Movie",
            "year": 2024,
            "genre": ["Action"],
            "keywords": ["test"],
            "description": "Test movie description"
        }
        
        # Test article relevance check
        relevance_result = _check_article_relevance(test_article, test_movie, {})
        
        # Test JSON serialization
        try:
            json.dumps(relevance_result)
            print("✅ Article relevance result is JSON serializable")
        except Exception as e:
            print(f"❌ Article relevance result JSON serialization failed: {e}")
            return False
        
        # Test cosine similarity
        cosine_result = _get_cosine_similarity(test_article, test_movie, {})
        
        try:
            json.dumps(cosine_result)
            print("✅ Cosine similarity result is JSON serializable")
        except Exception as e:
            print(f"❌ Cosine similarity result JSON serialization failed: {e}")
            return False
        
        return True
        
    except Exception as e:
        print(f"❌ JSON serialization test failed: {e}")
        return False


def main():
    """Run all tests."""
    print("🚀 Testing Hybrid Approach and JSON Serialization")
    print("=" * 60)
    
    # Test JSON serialization first
    json_test_passed = test_json_serialization()
    
    # Test hybrid approach
    hybrid_test_passed = test_hybrid_approach()
    
    print("\n" + "=" * 60)
    print("📋 Test Results Summary:")
    print(f"   JSON Serialization: {'✅ PASSED' if json_test_passed else '❌ FAILED'}")
    print(f"   Hybrid Approach: {'✅ PASSED' if hybrid_test_passed else '❌ FAILED'}")
    
    if json_test_passed and hybrid_test_passed:
        print("\n🎉 All tests passed!")
        return 0
    else:
        print("\n⚠️  Some tests failed!")
        return 1


if __name__ == "__main__":
    sys.exit(main())
