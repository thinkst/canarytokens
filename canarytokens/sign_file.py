import shutil
import subprocess
import tempfile
from pathlib import Path


class AuthenticodeSigningError(Exception):
    """The external certificate or Authenticode signing step failed."""


def _run_signing_command(command: list[str]) -> None:
    try:
        subprocess.run(
            command,
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=60,
        )
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as error:
        raise AuthenticodeSigningError("Authenticode signing failed") from error


def authenticode_sign_binary(
    nxdomain_token_url: str, inputfile: Path, outputfile: Path
):  # pragma: no cover
    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir_path = Path(tmpdir)
        config_path = tmpdir_path / "root-ca.conf"
        shutil.copyfile("root-ca.conf", config_path)

        with config_path.open("r") as fp:
            filedata = fp.read()
            newdata = filedata.replace("_TOKEN_", nxdomain_token_url)
            newdata = newdata.replace("TMPDIR", tmpdir)

        with config_path.open("w") as fp:
            fp.write(newdata)

        (tmpdir_path / "ser").write_text("00\n")
        (tmpdir_path / "db").touch()
        (tmpdir_path / "db.attr").touch()

        _run_signing_command(
            [
                "openssl",
                "req",
                "-x509",
                "-new",
                "-keyout",
                str(tmpdir_path / "rootCA.key"),
                "-out",
                str(tmpdir_path / "rootCA.crt"),
                "-config",
                str(config_path),
                "-days",
                "365",
                "-nodes",
            ]
        )
        _run_signing_command(
            [
                "openssl",
                "req",
                "-new",
                "-keyout",
                str(tmpdir_path / "cert.key"),
                "-out",
                str(tmpdir_path / "cert.csr"),
                "-nodes",
                "-subj",
                "/C=US/ST=Washington/L=Redmond/O=Microsoft Corporation/CN=Microsoft Windows",
            ]
        )
        _run_signing_command(
            [
                "openssl",
                "ca",
                "-batch",
                "-config",
                str(config_path),
                "-cert",
                str(tmpdir_path / "rootCA.crt"),
                "-keyfile",
                str(tmpdir_path / "rootCA.key"),
                "-in",
                str(tmpdir_path / "cert.csr"),
                "-out",
                str(tmpdir_path / "cert.crt"),
            ]
        )
        _run_signing_command(
            [
                "osslsigncode",
                "sign",
                "-certs",
                str(tmpdir_path / "cert.crt"),
                "-key",
                str(tmpdir_path / "cert.key"),
                "-in",
                str(inputfile),
                "-out",
                str(outputfile),
            ]
        )
