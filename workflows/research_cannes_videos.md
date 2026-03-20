# Research Cannes Lions Videos

## Objective
Discover, transcribe, and analyze YouTube videos about Cannes Lions award-winning campaigns to build a creative intelligence knowledge base.

## Prerequisites
- Python packages: `scrapetube`, `youtube-transcript-api`, `pandas`
- Directory structure: `.tmp/videos/`, `.tmp/transcripts/`, `.tmp/insights/`
- Tools: `youtube_search.py`, `youtube_transcript.py`, `analyze_transcript.py`, `build_knowledge_base.py`

---

## Phase 1: Video Discovery

### Step 1: Run searches across query variations

Execute `youtube_search.py` with each of these queries (limit 20-30 per query):

```bash
python3 tools/youtube_search.py --query "Cannes Lions case study" --limit 30
python3 tools/youtube_search.py --query "Cannes Lions Grand Prix winner" --limit 20
python3 tools/youtube_search.py --query "Cannes Lions award winning campaign breakdown" --limit 20
python3 tools/youtube_search.py --query "Cannes Lions 2024 winners" --limit 20
python3 tools/youtube_search.py --query "Cannes Lions 2023 case study" --limit 20
python3 tools/youtube_search.py --query "best advertising campaigns Cannes Lions" --limit 20
python3 tools/youtube_search.py --query "Cannes Lions creative effectiveness" --limit 20
python3 tools/youtube_search.py --query "Cannes Lions film craft" --limit 15
python3 tools/youtube_search.py --query "Cannes Lions titanium" --limit 15
```

The tool automatically skips duplicate video IDs across queries.

### Step 2: Quality filter (Agent judgment)

Review the video list. **Prioritize:**
- Videos from known ad industry channels (Cannes Lions official, agency channels, The Ads Curators, etc.)
- Videos with "case study" or "breakdown" in the title
- Videos longer than 1 minute (short clips often lack substance)
- Videos with reasonable view counts

**Deprioritize:**
- Reaction videos with no analytical content
- Videos shorter than 30 seconds
- Obvious spam or unrelated results

---

## Phase 2: Transcript Extraction

### Step 3: Batch extract transcripts

```bash
python3 tools/youtube_transcript.py --skip-existing --delay 0.5
```

### Step 4: Review failures

Check the output summary. Common failure reasons:
- **transcripts_disabled**: Skip this video, nothing we can do
- **no_transcript_found**: Try specifying a different language if the video is non-English
- **video_unavailable**: Remove from the index
- **Rate limiting**: Wait 5-10 minutes, then retry with `--delay 2`

### Step 5: Assess transcript quality

Word count is a rough quality indicator:
- **< 50 words**: Mostly visual/music video. Low value for text analysis but still attempt.
- **50-200 words**: Partial content, may have useful fragments.
- **200+ words**: Good candidate for full analysis.

---

## Phase 3: Insight Extraction

### Step 6: Analyze each transcript

For each video with a transcript:

**1. Prepare the transcript:**
```bash
python3 tools/analyze_transcript.py --video-id VIDEO_ID --mode prepare
```

**2. Agent analyzes the transcript** and produces structured JSON with:
- `brand`, `agency`, `campaign_name`, `year`, `awards`
- `summary` (2-3 sentences)
- `insights` across 6 categories:
  - `creative_strategy` (core_insight, big_idea, positioning, target_audience)
  - `storytelling_technique` (narrative_structure, emotional_arc, tone, hook_mechanism)
  - `campaign_format` (primary_medium, formats_used, duration_strategy, content_type)
  - `cultural_insight` (cultural_tension, cultural_moment, regional_relevance, zeitgeist_connection)
  - `media_strategy` (primary_channels, distribution_approach, targeting_approach, budget_indication)
  - `execution_pattern` (production_approach, technology_used, collaboration_model, timeline)
- `tags` (lowercase, hyphenated, reusable across videos)
- `transferable_principles` (the most valuable output — reusable creative lessons)
- `confidence_score` (0.0-1.0 based on transcript quality and depth)

**3. Save the analysis:**
```bash
python3 tools/analyze_transcript.py --video-id VIDEO_ID --mode save --analysis '{ ... }'
```

### Analysis Guidelines

- **Be specific, not generic.** "Humor" is a tag; "Self-deprecating humor that makes the brand feel human" is an insight.
- **Low-quality transcripts**: Set `confidence_score` to 0.2-0.4 and fill what you can.
- **Always extract transferable_principles** — these power creative generation.
- **Tag consistency**: Check existing tags in the knowledge base. Reuse before creating new tags.
- **Auto-generated transcript quirks**: Brand/agency names may be misspelled. Correct them when obvious.

---

## Phase 4: Knowledge Base Assembly

### Step 7: Build the knowledge base

```bash
python3 tools/build_knowledge_base.py --min-confidence 0.3
```

### Step 8: Verify

Review the output stats:
- Entry count matches expectation
- Tag index has reasonable coverage
- No obvious data quality issues

---

## Maintenance

### Adding new videos
Re-run Phases 1-4. The `--skip-existing` flags ensure only new videos are processed.

### Improving an analysis
Re-run Step 6 for a specific `video_id` with `--mode save` to overwrite, then rebuild the KB.

---

## Edge Cases

- **Video with no speech (music only):** confidence_score = 0.1, note in summary. Extract what you can from title.
- **Long conference talks (30+ min):** May contain multiple case studies. Analyze fully but note the scope.
- **Non-English content:** Try fetching with the actual language code, note language in the record.
- **Duplicate campaigns from different channels:** Both get analyzed. The KB search will surface the higher-quality entry via confidence scores.
