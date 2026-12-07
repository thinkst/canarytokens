import struct
import tempfile
from pathlib import Path

from canarytokens.sign_file import authenticode_sign_binary


def is_valid_pe_binary(filebody: bytes, filename: str) -> bool:
    """Return whether *filebody* is a PE image matching its requested type."""
    suffix = Path(filename).suffix.lower()
    if suffix not in {".exe", ".dll"} or len(filebody) < 64:
        return False
    if filebody[:2] != b"MZ":
        return False

    pe_offset = struct.unpack_from("<I", filebody, 60)[0]
    if filebody[pe_offset : pe_offset + 4] != b"PE\0\0":  # noqa: E203
        return False

    coff_characteristics_offset = pe_offset + 4 + 18
    if coff_characteristics_offset + 2 > len(filebody):
        return False

    characteristics = struct.unpack_from("<H", filebody, coff_characteristics_offset)[0]
    is_dll = bool(characteristics & 0x2000)  # IMAGE_FILE_DLL
    return is_dll if suffix == ".dll" else not is_dll


def make_canary_authenticode_binary(
    nxdomain_token_url: str, filebody: bytes
) -> bytes:  # pragma: no cover
    """Takes in a nxdomain url (eg: http://{token}.nxdomain.tools) and bytes string (some binary to sign)
    and returns bytes (the signed binary).

    Args:
        nxdomain_token_url (str): The NXDOMAIN that will be looked up when binary is run/loaded triggering the token.
        filebody (bytes): Raw bytes of the binary to sign.

    Raises:
        Exception: Raises an exception if signing fails.

    Returns:
        bytes: Signed binary as bytes.
    """
    # Keep both untrusted input and generated output in one managed directory so
    # every error path removes them.
    with tempfile.TemporaryDirectory() as tempdir:
        inputfile = Path(tempdir) / "uploaded-binary"
        outputfile = Path(tempdir) / "signed-binary"
        inputfile.write_bytes(filebody)

        authenticode_sign_binary(
            nxdomain_token_url=nxdomain_token_url,
            inputfile=inputfile,
            outputfile=outputfile,
        )
        contents = outputfile.read_bytes()

        if not contents:
            raise ValueError("Could not sign this file.")
        return contents
