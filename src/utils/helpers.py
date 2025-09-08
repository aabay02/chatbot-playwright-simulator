"""
Yardımcı fonksiyonlar modülü
"""

import json
import logging
from typing import Dict, Any, List
from pathlib import Path
import aiofiles
import asyncio

logger = logging.getLogger(__name__)


async def load_scenario(scenario_path: str) -> Dict[str, Any]:
    """Senaryo dosyasını asenkron olarak yükle"""
    try:
        async with aiofiles.open(scenario_path, 'r', encoding='utf-8') as f:
            content = await f.read()
            return json.loads(content)
    except Exception as e:
        logger.error(f"Senaryo yüklenirken hata: {e}")
        raise


async def save_json(data: Dict[str, Any], file_path: str) -> None:
    """JSON verilerini asenkron olarak kaydet"""
    try:
        # Dizini oluştur
        Path(file_path).parent.mkdir(parents=True, exist_ok=True)
        
        async with aiofiles.open(file_path, 'w', encoding='utf-8') as f:
            await f.write(json.dumps(data, ensure_ascii=False, indent=2))
        
        logger.info(f"Dosya kaydedildi: {file_path}")
    except Exception as e:
        logger.error(f"Dosya kaydedilirken hata: {e}")
        raise


def validate_scenario(scenario: Dict[str, Any]) -> bool:
    """Senaryo dosyasını doğrula"""
    required_fields = ['name', 'chatbot_type', 'chatbot_url', 'messages']
    
    for field in required_fields:
        if field not in scenario:
            logger.error(f"Senaryo dosyasında gerekli alan eksik: {field}")
            return False
    
    # Mesajları kontrol et
    messages = scenario.get('messages', [])
    if not isinstance(messages, list) or len(messages) == 0:
        logger.error("Senaryo dosyasında geçerli mesajlar bulunamadı")
        return False
    
    for i, message in enumerate(messages):
        if not isinstance(message, dict) or 'text' not in message:
            logger.error(f"Mesaj {i+1} geçersiz format")
            return False
    
    return True


def detect_chatbot_type(url: str) -> str:
    """URL'den chatbot tipini tespit et"""
    url_lower = url.lower()
    
    if 'chat.openai.com' in url_lower or 'chatgpt' in url_lower:
        return 'chatgpt'
    elif 'claude.ai' in url_lower:
        return 'claude'
    elif 'gemini.google.com' in url_lower or 'bard.google.com' in url_lower:
        return 'gemini'
    else:
        return 'generic'


async def create_example_scenarios() -> None:
    """Örnek senaryo dosyalarını oluştur"""
    scenarios = [
        {
            "name": "basit_sohbet",
            "description": "Basit sohbet testi",
            "chatbot_type": "generic",
            "chatbot_url": "https://chat.openai.com/",
            "messages": [
                {
                    "text": "Merhaba, nasılsın?",
                    "wait_time": 2
                },
                {
                    "text": "Python programlama hakkında bilgi verir misin?",
                    "wait_time": 3
                },
                {
                    "text": "Basit bir kod örneği yazabilir misin?",
                    "wait_time": 3
                }
            ]
        },
        {
            "name": "teknik_sorular",
            "description": "Teknik sorular testi",
            "chatbot_type": "generic",
            "chatbot_url": "https://chat.openai.com/",
            "messages": [
                {
                    "text": "Machine learning nedir?",
                    "wait_time": 3
                },
                {
                    "text": "Supervised learning ile unsupervised learning arasındaki fark nedir?",
                    "wait_time": 4
                },
                {
                    "text": "Neural network nasıl çalışır?",
                    "wait_time": 4
                }
            ]
        },
        {
            "name": "yaratici_yazim",
            "description": "Yaratıcı yazım testi",
            "chatbot_type": "generic", 
            "chatbot_url": "https://chat.openai.com/",
            "messages": [
                {
                    "text": "Kısa bir hikaye yazar mısın?",
                    "wait_time": 5
                },
                {
                    "text": "Bu hikayeyi devam ettir",
                    "wait_time": 5
                },
                {
                    "text": "Hikayeyi farklı bir şekilde bitir",
                    "wait_time": 4
                }
            ]
        }
    ]
    
    # Scenarios klasörünü oluştur
    Path("scenarios").mkdir(exist_ok=True)
    
    for scenario in scenarios:
        file_path = f"scenarios/{scenario['name']}.json"
        await save_json(scenario, file_path)
    
    logger.info("Örnek senaryo dosyaları oluşturuldu")


def format_duration(seconds: float) -> str:
    """Saniyeyi okunabilir formata çevir"""
    if seconds < 60:
        return f"{seconds:.1f} saniye"
    elif seconds < 3600:
        minutes = seconds // 60
        remaining_seconds = seconds % 60
        return f"{int(minutes)} dakika {remaining_seconds:.1f} saniye"
    else:
        hours = seconds // 3600
        remaining_minutes = (seconds % 3600) // 60
        return f"{int(hours)} saat {int(remaining_minutes)} dakika"


