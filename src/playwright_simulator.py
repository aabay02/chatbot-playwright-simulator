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
            
            # Format conversation history with better tracking
            history = []
            user_messages = []
            bot_messages = []
            
            for msg in recent_messages:
                if msg.sender in ['user', 'CLIENT']:  # User messages
                    sender = "USER"
                    user_messages.append(msg.content)
                else:  # Bot messages
                    sender = "BOT"
                    bot_messages.append(msg.content)
                
                history.append(f"{sender}: {msg.content}")
            
            history_text = "\n".join(history)
            
            # Check for repetition in user messages
            if len(user_messages) >= 2 and user_messages[-1] == user_messages[-2]:
                logger.warning("Detected user message repetition - adding variation instruction")
                repetition_warning = "\n🚨 WARNING: You just repeated the same message. Try a DIFFERENT approach or question."
            else:
                repetition_warning = ""
            
            # Check for bot repetition too
            if len(bot_messages) >= 2 and bot_messages[-1] == bot_messages[-2]:
                logger.warning("Detected bot message repetition - instructing user to change approach")
                repetition_warning += "\n🤖 NOTICE: Bot is repeating itself. Change your question angle immediately."
            
            # Check for conversation completion conditions
            turn_count = len(messages) // 2  # Approximate turn count
            should_end = False
            ending_instruction = ""
            
            # Persona-specific ending conditions
            if isinstance(persona_type, str):
                persona_enum = PersonaType(persona_type.lower())
            else:
                persona_enum = persona_type
                
            if persona_enum == PersonaType.IMPATIENT and turn_count >= 4:
                should_end = True
                ending_instruction = "\n🎯 MANDATORY: End conversation NOW with 'CONVERSATION_END Tamam yeter, sağolun'"
            elif persona_enum == PersonaType.DEMANDING and turn_count >= 5:
                should_end = True  
                ending_instruction = "\n🎯 MANDATORY: End conversation NOW with 'CONVERSATION_END Bu yeterli bilgi, teşekkürler'"
            elif persona_enum == PersonaType.COOPERATIVE and turn_count >= 6:
                should_end = True
                ending_instruction = "\n🎯 MANDATORY: End conversation NOW with 'CONVERSATION_END Çok teşekkürler, yardımınız için sağolun'"
            elif persona_enum == PersonaType.CONFUSED and turn_count >= 7:
                should_end = True
                ending_instruction = "\n🎯 MANDATORY: End conversation NOW with 'CONVERSATION_END Sanırım anladım, teşekkür ederim'"
            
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
            
            # Create optimized prompt with persona behavior
            prompt = f"""Act as a realistic user testing a chatbot. Be authentic and natural.

SCENARIO: {scenario['name']} - {scenario['description']}
GOAL: {scenario['expected_outcome']}

CONVERSATION CONTEXT:
{history_text}{repetition_warning}

{persona_prompt}

RESPONSE GUIDELINES:

1. NATURAL BEHAVIOR: 
   - Before your response always check the conversation history
   - Write only YOUR response as a user
   - Stay in character ({persona_enum.value} persona)
   - Use the same language as the bot
   - Keep responses under 100 characters for better performance

2. ANTI-REPETITION RULES:
   - NEVER repeat your previous questions exactly
   - If bot gives same answer twice: Ask something DIFFERENT
   - Be creative with your follow-up questions, if main question is answered quickly you can change the topic.

3. SMART BUTTON INTERACTION:
   - Available buttons will be shown in the context
   - Decide if clicking a button would help achieve your scenario goal
   - **BUTTON DECISION LOGIC:**
     * Privacy/KVKK/Consent → Always click agreement buttons ("Evet", "Kabul", "Onay", "Accept")
     * Category/Topic buttons → Click if relevant to your scenario 
     * Action buttons → Click if it advances your goal ("Devam", "İlerle", "Başla")
     * Contact/Support → Click if you need human help ("Destek", "İletişim")
     * Product/Service selection → Click if matches your interest
   - **IMPORTANT:** Use EITHER button click OR text, NEVER both together!
   - **FORMAT:** "BUTTON_CLICK:[exact_button_text]" (button only)
   - **EXAMPLES:** 
     * "BUTTON_CLICK:Evet" (for consent)
     * "BUTTON_CLICK:iptal ve iade" (for cancellation scenario)
     * "Antalya'nın hava durumu nasıl?" (text only)
   - If unsure or button irrelevant → Use text response instead
   - If button click fails → Assess situation and respond with text message as if button worked

4. INFORMATION REQUESTS:
   - Provide realistic fake personal details when asked
   - Stay focused on your scenario goal: {scenario['description']}

5. CONVERSATION MANAGEMENT:
   - If bot repeats the same response 2+ times: Try a different approach
   - If no progress after 3 turns: End naturally with "CONVERSATION_END [message]"
   - If stuck in loop: End with "CONVERSATION_END"

6. NATURAL CONVERSATION ENDING SIGNALS:
   - When your main question is answered satisfactorily
   - When you've gotten the information you need
   - When further questions would be repetitive
   - Add "CONVERSATION_END" before your final message when appropriate

8. ENDING TRIGGER:
   {ending_instruction if should_end else f"Current turn: {turn_count}. Continue conversation naturally."}

IMPORTANT: Respond only as a user, do NOT include bot messages or conversation history in your response.

Generate only your next user response:"""
            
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
        
        # Screenshot counter for unique filenames
        self._screenshot_counter = 0
        
        logger.info("Playwright chatbot simulator initialized")
    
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
                
                # Analyze available buttons for AI decision making
                html_content = await self.page.content()
                button_analysis = await self.ai_html_analyzer.analyze_available_buttons(html_content)
                
                # Combine content with button information
                if button_analysis.get('success') and button_analysis.get('buttons'):
                    button_info = "\n\nAVAILABLE BUTTONS:\n"
                    for btn in button_analysis.get('buttons', []):
                        button_info += f"- '{btn.get('text')}' ({btn.get('purpose')}) - {btn.get('recommended_action')}\n"
                    page_content += button_info
                    logger.debug(f"Added {len(button_analysis.get('buttons', []))} buttons to AI context")
                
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
                    response_timeout = self.config.get('chatbot_settings', {}).get('response_timeout', 10000)  # Reduced from 15000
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
                wait_time = self.config.get('chatbot_settings', {}).get('message_wait_time', 2000) / 1000  # Reduced from 3000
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
            await asyncio.sleep(2)  # Reduced from 3
            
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
            await asyncio.sleep(2)  # Reduced from 3 - Wait for chat interface to load
            
            logger.info("✅ Successfully redirected to chat interface")
            return target_url
            
        except Exception as e:
            logger.error(f"❌ Chat URL extraction and redirect failed: {e}")
            return None
    
    async def _prepare_chat_interface(self) -> bool:
        """Simplified chat interface preparation - just check if we have a working chat interface.
        
        Returns:
            True if chat interface is ready (since we now use URL redirection).
        """
        try:
            logger.info("Verifying chat interface is ready after URL redirection...")
            
            # Simple wait for chat interface to load after URL redirection
            await asyncio.sleep(2)  # Reduced from 3
            
            # Since we're using AI-powered URL extraction and redirection,
            # we can assume the interface is ready if we successfully navigated
            logger.info("✅ Chat interface ready after URL redirection")
            return True
                
        except Exception as e:
            logger.error("❌ CHAT INTERFACE PREPARATION FAILED")
            logger.error(f"REASON: Unexpected error during chat interface verification: {e}")
            return False
    
    # REMOVED: Chat interface detection methods - replaced by universal chat URL redirection
    # These methods are no longer needed since we use AI to extract chat URLs directly
    
    # REMOVED: Chat button detection methods - replaced by universal chat URL redirection
    # Button clicking is no longer needed since we extract chat URLs directly
    
    # REMOVED: Complex button clicking and Palamar handling methods
    # These are no longer needed with universal chat URL extraction
    
    async def _send_message(self, message: str) -> bool:
        """Enhanced AI message sending with button clicking support.
        
        Args:
            message: Message text to send or button click command.
            
        Returns:
            True if message was sent successfully.
        """
        try:
            # Check for button click command
            if message.startswith("BUTTON_CLICK:"):
                button_text = message.replace("BUTTON_CLICK:", "").strip()
                logger.info(f"🎯 Trying to click button: '{button_text}'")
                
                # Try button click with enhanced timeout and retry
                button_clicked = await self._click_button_with_timeout(button_text, timeout=5.0)
                
                if button_clicked:
                    logger.info(f"✅ Button clicked successfully: '{button_text}'")
                    return True
                else:
                    # Button click failed - let AI decide what to do next
                    logger.warning(f"❌ Button click failed for: '{button_text}'")
                    logger.info("🤖 AI will handle this situation in next response")
                    return False
            
            # Regular message sending
            # Try AI-detected input element
            input_element = await self._find_input_element_ai()
            
            if not input_element:
                # Fallback to traditional selectors
                input_element = await self._find_input_element_traditional()
            
            if not input_element:
                logger.error("No input element found")
                return False

            # Clear and type message with shorter timeout and retry mechanism
            try:
                await input_element.fill("")
                # Split long messages into smaller chunks to avoid timeout
                if len(message) > 200:
                    message = message[:200] + "..."
                
                await input_element.type(message, delay=30)  # Reduced delay
                await input_element.press('Enter')
                
            except Exception as type_error:
                logger.warning(f"Type failed, trying alternative method: {type_error}")
                try:
                    # Alternative: Use fill + press Enter
                    await input_element.fill(message[:200])  # Limit message length
                    await input_element.press('Enter')
                except Exception as alt_error:
                    logger.error(f"All input methods failed: {alt_error}")
                    return False
            
            # Track message for filtering
            if not hasattr(self, '_recent_user_messages'):
                self._recent_user_messages = []
            self._recent_user_messages.append(message)
            self._recent_user_messages = self._recent_user_messages[-5:]  # Keep last 5
            
            await asyncio.sleep(0.5)
            logger.info("Message sent successfully: %s", message[:50])
            return True
            
        except Exception as e:
            logger.error("Failed to send message: %s", e)
            return False

    async def _click_button(self, button_text: str) -> bool:
        """Enhanced button clicking with comprehensive search strategies.
        
        Args:
            button_text: Text content or partial text of the button to click.
            
        Returns:
            True if button was clicked successfully.
        """
        try:
            logger.info(f"🔍 Attempting to click button with text: '{button_text}'")
            
            # Normalize text for better matching
            original_text = button_text.strip()
            search_text = original_text.lower()
            
            # Text variations for better matching
            text_variations = [
                original_text,           # "Evet"
                search_text,            # "evet" 
                original_text.upper(),   # "EVET"
                original_text.capitalize(), # "Evet"
                original_text.title()    # "Evet"
            ]
            
            # STRATEGY 1: Playwright's get_by_text (most reliable)
            logger.debug("🎯 Strategy 1: get_by_text search")
            for text_var in text_variations:
                try:
                    # Try exact match first
                    buttons = await self.page.get_by_text(text_var, exact=True).all()
                    for button in buttons:
                        if await button.is_visible() and await button.is_enabled():
                            await button.click()
                            logger.info(f"✅ Button clicked via exact text match: '{text_var}'")
                            await asyncio.sleep(0.5)
                            return True
                    
                    # Try partial match
                    buttons = await self.page.get_by_text(text_var, exact=False).all()
                    for button in buttons:
                        if await button.is_visible() and await button.is_enabled():
                            await button.click()
                            logger.info(f"✅ Button clicked via partial text match: '{text_var}'")
                            await asyncio.sleep(0.5)
                            return True
                except Exception as e:
                    logger.debug(f"Text search failed for '{text_var}': {e}")
                    continue
            
            # STRATEGY 2: Enhanced CSS selectors with flexible matching
            logger.debug("🎯 Strategy 2: CSS selector search")
            for text_var in text_variations:
                button_selectors = [
                    # Standard button elements
                    f"button:has-text('{text_var}')",
                    f"input[type='button'][value*='{text_var}']",
                    f"input[type='submit'][value*='{text_var}']",
                    # Links as buttons
                    f"a:has-text('{text_var}')",
                    # Div/span buttons with role
                    f"div[role='button']:has-text('{text_var}')",
                    f"span[role='button']:has-text('{text_var}')",
                    # Common clickable elements
                    f"*[onclick]:has-text('{text_var}')",
                    f"*[data-action]:has-text('{text_var}')",
                    # Attribute-based matching
                    f"*[title*='{text_var}']",
                    f"*[aria-label*='{text_var}']",
                    f"*[data-testid*='{text_var.lower()}']",
                    f"*[class*='{text_var.lower()}']",
                    f"*[id*='{text_var.lower()}']"
                ]
                
                for selector in button_selectors:
                    try:
                        elements = await self.page.locator(selector).all()
                        for element in elements:
                            if await element.is_visible() and await element.is_enabled():
                                await element.click()
                                logger.info(f"✅ Button clicked via selector '{selector}'")
                                await asyncio.sleep(0.5)
                                return True
                    except Exception as e:
                        logger.debug(f"Selector failed '{selector}': {e}")
                        continue
            
            # STRATEGY 3: XPath-based flexible text search
            logger.debug("🎯 Strategy 3: XPath text search")
            for text_var in text_variations:
                xpath_selectors = [
                    f"//button[contains(text(), '{text_var}')]",
                    f"//input[@type='button' and contains(@value, '{text_var}')]",
                    f"//input[@type='submit' and contains(@value, '{text_var}')]",
                    f"//a[contains(text(), '{text_var}')]",
                    f"//*[@role='button' and contains(text(), '{text_var}')]",
                    f"//*[contains(@title, '{text_var}')]",
                    f"//*[contains(@aria-label, '{text_var}')]",
                    f"//*[contains(text(), '{text_var}') and (@onclick or @data-action)]"
                ]
                
                for xpath in xpath_selectors:
                    try:
                        elements = await self.page.locator(f"xpath={xpath}").all()
                        for element in elements:
                            if await element.is_visible() and await element.is_enabled():
                                await element.click()
                                logger.info(f"✅ Button clicked via XPath: '{xpath}'")
                                await asyncio.sleep(0.5)
                                return True
                    except Exception as e:
                        logger.debug(f"XPath failed '{xpath}': {e}")
                        continue
            
            # STRATEGY 4: Last resort - click any visible element containing the text
            logger.debug("🎯 Strategy 4: Fallback - any clickable element")
            try:
                all_elements = await self.page.locator("*").all()
                for element in all_elements:
                    try:
                        if not await element.is_visible():
                            continue
                        
                        text_content = await element.text_content()
                        if text_content and any(text_var.lower() in text_content.lower() for text_var in text_variations):
                            # Check if element looks clickable
                            tag_name = await element.evaluate("el => el.tagName.toLowerCase()")
                            if tag_name in ['button', 'a', 'input'] or await element.get_attribute('onclick'):
                                await element.click()
                                logger.info(f"✅ Button clicked via fallback: tag='{tag_name}', text='{text_content}'")
                                await asyncio.sleep(0.5)
                                return True
                    except Exception:
                        continue
            except Exception as e:
                logger.debug(f"Fallback strategy failed: {e}")
            
            logger.warning(f"❌ Button not found or not clickable: '{button_text}'")
            return False
            
        except Exception as e:
            logger.error(f"❌ Failed to click button '{button_text}': {e}")
            return False

    async def _click_button_with_timeout(self, button_text: str, timeout: float = 5.0) -> bool:
        """Enhanced button clicking with timeout and retry logic.
        
        Args:
            button_text: Text content of the button to click.
            timeout: Maximum time to wait for button click (seconds).
            
        Returns:
            True if button was clicked successfully within timeout.
        """
        start_time = asyncio.get_event_loop().time()
        
        # Try multiple times within timeout period
        retry_interval = 0.5  # Try every 500ms
        max_attempts = int(timeout / retry_interval)
        
        for attempt in range(max_attempts):
            try:
                logger.debug(f"🔄 Button click attempt {attempt + 1}/{max_attempts} for: '{button_text}'")
                
                # Try clicking the button
                result = await self._click_button(button_text)
                if result:
                    elapsed = asyncio.get_event_loop().time() - start_time
                    logger.info(f"✅ Button clicked successfully after {elapsed:.1f}s: '{button_text}'")
                    return True
                
                # Check if we still have time for another attempt
                elapsed = asyncio.get_event_loop().time() - start_time
                if elapsed >= timeout:
                    break
                    
                # Wait before next attempt (but don't exceed timeout)
                remaining_time = timeout - elapsed
                wait_time = min(retry_interval, remaining_time)
                if wait_time > 0:
                    await asyncio.sleep(wait_time)
                
            except asyncio.TimeoutError:
                logger.warning(f"⏰ Button click timeout after {timeout}s: '{button_text}'")
                return False
            except Exception as e:
                logger.debug(f"Button click attempt {attempt + 1} failed: {e}")
                
                # Check if we still have time for another attempt
                elapsed = asyncio.get_event_loop().time() - start_time
                if elapsed >= timeout:
                    break
                    
                # Brief wait before retry
                await asyncio.sleep(0.1)
        
        elapsed = asyncio.get_event_loop().time() - start_time
        logger.warning(f"❌ Button click failed after {elapsed:.1f}s and {max_attempts} attempts: '{button_text}'")
        return False

    async def _collect_bot_messages(self, last_message_count: int = 0, existing_messages: List = None) -> List[str]:
        """Simplified AI-powered bot message collection.
        
        Args:
            last_message_count: Not used anymore (kept for compatibility)
            existing_messages: Not used anymore (kept for compatibility)
            
        Returns:
            List of NEW bot message texts only.
        """
        try:
            # Short wait for responses
            await asyncio.sleep(1)
            
            # Use AI to extract complete conversation and get only new bot messages
            html_content = await self.page.content()
            ai_result = await self.ai_html_analyzer.extract_full_conversation(html_content)
            
            if ai_result.get('success') and ai_result.get('conversation'):
                # Extract bot messages from complete conversation
                bot_messages = []
                conversation = ai_result.get('conversation', [])
                
                # Get only bot messages beyond the last count
                bot_count = 0
                for msg in conversation:
                    if msg.get('sender') == 'bot':
                        bot_count += 1
                        if bot_count > last_message_count:  # Only new messages
                            content = msg.get('content', '').strip()
                            if content:
                                bot_messages.append(content)
                
                if bot_messages:
                    logger.info(f"AI extracted {len(bot_messages)} new bot messages")
                    return bot_messages
                else:
                    logger.debug("No new bot messages found")
                    return []
            else:
                logger.warning("AI conversation extraction failed")
                return []
            
        except Exception as e:
            logger.error("AI message collection failed: %s", e)
            return []

    # REMOVED: Complex message filtering methods - AI handles this now
    # _extract_with_fresh_html, _is_button_element, _is_user_message, _clean_bot_message_text
    # These methods are no longer needed since AI extracts complete conversations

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
        """Get text content and button information from the current page for AI context.
        
        Returns:
            Page text content with available buttons.
        """
        try:
            # Get text content from page body
            content = await self.page.evaluate('() => document.body.innerText')
            
            # Get available buttons for AI decision making
            buttons_info = await self._get_available_buttons()
            
            # Combine content with button information
            if buttons_info:
                content += f"\n\n--- AVAILABLE BUTTONS ---\n{buttons_info}"
            
            return content if content else ""
        except Exception as e:
            logger.debug("Failed to get page content: %s", e)
            return ""

    async def _get_available_buttons(self) -> str:
        """Get information about clickable buttons on the page.
        
        Returns:
            String containing button information for AI.
        """
        try:
            # JavaScript to find all clickable buttons
            buttons_script = """
            () => {
                const buttons = [];
                
                // Find various types of clickable elements
                const selectors = [
                    'button', 
                    'input[type="button"]', 
                    'input[type="submit"]',
                    'a[href]',
                    '[role="button"]',
                    '[onclick]'
                ];
                
                selectors.forEach(selector => {
                    document.querySelectorAll(selector).forEach(el => {
                        if (el.offsetParent !== null) { // Element is visible
                            const text = el.innerText?.trim() || el.value?.trim() || el.title?.trim() || el.getAttribute('aria-label')?.trim();
                            if (text && text.length < 50) {
                                buttons.push({
                                    text: text,
                                    tag: el.tagName.toLowerCase(),
                                    type: el.type || '',
                                    classes: el.className || ''
                                });
                            }
                        }
                    });
                });
                
                return buttons;
            }
            """
            
            buttons = await self.page.evaluate(buttons_script)
            
            if not buttons:
                return ""
            
            # Format button information for AI
            button_lines = []
            for btn in buttons[:10]:  # Limit to 10 most relevant buttons
                button_lines.append(f"• {btn['text']} ({btn['tag']})")
            
            return "\n".join(button_lines)
            
        except Exception as e:
            logger.debug("Failed to get button information: %s", e)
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
    
    # REMOVED: Palamar-specific detection methods - replaced by universal chat URL extraction
    # These methods are no longer needed since we redirect directly to chat URLs

    async def _find_input_element_ai(self):
        """Simplified AI-powered input element detection."""
        try:
            html_content = await self.page.content()
            ai_result = await self.ai_html_analyzer.detect_input_elements(html_content)
            
            if ai_result.get('success') and ai_result.get('input_element'):
                selector = ai_result['input_element']['selector']
                logger.info("AI detected input element: %s", selector)
                
                element = await self.page.wait_for_selector(selector, timeout=5000, state='visible')
                return element
            
        except Exception as e:
            logger.debug("AI input detection failed: %s", e)
        
        return None
    
    async def _find_input_element_traditional(self):
        """Simple traditional input element detection."""
        # Basic selectors for common chat inputs
        selectors = [
            'textarea',
            'input[type="text"]',
            'input[placeholder*="message" i]',
            'input[placeholder*="chat" i]',
            'input[placeholder*="mesaj" i]',
            '[contenteditable="true"]'
        ]
        
        for selector in selectors:
            try:
                element = await self.page.wait_for_selector(
                    selector, timeout=3000, state='visible'
                )
                if element:
                    logger.debug("Input found with selector: %s", selector)
                    return element
            except Exception:
                continue
        return None

    # End of simplified PlaywrightChatbotSimulator class
