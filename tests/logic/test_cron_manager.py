# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Leon McClatchey, Linktech Engineering LLC

"""
 Package: TaskScheduler
 Author: Leon McClatchey
 Company: Linktech Engineering LLC
 Created: 2026-12-02
 Modified: 2026-12-02
 File: tests/logic/test_cron_manager.py
 Version: 1.0.0
 Description: Description of this module
"""

def test_no_crontab_returns_empty_lists(
    cron_manager,
    mock_session,
    no_crontab_result,
):

    mock_session.run.return_value = (
        no_crontab_result
    )

    cron, env = (
        cron_manager.load_user_cron(
            user="doug",
            session=mock_session,
        )
    )

    assert cron == []
    assert env == []