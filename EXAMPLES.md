# Example Usage Guide

This document provides practical examples of how to use the Chatbot Playwright Simulator.

## Prerequisites

1. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   playwright install
   ```

2. **Get Gemini API Key**:
   - Go to [Google AI Studio](https://makersuite.google.com/app/apikey)
   - Create a new API key
   - Set it as environment variable:
     ```bash
     set GEMINI_API_KEY=your_api_key_here
     ```

## Basic Examples

### 1. Test a Single Scenario

```bash
# Test invoice request scenario
python main.py --url https://example.com/chat --scenario invoice_request

# Test hotel questions with debug mode
python main.py --url https://chatbot.site.com --scenario hotel_questions --debug

# Test with custom API key
python main.py --url https://support.company.com/chat --scenario tour_questions --gemini-key YOUR_KEY
```

### 2. Run All Scenarios

```bash
# Run all scenarios on a chatbot
python main.py --url https://example.com/chat --all

# Run all scenarios in headless mode (faster)
python main.py --url https://example.com/chat --all --headless
```

### 3. List Available Scenarios

```bash
# See all available test scenarios
python main.py --list-scenarios
```

## Common Chatbot Platforms

### Generic Web Chatbots

Most web chatbots work with the default configuration:

```bash
python main.py --url https://your-website.com/chat --scenario invoice_request
```

### Custom Chatbot Interfaces

If the default selectors don't work, update `config.json`:

```json
{
  "selectors": {
    "common_input_selectors": [
      "#your-custom-input",
      ".your-chat-input-class",
      "[data-testid='chat-input']"
    ],
    "common_send_button_selectors": [
      "#your-send-button",
      ".your-send-class",
      "[aria-label='Send message']"
    ]
  }
}
```

## Real-World Examples

### E-commerce Support Chatbot

```bash
# Test customer service scenarios
python main.py --url https://shop.example.com/support --scenario credit_card_problem
python main.py --url https://shop.example.com/support --scenario reservation_cancellation_refund
```

### Travel Agency Chatbot

```bash
# Test travel-related scenarios
python main.py --url https://travel.example.com/chat --scenario tour_recommendation
python main.py --url https://travel.example.com/chat --scenario hotel_recommendation
python main.py --url https://travel.example.com/chat --scenario flight_change
```

### Information/FAQ Chatbot

```bash
# Test information queries
python main.py --url https://info.example.com/chat --scenario weather
python main.py --url https://info.example.com/chat --scenario places_to_visit
python main.py --url https://info.example.com/chat --scenario how_to_get_there
```

## Batch Testing Example

Create a batch script to test multiple scenarios:

```bash
@echo off
echo Testing customer service scenarios...

python main.py --url https://example.com/chat --scenario invoice_request --headless
timeout /t 10
python main.py --url https://example.com/chat --scenario credit_card_problem --headless
timeout /t 10
python main.py --url https://example.com/chat --scenario website_malfunction --headless

echo All tests completed!
```

## Configuration Examples

### High-Performance Testing

For fast automated testing:

```json
{
  "browser_settings": {
    "headless": true,
    "timeout": 15000
  },
  "chatbot_settings": {
    "message_wait_time": 2000,
    "typing_delay": 50,
    "response_timeout": 10000
  },
  "output_settings": {
    "save_screenshots": false
  }
}
```

### Detailed Debug Testing

For thorough analysis:

```json
{
  "browser_settings": {
    "headless": false,
    "timeout": 60000
  },
  "chatbot_settings": {
    "message_wait_time": 5000,
    "typing_delay": 200,
    "response_timeout": 30000
  },
  "output_settings": {
    "save_screenshots": true,
    "detailed_logging": true
  }
}
```

## Troubleshooting Examples

### Common Issues and Solutions

1. **Chatbot input not found**:
   ```bash
   # Use debug mode to see what's happening
   python main.py --url https://example.com/chat --scenario test --debug
   
   # Then update selectors in config.json
   ```

2. **Timeout issues**:
   ```bash
   # Increase timeouts for slow chatbots
   # Edit config.json browser_settings.timeout
   python main.py --url https://slow-chatbot.com --scenario test
   ```

3. **API rate limits**:
   ```bash
   # Add delays between tests
   python main.py --url https://example.com/chat --scenario test1
   timeout /t 30
   python main.py --url https://example.com/chat --scenario test2
   ```

## Output Analysis

### Checking Results

```bash
# View conversation files
type conversations\invoice_request_20250905_103000.json

# View batch reports
type results\batch_summary_20250905_103000.json

# Check screenshots
dir screenshots\
```

### Success Metrics

Look for these indicators in the results:

- `"success": true` - Test completed without errors
- `"total_score": 8.5` - High conversation quality score
- `"outcome_achieved": true` - Expected outcome was reached
- `"scenario_completed": true` - Full conversation completed

## Best Practices

1. **Start with one scenario** to test your setup
2. **Use debug mode** when testing new chatbots
3. **Check selectors** if the chatbot interface is unusual
4. **Monitor API usage** to avoid hitting limits
5. **Save successful configurations** for reuse
6. **Run tests during off-peak hours** to be respectful

## Advanced Usage

### Custom Scenario Creation

Add to `scenarios.json`:

```json
{
  "custom_support_test": {
    "id": "custom_support_test",
    "name": "Custom Support Test",
    "description": "Test custom support workflow",
    "initial_message": "I have a specific problem with...",
    "expected_outcome": "Issue is resolved or escalated properly",
    "max_turns": 8
  }
}
```

### Platform-Specific Configuration

Create different config files:

```bash
# Use custom config file
copy config.json config_platform_specific.json
# Edit config_platform_specific.json
# Then use with custom code modifications
```
