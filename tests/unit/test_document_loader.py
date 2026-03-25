"""Tests unitaires pour le chargeur de documents."""

import hashlib

from app.loaders.document_loader import SUPPORTED_EXTENSIONS, get_file_hash, load_document


def test_supported_extensions():
    assert ".pdf" in SUPPORTED_EXTENSIONS
    assert ".docx" in SUPPORTED_EXTENSIONS
    assert ".xlsx" in SUPPORTED_EXTENSIONS
    assert ".txt" in SUPPORTED_EXTENSIONS


def test_get_file_hash(tmp_path):
    f = tmp_path / "test.txt"
    f.write_text("contenu de test")
    result = get_file_hash(f)
    expected = hashlib.sha256(b"contenu de test").hexdigest()
    assert result == expected


def test_get_file_hash_different_files(tmp_path):
    f1 = tmp_path / "a.txt"
    f2 = tmp_path / "b.txt"
    f1.write_text("contenu A")
    f2.write_text("contenu B")
    assert get_file_hash(f1) != get_file_hash(f2)


def test_load_unsupported_format(tmp_path):
    f = tmp_path / "test.xyz"
    f.write_text("data")
    result = load_document(f)
    assert result == []


def test_load_txt_document(tmp_path):
    content = "Ceci est un document de test.\n\nIl contient plusieurs paragraphes.\n\nTroisième paragraphe ici."
    f = tmp_path / "test.txt"
    f.write_text(content)
    chunks = load_document(f)
    assert len(chunks) >= 1
    assert all("content" in c for c in chunks)
    assert all("metadata" in c for c in chunks)
    assert all(c["content"] for c in chunks)


def test_load_txt_metadata(tmp_path):
    f = tmp_path / "rapport.txt"
    f.write_text("Contenu du rapport annuel.")
    chunks = load_document(f)
    assert chunks[0]["metadata"]["source"] == "rapport.txt"
    assert chunks[0]["metadata"]["file_type"] == "txt"


def test_load_empty_file(tmp_path):
    f = tmp_path / "empty.txt"
    f.write_text("")
    result = load_document(f)
    assert result == []


def test_chunk_index_is_sequential(tmp_path):
    long_text = "Paragraphe de test. " * 200
    f = tmp_path / "long.txt"
    f.write_text(long_text)
    chunks = load_document(f)
    if len(chunks) > 1:
        indices = [c["chunk_index"] for c in chunks]
        assert indices == list(range(len(chunks)))
