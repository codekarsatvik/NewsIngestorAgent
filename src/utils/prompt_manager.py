"""
Centralized Prompt Manager for LLM Providers.
All prompts are defined here for easy editing and maintenance.
"""

from typing import Dict, Any, List


class PromptManager:
    """Centralized manager for all LLM prompts used in the News Ingestor."""
    
    @staticmethod
    def get_relevance_check_prompt(article_title: str, article_content: str, movie_info: Dict[str, Any]) -> str:
        """
        Get the prompt for checking article relevance to a movie.
        
        Args:
            article_title: Title of the article
            article_content: Content of the article
            movie_info: Movie metadata dictionary
            
        Returns:
            Formatted prompt string
        """
        return f"""
        You are an AI assistant that checks if news articles are relevant to specific movies.
        
        Movie Information:
        - Title: {movie_info.get('title', 'Unknown')}
        - Year: {movie_info.get('year', 'Unknown')}
        - Genre: {', '.join(movie_info.get('genre', []))}
        - Keywords: {', '.join(movie_info.get('keywords', []))}
        - Description: {movie_info.get('description', 'Unknown')}
        
        Article Information:
        - Title: {article_title}
        - Content: {article_content[:1000]}...
        
        Please analyze if this article is relevant to the movie. Consider:
        1. Direct mentions of the movie title, cast, or crew
        2. Related themes, genres, or topics
        3. Industry news that could affect the movie
        4. Cultural or social relevance
        
        Respond with a JSON object in this exact format:
        {{
            "is_relevant": true/false,
            "confidence": 0.0-1.0,
            "reasoning": "Brief explanation of your decision",
            "rejection_reason": "Reason if not relevant (null if relevant)"
        }}
        
        Only respond with the JSON object, no additional text.
        """
    
    @staticmethod
    def get_summary_generation_prompt(articles: List[Dict[str, Any]], topic: str) -> str:
        """
        Get the prompt for generating article summaries.
        
        Args:
            articles: List of article dictionaries
            topic: The movie topic
            
        Returns:
            Formatted prompt string
        """
        articles_text = ""
        for i, article in enumerate(articles, 1):
            articles_text += f"""
            Article {i}:
            - Title: {article.get('title', 'Unknown')}
            - Source: {article.get('source', 'Unknown')}
            - Published: {article.get('publishedAt', 'Unknown')}
            - Content: {article.get('description', article.get('content', ''))[:500]}...
            """
        
        return f"""
        You are an AI assistant that summarizes news articles about movies.
        
        Topic: {topic}
        
        Articles to summarize:
        {articles_text}
        
        Please provide a comprehensive summary that includes:
        1. Overall theme and key developments
        2. Notable quotes or statements
        3. Impact on the movie industry or audience
        4. Any controversies or significant events
        
        Format the summary in a clear, structured manner with bullet points where appropriate.
        """
    
    @staticmethod
    def get_search_queries_prompt(topic: str, movie_info: Dict[str, Any], used_search_queries: List[str]) -> str:
        """
        Get the prompt for generating search queries.
        
        Args:
            topic: The movie topic
            movie_info: Movie metadata dictionary
            
        Returns:
            Formatted prompt string
        """
        movie_context = ""
        if movie_info:
            movie_context = f"""
            Movie Information:
            - Title: {movie_info.get('title', 'Unknown')}
            - Year: {movie_info.get('year', 'Unknown')}
            - Genre: {', '.join(movie_info.get('genre', []))}
            - Keywords: {', '.join(movie_info.get('keywords', []))}
            - Description: {movie_info.get('description', 'Unknown')}
            """
        
        return f"""
        You are an AI assistant that generates optimized search queries for finding news articles about movies.
        
        Topic: {topic}
        {movie_context}
        
        Generate 2-3 search queries that would be effective for finding relevant news articles about this movie.
        The queries should be:
        1. Specific and focused on the movie
        2. Include variations that might catch different types of news (reviews, cast news, box office, etc.)
        3. Optimized for news search engines
        4. Short and concise (2 words typically work best)
        
        Respond with a JSON array of query strings in this exact format:
        ["query1", "query2", "query3", "query4", "query5"]

        Strictly do not provide already used search queries : {used_search_queries}
        
        Only respond with the JSON array, no additional text.
        """
    
    @staticmethod
    def get_enhanced_search_queries_prompt(topic: str, movie_info: Dict[str, Any], used_search_queries: List[str]) -> str:
        """
        Get an enhanced prompt for generating search queries with more specific instructions.
        
        Args:
            topic: The movie topic
            movie_info: Movie metadata dictionary
            
        Returns:
            Formatted prompt string
        """
        movie_context = ""
        if movie_info:
            movie_context = f"""
            Movie Information:
            - Title: {movie_info.get('title', 'Unknown')}
            - Year: {movie_info.get('year', 'Unknown')}
            - Genre: {', '.join(movie_info.get('genre', []))}
            - Keywords: {', '.join(movie_info.get('keywords', []))}
            - Description: {movie_info.get('description', 'Unknown')}
            - Cast: {', '.join(movie_info.get('cast', [])[:3])}
            - Director: {movie_info.get('director', 'Unknown')}
            """
        
        return f"""
        You are an expert AI assistant that generates highly optimized search queries for finding news articles about movies.
        
        Topic: {topic}
        {movie_context}
        
        Generate 2-4 search queries that would be most effective for finding relevant news articles about this movie.
        Strictly do not provide already used search queries : {used_search_queries}
        Query Requirements:
        1. **Review Queries**: Include "review" or "critic" variations
        2. **Cast Queries**: Include main cast member names
        3. **Director Queries**: Include director name
        4. **Industry Queries**: Include "box office", "awards", "sequel", "remake" variations
        5. **Recent News**: Include "news", "update", "announcement" variations
        
        Query Guidelines:
        - Keep queries short (1-2 words maximum)
        - Use exact movie titles when possible
        - Include year for recent movies (2020+)
        - Avoid generic terms like "movie" or "film" unless necessary
        - Focus on terms that news articles would actually use
        
        Respond with a JSON array of query strings in this exact format:
        ["query1", "query2", "query3", "query4", "query5", "query6"]
        
        Only respond with the JSON array, no additional text.
        """
    
    @staticmethod
    def get_article_analysis_prompt(article_title: str, article_content: str, movie_info: Dict[str, Any]) -> str:
        """
        Get a detailed prompt for analyzing article relevance with more context.
        
        Args:
            article_title: Title of the article
            article_content: Content of the article
            movie_info: Movie metadata dictionary
            
        Returns:
            Formatted prompt string
        """
        return f"""
        You are an expert AI assistant that analyzes news articles for relevance to specific movies.
        
        Movie Information:
        - Title: {movie_info.get('title', 'Unknown')}
        - Year: {movie_info.get('year', 'Unknown')}
        - Genre: {', '.join(movie_info.get('genre', []))}
        - Keywords: {', '.join(movie_info.get('keywords', []))}
        - Description: {movie_info.get('description', 'Unknown')}
        - Cast: {', '.join(movie_info.get('cast', [])[:5])}
        - Director: {movie_info.get('director', 'Unknown')}
        
        Article Information:
        - Title: {article_title}
        - Content: {article_content[:1500]}...
        
        Analysis Criteria:
        1. **Direct Mentions**: Article explicitly mentions the movie title, cast, or crew
        2. **Related Themes**: Article discusses themes, genres, or topics related to the movie
        3. **Industry Impact**: Article discusses industry news that could affect the movie
        4. **Cultural Relevance**: Article discusses cultural or social aspects related to the movie
        5. **Temporal Relevance**: Article is recent enough to be relevant to current movie discussions
        
        Relevance Levels:
        - **High**: Direct mentions of movie, cast, or specific movie-related events
        - **Medium**: Related themes, genres, or industry news that could impact the movie
        - **Low**: Tangential connections or outdated information
        - **None**: No meaningful connection to the movie
        
        Respond with a JSON object in this exact format:
        {{
            "is_relevant": true/false,
            "confidence": 0.0-1.0,
            "relevance_level": "high/medium/low/none",
            "reasoning": "Detailed explanation of your decision",
            "rejection_reason": "Specific reason if not relevant (null if relevant)",
            "key_mentions": ["list", "of", "key", "terms", "found"]
        }}
        
        Only respond with the JSON object, no additional text.
        """
