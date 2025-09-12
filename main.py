"""
Main entry point for Chatbot Playwright Simulator.

A universal web-based chatbot testing framework using Playwright browser automation
and Google Gemini AI for intelligent conversation simulation.
"""

import argparse
import asyncio
import json
import logging
import os
import random
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

from src.config import Config
from src.conversation_analyzer import ConversationAnalyzer
from src.playwright_simulator import PlaywrightChatbotSimulator
from src.persona_manager import PersonaManager, PersonaType

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('chatbot_simulation.log', encoding='utf-8')
    ]
)

logger = logging.getLogger(__name__)


def load_scenarios() -> Dict[str, Dict[str, Any]]:
    """Load test scenarios from JSON file.
    
    Returns:
        Dictionary of scenarios with scenario ID as key.
    """
    try:
        scenarios_file = Path('scenarios.json')
        if not scenarios_file.exists():
            logger.warning("scenarios.json not found. Creating default scenario.")
            return {
                'default': {
                    'id': 'default',
                    'name': 'Default Test Scenario',
                    'description': 'Basic chatbot functionality test',
                    'initial_message': 'Hello, I need help',
                    'expected_outcome': 'Successful conversation with helpful responses',
                    'max_turns': 10
                }
            }
        
        with open(scenarios_file, 'r', encoding='utf-8') as f:
            scenarios_data = json.load(f)
        
        # Convert list to dict if needed
        if isinstance(scenarios_data, list):
            scenarios = {scenario['id']: scenario for scenario in scenarios_data}
        else:
            scenarios = scenarios_data.get('scenarios', scenarios_data)
        
        logger.info("Loaded %d scenarios from %s", len(scenarios), scenarios_file)
        return scenarios
        
    except Exception as e:
        logger.error("Error loading scenarios: %s", e)
        return {}


async def run_single_scenario(
    config: Config, 
    gemini_api_key: str, 
    scenario: Dict[str, Any], 
    url: str,
    persona_type: PersonaType = PersonaType.COOPERATIVE
) -> Dict[str, Any]:
    """Run a single conversation scenario with persona support.
    
    Args:
        config: Configuration object.
        gemini_api_key: API key for Gemini AI service.
        scenario: Scenario dictionary containing test parameters.
        url: Target URL for chatbot testing.
        persona_type: User persona type for conversation simulation.
        
    Returns:
        Dictionary containing simulation results.
    """
    logger.info("Starting scenario: %s", scenario['name'])
    logger.info("Target URL: %s", url)
    logger.info("Using persona: %s", persona_type.value)
    
    try:
        # Initialize Playwright simulator
        simulator = PlaywrightChatbotSimulator(config._config_data, gemini_api_key)
        
        # Run simulation with persona
        conversation_result = await simulator.simulate_conversation(scenario, url, persona_type)
        
        if conversation_result['success']:
            # Convert messages to standardized format
            conversation_messages = []
            if conversation_result.get('messages'):
                for msg in conversation_result['messages']:
                    formatted_msg = {
                        "MESSAGE_ID": msg['id'],
                        "MESSAGE_CONTENT": msg['content'],
                        "MESSAGE_DATE": msg['timestamp'],
                        "MESSAGE_TYPE": "TEXT",
                        "SEND_BY": "CLIENT" if msg['sender'] == 'user' else "BOT",
                        "CONVERSATION_ID": scenario['id'],
                        "COMMAND_TYPE": None,
                        "COMMAND_PAYLOAD": None
                    }
                    conversation_messages.append(formatted_msg)
            
            # Analyze conversation
            analyzer = ConversationAnalyzer(gemini_api_key)
            
            analysis_result = await analyzer.analyze_conversation(
                conversation_result['messages'],
                scenario
            )
            
            # Prepare final result
            result = {
                'scenario_id': scenario['id'],
                'scenario_name': scenario['name'],
                'persona_type': persona_type.value,
                'url': url,
                'timestamp': datetime.now().isoformat(),
                'success': True,
                'conversation': conversation_messages,
                'analysis': analysis_result,
                'metadata': {
                    'total_messages': len(conversation_messages),
                    'duration_seconds': conversation_result.get('duration_seconds', 0),
                    'scenario_completed': conversation_result.get('scenario_completed', False),
                    'connection_type': conversation_result.get('connection_type', 'browser'),
                    'persona_used': persona_type.value
                }
            }
            
            # Save results
            output_dir = Path(config.output_settings['conversations_dir'])
            output_dir.mkdir(exist_ok=True)
            
            filename = f"{scenario['id']}_{persona_type.value}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            output_file = output_dir / filename
            
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(result, f, ensure_ascii=False, indent=2)
            
            logger.info("Scenario completed successfully: %s -> %s", scenario['name'], output_file)
            return result
        else:
            error_msg = conversation_result.get('error', 'Unknown error')
            logger.error("Scenario failed: %s - %s", scenario['name'], error_msg)
            return {
                'scenario_id': scenario['id'],
                'scenario_name': scenario['name'],
                'persona_type': str(persona_type),
                'url': url,
                'timestamp': datetime.now().isoformat(),
                'success': False,
                'error': error_msg
            }
            
    except Exception as e:
        logger.error("Scenario execution error: %s", e)
        return {
            'scenario_id': scenario['id'],
            'scenario_name': scenario['name'],
            'persona_type': str(persona_type),
            'url': url,
            'timestamp': datetime.now().isoformat(),
            'success': False,
            'error': str(e)
        }


