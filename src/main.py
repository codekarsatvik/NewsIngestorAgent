"""
Main News Ingestor Application with Web UI.
Provides movie selection, news fetching, and relevance checking with both AI and embeddings.
"""

import os
import json
import asyncio
from datetime import datetime
from typing import List, Dict, Any
from dotenv import load_dotenv

# Web framework
from flask import Flask, render_template, request, jsonify, redirect, url_for
from flask_socketio import SocketIO, emit

# Local imports - using absolute imports
try:
    from src.agents.news_agent import run_news_ingestion_with_embeddings
    from src.utils.embedding_checker import EmbeddingRelevanceChecker, create_movie_embeddings_from_file
    from src.utils.movie_selector import MovieSelector
    IMPORTS_AVAILABLE = True
except ImportError as e:
    print(f"⚠️  Import error: {e}")
    IMPORTS_AVAILABLE = False

# Load environment variables
load_dotenv()

# Flask app configuration
app = Flask(__name__, template_folder='../templates')
app.config['SECRET_KEY'] = 'news_ingestor_secret_key_2024'
socketio = SocketIO(app, cors_allowed_origins="*")

# Global variables
movie_metadata = []
movie_embeddings = {}
results_cache = {}  # Cache for storing results
RESULTS_FILE = "news_results.json"  # File to store persistent results

def load_movie_data():
    """Load movie metadata and create embeddings."""
    global movie_metadata, movie_embeddings
    
    try:
        # Load movie metadata
        with open("movie_metadata.json", 'r', encoding='utf-8') as f:
            data = json.load(f)
            movie_metadata = data.get("movies", [])
        
        print(f"✅ Loaded {len(movie_metadata)} movies")
        
        # Create or load embeddings
        embeddings_file = "movie_embeddings.json"
        if os.path.exists(embeddings_file):
            print("📥 Loading existing embeddings...")
            checker = EmbeddingRelevanceChecker()
            movie_embeddings = checker.load_embeddings(embeddings_file)
        else:
            print("🔧 Creating new embeddings...")
            movie_embeddings = create_movie_embeddings_from_file("movie_metadata.json", embeddings_file)
        
        if movie_embeddings:
            print(f"✅ Loaded {len(movie_embeddings)} movie embeddings")
        else:
            print("⚠️  No embeddings available")
            
    except Exception as e:
        print(f"❌ Error loading movie data: {e}")
        movie_metadata = []
        movie_embeddings = {}

def load_stored_results():
    """Load previously stored results from file."""
    global results_cache
    try:
        if os.path.exists(RESULTS_FILE):
            with open(RESULTS_FILE, 'r', encoding='utf-8') as f:
                stored_results = json.load(f)
                # Convert timestamp strings back to datetime objects for cache validation
                for key, value in stored_results.items():
                    if 'timestamp' in value:
                        value['timestamp'] = datetime.fromisoformat(value['timestamp'])
                results_cache.update(stored_results)
                print(f"✅ Loaded {len(stored_results)} stored results")
        else:
            print("📝 No stored results found, starting with empty cache")
    except Exception as e:
        print(f"⚠️  Error loading stored results: {e}")

def save_results_to_file():
    """Save current results cache to file."""
    try:
        # Convert datetime objects to ISO strings for JSON serialization
        serializable_cache = {}
        for key, value in results_cache.items():
            serializable_value = value.copy()
            if 'timestamp' in serializable_value:
                serializable_value['timestamp'] = serializable_value['timestamp'].isoformat()
            serializable_cache[key] = serializable_value
        
        with open(RESULTS_FILE, 'w', encoding='utf-8') as f:
            json.dump(serializable_cache, f, indent=2, ensure_ascii=False)
        print(f"💾 Saved {len(serializable_cache)} results to {RESULTS_FILE}")
    except Exception as e:
        print(f"❌ Error saving results to file: {e}")


@app.route('/')
def index():
    """Main page with movie selection."""
    return render_template('index.html', movies=movie_metadata)


@app.route('/api/movies')
def get_movies():
    """API endpoint to get all movies."""
    return jsonify({
        'movies': movie_metadata,
        'total': len(movie_metadata),
        'categories': {
            'generic_names': [m['title'] for m in movie_metadata if m['title'] in [
                'FRIDAY', 'HUMAN', 'THINK', 'LIGHT', 'WATER', 'FIRE', 'EARTH', 'AIR', 
                'SPACE', 'TIME', 'LIFE', 'DEATH', 'LOVE', 'HOPE', 'DREAM', 'TRUTH', 
                'LIES', 'FREEDOM', 'JUSTICE', 'POWER', 'MONEY', 'FAMILY', 'FRIEND', 
                'HOME', 'WORK'
            ]],
            'indian_movies': [m['title'] for m in movie_metadata if m['title'] in [
                'PANCHAYAT', 'WATER', 'FIRE', 'EARTH'
            ]],
            'us_movies': [m['title'] for m in movie_metadata if m['title'] not in [
                'PANCHAYAT', 'WATER', 'FIRE', 'EARTH'
            ]]
        }
    })


