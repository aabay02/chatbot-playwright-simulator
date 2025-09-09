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
    
    def __init__(self, api_key: str, model_name: str = "gemini-2.0-flash-exp"):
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
            
            # Configure for large content processing
            generation_config = {
                "temperature": 0.1,  # More deterministic for parsing
                "top_p": 0.8,
                "top_k": 40,
                "max_output_tokens": 8192,  # Allow longer responses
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
            
            # Configure for large content processing
            generation_config = {
                "temperature": 0.1,  # More deterministic for parsing
                "top_p": 0.8,
                "top_k": 40,
                "max_output_tokens": 8192,  # Allow longer responses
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