async def run_all_scenarios(
    config: Config, 
    gemini_api_key: str, 
    scenarios: Dict[str, Dict[str, Any]], 
    url: str,
    persona_type: PersonaType = PersonaType.RANDOM
) -> Dict[str, Any]:
    """Run all conversation scenarios with persona support.
    
    Args:
        config: Configuration object.
        gemini_api_key: API key for Gemini AI service.
        scenarios: Dictionary of scenarios.
        url: Target URL for chatbot testing.
        persona_type: Persona type for batch execution (RANDOM will vary per scenario).
        
    Returns:
        Dictionary containing summary of all results.
    """
    results = []
    persona_manager = PersonaManager()
    
    logger.info("Starting batch execution of %d scenarios on %s", len(scenarios), url)
    
    for scenario_id, scenario in scenarios.items():
        try:
            # For random persona, select different persona for each scenario
            if persona_type == PersonaType.RANDOM:
                available_personas = [PersonaType.COOPERATIVE, PersonaType.DEMANDING, 
                                    PersonaType.CONFUSED, PersonaType.IMPATIENT]
                current_persona = random.choice(available_personas)
            else:
                current_persona = persona_type
            
            logger.info("Running scenario %s with persona: %s", scenario_id, current_persona.value)
            result = await run_single_scenario(config, gemini_api_key, scenario, url, current_persona)
            results.append(result)
            
            # Wait between scenarios to avoid overwhelming the server
            await asyncio.sleep(5)
            
        except Exception as e:
            logger.error("Scenario error %s: %s", scenario_id, e)
            results.append({
                'scenario_id': scenario_id,
                'scenario_name': scenario.get('name', 'Unknown'),
                'url': url,
                'timestamp': datetime.now().isoformat(),
                'success': False,
                'error': str(e)
            })
    
    # Create summary report
    successful_results = [r for r in results if r['success']]
    failed_results = [r for r in results if not r['success']]
    
    summary = {
        'timestamp': datetime.now().isoformat(),
        'url': url,
        'total_scenarios': len(scenarios),
        'successful_scenarios': len(successful_results),
        'failed_scenarios': len(failed_results),
        'success_rate': round((len(successful_results) / len(scenarios)) * 100, 2) if scenarios else 0,
        'results': results
    }
    
    # Save summary report
    output_dir = Path(config.output_settings['reports_dir'])
    output_dir.mkdir(exist_ok=True)
    
    summary_file = output_dir / f"batch_summary_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    
    with open(summary_file, 'w', encoding='utf-8') as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    
    logger.info("Batch execution completed: %d/%d scenarios successful (%.1f%%)", 
               summary['successful_scenarios'], summary['total_scenarios'], summary['success_rate'])
    logger.info("Summary report saved: %s", summary_file)
    
    return summary


