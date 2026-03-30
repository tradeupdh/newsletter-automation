# Workflow: Newsletter Generation

## Objective
Given a topic from the user, research it thoroughly, generate polished newsletter content, create data-driven infographics, render a professional HTML email, and send it via Gmail.

## Required Inputs
- **Topic** (required): The subject to research and write about
- **Tone** (optional, default: "professional"): professional, casual, technical, or friendly
- **Sections** (optional, default: 3): Number of content sections
- **Recipients** (required for sending): Email addresses (comma-separated or CSV file)

## Pipeline

### Step 1: Research the Topic
```
python tools/research_topic.py --topic "<TOPIC>" --num_results 10
```
- **Output**: `.tmp/research_data.json`
- **Verify**: Open the JSON and check that:
  - `num_citations` is at least 3 (ideally 5+)
  - `summary` is substantive (not just a few sentences)
- **If thin**: Re-run with a more specific or broader query. Try adding context like "recent developments", "statistics", or "2026" to get better results.

### Step 2: Generate Newsletter Content
```
python tools/generate_newsletter_content.py --research_file .tmp/research_data.json --tone professional --sections 3
```
- **Output**: `.tmp/newsletter_content.json`
- **Verify**: Check that:
  - `sections` array has the requested number of entries
  - `infographic_data` has `data_points` with real numbers (not placeholders)
  - `sources` include URLs from the research citations
  - `subject_line` and `subject_line_alt` are compelling
- **If content quality is low**: Re-run with adjusted tone or manually edit the JSON before proceeding.

### Step 3: Create Infographic
```
python tools/create_infographic.py --content_file .tmp/newsletter_content.json
```
- **Output**: `.tmp/infographic_YYYYMMDD_HHMMSS.png`
- **Note the output path** — you'll need it for the next steps.
- **Verify**: The infographic numbers should match the data in `newsletter_content.json`. If the infographic looks off, you can edit `infographic_data` in the content JSON and re-run.

### Step 4: Render HTML Newsletter
```
python tools/render_newsletter_html.py --content_file .tmp/newsletter_content.json --infographic .tmp/infographic_XXXXXX.png --open_browser
```
- **Output**: `.tmp/newsletters/newsletter_YYYY-MM-DD_<topic-slug>.html`
- **The `--open_browser` flag** will open the newsletter in the default browser for preview.
- **Ask the user**: "The newsletter preview is open in your browser. Would you like to approve it, request changes, or skip sending?"

### Step 5: Send via Gmail
```
python tools/send_gmail.py --html_file .tmp/newsletters/<newsletter-file>.html --infographic .tmp/infographic_XXXXXX.png --to "recipient@example.com" --subject "<chosen subject line>"
```
- **For multiple recipients**: Use `--to "a@b.com,c@d.com"` or `--recipient_list .tmp/recipients.csv`
- **Subject line**: Present both `subject_line` and `subject_line_alt` from the content JSON and let the user choose.

## Edge Cases

### Perplexity API returns thin results
- Try a more specific query angle (e.g., "AI in healthcare diagnostics 2026" instead of just "AI in healthcare")
- Try adding "statistics" or "recent developments" to the query
- If still thin after 2 attempts, proceed with what's available but note limited sources

### Content generation returns invalid JSON
- Check the Claude API response for markdown code fences (the tool handles this automatically)
- If it persists, re-run — occasional API variability is normal

### Infographic generation fails
- Check that `infographic_data.data_points` has numeric `value` fields
- If the data doesn't suit any chart type, edit `infographic_data.type` to "stats" (most flexible)
- If infographic generation fails entirely, proceed without it — the newsletter works without an infographic

### Gmail OAuth not set up
- Follow the setup instructions in the docstring of `tools/send_gmail.py`
- The first run will open a browser for OAuth consent
- If running on a headless server, you'll need to set up OAuth on a local machine first, then copy `token.json`

### Gmail sending limits
- Regular Gmail: 500 recipients/day
- Google Workspace: 2,000 recipients/day
- For larger lists, batch over multiple days or consider a dedicated email service

## Quality Checklist
Before sending, verify:
- [ ] Newsletter has at least 3 sourced claims with working URLs
- [ ] Infographic data matches the research (no hallucinated numbers)
- [ ] HTML renders correctly in browser preview
- [ ] Subject line is compelling and under 60 characters
- [ ] All links in the email work
- [ ] Brand name and colors are correct

## Gmail API Setup Guide

### One-time setup (5 minutes):
1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select an existing one
3. Navigate to **APIs & Services → Library**
4. Search for **"Gmail API"** and click **Enable**
5. Go to **APIs & Services → Credentials**
6. Click **Create Credentials → OAuth client ID**
7. If prompted, configure the OAuth consent screen first:
   - User type: External (or Internal for Workspace)
   - Fill in app name and your email
   - Add scope: `https://www.googleapis.com/auth/gmail.send`
   - Add yourself as a test user
8. Back in Credentials, create **OAuth client ID**:
   - Application type: **Desktop app**
   - Name: "Newsletter Sender" (or anything)
9. Download the JSON file and save it as `credentials.json` in the project root
10. Run `python tools/send_gmail.py --html_file <any-html> --to <your-email> --subject "Test"` to complete OAuth flow

After step 10, `token.json` is created automatically and you won't need to authenticate again unless the token expires.

## API Keys Required
| Service | Env Variable | Where to Get |
|---------|-------------|--------------|
| Perplexity | `PERPLEXITY_API_KEY` | [perplexity.ai/settings/api](https://www.perplexity.ai/settings/api) |
| Anthropic (Claude) | `ANTHROPIC_API_KEY` | [console.anthropic.com](https://console.anthropic.com/) |
| Gmail | OAuth (credentials.json) | [Google Cloud Console](https://console.cloud.google.com/) |
