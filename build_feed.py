#!/usr/bin/env python3
"""Validate the catalog entries and write the public JSON feed."""

import argparse
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

from jsonschema import Draft202012Validator, FormatChecker
from referencing import Registry, Resource


ROOT = Path(__file__).resolve().parent
SCHEMA_BASE = (ROOT / 'schema').as_uri() + '/'


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


def validate(validator, value, filename):
    error = next(validator.iter_errors(value), None)
    if error is not None:
        raise ValueError(f'{filename} {error.json_path}: {error.message}')


def build_feed(output):
    registry = Registry().with_resources(
        (SCHEMA_BASE + path.name, Resource.from_contents(read_json(path)))
        for path in (ROOT / 'schema').glob('*.json')
    )
    checker = FormatChecker()
    source = Draft202012Validator(
        {'$ref': SCHEMA_BASE + 'study-entry.schema.json'},
        registry=registry,
        format_checker=checker,
    )
    public = Draft202012Validator(
        {'$ref': SCHEMA_BASE + 'studies.schema.json'},
        registry=registry,
        format_checker=checker,
    )

    studies = []
    ids = set()
    for path in sorted((ROOT / 'entries').glob('*.json')):
        study = read_json(path)
        validate(source, study, path.name)
        study_id = study['id']
        if study_id in ids:
            raise ValueError(f'{path.name}: duplicate study ID {study_id!r}')
        if path.stem != study_id:
            raise ValueError(f'{path.name}: filename must match its study ID')
        ids.add(study_id)

        study.pop('listingContact', None)
        study.setdefault('tags', [])
        study.setdefault('badges', [])
        studies.append(study)

    feed = {'schemaVersion': 1, 'studies': studies}
    validate(public, feed, 'studies.json')
    output.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(
        mode='w', encoding='utf-8', dir=output.parent, delete=False
    ) as temporary:
        temporary_path = Path(temporary.name)
        temporary.write(json.dumps(feed, indent=2, ensure_ascii=False) + '\n')
    try:
        temporary_path.replace(output)
    finally:
        temporary_path.unlink(missing_ok=True)
    print(f'Wrote {len(studies)} studies to {output}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT / 'studies.json')
    args = parser.parse_args()
    try:
        build_feed(args.output)
    except (ValueError, OSError) as exc:
        parser.exit(1, f'{exc}\n')
