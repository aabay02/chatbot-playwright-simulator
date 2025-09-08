"""Configuration module for chatbot Playwright simulator."""

import json
import logging
import os
from pathlib import Path
from typing import Any, Dict

logger = logging.getLogger(__name__)


class Config:
    """Configuration class for chatbot simulator."""
    
    def __init__(self, config_file: str = "config.json"):
        """Initialize configuration from JSON file.
        
        Args:
            config_file: Path to configuration file.
        """
        self.config_file = Path(config_file)
        self._config_data = self._load_config()
        
    def _load_config(self) -> Dict[str, Any]:
        """Load configuration from JSON file.
        
        Returns:
            Configuration dictionary.
        """
        try:
            if self.config_file.exists():
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    config_data = json.load(f)
                logger.info("Configuration loaded from %s", self.config_file)
                return config_data
            else:
                logger.warning("Config file %s not found, using defaults", self.config_file)
                return self._get_default_config()
        except Exception as e:
            logger.error("Error loading config file: %s", e)
            return self._get_default_config()
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Get default configuration.
        
        Returns:
            Default configuration dictionary.
        """
        return {
            "ai_settings": {
                "model_name": "gemini-2.0-flash-exp",
                "max_conversation_turns": 15,
                "response_timeout": 30,
                "temperature": 0.7
            },
            "browser_settings": {
                "headless": False,
                "timeout": 30000,
                "viewport": {
                    "width": 1280,
                    "height": 720
                },
                "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            },
            "chatbot_settings": {
                "message_wait_time": 3000,
                "typing_delay": 100,
                "element_timeout": 10000,
                "response_timeout": 15000,
                "max_retries": 3
            },
            "output_settings": {
                "conversations_dir": "conversations",
                "reports_dir": "results",
                "screenshots_dir": "screenshots",
                "save_screenshots": True,
                "detailed_logging": True
            },
            "selectors": {
                "common_input_selectors": [
                    "input[type='text']",
                    "textarea",
                    "[contenteditable='true']",
                    ".chat-input"
                ],
                "common_send_button_selectors": [
                    "button[type='submit']",
                    ".send-button",
                    "#send"
                ],
                "common_message_selectors": [
                    ".message",
                    ".chat-message",
                    ".bot-message"
                ]
            }
        }
    
    @property
    def ai_settings(self) -> Dict[str, Any]:
        """Get AI settings."""
        return self._config_data.get("ai_settings", {})
    
    @property
    def browser_settings(self) -> Dict[str, Any]:
        """Get browser settings."""
        return self._config_data.get("browser_settings", {})
    
    @property
    def chatbot_settings(self) -> Dict[str, Any]:
        """Get chatbot settings."""
        return self._config_data.get("chatbot_settings", {})
    
    @property
    def output_settings(self) -> Dict[str, Any]:
        """Get output settings."""
        return self._config_data.get("output_settings", {})
    
    @property
    def selectors(self) -> Dict[str, Any]:
        """Get CSS selectors."""
        return self._config_data.get("selectors", {})
    
    def get(self, key: str, default: Any = None) -> Any:
        """Get configuration value by key.
        
        Args:
            key: Configuration key.
            default: Default value if key not found.
            
        Returns:
            Configuration value.
        """
        return self._config_data.get(key, default)
    
    def save_config(self) -> None:
        """Save current configuration to file."""
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(self._config_data, f, indent=2, ensure_ascii=False)
            logger.info("Configuration saved to %s", self.config_file)
        except Exception as e:
            logger.error("Error saving config file: %s", e)
