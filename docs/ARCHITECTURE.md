# Architecture Documentation

## System Overview

The Chatbot Playwright Simulator is a modern, AI-powered testing framework with advanced button intelligence and autonomous decision-making capabilities. The architecture emphasizes modularity, extensibility, and intelligent automation.

## Enhanced Component Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        Main Application                      │
│                         (main.py)                          │
│                 • CLI Interface                             │
│                 • Random Scenario Selection                 │
│                 • Batch Processing                          │
└─────────────────────┬───────────────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────────┐
│                    Core Components                          │
├─────────────────────┬───────────────────┬───────────────────┤
│   Configuration     │  Scenario Loader  │   Result Manager  │
│    (config.py)      │    (main.py)      │    (main.py)      │
│  • 30s Timeouts     │  • 42+ Scenarios  │  • JSON Reports   │
│  • Smart Defaults   │  • Random Select  │  • Performance    │
└─────────────────────┴───────────────────┴───────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────────┐
│                 Simulation Engine                           │
├─────────────────────┬───────────────────────────────────────┤
│ Playwright Simulator│         AI Intelligence               │
│ (playwright_        │    (playwright_simulator.py)         │
│  simulator.py)      │                                       │
│ • Button Detection  │  • Smart Decision Making             │
│ • Universal Compat  │  • Autonomous Conversations          │
│ • 30s Page Timeout  │  • Context-Aware Responses           │
└─────────────────────┴───────────────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────────┐
│            AI-Powered Analysis Layer                        │
├─────────────────────┬───────────────────────────────────────┤
│   HTML Analyzer     │         Persona Manager               │
│(ai_html_analyzer.py)│      (persona_manager.py)             │
│ • Button Detection  │  • 4 Personality Types               │
│ • Chat Extraction   │  • Behavioral Patterns               │
│ • Content Analysis  │  • Dynamic Responses                 │
└─────────────────────┴───────────────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────────┐
│                Analysis & Reporting                         │
│             (conversation_analyzer.py)                     │
│          • Quality Assessment                               │
│          • Performance Metrics                             │
│          • Multi-language Support                          │
└─────────────────────────────────────────────────────────────┘
```

## Enhanced Core Components

### 1. AI Intelligence Layer

**AI HTML Analyzer (`ai_html_analyzer.py`)**:
- **Button Intelligence**: Automatically detects and categorizes clickable elements
- **Content Extraction**: AI-powered conversation parsing from HTML
- **Context Analysis**: Provides button recommendations to AI decision maker

**AI Conversation Manager**:
- **Smart Prompt Engineering**: Context-aware response generation
- **Button Decision Logic**: Autonomous choices between clicking vs typing
- **Fallback Handling**: Graceful failure recovery without manual mappings

### 2. Enhanced Playwright Simulator (`playwright_simulator.py`)

**New Capabilities**:
- **Universal Button Detection**: Multi-strategy element detection with 4 fallback approaches
- **Intelligent Timeout Management**: 30-second page loads, 5-second button clicks
- **Autonomous Decision Making**: AI decides optimal interaction method per context
- **Enhanced Error Recovery**: Simplified failure handling with AI autonomy

**Button Detection Strategies**:
1. **Playwright get_by_text()**: Most reliable text-based detection
2. **CSS Selectors**: Comprehensive attribute and class-based matching  
3. **XPath Queries**: Flexible content-based element finding
4. **Fallback Element Scanning**: Last-resort clickable element detection

### 3. Persona Management (`persona_manager.py`)

**Enhanced Persona System**:
- **4 Distinct Personalities**: Cooperative, Demanding, Confused, Impatient
- **Dynamic Behavior Patterns**: Contextual response variations
- **Natural Conversation Endings**: Persona-specific termination logic
- **Adaptive Communication**: Persona-driven interaction styles

## Enhanced Data Flow

```
1. User Input (CLI Args) → Configuration Loading → Random Scenario Selection
                         ↓
2. Scenario Loading → Persona Assignment → AI Context Preparation
                         ↓
3. Browser Initialization → Page Navigation → Button Analysis
                         ↓
4. AI Decision Engine → Button vs Text Choice → Action Execution
                         ↓
