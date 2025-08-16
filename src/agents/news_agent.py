"""
Enhanced News Agent with AI and Embedding-based relevance checking.
Follows exact user requirements:
1. Fetch 5 articles for selected movie
2. Check relevance with AI and cosine similarity
3. If 5 relevant articles found, stop
4. Else try better search query and repeat
5. Return final article list with rejected articles
"""

import os
import json
import requests
from typing import List, Dict, Any
from dotenv import load_dotenv

# Local imports
try:
    from src.tools.news_tools import fetch_news, check_relevance
    from src.utils.embedding_checker import EmbeddingRelevanceChecker
    from src.utils.movie_selector import MovieSelector
    IMPORTS_AVAILABLE = True
except ImportError:
    IMPORTS_AVAILABLE = False
    print("⚠️  Some imports not available")

# Load environment variables
load_dotenv()

# Configuration constants
GNEWS_API_KEY = os.getenv("GNEWS_API_KEY")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
MAX_RELEVANT_ARTICLES = 5
MAX_ARTICLES_PER_QUERY = 5

# Validate required environment variables
if not GNEWS_API_KEY:
    raise ValueError("GNEWS_API_KEY not found in environment variables")
if not GROQ_API_KEY:
    raise ValueError("GROQ_API_KEY not found in environment variables")


def run_news_ingestion_with_embeddings(topic: str, movie_embeddings: Dict = None, movie_metadata: List[Dict] = None) -> Dict:
    """
    Main function that implements the exact user requirements.
    
    Args:
        topic (str): The movie topic to search for
        movie_embeddings: Dictionary of movie embeddings for cosine similarity
        movie_metadata: List of movie metadata
        
    Returns:
        Dict: Complete results with relevant and rejected articles
    """
    try:
        print(f"🎬 Starting news ingestion for movie: '{topic}'")
        print("=" * 60)
        
        # Get movie metadata for the topic
        movie_info = _get_movie_metadata(topic, movie_metadata)
        
        # Generate search queries to try
        search_queries = _generate_search_queries(topic, movie_info)
        print(f"🔍 Search queries to try: {search_queries}")
        
        relevant_articles = []
        rejected_articles = []
        queries_tried = []
        
        # Try each query until we get 5 relevant articles or run out of queries
        for query in search_queries:
            if len(relevant_articles) >= MAX_RELEVANT_ARTICLES:
                print(f"✅ Found {len(relevant_articles)} relevant articles, stopping search")
                break
                
            print(f"\n🔍 Trying query: '{query}'")
            query_result = _process_single_query(query, movie_info, movie_embeddings)
            queries_tried.append(query_result)
            
            # Add relevant articles
            relevant_articles.extend(query_result['relevant_articles'])
            # Add rejected articles
            rejected_articles.extend(query_result['rejected_articles'])
            
            print(f"📊 Query '{query}' results: {len(query_result['relevant_articles'])} relevant, {len(query_result['rejected_articles'])} rejected")
            
            # Stop if we have enough relevant articles
            if len(relevant_articles) >= MAX_RELEVANT_ARTICLES:
                print(f"✅ Found {len(relevant_articles)} relevant articles, stopping search")
                break
        
        # Limit to maximum relevant articles
        relevant_articles = relevant_articles[:MAX_RELEVANT_ARTICLES]
        
        print("=" * 60)
        print("✅ News ingestion completed!")
        print(f"📊 Total relevant articles: {len(relevant_articles)}")
        print(f"📊 Total rejected articles: {len(rejected_articles)}")
        print(f"🔍 Queries tried: {len(queries_tried)}")
        
        # Prepare final result
        final_result = {
            "topic": topic,
            "movie_info": movie_info,
            "relevant_articles": relevant_articles,
            "rejected_articles": rejected_articles,
            "queries_tried": queries_tried,
            "total_relevant": len(relevant_articles),
            "total_rejected": len(rejected_articles),
            "summary": _generate_summary(relevant_articles, rejected_articles, topic),
            "ai_relevance": "Completed",
            "embedding_relevance": "Available" if movie_embeddings else "Not available"
        }
        
        return final_result
        
    except Exception as e:
        error_msg = f"Error running news ingestion: {str(e)}"
        print(f"❌ {error_msg}")
        return {"error": error_msg}


