# GitHub Issue & PR Automated Summarizer Agent

[![Python](https://img.shields.io/Agent-GitHub_Automation-black.svg)](https://github.com/ADM1SH/github-issue-pr-summarizer-agent)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![GitHub Issues](https://img.shields.io/github/issues/ADM1SH/github-issue-pr-summarizer-agent)](https://github.com/ADM1SH/github-issue-pr-summarizer-agent/issues)


Fetches new issues/PRs in a repo, generates a summary, and suggests a label.

## How it works
- `github_client.py` wraps the GitHub REST API (issues + PRs both come from
  the `/issues` endpoint; PRs are the ones with a `pull_request` key).
- `summarizer.py` summarizes each item and suggests a label. It tries Groq,
  then Gemini (both via plain `requests` : no SDK), then falls back to a
  keyword + truncation heuristic so it runs with zero API keys.
- `main.py` is the CLI: fetches everything updated since the last run
  (tracked in `.last_run.json`), prints a summary + suggested label for each.
  **Dry-run by default** : pass `--post` to actually comment and label on
  GitHub (requires a `GITHUB_TOKEN` with write access). Posting is opt-in
  because it's a visible, hard-to-reverse action on someone else's repo.

## Run it
```bash
pip install -r requirements.txt
python test_summarizer.py                         # smoke test, no keys needed
python test_providers.py                          # provider requests, no network
python test_claude_triage.py                      # Claude requests, no network
python main.py anthropics/claude-code --since-hours 24
# python main.py your-org/your-repo --post         # actually posts (needs GITHUB_TOKEN)
```

Set `GITHUB_TOKEN` for higher rate limits / write access, and `GROQ_API_KEY`
or `GEMINI_API_KEY` for LLM-written summaries instead of the keyword fallback.

## Claude triage (optional)
Set `USE_CLAUDE=1` to let Claude write the summary and select the label. The
label comes from the same list that the keyword rules use. If the variable is
not set, the tool does not call Claude.

```bash
ant auth login   # or set ANTHROPIC_API_KEY, ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart
USE_CLAUDE=1 python main.py owner/repo --since-hours 24
```

- **Disable:** Remove `USE_CLAUDE`.
- **Data:** The tool sends the title and the first 20,000 characters of the body
  to the Claude API. Do not enable it for a private repository if that text must
  not leave GitHub. Claude Opus 5.6 requires 30-day data retention.
- **Cost:** An estimate is US$0.01 for a typical item, and US$0.07 for the
  longest item. The estimate uses prices from 27/12/2026 (US$4 for 1M input
  tokens, US$20 for 1M output tokens).
- **Refusals:** If Claude refuses an item, the API can try a second Claude model.
  That model has its own price.
- **Failures:** If the API is busy or gives no usable result, the tool shows a
  warning and uses the keyword rules for that item. If the credential or the
  request is not valid, the run stops.
- **Review:** Issue text is public input and can contain instructions to the
  model. Read the dry-run output before you use `--post`.

`python eval_claude_triage.py` runs the draft evaluation with mocked responses.
It makes no API call.

skipped: a webhook server : polling via `--since-hours` (or a cron entry)
covers "automatically fetches new issues" without standing up an HTTP
endpoint; swap in a Flask/FastAPI webhook receiver if you need push-based,
real-time triggering instead of polling.

## Support
Submit issues, questions, or bug reports to the GitHub issue tracker:
https://github.com/ADM1SH/github-issue-pr-summarizer-agent/issues


## Roadmap
* [x] Core architecture and baseline implementation.
* [x] Functional verification and test coverage.
* [ ] Add automated label suggestion and assignment
* [ ] Implement Slack and Discord webhook alert dispatches


## Contributing
Contributions are welcome.
1. Fork the repository.
2. Create a feature branch: `git checkout -b feature/improvement`.
3. Commit your changes: `git commit -m "feat: enhance functionality"`.
4. Push to the branch: `git push origin feature/improvement`.
5. Open a Pull Request.


## Authors and Acknowledgment
* **Adam Anwar** (ADM1SH) - Lead architect and developer.
* Developed by Adam Anwar. Powered by Groq and Gemini APIs.


## License
Licensed under the MIT License. See `LICENSE` for details.


## Project Status
Production-ready CLI triage agent.
