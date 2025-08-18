# 🎬 News Ingestor - Enhanced Edition

A sophisticated news ingestion system that combines **AI-powered relevance checking** with **embedding-based similarity analysis** to find the most relevant news articles for movies and TV shows.

## ✨ Features

### 🎯 **Enhanced Movie Database**
- **30+ movies** including Indian and US films
- **Generic name movies** (FRIDAY, HUMAN, THINK, LIGHT, WATER, etc.) for testing relevance
- Comprehensive metadata: cast, director, genre, keywords, IMDB ratings

### 🤖 **Multi-LLM Relevance Checking**
1. **AI-Based Relevance**: Uses configurable LLM providers for intelligent content analysis
   - **Groq**: Fast inference with Llama models (default)
   - **Google Gemini**: Advanced reasoning capabilities
   - **Custom LLM**: Support for any OpenAI-compatible API
2. **Embedding-Based Relevance**: Sentence transformers for semantic similarity matching
3. **Combined Results**: See both AI and embedding relevance scores for each article
4. **Zero Code Changes**: Switch LLM providers via environment variables only

### 🌐 **Interactive Web UI**
- **Movie Selection**: Browse and search through the movie database
- **Real-time News**: Fetch latest news for any selected movie
- **Results Display**: View AI and embedding relevance results side by side
- **Responsive Design**: Works on desktop and mobile devices

### 🔧 **GNews API Optimization**
- **Query Optimization**: Generates movie-specific search queries
- **Error Handling**: Comprehensive error handling for API responses
- **Query Tips**: Guidance for better search results

## 🏗️ Architecture

```
NewsIngestor/
├── src/                          # Source code
│   ├── agents/                   # LangChain agents
│   │   ├── __init__.py
│   │   └── news_agent.py        # Enhanced news agent
│   ├── tools/                    # Custom tools
│   │   ├── __init__.py
│   │   └── news_tools.py        # News fetching & relevance tools
│   ├── utils/                    # Utilities
│   │   ├── __init__.py
│   │   ├── embedding_checker.py # Embedding-based relevance
│   │   └── movie_selector.py    # Movie selection interface
│   ├── __init__.py
│   └── main.py                  # Web application
├── templates/                    # HTML templates (auto-generated)
├── tests/                       # Test files
├── movie_metadata.json          # Enhanced movie database
├── requirements.txt             # Dependencies
├── run_app.py                  # Application launcher
└── README.md                   # This file
```

## 🚀 Quick Start

### 1. **Install Dependencies**
```bash
pip install -r requirements.txt
```

### 2. **Set Up API Keys**
Create a `.env` file in the project root:

#### **Basic Configuration (Groq - Default)**
```env
GNEWS_API_KEY=your_gnews_api_key_here
LLM_PROVIDER=groq
GROQ_API_KEY=your_groq_api_key_here
```

#### **Alternative LLM Providers**

**Google Gemini:**
```env
GNEWS_API_KEY=your_gnews_api_key_here
LLM_PROVIDER=gemini
GEMINI_API_KEY=your_gemini_api_key_here
```

**Custom LLM (OpenAI-compatible):**
```env
GNEWS_API_KEY=your_gnews_api_key_here
LLM_PROVIDER=custom
CUSTOM_LLM_API_KEY=your_custom_llm_api_key_here
CUSTOM_LLM_BASE_URL=https://api.openai.com/v1/chat/completions
CUSTOM_LLM_MODEL=gpt-3.5-turbo
```

