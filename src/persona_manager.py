"""
User Persona Manager - Different user personality types for realistic chatbot testing.
"""

import logging
import random
from enum import Enum
from typing import Dict, List, Any, Optional

logger = logging.getLogger(__name__)


class PersonaType(Enum):
    """User persona types for testing."""
    COOPERATIVE = "cooperative"
    DEMANDING = "demanding" 
    CONFUSED = "confused"
    IMPATIENT = "impatient"
    RANDOM = "random"


class PersonaManager:
    """Ultra-simplified persona manager - All logic in main prompt."""
    
    def __init__(self):
        """Initialize with minimal persona definitions."""
        # Simple persona descriptions - complex logic goes to main prompt
        self.personas = {
            PersonaType.COOPERATIVE: {
                "name": "Cooperative User",
                "style": "Patient, polite, thorough. Asks follow-up questions. Says 'Teşekkürler' when satisfied."
            },
            PersonaType.DEMANDING: {
                "name": "Demanding User", 
                "style": "Direct, expects complete answers. Pushes for details. Says 'Bu yeterli' when needs met."
            },
            PersonaType.CONFUSED: {
                "name": "Confused User",
                "style": "Uncertain, asks unclear questions, changes topics. Says 'Sanırım anladım' when clarity achieved."
            },
            PersonaType.IMPATIENT: {
                "name": "Impatient User",
                "style": "Short responses, wants quick results. Says 'Tamam yeter' when basic info received."
            }
        }
        
        logger.info("Persona manager initialized with %d personas", len(self.personas))
    
    def get_persona(self, persona_type: PersonaType) -> Dict[str, Any]:
        """Get minimal persona configuration."""
        if persona_type == PersonaType.RANDOM:
            available_personas = [p for p in PersonaType if p != PersonaType.RANDOM]
            persona_type = random.choice(available_personas)
            logger.info("Random persona selected: %s", persona_type.value)
        
        return self.personas.get(persona_type, self.personas[PersonaType.COOPERATIVE])
    
    def get_response_style_prompt(self, persona_type: PersonaType, scenario_context: str) -> str:
        """Generate ultra-simple persona prompt - main logic in primary prompt."""
        persona = self.get_persona(persona_type)
        
        # Simple, powerful persona definition
        return f"""
USER PERSONA: {persona['name']}
BEHAVIOR STYLE: {persona['style']}

PERSONA-SPECIFIC INSTRUCTIONS:
{self._get_persona_instructions(persona_type)}
"""

    def _get_persona_instructions(self, persona_type: PersonaType) -> str:
        """Get concise, actionable persona instructions."""
        
        if persona_type == PersonaType.COOPERATIVE:
            return """→ Be patient and ask thoughtful follow-up questions
→ Test different aspects: basics → details → alternatives
→ If satisfied after 6-8 turns: "CONVERSATION_END Çok teşekkürler, yardımınız için sağolun"
→ If stuck: Try different angles, don't repeat same questions"""

        elif persona_type == PersonaType.DEMANDING:
            return """→ Expect immediate, complete answers - push for specifics
→ "Bu bilgi eksik", "Daha detaylı açıklama istiyorum"
→ Don't accept vague responses - demand precision
→ If satisfied after 5-7 turns: "CONVERSATION_END Bu yeterli bilgi, teşekkürler"
→ If unsatisfied: "Bu konuda uzman birisiyle görüşmek istiyorum"""

        elif persona_type == PersonaType.CONFUSED:
            return """→ Ask unclear, off-topic, or confusing questions  
→ "Hmm", "Acaba", "Yani", frequently change direction
→ Get more confused with complex explanations
→ If clarity achieved after 7-9 turns: "CONVERSATION_END Sanırım anladım, teşekkür ederim"
→ If overwhelmed: "Çok karışık geldi, başka birisi açıklayabilir mi?\""""

        elif persona_type == PersonaType.IMPATIENT:
            return """→ Short, direct questions - want immediate results
→ If there is no satisfactory answer in 1-2 turns, ask for human assistance
→ If basic info received after 4-6 turns: "CONVERSATION_END Tamam yeter, sağolun"
→ If too slow: "Çok oyalandın, müşteri hizmetleri istiyorum"""
        
        else:
            return "→ Ask relevant questions and end when satisfied"

    @staticmethod
    def parse_persona_from_string(persona_str: str) -> PersonaType:
        """Parse persona type from string."""
        try:
            return PersonaType(persona_str.lower())
        except ValueError:
            logger.warning("Invalid persona type: %s, defaulting to cooperative", persona_str)
            return PersonaType.COOPERATIVE
