# Importing recipes

[← All documentation](README.md)

Tap **+** on the card. The next screen offers three ways to add a recipe: **Link**, **Text or photo** and **Manual**.

<p align="center"><img src="images/add-recipe.png" alt="The screen for adding a recipe" width="320"></p>

| You have | What to do | AI needed? | Details |
| --- | --- | --- | --- |
| A recipe web page | Paste the link under **Link** | No for the many sites with structured recipe data, otherwise optional | [Import from a web page](import-web.md) |
| A YouTube video | Paste the link under **Link** | Yes, Google Gemini (your own API key) | [Import from YouTube](import-youtube.md) |
| A post on Instagram, Facebook or X | Paste the link under **Link** | Yes, any provider | [Import from social media](import-social.md) |
| A text, a screenshot or a photo of a cookbook page | Use **Text or photo** | Yes, for pictures one that accepts attachments | [Import from text or a photo](import-text-photo.md) |
| Nothing to import | Use **Manual** | No | [Using the library](usage.md) |

What all imports have in common:

- **You check the result first.** The recipe opens in the edit form and **nothing is saved until you press Save**.
  Cancelling throws the draft away, including its photo.
- **Recipes in another language** can be translated into your preferred language, but only after you confirm it, see
  [Language and translation](language-and-translation.md).
- **Videos are never downloaded.** Only text, pictures and thumbnails are loaded.
- **You choose the AI.** The imports that need one use the AI Task entities you pick, see [AI settings](ai-settings.md).
  Without any AI the library, photos, categories and the web import of most recipe sites still work.

<p align="center"><img src="images/import-review.jpg" alt="A recipe imported from a page in another language, ready to be checked" width="320"></p>