@app.route('/api/movies/<int:movie_id>')
def get_movie(movie_id):
    """API endpoint to get a specific movie."""
    movie = next((m for m in movie_metadata if m['id'] == movie_id), None)
    if movie:
        return jsonify(movie)
    return jsonify({'error': 'Movie not found'}), 404


@app.route('/api/search')
def search_movies():
    """API endpoint to search movies."""
    query = request.args.get('q', '').strip()
    if not query:
        return jsonify({'movies': [], 'total': 0})
    
    results = []
    query_lower = query.lower()
    
    for movie in movie_metadata:
        # Search in title, genre, keywords, cast
        if (query_lower in movie['title'].lower() or
            any(query_lower in genre.lower() for genre in movie.get('genre', [])) or
            any(query_lower in keyword.lower() for keyword in movie.get('keywords', [])) or
            any(query_lower in cast.lower() for cast in movie.get('cast', []))):
            results.append(movie)
    
    return jsonify({
        'movies': results,
        'total': len(results),
        'query': query
    })


@app.route('/api/news/<int:movie_id>')
def get_movie_news(movie_id):
    """API endpoint to get news for a specific movie."""
    movie = next((m for m in movie_metadata if m['id'] == movie_id), None)
    if not movie:
        return jsonify({'error': 'Movie not found'}), 404
    
    # Check if refresh is requested
    refresh_requested = request.args.get('refresh', 'false').lower() == 'true'
    
    # Check if we have cached results
    cache_key = f"movie_{movie_id}"
    if cache_key in results_cache and not refresh_requested:
        cached_result = results_cache[cache_key]
        # Check if cache is still valid (less than 1 hour old)
        if (datetime.now() - cached_result['timestamp']).total_seconds() < 3600:
            print(f"📋 Returning cached results for movie {movie_id}")
            return jsonify(cached_result['data'])
    
    try:
        print(f"🔄 Fetching fresh news for movie {movie_id}")
        
        # Generate optimized queries
        selector = MovieSelector()
        optimized_queries = selector.get_gnews_optimized_queries(movie)
        
        # Use the first query for now (can be enhanced to try multiple queries)
        primary_query = optimized_queries[0] if optimized_queries else movie['title']
        
        # Run news ingestion
        result = run_news_ingestion_with_embeddings(primary_query, movie_embeddings, movie_metadata)

        print("Result" ,result)
        
        # Process results to extract articles
        relevant_articles = []
        rejected_articles = []
        
        if 'relevant_articles' in result:
            relevant_articles = result['relevant_articles']
        if 'rejected_articles' in result:
            rejected_articles = result['rejected_articles']
        elif 'agent_output' in result:
            # Parse the agent output to extract articles (fallback)
            relevant_articles = [{'title': 'News from Agent', 'content': result['agent_output']}]
        
        # Add embedding relevance if available
        if movie_embeddings:
            checker = EmbeddingRelevanceChecker()
            for article in relevant_articles + rejected_articles:
                if 'title' in article and ('content' in article or 'description' in article):
                    content = article.get('content', article.get('description', ''))
                    embedding_results = checker.get_top_matches(
                        article['title'], 
                        content, 
                        movie_embeddings, 
                        movie_metadata
                    )
                    article['embedding_relevance'] = embedding_results
        
        # Prepare final result
        final_result = {
            'movie': movie,
            'query_used': primary_query,
            'optimized_queries': optimized_queries,
            'relevant_articles': relevant_articles,
            'rejected_articles': rejected_articles,
            'total_relevant': len(relevant_articles),
            'total_rejected': len(rejected_articles),
            'queries_tried': result.get('queries_tried', []),
            'summary': result.get('summary', ''),
            'ai_relevance': 'Completed via Agent',
            'embedding_relevance': 'Available' if movie_embeddings else 'Not available',
            'timestamp': datetime.now().isoformat()
        }
        
        # Cache the result
        results_cache[cache_key] = {
            'data': final_result,
            'timestamp': datetime.now()
        }
        
        # Save results to file
        save_results_to_file()
        
        return jsonify(final_result)
        
    except Exception as e:
        print(f"❌ Error getting news for movie {movie_id}: {e}")
        return jsonify({
            'error': str(e),
            'movie': movie,
            'relevant_articles': [],
            'rejected_articles': []
        }), 500


