<p align="center">
  <img src="https://raw.githubusercontent.com/PreBullet/ha-recipe-library/main/docs/images/banner.jpg" alt="Recipe Library: your own recipe book for Home Assistant" width="100%">
</p>

<p align="center">
  <a href="https://github.com/PreBullet/ha-recipe-library/releases"><img alt="Latest release" src="https://img.shields.io/github/v/release/PreBullet/ha-recipe-library?color=F46A2E"></a>
  <a href="https://github.com/PreBullet/ha-recipe-library/blob/main/LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-F46A2E"></a>
  <a href="https://hacs.xyz"><img alt="HACS custom repository" src="https://img.shields.io/badge/HACS-custom-F46A2E"></a>
  <img alt="Home Assistant 2025.8 or newer" src="https://img.shields.io/badge/Home%20Assistant-2025.8%2B-F46A2E">
  <a href="https://github.com/PreBullet/ha-recipe-library/actions/workflows/validate.yml"><img alt="Validate: HACS and hassfest" src="https://github.com/PreBullet/ha-recipe-library/actions/workflows/validate.yml/badge.svg"></a>
  <a href="https://github.com/PreBullet/ha-recipe-library/actions/workflows/tests.yml"><img alt="Tests" src="https://github.com/PreBullet/ha-recipe-library/actions/workflows/tests.yml/badge.svg"></a>
</p>

**Recipe Library** is a simple recipe book for Home Assistant. Keep your recipes, sort them with your own categories and browse them in a card on your dashboard, with a photo for every recipe. Add recipes by hand or import them from web pages, YouTube videos and social media posts. An AI of your choice can also read pasted text, screenshots and photos of cookbook pages. Send the ingredients of a recipe to your shopping list with a tap.

It does one thing well: no login, no meal planner, no ingredient database. The card looks like the rest of your dashboard because it follows your Home Assistant theme.

