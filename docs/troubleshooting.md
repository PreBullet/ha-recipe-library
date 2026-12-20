# Troubleshooting

[← All documentation](README.md)

Something does not work? Look for the message you see or for what you expected. If nothing helps, [report it](#reporting-a-problem).

## The card

**"Recipe Library is not set up."**
The integration is not added yet, or it is not running. Open **Settings > Devices & services**. If *Recipe Library* is missing, add it ([Installation and setup](installation.md)). If it is there but shows an error or "Retrying setup", see [The integration is retrying](#the-integration-is-retrying) below.

**The card is not in the list of cards, or the dashboard says "Custom element doesn't exist".**
After installing or updating, restart Home Assistant, then reload the browser page with a hard refresh (Ctrl+F5, or Cmd+Shift+R on a Mac). In the Home Assistant app, clear the frontend cache in the app's settings. The integration registers the card itself, so you never add a dashboard resource by hand.

**"Could not load the recipes."**
The connection to Home Assistant was interrupted, or the integration is being reloaded. Reload the page. If it keeps happening, look at the [log](#the-log).

**The card looks wrong in a theme.**
The card has no colours of its own and follows the theme. See [Theme and appearance](theming.md) for what it uses, and report themes where it looks bad.

## The integration is retrying

Home Assistant shows *Retrying setup* when the saved recipes cannot be read, for example because the storage file is not readable or the disk has a problem. The integration then does not start with an empty library, because the next save would replace your recipes. Home Assistant tries again by itself. Check the permissions and the free space of the `.storage` folder of your configuration. Your recipes are not touched while this happens.

If Home Assistant reports that the storage file is **corrupt**, it renames the file (`recipe_library.corrupt.<time>`), shows a repair message and starts with an empty library; the photos are kept. Restore a backup, or recover the recipes from the renamed file if you can still read it. The recipes and photos are part of the normal Home Assistant backups ([Access, data and privacy](privacy.md)).

## Importing

| What you see | What it means | What to do |
| --- | --- | --- |
| *No AI is available.* | There is no AI Task entity to ask. | Set up an AI provider in Home Assistant and choose its entity in the settings, or set a preferred one under **Settings > System > AI** ([AI settings](ai-settings.md)). |
| *The AI Task entity for pictures cannot read pictures.* | The entity chosen for images does not accept attachments. | Choose another entity for **Images and screenshots**. |
| *The AI took too long.* | The provider did not answer in time. | Try again, with less text or a smaller picture. |
| *The AI could not read the recipe.* | The answer was unusable or the provider reported an error. | Try again. The log has details. |
| *The limit of the AI provider is reached.* | Too many requests, or too much for your plan. | Wait a moment, or try a shorter video. |
| *This address cannot be used. Only public web pages can be imported.* | The address points to your own network, uses another port than 80 or 443, or has a login in it. This is on purpose, so the import cannot be used to reach devices at home. | Use the address of a public page. For anything else paste the recipe under **Text or photo**. |
| *No recipe was found.* | The page, post or video holds no recipe that could be read. | Copy the recipe and paste it under **Text or photo**, or use a screenshot. |
| *YouTube videos are read by Google Gemini and need your own Gemini API key.* | No key is saved. | Create a key in Google AI Studio and enter it under **Settings > Devices & services > Recipe Library > Configure**, see [Import from YouTube](import-youtube.md). |
| *Google did not accept the Gemini API key.* | The key is wrong, was revoked, or may not use the Gemini API. | Check or replace the key in the settings. The log names the status that Google answered with, never the key. |
| *The chosen Gemini model is not available for this key.* | Google retired the model or your key may not use it. | Choose another model in the settings. |
| *The text of the post could not be read.* | The post is private or deleted, or the platform refuses automatic access. | Copy the caption and paste it under **Text or photo**, or use a screenshot. TikTok does not give out descriptions and is not supported. |

More about each way to import: [Importing recipes](import.md).

## Shopping list

- **There is no shopping list button in a recipe.** No to-do list is chosen. Choose one under **Settings > Devices & services > Recipe Library > Configure** ([Shopping list](shopping-list.md)).
- **"The shopping list is not available right now."** The chosen to-do list does not exist any more or is switched off. Check the list in Home Assistant, or choose another one.
- **"The shopping list did not accept the items."** Try again. If only some items were added, the rest stay ticked so you can send them once more.

## Photos

**"This image could not be read."** Photos must be JPEG, PNG or WebP and at most 2 MB after the card has shrunk them. Try another photo or a screenshot of it.

**Photos are not cleaned up, and the log says "Not cleaning up photos: N stored recipe(s) could not be read completely".** At startup the integration removes photos that no recipe uses. If a saved recipe, or the photo of one, could not be read (a damaged entry in the storage file, usually after editing it by hand), it keeps all photos, because one of them may belong to such a recipe. The other recipes work normally; a recipe with a damaged photo entry is shown without its photo. Restore a backup or repair the entry in `.storage/recipe_library`, then restart Home Assistant. As soon as the library is saved again, the damaged entries are gone from the file.

## The log

Home Assistant writes what went wrong to its log (**Settings > System > Logs**). To see more, add this to your `configuration.yaml`, restart or reload the logger, and try again:

```yaml
logger:
  logs:
    custom_components.recipe_library: debug
```

Read the log lines before you post them: they can contain addresses of pages you imported.

## Diagnostics

**Settings > Devices & services > Recipe Library**, then the three-dot menu and **Download diagnostics**. The file has the version, the number of recipes, categories and photos, the preferred language, and for the shopping list and the AI entities only whether one is chosen. It has no recipes, no category names, no entity ids and no addresses, so you can attach it to a report as it is.

## Reporting a problem

Open an [issue](https://github.com/PreBullet/ha-recipe-library/issues) and tell us:

- the Home Assistant version and the version of Recipe Library,
- what you did, what you expected and what happened (the exact message of the card helps),
- the diagnostics file and the relevant log lines.

Please do not post API keys, tokens or personal details.
