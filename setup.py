"""Package layout for errata-guard.

The repository keeps code in ``src/core`` and ``src/query`` (each has its own
owner). Both are shipped as sub-packages of the ``errata_guard`` namespace
package. The JSON Schemas and the YAML data are shipped inside the wheel as
``errata_guard._schema`` and ``errata_guard._data`` so an installed server works
without a checkout.

``src/query`` is optional here so the package still builds on branches where
that directory does not exist yet.

The build also writes ``errata_guard/_data/index.json.gz``, the parsed data
files as compressed JSON, so the installed server starts without parsing YAML
(see ``src/core/index.py``; the loader checks each entry against its file).
"""

import importlib.util
from pathlib import Path

from setuptools import setup
from setuptools.command.build_py import build_py

ROOT = Path(__file__).parent

package_dir = {
    "errata_guard.core": "src/core",
    "errata_guard._schema": "schema",
    "errata_guard._data": "data",
}
if (ROOT / "src" / "query").is_dir():
    package_dir["errata_guard.query"] = "src/query"



class build_py_with_index(build_py):
    """build_py, then the data index next to the copied data files."""

    def run(self):
        super().run()
        spec = importlib.util.spec_from_file_location(
            "_errata_guard_index", ROOT / "src" / "core" / "index.py"
        )
        index = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(index)
        data_out = Path(self.build_lib) / "errata_guard" / "_data"
        index.build_index(data_out)


setup(
    cmdclass={"build_py": build_py_with_index},
    packages=sorted(package_dir),
    package_dir=package_dir,
    package_data={
        "errata_guard._schema": ["*.json", "*.yaml"],
        "errata_guard._data": ["LICENSE", "**/*.yaml"],
    },
    include_package_data=False,
)