[![Open your Home Assistant instance and open this repository in HACS.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=PreBullet&repository=ha-recipe-library&category=integration)

🇩🇪 [Deutsche Kurzfassung](https://github.com/PreBullet/ha-recipe-library/blob/main/docs/de.md)

## A look at the card

<p align="center">
  <img src="https://raw.githubusercontent.com/PreBullet/ha-recipe-library/main/docs/images/library-light.jpg" alt="The library card in a light theme: categories, search and recipe tiles with photos" width="720">
</p>

<table>
  <tr>
    <td align="center" width="25%"><img src="https://raw.githubusercontent.com/PreBullet/ha-recipe-library/main/docs/images/recipe.jpg" alt="A recipe with photo, time, servings, category and ingredients"><br><sub><b>Recipes</b><br>photo, time, servings, ingredients and steps</sub></td>
    <td align="center" width="25%"><img src="https://raw.githubusercontent.com/PreBullet/ha-recipe-library/main/docs/images/shopping-list.jpg" alt="The shopping list window with a checkbox for every ingredient"><br><sub><b>Shopping list</b><br>send the ingredients you need to a to-do list</sub></td>
    <td align="center" width="25%"><img src="https://raw.githubusercontent.com/PreBullet/ha-recipe-library/main/docs/images/categories-filter.jpg" alt="The library filtered by the category Vegetarian"><br><sub><b>Categories</b><br>your own tags, several per recipe</sub></td>
    <td align="center" width="25%"><img src="https://raw.githubusercontent.com/PreBullet/ha-recipe-library/main/docs/images/import-review.jpg" alt="An imported recipe, translated and ready to be checked"><br><sub><b>Import and translate</b><br>check every recipe before it is saved</sub></td>
  </tr>
</table>

<p align="center">
  <img src="https://raw.githubusercontent.com/PreBullet/ha-recipe-library/main/docs/images/themes.jpg" alt="The same card in a light, a dark and a green Home Assistant theme" width="720"><br>
  <sub>The card has no colours of its own: it follows your Home Assistant theme, light, dark or custom.</sub>
</p>

<sub>The screenshots show demo recipes; the dish pictures are drawn illustrations.</sub>

## What you can do

| | |
| --- | --- |
| **Collect recipes** | Add them by hand with photo, time, servings, ingredients, steps, notes and a source. Edit or delete any recipe at any time. → [Using the library](https://github.com/PreBullet/ha-recipe-library/blob/main/docs/usage.md) |
| **Import from the web** | Paste the link of a recipe page. Most recipe sites work without any AI. → [Import from a web page](https://github.com/PreBullet/ha-recipe-library/blob/main/docs/import-web.md) |
| **Import from YouTube** | Google Gemini watches the video and writes down the recipe. Needs your own Gemini API key, everything else works without. Nothing is downloaded. → [Import from YouTube](https://github.com/PreBullet/ha-recipe-library/blob/main/docs/import-youtube.md) |
| **Import from social media** | Instagram, Facebook and X: an AI reads the recipe from the text of the post. → [Import from social media](https://github.com/PreBullet/ha-recipe-library/blob/main/docs/import-social.md) |
| **Import from text or a photo** | Paste a recipe or choose a screenshot or a photo of a cookbook page. → [Import from text or a photo](https://github.com/PreBullet/ha-recipe-library/blob/main/docs/import-text-photo.md) |
| **Translate** | A recipe in another language can be translated into yours, but only after you confirm. → [Language and translation](https://github.com/PreBullet/ha-recipe-library/blob/main/docs/language-and-translation.md) |
| **Shopping list** | Tick the ingredients you need and send them, one item each, to a to-do list of Home Assistant. → [Shopping list](https://github.com/PreBullet/ha-recipe-library/blob/main/docs/shopping-list.md) |
| **Organise** | Your own categories, search, and filtering by several categories at once. Renaming a category updates every recipe. |
| **Share with the household** | Every Home Assistant user can use the library. There is no separate login. → [Access, data and privacy](https://github.com/PreBullet/ha-recipe-library/blob/main/docs/privacy.md) |
| **Choose your AI** | You decide which AI provider does which job, through Home Assistant's AI Task. → [AI settings](https://github.com/PreBullet/ha-recipe-library/blob/main/docs/ai-settings.md) |

Every import opens in the edit form first. **Nothing is saved until you press Save**, because an AI can misread an amount.

## Quick start

1. **Install** the integration with HACS: use the button above, or add `https://github.com/PreBullet/ha-recipe-library` as a custom repository of the category **Integration**, download **Recipe Library** and restart Home Assistant. (Without HACS, copy `custom_components/recipe_library` into the `custom_components` folder of your configuration.)
2. **Set it up** under **Settings > Devices & services > Add integration > Recipe Library**:
   [![Open your Home Assistant instance and start setting up this integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=recipe_library)
3. **Add the card** to a dashboard: choose **Add card > Recipe Library**, or use YAML:

   ```yaml
   type: custom:recipe-library-card
   ```

   If the card is not listed right away, reload the browser page.
4. Tap **+** and add your first recipe.

The integration serves and registers the card itself: no dashboard resource, no separate card to install. The options of the card (`title`, `columns`, `height`) and more details are in [Installation and setup](https://github.com/PreBullet/ha-recipe-library/blob/main/docs/installation.md).

## What you need

- **Home Assistant 2025.8 or newer.** Tested with 2025.8, 2026.2 and 2026.12.
- **No other cards or integrations**, no `card-mod`, no extra dashboard resource and no Python packages.
- **Optional, only for the AI import and the translation:** an AI provider with an AI Task entity, for example OpenAI, Google Gemini, Anthropic or Ollama.
- **Optional, only for YouTube videos:** a Gemini API key of your own, saved in the settings of Recipe Library (no other integration is needed). Google may charge for it or limit it by quota, and the YouTube address, the video description and the prompt are sent to Google. See [Import from YouTube](https://github.com/PreBullet/ha-recipe-library/blob/main/docs/import-youtube.md).
- **Optional, only for the shopping list:** a to-do list of Home Assistant, for example *Shopping list*, *Local To-do*, *Todoist* or *Google Tasks*.
- **Network access only when you import.** There is no telemetry.

The details are in [Requirements and dependencies](https://github.com/PreBullet/ha-recipe-library/blob/main/docs/requirements.md).

## Documentation

| Getting started | Importing | Settings | Reference |
| --- | --- | --- | --- |
| [Installation and setup](https://github.com/PreBullet/ha-recipe-library/blob/main/docs/installation.md) | [Overview](https://github.com/PreBullet/ha-recipe-library/blob/main/docs/import.md) | [AI settings](https://github.com/PreBullet/ha-recipe-library/blob/main/docs/ai-settings.md) | [Access, data and privacy](https://github.com/PreBullet/ha-recipe-library/blob/main/docs/privacy.md) |
| [Using the library](https://github.com/PreBullet/ha-recipe-library/blob/main/docs/usage.md) | [Web page](https://github.com/PreBullet/ha-recipe-library/blob/main/docs/import-web.md) | [Language and translation](https://github.com/PreBullet/ha-recipe-library/blob/main/docs/language-and-translation.md) | [WebSocket API](https://github.com/PreBullet/ha-recipe-library/blob/main/docs/websocket-api.md) |
| [Theme and appearance](https://github.com/PreBullet/ha-recipe-library/blob/main/docs/theming.md) | [YouTube](https://github.com/PreBullet/ha-recipe-library/blob/main/docs/import-youtube.md) | [Shopping list](https://github.com/PreBullet/ha-recipe-library/blob/main/docs/shopping-list.md) | [Roadmap](https://github.com/PreBullet/ha-recipe-library/blob/main/docs/roadmap.md) |
| [Requirements](https://github.com/PreBullet/ha-recipe-library/blob/main/docs/requirements.md) | [Social media](https://github.com/PreBullet/ha-recipe-library/blob/main/docs/import-social.md) | | [Development](https://github.com/PreBullet/ha-recipe-library/blob/main/docs/development.md) |
| [Troubleshooting](https://github.com/PreBullet/ha-recipe-library/blob/main/docs/troubleshooting.md) | [Text or photo](https://github.com/PreBullet/ha-recipe-library/blob/main/docs/import-text-photo.md) | | [Deutsche Kurzfassung](https://github.com/PreBullet/ha-recipe-library/blob/main/docs/de.md) |

## What it deliberately is not

No meal planner, no shopping list of its own (the ingredients of a recipe can be sent to a to-do list of Home Assistant), no timeline, no ingredient database and no separate login or user management. Ingredients are plain text lines inside each recipe.

## Good to know

- **The social media import is best effort.** Posts on Instagram and Facebook have been tried with real links and work. X has only been tested with simulated answers in the documented format. The platforms can change or close their interfaces at any time; **Text or photo** works for every source. Please [report](https://github.com/PreBullet/ha-recipe-library/issues) how it works with your setup. TikTok does not hand out descriptions and is not supported.
- **Photos need a login.** The card shows them with short-lived signed addresses (valid for an hour, for one photo and one user), so only signed-in Home Assistant users can see them. Old direct photo addresses without a signature do not work any more. See [Access, data and privacy](https://github.com/PreBullet/ha-recipe-library/blob/main/docs/privacy.md).

## Support the project

Recipe Library is free and open source. If it makes your kitchen life easier, you can support its development through [GitHub Sponsors](https://github.com/sponsors/PreBullet):

[![Sponsor on GitHub](https://img.shields.io/badge/Sponsor-GitHub%20Sponsors-EA4AAA?logo=githubsponsors&logoColor=white)](https://github.com/sponsors/PreBullet)

A star on the repository, a bug report or a pull request helps just as much.

## How this was made

This integration was created with the help of AI ("vibe coding"): the code, the tests and the documentation were written together with Claude (Anthropic), guided by the repository owner. It comes with unit and integration tests, but like any software it can contain mistakes. Please keep a backup of your Home Assistant before using it, and report problems as [issues](https://github.com/PreBullet/ha-recipe-library/issues). Pull requests are welcome.

## License

[MIT](https://github.com/PreBullet/ha-recipe-library/blob/main/LICENSE)
