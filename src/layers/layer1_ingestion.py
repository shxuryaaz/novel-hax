"""
Layer 1: Ingestion
Load novel from .txt, split into chunks, store in Pathway.
"""

from pathlib import Path
from typing import List, Optional
import uuid

from src.models import DocumentChunk
from src.utils.config_loader import Config
from src.utils.text_processing import (
    load_text_file,
    detect_chapters,
    chunk_text,
    count_words,
)
from src.utils.llm_client import LLMClient


class IngestionLayer:
    """Layer 1: Ingestion with Pathway integration."""
    
    def __init__(self, config: Config, llm_client: Optional[LLMClient] = None):
        """
        Initialize ingestion layer.
        
        Args:
            config: System configuration
            llm_client: Optional LLM client for advanced processing
        """
        self.config = config
        self.llm_client = llm_client
        
        # Initialize Pathway stores
        self.document_store: List[DocumentChunk] = []
        self.vector_store: Optional[List[DocumentChunk]] = None  # Will be Pathway vector store
        
        # Initialize Pathway if enabled
        if config.pathway.enable_document_store or config.pathway.enable_vector_store:
            self._init_pathway()
    
    def _init_pathway(self):
        """Initialize Pathway stores."""
        try:
            import pathway as pw
            from sentence_transformers import SentenceTransformer
            
            # For now, we'll use in-memory structures
            # Pathway would be used for real-time data processing in production
            # Here we simulate with standard Python structures
            
            if self.config.pathway.enable_vector_store:
                # Initialize embedding model
                try:
                    self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
                except Exception as e:
                    print(f"Warning: Could not load embedding model: {e}")
                    self.embedding_model = None
            
            self.pathway_initialized = True
        except ImportError:
            print("Warning: Pathway not available, using in-memory structures")
            self.pathway_initialized = False
            self.embedding_model = None
    
    def ingest_novel(self, novel_path: Path) -> List[DocumentChunk]:
        """
        Ingest novel from file.
        
        Args:
            novel_path: Path to novel text file
            
        Returns:
            List of DocumentChunk objects
        """
        # Load text
        text = load_text_file(novel_path)
        total_words = count_words(text)
        
        # Detect chapters if enabled
        chapter_bounds = None
        if self.config.ingestion.detect_chapters:
            chapter_bounds = detect_chapters(text, self.config.ingestion.chapter_patterns)
        
        # Chunk text
        chunk_tuples = chunk_text(
            text=text,
            chunk_size=self.config.pathway.chunk_size,
            chunk_overlap=self.config.pathway.chunk_overlap,
            chapter_bounds=chapter_bounds,
        )
        
        # Create DocumentChunk objects
        chunks: List[DocumentChunk] = []
        for idx, (chunk_text_seg, start_pos, end_pos, chapter_num) in enumerate(chunk_tuples):
            chunk_id = str(uuid.uuid4())
            
            # Compute embeddings if vector store enabled
            embedding = None
            if self.config.pathway.enable_vector_store and self.embedding_model:
                try:
                    embedding = self.embedding_model.encode(chunk_text_seg).tolist()
                except Exception as e:
                    print(f"Warning: Could not generate embedding for chunk {idx}: {e}")
            
            chunk = DocumentChunk(
                id=chunk_id,
                text=chunk_text_seg,
                index=idx,
                chapter=chapter_num,
                offset=start_pos,
                metadata={
                    "end_offset": end_pos,
                    "word_count": count_words(chunk_text_seg),
                    "embedding_dim": len(embedding) if embedding else None,
                }
            )
            chunks.append(chunk)
            
            # Store embedding if available
            if embedding:
                chunk.metadata["embedding"] = embedding
        
        # Store chunks
        self.document_store = chunks
        
        # Build vector store if enabled
        if self.config.pathway.enable_vector_store:
            self._build_vector_store(chunks)
        
        if self.config.system.verbose:
            print(f"Ingested novel: {total_words} words, {len(chunks)} chunks, {len(set(c.chapter for c in chunks if c.chapter))} chapters")
        
        return chunks
    
    def _build_vector_store(self, chunks: List[DocumentChunk]):
        """Build vector store from chunks."""
        # In production, this would use Pathway's vector store
        # For now, we store embeddings in chunk metadata
        # Vector similarity search would be implemented here
        self.vector_store = chunks
    
    def get_chunk_by_id(self, chunk_id: str) -> Optional[DocumentChunk]:
        """Get chunk by ID."""
        for chunk in self.document_store:
            if chunk.id == chunk_id:
                return chunk
        return None
    
    def get_chunks_by_chapter(self, chapter: int) -> List[DocumentChunk]:
        """Get all chunks for a specific chapter."""
        return [chunk for chunk in self.document_store if chunk.chapter == chapter]
    
    def get_chunk_by_offset(self, offset: int) -> Optional[DocumentChunk]:
        """Get chunk containing a specific character offset."""
        for chunk in self.document_store:
            if chunk.offset <= offset < chunk.offset + len(chunk.text):
                return chunk
        return None
    
    def search_by_text(self, query: str, top_k: int = 10) -> List[tuple[DocumentChunk, float]]:
        """
        Search chunks by text similarity (using embeddings if available).
        
        Args:
            query: Search query
            top_k: Number of results to return
            
        Returns:
            List of (chunk, similarity_score) tuples
        """
        if not self.embedding_model or not self.vector_store:
            # Fallback to simple text search
            query_lower = query.lower()
            results = []
            for chunk in self.document_store:
                if query_lower in chunk.text.lower():
                    score = chunk.text.lower().count(query_lower) / max(len(chunk.text.split()), 1)
                    results.append((chunk, score))
            results.sort(key=lambda x: x[1], reverse=True)
            return results[:top_k]
        
        # Use embeddings for similarity search
        try:
            import numpy as np
            from sklearn.metrics.pairwise import cosine_similarity
            
            query_embedding = self.embedding_model.encode(query).reshape(1, -1)
            results = []
            
            for chunk in self.document_store:
                if "embedding" in chunk.metadata:
                    chunk_embedding = np.array(chunk.metadata["embedding"]).reshape(1, -1)
                    similarity = cosine_similarity(query_embedding, chunk_embedding)[0][0]
                    results.append((chunk, float(similarity)))
            
            results.sort(key=lambda x: x[1], reverse=True)
            return results[:top_k]
        except Exception as e:
            print(f"Error in vector search: {e}, falling back to text search")
            return self.search_by_text(query, top_k)