def _get_movie_metadata(topic: str, movie_metadata: List[Dict]) -> Dict:
    """
    Get movie metadata for the given topic.
    
    Args:
        topic (str): The movie topic
        movie_metadata: List of all movie metadata
        
    Returns:
        Dict: Movie metadata if found, empty dict otherwise
    """
    if not movie_metadata:
        return {}
    
    # Try to find exact match first
    for movie in movie_metadata:
        if topic.lower() in movie['title'].lower():
            print(f"🎬 Found movie: {movie['title']} ({movie['year']})")
            return movie
    
    # Try partial matches
    topic_words = topic.lower().split()
    for movie in movie_metadata:
        movie_title_words = movie['title'].lower().split()
        if any(word in movie_title_words for word in topic_words):
            print(f"🎬 Found partial match: {movie['title']} ({movie['year']})")
            return movie
    
    print(f"⚠️  No movie metadata found for '{topic}'")
    return {}


def _generate_search_queries(topic: str, movie_info: Dict) -> List[str]:
    """
    Generate search queries to try, starting with the most specific.
    
    Args:
        topic (str): The original topic
        movie_info (Dict): Movie metadata if available
        
    Returns:
        List[str]: List of search queries to try in order
    """
    queries = []
    
    # Start with the original topic
    queries.append(topic)
    
    # If we have movie info, use the exact title
    if movie_info and movie_info.get('title'):
        exact_title = movie_info['title']
        if exact_title != topic:
            queries.append(exact_title)
    
    # Generate fallback queries
    words = topic.split()
    
    # Remove common words and try shorter versions
    filtered_words = [w for w in words if w.lower() not in ['movie', 'film', 'show', 'series', 'tv']]
    if filtered_words and len(filtered_words) < len(words):
        queries.append(" ".join(filtered_words))
    
    # Try first 2-3 words
    if len(words) > 2:
        queries.append(" ".join(words[:3]))
    if len(words) > 1:
        queries.append(" ".join(words[:2]))
    
    # Try just the first word if it's substantial
    if len(words) > 0 and len(words[0]) > 2:
        queries.append(words[0])
    
    # Remove duplicates while preserving order
    unique_queries = list(dict.fromkeys(queries))
    return unique_queries[:8]  # Limit to 8 queries


def _process_single_query(query: str, movie_info: Dict, movie_embeddings: Dict) -> Dict:
    """
    Process a single search query: fetch articles and check relevance.
    
    Args:
        query (str): The search query
        movie_info (Dict): Movie metadata
        movie_embeddings (Dict): Movie embeddings for cosine similarity
        
    Returns:
        Dict: Results for this query
    """
    try:
        print(f"  📡 Fetching news for: '{query}'")
        
        # Fetch news articles
        news_result = fetch_news(query)
        
        # Parse the result
        try:
            news_data = json.loads(news_result)
        except json.JSONDecodeError:
            if "Error:" in news_result or "No articles" in news_result:
                return {
                    "query": query,
                    "relevant_articles": [],
                    "rejected_articles": [],
                    "total_found": 0,
                    "error": news_result
                }
            else:
                return {
                    "query": query,
                    "relevant_articles": [],
                    "rejected_articles": [],
                    "total_found": 0,
                    "error": "Failed to parse news result"
                }
        
        # Check if we have articles
        if not news_data.get("articles"):
            return {
                "query": query,
                "relevant_articles": [],
                "rejected_articles": [],
                "total_found": 0,
                "error": "No articles found"
            }
        
        articles = news_data["articles"]
        print(f"  📰 Found {len(articles)} articles")
        
        # Process each article for relevance
        relevant_articles = []
        rejected_articles = []
        
        for article in articles:
            article_result = _check_article_relevance(article, movie_info, movie_embeddings)
            
            if article_result['is_relevant']:
                relevant_articles.append(article_result)
            else:
                rejected_articles.append(article_result)
        
        return {
            "query": query,
            "relevant_articles": relevant_articles,
            "rejected_articles": rejected_articles,
            "total_found": len(articles),
            "relevant_count": len(relevant_articles),
            "rejected_count": len(rejected_articles)
        }
        
    except Exception as e:
        print(f"  ❌ Error processing query '{query}': {e}")
        return {
            "query": query,
            "relevant_articles": [],
            "rejected_articles": [],
            "total_found": 0,
            "error": str(e)
        }


