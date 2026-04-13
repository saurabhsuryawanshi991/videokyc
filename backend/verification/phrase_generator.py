"""
Random Phrase Generator for VideoKYC
Generates 4-word phrases for customer verification
"""
import random
from typing import List, Tuple

# Word lists categorized for natural phrase generation
ADJECTIVES = [
    'blue', 'green', 'red', 'bright', 'dark', 'light', 'tall', 'short',
    'happy', 'calm', 'warm', 'cool', 'fresh', 'clean', 'soft', 'smooth',
    'quick', 'slow', 'loud', 'quiet', 'strong', 'gentle', 'bold', 'mild'
]

NOUNS = [
    'river', 'mountain', 'forest', 'ocean', 'garden', 'flower', 'tree', 'bird',
    'cloud', 'sun', 'moon', 'star', 'rain', 'wind', 'stone', 'leaf',
    'bridge', 'road', 'house', 'book', 'music', 'door', 'window', 'chair'
]

VERBS = [
    'runs', 'flows', 'grows', 'shines', 'moves', 'falls', 'rises', 'turns',
    'opens', 'closes', 'brings', 'takes', 'gives', 'makes', 'finds', 'keeps'
]

ADVERBS = [
    'slowly', 'quickly', 'gently', 'softly', 'brightly', 'calmly', 'quietly',
    'smoothly', 'steadily', 'lightly', 'warmly', 'clearly', 'freely', 'truly'
]

NUMBERS_WORDS = [
    'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten',
    'eleven', 'twelve', 'thirteen', 'fourteen', 'fifteen', 'sixteen', 'twenty'
]


def generate_random_phrase(word_count: int = 4) -> Tuple[str, List[str]]:
    """
    Generate a random phrase with specified word count.
    Returns tuple of (phrase_string, list_of_words)
    """
    words = []
    
    if word_count >= 4:
        # Pattern: [Adjective] [Noun] [Verb] [Adverb/Number]
        words.append(random.choice(ADJECTIVES))
        words.append(random.choice(NOUNS))
        words.append(random.choice(VERBS))
        
        # Remaining words
        remaining = word_count - 3
        word_pools = [ADVERBS, NUMBERS_WORDS, ADJECTIVES, NOUNS]
        for _ in range(remaining):
            pool = random.choice(word_pools)
            word = random.choice(pool)
            while word in words:  # Avoid duplicates
                word = random.choice(pool)
            words.append(word)
    else:
        # For shorter phrases, mix different word types
        all_words = ADJECTIVES + NOUNS + NUMBERS_WORDS
        words = random.sample(all_words, word_count)
    
    phrase = ' '.join(words)
    return phrase, words


def generate_numeric_phrase(digit_count: int = 6) -> Tuple[str, List[str]]:
    """
    Generate a random numeric phrase.
    Returns tuple of (phrase_string, list_of_digits_as_words)
    """
    digits = [str(random.randint(0, 9)) for _ in range(digit_count)]
    
    digit_words = {
        '0': 'zero', '1': 'one', '2': 'two', '3': 'three', '4': 'four',
        '5': 'five', '6': 'six', '7': 'seven', '8': 'eight', '9': 'nine'
    }
    
    words = [digit_words[d] for d in digits]
    phrase = ' '.join(words)
    
    return phrase, words


def calculate_phrase_match_score(original_words: List[str], spoken_words: List[str]) -> float:
    """
    Calculate match score between original phrase and spoken phrase.
    Returns score between 0.0 and 1.0
    """
    if not original_words or not spoken_words:
        return 0.0
    
    # Normalize words
    original_normalized = [w.lower().strip() for w in original_words]
    spoken_normalized = [w.lower().strip() for w in spoken_words]
    
    # Calculate matches
    matches = 0
    for orig_word in original_normalized:
        if orig_word in spoken_normalized:
            matches += 1
            spoken_normalized.remove(orig_word)  # Remove to handle duplicates
    
    # Score based on matches and word count similarity
    match_ratio = matches / len(original_normalized)
    length_penalty = 1 - abs(len(original_words) - len(spoken_words)) / max(len(original_words), len(spoken_words))
    
    score = (match_ratio * 0.8) + (length_penalty * 0.2)
    
    return min(1.0, max(0.0, score))


def validate_phrase_timing(generated_at, expires_at, verified_at) -> bool:
    """
    Validate that phrase was verified within time limit.
    """
    if not verified_at:
        return False
    return generated_at <= verified_at <= expires_at

