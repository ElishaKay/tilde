"""Document ingestion package for tilde."""

from tilde.ingest.extractor import extract_profile_updates
from tilde.ingest.loader import load_document

__all__ = ["load_document", "extract_profile_updates"]
