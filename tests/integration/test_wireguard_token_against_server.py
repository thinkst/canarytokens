import os
import subprocess
from pathlib import Path

import pytest

from canarytokens.models import (
    Memo,
    WireguardTokenHistory,
    WireguardTokenRequest,
    WireguardTokenResponse,
)
from canarytokens.utils import strtobool

from tests.utils import create_token, get_token_history


@pytest.mark.skipif(
    not strtobool(os.getenv("CI", "False")), reason="Only test wireguard token on ci"
)
def test_wireguard_token(webhook_receiver):
    token_request = WireguardTokenRequest(
        webhook_url=webhook_receiver,
        memo=Memo("Test stuff break stuff test stuff sometimes build stuff"),
    )
    resp = create_token(token_request)
    token_info = WireguardTokenResponse(**resp)
    homedir = Path.home()
    wg_config = homedir / "wg0.conf"
    print(f"Home directory: {homedir}, wg_config: {wg_config}")

    with open(wg_config, "w") as fp:
        fp.write(token_info.wg_conf)

    # Print permissions
    print(f"Permissions for {wg_config}: {wg_config.stat().st_mode}")
    print(f"Owner for {wg_config}: {wg_config.stat().st_uid}")
    print(f"Group for {wg_config}: {wg_config.stat().st_gid}")
    # print current user
    print(f"Current user: {os.getuid()}")
    print(f"Current group: {os.getgid()}")
    print(f"Current username: {os.getenv('USER')}")
    # cat the wg-quick script
    print(subprocess.run(["cat", "/usr/bin/wg-quick"], capture_output=True))
    # Trigger the token
    sp1 = subprocess.run(["sudo", "wg-quick", "up", wg_config], capture_output=True)
    print(sp1)
    sp2 = subprocess.run(["sudo", "wg-quick", "down", wg_config], capture_output=True)
    print(sp2)
    Path(wg_config).unlink(missing_ok=False)
    # Check that the returned history has a single hit
    history_resp = get_token_history(token_info)
    token_history = WireguardTokenHistory(**history_resp)

    assert len(token_history.hits) == 1
