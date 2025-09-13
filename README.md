# 🤖 Chatbot Playwright Simulator

An AI-powered, universal web-based chatbot testing framework that uses Playwright browser automation and Google Gemini AI to simulate realistic conversations with any web chatbot interface.

## 🎯 Purpose

This tool replaces WebSocket-specific chatbot simulators with a **universal solution** that can work with any web-based chatbot by automating browser interactions. It's designed to test chatbot functionality, response quality, and user experience across different platforms.

## ✨ Key Features

- **🌐 Universal Compatibility**: Works with any web-based chatbot interface
- **🧠 AI-Powered Conversations**: Uses Google Gemini AI to generate realistic user responses
- **🎭 Multiple Personas**: 4 different user personalities (cooperative, demanding, confused, impatient)
- **🔘 Smart Button Detection**: AI intelligently detects and clicks buttons (KVKK consent, categories, actions)
- **🎲 Random Scenario Selection**: Use `--scenario "random"` to randomly select test scenarios
- **🤖 Autonomous AI Decisions**: AI decides whether to click buttons or send text messages
- **🔧 Browser Automation**: Powered by Playwright for reliable web interaction
- **📊 Comprehensive Analysis**: Detailed conversation quality analysis and metrics
- **📸 Screenshot Capture**: Visual documentation of test interactions
- **⚙️ Flexible Configuration**: Customizable selectors and settings for different platforms
- **📝 Multiple Scenarios**: 42+ pre-built test scenarios covering common use cases
- **🚀 Batch Testing**: Run multiple scenarios automatically
- **📋 Detailed Reporting**: JSON reports with conversation analysis and metrics
- **🎯 Message Grouping**: Automatically groups multiple bot messages into single responses

## 🛠️ Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/aabay02/chatbot-playwright-simulator.git
   cd chatbot-playwright-simulator
   ```

2. **Install Python dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Install Playwright browsers**
   ```bash
   playwright install
   ```

4. **Set up Gemini API key**
   ```bash
   # Option 1: Environment variable
   set GEMINI_API_KEY=your_gemini_api_key_here
   
   # Option 2: Use --gemini-key parameter when running
   ```

## 🚀 Quick Start

### Basic Usage

```bash
# Test a single scenario
python main.py --url https://example.com/chat --scenario invoice_request

# Use random scenario selection
python main.py --url https://chatbot.site.com --scenario "random" --persona impatient

# Run all scenarios
python main.py --url https://chatbot.site.com --all

# Run with custom API key and debug mode
python main.py --url https://support.company.com/chat --scenario tour_questions --gemini-key YOUR_API_KEY --debug

