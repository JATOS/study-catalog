# JATOS Study Catalog

Each `entries/<id>.yaml` file is the editable source for one listing.
Quote numeric-looking IDs, version strings, and values such as 'yes' or 'no'
so YAML reads them as strings. Use `>-` for folded descriptions or `|-` to
preserve line breaks. The submission workflow writes YAML automatically.
Run the feed
generator with Python 3 and the dependencies in `requirements.txt`.

```bash
python3 -m pip install -r requirements.txt
python3 build_feed.py
```

The generated `studies.json` contains only public catalog fields. The
`schema/` directory contains the source and feed JSON Schemas written in YAML and their shared
field definitions. Keep those three files together when using the schemas.

Use `publicationUrl` for the landing page of a paper or preprint and
`archiveUrl` for the record of archived study materials. Both are optional.
`downloadUrl` serves the study file itself.

The seeded entries come from the JATOS Example Studies page. Some use legacy
ZIP downloads or lack credited authors or descriptions. Community listings
require an author, description, license, and a JZIP download. The example
listings show the Apache 2.0 license declared by JATOS_examples. Check bundled
third-party materials for their own terms.

Descriptions preserve the minimum requirements from the original footnotes.
`testedWithJatos` records versions the archive was tested with.
The asterisk has a legend entry on Example Studies, with no study marked by it.

The Hello World source entry shows a GitHub listing contact and AI Proxy
Example shows an email contact. The public feed omits both contacts. Review
edit and removal requests before accepting changes to listings.

## Submitting or changing a listing

Use the [catalog issue forms](https://github.com/JATOS/study-catalog/issues/new/choose).
New-study issues trigger a workflow that validates the submitted metadata and
opens a pull request. A maintainer reviews the metadata and checks that the
archive downloads and imports into JATOS before merging. Changes to existing
listings are handled by maintainers. Confirm the requester's authority
before replacing an archive or removing a listing. Source entries may record an
optional listing contact.

## Publishing

In repository **Settings → Pages**, select **GitHub Actions** as the publishing
source. The catalog workflow validates pull requests and publishes the generated
feed after a push to `main`. You can also run the workflow manually on `main`.

Use the deployed Pages URL followed by `/studies.json` for
`customFields.studyCatalogFeedUrl` in the JATOS docs. For a local preview,
generate the feed into `JATOS_docs/static/study-catalog/studies.json`.
