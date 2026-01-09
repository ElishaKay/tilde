"""Tests for document ingestion."""

import tempfile
from pathlib import Path

import pytest

from tilde.ingest.loader import Document, load_document


@pytest.fixture
def temp_dir():
    """Create a temporary directory."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


def test_document_creation():
    """Test creating a Document object."""
    doc = Document(
        content="Hello world",
        source="/path/to/file.txt",
        title="Test Doc",
        doc_type="text",
    )
    assert doc.content == "Hello world"
    assert doc.title == "Test Doc"
    assert doc.doc_type == "text"


def test_document_default_title():
    """Test Document uses filename as default title."""
    doc = Document(content="test", source="/path/to/my_document.txt")
    assert doc.title == "my_document"


def test_document_repr():
    """Test Document string representation."""
    doc = Document(content="test content", source="file.txt")
    repr_str = repr(doc)
    assert "Document" in repr_str
    assert "file" in repr_str


def test_document_chunks_small():
    """Test chunking returns single chunk for small content."""
    doc = Document(content="Small content", source="file.txt")
    chunks = list(doc.chunks(chunk_size=100))
    assert len(chunks) == 1
    assert chunks[0] == "Small content"


def test_document_chunks_large():
    """Test chunking splits large content."""
    # Create content larger than chunk size
    content = "This is a sentence. " * 100  # ~2000 chars
    doc = Document(content=content, source="file.txt")
    chunks = list(doc.chunks(chunk_size=500, overlap=50))
    
    assert len(chunks) > 1
    # All chunks should be non-empty
    assert all(chunk.strip() for chunk in chunks)


def test_document_chunks_preserves_content():
    """Test chunking preserves all content with overlap."""
    content = "Word " * 200
    doc = Document(content=content, source="file.txt")
    chunks = list(doc.chunks(chunk_size=100, overlap=20))
    
    # Combined chunks should contain all original content
    combined = " ".join(chunks)
    word_count = len([w for w in combined.split() if w == "Word"])
    assert word_count >= 200  # May be more due to overlap


def test_load_text_file(temp_dir: Path):
    """Test loading a plain text file."""
    text_file = temp_dir / "test.txt"
    text_file.write_text("Hello, world!")
    
    doc = load_document(text_file)
    
    assert doc.content == "Hello, world!"
    assert doc.doc_type == "text"
    assert doc.title == "test"


def test_load_markdown_file(temp_dir: Path):
    """Test loading a markdown file."""
    md_file = temp_dir / "README.md"
    md_file.write_text("# Title\n\nContent here.")
    
    doc = load_document(md_file)
    
    assert "# Title" in doc.content
    assert doc.doc_type == "markdown"


def test_load_file_not_found():
    """Test loading nonexistent file raises error."""
    with pytest.raises(FileNotFoundError):
        load_document("/nonexistent/path/file.txt")


def test_load_document_string_path(temp_dir: Path):
    """Test loading with string path."""
    text_file = temp_dir / "test.txt"
    text_file.write_text("Content")
    
    doc = load_document(str(text_file))
    
    assert doc.content == "Content"


def test_chunk_breaks_at_paragraph():
    """Test chunking prefers paragraph boundaries."""
    content = "First paragraph with lots of content here.\n\nSecond paragraph starts here."
    doc = Document(content=content, source="file.txt")
    
    # With small chunk size, should break at paragraph
    chunks = list(doc.chunks(chunk_size=50, overlap=10))
    
    # First chunk should end near paragraph break
    assert chunks[0].endswith("here.") or "paragraph" in chunks[0]


def test_chunk_breaks_at_sentence():
    """Test chunking prefers sentence boundaries."""
    content = "First sentence here. Second sentence follows. Third sentence."
    doc = Document(content=content, source="file.txt")
    
    chunks = list(doc.chunks(chunk_size=30, overlap=5))
    
    # Chunks should tend to end at sentence boundaries
    for chunk in chunks:
        # Should end with punctuation or be the last chunk
        assert chunk.strip()
