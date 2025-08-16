"""
News tools for the News Ingestor.
Contains core functions for fetching news and checking relevance.
"""

import os
import json
import requests
from typing import List, Dict, Any
from dotenv import load_dotenv

# LangChain imports
from langchain_groq import ChatGroq
from langchain.schema import HumanMessage

# Load environment variables
load_dotenv()

# Configuration constants
GNEWS_API_KEY = os.getenv("GNEWS_API_KEY")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
MAX_ARTICLES_PER_QUERY = 5

# Validate required environment variables
if not GNEWS_API_KEY:
    raise ValueError("GNEWS_API_KEY not found in environment variables")
if not GROQ_API_KEY:
    raise ValueError("GROQ_API_KEY not found in environment variables")


def fetch_news(query: str) -> str:
    """
    Tool 1: Fetches news articles from GNews API for a given query.
    
    GNews API searches for EXACT phrase matches in title and description.
    Query "X Y Z" only finds articles containing exactly "X Y Z" in order.
    
    Args:
        query (str): The search query/topic to find news about
        
    Returns:
        str: JSON string containing news articles with title, description, and URL
    """
    try:
        # GNews API endpoint for search
        url = "https://gnews.io/api/v4/search"
        
        # Clean and format the query for GNews API
        cleaned_query = query.strip()
        
        # Handle movie queries more intelligently
        if any(word in cleaned_query.lower() for word in ['movie', 'film', 'tv', 'series', 'show']):
            words = cleaned_query.split()
            if len(words) > 3:
                cleaned_query = " ".join(words[:3])
                print(f"🎬 Movie query detected, using focused search: '{cleaned_query}'")
        
        # Remove quotes that might cause GNews API issues
        cleaned_query = cleaned_query.replace("'", "").replace('"', "")
        
        # Validate that query is movie/show focused
        if not _is_movie_related_query(cleaned_query):
            print(f"⚠️  Warning: Query '{cleaned_query}' may not be movie/show focused")
        
        print(f"🎯 Final query for GNews API: '{cleaned_query}'")
        
        # API parameters
        params = {
            "q": '"' + cleaned_query + '"',
            "lang": "en",
            "country": "us",
            "max": MAX_ARTICLES_PER_QUERY,
            "apikey": GNEWS_API_KEY,
            "sortby": "publishedAt"
        }
        
        print(f"🔍 Fetching news for query: '{cleaned_query}'")
        
        # Make HTTP request to GNews API
        response = requests.get(url, params=params, timeout=15)
        
        # Check if response is successful
        if response.status_code != 200:
            print(f"❌ GNews API returned status code: {response.status_code}")
            print(f"Response content: {response.text}")
            
            # Handle specific error codes
            if response.status_code == 400:
                return f"Error: Bad request - Query '{cleaned_query}' may be invalid or too long"
            elif response.status_code == 401:
                return "Error: Unauthorized - Check your GNews API key"
            elif response.status_code == 429:
                return "Error: Rate limit exceeded - Try again later"
            elif response.status_code == 500:
                return "Error: GNews API server error - Try again later"
            else:
                return f"Error: GNews API returned status {response.status_code}"
        
        # Parse JSON response
        try:
            data = response.json()
        except json.JSONDecodeError as e:
            print(f"❌ Failed to parse JSON response: {e}")
            return "Error: Invalid JSON response from GNews API"
        
        # Check for API errors in the response
        if "errors" in data:
            error_msg = data.get("errors", {})
            print(f"❌ GNews API errors: {error_msg}")
            
            if "q" in error_msg:
                return f"GNews API error: Query syntax error - '{cleaned_query}' may be invalid. Try using simpler, shorter search terms."
            else:
                return f"GNews API error: {error_msg}"
        
        # Check if we have articles
        if "articles" not in data:
            print(f"❌ No articles found in response: {data}")
            return "No articles found in the response"
        
        # Check total articles count
        total_articles = data.get("totalArticles", 0)
        print(f"📊 Total articles available: {total_articles}")
        
        # Extract relevant article information
        articles = []
        for article in data.get("articles", []):
            article_info = {
                "title": article.get("title", ""),
                "description": article.get("description", ""),
                "url": article.get("url", ""),
                "publishedAt": article.get("publishedAt", ""),
                "source": article.get("source", {}).get("name", "Unknown"),
                "query": cleaned_query  # Add query for relevance checking
            }
            articles.append(article_info)
        
        print(f"✅ Found {len(articles)} articles for '{cleaned_query}'")
        
        # If no articles found, suggest alternative queries
        if len(articles) == 0:
            print(f"⚠️  No articles found for '{cleaned_query}'")
            print(f"💡 Try using shorter, simpler search terms")
            print(f"💡 GNews requires exact phrase matching")
        
        # Return as formatted string for the agent to process
        result = {
            "query": cleaned_query,
            "total_articles": len(articles),
            "total_available": total_articles,
            "articles": articles,
            "query_tips": [
                "GNews searches for EXACT phrase matches",
                "Use shorter, focused search terms",
                "Avoid special characters and long queries"
            ]
        }
        
        return json.dumps(result, indent=2)
        
    except requests.exceptions.RequestException as e:
        error_msg = f"Error fetching news: {str(e)}"
        print(f"❌ {error_msg}")
        return error_msg
    except json.JSONDecodeError as e:
        error_msg = f"Error parsing API response: {str(e)}"
        print(f"❌ {error_msg}")
        return error_msg
    except Exception as e:
        error_msg = f"Unexpected error in fetch_news: {str(e)}"
        print(f"❌ {error_msg}")
        return error_msg


