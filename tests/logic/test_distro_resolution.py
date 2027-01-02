# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Leon McClatchey, Linktech Engineering LLC

"""
 Package: TaskScheduler
 Author: Leon McClatchey
 Company: Linktech Engineering LLC
 Created: 2026-12-12
 Modified: 2027-01-02
 File: tests/logic/test_distro_resolution.py
 Version: 1.0.0
 Description: Description of this module
"""

from PythonTools.system.env import resolve_distro


def test_resolve_distro_direct_match():
    distros = {
        "linux": {
            "opensuse-leap": {"supports_cron": True},
            "default": {"supports_cron": False},
        }
    }

    distro_key, distro = resolve_distro(
        family="linux",
        flavor_id="opensuse-leap",
        id_like="suse opensuse",
        distros=distros,
    )

    assert distro_key == "opensuse-leap"
    assert distro["supports_cron"] is True
    
def test_resolve_distro_id_like_match():
    distros = {
        "linux": {
            "opensuse": {"supports_cron": True},
            "default": {"supports_cron": False},
        }
    }

    distro_key, _distro = resolve_distro(
        family="linux",
        flavor_id="opensuse-tumbleweed",
        id_like="suse opensuse",
        distros=distros,
    )

    assert distro_key == "opensuse"

def test_resolve_distro_default_fallback():
    distros = {
        "linux": {
            "default": {"supports_cron": False},
        }
    }

    distro_key, _distro = resolve_distro(
        family="linux",
        flavor_id="mystery-linux",
        id_like="unknown",
        distros=distros,
    )

    assert distro_key == "default"
    
import pytest


def test_resolve_distro_unknown_raises():
    distros = {
        "linux": {}
    }

    with pytest.raises(RuntimeError, match="Unsupported distribution"):
        resolve_distro(
            family="linux",
            flavor_id="mystery-linux",
            id_like="unknown",
            distros=distros,
        )
        
def test_resolve_distro_missing_family():
    with pytest.raises(RuntimeError, match="OS family"):
        resolve_distro(
            family="linux",
            flavor_id="opensuse-leap",
            id_like="opensuse",
            distros={},
        )
        
def test_resolve_distro_invalid_mapping():
    distros = {
        "linux": {
            "opensuse-leap": "bad",
        }
    }

    with pytest.raises(RuntimeError, match="Invalid distro"):
        resolve_distro(
            family="linux",
            flavor_id="opensuse-leap",
            id_like="opensuse",
            distros=distros,
        )