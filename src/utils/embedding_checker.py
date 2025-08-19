"""
Embedding-based relevance checker for movie news articles.
Uses sentence transformers to compare article content with movie metadata.
"""

import json
import numpy as np
from sentence_transformers import SentenceTransformer
from typing import Dict, List, Tuple, Optional
import os

class EmbeddingRelevanceChecker:
    """Uses embedding similarity to check article relevance to movies."""
    
    def __init__(self, model_name: str = "multi-qa-MiniLM-L6-cos-v1"):
        """
        Initialize the embedding checker.
        
        Args:
            model_name: Sentence transformer model to use
        """
        try:
            self.model = SentenceTransformer(model_name)
            print(f"✅ Loaded embedding model: {model_name}")
        except Exception as e:
            print(f"❌ Error loading embedding model: {e}")
            self.model = None
    
    def create_movie_embeddings(self, movie_metadata: List[Dict]) -> Dict[int, np.ndarray]:
        """
        Create embeddings for all movie metadata.
        
        Args:
            movie_metadata: List of movie dictionaries
            
        Returns:
            Dictionary mapping movie ID to embedding vector
        """
        if not self.model:
            return {}
        
        movie_embeddings = {}
        
        for movie in movie_metadata:
            # Create a comprehensive text representation of the movie
            movie_text = self._create_movie_text(movie)
            
            # Generate embedding
            embedding = self.model.encode(movie_text)
            movie_embeddings[movie['id']] = embedding
            
        print(f"✅ Created embeddings for {len(movie_embeddings)} movies")
        return movie_embeddings
    
    def _create_movie_text(self, movie: Dict) -> str:
        """
        Create a comprehensive text representation of movie metadata.
        
        Args:
            movie: Movie dictionary
            
        Returns:
            Combined text string
        """
        text_parts = []
        
        # Title
        text_parts.append(movie.get('title', ''))
        
        # Year and type
        if movie.get('year'):
            text_parts.append(f"released in {movie['year']}")
        
        if movie.get('type'):
            text_parts.append(f"is a {movie['type']}")
        
        # Genre
        if movie.get('genre'):
            text_parts.append(f"genres: {', '.join(movie['genre'])}")
        
        # Cast
        if movie.get('cast'):
            text_parts.append(f"cast includes: {', '.join(movie['cast'][:3])}")
        
        # Director
        if movie.get('director') and movie['director'] != 'Unknown':
            text_parts.append(f"directed by {movie['director']}")
        
        # Description
        if movie.get('description'):
            text_parts.append(movie['description'])
        
        # Keywords
        if movie.get('keywords'):
            text_parts.append(f"keywords: {', '.join(movie['keywords'])}")
        
        return " ".join(text_parts)
    
    def check_article_relevance(self, 
                               article_title: str, 
                               article_description: str, 
                               movie_embeddings: Dict[int, np.ndarray],
                               movie_metadata: List[Dict],
                               threshold: float = 0.3) -> List[Tuple[int, float, str]]:
        """
        Check article relevance to all movies using embedding similarity.
        
        Args:
            article_title: Article title
            article_description: Article description
            movie_embeddings: Dictionary of movie embeddings
            movie_metadata: List of movie metadata
            threshold: Similarity threshold for relevance
            
        Returns:
            List of tuples: (movie_id, similarity_score, movie_title)
        """
        if not self.model:
            return []
        
        # Create article embedding
        article_text = f"{article_title} {article_description}"
        article_embedding = self.model.encode(article_text)
        
        # Calculate similarities with all movies
        similarities = []
        
        for movie_id, movie_embedding in movie_embeddings.items():
            # Calculate cosine similarity
            similarity = self._cosine_similarity(article_embedding, movie_embedding)
            
            if similarity >= threshold:
                # Find movie title
                movie_title = next((m['title'] for m in movie_metadata if m['id'] == movie_id), f"Movie {movie_id}")
                similarities.append((movie_id, similarity, movie_title))
        
        # Sort by similarity score (highest first)
        similarities.sort(key=lambda x: x[1], reverse=True)
        
        return similarities
    
    def _cosine_similarity(self, vec1: np.ndarray, vec2: np.ndarray) -> float:
        """
        Calculate cosine similarity between two vectors.
        
        Args:
            vec1: First vector
            vec2: Second vector
            
        Returns:
            Cosine similarity score (0-1)
        """
        dot_product = np.dot(vec1, vec2)
        norm1 = np.linalg.norm(vec1)
        norm2 = np.linalg.norm(vec2)
        
        if norm1 == 0 or norm2 == 0:
            return 0.0
        
        return dot_product / (norm1 * norm2)
    
    def get_top_matches(self, 
                       article_title: str, 
                       article_description: str, 
                       movie_embeddings: Dict[int, np.ndarray],
                       movie_metadata: List[Dict],
                       top_k: int = 3,
                       threshold: float = 0.3) -> List[Dict]:
        """
        Get top k most relevant movies for an article.
        
        Args:
            article_title: Article title
            article_description: Article description
            movie_embeddings: Dictionary of movie embeddings
            movie_metadata: List of movie metadata
            top_k: Number of top matches to return
            threshold: Similarity threshold for relevance
            
        Returns:
            List of top matches with metadata
        """
        similarities = self.check_article_relevance(
            article_title, article_description, movie_embeddings, movie_metadata, threshold
        )
        
        top_matches = []
        for movie_id, similarity, movie_title in similarities[:top_k]:
            # Get full movie metadata
            movie_info = next((m for m in movie_metadata if m['id'] == movie_id), {})
            
            match_info = {
                'movie_id': movie_id,
                'movie_title': movie_title,
                'similarity_score': round(similarity, 4),
                'relevance_percentage': round(similarity * 100, 1),
                'movie_type': movie_info.get('type', 'Unknown'),
                'movie_year': movie_info.get('year', 'Unknown'),
                'movie_genre': movie_info.get('genre', []),
                'movie_cast': movie_info.get('cast', [])[:3]
            }
            
            top_matches.append(match_info)
        
        return top_matches
    
    def save_embeddings(self, embeddings: Dict[int, np.ndarray], filepath: str):
        """
        Save movie embeddings to file.
        
        Args:
            embeddings: Dictionary of movie embeddings
            filepath: Path to save embeddings
        """
        try:
            # Convert numpy arrays to lists for JSON serialization
            embeddings_serializable = {
                str(movie_id): embedding.tolist() 
                for movie_id, embedding in embeddings.items()
            }
            
            with open(filepath, 'w') as f:
                json.dump(embeddings_serializable, f)
            
            print(f"✅ Saved embeddings to {filepath}")
            
        except Exception as e:
            print(f"❌ Error saving embeddings: {e}")
    
    def load_embeddings(self, filepath: str) -> Dict[int, np.ndarray]:
        """
        Load movie embeddings from file.
        
        Args:
            filepath: Path to load embeddings from
            
        Returns:
            Dictionary of movie embeddings
        """
        try:
            with open(filepath, 'r') as f:
                embeddings_serializable = json.load(f)
            
            # Convert lists back to numpy arrays
            embeddings = {
                int(movie_id): np.array(embedding_list)
                for movie_id, embedding_list in embeddings_serializable.items()
            }
            
            print(f"✅ Loaded embeddings from {filepath}")
            return embeddings
            
        except Exception as e:
            print(f"❌ Error loading embeddings: {e}")
            return {}


