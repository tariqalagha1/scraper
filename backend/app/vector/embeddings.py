"""Embedding generation using supported providers."""
from typing import List
import logging

from app.config import settings


logger = logging.getLogger(__name__)


class EmbeddingGenerator:
    """Generates text embeddings using explicitly supported providers."""

    SUPPORTED_PROVIDERS = {"openai"}
    
    def __init__(self, provider: str = "openai"):
        """Initialize the embedding generator.
        
        Args:
            provider: Embedding provider (openai or gemini)
        """
        provider = provider.lower().strip()
        if provider not in self.SUPPORTED_PROVIDERS:
            raise ValueError(
                f"Unsupported embedding provider: {provider}. "
                f"Supported providers: {', '.join(sorted(self.SUPPORTED_PROVIDERS))}"
            )
        self.provider = provider
        self._client = None

    def is_available(self) -> bool:
        if self.provider == "openai":
            return bool(settings.OPENAI_API_KEY.strip())
        return False
    
    async def generate(self, text: str) -> List[float]:
        """Generate embedding for text.
        
        Args:
            text: Text to embed
            
        Returns:
            Embedding vector as list of floats
        """
        if not self.is_available():
            raise ValueError(f"{self.provider} embedding provider is not configured.")
        return await self._generate_openai(text)
    
    async def generate_batch(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for multiple texts.
        
        Args:
            texts: List of texts to embed
            
        Returns:
            List of embedding vectors
        """
        embeddings = []
        for text in texts:
            embedding = await self.generate(text)
            embeddings.append(embedding)
        return embeddings
    
    async def _generate_openai(self, text: str) -> List[float]:
        """Generate embedding using OpenAI.
        
        Args:
            text: Text to embed
            
        Returns:
            Embedding vector
        """
        try:
            # Lazy import to avoid loading if not needed
            from openai import AsyncOpenAI
            
            if self._client is None:
                self._client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
            
            response = await self._client.embeddings.create(
                model="text-embedding-3-small",
                input=text,
            )
            
            return response.data[0].embedding
            
        except Exception as e:
            logger.error(f"OpenAI embedding error: {str(e)}")
            raise
