import struct
from unittest.mock import AsyncMock
from pathlib import Path

import pytest

from canarytokens.authenticode import (
    is_valid_pe_binary,
    make_canary_authenticode_binary,
)
from canarytokens.sign_file import AuthenticodeSigningError
from canarytokens.settings import FrontendSettings
from frontend import app as frontend_app


def _pe_binary(*, is_dll: bool) -> bytes:
    binary = bytearray(128)
    binary[:2] = b"MZ"
    struct.pack_into("<I", binary, 0x3C, 64)
    binary[64:68] = b"PE\0\0"
    struct.pack_into("<H", binary, 64 + 4 + 18, 0x2000 if is_dll else 0)
    return bytes(binary)


@pytest.mark.parametrize(
    ("filename", "is_dll"),
    [("token.exe", False), ("token.dll", True)],
)
def test_is_valid_pe_binary_accepts_matching_pe_type(filename, is_dll):
    assert is_valid_pe_binary(_pe_binary(is_dll=is_dll), filename)


@pytest.mark.parametrize(
    ("filename", "contents"),
    [
        ("token.exe", b"not a PE"),
        ("token.txt", _pe_binary(is_dll=False)),
        ("token.exe", _pe_binary(is_dll=True)),
        ("token.dll", _pe_binary(is_dll=False)),
    ],
)
def test_is_valid_pe_binary_rejects_invalid_or_mismatched_files(filename, contents):
    assert not is_valid_pe_binary(contents, filename)


def test_failed_signing_removes_uploaded_binary(monkeypatch):
    temporary_directory = None

    def fail_signing(*, inputfile: Path, **_kwargs):
        nonlocal temporary_directory
        temporary_directory = inputfile.parent
        assert inputfile.exists()
        raise AuthenticodeSigningError("signing failed")

    monkeypatch.setattr(
        "canarytokens.authenticode.authenticode_sign_binary", fail_signing
    )

    with pytest.raises(AuthenticodeSigningError):
        make_canary_authenticode_binary("http://token.invalid", b"input")

    assert temporary_directory is not None
    assert not temporary_directory.exists()


def test_successful_signing_removes_temporary_files(monkeypatch):
    temporary_directory = None

    def write_signed_binary(*, inputfile: Path, outputfile: Path, **_kwargs):
        nonlocal temporary_directory
        temporary_directory = inputfile.parent
        outputfile.write_bytes(b"signed")

    monkeypatch.setattr(
        "canarytokens.authenticode.authenticode_sign_binary", write_signed_binary
    )

    assert (
        make_canary_authenticode_binary("http://token.invalid", b"input") == b"signed"
    )
    assert temporary_directory is not None
    assert not temporary_directory.exists()


@pytest.mark.asyncio
async def test_signed_exe_turnstile_requires_a_valid_response(
    monkeypatch, frontend_settings: FrontendSettings
):
    monkeypatch.setattr(
        frontend_app,
        "frontend_settings",
        frontend_settings.model_copy(
            update={"CLOUDFLARE_TURNSTILE_SECRET": "turnstile-secret"}
        ),
    )
    validate_turnstile = AsyncMock(return_value=True)
    monkeypatch.setattr(frontend_app.queries, "validate_turnstile", validate_turnstile)

    assert not await frontend_app._validate_signed_exe_turnstile(None)
    assert await frontend_app._validate_signed_exe_turnstile("valid-response")
    validate_turnstile.assert_awaited_once_with(
        cf_turnstile_secret="turnstile-secret",
        cf_turnstile_response="valid-response",
    )


@pytest.mark.asyncio
async def test_signed_exe_turnstile_rejects_invalid_response(
    monkeypatch, frontend_settings: FrontendSettings
):
    monkeypatch.setattr(
        frontend_app,
        "frontend_settings",
        frontend_settings.model_copy(
            update={"CLOUDFLARE_TURNSTILE_SECRET": "turnstile-secret"}
        ),
    )
    monkeypatch.setattr(
        frontend_app.queries, "validate_turnstile", AsyncMock(return_value=False)
    )

    assert not await frontend_app._validate_signed_exe_turnstile("invalid-response")