@app.route('/api/news/custom', methods=['POST'])
def get_custom_news():
    """API endpoint to get news for a custom topic."""
    data = request.get_json()
    topic = data.get('topic', '').strip()
    
    if not topic:
        return jsonify({'error': 'Topic is required'}), 400
    
    try:
        # Run news ingestion for custom topic
        result = run_news_ingestion_with_embeddings(topic, movie_embeddings, movie_metadata)
        
        # Process results
        relevant_articles = []
        rejected_articles = []
        
        if 'relevant_articles' in result:
            relevant_articles = result['relevant_articles']
        if 'rejected_articles' in result:
            rejected_articles = result['rejected_articles']
        elif 'agent_output' in result:
            relevant_articles = [{'title': 'News from Agent', 'content': result['agent_output']}]
        
        # Add embedding relevance if available
        if movie_embeddings:
            checker = EmbeddingRelevanceChecker()
            for article in relevant_articles + rejected_articles:
                if 'title' in article and ('content' in article or 'description' in article):
                    content = article.get('content', article.get('description', ''))
                    embedding_results = checker.get_top_matches(
                        article['title'], 
                        content, 
                        movie_embeddings, 
                        movie_metadata
                    )
                    article['embedding_relevance'] = embedding_results
        
        return jsonify({
            'topic': topic,
            'relevant_articles': relevant_articles,
            'rejected_articles': rejected_articles,
            'total_relevant': len(relevant_articles),
            'total_rejected': len(rejected_articles),
            'queries_tried': result.get('queries_tried', []),
            'summary': result.get('summary', ''),
            'ai_relevance': 'Completed via Agent',
            'embedding_relevance': 'Available' if movie_embeddings else 'Not available',
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        print(f"❌ Error getting news for custom topic '{topic}': {e}")
        return jsonify({
            'error': str(e),
            'topic': topic,
            'articles': []
        }), 500


@app.route('/api/embeddings/status')
def get_embeddings_status():
    """API endpoint to check embeddings status."""
    return jsonify({
        'embeddings_available': len(movie_embeddings) > 0,
        'total_embeddings': len(movie_embeddings),
        'total_movies': len(movie_metadata),
        'embeddings_ready': len(movie_embeddings) == len(movie_metadata)
    })


@app.route('/api/embeddings/recreate', methods=['POST'])
def recreate_embeddings():
    """API endpoint to recreate movie embeddings."""
    try:
        global movie_embeddings
        movie_embeddings = create_movie_embeddings_from_file("movie_metadata.json")
        
        if movie_embeddings:
            return jsonify({
                'success': True,
                'message': f'Created {len(movie_embeddings)} embeddings',
                'total_embeddings': len(movie_embeddings)
            })
        else:
            return jsonify({
                'success': False,
                'message': 'Failed to create embeddings'
            }), 500
            
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error creating embeddings: {str(e)}'
        }), 500


@app.route('/movie/<int:movie_id>')
def movie_detail(movie_id):
    """Movie detail page with news."""
    movie = next((m for m in movie_metadata if m['id'] == movie_id), None)
    if not movie:
        return redirect(url_for('index'))
    
    return render_template('movie_detail.html', movie=movie)


@app.route('/search')
def search_page():
    """Search page."""
    return render_template('search.html')


@app.route('/about')
def about():
    """About page."""
    return render_template('about.html')


def main():
    """Main function to run the application."""
    if not IMPORTS_AVAILABLE:
        print("❌ Required imports not available. Please install dependencies.")
        return
    
    print("🚀 Starting News Ingestor Web Application")
    print("=" * 50)
    
    # Load movie data
    load_movie_data()
    load_stored_results()  # Load stored results on startup
    
    # Check if templates exist
    if not os.path.exists("templates"):
        print("❌ Templates directory not found!")
        print("💡 Make sure the templates directory exists with all HTML files")
        return
    
    print("✅ Templates found")
    
    # Run the Flask app
    print("🌐 Starting web server...")
    print("📱 Open your browser and go to: http://localhost:5000")
    print("🔑 Make sure you have set GNEWS_API_KEY and GROQ_API_KEY in your .env file")
    
    socketio.run(app, host='0.0.0.0', port=5000, debug=True, allow_unsafe_werkzeug=True)


if __name__ == "__main__":
    main() 