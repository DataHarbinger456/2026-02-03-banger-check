# banger-check

Score your content's viral potential before you post.

Inspired by X's new "Certified Banger" badge system. Analyzes tweets, posts, and hooks for viral potential using pattern recognition and optional AI analysis.

## Features

- **Hook Strength** - How attention-grabbing is your opening?
- **Controversy Score** - Does it take a strong stance?
- **Emotional Trigger** - Does it evoke feelings?
- **Shareability** - Would people quote/repost this?
- **Length Optimization** - Right size for the platform?
- **Engagement Bait** - Does it invite responses?

## Installation

```bash
# Clone the repo
git clone https://github.com/DataHarbinger456/2026-02-03-banger-check.git
cd 2026-02-03-banger-check

# Install dependencies
pip install -r requirements.txt

# Optional: Make it executable
chmod +x banger_check.py
```

## Usage

```bash
# Basic usage
python banger_check.py "Your hot take here"

# Platform-specific analysis
python banger_check.py --platform linkedin "Longer LinkedIn post..."
python banger_check.py --platform thread "Thread opener tweet"

# Use AI for deeper analysis
export ANTHROPIC_API_KEY="your-key"  # or OPENAI_API_KEY
python banger_check.py --ai "Your content"

# Pipe content
echo "My viral tweet" | python banger_check.py

# JSON output for scripts
python banger_check.py --json "Your content"

# Just the score
python banger_check.py -q "Your content"
```

## Example Output

```
==================================================
           BANGER CHECK RESULTS
==================================================

  Content preview: "Nobody talks about this but AI is actually mak..."

  ──────────────────────────────────────────────
  Hook Strength      ████████████████░░░░ 80
  Controversy        ████████████░░░░░░░░ 62
  Emotional Trigger  ██████████████░░░░░░ 71
  Shareability       ███████████████░░░░░ 75
  Length Score       ██████████████████░░ 90
  Engagement Bait    █████████████░░░░░░░ 65

  ──────────────────────────────────────────────
  OVERALL SCORE      ███████████████░░░░░ 74

  Verdict: ✨ Almost There

  Suggestions:
     • More spice - take a clearer stance or challenge common belief
     • End with a question or challenge to spark replies

==================================================
```

## Scoring Methodology

The tool analyzes several factors:

### Hook Strength (25% weight)
- Opening word patterns (I, You, We)
- Power words (finally, actually, secret)
- Question hooks
- Numbers/stats in opener

### Controversy (15% weight)
- Contrarian markers (overrated, wrong, hot take)
- Negation patterns
- "Most people" framing

### Emotional Trigger (20% weight)
- Direct emotional vocabulary
- Exclamation points (passion)
- ALL CAPS emphasis
- Personal pronouns (relatability)

### Shareability (15% weight)
- Quotable length (15-50 words ideal)
- Clear takeaways
- Thread indicators
- Universal framing (you/we vs I)

### Length Score (10% weight)
- Twitter: 71-100 chars optimal
- LinkedIn: 150-300 words optimal
- Threads: 50-200 char hooks

### Engagement Bait (15% weight)
- Questions in content
- Explicit CTAs
- Challenge endings

## AI Mode

For deeper analysis, enable AI mode with `--ai`. Requires either:
- `ANTHROPIC_API_KEY` (uses Claude)
- `OPENAI_API_KEY` (uses GPT-4o-mini)

AI mode provides more nuanced scoring and specific improvement suggestions.

## Verdicts

- **CERTIFIED BANGER** (85+): Ship it immediately
- **Almost There** (70-84): Minor tweaks needed
- **Needs Work** (50-69): Rethink the approach
- **Flop Alert** (<50): Back to the drawing board

## Pro Tips

1. **Lead with controversy** - Soft openers get scrolled past
2. **End with engagement** - Questions and challenges drive replies
3. **Keep it quotable** - If someone screenshots it, will it make sense alone?
4. **Hit an emotion** - Facts tell, feelings sell
5. **Platform matters** - What works on Twitter flops on LinkedIn

## License

MIT

---

Built overnight by AI | Feb 3, 2026
