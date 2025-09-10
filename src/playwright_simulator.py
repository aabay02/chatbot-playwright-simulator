"""Playwright-based Chatbot Simulator - Universal Web Chatbot Testing."""

import asyncio
import json
import logging
import uuid
import re
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

import google.generativeai as genai
from playwright.async_api import Browser, BrowserContext, Page, Playwright, async_playwright

try:
    from .persona_manager import PersonaManager, PersonaType
    from .ai_html_analyzer import AIHTMLAnalyzer
except ImportError:
    from persona_manager import PersonaManager, PersonaType
    from ai_html_analyzer import AIHTMLAnalyzer

logger = logging.getLogger(__name__)


@dataclass
class Message:
    """Message data structure for conversation tracking."""
    id: str
    timestamp: datetime
    sender: str  # 'user' or 'bot'
    content: str
    screenshot_path: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert message to dictionary format.
        
        Returns:
            Message dictionary with ISO formatted timestamp.
        """
        return {
            **asdict(self),
            'timestamp': self.timestamp.isoformat()
        }


class AIConversationManager:
    """AI conversation management using Google Gemini."""
    
    def __init__(self, api_key: str, model_name: str = "gemini-2.0-flash"):
        """Initialize AI conversation manager.
        
        Args:
            api_key: Google Gemini API key.
            model_name: Gemini model name to use.
        """
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel(model_name)
        self.persona_manager = PersonaManager()
        logger.info("AI conversation manager initialized with model: %s", model_name)
    
    async def generate_user_response(
        self, 
        scenario: Dict[str, Any], 
        messages: List[Message],
        persona_type: str,
        page_content: Optional[str] = None
    ) -> Optional[str]:
        """Generate contextual user response using AI.
        
        Args:
            scenario: Test scenario configuration.
            messages: Conversation history.
            persona_type: User persona type for response style.
            page_content: Current page content for context.
            
        Returns:
            Generated user message or None if conversation should end.
        """
        try:
            if not messages:
                return scenario.get('initial_message', 'Hello')
            
            # Get recent conversation history
            recent_messages = messages[-6:]  # Last 6 messages for context
            
            # Format conversation history
            history = []
            for msg in recent_messages:
                sender = "USER" if msg.sender == 'user' else "BOT"
                history.append(f"{sender}: {msg.content}")
            
            history_text = "\n".join(history)
            
            # Convert persona_type string to PersonaType enum
            try:
                if isinstance(persona_type, str):
                    persona_enum = PersonaType(persona_type.lower())
                else:
                    persona_enum = persona_type
            except ValueError:
                persona_enum = PersonaType.COOPERATIVE
            
            # Get persona-specific prompt
            persona_prompt = self.persona_manager.get_response_style_prompt(
                persona_enum, 
                scenario['description']
            )
            
            # Create integrated prompt with persona behavior
            prompt = f"""You are simulating a realistic user in a chatbot conversation. Follow your PERSONA behavior strictly.

SCENARIO CONTEXT:
- Test Name: {scenario['name']}
- Description: {scenario['description']}
- Expected Outcome: {scenario['expected_outcome']}

CONVERSATION HISTORY:
{history_text}

{persona_prompt}

CRITICAL INSTRUCTIONS - READ CAREFULLY:

🔸 KVKK/CONSENT HANDLING:
- If bot shows KVKK text, links, or privacy policy: Respond with "Anladım" or "Tamam" 
- If bot shows buttons for consent ignore them

🔸 LOGICAL CONVERSATION FLOW:
1. FIRST: Handle any KVKK/consent if present
2. THEN: Proceed with actual scenario questions according to your PERSONA
3. ANALYZE: What did the bot actually say? Don't respond to imaginary content
4. RESPOND according to your PERSONA STYLE: Only respond to what the bot actually said or asked

🔸 BUTTON INTERACTIONS:
- IGNORE all button texts in your responses 
- Don't reference buttons directly (like "KVKK metnini okudum" buttons)
- Respond to the INTENT behind buttons verbally

🔸 INFORMATION REQUESTS:
- IF BOT ASKS FOR INFORMATION (name, phone, email): Provide realistic fake info
- IF BOT ASKS A QUESTION: Answer according to your PERSONA STYLE  
- STAY ON TOPIC: Keep responses related to current conversation

🔸 SCENARIO PROGRESSION - PERSONA-DEPENDENT:
- Explain your problem according to your PERSONA COMMUNICATION STYLE
- Continue conversation based on your PERSONA PATIENCE LEVEL
- Follow-up questions: Only if your PERSONA allows it
- If bot gives SAME/SIMILAR answer twice: React according to your PERSONA
- If bot says "I can't help": React according to your PERSONA TOLERANCE LEVEL

🔸 SMART CONVERSATION MANAGEMENT - PERSONA-DRIVEN:
- ANALYZE: Has bot been repeating same message/response multiple times?
- React to repetition according to your PERSONA PATIENCE LEVEL
- If bot says "I can't help" multiple times: Follow your PERSONA escalation behavior
- Conversation length limits: Follow your PERSONA PATIENCE LEVEL guidelines
- PRIORITY: Follow your PERSONA behavior over generic rules
- BE SMART: Recognize when to end based on your PERSONA TYPE
- DON'T REPEAT yourself unless your PERSONA allows it

🔸 ENDING CONVERSATION - PERSONA-SPECIFIC:
- End conversation when your persona-specific criteria are met or bot is repeating
- COOPERATIVE: Continue until FULLY satisfied and problem completely resolved or bot repeats
- DEMANDING: Push for perfect results, don't settle for partial answers
- CONFUSED: Ask clarifying questions, don't give up easily
- IMPATIENT: Express frustration but keep trying for quick solutions
- End conversation based on your PERSONA SATISFACTION CRITERIA or if bot is stuck/repeating
- Use ending phrases that match your PERSONA STYLE
- Follow your PERSONA conversation length preferences 

RESPONSE RULES:
- If conversation should end: respond with "CONVERSATION_END [your final message]"
- Same language as the bot
- Text responses only (ignore buttons/UI elements)
- Be PERSONA-CONSISTENT in tone and approach
- Follow your PERSONA response patterns and behaviors
- ALWAYS mention your specific scenario problem when bot asks how to help

CONTEXT ANALYSIS:
- Last bot message: {recent_messages[-1].content[:200] if recent_messages else 'No messages'}
- What is the bot expecting from me right now?
- How does this relate to my scenario goal: {scenario['expected_outcome']}
- My problem: {scenario['description']}
- Full conversation so far: {history_text}

CRITICAL SELF-ANALYSIS:
- Am I repeating the same request over and over?
- Has the bot given me the same answer multiple times?
- Is this conversation making any progress toward my goal?
- Have I already tried this approach before?

SMART CONVERSATION MANAGEMENT:
- CRITICAL: Analyze if bot is giving repetitive answers or stuck in a loop
- If bot keeps saying same thing 2+ times, try different approach immediately
- If conversation is not progressing toward your goal for 4+ turns, end it naturally
- Be intelligent about when to persist vs when to end conversation
- PRIORITY: Efficiency over persistence - don't waste time on stuck conversations
- If bot shows signs of being broken/looping(give 3 chances): End with "CONVERSATION_END"
- If YOU are repeating yourself: Change approach or end conversation

🚨 LOOP DETECTION - IMMEDIATE ACTION:
- Count identical/similar bot responses in recent history
- NEVER allow endless loops - be smarter than the bot

CONVERSATION INTELLIGENCE:
- If bot cannot help with your main request: Ask for alternatives
- If bot keeps asking for info: Try different phrasing
- If bot redirects repeatedly: End conversation efficiently
- DON'T be a broken record - adapt your strategy

YOUR SCENARIO PROBLEM TO DISCUSS: {scenario['description']}

