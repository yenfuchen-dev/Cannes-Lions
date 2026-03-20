"""
YouTube Search Tool
Searches YouTube for videos using scrapetube (no API key required).
Outputs video metadata as individual JSON files for downstream processing.
"""

import scrapetube
import json
import os
import argparse
import re
from datetime import datetime, timezone


def parse_view_count(text):
    """Parse '9,736 views' or '9.7K views' -> integer."""
    if not text:
        return 0
    cleaned = re.sub(r'[^\d]', '', text)
    return int(cleaned) if cleaned else 0


def parse_duration(text):
    """Parse '2:01' -> 121 seconds, '1:02:30' -> 3750 seconds."""
    if not text:
        return 0
    parts = text.strip().split(':')
    try:
        parts = [int(p) for p in parts]
    except ValueError:
        return 0
    if len(parts) == 3:
        return parts[0] * 3600 + parts[1] * 60 + parts[2]
    elif len(parts) == 2:
        return parts[0] * 60 + parts[1]
    elif len(parts) == 1:
        return parts[0]
    return 0


def safe_get_text(obj, key='simpleText', runs_key='runs'):
    """Extract text from YouTube's nested dict format."""
    if not obj:
        return ''
    if isinstance(obj, str):
        return obj
    if isinstance(obj, dict):
        if key in obj:
            return obj[key]
        runs = obj.get(runs_key, [])
        if runs and isinstance(runs, list):
            return runs[0].get('text', '')
    return ''


def extract_metadata(video, query):
    """Transform raw scrapetube dict into clean metadata record."""
    video_id = video.get('videoId', '')

    # Title
    title_raw = video.get('title', {})
    if isinstance(title_raw, dict):
        runs = title_raw.get('runs', [])
        title = runs[0].get('text', '') if runs else title_raw.get('simpleText', '')
    else:
        title = str(title_raw)

    # Channel
    owner = video.get('ownerText', {}).get('runs', [{}])
    channel_name = owner[0].get('text', '') if owner else ''
    channel_id = ''
    if owner:
        browse = owner[0].get('navigationEndpoint', {}).get('browseEndpoint', {})
        channel_id = browse.get('browseId', '')

    # Duration
    duration_text = safe_get_text(video.get('lengthText', {}))

    # Views
    view_text = safe_get_text(video.get('viewCountText', {}))

    # Published
    pub_text = safe_get_text(video.get('publishedTimeText', {}))

    # Description snippet
    desc_raw = video.get('descriptionSnippet', {})
    description = ''
    if isinstance(desc_raw, dict):
        runs = desc_raw.get('runs', [])
        description = ' '.join(r.get('text', '') for r in runs)

    return {
        'video_id': video_id,
        'title': title,
        'channel_name': channel_name,
        'channel_id': channel_id,
        'published_text': pub_text,
        'duration_text': duration_text,
        'duration_seconds': parse_duration(duration_text),
        'view_count_text': view_text,
        'view_count': parse_view_count(view_text),
        'description_snippet': description,
        'url': f'https://www.youtube.com/watch?v={video_id}',
        'search_query': query,
        'scraped_at': datetime.now(timezone.utc).isoformat(),
        'transcript_available': None,
        'transcript_language': None,
        'transcript_is_generated': None,
    }


def main():
    parser = argparse.ArgumentParser(description='Search YouTube for videos')
    parser.add_argument('--query', required=True, help='Search query string')
    parser.add_argument('--limit', type=int, default=20, help='Max results (default: 20)')
    parser.add_argument(
        '--sort-by', default='relevance',
        choices=['relevance', 'upload_date', 'view_count', 'rating'],
        help='Sort order (default: relevance)',
    )
    parser.add_argument('--output-dir', default='.tmp/videos', help='Output directory')
    args = parser.parse_args()

    os.makedirs(args.output_dir, exist_ok=True)

    print(f'Searching YouTube for: "{args.query}" (limit={args.limit}, sort={args.sort_by})')

    videos = scrapetube.get_search(
        query=args.query,
        limit=args.limit,
        sort_by=args.sort_by,
        sleep=1,
    )

    results = []
    new_count = 0
    skip_count = 0

    for video in videos:
        metadata = extract_metadata(video, args.query)
        vid = metadata['video_id']
        if not vid:
            continue

        filepath = os.path.join(args.output_dir, f'{vid}.json')

        if os.path.exists(filepath):
            skip_count += 1
        else:
            with open(filepath, 'w') as f:
                json.dump(metadata, f, indent=2)
            new_count += 1

        results.append(vid)

    # Log this search run
    log_entry = {
        'query': args.query,
        'timestamp': datetime.now(timezone.utc).isoformat(),
        'limit': args.limit,
        'sort_by': args.sort_by,
        'videos_found': len(results),
        'new_videos': new_count,
        'skipped_existing': skip_count,
        'video_ids': results,
    }
    log_path = os.path.join(args.output_dir, 'search_log.jsonl')
    with open(log_path, 'a') as f:
        f.write(json.dumps(log_entry) + '\n')

    summary = {
        'status': 'success',
        'query': args.query,
        'videos_found': len(results),
        'new_videos': new_count,
        'skipped_existing': skip_count,
        'video_ids': results,
    }

    if len(results) == 0:
        summary['status'] = 'warning'
        summary['message'] = 'No results returned. YouTube may be blocking requests. Try again later.'

    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
