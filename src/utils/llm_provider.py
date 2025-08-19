"""
LLM Provider Interface and Implementations following SOLID principles.
Supports multiple LLM providers with minimal code changes.
"""

import os
import json
import requests
from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional
from dotenv import load_dotenv

# Local imports
from .prompt_manager import PromptManager

# Load environment variables
load_dotenv()

class LLMProvider(ABC):
    """Abstract base class for LLM providers following SOLID principles."""
    
    @abstractmethod
    def check_relevance(self, article_title: str, article_content: str, movie_info: Dict[str, Any]) -> Dict[str, Any]:
        """Check if an article is relevant to a movie using the LLM."""
        pass
    
    @abstractmethod
    def generate_summary(self, articles: List[Dict[str, Any]], topic: str) -> str:
        """Generate a summary of articles using the LLM."""
        pass
    
    @abstractmethod
    def generate_search_queries(self, topic: str, movie_info: Dict[str, Any], used_search_queries: List[str]) -> List[str]:
        """Generate optimized search queries for a movie topic using the LLM."""
        pass
    
    @abstractmethod
    def is_available(self) -> bool:
        """Check if the LLM provider is available and configured."""
        pass

class GroqLLMProvider(LLMProvider):
    """Groq LLM provider implementation."""
    
    def __init__(self):
        self.api_key = os.getenv("GROQ_API_KEY")
        self.base_url = "https://api.groq.com/openai/v1/chat/completions"
        self.model = "llama3-8b-8192"  # Default model, can be configured
    
    def is_available(self) -> bool:
        """Check if Groq is available."""
        return bool(self.api_key)
    
    def check_relevance(self, article_title: str, article_content: str, movie_info: Dict[str, Any]) -> Dict[str, Any]:
        """Check article relevance using Groq."""
        if not self.is_available():
            return {"error": "Groq API key not configured"}
        
        try:
            prompt = PromptManager.get_relevance_check_prompt(article_title, article_content, movie_info)
            
            response = requests.post(
                self.base_url,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": self.model,
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.1,
                    "max_tokens": 500
                },
                timeout=30
            )
            
            if response.status_code == 200:
                result = response.json()
                content = result["choices"][0]["message"]["content"]
                return self._parse_relevance_response(content)
            else:
                return {"error": f"Groq API error: {response.status_code}"}
                
        except Exception as e:
            return {"error": f"Groq API call failed: {str(e)}"}
    
    def generate_summary(self, articles: List[Dict[str, Any]], topic: str) -> str:
        """Generate summary using Groq."""
        if not self.is_available():
            return "Groq API key not configured"
        
        try:
            prompt = PromptManager.get_summary_generation_prompt(articles, topic)
            
            response = requests.post(
                self.base_url,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": self.model,
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.3,
                    "max_tokens": 1000
                },
                timeout=30
            )
            
            if response.status_code == 200:
                result = response.json()
                return result["choices"][0]["message"]["content"]
            else:
                return f"Groq API error: {response.status_code}"
                
        except Exception as e:
            return f"Groq API call failed: {str(e)}"
    
    def generate_search_queries(self, topic: str, movie_info: Dict[str, Any], used_search_queries: List[str]) -> List[str]:
        """Generate optimized search queries for a movie topic using Groq."""
        if not self.is_available():
            return ["Groq API key not configured"]
        
        try:
            # Use enhanced prompt for better query generation
            prompt = PromptManager.get_enhanced_search_queries_prompt(topic, movie_info, used_search_queries)
            
            response = requests.post(
                self.base_url,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": self.model,
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.2,
                    "max_tokens": 200
                },
                timeout=30
            )
            
            if response.status_code == 200:
                result = response.json()
                content = result["choices"][0]["message"]["content"]
                return self._parse_search_queries_response(content)
            else:
                return [f"Groq API error: {response.status_code}"]
                
        except Exception as e:
            return [f"Groq API call failed: {str(e)}"]
    
    def _parse_relevance_response(self, content: str) -> Dict[str, Any]:
        """Parse the relevance response from Groq."""
        try:
            # Try to extract JSON from the response
            if "{" in content and "}" in content:
                start = content.find("{")
                end = content.rfind("}") + 1
                json_str = content[start:end]
                result = json.loads(json_str)
                
                # Ensure required fields exist
                if "is_relevant" in result:
                    return {
                        "is_relevant": result["is_relevant"],
                        "confidence": result.get("confidence", 0.5),
                        "reasoning": result.get("reasoning", "No reasoning provided"),
                        "rejection_reason": result.get("rejection_reason") if not result["is_relevant"] else None
                    }
            
            # Fallback parsing
            content_lower = content.lower()
            is_relevant = any(word in content_lower for word in ["relevant", "yes", "true", "appropriate"])
            
            return {
                "is_relevant": is_relevant,
                "confidence": 0.5,
                "reasoning": content,
                "rejection_reason": None if is_relevant else "Could not determine relevance"
            }
            
        except Exception as e:
            return {
                "error": f"Failed to parse Groq response: {str(e)}",
                "raw_response": content
            }
    
    def _parse_search_queries_response(self, content: str) -> List[str]:
        """Parse the search queries response from Groq."""
        try:
            # Try to extract JSON array from the response
            if "[" in content and "]" in content:
                start = content.find("[")
                end = content.rfind("]") + 1
                json_str = content[start:end]
                queries = json.loads(json_str)
                
                # Ensure it's a list of strings
                if isinstance(queries, list):
                    return [str(query) for query in queries if query]
            
            # Fallback: try to extract queries from text
            lines = content.strip().split('\n')
            queries = []
            for line in lines:
                line = line.strip()
                if line and not line.startswith('#') and not line.startswith('//'):
                    # Remove numbering and quotes
                    line = line.lstrip('0123456789.- ').strip('"\'')
                    if line:
                        queries.append(line)
            
            return queries[:8]  # Limit to 8 queries
            
        except Exception as e:
            print(f"Failed to parse search queries response: {str(e)}")
            # Return fallback queries
            return [topic, f"{topic} movie", f"{topic} news", f"{topic} review"]

