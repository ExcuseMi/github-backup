#!/usr/bin/env python3
"""
GitHub Repository Sync Script
Clones new repositories and updates existing ones from your GitHub account.
"""

import os
import subprocess
import sys
import argparse
from pathlib import Path

try:
    import requests
except ImportError:
    print("Error: 'requests' library is required. Install it with: pip install requests")
    sys.exit(1)


def run_command(cmd, cwd=None):
    """Run a shell command and return success status."""
    try:
        result = subprocess.run(
            cmd,
            cwd=cwd,
            capture_output=True,
            text=True,
            check=True
        )
        return True, result.stdout
    except subprocess.CalledProcessError as e:
        return False, e.stderr


def get_github_repos(username, token=None):
    """Fetch all repositories for a GitHub user."""
    repos = []
    page = 1
    headers = {}

    if token:
        headers['Authorization'] = f'token {token}'

    while True:
        url = f'https://api.github.com/users/{username}/repos'
        params = {'page': page, 'per_page': 100, 'type': 'all'}

        response = requests.get(url, headers=headers, params=params)

        if response.status_code != 200:
            print(f"Error fetching repositories: {response.status_code}")
            print(response.text)
            sys.exit(1)

        page_repos = response.json()
        if not page_repos:
            break

        repos.extend(page_repos)
        page += 1

    return repos


def sync_repository(repo_info, base_dir, use_ssh=False):
    """Clone or update a single repository."""
    repo_name = repo_info['name']
    repo_path = os.path.join(base_dir, repo_name)

    # Choose URL based on SSH or HTTPS
    clone_url = repo_info['ssh_url'] if use_ssh else repo_info['clone_url']

    if os.path.exists(repo_path):
        # Repository exists, pull updates
        print(f"📥 Updating {repo_name}...")
        success, output = run_command(['git', 'pull'], cwd=repo_path)
        if success:
            if 'Already up to date' in output:
                print(f"  ✓ Already up to date")
            else:
                print(f"  ✓ Updated successfully")
        else:
            print(f"  ✗ Failed to update: {output}")
        return success
    else:
        # Repository doesn't exist, clone it
        print(f"📦 Cloning {repo_name}...")
        success, output = run_command(['git', 'clone', clone_url, repo_path])
        if success:
            print(f"  ✓ Cloned successfully")
        else:
            print(f"  ✗ Failed to clone: {output}")
        return success


def main():
    parser = argparse.ArgumentParser(
        description='Sync all GitHub repositories for a user'
    )
    parser.add_argument(
        'username',
        help='GitHub username'
    )
    parser.add_argument(
        '-d', '--directory',
        default='./github_repos',
        help='Base directory for repositories (default: ./github_repos)'
    )
    parser.add_argument(
        '-t', '--token',
        help='GitHub personal access token (for private repos)'
    )
    parser.add_argument(
        '--ssh',
        action='store_true',
        help='Use SSH URLs instead of HTTPS'
    )
    parser.add_argument(
        '--exclude',
        nargs='+',
        default=[],
        help='Repository names to exclude'
    )

    args = parser.parse_args()

    # Create base directory if it doesn't exist
    base_dir = os.path.abspath(args.directory)
    Path(base_dir).mkdir(parents=True, exist_ok=True)

    print(f"🔍 Fetching repositories for user: {args.username}")
    print(f"📂 Base directory: {base_dir}")
    print()

    # Fetch repositories
    repos = get_github_repos(args.username, args.token)

    # Filter out excluded repos
    repos = [r for r in repos if r['name'] not in args.exclude]

    print(f"Found {len(repos)} repositories\n")

    # Sync each repository
    success_count = 0
    fail_count = 0

    for repo in repos:
        if sync_repository(repo, base_dir, args.ssh):
            success_count += 1
        else:
            fail_count += 1
        print()

    # Summary
    print("=" * 50)
    print(f"✓ Successful: {success_count}")
    print(f"✗ Failed: {fail_count}")
    print(f"Total: {len(repos)}")


if __name__ == '__main__':
    main()