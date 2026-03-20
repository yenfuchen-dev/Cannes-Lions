"""
Knowledge Base Builder
Aggregates individual insight files into a single searchable knowledge base
with inverted indexes for fast lookup by tag and category.
"""

import json
import os
import argparse
from collections import defaultdict
from datetime import datetime, timezone


def build_tag_index(entries):
    """Build inverted index: tag -> [video_ids]."""
    index = defaultdict(list)
    for entry in entries:
        for tag in entry.get('tags', []):
            tag_lower = tag.lower().strip()
            if tag_lower and entry['video_id'] not in index[tag_lower]:
                index[tag_lower].append(entry['video_id'])
    return dict(sorted(index.items()))


def build_category_index(entries):
    """Build inverted index: category.field.value -> [video_ids]."""
    index = defaultdict(list)
    for entry in entries:
        insights = entry.get('insights', {})
        for category, fields in insights.items():
            if not isinstance(fields, dict):
                continue
            for field, value in fields.items():
                if value is None:
                    continue
                if isinstance(value, str) and value:
                    key = f'{category}.{field}.{value[:60]}'
                    if entry['video_id'] not in index[key]:
                        index[key].append(entry['video_id'])
                elif isinstance(value, list):
                    for item in value:
                        if isinstance(item, str) and item:
                            key = f'{category}.{field}.{item[:60]}'
                            if entry['video_id'] not in index[key]:
                                index[key].append(entry['video_id'])
    return dict(sorted(index.items()))


def build_brand_index(entries):
    """Build inverted index: brand -> [video_ids]."""
    index = defaultdict(list)
    for entry in entries:
        brand = entry.get('brand')
        if brand:
            brand_lower = brand.lower().strip()
            if entry['video_id'] not in index[brand_lower]:
                index[brand_lower].append(entry['video_id'])
    return dict(sorted(index.items()))


def main():
    parser = argparse.ArgumentParser(description='Build knowledge base from insights')
    parser.add_argument('--insights-dir', default='.tmp/insights', help='Insights directory')
    parser.add_argument('--output-path', default='.tmp/knowledge_base.json', help='Output KB path')
    parser.add_argument('--min-confidence', type=float, default=0.3, help='Min confidence to include')
    args = parser.parse_args()

    if not os.path.exists(args.insights_dir):
        print(json.dumps({'error': 'Insights directory does not exist', 'path': args.insights_dir}))
        return

    entries = []
    skipped = 0
    errors = []

    for filename in sorted(os.listdir(args.insights_dir)):
        if not filename.endswith('.json'):
            continue
        filepath = os.path.join(args.insights_dir, filename)
        try:
            with open(filepath) as f:
                insight = json.load(f)
        except json.JSONDecodeError as e:
            errors.append({'file': filename, 'error': str(e)})
            continue

        if insight.get('confidence_score', 0) < args.min_confidence:
            skipped += 1
            continue

        entries.append({
            'video_id': insight['video_id'],
            'title': insight.get('title', ''),
            'url': insight.get('url', ''),
            'brand': insight.get('brand'),
            'agency': insight.get('agency'),
            'campaign_name': insight.get('campaign_name'),
            'year': insight.get('year'),
            'awards': insight.get('awards', []),
            'summary': insight.get('summary', ''),
            'tags': insight.get('tags', []),
            'transferable_principles': insight.get('transferable_principles', []),
            'insights': insight.get('insights', {}),
            'confidence_score': insight.get('confidence_score', 0.5),
            'analyzed_at': insight.get('analyzed_at', ''),
        })

    # Count categories
    cat_counts = defaultdict(int)
    for entry in entries:
        for cat in entry.get('insights', {}):
            cat_counts[cat] += 1

    # Collect all unique tags
    all_tags = set()
    for entry in entries:
        all_tags.update(t.lower() for t in entry.get('tags', []))

    # Build the knowledge base
    kb = {
        'version': '1.0',
        'last_updated': datetime.now(timezone.utc).isoformat(),
        'stats': {
            'total_entries': len(entries),
            'skipped_low_confidence': skipped,
            'parse_errors': len(errors),
            'categories': dict(cat_counts),
            'unique_tags': len(all_tags),
            'unique_brands': len(set(e.get('brand', '').lower() for e in entries if e.get('brand'))),
        },
        'entries': entries,
        'tag_index': build_tag_index(entries),
        'brand_index': build_brand_index(entries),
        'category_index': build_category_index(entries),
    }

    # Write output
    os.makedirs(os.path.dirname(args.output_path) or '.', exist_ok=True)
    with open(args.output_path, 'w') as f:
        json.dump(kb, f, indent=2)

    summary = {
        'status': 'success',
        'total_entries': len(entries),
        'skipped_low_confidence': skipped,
        'parse_errors': len(errors),
        'unique_tags': len(all_tags),
        'unique_brands': kb['stats']['unique_brands'],
        'category_coverage': dict(cat_counts),
        'output': args.output_path,
    }

    if errors:
        summary['errors'] = errors

    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
