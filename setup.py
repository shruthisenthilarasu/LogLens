"""Setup script for loglens."""

from setuptools import setup, find_packages

setup(
    name="loglens",
    version="0.1.0",
    description="A human-readable log analysis tool",
    long_description=open("README.md").read(),
    long_description_content_type="text/markdown",
    author="LogLens Contributors",
    python_requires=">=3.10",
    packages=find_packages(),
    entry_points={
        "console_scripts": [
            "loglens=loglens.cli:main",
        ],
    },
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
    ],
)

