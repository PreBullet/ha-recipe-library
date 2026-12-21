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
  ai_video.py        lets Gemini watch a YouTube video (with its description) through the Gemini API with the key of the user
  media_source.py    hands a stored picture to AI Task as an attachment
  images.py          photo checks and files (no Home Assistant imports)
  views.py           HTTP view that serves the photos (login or signed address needed)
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
tests/               unit tests and integration tests (tests/js: tests of the card logic, run with Node.js)
scripts/             helper scripts for the checks (coverage per module)
docs/                documentation and its pictures
hacs.json            HACS metadata
```

GitHub runs the tests, `ruff`, the HACS action and hassfest on every pull request (see `.github/workflows`). Run the tests yourself:

```
pip install -r requirements_test.txt
pytest
```

The logic of the card that does not need a browser (the signing of photo addresses) has tests that run with Node.js 20 or newer, no packages needed:

```
node --test tests/js/*.test.mjs
```

Every module has to be covered by more than 95 % of its lines (the level the Home Assistant quality scale asks for; exactly 95 % is not enough). The check runs in CI, and you can run it yourself:

```
pytest --cov=custom_components.recipe_library --cov-report=json
python scripts/check_coverage.py
```

The tests run against three Home Assistant versions:

- **The version pinned in `requirements_test.txt`** is the main run, with lint and the coverage check. It uses the community test package `pytest-homeassistant-custom-component`, like the next one.
- **The oldest supported version** is the one in `hacs.json`, installed from `requirements_test_min.txt` (`pip install -r requirements_test_min.txt`, then `python scripts/install_component_requirements.py frontend ai_task conversation todo media_source`). It blocks a pull request: a change that needs a newer Home Assistant than promised is found here. The job also checks that the installed version is the one in `hacs.json`. To raise the minimum, change `hacs.json`, `requirements_test_min.txt`, the README and `docs/requirements.md` together.
- **The newest version** runs once a week and on every change. It only warns and never blocks a pull request, so a change in Home Assistant is noticed early. It uses the official test package `pytest-homeassistant`, which exists only for the newest version and needs Python 3.14.2 or newer, and it is pinned to Python 3.14. To run it yourself in a Python 3.14 environment: `pip install pytest-homeassistant home-assistant-frontend PyTurboJPEG`, then `python scripts/install_component_requirements.py ai_task conversation todo media_source`, then once more with the library versions of Home Assistant itself: `pip install --constraint "$(python -c 'import homeassistant, pathlib; print(pathlib.Path(homeassistant.__file__).parent / "package_constraints.txt")')" pytest-homeassistant home-assistant-frontend PyTurboJPEG` (the package of Home Assistant only asks for newer libraries, and a newer one can break the tests, as `habluetooth` 10 did), then `pytest`. Do not install both test packages together.

`tests/ha_testing.py` finds out which of the two packages is installed, so the same tests run with both. Every test gets its own temporary configuration folder, and the run fails if a test writes into the shared configuration folder of the test package.

## Checking photos by hand

The unit tests cannot replace a look at a real Home Assistant. Before a release that touches photos, check in a browser (with the developer tools open on the *Network* tab):

1. Add a recipe with a photo. The photo shows in the list and in the recipe.
2. The requests to `/api/recipe_library/image/<name>` end in `?authSig=…`, answer `200` and carry `Cache-Control: private, no-store`. All photos of the list are signed with one `recipe_library/image/sign` message.
3. Open one of these addresses without the `authSig` part in a private window: the answer is `401`.
4. Restart Home Assistant while the dashboard stays open, wait until the card is connected again and open the list again: the photos show. At most one failed request per photo is allowed, never a loop.
5. Sign out and sign in as another user: the photos show, and the addresses of the first user are not used.

## Checking YouTube by hand

The tests simulate the Gemini API (`tests/google_fake.py`), no test needs a real key and none is ever stored in the repository or in CI. Before a release that touches the video import, check once with a real key of your own and a public video:

1. In the settings, save the key. Open the form again: the field is empty. Save without typing: the key is kept (a YouTube import still works).
2. Import a public cooking video: the draft opens with the recipe, the description note is empty if the video has a description, the thumbnail is the photo.
3. Import a private or removed video: the card says that the video could not be read.
4. Remove the key with the switch and import again: the card asks for a key.
5. Search the Home Assistant log for the key: it is not there.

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
