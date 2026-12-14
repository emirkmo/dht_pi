from setuptools import Extension, setup
from setuptools_scm.version import guess_next_dev_version


# Compile the C extensions for the Raspberry Pi 2+ (works on Pi 2, 3, 4, etc.)
ext_modules = [
    Extension(
        "dht_pi.Raspberry_Pi_Driver",
        sources=[
            "source/_Raspberry_Pi_2_Driver.c",
            "source/common_dht_read.c",
            "source/Raspberry_Pi_2/pi_2_dht_read.c",
            "source/Raspberry_Pi_2/pi_2_mmio.c",
        ],
        libraries=["rt"],
        extra_compile_args=["-std=gnu99"],
    ),
]


def version_scheme(version):
    if str(version.tag) in ("0.0", version.config.fallback_version):
        # Older setuptools-scm uses 0.0 when Git has no matching tag.
        return version.config.fallback_version
    return guess_next_dev_version(version)


setup(ext_modules=ext_modules, use_scm_version={"version_scheme": version_scheme})

