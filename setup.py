from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setup(
    name="algorithmic-architecture-visualizer",
    version="0.1.0",
    author="Project Author",
    author_email="author@example.com",
    description="A framework to generate interactive, explorable visualizations of code execution and system architecture.",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/username/algorithmic-architecture-visualizer",
    packages=find_packages(),
    classifiers=[
        "Programming Language :: Python :: 3",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
    ],
    python_requires=">=3.7",
    install_requires=[
        "flask",
        "cytoscape",
        "psutil",
        "networkx",
        "click",
    ],
)