# Run in headless mode (no browser window)
python main.py --url https://example.com/chat --all --headless --screenshots
```

### List Available Scenarios

```bash
python main.py --list-scenarios
```

### Debug Mode

```bash
python main.py --url https://example.com/chat --scenario hotel_questions --debug
```

## 📋 Available Scenarios

The simulator includes 42+ pre-built test scenarios covering various chatbot interactions:

- **Customer Service**: Invoice requests, reservations, cancellations, refunds
- **Travel & Tourism**: Tour bookings, hotel recommendations, travel information
- **Technical Support**: Payment issues, website problems, technical assistance  
- **Information Requests**: Weather, locations, cultural information
- **E-commerce**: Product inquiries, shipping, returns, promotions
- **General Inquiries**: FAQs, policies, general assistance

### Special Features:
- **Random Selection**: Use `--scenario "random"` to randomly pick from all available scenarios
- **Persona Matching**: Each scenario works with all 4 persona types (cooperative, demanding, confused, impatient)
- **Button Intelligence**: AI automatically handles KVKK consent, category selection, and action buttons

See `scenarios.json` for the complete list of available scenarios.

## ⚙️ Configuration

### Browser Settings

Edit `config.json` to customize browser behavior:

```json
{
  "browser_settings": {
    "headless": false,
    "timeout": 30000,
    "viewport": {
      "width": 1280,
      "height": 720
    }
  }
}
```

### Chatbot Interface Selectors

Customize CSS selectors for different chatbot platforms:

```json
{
  "selectors": {
    "common_input_selectors": [
      "input[type='text']",
      "textarea",
      "[contenteditable='true']",
      ".chat-input"
    ],
    "common_send_button_selectors": [
      "button[type='submit']",
      ".send-button",
      "#send"
    ]
  }
}
```

## 📊 Output and Results

### Conversation Files
- **Location**: `conversations/` directory
- **Format**: JSON with complete conversation history
- **Naming**: `{scenario_id}_{timestamp}.json`

### Batch Reports
- **Location**: `results/` directory
- **Format**: JSON with summary statistics
- **Content**: Success rates, execution times, error details

### Screenshots
- **Location**: `screenshots/` directory
- **Format**: PNG images of key interaction moments
- **Naming**: Sequential with turn information

### Example Output Structure

```json
{
  "scenario_id": "invoice_request",
  "scenario_name": "Invoice Request",
  "url": "https://example.com/chat",
  "timestamp": "2025-01-15T10:30:00",
  "success": true,
  "conversation": [
    {
      "MESSAGE_ID": "uuid-1234",
      "MESSAGE_CONTENT": "Hello, can I get an invoice?",
      "MESSAGE_DATE": "2025-01-15T10:30:05",
      "SEND_BY": "CLIENT"
    }
  ],
  "analysis": {
    "overall_assessment": {
      "total_score": 8.5,
      "success_status": "SUCCESS"
    }
  },
  "metadata": {
    "total_messages": 12,
    "duration_seconds": 45.2,
    "connection_type": "browser"
  }
}
```

## 🔧 Advanced Usage

### Custom Scenarios

Add new scenarios to `scenarios.json`:

```json
{
  "custom_scenario": {
    "id": "custom_scenario",
    "name": "Custom Test Scenario",
    "description": "Description of what this scenario tests",
    "initial_message": "Hello, I need help with...",
    "expected_outcome": "Expected result of the conversation",
    "max_turns": 10
  }
}
```

### Platform-Specific Configuration

For specific chatbot platforms, you may need to adjust selectors in `config.json`:

```json
{
  "selectors": {
    "platform_name_input_selectors": [
      ".platform-specific-input",
      "#chat-message-input"
    ],
    "platform_name_send_selectors": [
      ".platform-send-btn",
      "[data-testid='send-button']"
    ]
  }
}
```

## 🤖 AI Configuration

The simulator uses Google Gemini for intelligent conversation generation. You can adjust AI behavior in `config.json`:

```json
{
  "ai_settings": {
    "model_name": "gemini-2.0-flash",
    "max_conversation_turns": 15,
    "response_timeout": 30,
    "temperature": 0.7
  },
  "browser_settings": {
    "headless": false,
    "timeout": 30000,
    "viewport": {
      "width": 1366,
      "height": 768
    }
  },
  "chatbot_settings": {
    "message_wait_time": 3000,
    "typing_delay": 100,
    "element_timeout": 10000,
    "response_timeout": 30000,
    "max_retries": 2
  }
}
```

### Button Detection and AI Intelligence

The system includes advanced button detection capabilities:

- **KVKK/Privacy Consent**: Automatically clicks "Evet", "Kabul", "Onay", "Accept" buttons
- **Category Selection**: AI decides whether to click category buttons based on scenario relevance
- **Action Buttons**: Clicks progress buttons like "Devam", "İlerle", "Başla" when beneficial
- **Fallback Intelligence**: If button clicks fail, AI continues with text responses

### AI Decision Making

The AI uses smart prompt engineering to:
- Analyze available buttons on the page
- Decide whether clicking or typing is more appropriate
- Handle failed button clicks gracefully
- Maintain conversation flow regardless of interface changes

## 🚨 Troubleshooting

### Common Issues

1. **Browser fails to launch**
   ```bash
   # Reinstall Playwright browsers
   playwright install --force
   ```

2. **Cannot find chat input**
   - Check and update input selectors in `config.json`
   - Use browser developer tools to identify correct selectors
   - Enable debug mode to see detailed logs

3. **Gemini API errors**
   - Verify your API key is correct
   - Check your Gemini API quota and limits
   - Ensure you have access to the specified model

4. **Timeout issues**
   - Increase timeout values in `config.json`
   - Check if the chatbot website is responsive
   - Consider running with `--headless` for better performance

### Debug Mode

Enable detailed logging to troubleshoot issues:

```bash
python main.py --url https://example.com/chat --scenario test --debug
```

## 📈 Performance Tips

1. **Use headless mode** for faster execution in production
2. **Adjust timeouts** based on chatbot response times
3. **Run scenarios sequentially** to avoid overwhelming servers
4. **Monitor API usage** for Gemini calls
5. **Clean up old screenshots** to save disk space

## 🔒 Security and Ethics

- **Respect robots.txt** and website terms of service
- **Rate limit your requests** to avoid overwhelming servers
- **Secure your API keys** and don't commit them to version control
- **Use responsibly** for testing your own chatbots or with explicit permission

## 📄 License

This project is intended for educational and testing purposes. Please ensure you have permission to test the chatbot interfaces you target.

## 🤝 Contributing

Feel free to contribute by:
- Adding new test scenarios
- Improving chatbot interface detection
- Enhancing conversation analysis
- Adding support for new platforms
- Improving documentation

## 📞 Support

For issues and questions:
1. Check the troubleshooting section
2. Review the debug logs
3. Ensure all dependencies are correctly installed
4. Verify your configuration matches your target platform
