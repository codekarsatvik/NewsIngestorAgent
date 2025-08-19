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
    from src.utils.llm_provider import LLMFactory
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


def run_news_ingestion_with_embeddings(movie: Dict, movie_embeddings: Dict = None, movie_metadata: List[Dict] = None) -> Dict:
    """
    Main function that implements the exact user requirements with hybrid query generation.
    
    Args:
        movie (Dict): The movie dictionary with metadata
        movie_embeddings: Dictionary of movie embeddings for cosine similarity
        movie_metadata: List of movie metadata
        
    Returns:
        Dict: Complete results with relevant and rejected articles
    """
    try:
        print(f"🎬 Starting news ingestion for movie: '{movie['title']}'")
        print("=" * 60)

        # Generate optimized queries
        selector = MovieSelector()
        initial_queries = selector.get_gnews_optimized_queries(movie)

        relevant_articles = []
        rejected_articles = []
        queries_tried = []
        
        # Phase 1: Try initial fallback queries
        print("\n📡 PHASE 1: Trying initial fallback queries...")
        for query in initial_queries:
            if len(relevant_articles) >= MAX_RELEVANT_ARTICLES:
                print(f"✅ Found {len(relevant_articles)} relevant articles, stopping search")
                break
                
            print(f"\n🔍 Trying query: '{query}'")
            query_result = _process_single_query(query, movie, movie_embeddings)
            queries_tried.append(query_result)
            
            # Add relevant articles
            relevant_articles.extend(query_result['relevant_articles'])
            # Add rejected articles
            rejected_articles.extend(query_result['rejected_articles'])
            
            print(f"📊 Query '{query}' results: {len(query_result['relevant_articles'])} relevant, {len(query_result['rejected_articles'])} rejected")
            print(f"📊 Total relevant so far: {len(relevant_articles)}")
        
        # Phase 2: If we don't have enough relevant articles, use LLM for backup queries
        if len(relevant_articles) < MAX_RELEVANT_ARTICLES:
            print(f"\n📡 PHASE 2: Only found {len(relevant_articles)} relevant articles, using LLM for backup queries...")
            
            # Generate LLM backup queries
            backup_queries = _generate_llm_backup_queries(movie['title'], movie, len(relevant_articles),initial_queries)
            
            if backup_queries:
                print(f"🔍 LLM backup queries to try: {backup_queries}")
                
                for query in backup_queries:
                    if len(relevant_articles) >= MAX_RELEVANT_ARTICLES:
                        print(f"✅ Found {len(relevant_articles)} relevant articles, stopping search")
                        break
                        
                    print(f"\n🔍 Trying LLM backup query: '{query}'")
                    query_result = _process_single_query(query, movie, movie_embeddings)
                    queries_tried.append(query_result)
                    
                    # Add relevant articles
                    relevant_articles.extend(query_result['relevant_articles'])
                    # Add rejected articles
                    rejected_articles.extend(query_result['rejected_articles'])
                    
                    print(f"📊 LLM query '{query}' results: {len(query_result['relevant_articles'])} relevant, {len(query_result['rejected_articles'])} rejected")
                    print(f"📊 Total relevant so far: {len(relevant_articles)}")
            else:
                print("⚠️  No LLM backup queries generated")
        else:
            print(f"✅ Found {len(relevant_articles)} relevant articles in Phase 1, no need for LLM backup queries")
        
        # Limit to maximum relevant articles
        relevant_articles = relevant_articles[:MAX_RELEVANT_ARTICLES]
        
        print("=" * 60)
        print("✅ News ingestion completed!")
        print(f"📊 Total relevant articles: {len(relevant_articles)}")
        print(f"📊 Total rejected articles: {len(rejected_articles)}")
        print(f"🔍 Queries tried: {len(queries_tried)}")
        
        # Prepare final result
        final_result = {
            "topic": movie['title'],
            "movie_info": movie,
            "relevant_articles": relevant_articles,
            "rejected_articles": rejected_articles,
            "queries_tried": queries_tried,
            "total_relevant": len(relevant_articles),
            "total_rejected": len(rejected_articles),
            "summary": _generate_summary(relevant_articles, rejected_articles, movie['title']),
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
    Get movie metadata for the given topic using exact name matching.
    
    Args:
        topic (str): The movie topic
        movie_metadata: List of all movie metadata
        
    Returns:
        Dict: Movie metadata if found, empty dict otherwise
    """
    if not movie_metadata:
        return {}
    
    # Normalize the topic for comparison
    topic_normalized = topic.lower().strip()
    
    # Try to find exact match first (case-insensitive)
    for movie in movie_metadata:
        movie_title_normalized = movie['title'].lower().strip()
        
        # Exact match
        if topic_normalized == movie_title_normalized:
            print(f"🎬 Found exact match: {movie['title']} ({movie['year']})")
            return movie
        
        # Handle cases where topic might be missing "The" or have different formatting
        # Remove "The" from both for comparison
        topic_without_the = topic_normalized.replace("the ", "").strip()
        movie_without_the = movie_title_normalized.replace("the ", "").strip()
        
        if topic_without_the == movie_without_the:
            print(f"🎬 Found exact match (ignoring 'The'): {movie['title']} ({movie['year']})")
            return movie
    
    # Try partial match only if no exact match found
    # This is more restrictive - only match if the topic is a significant part of the title
    for movie in movie_metadata:
        movie_title_normalized = movie['title'].lower().strip()
        
        # Check if topic is a significant part of the title (at least 3 characters)
        if len(topic_normalized) >= 3 and topic_normalized in movie_title_normalized:
            # Additional check: ensure it's not just matching common words like "The"
            if len(topic_normalized) > 3 or topic_normalized not in ["the", "and", "or", "for", "with"]:
                print(f"🎬 Found partial match: {movie['title']} ({movie['year']})")
                return movie
    
    print(f"⚠️  No movie metadata found for '{topic}'")
    return {}


def _generate_search_queries(topic: str, movie_info: Dict) -> List[str]:
    """
    Generate search queries using a hybrid approach:
    1. First use fallback queries (3 optimized queries)
    2. If not enough relevant articles found, use LLM for 2 additional queries
    
    Args:
        topic (str): The original topic
        movie_info (Dict): Movie metadata if available
        
    Returns:
        List[str]: List of search queries to try in order
    """
    # Start with fallback queries (3 optimized queries)
    print(f"🔍 Using fallback query generation for: '{topic}'")
    fallback_queries = _generate_fallback_queries(topic, movie_info)
    
    # Limit to 3 queries for initial search
    initial_queries = fallback_queries[:3]
    print(f"✅ Generated {len(initial_queries)} fallback queries: {initial_queries}")
    
    return initial_queries


def _generate_llm_backup_queries(topic: str, movie_info: Dict, current_relevant_count: int, used_search_queries: List[str]) -> List[str]:
    """
    Generate additional search queries using LLM when fallback queries don't yield enough results.
    
    Args:
        topic (str): The original topic
        movie_info (Dict): Movie metadata if available
        current_relevant_count (int): Number of relevant articles found so far
        
    Returns:
        List[str]: List of additional search queries from LLM
    """
    try:
        # Check if we need more articles (target is 5)
        target_articles = 5
        needed_articles = target_articles - current_relevant_count
        
        if needed_articles <= 0:
            print(f"✅ Already have {current_relevant_count} relevant articles, no need for LLM queries")
            return []
        
        print(f"🤖 Need {needed_articles} more relevant articles, using LLM to generate backup queries")
        
        # Try to use LLM provider for query generation
        llm_provider = LLMFactory.create_provider()
        
        if llm_provider.is_available():
            print(f"🤖 Using LLM to generate 2 backup search queries for: '{topic}'")
            llm_queries = llm_provider.generate_search_queries(topic, movie_info, used_search_queries)
            
            # Filter out error messages and ensure we have valid queries
            valid_queries = []
            for query in llm_queries:
                if not query.startswith("Error") and not query.startswith("API") and query.strip():
                    valid_queries.append(query.strip())
            
            if valid_queries:
                # Limit to 2 best queries from LLM
                backup_queries = valid_queries[:2]
                print(f"✅ LLM generated {len(backup_queries)} backup queries: {backup_queries}")
                return backup_queries
            else:
                print(f"⚠️  LLM generated invalid queries, falling back to manual generation")
        
        # Fallback to manual query generation if LLM is not available or fails
        print(f"⚠️  LLM not available or failed, using manual backup query generation")
        return _generate_manual_backup_queries(topic, movie_info)
        
    except Exception as e:
        print(f"⚠️  Error using LLM for backup query generation: {e}")
        # Fallback to manual query generation
        return _generate_manual_backup_queries(topic, movie_info)


def _generate_manual_backup_queries(topic: str, movie_info: Dict) -> List[str]:
    """
    Generate manual backup queries when LLM is not available.
    
    Args:
        topic (str): The original topic
        movie_info (Dict): Movie metadata if available
        
    Returns:
        List[str]: List of manual backup queries
    """
    backup_queries = []
    
    # Add movie title with different variations
    if movie_info and movie_info.get('title'):
        exact_title = movie_info['title']
        backup_queries.append(exact_title)
        
        # Add year for recent movies
        if movie_info.get('year', 0) >= 2020:
            backup_queries.append(f"{exact_title} {movie_info['year']}")
    
    # Add cast-based queries
    if movie_info and movie_info.get('cast'):
        main_cast = movie_info['cast'][:2]  # Top 2 cast members
        for actor in main_cast:
            backup_queries.append(actor)
    
    # Add director-based query
    if movie_info and movie_info.get('director') and movie_info['director'] != 'Unknown':
        backup_queries.append(movie_info['director'])
    
    # Limit to 2 queries
    return backup_queries[:2]


def _generate_fallback_queries(topic: str, movie_info: Dict) -> List[str]:
    """
    Generate fallback search queries using manual string manipulation.
    This is used when LLM is not available.
    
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
    return unique_queries[:3]  # Limit to 8 queries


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

        if cosine_similarity:
            is_relevant = is_relevant or cosine_similarity.get('similarity_score',0) > 50
        # Prepare result
        result = {
            "title": article.get("title", ""),
            "description": article.get("description", ""),
            "url": article.get("url", ""),
            "publishedAt": article.get("publishedAt", ""),
            "source": article.get("source", ""),
            "query_used": article.get("query", ""),
            "is_relevant": bool(is_relevant),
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
        if similarity_score < 40:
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
    Generate a summary of the results using the configured LLM provider.
    
    Args:
        relevant_articles (List[Dict]): List of relevant articles
        rejected_articles (List[Dict]): List of rejected articles
        topic (str): The movie topic
        
    Returns:
        str: Summary of results
    """
    try:
        # Try to use LLM provider for enhanced summary
        llm_provider = LLMFactory.create_provider()
        
        if llm_provider.is_available():
            # Use LLM to generate enhanced summary
            all_articles = relevant_articles + rejected_articles
            if all_articles:
                enhanced_summary = llm_provider.generate_summary(all_articles, topic)
                if enhanced_summary and not enhanced_summary.startswith("Error"):
                    return enhanced_summary
        
        # Fallback to basic summary if LLM is not available or fails
        return _generate_basic_summary(relevant_articles, rejected_articles, topic)
        
    except Exception as e:
        print(f"⚠️  Error generating enhanced summary: {e}")
        # Fallback to basic summary
        return _generate_basic_summary(relevant_articles, rejected_articles, topic)


def _generate_basic_summary(relevant_articles: List[Dict], rejected_articles: List[Dict], topic: str) -> str:
    """
    Generate a basic summary of the results (fallback method).
    
    Args:
        relevant_articles (List[Dict]): List of relevant articles
        rejected_articles (List[Dict]): List of rejected articles
        topic (str): The movie topic
        
    Returns:
        str: Basic summary of results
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
    pass


if __name__ == "__main__":
    # Run the main function when script is executed directly
    main() 