USER RESPONSE:"""
            
            # Generate response using Gemini
            response = await asyncio.to_thread(self.model.generate_content, prompt)
            response_text = response.text.strip()
            
            logger.info("AI generated user response: %s", response_text[:100])
            return response_text
            
        except Exception as e:
            logger.error("AI user response generation error: %s", e)
            return None


class PlaywrightChatbotSimulator:
    """Playwright-based chatbot simulator for universal web chatbot testing."""
    
    def __init__(self, config: Dict[str, Any], gemini_api_key: str):
        """Initialize Playwright chatbot simulator.
        
        Args:
            config: Configuration dictionary.
            gemini_api_key: Google Gemini API key.
        """
        self.config = config
        self.ai_manager = AIConversationManager(
            gemini_api_key, 
            config.get('ai_settings', {}).get('model_name', 'gemini-2.0-flash')
        )
        
        # AI HTML Analyzer for intelligent element detection
        self.ai_html_analyzer = AIHTMLAnalyzer(
            gemini_api_key,
            config.get('ai_settings', {}).get('model_name', 'gemini-2.0-flash')
        )
        
        # Browser and page instances
        self.playwright: Optional[Playwright] = None
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None
        
        # Element selectors from config (fallback for AI)
        self.input_selectors = config.get('selectors', {}).get('common_input_selectors', [])
        self.message_selectors = config.get('selectors', {}).get('common_message_selectors', [])
        
        # AI-enhanced tracking
        self._ai_detected_selectors = {}
        
        # Screenshot counter for unique filenames
        self._screenshot_counter = 0
        
        logger.info("Playwright chatbot simulator initialized with AI HTML analysis")
    
    async def simulate_conversation(
        self, 
        scenario: Dict[str, Any], 
        url: str,
        persona_type: str = "cooperative"
    ) -> Dict[str, Any]:
        """Simulate conversation with web-based chatbot using Playwright.
        
        Args:
            scenario: Test scenario configuration.
            url: Target chatbot URL.
            persona_type: User persona type for conversation style.
            
        Returns:
            Simulation results dictionary.
        """
        messages = []
        start_time = datetime.now()
        
        try:
            logger.info("Starting conversation simulation: %s", scenario['name'])
            logger.info("Target URL: %s", url)
            
            # Initialize browser
            await self._initialize_browser()
            
            # Navigate to chatbot URL
            await self._navigate_to_url(url)
            
            # Prepare chat interface (detect direct chat or find chat button)
            if not await self._prepare_chat_interface():
                raise Exception("Chatbot interface not accessible")
            
            # Take initial screenshot
            if self.config.get('output_settings', {}).get('save_screenshots', True):
                await self._take_screenshot("initial_page")
            
            # Wait for initial bot messages
            await asyncio.sleep(3)
            initial_bot_messages = await self._collect_bot_messages(0)
            total_message_count = len(initial_bot_messages)
            
            if initial_bot_messages:
                # Group initial messages as a single welcome message
                combined_initial = "\n---\n".join(initial_bot_messages)
                messages.append(Message(
                    id=str(uuid.uuid4()),
                    timestamp=datetime.now(),
                    sender='bot',
                    content=combined_initial
                ))
                logger.info("Initial bot messages grouped: %d parts", len(initial_bot_messages))
            
            # Conversation loop - AI controlled
            turn = 0
            max_turns = 12  # Reasonable limit for focused testing
            
            while turn < max_turns:
                turn += 1
                logger.info("Conversation turn %d/%d", turn, max_turns)
                
                # Get page content for AI context
                page_content = await self._get_page_text_content()
                
                # Generate user response with persona
                user_message = await self.ai_manager.generate_user_response(
                    scenario, messages, persona_type, page_content
                )
                
                # Let AI decide whether to continue or end conversation
                if not user_message or "CONVERSATION_END" in (user_message or "").upper():
                    if user_message and "CONVERSATION_END" in user_message.upper():
                        # Clean the message by removing the marker
                        clean_message = user_message.replace("CONVERSATION_END", "").strip()
                        if clean_message:
                            # Send final message
                            if await self._send_message(clean_message):
                                messages.append(Message(
                                    id=str(uuid.uuid4()),
                                    timestamp=datetime.now(),
                                    sender='user',
                                    content=clean_message
                                ))
                                # Wait for final bot response
                                await asyncio.sleep(2)
                                final_responses = await self._collect_bot_messages(total_message_count)
                                total_message_count += len(final_responses)
                                for response in final_responses:
                                    clean_response = self._clean_message_text(response)
                                    if clean_response:
                                        messages.append(Message(
                                            id=str(uuid.uuid4()),
                                            timestamp=datetime.now(),
                                            sender='bot',
                                            content=clean_response
                                        ))
                        logger.info("AI decided to end conversation")
                    else:
                        logger.info("AI generated no response, ending conversation")
                    break
                
                # Send user message
                message_sent = await self._send_message(user_message)
                if message_sent:
                    messages.append(Message(
                        id=str(uuid.uuid4()),
                        timestamp=datetime.now(),
                        sender='user',
                        content=user_message
                    ))
                    logger.info("User message sent: %s", user_message)
                    
                    # Take screenshot after sending message
                    if self.config.get('output_settings', {}).get('save_screenshots', True):
                        await self._take_screenshot(f"turn_{turn + 1}_sent")
                    
                    # Wait for bot response
                    response_timeout = self.config.get('chatbot_settings', {}).get('response_timeout', 15000)
                    await asyncio.sleep(response_timeout / 1000)
                    
                    # Collect NEW bot responses only
                    bot_responses = await self._collect_bot_messages(total_message_count)
                    total_message_count += len(bot_responses)
                    
                    # Process bot responses (even if empty - let AI decide what to do)
                    for response in bot_responses:
                        clean_response = self._clean_message_text(response)
                        if clean_response:
                            messages.append(Message(
                                id=str(uuid.uuid4()),
                                timestamp=datetime.now(),
                                sender='bot',
                                content=clean_response
                            ))
                            logger.info("Bot response: %s", clean_response[:100])
                    
                    # Take screenshot after receiving response
                    if self.config.get('output_settings', {}).get('save_screenshots', True):
                        await self._take_screenshot(f"turn_{turn + 1}_response")
                    
                    # Continue regardless of bot response - let AI decide next move
                else:
                    logger.warning("Failed to send user message in turn %d - continuing", turn + 1)
                    # Don't break - let AI decide what to do next
                
                # Wait between turns
                wait_time = self.config.get('chatbot_settings', {}).get('message_wait_time', 3000) / 1000
                await asyncio.sleep(wait_time)
            
            # Calculate duration
            duration = (datetime.now() - start_time).total_seconds()
            
            # Extract COMPLETE conversation from final HTML using AI
            logger.info("Extracting complete conversation from final HTML...")
            try:
                final_html = await self.page.content()
                ai_conversation = await self.ai_html_analyzer.extract_full_conversation(final_html)
                
                if ai_conversation.get('success') and ai_conversation.get('conversation'):
                    # Replace messages with AI-extracted complete conversation
                    messages = []
                    for msg_data in ai_conversation['conversation']:
                        messages.append(Message(
                            id=str(uuid.uuid4()),
                            timestamp=datetime.now(),
                            sender=msg_data['sender'],
                            content=msg_data['content']
                        ))
                    logger.info("AI extracted complete conversation: %d messages", len(messages))
                else:
                    logger.warning("AI conversation extraction failed, using incremental messages")
                    
            except Exception as e:
                logger.error("Final conversation extraction failed: %s", e)
                logger.info("Using incremental conversation data")
            
            logger.info("Conversation simulation completed. Messages: %d, Duration: %.2fs", 
                       len(messages), duration)
            
            return {
                'success': True,
                'messages': [msg.to_dict() for msg in messages],
                'total_messages': len(messages),
                'duration_seconds': round(duration, 2),
                'scenario_completed': len(messages) > 0,
                'connection_type': 'browser',
                'url': url
            }
            
        except Exception as e:
            error_msg = str(e)
            logger.error("❌ CONVERSATION SIMULATION FAILED")
            logger.error(f"ERROR: {error_msg}")
            
            # Provide specific explanations for common errors
            if "Chatbot interface not accessible" in error_msg:
                logger.error("EXPLANATION: The provided URL does not have an accessible chatbot interface")
                logger.error("POSSIBLE CAUSES:")
                logger.error("  1. URL leads to a homepage without a chatbot")
                logger.error("  2. Chat button exists but is not functional")
                logger.error("  3. Chatbot requires login or special access")
                logger.error("  4. Website blocks automated access")
                logger.error("SUGGESTION: Verify the URL has a working chatbot and try a direct chat URL")
            elif "timeout" in error_msg.lower():
                logger.error("EXPLANATION: Operation timed out while trying to access the chatbot")
                logger.error("POSSIBLE CAUSES:")
                logger.error("  1. Website is slow to respond")
                logger.error("  2. Chat interface takes too long to load")
                logger.error("  3. Network connectivity issues")
                logger.error("SUGGESTION: Try again or use a faster network connection")
            elif "navigation" in error_msg.lower() or "navigate" in error_msg.lower():
                logger.error("EXPLANATION: Failed to navigate to the provided URL")
                logger.error("POSSIBLE CAUSES:")
                logger.error("  1. Invalid or incorrect URL")
                logger.error("  2. Website is down or inaccessible")
                logger.error("  3. Network connectivity issues")
                logger.error("SUGGESTION: Verify the URL is correct and accessible")
            else:
                logger.error("EXPLANATION: An unexpected technical error occurred during simulation")
                logger.error("SUGGESTION: Check the logs above for more details and try again")
            
            return {
                'success': False,
                'error': error_msg,
                'messages': [msg.to_dict() for msg in messages],
                'url': url
            }
        
        finally:
            await self._cleanup()
    
    async def _initialize_browser(self) -> None:
        """Initialize Playwright browser with configuration."""
        try:
            self.playwright = await async_playwright().start()
            
            browser_settings = self.config.get('browser_settings', {})
            
            # Launch browser with anti-detection settings
            self.browser = await self.playwright.chromium.launch(
                headless=browser_settings.get('headless', False),
                args=[
                    '--no-sandbox',
                    '--disable-blink-features=AutomationControlled',
                    '--disable-web-security',
                    '--disable-features=VizDisplayCompositor',
                    '--disable-dev-shm-usage',
                    '--disable-extensions',
                    '--disable-plugins',
                    '--disable-infobars',
                    '--disable-notifications',
                    '--disable-popup-blocking',
                    '--disable-default-apps',
                    '--no-first-run',
                    '--no-default-browser-check',
                    '--disable-background-timer-throttling',
                    '--disable-backgrounding-occluded-windows',
                    '--disable-renderer-backgrounding',
                    '--disable-component-extensions-with-background-pages',
                    '--incognito',  # Force incognito mode
                    '--disable-features=TranslateUI',
                    '--disable-ipc-flooding-protection'
                ]
            )
            
            # Create browser context with stealth settings
            viewport = browser_settings.get('viewport', {'width': 1280, 'height': 720})
            user_agent = browser_settings.get('user_agent', 
                'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36')
            
            # Try to use proxy if available (you can add proxy settings to config)
            context_options = {
                'viewport': viewport,
                'user_agent': user_agent,
                'ignore_https_errors': True,
                'java_script_enabled': True,
                'accept_downloads': False,
                'has_touch': False,
                'is_mobile': False,
                'locale': 'tr-TR',
                'timezone_id': 'Europe/Istanbul',
                'extra_http_headers': {
                    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8',
                    'Accept-Language': 'tr-TR,tr;q=0.9,en;q=0.8',
                    'Accept-Encoding': 'gzip, deflate, br',
                    'Connection': 'keep-alive',
                    'Upgrade-Insecure-Requests': '1',
                    'Sec-Fetch-Dest': 'document',
                    'Sec-Fetch-Mode': 'navigate',
                    'Sec-Fetch-Site': 'none',
                    'Cache-Control': 'max-age=0',
                    'DNT': '1',
                    'Sec-GPC': '1'
                }
            }
            
            # Add proxy if configured
            proxy_settings = browser_settings.get('proxy')
            if proxy_settings:
                context_options['proxy'] = proxy_settings
            
            self.context = await self.browser.new_context(**context_options)
            
            # Create new page and add stealth scripts
            self.page = await self.context.new_page()
            
            # Add scripts to hide automation and randomize behavior
            await self.page.add_init_script("""
                Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
                Object.defineProperty(navigator, 'plugins', {get: () => [1, 2, 3, 4, 5]});
                Object.defineProperty(navigator, 'languages', {get: () => ['tr-TR', 'tr', 'en']});
                window.chrome = {runtime: {}};
                Object.defineProperty(navigator, 'permissions', {get: () => ({query: () => Promise.resolve({state: 'granted'})})});
                
                // Add random mouse movements
                document.addEventListener('DOMContentLoaded', () => {
                    setInterval(() => {
                        const event = new MouseEvent('mousemove', {
                            clientX: Math.random() * window.innerWidth,
                            clientY: Math.random() * window.innerHeight
                        });
                        document.dispatchEvent(event);
                    }, 2000 + Math.random() * 3000);
                });
            """)
            
            # Set timeout
            timeout = browser_settings.get('timeout', 30000)
            self.page.set_default_timeout(timeout)
            
            logger.info("Browser initialized successfully")
            
        except Exception as e:
            logger.error("Browser initialization failed: %s", e)
            raise
    
    async def _navigate_to_url(self, url: str) -> None:
        """Navigate to the target chatbot URL with AI-powered chat URL extraction.
        
        Args:
            url: Target URL to navigate to (can be homepage or direct chat URL).
        """
        try:
            # Validate URL
            parsed_url = urlparse(url)
            if not parsed_url.scheme or not parsed_url.netloc:
                raise ValueError(f"Invalid URL format: {url}")
            
            logger.info("Navigating to URL: %s", url)
            await self.page.goto(url, wait_until='networkidle')
            
            # Wait for page to stabilize and widgets to load
            await asyncio.sleep(3)
            
            # Check if this is already a direct chat URL by analyzing page content
            if await self._is_direct_chat_url():
                logger.info("✅ Direct chat URL detected - ready to proceed")
                return
            
            logger.info("🔍 Homepage detected - searching for chat iframe URLs...")
            
            # Extract chat URLs using AI
            chat_url = await self._extract_and_redirect_to_chat_url()
            
            if chat_url:
                logger.info("✅ Successfully redirected to chat URL: %s", chat_url)
            else:
                logger.info("ℹ️ No chat URL found - will try button detection later")
            
        except Exception as e:
            logger.error("Navigation failed: %s", e)
            raise

    async def _is_direct_chat_url(self) -> bool:
        """Check if current URL is already a direct chat interface."""
        try:
            current_url = self.page.url
            
            # Check for common chat URL patterns
            chat_patterns = [
                '/webchat', '/chat/', '/widget/', 
                'palmate.ai', 'tawk.to', 'intercom.io',
                'livechatinc.com', 'crisp.chat', 'freshchat.com'
            ]
            
            return any(pattern in current_url.lower() for pattern in chat_patterns)
            
        except Exception as e:
            logger.debug(f"Chat URL detection failed: {e}")
            return False

    async def _extract_and_redirect_to_chat_url(self) -> Optional[str]:
        """Extract chat iframe URL using AI and redirect to it."""
        try:
            # Get current page HTML
            html_content = await self.page.content()
            
            # Use AI to extract chat URLs
            logger.info("🤖 Using AI to extract chat iframe URLs...")
            result = await self.ai_html_analyzer.extract_chat_urls(html_content)
            
            if not result.get('success'):
                logger.warning("❌ AI failed to extract chat URLs")
                return None
            
            chat_urls = result.get('chat_urls', [])
            best_option = result.get('best_option')
            
            if not chat_urls:
                logger.warning("❌ No chat URLs found by AI")
                return None
            
            logger.info(f"✅ AI found {len(chat_urls)} chat URLs:")
            for i, chat_url in enumerate(chat_urls, 1):
                logger.info(f"  {i}. {chat_url.get('platform', 'Unknown')} - Confidence: {chat_url.get('confidence', 0)}")
                logger.info(f"     URL: {chat_url.get('url', 'No URL')}")
            
            # Use best option or first high-confidence URL
            target_url = None
            if best_option and best_option.get('confidence', 0) >= 0.8:
                target_url = best_option.get('url')
                logger.info(f"🎯 Using best option: {best_option.get('platform', 'Unknown')} (confidence: {best_option.get('confidence', 0)})")
            else:
                # Fallback to first high-confidence URL
                for chat_url in chat_urls:
                    if chat_url.get('confidence', 0) >= 0.8:
                        target_url = chat_url.get('url')
                        logger.info(f"🎯 Using first high-confidence option: {chat_url.get('platform', 'Unknown')}")
                        break
            
            if not target_url:
                logger.warning("❌ No high-confidence chat URL found")
                return None
            
            # Redirect to chat URL
            logger.info("🔄 Redirecting to chat URL...")
            await self.page.goto(target_url, wait_until='networkidle')
            await asyncio.sleep(3)  # Wait for chat interface to load
            
            logger.info("✅ Successfully redirected to chat interface")
            return target_url
            
        except Exception as e:
            logger.error(f"❌ Chat URL extraction and redirect failed: {e}")
            return None
    
    async def _prepare_chat_interface(self) -> bool:
        """Prepare chat interface - detect direct chat or find and click chat button.
        
        Returns:
            True if chat interface is ready, False if not found.
        """
        try:
            logger.info("Preparing chat interface...")
            
            # Extra wait for slow-loading chat widgets (Riva Istanbul needs this)
            logger.info("Waiting 7 seconds for chat widgets to fully load...")
            await asyncio.sleep(7)
            
            # Step 1: Check if we already have a direct chat interface
            if await self._detect_existing_chat_interface():
                logger.info("Direct chat interface detected and ready")
                return True
            
            logger.info("Direct chat interface not found, searching for chat button...")
            
            # Step 2: Try to find and click chat button using AI
            chat_button_found = await self._find_and_click_chat_button()
            
            if not chat_button_found:
                logger.error("❌ CHAT INTERFACE NOT FOUND")
                logger.error("REASON: No direct chat interface found and no chat button detected")
                logger.error("EXPLANATION: This URL may not have a chatbot, or the chatbot is not accessible")
                logger.error("SUGGESTION: Verify the URL has a working chatbot interface")
                return False
            
            # Step 3: Wait for chat to open and verify interface
            logger.info("Chat button clicked, waiting for chat interface to open...")
            await asyncio.sleep(3)
            
            # SPECIAL CHECK FOR PALAMAR IFRAME WIDGETS
            if await self._detect_palamar_chat_interface():
                logger.info("✅ Palamar iframe chat interface detected and ready")
                return True
            
            if await self._detect_existing_chat_interface():
                logger.info("✅ Chat interface successfully opened and ready")
                return True
            else:
                logger.error("❌ CHAT INTERFACE FAILED TO OPEN")
                logger.error("REASON: Chat button was clicked but no chat interface appeared")
                logger.error("EXPLANATION: The chat button may be non-functional or requires additional steps")
                return False
                
        except Exception as e:
            logger.error("❌ CHAT INTERFACE PREPARATION FAILED")
            logger.error(f"REASON: Unexpected error during chat interface preparation: {e}")
            logger.error("EXPLANATION: Technical error occurred while trying to access the chatbot")
            return False
    
    async def _detect_existing_chat_interface(self) -> bool:
        """Enhanced detection of existing chat interface with AI filtering.
        
        Returns:
            True if chat interface is present and ready.
        """
        try:
            logger.info("Detecting existing chat interface...")
            
            # Get current page HTML for AI analysis
            html_content = await self.page.content()
            
            # Step 1: AI-powered interface type detection
            interface_analysis = await self.ai_html_analyzer.detect_chat_interface_type(html_content)
            
            if interface_analysis.get('success'):
                interface_type = interface_analysis.get('interface_type', 'NO_CHAT')
                logger.info(f"AI detected interface type: {interface_type}")
                
                if interface_type == "NO_CHAT":
                    logger.warning("AI determined no chat interface available")
                    return False
                elif interface_type == "HOMEPAGE_WITH_CHAT_BUTTON":
                    logger.info("AI detected homepage with chat button (not direct chat)")
                    return False
                # If DIRECT_CHAT, continue with verification
            
            # Step 2: AI-powered input element detection with verification
            input_detection = await self.ai_html_analyzer.detect_input_elements(html_content)
            
            if input_detection.get('success') and input_detection.get('input_element'):
                input_selector = input_detection['input_element']['selector']
                confidence = input_detection['input_element'].get('confidence', 0)
                
                logger.info(f"AI detected potential chat input: {input_selector} (confidence: {confidence})")
                
                # Step 3: Verify the detected element exists and is functional
                try:
                    input_element = await self.page.query_selector(input_selector)
                    if input_element:
                        is_visible = await input_element.is_visible()
                        if is_visible:
                            # Step 4: AI verification to ensure it's really a chat input
                            element_html = await input_element.evaluate('el => el.parentElement.outerHTML')
                            if await self._verify_chat_input(element_html):
                                logger.info("✅ Verified functional chat input element")
                                self._ai_detected_selectors['input'] = input_selector
                                return True
                            else:
                                logger.warning("❌ Detected input is not a chat interface (likely search box)")
                        else:
                            logger.warning("Detected input element is not visible")
                    else:
                        logger.warning("AI-detected input selector not found on page")
                        
                except Exception as e:
                    logger.warning(f"Failed to verify AI-detected input: {e}")
            
            # Step 5: Fallback to traditional detection with enhanced filtering
            logger.info("Falling back to traditional detection with enhanced filtering...")
            return await self._detect_traditional_chat_input()
            
        except Exception as e:
            logger.error(f"Chat interface detection failed: {e}")
            return False

    async def _verify_chat_input(self, element_html: str) -> bool:
        """AI verification that an input element is actually for chat, not site search."""
        try:
            prompt = f"""
