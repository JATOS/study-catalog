# JATOS Study Catalog

Each `entries/<id>.yaml` file is the editable source for one listing.
Quote numeric-looking IDs, version strings, and values such as 'yes' or 'no'
so YAML reads them as strings. Use `>-` for folded descriptions or `|-` to
preserve line breaks. The submission workflow writes YAML automatically.
Run the feed
generator with Python 3 and the dependencies in `requirements.txt`.

```bash
python3 -m pip install -r requirements.txt
python3 -m unittest
python3 build_feed.py
```

The generated `studies.json` contains only public catalog fields. The
`schema/` directory contains the source and feed JSON Schemas written in YAML and their shared
field definitions. Keep those three files together when using the schemas.

## Study distribution and versions

Feed schema version 2 replaces `downloadUrl` with a required `distribution`.
Choose one of these formats for each listing.

```yaml
distribution:
  type: archive
  url: https://example.org/stroop.jzip
```

```yaml
distribution:
  type: git
  url: https://github.com/example/stroop
  ref: v1.0
```

Use a public HTTPS URL that works without credentials. For Git, use the
repository URL accepted by JATOS **Clone from Git**. Omit `ref` for the
default branch or specify a branch, tag or full 40-character commit SHA.
For community studies, prefer a commit SHA so imports use the revision reviewed
by the maintainers even if a branch or tag moves. Copy the full SHA from the
repository or run `git rev-parse HEAD` after pushing your changes.

```yaml
distribution:
  type: git
  url: https://github.com/example/stroop
  ref: "0123456789abcdef0123456789abcdef01234567"
```

Replace the example SHA with a public commit. Keep the quotes, especially for
numeric IDs. A pin fixes the revision but cannot guarantee its availability.
If the server refuses the commit, import fails. Older clients that reject SHA
refs may skip the listing. Catalog imports remain independent copies.

Only exactly 40 hexadecimal characters select a commit. Git reserves the all-zero
ID. Names such as `"2026"` and `"deadbeef"` select branches or tags. JATOS never
expands commit prefixes. If a branch or tag itself consists of 40 hexadecimal
characters, use `refs/heads/<name>` or `refs/tags/<name>` to select it explicitly.
Revision expressions such as `HEAD~1` are unsupported.

The submission workflow distinguishes revisions of one repository and treats
upper- and lowercase spellings of a commit SHA as the same revision.
To update a pinned listing, request an edit with the new full SHA for review.

Every listing needs a description. Community listings also require authors,
a license and either an importable Git repository or a direct study archive download.
Some seeded examples use legacy ZIP files or lack credited authors. They
list the Apache 2.0 license declared by JATOS_examples. Check bundled
third-party materials for their own terms.

Both JATOS version fields are optional. Omit unknown values.

```yaml
minJatosVersion: "3.6.1"
testedWithJatosVersions: ["3.10.1", "3.12.0"]
```

`minJatosVersion` is the earliest required version. `testedWithJatosVersions`
lists the versions tested successfully. Enter them separated by commas in the
submission form. They do not determine compatibility. The study's own
release number belongs in `studyVersion`.

Use `sourceUrl` for a source code page, `publicationUrl` for a paper or
preprint and `archiveUrl` for a record of archived study materials. These
optional links are independent of the import URL. For Git studies without
a `sourceUrl`, the feed uses the repository URL without a trailing slash
or `.git` suffix. The clone URL stays unchanged.

The Hello World source entry shows a GitHub listing contact and AI Proxy
Example shows an email contact. The public feed omits both contacts. Review
edit and removal requests before accepting changes to listings.

## Submitting or changing a listing

Use the [catalog issue forms](https://github.com/JATOS/study-catalog/issues/new/choose).
Fill in exactly one of **Study archive URL** and **Git repository URL**.
Use a direct public HTTPS download for a study archive. Any suffix (including
`.jzip` and `.zip`) or an extensionless download URL works. For Git, use the
public HTTPS repository URL with or without a `.git` suffix. Only Git
submissions can specify a branch, tag or commit SHA. The optional **Archive URL** links
to a record of archived materials and does not count as a download URL.

New-study issues trigger a workflow that validates the submitted metadata and
opens a pull request. A maintainer reviews the metadata and checks that the
study imports into JATOS without credentials before merging. Changes to existing
listings are handled by maintainers. Confirm the requester's authority
before replacing a distribution or removing a listing. Source entries may record an
optional listing contact.

## Publishing

In repository **Settings → Pages**, select **GitHub Actions** as the publishing
source. The catalog workflow validates pull requests and publishes the generated
feed after a push to `main`. You can also run the workflow manually on `main`.

Use the deployed Pages URL followed by `/studies.json` for
`customFields.studyCatalogFeedUrl` in the JATOS docs. For a local preview,
generate the feed into `JATOS_docs/static/study-catalog/studies.json`.
