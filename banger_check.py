#!/usr/bin/env python3
"""
banger-check: Score your content's viral potential before you post.

Inspired by X's "Certified Banger" badge system.
Analyzes tweets, posts, and hooks for viral potential.
"""

import argparse
import json
import os
import re
import sys
from dataclasses import dataclass
from typing import Optional

try:
    import anthropic
    HAS_ANTHROPIC = True
except ImportError:
    HAS_ANTHROPIC = False

try:
    import openai
    HAS_OPENAI = True
except ImportError:
    HAS_OPENAI = False


@dataclass
class BangerScore:
    """Scores for viral content analysis."""
    hook_strength: int  # 0-100
    controversy: int  # 0-100
    emotional_trigger: int  # 0-100
    shareability: int  # 0-100
    length_score: int  # 0-100
    engagement_bait: int  # 0-100
    overall: int  # 0-100
    verdict: str  # "CERTIFIED BANGER", "Almost There", "Needs Work", "Flop Alert"
    suggestions: list[str]


# Viral patterns and triggers
POWER_WORDS = [
    "secret", "finally", "truth", "nobody", "everyone", "actually", "stop",
    "never", "always", "mistake", "wrong", "right", "best", "worst", "hack",
    "unpopular", "hot take", "controversial", "thread", "lesson", "learned",
    "changed", "everything", "realize", "discovered", "turns out", "apparently",
    "breaking", "important", "urgent", "warning", "exposed", "revealed"
]

EMOTIONAL_TRIGGERS = [
    "frustrated", "angry", "excited", "shocked", "surprised", "amazed",
    "can't believe", "mind blown", "game changer", "life changing",
    "wish i knew", "regret", "proud", "embarrassed", "scared", "worried"
]

ENGAGEMENT_HOOKS = [
    "?", "agree?", "thoughts?", "am i wrong", "change my mind", "fight me",
    "unpopular opinion", "hot take", "thread:", "1/", "let me explain",
    "here's why", "here's what", "this is why", "nobody talks about"
]

CONTROVERSY_MARKERS = [
    "overrated", "underrated", "dead wrong", "stop saying", "unpopular",
    "controversial", "most people", "nobody wants to hear", "truth is",
    "hot take", "i said what i said", "fight me", "disagree", "wrong"
]


def analyze_hook(text: str) -> int:
    """Score the opening hook strength (0-100)."""
    first_line = text.split('\n')[0].lower() if '\n' in text else text[:100].lower()
    score = 50  # Base score

    # Strong opening patterns
    if first_line.startswith(("i ", "you ", "we ", "they ")):
        score += 10  # Personal/direct

    if any(word in first_line for word in ["just", "finally", "actually"]):
        score += 15

    # Question hooks
    if "?" in first_line[:50]:
        score += 15

    # Power words in hook
    hook_power_words = sum(1 for w in POWER_WORDS if w in first_line)
    score += min(hook_power_words * 8, 25)

    # Numbers in hook (lists, stats)
    if re.search(r'\b\d+\b', first_line):
        score += 10

    # Short punchy opener
    if len(first_line) < 50 and len(first_line) > 10:
        score += 10

    return min(score, 100)


def analyze_controversy(text: str) -> int:
    """Score controversy/hot take level (0-100)."""
    text_lower = text.lower()
    score = 30  # Base score

    controversy_count = sum(1 for marker in CONTROVERSY_MARKERS if marker in text_lower)
    score += controversy_count * 12

    # Negation patterns (contrarian takes)
    negations = len(re.findall(r"\b(don't|won't|can't|shouldn't|isn't|aren't|not|never)\b", text_lower))
    score += min(negations * 8, 20)

    # "Most people" pattern (signals contrarian take)
    if "most people" in text_lower or "everyone thinks" in text_lower:
        score += 15

    return min(score, 100)


