#!/bin/bash
# Script to stage, commit, and push index.html to a GitHub repository

set -e

# Usage: ./push_to_github.sh "commit message"

COMMIT_MSG=${1:-"Update index.html"}

# Stage the file
git add index.html

# Commit the file
git commit -m "$COMMIT_MSG"

# Push to the current branch
git push

echo "index.html has been pushed to GitHub."
