# Frontend

`recipe-library-card.js` is the dashboard card (`custom:recipe-library-card`): one
self-contained ES module without a build step or dependencies.

The integration serves this file under `/recipe_library/recipe-library-card.js`
and registers it with the Home Assistant frontend (with the integration version
as a cache-busting query), so no separate card repository and no manual
dashboard resource are needed.

Notes for changes:

- Styling uses only Home Assistant theme variables (see the README), no fixed
  colours, so the card follows the active theme.
- User content is inserted as text only (`textContent`), never as HTML. Links
  are only created for `http`/`https` URLs.
- Photos: the card shrinks a chosen picture on a canvas (longest side 960 px,
  JPEG, EXIF dropped, orientation applied) and uploads it with
  `recipe_library/image/upload`. The returned file name goes into
  `recipe/save`. A photo that is replaced, removed or not saved is released
  again by the card (`image/discard`) or by the server. Photos are only served to signed-in users, so the card asks
  for signed paths with `recipe_library/image/sign` (`PhotoSigner`: one call for
  all photos that are needed at the same moment, kept in memory only, renewed
  shortly before they expire, cleared when the connection is back). If the
  browser cannot load a photo, it is signed once more; if that fails, or there
  is no signature, the photo is left out. There is never an address without a
  signature. Paths are only asked for names that match the stored file name
  pattern and are made absolute with `hass.hassUrl`. The logic without DOM is
  tested in `tests/js` (`node --test tests/js/*.test.mjs`).
- Add view: the **+** button opens it (view `add`) with the ways to add a recipe:
  Link (the import, the default), Text or photo (the AI import) and Manual
  (opens the empty form with `_startEdit(null)`). The ways are locked while an
  import runs.
- Import: the add view sends the address with `recipe_library/import/url` and
  opens the returned draft in the edit form with `_startEdit(draft, { imported: true })`.
  YouTube links go through the same command (`isVideoLink` only decides the busy
  label, the sparkle icon, the note under the field and the wording of the error
  messages; the server recognises the link itself). The draft then has `ai: true`
  and the video thumbnail as its stored photo. If `description_issue` is set (the
  description of the video could not be loaded) the edit form shows a second note
  with the fallback (copy the description into Text or photo). The card never
  sends `description_issue` back to `recipe/save`.
  Links to posts on social media (`isPostLink`, again only for labels and notes)
  use the same command. The draft then has `post: true`, which makes the edit form
  show the note "read from the text of the post, not from the video" instead of
  the general AI note. The errors `post_failed` (nothing could be read) and
  `no_recipe_post` (the text holds no recipe) tell the person to use Text or
  photo. `post` is, like `ai`, never sent back to `recipe/save`.
  The draft's photo is already stored on the server, so leaving the form or the
  add view (also while it still loads) releases it with `image/discard`. If the
  draft has no photo, `image_issue` tells the form which hint to show.
- AI import (Text or photo): a chosen picture is shrunk on a canvas (longest
  side 1600 px, JPEG, EXIF dropped), uploaded with `image/upload` and passed with
  the text to `recipe_library/import/text`. The picture is only read, so it is
  always released with `image/discard` afterwards (also on errors and when the
  view is left meanwhile) and never becomes the photo of the draft. A draft with
  `ai: true` shows the note that an AI read it. The card never sends `ai` or
  `image_issue` back to `recipe/save`.
- The card talks to the integration through the WebSocket commands in
  `../ws_api.py`. A change is announced to subscribers before the answer to the
  request arrives, so the data is already current when a request returns.