def analyze_emotional_trigger(text: str) -> int:
    """Score emotional resonance (0-100)."""
    text_lower = text.lower()
    score = 40  # Base score

    # Direct emotional words
    emotion_count = sum(1 for trigger in EMOTIONAL_TRIGGERS if trigger in text_lower)
    score += emotion_count * 10

    # Exclamation points (passion indicator)
    exclamations = text.count('!')
    score += min(exclamations * 5, 15)

    # ALL CAPS words (emphasis)
    caps_words = len(re.findall(r'\b[A-Z]{2,}\b', text))
    score += min(caps_words * 5, 15)

    # Personal pronouns (relatability)
    personal = len(re.findall(r'\b(i|me|my|we|our|you|your)\b', text_lower))
    score += min(personal * 3, 20)

    return min(score, 100)


def analyze_shareability(text: str) -> int:
    """Score how shareable/quotable the content is (0-100)."""
    text_lower = text.lower()
    score = 45  # Base score

    # Quotable length (not too long, not too short)
    word_count = len(text.split())
    if 15 <= word_count <= 50:
        score += 20
    elif 10 <= word_count <= 70:
        score += 10

    # Has a clear takeaway/lesson
    if any(phrase in text_lower for phrase in ["lesson", "learned", "takeaway", "remember", "never forget"]):
        score += 15

    # Thread indicator (people share threads)
    if "thread" in text_lower or re.search(r'\b1/\d+\b', text_lower):
        score += 15

    # Universally relatable (we/you vs I)
    if text_lower.count("you") + text_lower.count("we") > text_lower.count("i "):
        score += 10

    return min(score, 100)


