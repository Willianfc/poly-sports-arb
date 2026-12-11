"""Common normalization utilities for market data.

Provides functions to normalize odds, probabilities, and prices
from different sources into consistent formats.
"""

from typing import Optional


def american_to_decimal(odds: float) -> float:
    """Convert American odds to decimal odds.
    
    Args:
        odds: American odds (e.g., +150, -200)
        
    Returns:
        Decimal odds (e.g., 2.50, 1.50)
    """
    if odds > 0:
        return 1 + (odds / 100)
    else:
        return 1 + (100 / abs(odds))


def decimal_to_american(odds: float) -> float:
    """Convert decimal odds to American odds.
    
    Args:
        odds: Decimal odds (e.g., 2.50, 1.50)
        
    Returns:
        American odds (e.g., +150, -200)
    """
    if odds >= 2.0:
        return (odds - 1) * 100
    else:
        return -100 / (odds - 1)


def decimal_to_probability(odds: float) -> float:
    """Convert decimal odds to implied probability.
    
    Args:
        odds: Decimal odds
        
    Returns:
        Implied probability (0-1)
    """
    return 1 / odds


def probability_to_decimal(probability: float) -> float:
    """Convert probability to decimal odds.
    
    Args:
        probability: Probability (0-1)
        
    Returns:
        Decimal odds
    """
    return 1 / probability if probability > 0 else float('inf')


def american_to_probability(odds: float) -> float:
    """Convert American odds to implied probability.
    
    Args:
        odds: American odds
        
    Returns:
        Implied probability (0-1)
    """
    decimal = american_to_decimal(odds)
    return decimal_to_probability(decimal)


def normalize_price_to_probability(
    price: float,
    source: str
) -> Optional[float]:
    """Normalize a price from any source to probability (0-1).
    
    Args:
        price: Raw price from source
        source: Source identifier ('polymarket', 'kalshi', 'betfair')
        
    Returns:
        Normalized probability or None
    """
    if price is None:
        return None
    
    source_lower = source.lower()
    
    # Polymarket and Kalshi already use 0-1 probability
    if source_lower in ('polymarket', 'kalshi'):
        return float(price)
    
    # Betfair uses various formats depending on market
    if source_lower == 'betfair':
        # Assume decimal odds for now
        return decimal_to_probability(float(price))
    
    # Default: assume already probability
    return float(price)


def calculate_vig_free_probabilities(
    prob1: float,
    prob2: float
) -> tuple:
    """Calculate vig-free (fair) probabilities for a binary market.
    
    Args:
        prob1: Implied probability of outcome 1
        prob2: Implied probability of outcome 2
        
    Returns:
        Tuple of (fair_prob1, fair_prob2)
    """
    total = prob1 + prob2
    if total <= 0:
        return (0.5, 0.5)
    
    fair1 = prob1 / total
    fair2 = prob2 / total
    return (fair1, fair2)


def format_price(price: Optional[float], decimals: int = 3) -> str:
    """Format a price for display.
    
    Args:
        price: Price value
        decimals: Number of decimal places
        
    Returns:
        Formatted string
    """
    if price is None:
        return "-"
    return f"{price:.{decimals}f}"
