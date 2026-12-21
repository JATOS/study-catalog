#!/usr/bin/env python3
"""Validate the catalog entries and write the public JSON feed."""

import argparse
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

import yaml
from jsonschema import Draft202012Validator, FormatChecker
from referencing import Registry, Resource


ROOT = Path(__file__).resolve().parent
SCHEMA_BASE = (ROOT / 'schema').as_uri() + '/'


class CatalogLoader(yaml.SafeLoader):
    def construct_mapping(self, node, deep=False):
        mapping = super().construct_mapping(node, deep=deep)
        if len(mapping) != len(node.value):
            raise ValueError(f'Duplicate YAML key near line {node.start_mark.line + 1}')
        return mapping


def read_yaml(path):
    try:
        return yaml.load(path.read_text(encoding='utf-8'), Loader=CatalogLoader)
    except (yaml.YAMLError, ValueError) as error:
        raise ValueError(f'{path.name}: {error}') from error


def entry_paths():
    directory = ROOT / 'entries'
    if any(directory.glob('*.json')):
        raise ValueError('Convert remaining JSON entries to YAML before building')
    return sorted(directory.glob('*.yaml'))


def validate(validator, value, filename):
    error = next(validator.iter_errors(value), None)
    if error is not None:
        raise ValueError(f'{filename} {error.json_path}: {error.message}')


def build_feed(output):
    registry = Registry().with_resources(
        (SCHEMA_BASE + path.name, Resource.from_contents(read_yaml(path)))
        for path in (ROOT / 'schema').glob('*.yaml')
    )
    checker = FormatChecker()
    source = Draft202012Validator(
        {'$ref': SCHEMA_BASE + 'study-entry.schema.yaml'},
        registry=registry,
        format_checker=checker,
    )
    public = Draft202012Validator(
        {'$ref': SCHEMA_BASE + 'studies.schema.yaml'},
        registry=registry,
        format_checker=checker,
    )

    studies = []
    ids = set()
    for path in entry_paths():
        study = read_yaml(path)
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
        distribution = study['distribution']
        if distribution['type'] == 'git' and 'sourceUrl' not in study:
            # Derive the browser link without changing the URL used for cloning.
            study['sourceUrl'] = distribution['url'].rstrip('/').removesuffix('.git')
        studies.append(study)

    feed = {'schemaVersion': 2, 'studies': studies}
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
