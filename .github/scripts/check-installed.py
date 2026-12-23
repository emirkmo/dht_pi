"""Check the wheel's version, typing marker, native extension and public API."""

from importlib.machinery import ExtensionFileLoader
from importlib.metadata import version
from pathlib import Path
import sys
from unittest.mock import patch

import dht_pi
from dht_pi import DHT22, Sensor, Raspberry_Pi_Driver as native
from dht_pi.drivers.scripted import ScriptedDriver


assert version("dht-pi") == sys.argv[1]
package = Path(dht_pi.__file__).parent
assert package.is_relative_to(Path(sys.prefix))
assert (package / "py.typed").is_file()
assert isinstance(native.__loader__, ExtensionFileLoader)
with patch.object(native, "read", return_value=(0, 51.0, 22.0)) as acquire:
    assert Sensor(DHT22, pin=12).read_retry() == (51.0, 22.0)
    acquire.assert_called_once_with(22, 12)
driver = ScriptedDriver((0, None, 21.5))
assert Sensor(DHT22, pin=12, driver=driver).read_retry() == (None, 21.5)
print(f"Checked {version('dht-pi')} at {package}")