5. Response Capture → Context Update → Conversation Continuation
                         ↓
6. Autonomous Ending → Analysis Generation → Result Output
```

## Advanced AI Decision Making

### Button Intelligence Pipeline

```
HTML Page Content → AI HTML Analyzer → Button Categorization
                                    ↓
Button Options + Scenario Context → AI Decision Engine → Action Choice
                                    ↓
Button Click Attempt → Success/Failure → Autonomous Fallback
```

### AI Decision Categories

1. **KVKK/Privacy Consent**: Always approve ("Evet", "Kabul", "Onay")
2. **Category Selection**: Click if relevant to current scenario
3. **Action Buttons**: Click if advances conversation ("Devam", "İlerle") 
4. **Contact/Support**: Click if persona needs human assistance
5. **Fallback to Text**: When unsure or button click fails

## Enhanced Design Patterns

### 1. AI Strategy Pattern
- **Button Detection Strategy**: Multi-approach element finding
- **Decision Making Strategy**: Context-aware action selection
- **Fallback Strategy**: Graceful failure handling without manual mapping

### 2. Autonomous Agent Pattern
- **Self-Healing**: AI decides next action when operations fail
- **Context Awareness**: Decisions based on page content and scenario goals
- **Adaptive Behavior**: Changes approach based on chatbot interface

### 3. Intelligent Retry Pattern
- **Progressive Timeouts**: 30s page loads, 5s button operations
- **Multiple Detection Methods**: Text, CSS, XPath, fallback scanning
- **Automatic Recovery**: Continues conversation despite button failures

## Performance Enhancements

### 1. Timeout Optimization
- **Page Navigation**: Increased to 30 seconds for slow sites
- **Button Detection**: 5-second timeout with 10 retry attempts
- **Response Waiting**: 30-second bot response timeout

### 2. AI Efficiency
- **Button Analysis**: Only performed when necessary
- **Context Optimization**: Relevant button info added to AI prompts
- **Decision Caching**: Reuse button analysis within conversation

### 3. Error Recovery
- **Simplified Fallback**: No complex mapping, let AI decide
- **Autonomous Continuation**: System continues despite individual failures
- **Graceful Degradation**: Always attempts to complete conversation

## Extensibility Points

### 1. New Chatbot Platforms
- Add custom selector strategies
- Implement platform-specific message handlers
- Create platform-specific configuration profiles

### 2. Additional AI Providers
- Abstract AI interface in `AIConversationManager`
- Plugin-based AI provider system
- Custom prompt engineering strategies

### 3. Analysis Enhancements
- Custom scoring algorithms
- Additional metrics collection
- Multi-modal analysis (image, voice)

### 4. Output Formats
- Custom report generators
- Integration with external systems
- Real-time monitoring dashboards

## Performance Considerations

### 1. Browser Resource Management
- Efficient browser lifecycle management
- Memory usage optimization
- Parallel execution strategies

### 2. AI API Optimization
- Request batching and caching
- Rate limiting compliance
- Fallback mechanisms

### 3. Storage Efficiency
- Compressed screenshot storage
- Incremental result writing
- Cleanup and archival strategies

## Security Considerations

### 1. API Key Management
- Environment variable usage
- Key rotation support
- Secure storage recommendations

### 2. Web Scraping Ethics
- Rate limiting implementation
- robots.txt compliance
- Terms of service awareness

### 3. Data Privacy
- PII detection and masking
- Secure result storage
- GDPR compliance considerations

## Testing Strategy

### 1. Unit Testing
- Component isolation testing
- Mock-based AI testing
- Configuration validation testing

### 2. Integration Testing
- End-to-end workflow testing
- Browser automation testing
- API integration testing

### 3. Performance Testing
- Load testing with multiple scenarios
- Memory usage profiling
- Response time measurement

## Deployment Considerations

### 1. Environment Setup
- Docker containerization support
- CI/CD pipeline integration
- Cross-platform compatibility

### 2. Scaling
- Horizontal scaling strategies
- Distributed execution support
- Resource monitoring

### 3. Monitoring
- Application health checks
- Performance metrics collection
- Error rate monitoring
