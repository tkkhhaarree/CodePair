# The sandbox image: where untrusted code (PR branches, agent patches) runs.
# Built once, with network:   docker build -t codepair-sandbox app/sandbox
# Every run then gets NO network (see container.py), so all tools must be in the image.
FROM python:3.12-slim

# git: context-loader needs /usr/bin/git, and its tests create small Git repos.
RUN apt-get update \
    && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/*

# Some tests run child processes with a minimal PATH (/usr/bin:/bin); the official image keeps
# Python in /usr/local/bin, so link it where they look.
RUN ln -s /usr/local/bin/python3 /usr/bin/python3

# Test runner, pinned to the version the demo repo uses.
RUN pip install --no-cache-dir pytest==9.1.1

# Run as a normal user, not root: code that escapes its folder still can't change the image.
RUN useradd --create-home --uid 1000 sandbox
USER sandbox

# Git refuses to commit without a name/email; tests that make repos need one.
RUN git config --global user.name sandbox && git config --global user.email sandbox@localhost

WORKDIR /work
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/work
