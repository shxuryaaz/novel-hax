"""
Text processing utilities for document chunking, chapter detection, etc.
"""

import re
from typing import List, Tuple, Optional
from pathlib import Path


def detect_chapters(text: str, patterns: List[str]) -> List[Tuple[int, int, Optional[int]]]:
    """
    Detect chapter boundaries in text.
    
    Args:
        text: Full text of the novel
        patterns: List of regex patterns to match chapter headers
        
    Returns:
        List of tuples (start_pos, end_pos, chapter_number) for each chapter.
        Chapter numbers are extracted if possible, None otherwise.
    """
    chapters: List[Tuple[int, int, Optional[int]]] = []
    chapter_starts: List[Tuple[int, Optional[int]]] = []
    
    for pattern in patterns:
        matches = list(re.finditer(pattern, text, re.IGNORECASE | re.MULTILINE))
        for match in matches:
            start_pos = match.start()
            # Try to extract chapter number
            chapter_num = None
            if match.group():
                num_match = re.search(r'\d+', match.group())
                if num_match:
                    chapter_num = int(num_match.group())
            chapter_starts.append((start_pos, chapter_num))
    
    # Sort by position and deduplicate
    chapter_starts = sorted(set(chapter_starts), key=lambda x: x[0])
    
    # Create chapter segments
    for i, (start_pos, chapter_num) in enumerate(chapter_starts):
        end_pos = chapter_starts[i + 1][0] if i + 1 < len(chapter_starts) else len(text)
        chapters.append((start_pos, end_pos, chapter_num))
    
    # If no chapters found, return single chapter covering entire text
    if not chapters:
        chapters = [(0, len(text), None)]
    
    return chapters


def chunk_text(
    text: str,
    chunk_size: int,
    chunk_overlap: int,
    chapter_bounds: Optional[List[Tuple[int, int, Optional[int]]]] = None,
) -> List[Tuple[str, int, int, Optional[int]]]:
    """
    Split text into overlapping chunks.
    
    Args:
        text: Text to chunk
        chunk_size: Size of each chunk in characters
        chunk_overlap: Overlap between chunks in characters
        chapter_bounds: Optional list of (start, end, chapter_num) tuples
        
    Returns:
        List of tuples (chunk_text, start_pos, end_pos, chapter_num)
    """
    chunks: List[Tuple[str, int, int, Optional[int]]] = []
    
    if chapter_bounds:
        # Chunk within each chapter
        for start_pos, end_pos, chapter_num in chapter_bounds:
            chapter_text = text[start_pos:end_pos]
            chapter_chunks = _chunk_text_simple(chapter_text, chunk_size, chunk_overlap)
            for chunk_text_seg, chunk_start, chunk_end in chapter_chunks:
                global_start = start_pos + chunk_start
                global_end = start_pos + chunk_end
                chunks.append((chunk_text_seg, global_start, global_end, chapter_num))
    else:
        # Chunk entire text
        simple_chunks = _chunk_text_simple(text, chunk_size, chunk_overlap)
        for chunk_text_seg, chunk_start, chunk_end in simple_chunks:
            chunks.append((chunk_text_seg, chunk_start, chunk_end, None))
    
    return chunks


def _chunk_text_simple(text: str, chunk_size: int, chunk_overlap: int) -> List[Tuple[str, int, int]]:
    """Simple chunking without chapter awareness."""
    chunks: List[Tuple[str, int, int]] = []
    pos = 0
    
    while pos < len(text):
        end_pos = min(pos + chunk_size, len(text))
        
        # Try to break at sentence boundary
        if end_pos < len(text):
            # Look for sentence ending
            sentence_end = max(
                text.rfind('.', pos, end_pos),
                text.rfind('!', pos, end_pos),
                text.rfind('?', pos, end_pos),
            )
            if sentence_end > pos + chunk_size // 2:  # Only if we're at least halfway
                end_pos = sentence_end + 1
        
        chunk_text_seg = text[pos:end_pos].strip()
        if chunk_text_seg:
            chunks.append((chunk_text_seg, pos, end_pos))
        
        # Move position with overlap
        pos = max(pos + 1, end_pos - chunk_overlap)
    
    return chunks


def load_text_file(file_path: Path) -> str:
    """
    Load text from file.
    
    Args:
        file_path: Path to text file
        
    Returns:
        Text content
    """
    with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
        return f.read()


def count_words(text: str) -> int:
    """Count words in text."""
    return len(text.split())


def clean_text(text: str) -> str:
    """Clean text by normalizing whitespace."""
    # Replace multiple whitespace with single space
    text = re.sub(r'\s+', ' ', text)
    # Remove leading/trailing whitespace
    text = text.strip()
    return text

