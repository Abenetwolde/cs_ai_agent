"""
Confidence scoring for AI responses.
Calculates how confident the system is in its response based on:
- Model tier used
- RAG relevance scores
- Tool execution success
"""
import statistics
from typing import Any

# Base confidence by model tier
MODEL_TIER_CONFIDENCE: dict[str, float] = {
    'langgraph-react': 0.92,
    'addis-1-alef': 0.85,
    'gemini-fallback': 0.70,
    'gemini-3.5-flash-lite': 0.70,
    'local-fallback': 0.50,
    'langgraph-react-admin': 0.92,
    'gemini-fallback-admin': 0.70,
    'deterministic': 0.45,
}


def _is_tool_successful(tool_entry: dict) -> bool:
    """Determine whether a tool result indicates success."""
    result = tool_entry.get('result', {})
    if not result:
        return False
    if result.get('found') is True:
        return True
    if result.get('updated') is True:
        return True
    if result.get('success') is True:
        return True
    if result.get('checked_out') is True:
        return True
    if result.get('cancelled') is True:
        return True
    if result.get('created') is True:
        return True
    if result.get('added') is True:
        return True
    if result.get('removed') is True:
        return True
    if result.get('escalated') is True:
        return True
    if result.get('ticket_id'):
        return True
    if result.get('products') is not None:
        return True
    if result.get('orders') is not None:
        return True
    if result.get('items') is not None:
        return True
    return False


def calculate_confidence(
    active_model: str,
    rag_relevance_scores: list[float] | None = None,
    tool_results: list[dict] | None = None,
) -> float:
    """
    Calculate overall confidence score (0.0 – 1.0).

    Factors:
      1. Model tier weight (50 %)
      2. RAG relevance weight (30 %)
      3. Tool success weight (20 %)
    """
    rag_relevance_scores = rag_relevance_scores or []
    tool_results = tool_results or []

    # 1. Model-tier score
    model_score = MODEL_TIER_CONFIDENCE.get(active_model, 0.50)

    # 2. RAG relevance score
    if rag_relevance_scores:
        avg_relevance = statistics.mean(rag_relevance_scores)
        # Scale: 0.24 (minimum threshold) → 0.3,  1.0 → 1.0
        rag_score = min(1.0, max(0.3, avg_relevance))
    else:
        rag_score = 0.3  # No RAG context found

    # 3. Tool-success score
    if tool_results:
        successful = sum(1 for t in tool_results if _is_tool_successful(t))
        tool_score = successful / len(tool_results) if tool_results else 0.5
    else:
        tool_score = 0.5  # No tools called

    # Weighted combination
    confidence = 0.50 * model_score + 0.30 * rag_score + 0.20 * tool_score
    return round(min(1.0, max(0.0, confidence)), 2)


UNCERTAINTY_PHRASES: dict[str, dict[str, str]] = {
    'moderate': {
        'en': (
            '\n\n*I’m fairly confident about this, but please double-check with a'
            ' team member if anything seems off.*'
        ),
        'am': (
            '\n\n*በዚህ እርግጠኛ ነኝ፣ ነገር ግን የሆነ ነገር አጠራጣሪ ከሆነ እባክዎ ከቡድን'
            ' አባል ጋር ያረጋግጡ።*'
        ),
        'om': (
            '\n\n*Ani kana irratti amanadhaa, garuu yoo wanni tokko dogoggoraa ta’e'
            ' maaloo miseensa garee wajjin mirkaneessaa.*'
        ),
        'ti': (
            '\n\n*በዚ እርግጸኛ እየ፣ ግን ሓንቲ ነገር ጥርጣሬ እንተላዩ በጃኹም ምስ ኣባል ቡድን'
            ' ኣረጋግጹ።*'
        ),
    },
    'low': {
        'en': (
            '\n\n*I’m not entirely certain about this information. Would you like'
            ' me to create a support ticket for a team member to verify and assist'
            ' further?*'
        ),
        'am': (
            '\n\n*ስለዚህ መረጃ ሙሉ በሙሉ እርግጠኛ አይደለሁም። የቡድን አባል እንዲያረጋግጥ እና'
            ' እንዲረዳ የድጋፍ ትኬት እንድፈጥር ይፈልጋሉ?*'
        ),
        'om': (
            '\n\n*Odeeffannoo kana irratti guutummaatti hin amanu. Miseeyniin garee'
            ' mirkaneessee fi gargaaruuf gaafii deeggarsa uumuun akka ani godhu'
            ' barbaaddu?*'
        ),
        'ti': (
            '\n\n*ብዛዕባ እዚ ሓበሬታ እዚ ምሉእ ብምሉእ ርግጸኛ ኣይኮንኩን። ኣባል ቡድን'
            ' ከረጋግጽን ከሕግዝን ትኬት ደገፍ ክፈጥር ትደሊ ዲኽ?*'
        ),
    },
}


def get_uncertainty_suffix(language: str, confidence: float, handoff: bool = False) -> str:
    """Return an uncertainty disclaimer suffix for the given confidence level."""
    if handoff or confidence >= 0.85:
        return ''
    if confidence >= 0.60:
        return UNCERTAINTY_PHRASES['moderate'].get(language, '')
    return UNCERTAINTY_PHRASES['low'].get(language, '')
