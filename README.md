# JATOS Study Catalog

Each file in `entries/` is the editable source for one listing. Run the feed
generator with Python 3 and the dependencies in `requirements.txt`.

```bash
python3 -m pip install -r requirements.txt
python3 build_feed.py
```

The generated `studies.json` contains only public catalog fields. The
`schema/` directory contains the source and feed JSON Schemas and their shared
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

## Preview in the docs

From this directory, copy the React page and stylesheet into the docs checkout,
then copy the preview feed:

```bash
cp preview/Study-Catalog.jsx preview/Study-Catalog.module.css ~/Downloads/JATOS_docs/src/pages/
mkdir -p ~/Downloads/JATOS_docs/static/study-catalog
cp preview/studies.json ~/Downloads/JATOS_docs/static/study-catalog/
```

Search for **Random Dot Kinematogram** to see a study with a source link, a DOI,
and illustrative version fields. **Webcam Eye Tracking with SaccadeJS** also
includes illustrative version fields. Publish the generator output, not this
preview feed.

Run `npm start` in the docs checkout and open
`http://localhost:3000/Study-Catalog`. To fetch an independently hosted feed,
set `customFields.studyCatalogFeedUrl` in the Docusaurus config to its URL.
