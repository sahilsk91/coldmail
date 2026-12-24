"""Spintax parser for email personalization.

Spintax format: {option1|option2|option3}
Nested spintax is also supported: {Hi|Hey {there|friend}|Hello}

Example:
    Input: "{Hi|Hey|Hello} {{first_name}}, {how are you|hope you're doing well}?"
    Output: "Hey John, hope you're doing well?"
"""
import re
import random
from typing import Optional


def parse_spintax(text: str, seed: Optional[int] = None) -> str:
    """
    Parse spintax and return a randomized version.
    
    Args:
        text: Input text with spintax like {option1|option2}
        seed: Optional random seed for reproducible results (useful for testing)
    
    Returns:
        Text with spintax resolved to random choices
    
    Example:
        >>> parse_spintax("{Hi|Hey} there!")
        "Hey there!"  # or "Hi there!"
    """
    if seed is not None:
        random.seed(seed)
    
    # Pattern to match innermost spintax (no nested braces)
    # We use a greedy approach: start from innermost and work outward
    pattern = r'\{([^{}]+)\}'
    
    # Keep replacing until no more spintax
    max_iterations = 100  # Prevent infinite loops
    iterations = 0
    
    while '{' in text and '|' in text and iterations < max_iterations:
        iterations += 1
        
        def replace_spintax(match):
            options = match.group(1).split('|')
            # Filter out empty options
            options = [opt for opt in options if opt.strip()]
            if not options:
                return ''
            return random.choice(options)
        
        new_text = re.sub(pattern, replace_spintax, text)
        
        # If no change, we're done (might have unbalanced braces)
        if new_text == text:
            break
        
        text = new_text
    
    return text


def has_spintax(text: str) -> bool:
    """Check if text contains spintax patterns."""
    # Must have both { } and | inside
    pattern = r'\{[^{}]*\|[^{}]*\}'
    return bool(re.search(pattern, text))


def preview_spintax(text: str, count: int = 5) -> list:
    """
    Generate multiple spintax variations for preview.
    
    Args:
        text: Input text with spintax
        count: Number of variations to generate
    
    Returns:
        List of resolved text variations
    """
    variations = set()
    max_attempts = count * 10  # Try more times to get unique variations
    attempts = 0
    
    while len(variations) < count and attempts < max_attempts:
        attempts += 1
        variation = parse_spintax(text)
        variations.add(variation)
    
    return list(variations)


def count_combinations(text: str) -> int:
    """
    Count the total number of possible spintax combinations.
    
    This is an approximation for nested spintax.
    """
    pattern = r'\{([^{}]+)\}'
    matches = re.findall(pattern, text)
    
    if not matches:
        return 1
    
    total = 1
    for match in matches:
        options = [opt for opt in match.split('|') if opt.strip()]
        total *= max(len(options), 1)
    
    return total


# Convenience functions for common spintax patterns
GREETINGS = "{Hi|Hey|Hello|Good morning|Good afternoon}"
SIGNOFFS = "{Best|Cheers|Thanks|Best regards|Kind regards}"
OPENERS = "{I noticed|I saw|I came across|I found}"
QUESTIONS = "{Would you be open to|Are you interested in|Would you like to|Can we schedule}"

def humanize_email(subject: str, body: str) -> tuple:
    """
    Apply spintax parsing to both subject and body.
    
    Returns:
        Tuple of (parsed_subject, parsed_body)
    """
    return parse_spintax(subject), parse_spintax(body)
