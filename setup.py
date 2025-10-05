"""
Setup script for SnapNote - A powerful screenshot and annotation tool for Windows.
"""

from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

with open("requirements.txt", "r", encoding="utf-8") as fh:
    requirements = [line.strip() for line in fh if line.strip() and not line.startswith("#")]

setup(
    name="snapnote",
    version="1.0.0",
    author="Your Name",
    author_email="your.email@example.com",
    description="A powerful screenshot and annotation tool for Windows",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/yourusername/snapnote",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: End Users/Desktop",
        "License :: OSI Approved :: MIT License",
        "Operating System :: Microsoft :: Windows",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Multimedia :: Graphics :: Capture :: Screen Capture",
        "Topic :: Multimedia :: Graphics :: Graphics Conversion",
        "Topic :: Multimedia :: Graphics :: Editors",
    ],
    python_requires=">=3.9",
    install_requires=requirements,
    entry_points={
        "console_scripts": [
            "snapnote=snapnote.__main__:main",
        ],
    },
    keywords="screenshot, annotation, image-editing, windows, pyqt5, screen-capture",
    project_urls={
        "Bug Reports": "https://github.com/yourusername/snapnote/issues",
        "Source": "https://github.com/yourusername/snapnote",
        "Documentation": "https://github.com/yourusername/snapnote#readme",
    },
)
