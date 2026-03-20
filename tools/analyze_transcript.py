"""
Transcript Analysis Tool
Prepares transcripts for agent analysis and saves the agent's structured output.

Two modes:
  --mode prepare: Reads transcript + metadata, outputs formatted prompt for agent
  --mode save:    Validates agent's JSON analysis and saves to insights directory
"""

import json
import os
import argparse
import sys
from datetime import datetime, timezone


INSIGHT_CATEGORIES = {
    'creative_strategy': ['core_insight', 'big_idea', 'positioning', 'target_audience'],
    'storytelling_technique': ['narrative_structure', 'emotional_arc', 'tone', 'hook_mechanism'],
    'campaign_format': ['primary_medium', 'formats_used', 'duration_strategy', 'content_type'],
    'cultural_insight': ['cultural_tension', 'cultural_moment', 'regional_relevance', 'zeitgeist_connection'],
    'media_strategy': ['primary_channels', 'distribution_approach', 'targeting_approach', 'budget_indication'],
    'execution_pattern': ['production_approach', 'technology_used', 'collaboration_model', 'timeline'],
}


def prepare_for_analysis(video_id, transcripts_dir, videos_dir):
    """Load transcript and metadata, format for agent analysis."""
    transcript_path = os.path.join(transcripts_dir, f'{video_id}.json')
    video_path = os.path.join(videos_dir, f'{video_id}.json')

    if not os.path.exists(transcript_path):
        return {'error': f'No transcript found for {video_id}', 'path': transcript_path}

    with open(transcript_path) as f:
        transcript = json.load(f)

    video_meta = {}
    if os.path.exists(video_path):
        with open(video_path) as f:
            video_meta = json.load(f)

    output = {
        'video_id': video_id,
        'title': video_meta.get('title', 'Unknown'),
        'channel': video_meta.get('channel_name', 'Unknown'),
        'url': video_meta.get('url', f'https://www.youtube.com/watch?v={video_id}'),
        'duration': video_meta.get('duration_text', ''),
        'views': video_meta.get('view_count_text', ''),
        'word_count': transcript.get('word_count', 0),
        'is_auto_generated': transcript.get('is_generated', True),
        'transcript_text': transcript.get('full_text', ''),
    }

    # Print formatted prompt for the agent
    print("=" * 70)
    print(f"VIDEO ANALYSIS REQUEST: {video_id}")
    print("=" * 70)
    print(f"Title:    {output['title']}")
    print(f"Channel:  {output['channel']}")
    print(f"URL:      {output['url']}")
    print(f"Duration: {output['duration']}")
    print(f"Views:    {output['views']}")
    print(f"Words:    {output['word_count']}")
    print(f"Auto-gen: {output['is_auto_generated']}")
    print("-" * 70)
    print("TRANSCRIPT:")
    print("-" * 70)
    print(output['transcript_text'])
    print("-" * 70)
    print()
    print("REQUIRED ANALYSIS OUTPUT (JSON):")
    print("Fill all fields. Use null for fields that cannot be determined.")
    print()
    print(json.dumps({
        'brand': '<brand name>',
        'agency': '<agency name or null>',
        'campaign_name': '<campaign name>',
        'year': '<year or null>',
        'awards': ['<list of awards mentioned>'],
        'summary': '<2-3 sentence summary of the case study>',
        'insights': {
            cat: {field: '<value>' for field in fields}
            for cat, fields in INSIGHT_CATEGORIES.items()
        },
        'tags': ['<lowercase-hyphenated-tags>'],
        'transferable_principles': ['<reusable creative lessons>'],
        'confidence_score': '<0.0-1.0 based on transcript quality and depth>',
    }, indent=2))

    return output


def validate_and_save(video_id, analysis_input, insights_dir, videos_dir):
    """Validate agent analysis and save it."""
    # Parse analysis input (JSON string or file path)
    if os.path.exists(analysis_input):
        with open(analysis_input) as f:
            analysis = json.load(f)
    else:
        analysis = json.loads(analysis_input)

    # Load video metadata for defaults
    video_path = os.path.join(videos_dir, f'{video_id}.json')
    video_meta = {}
    if os.path.exists(video_path):
        with open(video_path) as f:
            video_meta = json.load(f)

    # Build the insight record
    record = {
        'video_id': video_id,
        'title': analysis.get('title', video_meta.get('title', '')),
        'url': video_meta.get('url', f'https://www.youtube.com/watch?v={video_id}'),
        'analyzed_at': datetime.now(timezone.utc).isoformat(),
        'brand': analysis.get('brand'),
        'agency': analysis.get('agency'),
        'campaign_name': analysis.get('campaign_name'),
        'year': analysis.get('year'),
        'awards': analysis.get('awards', []),
        'summary': analysis.get('summary', ''),
        'insights': analysis.get('insights', {}),
        'tags': analysis.get('tags', []),
        'transferable_principles': analysis.get('transferable_principles', []),
        'confidence_score': analysis.get('confidence_score', 0.5),
    }

    # Validate insight categories
    warnings = []
    for cat, fields in INSIGHT_CATEGORIES.items():
        if cat not in record['insights']:
            warnings.append(f'Missing insight category: {cat}')
        else:
            for field in fields:
                if field not in record['insights'][cat]:
                    warnings.append(f'Missing field: {cat}.{field}')

    # Save
    os.makedirs(insights_dir, exist_ok=True)
    out_path = os.path.join(insights_dir, f'{video_id}.json')
    with open(out_path, 'w') as f:
        json.dump(record, f, indent=2)

    result = {
        'status': 'saved',
        'path': out_path,
        'video_id': video_id,
        'brand': record.get('brand'),
        'campaign_name': record.get('campaign_name'),
        'confidence_score': record.get('confidence_score'),
        'tags_count': len(record.get('tags', [])),
        'principles_count': len(record.get('transferable_principles', [])),
    }

    if warnings:
        result['warnings'] = warnings

    print(json.dumps(result, indent=2))
    return result


def main():
    parser = argparse.ArgumentParser(description='Prepare/save transcript analysis')
    parser.add_argument('--video-id', required=True, help='Video ID to analyze')
    parser.add_argument('--mode', required=True, choices=['prepare', 'save'], help='Operation mode')
    parser.add_argument('--transcripts-dir', default='.tmp/transcripts', help='Transcripts directory')
    parser.add_argument('--videos-dir', default='.tmp/videos', help='Videos metadata directory')
    parser.add_argument('--insights-dir', default='.tmp/insights', help='Insights output directory')
    parser.add_argument('--analysis', help='JSON string or file path with analysis (save mode)')
    args = parser.parse_args()

    if args.mode == 'prepare':
        result = prepare_for_analysis(args.video_id, args.transcripts_dir, args.videos_dir)
        if 'error' in result:
            print(json.dumps(result, indent=2), file=sys.stderr)
            sys.exit(1)

    elif args.mode == 'save':
        if not args.analysis:
            print('Error: --analysis required for save mode', file=sys.stderr)
            sys.exit(1)
        validate_and_save(args.video_id, args.analysis, args.insights_dir, args.videos_dir)


if __name__ == '__main__':
    main()
