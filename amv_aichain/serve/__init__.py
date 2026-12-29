# Copyright (c) 2026 Uno Kim / AMEVA Foundation. All rights reserved.
# SPDX-License-Identifier: Apache-2.0 OR Commercial-License
"""
==============================================================================
amv-aichain Serve Module Exports (LangServe Alternative)
==============================================================================
"""

import sys
import types

from amv_aichain.serve.server import AgentServer, serve
from amv_aichain.serve.dashboard import DASHBOARD_HTML

__all__ = [
    "AgentServer",
    "serve",
    "DASHBOARD_HTML",
]


class _CallableModule(types.ModuleType):
    """`from amv_aichain import AgentServer, serve` finds this module under the name of the function."""

    def __call__(self, *args, **kwargs):
        return self.__dict__["serve"](*args, **kwargs)


sys.modules[__name__].__class__ = _CallableModule
