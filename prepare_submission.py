#!/usr/bin/env python3
"""Convert a GitHub study submission issue into a validated catalog entry."""

import argparse
import json
import re
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit

import yaml

from build_feed import ROOT, build_feed, entry_paths, read_yaml


HEADINGS = {
    'Study title', 'Authors', 'Short description', 'License',
    'Study archive URL', 'Git repository URL', 'Git branch or tag',
    'Tags', 'Source URL', 'Publication URL',
    'Archive URL', 'Screenshot URL', 'Screenshot description',
    'Study version', 'Minimum JATOS version', 'Tested with JATOS version',
}


def parse_fields(body):
    pattern = r'^### (' + '|'.join(map(re.escape, sorted(HEADINGS))) + r')[ \t]*$'
    chunks = re.split(pattern, body.replace('\r\n', '\n'), flags=re.MULTILINE)
    fields = {}
    for heading, value in zip(chunks[1::2], chunks[2::2]):
        if heading in fields:
            raise ValueError(f'Duplicate form field: {heading}')
        value = value.strip()
        if value and value != '_No response_':
            fields[heading] = value
    return fields


def distribution_key(distribution):
    parts = urlsplit(distribution['url'])
    if distribution['type'] == 'git':
        path = parts.path.rstrip('/').removesuffix('.git')
        return 'git', parts.netloc.lower(), path, distribution.get('ref')

    # GitHub offers several URL spellings for the same branch file.
    path = parts.path
    host = parts.netloc.lower()
    if host == 'github.com':
        match = re.fullmatch(r'/([^/]+/[^/]+)/raw/(?:refs/heads/)?(.+)', path)
        if match:
            host = 'raw.githubusercontent.com'
            path = '/' + match[1] + '/' + match[2]
    elif host == 'raw.githubusercontent.com':
        path = re.sub(r'^(/[^/]+/[^/]+)/refs/heads/', r'\1/', path)
    return parts.scheme.lower(), host, path, parts.query


def prepare(issue):
    fields = parse_fields(issue.get('body') or '')
    number = issue['number']
    if type(number) is not int or number < 1:
        raise ValueError('Invalid issue number')
    required = ('Study title', 'Authors', 'Short description', 'License')
    missing = [field for field in required if field not in fields]
    if missing:
        raise ValueError('Missing form fields: ' + ', '.join(missing))

    archive = fields.get('Study archive URL')
    repository = fields.get('Git repository URL')
    if bool(archive) == bool(repository):
        raise ValueError('Provide exactly one of Study archive URL or Git repository URL.')
    if archive and 'Git branch or tag' in fields:
        raise ValueError('Git branch or tag requires a Git repository URL.')

    slug = re.sub(r'[^a-z0-9]+', '-', fields['Study title'].lower())[:64].strip('-')
    entry = {
        'id': f'{slug or "study"}-{number}',
        'title': fields['Study title'],
        'description': fields['Short description'],
        'authors': [{'name': name} for name in split_list(fields['Authors'])],
        'license': {'name': fields['License']},
        'distribution': {
            'type': 'archive' if archive else 'git',
            'url': archive or repository,
        },
        'badges': ['community'],
    }
    if 'Git branch or tag' in fields:
        entry['distribution']['ref'] = fields['Git branch or tag']
    for field, key in {
        'Minimum JATOS version': 'minJatosVersion',
        'Tested with JATOS version': 'testedWithJatosVersion',
        'Source URL': 'sourceUrl', 'Publication URL': 'publicationUrl',
        'Archive URL': 'archiveUrl', 'Study version': 'studyVersion',
    }.items():
        if field in fields:
            entry[key] = fields[field]
    if 'Tags' in fields:
        entry['tags'] = split_list(fields['Tags'])
    if 'Screenshot URL' in fields or 'Screenshot description' in fields:
        if not {'Screenshot URL', 'Screenshot description'} <= fields.keys():
            raise ValueError('Provide both a screenshot URL and a screenshot description')
        entry['screenshot'] = {
            'url': fields['Screenshot URL'], 'alt': fields['Screenshot description'],
        }
    return entry


def split_list(value, separator=r'[,\n]+'):
    return list(dict.fromkeys(item.strip() for item in re.split(separator, value) if item.strip()))


def add_entry(entry):
    path = ROOT / 'entries' / f"{entry['id']}.yaml"
    key = distribution_key(entry['distribution'])
    for existing in entry_paths():
        if distribution_key(read_yaml(existing)['distribution']) == key:
            raise ValueError(f'Distribution already listed in {existing.name}')
    with path.open('x', encoding='utf-8') as output:
        yaml.safe_dump(entry, output, allow_unicode=True, sort_keys=False, width=88)
    try:
        with TemporaryDirectory() as directory:
            build_feed(Path(directory) / 'studies.json')
    except (ValueError, OSError):
        path.unlink()
        raise
    return path.relative_to(ROOT)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('event', type=Path)
    args = parser.parse_args()
    try:
        issue = json.loads(args.event.read_text(encoding='utf-8'))['issue']
        path = add_entry(prepare(issue))
    except (ValueError, OSError) as exc:
        # Keep issue-controlled text out of runner workflow commands.
        parser.exit(1, f'Submission could not be prepared: {str(exc)!r}\n')
    print(path)
