# Development

[← All documentation](README.md)

```
custom_components/recipe_library/
  __init__.py        setup: storage (kept in the config entry's runtime_data), WebSocket commands, card registration
  library.py         recipes and categories, all rules (no Home Assistant imports)
  storage.py         persistence in Home Assistant storage
  importer.py        reads a recipe from schema.org data of a page (no Home Assistant imports)
  fetch.py           safe download of pages and photos, only public addresses (no Home Assistant imports)
  web_import.py      puts the import together: download, read (with the AI as fallback), posts and videos, store the photo
  ai_recipe.py       what the AI is asked and how its answer becomes a draft (no Home Assistant imports)
  ai_import.py       runs the AI Task for text, pictures, page text and translations
  language.py        language codes: recognising, comparing, naming (no Home Assistant imports)
  translation.py     the preferred language and the offer to translate a draft
  social.py          recognises links of social media, builds the embedding addresses, reads the text of a post from them (no Home Assistant imports)
  video.py           recognises YouTube links, builds the watch and thumbnail addresses, reads the description from a watch page (no Home Assistant imports)
  ai_video.py        lets Gemini watch a YouTube video (with its description) through the Google integration
  media_source.py    hands a stored picture to AI Task as an attachment
  images.py          photo checks and files (no Home Assistant imports)
  views.py           HTTP view that serves the photos
  shopping.py        sends the ingredients to the chosen to-do list, one item each
  ws_api.py          WebSocket commands used by the card
  diagnostics.py     the diagnostics download: numbers and flags, never recipes
  config_flow.py     one-step setup (single instance) and the settings form (language, shopping list, AI)
  ai_settings.py     which AI Task entity is chosen for which job (no Home Assistant imports)
  const.py           constants
  manifest.json      integration manifest
  translations/      en, de
  brand/             icon of the integration (shown by Home Assistant 2026.3 and newer)
  frontend/          the dashboard card (one JavaScript file, no build step)
tests/               unit tests and integration tests
scripts/             helper scripts for the checks (coverage per module)
docs/                documentation and its pictures
hacs.json            HACS metadata
```

GitHub runs the tests, `ruff`, the HACS action and hassfest on every pull request (see `.github/workflows`). Run the tests yourself:

```
pip install -r requirements_test.txt
pytest
```

Every module has to be covered by more than 95 % of its lines (the level the Home Assistant quality scale asks for; exactly 95 % is not enough). The check runs in CI, and you can run it yourself:

```
pytest --cov=custom_components.recipe_library --cov-report=json
python scripts/check_coverage.py
```

The tests run against three Home Assistant versions:

- **The version pinned in `requirements_test.txt`** is the main run, with lint and the coverage check.
- **The oldest supported version** is the one in `hacs.json`, installed from `requirements_test_min.txt` (`pip install -r requirements_test_min.txt`, then `python scripts/install_component_requirements.py frontend ai_task conversation todo media_source`). It blocks a pull request: a change that needs a newer Home Assistant than promised is found here. The job also checks that the installed version is the one in `hacs.json`. To raise the minimum, change `hacs.json`, `requirements_test_min.txt`, the README and `docs/requirements.md` together.
- **The newest version** runs once a week and on every change. It only warns and never blocks a pull request, so a change in Home Assistant is noticed early.

## Releasing

Before a release, check:

1. The checks of `main` are green: Tests, and Validate (the HACS action and hassfest). The newest-Home-Assistant job does not block, so look at its result yourself; if it fails, find out why before you release.
2. `version` in `custom_components/recipe_library/manifest.json` is the new version. The tag is `v` plus that version (`v1.2.3`), and the title of the release has no version number.
3. The release notes say what changes for users.

Then create the release from `main`.

The card is plain JavaScript without a build step or dependencies, edit `frontend/recipe-library-card.js` directly. User content is only ever inserted as text, never as HTML.

**Pull requests** are welcome. Please run `pytest` and `ruff check .` before you open one, and keep personal
details, entity names and secrets out of code, tests and documentation: the repository is public and meant to
work for everybody.
