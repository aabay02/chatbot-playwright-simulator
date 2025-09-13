# Example Usage Guide

This document provides practical examples of how to use the Chatbot Playwright Simulator with its latest features including smart button detection and random scenario selection.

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

# Test with random scenario selection
python main.py --url https://chatbot.site.com --scenario "random" --persona demanding

# Test hotel questions with debug mode
python main.py --url https://chatbot.site.com --scenario hotel_questions --debug

# Test with custom API key and screenshots
python main.py --url https://support.company.com/chat --scenario tour_questions --gemini-key YOUR_KEY --screenshots
```

### 2. Smart Button Interaction Examples

The AI automatically handles various button types:

```bash
# AI will click KVKK consent buttons automatically
python main.py --url https://turkish-site.com/chat --scenario privacy_inquiry

# AI decides whether to click category buttons based on scenario
python main.py --url https://support.site.com --scenario weather_inquiry

# AI clicks action buttons when helpful for progress
python main.py --url https://booking.site.com --scenario hotel_reservation
```

### 3. Random Scenario Testing

```bash
# Random scenario with different personas
python main.py --url https://example.com/chat --scenario "random" --persona cooperative
python main.py --url https://example.com/chat --scenario "random" --persona confused
python main.py --url https://example.com/chat --scenario "random" --persona impatient
```

### 4. Run All Scenarios

```bash
# Run all 42+ scenarios on a chatbot
python main.py --url https://example.com/chat --all

# Run all scenarios in headless mode with screenshots
python main.py --url https://example.com/chat --all --headless --screenshots
```

### 5. List Available Scenarios

```bash
# See all 42+ available test scenarios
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

## Advanced Features

### Button Intelligence Examples

The AI automatically analyzes and interacts with buttons:

```bash
# Example: Turkish site with KVKK consent
python main.py --url https://turkish-site.com/chat --scenario general_inquiry --debug
# Expected: AI clicks "Evet" (Yes) button for KVKK consent

# Example: Category selection chatbot
python main.py --url https://support-site.com/chat --scenario weather_inquiry --debug
# Expected: AI clicks "Hava Durumu" (Weather) category button if available

# Example: Multi-step chatbot with action buttons
python main.py --url https://booking-site.com/chat --scenario hotel_reservation --debug
# Expected: AI clicks "Devam" (Continue) or "İlerle" (Proceed) buttons when helpful
```

### Random Scenario Testing

```bash
# Test with random scenarios for comprehensive coverage
for i in {1..10}; do
  python main.py --url https://example.com/chat --scenario "random" --persona cooperative --headless
  sleep 5
done

# Test different personas with random scenarios
python main.py --url https://support.site.com --scenario "random" --persona demanding --debug
python main.py --url https://support.site.com --scenario "random" --persona confused --debug
python main.py --url https://support.site.com --scenario "random" --persona impatient --debug
```

### Timeout and Performance Optimization

```bash
# For slow-loading sites, use increased timeouts
python main.py --url https://slow-site.com/chat --scenario invoice_request --debug
# The system now uses 30-second timeouts by default

# For faster testing, use headless mode
python main.py --url https://fast-site.com/chat --all --headless --screenshots
```

## Real-World Examples

### Turkish E-commerce with KVKK Consent

```bash
# AI handles Turkish privacy consent automatically
python main.py --url https://turkish-ecommerce.com/chat --scenario "random" --persona cooperative

# Debug mode shows button detection process
python main.py --url https://turkish-site.com/destek --scenario invoice_request --debug
```

### International Travel Agency

```bash
# Test travel scenarios with category buttons
python main.py --url https://travel.example.com/chat --scenario tour_recommendation --debug
python main.py --url https://travel.example.com/chat --scenario hotel_recommendation --screenshots

# Random testing for comprehensive coverage
python main.py --url https://travel.example.com/chat --scenario "random" --persona demanding
```

### Multi-language Support Chatbot

```bash
# Test with different persona types on international sites
python main.py --url https://support.international.com/en --scenario "random" --persona cooperative
python main.py --url https://support.international.com/tr --scenario "random" --persona confused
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
