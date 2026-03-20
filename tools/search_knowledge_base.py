"""
Knowledge Base Search Tool
Searches the creative intelligence knowledge base by keyword, tag, category,
brand, year range, or free-text. Returns ranked results.
"""

import json
import os
import argparse


def score_entry(entry, query=None, tags=None, category=None, brand=None,
                year_min=None, year_max=None):
    """Score an entry based on search criteria. Higher = better match."""
    score = 0
    matches = []

    # Year range filter (exclusive - returns 0 if outside range)
    if entry.get('year'):
        if year_min and entry['year'] < year_min:
            return 0, []
        if year_max and entry['year'] > year_max:
            return 0, []

    # Tag matching (high value)
    if tags:
        entry_tags = set(t.lower() for t in entry.get('tags', []))
        search_tags = set(t.lower().strip() for t in tags)
        overlap = entry_tags & search_tags
        score += len(overlap) * 10
        if overlap:
            matches.append(f'tags: {", ".join(sorted(overlap))}')

    # Category matching
    if category and category in entry.get('insights', {}):
        score += 5
        matches.append(f'has category: {category}')

    # Brand matching (exact-ish)
    if brand and entry.get('brand'):
        if brand.lower() in entry['brand'].lower():
            score += 15
            matches.append(f'brand: {entry["brand"]}')

    # Free-text query
    if query:
        query_lower = query.lower()
        searchable = ' '.join(filter(None, [
            entry.get('title', ''),
            entry.get('summary', ''),
            entry.get('brand', ''),
            entry.get('campaign_name', ''),
            entry.get('agency', ''),
            ' '.join(entry.get('tags', [])),
            ' '.join(entry.get('transferable_principles', [])),
            ' '.join(entry.get('awards', [])),
        ])).lower()

        # Exact phrase match
        if query_lower in searchable:
            score += 20
            matches.append('exact phrase match')
        else:
            # Word-level matching
            words = query_lower.split()
            hits = sum(1 for w in words if w in searchable)
            if hits > 0:
                score += hits * 5
                matches.append(f'{hits}/{len(words)} words matched')

    # Use confidence as a tiebreaker
    score += entry.get('confidence_score', 0.5) * 2

    return score, matches


def format_summary(entry, score, matches):
    """Create a compact summary of a matched entry."""
    return {
        'video_id': entry['video_id'],
        'title': entry.get('title'),
        'brand': entry.get('brand'),
        'agency': entry.get('agency'),
        'campaign_name': entry.get('campaign_name'),
        'year': entry.get('year'),
        'tags': entry.get('tags'),
        'transferable_principles': entry.get('transferable_principles'),
        'summary': entry.get('summary'),
        'awards': entry.get('awards'),
        'confidence_score': entry.get('confidence_score'),
        'relevance_score': round(score, 2),
        'match_reasons': matches,
    }


def main():
    parser = argparse.ArgumentParser(description='Search the creative knowledge base')
    parser.add_argument('--kb-path', default='.tmp/knowledge_base.json', help='Path to knowledge base')
    parser.add_argument('--query', help='Free-text search query')
    parser.add_argument('--tags', help='Comma-separated tags to match')
    parser.add_argument('--category', help='Insight category filter')
    parser.add_argument('--brand', help='Brand name filter')
    parser.add_argument('--year-min', type=int, help='Minimum year')
    parser.add_argument('--year-max', type=int, help='Maximum year')
    parser.add_argument('--limit', type=int, default=10, help='Max results (default: 10)')
    parser.add_argument('--output-format', default='summary', choices=['summary', 'full'],
                        help='Output format')
    args = parser.parse_args()

    if not os.path.exists(args.kb_path):
        print(json.dumps({'error': 'Knowledge base not found', 'path': args.kb_path}))
        return

    with open(args.kb_path) as f:
        kb = json.load(f)

    tag_list = [t.strip() for t in args.tags.split(',')] if args.tags else None

    # Check that at least one search criterion is provided
    if not any([args.query, tag_list, args.category, args.brand, args.year_min, args.year_max]):
        print(json.dumps({
            'error': 'Provide at least one search criterion: --query, --tags, --category, --brand, or year range',
            'total_in_kb': len(kb.get('entries', [])),
            'available_tags': sorted(kb.get('tag_index', {}).keys()),
            'available_brands': sorted(kb.get('brand_index', {}).keys()),
        }, indent=2))
        return

    scored = []
    for entry in kb.get('entries', []):
        score, matches = score_entry(
            entry,
            query=args.query,
            tags=tag_list,
            category=args.category,
            brand=args.brand,
            year_min=args.year_min,
            year_max=args.year_max,
        )
        if score > 0:
            scored.append((score, matches, entry))

    scored.sort(key=lambda x: x[0], reverse=True)
    top = scored[:args.limit]

    if args.output_format == 'summary':
        results = [format_summary(e, s, m) for s, m, e in top]
    else:
        results = [{**e, 'relevance_score': round(s, 2), 'match_reasons': m} for s, m, e in top]

    output = {
        'total_in_kb': len(kb.get('entries', [])),
        'total_matches': len(scored),
        'returned': len(results),
        'search_criteria': {
            'query': args.query,
            'tags': tag_list,
            'category': args.category,
            'brand': args.brand,
            'year_range': [args.year_min, args.year_max] if args.year_min or args.year_max else None,
        },
        'results': results,
    }

    print(json.dumps(output, indent=2))


if __name__ == '__main__':
    main()
