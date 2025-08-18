# LLM Provider Configuration Guide

This guide explains how to configure different LLM providers for the News Ingestor application using environment variables.

## Quick Start

1. Copy the example below to your `.env` file
2. Set `LLM_PROVIDER` to your preferred provider
3. Add the corresponding API keys
4. Restart the application

## Environment Variables

### Required Variables
```bash
# GNews API Key (always required for news fetching)
GNEWS_API_KEY=your_gnews_api_key_here

# LLM Provider Selection
LLM_PROVIDER=groq  # Options: "groq", "gemini", "custom"
```

### Provider-Specific Configuration

#### 1. Groq (Default)
```bash
LLM_PROVIDER=groq
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=llama3-8b-8192  # Optional: override default model
```

**Features:**
- Fast inference with Llama models
- Good for relevance checking and summarization
- Reliable API with good documentation

#### 2. Google Gemini
```bash
LLM_PROVIDER=gemini
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-pro  # Optional: override default model
```

**Features:**
- Advanced reasoning capabilities
- Good for complex analysis tasks
- Competitive pricing

#### 3. Custom LLM Provider
```bash
LLM_PROVIDER=custom
CUSTOM_LLM_API_KEY=your_custom_llm_api_key_here
CUSTOM_LLM_BASE_URL=https://api.your-llm-provider.com/v1/chat/completions
CUSTOM_LLM_MODEL=your-model-name
CUSTOM_LLM_AUTH_TYPE=Bearer  # Options: "Bearer", "API_KEY", or custom
CUSTOM_LLM_HEADERS={"X-Custom-Header": "value"}  # Optional: additional headers
```

**Features:**
- Support for any OpenAI-compatible API
- Flexible authentication methods
- Custom header support

## Configuration Examples

### Example 1: Using Groq
```bash
# .env file
GNEWS_API_KEY=gnews_123456789
LLM_PROVIDER=groq
GROQ_API_KEY=gsk_abc123def456
```

### Example 2: Using Gemini
```bash
# .env file
GNEWS_API_KEY=gnews_123456789
LLM_PROVIDER=gemini
GEMINI_API_KEY=AIzaSyC_abc123def456
```

### Example 3: Using Custom Provider (e.g., OpenAI)
```bash
# .env file
GNEWS_API_KEY=gnews_123456789
LLM_PROVIDER=custom
CUSTOM_LLM_API_KEY=sk-abc123def456
CUSTOM_LLM_BASE_URL=https://api.openai.com/v1/chat/completions
CUSTOM_LLM_MODEL=gpt-3.5-turbo
CUSTOM_LLM_AUTH_TYPE=Bearer
```

### Example 4: Using Custom Provider with API Key Header
```bash
# .env file
GNEWS_API_KEY=gnews_123456789
LLM_PROVIDER=custom
CUSTOM_LLM_API_KEY=your_api_key_here
CUSTOM_LLM_BASE_URL=https://api.example.com/v1/chat/completions
CUSTOM_LLM_MODEL=example-model
CUSTOM_LLM_AUTH_TYPE=API_KEY
```

## API Key Sources

### GNews API
- **Website**: https://gnews.io/
- **Pricing**: Free tier available (100 requests/day)
- **Use Case**: News article fetching

### Groq API
- **Website**: https://console.groq.com/
- **Pricing**: Pay-per-token model
- **Use Case**: Fast inference with Llama models

### Google Gemini API
- **Website**: https://makersuite.google.com/app/apikey
- **Pricing**: Generous free tier
- **Use Case**: Advanced reasoning and analysis

## Switching Providers

To switch between LLM providers:

1. **Update your `.env` file** with the new `LLM_PROVIDER` value
2. **Add the corresponding API keys**
3. **Restart the application**

The application will automatically detect and use the new provider.

## Verification

After configuration, you can verify the setup:

1. **Check the navbar** - You should see an LLM status badge
2. **API endpoint** - Visit `/api/llm/status` to see provider information
3. **Console logs** - Check application startup logs for provider detection

## Troubleshooting

### Common Issues

1. **"LLM not configured" error**
   - Check that `LLM_PROVIDER` is set correctly
   - Verify the corresponding API key is present
   - Ensure the API key is valid

2. **"API error" responses**
   - Verify API key permissions
   - Check rate limits
   - Ensure the API endpoint is accessible

3. **Provider not switching**
   - Restart the application after changing `.env`
   - Check for typos in environment variable names
   - Verify the provider name is lowercase

### Debug Mode

Enable debug logging by setting:
```bash
FLASK_DEBUG=1
```

This will show detailed information about LLM provider selection and API calls.

## Advanced Configuration

### Custom Headers
For providers requiring custom headers:
```bash
CUSTOM_LLM_HEADERS={"X-Organization": "your-org", "X-Project": "your-project"}
```

### Model Overrides
Override default models for any provider:
```bash
GROQ_MODEL=llama3-70b-8192
GEMINI_MODEL=gemini-pro-vision
CUSTOM_LLM_MODEL=gpt-4
```

### Authentication Types
Custom authentication methods:
```bash
CUSTOM_LLM_AUTH_TYPE=Bearer     # Bearer token
CUSTOM_LLM_AUTH_TYPE=API_KEY    # X-API-Key header
CUSTOM_LLM_AUTH_TYPE=custom     # Use as-is
```

## Best Practices

1. **Environment Variables**: Never commit API keys to version control
2. **Provider Selection**: Choose based on your use case and budget
3. **Fallback**: The system gracefully falls back to basic functionality if LLM is unavailable
4. **Monitoring**: Check provider status regularly via the API endpoint
5. **Testing**: Test with small queries before running large batches

## Support

For issues with specific LLM providers:
- **Groq**: https://console.groq.com/docs
- **Gemini**: https://ai.google.dev/docs
- **Custom**: Refer to your provider's documentation

For application-specific issues, check the console logs and API status endpoints.
