import re

def _estimate_tokens(text: str) -> int:
    return max(1, len(text) // 4)

def chunk_text(text: str, chunk_size: int = 400, overlap: int = 50) -> list[str]:
    paragraphs = [p.strip() for p in re.split(r"\n\n+", text) if p.strip()]
    if not paragraphs:
        return []

    chunks: list[str] = []
    current_parts: list[str] = []
    current_tokens = 0

    for para in paragraphs:
        para_tokens = _estimate_tokens(para)

        if para_tokens > chunk_size:
            if current_parts:
                chunks.append("\n\n".join(current_parts))
                current_parts = []
                current_tokens = 0
            sentences = re.split(r"(?<=[.!?])\s+", para)
            sub_parts: list[str] = []
            sub_tokens = 0
            for sent in sentences:
                t = _estimate_tokens(sent)
                if sub_tokens + t > chunk_size and sub_parts:
                    chunks.append(" ".join(sub_parts))
                    overlap_text = _get_overlap_text(sub_parts, overlap)
                    sub_parts = [overlap_text] if overlap_text else []
                    sub_tokens = _estimate_tokens(overlap_text) if overlap_text else 0
                sub_parts.append(sent)
                sub_tokens += t
            if sub_parts:
                chunks.append(" ".join(sub_parts))
            continue

        if current_tokens + para_tokens > chunk_size and current_parts:
            chunks.append("\n\n".join(current_parts))
            overlap_text = _get_overlap_text(current_parts, overlap)
            current_parts = [overlap_text] if overlap_text else []
            current_tokens = _estimate_tokens(overlap_text) if overlap_text else 0

        current_parts.append(para)
        current_tokens += para_tokens

    if current_parts:
        chunks.append("\n\n".join(current_parts))

    return [c for c in chunks if c.strip()]

def _get_overlap_text(parts: list[str], overlap_tokens: int) -> str:
    if not parts or overlap_tokens <= 0:
        return ""
    last = parts[-1]
    words = last.split()
    approx_words = overlap_tokens * 4 // 5
    return " ".join(words[-approx_words:]) if len(words) > approx_words else last
