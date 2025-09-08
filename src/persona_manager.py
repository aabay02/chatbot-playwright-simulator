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
    """Manages different user personas for chatbot testing."""
    
    def __init__(self):
        """Initialize persona manager with predefined personality traits."""
        self.personas = {
            PersonaType.COOPERATIVE: {
                "name": "Cooperative User",
                "description": "İşbirlikçi, anlayışlı, bot'la iyi anlaşan kullanıcı",
                "traits": {
                    "patience_level": "high",
                    "error_tolerance": "high", 
                    "response_style": "friendly",
                    "question_complexity": "simple",
                    "cooperation_level": "high",
                    "human_support_tendency": "low"  # Rarely asks for human support
                },
                "behaviors": {
                    "follows_bot_guidance": True,
                    "asks_clarifying_questions": True,
                    "polite_language": True,
                    "patient_with_delays": True,
                    "accepts_bot_limitations": True,
                    "escalates_to_human": False
                },
                "response_patterns": [
                    "Anladım, teşekkürler",
                    "Tamam, devam edebilirsiniz", 
                    "Evet, yardımcı olabilir misiniz?",
                    "Bilgi verdiğiniz için sağolun",
                    "Peki, nasıl ilerleyelim?"
                ]
            },
            
            PersonaType.DEMANDING: {
                "name": "Demanding User", 
                "description": "İstekli, zor beğenen, bot'un hatalarında sinirlenen kullanıcı",
                "traits": {
                    "patience_level": "low",
                    "error_tolerance": "very_low",
                    "response_style": "assertive", 
                    "question_complexity": "complex",
                    "cooperation_level": "low",
                    "human_support_tendency": "high"  # Frequently wants human support
                },
                "behaviors": {
                    "follows_bot_guidance": False,
                    "asks_complex_questions": True,
                    "critical_of_responses": True,
                    "impatient_with_delays": True,
                    "demands_immediate_solutions": True,
                    "escalates_to_human": True  # KEY: Wants human support often
                },
                "response_patterns": [
                    "Bu bilgi yeterli değil, daha detay istiyorum",
                    "Bir insanla konuşmak istiyorum",
                    "Bu çözüm işime yaramıyor",
                    "Canlı destek ile bağlantı kurabilir misiniz?",
                    "Müşteri temsilcisi istiyorum",
                    "Bot değil, gerçek bir kişi ile konuşmalıyım"
                ],
                "escalation_triggers": [
                    "bot_gives_generic_answer",
                    "bot_cannot_solve_immediately", 
                    "bot_asks_too_many_questions",
                    "response_delay_over_5_seconds"
                ]
            },
            
            PersonaType.CONFUSED: {
                "name": "Confused User",
                "description": "Karışık, ne istediğini tam bilmiyor, alakasız sorular sorabilen kullanıcı", 
                "traits": {
                    "patience_level": "medium",
                    "error_tolerance": "medium",
                    "response_style": "uncertain",
                    "question_complexity": "unclear", 
                    "cooperation_level": "medium",
                    "human_support_tendency": "medium"  # Sometimes asks for clarification
                },
                "behaviors": {
                    "asks_offtopic_questions": True,
                    "provides_unclear_information": True,
                    "changes_topic_frequently": True,
                    "repeats_same_questions": True,
                    "gets_more_confused_with_clarification": True,
                    "escalates_when_overwhelmed": True
                },
                "response_patterns": [
                    "Aslında şey de var, acaba...",
                    "Peki ya şöyle bir durumda ne olur?",
                    "Hmm, tam anlamadım, bir de şunu sorabilir miyim?",
                    "Bu konuyla ilgili başka neler bilmek lazım?",
                    "Karışık geldi, birisi bana açıklayabilir mi?"
                ]
            },
            
            PersonaType.IMPATIENT: {
                "name": "Impatient User",
                "description": "Sabırsız, çabuk beğenmezlik yapan, hızlı sonuç isteyen kullanıcı",
                "traits": {
                    "patience_level": "very_low", 
                    "error_tolerance": "low",
                    "response_style": "blunt",
                    "question_complexity": "minimal",
                    "cooperation_level": "low",
                    "human_support_tendency": "high"  # Wants immediate human help
                },
                "behaviors": {
                    "gives_short_responses": True,
                    "interrupts_long_explanations": True,
                    "wants_immediate_results": True,
                    "skips_details": True,
                    "easily_frustrated": True,
                    "escalates_quickly": True  # KEY: Quick to ask for human
                },
                "response_patterns": [
                    "Kısa kesin, hızlı çözüm istiyorum",
                    "Çok uzun anlatıyorsunuz",
                    "Bir insana bağlayın beni",
                    "Hemen halletmek istiyorum",
                    "Fazla beklettirmyin",
                    "Direkt müşteri hizmetleri"
                ],
                "escalation_triggers": [
                    "response_longer_than_50_words",
                    "bot_asks_followup_questions",
                    "any_delay_or_waiting",
                    "complex_instructions"
                ]
            }
        }
        
        logger.info("Persona manager initialized with %d personas", len(self.personas))
    
    def get_persona(self, persona_type: PersonaType) -> Dict[str, Any]:
        """Get persona configuration by type.
        
        Args:
            persona_type: The type of persona to retrieve.
            
        Returns:
            Persona configuration dictionary.
        """
        if persona_type == PersonaType.RANDOM:
            # Select random persona except RANDOM itself
            available_personas = [p for p in PersonaType if p != PersonaType.RANDOM]
            persona_type = random.choice(available_personas)
            logger.info("Random persona selected: %s", persona_type.value)
        
        return self.personas.get(persona_type, self.personas[PersonaType.COOPERATIVE])
    
    def should_escalate_to_human(self, persona_type: PersonaType, context_or_turn: Any) -> bool:
        """Determine if this persona should ask for human support in current context.
        
        Args:
            persona_type: Current persona type.
            context_or_turn: Either Dict[str, Any] context or int turn_number for simple escalation.
            
        Returns:
            True if persona should request human support.
        """
        # Handle both context dict and simple turn number
        if isinstance(context_or_turn, int):
            turn_number = context_or_turn
            context = {"turn_number": turn_number}
        else:
            context = context_or_turn
            turn_number = context.get("turn_number", 1)
        persona = self.get_persona(persona_type)
        
        # Check human support tendency
        tendency = persona["traits"]["human_support_tendency"]
        
        # Turn-based escalation logic for specific personas
        # BUT: Only escalate after THOROUGH chatbot testing (minimum 5-8 real Q&A exchanges)
        if turn_number <= 5:
            return False  # Never escalate in first 5 turns - let chatbot be thoroughly tested
            
        if persona_type == PersonaType.DEMANDING and turn_number >= 8:
            return True  # Demanding users escalate after turn 7 (after thorough testing)
        elif persona_type == PersonaType.IMPATIENT and turn_number >= 7:
            return True  # Impatient users escalate after turn 6 (after thorough testing)
        elif persona_type == PersonaType.CONFUSED and turn_number >= 10:
            return True  # Confused users escalate after turn 9 (after thorough testing)
        elif persona_type == PersonaType.COOPERATIVE:
            # Cooperative users rarely escalate based on turns alone
            return turn_number >= 15  # Only escalate after many turns
        
        if tendency == "high":
            # High tendency personas (demanding, impatient) 
            escalation_triggers = persona.get("escalation_triggers", [])
            
            # Check specific triggers
            for trigger in escalation_triggers:
                if trigger == "response_longer_than_50_words":
                    if context.get("bot_response_length", 0) > 50:
                        return True
                elif trigger == "bot_asks_followup_questions":
                    if "?" in context.get("bot_response", ""):
                        return True
                elif trigger == "any_delay_or_waiting":
                    if context.get("response_delay", 0) > 3:
                        return True
                elif trigger == "bot_gives_generic_answer":
                    generic_keywords = ["genel", "genellikle", "çoğunlukla", "normalde"]
                    if any(keyword in context.get("bot_response", "").lower() for keyword in generic_keywords):
                        return True
                        
            # Random chance for high tendency personas
            return random.random() < 0.3  # 30% chance to escalate
        
        elif tendency == "medium":
            # Medium tendency (confused) - escalate when really stuck
            return random.random() < 0.15  # 15% chance
        
        else:
            # Low tendency (cooperative) - rarely escalates
            return random.random() < 0.05  # 5% chance
    
    def get_escalation_message(self, persona_type: PersonaType) -> str:
        """Get appropriate escalation message for persona.
        
        Args:
            persona_type: Current persona type.
            
        Returns:
            Human escalation request message.
        """
        persona = self.get_persona(persona_type)
        escalation_messages = []
        
        if persona_type == PersonaType.DEMANDING:
            escalation_messages = [
                "Bir müşteri temsilcisi ile konuşmak istiyorum",
                "Canlı destek ile bağlantı kurabilir misiniz?", 
                "Bu konuyu bir uzman ile görüşmek istiyorum",
                "İnsan bir operatör istiyorum",
                "Müşteri hizmetleri ile görüşebilir miyim?"
            ]
        elif persona_type == PersonaType.IMPATIENT:
            escalation_messages = [
                "Hemen bir insana bağlayın",
                "Canlı destek istiyorum, acil",
                "Müşteri hizmetleri, hızlı",
                "İnsan operatör istiyorum",
                "Direkt temsilci"
            ]
        elif persona_type == PersonaType.CONFUSED:
            escalation_messages = [
                "Birisi bana yardım edebilir mi?",
                "Canlı destek alabilir miyim?",
                "Bir kişi ile konuşsam daha iyi olur",
                "Müşteri temsilcisi yardım edebilir mi?"
            ]
        else:  # COOPERATIVE
            escalation_messages = [
                "Mümkünse bir temsilci ile görüşebilir miyim?",
                "Canlı destek alabilirim yoksa?",
                "Bu konuda yetkin birisi var mı?"
            ]
        
        return random.choice(escalation_messages)
    
    def get_response_style_prompt(self, persona_type: PersonaType, scenario_context: str) -> str:
        """Generate persona-specific prompt for AI response generation.
        
        Args:
            persona_type: Current persona type.
            scenario_context: Current scenario context.
            
        Returns:
            Persona-specific prompt addition.
        """
        persona = self.get_persona(persona_type)
        
        base_prompt = f"""
PERSONA: {persona['name']} - {persona['description']}

PERSONALITY TRAITS:
- Patience Level: {persona['traits']['patience_level']}
- Error Tolerance: {persona['traits']['error_tolerance']}
- Response Style: {persona['traits']['response_style']}
- Question Complexity: {persona['traits']['question_complexity']}
- Human Support Tendency: {persona['traits']['human_support_tendency']}

BEHAVIORAL GUIDELINES:
"""
        
        # Add specific behaviors
        behaviors = persona["behaviors"]
        for behavior, enabled in behaviors.items():
            if enabled:
                base_prompt += f"- {behavior.replace('_', ' ').title()}: YES\n"
        
        # Add response patterns
        patterns = persona.get("response_patterns", [])
        if patterns:
            base_prompt += f"\nTYPICAL RESPONSES: Use similar style to these examples:\n"
            for pattern in patterns[:3]:  # Show first 3 examples
                base_prompt += f"- {pattern}\n"
        
        # Add escalation behavior
        if persona["traits"]["human_support_tendency"] in ["high", "medium"]:
            base_prompt += f"\nESCALATION: If frustrated, confused, or unsatisfied, REQUEST HUMAN SUPPORT using phrases like:\n"
            base_prompt += f"- {self.get_escalation_message(persona_type)}\n"

        # Add conversation ending guidelines
        base_prompt += f"""
CONVERSATION TESTING GUIDELINES:
- TEST the chatbot with REALISTIC questions (max 15 exchanges total)
- Ask 3-5 LOGICAL questions about your scenario, not repetitive nonsense
- If bot gives SAME answer twice, try different approach or consider ending
- Don't ask weather for "every month of the year" - that's unrealistic!
- Focus on QUALITY testing, not artificial conversation extension

REALISTIC TESTING PATTERN:
1. Main question about your scenario
2. 1-2 logical follow-ups based on bot response
3. If bot can't help → try rephrasing once
4. If still no good answer → end or escalate

BAD EXAMPLES: "January weather? February weather? March weather?" (repetitive)
GOOD EXAMPLES: "Current weather? → Tomorrow? → General climate tips?"

ENDING CONDITIONS:
- Got satisfactory answer → "Teşekkürler, yardımınız için"
- Bot keeps giving same unhelpful answer → End or escalate  
- After 3-4 real attempts and no progress → Time to end

CRITICAL: Be a REALISTIC user, not a conversation-extending robot!
"""
        
        return base_prompt

    @staticmethod
    def parse_persona_from_string(persona_str: str) -> PersonaType:
        """Parse persona type from string input.
        
        Args:
            persona_str: String representation of persona.
            
        Returns:
            PersonaType enum value.
        """
        try:
            return PersonaType(persona_str.lower())
        except ValueError:
            logger.warning("Invalid persona type: %s, defaulting to cooperative", persona_str)
            return PersonaType.COOPERATIVE