def analyze_length(text: str, platform: str = "twitter") -> int:
    """Score length optimization for platform (0-100)."""
    char_count = len(text)
    word_count = len(text.split())

    if platform == "twitter":
        # Optimal: 71-100 chars, still good up to 280
        if 71 <= char_count <= 100:
            return 100
        elif 50 <= char_count <= 140:
            return 85
        elif char_count <= 280:
            return 70
        else:
            return max(30, 70 - (char_count - 280) // 10)

    elif platform == "linkedin":
        # Optimal: 150-300 words for engagement
        if 150 <= word_count <= 300:
            return 100
        elif 100 <= word_count <= 400:
            return 80
        elif 50 <= word_count <= 500:
            return 60
        else:
            return 40

    elif platform == "thread":
        # Threads: first tweet should hook, full thread 5-15 tweets worth
        if 50 <= char_count <= 200:  # Good hook length
            return 90
        elif char_count <= 280:
            return 75
        else:
            return 60

    return 70  # Default


def analyze_engagement_bait(text: str) -> int:
    """Score engagement triggers/CTAs (0-100)."""
    text_lower = text.lower()
    score = 35  # Base score

    # Question mark (invites response)
    if "?" in text:
        score += 20

    # Explicit engagement hooks
    hook_count = sum(1 for hook in ENGAGEMENT_HOOKS if hook in text_lower)
    score += min(hook_count * 12, 35)

    # Call to action patterns
    if any(cta in text_lower for cta in ["comment", "share", "repost", "save this", "bookmark"]):
        score += 10

    # Ends with question or challenge
    last_sentence = text.rstrip().split('.')[-1].strip() if '.' in text else text
    if last_sentence.endswith('?') or any(word in last_sentence.lower() for word in ["thoughts", "agree", "wrong"]):
        score += 15

    return min(score, 100)


def get_verdict(overall_score: int) -> str:
    """Get verdict based on overall score."""
    if overall_score >= 85:
        return "🔥 CERTIFIED BANGER"
    elif overall_score >= 70:
        return "✨ Almost There"
    elif overall_score >= 50:
        return "🤔 Needs Work"
    else:
        return "💀 Flop Alert"


def generate_suggestions(scores: dict, text: str) -> list[str]:
    """Generate improvement suggestions based on weak areas."""
    suggestions = []

    if scores['hook'] < 60:
        suggestions.append("🎣 Stronger hook needed - lead with your most provocative point")

    if scores['controversy'] < 50:
        suggestions.append("🌶️ Add some spice - take a clearer stance or challenge common belief")

    if scores['emotional'] < 50:
        suggestions.append("💖 More emotion - share the feeling, not just the fact")

    if scores['shareable'] < 60:
        suggestions.append("🔄 Make it quotable - add a clear takeaway people want to share")

    if scores['length'] < 70:
        if len(text) > 280:
            suggestions.append("✂️ Tighten it up - cut the fluff, keep the punch")
        else:
            suggestions.append("📝 Might need more context - expand the thought slightly")

    if scores['engagement'] < 50:
        suggestions.append("❓ End with a question or challenge to spark replies")

    if not suggestions:
        suggestions.append("🚀 Ship it! This is ready to go viral")

    return suggestions


def analyze_with_heuristics(text: str, platform: str = "twitter") -> BangerScore:
    """Analyze content using rule-based heuristics."""
    hook = analyze_hook(text)
    controversy = analyze_controversy(text)
    emotional = analyze_emotional_trigger(text)
    shareable = analyze_shareability(text)
    length = analyze_length(text, platform)
    engagement = analyze_engagement_bait(text)

    # Weighted average for overall score
    weights = {
        'hook': 0.25,
        'controversy': 0.15,
        'emotional': 0.20,
        'shareable': 0.15,
        'length': 0.10,
        'engagement': 0.15
    }

    overall = int(
        hook * weights['hook'] +
        controversy * weights['controversy'] +
        emotional * weights['emotional'] +
        shareable * weights['shareable'] +
        length * weights['length'] +
        engagement * weights['engagement']
    )

    scores = {
        'hook': hook,
        'controversy': controversy,
        'emotional': emotional,
        'shareable': shareable,
        'length': length,
        'engagement': engagement
    }

    return BangerScore(
        hook_strength=hook,
        controversy=controversy,
        emotional_trigger=emotional,
        shareability=shareable,
        length_score=length,
        engagement_bait=engagement,
        overall=overall,
        verdict=get_verdict(overall),
        suggestions=generate_suggestions(scores, text)
    )


def analyze_with_ai(text: str, platform: str = "twitter") -> Optional[BangerScore]:
    """Analyze content using AI for deeper insights."""
    prompt = f"""Analyze this {platform} content for viral potential. Score each factor 0-100:

Content: "{text}"

Evaluate:
1. Hook Strength - How attention-grabbing is the opening?
2. Controversy - Does it take a strong/contrarian stance?
3. Emotional Trigger - Does it evoke strong feelings?
4. Shareability - Would people quote/repost this?
5. Length Optimization - Is it the right length for {platform}?
6. Engagement Bait - Does it invite responses/interaction?

Respond in JSON format:
{{
    "hook_strength": <0-100>,
    "controversy": <0-100>,
    "emotional_trigger": <0-100>,
    "shareability": <0-100>,
    "length_score": <0-100>,
    "engagement_bait": <0-100>,
    "suggestions": ["suggestion1", "suggestion2", "suggestion3"]
}}"""

    try:
        if HAS_ANTHROPIC and os.getenv("ANTHROPIC_API_KEY"):
            client = anthropic.Anthropic()
            response = client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=500,
                messages=[{"role": "user", "content": prompt}]
            )
            result = json.loads(response.content[0].text)

        elif HAS_OPENAI and os.getenv("OPENAI_API_KEY"):
            client = openai.OpenAI()
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}],
                response_format={"type": "json_object"}
            )
            result = json.loads(response.choices[0].message.content)

        else:
            return None

        overall = int(
            result['hook_strength'] * 0.25 +
            result['controversy'] * 0.15 +
            result['emotional_trigger'] * 0.20 +
            result['shareability'] * 0.15 +
            result['length_score'] * 0.10 +
            result['engagement_bait'] * 0.15
        )

        return BangerScore(
            hook_strength=result['hook_strength'],
            controversy=result['controversy'],
            emotional_trigger=result['emotional_trigger'],
            shareability=result['shareability'],
            length_score=result['length_score'],
            engagement_bait=result['engagement_bait'],
            overall=overall,
            verdict=get_verdict(overall),
            suggestions=result.get('suggestions', [])
        )

    except Exception as e:
        print(f"AI analysis failed: {e}", file=sys.stderr)
        return None


