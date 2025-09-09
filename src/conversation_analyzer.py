"""Conversation analysis module - AI-powered conversation quality evaluation."""

import asyncio
import json
import logging
from typing import Any, Dict, List

import google.generativeai as genai

logger = logging.getLogger(__name__)


class ConversationAnalyzer:
    """AI-powered conversation analysis class."""
    
    def __init__(self, api_key: str):
        """Initialize conversation analyzer with Gemini API.
        
        Args:
            api_key: Google Gemini API key.
        """
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel('gemini-2.0-flash-exp')
        logger.info("Conversation analyzer initialized with Gemini")
    
    async def analyze_conversation(
        self, 
        messages: List[Dict], 
        scenario: Dict
    ) -> Dict[str, Any]:
        """Analyze conversation quality and effectiveness.
        
        Args:
            messages: List of conversation messages.
            scenario: Test scenario configuration.
            
        Returns:
            Analysis results dictionary.
        """
        logger.info("Starting conversation analysis for scenario: %s", scenario['name'])
        
        try:
            conversation_text = self._format_messages(messages)
            analysis_prompt = self._create_analysis_prompt(conversation_text, scenario)
            
            # Use asyncio.to_thread for blocking Gemini API call
            response = await asyncio.to_thread(
                self.model.generate_content, 
                analysis_prompt
            )
            
            analysis_result = self._parse_analysis_response(response.text)
            metrics = self._calculate_metrics(messages, scenario)
            analysis_result['metrics'] = metrics
            
            logger.info("Conversation analysis completed successfully")
            return analysis_result
            
        except Exception as e:
            logger.error("Conversation analysis error: %s", e)
            return self._create_error_analysis(str(e))
    
    def _format_messages(self, messages: List[Dict]) -> str:
        """Format conversation messages for analysis.
        
        Args:
            messages: List of message dictionaries.
            
        Returns:
            Formatted conversation text.
        """
        formatted = "CONVERSATION HISTORY:\n\n"
        
        for i, msg in enumerate(messages, 1):
            sender_name = "USER" if msg['sender'] == 'user' else "CHATBOT"
            timestamp = msg.get('timestamp', 'N/A')
            content = msg.get('content', '')
            
            formatted += f"[{i}] [{timestamp}] {sender_name}: {content}\n\n"
        
        return formatted
    
    def _create_analysis_prompt(self, conversation_text: str, scenario: Dict) -> str:
        """Create comprehensive analysis prompt for AI.
        
        Args:
            conversation_text: Formatted conversation.
            scenario: Test scenario information.
            
        Returns:
            Analysis prompt string.
        """
        
        return f"""CHATBOT CONVERSATION ANALYSIS

You are analyzing a chatbot conversation. Automatically detect the language used in the conversation and provide your analysis in the same language.

SCENARIO INFORMATION:
- Scenario Name: {scenario['name']}
- Description: {scenario['description']}
- Expected Outcome: {scenario['expected_outcome']}

{conversation_text}

EVALUATION CRITERIA:
1. Goal Achievement: How well did the chatbot help user reach their objective?
2. Response Quality: How useful and appropriate were the bot's responses?
3. Conversation Flow: How natural and smooth was the conversation?
4. Problem Solving: How effectively was the user's problem resolved?
5. User Experience: What was the overall user experience like?
6. Efficiency: How quickly and effectively was the solution reached?

INSTRUCTIONS:
- Automatically detect the language of the conversation (Turkish, English, etc.)
- Provide your analysis in the same language as the conversation
- Rate each criterion from 0-10 (10 being the best)
- Provide specific examples from the conversation
- Identify strengths and areas for improvement
- Determine if the expected outcome was achieved
- Respond only in JSON format
- If conversation is in Turkish, use Turkish field names and responses
- If conversation is in English, use English field names and responses

JSON OUTPUT FORMAT:
For Turkish conversations, use Turkish keys like "genel_degerlendirme", "hedef_basarimi", etc.
For English conversations, use English keys like "overall_assessment", "goal_achievement", etc.

Example structure:
{{
    "overall_assessment": {{
        "total_score": 8.5,
        "success_status": "SUCCESS",
        "confidence_level": "HIGH",
        "summary": "Brief summary of conversation quality"
    }},
    "detailed_scores": {{
        "goal_achievement": 9,
        "response_quality": 8,
        "conversation_flow": 8,
        "problem_solving": 9,
        "user_experience": 8,
        "efficiency": 7
    }},
    "strengths": ["strength1", "strength2"],
    "improvements": ["improvement1", "improvement2"],
    "outcome_achieved": true,
    "recommendations": ["rec1", "rec2"]
}}

CRITICAL: Return ONLY valid JSON format.
- No explanations outside JSON
- Use markdown properly (```json and close it)
- Close all brackets and braces
- Watch for comma and quote errors
- Escape quotes in text (\")
- Complete the JSON structure"""
    
    def _parse_analysis_response(self, response_text: str) -> Dict[str, Any]:
        """Parse AI analysis response from JSON.
        
        Args:
            response_text: Raw AI response text.
            
        Returns:
            Parsed analysis dictionary.
        """
        try:
            # Clean the response text
            response_text = response_text.strip()
            
            # Remove markdown code blocks if present
            if response_text.startswith("```json"):
                response_text = response_text[7:]
            if response_text.endswith("```"):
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
            
            # Parse JSON
            analysis = json.loads(response_text.strip())
            logger.info("Successfully parsed AI analysis response")
            return analysis
            
        except json.JSONDecodeError as e:
            logger.error("Failed to parse AI analysis response: %s", e)
            logger.debug("Raw response: %s", response_text[:1000])
            return self._create_error_analysis("Failed to parse AI response")
        except Exception as e:
            logger.error("Unexpected error parsing analysis: %s", e)
            return self._create_error_analysis(f"Parsing error: {str(e)}")
    
    def _calculate_metrics(self, messages: List[Dict], scenario: Dict) -> Dict[str, Any]:
        """Calculate additional conversation metrics.
        
        Args:
            messages: List of conversation messages.
            scenario: Test scenario configuration.
            
        Returns:
            Metrics dictionary.
        """
        if not messages:
            return {
                "total_message_count": 0,
                "user_message_count": 0,
                "bot_message_count": 0,
                "average_user_message_length": 0,
                "average_bot_message_length": 0,
                "conversation_completion_rate": 0
            }
        
        user_messages = [msg for msg in messages if msg.get('sender') == 'user']
        bot_messages = [msg for msg in messages if msg.get('sender') == 'bot']
        
        total_messages = len(messages)
        
        # Calculate average message lengths
        avg_user_length = (
            sum(len(msg.get('content', '')) for msg in user_messages) / 
            max(len(user_messages), 1)
        )
        avg_bot_length = (
            sum(len(msg.get('content', '')) for msg in bot_messages) / 
            max(len(bot_messages), 1)
        )
        
        # Calculate completion rate based on conversation flow
        # A good conversation typically has 6-16 total messages (3-8 exchanges)
        expected_messages = 12  # 6 exchanges on average
        completion_rate = min(total_messages / expected_messages, 1.0) * 100
        
        return {
            "total_message_count": total_messages,
            "user_message_count": len(user_messages),
            "bot_message_count": len(bot_messages),
            "average_user_message_length": round(avg_user_length, 2),
            "average_bot_message_length": round(avg_bot_length, 2),
            "conversation_completion_rate": round(completion_rate, 2)
        }
    
    def _create_error_analysis(self, error_msg: str) -> Dict[str, Any]:
        """Create error analysis result for failure cases.
        
        Args:
            error_msg: Error message description.
            
        Returns:
            Error analysis dictionary.
        """
        return {
            "overall_assessment": {
                "total_score": -1,
                "success_status": "ERROR",
                "confidence_level": "LOW",
                "summary": f"Analysis error: {error_msg}"
            },
            "detailed_scores": {
                "goal_achievement": -1,
                "response_quality": -1,
                "conversation_flow": -1,
                "problem_solving": -1,
                "user_experience": -1,
                "efficiency": -1
            },
            "strengths": [],
            "improvements": ["Fix analysis error to enable proper evaluation"],
            "outcome_achieved": False,
            "recommendations": ["Investigate and resolve analysis system issues"],
            "error": error_msg,
            "metrics": {
                "total_message_count": 0,
                "user_message_count": 0,
                "bot_message_count": 0,
                "average_user_message_length": 0,
                "average_bot_message_length": 0,
                "conversation_completion_rate": 0
            }
        }
