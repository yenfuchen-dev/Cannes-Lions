"""
YouTube Transcript Tool
Extracts transcripts from YouTube videos using youtube-transcript-api.
Supports single video and batch processing modes.
"""

import json
import os
import argparse
import time
from datetime import datetime, timezone

from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import (
    TranscriptsDisabled,
    NoTranscriptFound,
    VideoUnavailable,
)


def fetch_transcript(video_id, languages=None):
    """Fetch transcript for a single video. Returns dict or raises."""
    api = YouTubeTranscriptApi()

    if languages:
        transcript_list = api.list(video_id)
        transcript = transcript_list.find_transcript(languages)
        fetched = transcript.fetch()
    else:
        fetched = api.fetch(video_id)

    # Build full text from snippets
    snippets_raw = fetched.to_raw_data()
    full_text = ' '.join(s.get('text', '') for s in snippets_raw)

    return {
        'video_id': video_id,
        'language': fetched.language,
        'language_code': fetched.language_code,
        'is_generated': fetched.is_generated,
        'full_text': full_text,
        'snippets': snippets_raw,
        'word_count': len(full_text.split()),
        'fetched_at': datetime.now(timezone.utc).isoformat(),
    }


def update_video_metadata(video_id, transcript_data, videos_dir):
    """Update the video metadata file with transcript status."""
    video_path = os.path.join(videos_dir, f'{video_id}.json')
    if not os.path.exists(video_path):
        return
    with open(video_path, 'r') as f:
        meta = json.load(f)
    meta['transcript_available'] = True
    meta['transcript_language'] = transcript_data['language_code']
    meta['transcript_is_generated'] = transcript_data['is_generated']
    with open(video_path, 'w') as f:
        json.dump(meta, f, indent=2)


def mark_no_transcript(video_id, reason, videos_dir):
    """Mark a video as having no transcript available."""
    video_path = os.path.join(videos_dir, f'{video_id}.json')
    if not os.path.exists(video_path):
        return
    with open(video_path, 'r') as f:
        meta = json.load(f)
    meta['transcript_available'] = False
    meta['transcript_error'] = reason
    with open(video_path, 'w') as f:
        json.dump(meta, f, indent=2)


def process_single(video_id, output_dir, videos_dir, languages, skip_existing):
    """Process one video. Returns status dict."""
    out_path = os.path.join(output_dir, f'{video_id}.json')

    if skip_existing and os.path.exists(out_path):
        return {'video_id': video_id, 'status': 'skipped', 'reason': 'already exists'}

    try:
        transcript_data = fetch_transcript(video_id, languages)

        with open(out_path, 'w') as f:
            json.dump(transcript_data, f, indent=2)

        update_video_metadata(video_id, transcript_data, videos_dir)

        return {
            'video_id': video_id,
            'status': 'success',
            'word_count': transcript_data['word_count'],
            'language': transcript_data['language_code'],
            'is_generated': transcript_data['is_generated'],
        }

    except TranscriptsDisabled:
        mark_no_transcript(video_id, 'transcripts_disabled', videos_dir)
        return {'video_id': video_id, 'status': 'failed', 'reason': 'transcripts_disabled'}

    except NoTranscriptFound:
        mark_no_transcript(video_id, 'no_transcript_found', videos_dir)
        return {'video_id': video_id, 'status': 'failed', 'reason': 'no_transcript_found'}

    except VideoUnavailable:
        mark_no_transcript(video_id, 'video_unavailable', videos_dir)
        return {'video_id': video_id, 'status': 'failed', 'reason': 'video_unavailable'}

    except Exception as e:
        error_str = str(e)
        # Detect rate limiting
        if 'blocked' in error_str.lower() or '429' in error_str:
            return {
                'video_id': video_id,
                'status': 'rate_limited',
                'reason': error_str,
                'action': 'Stop batch and wait 5-10 minutes before retrying',
            }
        mark_no_transcript(video_id, error_str, videos_dir)
        return {'video_id': video_id, 'status': 'failed', 'reason': error_str}


def main():
    parser = argparse.ArgumentParser(description='Extract YouTube video transcripts')
    parser.add_argument('--video-id', help='Single video ID to process')
    parser.add_argument('--input-dir', default='.tmp/videos', help='Directory of video metadata JSONs')
    parser.add_argument('--output-dir', default='.tmp/transcripts', help='Output directory for transcripts')
    parser.add_argument('--languages', default='en', help='Comma-separated language codes (default: en)')
    parser.add_argument('--skip-existing', action='store_true', default=True, help='Skip already fetched transcripts')
    parser.add_argument('--delay', type=float, default=0.5, help='Seconds between requests (default: 0.5)')
    args = parser.parse_args()

    os.makedirs(args.output_dir, exist_ok=True)
    languages = [lang.strip() for lang in args.languages.split(',')]

    results = []

    if args.video_id:
        # Single video mode
        print(f'Fetching transcript for: {args.video_id}')
        result = process_single(args.video_id, args.output_dir, args.input_dir, languages, args.skip_existing)
        results.append(result)
    else:
        # Batch mode: process all videos in input_dir
        video_files = sorted([
            f for f in os.listdir(args.input_dir)
            if f.endswith('.json') and f != 'search_log.jsonl'
        ])
        print(f'Batch processing {len(video_files)} videos from {args.input_dir}')

        for vf in video_files:
            video_id = vf.replace('.json', '')
            result = process_single(video_id, args.output_dir, args.input_dir, languages, args.skip_existing)
            results.append(result)

            status = result['status']
            if status == 'rate_limited':
                print(f'  RATE LIMITED on {video_id}. Stopping batch.')
                print(f'  Wait 5-10 minutes and retry.')
                break
            elif status == 'success':
                print(f'  OK: {video_id} ({result["word_count"]} words)')
            elif status == 'skipped':
                pass  # silent
            else:
                print(f'  FAIL: {video_id} - {result.get("reason", "unknown")}')

            if status not in ('skipped',):
                time.sleep(args.delay)

    # Summary
    success = [r for r in results if r['status'] == 'success']
    failed = [r for r in results if r['status'] == 'failed']
    skipped = [r for r in results if r['status'] == 'skipped']
    rate_limited = [r for r in results if r['status'] == 'rate_limited']

    summary = {
        'status': 'complete',
        'total_processed': len(results),
        'succeeded': len(success),
        'failed': len(failed),
        'skipped': len(skipped),
        'rate_limited': len(rate_limited),
        'failures': failed,
    }

    if rate_limited:
        summary['status'] = 'interrupted'
        summary['message'] = 'Stopped due to rate limiting. Wait and retry.'

    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