Bu HTML element'inin CHATBOT input'u mu yoksa normal site arama kutusu mu olduğunu belirle:

ELEMENT HTML:
{element_html}

CHATBOT INPUT ÖZELLİKLERİ:
✅ Chat, message, conversation, sohbet keyword'leri
✅ Chatbot container'ı içinde  
✅ "Mesaj yazın", "Type a message", "Write a message" placeholder'ları
✅ Chat-related CSS class'ları (chat, message, conversation)
✅ Chat widget container'ı içinde

SITE ARAMA KUTUSU ÖZELLİKLERİ (IGNORE ET):
❌ Search, arama, find keyword'leri
❌ "Ürün ara", "Site içinde ara", "Search products" placeholder'ları
❌ Navigation bar, header, main content içinde
❌ Search-related CSS class'ları (search, find, filter)
❌ E-commerce product search context'i

JSON ÇIKTI:
{{
    "is_chat_input": true,
    "confidence": 0.9,
    "reason": "Contains chat-related keywords and context",
    "element_type": "chat_input"
}}

Sadece JSON döndür.
"""
            
            response = await asyncio.to_thread(self.ai_html_analyzer.model.generate_content, prompt)
            response_text = response.text.strip()
            
            if response_text.startswith('```json'):
                response_text = response_text[7:]
            if response_text.endswith('```'):
                response_text = response_text[:-3]
            
            result = json.loads(response_text.strip())
            is_chat = result.get('is_chat_input', False)
            confidence = result.get('confidence', 0)
            reason = result.get('reason', 'No reason provided')
            
            logger.info(f"Chat input verification: {is_chat} (confidence: {confidence}) - {reason}")
            return is_chat and confidence > 0.7
            
        except Exception as e:
            logger.error(f"Chat input verification failed: {e}")
            return False

    async def _detect_traditional_chat_input(self) -> bool:
        """Traditional fallback chat input detection with enhanced filtering."""
        try:
            logger.info("Using traditional chat input detection...")
            
            # Enhanced chat input selectors with better filtering
            chat_selectors = [
                # Specific chat selectors
                "textarea[placeholder*='message' i]",
                "input[placeholder*='message' i]", 
                "textarea[placeholder*='chat' i]",
                "input[placeholder*='chat' i]",
                "textarea[placeholder*='sohbet' i]",
                "input[placeholder*='mesaj' i]",
                
                # Container-based selectors
                "*[class*='chat' i] textarea",
                "*[class*='chat' i] input[type='text']",
                "*[id*='chat' i] textarea",
                "*[id*='chat' i] input[type='text']",
                "*[class*='message' i] textarea",
                "*[class*='conversation' i] input",
                
                # Generic selectors (will be verified by AI)
                "textarea:not([placeholder*='search' i]):not([placeholder*='arama' i])",
                "input[type='text']:not([placeholder*='search' i]):not([placeholder*='arama' i])"
            ]
            
            for selector in chat_selectors:
                try:
                    elements = await self.page.query_selector_all(selector)
                    for element in elements:
                        # Check if element is visible and interactable
                        is_visible = await element.is_visible()
                        if is_visible:
                            # Get element context for AI verification
                            element_html = await element.evaluate('el => el.parentElement.outerHTML')
                            if await self._verify_chat_input(element_html):
                                logger.info(f"✅ Traditional detection found valid chat input: {selector}")
                                return True
                            else:
                                logger.debug(f"❌ Element rejected by AI verification: {selector}")
                            
                except Exception as e:
                    logger.debug(f"Error testing selector {selector}: {e}")
                    continue
            
            logger.warning("No valid chat input found with traditional detection")
            return False
            
        except Exception as e:
            logger.error(f"Traditional chat input detection failed: {e}")
            return False
    
    async def _find_and_click_chat_button(self) -> bool:
        """Find and click chat button using AI detection with enhanced filtering.
        
        Returns:
            True if chat button was found and clicked successfully.
        """
        try:
            logger.info("Searching for chat button using AI detection...")
            
            # Get page HTML for AI analysis
            html_content = await self.page.content()
            
            # Use AI to find chat buttons with smart filtering
            chat_button_analysis = await self.ai_html_analyzer.detect_chat_button(html_content)
            
            if not chat_button_analysis.get('success'):
                logger.error("❌ AI chat button detection failed")
                return False
            
            chat_buttons = chat_button_analysis.get('chat_buttons', [])
            
            if not chat_buttons:
                logger.warning("❌ No chat buttons found by AI")
                logger.warning("REASON: No chat opening buttons detected on this page")
                logger.warning("EXPLANATION: This may be a direct chat URL or the page doesn't have a chatbot")
                return False
            
            logger.info(f"AI found {len(chat_buttons)} potential chat buttons")
            
            # Try each detected chat button, starting with highest confidence
            sorted_buttons = sorted(chat_buttons, key=lambda x: x.get('confidence', 0), reverse=True)
            
            for i, button_info in enumerate(sorted_buttons, 1):
                selector = button_info.get('selector')
                confidence = button_info.get('confidence', 0)
                button_text = button_info.get('text', 'Unknown')
                button_type = button_info.get('type', 'unknown')
                reason = button_info.get('reason', 'No reason provided')
                
                logger.info(f"Attempting chat button {i}/{len(sorted_buttons)}: {button_text}")
                logger.info(f"  Type: {button_type}, Confidence: {confidence}")
                logger.info(f"  Reason: {reason}")
                logger.info(f"  Selector: {selector}")
                
                try:
                    # Find and click the button
                    success = await self._try_click_chat_button(selector, button_text)
                    if success:
                        logger.info(f"✅ Successfully clicked chat button: {button_text}")
                        return True
                    else:
                        logger.warning(f"❌ Failed to click chat button: {button_text}")
                        
                except Exception as e:
                    logger.warning(f"❌ Error clicking chat button {selector}: {e}")
                    continue
            
            # If we get here, no buttons worked
            logger.error("❌ ALL CHAT BUTTONS FAILED")
            logger.error("REASON: Found chat buttons but none were functional")
            logger.error("EXPLANATION: The detected chat buttons may be non-functional or require different interaction")
            return False
            
        except Exception as e:
            logger.error(f"❌ CHAT BUTTON DETECTION FAILED: {e}")
            logger.error("REASON: Technical error during chat button search")
            logger.error("EXPLANATION: Unable to analyze page for chat buttons")
            return False
    
    async def _try_click_chat_button(self, selector: str, description: str) -> bool:
        """Try to click a specific chat button selector with enhanced interaction.
        
        Args:
            selector: CSS selector for the chat button.
            description: Description of the button for logging.
            
        Returns:
            True if button was clicked successfully.
        """
        try:
            logger.debug(f"Attempting to click: {description} ({selector})")
            
            # Special handling for Palamar chat widgets
            if '_palamar' in selector.lower() or 'palamar' in description.lower():
                logger.info("🎯 Detected Palamar chat widget - using iframe-specific approach")
                return await self._handle_palamar_widget(selector)
            
            # Try to find the element with a reasonable timeout
            try:
                element = await self.page.wait_for_selector(selector, timeout=3000, state='visible')
            except Exception:
                logger.debug(f"Element not found or not visible: {selector}")
                return False
            
            if not element:
                logger.debug(f"Element not found: {selector}")
                return False
            
            # Check if element is actually clickable
            try:
                is_visible = await element.is_visible()
                is_enabled = await element.is_enabled()
                
                if not is_visible:
                    logger.debug(f"Element not visible: {selector}")
                    return False
                
                if not is_enabled:
                    logger.debug(f"Element not enabled: {selector}")
                    return False
                
                # Scroll element into view and wait a bit
                await element.scroll_into_view_if_needed()
                await asyncio.sleep(0.5)
                
                # Try multiple click methods for better compatibility
                try:
                    # Method 1: Regular click
                    await element.click()
                    logger.debug(f"✅ Regular click successful: {description}")
                    
                    # Wait for chat interface to load after button click
                    logger.info("⏳ Waiting 3 seconds for chat interface to load after button click...")
                    await asyncio.sleep(3)
                    return True
                    
                except Exception as e1:
                    logger.debug(f"Regular click failed: {e1}")
                    
                    try:
                        # Method 2: Force click
                        await element.click(force=True)
                        logger.debug(f"✅ Force click successful: {description}")
                        
                        # Wait for chat interface to load after button click
                        logger.info("⏳ Waiting 3 seconds for chat interface to load after button click...")
                        await asyncio.sleep(3)
                        return True
                        
                    except Exception as e2:
                        logger.debug(f"Force click failed: {e2}")
                        
                        try:
                            # Method 3: JavaScript click
                            await element.evaluate('el => el.click()')
                            logger.debug(f"✅ JavaScript click successful: {description}")
                            
                            # Wait for chat interface to load after button click
                            logger.info("⏳ Waiting 3 seconds for chat interface to load after button click...")
                            await asyncio.sleep(3)
                            return True
                            
                        except Exception as e3:
                            logger.debug(f"JavaScript click failed: {e3}")
                            return False
                
            except Exception as e:
                logger.debug(f"Element interaction check failed: {e}")
                return False
                
        except Exception as e:
            logger.debug(f"Failed to click chat button {selector}: {e}")
            return False
            
    async def _handle_palamar_widget(self, selector: str) -> bool:
        """Special handling for Palamar chat widgets that use iframes.
        
        Args:
            selector: CSS selector for the Palamar widget.
            
        Returns:
            True if widget was successfully activated.
        """
        try:
            logger.info("🔧 Handling Palamar chat widget...")
            
            # First try to find the iframe directly
            iframe_selectors = [
                '#_palamar_chat_iframe',
                'iframe[src*="palmate.ai"]',
                'iframe[src*="palamar"]'
            ]
            
            for iframe_selector in iframe_selectors:
                try:
                    iframe_element = await self.page.wait_for_selector(iframe_selector, timeout=2000)
                    if iframe_element:
                        logger.info(f"✅ Found Palamar iframe: {iframe_selector}")
                        
                        # Try clicking the iframe
                        try:
                            await iframe_element.click()
                            logger.info("✅ Clicked Palamar iframe directly")
                            await asyncio.sleep(3)
                            return True
                        except Exception as e:
                            logger.debug(f"Direct iframe click failed: {e}")
                            
                            # Try JavaScript click on iframe
                            try:
                                await iframe_element.evaluate('el => el.click()')
                                logger.info("✅ JavaScript clicked Palamar iframe")
                                await asyncio.sleep(3)
                                return True
                            except Exception as e2:
                                logger.debug(f"JavaScript iframe click failed: {e2}")
                                continue
                                
                except Exception as e:
                    logger.debug(f"Iframe selector {iframe_selector} failed: {e}")
                    continue
            
            # If iframe clicking didn't work, try to trigger the widget via JavaScript
            try:
                logger.info("🚀 Trying to trigger Palamar widget via JavaScript...")
                
                # Common JavaScript triggers for Palamar widgets
                js_triggers = [
                    "window.palamar && window.palamar.open && window.palamar.open()",
                    "window.palmate && window.palmate.open && window.palmate.open()",
                    "document.dispatchEvent(new CustomEvent('palamar:open'))",
                    "document.querySelector('#_palamar_entrypoint').style.pointerEvents = 'auto'",
                    "document.querySelector('#_palamar_chat_iframe').click()"
                ]
                
                for js_trigger in js_triggers:
                    try:
                        await self.page.evaluate(js_trigger)
                        logger.debug(f"Executed: {js_trigger}")
                        await asyncio.sleep(2)
                        
                        # Check if chat interface appeared
                        chat_found = await self._detect_chat_interface()
                        if chat_found:
                            logger.info("✅ Palamar widget activated via JavaScript!")
                            return True
                            
                    except Exception as e:
                        logger.debug(f"JS trigger failed: {js_trigger} - {e}")
                        continue
                        
            except Exception as e:
                logger.debug(f"JavaScript activation failed: {e}")
            
            # As a last resort, try modifying the container's pointer-events
            try:
                logger.info("🔄 Attempting to enable Palamar container interaction...")
                
                await self.page.evaluate("""
                    const entrypoint = document.querySelector('#_palamar_entrypoint');
                    if (entrypoint) {
                        entrypoint.style.pointerEvents = 'auto';
                        entrypoint.style.display = 'block';
                        entrypoint.style.zIndex = '9999999';
                    }
                    
                    const iframe = document.querySelector('#_palamar_chat_iframe');
                    if (iframe) {
                        iframe.style.pointerEvents = 'auto';
                        iframe.style.display = 'block';
                        iframe.style.cursor = 'pointer';
                    }
                """)
                
                await asyncio.sleep(1)
                
                # Now try clicking the modified element
                try:
                    element = await self.page.wait_for_selector(selector, timeout=2000)
                    if element:
                        await element.click(force=True)
                        logger.info("✅ Clicked modified Palamar container")
                        await asyncio.sleep(3)
                        return True
                except Exception as e:
                    logger.debug(f"Modified container click failed: {e}")
                    
            except Exception as e:
                logger.debug(f"Container modification failed: {e}")
            
            logger.warning("❌ All Palamar widget activation methods failed")
            return False
            
        except Exception as e:
            logger.error(f"Palamar widget handling failed: {e}")
            return False
    
    async def _send_message(self, message: str) -> bool:
        """AI-enhanced message sending to chatbot through web interface.
        
        Args:
            message: Message text to send.
            
        Returns:
            True if message was sent successfully.
        """
        try:
            # SPECIAL HANDLING FOR PALAMAR IFRAME WIDGETS
            # First check if we have a Palamar chat iframe
            palamar_input = await self._find_palamar_input()
            if palamar_input:
                logger.info("🎯 Using Palamar iframe input for message sending")
                try:
                    await palamar_input.fill("")
                    await palamar_input.type(message, delay=50)
                    await palamar_input.press('Enter')
                    logger.info("✅ Message sent to Palamar chat: %s", message[:50])
                    
                    # Track this message 
                    if not hasattr(self, '_recent_user_messages'):
                        self._recent_user_messages = []
                    self._recent_user_messages.append(message)
                    self._recent_user_messages = self._recent_user_messages[-5:]
                    
                    await asyncio.sleep(0.5)
                    return True
                except Exception as e:
                    logger.warning(f"Palamar input failed: {e}")
                    # Continue to fallback methods
            
            # REGULAR INPUT DETECTION (existing logic)
            # First try AI-detected input element
            input_element = await self._find_input_element_ai()
            
            if not input_element:
                # Fallback to traditional selectors
                input_element = await self._find_input_element_traditional()
            
            if not input_element:
                logger.error("No input element found with AI or traditional methods")
                return False
            
            # Clear any existing text and type new message
            await input_element.fill("")  # Use fill instead of clear for better compatibility
            
            # Type message faster for instant response
            typing_delay = 50  # Much faster typing
            await input_element.type(message, delay=typing_delay)
            
            # INSTANT ENTER - Don't wait for send button, just press Enter immediately
            await input_element.press('Enter')
            logger.debug("Sent message instantly using Enter key")
            send_success = True
            
            # Wait for message to be sent
            await asyncio.sleep(0.5)  # Shorter wait for instant response
            
            # Track this message to filter it out later
            if not hasattr(self, '_recent_user_messages'):
                self._recent_user_messages = []
            self._recent_user_messages.append(message)
            # Keep only last 5 messages to avoid memory buildup
            self._recent_user_messages = self._recent_user_messages[-5:]
            
            logger.info("Message sent successfully: %s", message[:50])
            return True
            
        except Exception as e:
            logger.error("Failed to send message: %s", e)
            return False
    
    async def _collect_bot_messages(self, last_message_count: int = 0, existing_messages: List = None) -> List[str]:
        """AI-powered collection of NEW bot messages from chatbot interface.
        
        Args:
            last_message_count: Number of messages from previous collection
            existing_messages: List of existing messages to avoid duplicates
            
        Returns:
            List of NEW bot message texts only.
        """
        try:
            # Shorter wait for instant responses
            await asyncio.sleep(0.5)
            
            # AI-powered extraction with fresh HTML for each attempt
            if last_message_count > 0:
                # For NEW messages, use dynamic HTML fetching
                ai_result = await self._extract_with_fresh_html(last_message_count)
            else:
                # For initial messages, single attempt is enough
                html_content = await self.page.content()
                ai_result = await self.ai_html_analyzer.extract_messages(html_content, last_message_count, False)
            
            if ai_result.get('success') and ai_result.get('bot_messages'):
                logger.info("AI extracted %d bot messages successfully", len(ai_result['bot_messages']))
                
                # Extract ALL messages without duplicate checking (since we use complete conversation extraction)
                new_messages = []
                for msg in ai_result['bot_messages']:
                    confidence = msg.get('confidence', 1.0)  # Default to high confidence if not specified
                    if confidence > 0.7:
                        # Handle both old format (text) and new format (content)
                        message_text = msg.get('content') or msg.get('text', '')
                        clean_text = self._clean_message_text(message_text)
                        if clean_text:
                            new_messages.append(clean_text)
                
                if new_messages:
                    logger.debug("AI found messages: %s", [msg[:50] for msg in new_messages])
                    return new_messages
                else:
                    logger.debug("AI found no valid messages")
            else:
                logger.warning("AI message extraction failed")
                return []  # No fallback - rely on AI only
            
            # Return empty list if AI fails completely
            return []
            
        except Exception as e:
            logger.error("AI message collection failed: %s", e)
            return []

    async def _extract_with_fresh_html(self, last_message_count: int) -> Dict[str, Any]:
        """Traditional selector-based message collection as fallback.
        
        Args:
            last_message_count: Number of messages from previous collection
            
        Returns:
            List of NEW bot message texts only.
        """
        try:
            all_messages = []
            
            # Wait a bit for messages to appear
            await asyncio.sleep(1)
            
            # Try different message selectors
            for selector in self.message_selectors:
                try:
                    logger.debug("Trying selector: %s", selector)
                    elements = await self.page.query_selector_all(selector)
                    logger.debug("Found %d elements with selector: %s", len(elements), selector)
                    
                    for i, element in enumerate(elements):
                        # Skip button elements and interactive components
                        if await self._is_button_element(element):
                            logger.debug("Element %d is button, skipping", i)
                            continue
                        
                        # Skip user messages - check if this is a user/client message
                        if await self._is_user_message(element):
                            logger.debug("Element %d is user message, skipping", i)
                            continue
                            
                        text = await element.inner_text()
                        logger.debug("Element %d text: %s", i, text[:100] if text else 'No text')
                        
                        if text and text.strip():
                            # Clean timestamp, emojis, and button text
                            cleaned_text = self._clean_bot_message_text(text.strip())
                            if len(cleaned_text) > 5:  # Avoid very short texts
                                all_messages.append(cleaned_text)
                                logger.debug("Added message: %s", cleaned_text[:50])
                    
                    if all_messages:
                        logger.debug("Messages found with selector: %s", selector)
                        break
                    else:
                        logger.debug("No valid messages found with selector: %s", selector)
                        
                except Exception as e:
                    logger.debug("Selector %s failed: %s", selector, e)
                    continue
            
            # Simply return NEW messages (messages beyond the last count)
            new_messages = all_messages[last_message_count:] if len(all_messages) > last_message_count else []
            
            logger.debug("Total messages: %d, Last count: %d, New messages: %d", 
                        len(all_messages), last_message_count, len(new_messages))
            
            if new_messages:
                logger.debug("New messages found: %s", [msg[:50] for msg in new_messages])
            else:
                logger.debug("No new messages found")
            
            return new_messages
            
        except Exception as e:
            logger.error("Failed to collect bot messages: %s", e)
            return []
    
    async def _is_button_element(self, element) -> bool:
        """Check if element is a button or interactive component that should be filtered out.
        
        Args:
            element: Playwright element to check
            
        Returns:
            True if element should be filtered out (is a button/interactive element)
        """
        try:
            # Check tag name
            tag_name = await element.evaluate('el => el.tagName.toLowerCase()')
            if tag_name in ['button', 'a', 'input', 'select', 'textarea']:
                return True
            
            # Check role attribute
            role = await element.get_attribute('role')
            if role in ['button', 'link', 'tab', 'menuitem', 'option']:
                return True
            
            # Check class names for button-related patterns
            class_name = await element.get_attribute('class') or ''
            button_classes = ['button', 'btn', 'click', 'action', 'submit', 'interactive', 'thumb']
            if any(btn_class in class_name.lower() for btn_class in button_classes):
                return True
            
            # Check if element has click event listeners (common for buttons)
            has_click = await element.evaluate('''el => {
                return el.onclick !== null || 
                       el.hasAttribute('onclick') || 
                       el.style.cursor === 'pointer' ||
                       el.getAttribute('data-action') !== null;
            }''')
            if has_click:
                return True
            
            # Check for specific button-like text content
            text = await element.text_content()
            if text:
                button_texts = ['👍', '👎', 'tıkla', 'click', 'gönder', 'send', 'submit', 'yes', 'no', 'evet', 'hayır']
                if any(btn_text in text.lower() for btn_text in button_texts):
                    return True
            
            return False
            
        except Exception:
            # If we can't determine, assume it's not a button
            return False
    
    async def _is_user_message(self, element) -> bool:
        """Check if element is a user/client message that should be filtered out.
        
        Args:
            element: Playwright element to check
            
        Returns:
            True if element is a user message (should be filtered out)
        """
        try:
            # Get the element's text to compare with recent user messages
            text = await element.inner_text()
            if not text or not text.strip():
                return False
            
            cleaned_text = text.strip()
            
            # Check if this exact text was recently sent by user
            # Keep track of sent messages to filter them out
            if hasattr(self, '_recent_user_messages'):
                for user_msg in self._recent_user_messages:
                    if cleaned_text.lower() in user_msg.lower() or user_msg.lower() in cleaned_text.lower():
                        logger.debug("Filtering out user message by content match: %s", cleaned_text[:50])
                        return True
            
            # Check class names for user-related patterns (be very specific)
            class_name = await element.get_attribute('class') or ''
            
            # Look for very specific user indicators
            strong_user_indicators = [
                'user-message', 'client-message', 'customer-message', 
                'sent-message', 'outgoing-message', 'message-sent',
                'own-message', 'my-message'
            ]
            if any(indicator in class_name.lower() for indicator in strong_user_indicators):
                logger.debug("Filtering out user message by class: %s", class_name)
                return True
            
            # Check data attributes
            data_role = await element.get_attribute('data-role') or ''
            data_sender = await element.get_attribute('data-sender') or ''
            data_type = await element.get_attribute('data-type') or ''
            
            if any(attr and ('user' in attr.lower() or 'client' in attr.lower() or 'customer' in attr.lower()) 
                   for attr in [data_role, data_sender, data_type]):
                logger.debug("Filtering out user message by data attributes")
                return True
            
            # For Palmate specifically: check multiple indicators, not just position
            try:
                computed_style = await element.evaluate('''el => {
                    const style = getComputedStyle(el);
                    const rect = el.getBoundingClientRect();
                    const parent = el.parentElement;
                    const parentClass = parent ? parent.className : '';
                    
                    return {
                        backgroundColor: style.backgroundColor,
                        textAlign: style.textAlign,
                        marginLeft: style.marginLeft,
                        marginRight: style.marginRight,
                        alignSelf: style.alignSelf,
                        justifySelf: style.justifySelf,
                        position: rect.right > window.innerWidth * 0.75 ? 'right' : 'left',
                        parentClass: parentClass,
                        hasUserText: el.textContent.includes('Tamam, anladım') || 
                                   el.textContent.includes('Oda özellikleriyle') ||
                                   el.textContent.includes('yardımcı olabilir')
                    };
                }''')
                
                # More specific check - only filter if multiple indicators suggest user message
                user_indicators_count = 0
                
                # Check for blue background (user messages in Palmate)
                bg_color = computed_style.get('backgroundColor', '').lower()
                if ('rgb(66, 165, 221)' in bg_color or 
                    'rgb(52, 144, 220)' in bg_color or
                    '#42a5dd' in bg_color or
                    '#3490dc' in bg_color):
                    user_indicators_count += 1
                
                # Check if contains user text content
                if computed_style.get('hasUserText', False):
                    user_indicators_count += 1
                
                # Check parent class for user indicators
                parent_class = computed_style.get('parentClass', '').lower()
                if any(indicator in parent_class for indicator in ['user', 'sent', 'outgoing']):
                    user_indicators_count += 1
                
                # Only filter if we have strong evidence (multiple indicators)
                if user_indicators_count >= 2:
                    logger.debug("Filtering out user message by multiple indicators (%d)", user_indicators_count)
                    return True
                    
                # Position alone is not enough - too many false positives
                    
            except Exception as e:
                logger.debug("Error checking styling: %s", e)
            
            # Conservative approach - if unsure, don't filter
            return False
            
        except Exception as e:
            logger.debug("Error in _is_user_message: %s", e)
            return False

    def _clean_bot_message_text(self, text: str) -> str:
        """Clean bot message text from timestamps, emojis, and button-related content.
        
        Args:
            text: Raw message text
            
        Returns:
            Cleaned message text
        """
        
        # Remove timestamps like "11:23", "11:24"
        cleaned = re.sub(r'\n\d{1,2}:\d{2}', '', text)
        
        # Remove excessive whitespace
        cleaned = re.sub(r'\s+', ' ', cleaned).strip()
        
        # Remove emoji reactions and button emojis
        cleaned = re.sub(r'[👍👎💬📞🔗📋📊⭐🎯💯]', '', cleaned)
        
        # Remove common button texts
        button_patterns = [
            r'\b(tıkla|click|gönder|send|submit|yes|no|evet|hayır)\b',
            r'\b(daha fazla|more|devam|continue|ileri|next|geri|back)\b',
            r'\b(oyla|vote|beğen|like|paylaş|share)\b'
        ]
        for pattern in button_patterns:
            cleaned = re.sub(pattern, '', cleaned, flags=re.IGNORECASE)
        
        # Remove isolated single characters or very short words that might be button remnants
        words = cleaned.split()
        filtered_words = [word for word in words if len(word) > 1 or word.isalnum()]
        cleaned = ' '.join(filtered_words)
        
        return cleaned.strip()

    def _clean_message_text(self, text: str) -> str:
        """Clean message text from timestamps and extra formatting.
        
        Args:
            text: Raw message text
            
        Returns:
            Cleaned message text
        """
        
        # Remove timestamps like "11:23", "11:24"
        cleaned = re.sub(r'\n\d{1,2}:\d{2}', '', text)
        
        # Remove excessive whitespace
        cleaned = re.sub(r'\s+', ' ', cleaned).strip()
        
        # Remove emoji reactions
        cleaned = re.sub(r'[👍👎💬📞]', '', cleaned).strip()
        
        return cleaned
    
    async def _get_page_text_content(self) -> str:
        """Get text content from the current page for AI context.
        
        Returns:
            Page text content.
        """
        try:
            # Get text content from page body - NO LIMITS
            content = await self.page.evaluate('() => document.body.innerText')
            return content if content else ""  # No character limit - full content
        except Exception as e:
            logger.debug("Failed to get page content: %s", e)
            return ""
    
    async def _take_screenshot(self, name: str) -> Optional[str]:
        """Take screenshot of current page.
        
        Args:
            name: Screenshot name identifier.
            
        Returns:
            Screenshot file path if successful.
        """
        try:
            if not self.config.get('output_settings', {}).get('save_screenshots', True):
                return None
            
            screenshots_dir = Path(self.config.get('output_settings', {}).get('screenshots_dir', 'screenshots'))
            screenshots_dir.mkdir(exist_ok=True)
            
            self._screenshot_counter += 1
            filename = f"{self._screenshot_counter:03d}_{name}_{datetime.now().strftime('%H%M%S')}.png"
            filepath = screenshots_dir / filename
            
            await self.page.screenshot(path=str(filepath), full_page=True)
            
            logger.debug("Screenshot saved: %s", filepath)
            return str(filepath)
            
        except Exception as e:
            logger.error("Failed to take screenshot: %s", e)
            return None
    
    async def _cleanup(self) -> None:
        """Clean up browser resources."""
        try:
            if self.page:
                await self.page.close()
                logger.debug("Page closed")
            
            if self.context:
                await self.context.close()
                logger.debug("Browser context closed")
            
            if self.browser:
                await self.browser.close()
                logger.debug("Browser closed")
            
            if self.playwright:
                await self.playwright.stop()
                logger.debug("Playwright stopped")
            
            logger.info("Browser cleanup completed")
            
        except Exception as e:
            logger.error("Browser cleanup error: %s", e)

    # ==================== AI-Powered Helper Methods ====================
    
    async def _detect_palamar_chat_interface(self) -> bool:
        """Detect if Palamar iframe chat interface is active and ready."""
        try:
            logger.info("🔍 Checking for active Palamar chat interface...")
            
            # Check if iframe exists and is accessible
            iframe_selectors = [
                '#_palamar_chat_iframe',
                'iframe[src*="palmate.ai"]',
                'iframe[src*="palamar"]'
            ]
            
            for iframe_selector in iframe_selectors:
                try:
                    iframe_element = await self.page.wait_for_selector(iframe_selector, timeout=2000)
                    if not iframe_element:
                        continue
                        
                    # Try to access the iframe content
                    frame = await iframe_element.content_frame()
                    if not frame:
                        continue
                    
                    # Check if iframe has loaded content indicating chat is active
                    try:
                        # Wait for some content to load in the iframe
                        await asyncio.sleep(2)
                        
                        # Try to find input elements in the iframe
                        input_selectors = [
                            'input[type="text"]',
                            'textarea', 
                            'input[placeholder*="message"]',
                            'input[placeholder*="mesaj"]',
                            '[contenteditable="true"]'
                        ]
                        
                        for input_sel in input_selectors:
                            try:
                                input_elem = await frame.wait_for_selector(input_sel, timeout=1000, state='visible')
                                if input_elem:
                                    logger.info(f"✅ Found Palamar chat input: {input_sel}")
                                    
                                    # Store this for later use
                                    self._palamar_frame = frame
                                    self._palamar_input_selector = input_sel
                                    return True
                            except Exception:
                                continue
                        
                        # If no input found, check if there are any interactive elements
                        # Sometimes chat loads in stages
                        frame_content = await frame.content()
                        if len(frame_content) > 1000:  # Some substantial content loaded
                            logger.info("✅ Palamar iframe has loaded substantial content, assuming chat is ready")
                            self._palamar_frame = frame
                            return True
                            
                    except Exception as e:
                        logger.debug(f"Error checking iframe content: {e}")
                        continue
                        
                except Exception as e:
                    logger.debug(f"Iframe {iframe_selector} check failed: {e}")
                    continue
            
            logger.debug("No active Palamar chat interface detected")
            return False
            
        except Exception as e:
            logger.debug(f"Palamar chat interface detection failed: {e}")
            return False

    async def _find_palamar_input(self):
        """Find input element inside Palamar iframe widget."""
        try:
            # First try cached frame and selector if available
            if hasattr(self, '_palamar_frame') and hasattr(self, '_palamar_input_selector'):
                try:
                    cached_input = await self._palamar_frame.wait_for_selector(
                        self._palamar_input_selector, timeout=2000, state='visible'
                    )
                    if cached_input:
                        logger.debug("Using cached Palamar input")
                        return cached_input
                except Exception:
                    logger.debug("Cached Palamar input failed, falling back to full search")
            
            # Common Palamar iframe selectors
            palamar_iframe_selectors = [
                '#_palamar_chat_iframe',
                'iframe[src*="palmate.ai"]',
                'iframe[src*="palamar"]',
                'iframe[title*="Chatbot"]',
                'iframe[title*="Chat"]'
            ]
            
            for iframe_selector in palamar_iframe_selectors:
                try:
                    # Find the iframe
                    iframe_element = await self.page.wait_for_selector(iframe_selector, timeout=2000)
                    if not iframe_element:
                        continue
                        
                    logger.debug(f"Found Palamar iframe: {iframe_selector}")
                    
                    # Get the iframe's content frame
                    frame = await iframe_element.content_frame()
                    if not frame:
                        logger.debug("Could not access iframe content frame")
                        continue
                    
                    # Wait a moment for iframe content to load
                    await asyncio.sleep(1)
                    
                    # Look for input elements in the iframe
                    chat_input_selectors = [
                        'input[type="text"]',
                        'textarea',
                        'input[placeholder*="message"]',
                        'input[placeholder*="mesaj"]',
                        'input[placeholder*="type"]',
                        'input[placeholder*="yaz"]',
                        '.chat-input',
                        '.message-input',
                        '[contenteditable="true"]',
                        'input:not([type="hidden"]):not([type="button"]):not([type="submit"])'
                    ]
                    
                    for input_selector in chat_input_selectors:
                        try:
                            input_element = await frame.wait_for_selector(input_selector, timeout=1000, state='visible')
                            if input_element:
                                logger.info(f"✅ Found Palamar chat input: {input_selector}")
                                
                                # Cache for future use
                                self._palamar_frame = frame
                                self._palamar_input_selector = input_selector
                                return input_element
                        except Exception:
                            continue
                            
                except Exception as e:
                    logger.debug(f"Palamar iframe {iframe_selector} failed: {e}")
                    continue
            
            logger.debug("No Palamar iframe input found")
            return None
            
        except Exception as e:
            logger.debug(f"Palamar input detection failed: {e}")
            return None

    async def _find_input_element_ai(self):
        """AI-powered input element detection."""
        try:
            if 'input' in self._ai_detected_selectors:
                cached_selector = self._ai_detected_selectors['input']
                logger.debug("Using cached AI input selector: %s", cached_selector)
                try:
                    element = await self.page.wait_for_selector(cached_selector, timeout=3000, state='visible')
                    if element:
                        return element
                except Exception:
                    logger.debug("Cached AI selector failed, re-analyzing")
            
            # Get fresh HTML and analyze with AI
            html_content = await self.page.content()
            ai_result = await self.ai_html_analyzer.detect_input_elements(html_content)
            
            if ai_result.get('success') and ai_result.get('input_element'):
                selector = ai_result['input_element']['selector']
                self._ai_detected_selectors['input'] = selector
                logger.info("AI detected input element: %s", selector)
                
                element = await self.page.wait_for_selector(selector, timeout=5000, state='visible')
                return element
            
        except Exception as e:
            logger.debug("AI input detection failed: %s", e)
        
        return None
    
    async def _find_input_element_traditional(self):
        """Traditional input element detection as fallback."""
        for selector in self.input_selectors:
            try:
                element = await self.page.wait_for_selector(
                    selector, timeout=5000, state='visible'
                )
                if element:
                    logger.debug("Input element found with traditional selector: %s", selector)
                    return element
            except Exception:
                continue
        return None

    async def _extract_with_fresh_html(self, last_message_count: int) -> Dict[str, Any]:
        """Extract messages with fresh HTML content - SIMPLIFIED: No retries."""
        try:
            # Wait for page to update
            await asyncio.sleep(2)  # Single wait, no retries
            
            # Get fresh HTML content
            html_content = await self.page.content()
            
            # AI analysis - use extract_messages method for consistency
            ai_result = await self.ai_html_analyzer.extract_messages(html_content, last_message_count, True)
            
            if ai_result.get('success'):
                logger.info(f"AI extracted {len(ai_result.get('bot_messages', []))} bot messages")
                return ai_result
            else:
                logger.warning("AI message extraction failed")
                return {"success": False, "bot_messages": []}
            
        except Exception as e:
            logger.error(f"Fresh HTML extraction failed: {e}")
            return {"success": False, "error": str(e), "bot_messages": []}