def _check_article_relevance(article: Dict, movie_info: Dict, movie_embeddings: Dict) -> Dict:
    """
    Check if an article is relevant to the movie using AI and cosine similarity.
    
    Args:
        article (Dict): Article data
        movie_info (Dict): Movie metadata
        movie_embeddings (Dict): Movie embeddings
        
    Returns:
        Dict: Article with relevance information
    """
    try:
        # Get AI relevance check
        ai_relevance = check_relevance(json.dumps(article))
        is_relevant = ai_relevance == "YES"
        
        # Get cosine similarity if embeddings available
        cosine_similarity = None
        if movie_embeddings and movie_info:
            cosine_similarity = _get_cosine_similarity(article, movie_info, movie_embeddings)
        
        # Prepare result
        result = {
            "title": article.get("title", ""),
            "description": article.get("description", ""),
            "url": article.get("url", ""),
            "publishedAt": article.get("publishedAt", ""),
            "source": article.get("source", ""),
            "query_used": article.get("query", ""),
            "is_relevant": is_relevant,
            "ai_relevance": ai_relevance,
            "cosine_similarity": cosine_similarity,
            "rejection_reason": None
        }
        
        # Add rejection reason if article was rejected
        if not is_relevant:
            result["rejection_reason"] = _get_rejection_reason(article, movie_info, cosine_similarity)
        
        return result
        
    except Exception as e:
        print(f"    ⚠️  Error checking relevance: {e}")
        return {
            "title": article.get("title", ""),
            "description": article.get("description", ""),
            "url": article.get("url", ""),
            "publishedAt": article.get("publishedAt", ""),
            "source": article.get("source", ""),
            "query_used": article.get("query", ""),
            "is_relevant": False,
            "ai_relevance": "ERROR",
            "cosine_similarity": None,
            "rejection_reason": f"Error during relevance check: {str(e)}"
        }


def _get_cosine_similarity(article: Dict, movie_info: Dict, movie_embeddings: Dict) -> Dict:
    """
    Calculate cosine similarity between article and movie.
    
    Args:
        article (Dict): Article data
        movie_info (Dict): Movie metadata
        movie_embeddings (Dict): Movie embeddings
        
    Returns:
        Dict: Cosine similarity results
    """
    try:
        if not IMPORTS_AVAILABLE:
            return {"error": "Embedding checker not available"}
        
        # Get movie title and description
        movie_title = movie_info.get('title', '')
        movie_description = movie_info.get('description', '')
        
        # Get article text
        article_text = f"{article.get('title', '')} {article.get('description', '')}"
        
        # Use embedding checker
        checker = EmbeddingRelevanceChecker()
        top_matches = checker.get_top_matches(
            article_text, 
            "", 
            movie_embeddings, 
            [movie_info], 
            top_k=1
        )
        
        if top_matches:
            match = top_matches[0]
            return {
                "similarity_score": match.get('relevance_percentage', 0),
                "movie_title": match.get('movie_title', movie_title),
                "movie_type": match.get('movie_type', ''),
                "movie_year": match.get('movie_year', '')
            }
        else:
            return {"similarity_score": 0, "movie_title": movie_title}
            
    except Exception as e:
        print(f"    ⚠️  Error calculating cosine similarity: {e}")
        return {"error": str(e)}


def _get_rejection_reason(article: Dict, movie_info: Dict, cosine_similarity: Dict) -> str:
    """
    Generate a human-readable rejection reason.
    
    Args:
        article (Dict): Article data
        movie_info (Dict): Movie metadata
        cosine_similarity (Dict): Cosine similarity results
        
    Returns:
        str: Rejection reason
    """
    reasons = []
    
    # Check AI relevance
    if article.get('ai_relevance') == 'NO':
        reasons.append("AI determined article is not relevant")
    
    # Check cosine similarity
    if cosine_similarity and not cosine_similarity.get('error'):
        similarity_score = cosine_similarity.get('similarity_score', 0)
        if similarity_score < 30:
            reasons.append(f"Low semantic similarity ({similarity_score}%)")
        elif similarity_score < 60:
            reasons.append(f"Moderate semantic similarity ({similarity_score}%)")
    
    # Check if article mentions movie title
    article_text = f"{article.get('title', '')} {article.get('description', '')}".lower()
    movie_title = movie_info.get('title', '').lower()
    
    if movie_title and movie_title not in article_text:
        reasons.append("Article does not mention movie title")
    
    # If no specific reasons, give generic one
    if not reasons:
        reasons.append("Article content not sufficiently related to movie")
    
    return "; ".join(reasons)


