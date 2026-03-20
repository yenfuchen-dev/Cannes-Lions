# Generate Creative Ideas from Knowledge Base

## Objective
Given a campaign brief (brand, objective, audience), search the creative intelligence knowledge base for relevant Cannes Lions insights and generate original campaign concepts inspired by award-winning work.

## Prerequisites
- Knowledge base built at `.tmp/knowledge_base.json`
- Tool: `search_knowledge_base.py`
- A campaign brief (structured or natural language)

---

## Step 1: Structure the Brief

If the user provides a natural language brief, extract and structure:

| Field | Required | Description |
|-------|----------|-------------|
| `brand` | Yes | Company or product name |
| `industry` | No | Category/vertical |
| `campaign_objective` | Yes | What the campaign should achieve |
| `target_audience` | Yes | Who we're trying to reach |
| `key_message` | No | Core message or proposition |
| `tone` | No | Desired tone of voice |
| `budget_level` | No | Low / Medium / High |
| `timeline` | No | Campaign duration |
| `primary_channels` | No | Preferred media channels |
| `must_haves` | No | Mandatory elements |
| `avoid` | No | Things to stay away from |

**Minimum viable brief:** brand + campaign_objective + target_audience. Ask the user for these if missing.

---

## Step 2: Search the Knowledge Base

Run multiple searches to gather diverse inspiration:

### Search A: By relevant tags
Identify 3-5 tags that match the brief's tone, strategy, or audience.
```bash
python3 tools/search_knowledge_base.py --tags "humor,social-first,UGC" --limit 10
```

### Search B: By insight category
If the brief emphasizes a particular challenge, search by category.
```bash
python3 tools/search_knowledge_base.py --category "cultural_insight" --limit 10
```

### Search C: By industry/audience similarity
```bash
python3 tools/search_knowledge_base.py --query "food beverage snacking" --limit 10
```

### Search D: Wildcard / lateral connections
Search an unrelated domain to spark unexpected ideas.
```bash
python3 tools/search_knowledge_base.py --query "technology innovation interactive" --limit 5
```

---

## Step 3: Curate Inspiration Set

From all search results, select **5-8 entries** that offer the most transferable principles.

**Prioritize:**
- High confidence scores
- Diverse campaign formats (don't pick 5 social-only campaigns)
- Principles that can adapt to the brief's context
- A mix of expected + unexpected inspirations

---

## Step 4: Generate Ideas

Generate **2-4 campaign ideas** per brief. For each idea:

### Idea Generation Framework

1. **Start with a transferable principle** from the knowledge base
   - e.g., "Turn a product limitation into a brand advantage"

2. **Apply it to the brief's context**
   - What is the equivalent limitation, behavior, or tension for this brand?

3. **Develop the concept**
   - Give it a name
   - Write a one-liner (the "elevator pitch")
   - Describe the core creative idea in 2-3 sentences

4. **Plan the execution** (2-3 phases)
   - Phase 1: Launch mechanic — what kicks it off?
   - Phase 2: Amplification — how does it grow?
   - Phase 3: Sustain — how does it maintain momentum?
   - For each phase: channels, content types, timeline

5. **Define the storytelling approach**
   - Narrative structure (e.g., mystery-reveal-community)
   - Emotional arc (e.g., skepticism → surprise → advocacy)
   - Tone alignment with the brief

6. **Measurement framework**
   - Awareness metrics
   - Engagement metrics
   - Business outcome metrics

### Quality Criteria

Every idea must pass these checks:
- **Originality**: Not a copy of the source campaign. The principle transfers, not the execution.
- **Feasibility**: Executable within stated constraints (budget, timeline, channels).
- **Strategic fit**: Serves the campaign objective and resonates with the target audience.
- **Specificity**: "Do social media" is not an idea. "Partner with 100 baristas to secretly swap milk" is.
- **Clear inspiration trail**: Cite which KB entry inspired it and what principle was borrowed.

---

## Step 5: Save Output

Save the generated ideas:
```bash
# Write to .tmp/ideas/{brief_id}_{timestamp}.json
```

Output structure:
```json
{
  "brief_id": "...",
  "generated_at": "...",
  "brief_summary": { ... },
  "ideas": [
    {
      "concept_name": "...",
      "one_liner": "...",
      "inspired_by": [{ "video_id": "...", "campaign": "...", "principle_borrowed": "..." }],
      "creative_strategy": { ... },
      "execution_plan": { "phase_1": { ... }, "phase_2": { ... }, "phase_3": { ... } },
      "storytelling_approach": { ... },
      "measurement_framework": { ... }
    }
  ],
  "knowledge_base_sources": { ... }
}
```

---

## Step 6: Present to User

Format the output for the user:

1. **Brief recap** — confirm what you understood
2. **Inspiration sources** — which Cannes campaigns informed the ideas (with links)
3. **Each idea:**
   - Concept name + one-liner
   - The "what if" question that drives it
   - Execution plan overview (3 phases)
   - Why this could work (strategic rationale)
   - Which award-winning campaign inspired it and how

---

## Tips for Better Ideas

- **Cross-pollinate**: The best ideas often come from unexpected transfers. A car campaign might borrow a principle from a snack brand's UGC strategy.
- **Pattern stack**: If 3+ KB entries share a mechanic (e.g., "behavioral reveal"), that's a proven approach worth adapting.
- **Constraint = feature**: The brief's constraints should sharpen the idea, not limit it.
- **Cultural grounding**: Always connect ideas to the target audience's real behaviors and cultural context.
- **Don't just go big**: Sometimes the best Cannes ideas are small, precise interventions executed brilliantly.

---

## Edge Cases

- **Brief is too vague**: Ask for specifics on audience and objective before generating.
- **Knowledge base is empty/small**: Generate from general advertising knowledge but note they aren't KB-informed. Suggest building the KB first.
- **No relevant matches**: Broaden search terms. Use wildcard searches for lateral inspiration.
- **User wants a specific format**: Adapt the output (e.g., Google Slides deck, one-page brief, social post series).