class GeminiLLMProvider(LLMProvider):
    """Google Gemini LLM provider implementation."""
    
    def __init__(self):
        self.api_key = os.getenv("GEMINI_API_KEY")
        self.base_url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent"
        self.model = "gemini-2.5-flash"
    
    def is_available(self) -> bool:
        """Check if Gemini is available."""
        return bool(self.api_key)
    
    def check_relevance(self, article_title: str, article_content: str, movie_info: Dict[str, Any]) -> Dict[str, Any]:
        """Check article relevance using Gemini."""
        if not self.is_available():
            return {"error": "Gemini API key not configured"}
        
        try:
            prompt = PromptManager.get_relevance_check_prompt(article_title, article_content, movie_info)
            
            response = requests.post(
                f"{self.base_url}?key={self.api_key}",
                json={
                    "contents": [{
                        "parts": [{"text": prompt}]
                    }],
                    "generationConfig": {
                        "temperature": 0.1,
                        "maxOutputTokens": 2000
                    }
                },
                timeout=30
            )
            
            if response.status_code == 200:
                result = response.json()
                content = result["candidates"][0]["content"]["parts"][0]["text"]
                return self._parse_relevance_response(content)
            else:
                return {"error": f"Gemini API error: {response.status_code}"}
                
        except Exception as e:
            return {"error": f"Gemini API call failed: {str(e)}"}
    
    def generate_summary(self, articles: List[Dict[str, Any]], topic: str) -> str:
        """Generate summary using Gemini."""
        if not self.is_available():
            return "Gemini API key not configured"
        
        try:
            prompt = PromptManager.get_summary_generation_prompt(articles, topic)
            
            response = requests.post(
                f"{self.base_url}?key={self.api_key}",
                json={
                    "contents": [{
                        "parts": [{"text": prompt}]
                    }],
                    "generationConfig": {
                        "temperature": 0.3,
                        "maxOutputTokens": 1000
                    }
                },
                timeout=30
            )
            
            if response.status_code == 200:
                result = response.json()
                return result["candidates"][0]["content"]["parts"][0]["text"]
            else:
                return f"Gemini API error: {response.status_code}"
                
        except Exception as e:
            return f"Gemini API call failed: {str(e)}"
    
    def generate_search_queries(self, topic: str, movie_info: Dict[str, Any], used_search_queries: List[str]) -> List[str]:
        """Generate optimized search queries for a movie topic using Gemini."""
        if not self.is_available():
            return ["Gemini API key not configured"]
        
        try:
            # Use enhanced prompt for better query generation
            prompt = PromptManager.get_enhanced_search_queries_prompt(topic, movie_info, used_search_queries)
            
            response = requests.post(
                f"{self.base_url}?key={self.api_key}",
                json={
                    "contents": [{
                        "parts": [{"text": prompt}]
                    }],
                    "generationConfig": {
                        "temperature": 0.2,
                        "maxOutputTokens": 2000
                    }
                },
                timeout=30
            )
            
            if response.status_code == 200:
                result = response.json()
                content = result["candidates"][0]["content"]["parts"][0]["text"]
                return self._parse_search_queries_response(content)
            else:
                return [f"Gemini API error: {response.status_code}"]
                
        except Exception as e:
            return [f"Gemini API call failed: {str(e)}"]
    
    def _parse_relevance_response(self, content: str) -> Dict[str, Any]:
        """Parse the relevance response from Gemini."""
        try:
            # Try to extract JSON from the response
            if "{" in content and "}" in content:
                start = content.find("{")
                end = content.rfind("}") + 1
                json_str = content[start:end]
                result = json.loads(json_str)
                
                # Ensure required fields exist
                if "is_relevant" in result:
                    return {
                        "is_relevant": result["is_relevant"],
                        "confidence": result.get("confidence", 0.5),
                        "reasoning": result.get("reasoning", "No reasoning provided"),
                        "rejection_reason": result.get("rejection_reason") if not result["is_relevant"] else None
                    }
            
            # Fallback parsing
            content_lower = content.lower()
            is_relevant = any(word in content_lower for word in ["relevant", "yes", "true", "appropriate"])
            
            return {
                "is_relevant": is_relevant,
                "confidence": 0.5,
                "reasoning": content,
                "rejection_reason": None if is_relevant else "Could not determine relevance"
            }
            
        except Exception as e:
            return {
                "error": f"Failed to parse Gemini response: {str(e)}",
                "raw_response": content
            }
    
    def _parse_search_queries_response(self, content: str) -> List[str]:
        """Parse the search queries response from Gemini."""
        try:
            # Try to extract JSON array from the response
            if "[" in content and "]" in content:
                start = content.find("[")
                end = content.rfind("]") + 1
                json_str = content[start:end]
                queries = json.loads(json_str)
                
                # Ensure it's a list of strings
                if isinstance(queries, list):
                    return [str(query) for query in queries if query]
            
            # Fallback: try to extract queries from text
            lines = content.strip().split('\n')
            queries = []
            for line in lines:
                line = line.strip()
                if line and not line.startswith('#') and not line.startswith('//'):
                    # Remove numbering and quotes
                    line = line.lstrip('0123456789.- ').strip('"\'')
                    if line:
                        queries.append(line)
            
            return queries[:8]  # Limit to 8 queries
            
        except Exception as e:
            print(f"Failed to parse search queries response: {str(e)}")
            # Return fallback queries
            return [topic, f"{topic} movie", f"{topic} news", f"{topic} review"]

