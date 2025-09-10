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
        """Extract bot messages from HTML content.
        
        Args:
            html_content: The HTML content to analyze
            last_message_count: Number of messages seen previously
            is_incremental: Whether this is incremental extraction or full extraction
            
        Returns:
            Dict with success status and extracted bot messages
        """
        try:
            if is_incremental and last_message_count > 0:
                # For incremental extraction, focus on new messages
                result = await self._analyze_html(html_content, last_message_count)
            else:
                # For initial or full extraction
                result = await self.extract_full_conversation(html_content)
                
            if result.get('success'):
                # Convert format to match expected output
                bot_messages = []
                
                # Handle different response formats from AI
                if is_incremental and last_message_count > 0:
                    # For incremental extraction, bot_messages come directly
                    raw_bot_messages = result.get('bot_messages', [])
                    for msg in raw_bot_messages:
                        content = msg.get('text') or msg.get('content', '')
                        if content:
                            bot_messages.append({
                                'content': content,
                                'timestamp': msg.get('timestamp', ''),
                                'id': msg.get('id', ''),
                                'confidence': msg.get('confidence', 1.0)
                            })
                else:
                    # For full extraction, get from conversation array
                    messages = result.get('conversation', [])
                    for msg in messages:
                        # Handle both old format (MESSAGE_CONTENT) and new format (content)
                        content = msg.get('MESSAGE_CONTENT') or msg.get('content', '')
                        sender = msg.get('SEND_BY') or msg.get('sender', '')
                        
                        if (sender == 'BOT' or sender == 'bot') and content:
                            bot_messages.append({
                                'content': content,
                                'timestamp': msg.get('MESSAGE_DATE', ''),
                                'id': msg.get('MESSAGE_ID', ''),
                                'confidence': 1.0  # High confidence for parsed messages
                            })
                
                logger.debug(f"Extracted {len(bot_messages)} bot messages")
                
                if bot_messages:
                    return {
                        'success': True,
                        'bot_messages': bot_messages
                    }
                else:
                    logger.warning("No valid bot messages found in result")
                    return {
                        'success': True,
                        'bot_messages': []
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

    async def _analyze_html(self, html_content: str, last_message_count: int) -> Dict[str, Any]:
        """Core HTML analysis method."""
        try:
            prompt = f"""
Sen bir uzman HTML parsing botusun. Bu chatbot interface HTML'ini analiz et ve TÜM bot mesajlarını çıkar.

KRITIK GÖREV:
1. Sadece BOT/ASSISTANT mesajlarını bul - user mesajlarını ASLA dahil etme
2. Button, link, form elementlerini ignore et
3. Timestamp ve emoji temizle ama METİN KAYBI YAŞAMA
4. Mesajları kronolojik sırayla listele
5. SON {last_message_count} mesajdan sonraki YENİ mesajları özellikle işaretle
6. Her bot mesajını AYRI AYRI kaydet - birleştirme yapma

MESAJ AYIKLAMA:
- Her bot mesajını ayrı bir entry olarak kaydet
- Mesajları karıştırma veya birleştirme
- Her mesajın tam content'ini al
- Duplicate mesajları engelle

ÖZEL DİKKAT - ÇOK ÖNEMLİ:
- Bu HTML'de bot yeni yanıt vermiş olabilir, kaçırma!
- User gönderdiği mesajları ASLA bot mesajı sanma
- Çok kısa metinleri bile dahil et (timestamp olabilir)
- Boş mesajları ignore et ama metin varsa al
- HER MESAJI AYRI TUT, BİRLEŞTİRME

HTML CONTENT:
{html_content}  # FULL HTML - NO LIMIT!

ÇIKTI FORMATI (JSON):
{{
    "success": true,
    "bot_messages": [
        {{
            "text": "Bot mesajının TAM metni - hiçbir karakter kaybetme",
            "position": 1,
            "is_new": true,
            "confidence": 0.95
        }}
    ],
    "total_messages": 3,
    "new_messages": 1,
    "analysis_notes": "Ne buldum, ne kaçırdım detayları"
}}

ÖNEMLI: Sadece geçerli JSON formatında yanıt ver. 
- Hiç açıklama ekleme
- Markdown kullanma (```json koy ama eksik bırakma)
- JSON'u tam kapat
- Virgül ve parantez hatalarına dikkat et
- Metinlerde çift tırnak varsa escape et (\")

Sadece JSON döndür. METİN KAYBI YAŞAMA!
"""
            
            logger.debug("Sending FULL HTML to AI for comprehensive message extraction")
            logger.debug(f"HTML content size: {len(html_content)} characters")
            
            # Configure for large content processing - NO LIMITS
            generation_config = {
                "temperature": 0.1,  # More deterministic for parsing
                "top_p": 0.8,
                "top_k": 40,
                # No token limits - full freedom for AI
            }
            
            response = self.model.generate_content(prompt, generation_config=generation_config)
            
            # Parse AI response
            try:
                # Clean response text (remove markdown formatting)
                response_text = response.text.strip()
                if response_text.startswith('```json'):
                    response_text = response_text[7:]  # Remove ```json
                if response_text.endswith('```'):
                    response_text = response_text[:-3]  # Remove ```
                response_text = response_text.strip()
                
                # Additional cleaning for malformed JSON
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
                logger.info(f"AI extracted {result.get('total_messages', 0)} total messages, {result.get('new_messages', 0)} new")
                return result
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse AI response as JSON: {e}")
                logger.debug(f"AI raw response: {response.text[:1000]}")
                logger.debug(f"Cleaned response: {response_text[:1000]}")
                return {"success": False, "error": "JSON parse error", "bot_messages": []}
                
        except Exception as e:
            logger.error(f"AI message extraction failed: {e}")
            return {"success": False, "error": str(e), "bot_messages": []}
    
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
    
    async def analyze_user_message_patterns(self, html_content: str, recent_user_messages: List[str]) -> Dict[str, Any]:
        """AI-powered user message pattern detection."""
        try:
            prompt = f"""
Bu HTML'de user mesajlarının pattern'lerini analiz et:

SON GÖNDERILEN USER MESAJLARI:
{json.dumps(recent_user_messages, ensure_ascii=False)}

HTML CONTENT:
{html_content}

GÖREV:
1. User mesajlarının CSS pattern'lerini bul
2. Bot mesajlarından nasıl ayırt edileceğini belirle
3. Filtering rules öner

ÇIKTI FORMATI (JSON):
{{
    "success": true,
    "user_patterns": [
        "sağ tarafta konumlanıyor",
        "mavi background color",
        "specific CSS class patterns"
    ],
    "filtering_rules": [
        "right-aligned elements are user messages",
        "blue background indicates user message"
    ],
    "confidence": 0.85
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
            logger.info("AI analyzed user message patterns")
            return result
            
        except Exception as e:
            logger.error(f"AI pattern analysis failed: {e}")
            return {"success": False, "error": str(e)}
    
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

    async def detect_chat_interface_type(self, html_content: str) -> Dict[str, Any]:
        """Detect if page has direct chat interface or needs button click."""
        try:
            prompt = f"""
Bu HTML sayfasını analiz et ve chat interface tipini belirle:

TİP 1: DIRECT_CHAT - Sayfada hemen kullanılabilir chat interface var
- Chat input alanı görünür
- Mesaj gönderim button'u hazır
- Chat conversation area mevcut

TİP 2: HOMEPAGE_WITH_CHAT_BUTTON - Ana sayfa, chat açmak için button tıklaması gerekiyor
- Normal website içeriği
- Chat açma button'u var ama chat interface açık değil

TİP 3: NO_CHAT - Chat özelliği yok veya bulunamıyor

ÖNEMLI: Site arama kutularını chat input'u sanma!

HTML CONTENT:
{html_content}

ÇIKTI FORMATI (JSON):
{{
    "success": true,
    "interface_type": "DIRECT_CHAT",
    "confidence": 0.9,
    "explanation": "Active chat interface detected with input field and message area",
    "chat_elements_found": [
        "chat input field",
        "send button", 
        "message area"
    ],
    "recommendation": "Proceed with direct chat simulation"
}}

Sadece JSON döndür.
"""
            
            response = self.model.generate_content(prompt)
            
            # Clean response text
            response_text = response.text.strip()
            if response_text.startswith('```json'):
                response_text = response_text[7:]
            if response_text.endswith('```'):
                response_text = response_text[:-3]
            response_text = response_text.strip()
            
            result = json.loads(response_text)
            logger.info(f"AI detected interface type: {result.get('interface_type', 'UNKNOWN')}")
            return result
            
        except Exception as e:
            logger.error(f"AI interface type detection failed: {e}")
            return {"success": False, "error": str(e)}

    async def suggest_selectors(self, html_content: str, target_type: str) -> List[str]:
        """AI-powered CSS selector suggestions."""
        try:
            prompt = f"""
Bu HTML'de {target_type} elementleri için en iyi CSS selector'ları öner:

TARGET TYPE: {target_type}
HTML CONTENT:
{html_content}

En spesifik ve güvenilir selector'ları listele.
Sadece selector listesi döndür, JSON array format:

["selector1", "selector2", "selector3"]
"""
            
            response = self.model.generate_content(prompt)
            
            # Clean response text (remove markdown formatting)
            response_text = response.text.strip()
            if response_text.startswith('```json'):
                response_text = response_text[7:]
            if response_text.endswith('```'):
                response_text = response_text[:-3]
            response_text = response_text.strip()
            
            selectors = json.loads(response_text)
            logger.info(f"AI suggested {len(selectors)} selectors for {target_type}")
            return selectors
            
        except Exception as e:
            logger.error(f"AI selector suggestion failed: {e}")
            return []
    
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
