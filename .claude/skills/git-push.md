# Git Push Skill

**Name**: git-push  
**Description**: Automatically detect changes, generate commit message, and push to GitHub with review  
**Mode**: Semi-automatic with user confirmation

## Usage

```
/git-push
```

## What This Skill Does

1. **Detects changes** in your repository
2. **Shows summary** of modified/added/deleted files
3. **Auto-generates** meaningful commit message
4. **Asks for confirmation** before committing
5. **Commits and pushes** to GitHub (main branch)
6. **Shows summary** with GitHub link

---

## Instructions for Claude

When the user invokes `/git-push`, follow these steps:

### STEP 1: Check for Changes

Run: `git status --porcelain`

If no changes:
- Tell user "No changes to commit"
- Exit skill

If changes exist, continue to Step 2.

### STEP 2: Show Changes Summary

Display a summary:
```
═══════════════════════════════════════════════════════════════════
📝 CHANGES DETECTED
═══════════════════════════════════════════════════════════════════

Modified Files (M):
  • path/to/file1.py
  • path/to/file2.yaml

Added Files (A):
  • path/to/newfile.md

Deleted Files (D):
  • path/to/oldfile.txt

Total: X files changed
```

### STEP 3: Categorize Changes

Group files by type:
- **Code**: `*.py`, `*.js`, `*.ts`
- **Config**: `*.yaml`, `*.yml`, `*.json`, `*.toml`
- **Docs**: `*.md`, `*.txt`
- **Tests**: `test_*.py`, `*_test.py`, `tests/**`
- **Other**: Everything else

Identify the dominant type for commit message prefix.

### STEP 4: Auto-Generate Commit Message

Based on files changed, generate a commit message using this logic:

**Format**: `<type>(<scope>): <description>`

**Type Rules**:
- If mostly `*.py` in `agents/`: `feat(agents)` or `fix(agents)`
- If mostly `*.md`: `docs`
- If mostly `config/*.yaml`: `config`
- If mostly `test_*.py`: `test`
- If mixed: `chore`

**Description Rules**:
- Mention the main component changed
- Keep it under 60 characters
- Be specific but concise

**Examples**:
- `feat(scorer): add volume surge detection`
- `fix(greeks): correct theta calculation for near expiry`
- `docs: update comprehensive recommendation system guide`
- `config(scoring): adjust liquidity weight to 30%`
- `chore: update multiple components`

**Always append**:
```

Co-Authored-By: Claude Code <noreply@anthropic.com>
```

### STEP 5: Show Generated Message & Ask Confirmation

Display:
```
═══════════════════════════════════════════════════════════════════
📋 PROPOSED COMMIT
═══════════════════════════════════════════════════════════════════

Commit Message:
feat(scorer): add volume surge detection

Co-Authored-By: Claude Code <noreply@anthropic.com>

Files to commit: X files
Branch: main
Remote: origin

═══════════════════════════════════════════════════════════════════
```

Then ask: **"Proceed with commit and push? (yes/no/edit)"**

Options:
- **yes**: Continue to Step 6
- **no**: Cancel and exit
- **edit**: Ask user for custom message, then continue

### STEP 6: Safety Checks

Before committing, check:

1. **Sensitive files** - Check if any of these are staged:
   - `config/.env` (should be ignored)
   - Files containing "password", "token", "secret" in name
   
   If found: **WARN user** and ask confirmation

2. **Large files** - Check if any file > 50MB:
   ```bash
   git diff --cached --name-only | xargs ls -lh | awk '$5 ~ /M$/ {print $9, $5}'
   ```
   
   If found: **WARN user** about large files

3. **Branch check** - Confirm on main branch:
   ```bash
   git branch --show-current
   ```
   
   If not on main: **WARN user** about branch name

If any warnings, show them and ask: **"Continue anyway? (yes/no)"**

### STEP 7: Stage All Changes

Run:
```bash
git add -A
```

Verify staging:
```bash
git diff --cached --stat
```

### STEP 8: Create Commit

Run:
```bash
git commit -m "$(cat <<'EOF'
<generated-commit-message-here>
EOF
)"
```

Verify commit was created:
```bash
git log -1 --oneline
```

Show: "✅ Commit created: <commit-sha>"

### STEP 9: Push to GitHub

Run:
```bash
git push origin main
```

Handle errors:
- If authentication fails: Tell user to check credentials
- If rejected (non-fast-forward): Tell user to pull first
- If network error: Tell user to check connection

### STEP 10: Show Success Summary

Display:
```
═══════════════════════════════════════════════════════════════════
✅ SUCCESSFULLY PUSHED TO GITHUB
═══════════════════════════════════════════════════════════════════

Commit: abc1234 "feat(scorer): add volume surge detection"
Files: X files changed, +Y insertions, -Z deletions
Branch: main → origin/main

View on GitHub:
https://github.com/biyaniniraj/Repo_OA/commit/<commit-sha>

═══════════════════════════════════════════════════════════════════
```

---

## Error Handling

### No Changes
```
ℹ️ No changes to commit. Working tree is clean.
```

### User Cancels
```
❌ Commit cancelled by user.
```

### Git Error
```
❌ Git error: <error-message>

Troubleshooting:
• Check if you're in a git repository
• Verify remote is configured: git remote -v
• Check authentication: git config user.name
```

### Push Failed
```
❌ Push failed: <error-message>

Possible fixes:
• Pull latest changes: git pull origin main
• Check GitHub credentials/token
• Verify remote URL: git remote -v
```

---

## Safety Features

✅ **Review before commit** - User sees all changes  
✅ **Sensitive file detection** - Warns about .env, tokens  
✅ **Large file warning** - Flags files > 50MB  
✅ **Confirmation required** - User must approve  
✅ **Clear error messages** - Helpful troubleshooting  

---

## Examples

### Example 1: Simple code change
```
User: /git-push

Claude:
📝 CHANGES DETECTED
Modified Files:
  • agents/strike_scorer.py

📋 PROPOSED COMMIT
feat(scorer): improve liquidity scoring algorithm

Proceed? yes

✅ Committed and pushed!
View: https://github.com/biyaniniraj/Repo_OA/commit/abc1234
```

### Example 2: Multiple files
```
User: /git-push

Claude:
📝 CHANGES DETECTED
Modified Files:
  • config/scoring_weights.yaml
  • agents/strike_scorer.py
  • README.md

📋 PROPOSED COMMIT
chore: update scoring configuration and documentation

Proceed? yes

✅ Committed and pushed!
```

### Example 3: User edits message
```
User: /git-push

Claude:
📋 PROPOSED COMMIT
feat(greeks): add gamma calculation

Proceed? edit

User: fix(greeks): correct gamma calculation formula

Claude:
✅ Using custom message. Pushing...
```

---

## Notes

- This skill commits ALL changes (like `git add -A`)
- If you want to commit specific files, use git commands directly
- Push always goes to `origin main` branch
- Authentication uses existing git credentials