def sanitize_filename(filename: str) -> str:
    """Dosya adını güvenli hale getir"""
    import re
    # Güvenli olmayan karakterleri kaldır
    safe_filename = re.sub(r'[<>:"/\\|?*]', '_', filename)
    # Boşlukları alt çizgi ile değiştir
    safe_filename = safe_filename.replace(' ', '_')
    # Çoklu alt çizgileri tek alt çizgi yap
    safe_filename = re.sub(r'_+', '_', safe_filename)
    # Başta ve sonda alt çizgi varsa kaldır
    safe_filename = safe_filename.strip('_')
    
    return safe_filename


class PerformanceMonitor:
    """Performans izleme sınıfı"""
    
    def __init__(self):
        self.start_time = None
        self.operations = []
    
    def start_operation(self, operation_name: str):
        """Operasyon başlat"""
        import time
        self.start_time = time.time()
        logger.debug(f"Operasyon başladı: {operation_name}")
    
    def end_operation(self, operation_name: str):
        """Operasyon bitir"""
        import time
        if self.start_time:
            duration = time.time() - self.start_time
            self.operations.append({
                'name': operation_name,
                'duration': duration
            })
            logger.debug(f"Operasyon tamamlandı: {operation_name} ({duration:.2f}s)")
            self.start_time = None
    
    def get_summary(self) -> Dict[str, Any]:
        """Performans özeti al"""
        if not self.operations:
            return {'total_operations': 0, 'total_time': 0}
        
        total_time = sum(op['duration'] for op in self.operations)
        avg_time = total_time / len(self.operations)
        
        return {
            'total_operations': len(self.operations),
            'total_time': total_time,
            'average_time': avg_time,
            'operations': self.operations
        }


async def setup_logging(log_level: str = "INFO", log_file: str = "chatbot_simulation.log"):
    """Logging yapılandırması"""
    import logging.handlers
    
    # Log seviyesini ayarla
    numeric_level = getattr(logging, log_level.upper(), logging.INFO)
    
    # Formatter oluştur
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(numeric_level)
    console_handler.setFormatter(formatter)
    
    # File handler (rotating)
    file_handler = logging.handlers.RotatingFileHandler(
        log_file, maxBytes=10*1024*1024, backupCount=5
    )
    file_handler.setLevel(numeric_level)
    file_handler.setFormatter(formatter)
    
    # Root logger yapılandır
    root_logger = logging.getLogger()
    root_logger.setLevel(numeric_level)
    root_logger.addHandler(console_handler)
    root_logger.addHandler(file_handler)
    
    logger.info("Logging yapılandırması tamamlandı")


def get_chatbot_recommendations(chatbot_type: str) -> Dict[str, Any]:
    """Chatbot tipine göre öneriler al"""
    recommendations = {
        'chatgpt': {
            'best_practices': [
                'Mesajları çok hızlı göndermeyin, anti-spam koruması var',
                'Uzun prompt\'lar için birkaç parçaya bölün',
                'Rate limiting\'e dikkat edin'
            ],
            'common_issues': [
                'Login gerekliliği',
                'Rate limiting',
                'Captcha kontrolü'
            ],
            'tips': [
                'Incognito mode kullanın',
                'VPN kullanmayı düşünün',
                'Session cookie\'lerini kaydedin'
            ]
        },
        'claude': {
            'best_practices': [
                'Claude daha uzun yanıtlar verebilir, timeout\'ları artırın',
                'Markdown formatını destekler',
                'Context window\'u büyüktür'
            ],
            'common_issues': [
                'Anthropic hesabı gerekli',
                'Mesaj limitleri',
                'Yavaş yanıt süreleri'
            ],
            'tips': [
                'Conversation history\'yi takip edin',
                'System message\'ları kullanın',
                'Safety filter\'lara dikkat edin'
            ]
        },
        'gemini': {
            'best_practices': [
                'Google hesabı ile giriş yapın',
                'Multimodal özelliklerini test edin',
                'JSON formatında yanıt isteyebilirsiniz'
            ],
            'common_issues': [
                'Google auth gerekli',
                'Bölgesel kısıtlamalar',
                'Beta sürüm değişiklikleri'
            ],
            'tips': [
                'Mobile view\'i test edin',
                'Voice input\'u devre dışı bırakın',
                'Search integration\'ına dikkat edin'
            ]
        },
        'generic': {
            'best_practices': [
                'Selector\'ları dikkatlice test edin',
                'Multiple selector strategy kullanın',
                'Loading state\'leri takip edin'
            ],
            'common_issues': [
                'DOM structure değişiklikleri',
                'JavaScript rendering gecikmesi',
                'Authentication requirement'
            ],
            'tips': [
                'Browser dev tools kullanın',
                'Wait strategy\'leri ayarlayın',
                'Fallback selector\'lar tanımlayın'
            ]
        }
    }
    
    return recommendations.get(chatbot_type, recommendations['generic'])