class CustomLLMProvider(LLMProvider):
    """Custom LLM provider implementation for external APIs."""
    
    def __init__(self):
        self.api_key = os.getenv("CUSTOM_LLM_API_KEY")
        self.base_url = os.getenv("CUSTOM_LLM_BASE_URL", "")
        self.model = os.getenv("CUSTOM_LLM_MODEL", "default")
        self.headers = self._parse_custom_headers()
    
    def is_available(self) -> bool:
        """Check if Custom LLM is available."""
        return bool(self.api_key and self.base_url)
    
    def check_relevance(self, article_title: str, article_content: str, movie_info: Dict[str, Any]) -> Dict[str, Any]:
        """Check article relevance using Custom LLM."""
        if not self.is_available():
            return {"error": "Custom LLM not configured"}
        
        try:
            prompt = PromptManager.get_relevance_check_prompt(article_title, article_content, movie_info)
            
            payload = {
                "model": self.model,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.1,
                "max_tokens": 500
            }
            
            response = requests.post(
                self.base_url,
                headers=self.headers,
                json=payload,
                timeout=30
            )
            
            if response.status_code == 200:
                result = response.json()
                content = self._extract_content_from_response(result)
                return self._parse_relevance_response(content)
            else:
                return {"error": f"Custom LLM API error: {response.status_code}"}
                
        except Exception as e:
            return {"error": f"Custom LLM API call failed: {str(e)}"}
    
    def generate_summary(self, articles: List[Dict[str, Any]], topic: str) -> str:
        """Generate summary using Custom LLM."""
        if not self.is_available():
            return "Custom LLM not configured"
        
        try:
            prompt = PromptManager.get_summary_generation_prompt(articles, topic)
            
            payload = {
                "model": self.model,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.3,
                "max_tokens": 1000
            }
            
            response = requests.post(
                self.base_url,
                headers=self.headers,
                json=payload,
                timeout=30
            )
            
            if response.status_code == 200:
                result = response.json()
                return self._extract_content_from_response(result)
            else:
                return f"Custom LLM API error: {response.status_code}"
                
        except Exception as e:
            return f"Custom LLM API call failed: {str(e)}"
    
    def generate_search_queries(self, topic: str, movie_info: Dict[str, Any], used_search_queries: List[str]) -> List[str]:
        """Generate optimized search queries for a movie topic using Custom LLM."""
        if not self.is_available():
            return ["Custom LLM not configured"]
        
        try:
            # Use enhanced prompt for better query generation
            prompt = PromptManager.get_enhanced_search_queries_prompt(topic, movie_info, used_search_queries)
            
            payload = {
                "model": self.model,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.2,
                "max_tokens": 200
            }
            
            response = requests.post(
                self.base_url,
                headers=self.headers,
                json=payload,
                timeout=30
            )
            
            if response.status_code == 200:
                result = response.json()
                content = self._extract_content_from_response(result)
                return self._parse_search_queries_response(content)
            else:
                return [f"Custom LLM API error: {response.status_code}"]
                
        except Exception as e:
            return [f"Custom LLM API call failed: {str(e)}"]
    
    def _parse_custom_headers(self) -> Dict[str, str]:
        """Parse custom headers from environment variables."""
        headers = {"Content-Type": "application/json"}
        
        # Parse custom headers from environment
        custom_headers = os.getenv("CUSTOM_LLM_HEADERS", "{}")
        try:
            parsed_headers = json.loads(custom_headers)
            if isinstance(parsed_headers, dict):
                headers.update(parsed_headers)
        except:
            pass
        
        # Add authorization if specified
        if self.api_key:
            auth_type = os.getenv("CUSTOM_LLM_AUTH_TYPE", "Bearer")
            if auth_type.lower() == "bearer":
                headers["Authorization"] = f"Bearer {self.api_key}"
            elif auth_type.lower() == "api_key":
                headers["X-API-Key"] = self.api_key
            else:
                headers["Authorization"] = self.api_key
        
        return headers
    
    def _extract_content_from_response(self, response: Dict[str, Any]) -> str:
        """Extract content from custom LLM response."""
        # Try common response formats
        if "choices" in response and response["choices"]:
            if "message" in response["choices"][0]:
                return response["choices"][0]["message"]["content"]
            elif "text" in response["choices"][0]:
                return response["choices"][0]["text"]
        
        if "content" in response:
            return response["content"]
        
        if "text" in response:
            return response["text"]
        
        if "message" in response:
            return response["message"]
        
        # Fallback to string representation
        return str(response)
    
    def _parse_relevance_response(self, content: str) -> Dict[str, Any]:
        """Parse the relevance response from Custom LLM."""
        try:
            # Try to extract JSON from the response
            if "{" in content and "}" in content:
                start = content.find("{")
                end = content.rfind("}") + 1
                json_str = content[start:end]
                result = json.loads(json_str)
                
                # Ensure required fields exist
                if "is_relevant" in result:
                    return {
                        "is_relevant": result["is_relevant"],
                        "confidence": result.get("confidence", 0.5),
                        "reasoning": result.get("reasoning", "No reasoning provided"),
                        "rejection_reason": result.get("rejection_reason") if not result["is_relevant"] else None
                    }
            
            # Fallback parsing
            content_lower = content.lower()
            is_relevant = any(word in content_lower for word in ["relevant", "yes", "true", "appropriate"])
            
            return {
                "is_relevant": is_relevant,
                "confidence": 0.5,
                "reasoning": content,
                "rejection_reason": None if is_relevant else "Could not determine relevance"
            }
            
        except Exception as e:
            return {
                "error": f"Failed to parse Custom LLM response: {str(e)}",
                "raw_response": content
            }
    
    def _parse_search_queries_response(self, content: str) -> List[str]:
        """Parse the search queries response from Custom LLM."""
        try:
            # Try to extract JSON array from the response
            if "[" in content and "]" in content:
                start = content.find("[")
                end = content.rfind("]") + 1
                json_str = content[start:end]
                queries = json.loads(json_str)
                
                # Ensure it's a list of strings
                if isinstance(queries, list):
                    return [str(query) for query in queries if query]
            
            # Fallback: try to extract queries from text
            lines = content.strip().split('\n')
            queries = []
            for line in lines:
                line = line.strip()
                if line and not line.startswith('#') and not line.startswith('//'):
                    # Remove numbering and quotes
                    line = line.lstrip('0123456789.- ').strip('"\'')
                    if line:
                        queries.append(line)
            
            return queries[:8]  # Limit to 8 queries
            
        except Exception as e:
            print(f"Failed to parse search queries response: {str(e)}")
            # Return fallback queries
            return [topic, f"{topic} movie", f"{topic} news", f"{topic} review"]

class LLMFactory:
    """Factory class for creating LLM providers following SOLID principles."""
    
    @staticmethod
    def create_provider() -> LLMProvider:
        """Create the appropriate LLM provider based on environment configuration."""
        llm_type = os.getenv("LLM_PROVIDER", "groq").lower()
        
        if llm_type == "gemini":
            return GeminiLLMProvider()
        elif llm_type == "custom":
            return CustomLLMProvider()
        else:
            # Default to Groq
            return GroqLLMProvider()
    
    @staticmethod
    def get_available_providers() -> List[str]:
        """Get list of available LLM providers."""
        providers = []
        
        if os.getenv("GROQ_API_KEY"):
            providers.append("groq")
        
        if os.getenv("GEMINI_API_KEY"):
            providers.append("gemini")
        
        if os.getenv("CUSTOM_LLM_API_KEY") and os.getenv("CUSTOM_LLM_BASE_URL"):
            providers.append("custom")
        
        return providers
