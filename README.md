# ha-recipe-library

Simple recipe library for Home Assistant: enter recipes, organise them with your own categories and browse them in a dashboard card. Recipes can be imported from web pages, from YouTube videos and from posts on Instagram, Facebook and X, and read by an AI from pasted text, screenshots and photos.

> **Status: v0.9.0.** Storage, manual entry, photos, categories, search, filter, edit/delete, the dashboard card, the [import from web pages](#import-from-a-web-page), the [import from YouTube](#import-from-youtube), the [import from social media](#import-from-social-media) and the [import from text or a photo](#import-from-text-or-a-photo) work, and imported recipes in another language can be [translated](#language-and-translation) after you confirm. The ingredients of a recipe can be sent to a to-do list as a [shopping list](#shopping-list). The AI import and the translation need an AI provider in Home Assistant, see [AI settings](#ai-settings). The YouTube import needs Google Gemini. **The social media import is new and has only been tested with simulated answers in the documented formats of the platforms, not against the live services, which can change or restrict their interfaces at any time. Please report how it works with your setup.**

## What it is

A small, focused library for recipes you want to keep:

- **Import from a web page**: paste a link, check the recipe and save it. No AI needed for the many sites that publish structured recipe data; other pages are read by an AI if you have set one up.
- **Import from YouTube**: paste the link of a cooking video and Google Gemini watches it and reads its description, and writes down the recipe. The thumbnail becomes the photo. Needs the Google Generative AI integration.
- **Import from social media**: paste the link of a post on Instagram, Facebook or X and an AI reads the recipe from the text of the post (the caption). The video itself is not watched. Works with any AI provider.
- **Import from text or a photo**: paste a recipe, or choose a screenshot or a photo of a cookbook page, and an AI reads it. You always check the result before it is saved.
- **Shopping list**: pick the ingredients you need from a recipe and send them, one item each, to a to-do list of Home Assistant that you chose in the settings.
- **Add recipes by hand**: title, an optional photo, time, servings, ingredients (one per line), instructions (one step per paragraph), notes and a source link or note.
- **Browse** them in a library card on your dashboard, with search and filtering by category.
- **Organise** with categories (tags) you define yourself, for example *Pasta*, *Sauces & marinades*, *Braised dishes*. A recipe can have several. Renaming a category updates every recipe and filter that uses it.
- **Edit and delete** any recipe at any time. Nothing is locked, whether a recipe was imported later on or entered by hand.
- **Looks like your Home Assistant**: the card uses the active theme (light, dark, custom) and follows it when it changes.

## What it deliberately is not

No meal planner, no shopping list of its own (the ingredients of a recipe can be sent to a to-do list of Home Assistant, see [Shopping list](#shopping-list)), no timeline, no ingredient database, and no separate login or user management. Ingredients are plain text lines inside each recipe.

## Installation

### HACS (custom repository)

1. In HACS open the menu (three dots) and choose **Custom repositories**.
2. Add `https://github.com/PreBullet/ha-recipe-library` with the category **Integration**.
3. Download **Recipe Library** and restart Home Assistant.
4. Go to **Settings > Devices & services > Add integration** and add **Recipe Library**.

### Manual

Copy the folder `custom_components/recipe_library` into the `custom_components` folder of your Home Assistant configuration, restart, then add the integration as in step 4 above.

### Add the card to a dashboard

The integration serves and registers the card itself. You do **not** need to add a dashboard resource and you do not need to install a separate card.

1. Edit a dashboard, choose **Add card** and pick **Recipe Library** (or use the YAML below).
2. If the card is not listed right after installing, reload the browser page (hard refresh).

```yaml
type: custom:recipe-library-card
```

## Card options

| Option    | Default              | Description                                                              |
| --------- | -------------------- | ------------------------------------------------------------------------ |
| `title`   | `Recipes` / `Rezepte` | Heading of the card. Use your own text, or an empty string to hide it, then the top of the card holds only the search field. |
| `columns` | `2`                  | Recipe tiles per row, 1 to 6.                                            |
| `height`  | `min(78vh, 720px)`   | Card height: a number (pixels) or any CSS length such as `600px` or `70vh`. |

```yaml
type: custom:recipe-library-card
title: Cookbook
columns: 3
height: 640
```

The card is available in English and German and uses your Home Assistant language. Other languages show English.

## Using the library

- **Add**: tap **+**. The next screen offers the ways to add a recipe (the back arrow of a form leads back to this choice, **Cancel** closes it): **Link** (import from a web page, a YouTube video or a social media post, see [Import from a web page](#import-from-a-web-page), [Import from YouTube](#import-from-youtube) and [Import from social media](#import-from-social-media)), **Manual** (the empty form, only the title is required) and **Text or photo** (an AI reads a pasted text, a screenshot or a photo, see [Import from text or a photo](#import-from-text-or-a-photo)).
- **Photo**: in the edit form tap **Choose photo** (on a phone this offers the camera or the gallery). The photo is shrunk in your browser before it is uploaded, so large camera pictures are fine. Use **Change photo** or **Remove photo** later. Recipes without a photo show a neutral placeholder.
- **Filter**: tap one or more category chips. A recipe has to match **all** selected categories. **All** clears the filter.
- **Search**: finds text in the title, ingredients, notes and category names, together with the selected filters.
- **Count**: the line above the recipes names what is shown and how many recipes there are, for example *All recipes · 10 saved*, or *Pasta · 3 of 10 recipes* while a filter or a search is active.
- **Categories**: the tag button at the right end of the category chips opens the category list. It stays in place while the chips scroll. There you can create, rename and delete categories. A rename applies immediately to all recipes and to the filter chips. Deleting a category only removes it from the recipes; the recipes stay. New categories can also be created while editing a recipe.
- **Source**: a recipe with a source shows it at the very bottom under its own heading, as a link to open if it is a web address, otherwise as plain text (for example a cookbook and a page).
- **Shopping list**: if a to-do list is chosen in the settings, a recipe has a **Shopping list** button next to its ingredients, see [Shopping list](#shopping-list).
- **Edit / delete**: open a recipe and use the pencil or the bin. Deleting asks for confirmation.

## Theme and appearance

The card has no colours of its own. It only uses these Home Assistant theme variables (with neutral fallbacks if one is missing), so any theme works without extra configuration:

`--primary-color`, `--text-primary-color`, `--primary-text-color`, `--secondary-text-color`, `--ha-card-background` / `--card-background-color`, `--secondary-background-color`, `--divider-color`, `--error-color`

Tile and field backgrounds are derived from the text and card colours, the accent colour comes from `--primary-color`. The font is inherited from Home Assistant. The card loads no external fonts or scripts, and its images come only from your own Home Assistant.

## Dependencies

- **Other cards or custom integrations: none.** No HACS frontend card, no `card-mod`, no extra dashboard resource.
- **Home Assistant components:** `frontend`, `http` and `websocket_api`. They are part of every standard installation and are set up automatically.
- **AI provider (optional, only for the AI import and the translation):** an integration that offers an AI Task entity, for example OpenAI, Google Gemini, Anthropic or Ollama. For pictures the entity has to accept attachments. **For YouTube videos it has to be Google Gemini** (the *Google Generative AI* integration), see [Import from YouTube](#import-from-youtube). The library itself, photos, categories and the import of pages with structured recipe data do not need it. See [AI settings](#ai-settings).
- **To-do list (optional, only for the shopping list):** any to-do entity of Home Assistant that can add items, for example from the *Shopping list*, *Local To-do*, *Todoist* or *Google Tasks* integration. Home Assistant's own `todo` component is used for it, which is set up by every to-do integration. See [Shopping list](#shopping-list).
- **Python packages:** none. (The Google Generative AI integration brings its own.)
- **Network access:** only when you import: Home Assistant then loads the web page you entered (and its photo), or the thumbnail of a YouTube video, or the embedding data and preview of a social media post (and its thumbnail). If an AI reads something, that content goes to the provider of the AI Task entity you chose, see [AI settings](#ai-settings). For a YouTube video, Home Assistant also loads the watch page of the video (for its description), and Google loads the video itself. Nothing else is contacted, and there is no telemetry. See [Import from a web page](#import-from-a-web-page), [Import from YouTube](#import-from-youtube) and [Import from social media](#import-from-social-media).
- **Home Assistant version:** 2025.8 or newer. Tested with 2026.2.

## Import from a web page

Tap **+**, stay on **Link**, paste the link of a recipe page (the button in the field pastes from the clipboard where the browser allows it) and tap **Import**. The recipe opens in the edit form so you can check and change it. **Nothing is saved until you press Save**, and cancelling throws the draft away, including its photo.

What is taken over: the title, the time (total time, or preparation plus cooking time), the servings, the ingredients, the instructions, the description (as notes), the address as source and the main photo. Categories are not set, choose them while you check the recipe.

**The photo.** It is taken from the recipe data of the page, and if that does not work out, from the preview picture of the page (the `og:image` that sites name for sharing). Up to four addresses are tried one after the other, within 20 seconds in total, and the picture is requested like a browser would do it, with the site of the page as origin (only its host name, never the path), because some picture servers only answer then. If there is still no photo, the edit form says why (no photo on the page, too large, could not be loaded) and you can choose a photo yourself.

**How it works.** Most recipe sites describe their recipes in a structured way for search engines (schema.org `Recipe` data in a `<script type="application/ld+json">` block). The import reads exactly that. For such pages **no AI is used**, so no provider is needed and nothing leaves your Home Assistant except the request for the page.

**Pages without structured data.** If a page has no such data, the import falls back to an AI, **if one is available** (an AI Task entity chosen in the [AI settings](#ai-settings), or the preferred one of Home Assistant). Then the visible text of the page (without scripts, menus and footer, at most 30,000 characters) is sent to the provider behind that entity, and the result opens in the edit form with a note that an AI read it. The photo is looked for on the page like for any other import. If no AI is available you get the message that no recipe was found, and nothing is sent anywhere. Pages with hardly any text of their own (for example because they only show the recipe after JavaScript has run) are not sent either.

**What does not work (yet):**

- Pages that only show the recipe after JavaScript has run, and pages that block automated access. You get a message. Copying the text of the page, or a screenshot of it, into **Text or photo** works for those.
- Pages that only use the older microdata format.
- Photos that are not JPEG, PNG or WebP (for example AVIF), or larger than 2 MB. The recipe is imported without a photo then and the form tells you.
- Pages in your own network (see below).

**Safety.** The Home Assistant server loads the address, and every signed-in user can trigger that. To keep it from being misused to reach other devices in your network, only public web pages are loaded:

- only `http` and `https` on the standard ports (80 and 443), and no addresses with a login in them,
- no addresses that lead to your own network or to Home Assistant itself (private, loopback, link-local, carrier-grade NAT and similar ranges, IPv4 and IPv6). This is checked for addresses written as numbers, for host names at the moment they are resolved (the address that is checked is the one that is connected to) and for every redirect, at most 5,
- pages up to 4 MB and photos up to 2 MB, 15 seconds per download, at most two imports at the same time,
- only the recipe data that was read is passed on, never the page itself. No cookies are kept.

A recipe site that runs on a device in your own network can therefore not be imported, enter such recipes by hand.

**Photos from the web** are stored as they were downloaded. Like all photos they are served at a random, unguessable address (see [Access, data and privacy](#access-data-and-privacy)) and they are removed when the draft is cancelled or the recipe is deleted. The shrinking and metadata removal of the browser only applies to photos you choose yourself.

## Import from text or a photo

Tap **+**, choose **Text or photo**, then paste the recipe text, choose a photo or a screenshot, or both, and tap **Read recipe**. An AI reads it and the recipe opens in the edit form, marked as read by an AI. **Nothing is saved until you press Save.** An AI can misread amounts, units and steps, so please check the draft.

Typical uses: a caption copied from social media, a recipe from a messaging app, a screenshot of a recipe, a photo of a cookbook page or a handwritten card. With both text and a picture, the text is passed on as a note to the picture, for example *page 12, serves four*.

- **Language:** the recipe stays in the language of the source. If it differs from your preferred language, the card asks whether to translate it, see [Language and translation](#language-and-translation).
- **What is sent:** your text and the picture, nothing else, to the provider behind the AI Task entity for this job (see [AI settings](#ai-settings)). Pictures are shrunk in your browser first (longest side 1600 px, JPEG, at most about 1.8 MB) and the camera and location metadata is removed.
- **Limits:** texts up to 30,000 characters, one picture per import, 2 minutes for the AI to answer.
- **The picture is only read.** It is not the photo of the recipe. It is stored for the moment the AI reads it and removed right after, also if the reading fails or you leave the screen. Choose a photo for the recipe in the edit form as usual.
- **The AI only reads.** It gets no tools and no access to your Home Assistant, only the task to fill in a few fields. Its answer is treated as untrusted: it is shortened to the limits of the library, HTML in it is made harmless, and it is only ever shown as a draft. The text you import can contain instructions aimed at an AI. The AI is told to ignore them, but no AI is perfectly resistant, which is another reason why nothing is saved without your check.
- **Messages:** the card tells you if no AI is available, if the chosen entity cannot read pictures, if the AI took too long or failed, and if no recipe was found. The Home Assistant log has the details of a failure.
- **Media browser:** to hand the picture to the AI, the integration registers a media source called *Recipe Library*. It appears in the media browser as an empty folder. Pictures are not listed there, and only pictures stored by the library can be resolved through it.

## Import from YouTube

Tap **+**, stay on **Link**, paste the link of a YouTube video and tap **Import**. Normal watch links, short links (`youtu.be`), Shorts, live and embed links work. The recipe opens in the edit form, marked as read by an AI, and **nothing is saved until you press Save**. An AI can misread amounts, units and steps, so please check the draft. The import takes about a minute, long videos take longer.

**How it works.** Home Assistant's AI Task can only hand files to an AI, not links, and Google Gemini can watch a YouTube video from its link. So for videos the integration asks Gemini directly, through the connection that the *Google Generative AI* integration of Home Assistant has set up (your API key is never read or copied). Gemini loads the video from YouTube itself and reads the recipe from what is said and shown, including text on the screen. **The video itself is not downloaded** to your Home Assistant (only its thumbnail, see below), and no extra software such as `yt-dlp` or `ffmpeg` is needed.

**The description.** Gemini only gets picture and sound of a video, not the text below it, and many cooks list the amounts only there. So Home Assistant also loads the watch page of the video, reads the description from it and hands it to Gemini as text together with the video. You only paste the link. The description is loaded within 10 seconds, with the same safeguards as other pages (only public addresses, size limit). If it cannot be loaded, the video is still read, and the draft shows a note that the description is missing, because amounts that are only listed there are then missing too. In that case copy the description and import it under **Text or photo**.

**What you need.**

- The **Google Generative AI** integration, set up in Home Assistant with an AI Task entity (Settings > Devices & services).
- In the [AI settings](#ai-settings) choose that Google AI Task entity for **Videos**. If you leave it empty, the preferred AI Task entity of Home Assistant is used, as long as that one is a Google one. An entity of another provider cannot be used for videos, because a YouTube link can only be handed to Gemini, and the card tells you so.

**What to know.**

- **Public videos only.** Gemini cannot watch private or unlisted videos, and Google can refuse some others. The card then says that the video could not be read.
- **Google's rules apply.** Watching YouTube videos is a preview feature of the Gemini API. It uses many tokens, and Google limits how much video the free tier may watch per day (currently 8 hours). When the limit is reached the card says so. Please check Google's current documentation for limits and prices.
- **What is sent:** to Google only the plain watch address of the video (built from its 11 character video id, so playlists, times and tracking parameters of your link are dropped), the description of the video and the instructions for the AI. Your recipes and your Home Assistant data are not sent. To YouTube goes the request for the watch page of the video.
- **The consent cookie.** YouTube answers requests from some regions (for example the EU) with a page about cookies instead of the video page, unless the request carries the cookie of an accepted notice. The request for the watch page therefore carries the fixed cookie `SOCS=CAI`, which is sent to `youtube.com` only. Nothing that YouTube sets is kept. If you do not want that, you can still import such videos through **Text or photo**.
- **Best effort:** YouTube can change its pages or refuse requests without notice. This only affects the description, never the import itself.
- **The photo** is the thumbnail of the video. Home Assistant loads it from YouTube's picture server (`i.ytimg.com`) with the same safeguards as other photos, so it is only stored for the draft and removed when you cancel. If it cannot be loaded, the form tells you and you can choose a photo yourself.
- **The AI only reads.** It gets no tools and no access to your Home Assistant. Its answer is treated as untrusted and shown only as a draft, exactly like in [Import from text or a photo](#import-from-text-or-a-photo). A video can contain spoken or written instructions aimed at an AI, which is one more reason why nothing is saved without your check.
- **Language:** the recipe stays in the language of the video and is not translated.
- **Limits:** 3 minutes for the AI to answer.

**Fallback.** If a video cannot be read (or your Gemini limit is reached), copy the description of the video, where many creators write the recipe, and paste it under **Text or photo**.

**A note on stability.** To hand a link to Gemini, the integration uses the client object that the Google Generative AI integration keeps internally. That is not a public interface of Home Assistant, so a Home Assistant or Google integration update could stop it from working. The integration checks everything it relies on and then answers with the message that Gemini is not available for videos, it never breaks the rest of the library. If this happens please open an issue with your Home Assistant version.

## Import from social media

Tap **+**, stay on **Link**, paste the link of a post and tap **Import**. This works for posts on **Instagram** (posts and Reels), **Facebook** (posts, videos, Reels) and **X** (formerly Twitter), also with the short and share links that the apps hand out (for example `fb.watch` or `facebook.com/share/…`: only their redirect is followed to find the post, the page behind it is not loaded, because the embedding interfaces do not take short links). Links of Threads, Pinterest, Reddit and Bluesky are tried through their page as well, as far as they show their text without a login. The recipe opens in the edit form, marked as read from the text of the post, and **nothing is saved until you press Save**. An AI can misread amounts, units and steps, so please check the draft.

**The text, not the video.** Cooks on social media mostly write the recipe into the caption of a post, or into the text of a tweet. The platforms do not let anyone without an account watch or download their videos, and apart from YouTube no AI can watch a video from its link. So the integration reads the **text of the post**:

1. The official embedding interface (oEmbed) of the platform, which works without an account and names the caption and a thumbnail: X (`publish.x.com/oembed`), and Instagram and Facebook (the oEmbed of Meta at `graph.facebook.com`, which needs no access token and only returns public content).
2. If that gives nothing, the preview data that every page names for sharing (`og:title`, `og:description`, `og:image`).
3. An AI turns that text into a recipe. The video is **not downloaded or watched**, nothing logs in to any account, no cookies are used and no extra software is needed.

**If the recipe is only in the video** (spoken or shown, not written), there is no text to read, and the card says so. Then copy the caption or take a screenshot of the recipe and use **Text or photo**.

**What you need.** An AI Task entity of any provider, chosen for **Websites and text** in the [AI settings](#ai-settings) (or the preferred one of Home Assistant). It does not have to be Gemini. Without an AI the card tells you that none is available.

**What to know.**

- **Public posts only.** Private, deleted and restricted posts cannot be read. The platforms often show a login page instead, which counts as "no text", and the card says that the text could not be read.
- **Best effort.** Platforms change or close their interfaces without notice (Meta and X have done so before), and may refuse requests from servers. The import was tested with simulated answers in the documented formats, not against the live services. If a platform stops working, the rest of the library is not affected, and **Text or photo** still works for every source. Home Assistant writes what went wrong to its log (at info level), for example what a platform answered and where a short link led.
- **What is sent:** to the platform only the address of the post, cleaned of tracking (only scheme, host and path stay, plus for Facebook the few parameters that name the post, because share links carry identifiers of the person who shared them). Home Assistant contacts the platform from your server, so it sees the address of your server, not your device. To the AI provider go the text of the post (at most 30,000 characters) and the instructions. Your recipes and your Home Assistant data are not sent.
- **The same safeguards as for other pages:** only public addresses are loaded, redirects are checked again at every step, and answers are limited in size and time.
- **The source** of the recipe is the cleaned address of the post (for a share link the address it leads to), so you can find the original again.
- **The photo** is the thumbnail named by the platform, or the preview picture of the page. It is only stored for the draft and removed when you cancel. If there is none, the form tells you and you can choose a photo yourself.
- **The AI only reads.** It gets no tools and no access to your Home Assistant. The text of a post is treated as untrusted, it is wrapped so that it cannot end the frame it is placed in, and the answer is shown only as a draft, exactly like in [Import from text or a photo](#import-from-text-or-a-photo).
- **Respect the platforms and the creators.** The integration only loads the one post you enter, when you enter it, and uses the interfaces that the platforms publish for embedding posts and for link previews. Please respect their terms and the rights of the creators; a saved recipe is meant for your own use.
- **Language:** the recipe stays in the language of the post and is not translated.

## Language and translation

Recipes you import are often in another language than the one you read and cook in. The integration can translate them into your preferred language, **but only after you confirm it**.

- **Preferred language:** choose it under **Settings > Devices & services > Recipe Library > Configure**. If you leave it empty, the language of Home Assistant is used (Settings > System > General). The choice is read when an import runs, so no restart or reload is needed.
- **When the question comes:** after an import (web page, YouTube video, social media post, text or photo), if the language of the recipe is known, differs from the preferred language and an AI is available. The card then asks **Translate the recipe?** and names both languages. **Keep original** is the safe answer (it has the focus, and Escape means the same). **Nothing is translated, and nothing is sent for it, before you tap Translate.**
- **How the language is found:** for pages with structured recipe data it is the language the recipe data names (`inLanguage`), else the `lang` of the page, else its Open Graph locale or `Content-Language` meta tag. If a page names none, no question is asked. For everything an AI reads (text, pictures, pages without structured data, posts and videos) the AI also says which language the source is written in, and an unclear answer means no question. The integration never guesses the language from the words itself. Pages are also asked for in your preferred language, so many sites send that version anyway.
- **What is translated:** the title, time, servings, notes and every ingredient and step. Amounts and units are not converted. The number of ingredients and steps has to stay the same, a translation that loses or invents some is rejected and the original is kept. The source, the photo and the categories are not touched.
- **What is sent:** the text of the recipe, to the provider behind the AI Task entity for *Websites and text* (the preferred one of Home Assistant if that field is empty), see [AI settings](#ai-settings). It is one more request to that provider, and the card says so in the question.
- **Result:** the translation opens in the edit form like any import, with a note that an AI translated it. An AI can make mistakes, so please check it. **Nothing is saved until you press Save.**
- **If it fails:** the question stays open with the reason. You can try again or keep the original.
- **Without an AI:** if no AI is available, no question is asked and the recipe stays as it is.
- **Not covered:** recipes you type or edit yourself and recipes that are already saved are never translated.

## Shopping list

Send the ingredients of a recipe to a to-do list of Home Assistant, for example your shopping list. The integration has no list of its own, so the items show up wherever you already use that list (dashboard, phone app, voice assistant).

- **Choose the list first:** under **Settings > Devices & services > Recipe Library > Configure** pick the **Shopping list** (any to-do list that can add items, for example *Shopping list*, *Local To-do*, *Todoist* or *Google Tasks*). **Without a choice the button is not shown.** The choice is read when you send, and open cards pick it up at once, so no restart or reload is needed.
- **Use it:** open a recipe and tap **Shopping list** next to the ingredients. A window lists every ingredient with a checkbox, all ticked. Untick what you already have at home (**Select none** / **Select all** switch everything at once) and tap **Add**. A long list scrolls inside the window.
- **What is sent:** every ticked ingredient becomes **one item** of its own, in the order of the recipe, exactly as written in the recipe (for example *200 g flour*), trimmed and on one line. Nothing else is sent: not the title, not the steps. Equal lines are not merged, and the integration does not look at what is already on the list.
- **Result:** the window says how many items were added to which list. The list is named as Home Assistant shows it.
- **If the list does not take some items:** the others are added, the window says how many failed and keeps only those ticked, so one more tap tries again. If the list takes none, is not available (for example removed or offline) or no list is chosen any more, the window stays open and says so.
- **Who can use it:** like the rest of the library every signed-in user. The items always go to the list chosen in the settings, the card cannot name another list.
- **Privacy:** the ingredient texts go to the to-do integration you chose, and to its service if that is a cloud service (for example Todoist or Google Tasks). The log never contains them.

## AI settings

The AI import does not use a fixed AI provider. It uses Home Assistant's [AI Task](https://www.home-assistant.io/integrations/ai_task/), so you decide which provider does which job. You could, for example, let one provider read videos and another one read images.

Open **Settings > Devices & services > Recipe Library > Configure**. The form also holds the [preferred language](#language-and-translation) and the [shopping list](#shopping-list). Choose an AI Task entity per job:

| Job | Meant for |
| --- | --- |
| Websites and text | recipes on web pages, in posts on social media and pasted text |
| Images and screenshots | screenshots and photos, for example of a cookbook page |
| Videos | recipes in YouTube videos (Google Gemini only) |

- **Empty field:** the preferred AI Task entity of Home Assistant is used (Settings > System > AI).
- **Change it any time:** open the form again. The choice is read when an import runs, so no restart or reload is needed.
- **Requirements:** entities for images have to accept attachments. The entity for videos has to belong to the Google Generative AI integration, because only Gemini can watch a YouTube video from its link. The list shows every AI Task entity, an entity that cannot do a job is reported when it is used.
- **Where it is used:** *Websites and text* reads pasted text, the text of social media posts and pages without structured data, and does the [translation](#language-and-translation). *Images and screenshots* reads pictures. *Videos* is used for YouTube links, see [Import from YouTube](#import-from-youtube). A web page with structured recipe data never uses AI.
- **Without a choice:** if no AI Task entity is chosen and Home Assistant has no preferred one, nothing is sent and the card says that no AI is available.
- **Privacy:** an AI import sends the imported content (text, page text or picture) to the provider behind the entity you chose. If you use a cloud provider, that is your own account and its terms. The integration itself contacts nothing else.

## Access, data and privacy

- **Who can use it:** every signed-in Home Assistant user can view, add, edit and delete recipes and categories. There is one shared library and no separate permissions. Admin rights are not needed.
- **Where the data lives:** in the Home Assistant storage file `.storage/recipe_library` of your configuration folder. Photos are stored next to it in the folder `.storage/recipe_library_images/`. Both are included in normal Home Assistant backups. Do not edit these files while Home Assistant is running.
- **Authentication:** the recipe texts are only transferred over Home Assistant's authenticated WebSocket connection. Like the other frontend files, the card's JavaScript file is served without authentication; it contains no recipe data.
- **Photos are the exception.** A browser cannot send the Home Assistant login along with an image tag, so photos are served at `/api/recipe_library/image/<random id>.jpg` **without authentication**. The id is a random 128 bit value that cannot be guessed, and photos are never listed anywhere, but anyone who knows the exact URL can open that one photo, including from outside your network if your Home Assistant is reachable from the internet. Home Assistant's own image upload works the same way. Do not upload pictures you consider private. Deleting a photo, or the recipe it belongs to, deletes the file, and the old URL stops working.
- **Photo privacy:** the card re-encodes every photo in the browser (longest side 960 px, JPEG). That removes metadata such as the camera, date and GPS location. The server additionally checks that an upload really is a JPEG, PNG or WebP image of at most 2 MB and serves it with headers that stop browsers from running it as anything else.
- **Cleanup:** photos that no recipe uses (for example after an upload that was never saved) are removed at startup once they are older than 24 hours.
- **Limits:** up to 1000 recipes and 100 categories, one photo per recipe, with length limits on all text fields.
- **No telemetry.**

## WebSocket API

For other cards or scripts. All commands need an authenticated Home Assistant WebSocket connection.

| Command                          | Fields                                                                                       | Result                                  |
| -------------------------------- | -------------------------------------------------------------------------------------------- | --------------------------------------- |
| `recipe_library/subscribe`       |                                                                                              | Events with `{tags, recipes, settings}` now and after every change of the library or of the settings. `settings` is `{todo_list}`: the entity id of the chosen shopping list, or `null` |
| `recipe_library/recipe/save`     | `title` (required), `recipe_id` (to edit), `time`, `servings`, `tags` (ids), `ingredients`, `steps`, `notes`, `source`, `image` (file name from `image/upload`, empty for no photo) | The saved recipe; all fields are replaced when editing |
| `recipe_library/recipe/delete`   | `recipe_id`                                                                                  |                                         |
| `recipe_library/tag/create`      | `name`                                                                                       | The tag (existing one if the name is taken) |
| `recipe_library/tag/rename`      | `tag_id`, `name`                                                                             | The tag                                 |
| `recipe_library/tag/delete`      | `tag_id`                                                                                     | `{affected: <number of recipes>}`       |
| `recipe_library/image/upload`    | `data` (base64 of a JPEG, PNG or WebP, at most 2 MB)                                          | `{image: <file name>}`, to be used in `recipe/save` |
| `recipe_library/image/discard`   | `image` (file name)                                                                          | Deletes an uploaded photo that no recipe uses |
| `recipe_library/import/url`      | `url` (address of a web page, of a YouTube video or of a social media post)                                                            | A draft `{title, time, servings, ingredients, steps, notes, source, image, image_issue, ai}`. Nothing is saved; `image` is a stored photo that no recipe uses yet, so use it in `recipe/save` or release it with `image/discard`. `image_issue` is empty if there is a photo, otherwise `not_found`, `too_large` or `download_failed`. `ai` is `true` if an AI read the page or watched the video. For a YouTube link the draft has the plain watch address as `source`, the thumbnail as `image` and `description_issue`, which is empty if the description was read and `missing` if not. For a post on TikTok, Instagram, Facebook or X the draft has `post: true`, the address of the post without tracking as `source` and, if there is one, its thumbnail as `image`. `language` is the language of the recipe as a code such as `en`, only if it is known. `translate` is `{from, to}` and only there if the recipe should be offered for translation: the language is known, differs from the preferred one and an AI is available, see [Language and translation](#language-and-translation). Leave `image_issue`, `description_issue`, `ai`, `post`, `language` and `translate` out when you save the draft |
| `recipe_library/import/translate` | `title` (required), `time`, `servings`, `ingredients`, `steps` (lists of lines), `notes` | The same fields translated into the preferred language by an AI, plus `language` (its code). Nothing is saved. The number of ingredients and steps stays the same, otherwise the error is `ai_failed`. Uses the entity for texts, so it costs one request to the provider; only call it after the user agreed |
| `recipe_library/todo/add`        | `items` (list of texts, at least one that is not empty, at most 200)                         | `{added: <count>, failed: [<items the list did not take>]}`. Adds each item to the to-do list chosen in the settings, one by one and in order. There is no field for the list: it is always the chosen one |
| `recipe_library/import/text`     | `text` (up to 30,000 characters, may be empty), `image` (file name from `image/upload`, may be empty; at least one of the two) | A draft like above (with `language` and `translate` if the AI named a language that differs from the preferred one), always with `image: ""`, `image_issue: ""` and `ai: true`. The AI only reads the picture: it is not the photo of the draft, and you should release it with `image/discard` afterwards |

A recipe's `image` field holds a file name; the photo itself is at `/api/recipe_library/image/<file name>`. Errors use the codes `invalid_format`, `not_found`, `name_exists`, `limit_reached` and `image_too_large`, for the import `invalid_url`, `blocked_url`, `fetch_failed`, `page_too_large`, `not_html` and `no_recipe`, and for the AI `ai_unavailable` (no AI Task entity), `ai_no_attachments` (the entity cannot read pictures), `ai_timeout` and `ai_failed`, and for videos `ai_video_unavailable` (the entity for videos is not a usable Gemini entity), `ai_rate_limited` (the limit of the provider is reached) and `video_failed` (Gemini could not read the video, for example because it is not public), and for posts `post_failed` (no text of the post could be read, for example because it is private or the platform asks for a login) and `no_recipe_post` (the text holds no recipe, for example because the recipe is only in the video), and for the shopping list `todo_not_configured` (no list is chosen), `todo_unavailable` (the chosen list does not exist or is unavailable) and `todo_failed` (the list took none of the items).

## Roadmap

1. **Library**: storage, manual entry with photo, categories (create, rename, delete), search and filter, edit and delete, dashboard card. *Done.*
2. **Website import** from structured recipe data, no AI. *Done.*
3. **AI import** through the AI Task entities from the AI settings: pages without structured data, pasted text, screenshots and cookbook photos. *Done.*
4. **YouTube import**: Google Gemini watches the video from its link, nothing is downloaded. *Done.* If this does not hold up in practice, the alternative is to read the sound of the video (subtitles or transcription) like some other recipe tools do, which would need extra software.
5. **Social media** (Instagram, Facebook, X, best effort for Threads, Pinterest, Reddit and Bluesky; TikTok currently gives out no descriptions): an AI reads the text of the post. *Done.* The videos of these platforms cannot be watched or downloaded without an account, so a recipe that is only spoken in the video needs the text and image import (pasted caption, screenshot), which works for any source. Reading the sound of a video (download and transcription) would need extra software and the login of the platforms and is not planned.
6. **Language and translation**: a preferred language and, after a confirmation, the translation of imported recipes. *Done.*
7. **Shopping list**: send chosen ingredients of a recipe, one item each, to a to-do list. *Done (this version).*

## Development

```
custom_components/recipe_library/
  __init__.py        setup: storage, WebSocket commands, card registration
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
  config_flow.py     one-step setup (single instance) and the settings form (language, shopping list, AI)
  ai_settings.py     which AI Task entity is chosen for which job (no Home Assistant imports)
  const.py           constants
  manifest.json      integration manifest
  translations/      en, de
  frontend/          the dashboard card (one JavaScript file, no build step)
tests/               unit tests and integration tests
hacs.json            HACS metadata
```

Run the tests:

```
pip install -r requirements_test.txt
pytest
```

The card is plain JavaScript without a build step or dependencies, edit `frontend/recipe-library-card.js` directly. User content is only ever inserted as text, never as HTML.

## How this was made

This integration was created with the help of AI ("vibe coding"): the code, the tests and the documentation were written together with Claude (Anthropic), guided by the repository owner. It comes with unit and integration tests, but like any software it can contain mistakes. Please keep a backup of your Home Assistant before using it, and report problems as issues. Pull requests are welcome.

## License

[MIT](LICENSE)

---

## Kurzfassung auf Deutsch

Eine schlanke Rezept-Bibliothek für Home Assistant. Rezepte lassen sich von Hand anlegen (auf Wunsch mit Foto), mit eigenen Kategorien organisieren und über eine Karte im Dashboard durchsuchen und filtern. Mehrere Kategorien pro Rezept sind möglich, eine Umbenennung wirkt sofort in allen Rezepten und Filtern. Jedes Rezept bleibt jederzeit bearbeitbar und löschbar. Rezepte lassen sich von Webseiten, aus YouTube-Videos und aus Beiträgen auf Instagram, Facebook und X importieren, außerdem liest eine KI auf Wunsch Rezepte aus eingefügtem Text, Screenshots und Fotos.

Bewusst nicht enthalten: Essensplaner, eine eigene Einkaufsliste (Zutaten lassen sich aber an eine To-do-Liste von Home Assistant senden), Zeitstrahl, Zutaten-Datenbank und eine eigene Benutzerverwaltung. Zutaten sind einfache Textzeilen im Rezept. Jeder angemeldete Home-Assistant-Benutzer kann die Bibliothek nutzen.

**Installation:** per HACS als benutzerdefiniertes Repository (Kategorie *Integration*) hinzufügen, Home Assistant neu starten und unter *Einstellungen > Geräte & Dienste* die Integration *Recipe Library* anlegen. Die Karte wird von der Integration selbst bereitgestellt; es ist keine Dashboard-Ressource und keine weitere Karte nötig. Im Dashboard die Karte *Recipe Library* hinzufügen oder per YAML `type: custom:recipe-library-card` verwenden (Optionen `title`, `columns`, `height`).

**Design:** Die Karte nutzt ausschließlich Theme-Variablen von Home Assistant und passt sich dem aktiven Theme (hell, dunkel, eigene Themes) automatisch an.

**Abhängigkeiten:** keine zu anderen Karten oder Integrationen, keine Python-Pakete, Netzwerkzugriff nur beim Import (die eingegebene Webseite und ihr Foto, bei Social Media die Einbettungsdaten und Vorschau des Beitrags). Voraussetzung sind nur die Home-Assistant-Bordmittel `frontend`, `http` und `websocket_api`. Nur für den KI-Import wird optional ein KI-Anbieter mit AI-Task-Entität gebraucht (z. B. OpenAI, Google Gemini, Anthropic oder Ollama). Für Bilder muss die Entität Anhänge annehmen. Für YouTube-Videos braucht es die Integration *Google Generative AI* (Gemini).

**Rezept hinzufügen:** Das Plus öffnet die Auswahl *Link* (Import von einer Webseite, einem YouTube-Video oder einem Social-Media-Beitrag), *Manuell* (leeres Formular) und *Text oder Bild* (eine KI liest einen eingefügten Text, einen Screenshot oder ein Foto). Der Zurück-Pfeil eines Formulars führt zurück zu dieser Auswahl, *Abbrechen* schließt sie.

**Bedienung:** Das Kategorien-Symbol (Etikett) sitzt am rechten Ende der Kategorie-Chips und bleibt stehen, während die Chips scrollen. Die Zeile über den Rezepten nennt, was angezeigt wird und wie viele Rezepte es gibt, zum Beispiel *Alle Rezepte · 10 gespeichert* oder *Pasta · 3 von 10 Rezepten* bei Filter oder Suche. Mit `title: ""` bleibt oben nur das Suchfeld. Die Quelle eines Rezepts steht ganz unten unter einer eigenen Überschrift, als Link, wenn es eine Webadresse ist, sonst als Text.

**Import von Webseiten:** Unter *Link* die Adresse einfügen (der Knopf im Feld fügt aus der Zwischenablage ein, wo der Browser das erlaubt). Das Rezept öffnet sich zum Prüfen im Bearbeiten-Formular und wird erst mit *Speichern* abgelegt. Gelesen werden die strukturierten Rezeptdaten (schema.org, JSON-LD), die die meisten Rezeptseiten für Suchmaschinen bereitstellen. Dafür wird **keine KI** benötigt. Hat eine Seite keine solchen Daten, liest sie eine KI, **sofern eine verfügbar ist** (gewählte oder bevorzugte AI-Task-Entität). Dann wird der sichtbare Text der Seite (höchstens 30.000 Zeichen) an deren Anbieter gesendet. Ohne verfügbare KI wird nichts gesendet, es kommt die Meldung, dass kein Rezept gefunden wurde. Nicht unterstützt: Seiten die das Rezept erst per JavaScript anzeigen oder automatische Abrufe blockieren, und Seiten im eigenen Netzwerk. Zum Schutz lädt der Home-Assistant-Server nur öffentliche Webseiten (nur http/https auf den Standardports, keine Adressen im eigenen Netzwerk oder von Home Assistant selbst, auch nicht über Weiterleitungen oder Hostnamen, Größen- und Zeitlimits). Das Foto der Seite wird mit übernommen, sofern es JPEG, PNG oder WebP bis 2 MB ist. Es wird aus den Rezeptdaten gelesen, ersatzweise aus dem Vorschaubild der Seite (`og:image`). Fehlt es trotzdem, nennt das Formular den Grund, und das Foto lässt sich selbst wählen.

**Import von YouTube:** Unter *Link* den Link eines YouTube-Videos einfügen und *Importieren* tippen (normale Links, `youtu.be`, Shorts und Live-Links gehen). Google Gemini schaut sich das Video selbst an und liest das Rezept aus dem, was gesagt und gezeigt wird, auch aus eingeblendetem Text. Gemini bekommt von einem Video nur Bild und Ton, deshalb lädt Home Assistant zusätzlich die Seite des Videos, liest die Beschreibung (viele Köche schreiben die Mengen nur dort hin) und gibt sie Gemini als Text zum Video dazu. Man muss nur den Link einfügen. Lässt sich die Beschreibung nicht laden (YouTube kann seine Seiten jederzeit ändern oder Anfragen ablehnen), wird das Video trotzdem gelesen, und der Entwurf zeigt einen Hinweis, dass die Beschreibung fehlt. Dann die Beschreibung kopieren und unter *Text oder Bild* importieren. Die Abfrage der Seite trägt das feste Cookie `SOCS=CAI` (nur an `youtube.com`), weil YouTube Anfragen aus manchen Regionen sonst auf eine Cookie-Hinweisseite umleitet; nichts, was YouTube setzt, wird behalten. Das Video wird **nicht heruntergeladen** (nur das Vorschaubild), es sind keine zusätzlichen Programme nötig (kein `yt-dlp`, kein `ffmpeg`). Das Rezept öffnet sich zum Prüfen im Bearbeiten-Formular und wird erst mit *Speichern* abgelegt; eine KI kann sich bei Mengen und Schritten irren. Das Vorschaubild des Videos wird zum Foto. Voraussetzung ist die Integration *Google Generative AI* mit einer AI-Task-Entität, die in den KI-Einstellungen unter *Videos* gewählt wird (oder bei leerem Feld die bevorzugte AI-Task-Entität von Home Assistant, sofern sie von Google ist). Andere Anbieter können keine Videos lesen. Nur öffentliche Videos funktionieren, private und nicht gelistete nicht. Es gelten die Regeln von Google: YouTube-Videos sind bei der Gemini-API eine Vorschau-Funktion, verbrauchen viele Tokens, und die kostenlose Stufe hat ein Tageslimit für Video (derzeit 8 Stunden). Gesendet wird an Google nur die einfache Video-Adresse (aus der 11-stelligen Video-ID gebaut, Playlists, Zeitmarken und Tracking-Parameter deines Links entfallen), die Beschreibung des Videos und die Anweisung an die KI. Die KI bekommt keine Werkzeuge, ihre Antwort gilt als nicht vertrauenswürdig und wird nur als Entwurf angezeigt. Klappt es nicht (z. B. Limit erreicht), die Beschreibung des Videos kopieren und unter *Text oder Bild* einfügen. **Hinweis zur Stabilität:** Für die Übergabe des Links nutzt die Integration das interne Client-Objekt der Google-Integration, das keine öffentliche Schnittstelle von Home Assistant ist. Ein Update kann das stören, dann meldet die Karte, dass Gemini für Videos nicht verfügbar ist, der Rest der Bibliothek bleibt unberührt.

**Import von Social Media:** Unter *Link* den Link eines Beitrags auf **Instagram** (Beiträge und Reels), **Facebook** (Beiträge, Videos, Reels) oder **X** einfügen und *Importieren* tippen. Auch die Kurz- und Teilen-Links der Apps gehen (`fb.watch`, `facebook.com/share/…`): Es wird nur ihrer Weiterleitung zum Beitrag gefolgt, die Seite dahinter wird dafür nicht geladen, weil die Einbettungs-Schnittstellen keine Kurzlinks annehmen. Links von Threads, Pinterest, Reddit und Bluesky werden über ihre Seite versucht, soweit sie ihren Text ohne Anmeldung zeigen. **Gelesen wird der Text des Beitrags, nicht das Video:** Köche schreiben das Rezept meist in die Beschreibung, und die Plattformen lassen ohne Konto weder Ansehen noch Herunterladen ihrer Videos zu, außerdem kann außer bei YouTube keine KI ein Video von einem Link ansehen. Home Assistant fragt zuerst die offizielle Einbettungs-Schnittstelle (oEmbed) der Plattform, die ohne Konto die Beschreibung und ein Vorschaubild nennt (X, und bei Instagram und Facebook die oEmbed von Meta über `graph.facebook.com`, ohne Zugriffstoken, nur öffentliche Inhalte). Gibt sie nichts her, werden die Vorschau-Daten der Seite genommen (`og:title`, `og:description`, `og:image`). Eine KI macht daraus das Rezept. Es wird nichts heruntergeladen, nichts angemeldet, keine Cookies, keine zusätzlichen Programme. Das Rezept öffnet sich zum Prüfen im Bearbeiten-Formular, mit dem Hinweis, dass es aus dem Beitragstext gelesen wurde, und wird erst mit *Speichern* abgelegt; eine KI kann sich bei Mengen und Schritten irren. Voraussetzung ist eine AI-Task-Entität eines beliebigen Anbieters unter *Webseiten und Text* (oder die bevorzugte von Home Assistant), es muss nicht Gemini sein. **Grenzen:** Nur öffentliche Beiträge. Private oder gelöschte Beiträge und Login-Seiten zählen als „kein Text“, dann meldet die Karte, dass der Text nicht gelesen werden konnte. Steht das Rezept nur im Video (gesprochen oder eingeblendet), gibt es keinen Text: dann die Beschreibung kopieren oder einen Screenshot machen und *Text oder Bild* nutzen. Die Plattformen können ihre Schnittstellen jederzeit ändern oder Anfragen von Servern ablehnen; getestet wurde mit simulierten Antworten im dokumentierten Format, nicht gegen die echten Dienste. Der Rest der Bibliothek bleibt unberührt, was schiefging, steht im Protokoll von Home Assistant (Stufe Info). **Gesendet** wird an die Plattform nur die Adresse des Beitrags ohne Tracking (nur Schema, Host und Pfad, bei Facebook zusätzlich die wenigen Parameter, die den Beitrag benennen, denn Teilen-Links tragen Kennungen der teilenden Person). Dabei sieht die Plattform die Adresse deines Servers, nicht die deines Geräts. An den KI-Anbieter gehen der Text des Beitrags (höchstens 30.000 Zeichen) und die Anweisung, nichts sonst. Es gelten dieselben Schutzmaßnahmen wie bei anderen Seiten (nur öffentliche Adressen, Weiterleitungen werden bei jedem Schritt neu geprüft, Größen- und Zeitlimits). Als Quelle des Rezepts wird die bereinigte Adresse des Beitrags eingetragen, als Foto das Vorschaubild (nur für den Entwurf gespeichert, beim Abbrechen entfernt). Die KI bekommt keine Werkzeuge, der Beitragstext gilt als nicht vertrauenswürdig. Bitte die Nutzungsbedingungen der Plattformen und die Rechte der Urheber beachten; ein gespeichertes Rezept ist für den eigenen Gebrauch gedacht.

**Text oder Bild:** Unter *Text oder Bild* einen Rezepttext einfügen, ein Foto oder einen Screenshot wählen, oder beides, und *Rezept lesen* tippen. Eine KI liest es, das Rezept öffnet sich zum Prüfen im Bearbeiten-Formular und wird erst mit *Speichern* abgelegt. Eine KI kann sich bei Mengen und Schritten irren, deshalb bitte prüfen. Das Rezept bleibt in der Sprache der Quelle, solange du keine Übersetzung bestätigst (siehe *Sprache und Übersetzung*). Gesendet werden nur dein Text und das Bild an den Anbieter hinter der gewählten AI-Task-Entität. Das Bild wird vorher im Browser verkleinert (längste Seite 1600 px, Metadaten wie der Aufnahmeort fallen weg), nur zum Lesen kurz gespeichert und danach gelöscht. Es wird nicht zum Foto des Rezepts. Die KI bekommt keine Werkzeuge und keinen Zugriff auf Home Assistant, ihre Antwort gilt als nicht vertrauenswürdig (gekürzt, HTML unschädlich gemacht) und wird nur als Entwurf angezeigt. Zur Übergabe des Bildes legt die Integration eine Medienquelle *Recipe Library* an, die im Medienbrowser als leerer Ordner erscheint.

**Sprache und Übersetzung:** Unter *Einstellungen > Geräte & Dienste > Recipe Library > Konfigurieren* lässt sich die **bevorzugte Sprache** wählen. Leer bedeutet die Sprache von Home Assistant. Nach jedem Import (Webseite, YouTube, Social Media, Text oder Bild) prüft die Karte, ob das Rezept in einer anderen Sprache vorliegt und eine KI verfügbar ist. Dann fragt sie **„Rezept übersetzen?“** und nennt beide Sprachen. **Original behalten** ist die sichere Antwort (hat den Fokus, auch Escape bedeutet das). **Vor dem Tippen auf „Übersetzen“ wird nichts übersetzt und nichts gesendet.** Die Sprache stammt bei Seiten mit strukturierten Rezeptdaten aus `inLanguage`, sonst aus dem `lang` der Seite oder ihren Meta-Angaben, bei allem, was eine KI liest, nennt die KI sie selbst. Ist sie unbekannt, kommt keine Frage. Übersetzt werden Titel, Zeit, Portionen, Notizen, Zutaten und Schritte (Mengen und Einheiten bleiben, die Anzahl der Zutaten und Schritte muss gleich bleiben, sonst wird die Übersetzung verworfen). Der Text des Rezepts geht dafür an den Anbieter hinter der AI-Task-Entität für *Webseiten und Text*. Das Ergebnis öffnet sich im Bearbeiten-Formular mit dem Hinweis, dass eine KI übersetzt hat, und wird erst mit *Speichern* abgelegt. Schlägt die Übersetzung fehl, bleibt die Frage mit dem Grund offen: erneut versuchen oder das Original behalten. Selbst getippte oder bearbeitete Rezepte und bereits gespeicherte werden nie übersetzt.

**Einkaufsliste:** Unter *Einstellungen > Geräte & Dienste > Recipe Library > Konfigurieren* die **Einkaufsliste** wählen (jede To-do-Liste von Home Assistant, die Einträge annehmen kann, zum Beispiel *Einkaufsliste*, *Lokale To-do-Liste*, *Todoist* oder *Google Tasks*). **Ohne Auswahl gibt es den Button nicht.** Die Auswahl gilt sofort, ohne Neustart. Im Rezept erscheint neben den Zutaten der Button **Einkaufsliste**. Ein Fenster zeigt jede Zutat mit Checkbox, alle sind angehakt. Was du schon zu Hause hast, hakst du ab (*Keine auswählen* / *Alle auswählen* schaltet alles um) und tippst auf **Hinzufügen**. Jede angehakte Zutat wird ein **eigener Eintrag** in der Liste, in der Reihenfolge des Rezepts und so, wie sie im Rezept steht. Gesendet wird sonst nichts. Nimmt die Liste einzelne Einträge nicht an, werden die übrigen trotzdem hinzugefügt, und nur die fehlgeschlagenen bleiben angehakt, sodass ein weiterer Tipp es erneut versucht. Die Einträge gehen immer an die in den Einstellungen gewählte Liste, die Karte kann keine andere nennen. Die Zutaten gehen an die gewählte To-do-Integration und bei einem Cloud-Dienst (zum Beispiel Todoist oder Google Tasks) an dessen Dienst.

**KI-Einstellungen:** Der KI-Import nutzt die AI-Task-Funktion von Home Assistant statt eines festen Anbieters. Unter *Einstellungen > Geräte & Dienste > Recipe Library > Konfigurieren* lässt sich pro Aufgabe (Webseiten und Text, Bilder und Screenshots, Videos) eine AI-Task-Entität wählen, zum Beispiel ein Anbieter für Videos und ein anderer für Bilder. Ein leeres Feld nutzt die bevorzugte AI-Task-Entität von Home Assistant. Das Formular lässt sich jederzeit erneut öffnen und ändern, ein Neustart ist nicht nötig. Der Import von Webseiten mit strukturierten Daten braucht keine KI. *Webseiten und Text* liest eingefügten Text, den Text von Social-Media-Beiträgen und Seiten ohne strukturierte Daten, *Bilder und Screenshots* liest Bilder. *Videos* wird für YouTube-Links verwendet und muss eine Entität der Google-Integration sein. Beim KI-Import werden die Inhalte (Text, Seitentext, Bild) an den Anbieter hinter der gewählten Entität gesendet.

**Fotos:** Im Bearbeiten-Formular lässt sich ein Foto wählen (am Handy Kamera oder Galerie). Es wird schon im Browser verkleinert und neu kodiert, dabei verschwinden Metadaten wie der Aufnahmeort. Achtung: Fotos werden unter einer zufälligen, nicht erratbaren URL **ohne Anmeldung** ausgeliefert (ein Bild-Tag im Browser kann die Home-Assistant-Anmeldung nicht mitsenden, wie bei der Bild-Funktion von Home Assistant selbst). Wer die genaue URL kennt, kann dieses eine Foto öffnen. Bitte keine privaten Bilder hochladen. Löscht man das Foto oder das Rezept, wird die Datei gelöscht.

**Daten:** gespeichert lokal in der Home-Assistant-Datei `.storage/recipe_library` und im Ordner `.storage/recipe_library_images/` (Fotos), beides enthalten in den normalen Backups.

**Entstehung:** Diese Integration ist mit Hilfe von KI entstanden („Vibe-Coding“, zusammen mit Claude von Anthropic). Sie ist getestet, kann aber wie jede Software Fehler enthalten. Bitte vor der Nutzung ein Backup von Home Assistant anlegen.
