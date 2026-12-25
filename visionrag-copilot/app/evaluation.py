from typing import Callable


def cosine_proxy(reference: str, candidate: str) -> float:
    left = set(reference.lower().split())
    right = set(candidate.lower().split())
    if not left or not right:
        return 0.0
    return len(left & right) / len(left | right)


def evaluate_answer(question: str, reference: str, answer: str) -> dict:
    overlap = cosine_proxy(reference, answer)
    has_citation = any(".pdf" in answer.lower() or ".png" in answer.lower()
                       or ".jpg" in answer.lower() or ".txt" in answer.lower()
                       or ".md" in answer.lower() for _ in [0])
    return {
        "question": question,
        "token_overlap": round(overlap, 4),
        "citation_present": has_citation,
    }
