"""Tests that read a manual are pinned to the edition the tooling was built on:
Toyota Corolla HEV HB-TS, publication PZ49X-12T06-EN. Set MANUAL_PDF to its path; without it
those tests are skipped (the PDF is never committed)."""

import os
from pathlib import Path

import pymupdf
import pytest


@pytest.fixture(scope="session")
def manual():
    path = os.environ.get("MANUAL_PDF")
    if not path or not Path(path).exists():
        pytest.skip("set MANUAL_PDF to the PZ49X-12T06-EN manual to run the pinned page tests")
    return pymupdf.open(path)


@pytest.fixture(scope="session")
def multimedia():
    """The Corolla multimedia manual, publication PZ49X-9AQ49-EN (tests of kb/single.py)."""
    path = os.environ.get("MULTIMEDIA_PDF")
    if not path or not Path(path).exists():
        pytest.skip("set MULTIMEDIA_PDF to the PZ49X-9AQ49-EN manual to run the pinned page tests")
    return pymupdf.open(path)
