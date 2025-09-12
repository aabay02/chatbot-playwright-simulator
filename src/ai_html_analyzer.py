"""
AI-powered HTML analysis for dynamic chatbot message extraction.
Uses LLM to intelligently parse chatbot interfaces instead of hardcoded selectors.
"""
import asyncio
import json
import logging
from typing import List, Dict, Any, Optional
import google.generativeai as genai
from datetime import datetime

logger = logging.getLogger(__name__)

class AIHTMLAnalyzer:
    """AI-powered HTML analyzer for dynamic chatbot message extraction."""
    
    def __init__(self, api_key: str, model_name: str = "gemini-2.0-flash"):
        """Initialize AI HTML analyzer."""
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel(model_name)
        logger.info(f"AI HTML analyzer initialized with model: {model_name}")
    
    async def extract_messages(self, html_content: str, last_message_count: int, is_incremental: bool = True) -> Dict[str, Any]:
        """Simplified message extraction - always uses complete conversation extraction.
        
        Args:
            html_content: The HTML content to analyze
            last_message_count: Number of messages seen previously (for compatibility)
            is_incremental: Not used anymore (kept for compatibility)
            
        Returns:
            Dict with success status and extracted bot messages
        """
        try:
            # Always use complete conversation extraction for simplicity
            result = await self.extract_full_conversation(html_content)
                
            if result.get('success'):
                # Extract bot messages from complete conversation
                bot_messages = []
                conversation = result.get('conversation', [])
                
                # Get only bot messages beyond the last count
                bot_count = 0
                for msg in conversation:
                    if msg.get('sender') == 'bot':
                        bot_count += 1
                        if bot_count > last_message_count:  # Only new messages
                            content = msg.get('content', '').strip()
                            if content:
                                bot_messages.append({
                                    'content': content,
                                    'timestamp': '',
                                    'id': '',
                                    'confidence': 1.0
                                })
                
                logger.debug(f"Extracted {len(bot_messages)} new bot messages")
                return {
                    'success': True,
                    'bot_messages': bot_messages
                }
            else:
                logger.warning(f"AI extraction failed: {result}")
                return {'success': False, 'bot_messages': []}
                
        except Exception as e:
            logger.error(f"Message extraction failed: {e}")
            return {'success': False, 'bot_messages': []}

    async def extract_full_conversation(self, html_content: str) -> Dict[str, Any]:
        """Extract complete conversation from final HTML - no incremental tracking."""
        try:
            prompt = f"""
Sen bir uzman HTML parsing botusun. Bu chatbot interface HTML'ini analiz et ve TÜM konuşmayı çıkar.

KRITIK GÖREV:
1. HTML'deki TÜM mesajları kronolojik sırayla listele
2. Her mesajı BOT mu USER mı olduğunu belirle
3. Button, link, form elementlerini ignore et
4. Timestamp ve emoji temizle ama METİN KAYBI YAŞAMA
5. Botun açılınca verdiği ilk karşılama mesajlarını birleştir
6. HER MESAJI AYRI VE TEMİZ OLARAK AYIKLA

MESAJ AYIKLAMA KURALLARI:
- Her mesajı ayrı bir entry olarak kaydet, Mesajları karıştırma veya birleştirme(ilk bot mesajlarını hariç onları birleştir)
- Her mesajın content'ini tam ve temiz al
- Boş mesajları ignore et
- Mesaj sıralamasını koru (kronolojik)

ÖZEL DİKKAT - ÇOK ÖNEMLİ:
- Bu HTML COMPLETE conversation içeriyor
- User ve Bot mesajlarını doğru ayırt et
- Boş mesajları ignore et ama metin varsa al
- Conversation flow'u koru
- Turn-based conversation oluştur (Bot->User->Bot->User)
- HER MESAJIN BAŞLANGIÇ VE SONUNU NET OLARAK BELİRLE
- MESAJLARI BİRLEŞTİRME, HER MESAJI AYRI TUT

HTML CONTENT:
{html_content}

ÇIKTI FORMATI (JSON):
{{
    "success": true,
    "conversation": [
        {{
            "sender": "bot",
            "content": "Bot mesajının TAM metni",
            "order": 1
        }},
        {{
            "sender": "user", 
            "content": "User mesajının TAM metni",
            "order": 2
        }}
    ],
    "total_messages": 8,
    "bot_messages": 4,
    "user_messages": 4,
    "analysis_notes": "Conversation summary without message grouping"
}}

Sadece JSON döndür. MESAJLARI BİRLEŞTİR, TURN-BASED YAP!
"""
            
            logger.debug("Sending FULL HTML to AI for COMPLETE conversation extraction")
            logger.debug(f"HTML content size: {len(html_content)} characters")
            
            # Configure for large content processing - NO LIMITS
            generation_config = {
                "temperature": 0.1,  # More deterministic for parsing
                "top_p": 0.8,
                "top_k": 40,
                # No token limits - full freedom for AI
            }
            
            response = self.model.generate_content(prompt, generation_config=generation_config)
            
            # Clean response text (remove markdown formatting)
            response_text = response.text.strip()
            if response_text.startswith('```json'):
                response_text = response_text[7:]  # Remove ```json
            if response_text.endswith('```'):
                response_text = response_text[:-3]  # Remove ```
            response_text = response_text.strip()
            
            result = json.loads(response_text)
            logger.info(f"AI extracted COMPLETE conversation: {result.get('total_messages', 0)} total messages")
            return result
            
        except Exception as e:
            logger.error(f"AI complete conversation extraction failed: {e}")
            return {"success": False, "error": str(e), "conversation": []}

    # REMOVED: Incremental message extraction - only using complete conversation extraction now
    
    async def detect_input_elements(self, html_content: str) -> Dict[str, Any]:
        """AI-powered detection of input elements and send buttons."""
        try:
            prompt = f"""
Bu chatbot interface HTML'inde mesaj gönderme elementlerini bul:

GÖREV:
1. Text input alanını bul (textarea, input[type=text] vb.)
2. Send button'ını bul 
3. Her element için CSS selector öner

HTML CONTENT:
{html_content}

ÇIKTI FORMATI (JSON):
{{
    "success": true,
    "input_element": {{
        "selector": "textarea",
        "type": "textarea",
        "confidence": 0.9
    }},
    "send_button": {{
        "selector": "button[type='submit']",
        "type": "button",
        "confidence": 0.8
    }},
    "recommendations": ["Enter tuşu da çalışabilir", "Form submit event dinle"]
}}

Sadece JSON döndür.
"""
            
            response = self.model.generate_content(prompt)
            
            # Clean response text (remove markdown formatting)
            response_text = response.text.strip()
            if response_text.startswith('```json'):
                response_text = response_text[7:]
            if response_text.endswith('```'):
                response_text = response_text[:-3]
            response_text = response_text.strip()
            
            result = json.loads(response_text)
            logger.info("AI detected input elements successfully")
            return result
            
        except Exception as e:
            logger.error(f"AI input detection failed: {e}")
            return {"success": False, "error": str(e)}
    
    # REMOVED: analyze_user_message_patterns method - not used with AI conversation extraction
    
    async def detect_chat_button(self, html_content: str) -> Dict[str, Any]:
        """AI-powered chat button detection with smart filtering."""
        try:
            prompt = f"""
Bu HTML'de CHATBOT açmak için kullanılan button/link'leri bul. Normal site arama kutularını IGNORE et!

ARANAN CHAT BUTTON ÖZELLİKLERİ:
✅ "Chat", "Canlı Destek", "Yardım", "Destek", "Sohbet" metinli elementler
✅ Sağ alt köşede floating chat widget'ları  
✅ Chat icon'lu elementler (💬, chat symbols)
✅ "Bizimle İletişime Geçin", "Online Destek" türü linkler
✅ Chat bot opening trigger'ları

❌ IGNORE EDILECEKLER:
❌ Site arama kutuları ("Arama", "Search", "Ürün ara" gibi)
❌ Newsletter signup form'ları
❌ Login/Register input'ları
❌ Ürün filtreleme kutuları
❌ Genel navigation input'ları

DETECT EDİLECEK PATTERN'LER:
- position: fixed/absolute ile sağ altta konumlanmış elementler
- chat, support, help, destek keyword'leri içeren button'lar
- Messenger, WhatsApp benzeri chat icon'ları
- "Canlı" keyword'ü ile başlayan button'lar

HTML CONTENT:
{html_content}

ÇIKTI FORMATI (JSON):
{{
    "success": true,
    "chat_buttons": [
        {{
            "selector": "button.chat-widget",
            "text": "Canlı Destek",
            "type": "floating_widget",
            "position": "bottom-right",
            "confidence": 0.9,
            "reason": "Floating chat widget with chat keywords"
        }}
    ],
    "total_found": 1,
    "analysis_notes": "Chat button detection summary"
}}

ÖNEMLI: Sadece GERÇEK CHAT button'larını döndür, site arama kutularını ASLA dahil etme!
Sadece JSON döndür.
"""
            
            logger.debug("AI analyzing HTML for chat buttons")
            
            generation_config = {
                "temperature": 0.1,
                "top_p": 0.8,
                "top_k": 40,
                # No token limits - full freedom for AI
            }
            
            response = self.model.generate_content(prompt, generation_config=generation_config)
            
            # Clean response text
            response_text = response.text.strip()
            if response_text.startswith('```json'):
                response_text = response_text[7:]
            if response_text.endswith('```'):
                response_text = response_text[:-3]
            response_text = response_text.strip()
            
            # Additional cleaning for malformed JSON
            if not response_text.startswith('{'):
                start_idx = response_text.find('{')
                if start_idx != -1:
                    response_text = response_text[start_idx:]
            
            if not response_text.endswith('}'):
                end_idx = response_text.rfind('}')
                if end_idx != -1:
                    response_text = response_text[:end_idx + 1]
            
            result = json.loads(response_text)
            logger.info(f"AI found {result.get('total_found', 0)} potential chat buttons")
            return result
            
        except Exception as e:
            logger.error(f"AI chat button detection failed: {e}")
            return {"success": False, "error": str(e), "chat_buttons": []}

    # REMOVED: Duplicate and unused detection methods
    # - detect_chat_interface_type: Replaced by universal URL extraction  
    # - analyze_user_message_patterns: Not needed with AI conversation extraction
    # - suggest_selectors: Not used anymore
    # - Duplicate detect_chat_button: Only one version kept
    
    async def detect_chat_button(self, html_content: str) -> Dict[str, Any]:
        """AI-powered chat button detection for homepage/website navigation."""
        try:
            prompt = f"""
Bu web sitesi HTML'inde chatbot açmak için tıklanacak elementleri bul:

ARANACAK CHAT BUTTON TÜRLERİ:
1. "Chat", "Canlı Destek", "Yardım", "Destek", "İletişim" metinli button'lar
2. Sağ alt köşede floating chat widget'ları (position: fixed, bottom, right)  
3. Chat icon'lu elementler (💬, chat, message, support icons)
4. "Bizimle İletişime Geçin", "Online Destek" türü linkler
5. Chatbot, LiveChat, Intercom, Zendesk chat widget'ları
6. "Help", "Support", "Contact" menulerindeki chat linkleri
7. **IFRAME CHAT WIDGET'LARI**: Palamar, Palmate, Tawk.to gibi iframe tabanlı chat sistemleri
8. **HİDDEN/İNVISIBLE CHAT ELEMENTLER**: width:0, height:0 olan ama iframe içeren chat container'lar

ÖZELLİKLE DİKKAT EDİLECEKLER:
- PALAMAR CHAT: "_palamar_entrypoint", "_palamar_chat_iframe" gibi ID'ler
- IFRAME CHAT: src="palmate.ai", "tawk.to", "crisp.chat" gibi URL'ler 
- HİDDEN CONTAINER'LAR: width/height 0 olan ama pointer-events:auto olan elementler
- FLOATING WIDGETS: position:fixed + bottom/right + z-index yüksek
- Chat açılınca genellikle popup/modal/iframe açılır veya expand olur

PALAMAR/IFRAME DETECTION RULE:
- Eğer "_palamar_entrypoint" veya "_palamar_chat_iframe" ID'li element varsa bu %100 chat widget'dır
- Iframe src'sinde "palmate.ai", "palamar" varsa bu chat iframe'idir
- "pointer-events: auto" olan iframe'ler tıklanabilir chat widget'dır

HTML CONTENT:
{html_content}

ÇIKTI FORMATI (JSON):
{{
    "success": true,
    "chat_buttons": [
        {{
            "selector": "#_palamar_entrypoint",
            "text": "Chat Widget",
            "type": "iframe_widget",
            "confidence": 1.0,
            "position": "floating",
            "description": "Palamar chat iframe widget"
        }},
        {{
            "selector": ".chat-widget-button",
            "text": "Canlı Destek",
            "type": "floating_widget",
            "confidence": 0.95,
            "position": "bottom-right",
            "description": "Floating chat widget button"
        }}
    ],
    "best_option": {{
        "selector": "#_palamar_entrypoint",
        "confidence": 1.0,
        "reason": "Confirmed Palamar chat iframe widget"
    }},
    "analysis": "Found Palamar iframe chat widget with high confidence"
}}

CRITICAL: Return ONLY valid JSON format.
- No explanations outside JSON
- Complete JSON structure
- All brackets and braces closed
- Escape quotes in text (\\")

Sadece JSON döndür. Chat button bulunamazsa success: false döndür.
"""
            
            logger.debug("Sending HTML to AI for chat button detection")
            logger.debug(f"HTML content size: {len(html_content)} characters")
            
            # Configure for chat button detection
            generation_config = {
                "temperature": 0.1,
                "top_p": 0.8,
                "top_k": 40,
                # No token limits - full freedom for AI
            }
            
            response = self.model.generate_content(prompt, generation_config=generation_config)
            
            # Clean response text (remove markdown formatting)
            response_text = response.text.strip()
            if response_text.startswith('```json'):
                response_text = response_text[7:]
            if response_text.endswith('```'):
                response_text = response_text[:-3]
            
            # Additional cleaning for malformed JSON
            response_text = response_text.strip()
            if not response_text.startswith('{'):
                # Find the first { character
                start_idx = response_text.find('{')
                if start_idx != -1:
                    response_text = response_text[start_idx:]
            
            if not response_text.endswith('}'):
                # Find the last } character
                end_idx = response_text.rfind('}')
                if end_idx != -1:
                    response_text = response_text[:end_idx + 1]
            
            result = json.loads(response_text)
            logger.info("AI chat button detection completed successfully")
            return result
            
        except Exception as e:
            logger.error(f"AI chat button detection failed: {e}")
            return {"success": False, "error": str(e), "chat_buttons": []}

    async def extract_chat_urls(self, html_content: str) -> Dict[str, Any]:
        """AI-powered chat iframe URL extraction from website HTML."""
        try:
            prompt = f"""
Sen bir uzman HTML parsing botusun. Bu website HTML'inde chat widget iframe URL'lerini bul ve çıkart:

ARANACAK CHAT URL TÜRLERİ:
1. **IFRAME CHAT WIDGETS**: src attribute'unda chat URL'i olan iframe'ler
2. **POPULAR CHAT PLATFORMS**:
   - Palamar/Palmate: palmate.ai, palamar.ai
   - Tawk.to: tawk.to
   - Intercom: widget.intercom.io
   - Zendesk: static.zdassets.com
   - LiveChat: secure.livechatinc.com
   - Crisp: client.crisp.chat
   - Freshworks: wchat.freshchat.com
   - Drift: js.driftt.com

3. **CHAT URL PATTERNS**:
   - /webchat/, /chat/, /widget/
   - ?token=, ?key=, ?id=
   - chat.*, support.*, help.*

EXTRACTION RULES:
- Sadece iframe src URL'lerini çıkart
- Full URL formatında döndür (https://...)
- Chat ile ilgili olmayan iframe'leri ignore et
- En yüksek confidence'a sahip URL'i best_option olarak seç

HTML CONTENT:
{html_content}

ÇIKTI FORMATI (JSON):
{{
    "success": true,
    "chat_urls": [
        {{
            "url": "https://public.palmate.ai/webchat/?token=123...",
            "platform": "Palamar",
            "confidence": 1.0,
            "iframe_id": "_palamar_chat_iframe",
            "description": "Palamar chat widget iframe"
        }},
        {{
            "url": "https://widget.intercom.io/widget/abc123",
            "platform": "Intercom", 
            "confidence": 0.9,
            "iframe_id": "intercom-frame",
            "description": "Intercom chat widget"
        }}
    ],
    "best_option": {{
        "url": "https://public.palmate.ai/webchat/?token=123...",
        "platform": "Palamar",
        "confidence": 1.0,
        "reason": "High confidence Palamar chat iframe"
    }},
    "analysis": "Found 2 chat iframe URLs, Palamar has highest confidence"
}}

CRITICAL: Return ONLY valid JSON format.
- No explanations outside JSON
- Complete JSON structure
- All brackets and braces closed
- Escape quotes in text (\\")

Sadece JSON döndür. Chat URL bulunamazsa success: false döndür.
"""
            
            logger.debug("Sending HTML to AI for chat URL extraction")
            logger.debug(f"HTML content size: {len(html_content)} characters")
            
            # Configure for chat URL extraction
            generation_config = {
                "temperature": 0.1,
                "top_p": 0.8,
                "top_k": 40,
                # No token limits - full freedom for AI
            }
            
            response = self.model.generate_content(prompt, generation_config=generation_config)
            
            # Clean response text (remove markdown formatting)
            response_text = response.text.strip()
            if response_text.startswith('```json'):
                response_text = response_text[7:]
            if response_text.endswith('```'):
                response_text = response_text[:-3]
            
            # Additional cleaning for malformed JSON
            response_text = response_text.strip()
            if not response_text.startswith('{'):
                # Find the first { character
                start_idx = response_text.find('{')
                if start_idx != -1:
                    response_text = response_text[start_idx:]
            
            if not response_text.endswith('}'):
                # Find the last } character
                end_idx = response_text.rfind('}')
                if end_idx != -1:
                    response_text = response_text[:end_idx + 1]
            
            result = json.loads(response_text)
            logger.info("AI chat URL extraction completed successfully")
            return result
            
        except Exception as e:
            logger.error(f"AI chat URL extraction failed: {e}")
            return {'success': False, 'chat_urls': [], 'best_option': None, 'analysis': f'Extraction failed: {e}'}

    async def analyze_available_buttons(self, html_content: str) -> dict:
        """Analyze HTML to find all clickable buttons and their purposes.
        
        Args:
            html_content: Full HTML content of the page
            
        Returns:
            Dict with button analysis results
        """
        try:
            logger.info("🔍 Analyzing available buttons on page")
            
            prompt = f"""HTML SAYFASINDAKİ TÜM TIKLANABİLİR BUTONLARI ANALİZ ET VE LİSTELE:

HTML İÇERİK:
{html_content}

GÖREV:
1. Tüm tıklanabilir elementleri bul (button, input[type=button], input[type=submit], a, div[role=button], vb.)
2. Her butonun görünür metnini tespit et
3. Butonun amacını analiz et (KVKK onayı, kategori seçimi, aksiyon, vb.)
4. Butonun tıklanabilir olup olmadığını değerlendir

ÇIKTI FORMATI (JSON):
{{
    "success": true,
    "buttons": [
        {{
            "text": "Evet",
            "purpose": "KVKK consent approval",
            "element_type": "button",
            "css_selector": "button.consent-btn",
            "clickable": true,
            "recommended_action": "click for consent"
        }},
        {{
            "text": "Hava Durumu",
            "purpose": "Category selection",
            "element_type": "div",
            "css_selector": "div[data-category='weather']",
            "clickable": true,
            "recommended_action": "click if weather related query"
        }}
    ],
    "total_buttons": 5,
    "analysis_notes": "Page contains consent button and category selectors"
}}

Sadece JSON döndür.
"""

            generation_config = genai.types.GenerationConfig(
                max_output_tokens=2000,
                temperature=0.1,
                candidate_count=1
            )
            
            response = self.model.generate_content(prompt, generation_config=generation_config)
            
            # Clean response text
            response_text = response.text.strip()
            if response_text.startswith('```json'):
                response_text = response_text[7:]
            if response_text.endswith('```'):
                response_text = response_text[:-3]
            response_text = response_text.strip()
            
            # Additional cleaning for malformed JSON
            if not response_text.startswith('{'):
                start_idx = response_text.find('{')
                if start_idx != -1:
                    response_text = response_text[start_idx:]
            
            if not response_text.endswith('}'):
                end_idx = response_text.rfind('}')
                if end_idx != -1:
                    response_text = response_text[:end_idx + 1]
            
            result = json.loads(response_text)
            button_count = len(result.get('buttons', []))
            logger.info(f"🎯 AI found {button_count} clickable buttons on page")
            
            # Log button details for debugging
            for btn in result.get('buttons', []):
                logger.debug(f"  📍 Button: '{btn.get('text')}' ({btn.get('purpose')}) - {btn.get('element_type')}")
            
            return result
            
        except Exception as e:
            logger.error(f"AI button analysis failed: {e}")
            return {"success": False, "error": str(e), "buttons": []}