def main():
    """Main function for chatbot conversation simulation."""
    parser = argparse.ArgumentParser(
        description="Chatbot Playwright Simulator - Universal Web Chatbot Testing Framework",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py --url https://example.com/chat --scenario invoice_request
  python main.py --url https://chatbot.site.com --all
  python main.py --url https://support.company.com/chat --scenario tour_questions --headless
        """
    )
    
    parser.add_argument(
        "--url", "-u", 
        type=str, 
        required=False,
        help="URL of the chatbot website to test"
    )
    
    parser.add_argument(
        "--scenario", "-s", 
        type=str,
        help="Specific scenario name to run (see scenarios.json) or 'random' for random selection"
    )
    
    parser.add_argument(
        "--all", "-a", 
        action="store_true",
        help="Run all available scenarios"
    )
    
    parser.add_argument(
        "--gemini-key", 
        type=str,
        help="Gemini API key (or set GEMINI_API_KEY environment variable)"
    )
    
    parser.add_argument(
        "--headless", 
        action="store_true",
        help="Run browser in headless mode (no GUI)"
    )
    
    parser.add_argument(
        "--debug", 
        action="store_true",
        help="Enable debug logging"
    )
    
    parser.add_argument(
        "--screenshots", 
        action="store_true",
        help="Enable screenshot capture during conversation"
    )
    
    parser.add_argument(
        "--persona", 
        type=str,
        choices=["cooperative", "demanding", "confused", "impatient", "random"],
        default="cooperative",
        help="User persona type for conversation simulation (default: cooperative)"
    )
    
    parser.add_argument(
        "--list-scenarios", 
        action="store_true",
        help="List all available scenarios and exit"
    )
    
    args = parser.parse_args()
    
    # Configure logging level based on debug flag
    if args.debug:
        logging.getLogger().setLevel(logging.DEBUG)
        logger.debug("Debug logging enabled")
    
    # Load scenarios first for listing
    scenarios = load_scenarios()
    
    # List scenarios if requested
    if args.list_scenarios:
        print("\nAvailable scenarios:")
        print("=" * 50)
        for scenario_id, scenario in scenarios.items():
            try:
                print(f"ID: {scenario_id}")
                print(f"Name: {scenario['name']}")
                print(f"Description: {scenario['description']}")
                print(f"Max Turns: {scenario.get('max_turns', 'N/A')}")
                print("-" * 30)
            except UnicodeEncodeError:
                print(f"ID: {scenario_id}")
                print(f"Name: {scenario['name'].encode('ascii', 'replace').decode('ascii')}")
                print(f"Description: {scenario['description'].encode('ascii', 'replace').decode('ascii')}")
                print(f"Max Turns: {scenario.get('max_turns', 'N/A')}")
                print("-" * 30)
        print(f"\nTotal scenarios: {len(scenarios)}")
        return
    
    # Validate that URL is provided for non-listing operations
    if not args.url:
        logger.error("URL is required when not using --list-scenarios")
        parser.print_help()
        sys.exit(1)
    
    # Get API key
    api_key = args.gemini_key or os.getenv('GEMINI_API_KEY')
    if not api_key:
        logger.error("Gemini API key required. Use --gemini-key or set GEMINI_API_KEY environment variable.")
        sys.exit(1)
    
    # Validate URL
    if not args.url.startswith(('http://', 'https://')):
        logger.error("Invalid URL. Must start with http:// or https://")
        sys.exit(1)
    
    # Load configuration
    config = Config()
    
    # Override headless setting if specified
    if args.headless:
        config._config_data['browser_settings']['headless'] = True
        logger.info("Running in headless mode")
    
    # Override screenshots setting if specified
    if args.screenshots:
        config._config_data['output_settings']['save_screenshots'] = True
        logger.info("Screenshots enabled")
    
    # Validate scenarios
    if not scenarios:
        logger.error("No scenarios available")
        sys.exit(1)
    
    # Parse persona type
    persona_type = PersonaType(args.persona.lower())
    logger.info("Selected persona: %s", persona_type.value)
    
    # Run scenarios
    try:
        if args.all:
            # Run all scenarios
            logger.info("Running all scenarios on URL: %s", args.url)
            # For batch runs, use random persona for variety
            batch_persona = PersonaType.RANDOM if persona_type == PersonaType.COOPERATIVE else persona_type
            asyncio.run(run_all_scenarios(config, api_key, scenarios, args.url, batch_persona))
            
        elif args.scenario:
            # Run specific scenario
            if args.scenario == "random":
                # Select random scenario
                random_scenario_id = random.choice(list(scenarios.keys()))
                selected_scenario = scenarios[random_scenario_id]
                logger.info("Random scenario selected: '%s' on URL: %s with persona: %s", 
                           selected_scenario['name'], args.url, persona_type.value)
                asyncio.run(run_single_scenario(config, api_key, selected_scenario, args.url, persona_type))
            elif args.scenario not in scenarios:
                logger.error("Scenario '%s' not found. Available scenarios: %s", 
                           args.scenario, list(scenarios.keys()))
                logger.info("Use --list-scenarios to see all available scenarios")
                logger.info("Use --scenario random to select a random scenario")
                sys.exit(1)
            else:
                logger.info("Running scenario '%s' on URL: %s with persona: %s", 
                           args.scenario, args.url, persona_type.value)
                asyncio.run(run_single_scenario(config, api_key, scenarios[args.scenario], args.url, persona_type))
            
        else:
            # Run first available scenario as default
            first_scenario = next(iter(scenarios.values()))
            logger.info("No scenario specified. Running default scenario: %s on URL: %s with persona: %s", 
                       first_scenario['name'], args.url, persona_type.value)
            asyncio.run(run_single_scenario(config, api_key, first_scenario, args.url, persona_type))
            
    except KeyboardInterrupt:
        logger.info("Simulation interrupted by user")
        sys.exit(0)
    except Exception as e:
        logger.error("Simulation failed: %s", e)
        sys.exit(1)


if __name__ == "__main__":
    main()
