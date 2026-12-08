# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Leon McClatchey, Linktech Engineering LLC

"""
 Package: TaskScheduler
 Author: Leon McClatchey
 Company: Linktech Engineering LLC
 Created: 2026-12-08
 Modified: 2026-12-08
 File: TaskScheduler/models/base_schedule_view.py
 Version: 1.0.0
 Description: Description of this module
"""

from dataclasses import dataclass


@dataclass
class ExecutionScope:
    scope: str
    user: str
    host: str
    needs_sudo: bool