def create_movie_embeddings_from_file(metadata_file: str, 
                                    embeddings_file: str = "movie_embeddings.json") -> Dict[int, np.ndarray]:
    """
    Create and save movie embeddings from metadata file.
    
    Args:
        metadata_file: Path to movie metadata JSON file
        embeddings_file: Path to save embeddings
        
    Returns:
        Dictionary of movie embeddings
    """
    try:
        # Load movie metadata
        with open(metadata_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
            movies = data.get('movies', [])
        
        # Create embeddings
        checker = EmbeddingRelevanceChecker()
        embeddings = checker.create_movie_embeddings(movies)
        
        # Save embeddings
        checker.save_embeddings(embeddings, embeddings_file)
        
        return embeddings
        
    except Exception as e:
        print(f"❌ Error creating embeddings: {e}")
        return {}


if __name__ == "__main__":
    # Test the embedding checker
    print("🧪 Testing Embedding Relevance Checker")
    
    # Create embeddings from movie metadata
    embeddings = create_movie_embeddings_from_file("movie_metadata.json")
    
    if embeddings:
        print(f"✅ Created {len(embeddings)} movie embeddings")
        
        # Test with a sample article
        checker = EmbeddingRelevanceChecker()
        
        sample_article = {
            "title": "New Wednesday Addams Series Receives Critical Acclaim",
            "description": "The latest adaptation of the Addams Family character has been praised for its innovative storytelling and strong performances."
        }
        
        # Load movie metadata for testing
        with open("movie_metadata.json", 'r', encoding='utf-8') as f:
            data = json.load(f)
            movies = data.get('movies', [])
        
        # Check relevance
        top_matches = checker.get_top_matches(
            sample_article["title"],
            sample_article["description"],
            embeddings,
            movies,
            top_k=3
        )
        
        print(f"\n🔍 Top matches for sample article:")
        for match in top_matches:
            print(f"   {match['movie_title']}: {match['relevance_percentage']}% relevant")
    else:
        print("❌ Failed to create embeddings") 