def _generate_summary(relevant_articles: List[Dict], rejected_articles: List[Dict], topic: str) -> str:
    """
    Generate a summary of the results.
    
    Args:
        relevant_articles (List[Dict]): List of relevant articles
        rejected_articles (List[Dict]): List of rejected articles
        topic (str): The movie topic
        
    Returns:
        str: Summary of results
    """
    summary = f"News Search Results for '{topic}'\n\n"
    
    summary += f"📰 Total Articles Found: {len(relevant_articles) + len(rejected_articles)}\n"
    summary += f"✅ Relevant Articles: {len(relevant_articles)}\n"
    summary += f"❌ Rejected Articles: {len(rejected_articles)}\n\n"
    
    if relevant_articles:
        summary += "✅ RELEVANT ARTICLES:\n"
        for i, article in enumerate(relevant_articles, 1):
            summary += f"  {i}. {article['title']}\n"
            summary += f"     Source: {article['source']} | Published: {article['publishedAt']}\n"
            if article.get('cosine_similarity') and not article['cosine_similarity'].get('error'):
                sim_score = article['cosine_similarity']['similarity_score']
                summary += f"     Semantic Similarity: {sim_score}%\n"
            summary += "\n"
    
    if rejected_articles:
        summary += "❌ REJECTED ARTICLES:\n"
        for i, article in enumerate(rejected_articles, 1):
            summary += f"  {i}. {article['title']}\n"
            summary += f"     Source: {article['source']} | Published: {article['publishedAt']}\n"
            summary += f"     Reason: {article['rejection_reason']}\n"
            if article.get('cosine_similarity') and not article['cosine_similarity'].get('error'):
                sim_score = article['cosine_similarity']['similarity_score']
                summary += f"     Semantic Similarity: {sim_score}%\n"
            summary += "\n"
    
    return summary


def main():
    """
    Main function to demonstrate the news ingestion agent.
    """
    print("🚀 Enhanced News Ingestor - AI + Embedding Relevance")
    print("=" * 60)
    
    # Check if movie selector is available
    if IMPORTS_AVAILABLE:
        print("🎬 Movie selector available! You can:")
        print("   1. Use predefined movie selection")
        print("   2. Enter custom movie/show name")
        print("   3. Use default test topic")
        
        choice = input("\nChoose option (1-3) or press Enter for default: ").strip()
        
        if choice == "1":
            # Use movie selector
            try:
                selector = MovieSelector()
                selected_movie = selector.select_movie()
                
                if selected_movie:
                    # Generate GNews-optimized queries
                    optimized_queries = selector.get_gnews_optimized_queries(selected_movie)
                    print(f"\n🎯 GNews-optimized queries generated:")
                    for i, query in enumerate(optimized_queries, 1):
                        print(f"   {i}. {query}")
                    
                    # Use the first (most focused) query
                    test_topic = optimized_queries[0]
                    print(f"\n🎯 Using primary query: {test_topic}")
                    print(f"💡 GNews requires exact phrase matching - this query is optimized for better results")
                else:
                    test_topic = "Fight Club"
                    print(f"\n📰 Using default topic: {test_topic}")
            except Exception as e:
                print(f"⚠️  Error with movie selector: {e}")
                test_topic = "Fight Club"
                print(f"📰 Using default topic: {test_topic}")
        
        elif choice == "2":
            # Custom movie input
            custom_movie = input("Enter movie/show name: ").strip()
            if custom_movie:
                test_topic = custom_movie
                print(f"\n🎯 Using custom topic: {test_topic}")
            else:
                test_topic = "Fight Club"
                print(f"\n📰 Using default topic: {test_topic}")
        
        else:
            # Default topic
            test_topic = "Fight Club"
            print(f"\n📰 Using default topic: {test_topic}")
    else:
        # Movie selector not available, use default
        test_topic = "Fight Club"
        print(f"📰 Using default topic: {test_topic}")
    
    print()
    
    # Run the news ingestion
    result = run_news_ingestion_with_embeddings(test_topic)
    
    print("\n📋 Final Result:")
    print("-" * 40)
    print(result)


if __name__ == "__main__":
    # Run the main function when script is executed directly
    main() 