def _is_movie_related_query(query: str) -> bool:
    """
    Validate that a query is movie/show focused.
    
    Args:
        query (str): The query to validate
        
    Returns:
        bool: True if query is movie-related, False otherwise
    """
    query_lower = query.lower()
    
    # Movie/show related terms
    movie_terms = [
        'movie', 'film', 'tv', 'series', 'show', 'drama', 'comedy', 'thriller',
        'action', 'romance', 'horror', 'sci-fi', 'documentary', 'animation',
        'review', 'cast', 'trailer', 'box office', 'release', 'awards',
        'director', 'actor', 'actress', 'cinema', 'theater', 'streaming',
        'netflix', 'amazon', 'hulu', 'disney', 'hbo', 'peacock'
    ]
    
    # Check if query contains movie-related terms
    for term in movie_terms:
        if term in query_lower:
            return True
    
    # Check if query contains common movie titles (case-insensitive)
    common_movies = [
        'wednesday', 'panchayat', 'drop', 'blow', 'teacher',
        'godfather', 'dark knight', 'inception', 'matrix', 'pulp fiction',
        'shawshank', 'forrest gump', 'fight club', 'goodfellas'
    ]
    
    for movie in common_movies:
        if movie in query_lower:
            return True
    
    return False


def get_movie_metadata(topic: str) -> Dict:
    """
    Get movie metadata for enhanced relevance checking.
    
    Args:
        topic (str): The movie/show topic to search for
        
    Returns:
        Dict: Movie metadata if found, empty dict otherwise
    """
    try:
        # Load movie metadata from file
        with open("movie_metadata.json", 'r', encoding='utf-8') as f:
            data = json.load(f)
            movies = data.get("movies", [])
        
        # Search for movies matching the topic
        for movie in movies:
            if topic.lower() in movie['title'].lower():
                print(f"🎬 Found movie metadata: {movie['title']} ({movie['year']})")
                return movie
        
        return {}
        
    except Exception as e:
        print(f"⚠️  Error getting movie metadata: {e}")
        return {}


def check_relevance(article_text: str) -> str:
    """
    Tool 2: Checks if a given news article is relevant to the topic using an LLM.
    Enhanced with movie metadata for better relevance matching.
    
    Args:
        article_text (str): JSON string containing article title and description
        
    Returns:
        str: "YES" if relevant, "NO" if not relevant
    """
    try:
        # Parse the article text (expected to be JSON)
        article_data = json.loads(article_text)
        
        # Extract title and description
        title = article_data.get("title", "")
        description = article_data.get("description", "")
        query = article_data.get("query", "unknown")
        
        # Get movie metadata for enhanced relevance checking
        movie_metadata = get_movie_metadata(query)
        
        # Create enhanced prompt with movie context
        if movie_metadata:
            # Enhanced prompt with movie metadata - STRICT movie relevance
            prompt = f"""
            Given the movie/show topic "{query}" with the following details:
            
            Movie: {movie_metadata.get('title', '')} ({movie_metadata.get('year', '')})
            Type: {movie_metadata.get('type', '')}
            Genre: {', '.join(movie_metadata.get('genre', []))}
            Cast: {', '.join(movie_metadata.get('cast', [])[:3])}
            Description: {movie_metadata.get('description', '')}
            Keywords: {', '.join(movie_metadata.get('keywords', []))}
            
            And this news article:
            Title: {title}
            Description: {description}
            
            Say YES ONLY if this article is DIRECTLY relevant to the movie/show topic.
            
            RELEVANT includes:
            - Movie/show reviews, ratings, critiques
            - Cast member news, interviews, announcements
            - Director updates, new projects
            - Release dates, box office performance
            - Trailers, promotional content
            - Awards, nominations, recognition
            - Production updates, filming news
            - Streaming, distribution news
            
            NOT RELEVANT includes:
            - Generic news about similar topics
            - Unrelated entertainment news
            - News about different movies/shows
            - General industry news not specific to this title
            
            Only respond with YES or NO.
            """
        else:
            # Standard prompt for non-movie topics
            prompt = f"""
            Given the topic "{query}" and this article:
            
            Title: {title}
            Description: {description}
            
            Say YES if this article is relevant to the topic, else say NO.
            Only respond with YES or NO.
            """
        
        # Use the LLM to check relevance
        llm = ChatGroq(
            model="llama3-8b-8192",
            temperature=0.1,  # Low temperature for consistent YES/NO responses
            api_key=GROQ_API_KEY
        )
        
        # Get LLM response
        response = llm.invoke([HumanMessage(content=prompt)])
        
        # Extract and clean the response
        response_text = response.content.strip().upper()
        
        # Parse YES/NO from response
        if "YES" in response_text:
            return "YES"
        elif "NO" in response_text:
            return "NO"
        else:
            # Fallback: try to infer from response
            if any(word in response_text for word in ["RELEVANT", "RELATED", "CONNECTED"]):
                return "YES"
            else:
                return "NO"
                
    except json.JSONDecodeError:
        return "NO"  # If we can't parse the article, assume not relevant
    except Exception as e:
        print(f"Error in check_relevance: {str(e)}")
        return "NO" 