def print_score_bar(label: str, score: int, width: int = 20):
    """Print a visual score bar."""
    filled = int(score / 100 * width)
    empty = width - filled

    if score >= 80:
        color = "\033[92m"  # Green
    elif score >= 60:
        color = "\033[93m"  # Yellow
    else:
        color = "\033[91m"  # Red

    reset = "\033[0m"
    bar = f"{color}{'█' * filled}{'░' * empty}{reset}"
    print(f"  {label:18} {bar} {score}")


def print_results(score: BangerScore, text: str):
    """Print formatted results."""
    print("\n" + "=" * 50)
    print("           🎯 BANGER CHECK RESULTS")
    print("=" * 50)

    print(f"\n  Content preview: \"{text[:60]}{'...' if len(text) > 60 else ''}\"")
    print(f"\n  {'─' * 46}")

    print_score_bar("Hook Strength", score.hook_strength)
    print_score_bar("Controversy", score.controversy)
    print_score_bar("Emotional Trigger", score.emotional_trigger)
    print_score_bar("Shareability", score.shareability)
    print_score_bar("Length Score", score.length_score)
    print_score_bar("Engagement Bait", score.engagement_bait)

    print(f"\n  {'─' * 46}")
    print_score_bar("OVERALL SCORE", score.overall)

    print(f"\n  Verdict: {score.verdict}")

    if score.suggestions:
        print(f"\n  📋 Suggestions:")
        for suggestion in score.suggestions:
            print(f"     • {suggestion}")

    print("\n" + "=" * 50)


def main():
    parser = argparse.ArgumentParser(
        description="Score your content's viral potential before you post.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  banger-check "This is my hot take about AI"
  banger-check --platform linkedin "Longer form content here..."
  banger-check --ai "Use AI for deeper analysis"
  echo "My content" | banger-check

Platforms: twitter (default), linkedin, thread
"""
    )

    parser.add_argument("content", nargs="?", help="Content to analyze")
    parser.add_argument("-p", "--platform", choices=["twitter", "linkedin", "thread"],
                        default="twitter", help="Target platform (default: twitter)")
    parser.add_argument("--ai", action="store_true",
                        help="Use AI for deeper analysis (requires ANTHROPIC_API_KEY or OPENAI_API_KEY)")
    parser.add_argument("--json", action="store_true", help="Output as JSON")
    parser.add_argument("-q", "--quiet", action="store_true",
                        help="Only output the score number")

    args = parser.parse_args()

    # Get content from argument or stdin
    if args.content:
        text = args.content
    elif not sys.stdin.isatty():
        text = sys.stdin.read().strip()
    else:
        print("Enter your content (Ctrl+D when done):")
        text = sys.stdin.read().strip()

    if not text:
        print("Error: No content provided", file=sys.stderr)
        sys.exit(1)

    # Analyze
    if args.ai:
        score = analyze_with_ai(text, args.platform)
        if not score:
            print("AI analysis unavailable, falling back to heuristics...", file=sys.stderr)
            score = analyze_with_heuristics(text, args.platform)
    else:
        score = analyze_with_heuristics(text, args.platform)

    # Output
    if args.quiet:
        print(score.overall)
    elif args.json:
        output = {
            "content": text,
            "platform": args.platform,
            "scores": {
                "hook_strength": score.hook_strength,
                "controversy": score.controversy,
                "emotional_trigger": score.emotional_trigger,
                "shareability": score.shareability,
                "length_score": score.length_score,
                "engagement_bait": score.engagement_bait,
                "overall": score.overall
            },
            "verdict": score.verdict,
            "suggestions": score.suggestions
        }
        print(json.dumps(output, indent=2))
    else:
        print_results(score, text)


if __name__ == "__main__":
    main()
