from pathlib import Path

from setuptools import find_packages, setup

long_description = (Path(__file__).parent / "README.md").read_text(encoding="utf-8")

setup(
    name="finops-monitor",
    version="0.1.0",
    description="Know what you're spending on LLMs. In 3 lines of code.",
    long_description=long_description,
    long_description_content_type="text/markdown",
    author="LLM-Guard",
    url="https://github.com/limaaa11/sas",
    license="MIT",
    packages=find_packages(exclude=["tests", "tests.*"]),
    package_data={"finops": ["py.typed"]},
    python_requires=">=3.9",
    install_requires=[],  # stdlib only — provider SDKs are optional extras
    extras_require={
        "openai": ["openai>=1.0.0"],
        "anthropic": ["anthropic>=0.30.0"],
        "google": ["google-generativeai>=0.7.0"],
        "dev": ["pytest>=8.0.0", "pytest-cov>=5.0.0", "mypy>=1.10.0"],
    },
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Typing :: Typed",
    ],
)