**Get API Keys:**
- **GNews API**: [https://gnews.io/](https://gnews.io/) (Free tier available)
- **Groq API**: [https://console.groq.com/](https://console.groq.com/) (Free tier available)
- **Google Gemini**: [https://makersuite.google.com/app/apikey](https://makersuite.google.com/app/apikey) (Free tier available)

**📖 For detailed configuration, see [LLM_CONFIGURATION.md](LLM_CONFIGURATION.md)**

### 3. **Run the Application**
```bash
python run_app.py
```

The web application will start at: **http://localhost:5000**

## 🎬 Using the Application

### **Movie Selection**
1. Browse the movie database on the homepage
2. Use the search function to find specific movies
3. Click "View Details" on any movie card

### **News Fetching**
1. Select a movie from the database
2. Click "Refresh News" to fetch latest articles
3. View both AI and embedding relevance results

### **Understanding Results**
- **AI Relevance**: Shows the agent's reasoning and decision
- **Embedding Relevance**: Shows similarity scores with movie metadata
- **Combined Analysis**: Get the best of both approaches

## 🔍 How It Works

### **1. LLM Provider System**
- **SOLID Principles**: Abstract interface with concrete implementations
- **Factory Pattern**: Dynamic provider selection based on environment
- **Zero Coupling**: Switch providers without code changes
- **Fallback Support**: Graceful degradation if LLM is unavailable

### **2. News Fetching**
- Uses GNews API with optimized movie-specific queries
- Generates multiple query variations (e.g., "Title Review", "Title Cast")
- Handles API errors gracefully with helpful tips

### **2. AI Relevance Checking**
- LangChain React Agent analyzes article content
- Uses Groq LLM for intelligent relevance assessment
- Enhanced prompts with movie metadata for better accuracy

### **3. Embedding Relevance Checking**
- Creates embeddings for all movie metadata
- Compares article content with movie embeddings
- Uses cosine similarity for relevance scoring

### **4. Results Integration**
- Combines AI and embedding results
- Provides comprehensive relevance analysis
- Caches results for better performance

## 🧪 Testing

### **Test LLM Provider System**
```bash
python test_llm_providers.py
```

This will test:
- Provider interface compliance
- Environment configuration
- Provider switching functionality
- SOLID principle implementation

### **Test the Embedding System**
```bash
python src/utils/embedding_checker.py
```

### **Test the Movie Selector**
```bash
python src/utils/movie_selector.py
```

### **Test the News Agent**
```bash
python src/agents/news_agent.py
```

## 🔧 Configuration

### **Environment Variables**
- `GNEWS_API_KEY`: Your GNews API key (required)
- `LLM_PROVIDER`: Choose LLM provider: `groq`, `gemini`, or `custom`
- `GROQ_API_KEY`: Your Groq API key (if using Groq)
- `GEMINI_API_KEY`: Your Google Gemini API key (if using Gemini)
- `CUSTOM_LLM_*`: Custom LLM configuration (if using custom provider)

### **Model Configuration**
- **LLM Model**: `llama3-8b-8192` (Groq)
- **Embedding Model**: `all-MiniLM-L6-v2` (Sentence Transformers)
- **Temperature**: 0.1 (for consistent responses)

### **Limits and Controls**
- **Max Tool Calls**: 5 per query
- **Max Articles**: 5 per GNews query
- **Max Relevant Results**: 5 articles
- **Embedding Threshold**: 0.3 (30% similarity)

## 📊 Movie Database Categories

### **Generic Names (25 movies)**
- FRIDAY, HUMAN, THINK, LIGHT, WATER, FIRE, EARTH, AIR, SPACE, TIME
- LIFE, DEATH, LOVE, HOPE, DREAM, TRUTH, LIES, FREEDOM, JUSTICE
- POWER, MONEY, FAMILY, FRIEND, HOME, WORK

### **Indian Movies (4 movies)**
- PANCHAYAT, WATER, FIRE, EARTH

### **US Movies (26 movies)**
- DROP, TEACHER, BLOW, WEDNESDAY, and all generic names

## 🚨 Troubleshooting

### **Common Issues**

#### **1. Import Errors**
```bash
# Make sure you're in the project root
cd NewsIngestor

# Install dependencies
pip install -r requirements.txt

# Check Python version (3.11+ required)
python --version
```

#### **2. API Key Errors**
```bash
# Check .env file exists
ls -la .env

# Verify API keys are set
cat .env
```

#### **3. Embedding Issues**
```bash
# Recreate embeddings
# Use the "Recreate Embeddings" button in the web UI
# Or manually run:
python src/utils/embedding_checker.py
```

#### **4. GNews API Errors**
- **400 Error**: Query too long or invalid
- **401 Error**: Invalid API key
- **429 Error**: Rate limit exceeded
- **500 Error**: Server error, try again later

### **GNews API Best Practices**
- Use **short, focused queries** (4 words or less)
- **Avoid special characters** and quotes
- Use **movie titles with context** (e.g., "Title Review", "Title Cast")
- **Exact phrase matching** - GNews searches for exact word sequences

## 🔮 Future Enhancements

- [ ] **Multi-language Support**: Hindi, Spanish, French news
- [ ] **Advanced Filtering**: Date ranges, source filtering
- [ ] **Batch Processing**: Process multiple movies simultaneously
- [ ] **Export Features**: CSV, JSON export of results
- [ ] **User Accounts**: Save favorite movies and searches
- [ ] **Mobile App**: Native iOS/Android applications

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🙏 Acknowledgments

- **LangChain**: For the amazing agent framework
- **Groq**: For fast and reliable LLM access
- **GNews**: For comprehensive news API
- **Sentence Transformers**: For embedding capabilities

## 📞 Support

If you encounter any issues or have questions:

1. Check the troubleshooting section above
2. Review the error logs in the console
3. Open an issue on GitHub
4. Check the GNews API documentation: [https://docs.gnews.io/](https://docs.gnews.io/)

---

**🎬 Happy News Ingesting!** 🎬 