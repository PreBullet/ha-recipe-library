"""Find the Home Assistant test package that is installed.

Home Assistant 2026.11 and newer have an official package, ``pytest-homeassistant``.
It pins one exact Home Assistant version, so it can only test the newest one. The
older versions are still tested with the community package
``pytest-homeassistant-custom-component``. Both offer the same helpers; this file
is the only place that knows which one is in use.
"""

import importlib

from awesomeversion import AwesomeVersion
from homeassistant.const import __version__ as HA_VERSION

try:
    PLUGIN = importlib.import_module("pytest_homeassistant").__name__
except ModuleNotFoundError:
    PLUGIN = importlib.import_module("pytest_homeassistant_custom_component").__name__

_common = importlib.import_module(f"{PLUGIN}.common")
_diagnostics = importlib.import_module(f"{PLUGIN}.components.diagnostics")

MockConfigEntry = _common.MockConfigEntry
MockModule = _common.MockModule
MockPlatform = _common.MockPlatform
async_fire_time_changed = _common.async_fire_time_changed
get_test_config_dir = _common.get_test_config_dir
mock_config_flow = _common.mock_config_flow
mock_integration = _common.mock_integration
mock_platform = _common.mock_platform
get_diagnostics_for_config_entry = _diagnostics.get_diagnostics_for_config_entry

# Home Assistant 2026.12 wants None from the setup of a core integration, and the
# fake integrations of the tests count as one. Older versions insist on True.
SETUP_RESULT = None if AwesomeVersion(HA_VERSION) >= "2026.12.0.dev0" else True
