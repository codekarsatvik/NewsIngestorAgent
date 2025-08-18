"""
Enhanced Movie Selector for News Ingestor.
Provides interactive movie selection and GNews-optimized query generation.
"""

import json
import os
from typing import List, Dict, Optional, Tuple

class MovieSelector:
    """Interactive movie selector with enhanced query generation."""
    
    def __init__(self, metadata_file: str = "movie_metadata.json"):
        """
        Initialize the movie selector.
        
        Args:
            metadata_file: Path to movie metadata JSON file
        """
        self.metadata_file = metadata_file
        self.movies = self.load_movie_metadata()
        
    def load_movie_metadata(self) -> List[Dict]:
        """
        Load movie metadata from JSON file.
        
        Returns:
            List of movie dictionaries
        """
        try:
            with open(self.metadata_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                movies = data.get("movies", [])
                print(f"✅ Loaded {len(movies)} movies from {self.metadata_file}")
                return movies
        except FileNotFoundError:
            print(f"❌ Movie metadata file not found: {self.metadata_file}")
            return []
        except json.JSONDecodeError as e:
            print(f"❌ Error parsing movie metadata: {e}")
            return []
        except Exception as e:
            print(f"❌ Error loading movie metadata: {e}")
            return []
    
    def display_movie_list(self, movies: List[Dict] = None, page: int = 1, per_page: int = 10):
        """
        Display a paginated list of movies.
        
        Args:
            movies: List of movies to display (defaults to all movies)
            page: Page number (1-based)
            per_page: Number of movies per page
        """
        if movies is None:
            movies = self.movies
        
        if not movies:
            print("❌ No movies available to display.")
            return
        
        total_pages = (len(movies) - 1) // per_page + 1
        start_idx = (page - 1) * per_page
        end_idx = min(start_idx + per_page, len(movies))
        
        print(f"\n🎬 Movie Database - Page {page} of {total_pages}")
        print("=" * 80)
        print(f"{'ID':<4} {'Title':<25} {'Year':<6} {'Type':<12} {'Genre':<20}")
        print("-" * 80)
        
        for i in range(start_idx, end_idx):
            movie = movies[i]
            genre_str = ", ".join(movie.get('genre', [])[:2])
            if len(movie.get('genre', [])) > 2:
                genre_str += "..."
            
            print(f"{movie['id']:<4} {movie['title']:<25} {movie['year']:<6} {movie['type']:<12} {genre_str:<20}")
        
        print("-" * 80)
        print(f"Showing movies {start_idx + 1}-{end_idx} of {len(movies)}")
        
        if total_pages > 1:
            print(f"Use 'page {page + 1}' for next page, 'page {page - 1}' for previous page")
    
    def get_movie_by_id(self, movie_id: int) -> Optional[Dict]:
        """
        Get movie by ID.
        
        Args:
            movie_id: Movie ID to search for
            
        Returns:
            Movie dictionary if found, None otherwise
        """
        for movie in self.movies:
            if movie['id'] == movie_id:
                return movie
        return None
    
    def search_movies(self, query: str) -> List[Dict]:
        """
        Search movies by title, genre, or keywords using exact matching for titles.
        
        Args:
            query: Search query string
            
        Returns:
            List of matching movies
        """
        query_lower = query.lower().strip()
        results = []
        
        for movie in self.movies:
            # Exact title match (case-insensitive)
            movie_title_normalized = movie['title'].lower().strip()
            
            # Exact match
            if query_lower == movie_title_normalized:
                results.append(movie)
                continue
            
            # Handle cases where query might be missing "The" or have different formatting
            query_without_the = query_lower.replace("the ", "").strip()
            movie_without_the = movie_title_normalized.replace("the ", "").strip()
            
            if query_without_the == movie_without_the:
                results.append(movie)
                continue
            
            # Partial title match (more restrictive)
            if len(query_lower) >= 3 and query_lower in movie_title_normalized:
                # Additional check: ensure it's not just matching common words like "The"
                if len(query_lower) > 3 or query_lower not in ["the", "and", "or", "for", "with"]:
                    results.append(movie)
                    continue
            
            # Search in genre
            for genre in movie.get('genre', []):
                if query_lower in genre.lower():
                    results.append(movie)
                    break
            
            # Search in keywords
            for keyword in movie.get('keywords', []):
                if query_lower in keyword.lower():
                    results.append(movie)
                    break
            
            # Search in cast
            for cast_member in movie.get('cast', []):
                if query_lower in cast_member.lower():
                    results.append(movie)
                    break
        
        return results
    
    def display_movie_details(self, movie: Dict):
        """
        Display detailed information about a movie.
        
        Args:
            movie: Movie dictionary to display
        """
        print(f"\n🎬 {movie['title']} ({movie['year']})")
        print("=" * 60)
        print(f"Type: {movie['type']}")
        print(f"Genre: {', '.join(movie.get('genre', []))}")
        print(f"Director: {movie.get('director', 'Unknown')}")
        print(f"Cast: {', '.join(movie.get('cast', [])[:5])}")
        if len(movie.get('cast', [])) > 5:
            print(f"      ... and {len(movie.get('cast', [])) - 5} more")
        print(f"IMDB Rating: {movie.get('imdb_rating', 'N/A')}")
        print(f"Keywords: {', '.join(movie.get('keywords', []))}")
        print(f"\nDescription: {movie.get('description', 'No description available.')}")
        print("=" * 60)
    
    def select_movie(self) -> Optional[Dict]:
        """
        Interactive movie selection.
        
        Returns:
            Selected movie dictionary or None if cancelled
        """
        while True:
            print("\n🎬 Movie Selection Options:")
            print("1. View all movies")
            print("2. Search movies")
            print("3. Enter movie ID")
            print("4. Cancel")
            
            choice = input("\nChoose option (1-4): ").strip()
            
            if choice == "1":
                # View all movies with pagination
                page = 1
                while True:
                    self.display_movie_list(page=page)
                    
                    page_input = input("\nEnter page number, 'next', 'prev', or 'back': ").strip().lower()
                    
                    if page_input == 'back':
                        break
                    elif page_input == 'next':
                        page = min(page + 1, (len(self.movies) - 1) // 10 + 1)
                    elif page_input == 'prev':
                        page = max(page - 1, 1)
                    elif page_input.isdigit():
                        page = int(page_input)
                        if page < 1 or page > (len(self.movies) - 1) // 10 + 1:
                            print("❌ Invalid page number.")
                            page = 1
                    else:
                        print("❌ Invalid input. Use 'next', 'prev', 'back', or page number.")
                
                # After viewing, ask for selection
                movie_id_input = input("\nEnter movie ID to select (or press Enter to go back): ").strip()
                if movie_id_input.isdigit():
                    movie_id = int(movie_id_input)
                    movie = self.get_movie_by_id(movie_id)
                    if movie:
                        self.display_movie_details(movie)
                        confirm = input("\nSelect this movie? (y/n): ").strip().lower()
                        if confirm in ['y', 'yes']:
                            return movie
                    else:
                        print(f"❌ Movie with ID {movie_id} not found.")
            
            elif choice == "2":
                # Search movies
                query = input("Enter search query: ").strip()
                if query:
                    results = self.search_movies(query)
                    if results:
                        print(f"\n🔍 Found {len(results)} matching movies:")
                        for i, movie in enumerate(results, 1):
                            print(f"{i}. {movie['title']} ({movie['year']}) - {movie['type']}")
                        
                        if len(results) == 1:
                            movie = results[0]
                            self.display_movie_details(movie)
                            confirm = input("\nSelect this movie? (y/n): ").strip().lower()
                            if confirm in ['y', 'yes']:
                                return movie
                        else:
                            selection = input(f"\nSelect movie (1-{len(results)}) or press Enter to go back: ").strip()
                            if selection.isdigit():
                                idx = int(selection) - 1
                                if 0 <= idx < len(results):
                                    movie = results[idx]
                                    self.display_movie_details(movie)
                                    confirm = input("\nSelect this movie? (y/n): ").strip().lower()
                                    if confirm in ['y', 'yes']:
                                        return movie
                    else:
                        print(f"❌ No movies found matching '{query}'")
                else:
                    print("❌ Please enter a search query.")
            
            elif choice == "3":
                # Enter movie ID directly
                movie_id_input = input("Enter movie ID: ").strip()
                if movie_id_input.isdigit():
                    movie_id = int(movie_id_input)
                    movie = self.get_movie_by_id(movie_id)
                    if movie:
                        self.display_movie_details(movie)
                        confirm = input("\nSelect this movie? (y/n): ").strip().lower()
                        if confirm in ['y', 'yes']:
                            return movie
                    else:
                        print(f"❌ Movie with ID {movie_id} not found.")
                else:
                    print("❌ Please enter a valid movie ID.")
            
            elif choice == "4":
                # Cancel
                print("❌ Movie selection cancelled.")
                return None
            
            else:
                print("❌ Invalid choice. Please enter 1-4.")
    
    def get_enhanced_query(self, movie: Dict) -> str:
        """
        Generate an enhanced query for a movie.
        
        Args:
            movie: Movie dictionary
            
        Returns:
            Enhanced query string
        """
        title = movie['title']
        year = movie['year']
        movie_type = movie['type']
        
        # Create focused movie query
        if movie_type == "TV Series":
            query = f"{title} TV Series"
        else:
            query = f"{title} Movie"
        
        # Add year if it's recent
        if year >= 2020:
            query += f" {year}"
        
        return query
    
    def get_gnews_optimized_queries(self, movie: Dict) -> List[str]:
        """
        Generate multiple GNews-optimized queries for a movie.
        These queries are designed to work well with GNews API's exact phrase matching.
        
        Args:
            movie: Movie dictionary
            
        Returns:
            List of optimized query strings
        """
        title = movie['title']
        year = movie['year']
        movie_type = movie.get('type', 'Movie')  # Default to 'Movie' if not specified
        
        # Base queries that work well with GNews API
        base_queries = [
            f"{title}",
            f"{title} {movie_type}",  # e.g., "PANCHAYAT TV Series"
            f"{title} Review",         # e.g., "PANCHAYAT Review"
            f"{title} Cast",           # e.g., "PANCHAYAT Cast"
            f"{title} Box Office",     # e.g., "PANCHAYAT Box Office"
            f"{title} Trailer",        # e.g., "PANCHAYAT Trailer"
            f"{title} Release",        # e.g., "PANCHAYAT Release"
            f"{title} Awards",         # e.g., "PANCHAYAT Awards"
        ]

        # Filter queries to ensure they're short and clean (GNews works better with shorter queries)
        optimized_queries = []
        for query in base_queries:
            # Remove any quotes and ensure query is clean
            clean_query = query.replace("'", "").replace('"', "")
            
            # Only include queries with 4 words or less (GNews works better with shorter queries)
            if len(clean_query.split()) <= 4:
                optimized_queries.append(clean_query)
        
        # Ensure we have at least 3 queries
        if len(optimized_queries) < 3:
            # Add some fallback queries
            fallback_queries = [
                f"{title}",
                f"{title} News",
                f"{title} Latest",
                f"{title} Update"
            ]
            for query in fallback_queries:
                if query not in optimized_queries:
                    optimized_queries.append(query)
        
        return optimized_queries[:5]  # Return top 5 queries
    
    def get_relevance_context(self, movie: Dict) -> str:
        """
        Get relevance context for a movie to help with news relevance checking.
        
        Args:
            movie: Movie dictionary
            
        Returns:
            Formatted relevance context string
        """
        context_parts = []
        
        context_parts.append(f"Movie: {movie['title']} ({movie['year']})")
        context_parts.append(f"Type: {movie.get('type', 'Movie')}")
        
        if movie.get('genre'):
            context_parts.append(f"Genre: {', '.join(movie['genre'])}")
        
        if movie.get('cast'):
            context_parts.append(f"Cast: {', '.join(movie['cast'][:3])}")
        
        if movie.get('director') and movie['director'] != 'Unknown':
            context_parts.append(f"Director: {movie['director']}")
        
        if movie.get('keywords'):
            context_parts.append(f"Keywords: {', '.join(movie['keywords'])}")
        
        return " | ".join(context_parts)


def main():
    """Test the movie selector."""
    print("🧪 Testing Movie Selector")
    
    selector = MovieSelector()
    
    if not selector.movies:
        print("❌ No movies loaded. Exiting.")
        return
    
    # Display movie list
    selector.display_movie_list()
    
    # Test search
    print("\n🔍 Testing search functionality:")
    search_results = selector.search_movies("comedy")
    print(f"Found {len(search_results)} comedy movies")
    
    # Test query generation
    if selector.movies:
        test_movie = selector.movies[0]
        print(f"\n🎯 Testing query generation for: {test_movie['title']}")
        
        enhanced_query = selector.get_enhanced_query(test_movie)
        print(f"Enhanced query: {enhanced_query}")
        
        optimized_queries = selector.get_gnews_optimized_queries(test_movie)
        print(f"GNews optimized queries:")
        for i, query in enumerate(optimized_queries, 1):
            print(f"  {i}. {query}")
        
        relevance_context = selector.get_relevance_context(test_movie)
        print(f"Relevance context: {relevance_context}")


if __name__ == "__main__":
    main() 